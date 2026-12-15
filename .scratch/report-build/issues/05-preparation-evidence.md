# Preserve evidence for Raw and Clean comparisons

Type: task
Status: resolved
Blocked by: 03

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q7, 11, 15, 31–32

Inventory pre-script profiles, row counts, exclusions, type and quality decisions, Split and final population. Save reusable summaries with provenance. Use aggregate counts globally and restrict detailed comparisons to reconstructable Training populations. Keep analysis independent of original source files.

## Files

- `eda_helper/steps_prepare.py`
- `eda_helper/clean_dataset.py`
- `tests/toolbox/test_steps_prepare.py`

## Done when

Use a script that changes rows and a later exclusion. Detect shifted group shares and distributions without claiming bias. Explain missing comparability. Changing a held-out Target cannot change Training summaries. Verify bounded reads.

## Answer

Prepare saves source profiles, row counts, exclusions and preparation decisions
in the Clean profile. `clean_dataset.read_preparation_evidence` reads them without
reopening source files. This lets a later Report request the comparison even
when Prepare ran with default settings.

Detailed summaries use Training rows. When preparation changes the population,
one extra streamed Raw pass can reconstruct Training from a known partition.
The evidence explains gaps in membership or column coverage. Changes in group
shares, means and ranges can flag shifts but cannot establish selection bias.

The standard and scaling checks passed. Near had 6,698 passes and two skips,
and all three failures passed on rerun after fixes. Eight full Prepare walk
checks passed before review fixes. Seven affected cases passed after wording edits.

## Comments

- [Beginner reader](../reports/05-beginner-reader.md) — Explained why Raw Training
  membership can be unknown, which groups the Split leaves unassigned and when a
  source file lacks an entire column.

- Spec review — Reproduced a Raw region summary covering only 600 of 1,200 Training
  rows after scripts aligned two source schemas. The Raw pass now omits that column
  and records its coverage and reason in `incomplete`. Site still covers 1,200 rows.
  Equal revenue means of 50 hid a change in spread. Two running extrema now give
  a Training range of 100 before exclusions and 0 afterwards. Range alone cannot
  detect every change in distribution.
- Standards review — Read quality rules through `artifact_of`, made the column
  record frozen and keyword-only, used the Raw folder constant and simplified
  batch construction. All three reported repository checks passed, as did Ruff
  and `git diff --check`.
- Growth review — Ran `pytest tests/toolbox/test_steps_prepare.py --full -n 0 -s
  -k "raw_comparison or preparation_evidence"` with the three reported checks.
  All 12 passed outside the sandbox after a Windows temporary rename refusal.
  At 10,000 rows per chunk and four numeric columns plus site, the Raw pass
  took 1.99 times as long for 500,000 rows as for 250,000. Peak allocation
  stayed within 1.5 times from 40,000 to 80,000 rows. At 40,000 rows, doubling
  numeric columns from 8 to 16 plus site took 2.00 times as long and increased
  peak bytes from 3,515,859 to 5,530,531. Each pass verified half the rows in
  Training, all columns and a range of 98. Measurements apply to these CSVs.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Reading Split codes and labels from a typed column | `split.codes_and_levels` (Report 05) |

### Earlier phases

- Targeted fix — The coordinator authorized sharing `codes_and_levels` in `eda_helper/split.py`. Numeric and date regressions first found no Raw summary. All five checks passed with `-n 0 -k preparation_evidence` after using Split labels for observed Raw values. Ruff and `git diff --check` passed.
- Growth — `tests/toolbox/test_steps_prepare.py -n 0 -m scaling -k raw_comparison_export_memory_growth` passed outside the sandbox after Windows denied a temporary folder rename. The site partition and staff exclusions exercise one extra Raw pass of 4 or 16 chunks of 2,000 rows. Raw and Clean Training counts matched the synthetic orders. Export peaks rose from 2.20 MiB at 8,000 rows to 6.00 MiB at 32,000 (smaller of two peaks), about 166 bytes per additional row against a 256-byte budget at this width.

- Tests phase — Three `test_preparation_evidence_*` checks run Prepare and call `clean_dataset.read_preparation_evidence` after export. All fail on the absent reader. They cover pre-script profiles, script and rule losses, a saved column partition, held-out revenue changes across one and two chunks, and a script-created partition with unknown Raw membership. Capture evidence even for default Prepare. Select the comparison when reporting. Use the existing Prepare memory check at 8,000 and 32,000 rows in chunks of 2,000 for growth.
- Implementation — All three focused checks passed with `-n 0 -k preparation_evidence`, as did Ruff on both modules. The Clean profile saves counts and decisions separately from Training summaries. Both sides use the decided types and missing markers. With no scripts or lost rows, kept columns reuse the same typed summaries. Otherwise one additional streamed Raw pass requires an unchanged categorical partition with known labels and no Unit holdout. Other cases give a reason. Numeric and date partition labels need a shared helper from `split.py` outside this ticket to extend coverage. Shares omit unobserved levels and stop above `MOST_LEVELS_HELD`. The coordinator still owns growth and integrated checks.
