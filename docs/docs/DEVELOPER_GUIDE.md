# Developer Notes

## Local Development

```sh
git clone https://github.com/kyleking/tail-jsonl.git
cd tail-jsonl
uv sync --all-extras

# See the available tasks
uv run calcipy
# Or use the local `run` file, which can extend calcipy
./run

# Run the default task list (lint, auto-format, test coverage, etc.)
./run main

# Make code changes and run specific tasks as needed:
./run lint.fix test
```

Write `docs/docs/CODE_TAG_SUMMARY.md` (gitignored, built by the docs workflow) with `./run tags`.

### Maintenance

Upgrade dependencies with:

```sh
uv lock --upgrade
uv sync --all-extras
```

## Benchmarks

The `benchmarks/` directory is excluded from `testpaths`, so `uv run pytest` never runs it. Measure
per-line rendering cost with:

```sh
uv run pytest benchmarks
```

Two scenarios render through a Rich `Console` bound to an in-memory buffer at a fixed width of 120,
so the numbers reflect formatting cost rather than terminal I/O: a minimal record and a 20+ key
nested record that promotes `error.stack` onto its own line.

For end-to-end lines/sec over 10k generated lines (no fixture is committed, the corpus is built at
runtime):

```sh
uv run python -m benchmarks.throughput
uv run python -m benchmarks.throughput --lines 50000 --repeat 5
```

There is no CI regression gate. These are local measurements used to justify or reject perf work
such as `orjson` or output buffering.

## Publishing

A pushed tag triggers a GitHub Actions publish to PyPI through Trusted Publishing.

The maintainer works trunk-based on `main` and releases from a local checkout, so a push alone publishes nothing. Contributors other than the maintainer fork the repository and open a pull request.

```sh
./run release              # bump the version, tag, and write the changelog
./run release --suffix=rc  # For pre-releases

git commit -am "docs: update changelog"
git push --follow-tags     # publishes, because the tag triggers the workflow
```

`./run release` never pushes. The changelog has to follow the tag to cover it, so it is left uncommitted for you to review.

### Initial Setup

One-time setup to enable PyPI Trusted Publishing:

**Configure GitHub Environments**

Repository Settings → Environments:
- Create `testpypi` environment (no protection rules)
- Create `pypi` environment with "Required reviewers" enabled

**Register Trusted Publishers**

PyPI: https://pypi.org/manage/project/tail_jsonl/settings/publishing/
- Owner: `kyleking`
- Repository: `tail-jsonl`
- Workflow: `publish.yml`
- Environment: `pypi`
    - Or environment `testpypi` (for [TestPyPI](https://test.pypi.org/manage/account/publishing))

### Manual Publishing

To publish by hand:

```sh
export UV_PUBLISH_TOKEN=pypi-...
uv build
uv publish
```

## Current Status

<!-- {cts} COVERAGE -->

| File                                      | Statements | Missing | Excluded | Coverage |
|-------------------------------------------|-----------:|--------:|---------:|---------:|
| `tail_jsonl/__init__.py`                  | 4          | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/__init__.py`         | 0          | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/completions.py`      | 75         | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/core.py`             | 68         | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/filters.py`          | 27         | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/keys.py`             | 53         | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/timestamps.py`       | 71         | 0       | 0        | 100.0%   |
| `tail_jsonl/_private/types.py`            | 8          | 0       | 0        | 100.0%   |
| `tail_jsonl/_runtime_type_check_setup.py` | 13         | 0       | 37       | 100.0%   |
| `tail_jsonl/config.py`                    | 90         | 0       | 0        | 100.0%   |
| `tail_jsonl/scripts.py`                   | 78         | 0       | 0        | 97.9%    |
| **Totals**                                | 487        | 0       | 37       | 99.7%    |

Generated on: 2026-12-29

<!-- {cte} -->
