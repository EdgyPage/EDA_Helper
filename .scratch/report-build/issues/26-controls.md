# Expose research and reporting choices in the Dashboard

Type: task
Status: resolved
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q6, 12, 23, 51, 56, 58, 61–62

Expose scope, population, comparison, Topic and budget choices through the same validated configuration as the Run file. Explain implications before a researcher chooses wider access. Generate the Dashboard from its source.

## Files

- `eda_helper/dashboard.py`
- `eda_helper/dashboard.html`
- Dashboard and Run file parity tests

## Done when

Round-trip defaults and explicit settings offline. Invalid choices are refused consistently. Omitting a Topic cannot disable computation. Verify changes survive saving and reopening.

## Comments

- Spec review, offline interaction. In headless Chrome I opened the generated
  local Dashboard and picked a synthetic Describe run.json. It showed training,
  both Select all applicable Topics boxes checked, comparison off and budgets
  5, 10 and 0.25. I selected whole_population, enabled comparison, unticked both
  boxes, left generation blank, entered eda for export and set 2, 7 and 0.5.
  Save downloaded run.edit.json with topics [] and export_topics ["eda"].
  I applied it with run_file.read_edit and write_run_file, reloaded the Dashboard
  and picked the updated run.json. Both boxes stayed unchecked, the lists showed
  blank and eda, and all other controls showed the edited values.
- Standards review. The panel check asserts Report is present independently and
  compares the other panels with the editable sections declared in Workflow reads.
- Reader stops 1–3. Explained why selecting an ungenerated Topic for export
  cannot share it, how to reveal the key lists and select none, and how section
  breaks differ from size warnings. Regenerated dashboard.html. Ruff passed on
  both Python files and all 98 Dashboard tests passed with -n 0.

- [Beginner reader](../reports/26-beginner-reader.md) reviewed the Dashboard controls and help.

- Implementation at `fe09ba9`. All Workflows show Report settings. The Run file's
  `READ_IN` rules determine which scope or population choice appears. Describe explains
  how seeing held-out findings can affect a later independent check. Regenerated
  `eda_helper/dashboard.html`. Ruff passed on source and tests. All 98 Dashboard tests
  passed sequentially (`-n 0`), including reopening an edit and validation parity.

- Tests at `fe09ba9`. In `test_dashboard.py`, the generated panel lists and Describe help gave four failures with `-n 0`. Node 22 confirmed every Workflow hides Report and Describe omits the implications for later independent checks. The other 20 focused cases passed, including the new Describe edit reopened through the Run file API with Node's default and explicit hashes and unchanged analytical inputs when generating no Topics.

## Answer

Every Workflow now shows Report settings. The Run file rules determine which
analysis choices appear. Describe explains the risk of using held-out findings
before a later independent check. Selecting no Topics leaves computation intact.

All 98 Dashboard tests and standard passed. The offline Describe check confirmed
that edited settings survived saving and reopening. Near had 1,579 passes and
one graph growth peak failure. That check passed unchanged in isolation with
`--full -n 0`.
