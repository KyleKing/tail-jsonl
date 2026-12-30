"""Lookup and removal of dotted keys.

Some emitters write nested fields flat, such as `{"log.level": "error"}`, so a key that appears
verbatim at the top level takes precedence over the nested path it could also describe.
"""

from __future__ import annotations

import re
from functools import cache
from typing import Any

import dotted  # type: ignore[import-untyped]

_SEGMENT = re.compile(r"""(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\\.|[^.])+""")
"""One segment of a dotted key, where a quoted or escaped dot is not a separator."""


@cache
def _plain_path(key: str) -> tuple[str, ...] | None:
    """Return the segments of a key that only names nested mappings, or None when it needs `dotted`.

    Walking the mappings directly is several times faster than the general matcher, which is only
    required for wildcards, slices, and quoted or escaped segments.
    """
    segments = tuple(key.split('.'))
    return segments if all(segment.isidentifier() for segment in segments) else None


def get_key(data: dict, key: str) -> Any:  # type: ignore[type-arg]
    """Return the value at a dotted key, or None when it is absent."""
    if (flat := data.get(key)) is not None:
        return flat
    path = _plain_path(key)
    if path is None:
        found = dotted.get(data, key)
        return None if found == () else found
    value: Any = data
    for segment in path:
        if not isinstance(value, dict):
            return None
        value = value.get(segment)
    return value


def remove_key(data: dict, key: str) -> None:  # type: ignore[type-arg]
    """Remove the value that `get_key` returns, along with any container it leaves empty."""
    if data.get(key) is not None:
        del data[key]
        return
    path = _plain_path(key)
    if path is None:
        dotted.remove(data, key)
        _prune_empty_parents(data, key)
        return

    parents = [data]
    for segment in path[:-1]:
        child = parents[-1].get(segment)
        if not isinstance(child, dict):
            return
        parents.append(child)
    parents[-1].pop(path[-1], None)
    while len(parents) > 1 and not parents.pop():
        del parents[-1][path[len(parents) - 1]]


def _prune_empty_parents(data: dict, key: str) -> None:  # type: ignore[type-arg]
    """Drop the containers along a dotted key that no longer hold anything.

    Pruning is scoped to the ancestors of `key`, so an unrelated mapping logged as `{}` survives.
    """
    parents = _SEGMENT.findall(key)[:-1]
    while parents:
        parent = dotted.get(data, '.'.join(parents))
        if not isinstance(parent, dict) or parent:
            return
        dotted.remove(data, '.'.join(parents))
        parents.pop()


def hide_keys(data: dict, keys: list[str]) -> None:  # type: ignore[type-arg]
    """Remove each dotted key, both flat and nested, in place. Absent keys are ignored."""
    for key in keys:
        data.pop(key, None)
        remove_key(data, key)
