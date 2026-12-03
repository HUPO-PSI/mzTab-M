# Hitchhiker's guide to mzTab-M 2.1: design

Status: draft for approval, 2026-12-03 (issue #84)

## Intent

mzTab-M is adopted slowly. One reason is that the specification states rules field by field but does not show how a whole dataset becomes a file. The guide fills that gap. It is an authoring and implementation guide that sits next to the specification and is written for three readers:

- **Users** (researchers, data stewards) who need to understand what an mzTab-M file says.
- **Developers** of exporters. They need to know which workflow their tool supports, which profile and fields that implies, and how to encode it correctly the first time.
- **AI agents** that write or check mzTab-M files. They need explicit, checkable rules and complete, valid example lines rather than prose.

Prompted by the discussion in #173 (meaning of `0` vs. `null`, LoD/LoQ, optional columns) and the scope extension proposed in #84.

## Goals

1. A walkthrough of a complete mzTab-M 2.1 file, built from the minimal all-features example (`examples/2.1/pending-validator/manual_null_null_all-features_v2.1.mztab`, from #147). It explains what each section is for, how the sections reference each other, and why each value is encoded the way it is.
2. Diagrams that are **generated as SVG** from the example files by a script in the repository. They are committed and never drawn by hand, and no external service is used.
3. A "choose your profile" page that maps workflows and tool capabilities to the six declarable profiles (`M`, `M+S`, `M+F`, `M+S+F`, `M+F+E`, `M+S+F+E`), using the existing example files as references.
4. An authoring checklist: short, numbered "if your data looks like X, encode it as Y" rules. Each rule links to the normative section of the specification.
5. Correct the outdated user-facing pages, which still describe mzTab 1.0 or 2.0 concepts.
6. Link the developer documentation to the guide, so that tool authors find the use cases.

## Non-goals

- Changing normative rules. The guide explains and links to the specification. Where the specification is silent, for example whitespace around `|` in most list fields (discussed in #175), the guide may recommend a best practice, labelled as a recommendation and not as a requirement.
- Full chapters for every workflow (untargeted LC-MS, targeted with calibration, lipidomics, GC-MS, DIA). This design creates the structure and the profile page. Each workflow chapter is a follow-up, one PR each, reusing the same generator.
- Content for proposals that are still open: the declaration of `0` semantics, LoD/LoQ columns and imputation (#173). The guide describes current rules only. Once #173 is decided, it gets a section.
- An agent skill or a machine-readable rule file. A later `skills/mztabm-authoring` skill could be built from the checklist, but it is not part of this work.

## Anti-goals

- Diagrams or snippets that drift from the example files. If an example changes, the guide must change with it, or CI must fail.
- Restating the specification in other words. Two texts that can disagree are worse than one.
- New build dependencies: no Graphviz, Node packages, Java or external rendering service for the guide.

## Constraints

- Site: Antora, content source `docs/mztabm`, modules `ROOT`, `users`, `developers`, `validation`, `about`. Only `@antora/lunr-extension` is installed, with no diagram extension. Antora cannot include files outside `docs/mztabm`, so content from `examples/` has to be copied or extracted into the module.
- Generated documentation is produced by `./gen-docs.sh` and committed, like the schema reference today. Tests for generators live in `tests/` (`python3 -m unittest discover -s tests`).
- Generator: Python 3, standard library only, like `schema/generate_schema_adoc.py`. Output must be deterministic (stable ordering, no timestamps), so that a CI drift check can compare it byte for byte.
- The all-features example is in `pending-validator/` because jmzTab-m does not yet support all of its features. The guide must say that it is valid 2.1 even though the current validator rejects parts of it.
- Another agent works in this repository in parallel. Work happens in the worktree `mzTab-M-guide` on branch `docs/hitchhikers-guide`.

## Approaches considered (diagrams)

1. **Python script, standard library only, writing SVG directly (chosen by the user).** It reads the `.mztab` example files and draws the diagrams from their content with a simple layered layout (columns of boxes, orthogonal or straight arrows). Diagrams cannot drift from the examples, and nothing needs installing. The cost is writing and maintaining a small layout routine.
2. Graphviz `.dot` sources rendered by a script. Layout is automatic, but it adds a dependency locally and in CI, and the `.dot` sources are written by hand, so they can drift.
3. PlantUML jar on the existing Java. Most of its diagram types use Graphviz for layout anyway, so it adds two dependencies.

The user chose 1 as the most sustainable option.

## Approaches considered (location), decided by the user

Option A: new pages on the docs site under "mzTab-M for Users", linked from "mzTab-M for Developers". This was preferred over a standalone AsciiDoc next to the specification (B) and Markdown outside the site (C).

## Design

### 1. Generator: `docs/tools/generate_guide_assets.py`

A single script with two outputs, both derived from example files.

**a) Snippet partials.** Example lines are selected **by content, not by line number**, so that edits to an example do not break the guide. Each selection names an example file and a filter, for example: all `MTD` lines whose key starts with `sample[`, or the `SMH` header plus the `SML` row with `SML_ID` 1. Each selection is written as an AsciiDoc partial (`docs/mztabm/modules/users/partials/guide/<example>-<name>.adoc`). A partial contains a `[source,tsv]` listing block whose tabs are preserved, and it starts with a comment naming the source file and the regeneration command. The selections are a declarative list at the top of the script. Wide table rows are shown in two forms: the raw line (for copying) and a transposed "column = value" table (for reading). The transposed form is what makes SML, SMF and SME rows readable in the browser.

**b) SVG diagrams** in `docs/mztabm/modules/users/images/guide/`:

| Diagram | Content | Source |
|---|---|---|
| `file-anatomy-<example>.svg` | Sections stacked in file order (COM, MTD, SML, SMF, SME), with line counts and the declared profile | any example |
| `metadata-graph-<example>.svg` | Metadata objects and their references: sample ← assay → ms_run → instrument; study_variable → assays; study_variable_group → study_variables; assay → protocol | MTD lines |
| `table-links-<example>.svg` | SML rows → SMF rows (`SMF_ID_REFS`) → SME rows (`SME_ID_REFS`), with ambiguity codes and `evidence_input_id` groups | table rows |
| `profile-lattice.svg` | The six profiles and their inclusion order, with `M+S+F` marked as discouraged and the two unsupported combinations shown as excluded | the profile list in the script, taken from the specification's profile section |

Layout: fixed columns per object type, rows in index order, straight arrows between box edges. Large real files (for example xcms examples with about 1000 study variables) are summarised: each column shows at most N boxes (default 6) followed by a "… and K more" box. Styling (builder's call after review): a transparent background and a neutral, mid-contrast palette that reads on both the light and the dark site theme. The site has its own light/dark switch (`html.dark-theme`), which an `<img>`-embedded SVG cannot follow, so the diagrams do not depend on `prefers-color-scheme`. Text is real SVG `<text>` (selectable, searchable), and every SVG has a `<title>` and `<desc>` for accessibility. Output is deterministic.

**Integration:** `./gen-docs.sh` gets a `--guide` step, which also runs by default. CI gets a drift check (a step in `ci.yml` before the Antora build): run the generator, then `git diff --exit-code` on its output folders. CI also runs `python3 -m unittest discover -s tests`, which nothing runs today (builder's call). Unit tests in `tests/test_guide_assets.py` cover the line filters, the transposition, the summarising of large columns, determinism (two runs give identical bytes), and that every generated SVG parses as XML.

### 2. Guide pages (users module)

A new navigation group, "Hitchhiker's Guide", in `users/nav.adoc`:

1. `guide/index.adoc`: who the guide is for, how it relates to the specification (the specification is normative, the guide explains it), how to read the examples, and a short section "For AI agents and tool authors" that lists the source files (examples, schema, specification) and states that the checklist rules are the ones to apply.
2. `guide/anatomy.adoc`: the walkthrough of the all-features example, in file order:
   - file basics: UTF-8, tabs, line prefixes, `COM`, the order of sections, blank lines between tables
   - mandatory metadata: version, ID, profile, title and description
   - the experimental design: samples, assays, ms_runs, study variables and groups, protocols; this part uses the metadata graph
   - provenance: instruments, software, publications, contacts, URIs
   - controlled vocabularies and databases: why every CV used must be declared
   - quantification and identification metadata: units, reliability, confidence measures, `colunit-*`
   - SML, SMF and SME, one row at a time, with the transposed tables and the table-links diagram
   - ambiguity: L- vs. D-proline, `SME_ID_REF_ambiguity_code`, `evidence_input_id` and rank
   - missing values: `null` vs. `NaN`, no empty cells, `INF` never; the `0`/`null` question is linked to #173 as an open discussion
   - optional columns: `opt_global_…`, `opt_ms_run[n]_…`, CV-named optional columns and their units
3. `guide/profiles.adoc`: "Which profile does my workflow produce?" A decision table (tool capability → profile → which metadata becomes mandatory), the generated profile lattice, why `M+E` and `M+S+E` are not allowed, and when `M+S+F` is appropriate (see "Decisions" below), and one existing example file per profile with its anatomy diagram.
4. `guide/checklist.adoc`: numbered rules grouped by topic (file, metadata, references, values, tables, optional columns). Each rule is one sentence, ends with a link to the specification section, and has a short "correct / incorrect" example where it helps. Rule IDs are stable (e.g. `G-REF-03`), so that issues, reviews and agents can cite them.
5. `guide/workflows.adoc`: a placeholder that lists the planned workflow chapters and the example each will use, and links to #84 for contributions.

### 3. Corrections to outdated pages

- `users/file-format.adoc`: comments are `COM` lines, not `#`; replace `mzTab-mode`/`mzTab-type` with `mzTab-version`, `mzTab-ID` and `mzTab-profile`; which tables are present depends on the profile; link to the guide.
- `users/getting-started.adoc`: "MTD and SML are mandatory" becomes profile-dependent; link to the guide as the next step.
- `users/examples.adoc`: list the actual example folders (`2.0/`, `2.1/`, `2.1/pending-validator/`) and one example per profile, matching `examples/README.md`.
- `validation/profiles.adoc` (builder's call after review): the page stays about **validator rule sets** (general mapping, MetaboLights mapping, validation profiles such as strict submission checks). The outdated "Summary/Complete mode" text is replaced by a short paragraph saying that the table-set profile is declared in `mzTab-profile`, with links to the specification's profile section and to `guide/profiles.adoc`. The profiles themselves are not described a second time. The identification confidence table on that page is checked against the PSI-MS CV and corrected or removed if it is wrong.
- `users/index.adoc`: add the guide under "Where to Start".

### 4. Developer links

- `developers/index.adoc`: a section "Supporting mzTab-M in your tool" that points to the profile page (which profile does my tool produce), the checklist and the anatomy walkthrough.
- `developers/nav.adoc`: a cross-module entry "Authoring guide" → `users:guide/index.adoc`.

### 5. Writing conventions

- Normative words (MUST, SHOULD) only when quoting the specification, with a link. Otherwise use plain language.
- Every example line is generated from an example file. No hand-typed mzTab lines in the pages, except in "incorrect" counter-examples in the checklist, which are marked as such.
- Field names link to the schema reference anchors (`developers:schema.adoc#…`).

## Decisions from the review

- **`M+S+F` is a declarable profile** (user, 2026-12-03). A file may declare `MTD mzTab-profile M+S+F`. Like `M+S`, it provides no identification evidence. "Discouraged" means it is meant for two cases only: an intermediate file, before the evidence table is added, and a deliberate record of feature finding and alignment that does not record evidence for identification. The guide presents it this way. The specification currently contradicts this ("Five profiles are defined"; the schema's `mzTab-profile` enum lacks `M+S+F`); that is fixed separately in the specification and schema (#177), not in the guide PR.
- **Example files are fixed before the guide, in their own PRs** (user, 2026-12-03). #174: the all-features example uses a bare `|` and has `NaN` for the incalculable standard error (single assay per study variable). #176: the hand-written lipidomics pair uses plain decimals instead of scientific notation. The guide branch is rebased onto `main` once these are merged, and its snippets are generated from the fixed files.
- **Tool exports are not edited by hand.** Output generated by a tool (xcms+MsIO, LDA, MS-DIAL, rikenlipidomics2mztabm) is changed only after consulting the tool's authors. Where the guide shows such a file and it deviates from a rule, the page says so in a note instead of the file being changed.

## What is left to the builder

- Exact SVG geometry, colours (within the site's palette) and the default summarising limit N.
- The exact selection list for snippets and the order of sections within the anatomy page, within the outline above.
- The wording and numbering of the checklist rules, as long as each rule is backed by a specification section.
- Whether the drift check is a separate CI job or a step in the existing Antora job.
