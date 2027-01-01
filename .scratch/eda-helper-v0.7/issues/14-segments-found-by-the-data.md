# 14: Segments found by the data

Type: task
Status: open
Blocked by: 09, 13, 41, 46, 53, 59, 60

Design decisions · [D39](../decisions.md#d39---q4), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the split move, and with it the search calls itself: each side of a split is a branch that runs the whole search again.

**Revise automatic segmentation.** Fit the shared shape before residual nomination. Check residuals along each allowed column, including within each side. Grow first and prune after, as below. Retest the proposed store minimum and the 17/40 over-split bend case. Include hidden numeric and multi-level interactions or explicitly state their exclusion. Test nested gates, common-cause controls, heteroscedastic noise, no split and the null-table limit.

04's procedure, as `routing: "auto"` ([D13](../decisions.md#d13---the-users-own-categories-and-a-route-that-lets-the-data-speak), [D21](../decisions.md#d21---splits-nest)).

- Segments found on Training by how the Target responds, on any column known before the outcome, made ones such as "weekend" included.
- **Grow, then prune.** Growing reads Training alone and goes on below a split that hasn't yet paid, within the limits on rows and depth. Then,
  from the leaves up, a split stays only where it proves itself on Validation, on the rows it has left (D15, by 32's rule). Stopping at a first
  split that doesn't win loses what hides under it: on a crossed weekend Codex's search caught 53.8 and 04's 98.7.
- **The limit** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)): `most_segments` is `"unrestricted"`, the default, or a whole number from 1. The fewest rows for a Segment, about 400 by 04, holds at every setting. A
  limit that stopped a split that would have paid is said in the Report and the Run log.
- The full search over every model the search may use runs only in the branches left after pruning (D15). The readable, black-box and both-kinds searches each grow and prune their own ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)).
- Each Segment's rule is a short list of conditions in plain words, kept in the register and the Run log, with its rows and its top
  Predictors ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)).
- Where nothing proves itself there is one model for all rows, and the Report says what was tried.
- **Built from 53's search** ([D76](../decisions.md#d76---the-search-is-built-from-53s)), by section 10 of [53](53-the-moves-the-search-lacks.md#comments): one order, whichever is worth more on Training first; the set of flags as one category offered to the splits; and a split kept where its branches' models gain on Validation and either the plain lines do too or the gain is over 1.28 standard errors.
- **A Segment has an ID,** made from its rows in every part of the Split, as a 16-byte hash and never a mask of rows. It names the Segment in the log. No cache is built on it.
- **Depth has guards, and the Report says where one stopped something:** the fewest rows in a part, a bar that halves with each split along a path (at most 8, since a chance is read from 999 draws), and made columns of at most three steps.
- **A part that keeps four fifths of its parent's rows starts from its parent's model alone,** if [54](54-when-a-segment-is-too-like-another.md) confirms it: 11% less computing for 0.07 points.

- **From 04:** a small store is placed in a Segment only with about 8 rows or more, since at 4 rows placing looked harmful. The procedure as measured had no such
  floor, so measure it here on fresh seeds.
- **A bend inside one kind of store** got a part too many in 17 of 40 tables. Try running 03's search again inside each part before splitting it further.
- Splits hidden behind a number, or a category of three levels or more, aren't looked for. The Report says so.

## Files

A new module beside `segments.py`, `steps_explore_search.py`, `run_log/actions.py`, `replay_functions.py`, `replay_recipe.py`,
`tools/toolbox_registry.py`, tests, the guide, `CHANGES.md`.

## Done when

- Compare each child on its own Validation rows with the currently serving ancestor. Preserve the reason and exact evidence for opening or stopping at each depth. Test that no rejected nomination consumes Confirmation.
- 01's tables of store kinds and weekends: how often they are found is here, and no more than 5% of tables with nothing planted are split.
- Scripts make a flat and a nested split again. The scaling tests for the step pass.
- The confirming run of [research 06](../research/06-dynamic-programming-search.md) is passed on seeds no version has seen, with the Toolbox's own search, beside 53's.

## Comments

- 2026-12-30, from [41](41-the-one-search-measured-whole.md#answer), **build steps 2 to 6 of its Answer.** The recursion is worth 2.0 points (1.3 to 2.8) on made tables, most where one split sits inside another, and nothing with a yes in 2%. It finds the exact Segments a little less often than one pass does (75 of 108 against 84), so the Report shouldn't say
  that a Segment's edge is certain. A child has two starts, its own search and its parent's terms. A split must gain by its branches' own models and by the lines that asked for it.

- 2026-12-30, by [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data): before this is done, run the Toolbox's search on a part of Codex's tables beside its loop. A group where ours is behind is a finding here, and not left for 19.
- 2026-12-30, by [D62](../decisions.md#d62---how-a-branch-finds-its-own-columns): the lines of a split, and slopes that vary, have a ridge of 1. A child finds its columns by 51's steps on its own rows, beside its parent's terms fitted again.
- 2026-12-30, by [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row): the trigger, the scores of a split, its place and its parts' models read every Training row. 04 found that memory grows as the rows times the 999 draws: draw them in blocks.
- 2026-12-30, by [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more): a child's rows are cut from its parent's, and the trigger's bar halves with each level: 20%, 10%, 5% and so on. This replaces step 2's 20% at every level in 41's Answer. Each stop goes in the Run log with its level, its rows, its bar and what it scored. Test that the rows of a level's branches never overlap and are all their parent's, and that a split that passes at level 1 is refused at level 3 on the same evidence.
- 2026-12-30, by [D67](../decisions.md#d67---effects-and-splits-each-get-their-own-way-at-a-level-provisional): the order of effects and splits at a level waits on 53's three orders. Whichever is taken, keep a part's search by its rows and the effects already applied, as a set, for the length of one Target's search, and say in the Run log where a kept one was used.
- 2026-12-30, by [D71](../decisions.md#d71---steps-that-come-to-the-same-are-never-made-twice): a made column's key is its values on a standard scale with a fixed sign, compared within a tolerance, and its name is the agreed form of [research 06](../research/06-dynamic-programming-search.md#3-steps-that-commute-on-combined-transforms). Test each rule there on made rows, equal pairs and pairs that only look equal. The Run log says how many offers met one already made.
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): the notes above on D67, D68, D69 and D70 are answered and no longer asked for: no cache, no second way, no likeness. D66 and D71 stand.
- 2026-12-31, by the user's decision in [D78](../decisions.md#d78---power-is-asked-once-at-the-final-check), the power rule is at the final check only: nothing of it is built here. No step and no split is stopped for want of power.

- 2027-01-01, from 58, **to look into before this is built:** with a yes in 2%, 53's search recovers 84.6 at 20,000 rows and 90.4 on the same plans at 10,000, another draw. Two tables whose meter fails carry most of it: the rival without the column is served at 10,000 rows and not at 20,000. 25 tables don't show the difference to be real. 53's two counts (40 and 20 of the rarer outcome) stay: power doesn't stand in for them.

- 2027-01-01: 59 is closed. One Validation part judges every step, as 53 has it, and nothing is built for folds.
