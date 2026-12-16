# Verify the final Copilot answers and routing

Type: task
Status: claimed
Blocked by: 29, 30

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · User request for Copilot sweeps

Run `session end` on final inputs. Complete planned all-file held-out rounds for C and R,
collecting and scoring through the existing evaluator. Repeat `session end` until it confirms
the sweep stands. Run `export-check <main-tree-folder>` against a read-only copy of main.
Never export or record an export.

## Files

- `tools/copilot_eval.py`
- `docs/copilot-eval.md` (read)
- .eval-local/copilot/ (local only)
- this ticket

## Done when

Both arms cover all held-out tasks on current inputs and meet applicable prior export floors. If no reference exists, say so. Any stale input, missing proxy run or failed gate keeps this open. Follow the map for recovery. No saved replies, scores or ledgers enter Git.

## Comments
