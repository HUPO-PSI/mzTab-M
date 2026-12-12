#!/usr/bin/env bash
# Select the validation jobs of a workflow that a change needs: a job runs if
# one of the changed files matches its glob pattern. A change to a file named
# in ALWAYS (the workflow, this script, the validation script, a skip list, a
# mapping file) selects every job, and so does a run that is not a push or a
# pull request (workflow_dispatch, workflow_call from the release workflow)
# or whose base cannot be compared.
#
# Usage: select-validation-jobs.sh
#
# Environment:
#   MATRIX  JSON array of the jobs, each with at least "name" and "pattern".
#   ALWAYS  Space-separated paths or glob patterns; a change to one of them
#           selects every job.
#   BASE    Commit to compare HEAD with: the pull request's base, or the
#           commit before a push. Empty, or all zeros (a new branch), selects
#           every job.
#   HEAD    Commit to compare (default: HEAD).
#
# Output (to $GITHUB_OUTPUT, else stdout):
#   matrix={"include":[...]}  the selected jobs
#   any=true|false            whether any job was selected
set -euo pipefail

MATRIX="${MATRIX:?MATRIX must be set}"
ALWAYS="${ALWAYS:-}"
BASE="${BASE:-}"
HEAD="${HEAD:-HEAD}"
OUT="${GITHUB_OUTPUT:-/dev/stdout}"
SUMMARY="${GITHUB_STEP_SUMMARY:-/dev/null}"

emit() {
  local selected="$1" reason="$2" count
  count=$(jq 'length' <<< "$selected")
  {
    echo "matrix=$(jq -c '{include: .}' <<< "$selected")"
    if [ "$count" -gt 0 ]; then echo "any=true"; else echo "any=false"; fi
  } >> "$OUT"
  {
    echo "### Validation jobs"
    echo
    echo "${reason}"
    echo
    if [ "$count" -gt 0 ]; then
      jq -r '.[] | "- \(.name) (`\(.pattern)`)"' <<< "$selected"
    else
      echo "No example file these jobs validate was changed; nothing to validate."
    fi
  } >> "$SUMMARY"
  echo "${reason} Selected: $(jq -r '[.[].name] | join(", ")' <<< "$selected")"
}

if [ -z "$BASE" ] || [[ "$BASE" =~ ^0+$ ]] || ! git cat-file -e "${BASE}^{commit}" 2>/dev/null; then
  emit "$MATRIX" "No base to compare with (event, new branch or unknown commit): all jobs run."
  exit 0
fi

CHANGED=()
while IFS= read -r file; do
  [ -n "$file" ] && CHANGED+=("$file")
done < <(git diff --name-only "$BASE" "$HEAD")

# A glob pattern matches across directories here ("*" also matches "/").
matches() {
  local pattern="$1" file
  for file in ${CHANGED[@]+"${CHANGED[@]}"}; do
    # shellcheck disable=SC2053 # the pattern is meant to be a glob
    [[ "$file" == $pattern ]] && return 0
  done
  return 1
}

# Split ALWAYS on whitespace without expanding its patterns against the checkout.
set -f
read -r -a ALWAYS_PATTERNS <<< "$ALWAYS"
set +f
for pattern in ${ALWAYS_PATTERNS[@]+"${ALWAYS_PATTERNS[@]}"}; do
  if matches "$pattern"; then
    emit "$MATRIX" "\`${pattern}\` changed: all jobs run."
    exit 0
  fi
done

SELECTED='[]'
while IFS= read -r job; do
  pattern=$(jq -r '.pattern' <<< "$job")
  if matches "$pattern"; then
    SELECTED=$(jq -c --argjson job "$job" '. + [$job]' <<< "$SELECTED")
  fi
done < <(jq -c '.[]' <<< "$MATRIX")

emit "$SELECTED" "Jobs whose example files changed between ${BASE:0:7} and $(git rev-parse --short "$HEAD"):"
