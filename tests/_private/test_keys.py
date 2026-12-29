from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

import dotted  # type: ignore[import-untyped]
import pytest
from rich.console import Console

from tail_jsonl._private.core import print_record
from tail_jsonl._private.keys import get_key, hide_keys, remove_key
from tail_jsonl.config import Config, Filters, Keys, Render

LINE = json.dumps(
    {
        'timestamp': '2024-03-01T12:30:45Z',
        'level': 'error',
        'message': 'payment failed',
        'host': 'prod-1',
        'server': {'hostname': 'prod-1', 'region': 'us-east'},
    },
)


def render(line: str = LINE, **options: Any) -> str:
    console = Console(log_path=False, log_time=False, color_system=None)
    console.begin_capture()
    print_record(line, console, Config(render=Render(**options)))
    return console.end_capture().strip()


def _hidden(data: dict, keys: list[str]) -> dict:  # type: ignore[type-arg]
    hide_keys(data, keys)
    return data


@pytest.mark.parametrize(
    ('keys', 'expected'),
    [
        ([], {'host': 'prod-1', 'server': {'hostname': 'prod-1'}, 'empty': None}),
        (['host'], {'server': {'hostname': 'prod-1'}, 'empty': None}),
        (['server.hostname'], {'host': 'prod-1', 'empty': None}),
        (['server'], {'host': 'prod-1', 'empty': None}),
        (['missing'], {'host': 'prod-1', 'server': {'hostname': 'prod-1'}, 'empty': None}),
        (['server.missing'], {'host': 'prod-1', 'server': {'hostname': 'prod-1'}, 'empty': None}),
        (['missing.nested'], {'host': 'prod-1', 'server': {'hostname': 'prod-1'}, 'empty': None}),
        (['empty'], {'host': 'prod-1', 'server': {'hostname': 'prod-1'}}),
        (['host', 'server'], {'empty': None}),
    ],
)
def test_hide_keys(keys: list[str], expected: dict) -> None:  # type: ignore[type-arg]
    data = {'host': 'prod-1', 'server': {'hostname': 'prod-1'}, 'empty': None}

    assert _hidden(data, keys) == expected


def test_hide_keys_prunes_the_whole_emptied_chain() -> None:
    data = {'request': {'server': {'host': 'prod-1'}}, 'id': 7}

    assert _hidden(data, ['request.server.host']) == {'id': 7}


def test_hide_keys_keeps_an_unrelated_empty_mapping() -> None:
    data = {'server': {'host': 'prod-1'}, 'meta': {}}

    assert _hidden(data, ['server.host']) == {'meta': {}}


def test_hide_keys_keeps_a_parent_that_still_has_siblings() -> None:
    data = {'server': {'host': 'prod-1', 'region': 'us-east'}}

    assert _hidden(data, ['server.host']) == {'server': {'region': 'us-east'}}


def test_hides_keys_flag() -> None:
    assert Render().hides_keys is False
    assert Render(hidden_keys=['host']).hides_keys is True


def test_unparseable_hidden_key() -> None:
    with pytest.raises(ValueError, match='Unparseable dotted key'):
        Render(hidden_keys=['[invalid'])


def test_print_record_hides_a_top_level_key() -> None:
    result = render(hidden_keys=['host'])

    assert 'host=prod-1' not in result
    assert 'payment failed' in result
    assert 'hostname' in result


def test_print_record_hides_a_dotted_key() -> None:
    result = render(hidden_keys=['server.hostname'])

    assert 'hostname' not in result
    assert 'us-east' in result


def test_print_record_hiding_is_a_no_op_for_missing_keys() -> None:
    assert render(hidden_keys=['nope', 'also.missing']) == render()


def test_print_record_cannot_hide_the_canonical_keys() -> None:
    result = render(hidden_keys=['timestamp', 'level', 'message'])

    assert result == render()


def test_hiding_wins_over_promotion() -> None:
    line = json.dumps(
        {
            'level': 'error',
            'message': 'boom',
            'error': {'stack': 'Traceback', 'name': 'SourceError'},
        },
    )

    result = render(line, hidden_keys=['error.stack'])

    assert 'Traceback' not in result
    assert 'error.stack' not in result
    assert 'SourceError' in result


def test_hiding_a_parent_removes_the_promoted_child() -> None:
    line = json.dumps({'level': 'error', 'message': 'boom', 'error': {'stack': 'Traceback'}})

    result = render(line, hidden_keys=['error'])

    assert 'Traceback' not in result
    assert 'error' not in result


def _nested() -> dict[str, Any]:
    return {
        'a': {'b': {'c': 1}, 'list': [{'b': 2}], 'text': 'value', 'null': None},
        'empty': {},
        'top': 3,
    }


@pytest.mark.parametrize(
    'key',
    [
        'top',
        'missing',
        'empty',
        'a',
        'a.b',
        'a.b.c',
        'a.b.c.d',
        'a.list',
        'a.list.b',
        'a.text',
        'a.text.upper',
        'a.null',
    ],
)
def test_plain_keys_agree_with_dotted(key: str) -> None:
    expected = _nested()
    dotted.remove(expected, key)
    actual = _nested()

    assert get_key(actual, key) == dotted.get(_nested(), key)
    remove_key(actual, key)
    if key != 'a.b.c':  # The emptied parent is pruned, which `dotted` does not do
        assert actual == expected


@pytest.mark.parametrize(
    ('key', 'value', 'remaining'),
    [
        ('"a.b"', 1, {'c': [2, 3]}),
        ('c[0]', 2, {'a.b': 1, 'c': [3]}),
    ],
)
def test_syntax_beyond_plain_keys(key: str, value: int, remaining: dict[str, Any]) -> None:
    data = {'a.b': 1, 'c': [2, 3]}

    assert get_key(data, key) == value
    remove_key(data, key)
    assert data == remaining


FLAT = {'log.level': 'error'}
NESTED = {'log': {'level': 'info'}}


@pytest.mark.parametrize(
    ('data', 'expected', 'remaining'),
    [
        (FLAT, 'error', {}),
        (NESTED, 'info', {}),
        ({**FLAT, **NESTED}, 'error', NESTED),
        ({'log.level': None, **NESTED}, 'info', {'log.level': None}),
    ],
    ids=['flat', 'nested', 'both', 'null-flat'],
)
def test_flat_keys_take_precedence(data: dict[str, Any], expected: str, remaining: dict[str, Any]) -> None:
    data = deepcopy(data)

    assert get_key(data, 'log.level') == expected
    remove_key(data, 'log.level')
    assert data == remaining


def test_hide_keys_removes_flat_and_nested() -> None:
    assert _hidden(deepcopy({**FLAT, **NESTED}), ['log.level']) == {}


def test_flat_and_nested_own_line_keys_are_both_shown() -> None:
    line = json.dumps({'message': 'boom', 'error.stack': 'flat trace', 'error': {'stack': 'nested trace'}})

    result = render(line)

    assert 'error.stack: flat trace' in result
    assert 'nested trace' in result


def test_flat_key_from_config() -> None:
    line = json.dumps({'message': 'boom', 'log.level': 'error'})
    console = Console(log_path=False, log_time=False, color_system=None)
    console.begin_capture()

    print_record(
        line, console, Config(keys=Keys(level=['log.level']), filters=Filters(field_selectors=['level=error']))
    )

    assert '[ERROR  ] boom' in console.end_capture()


def test_field_selector_matches_a_flat_key() -> None:
    line = json.dumps({'message': 'boom', 'http.status': 500})
    console = Console(log_path=False, log_time=False, color_system=None)
    console.begin_capture()

    print_record(line, console, Config(filters=Filters(field_selectors=['http.status=^5'])))

    assert 'boom' in console.end_capture()


@pytest.mark.parametrize(
    ('data', 'key', 'remaining'),
    [
        ({'a': {'b.c': 1}}, 'a."b.c"', {}),
        ({'a': {'b.c': 1}}, "a.'b.c'", {}),
        ({'a.b': {'c': 1}}, '"a.b".c', {}),
        ({'x-y': {'z': {'w': 1}}}, 'x-y.z.w', {}),
        ({'x-y': {'z': {'w': 1}, 'k': 2}}, 'x-y.z.w', {'x-y': {'k': 2}}),
        ({'x-y': {'z': 1, 'k': 2}}, 'x-y.z', {'x-y': {'k': 2}}),
        ({'x-y': {'z': 1}, 'meta': {}}, 'x-y.z', {'meta': {}}),
    ],
)
def test_pruning_beyond_plain_keys(data: dict[str, Any], key: str, remaining: dict[str, Any]) -> None:
    remove_key(data, key)

    assert data == remaining
