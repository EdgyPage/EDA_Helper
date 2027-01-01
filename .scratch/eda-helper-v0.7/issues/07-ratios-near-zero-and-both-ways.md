# 07: Ratios near zero, and both ways round

Type: task
Status: open
Blocked by: 02, 06, 28, 32, 53

Design decisions · [D37](../decisions.md#d37---q2), [D44](../decisions.md#d44---q9)

## What to build

**In the one search:** the ratio move. The residuals of the branch's model nominate it, 28's rule ranks it, and few are fitted. A ratio that lost on all rows is offered again inside a Segment.

**Replace the old ratio shortlist.** Keep both directions, share, log ratio, site-relative peak, sign, the zero pair and the saved Training floor. Reproduce 28’s joint gate and ranking for every supported Target. Record the evidence used at each stage. Resolve where 28 spends Validation before implementing it. Leave shape naming to 10 and 11. Include changed units, low denominators, the older positive-training rule, skew and rare yes cases. Test against the strongest grid with 10% yes, where matching is still open.

What 02 and 28 settled of [D11](../decisions.md#d11---ratios-provisional).

- Ratios both ways round, the share `a / (a + b)`, and the log ratio if 02 keeps it. All from raw columns, before any scaling.
- The floor below the line, learned on Training and saved with the feature. A smaller size is raised to it, keeping its sign, and 0 over
  0 is 0. No pair is left out for a zero or a negative value, so `positive_training` goes.
- A column relative to its own site's usual peak, by 02's rule.
- A ratio is offered beside its two columns, never in their place.
- 02's rule for the places and the proof.

- The Report says "ratio" only where its slope also passes beside bent columns (02): a listed ratio often stands for a curve in one column.
- Explore's whole search is run before and after on 01's Studies, which 02 didn't do.

- **28's rule replaces 02's short list** for every Target type. 03's shapes decide whether the Report may call a feature a ratio, and never whether it may predict.
- Lines alone listed a ratio in 4 of 40 number tables, too few to say whether it is over 5%. Measure that here on more.

## Files

`interactions.py`, `suite_transforms.py`, `rules.json`, `run_file.py`, `replay_functions.py`, `replay_recipe.py`, `dashboard.py`, tests,
the guide, `CHANGES.md`.

## Done when

- A reader can follow both raw sources, the denominator rule and invalid inputs to each retained ratio. Treat its predictive selection and support for the named relationship as separate fields.
- Tests: each kind of low column in 0.6's ticket 43; the same answer in other units; new rows floored by Training's floor; a
  site never seen; an older saved ratio replays as it did.
- Each form's script matches in a Python without the Toolbox.

## Comments
- 2026-12-30, by [D63](../decisions.md#d63---where-the-search-breaks): **products, sums and differences are kept beside ratios.** Today's Toolbox has them (`rules.json`'s operations) and this ticket spoke of ratios alone. More than one a branch, where 53 shows that it pays.
- 2026-12-30, by [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row): a ratio's cheap score, its floor and its fit read every Training row, and not the 200,000 of today's screen (`interactions.SCREEN_ROWS`).
- 2026-12-30, by [D71](../decisions.md#d71---steps-that-come-to-the-same-are-never-made-twice): offer no ratio or product that the rules of [research 06](../research/06-dynamic-programming-search.md#3-steps-that-commute-on-combined-transforms) call nothing new beside the branch's columns. A ratio's floor is part of its name, since a shift inside a ratio doesn't commute.
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): build 53's joined columns, by its section 10 (07). [60](60-the-deeper-joined-columns.md) says whether the deeper ones join them: keep the menu and the count of its offers each in one place, so that they can.
- 2027-01-01: [60](60-the-deeper-joined-columns.md) is done and its move isn't taken. Build 53's joined columns as they are; nothing waits for the deeper ones.
- 2027-01-01, maintainer, before the tests phase, **what is ready, and what to build first.**
  - *The build is 53's section 10 (07), steps (a) to (g).* Its working code is `moves.py` (`Pool`, `Gate`, `Joined`, `Wider`) on the branch `research/v07-53-moves`, which stands on 28's and 46's scripts: read them with `git show` (in Git Bash, set `MSYS_NO_PATHCONV=1`), carry the arithmetic over and not the files. Where an older line of this ticket and those steps differ, the steps win.
  - *Where it plugs in:* `moves.Move`, beside 06's and 08's flags in `steps_explore_search_moves.py`. 08 is the nearest pattern: a made column beside its sources, found on every Training row, saved as a `RoteFeature`, logged by `option_offered` and `option_chosen`, and made the same way by a Model card, the batch predictor and Replay. Put the forms and their arithmetic in a module of their own, not in `interactions.py`, which is 1,700 lines.
  - *One function makes each form* for the search, a later step, the batch predictor and Replay: its sources, which is below the line, the floor and how many Training rows it raised, the weights and the place of a bend in a sum.
  - *28 spends Validation* in the choice (e) and in keeping the column (f). Put what judges in one place: 59 may change it, and nothing else of this ticket should move with it.
  - *Until 14* the branches are all rows and the given categories. A ratio offered again inside a Segment is 14's. Until 10, a bend is made only for a weighted sum, since 53's own shapes aren't built.
  - *Today's pairwise screen* (`interactions.screen_of` and its Proposals) offers products and ratios too. Say which of it this move replaces in the search, and leave no second way to make one.
  - *False finds:* on 300 empty tables of each kind of Target, some with four rows a Unit, a joined column is taken in at most 5%. 53 had 2 in 600. Hold a smaller number of them in the quick tests, and the rest in a slow one.
  - *Scale:* score the pairs in blocks, with a scaling test at twice the columns and twice the rows. Two processes at most in any script of your own, and no limit on a run's time in the Toolbox.
  - *Before any full-suite run*, run `ruff check .` and the tests near the change. A whole standard run takes about 25 minutes with 14 workers on an idle machine, and was cut off at 90 minutes with four while others ran.
