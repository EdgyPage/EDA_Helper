# Establish the Copilot sweep baseline

Type: task
Status: resolved
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q46, 69, user request for Copilot sweeps

Use the unchanged map-start revision for the baseline before integrating public name or Run file changes. Before changing Copilot files or tasks, inventory all files 00 through 24, matching tasks, public names and Run file dependencies. Follow the map’s Copilot procedure. Check session status first. Reuse a valid standing sweep or establish the missing held-out rounds for both arms.

## Files

- `docs/copilot-eval.md` and tools/copilot_eval.py (read)
- .eval-local/copilot/ (local only)
- this ticket

## Done when

Confirm both full arms stand on the starting inputs. Record completion and actual proxy model in the ticket, keeping all measurement data local. Identify affected routing, report explanation, Run file and notebook tasks. No tuning on held-out replies.

## Comments

- The user selected OpenAI Luna for this build. The session was closed before
  starting the baseline. Both batches used `gpt-6-luna` in fresh, message-only
  contexts. No held-out reply was used for tuning. Per-agent token usage was
  unavailable, so no estimated usage was entered as a measurement.

## Answer

All 25 instruction files have matching task files. Review 00 and 24 for routing,
01 and 04 for notebook entry points, 02 for Run file choices, 05 and 18 for
Report navigation and evidence, 09 for graphs and notes, and 10 and 19 for models.
Check the Workflow-specific directions, warnings, refusals and remaining files
against the final public names and settings in ticket 30.

Both held-out arms collected every reply. The evaluator's `full_sweep` confirmed
the instruction and routing rounds on the current inputs, both on `gpt-6-luna`.
Leave the session open through the changes. Evaluation results remain local.
