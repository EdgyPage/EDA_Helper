# Capture Report behavior and cost before replacement

Type: task
Status: resolved
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q51–55, 59

Build a reusable inventory from saved synthetic runs of all seven Workflows. Record claims, warnings, evidence identities, notes, graphs, methods and model counts independently of HTML layout. Isolate graph, rendering and verification costs from data creation and fits.

## Files

- `tests/toolbox/test_report.py`
- `tests/toolbox/scaling.py`
- `tests/toolbox/report_checks.py`
- existing Workflow walk fixtures

## Done when

Compare two identical rebuilds and detect a planted missing claim and dangling citation. Record workload dimensions, operation counts, peak allocations and measured ratios with their range. Keep volatile timings out of assertions.

## Comments

- Spec review. Compare the written page's Claim text, Citation identities and warnings separately from saved evidence, since Workflows can group findings. The synthetic Report checks known Claims and Proposal warnings, removes Claim text and a Citation chip separately with unchanged inputs, and checks notices from a search over budget and an oversized page. Four focused tests passed.
- Standards review. Moved the inventory to `report_checks.py` beside the page and packet checks. The timing helpers in `scaling.py` no longer import the Report or runner.

- Tests phase. `test_report_inventory_keeps_the_evidence_across_rebuilds` plants a lost claim and unresolved Citation in saved step evidence. `test_each_report_rebuilds_from_checkpoints` compares inventories across all seven Workflow walks. `test_report_costs_isolate_graphs_rendering_and_verification` checks counts, peak allocations and three paired ratios for 2 and 4 requested histograms on the same 800 orders.
- Implementation. Inventory uses Checkpoint Claims and Citations, Proposal warnings, ledger methods and Claim guide entries, Model card counts, Analyst notes and Data packet identities including graphs. It also checks links in the written Report.
- Local baseline on b5f732f, Python 3.13.16, 800 orders and 4 measures. Run `.venv/Scripts/python -m pytest tests/toolbox/test_report.py -k report_costs -rP`. Three paired timings compare 4 requested histograms with 2 over the same data. Requested figures (2 to 4) took 2.24–2.60×, with traced peaks of 87,990 and 143,505 bytes. Assembly with prepared figures (1 page each) took 0.97–1.09×, peaks 5,029,958 and 5,011,285 bytes. Packet link verification (14 to 18 links) took 1.20–1.51×, peaks 581,069 and 743,837 bytes. These ranges apply only to this fixture. Data creation, fits and packet writes are outside the measurements.

## Answer

All eight saved Report rebuild checks passed across the seven Workflows. The
inventory compares saved evidence and published content across rebuilds. Planted
losses of Claim text and Citation chips and a dangling Citation were detected.
The Comments record the separate graph, assembly and verification measurements.
Timing ratios remain observations only.

Both reviews were addressed and standard passed. The existing network fit growth
check failed during near and passed in isolation at the unchanged threshold.
Only test code changed, so no beginner reader was needed.
