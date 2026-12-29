"""Lookup and removal of dotted keys."""

from __future__ import annotations

from functools import cache
from typing import Any

import dotted  # type: ignore[import-untyped]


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
    path = _plain_path(key)
    if path is None:
        return dotted.get(data, key)
    value: Any = data
    for segment in path:
        if not isinstance(value, dict):
            return None
        value = value.get(segment)
    return value


def remove_key(data: dict, key: str) -> None:  # type: ignore[type-arg]
    """Remove a dotted key in place, along with any container it leaves empty."""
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
    parents = key.split('.')[:-1]
    while parents:
        parent = dotted.get(data, '.'.join(parents))
        if not isinstance(parent, dict) or parent:
            return
        dotted.remove(data, '.'.join(parents))
        parents.pop()


def hide_keys(data: dict, keys: list[str]) -> None:  # type: ignore[type-arg]
    """Remove each dotted key from the data in place. Absent keys are ignored."""
    for key in keys:
        remove_key(data, key)
