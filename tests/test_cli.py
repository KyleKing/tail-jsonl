"""Run the installed entrypoint, because these cases depend on real process streams."""

from __future__ import annotations

import os
import signal
import subprocess  # noqa: S404
import sys
from pathlib import Path

import pytest

USAGE_ERROR = 2
SIGINT_EXIT_CODE = 130
COMMAND = [sys.executable, '-c', 'from tail_jsonl.scripts import start; start()']
ENV = {**os.environ, 'PYTHONIOENCODING': 'utf-8:strict'}


def run(stdin: bytes, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run([*COMMAND, *args], input=stdin, capture_output=True, check=False, env=ENV, timeout=30)  # noqa: S603


@pytest.mark.parametrize(
    ('line', 'expected'),
    [
        (b'{"msg": "\\ud800"}', b'\\ud800'),
        (b'{"msg": "\xff"}', '\ufffd'.encode()),
        (b'[' * 200_000, b'[[['),
    ],
    ids=['lone-surrogate', 'invalid-utf8', 'deeply-nested'],
)
def test_stream_survives_a_hostile_line(line: bytes, expected: bytes) -> None:
    result = run(line + b'\n{"msg": "still running"}\n')

    assert result.returncode == 0, result.stderr
    assert expected in result.stdout
    assert b'still running' in result.stdout


@pytest.mark.parametrize(
    ('key', 'empty', 'missing_leaf', 'found'),
    [
        ('items[*].id', b'{"items":[]}', b'{"items":[{"name":"other"}]}', b'{"items":[{"id":0}]}'),
        ('meta.*.id', b'{"meta":{}}', b'{"meta":{"x":{"name":"other"}}}', b'{"meta":{"x":{"id":false}}}'),
    ],
)
def test_field_selector_drops_wildcards_with_no_matches(
    key: str, empty: bytes, missing_leaf: bytes, found: bytes
) -> None:
    # A pattern that also matches the string representation of an empty tuple.
    lines = b'\n'.join(
        [
            b'{"msg":"absent collection"}',
            empty[:-1] + b',"msg":"empty collection"}',
            missing_leaf[:-1] + b',"msg":"missing value"}',
            found[:-1] + b',"msg":"found value"}',
            b'plain text',
        ]
    )
    result = run(lines + b'\n', '--field-selector', f'{key}=.+')

    assert result.returncode == 0, result.stderr
    assert b'absent collection' not in result.stdout
    assert b'empty collection' not in result.stdout
    assert b'missing value' not in result.stdout
    assert b'found value' in result.stdout
    assert b'plain text' in result.stdout


def test_field_selector_keeps_present_empty_field() -> None:
    result = run(b'{"msg":"present","items":[]}\n{"msg":"absent"}\n', '--field-selector', r'items=^\[\]$')

    assert result.returncode == 0, result.stderr
    assert b'present' in result.stdout
    assert b'absent' not in result.stdout


def test_missing_config_file_is_a_usage_error(tmp_path: Path) -> None:
    result = run(b'', '--config-path', str(tmp_path / 'missing.toml'))

    assert result.returncode == USAGE_ERROR
    assert b'missing.toml' in result.stderr
    assert b'Traceback' not in result.stderr


@pytest.mark.skipif(sys.platform == 'win32', reason='SIGINT cannot be sent to a single child process')
def test_interrupt_exits_quietly() -> None:
    with subprocess.Popen(  # noqa: S603
        COMMAND,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**ENV, 'PYTHONUNBUFFERED': '1'},
    ) as process:
        assert process.stdin
        assert process.stdout
        process.stdin.write(b'{"msg": "ready"}\n')
        process.stdin.flush()
        assert b'ready' in process.stdout.readline()
        process.send_signal(signal.SIGINT)
        process.wait(timeout=30)
        assert process.stderr
        assert process.stderr.read() == b''

    assert process.returncode == SIGINT_EXIT_CODE
