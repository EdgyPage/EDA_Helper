# Verify the final Copilot answers and routing

Type: task
Status: resolved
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

## Answer

Both held-out rounds used `gpt-6-luna` across all files on the final inputs.
The evaluator reused valid memo replies and collected and scored every reply
for loaded instructions (C) and routing (R). Some answers missed evidence
and some routing choices were incorrect.

`session end` closed the session and confirmed the sweep was current.
`export-check` passed against a read-only archive of main. There was no
prior export reference, so no score floor applied. The standard suite passed.
All evaluation records stayed local. No export was made or recorded.
