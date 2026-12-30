# Copilot file 29: What a run's log holds (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted rows, in their words and numbers.

Objective: say which rows of a run's log answer a question, by the kind of run, and explain the rows
of an effects or an experiment run. Load this file with `28-the-run-log.md`, which gives the log's
columns, the rows a later one replaces, and how to follow a model or a column left out. For an
effects run's Report, load `06-the-causal-graph.md`; for an experiment run,
`12-an-experiment-run.md`.

## Terms

- **Causal graph**: the person's drawing of what leads to what. **Node**: one step or thing in it.
- **Exposure**: a column whose change an effects run asks about: how much would the Target change?
- **Held fixed**: a column the model reads beside the exposure, so its own changes don't count as
  the exposure's.
- **Unit**: one item followed, such as an order. **Segment**: a named group of Units.
- **Factor**: a column an experiment set at random. **Term**: a Factor, or several together.
- **Interval**: the range the data allow for a number.
- **Confirmation part**: rows held back, on which each estimate is made again once.

Any other word is defined in `17-what-a-word-means.md`.

## Words

Use the rows' wording. Never write (split by a hyphen), even where the person does: signif-icant,
pro-ves, aver-age, no eff-ect, no differ-ence ("not detected", with the interval), cau-se, dri-ves,
imp-act; nor, outside a sentence that opens "If the drawn graph is right,", eff-ect of or eff-ect on.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "is X in the log", "where does the log say X" | R1, then the run's rule |
| P2 | explore: "how were blanks filled", "which columns did it make" | W1, R2 |
| P3 | prepare: "why are rows missing", "what type is X" | R3 |
| P4 | effects: "what did it hold fixed, and why" | W2, R5 |
| P5 | effects: "how big is the effect", "why these two sites" | W3, R6, R7 |
| P6 | effects: "why is there no estimate" | R8 |
| P7 | effects: "did it hold up", "is it consistent" | W4, R9 |
| P8 | effects: "do the data fit my graph" | R10 |
| P9 | experiment: "how was it fitted", "is this Factor's effect real" | W5, R12, R13 |
| P10 | experiment: "which level was best" | W6, R14 |

## Rules

- **R1** What a log leaves out goes by the run's Workflow. A row's `action` tells it: `model_fitted`
  is explore's, `type_chosen` prepare's, `graph_read` effects' and `design_read` experiment's.
  `series_built` is forecast's, `periods_searched` periods' and `columns_described` describe's: for
  those three, load `30-more-on-what-a-log-holds.md` with 28 in place of this file.
- **R2** explore: its log doesn't hold each group of settings tried and not taken, or what the steps
  on tests, Segments and Leads chose. Blanks filled are in `fill_chosen`, Predictors made in
  `interaction_made`, and each model in `model_fitted`.
- **R3** prepare: its log holds each column's type (`type_chosen`), how the data was split
  (`split_drawn`), how many rows were left out and why (`rows_removed`), each column left out
  (`column_left_out`) and what a Cleaning script changed (`cleaning_script_run`). Prepare fills no
  blanks: explore does (`fill_chosen`).
- **R4** effects: read `graph_read` first. The person drew that graph, and every estimate under it
  is the exposure's effect only if the graph is right: open each sentence that gives one with "If the drawn graph is right,". `units_built` says how many Units there are and how many were left out, and
  `graph_searched` how far the search for a graph went. The log doesn't hold
  what the Bayesian network worked out, its what-if answers or the Markov blankets.
- **R5** `adjustment_set_chosen`: `held_fixed` lists the columns, and `reasons` says why for each. One
  that "isn't needed to remove bias" is held since it can make the interval narrower.
- **R6** `effect_estimated`: give `estimate`, `low` to `high`, `contrast_text` and the Segment. With
  `units` empty, the estimate is in the Target's own units.
- **R7** For a category, `levels_compared` names the two levels. `better` empty means no level is
  best: the second is the level with the most Units, and the first is the furthest from it. The
  `p_value` is of whether the levels differ at all, not of these two.
- **R8** `effect_not_estimated`: quote its `reason`, and say its size isn't known, never "no eff-ect". `dependence_not_tested` and `graph_not_checked`
  say the same of a test and of a check.
- **R9** On the Confirmation part, "consistent" means only that the interval from `change_low` to
  `change_high` holds 0. Give both, say what "consistent" means, and leave "confirmed" out.
- **R10** `graph_checked`: `contradicted` true means the data disagree with the graph on that pair of
  Nodes. False doesn't show that the graph is right. `graph_question_asked` holds what to settle.
- **R11** `dependence_tested`: `found` says whether the effect depends on the `modifier`. False means
  it wasn't shown: `detectable` is the smallest difference it would usually find.
- **R12** experiment: `design_read` holds the Factors, `randomization_checked` what the checks
  warned of, and `design_fitted` the model, its `effects`, and `terms_left_out` with why. The log
  doesn't hold the ANOVA table's sums of squares: the Report does.
- **R13** `term_tested`: use `adjusted_p_value`, which allows for the tests beside it, and give the
  size from `design_fitted` with it.
- **R14** `levels_compared`: `best` did best here. Name each level in `tied_for_best` too: it isn't
  shown to be worse. For a yes/no Target its numbers are shares of 1, so 0.139 is 13.9 percentage
  points.

## Worked patterns

### W1: explore, blanks

Asked how blanks in weight were filled, with no row on it pasted.

Reply: The rows you pasted don't hold it. The log does: paste the `fill_chosen` row on weight.

### W2: effects, held fixed

Row: "21, adjustment_set_chosen, items, held_fixed staff, reasons staff: It isn't needed to remove
bias if the graph is right. It is held since it can make the interval narrower.,
table:adjustment-sets".

Reply: For the estimate on items, EDA Helper held staff fixed. If the drawn graph is right, that isn't
needed to remove bias: it can make the interval narrower (row 21, table:adjustment-sets).

### W3: effects, two levels

Row: "28, effect_estimated, delivery_days, site, levels_compared south, east, better lower,
estimate 1.53, low 1.45, high 1.62, table:node-effects-delivery_days".

Reply: If the drawn graph is right, delivery_days is 1.53 higher at south than at east, with an interval
from 1.45 to 1.62. Lower is better, so east is the best site here, and south is the furthest from it
(row 28, table:node-effects-delivery_days).

### W4: effects, made again

Row: "92, confirmation, site, estimate 1.49, verdict consistent with the earlier estimate,
change_from_earlier -0.03, change_low -0.29, change_high 0.23, table:confirmation-delivery_days".

Reply: Made again on the Confirmation part, the estimate is 1.49. It differs from the earlier one by
-0.03, with an interval from -0.29 to 0.23. That holds 0, so the two are consistent, which doesn't
show that they are the same (row 92, table:confirmation-delivery_days).

### W5: experiment, a term

Row: "9, term_tested, yield, term pressure, declared false, p_value 0.03, adjusted_p_value 0.09".

Reply: Pressure's own test gives a p-value of 0.03, and 0.09 once adjusted for the tests beside it
(row 9). Paste the `design_fitted` row too: it holds the size of the effect and its interval.

### W6: experiment, the best level

Row: "12, levels_compared, yield, speed, better higher, best 20, tied_for_best 30,
table:best-level-yield-speed".

Reply: Speed 20 did best here, but 30 isn't shown to be worse, so the rows don't single out one
speed (row 12, table:best-level-yield-speed).

## Steps

1. **Place.** Goal: the Workflow. Read it from the actions (R1). Done when known; go to 2.
2. **Match.** Goal: the rows. Match the question to a Patterns row, and leave out each row a later
   one replaces. Done when you have them, or know the log lacks them; go to 3.
3. **Check.** Goal: an honest answer. Check each Self-check line. Done when all hold; go to 4.
4. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, each with its row's number and Artifact id.
2. **Next**: only where a row is missing, its action, or the Report where the log never holds it.

## Self-check

- **C1** Every number, name and reason is in a pasted row.
- **C2** Each effect is in a sentence that opens "If the drawn graph is right,", with its interval.
- **C3** No level is called best where `better` is empty.
