"""Run the entrypoint in process. See `test_cli.py` for behavior that needs a real process."""

from __future__ import annotations

import io
import sys

import pytest

from tail_jsonl import scripts
from tail_jsonl.scripts import start


@pytest.fixture
def run_start(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    def run(stdin: bytes, *args: str) -> str:
        monkeypatch.setattr(sys, 'argv', ['tail-jsonl', *args])
        monkeypatch.setattr(sys, 'stdin', io.TextIOWrapper(io.BytesIO(stdin), encoding='utf-8'))
        start()
        return capsys.readouterr().out

    return run


def test_start_renders_and_filters_stdin(run_start):
    lines = b'{"level": "info", "msg": "hidden"}\n{"level": "error", "msg": "shown"}\nraw \xff\n'

    result = run_start(lines, '--min-level', 'error')

    assert 'hidden' not in result
    assert '[ERROR  ] shown' in result
    assert 'raw \ufffd' in result


def test_start_prints_completions(run_start):
    assert run_start(b'', '--completions', 'bash').startswith('# bash completion for tail-jsonl')


def test_start_rejects_an_invalid_pattern(run_start, capsys: pytest.CaptureFixture[str]):
    with pytest.raises(SystemExit) as err:
        run_start(b'', '--include', '(')

    assert err.value.code == 2  # ruff:ignore[magic-value-comparison]
    assert 'tail-jsonl: error: ' in capsys.readouterr().err


def test_start_exits_on_interrupt(run_start, monkeypatch: pytest.MonkeyPatch):
    def interrupt(*_args: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(scripts, 'print_record', interrupt)

    with pytest.raises(SystemExit) as err:
        run_start(b'{}\n')

    assert err.value.code == scripts._SIGINT_EXIT_CODE  # ruff:ignore[private-member-access]
