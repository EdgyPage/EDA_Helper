# Beginner reader: ticket 52, each step's sizes

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, but for its local paths, written here as `<worktree>` and `<scratchpad>`.

Beginner-reader pass on build ticket 52 (each step's sizes). Worktree: `<worktree>` (`.claude/worktrees/b52`), diff against e877db0.

## How I saw the Run summaries
The worktree can't run a Workflow as it stands. `run_plan.add_result` crashes on the dict field, `run.py` doesn't pass `step_sizes=`, and describe's steps don't read `inputs`. The ticket leaves all three to the maintainer. I patched them in memory only (a `python -` heredoc, no repo file touched) and ran prepare, explore, periods and describe on the example Study, with `intervals.RESAMPLES=20` to save time.
- Output: `<scratchpad>/b52study` (each run folder has `report.html` and `packet/table/run-summary.csv`, or `run-record.json` for describe).
- describe stops at "The describe Report isn't in this version of the Toolbox yet", so I read its lines from `run-record.json`.
- I did not run effects (it needs the staffing prepare and a Causal graph).
- No line in any run reads "not known".

## Stops

1. **No-script Cleaning step still shows work.** prepare Report, Run summary line: "Run each Raw data source's Cleaning script | all | sitting 1 | … | 0 | 0 | 50,183 × 14 | O(n·c), n = 50,183, c = 14 | 0.7026 million". Source: `eda_helper/steps_prepare.py` cleaning_scripts, `if len(scripts) == 0: return StepResult(sizes=sizes)`.
   - I expected a step that ran no script to show no work. Instead it shows 0.70 million operations in 0 seconds.
   - The Report's own advice (report.py:947, "Read the operations beside the seconds: a step that took long for few operations was slow for its size") then gives nonsense.
   - CONTEXT.md:307 says the Run summary is "the work it did", which I looked up.
   - The same pattern shows on "Propose each column's type" (0.005 s, 0.70 million) and the "Propose which values mean missing…" line (0.003 s, 0.70 million).
   - Cost: stuck.

2. **describe stubs show billions of operations.** describe's run record: "associations 0.007 … O(p²·n_tv·log n_tv) + O(p²·B·n_tv) + O(p²·B·k²) over every pair, p = 25, n_tv = 40,455, B = 2,000, k = 150 | 79080702843.7". Collinearity: q = 87, 1.2 billion. row_groups: 0.2 billion. Source: `steps_describe.py` "Each gives the sizes of the columns it describes … so the Run summary counts its stated work."
   - Each step's docstring says "Finds nothing yet", yet its line counts 79 billion operations.
   - "k = 150" isn't capped, although q is capped "at most `MOST_LEVELS`". I had to reread why one is capped and the other isn't.
   - Cost: reread, then stuck on whether the number means anything.

3. **explore's p_m doesn't match its definition.** explore Report, distributions, order_value: "targets = 1, p_m = 9". segments_and_leads on the same Target shows "p_m = 4". The size list says "p_m: measures among those Predictors or columns".
   - order_value's 7 Predictors hold 4 measures, so I expected 4.
   - I had to read `_distributions_of`: `measures` counts the Target and each transform's partner column.
   - The formula is already "2·targets·p_m × (…)", and I read that 2 as "before and after its transform", so the partner columns may be counted twice.
   - Cost: stuck (needed the code).

4. **Export line shows the wrong column count.** prepare Report: "Export the Clean dataset | … | 50,183 × 14 | O(n·c), n = 50,183, c = 14". explore's lines on the same clean-orders-1 show "50,183 × 25".
   - The caption ("The rows and columns are those of the dataset the piece read: its Clean dataset, or in prepare its Raw data") explains 14 as the Raw data's columns.
   - But the export writes 25 columns, so its O(n·c) uses c = 14 and counts low. That is the "silently low" the ticket rules out. Source: `steps_prepare.py` clean_dataset_export, `sizes={"n": len(split.part), "c": len(decided)}`.
   - Cost: reread.

5. **Three week counts for one date column.** Same order_date: explore distributions "W = 84", periods "W = 104", describe weekly_charts "W = 105". The definition reads "W: time steps of a time table: weeks, or days where the Run file asks for days".
   - I can guess 84 is Training+Validation only (n_tv). I can't explain 104 against 105.
   - Cost: reread.

6. **S drops from 149 to 17 between steps.** explore segments_and_leads for order_value: "S = 149", "segment_rows = 54,855" (n_v = 11,540). confirmation for order_value: "S = 17". The definition reads "S: Segments found, over every Target".
   - In confirmation, S is the Segments formed again on the Confirmation part (`segment_sizes_of(reformed, 0)`), not those found.
   - "over every Target" also sits oddly on a line for one Target's piece.
   - segment_rows being larger than n_v is explained by its meaning ("a row counted once for each Segment that holds it").
   - Cost: reread.

7. **Why 18 compared fits?** segments_and_leads, order_value: "compared_fits = 18", while confirmation shows "chosen_fits = 11". The definition reads "compared_fits: models whose Segment tables are made".
   - I worked out it is models × views (`len(view.predicted)` for each view).
   - Cost: a moment.

8. **Why 3 baseline fits for 2 Targets?** explore models line: "baseline_fits = 3 … targets = 2". The definition reads "once for each Target it fits, on each list of Predictors".
   - I worked out naive and pruned lists for one Target plus one list for the other.
   - Cost: a moment.

9. **"n" says one source, the code sums them.** The size list reads "n: rows of the dataset read: the Clean dataset, or in prepare a Raw data source". The caption says "its Raw data", and `cleaning_scripts` sums `source["rows"]` over every source.
   - "a source" or all of them?
   - Cost: a moment.

10. **Two names for the same thing.** The Report paragraph (report.py:949, unchanged) says "names that size as not known" for "a size the Toolbox couldn't read". The changed caption (run_summary.py, run_summary_artifact) says "each size not counted named as not known".
    - Cost: a moment.

11. **Checkpoint sentence I couldn't parse.** `eda_helper/records.py` StepResult: "A Checkpoint keeps every field but `study_items`, each in the Study once the step is done, and `sizes`, which the Run summary line the Checkpoint keeps has read."
    - Three nested clauses. I couldn't tell what "has read" attaches to until I checked `checkpoints._result_json`.
    - Cost: stuck.

12. **Docstring points to costs.py.** records.py: "by their names in the stated costs' sizes (`costs.py`)". The names live in rules.json `costs.sizes`.
    - Cost: a moment.

13. **"read over".** run_summary.py module docstring, "a step's count is read over the runner's", and `sizes_of`, "each read over the runner's".
    - I had to guess that "over" means "in place of" (the step's count wins).
    - Cost: a reread.

14. **gathered_sizes sentence.** `run_summary.gathered_sizes`: "a count over every Target (`SUMMED_SIZES`) is their sum, and every other size, one Target's, the most of them."
    - A reread.
    - `SUMMED_SIZES` includes "segment_rows", whose rules.json meaning, unlike the other summed sizes, doesn't say "over every Target". Another moment.

15. **"after pooling but one".** `run_summary.model_sizes_of` / `_terms_of`: "each category's levels after pooling but one".
    - "Pooling" has no CONTEXT.md entry (looked up, counted as a stop). The q meaning in rules.json ("a level under 100 Training rows pooled") is the only explanation.
    - Cost: a reread plus a lookup.

16. **"none without one".** `steps_describe.weekly_charts`: "Its weeks (`W`) are the most any period column holds a date in, none without one."
    - I had to guess "none" means 0 when no period column has a date.
    - Cost: a reread.

17. **Private name in the module docstring.** The steps_describe module docstring names a private helper: "(`_described_sizes`)".
    - Cost: a moment.

18. **What "0" means.** `run_summary.run_summary_row_of`: "Its rows by columns are those of the dataset it read (`n` by `c`), 0 where no size gives them."
    - report.py's `_run_summary_cells` docstring (outside the diff) still says "no Clean dataset read … (prepare reads Raw data)". prepare now never reaches that text.
    - Cost: a moment.

19. **Effects size in an explore Report (outside the diff, already there before).** explore's size list shows "a: terms of one effects model: the exposure, its adjustment set and the constant", but no explore formula uses `a`.
    - It looks like the word "a" in "a model" is being matched as a size name.
    - Cost: a moment.

## Sentences that claim more than their numbers show
- report.py:947-950 (unchanged, but every line now has a count): "Read the operations beside the seconds: a step that took long for few operations was slow for its size, and one with many operations is where a larger dataset will cost most." The counts now include work that wasn't done: Cleaning with no script, 0.70 million; describe's associations stub, 79 billion in 0.007 s. Read this way, the sentence points at steps that did nothing.
- records.py StepResult: "`sizes` are the step's own counts … what it ran, never a cap's default". describe's stubs and the no-script cleaning_scripts give sizes for work they did not run. describe's q ("at most `MOST_LEVELS`", no pooling) describes a design that was never built.
- run_summary.py module docstring: "it is never filled with a guess". describe's q and k are proxies for future work, not counts of anything run.
- The changed run-summary caption, "The operations are what that formula comes to", sits beside CONTEXT.md:307's definition ("the work it did"). With the stubs counted, the line claims work that never happened.

## The three costliest stops
1. Stops 1 and 2: operations counted for work that wasn't done (prepare's no-script cleaning_scripts; describe's stubs, up to 79 billion in 0.007 s), read against the Report's advice to compare operations with seconds.
2. Stop 3: explore distributions' "p_m = 9" against "measures among those Predictors" (4) and segments' "p_m = 4". I had to read code, and the formula's 2× may count the transform partners twice.
3. Stop 4: prepare's export line, "50,183 × 14" with c = 14, while the Clean dataset it writes has 25 columns, so the export's count comes out low.
