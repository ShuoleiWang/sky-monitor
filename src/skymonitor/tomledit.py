"""Changing values in a TOML settings file the way a person would: in place, keeping its comments.

A key that is commented out (``# key = ...``) is switched on where it stands; a new key goes after
the table's last setting; an ``[[array]]`` table is added after the last of its kind.  Every
function takes the file's text and returns the changed text; nothing here checks the settings.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass

_HEADER = re.compile(r"^\s*(\[\[?)\s*([A-Za-z0-9_.-]+)\s*(\]\]?)\s*(#.*)?$")
_ANY_HEADER = re.compile(r"^\s*\[")
_KEY = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=")
# A commented-out header ends the part of a table whose commented keys belong to it.
_COMMENTED_HEADER = re.compile(r"^\s*#\s*\[")


def literal(value: object) -> str:
    """``value`` as a TOML value."""

    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("not a finite number")
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list | tuple):
        return "[" + ", ".join(literal(item) for item in value) + "]"
    raise TypeError(f"cannot write {type(value).__name__} as a setting")


def _comment_start(text: str, start: int = 0) -> int | None:
    """Where the comment of a line begins, outside strings; None without one."""

    quote = ""
    position = start
    while position < len(text):
        if quote:
            if quote in ('"', '"""') and text[position] == "\\":
                position += 2
                continue
            if text.startswith(quote, position):
                position += len(quote)
                quote = ""
                continue
            position += 1
            continue
        if text.startswith(('"""', "'''"), position):
            quote = text[position : position + 3]
            position += 3
            continue
        if text[position] in "\"'":
            quote = text[position]
            position += 1
            continue
        if text[position] == "#":
            return position
        position += 1
    return None


def _value_end(lines: list[str], index: int) -> int:
    """The index after the last line of the assignment on line ``index`` (arrays and strings may span lines)."""

    depth = 0
    quote = ""
    text = lines[index]
    position = text.index("=") + 1
    while True:
        while position < len(text):
            if quote:
                if quote in ('"', '"""') and text[position] == "\\":
                    position += 2
                    continue
                if text.startswith(quote, position):
                    position += len(quote)
                    quote = ""
                    continue
                position += 1
                continue
            if text.startswith(('"""', "'''"), position):
                quote = text[position : position + 3]
                position += 3
                continue
            character = text[position]
            if character in "\"'":
                quote = character
            elif character == "#":
                break
            elif character in "[{":
                depth += 1
            elif character in "]}":
                depth -= 1
            position += 1
        if len(quote) == 1:
            quote = ""  # a one-line string cannot go on
        index += 1
        if (depth <= 0 and not quote) or index >= len(lines):
            return index
        text, position = lines[index], 0


@dataclass(frozen=True)
class _Item:
    kind: str  # "header", "key" or "other"
    start: int
    end: int
    name: str = ""  # the key, or the table's name
    array: bool = False  # an [[array]] header


def _scan(lines: list[str]) -> list[_Item]:
    items: list[_Item] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        header = _HEADER.match(line)
        if header is not None:
            items.append(_Item("header", index, index + 1, header.group(2), header.group(1) == "[["))
            index += 1
            continue
        key = _KEY.match(line)
        if key is not None:
            end = _value_end(lines, index)
            items.append(_Item("key", index, end, key.group(1)))
            index = end
            continue
        items.append(_Item("other", index, index + 1))
        index += 1
    return items


def _table(items: list[_Item], table: str, occurrence: int | None) -> int | None:
    """The position in ``items`` of the table's header; None when it is not there."""

    seen = 0
    for position, item in enumerate(items):
        if item.kind != "header" or item.name != table or item.array != (occurrence is not None):
            continue
        if occurrence is None or seen == occurrence:
            return position
        seen += 1
    return None


def _own(items: list[_Item], header: int) -> list[_Item]:
    """The items of a table up to the next header."""

    own: list[_Item] = []
    for item in items[header + 1 :]:
        if item.kind == "header":
            break
        own.append(item)
    return own


def _lines(text: str) -> list[str]:
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    return lines


def _assignment(key: str, value: object, old: str = "") -> str:
    """``key = value``, with the old line's trailing comment kept in its column."""

    line = f"{key} = {literal(value)}"
    old = old.rstrip("\n")
    comment = _comment_start(old, old.index("=") + 1) if "=" in old else None
    if comment is not None:
        line = (line.ljust(comment) if len(line) < comment else line + "  ") + old[comment:]
    return line + "\n"


def count(text: str, array: str) -> int:
    """How many ``[[array]]`` tables the text has."""

    return sum(1 for item in _scan(_lines(text)) if item.kind == "header" and item.array and item.name == array)


def set_value(text: str, table: str, key: str, value: object, *, occurrence: int | None = None) -> str:
    """Set ``key`` in ``[table]``, or in the ``occurrence``-th ``[[table]]`` (from 0).

    A missing ``[table]`` is added at the end; a missing ``[[table]]`` is an IndexError.
    """

    lines = _lines(text)
    items = _scan(lines)
    header = _table(items, table, occurrence)
    if header is None:
        if occurrence is not None:
            raise IndexError(f"there is no [[{table}]] number {occurrence + 1}")
        return "".join([*lines, "\n", f"[{table}]\n", _assignment(key, value)])
    own = _own(items, header)
    for item in own:
        if item.kind == "key" and item.name == key:
            lines[item.start : item.end] = [_assignment(key, value, lines[item.end - 1])]
            return "".join(lines)
    commented = re.compile(rf"^\s*#\s*{re.escape(key)}\s*=")
    for item in own:
        if _COMMENTED_HEADER.match(lines[item.start]):
            break
        if item.kind == "other" and commented.match(lines[item.start]):
            old = lines[item.start].lstrip()[1:].lstrip()
            lines[item.start] = _assignment(key, value, old)
            return "".join(lines)
    keys = [item for item in own if item.kind == "key"]
    at = keys[-1].end if keys else items[header].end
    lines.insert(at, _assignment(key, value))
    return "".join(lines)


def delete_value(text: str, table: str, key: str, *, occurrence: int | None = None) -> str:
    """Remove ``key`` from the table, so that its default applies; nothing when it is not set."""

    lines = _lines(text)
    items = _scan(lines)
    header = _table(items, table, occurrence)
    if header is None:
        if occurrence is not None:
            raise IndexError(f"there is no [[{table}]] number {occurrence + 1}")
        return "".join(lines)
    for item in _own(items, header):
        if item.kind == "key" and item.name == key:
            del lines[item.start : item.end]
            break
    return "".join(lines)


def _block_items(items: list[_Item], array: str, header: int) -> list[_Item]:
    """An ``[[array]]`` table with its sub-tables (``[array.part]``): up to the next other header."""

    block = [items[header]]
    for item in items[header + 1 :]:
        if item.kind == "header" and not (item.name.startswith(array + ".") and not item.array):
            break
        block.append(item)
    return block


def remove_table(text: str, array: str, occurrence: int) -> str:
    """Remove the ``occurrence``-th ``[[array]]`` table and its sub-tables; comments stay."""

    lines = _lines(text)
    items = _scan(lines)
    header = _table(items, array, occurrence)
    if header is None:
        raise IndexError(f"there is no [[{array}]] number {occurrence + 1}")
    for item in reversed(_block_items(items, array, header)):
        if item.kind != "other":
            del lines[item.start : item.end]
    return "".join(lines)


def add_table(text: str, array: str, values: Mapping[str, object], *, before: str = "") -> str:
    """Add an ``[[array]]`` table after the last one; without any, before ``[before]`` or at the end."""

    lines = _lines(text)
    items = _scan(lines)
    block = [f"[[{array}]]\n", *(_assignment(key, value) for key, value in values.items())]
    headers = [position for position, item in enumerate(items) if item.kind == "header"]
    last = [position for position in headers if items[position].array and items[position].name == array]
    if last:
        at = _block_items(items, array, last[-1])[-1].end
    else:
        target = next((p for p in headers if items[p].name == before and not items[p].array), None) if before else None
        at = items[target].start if target is not None else len(lines)
    while at > 0 and not lines[at - 1].strip():
        at -= 1
    lines[at:at] = ["\n", *block]
    return "".join(lines)
