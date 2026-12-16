#!/bin/bash
# Regenerate the generated AsciiDoc documents of the specification and the
# documentation site.
#
# Run this script whenever:
#   - schema/mzTab_2_1-M.json is updated (regenerates the field reference)
#   - specification_documents/mzTab_m_2_0_schema.adoc or the field reference
#     changes (regenerates the v2.0→v2.1 changes document)
#   - an example file used by the authoring guide is updated (regenerates the
#     guide diagrams and snippets, see docs/tools/guide_assets/config.py)
#
# The specification itself (specification_documents/mzTab_format_specification_2_1-M.adoc)
# is not processed: the Antora Collector extension imports it, the generated
# documents it includes and its figures into the documentation site at build
# time (ext.collector in docs/mztabm/antora.yml), so nothing is copied.
#
# Usage:
#   ./gen-docs.sh            # regenerate schema, changes and guide assets
#   ./gen-docs.sh --schema   # regenerate schema field reference only
#   ./gen-docs.sh --changes  # regenerate v2.0→v2.1 changes document only
#   ./gen-docs.sh --guide    # regenerate authoring guide diagrams and snippets only
#   ./gen-docs.sh --help

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

SCHEMA_PY="${SCRIPT_DIR}/schema/generate_schema_adoc.py"
SCHEMA_JSON="${SCRIPT_DIR}/schema/mzTab_2_1-M.json"
# Included by the specification, and by the developers pages schema.adoc and
# changes.adoc as partials.
SCHEMA_OUT="${SCRIPT_DIR}/specification_documents/mzTab_m_2_1_schema.adoc"

CHANGES_PY="${SCRIPT_DIR}/compare_adoc_specs.py"
CHANGES_OLD="${SCRIPT_DIR}/specification_documents/mzTab_m_2_0_schema.adoc"
CHANGES_NEW="${SCHEMA_OUT}"
CHANGES_OUT="${SCRIPT_DIR}/specification_documents/mzTab_m_2_0_to_2_1_changes.adoc"

DO_SCHEMA=true
DO_CHANGES=true
DO_GUIDE=true

GUIDE_PY="${SCRIPT_DIR}/docs/tools/generate_guide_assets.py"
GUIDE_IMG_DIR="${SCRIPT_DIR}/docs/mztabm/modules/users/images/guide"
GUIDE_PARTIALS_DIR="${SCRIPT_DIR}/docs/mztabm/modules/users/partials/guide"

for arg in "$@"; do
  case "$arg" in
    --schema)  DO_SCHEMA=true;  DO_CHANGES=false; DO_GUIDE=false ;;
    --changes) DO_SCHEMA=false; DO_CHANGES=true;  DO_GUIDE=false ;;
    --guide)   DO_SCHEMA=false; DO_CHANGES=false; DO_GUIDE=true  ;;
    --spec)
      echo "--spec is no longer needed: the documentation site imports the specification as is." >&2
      exit 0
      ;;
    --help|-h)
      echo "Usage: $0 [--schema] [--changes] [--guide]"
      echo ""
      echo "Regenerates AsciiDoc documents consumed by the Antora documentation site."
      echo "Run from the repository root after editing the JSON schema or specification."
      echo ""
      echo "Options:"
      echo "  --schema   Regenerate only the JSON schema → AsciiDoc field reference"
      echo "  --changes  Regenerate only the v2.0→v2.1 element comparison document"
      echo "  --guide    Regenerate only the authoring guide diagrams and snippets"
      echo ""
      echo "Output files:"
      echo "  ${SCHEMA_OUT}"
      echo "  ${CHANGES_OUT}"
      echo "  ${GUIDE_IMG_DIR}/*.svg"
      echo "  ${GUIDE_PARTIALS_DIR}/*.adoc"
      exit 0
      ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 1
      ;;
  esac
done

CHANGED=()

# --- Schema partial -----------------------------------------------------------
if [ "${DO_SCHEMA}" = true ]; then
  echo "==> Generating schema AsciiDoc field reference..."
  echo "    Input:  ${SCHEMA_JSON}"
  echo "    Output: ${SCHEMA_OUT}"

  if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is required but not found on PATH." >&2
    exit 1
  fi

  TMPFILE="$(mktemp /tmp/mztabm_schema_XXXXXX.adoc)"
  trap 'rm -f "${TMPFILE}"' EXIT

  python3 "${SCHEMA_PY}" --schema "${SCHEMA_JSON}" --output "${TMPFILE}"

  # The generator emits a standalone document header (= title, :toc:, etc.).
  # The file is included into the specification and the schema page, so strip
  # everything before the first section heading.
  awk '/^== /{found=1} found{print}' "${TMPFILE}" > "${SCHEMA_OUT}"

  echo "    Done."
  CHANGED+=("${SCHEMA_OUT}")
fi

# --- Changes document ---------------------------------------------------------
if [ "${DO_CHANGES}" = true ]; then
  echo "==> Generating v2.0→v2.1 element comparison document..."
  echo "    Old spec: ${CHANGES_OLD}"
  echo "    New spec: ${CHANGES_NEW}"
  echo "    Output:   ${CHANGES_OUT}"

  if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is required but not found on PATH." >&2
    exit 1
  fi

  if [ ! -f "${CHANGES_OLD}" ]; then
    echo "ERROR: old spec not found: ${CHANGES_OLD}" >&2
    exit 1
  fi
  if [ ! -f "${CHANGES_NEW}" ]; then
    echo "ERROR: new spec not found: ${CHANGES_NEW}" >&2
    exit 1
  fi

  python3 "${CHANGES_PY}" \
    --old "${CHANGES_OLD}" \
    --new "${CHANGES_NEW}" \
    --out "${CHANGES_OUT}"

  # The standalone document keeps its header: the specification includes it
  # whole, the changes page from its body tag on.
  echo "    Done."
  CHANGED+=("${CHANGES_OUT}")
fi

# --- Authoring guide assets -----------------------------------------------------
if [ "${DO_GUIDE}" = true ]; then
  echo "==> Generating authoring guide diagrams and snippets..."
  echo "    Output: ${GUIDE_IMG_DIR}"
  echo "    Output: ${GUIDE_PARTIALS_DIR}"

  if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is required but not found on PATH." >&2
    exit 1
  fi

  python3 "${GUIDE_PY}"

  for f in "${GUIDE_IMG_DIR}"/*.svg "${GUIDE_PARTIALS_DIR}"/*.adoc; do
    echo "    ${f}"
  done

  echo "    Done."
  CHANGED+=("${GUIDE_IMG_DIR}" "${GUIDE_PARTIALS_DIR}")
fi

echo ""
echo "==> Complete. Stage and commit the updated files:"
for f in "${CHANGED[@]}"; do
  echo "    git add ${f}"
done
echo "    git commit -m 'docs: regenerate generated documents'"
