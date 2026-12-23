# 71: kNN's reduced space, measured and replayed

Type: task
Status: resolved
Blocked by: 50

## What to build

The part of [30](30-knn-reduced-or-refused-by-its-geometry.md) that stands alone, split out by
the maintainer on 2026-12-22 so it builds beside the search tickets: 30's steps 1 to 3. On the
design kNN reads, from the Training rows only: TwoNN's intrinsic dimension d and the median
relative contrast on a seeded sample of at most 5,000 rows; as is where q <= 15; otherwise PCA to
k = ceil(d) components, capped by `RETAINED_VARIANCE_SHARE`, with the contrast measured again on
the k standardized scores. The result is a fitted transformation that new rows go through the same
way, saved and read back with a fit, with d, both contrasts, q and k as its description.
Neither number refuses anything (54 owns refusal). The research code is `reduction_procedure.py`
and `geometry.py` on `research/15-reduction-procedure` (read it with `git show`).
30 then only offers the space in kNN's search, compares it under D28 and writes the card.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- `eda_helper/reduction.py`, or a new module beside it if `tools/toolbox_registry.py`'s import
  rules or the module's size want one.
- `tests/toolbox/test_reduction.py` (or the new module's): 30's procedure tests on small planted
  data (a 3-dimensional sheet in 40 columns gets k within 3 ± 1; 12 columns are left as is; noise
  is never refused); new rows get the Training transformation; saved and read back exactly;
  constant and duplicate rows; its scaling test.
- 30's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.

## Comments
- 2026-12-22, tests phase: `tests/toolbox/test_reduction.py`'s "The space k-nearest neighbours reads" section pins one new public seam, `reduction.fit_neighbour_space(columns, training, *, seed, working_bytes=...)` (columns and Training positions as `fit_reduction` takes them), returning a frozen result: `transform(columns, rows)` gives a table of what kNN reads (as is, the standardized design with a category's first level dropped; reduced, the k scores scaled by their Training spread), and `intrinsic_dimension`, `contrast`, `reduced_contrast` and `kept_components` (both None as is) and `design_columns` (q, a constant column counted) describe it. Choices made here: k is ceil(d) or the 90% variance count, whichever is fewer; Training rows all alike are left as is with d and the contrast None; a pickled space must score to the last bit, so store its weights contiguous (a reversed view of `eigh`'s axes pickles to another memory layout and rounds differently). The new tests fail only on the missing function; a throwaway version passed all but the memory bound, which it breaks by holding the whole design (time growth 1.69x for rows 250,000 to 500,000 at 20 columns, 1.84x for columns 20 to 40 at 50,000 rows).
- 2026-12-22, implement phase: built `fit_neighbour_space` and its frozen `NeighbourSpace` in `eda_helper/reduction.py`, on the module's own blocks, scales and PCA axes, with `cache.stated_sample` for both samples. Distances are taken in blocks within `working_bytes`, so the memory check passes. Choices the ticket left open: a row tied between its two nearest gives TwoNN no ratio, and where every row is tied d is None and k is the 90% variance count; distances within 1e-9 of the farthest count as the same place; a level no Training row has still counts in q, as kNN's design has it; a design over 15 columns wide keeps `fit_reduction`'s refusal past its fit memory limit (about 1,448 columns), which is of memory, not geometry. For 30: rows here are positions in pandas columns, while kNN's `ModelRows` holds level codes.
- 2026-12-22, fix phase: `test_a_saved_space_reads_back_exactly` called `pickle` itself, which the offline policy allows only in `eda_helper/predictions.py`; it now saves and loads the space with `predictions.write_model_file` and `load_model_file`, as a run does, its assertions unchanged.
- 2026-12-22, review-fix phase, Rows for the one-function table:
  | Fitting the space kNN reads on the Training rows, and putting new rows through it | `reduction.fit_neighbour_space`, `reduction.NeighbourSpace.transform` (0.5's 71) |
- Review-fix phase, fixed: a design past the fit memory limit is refused in words about kNN, not LDA, with a test; `_description_of` takes a `reduction.NeighbourSpace`; `distances_of` renamed `nearest_and_farthest`. Ticket 30 now says to make `fit_neighbour_space` the one maker of kNN's design or say why both stay, to handle the memory refusal, and to write the Statistics guide entries for TwoNN and the relative contrast.
- Review-fix phase, declined here: the two guide entries wait for 30, since no user sees either measure until then; `fit_knn`'s own design stays until 30, since changing it could move a Workflow's numbers and `suite_models.py` isn't in Files.
- Review-fix phase, growth of the built code (`tests/toolbox/test_reduction.py -k neighbour_space_scales --full -n 0 -rP`, `working_bytes` 1 MiB): 1.52x for rows 250,000 to 500,000 at 20 columns, 1.75x for columns 20 to 40 at 50,000 rows, and the peak check passes. By design the distance work is quadratic in the sampled rows up to the cap of 5,000, then constant, while the rest grows with the rows. Fastest times at 20 columns, by the same timer: 0.048 s at 1,250 rows, 0.126 s at 2,500, 0.578 s at 5,000 and 0.523 s at 10,000. So a ratio from past the cap says nothing of growth below it.
- 2026-12-22, finish phase: the workflow's suite run passed. No byte check has been run or recorded here: it compares commits, so it is due on this ticket's commit. No module in `eda_helper/` imports `reduction`. The one-function table's row above is for the maintainer to add, since that file isn't in Files. No edit was made outside Files.

- 2026-12-22, maintainer. The byte check passes: `8e998b8` against `0b38d04`, 1,930 files the same
  ([result](../../byte-check/8e998b8-0b38d04.md)). The standards' one-function table has its row.
