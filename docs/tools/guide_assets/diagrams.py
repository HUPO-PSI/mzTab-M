"""SVG diagram builders for the guide: anatomy, design, runs, table links, profiles."""
from __future__ import annotations

import posixpath
from urllib.parse import unquote, urlparse

from .mztab import MzTabFile, param_name, parse_refs
from .svg import Edge, Node, render_layered, render_stack

_TABLE_DATA_PREFIX = {"SML": "SML", "SMF": "SMF", "SME": "SME"}
_UNDEFINED = "(undefined)"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _is_null(value: str | None) -> bool:
    return value is None or value.strip() in ("", "null")


def file_anatomy(f: MzTabFile, name: str) -> str:
    profile = f.profile()
    second = (
        f"mzTab-profile {profile}"
        if profile
        else "no mzTab-profile (inferred by validators)"
    )
    nodes = [Node("heading", (name, second), "heading")]
    prefix_by_number = {ln.number: ln.prefix for ln in f.lines}
    for i, b in enumerate(f.blocks()):
        if b.kind in _TABLE_DATA_PREFIX:
            rows = sum(
                1
                for n in range(b.first, b.last + 1)
                if prefix_by_number.get(n) == b.kind
            )
            label = f"{b.kind} · header + {_plural(rows, 'row')}"
        else:
            label = f"{b.kind} · {_plural(b.count, 'line')}"
        nodes.append(Node(f"block{i}", (label,), b.kind.lower()))
    return render_stack(
        f"{name}: file anatomy",
        f"The line blocks of {name} in file order, with the number of lines in each.",
        nodes,
    )


class _Layer:
    """One column: defined objects in index order, then undefined targets."""

    def __init__(self, label: str):
        self.label = label
        self.defined: list[tuple[str, Node]] = []
        self.defined_keys: set[str] = set()
        self.missing: list[str] = []
        self.missing_keys: set[str] = set()

    def add(self, node: Node) -> bool:
        """Add a defined node; a repeated id keeps the first one."""
        if node.id in self.defined_keys:
            return False
        self.defined_keys.add(node.id)
        self.defined.append((node.id, node))
        return True

    def reference(self, key: str) -> str:
        if key not in self.defined_keys and key not in self.missing_keys:
            self.missing_keys.add(key)
            self.missing.append(key)
        return key

    def nodes(self) -> list[Node]:
        out = [n for _, n in self.defined]
        out += [Node(k, (k, _UNDEFINED), "missing") for k in self.missing]
        return out


def _finish(
    title: str,
    desc: str,
    layers: list[_Layer],
    edges: list[Edge],
    direction: str = "LR",
) -> str:
    kept = [(ly.label, ly.nodes()) for ly in layers if ly.nodes()]
    return render_layered(title, desc, kept, edges, direction=direction)


def _object_layer(f: MzTabFile, base: str, kind: str, label) -> tuple[_Layer, dict]:
    layer = _Layer(base)
    objs = f.indexed(base)
    for i, attrs in objs.items():
        layer.add(Node(f"{base}[{i}]", label(f"{base}[{i}]", attrs), kind))
    return layer, objs


def _name_label(key: str, attrs: dict[str, str]) -> tuple[str, ...]:
    value = attrs.get("", "")
    return (key,) if _is_null(value) else (key, param_name(value))


def _link(edges, src_key, layer: _Layer, refs: list[str]) -> None:
    for ref in refs:
        edges.append(Edge(src_key, layer.reference(ref)))


def design_graph(f: MzTabFile, name: str) -> str:
    groups, g_objs = _object_layer(f, "study_variable_group", "mtd", _name_label)
    svs, sv_objs = _object_layer(f, "study_variable", "mtd", _name_label)
    assays, a_objs = _object_layer(f, "assay", "mtd", _name_label)
    samples, _ = _object_layer(f, "sample", "mtd", _name_label)
    edges: list[Edge] = []
    for i, attrs in g_objs.items():
        _link(edges, f"study_variable_group[{i}]", svs,
              parse_refs(attrs.get("study_variable_refs", "")))
    for i, attrs in sv_objs.items():
        _link(edges, f"study_variable[{i}]", assays,
              parse_refs(attrs.get("assay_refs", "")))
    for i, attrs in a_objs.items():
        _link(edges, f"assay[{i}]", samples,
              parse_refs(attrs.get("sample_ref", "")))
    return _finish(
        f"{name}: experimental design",
        f"How study variable groups, study variables, assays and samples of {name} refer to each other.",
        [groups, svs, assays, samples],
        edges,
    )


def _basename(location: str) -> str:
    if _is_null(location):
        return "location null"
    path = unquote(urlparse(location).path) or location
    return posixpath.basename(path.rstrip("/")) or location


def run_graph(f: MzTabFile, name: str) -> str:
    def assay_label(key: str, attrs: dict[str, str]) -> tuple[str, ...]:
        refs = parse_refs(attrs.get("protocol_refs", ""))
        return (key, "protocols: " + ", ".join(refs)) if refs else (key,)

    def run_label(key: str, attrs: dict[str, str]) -> tuple[str, ...]:
        lines = (key, _basename(attrs.get("location", "")))
        fmt = attrs.get("format")
        return lines + (param_name(fmt),) if not _is_null(fmt) else lines

    def instrument_label(key: str, attrs: dict[str, str]) -> tuple[str, ...]:
        value = attrs.get("name")
        return (key, param_name(value)) if not _is_null(value) else (key,)

    assays, a_objs = _object_layer(f, "assay", "mtd", assay_label)
    runs, r_objs = _object_layer(f, "ms_run", "mtd", run_label)
    instruments, _ = _object_layer(f, "instrument", "mtd", instrument_label)
    edges: list[Edge] = []
    for i, attrs in a_objs.items():
        _link(edges, f"assay[{i}]", runs, parse_refs(attrs.get("ms_run_ref", "")))
    for i, attrs in r_objs.items():
        _link(edges, f"ms_run[{i}]", instruments,
              parse_refs(attrs.get("instrument_ref", "")))
    return _finish(
        f"{name}: assays, files and instruments",
        f"Which MS run file and instrument each assay of {name} uses.",
        [assays, runs, instruments],
        edges,
    )


def _rows(f: MzTabFile, kind: str) -> list[dict[str, str]]:
    header, rows = f.table(kind)
    out = []
    for row in rows:
        cells = {h: (row[i] if i < len(row) else "") for i, h in enumerate(header)}
        out.append(cells)
    return out


def table_links(f: MzTabFile, name: str) -> str:
    sml, smf, sme = _Layer("SML"), _Layer("SMF"), _Layer("SME")
    sml_rows: list[tuple[str, dict[str, str]]] = []
    smf_rows: list[tuple[str, dict[str, str]]] = []
    for r in _rows(f, "SML"):
        rid = r.get("SML_ID", "").strip()
        key = f"SML {rid}"
        if not rid:
            continue
        names = r.get("chemical_name", "")
        if sml.add(Node(key, (key, names.replace("|", " | ")), "sml")):
            sml_rows.append((key, r))
    for r in _rows(f, "SMF"):
        rid = r.get("SMF_ID", "").strip()
        key = f"SMF {rid}"
        if not rid:
            continue
        adduct = r.get("adduct_ion", "")
        if adduct.strip() == "null":
            adduct = "adduct null"
        lines = [key, adduct, f"m/z {r.get('exp_mass_to_charge', '')}"]
        code = r.get("SME_ID_REF_ambiguity_code")
        if not _is_null(code):
            lines.append(f"ambiguity code {code}")
        if smf.add(Node(key, tuple(lines), "smf")):
            smf_rows.append((key, r))
    for r in _rows(f, "SME"):
        rid = r.get("SME_ID", "").strip()
        key = f"SME {rid}"
        if not rid:
            continue
        sme.add(Node(key, (
            key,
            r.get("chemical_name", ""),
            f"input {r.get('evidence_input_id', '')} · rank {r.get('rank', '')}",
        ), "sme"))
    edges: list[Edge] = []
    for key, r in sml_rows:
        _link(edges, key, smf,
              [f"SMF {x}" for x in parse_refs(r.get("SMF_ID_REFS", ""))])
    for key, r in smf_rows:
        _link(edges, key, sme,
              [f"SME {x}" for x in parse_refs(r.get("SME_ID_REFS", ""))])
    return _finish(
        f"{name}: links between table rows",
        f"How small molecule summary rows of {name} point to feature rows and those to evidence rows.",
        [sml, smf, sme],
        edges,
    )


def profile_lattice() -> str:
    def p(pid: str, kind: str = "profile", extra: str | None = None) -> Node:
        return Node(pid, (pid, extra) if extra else (pid,), kind)

    layers = [
        ("", [p("M")]),
        ("", [p("M+S"), p("M+F"), p("M+E", "excluded", "not allowed")]),
        ("", [p("M+S+F", "discouraged", "discouraged"), p("M+F+E"),
              p("M+S+E", "excluded", "not allowed")]),
        ("", [p("M+S+F+E")]),
    ]
    pairs = [("M", "M+S"), ("M", "M+F"), ("M+S", "M+S+F"), ("M+F", "M+S+F"),
             ("M+F", "M+F+E"), ("M+S+F", "M+S+F+E"), ("M+F+E", "M+S+F+E")]
    return render_layered(
        "mzTab-M profiles",
        "The mzTab-M profiles as a lattice: each profile adds tables to the one below it. "
        "Two combinations are excluded, and M+S+F is allowed but discouraged.",
        layers,
        [Edge(a, b) for a, b in pairs],
        direction="BT",
    )
