from dataclasses import asdict
from pathlib import Path
from textwrap import dedent

import pytest
from corallium.tomllib import tomllib

from tail_jsonl.config import Config, Filters, Render
from tail_jsonl.scripts import _load_config, _parser


def test_create_default_config():
    """Create the default config for the README."""
    example_config = Path(__file__).parent / 'config_default.toml'

    config = _load_config(config_path=str(example_config))

    # Exclude runtime-only settings that are not part of the example config file
    config_dict = asdict(config)
    config_dict.pop('debug', None)
    config_dict.pop('filters', None)
    config_dict.pop('render', None)
    assert tomllib.loads(example_config.read_text(encoding='utf-8')) == config_dict


def test_default_config_has_no_filters():
    config = _load_config(config_path=None)

    assert config.filters.filters_line is False
    assert config.filters.filters_record is False


@pytest.fixture
def filter_config(tmp_path: Path) -> str:
    pth = tmp_path / 'filters.toml'
    pth.write_text(
        dedent("""
            [filters]
            include = ["payment"]
            exclude = ["healthcheck"]
            field_selectors = ["host=prod"]
            case_insensitive = true
            min_level = "warning"
        """),
        encoding='utf-8',
    )
    return str(pth)


def test_filters_from_config_file(filter_config: str):
    config = _load_config(filter_config)

    assert config.filters.include == ['payment']
    assert config.filters.exclude == ['healthcheck']
    assert config.filters.field_selectors == ['host=prod']
    assert config.filters.case_insensitive is True
    assert config.filters.min_level == 'warning'
    assert config.filters.filters_line is True
    assert config.filters.filters_record is True


def test_cli_overrides_config_file(filter_config: str):
    config = _load_config(
        filter_config,
        include=['refund'],
        field_selectors=['host=dev'],
        min_level='error',
    )

    assert config.filters.include == ['refund']
    assert config.filters.field_selectors == ['host=dev']
    assert config.filters.min_level == 'error'
    assert config.filters.exclude == ['healthcheck']


def test_cli_filters_without_config_file():
    config = _load_config(None, exclude=['noise'], case_insensitive=True)

    assert config.filters.exclude == ['noise']
    assert config.filters.exclude_patterns[0].search('NOISE') is not None


def test_default_config_has_no_render_options():
    config = _load_config(config_path=None)

    assert config.render.time_zone is None
    assert config.render.time_format is None
    assert config.render.hides_keys is False


@pytest.fixture
def render_config(tmp_path: Path) -> str:
    pth = tmp_path / 'render.toml'
    pth.write_text(
        dedent("""
            [render]
            time_zone = "local"
            time_format = "%H:%M:%S"
            hidden_keys = ["host", "server.region"]
        """),
        encoding='utf-8',
    )
    return str(pth)


def test_render_from_config_file(render_config: str):
    config = _load_config(render_config)

    assert config.render.time_zone == 'local'
    assert config.render.time_format == '%H:%M:%S'
    assert config.render.hidden_keys == ['host', 'server.region']
    assert config.render.hides_keys is True


def test_cli_overrides_render_config_file(render_config: str):
    config = _load_config(render_config, time_format='%H:%M', hidden_keys=['request_id'])

    assert config.render.time_format == '%H:%M'
    assert config.render.hidden_keys == ['request_id']
    assert config.render.time_zone == 'local'


def test_cli_render_without_config_file():
    config = _load_config(None, time_zone='utc', hidden_keys=['host'])

    assert config.render.time_zone == 'utc'
    assert config.render.hides_keys is True


def test_unparseable_key_in_config(tmp_path: Path):
    pth = tmp_path / 'config.toml'
    pth.write_text('[keys]\nlevel = ["a["]\n', encoding='utf-8')

    with pytest.raises(ValueError, match='Unparseable dotted key'):
        _load_config(str(pth))


@pytest.mark.parametrize('section', ['styles', 'keys', 'filters', 'render'])
def test_unknown_key_in_section(section: str, tmp_path: Path):
    pth = tmp_path / 'config.toml'
    pth.write_text(f'[{section}]\nunknown = 1\n', encoding='utf-8')

    with pytest.raises(ValueError, match=rf'Invalid \[{section}\] configuration: .*unknown'):
        _load_config(str(pth))


def test_every_cli_option_reaches_the_config():
    args = (
        '--debug --include a --exclude b --field-selector c=d --case-insensitive --min-level ERROR'
        ' --time-zone utc --time-format iso --hide-key host'
    )
    options = vars(_parser().parse_args(args.split()))
    options.pop('completions')

    config = _load_config(**options)

    assert config == Config(
        debug=True,
        filters=Filters(
            include=['a'],
            exclude=['b'],
            field_selectors=['c=d'],
            case_insensitive=True,
            min_level='error',
        ),
        render=Render(time_zone='utc', time_format='iso', hidden_keys=['host']),
    )


def test_unknown_section_warns(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    pth = tmp_path / 'config.toml'
    pth.write_text('debug = true\n[keyz]\nlevel = ["severity"]\n[render]\n', encoding='utf-8')

    config = _load_config(str(pth))

    assert config.debug is True
    captured = capsys.readouterr()
    assert not captured.out
    assert captured.err.splitlines() == [
        "tail-jsonl: ignoring unknown config entry 'keyz'. Expected one of: styles, keys, filters, render, debug",
    ]
