"""Start the command line program."""

from __future__ import annotations

import argparse
import fileinput
import io
import re
import sys
from dataclasses import fields, replace
from pathlib import Path
from typing import Any, TypeVar

from corallium.tomllib import tomllib
from rich.console import Console

from . import __version__
from ._private.completions import SHELLS, generate
from ._private.core import print_record
from ._private.timestamps import LOCAL_ZONE, TIME_FORMATS, UTC_ZONE
from .config import LEVEL_NAMES, Config, Filters, Render

_SIGINT_EXIT_CODE = 130

_Section = TypeVar('_Section', Filters, Render)


def _override(section: _Section, **cli_values: Any) -> _Section:
    """Return the section with every CLI value that was provided taking precedence."""
    return replace(section, **{key: value for key, value in cli_values.items() if value})


def _warn_unknown_sections(user_config: dict) -> None:  # type: ignore[type-arg]
    known = [field.name for field in fields(Config)]
    expected = ', '.join(known)
    for name in user_config:
        if name not in known:
            sys.stderr.write(f'tail-jsonl: ignoring unknown config entry {name!r}. Expected one of: {expected}\n')


def _load_config(
    config_path: str | None,
    *,
    debug: bool = False,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    field_selectors: list[str] | None = None,
    case_insensitive: bool = False,
    min_level: str | None = None,
    time_zone: str | None = None,
    time_format: str | None = None,
    hidden_keys: list[str] | None = None,
) -> Config:
    """Return loaded specified configuration file, where CLI arguments win over file values."""
    user_config: dict = {}  # type: ignore[type-arg]
    if config_path:
        pth = Path(config_path).expanduser()
        user_config = tomllib.loads(pth.read_text(encoding='utf-8'))
        _warn_unknown_sections(user_config)
    config = Config.from_dict(user_config)
    # CLI debug flag overrides config file
    if debug:
        config.debug = True
    config.filters = _override(
        config.filters,
        include=include,
        exclude=exclude,
        field_selectors=field_selectors,
        case_insensitive=case_insensitive,
        min_level=min_level,
    )
    config.render = _override(
        config.render,
        time_zone=time_zone,
        time_format=time_format,
        hidden_keys=hidden_keys,
    )
    return config


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='tail-jsonl', description='Pipe JSONL Logs for pretty printing')
    parser.add_argument(
        '-v',
        '--version',
        action='version',
        version=f'%(prog)s {__version__}',
        help="Show program's version number and exit.",
    )
    parser.add_argument('--config-path', help='Path to a configuration file')
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug mode to show parsing details and error information',
    )
    parser.add_argument(
        '-i',
        '--include',
        action='append',
        metavar='PATTERN',
        help='Only show raw lines matching this regex. Repeat to match any of several patterns',
    )
    parser.add_argument(
        '-e',
        '--exclude',
        action='append',
        metavar='PATTERN',
        help='Drop raw lines matching this regex. Repeat to drop any of several patterns.'
        ' Takes precedence over --include',
    )
    parser.add_argument(
        '--field-selector',
        action='append',
        dest='field_selectors',
        metavar='KEY=PATTERN',
        help='Only show records whose dotted KEY matches this regex. Repeat to require every selector.'
        ' Records missing KEY are dropped, but lines that are not valid JSON are always printed',
    )
    parser.add_argument(
        '--case-insensitive',
        action='store_true',
        help='Match every pattern without regard to case',
    )
    parser.add_argument(
        '-l',
        '--min-level',
        choices=LEVEL_NAMES,
        type=str.lower,
        help='Drop records below this level. Records with an unrecognized or missing level are kept,'
        ' as are lines that are not valid JSON',
    )
    parser.add_argument(
        '--time-zone',
        metavar='ZONE',
        help=f'Convert timestamps to {LOCAL_ZONE}, {UTC_ZONE}, or an IANA zone such as'
        ' Europe/Berlin. Timestamps without a UTC offset are shown unchanged, because the'
        ' zone they were written in is unknown',
    )
    parser.add_argument(
        '--time-format',
        metavar='FORMAT',
        help=f'Render parsed timestamps as one of ({", ".join(TIME_FORMATS)}) or with any strftime'
        ' pattern, such as %%H:%%M:%%S. Timestamps that cannot be parsed are shown verbatim',
    )
    parser.add_argument(
        '--hide-key',
        action='append',
        dest='hidden_keys',
        metavar='KEY',
        help='Remove this dotted key from the rendered data. Repeat to hide several keys. Hiding a'
        ' key that is absent does nothing, and the timestamp, level, and message keys cannot'
        ' be hidden because they are rendered as their own fields',
    )
    parser.add_argument(
        '--completions',
        choices=SHELLS,
        metavar='SHELL',
        help=f'Print a completion script for one of ({", ".join(SHELLS)}) to stdout and exit,'
        ' such as eval "$(tail-jsonl --completions zsh)"',
    )
    return parser


def _tolerate_undecodable_text() -> None:  # pragma: no cover
    """Render bytes and characters that have no valid encoding instead of raising."""
    if isinstance(sys.stdin, io.TextIOWrapper):
        sys.stdin.reconfigure(errors='replace')
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors='backslashreplace')


def start() -> None:  # pragma: no cover
    """CLI Entrypoint."""
    parser = _parser()
    options = parser.parse_args(sys.argv[1:])
    cli_values = vars(options)
    if shell := cli_values.pop('completions'):
        sys.stdout.write(generate(parser, shell))
        return
    sys.argv = sys.argv[:1]  # Remove CLI before calling fileinput

    try:
        config = _load_config(**cli_values)
    except (OSError, ValueError, re.error) as err:
        parser.error(str(err))
    _tolerate_undecodable_text()
    console = Console()
    try:
        with fileinput.input() as f_:
            for line in f_:
                print_record(line, console, config)
    except KeyboardInterrupt:
        sys.exit(_SIGINT_EXIT_CODE)
