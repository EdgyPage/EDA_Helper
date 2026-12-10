# Copilot files 05 and 06

Type: task
Status: resolved
Blocked by: 31, 33, 39, G16

## What to build

Reading 0.3's Reports taught, as G16 lays it out, tasks written before each file is tuned.

- **05, reading a Report**: the search's path and the leaderboard with the plain fit;
  interactions and their Segment column; permutation importance, model curves and learning
  curves; conformal coverage; decisions from error costs; unusual rows and drift; the Markov
  blanket and the Gaussian graphical model; a p-value written last, after the interval and n.
- **06, the Causal graph**: the data's blanket beside the drawn graph's, and "what if" inside
  "If the drawn graph is right".
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/05-reading-a-report.md`, `copilot/06-the-causal-graph.md`
- `tools/copilot_tasks/05-reading-a-report.toml`, `tools/copilot_tasks/06-the-causal-graph.toml`

## Implements

D25 Q7, Q8; D26 Q7, Q8; D32 Q13 to Q15; D33 Q18; D34 Q22; D31 Q10 to Q12; D21 Q5, Q7, Q8;
D47 Q11; G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).
- **Tests phase**: `tests/repo/test_copilot_files.py`'s 0.3 block (`test_reading_a_report_teaches_each_part_0_3_adds`, `..._has_a_rule_writing_the_p_value_last`, `test_the_causal_graph_puts_the_data_s_blanket_beside_the_drawn_graph_s`, `..._words_what_if_inside_if_the_drawn_graph_is_right`, `..._name_no_planning_record`, `test_two_to_four_new_tasks_in_each_file_s_set_some_held_out`, and the two new-task tests) test the seam of the files' text and their task sets (`copilot_eval.tasks_from_text`), against the Toolbox's own Artifact ids (`SEARCH_PATH`, `LEADERBOARD_PREFIX`, `BLANKETS_ID`, `WHAT_IF_ID` and the rest); a part of 05 passes by any one of its ids or words. New tasks are those numbered after T0509 and T0605; 2 to 4 per file (G16), a held-out one among them.
- **Implement phase**: 05 gains "explore's model and data parts" (each 0.3 part by its Artifact id), R13 (a p-value last, after the estimate, interval and n), R14 (importance, curves, blanket as what a model or the data lean on; coverage and thresholds) and P10; 06 gains R14 (`record:markov-blankets`, "In both" / "Only in the graph" / "Only in the data"), R15 (`table:what-if` from `effects.what_if`, inside "If the drawn graph is right") and P8, P9. Choices left open: to fit 9,000 characters (CRLF), both files drop their Always section (A1 into C5, A2 into R1 in 05 and R8 in 06), 05's Words table becomes a paragraph and W1 (summary) goes, leaving W1 certainty and a shorter W2 Lead; 06 drops its opening's second sentence. Tasks T0510 (dev) to T0512 (held-out) and T0606 (dev), T0607 (held-out). Left for the maintainer, outside Files: `docs/copilot-eval.md`'s counts (107 tasks; 05 12, 06 7), and the tests phase's p-value test (`tests/repo/test_copilot_files.py:506`), whose `\b` were written as U+0008 characters, so it never matches and the code audit flags it.
- **Fix phase**: `tests/repo/test_copilot_files.py:506` (tests phase) had two U+0008 characters where its regex meant `\b`; restored to `r"\bn\b"`, the test's intent, not loosened. `docs/copilot-eval.md`'s counts (102 to 107 tasks; 05 9 to 12, 06 5 to 7) stay for the maintainer: outside Files and not a routine edit.
- **Review fixes**: 05 step 3 now reads "write it by the row's rules and any worked pattern", so rows without a worked pattern (P1, P10) follow their rules; 06 R15 now describes the "What if" row, then says to quote it inside "If the drawn graph is right and complete"; 06 R11 reflowed.
  - Declined: a worked pattern for 0.3's parts in 05, splitting 05's R14 and a Words table again. 05 is at 8,995 of 9,000 characters with CRLF, so none fits. R14 is two sentences, each one instruction, and the Words paragraph keeps each "instead of" beside the banned word.
  - Declined (tests phase's file, outside Files, for the maintainer): in `tests/repo/test_copilot_files.py`, the planning-record test for 05 and 06 does not duplicate an every-file check; `PLANNING_RECORD` runs only on 12. It could join that test's parametrize. `flat_text` could be named `flat_text_of`. `TASKS_BEFORE_0_3` and `int(task.id[-2:])` hard-code each file's last 0.2 task, so a 0.4 task would count as 0.3's. The p-value regex and the `":" in name` id filter are a wording-bound and a partial check.
- **Wording phase**: the beginner reader's report is [reports/43-beginner-reader.md](../reports/43-beginner-reader.md) (its worktree path written relative to the repo, since no tracked file may hold an absolute path). Fixed within the 9,000-character limit: 05's Artifact term (most ids add a Target or dataset name, left off below), the heading "Model and data parts" (it holds describe's model too), "the settings search's path", "prediction intervals", "nor-mal for data", R13 "last in a claim", R14 (the blanket is what data lean on); 06 R14 "children's other parents" and "Adding a column", R15 (`table:what-if-<version>-<Target>`, "sets a Node's value", the row already opens "If the drawn graph is right and complete", or its warning); T0607's id is the real `table:what-if-causal-graph-2-delivery_days`; T0606's reply says weather "is not in your drawn graph's blanket", not "no place near it". Left for the user (each needs room the files lack, or changes a claim): defining PSI, adversarial validation, the Markov blanket (05 and 06) and the Gaussian graphical model; the What-if interval's narrow meaning in R15; `table:search-gain` in 05 (T0510); a model-card example id; the costs' source; "signif-icance" and "pro-ven" dropped from Words; 05 R9 and 06 Words saying "right" for "right and complete"; R6's "consistent with any value in it" and the Lead term's "may not be measured"; the 0.1.0 headings (the version is the user's).
- 2026-12-10, the maintainer's finish: merged dev (42's files 08 and 02) in; `docs/copilot-eval.md` counts 113 tasks (05: 12, 06: 7). tests/repo passes (1,542).
