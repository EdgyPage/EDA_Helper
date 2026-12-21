# 12: Splitting report.py and report_describe.py

Type: task
Status: resolved
Blocked by: 09, 10, 11

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes: after the
Report consolidation, `report.py` (1,086 lines) and `report_describe.py` (674) are still
larger than the largest `report_explore_*` sibling. Split each along its section dividers,
once 09, 10 and 11 have settled what they hold.

- Split at the existing section dividers. Keep tightly coupled sections together where they
  share inputs and helpers. List each new module in `tools/toolbox_registry.py` with what
  it may import. Names follow `docs/agents/standards.md`.
- A pure move: no behavior or wording changes.

## Files

- `eda_helper/report.py`, `report_describe.py` and the sibling modules extracted from them.
  Keep assembly in the two original modules. Separate reading step results and Lineage,
  rendering claims and Proposals, and rendering evidence from assembling the page. Group
  Describe's sections by the Topics they serve. Give each moved function one home and
  update its callers directly. Reuse an existing sibling where it already owns the job.
- `tools/toolbox_registry.py` and the one-place table in `docs/agents/standards.md`.
- Imports and references at the actual callers, including the Report tests and tools.
  Preserve the offline page contract, public notebook API and existing checks.
- `tests/repo/test_standard.py` or the existing module-size check's file, solely to remove
  the two exceptions once the modules pass the same bound as their peers. This ticket.

## Done when

- Neither file is the largest of its siblings, and the registry and standards table name the
  new modules.
- The byte check passes.

## Comments

- Maintainer. The size check is in `tests/repo/test_toolbox_registry.py`.
  Remove only these two exceptions and put both files under the existing
  size test. Check the actual sizes of the extracted files too. Preserve
  the exception for the publication history. Existing behavioural tests
  and the seven-Workflow byte check cover a pure move.
- Keep the Report's shared links and anchors together with its page shell.
  In particular `ReportLinks`, `guide_link` and `predictor_link` stay there.
  This also leaves `report_explore_cards.py` with 35. Ticket 12 owns the
  changes to `test_report_explore.py` and the Toolbox registry. Ticket 35
  owns the kernel SVM, its Model card, its guide and `test_model_cards.py`.
  If a caller in 35's files needs changing, tell the maintainer before
  changing it. Keep the module structure acyclic without re-exports.
  Update tests and tools that name a source location to point to its new
  home, preserving their checks. Update existing standards rows in place
  and list new recurring tasks in Comments.
- Tests. In `test_toolbox_registry.py`, both
  `test_each_split_report_module_keeps_its_siblings_size` and
  `test_no_report_module_passes_its_siblings_size_without_a_reason` failed
  as expected. At `59a903d`, `report.py` (1,109 lines) and `report_describe.py`
  (847) exceeded the largest eligible sibling, `report_explore_grid.py` (564).
  Only `report_history.py` keeps its exception.
- Implementation. Kept the page shell, links and anchors in `report.py`
  (429 lines) and Topic assembly in `report_describe.py` (123). New modules
  span 60 to 364 lines. All eight size cases, 49 checks of affected
  references and Ruff passed. The registry found no cycles or layer breaks.
- Suite fix. The near run's only failure was Describe's D45 check. Restored
  `_principal_findings` to `report_describe.py` and kept the two pair helpers
  in `report_describe_relationships.py` for the overview and the section to
  share. The unchanged D45 check, three Describe findings cases and both
  registry import checks passed. Ruff and `git diff --check` passed.
- Spec and Standards. The private-name check caught both imports from
  `report_describe_relationships`. Its `leading_pairs` and `pair_findings`
  now serve both callers directly. Describe still chooses its overview in
  `_principal_findings`. No notebook name changed.
- Spec. The wording and link checks now cover every module that received
  code from `report.py`, including the existing Claims, Explore and Periods
  modules. The full modules passed without exemptions or wording edits.
- Spec and Standards. Updated the existing rows in `docs/agents/standards.md`
  in place. The rows below record the other recurring tasks for the release
  check.
- Standards. Removed the planning references from Describe's explanation
  of its Principal findings and the limit on pairs. Describe's
  `artifacts_with_prefix` reads a literal prefix. Explore still requires
  the exact id or a hyphen after it, so the two lookups remain separate.
- Standards. Made the defaults for Test ledger ids and a figure's table
  explicit. Only a missing or empty table needs building. The library now
  appends the Citation chips to the opening counts with an f-string.
- Standards. Describe and Explore use the same collapsed table. Both
  Explore callers give `how_computed` their tables in order. The Report
  test now gives it the example table too. Prepare cards use the Report's
  check for a missing or stale Decision. The same check in `run.py` is
  for ticket 66 to share at a lower layer.
- Review checks. All 77 focused cases passed, including the example
  Reports for Describe, Prepare and Explore. Ruff and both staged and
  unstaged `git diff --check` passed.
- The [beginner reader](../reports/12-beginner-reader.md) paused at
  “exposure” in `report_results.py`. The module summary now explains
  that an earlier Report may have shown findings from held-out rows.
  No notebook or Report wording changed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| A Report's exposure by Clean dataset and Target | `report_results.exposure_scopes` (0.5's 12) |
| The steps' Claims, Proposals and Test ledger entries in order | `report_results.claims_of`, `report_results.proposals_of`, `report_results.ledger_entries_of` (0.5's 12) |
| The Decision on a Proposal in the Run file | `report_results.decision_of` (0.5's 12) |
| Whether a Proposal still needs a Decision in a Report | `report_results.is_open` (0.5's 12) |
| A Claim on a page, alone or in a list | `report_statements.claim_html`, `report_statements.claims_html` (0.5's 12) |
| A Claim's numbers and its checked assumptions | `report_statements.claim_numbers`, `report_statements.assumptions_html` (0.5's 12) |
| A Proposal with its evidence and Decision | `report_statements.proposal_html` (0.5's 12) |
| A Run file value as text in a Proposal or Decision | `report_statements.value_text` (0.5's 12) |
| The Test ledger id for a tested Effects table row | `report_figures.effect_ledger_id_of` (0.5's 12) |
| The graphs a run requests and notices for those it could not draw | `report_figures.requested_graphs` (0.5's 12) |
| Checking and registering a drawing by graph id | `report_figures.register_drawing` (0.5's 12) |
| Adding a graph to the Data packet | `report_figures.add_packet_figure` (0.5's 12) |
| A graph's preview with its data and file links | `report_figures.figure_preview` (0.5's 12) |
| A table Artifact with its caption and Data packet link | `report_figures.artifact_table_html` (0.5's 12) |
| A table Artifact collapsed under its title | `report_figures.collapsed_table` (0.5's 12) |
| Explore's tables under “How this was computed” | `report_explore_shared.how_computed` (0.5's 12) |
| A Describe section with its key and heading | `report_describe_shared.part_of` (0.5's 12) |
| The name of the Clean dataset Describe read | `report_describe_shared.clean_dataset_of` (0.5's 12) |
| A Describe step's Artifacts whose ids start with a literal prefix | `report_describe_shared.artifacts_with_prefix` (0.5's 12) |
| The levels Describe shows and names | `report_describe_distributions._levels_shown` (0.5's 12) |
| The strongest pairs eligible to lead Describe and their Principal findings | `report_describe_relationships.leading_pairs`, `report_describe_relationships.pair_findings` (0.5's 12) |
| Describe's drift reading in the opening and Data stability | `report_describe_process.drift_read_html` (0.5's 12) |

## Answer

`885890b` kept the page shell, links and anchors in `report.py` and the
overview and Topic assembly in `report_describe.py`. `a7a20ac` shared the
rendering of collapsed tables and the check for a Proposal that still
needs a Decision. The registry lists the seven new modules. The standards
table points to the moved functions and Comments record the new rows.

At `a7a20ac`, `report.py` has 429 lines and `report_describe.py` has 131.
The seven new modules range from 60 to 357 lines. All nine fit under the
564 lines of `report_explore_grid.py`. Only `report_history.py` keeps its
size exception.

### Checks

The near run had 7,642 passes, three skips and one failure in Describe's
D45 check. After the fix, all six cases including that check passed.
The review fixes passed 47 and 77 cases, and all seven wording cases
passed. The standard run passed 10,227 tests with seven skips. No walk
or whole Workflow changed. Comments answer both reviews and the
[beginner reader's finding](../reports/12-beginner-reader.md).

### Byte check

The [first comparison](../../byte-check/59a903d-a7a20ac-first.md) found
one extra space after the size notice on line 87 of Forecast's
`overview.html`. The check replaces the displayed size but leaves its
padding. `finish_overview` reserves 32 characters for the number and
the spaces together. The original numbers were not recorded. Ticket 68
reproduces the difference separately with the publisher using `0.125`
and 27 spaces versus `0.1251` and 26.

The [repeat comparison](../../byte-check/59a903d-a7a20ac.md) of the same
commits, `59a903d` and `a7a20ac`, passed [D08](../decisions.md#d08---the-byte-check-is-the-gate).
All 1,930 files across the seven Workflows matched after removal of
per-run noise. An observer recorded the number and padding before the
unchanged comparison ran. They totalled 32 characters in every overview
on both sides. Forecast showed `0.7363` and 26 spaces on both sides.
Ticket 12 changed no comparison rule and used no rounding tolerance.
