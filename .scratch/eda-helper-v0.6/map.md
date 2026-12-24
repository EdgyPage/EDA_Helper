# EDA Helper 0.6: explore that lets the data speak across Nodes, and models anyone can replay

Label: wayfinder:map
Status: open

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
- [How a published number is traced](issues/13-tracing-every-number.md): one trace a run, and a run proves its scripts before it publishes;
  a script itself only reports what differs.

## The build

Written 2026-12-24, tickets 14 to 30. None starts before 0.5's tickets are closed, and each checks its Files against
`dev` first, since 0.5 still moves them.

| Line | Tickets, in order |
|---|---|
| The search | [14](issues/14-pairs-need-no-main-effect.md), [15](issues/15-a-model-beats-the-baseline-by-its-average-miss.md) |
| Nodes in explore | [16](issues/16-links-between-datasets-and-their-evidence.md), [17](issues/17-explore-reads-every-nodes-columns.md), then [18](issues/18-summaries-compete-with-the-last-value.md) and [19](issues/19-what-each-node-adds.md) |
| Replay | [20](issues/20-a-run-saves-its-versions.md), [21](issues/21-raw-data-is-hashed-and-every-file-traced.md), [22](issues/22-two-fits-that-stop-short.md), [23](issues/23-weights-anyone-can-open.md), [24](issues/24-the-first-replay-script.md), [25](issues/25-every-model-and-feature-replays.md), [26](issues/26-a-script-that-predicts-new-rows.md), [27](issues/27-a-run-proves-its-scripts.md) |
| Effects | [28](issues/28-effects-that-depend-on-another-node.md), [29](issues/29-when-data-and-graph-disagree.md) |
| Close | [30](issues/30-the-guides-and-copilot-files-for-0.6.md) |

### The order they are built in

The user, 2026-12-24: build every ticket once 0.5 is done. At most three at once, each in its own worktree, so no
two that share a file run together and no more than two or three touch explore. A wave starts when the one before it
is merged and its nearby tests pass. `CHANGES.md` and `CONTEXT.md` are shared by all, so the maintainer settles them
at each merge.

**0.6 merges on `build/v0.6`, not on dev,** until 0.5 is exported or the user says otherwise: the export takes dev as it
stands. The branch starts from dev once 0.5's 87, 88 and 89 are closed, and takes dev's later 0.5 fixes by merging dev
in between waves. Builds pause while 0.5's Runtime profile is measured, since that needs an idle machine.

| Wave | Tickets | Why they wait |
|---|---|---|
| 1 | 14, 15, 28 | |
| 2 | 16, 20, 22 | 16 shares `run_file.py` with 15; 20 shares `model_cards.py` with 14 |
| 3 | 17, 21, 23 | 17 needs 16; 21 needs 20; 23 shares the registry with 16 and 20 |
| 4 | 18, 24, 29 | 18 needs 15 and 17; 24 needs 20, 21 and 23; 29 needs 28 |
| 5 | 19, 25 | 19 shares the Report's explore pages with 18; 25 needs 17, 22 and 24 |
| 6 | 26 | shares its module with 25 |
| 7 | 27 | needs 25 and 26 |
| 8 | 30 | needs all of them |

## Not yet specified

- **More than one row per Unit.** Whether explore should also read events, or sequences of them.
- **Replay beyond explore.** Whether effects, forecast and the other Workflows get Replay scripts.
- **Effects on 16's reader**, in place of its own Unit table.
- **Studies made before 0.6**, whose runs hold no Raw data hash.

## Out of scope

- The five faults 01, 03 and 04 found in the Target gate and in effects. The user put them in 0.5, as its
  tickets 82 to 86.
- Changing the leakage audit. 0.5's D32 keeps it for a separate decision.
- Editing a user's Causal graph for them (D03).
