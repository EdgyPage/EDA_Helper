# 61: Enough rows to tell, and the split, as settings

Type: task
Status: open
Blocked by: 58

Design decisions · [D78](../decisions.md#d78---power-is-asked-once-at-the-final-check), [D77](../decisions.md#d77---what-judges-a-small-table), [D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said), [D32](../decisions.md#d32---measurements-run-side-by-side-on-dev-alone)

The user, 2027-01-01, in the research session: "Design the power rule, power rule only on last step, and the
training/validation split as configurable parameters in the program setup and let's close this issue out. Make it a
ticket, add it to the map near the front, and we can let the other session build it."

What was measured is in [58](58-power-as-a-stop-condition.md) and in research 06, sections 14.4 to 14.6, on the branch
`claude/research-v07-dp-search-c589e7`. This ticket is the design for the build. It takes the power question out of
[15](15-the-router-and-its-rivals.md), so that it is built now and 15 keeps it.

## What to build

**One question, asked where the search decides that a model serves in place of the baseline.** Validation must still
show that the model beats the baseline, as today. Beside that, the search asks whether this run's Validation rows had
a fair chance of confirming a model that good. Where they had not, the baseline serves, and the Report says that the
rows are too few and about how many would do. It is asked of no move, no split and no other replacement.

**Three settings in the Run file.** Two are new, and their names are proposals for the maintainer to confirm:

| Key | Default | Allowed | What it is |
|---|---|---|---|
| `suite.enough_rows` | `"final_check"` | `"final_check"` or `"off"` | Whether the question is asked, and where. `"off"` is the search without it |
| `suite.enough_rows_level` | `0.8` | a number above 0 and below 1; 0.5 to 0.8 runs with no warning | The chance of being confirmed that a model must have had |
| `split.shares` | `[0.6, 0.2, 0.2]` | as today | The share of rows in Training, Validation and Confirmation. **It is in the Run file and on the Dashboard already, and nothing is added to it.** The question reads the rows it leaves |

- **A named place and not true or false,** so the Run file says where the question is asked. The form that also stops
  moves and splits was measured and loses recovery (-3.5 at 5,000 rows at this level, 58), so it is no value of this
  setting. If it is ever asked for, it is one more value and no new key.
- **The level is a setting,** where 58's Answer made it a constant. Two levels were measured, a half and 80%, and the
  user chose 80%. A value outside 0.5 to 0.8 runs as written with a warning that says only those two were measured, as
  `objective.confidence` does for its own range.
- Both new keys are filled at their defaults in a Run file written before them (`LATER_KEYS`), have their refusal and
  warning sentences in `rules.json`, and have a field each on the Dashboard beside the other `suite` settings.

**The formula, carried over as it is.** `expected` and `needed` in `06-scripts/power53.py` on the research branch (read
it with `git show`, and carry the arithmetic over, not the file). One function in the Toolbox makes the figure for the
search, the Report and Replay.

- It reads four things: the model's gain over the baseline on its Training rows, in twice the log likelihood (for a
  number, the fall in summed squared error over the model's own mean squared error on Training); how many constants the
  model fits beyond the baseline's one; the Training rows it was fitted on and the Validation rows it is judged on; and
  the bar Validation sets at that place, in standard errors.
- The gain expected on Validation is the Training gain less 2 a constant, times Validation's rows over Training's. Its
  standard error is twice the square root of that gain plus 2 a constant on the same scale. The chance of passing the
  bar, by the normal curve, is the model's power.
- `needed` is how many times the rows it would take, Training and Validation alike, to reach the level. It gives no
  figure where Training shows nothing to confirm once the constants are counted.
- **Figures for the tests,** from the formula: with 600 Training rows and 200 of Validation, a gain of 38 on Training,
  3 constants and a bar of 1, the power is 0.69 and `needed` is 1.44. With twice the rows and twice the gain it is
  0.91. A gain of 2 a constant at no bar is a power of exactly a half, and `needed` gives no figure.

**The split.** The rows of each part are set by `split`, as today. The question reads the run's own counts of Training
and Validation rows at the place it is asked, after the split's method, floors, buffers and any sampling. It reads
neither the shares nor a constant, so it holds for a split by the person's own column and for one cut by time.

- **The shares bear on the answer,** and the guide says so with this example, which is the formula's arithmetic and not
  a measurement. Take 1,000 rows for Training and Validation together and a model that gains 0.06 a Training row with 3
  constants, at a bar of 1. With 700 and 100 rows its power is 0.52, with 600 and 200 it is 0.67, and with 500 and 300
  it is 0.76.
- **No default changes.** Grown one at a time, more Training rows brought about three and a half times what more
  Validation rows brought (research 06, 14.4). No run traded one for the other at a fixed count of rows, so nothing
  here says which shares recover more, and the Toolbox recommends none.

**What is said and recorded** (D31):

- *The Run log:* one row each time the question is asked: the model's number, the rows of each part, the gain on
  Training, the constants, the bar, the power, the level, `needed`, and whether the baseline was kept for it. Replay
  makes the power again from those figures.
- *The Report,* where the baseline was kept, a sentence with the run's own three figures. The wording is a proposal for
  the beginner reader: "Too few rows to tell. On rows like these a model as good as the one found would be confirmed
  about 6 times in 10, and the search asks for 8. The baseline is used in its place. About twice the rows would do."
  Where `needed` gives no figure, the last sentence is left out.
- *With the setting off,* the Report says nothing of it, and the Run log has no such row.

## Where it plugs in

My reading of `dev` at `8b7b23ef`; the builder checks it and writes here what was found.

- **Today** the search judges each model's best fit against the baseline on Validation in round 3
  (`steps_explore_search_rounds._judged_models_of`), at `suite.rounds` "one" and "shrink". A model whose gain isn't
  shown is dropped with a sentence that says why. The question is asked there, of each model that round would keep. One
  under the level is dropped the same way, with the sentence above. Where none is left, the baseline serves, as it does
  today where no model is shown to beat it. At "gate" and "off" no model is judged against the baseline, so nothing is
  asked.
- **The bar.** In the research a model had to pass a bar of 1 to 1.28 standard errors. Round 3 asks that an interval at
  the run's confidence lie wholly above 0. Take the bar to be the normal's quantile for that interval, as round 3 sets
  it for the Target at hand. That pairing was not measured. The measurement under Done when is what holds it.
- **In 15,** when the final choice is built from 53's (`judging.served`), the question goes with it: at each call where
  the average is what stands, and for what is served at the very end, as step 1 of 58's Answer lists them. 15 moves the
  call and builds nothing else of this.

## Files

`run_file.py`, `rules.json`, `dashboard.py`, a small module of its own for the formula, `steps_explore_search_rounds.py`,
`steps_explore_run_log_search.py`, the explore Report's page of dropped models, `replay_functions.py`,
`tools/toolbox_registry.py`, tests, the Statistics guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- **Off is the search as it was:** the byte check passes against the commit before this ticket, with
  `suite.enough_rows` at `"off"` in each of its runs.
- **On changes nothing where nothing is under the level:** on a made table where every ask passes, the Report folder
  and the Data packet are the same on and off, but for the Run log's rows of this question. In the research this held
  on every table checked: the 967 small ones where nothing was stopped, and all 400 from 2,500 rows up.
- **A made table with four yeses** is served the baseline, with the sentence and its three figures.
- **The settings:** each new key's default, an older Run file read with them filled in, each refusal, and the warning
  for a level outside 0.5 to 0.8. The Dashboard writes and reads both.
- **The split:** the same made rows under `split.shares` of `[0.7, 0.1, 0.2]` and of `[0.5, 0.3, 0.2]` give the formula
  the row counts of each run, and the power it returns is the formula's for those counts. A run split by a column of
  the person's own, with uneven parts, reads its own counts too.
- **The formula's figures** above, and the power made again by Replay from a Run log row.
- **Measured on the Toolbox's own search, on and off,** by `tools/side_by_side.py` (D32), with its marks written here
  before the run, on seeds no run has used, at 10,000 rows or fewer:
  1. on made tables with nothing planted, a model is served on no more tables with the question than without, and on
     at most 5%;
  2. at 5,000 rows, on tables with something planted, the signal recovered (45's log) with the question at least
     matches it without: the paired difference's interval lies wholly above -0.5;
  3. shown and not a mark: the same at 600 and 1,200 rows, and how many tables with a true plain line are served the
     baseline.

  A missed mark is written as missed and goes to the user. What the research found, on 53's search: a model served on
  3 tables of 312 with nothing planted in place of 21; no table of 400 changed from 2,500 rows up; at 1,200 rows -0.35
  on the plainer plans (-0.81 to +0.00); 8 fewer true plain lines served of 288; no fold of seven real tables changed.
- The code review, the beginner reader's report on the settings, the sentence and the guide entry, and no open drift
  item.

## Not in this ticket

- Power asked of a move or a split. Measured, and it loses recovery (58).
- What judges a step. It stays one Validation part ([59](59-what-judges-a-small-table.md)). Under folds this question
  would have to be written again.
- Any change to how the split is made, or to its defaults.

## Comments

- 2027-01-01, from the research session: **this shares `rules.json`, `run_file.py` and `dashboard.py` with
  [07](07-ratios-near-zero-and-both-ways.md),** which is being built. By the map's rule that no two tickets at once
  share a file, it starts when 07 has landed, or takes those three files after it.
- 2027-01-01, from the research session: **what the research did not cover,** so that the build's own measurement is
  read with it in mind. The figures are 53's search's, with its bars in standard errors, and not round 3's intervals.
  No real table had a model stopped, so what the question does on a real table with little in it has not been seen.
  Where rows share a Unit and the truth is plain lines, something beyond a line was still served on 6 to 8 tables of
  144, and this question does not mend that.

- 2027-01-01, maintainer, before the tests phase:
  - *The names stand:* `suite.enough_rows` ("final_check" or "off") and `suite.enough_rows_level` (0.8).
  - *It is built beside 07,* since the user wants it near the front. Keep the edits to `rules.json`, `run_file.py` and `dashboard.py` small and in one place each: the maintainer joins them with 07's, and builds `dashboard.html` and `guide.html` again.
  - *The split's shares* are a setting already (`split.shares`), and on the Dashboard. Check that a person finds them and the two new ones without hunting, and say in the guide how the three bear on each other.
  - *The measurement in Done when* is run by `tools/side_by_side.py`, two processes at most at Idle priority, with its marks committed in this ticket first. If it can't be finished in the build, leave it with its exact command, and the ticket open for it.
