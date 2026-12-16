# Update Copilot routing, instructions and scoring cases

Type: task
Status: resolved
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

- Changed-input dev rounds used gpt-6-luna in both arms. The Index
  distinguishes opening a periods run from setting its date and grain.
  Rule 24 separates a Lead from a reported difference and explains requests
  combining column tags and arithmetic. File 10 calls for the supplied
  Model card identifier alongside prediction limits. The Copilot checks
  passed again. The final loaded-instruction dev round answered all tasks.
  Routing still confused a Lead with a graph, a supplied statistic with
  Describe and model settings with adjacent files. Some answers attributed
  the right rule to the wrong file. Keep this diagnostic separate from
  the all-file held-out gate. No held-out reply informed these edits.

- [Beginner reader](../reports/30-beginner-reader.md) reviewed the migration wording.

- Ticket 03 brought forward the two new Run file sections in Copilot 02 and
  their paired cases. Both Luna dev arms handled the new scope case. Address
  two dev issues in this ticket. T0214 needs an example showing that
  `location_clusters` maps a location name to a count. T0212 routed to 14
  as well as 02. Clarify the boundary in the Index and Rules. Run change-only
  dev rounds after each affected edit. Keep the held-out cases separate.
- Tests phase froze T0031, T0520, T1803, T1905 and T2403 before tuning.
  Added eleven dev tasks, bringing the total to 206. Existing paired scope
  and selective export cases remain. Focused Copilot pytest exposed eight
  files with obsolete directions, missing Topic-qualified note guidance,
  stale guide counts and six accepted bad answers (exposure claims and
  stale directions). Fabricated numbers and wrong card IDs already failed
  scoring. T0113 correctly flags 00:R7 as unknown and recognizes 24:R7.
- Implementation reviewed 00–24 and updated 17 files, including 02's location
  mapping and 00/24's grouping, scope and export routes. Updated guide counts.
  The scorer checks for stale directions around code and in prose and for
  unsupported certainty about exposure. All nine focused advice checks passed.
  The Copilot suite found one older test counting T1111 toward the 0.3 limit
  in test_copilot_files_10_and_11.py. Ruff flagged test_copilot_eval.py line 205.
  Both test edits and the shared Luna dev rounds remain with the maintainer.
- Review fixes. File 11 now distinguishes Training from whole-population eligible
  rows and cites drift only where available. Files 05 and 18 describe Confirmation's
  purpose without assuming how often it was opened. File 02 gives R21 a verb.
  Defined Topic and Evidence library where missing and formatted filenames and keys.
- Addressed all three reader stops. File 01 identifies the original publication as
  the export source, 05 asks for the original overview and both Run file selections,
  and 09 directs readers to the existing heading.
- Scoring now catches relative paths to the retired Report and allows warnings
  against opening it and qualified uncertainty about exposure. Paired tests cover
  these distinctions. Explicit match checks and the citation line pass Ruff.
  Dev T0907 requires the Topic and Target in the heading. Updated the inventory
  to 207 and left held-out cases untouched.
- Outside Files, limited the historical task count in
  `tests/repo/test_copilot_files_10_and_11.py` to its release window through T1110.
- All 599 Copilot tests passed, including IDs and inventory. Focused Ruff and the
  9,000-byte CRLF check passed. Shared Luna dev rounds remain with the maintainer.

## Answer

Copilot now directs readers to `overview.html` across all seven Workflows.
The Index and Rules distinguish scope changes, Topic notes and selective exports.
The 207 tasks include new cases for those routes and for interpreting evidence.
Scoring checks cover fabricated numbers, wrong Model card IDs, obsolete directions
and claims of independence when prior exposure is unknown.

The Spec and Standards reviews and beginner reader led to the fixes above.
All 599 Copilot tests passed after the final edits. Near passed 4,607 tests
with one skip. The only standard failure was a Windows lock on `part.npy`.
The two-run comparison passed in isolation with `--full -n0`.
Both changed-input dev arms ran on gpt-6-luna. Routing and citation errors
remain as recorded above. Ticket 31 owns the all-file held-out evaluation.
