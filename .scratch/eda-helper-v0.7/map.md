# EDA Helper 0.7: the shape of a relation, and the model for each kind of row

Label: wayfinder:map
Status: open

Charted 2026-12-26 with the user, while 0.6's last tickets were being built. Every decision is in
[the decision log](decisions.md), and what 0.6 left is in [its handoff notes](handoff-notes.md).
Where the work stands, and what is next, is in [the handoff](handoff.md).

## Destination

Explore finds how each Predictor bends the Target, however gnarly, and which rows follow a different rule. Any model it tests
can be made again without the Toolbox, and new rows go to the model shown to serve them best.

## Notes

**Read first, every ticket.** `AGENTS.md`; `CONTEXT.md`; `docs/agents/working-rules.md`; [the decision log](decisions.md);
[01](research/01-feature-engineering-and-tipping-points.md) and [02](research/02-routing-and-several-breaks.md) of the research.

- **Nothing is built until 0.6 is merged and CI passes on dev** (D01). Tickets 01 to 04 only measure, and can start sooner on the
  user's word. Each checks its claims about the code against current `dev`, and says which commit.
- **Measured before built.** Rules and limits are written in the ticket before its main run. The research so far is small probes
  outside the Toolbox. Papers it marks as abstract or part are opened before a ticket rests on them.
- **Learned on Training, chosen on Validation, checked once on Confirmation.** Breaks, Segments and routes included.
- **Evidence decides what is searched next** (D29). No step sweeps a grid that an earlier, cheaper check has ruled out.
- **The bar is relative** (D34): at least match a naive grid search on fresh rows, preferably exceed it, with less search.
- **What is found is said** (D31): in the Report, the Run log and the register alike, with "can't tell" as an honest answer.
- **A new option stands beside the raw one.** It replaces nothing until Validation shows it better.
- **Every feature or split ships with its Replay step,** its Run log row and its guide entry, in the same ticket.
- **Size.** Measuring uses about 10,000 rows or fewer. No run reads more rows than the example Study without the user's OK.
- **Measurements run by `tools/side_by_side.py`** (D32), at no more processes than the machine has to spare. No ticket writes its own runner.
- Research runs on `research/v07-<ticket>` branches that are never merged. Its ticket and tables come back, and its scripts
  stay on the branch, since they break the repo's style rules. A builder reads them there with `git show <branch>:<path>`. Keep those branches.
- New words enter `CONTEXT.md` with their first build ticket: Routed model, break, register, and the new sense of Model identifier.

## Decisions so far

- [Finding Segments](issues/04-finding-segments-that-need-their-own-model.md): the residuals say whether to split and where. It matches the strongest of four naive grids for a small part of the
  cost and beats the other three, and splits 0.7% of tables where one model is right.
- [Ratios and the order of steps](issues/02-ratios-and-the-order-of-steps.md) and [ratios for yes/no Targets](issues/28-ratios-for-yes-no-targets.md): offer every form and floor, rank them by likelihood without fitting
  them, and fit at most about 10. That beats a grid of every form for both Target types. Against the strongest grid, with a yes in 10% of rows, a match isn't shown.
- [Counting and placing breaks](issues/03-counting-and-placing-breaks.md): one pass scores every place, and only what a line is shown to miss is searched. It
  beats the naive grid slightly on fresh rows at a small part of the cost, and finds something in 1% of tables with nothing planted.
- [The adversarial set](issues/01-the-adversarial-set.md): today explore picks a model in 178 of 180 planted curves and breaks and draws the right
  curve in 17. No better choice among today's models would do: the features are missing.
- [Feature engineering and tipping points](research/01-feature-engineering-and-tipping-points.md): judge a transform by the
  relation to the Target; the curve can be recovered, the exact chain seldom; a hinge catches what a line misses.
- [Methods for breaks and Segments](research/03-methods-for-breaks-and-segments.md): place breaks exactly, count them by a searched
  bootstrap or BIC, and remove each store's own level before looking for Segments.
- [Several breaks and routing](research/02-routing-and-several-breaks.md): place all breaks together; group places by how the
  Target responds; the running sum of residuals finds where a line fails, and a normality test doesn't.

## The build

| Line | Tickets, in order |
|---|---|
| Measuring | [01](issues/01-the-adversarial-set.md), then [02](issues/02-ratios-and-the-order-of-steps.md), [03](issues/03-counting-and-placing-breaks.md), [04](issues/04-finding-segments-that-need-their-own-model.md), [28](issues/28-ratios-for-yes-no-targets.md) |
| Names | [05](issues/05-every-tested-model-has-a-number.md), then [26](issues/26-alarms-with-nothing-behind-them.md) |
| Transforms and ratios | [06](issues/06-transforms-are-chosen-in-explore.md), [07](issues/07-ratios-near-zero-and-both-ways.md), [08](issues/08-flags-beside-the-number.md), [10](issues/10-breaks-as-features.md), then [09](issues/09-the-shape-against-the-target.md) (D29) |
| Breaks in the Report | [11](issues/11-breaks-in-the-report.md) |
| Routing | [12](issues/12-rows-indexed-by-segment.md), [13](issues/13-a-search-for-each-category.md), [14](issues/14-segments-found-by-the-data.md), [15](issues/15-the-router-and-its-rivals.md), [16](issues/16-segments-side-by-side.md) |
| Replay | [17](issues/17-new-rows-go-to-their-model.md), [18](issues/18-a-script-for-any-tested-model.md) |
| Close | [19](issues/19-the-adversarial-set-again.md), [20](issues/20-the-guides-and-copilot-files.md) |
| After the main build (D02) | [21](issues/21-does-the-order-of-rows-still-add.md), [22](issues/22-leads-that-only-reflect-size.md), [23](issues/23-row-weights-work-or-go.md), [24](issues/24-time-to-event-in-effects.md), [25](issues/25-what-06-measured-and-left.md), [27](issues/27-effects-of-a-category-exposure.md), [29](issues/29-experiments-with-centre-points-and-blocks.md) |

Almost all of these touch explore, so no more than two or three run at once, and none that share a file. Waves are set when 0.6
is merged, since its last tickets still move the search's files.

## Out of scope

- Queue counts made from timestamps (D07), and Targets of several classes for breaks and routing (D08).
- Routing between models of separate runs (D12).
