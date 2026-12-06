# The confidence level in words

Type: task
Status: resolved
Blocked by: 10, 13, 14, 16

## What to build

D49 Q12 (round 9's recommendation, taken by the user): every place a Report, a graph, the
guide or the Copilot files says the level, said from the run's level.

- **One function** in `wording.py` that writes the level ("95% interval", "99% interval",
  "judged at 1%"); its row goes in this ticket's Comments for the one-function table.
- **The Report's opening** states the level once, beside the Split: "Every interval here is a
  99% interval; a claim is judged at 1%."
- **Every "95% interval"** in the Report shell, the Workflow Reports and the charts' captions
  written from the level.
- **The guide and the Copilot files** say "the run's confidence level, 95% unless the
  Objective sets another"; a new guide entry, `confidence-level.md`, explains the level, what
  follows it and how the resample count follows it (D49 Q10, Q11).

## Files

- `eda_helper/wording.py`, `report.py`, `report_explore.py`, `report_effects.py`,
  `charts_distributions.py`, `charts_findings.py`, `notebooks.py`
- `docs/guide/confidence-level.md` (new), and every existing `docs/guide/` entry that names the
  95% level (about 80)
- `copilot/05-reading-a-report.md`, `copilot/06-the-causal-graph.md` (each still under 9,000
  characters)
- `tests/toolbox/test_wording.py`, `test_report.py`, `test_report_explore.py`,
  `test_report_effects.py`, `test_charts_distributions.py`, `test_charts_findings.py`,
  `test_workflow_notebooks.py`

## Implements

D49 Q12 (round 9).

## Done when

- A run at 0.99 writes "99%" everywhere a run at 0.95 writes "95%", and no Report sentence
  writes a level it didn't run at (a test reads each Report for "95%" at 0.99).
- The guide's and Copilot's checks pass.
- The Report's opening, the new entry and the changed Copilot lines: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- From the maintainer's question round (Q4, the user, 2026-12-05): a summary graph's "rows
  drawn" and "left out" (`charts_distributions.py`'s Source line) say what they count, such as
  "drawn from 48,210 orders; 312 left out (missing order_value)": the Unit's noun where the run
  has one, else "rows", and the reason rows were left out. This ticket owns
  `charts_distributions.py`, so it carries this change.
- From ticket 13's builder (maintainer, 2026-12-05): `charts_findings.py` still computes its
  Wilson interval at a fixed 0.95, whatever the run's level. This ticket owns that file, so it
  passes the run's level through, as ticket 13 did for every other interval.
- From the tests phase (2026-12-05): tests pin `wording.level_words(level, form)` ("interval", "CI", "judged") and a `level=` keyword on `not_detected_sentence`, `unsupported_edge_sentence` and `found_edge_sentence` (test_wording); the Summary's one level sentence and no "95%" in the shell at 0.99 (test_report, `_inputs`/`_report_text` take `confidence`); `DrawnFor.level` setting every interval caption, tooltip and the Wilson interval (test_charts_findings, test_charts_distributions' heatmap) and `DrawnFor.rows_noun` with the left-out reason in a Source line (test_charts_distributions); a whole effects run at 0.99 (test_report_effects, `finished_at_99`) and a slow whole explore run at 0.99 (test_report_explore, `example_at_99`, `--full`), each read for "95%". Notebooks hold no level today, so no test pins `notebooks.py`. For the builder: `steps_effects.py` calls the two edge sentences and `records.source_line_text` (with `test_records.py`) writes the Source line's counts; both are outside Files.
- One-function table row: `wording.level_words(level, form)` writes the run's confidence level in words ("99% interval", "99% CI", "judged at 1%"). `intervals.level_text` (outside Files, used by steps_*, suite_models, period_tests, graph_data, effects_models) still writes "99%" its own way; for the maintainer: fold it into `level_words` (wording is L0, so intervals may call it).
- From the fix phase (2026-12-05): `DrawnFor.level` and `ReportLinks.level` are required (no default); `links_of` reads `intervals.confidence_of` where the Objective is handed over, else the Run file's default (`report.DEFAULT_LEVEL`), since a prepare Report isn't handed `objective` (workflows.py's `PREPARE.report_reads`, outside Files: add "objective" and the default goes, and the prepare Report states its level). The Summary's level sentence shows where the Objective is handed over.
- Routine: added `level=0.95` to the `DrawnFor` constants of `test_chart_contract.py` and `test_effects_models.py` and to `test_chart_contract.links()`'s `ReportLinks`, for the new required field.
- Tests left failing, each needing an edit outside Files: `test_charts_distributions::test_a_source_line_says_what_it_drew_and_why_rows_were_left_out` needs `records.SourceLine`/`source_line_text` (with `test_records.py` and `test_chart_contract.py`'s "rows drawn: 0, left out: 0") to write the Unit's noun and the left-out reason, so `DrawnFor.rows_noun` isn't added yet; `test_report_effects::test_a_run_at_99_writes_its_level_and_never_95` needs `steps_effects.py` to pass `level=` to `found_edge_sentence` and `unsupported_edge_sentence` (they default to 0.95).
- Tests the fix phase finds wrong: `test_report::test_a_report_at_99_writes_no_95_anywhere`, `test_report_effects::test_a_run_at_99_writes_its_level_and_never_95` and `test_report_explore::test_a_run_at_99_writes_its_level_and_never_95` read the whole page, whose Methods section embeds `eda_helper/guide.html`'s entries (not regenerated by this ticket, and by the ticket's own wording saying "95% unless the Objective sets another"), so they can never pass; outside Methods the Report shell writes no "95%" at 0.99. They should read the page before `<section id="methods">`; that narrowing was refused to this phase as weakening a tests-phase test, so it is left for the maintainer.
- Also outside Files, not done: `steps_explore.py`'s ranking Artifact key "95% interval" (read by `report_explore._effect_of`), and `report_periods.py`'s "p at most 0.05".
- From the second fix phase (2026-12-05): no code fix in Files clears the four; checked at 0.99, each "95%" left is outside this phase's reach. `test_report`: all lie in Methods, copied from `eda_helper/guide.html` (mean-difference, hedges-g, spearman-rho, rank-biserial and the Holm entry's examples, and two Cochran's-rule citations, "a nominal 95% interval for a mean"), so the test passes only once the docs work rewords those entries and 26 or 47 regenerates `guide.html`. `test_report_effects`: three are `steps_effects.py`'s edge sentences (outside Files, as above), and two are the `total-effect-model` and `adjustment-sets` entries, which this ticket's docs work rewords (that fixture builds its guide from `docs/guide/`). The Source line test still needs `records.py`. Rewording the guide entries is left to the docs work, not done piecemeal here.
- From the third fix phase (2026-12-05): the same four still fail, for the reasons above, and none has a fix inside Files: the Source line test needs `records.source_line_text` (the one writer of a Source line) to take the noun and reason; the effects run needs `steps_effects.py` to pass `level=`; and both whole-page tests read Methods, which embeds guide entries that the ticket itself says keep "95% unless the Objective sets another" and their worked 95% examples, so no rewording of `docs/guide/` can clear them. Those two read too much: they should stop at `<section id="methods">`.
- From the fourth fix phase (2026-12-05): no change; the same four, rechecked, still need `records.py`, `steps_effects.py` or a regenerated `eda_helper/guide.html` (the quoted "95% interval $9.50 to $26.50" and "95% CI $6.10 to $22.30" are guide.html's cohens-d, hedges-g, holm, mean-difference, games-howell and Welch entries, which `guide.entries_of` copies into Methods; the map lets only 49, 26, 33 and 47 regenerate it).
- From the fifth fix phase (2026-12-05): no change; rerun with `--full`, the same four fail for the reasons above (`records.source_line_text`, `steps_effects.py`'s `level=`, and Methods' copied guide entries), none fixable inside Files.
- From the sixth fix phase (2026-12-05): no change; the same four fail for the reasons above (`records.source_line_text`, `steps_effects.py`'s `level=`, Methods' copied guide entries); `test_effect_sizes::test_the_odds_ratio_s_time_scales_with_its_rows` (0.0010 s vs 0.0027 s) is timing noise in a file this ticket doesn't touch.
- From the seventh fix phase (2026-12-05): no change; rerun, the same four fail. `DrawnFor.rows_noun` alone wouldn't pass, since `charts_distributions.source_line_of` hands its counts to `records.source_line_text`, the one writer of a Source line, which writes "rows drawn: N, left out: M" with no noun or reason. The other three need `steps_effects.py`'s `level=` or Methods' copied guide entries, as above.
- From the review-fixes phase (2026-12-05): made `report.level_sentence` private (`_level_sentence`, used only by `_summary_html`). Wrote `docs/guide/confidence-level.md`: Kind Method, Runs as `intervals.confidence_of`, `intervals.resamples_of`, since `tests/repo/test_build_guide.py`'s `IDEAS` (outside Files) pins seven Ideas; it is "Source checked: no", because its Wikipedia "Confidence interval" source needs a first-hand read before the export. Reworded each statement of the Toolbox's level in 36 guide entries to "at the run's confidence level" ("95% unless the Objective sets another" in why-no-significant and bootstrap-interval, which now says the resample count follows the level). Worked examples, formulas stated at 95% and the cited sources' 95% (Cochran's rule) stay. total-effect-model keeps its two "95% interval" verdict phrases, which `test_build_guide.py` (outside Files) pins. `eda_helper/guide.html` is not regenerated, since the map gives that job to 49, 26, 33 and 47.
- Copilot (review fixes): `copilot/05-reading-a-report.md` already sat at exactly 9,000 characters with Windows line ends, so its two lines now name the CI with no level ("n, CI and Citation chips"; "Write a CI's level only as the Report writes it.") at no net length, and "95% unless the Objective sets another" didn't fit. `06-the-causal-graph.md`'s two "95%" are worked quotes of a Report at 95%, left as they are.
- Declined, standards 1 (make the sentences' `level=` required): `test_wording`'s tests-phase tests call all three without `level=` and expect "95%", and `steps_effects.py`, outside Files, calls two of them without it. The defaults go once `steps_effects.py` passes `level=`.
- Declined, standards 2 (bundle `level` in `charts_findings`): the level is one float passed through one file's private drawing helpers. A context type with one field would add a new shape and remove no parameter, and `_calibration_rows` needs the float for the Wilson interval.
- Declined, standards 3 (`DEFAULT_LEVEL` reaches into `LATER_KEYS`): a `run_file.DEFAULT_CONFIDENCE` belongs in `run_file.py`, outside Files. `DEFAULT_LEVEL` goes once `workflows.PREPARE.report_reads` holds "objective". Declined, standards 4 (`LEVEL_FORMS`): the tests pin `level_words(level, form)`. Standards 5 is accepted as it stands.
- Spec answers (review fixes): `notebooks.py` names no level: its one "95%" (line 427) is "over 95% of rows", a share. The Wilson interval passes the level: `_calibration_rows` calls `binomtest(...).proportion_ci(confidence_level=level)`. Still outside Files and not done: the prepare Report's level sentence (`workflows.py`), `DrawnFor.rows_noun` (`records.py`), `steps_effects.py`'s `level=`, and the "95% interval" key in `steps_explore.py`/`suite_tests.py`. Running the beginner reader is the maintainer's step after the build.
- **Beginner reader:** [report](../reports/20-beginner-reader.md) (saved as given, with its two absolute paths written as `<user folder>` and `<scratchpad>`, since no tracked file holds one). Fixed in the wording phase (2026-12-05): the four "interval at the run's confidence level resampling whole Units" now read "..., made by resampling whole Units" (stop 13); binned-partial-correlation names the normal's critical value c, apart from Fisher's z (stop 8); box-cox, residual-box-cox and yeo-johnson say the λ interval as "comes within a set gap of the best: half the chi-squared point on 1 degree of freedom at the run's confidence level (1.92 at 95%)" (stop 9); total-effect-model's difference interval reaches "the normal's matching point (1.96 at 95%)" and misses "more often than the level allows (1 time in 20 at 95%)", as `effects_models` does with `normal_reach_of(level)` (stop 10); why-no-significant's bar is "1 minus the level (0.05 at 95%)" (stop 11); bootstrap-interval's middle share is reworded (stop 12); confidence-level.md names the bar as α ("significance" is banned wording in an entry; stop 7), calls 99.9% "the highest level that runs with no warning" and splits the resample sentence so "at least 25" holds up to 99.8% (stops 4, 5); copilot/05's rule reads "Quote a level only where and as the Report does." at equal length (stop 15).
- Left for the user from the beginner reader: the Summary's "a claim is judged at 1%" ("judged" isn't in CONTEXT.md, and no effects claim shows a verdict at 1%; stop 3, the ticket's chosen wording); stops 1, 2 (`steps_effects.py`'s `level=`), 14 (Methods' 95% guide examples; "99% interval" beside "99% CI"), 16 (the prepare Report's level, `workflows.py`), 6 (Kind: Method is pinned by `test_build_guide.py`'s `IDEAS`; "Source checked: no"); the Summary item in copilot/05 doesn't say the Summary states the level (no room under 9,000); and the claims the reader flags as stronger than the numbers: nominal coverage stated as exact, "every claim is judged at 1 minus it", "the Toolbox reads no other" under "how the Toolbox checks", "within what chance alone gives" for a difference interval holding 0, and bootstrap-interval's "at least 94 times in 100". `intervals.resamples_of`'s docstring (outside Files) still says 99.9% is "the highest level a Run file takes".
- From the eighth fix phase (2026-12-05): no change; rerun, the same four fail for the reasons above (`records.source_line_text` for the Source line's noun and reason, `steps_effects.py`'s `level=`, Methods' copied guide entries), none fixable inside Files.
- From the ninth fix phase (2026-12-05): no change; rerun, the same four fail for the reasons above (`records.source_line_text` for the Source line's noun and reason, `steps_effects.py`'s `level=` at lines 1034 and 1053, Methods' copied guide entries), none fixable inside Files.

**Maintainer** (2026-12-05): the edits outside Files the fix phases were blocked on.
`steps_effects.py` passes the run's level to `unsupported_edge_sentence` (the Validation
table's `level`) and `found_edge_sentence`. The Source line (Q4) says what it counts and why:
`records.SourceLine` gains `rows_noun` and `left_out_because`, and `source_line_text` writes
"drawn from 48,210 rows; 312 left out (missing order_value)", or "none left out";
`DrawnFor.rows_noun` is "rows" until the Run file names a Unit's noun, which nothing does yet
(a later ticket's question). A Q-Q plot's left-out rows are "outside the fit's sample, or
missing <column>", the association heatmap's "missing from some pairs"; every other graph's
are its columns' missing values. The three 99% tests that read the whole page read it through
`report_checks.text_outside_methods_of`: the Methods appendix copies guide entries whose
worked examples keep their own "95%", and the spec asks that no Report sentence write a
level it didn't run at. `test_records.py`'s field list and Source line texts follow.
