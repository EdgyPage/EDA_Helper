# 16: Links between datasets, and what each one's evidence shows

Type: task
Status: open
Blocked by: -

## What to build

[D13](../decisions.md#d13---the-toolbox-marks-suspicious-data-and-never-repairs-it) and
[D17](../decisions.md#d17---a-table-with-no-dates-stays-out-until-its-values-are-said-to-be-fixed). The design is
[03's](../research/03-joining-nodes.md); this builds its reader and checks, and joins nothing yet.

- A **link** is one or more key columns shared by two datasets, matched exactly as written. The Run file names it, and
  the default is the Unit key.
- One reader gives, for each Target row, the matching rows known strictly before its cutoff: its outcome time, or an
  earlier time the Run file names. A date with no hour is known at the end of its day.
- A dataset may name its **known-at** column; the default is its end time, else its time. One with no times is left
  out unless the Run file says that its values are fixed.
- **Evidence for each link:** how many Target rows match, how many rows each key has, whether times run the right way,
  and what shuffled keys would give. Coverage doesn't prove a key, and the Report says so.
- **Marks, never repairs:** keys that look written two ways (`units.py` finds these today: share it, don't copy it),
  keys that look reused, and a dataset that looks like two processes. Each mark says what was seen and that the
  repair belongs in a cleaning script.

## Files

A new module for the reader and its checks, registered in `tools/toolbox_registry.py`; `run_file.py`; `units.py`
where its spelling check is shared; tests; `CONTEXT.md` for link and known-at.

## Done when

- Tests: a value at the cutoff, after it, or with no time is never read; a date-only value on the outcome's day is
  not read; the answers equal `pandas.merge_asof`'s on a planted table; each mark fires on its fault and not on
  clean data.
- A scaling test bounds its time and its peak memory for each row.

## Comments
