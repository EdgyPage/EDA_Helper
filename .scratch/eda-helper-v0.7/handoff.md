# EDA Helper 0.7 handoff, 2026-12-29

**One map, made from this plan and Codex's (D45).** It is built round [one search that calls itself](map.md#the-one-search) (D46), limited by the Causal graph (D48), and runs three times: readable models, black-box ones, then both (D52). 53 tickets: 15 done, three that can measure now ([46](issues/46-harder-tables-to-break-the-search.md), [41](issues/41-the-one-search-measured-whole.md), [34](issues/34-timed-upstream-forecasts.md)), 23 to build, ten for after and three moved to 0.8 (D50).
Building starts with [39](issues/39-join-the-finished-0.6.md), once 0.6 is finished and CI passes on dev (D01), and then the refactor, [40](issues/40-one-search-any-rows-can-run.md) (D47).

Read the [decision log](decisions.md), especially [D36–D44](decisions.md#design-review-of-2026-12-28), and the [working rules](../../docs/agents/working-rules.md). Preserve the [0.6 handoff notes](handoff-notes.md), including dev’s ARIMA note.

## What the user settled

- A set is a complete prediction strategy in one run. A fit can belong to several sets. Record every attempt, decision and branch in one Run log. The Report explains, the prediction script serves from the frozen record and Replay checks independently.
- Compare local and complete rivals on matching rows and eligible information. Keep strong plain and shared alternatives. Prefer simplicity when the improvement is uncertain. A business cost may select a set only when the user opts in. Record the objective separately from every decision policy.
- A supported losing child retains its validated serving ancestor. Unseen, missing or unsupported routes use the flagged all-row model. A missing scoring input or invalid transform refuses that row. Preserve the option to record the all-row prediction alongside the selected prediction.
- Keep raw statistics and reproducible paired checks at every stage actually reached. The local inspector reconstructs the full eligible path and allows changed inputs on a copy. Review linked content and suppress sensitive detail before sharing.
- **If a component fails independent verification, keep the frozen model and flag that component.** No refitting, selection, threshold adjustment or rerouting on Confirmation. Show conflicting evidence. Reconsider the design only in a separate evaluation with fresh evidence.

## Work added in the design review (33, 36 and 38 are now 0.8's, D50)

[36](issues/36-business-cost-and-decision-policies.md) owns the objective and cost policies, [37](issues/37-independent-relationship-checks.md) owns independent component verification and [38](issues/38-unified-report-and-sharing.md) connects the offline Report and protects shared copies. [33](issues/33-explain-one-prediction.md) owns local inspection. [31](issues/31-raw-statistics-in-replay.md) owns raw and paired scores. [32](issues/32-protect-the-plain-reference.md) measures candidate losses, practical margins and stability. The user settled the preference for simpler alternatives. Neither a numerical margin nor a universal small-group suppression threshold was prescribed.

## What 0.7 is for

Explore finds how each Predictor bends the Target, and which rows follow a different rule. New rows go to the model shown to serve them best, and
any tested model can be made again without the Toolbox. The user's own case is a warehouse that runs smoothly until something backs up, and stores
that fail for different reasons.

**The bar (D34, D35):** at least match a naive grid search on fresh rows, preferably exceed it, with less search. Cost is judged by how it grows,
and not by wall time. One limit is absolute: something found in at most 5% of tables where nothing is planted.

## What was found

All on made tables whose true function is known, so 100% caught is the best any model could do. Unless said, 5,000 rows and a signal of 20%.
The maintainer recomputed each headline from the raw results, and ran 03 and 04 again on seeds no one had used.

| | New method | Naive grid | Search |
|---|---|---|---|
| Curves and breaks ([03](issues/03-counting-and-placing-breaks.md)) | right curve 95%, 98.4 caught | 87%, 0.7 less caught (0.2 to 1.5) | 17 to 170 times less CPU |
| Segments ([04](issues/04-finding-segments-that-need-their-own-model.md)) | 98.7 caught | 98.5, the strongest of four grids: a match | about 250 fits, not 70 million |
| Ratios ([28](issues/28-ratios-for-yes-no-targets.md)) | 88.9 caught | 87.9, the strongest of three grids | about 8 fits, not 500 or more |

On most single tables the methods tie. The gain is in the search.

- **Today's Toolbox ([01](issues/01-the-adversarial-set.md)):** a model is picked in 178 of 180 tables with a curve or break, and the right curve drawn in 17. It can't say how many breaks there are or
  where, nor which rows follow another Predictor. With nothing planted it finds something in 22% of yes/no tables and 4% of number ones, and
  proposes bins in 98 of 100. [26](issues/26-alarms-with-nothing-behind-them.md) mends the alarms.
- **Breaks:** test whether a line misses anything, place all breaks together, then try transforms only where something is still missed. One whole
  curve is always the rival. The **takeoff point**, where the relation starts to climb fast, is within 10 percentiles in 91% of tables, and leads in the Report (D30).
- **Segments:** one model caught 55 where rows truly follow different rules. The model's residuals say whether to split, read along every column and never as one average
  (D33), and the breaks and the ordered stores say where. 0.7% of 2,900 tables were split wrongly.
- **Ratios:** offer every form and floor, rank them by likelihood without fitting them, and fit about 10 at most. [02](issues/02-ratios-and-the-order-of-steps.md)'s first list fell short on yes/no Targets, and 28's
  replaces it. Make ratios from raw columns, before any transform.

## What is not known yet

- **The complete 0.7 product procedure has yet to run end to end.** That is [19](issues/19-the-adversarial-set-again.md)'s. No whole explore search was run with the new ratios.
- For ratios with a yes in 10% of rows, a match with the strongest grid isn't shown (+0.8, -0.5 to 2.0).
- The original measurements left gaps for missing values, correlated columns, large studies, multiple classes and store-specific breaks. Preserve D08 and the row limits in the map.
- **It can't see past the data.** A break beyond the range seen isn't found, and the takeoff point moves with the range.
- **An average over a varying number of rows fakes a break** (40 of 40) unless that number is offered as a column (1 of 100).
- A Segment needs about 400 rows, or 800 where the split is hidden behind another column. A small store needs about 8 to be placed.
- A bend inside one kind of store got a part too many in 17 of 40 tables.

## What is next, in order

1. Measure, as the user agreed (D50): [32](issues/32-protect-the-plain-reference.md) is done, and its rule is D55. [41](issues/41-the-one-search-measured-whole.md) is done (D58). [51](issues/51-columns-that-repeat-each-other.md) is done (D62). 46's tables are scored (D63). Next, 53 measures the moves that are missing. [34](issues/34-timed-upstream-forecasts.md) and [46](issues/46-harder-tables-to-break-the-search.md), the harder tables, can run beside it. None touches product code.
2. When 0.6 is finished: [39](issues/39-join-the-finished-0.6.md), then [40](issues/40-one-search-any-rows-can-run.md).
3. Then the order in [the map](map.md#the-build). At most two or three tickets in explore at once, and none that share a file.
4. After 20, decide on each of the rest (D02).

## How to use Codex's work

Everything is on `research/v07-transfer` at `85c054f7`, with a guide in its `HANDOFF.md`. The maintainer ran it from a clean copy: its four graph examples, 24 saved runs of its residual loop and both packets came out the same, and
its 1,159 research tests pass with the evidence archive restored. The archive, `v07-agreed-evidence.zip`, is in Codex's own app folder, with a copy in `../EDA_Helper-evidence/` beside the repo's folder. 32's raw results are there too, as `v07-32-main-results.zip`.

It is a source and not a base (D47, and the map's Notes). What to take and what to leave is in [the review](research/04-review-of-codex-s-work.md#what-to-take-and-what-not). In its study 51 a plain model on every column often beat its guided search on
public tables. In its scheduling examples the router is given columns the shared model isn't. 32 and 41 keep both in view.

## Acceptance examples

1. From the numeric packet, trace row 960 from fit 3 to 35 to 44. Hold other inputs fixed and change volume from 60 to 61. The serving number changes from 37 to 44 and the prediction from 51.2593 to 69.1526. Show the exact rule and loss comparison on the eligible rows. A winning log workload term in West still needs its own evidence.
2. At the ordinary 0.5 threshold, Boolean Confirmation has 192 rows. The all-row and routed sets both catch 69 of 90 positives. Of the 90, each gains 17 positives missed by the other. Across all rows, routing corrects 57 errors and introduces 24. Show the paired counts alongside the two standalone matrices. Precision for the routed set is 69/85. Its sensitivity is 69/90.
3. On a fixture with an unsupported relationship in a selected set, verify that the flag appears while the winner, routing, thresholds, Confirmation decisions and predictions remain identical. A synthetic row may be inspected in the shared copy. A private trace cannot be recovered from its payload or linked evidence.

The first two are reproducible examples from the research handoff. Their shared equations lack routing inputs, so the differences include access to information. Ticket 32 must compare equally informed strategies. The third example is a required product test.

## Where things are

| What | Where |
|---|---|
| This plan | branch `plan/v0.7`, worktree `.claude/worktrees/v07-plan`. Local, never pushed |
| The generator | `tests/toolbox/adversarial_studies.py`: 37 plans, each with its truth |
| Running measurements | `tools/side_by_side.py` (D32). It never ships |
| 03's procedure | `git show research/v07-03-breaks:.scratch/eda-helper-v0.7/research/03-scripts/shapes.py` |
| 04's procedure | `research/v07-04-segments`, `04-scripts/segments.py` in the same folder |
| 28's rule | `research/v07-28-yes-no-ratios`, `28-scripts/rule.py` in the same folder |
| 01's harness, 02's scripts | `research/v07-01-adversarial-set`, `research/v07-02-ratios` |
| Codex's work | `research/v07-transfer` at `85c054f7`. Start at its `HANDOFF.md`. `research/v07-joint-search` holds the raw results, uncommitted |

- **Keep those branches and worktrees.** They are local, never merged, and retain the original research scripts.
- Keep the working research trees intact. The handoff kit includes a separate evidence archive with generators and the saved results.
- Raw results are in the session's `<scratchpad>` and, for 01, untracked in its worktree. They may be cleared. The scripts and seeds make them again.
- Seeds used: 01 2027; 02 202; 03 30 and 303; 04 40 and 404; 28 28 to 30 and 2828; the maintainer's checks 909 and 919. A new test takes others.

## Waiting on the user

- Pushing `dev`, once 0.6 is done.
- The word to merge `plan/v0.7` into `dev`, and to start building.
- About how often the failures they care about happen. The original tests used half and 10% of rows. Include a 2% stress case in 19 independently of any additional user-specific rate.

## How the user wants to work

- 0.6's session has priority on this machine: at most 2 processes a ticket, at the lowest priority, until they say otherwise.
- No naive grid searches (D29). Rules are written and committed before a main run, and a missed mark is never reworded into a pass.
- Plain words, short answers, and the figures checked before they are reported.
