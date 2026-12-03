"""Tests for the guide asset generator package (docs/tools/guide_assets).

Run from the repository root:
    python3 -m unittest tests.test_guide_assets -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "docs" / "tools"))

from guide_assets import mztab  # noqa: E402

ALL_FEATURES = (
    ROOT / "examples" / "2.1" / "pending-validator"
    / "manual_null_null_all-features_v2.1.mztab"
)


class MzTabReaderTest(unittest.TestCase):
    def test_reads_all_features_example(self):
        f = mztab.read_mztab(ALL_FEATURES)
        self.assertEqual(f.profile(), "M+S+F+E")
        self.assertEqual(f.mtd()["mzTab-version"], "2.1.0-M")
        self.assertEqual(len(f.table("SME")[1]), 2)
        self.assertEqual(f.indexed("assay")[2]["ms_run_ref"], "ms_run[2]")

    def test_blocks_merge_headers_and_comments(self):
        f = mztab.read_mztab(ALL_FEATURES)
        blocks = f.blocks()
        self.assertEqual([b.kind for b in blocks][:4], ["COM", "MTD", "COM", "SML"])
        self.assertEqual(blocks[3].count, 2)

    def test_crlf_bom_and_trailing_blank_lines(self):
        text = "﻿MTD\tmzTab-version\t2.1.0-M\r\nMTD\tmzTab-profile\tM\r\n\r\n\r\n"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.mztab"
            p.write_bytes(text.encode("utf-8"))
            f = mztab.read_mztab(p)
        self.assertEqual(f.profile(), "M")
        self.assertEqual(len(f.lines), 2)
        self.assertEqual(f.lines[0].cells, ("MTD", "mzTab-version", "2.1.0-M"))

    def test_parse_refs(self):
        self.assertEqual(mztab.parse_refs("assay[1]| assay[2]"), ["assay[1]", "assay[2]"])
        self.assertEqual(mztab.parse_refs("null"), [])
        self.assertEqual(mztab.parse_refs(""), [])

    def test_param_name(self):
        self.assertEqual(mztab.param_name("[MS, MS:1001911, Q Exactive, ]"), "Q Exactive")
        self.assertEqual(
            mztab.param_name("[, , extraction solvent, [CHEBI, CHEBI:17790, methanol, ]]"),
            "extraction solvent",
        )
        self.assertEqual(mztab.param_name("plain"), "plain")


if __name__ == "__main__":
    unittest.main()
