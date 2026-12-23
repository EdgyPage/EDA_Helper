# 52: Four Predictor screens, each an option of the predictors stage

Type: task
Status: resolved
Blocked by: 27, 50, 60, 69

## What to build

[D26](../decisions.md#d26---no-screen-is-assumed-every-one-is-measured-and-models-are-read-by-their-size),
as [27](27-verifying-the-noise-funnel.md) verified it
([findings](../research/27-noise-funnel.md), part 2). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): the predictors stage has
more options, so its choice, and the searched models' Predictors, scores and picks, can move.
It is stated where the result is read and in `CHANGES.md`, and it opens the version item for
0.5.0 (D01).

Four screens, each found sound by 27 (false keeps on noise bounded), each run once per
Target on the Training rows, its survivors VIF-pruned at 10 (`collinearity`'s pruning, as
the "pruned" option is) and offered as one more option of the predictors stage beside
"full", "pruned" and "elastic_net". Identical lists are fitted once and carry every name
that made them. The stage's rule is 60's: "full" unless another list is shown better by
the paired Validation interval. Every list stays measured and reported.

| Option | What it keeps | Its test | Its cost a Target |
|---|---|---|---|
| `grid` | the test grid's one-Predictor tests, BH-adjusted p <= 0.05 | the grid's own | nothing new: the grid has run |
| `mutual_information` | mutual information of 10 equal-count bins against the Target | 50's shuffle test, one pooled null of 1,999 copies per bin shape (with a Unit key, one per Predictor), then BH | 1,999 re-scorings per shape, or per Predictor with a Unit key |
| `relief` | RReliefF: 500 query rows, 10 neighbours, Manhattan distance on scaled differences | 50's shuffle test, 999 copies of the fixed neighbour table, then BH | one neighbour search, 999 re-scorings |
| `stability` | stability selection: an L1 path (lasso, or L1 logistic for yes/no) over 12 penalties on 25 complementary half-sample pairs, kept where chosen in 75% | Meinshausen and Buhlmann's bound, q = floor(sqrt(0.5 p)), so the expected false keeps <= 1 | 50 L1 paths |

What 27 measured (planted sources and the orders data, 2k, 5k and 20k rows, 232 samples
past the screens):

- **False keeps.** On pure-noise Targets, any Predictor kept: grid 2/80, mutual information
  3/80, ReliefF 5/80 = 0.06 (0.03 to 0.14), stability 0/80. Beside real Predictors, the
  share of each noise Predictor kept: 0.019, 0.020, 0.004, 0.
- **Misses, the interaction pair named.** The grid and stability miss the interaction-only
  scenario `e_clear` in every sample; mutual information and ReliefF find it in every
  sample. Every screen misses the planted interaction-only pair (`i1`, `i2`, a product of
  signs) beside other real Predictors. ReliefF misses scenario `b`'s weak Leads, and
  stability most Leads of the mixed designs: they keep short lists.
- **Alone, no screen is safe as the only list:** the best full-list model refitted on a
  screen's survivors was no worse on Confirmation in 0.77 (grid), 0.87 (mutual
  information), 0.55 (ReliefF) and 0.49 (stability) of samples. As options beside "full",
  that is no harm: 60's rule keeps "full" unless a screen's list is shown better.
- **Searching over the screens** (D26's gain): a search restricted to one screen's option
  beside "full" and "pruned" was worse on Confirmation (paired) than the search over every
  option in 19 samples for the grid and stability alone, 5 for mutual information, 0 for
  ReliefF, and better in at most 1. The search's pick used each option: full 58, pruned 63,
  mutual information 53, grid 32, ReliefF 23, stability 12 (an option may carry several
  names).

**Not this ticket: shadow Predictors (Boruta's idea).** 27 found them unsound as written:
any Predictor kept on 11/80 noise Targets, 0.23 at 2k rows. A noise Predictor that happens
to relate to this sample's Target beats fresh shadows in every fit. Made sound by a Target
shuffle as its null, it may return as an option; that is new research.

## Files

- `eda_helper/steps_explore_models.py`: the options, their deduplication, and their place in
  the predictors stage's table.
- The Statistics guide: the entries for mutual information, ReliefF and stability selection
  each say "No Workflow runs it yet", which this ticket makes untrue.
- `CHANGES.md` (the line below), and this ticket.

## Done when

- The tests pass. The byte check runs against this ticket's base; each difference is in the
  predictors stage's table or a pick it moved, and the ticket lists them.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the new options' wording, and its report is linked here.

`CHANGES.md` line:

- **Four more Predictor lists are tried.** Explore's search now also tries the Predictors
  kept by four screens (one-Predictor tests, mutual information, ReliefF and stability
  selection), each with a stated chance of keeping noise. A list is used only where it is
  shown better on rows the models haven't seen.

## Comments

- 2026-12-22, maintainer: [69](69-the-screens-module.md) builds `screens.py`, its tests and its guide entries. This ticket keeps the rest: `screens.grid(rows, ranking)`, `mutual_information(rows)`, `relief(rows)` and `stability(rows)` each give a `Screen`, whose `kept` and `pruned` lists it offers.

- 2026-12-22, maintainer, from 69 ([its reader](../reports/69-beginner-reader.md)). Settled:
  stability selection reads a stated sample of at most 50,000 Training rows, as the elastic net
  does, and says so where the list is shown. A Target of three or more classes is read one class
  against the rest, and a half chooses a Predictor when any class's fit does. Still to write in
  the guide entries, now that a user meets them: how to read a ReliefF score for a number, and a
  negative one (stop 2); how few Predictors and how many rows make ReliefF miss one (3); what
  fits that didn't settle mean (9); that a screen's list is shown before and after VIF pruning
  with nothing to decide (14); and that the search tries every list and chooses by Validation (20).
- The byte check now includes an explore run with the guided search on.

- 2026-12-23, maintainer. Built beside 72, which owns `target_gate.py`, `shuffle_test.py` and the
  gate's functions in `steps_explore_models.py`. Leave those alone. State
  `Screen.unconverged_fits` where it isn't 0.

- Tests phase. `test_steps_explore_search.py` (from `test_each_screen_runs_once_and_...`) tests
  the seam `steps_explore_models.models`, which calls `screens.grid`, `mutual_information`,
  `relief` and `stability` through the module once a Target and offers each one's `pruned` list.
  `test_screens.py` holds the three guide entries to name the predictors stage. Pinned: an option
  has the first name of its list, in the order "full", "pruned", "elastic_net", then the ticket's
  table; the stages table's new column `same_list_as` holds the other names, joined by ", ", and
  "" where there are none; an empty list is not offered; without the test grid's result there is
  no `grid` option; the `grid` screen also reads the declared hypotheses' table
  (`table:tests-ranked-<target>-declared`), or it would drop the Predictors they name; a changed
  list is fitted again; the path's Artifacts state stability's sample (from
  `screens.STABILITY_ROWS`, only where it is smaller than the Training rows) and its unconverged
  fits (only where not 0). A throwaway build in the scratch folder passed the new search tests,
  the guide's three aside. 60's tests of the rule now run with every screen keeping nothing
  (`screens_keep_nothing`), and its tied study's elastic net list is the full list, so it is no
  longer an option there.
- For the builder: the Report writes its own stage captions and columns
  (`report_explore_leaderboards._stage_tables`, `_stage_as_shown`), so it shows neither
  `same_list_as` nor the stability sentences until that file, outside Files, reads them.
  `rules.json`'s `suite.pin` options for the predictors stage, which `search.stage_options_of` and
  the Run plan's fit counts read, don't name the screens.
- Implement phase. The search holds every list by name (`_SearchRows.lists`) and offers each
  distinct one once. Choices left open: a pin may name a list by any of its names; no screen
  runs where every searched model is pinned, as no stage would try its list; stability's sample
  and unconverged fits are in the search profile's `screens`, for the Report to read as it
  reads `memory_limit`; the stages table's caption and the Model cards say the lists are new in
  0.5. ReliefF's miss in the guide was measured with `screens.relief` on made-up data (a
  4-level site moving a number Target, beside noise numbers, normal or uniform, 3 seeds, 1,000
  and 10,000 rows): kept 0/3 beside 4 at 1,000 rows and beside 8 at 10,000; 3/3 beside 20 at
  both. `eda_helper/guide.html` is regenerated.
- Fix phase. `test_steps_explore_search.py`'s `budgeted_search`, not written by the tests phase,
  counted 4 stage fits: `full` and `elastic_net` on one Predictor, by two stand-ins. They are the
  same list, now one option, so no stage runs: it expects an empty stages table and gives the
  halving the same fits as before. The candidate counts its tests expect are unchanged.
- `test_report_overview.py::test_overview_growth_with_principal_findings` failed once, on its
  traced memory: 12,866,320 bytes at 4,096 findings, normally about 5,177,000; the 2,048 peak was
  its normal 2,542,168. It didn't fail again in reruns, with this ticket's modules loaded, and the
  ticket changes nothing it calls. `tracemalloc` counts every thread's allocations, so another
  thread's could do this (one started on purpose moved the peaks), but the source wasn't found.
  Nothing was changed for it.
- Review fixes. Fixed in `steps_explore_models.py`: Standards 2, 3 and 5, and the smells
  `with_stages` (now `run_screens`), `same_lists` (`other_names`) and `SCREENS` (gone: the search
  holds `has_screen_list`).
- Open, needs `report_explore_leaderboards.py`, outside Files (Standards 1; Spec 1 to 3):
  `_search_path_html` should show the search profile's `screens` sentences, `_stage_as_shown` the
  `same_list_as` names, and `_stage_tables` the change that `SCREENS_CHANGE` states.
- Open, needs `rules.json` and `run_plan.py`, outside Files (Standards 4; Spec 4):
  `suite.pin.predictors` doesn't name the screens, so the Run plan leaves out up to 8 stage fits a
  Target (4 lists by 2 stand-ins) and the screens' own work. The Run file's check reads the same
  options, so a person can't pin a screen's list either.
- Standards 4, the growth evidence: `screens.py` is unchanged here, so 69's ratios and its rerun
  command stand for each screen's time and peak. This ticket adds, per searched Target, one call
  of each screen (counted by `test_each_screen_runs_once_and_...`) and at most 8 stage fits, on
  the stages' capped Training sample. The scaling tests were not rerun in this phase.
- Declined, the `GRID_STEP` and `table:tests-ranked` smell: a step importing a Report module for
  one name would turn the layers round, `PRUNING_STEP` beside it is the same pattern, and a shared
  home for the ids is a refactor of files outside Files.
- Spec 5, the byte check and the beginner reader, is the finish phase's.
- Wording phase: the beginner reader's report is
  [reports/52-beginner-reader.md](../reports/52-beginner-reader.md) (its absolute path written
  with `<user folder>`). Fixed: in the three guide entries, the lists' names (part of stop 5),
  the pruning paragraph (6), the ReliefF miss (7) and pair weights (8), the search record's file
  and "converged" (9); in `steps_explore_models.py`, the Model card says what happened to its
  model first, and `mutual_information` has its gloss (10). The guide is rebuilt. Left, outside
  Files: the Report's table and leaderboard (1 to 4, 11), `guided-search.md` (5) and pinning a
  screen's list (12). Left for the user, as they change a claim: a rule for a ReliefF miss (7), a
  number for "many" (9), and the over-claiming sentences.
- Finish phase, the byte check:
  [4a252f7 against e9ca4fd](../../byte-check/4a252f7-e9ca4fd.md), 310 of 3,044 files differ, all
  of them in the searched explore run. The other six Workflows and the explore run without a
  search are byte-equal. The check shows only each file's first difference, so the searched run
  was built again at both commits, and its stages, rungs, search path, leaderboard, model scores,
  search profile and Model cards were compared in full. Both searched Targets changed:
  - `order_value`, stages table: `grid`, `mutual_information`, `relief` and `stability` are new
    rows for both stand-ins, and no old row's score moved. `ols` keeps `full`. Gradient boosting
    takes `mutual_information` (43.54 against `full`'s 47.70; the gain is 4.157, its interval
    0.7869 to 5.735). So `gradient_boosting (searched 2)` and `random_forest (searched 2)` are
    new, 26 models and not 24, and the first is slot 1 (44.65) ahead of
    `gradient_boosting (pruned)` (45.33). The 24 others keep their scores.
  - `late`, stages table: there was no predictors stage; there is one now, with `full`, `grid`
    and `mutual_information`. `logit` keeps `full`. Gradient boosting takes `grid` (AUC 0.627
    against 0.585; the gain's interval is from below 0.001 to 0.083), a list of two Predictors.
    The new stage's fits come out of the same budget: the search tries 3 candidates, not 5, and
    1 of gradient boosting's enters the first rung, not 3. `gradient_boosting (searched 1)` then
    scores 0.627, not 0.644, and falls from slot 2 to 3. Slot 1, `logit (full)`, is unchanged,
    as is every other model's score.
  - What reads those follows: the winner checks, segments, error bins, Confirmation rows, claims
    (370, not 356), Run summary and Report pages. The other Model cards change only in the
    Target's recorded lists and, on a searched card, the paragraph on how its list was chosen.
  - 115 of stability selection's fits for `order_value` didn't converge, as its profile states.
- Finish phase, answers to "Done when": D30 already set 0.5.0, so no version item is opened, as
  60 answered. The beginner reader's report is linked above.
