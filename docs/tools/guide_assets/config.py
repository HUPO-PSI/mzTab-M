"""Examples, diagrams and snippet selections for the guide asset generator."""
from __future__ import annotations

from .snippets import Selection

EXAMPLES: dict[str, str] = {
    "all-features": "examples/2.1/pending-validator/manual_null_null_all-features_v2.1.mztab",
    "mtd-only": "examples/2.1/manual_null_MTD-only.mztab",
    "lipidcompass": "examples/2.1/lipidcompass-script_226ea96_MTD_SML_LCS-00001-01_v2.1.mztab",
    "xcms-mtbls1820": "examples/2.1/xcms+MsIO_0.0.11_MTBLS1820_onlySMF_v2.1.mztab",
    "lipidomics": "examples/2.1/manual_null_null_lipidomics_v2.1.mztab",
}

DIAGRAMS: list[tuple[str, str]] = [
    ("all-features", "anatomy"),
    ("all-features", "design"),
    ("all-features", "runs"),
    ("all-features", "table-links"),
    ("mtd-only", "anatomy"),
    ("lipidcompass", "anatomy"),
    ("xcms-mtbls1820", "anatomy"),
    ("lipidomics", "anatomy"),
    ("lipidomics", "table-links"),
]

IMAGES_DIR = "docs/mztabm/modules/users/images/guide"
PARTIALS_DIR = "docs/mztabm/modules/users/partials/guide"

_AF = "all-features"


def _mtd(name: str, *keys: str) -> Selection:
    return Selection(name, _AF, mtd_keys=keys)


def _row(name: str, table: str, *ids: str) -> Selection:
    return Selection(name, _AF, table=table, ids=ids)


SELECTIONS: list[Selection] = [
    _mtd("basics", "mzTab-version", "mzTab-ID", "mzTab-profile", "title", "description"),
    _mtd("samples", r"sample\[\d+\].*"),
    _mtd("assays", r"assay\[\d+\].*"),
    _mtd("study-variables", r"study_variable(_group)?\[\d+\].*"),
    _mtd("protocols", r"sample_processing\[\d+\]", r"protocol\[\d+\].*"),
    _mtd("runs", r"instrument\[\d+\].*", r"ms_run\[\d+\].*"),
    _mtd("provenance", r"software\[\d+\].*", r"publication\[\d+\]", r"contact\[\d+\].*",
         r"uri\[\d+\]", r"external_study_uri\[\d+\]", r"custom\[\d+\]"),
    _mtd("vocabularies", r"cv\[1\]-.*", r"database\[\d+\].*"),
    _mtd("quantification", "quantification_method",
         "small_molecule(_feature)?-quantification_unit",
         "small_molecule-identification_reliability",
         r"id_confidence_measure\[\d+\]", "colunit-.*"),
    _row("sml-1", "SML", "1"),
    _row("smf-1", "SMF", "1"),
    _row("smf-2", "SMF", "2"),
    _row("sme-1", "SME", "1"),
    _row("sme-2", "SME", "2"),
    _row("sme-both", "SME", "1", "2"),
]
