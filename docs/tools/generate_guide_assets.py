#!/usr/bin/env python3
"""Generate the committed assets (SVG diagrams, AsciiDoc snippets) of the mzTab-M authoring guide.

Usage:
    python3 docs/tools/generate_guide_assets.py           # write all outputs
    python3 docs/tools/generate_guide_assets.py --check   # report drift, write nothing
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guide_assets import config, diagrams, snippets  # noqa: E402
from guide_assets.mztab import read_mztab  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

_BUILDERS = {
    "anatomy": diagrams.file_anatomy,
    "design": diagrams.design_graph,
    "runs": diagrams.run_graph,
    "table-links": diagrams.table_links,
}


def build_outputs(root: Path) -> dict[str, str]:
    root = Path(root)
    files = {slug: read_mztab(root / rel) for slug, rel in config.EXAMPLES.items()}
    outputs: dict[str, str] = {}
    for slug, diagram in config.DIAGRAMS:
        name = Path(config.EXAMPLES[slug]).name
        outputs[f"{config.IMAGES_DIR}/{slug}-{diagram}.svg"] = _BUILDERS[diagram](files[slug], name)
    outputs[f"{config.IMAGES_DIR}/profile-lattice.svg"] = diagrams.profile_lattice()
    for sel in config.SELECTIONS:
        f = files[sel.example]
        source = config.EXAMPLES[sel.example]
        lines = snippets.select_lines(f, sel)
        outputs[f"{config.PARTIALS_DIR}/{sel.example}-{sel.name}.adoc"] = (
            snippets.render_listing(lines, source))
        if sel.table is not None and len(sel.ids) == 1:
            header, row = lines[0], lines[1]
            outputs[f"{config.PARTIALS_DIR}/{sel.example}-{sel.name}-columns.adoc"] = (
                snippets.render_columns(list(header.cells[1:]), list(row.cells[1:]), source))
    return outputs


def _existing(root: Path) -> list[str]:
    found: list[str] = []
    for folder in (config.IMAGES_DIR, config.PARTIALS_DIR):
        base = root / folder
        if base.is_dir():
            for path in sorted(base.iterdir()):
                if path.is_file() and path.suffix in (".svg", ".adoc"):
                    found.append(f"{folder}/{path.name}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="report missing, changed and stale files; write nothing")
    parser.add_argument("--root", type=Path, default=REPO_ROOT,
                        help="repository root (default: this repository)")
    args = parser.parse_args(argv)
    root = args.root
    outputs = build_outputs(root)
    stale = [p for p in _existing(root) if p not in outputs]

    if args.check:
        problems: list[str] = []
        for rel, content in outputs.items():
            path = root / rel
            if not path.is_file():
                problems.append(f"missing: {rel}")
            elif path.read_bytes() != content.encode("utf-8"):
                problems.append(f"changed: {rel}")
        problems.extend(f"stale: {rel}" for rel in stale)
        for line in problems:
            print(line)
        if problems:
            print("Run ./gen-docs.sh --guide and commit the result.")
            return 1
        return 0

    for rel, content in outputs.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    for rel in stale:
        (root / rel).unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
