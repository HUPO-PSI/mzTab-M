"""Checks for the hand-written guide pages (docs/mztabm/modules/users/pages/guide).

Run from the repository root:
    python3 -m unittest tests.test_guide_pages -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULES = ROOT / "docs" / "mztabm" / "modules"
GUIDE_PAGES = MODULES / "users" / "pages" / "guide"
GUIDE_PARTIALS = MODULES / "users" / "partials" / "guide"
GUIDE_IMAGES = MODULES / "users" / "images" / "guide"
USERS_NAV = MODULES / "users" / "nav.adoc"
# The site imports these from specification_documents/ (Antora Collector).
SPEC_SOURCE = ROOT / "specification_documents" / "mzTab_format_specification_2_1-M.adoc"
SCHEMA_SOURCE = ROOT / "specification_documents" / "mzTab_m_2_1_schema.adoc"

# Section anchors of the anatomy page that other guide pages link to, in page order.
ANATOMY_ANCHORS = [
    "file-basics",
    "mandatory-metadata",
    "experimental-design",
    "provenance",
    "vocabularies",
    "quantification-metadata",
    "tables",
    "ambiguity",
    "missing-values",
    "optional-columns",
]

# Line prefixes of mzTab lines; a page line starting with one of them followed by a
# tab is a hand-typed mzTab line.
MZTAB_PREFIXES = ("MTD", "SMH", "SML", "SFH", "SMF", "SEH", "SME", "COM")

INCLUDE_RE = re.compile(r"^include::partial\$guide/([^\[]+)\[")
IMAGE_RE = re.compile(r"image::?guide/([^\[]+)\[")
# An image macro with a quoted alt text: name of the SVG and the alt text.
IMAGE_ALT_RE = re.compile(r'image::?guide/([^\[]+\.svg)\["([^"]*)"')
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
XREF_RE = re.compile(r"xref:developers:(specification|schema)\.adoc#([^\[]+)\[")
# Antora resolves `xref:guide/x.adoc` from the module's pages root and `xref:./x.adoc`
# from the current page's folder; both name a page in the guide folder here.
GUIDE_XREF_RE = re.compile(r"xref:(?:users:guide/|guide/|\./)([^#\[]+\.adoc)(?:#([^\[]*))?\[")
DELIMITER_RE = re.compile(r"^(-{4,}|\.{4,}|={4,}|\*{4,}|_{4,}|\+{4,}|\|===+|--)\s*$")
INCORRECT_TITLE_RE = re.compile(r"^\.Incorrect\b")
ATTRIBUTE_LINE_RE = re.compile(r"^\[[^\]]*\]\s*$")
# Stable checklist rule IDs, e.g. G-VAL-01.
CHECKLIST_ID_RE = r"^G-(FILE|MTD|REF|VAL|TAB|OPT)-\d{2}$"


def guide_pages():
    """Return the guide pages; fail if there are none."""
    pages = sorted(GUIDE_PAGES.glob("*.adoc")) if GUIDE_PAGES.is_dir() else []
    if not pages:
        raise AssertionError(f"no guide pages found in {GUIDE_PAGES}")
    return pages


def svg_text(path):
    """Return the text content of an SVG file (title, desc and labels)."""
    from xml.etree import ElementTree
    return " ".join(ElementTree.parse(path).getroot().itertext())


def has_anchor(text, anchor):
    """True if `text` defines `[[anchor]]` or `[[anchor,...]]`."""
    return re.search(r"\[\[" + re.escape(anchor) + r"[\],]", text) is not None


def handwritten_mztab_lines(text):
    """Return (line number, line) of hand-typed mzTab lines in an AsciiDoc page.

    A line counts if it starts with an mzTab line prefix and a tab. Lines inside a
    delimited block whose title line starts with `.Incorrect` are allowed: they are
    counter-examples. `include::` lines are never counted.
    """
    found = []
    pending_incorrect = False  # an `.Incorrect` title was seen; no block yet
    open_delimiter = None  # delimiter of the block we are inside, if any
    exempt = False  # the open block is an `.Incorrect` block
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.rstrip()
        if open_delimiter is not None:
            if stripped == open_delimiter:
                open_delimiter, exempt = None, False
                continue
        else:
            if INCORRECT_TITLE_RE.match(stripped):
                pending_incorrect = True
                continue
            if DELIMITER_RE.match(stripped):
                open_delimiter, exempt = stripped, pending_incorrect
                pending_incorrect = False
                continue
            if pending_incorrect and not ATTRIBUTE_LINE_RE.match(stripped):
                pending_incorrect = False
        if line.startswith("include::") or exempt:
            continue
        if any(line.startswith(prefix + "\t") for prefix in MZTAB_PREFIXES):
            found.append((number, line))
    return found


class GuidePagesExistTest(unittest.TestCase):
    def test_index_and_anatomy_exist(self):
        names = [p.name for p in guide_pages()]
        self.assertIn("index.adoc", names)
        self.assertIn("anatomy.adoc", names)

    def test_anatomy_anchors_in_order(self):
        text = (GUIDE_PAGES / "anatomy.adoc").read_text(encoding="utf-8")
        positions = []
        for anchor in ANATOMY_ANCHORS:
            match = re.search(r"^\[\[" + re.escape(anchor) + r"\]\]$", text, re.M)
            self.assertIsNotNone(match, f"anatomy.adoc lacks [[{anchor}]]")
            positions.append(match.start())
        self.assertEqual(positions, sorted(positions), "anatomy anchors out of order")

    def test_nav_lists_guide_pages(self):
        nav = USERS_NAV.read_text(encoding="utf-8")
        self.assertIn("xref:guide/index.adoc[", nav)
        positions = []
        for name in ("anatomy", "profiles", "checklist", "workflows"):
            entry = f"** xref:guide/{name}.adoc["
            self.assertIn(entry, nav)
            positions.append(nav.index(entry))
        self.assertEqual(positions, sorted(positions), "guide nav entries out of order")

    def test_profiles_page_has_decision_table_anchor(self):
        text = (GUIDE_PAGES / "profiles.adoc").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^\[\[decision-table\]\]\n== ")


class ChecklistTest(unittest.TestCase):
    def test_checklist_rules(self):
        """Rule anchors are well-formed and unique, and every rule cites its source."""
        path = GUIDE_PAGES / "checklist.adoc"
        self.assertTrue(path.is_file(), f"missing {path}")
        text = path.read_text(encoding="utf-8")
        anchors = list(re.finditer(r"^\[\[(G-[^\],]*)[\],]", text, re.M))
        ids = [match.group(1) for match in anchors]
        for rule_id in ids:
            self.assertRegex(rule_id, CHECKLIST_ID_RE, f"malformed rule ID {rule_id}")
        duplicates = sorted({rule_id for rule_id in ids if ids.count(rule_id) > 1})
        self.assertEqual(duplicates, [], "duplicate rule IDs")
        self.assertGreaterEqual(len(ids), 25, "fewer than 25 rules")
        targets = sorted(set(re.findall(r"<<(G-[^,>]+)", text)) - set(ids))
        self.assertEqual(targets, [], "links to undefined rule IDs")
        ends = [match.start() for match in anchors[1:]] + [len(text)]
        for match, end in zip(anchors, ends):
            rule = text[match.start():end]
            self.assertRegex(
                rule,
                r"xref:developers:(specification|schema)\.adoc#",
                f"{match.group(1)} cites no specification or schema section",
            )


class GuidePageReferencesTest(unittest.TestCase):
    def test_includes_exist(self):
        for page in guide_pages():
            for line in page.read_text(encoding="utf-8").splitlines():
                match = INCLUDE_RE.match(line)
                if match:
                    target = GUIDE_PARTIALS / match.group(1)
                    self.assertTrue(
                        target.is_file(), f"{page.name}: missing partial {target.name}"
                    )

    def test_images_exist(self):
        for page in guide_pages():
            for name in IMAGE_RE.findall(page.read_text(encoding="utf-8")):
                target = GUIDE_IMAGES / name
                self.assertTrue(
                    target.is_file(), f"{page.name}: missing image {target.name}"
                )

    def test_image_alt_numbers_match_diagram(self):
        """Every number in a hand-written alt text appears in the generated SVG."""
        checked = 0
        for page in guide_pages():
            for name, alt in IMAGE_ALT_RE.findall(page.read_text(encoding="utf-8")):
                in_svg = set(NUMBER_RE.findall(svg_text(GUIDE_IMAGES / name)))
                for number in NUMBER_RE.findall(alt):
                    self.assertIn(
                        number, in_svg,
                        f"{page.name}: alt text of {name} has {number}, the diagram does not",
                    )
                checked += 1
        self.assertGreater(checked, 0, "no image alt texts found")

    def test_spec_and_schema_anchors_exist(self):
        sources = {
            "specification": SPEC_SOURCE.read_text(encoding="utf-8"),
            "schema": SCHEMA_SOURCE.read_text(encoding="utf-8"),
        }
        for page in guide_pages():
            for which, anchor in XREF_RE.findall(page.read_text(encoding="utf-8")):
                self.assertTrue(
                    has_anchor(sources[which], anchor),
                    f"{page.name}: no [[{anchor}]] in the {which} source",
                )

    def test_guide_xrefs_resolve(self):
        """xrefs between guide pages name an existing page and anchor."""
        texts = {p.name: p.read_text(encoding="utf-8") for p in guide_pages()}
        for name, text in texts.items():
            for line in text.splitlines():
                if line.startswith("//"):
                    continue
                for target, anchor in GUIDE_XREF_RE.findall(line):
                    self.assertIn(target, texts, f"{name}: xref to missing {target}")
                    if anchor:
                        self.assertTrue(
                            has_anchor(texts[target], anchor),
                            f"{name}: no [[{anchor}]] in {target}",
                        )

    def test_no_handwritten_mztab_lines(self):
        for page in guide_pages():
            found = handwritten_mztab_lines(page.read_text(encoding="utf-8"))
            self.assertEqual(found, [], f"{page.name}: hand-typed mzTab lines")


class HandwrittenLineScannerTest(unittest.TestCase):
    def test_flags_tabbed_mztab_line(self):
        text = "Some text.\n\n[source,tsv]\n----\nMTD\tmzTab-version\t2.1.0-M\n----\n"
        self.assertEqual(handwritten_mztab_lines(text), [(5, "MTD\tmzTab-version\t2.1.0-M")])

    def test_flags_line_outside_blocks(self):
        self.assertEqual(handwritten_mztab_lines("SME\t1\t1\n"), [(1, "SME\t1\t1")])

    def test_ignores_space_separated_and_prose(self):
        text = "MTD lines carry metadata.\nSML rows summarise.\n"
        self.assertEqual(handwritten_mztab_lines(text), [])

    def test_incorrect_block_is_exempt(self):
        text = (
            ".Incorrect\n[source,tsv]\n----\nSML\t1\t\t\n----\n\n"
            "[source,tsv]\n----\nSML\t1\tnull\n----\n"
        )
        self.assertEqual(handwritten_mztab_lines(text), [(9, "SML\t1\tnull")])

    def test_incorrect_title_must_directly_precede_block(self):
        text = ".Incorrect\nA paragraph in between.\n\n----\nSMF\t1\n----\n"
        self.assertEqual(handwritten_mztab_lines(text), [(5, "SMF\t1")])

    def test_include_lines_are_not_counted(self):
        text = "include::partial$guide/all-features-basics.adoc[]\n"
        self.assertEqual(handwritten_mztab_lines(text), [])


if __name__ == "__main__":
    unittest.main()
