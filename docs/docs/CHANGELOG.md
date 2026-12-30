## 1.6.0 (2026-12-30)

### Feat

- warn about unknown config sections (#32)
- match flat keys that contain dots (#29)

### Fix

- reject unparseable dotted keys at startup
- exclude records with no wildcard field matches
- escape debug output and prune parents of quoted keys (#31)
- keep streaming past hostile input and exit cleanly (#26)
- stop field selectors from matching display placeholders (#25)

### Refactor

- treat an unmatched wildcard as absent in get_key
- share config loading and drop the Python 3.10 timestamp shim (#27)

### Perf

- walk plain dotted keys without the dotted library (#28)

## 1.5.0 (2026-12-14)

### Feat

- add doneram config for GitHub Action and CDN pins
- share one level table and accept numeric field values
- replace the timestamp flags with --time-zone and --time-format
- generate bash and zsh completions from the argparse parser
- add --local-time, --timestamp-format, and --hide-key
- add include, exclude, field-selector, and min-level filters
- implement --debug flag for troubleshooting

### Fix

- **deps**: raise locked packages past open Dependabot advisories and bump doneram to v3.2.2
- **deps**: bump gitpython to 3.1.61
- satisfy pyright when a zsh option has a single flag
- remove containers left empty by key removal
- print non-object JSON verbatim instead of crashing
- **lint**: rename the fileinput handle to satisfy RUF052
- **deps**: bump virtualenv to 21.7.0
- **deps**: bump requests to 2.34.2
- **deps**: bump pytest to 9.1.1
- **deps**: bump pymdown-extensions to 11.0.1
- **deps**: bump pygments to 2.20.0
- **deps**: bump idna to 3.18
- **deps**: bump filelock to 3.32.0
- **deps**: bump urllib3 to 2.7.0

### Refactor

- move Record into types.py
- Implement minor cleanup

## 1.4.2 (2025-09-10)

### Fix

- patch dotted key access for single line

## 1.4.1 (2025-09-06)

### Fix

- handle lists in matched fields for LogTape

## 1.4.0 (2025-09-06)

### Feat

- add defaults for LogTape

## 1.3.0 (2025-08-12)

### Feat

- include 'msg' in defaults

## 1.2.6 (2024-10-05)

### Fix

- remove beartype decorators
- remove unnecessary dependency on Pydantic
- expand ~/
- and support 'levelname'
- support 'time'
- drop support for Python 3.8
- update dependencies

### Refactor

- update dependencies
- finish pydantic v2 migration

## 1.2.5 (2023-07-23)

### Fix

- migrate to pydantic v2

## 1.2.4 (2023-06-17)

### Fix

- don't highlight non-JSONL log lines
- bump minimum pymdown dependency

## 1.2.3 (2023-03-11)

### Fix

- remove the trailing new line and formatting on raw text

## 1.2.2 (2023-02-25)

### Fix

- ensure keys are unique without losing any arguments

## 1.2.1 (2023-02-25)

### Fix

- resolve bugs in tail-jsonl config-path parsing

## 1.2.0 (2023-02-25)

### Feat

- update color scheme and resolve log issues

### Refactor

- migrate to corallium's rich_printer and styles


- begin migration to corallium and calcipy v1 with copier template

## 1.1.2 (2023-02-16)

### Fix

- show non-JSON lines

## 1.1.1 (2023-02-06)

### Feat

- use a symbol to indicate each line
- indent by four spaces on wrap
- add version arg
- indent folded text

### Fix

- bump 1.1 without release
- test loading user config and escaping dot-notation

### Refactor

- end didn't work as hoped
- switch to beartype.typing
- folded text doesn't work as expected

## 1.0.0 (2023-01-31)

### Feat

- add option for configuration file

## 0.0.1 (2023-01-30)

### Feat

- first pass at the package
- initialize the repository
