"""Minimal mzTab-M reader for the guide asset generator (standard library only)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_BLOCK_KIND = {
    "COM": "COM",
    "MTD": "MTD",
    "SMH": "SML",
    "SML": "SML",
    "SFH": "SMF",
    "SMF": "SMF",
    "SEH": "SME",
    "SME": "SME",
}
_HEADER_PREFIX = {"SML": "SMH", "SMF": "SFH", "SME": "SEH"}


@dataclass(frozen=True)
class Line:
    number: int
    prefix: str
    cells: tuple[str, ...]


@dataclass(frozen=True)
class Block:
    kind: str
    first: int
    last: int
    count: int


@dataclass(frozen=True)
class MzTabFile:
    path: Path
    lines: tuple[Line, ...]

    def mtd_lines(self) -> list[Line]:
        return [ln for ln in self.lines if ln.prefix == "MTD"]

    def mtd(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for ln in self.mtd_lines():
            if len(ln.cells) >= 2:
                result[ln.cells[1]] = ln.cells[2] if len(ln.cells) > 2 else ""
        return result

    def profile(self) -> str | None:
        return self.mtd().get("mzTab-profile")

    def table(self, kind: str) -> tuple[list[str], list[list[str]]]:
        header_prefix = _HEADER_PREFIX[kind]
        header: list[str] = []
        rows: list[list[str]] = []
        for ln in self.lines:
            if ln.prefix == header_prefix:
                header = list(ln.cells)
            elif ln.prefix == kind:
                rows.append(list(ln.cells))
        return header, rows

    def blocks(self) -> list[Block]:
        result: list[Block] = []
        for ln in self.lines:
            kind = _BLOCK_KIND.get(ln.prefix, ln.prefix)
            if result and result[-1].kind == kind:
                prev = result[-1]
                result[-1] = Block(kind, prev.first, ln.number, prev.count + 1)
            else:
                result.append(Block(kind, ln.number, ln.number, 1))
        return result

    def indexed(self, base: str) -> dict[int, dict[str, str]]:
        pattern = re.compile(r"^" + re.escape(base) + r"\[(\d+)\](?:-(.+))?$")
        found: dict[int, dict[str, str]] = {}
        for key, value in self.mtd().items():
            m = pattern.match(key)
            if m:
                found.setdefault(int(m.group(1)), {})[m.group(2) or ""] = value
        return {i: found[i] for i in sorted(found)}


def read_mztab(path: Path) -> MzTabFile:
    text = Path(path).read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    lines: list[Line] = []
    for number, raw in enumerate(text.split("\n"), start=1):
        raw = raw.rstrip("\r")
        if not raw.strip():
            continue
        cells = tuple(raw.split("\t"))
        lines.append(Line(number, cells[0], cells))
    return MzTabFile(Path(path), tuple(lines))


def parse_refs(value: str) -> list[str]:
    value = value.strip()
    if not value or value == "null":
        return []
    return [item.strip() for item in value.split("|")]


def _split_top_level(inner: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    for ch in inner:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    parts.append("".join(current).strip())
    return parts


def param_name(value: str) -> str:
    stripped = value.strip()
    if not (stripped.startswith("[") and stripped.endswith("]")):
        return value
    parts = _split_top_level(stripped[1:-1])
    if len(parts) < 3:
        return value
    return parts[2]
