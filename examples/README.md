# mzTab-M example files

Filename format: `software_version_databaseID.mztab` (e.g. `msdial_5console_zenodo14263441.mztab`).

Example files are split by the spec version they target, so each is validated
against the matching jmzTab-m validator in CI:

- **`2.0/`** — files that conform to mzTab-M **2.0.0**. Validated by
  [`validate-mztab-stable.yml`](../.github/workflows/validate-mztab-stable.yml)
  with the released jmzTab-m CLI **1.0.9**, structurally and semantically
  (controlled vocabulary terms, with the CLI's built-in 2.0 mapping file).
  These must validate cleanly. Files that are known not to validate yet are
  listed, with the issue or pull request that fixes them, in
  [`2.0/known-invalid.txt`](2.0/known-invalid.txt); the checks skip them with
  a notice.
  `validate-mztab-snapshot.yml` additionally validates them with the 2.1
  validator, to check backward compatibility; errors there fail the
  `mzTab-M 2.1 validation` check too.
- **`2.1/`** — files that use mzTab-M **2.1** features (e.g. nullable SMF
  `charge`, `study_variable_group`, `mzTab-profile`). Validated by
  [`validate-mztab-snapshot.yml`](../.github/workflows/validate-mztab-snapshot.yml)
  with the native jmzTab-m validator from the
  [`dev-latest`](https://github.com/lifs-tools/jmzTab-m/releases/tag/dev-latest)
  pre-release (currently **2.1.0-SNAPSHOT**), structurally and semantically
  with [`schema/mzTab_2_1-M_mapping.xml`](../schema/mzTab_2_1-M_mapping.xml).
  Terms are looked up in the vocabulary releases a file declares
  (`cv[n]-version`); a release that cannot be downloaded is a warning, and the
  nearest newer or the latest release is used instead. Validation errors fail
  a file, and the required `mzTab-M 2.1 validation` check. Warnings are
  annotated and counted by the optional `mzTab-M 2.1 warnings` check: when it
  fails, a pull request is still mergeable but marked as unstable ("Some checks
  were not successful"). It does not count `Warn-2056`, the advisory for the
  tolerated `M+S+F` profile, nor, for the 2.0 files, `Warn-2072`, which says
  that they are validated by the 2.1 rules. Files known not to validate yet are
  listed in [`2.1/known-invalid.txt`](2.1/known-invalid.txt).

Each workflow validates only what a change touches: a validation job runs when
one of the example files it validates changes, and all of them run when the
workflow, the validation scripts, a `known-invalid.txt` list or (for 2.1) the
mapping file changes, as well as on manual and release runs. When nothing
relevant changed, the jobs are skipped and the required checks
(`mzTab-M 2.0 validation`, `mzTab-M 2.1 validation`) pass.

- **`2.1/pending-validator/`** — valid mzTab-M 2.1 files that use features the
  jmzTab-m validator does not support yet. They are not validated in CI and move
  to `2.1/` once the validator supports them.

A file belongs in `2.1/` only if it genuinely requires 2.1 features; anything
that still validates under 2.0.0 stays in `2.0/`.

### Validating locally

[`validate.sh`](../validate.sh) in the repository root downloads the same
validators as CI (cached in `build/validator/`) and applies the same rules,
including the semantic validation (vocabulary releases are cached in
`build/cv/`; some are hundreds of MB, `--no-semantic` skips it):

```bash
./validate.sh                                 # all examples, stable + snapshot, like CI
./validate.sh my_file.mztab other.json        # own files, snapshot validator
./validate.sh -v stable examples/2.0/LDA*     # own files, stable validator
./validate.sh --help                          # all options
```

The stable validator needs Java. The snapshot validator is a native binary on
macOS (Apple silicon), Linux (x86_64) and Windows (x86_64), and falls back to the
CLI jar (needs Java) elsewhere.

### Files used by the authoring guide

The diagrams and snippets of the authoring guide
(`docs/mztabm/modules/users/pages/guide/`) are generated from the example files
listed in [`docs/tools/guide_assets/config.py`](../docs/tools/guide_assets/config.py).
After changing one of them, run `./gen-docs.sh --guide` in the repository root
and commit the regenerated files; CI fails otherwise.

### `mzTab-profile` examples

The following files demonstrate the `mzTab-profile` metadata field (one per
profile):

- `manual_null_MTD-only.mztab` — profile `M` (metadata only).
- `lipidcompass-script_226ea96_MTD_SML_LCS-00001-01_v2.1.mztab` — profile `M+S`
  (summary only).
- `xcms+MsIO_0.0.11_MTBLS1820_onlySMF_v2.1.mztab` — profile `M+F` (features only,
  no synthetic summary row).
- `manual_null_null_lipidomics_v2.1.mztab` — profile `M+F+E` (features + evidence,
  no summary).
