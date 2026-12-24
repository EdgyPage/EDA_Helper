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

## Not yet specified

- **The build tickets**, and which go first. They wait on every design ticket below.
- **More than one row per Unit.** Whether explore should also read events, or sequences of them,
  rather than one row per Unit. It hangs on how Nodes are joined.
- **Replay beyond explore.** Whether effects, forecast and the other Workflows get Replay scripts.
- **What the Report shows** for a finding that crosses Nodes, and where it links a Replay script.
- **Run cost.** What the wider search costs, and what 0.5's Runtime profile says it may spend.
- **Studies made before 0.6**, whose runs hold no Raw data hash.

## Out of scope

- The five faults 01, 03 and 04 found in the Target gate and in effects. The user put them in 0.5, as its
  tickets 82 to 86.
- Changing the leakage audit. 0.5's D32 keeps it for a separate decision.
- Editing a user's Causal graph for them (D03).
