# Update Copilot routing, instructions and scoring cases

Type: task
Status: claimed
Blocked by: 28

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–70 as applicable, user request for Copilot sweeps

Review all files and task dependencies. Author new held-out cases before tuning. Include the start file 00 and Rules 24, Report reading 05, graphs and notes 09, parts 18, Model cards 19 and all remaining affected files. Replace obsolete filenames, fragments and single-page assumptions. Cover all seven Workflows, routing, scope edits, notes, selective exports, Model cards, qualified claims and unknown exposure. Use change-only dev rounds for instruction and routing changes.

## Files

- copilot/00–24 as affected
- `tools/copilot_tasks/*.toml`
- `docs/copilot-eval.md`
- `tests/repo/test_copilot_files.py`
- `tests/repo/test_copilot_eval.py`
- `tools/copilot_eval.py` only if needed

## Done when

Check file limits, IDs, Index routing, task counts and existing scorer contracts. Prove fabricated numbers, wrong Artifact IDs and stale directions fail relevant checks. Run dev tasks for affected files and routing. Keep held-out material out of tuning and retain the proxy’s message-only boundary.

## Comments

- Ticket 03 brought forward the two new Run file sections in Copilot 02 and
  their paired cases. Both Luna dev arms handled the new scope case. Address
  two dev issues in this ticket. T0214 needs an example showing that
  `location_clusters` maps a location name to a count. T0212 routed to 14
  as well as 02. Clarify the boundary in the Index and Rules. Run change-only
  dev rounds after each affected edit. Keep the held-out cases separate.
