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

- **Nothing is built until 0.6 is merged and CI passes on dev** (D01). Tickets that only measure can start sooner on the
  user's word: 53 and 34 now. Each checks its claims about the code against current `dev`, and says which commit.
- **The search is built from 53's** ([D76](decisions.md#d76---the-search-is-built-from-53s)), since 2026-12-31. One Validation part stays the judge ([D77](decisions.md#d77---what-judges-a-small-table)). Whether the rows are enough is asked once, at the final check ([D78](decisions.md#d78---power-is-asked-once-at-the-final-check)): [61](issues/61-enough-rows-and-the-split-as-settings.md) builds it now, with its switch and level in the Run file, and 15 keeps it.
- **Measured before built.** Rules and limits are written in the ticket before its main run. The research so far is small probes
  outside the Toolbox. Papers it marks as abstract or part are opened before a ticket rests on them.
- **Learned on Training, chosen on Validation, checked once on Confirmation.** Breaks, Segments and routes included.
- **Evidence decides what is searched next** (D29). No step sweeps a grid that an earlier, cheaper check has ruled out.
- **The bar is relative** (D34): at least match a naive grid search on fresh rows, preferably exceed it, with less search.
- **What is found is said** (D31): in the Report, the Run log and the register alike, with "can't tell" as an honest answer.
- **A new option stands beside the raw one.** It replaces nothing until Validation shows it better.
- **Every feature or split ships with its Replay step,** its Run log row and its guide entry, in the same ticket.
- **Size.** Measuring uses about 10,000 rows or fewer (58: 20,000). No run reads more rows than the example Study without the user's OK.
- **Measurements run by `tools/side_by_side.py`** (D32), at no more processes than the machine has to spare. No ticket writes its own runner.
- Research runs on `research/v07-<ticket>` branches that are never merged. Its ticket and tables come back, and its scripts
  stay on the branch, since they break the repo's style rules. A builder reads them there with `git show <branch>:<path>`. Keep those branches.
- New words enter `CONTEXT.md` with their first build ticket: model set, decision, branch, move, Routed model, break, register and the new sense of Model identifier.
- **Codex's code is a source, not a base** (D47). Each builder reads the piece its ticket names, with `git show research/v07-transfer:<path>`, says in the ticket what was taken and what was left and why, and writes it again
  to `docs/agents/standards.md`. Nothing is merged from it: its older scripts break the style check in 582 places. Where 03, 04 or 28 measured a better way, theirs is built.
- **Tidy as you go.** A builder who finds the search doing one thing in two places mends it in a commit of its own, or writes it in the Comments of the ticket that owns the file.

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

## The one search

One search finds the best model for a Segment, and calls itself for each Segment it finds ([D46](decisions.md#d46---one-search-that-calls-itself)). A **branch** is a set of rows and the model that serves them. The first branch is all rows. A branch may read only the columns the Causal graph allows its Target: those of its own Node and of every Node upstream ([D48](decisions.md#d48---guided-search-is-the-graph-search-and-the-causal-graph-is-its-input)).

**At a branch,** on its own Training rows:

1. **Fit the plain model** on every column, and its parent's model fitted again on these rows. Both stay as rivals to the end.
2. **Ask the residuals whether anything is missed,** along every column. If nothing is, stop here.
3. **Let the residuals name the moves:** a ratio, a flag, breaks, a curve between breaks, or a split. Rank them by a cheap score, and fit only the few best.
4. **Take the best move that earns its place.** A ratio, flag, break or curve changes this branch's model: go back to 2. A split makes two or more branches: each goes to 1.
5. **Stop** when nothing earns its place, too few rows are left, or a limit the user set is reached.

**Then once, from the outermost branches back:** a branch keeps its own model only where Validation shows it better than its parent's, on the same rows. Splits that didn't pay are taken away.

**Then every model the search may use is tried in each branch that is left,** and the set as a whole meets its rivals: one model for all rows, and one with slopes that vary by Segment. It is frozen and checked once on Confirmation.

**The search runs three times, by which models it may use** ([D52](decisions.md#d52---three-searches-by-which-models-each-may-use)): **readable** ones, **black-box** ones, then **both**. Each may find other Segments. An analyst who must explain takes the first, and one who must be right takes the best. What makes a Segment is said in readable columns in all three.

```mermaid
flowchart TD
  A[A branch: rows and a model] --> B{Do the residuals show anything missed?}
  B -- no --> P[Prune from the outermost branches back, on Validation]
  B -- yes --> C[Rank the moves, fit the few best]
  C -- ratio, flag, break or curve --> B
  C -- split --> A
  C -- nothing earns its place --> P
  P --> S[Every kind of model in each branch left]
  S --> R[The set against its rivals, then Confirmation once]
```

| Part | Ticket |
|---|---|
| The order, the rounds, and one budget for false finds | [41](issues/41-the-one-search-measured-whole.md) |
| The branch and the shape of a move | [40](issues/40-one-search-any-rows-can-run.md) |
| The columns a branch may read | [42](issues/42-the-causal-graph-says-which-columns.md) |
| When a move or a branch earns its place | [32](issues/32-protect-the-plain-reference.md) |
| Whether the rows are enough to tell, asked once at the end, and the share of rows in each part | [61](issues/61-enough-rows-and-the-split-as-settings.md) |
| The moves | [06](issues/06-transforms-are-chosen-in-explore.md), [07](issues/07-ratios-near-zero-and-both-ways.md), [08](issues/08-flags-beside-the-number.md), [10](issues/10-breaks-as-features.md), [09](issues/09-the-shape-against-the-target.md), [13](issues/13-a-search-for-each-category.md), [14](issues/14-segments-found-by-the-data.md) |
| Seeing the search, and seeing its models | [43](issues/43-watch-the-search-from-its-log.md), [44](issues/44-look-at-the-models-themselves.md) |
| The three sets and their rivals | [15](issues/15-the-router-and-its-rivals.md) |
| Its record, and making any of it again | [05](issues/05-every-tested-model-has-a-number.md), [30](issues/30-path-through-the-run-log.md), [18](issues/18-a-script-for-any-tested-model.md) |

**The Causal graph is an input, not what is searched.** [34](issues/34-timed-upstream-forecasts.md) asks whether the forecast of an upstream step that hasn't happened yet may join as one more move.

## The build

**61 tickets:** 28 done, five to measure, 15 to build, ten for after, three for 0.8. In this order:

| Work | Tickets | Purpose |
|---|---|---|
| Measure first, before 0.6 is done | [53](issues/53-the-moves-the-search-lacks.md), [34](issues/34-timed-upstream-forecasts.md), [54](issues/54-when-a-segment-is-too-like-another.md), [55](issues/55-what-one-segment-can-teach-another.md), [57](issues/57-has-the-work-been-done.md), [56](issues/56-running-sums-for-child-fits.md), [58](issues/58-power-as-a-stop-condition.md), [59](issues/59-what-judges-a-small-table.md), [60](issues/60-the-deeper-joined-columns.md) | Which moves the search lacks. Whether an earlier step's forecast may join. How like a searched Segment a new one must be to be passed over, after 53, whether one can guide the search of another, how a branch knows that its work is done, what judges a small table, and whether deeper joined columns pay. All but 34, 54 to 57 are done, and none of those holds anything up. |
| Join and make room | [39](issues/39-join-the-finished-0.6.md), [40](issues/40-one-search-any-rows-can-run.md), [52](issues/52-every-move-has-one-shape.md) | 0.6 and this plan on one dev. Then the refactor: one search that any rows can run, and one shape for every move, with nothing changed for the user. |
| Mend what 0.6's Reports got wrong, beside 40 | [49](issues/49-weekly-charts-say-which-weeks-they-hold.md), [50](issues/50-explore-pages-that-say-what-is-so.md) | Weekly charts across missing weeks, points never flagged, and pages that say what isn't so. No fit or choice changes. |
| Number and record | [05](issues/05-every-tested-model-has-a-number.md), [30](issues/30-path-through-the-run-log.md), [31](issues/31-raw-statistics-in-replay.md), [45](issues/45-a-performance-log-of-every-model.md) | Every fit has a number, every branch a record, every score its raw counts, and one log says how well each model did. |
| Enough rows, and the split, next by the user's word | [61](issues/61-enough-rows-and-the-split-as-settings.md) | Whether this run's rows could have confirmed the model found, asked once where the search chooses what serves, with its switch and level in the Run file beside the shares of the split. It is built beside 07, and the maintainer joins the three files they share. |
| Controls | [42](issues/42-the-causal-graph-says-which-columns.md), [26](issues/26-alarms-with-nothing-behind-them.md), [12](issues/12-rows-indexed-by-segment.md) | The columns a branch may read, false alarms, and the rows of any branch. |
| The moves within a branch | [06](issues/06-transforms-are-chosen-in-explore.md), [07](issues/07-ratios-near-zero-and-both-ways.md), [08](issues/08-flags-beside-the-number.md), [10](issues/10-breaks-as-features.md), [09](issues/09-the-shape-against-the-target.md) | Transforms, ratios, flags, breaks, then curves between the breaks. |
| The move that calls the search again | [13](issues/13-a-search-for-each-category.md), [14](issues/14-segments-found-by-the-data.md) | Splits the user names, then splits the data asks for. |
| One set of models | [15](issues/15-the-router-and-its-rivals.md), [17](issues/17-new-rows-go-to-their-model.md), [18](issues/18-a-script-for-any-tested-model.md) | Chosen once and frozen, new rows served, any fit or branch made again. |
| Said and shown | [37](issues/37-independent-relationship-checks.md), [11](issues/11-breaks-in-the-report.md), [16](issues/16-segments-side-by-side.md), [43](issues/43-watch-the-search-from-its-log.md), [44](issues/44-look-at-the-models-themselves.md) | Which parts held up, the shapes, the Segments, how the search went, and the models themselves. |
| Checked whole | [19](issues/19-the-adversarial-set-again.md), [20](issues/20-the-guides-and-copilot-files.md) | The finished build against its rivals, then the guides. |
| After the main build (D02) | [21](issues/21-does-the-order-of-rows-still-add.md), [22](issues/22-leads-that-only-reflect-size.md), [23](issues/23-row-weights-work-or-go.md), [24](issues/24-time-to-event-in-effects.md), [25](issues/25-what-06-measured-and-left.md), [27](issues/27-effects-of-a-category-exposure.md), [29](issues/29-experiments-with-centre-points-and-blocks.md), [35](issues/35-arima-differencing.md), [47](issues/47-the-speeds-on-an-idle-computer.md), [48](issues/48-what-the-last-readers-of-0.6-found.md) | Each decided on its own. |
| 0.8 (D50) | [33](issues/33-explain-one-prediction.md), [36](issues/36-business-cost-and-decision-policies.md), [38](issues/38-unified-report-and-sharing.md) | One row's what-if page, choosing by cost, the shared copy. |
| Done | [01](issues/01-the-adversarial-set.md), [02](issues/02-ratios-and-the-order-of-steps.md), [03](issues/03-counting-and-placing-breaks.md), [04](issues/04-finding-segments-that-need-their-own-model.md), [28](issues/28-ratios-for-yes-no-targets.md), [32](issues/32-protect-the-plain-reference.md), [41](issues/41-the-one-search-measured-whole.md), [49](issues/49-weekly-charts-say-which-weeks-they-hold.md), [50](issues/50-explore-pages-that-say-what-is-so.md) | The seven measurements the build rests on, and what 0.6's Reports got wrong. |

## From agreement to acceptance

| Decision | Primary owners | Acceptance example |
|---|---|---|
| [D36](decisions.md#d36---q1) · Set and fit identity | [05](issues/05-every-tested-model-has-a-number.md), [30](issues/30-path-through-the-run-log.md), [18](issues/18-a-script-for-any-tested-model.md) | One fit reused by two sets has one number and two references. |
| [D37](decisions.md#d37---q2) · One frozen record | [30](issues/30-path-through-the-run-log.md), [17](issues/17-new-rows-go-to-their-model.md), [18](issues/18-a-script-for-any-tested-model.md) | Reformatting the Report leaves forecasts unchanged. Re-evaluation creates a separate record. |
| [D38](decisions.md#d38---q3) · Who served each row | [15](issues/15-the-router-and-its-rivals.md), [16](issues/16-segments-side-by-side.md), [17](issues/17-new-rows-go-to-their-model.md), [31](issues/31-raw-statistics-in-replay.md) | Each exclusive partition reconciles. Paired rows distinguish a change in prediction from a change in loss. |
| [D39](decisions.md#d39---q4) · Fair competition | [13](issues/13-a-search-for-each-category.md), [14](issues/14-segments-found-by-the-data.md), [15](issues/15-the-router-and-its-rivals.md), [32](issues/32-protect-the-plain-reference.md) | Compare local and complete strategies using the same eligible inputs and rows. Prefer simplicity under uncertainty. |
| [D40](decisions.md#d40---q5) · Costs and policies | [31](issues/31-raw-statistics-in-replay.md), [32](issues/32-protect-the-plain-reference.md), [36](issues/36-business-cost-and-decision-policies.md) | Cost changes the winning set only on opt-in. The same probabilities can support several thresholds. |
| [D41](decisions.md#d41---q6) · Domain and fallback | [08](issues/08-flags-beside-the-number.md), [10](issues/10-breaks-as-features.md), [15](issues/15-the-router-and-its-rivals.md), [17](issues/17-new-rows-go-to-their-model.md), [33](issues/33-explain-one-prediction.md) | A supported losing child retains its serving ancestor. An unsupported route uses the flagged root. |
| [D42](decisions.md#d42---q7) · Reproducible statistics | [18](issues/18-a-script-for-any-tested-model.md), [31](issues/31-raw-statistics-in-replay.md), [36](issues/36-business-cost-and-decision-policies.md) | Replay reconstructs paired errors and denominators without giving rejected fits a new evaluation stage. |
| [D43](decisions.md#d43---q8) · Local and shared Reports | [11](issues/11-breaks-in-the-report.md), [16](issues/16-segments-side-by-side.md), [33](issues/33-explain-one-prediction.md), [38](issues/38-unified-report-and-sharing.md) | Changing a copied input leaves the original intact. A shared copy discloses no real trace. |
| [D44](decisions.md#d44---q9) · Independent evidence | [19](issues/19-the-adversarial-set-again.md), [26](issues/26-alarms-with-nothing-behind-them.md), [37](issues/37-independent-relationship-checks.md) | A disputed component is flagged. The frozen set, decision policy, routes and forecasts stay unchanged. |

Almost all of these touch explore, so no more than two or three run at once, and none that share a file. Waves are set when 0.6
is merged, since its last tickets still move the search's files.

## Out of scope

- Queue counts made from timestamps (D07), and Targets of several classes for breaks and routing (D08).
- Routing between models of separate runs (D12).
