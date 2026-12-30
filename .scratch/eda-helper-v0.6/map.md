# EDA Helper 0.6: explore that lets the data speak across Nodes, and models anyone can replay

Label: wayfinder:map
Status: resolved

Charted 2026-12-23 with the user, while 0.5's last tickets were being built. Every decision is in
[the decision log](decisions.md). What the code does today is in
[what exists today](research/what-exists-today.md).

## Destination

A settled design, then build tickets ready to start, for two things. Nothing in the Toolbox is
built from this map.

- **Explore and effects find what the data shows, across Nodes too.** The search follows AutoML's
  best practice where the evidence supports it, and no pair of Predictors is ruled out only because
  a graph, a Node or a rule of thumb says so.
- **Any published model can be replayed without the Toolbox.** A Replay script starts from Raw data,
  makes the model again and matches its Validation and Confirmation results, and a second one
  predicts new rows.

## Notes

**Read first, every ticket.** `AGENTS.md`; `CONTEXT.md`; `docs/agents/working-rules.md`;
[the decision log](decisions.md); [what exists today](research/what-exists-today.md).

- **Research before build tickets.** The user asked for proposed solutions first.
- **0.5 is still moving.** Check a claim about the code against current `dev`, and say which commit.
  The tickets that matter here are 0.5's 55, 66, 80 and 81.
- **Research tickets run 2 or 3 at a time**, on `research/v06-<ticket>` branches that are never
  merged. Only the findings file comes here, by `git checkout <commit> -- <path>`. The scripts stay on
  their branch, since they break the repo's ruff rules.
- **Size.** No run reads more rows than the example Study without the user's OK. No threading.
- **Limits that stand.** Offline; the libraries `tools/toolbox_registry.py` allows; about 1 GB of
  memory. Confirmation chooses nothing. A new offline `ALLOWED` entry is the user's.
- This map is planned in its own worktree, on `plan/v0.6`, until the user merges it.

## Decisions so far

- [Where explore's search departs from AutoML's best practice](issues/01-automl-best-practice.md): sound at
  its core; the Target gate, the main-effect rule and the proof asked of an option are the main gaps.
- [Finding interactions no main effect points to](issues/02-finding-interactions.md): keep the pair ranking,
  drop the main-effect rule, and add a scan of every pair; the Validation test is then the narrow place.
- [Tracing a Unit between datasets, and joining Nodes for prediction](issues/03-joining-nodes.md): join
  summaries known before each row's cutoff onto the Target's rows; test and show every key; three
  faults found in effects.
- [Testing whether one Node's effect depends on another](issues/04-effects-that-depend-on-another-node.md): one
  model with curved main effects, every pair tried counted, the modifier settled before the exposure; a
  fourth fault found in effects.
- [How others make a model reproducible](issues/05-replayable-exports.md): one generated script per model,
  weights as plain arrays, and a run that records what its libraries chose, since a seed isn't enough.
- [Can every model be replayed](issues/07-can-every-model-replay.md): all 25 on the same computer; on another
  processor four things break, and mending them moves published numbers once.
- [What explore misses across Nodes](issues/06-planted-interactions-across-nodes.md): joining matters most; drop the main-effect
  rule but keep the proof on Validation; the Target gate and the median miss throw out real models.
- [How much proof an option needs](issues/10-how-much-proof.md): lists as today, pairs proven on Validation, models
  against the Target's own shares by the average miss, and the Target gate only warns.
- [How explore reads several Nodes](issues/08-how-nodes-are-joined.md): raw columns joined onto the Target's rows, as known before the outcome;
  suspicious data is marked, never repaired.
- [How interactions enter the search](issues/09-how-interactions-enter-the-search.md): no main effect asked, proof on Validation, 10 places, no scan.
- [What effects says when Nodes interact or the graph is wrong](issues/11-effects-and-the-graph-s-questions.md): every pair the timing allows, counted; the
  graph's estimate first.
- [What a Replay script looks like](issues/12-the-replay-script-s-shape.md): the user's draft, one file a model, and one that predicts.
- [How a published number is traced](issues/13-tracing-every-number.md): one trace a run. D26 later replaced the run's own proof of its scripts;
  a script itself only reports what differs.

## The build

**Closed on 2026-12-30, at version 0.6.0 on dev.** What was left to a later version is in [0.7's notes](../eda-helper-v0.7/handoff-notes.md).
[Ticket 47](issues/47-pick-up-0.6-here.md) has the one check still to read: the first nightly on this code.

Written 2026-12-24, tickets 14 to 30, with 31 to 39 added the same day by [D23](decisions.md#d23---the-topics-left-open-join-06). None starts before 0.5 is done, and each checks its Files against
`dev` first, since 0.5 still moves them.

| Line | Tickets, in order |
|---|---|
| The search | [14](issues/14-pairs-need-no-main-effect.md), [15](issues/15-a-model-beats-the-baseline-by-its-average-miss.md) |
| Nodes in explore | [16](issues/16-links-between-datasets-and-their-evidence.md), [17](issues/17-explore-reads-every-nodes-columns.md), then [18](issues/18-summaries-compete-with-the-last-value.md) and [19](issues/19-what-each-node-adds.md) |
| Replay | [20](issues/20-a-run-saves-its-versions.md), [21](issues/21-raw-data-is-hashed-and-every-file-traced.md), [22](issues/22-two-fits-that-stop-short.md), [23](issues/23-weights-anyone-can-open.md), [24](issues/24-the-first-replay-script.md), [25](issues/25-every-model-and-feature-replays.md), [26](issues/26-a-script-that-predicts-new-rows.md), [27](issues/27-every-run-writes-its-scripts.md) |
| Effects | [28](issues/28-effects-that-depend-on-another-node.md), [29](issues/29-when-data-and-graph-disagree.md) |
| Added by D23 | [31](issues/31-the-search-plan-reads-its-budget-as-the-search-does.md), [32](issues/32-effects-reads-its-nodes-through-links.md), [33](issues/33-what-a-units-history-adds.md), [34](issues/34-effects-and-experiments-replay.md), [35](issues/35-the-other-workflows-replay.md), [36](issues/36-when-each-predictor-became-known.md), [37](issues/37-faster-tests-on-github.md), [39](issues/39-v1s-release-findings.md) |
| Added by D24 | [40](issues/40-the-overlay-is-an-option-of-every-report.md), [41](issues/41-two-reports-on-the-same-data-for-the-user.md) |
| Added by D27 and D28 | [43](issues/43-the-search-on-data-shaped-like-real-data.md), then [42](issues/42-models-pick-their-scaling.md) |
| Added by D31 | [44](issues/44-the-run-log.md), [45](issues/45-reading-the-run-log.md) |
| Close | [30](issues/30-the-guides-and-copilot-files-for-0.6.md), then [38](issues/38-speeds-measured-on-an-idle-computer.md) |

### The order they are built in

The user, 2026-12-24: build every ticket, once 0.5 is done. At most three at once, each in its own worktree, so no
two that share a file run together and no more than two or three touch explore. A wave starts when the one before it
is merged and its nearby tests pass. `CHANGES.md` and `CONTEXT.md` are shared by all, so the maintainer settles them
at each merge.

**Nothing of 0.6 is built until 0.5 is done.** The user, 2026-12-24: "Wait until .5 is done". Done means that CI passes
on dev: the user isn't exporting 0.5 to `main`. The build then starts from dev as it stands and merges to dev.

| Wave | Tickets | Why they wait |
|---|---|---|
| 1 | 14, 15, 28 | |
| 2 | 16, 20, 22 | 16 shares `run_file.py` with 15; 20 shares `model_cards.py` with 14 |
| 3 | 17, 21, 23 | 17 needs 16; 21 needs 20; 23 shares the registry with 16 and 20 |
| 4 | 18, 24, 29 | 18 needs 15 and 17; 24 needs 20, 21 and 23; 29 needs 28 |
| 5 | 19, 25, 31, 43 | 19 shares the Report's explore pages with 18; 25 needs 17, 22 and 24; 31 shares `run_plan.py` with 15 and 17; 43 can start at once, and its measuring comes first |
| 6 | 26, 32, 37 | 26 shares its module with 25; 32 needs 16 and 29; 37 can fill any earlier gap |
| 6b | 44 | after 19, 36 and 25's first part; the rest of 25 and every later script is built on it |
| 7 | 27, 33 | 27 needs 25 and 26, and starts no process (D26); 33 needs 18, 25 and 26 |
| 8 | 34, 36, 42 | 34 needs 27 and 32; 36 shares `run_file.py` with 32 and `run_plan.py` with 27; 42 needs 25 and 43, and shares the search's files with 33 |
| 9 | 35, 40, 45 | 35 needs 34; 40 shares `run_file.py` with 36 |
| 9b | 46 | the faults the source check of the guide found; before 30, 41 and 38 |
| 10 | 30 | needs all but 38 and 41 |
| 11 | 41 | the finished code, for the user to read |
| 12 | 38 | last, on an idle computer |

## Not yet specified

- **A time-to-event Target in effects,** by a Cox model with the drawn graph's adjustment set (0.2's fog).
- **Making an experiment's design,** where today the Toolbox reads one the person made (0.2's fog).

## Out of scope

- The five faults 01, 03 and 04 found in the Target gate and in effects. The user put them in 0.5, as its
  tickets 82 to 86.
- Editing a user's Causal graph for them (D03).
