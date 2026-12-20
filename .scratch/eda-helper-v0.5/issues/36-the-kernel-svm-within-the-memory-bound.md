# 36: The kernel SVM's drawn settings within the memory bound

Type: task
Status: open
Blocked by: 35

## What to build

From [17](17-verifying-models-that-stop-themselves.md) ([findings](../research/17-models-stop-themselves.md)):
the kernel SVM's largest drawn setting, 200,000 rows read at 1,000 kernel columns, peaked at
5.4 GB of working set (3.1 GB traced in Python), 2.7 times the work computer's 2 GB peak. No
search cap reaches it. Bound the search's draw so `rows` × `components` stays within the memory
bound the scaling tests hold (`tests/toolbox/performance.md`), the same way 35 narrows the
draw by the fold's rows. A drawn pair over the bound is never offered; the search's path says
which pairs the bound left out. This is a result change only where a Study is large enough for
the dropped pairs to have been drawn (D07): state it in `CHANGES.md` beside 35's line.

## Files

- `eda_helper/suite_models.py` (the kernel SVM's draw) and `eda_helper/search.py` if the
  path names the bound.
- `tests/toolbox/test_scaling.py` or the model's own test: the largest pair left within the
  bound, measured by peak memory on a small multiple.
- `CHANGES.md`, this ticket.

## Done when

- No drawn pair's peak memory, by the scaling tests' measure, passes the bound.
- The byte check against the base: the example Study's Workflows are the same (its sizes never
  draw such a pair), or each difference is listed.
- The scaling test for the kernel SVM runs (`tools/run_tests.py scaling`, that test only).

## Comments
