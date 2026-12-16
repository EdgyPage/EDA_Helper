# Report architecture build

Label: wayfinder:map
Status: resolved

## Destination

One offline Report for each run, with a new overview, independently readable Topics
and a shared Data packet. A reader can move from a finding to its evidence, share
selected Topics and understand the limitations that travel with them. Use the
[Report decisions](../../docs/adr/0002-report-topics.md) and [glossary](../../CONTEXT.md).

This is a standalone refactor on dev. Reporting comes first (Q71C). The separate
memory backlog, a million-row release gate and version planning are outside this map
(Q72–74). Keep Report-specific performance checks. No version change, export to main
or release work. Selective sharing means exporting research results locally.

## Notes

- Follow [AGENTS.md](../../AGENTS.md) and the [tracker](../../docs/agents/issue-tracker.md).
  Read this section, the ticket, the relevant ADR sections and predecessor Answers
  and Comments. Q numbers trace the design interview. The child files own status.
  Claim before starting, resolve with evidence and append a link and gist below.
- Start on resolved dependencies alone. The rows below show earliest availability.
  Capture 01 and 27 on the original checkout before merging changes to their inputs.
  Use saved synthetic evidence to develop independent renderers. Do not rerun a fit to
  test a label. Keep fixtures offline and small except for applicable growth and walk checks.
- Files name primary ownership. A proposed new module is a suggested location.
  Register new Toolbox files in `tools/toolbox_registry.py` with their owning change.
  Serialize edits to shared registries, timing entries, generated outputs and public
  bindings at integration. Each Workflow owns its contribution. Registry entries
  reference those contributions through the existing layer rules. Ticket 15 supplies
  the publisher interface. Ticket 28 removes the final transition code.
- Keep each change green. For public contracts that must land together, verify the
  combined candidate before integrating, including corresponding Copilot fixtures.
  Remove each superseded path when its replacement passes (Q75). Preserve the
  purpose of existing tests. No dual renderer, legacy redirects or compatibility mode.
- For code tickets follow the repository's phased build, TDD, near and standard checks,
  independent Spec and Standards reviews and the beginner reader for user-visible work.
  Link reader reports in the tickets. Use targeted full walks where a walk or whole
  Workflow changes. For cost or memory changes follow
  [performance evidence](../../tests/toolbox/performance.md) and run scaling locally.
  Document measured ranges and operation counts. Test lost evidence, unsupported claims
  and offline navigation as well as successful rendering. Maintain offline policy.
- Scope choices remain independent. Full Explore stays the default. Training-only EDA,
  explicit whole-population Describe and historical rebuilds follow the ADR. Every
  Workflow can use shared Topics where evidence applies. Neither a new model nor an
  additional Target creates another Topic.

## Copilot sweeps

The new entry point, page links and scope settings affect Copilot. Use the
[existing evaluation procedure](../../docs/copilot-eval.md) and one local session
across 27, 30 and 31. Keep the evaluator state in the same local evaluation folder.
The command prefix below is `.venv/Scripts/python tools/copilot_eval.py`.

1. **27** checks `session status` before `session start` so an ongoing session is
   not silently restarted. Reuse a standing sweep. Otherwise complete the rounds
   requested by the tool on the starting revision before instruction edits.
2. **30** updates paired instructions and tasks. Freeze held-out cases before tuning.
   Use `session status` and changed-input dev rounds, narrowing to `--file NN`
   when appropriate. Check routing as well as answer quality.
3. **31** runs `session end` after all input changes. For each required arm run
   the documented plan, batch, proxy, collect and score steps, then recheck
   `session end`. Both **C** (loaded instructions) and **R** (routing) cover
   every held-out task without a file filter. Reuse valid memo replies. Do not
   force fresh calls for unchanged messages. Run `export-check <main-tree-folder>`
   against a read-only copy of the current main tree, without switching branches.
4. For this build the user chose OpenAI Luna for the Copilot simulations. Pass
   `--model gpt-6-luna` to session, plan and batch for both arms. Keep the
   message-only boundaries of `.claude/agents/copilot-proxy.md`. Supply
   only each generated message as instructed. A missing proxy or failing gate
   leaves the sweep open. Keep replies, scores and ledgers local. Record the
   actual model and whether each gate passed. Never tune on held-out results.
   If a later repair changes instructions, tasks, public names or Run file shape,
   repeat the affected dev checks and renew the final sweep before closing 32.
   No export or recording of a new export baseline belongs to this map.

## Dependency graph

Each row shows the earliest point a ticket could begin. A slow branch blocks only
its descendants. The longest chain by ticket count includes
02 → 06 → 11 → 15 → 18 → 28 → 30 → 31 → 32.

| Depth | Tickets |
|---|---|
| 1 | 01, 02, 03, 04, 27 |
| 2 | 05, 06, 07, 08, 09 |
| 3 | 10, 11, 12, 13, 14 |
| 4 | 15 |
| 5 | 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26 |
| 6 | 28 |
| 7 | 29, 30 |
| 8 | 31 |
| 9 | 32 |

```mermaid
flowchart TD
  T01["01 baseline"]
  T02["02 topics"]
  T03["03 scope"]
  T04["04 exposure"]
  T05["05 preparation evidence"]
  T06["06 evidence"]
  T07["07 pages"]
  T08["08 notes"]
  T09["09 research scope"]
  T10["10 shared topics"]
  T11["11 library"]
  T12["12 overview"]
  T13["13 incremental"]
  T14["14 gallery"]
  T15["15 publish"]
  T16["16 prepare"]
  T17["17 describe"]
  T18["18 explore"]
  T19["19 effects"]
  T20["20 periods"]
  T21["21 experiment"]
  T22["22 forecast"]
  T23["23 sharing"]
  T24["24 history"]
  T25["25 estimates"]
  T26["26 controls"]
  T27["27 copilot start"]
  T28["28 cutover"]
  T29["29 guidance"]
  T30["30 copilot update"]
  T31["31 copilot end"]
  T32["32 verify"]
  T03 --> T05
  T02 --> T06
  T01 & T02 & T03 --> T07
  T02 --> T08
  T03 & T04 --> T09
  T06 & T07 --> T10
  T06 & T07 --> T11
  T04 & T06 & T07 --> T12
  T06 & T07 & T08 --> T13
  T06 & T07 & T08 --> T14
  T09 & T11 & T12 & T13 & T14 --> T15
  T05 & T10 & T15 --> T16
  T05 & T10 & T15 --> T17
  T05 & T10 & T15 --> T18
  T10 & T15 --> T19
  T10 & T15 --> T20
  T10 & T15 --> T21
  T10 & T15 --> T22
  T15 --> T23
  T15 --> T24
  T15 --> T25
  T15 --> T26
  T16 & T17 & T18 & T19 & T20 & T21 & T22 & T23 & T24 & T25 & T26 & T27 --> T28
  T28 --> T29
  T28 --> T30
  T29 & T30 --> T31
  T31 --> T32
```

## Tickets

| Ticket | Blocked by |
|---|---|
| [01 Capture Report behavior and cost before replacement](issues/01-baseline.md) | — |
| [02 Define the shared Topic registry](issues/02-topics.md) | — |
| [03 Separate analysis choices from Topic selection](issues/03-scope.md) | — |
| [04 Identify possible exposure across a Study](issues/04-exposure.md) | — |
| [05 Preserve evidence for Raw and Clean comparisons](issues/05-preparation-evidence.md) | 03 |
| [06 Resolve citations and evidence dependencies](issues/06-evidence.md) | 02 |
| [07 Render standalone pages and paginate by section](issues/07-pages.md) | 01, 02, 03 |
| [08 Keep Analyst notes attached to sections](issues/08-notes.md) | 02 |
| [09 Enforce research boundaries in the execution plan](issues/09-research-scope.md) | 03, 04 |
| [10 Build reusable analytical sections](issues/10-shared-topics.md) | 06, 07 |
| [11 Assemble the Evidence library and Model cards](issues/11-library.md) | 06, 07 |
| [12 Summarize findings and navigate by Topic](issues/12-overview.md) | 04, 06, 07 |
| [13 Bound rendering work and invalidate affected pages](issues/13-incremental.md) | 06, 07, 08 |
| [14 Place requested graphs in context and in the gallery](issues/14-gallery.md) | 06, 07, 08 |
| [15 Verify and publish a complete generation](issues/15-publish.md) | 09, 11, 12, 13, 14 |
| [16 Publish the four Prepare Topics](issues/16-prepare.md) | 05, 10, 15 |
| [17 Publish Describe for discovery and population research](issues/17-describe.md) | 05, 10, 15 |
| [18 Publish the eight core Explore Topics](issues/18-explore.md) | 05, 10, 15 |
| [19 Publish Effects with assumptions beside scenarios](issues/19-effects.md) | 10, 15 |
| [20 Publish Periods without overstating recurrence](issues/20-periods.md) | 10, 15 |
| [21 Publish Experiment and declared tests](issues/21-experiment.md) | 10, 15 |
| [22 Publish Forecast by measure and group](issues/22-forecast.md) | 10, 15 |
| [23 Export selected Topics with verifiable evidence](issues/23-sharing.md) | 15 |
| [24 Preserve snapshots and explicitly rebuild older runs](issues/24-history.md) | 15 |
| [25 Measure and estimate Report costs separately](issues/25-estimates.md) | 15 |
| [26 Expose research and reporting choices in the Dashboard](issues/26-controls.md) | 15 |
| [27 Establish the Copilot sweep baseline](issues/27-copilot-start.md) | — |
| [28 Switch the runner and retire the single-page path](issues/28-cutover.md) | 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27 |
| [29 Align analyst instructions with the new Report](issues/29-guidance.md) | 28 |
| [30 Update Copilot routing, instructions and scoring cases](issues/30-copilot-update.md) | 28 |
| [31 Verify the final Copilot answers and routing](issues/31-copilot-end.md) | 29, 30 |
| [32 Verify the integrated Report architecture](issues/32-verify.md) | 31 |

## Decisions so far

The [architecture decision](../../docs/adr/0002-report-topics.md) records the
approved design. Ticket status and phase notes live in each linked issue.

- [32 Verify the integrated Report architecture](issues/32-verify.md)
  verifies all seven walks, the evidence inventory and growth across interacting dimensions.

- [31 Verify the final Copilot answers and routing](issues/31-copilot-end.md)
  confirms both current Luna sweeps and the export check with no prior export floor.

- [30 Update Copilot routing, instructions and scoring cases](issues/30-copilot-update.md)
  updates Copilot instructions, routing and scoring cases for overview and Topic use.

- [29 Align analyst instructions with the new Report](issues/29-guidance.md)
  aligns the README, glossary, guide and Workflow instructions with published Topics.

- [28 Switch the runner and retire the single-page path](issues/28-cutover.md)
  switches all seven Workflows to the overview and adds selective sharing to Run.

- [23 Export selected Topics with verifiable evidence](issues/23-sharing.md)
  verifies shared evidence and carries Workflow limitations into selected copies.

- [26 Expose research and reporting choices in the Dashboard](issues/26-controls.md)
  makes Report settings editable and explains scope choices in the offline Dashboard.

- [21 Publish Experiment and declared tests](issues/21-experiment.md)
  shares one design read across Experiment Topics and carries alias warnings beside estimates.

- [20 Publish Periods without overstating recurrence](issues/20-periods.md)
  keeps Periods discovery, held-out checks and recurrence distinct.

- [22 Publish Forecast by measure and group](issues/22-forecast.md)
  links Forecast findings to paginated series evidence by measure and group.

- [19 Publish Effects with assumptions beside scenarios](issues/19-effects.md)
  publishes six Effects Topics with scenario assumptions and checked prior exposure.

- [24 Preserve snapshots and explicitly rebuild older runs](issues/24-history.md)
  preserves named snapshots and rebuilds older Reports explicitly from Checkpoints.

- [25 Measure and estimate Report costs separately](issues/25-estimates.md)
  measures publication costs and compares compatible runs against a named baseline.

- [18 Publish the eight core Explore Topics](issues/18-explore.md)
  separates discovery, features, model comparisons and Confirmation and preserves cross-run comparisons.

- [17 Publish Describe for discovery and population research](issues/17-describe.md)
  publishes Describe with its population, scope warnings and six Topics including research opportunities.

- [16 Publish the four Prepare Topics](issues/16-prepare.md)
  publishes four Prepare Topics with cited preparation history, exclusions and comparisons.

- [15 Verify and publish a complete generation](issues/15-publish.md)
  verifies a generation before switching the overview and preserves prior evidence on failure.

- [10 Build reusable analytical sections](issues/10-shared-topics.md)
  renders shared findings with stable notes and distinct links to the actual packet, guide and ledger.

- [12 Summarize findings and navigate by Topic](issues/12-overview.md)
  lists each shared result once with its qualifications and routes from all relevant Targets.

- [11 Assemble the Evidence library and Model cards](issues/11-library.md)
  indexes ledger rows, Model cards, methods, Lineage, inputs and the Run summary on their final pages.

- [14 Place requested graphs in context and in the gallery](issues/14-gallery.md)
  shares requested graphs across the gallery and Topics with links to their final pages.

- [13 Bound rendering work and invalidate affected pages](issues/13-incremental.md)
  renders sequentially within a configurable batch budget and invalidates changed pages and their referrers.

- [09 Enforce research boundaries in the execution plan](issues/09-research-scope.md)
  restricts discovery to eligible Training rows by default and keeps earlier decisions out of narrower runs.

- [05 Preserve evidence for Raw and Clean comparisons](issues/05-preparation-evidence.md)
  saves preparation counts and compares Raw and Clean Training values only where membership is known.

- [07 Render standalone pages and paginate by section](issues/07-pages.md)
  paginates standalone Topics at section boundaries and exposes each section’s final page.

- [08 Keep Analyst notes attached to sections](issues/08-notes.md)
  attaches notes once per stable section and retains missing sections for later recovery.

- [06 Resolve citations and evidence dependencies](issues/06-evidence.md)
  resolves cited sections and shared evidence once and verifies each selected destination.

- [03 Separate analysis choices from Topic selection](issues/03-scope.md)
  separates research, page generation and sharing choices with Dashboard validation.

- [01 Capture Report behavior and cost before replacement](issues/01-baseline.md)
  captures saved evidence, rendered findings and costs across all seven Workflows.

- [02 Define the shared Topic registry](issues/02-topics.md)
  defines 29 shared questions and checks Workflow applicability and evidence.

- [27 Copilot baseline](issues/27-copilot-start.md) established both held-out arms
  on OpenAI Luna before the first change to the evaluated inputs.
- [04 Exposure history](issues/04-exposure.md) records held-out availability
  by Study, Target and population. Missing history stays unknown across replacements.
