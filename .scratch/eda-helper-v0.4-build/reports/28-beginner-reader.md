Beginner-reader report: build ticket 28 (notebooks and Dashboard for experiment and forecast), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b428, diff against 1f1039f

Scope: I read the text a user sees that this diff changes: the notebook WORDS entry "Factor", the experiment and forecast Run file lines in `eda_helper/notebooks.py`, the Dashboard field help and panel intro in `eda_helper/dashboard.py` (and the rebuilt `dashboard.html`), and the `Study.new_run` docstring in `eda_helper/study.py`. I rendered both notebooks with `notebooks.notebook_text` and read them start to finish, so I saw each new line in context. No Report sentence or Statistics guide entry changed, so I did not run a Workflow. I checked code only to test what a line promised. I edited nothing.

## Stops

1. **<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b428/eda_helper/notebooks.py:198-202** (experiment, `objective.hypotheses`)
   - Quote: `` "claim": "The new pick list shortens picking time.", "direction": "less" ...; `direction` is `"two-sided"`, `"greater"` or `"less"`. ``
   - What I expected: "less" to mean a one-sided test. The Dashboard's Direction help (dashboard.py:226) says "greater" or "less" "tests one way only".
   - What confused me: "less" than what? `pick_list` has two levels, and nothing in the notebook says which one is the baseline. The effects table caption (steps_experiment.py:437) says "second level less its first", which a reader never sees before writing the Run file.
   - What the code shows: the experiment never reads `direction`. No `direction` or `alternative` appears in steps_experiment.py, designs.py or report_experiment.py, and the tests are Type II ANOVA, Wald or Lenth, all two-sided.
   - So the new example has the user state a one-sided hypothesis that the experiment silently tests two-sided. A second key, the Objective's `better` ("higher"/"lower", used by best_level), is never mentioned here, and a reader can't tell which of the two governs the best-level comparison.
   - Cost: stuck.

2. **notebooks.py:81-82** (the Factor definition) against **notebooks.py:205-206** and **dashboard.py:515**
   - Quotes: `"Factor": "a column the experiment set at random, such as which pick list each shift used, ..."`, then the example `experiment.factors` of `["pick_list", "shift"]`, then the Dashboard's three-way example `[["staff", "site", "shift"]]`.
   - What I expected: the example to show which column was randomised.
   - What confused me: the definition's example makes the shift the thing each pick list was assigned to, yet the very next example lists `shift` as a Factor "set at random". Shift, site and staff are usually blocks or covariates, not columns anyone randomises. I reread the definition three times to decide whether a blocking column belongs in `experiment.factors`.
   - Cost: a reread, close to stuck.

3. **notebooks.py:198-199**
   - Quote: `at least one Declared hypothesis, each naming a Target and the Factors it is about, or the run stops before its effects.`
   - Confusion (a): "the Factors it is about" made me think one hypothesis could name several Factors, each tested on its own. The refusal at steps_experiment.py:561-563 shows that naming two or three Factors means their interaction ("one Factor, or two or three Factors for their interaction"). The notebook doesn't say this, so a user who names `["pick_list", "shift"]` gets an interaction test without knowing it.
   - Confusion (b): "stops before its effects". Whose effects? I had to match it to Step 3 of 4, "Read each factor's effects", to read it as "stops before step 3".
   - Confusion (c): the text says "Factors", but the JSON key is `predictors`, so I had to map one to the other.
   - Cost: a reread.

4. **notebooks.py:215-217** and **dashboard.py:527-529** (`forecast.group`)
   - Quote: `for one forecast of each of its top 7 levels and one of the rest together as "Other"`
   - Confusion (a): "top" by what? By total of the measure, or by rows? The code ranks by row count (forecasting.py:146-147).
   - Confusion (b): the sentence is not exactly true. With exactly 8 levels there is no "Other", because the code merges only when there are more than `TOP_LEVELS + 1` levels (forecasting.py:149). The series is labelled `Other (N levels)`, not "Other", so a user looking for "Other" in the Report won't find it word for word.
   - Cost: a moment.

5. **notebooks.py:215** against the Grouping column definition (notebooks.py:90) and the forecast Workflow's step 2 title (workflows.py:401)
   - Quotes: the definition says "each of whose values makes one Segment"; the step title says "one for each level of the Grouping column"; the new line says top 7 plus "Other".
   - Confusion (a): three statements of what a Grouping column does, and only the new one is accurate for forecast.
   - Confusion (b): the definition says "a category column the Run file names". Forecast names it in `forecast.group`, not `columns.grouping_columns`, and I wondered whether I had to fill both.
   - Cost: a reread.

6. **workflows.py:363, 365, 373, 376, 382**, as rendered in the experiment notebook beside the new definition at notebooks.py:81
   - Quotes: "the experiment's factors and its design", "each factor's groups' balance", "Read each factor's effects", "Compare each factor's levels".
   - Confusion: the words list now defines the capitalised word **Factor**, but the Workflow section just below writes "factor" in lower case five times. In this Toolbox capitals mark defined words, so I stopped to ask whether "factor" meant something else.
   - These lines are not in the diff, but the diff made the mismatch visible.
   - Cost: a moment.

7. **dashboard.py:527** / notebooks.py:216
   - Quote: `its top 7 levels`
   - Confusion: "level" is not in the words list. A Green Belt knows factor levels, so I guessed "level" means a distinct value of the column.
   - Cost: a moment.

8. **study.py:69-70**
   - Quote: `"experiment" measures each Factor's effect in a planned experiment, a Factor being a column the experiment set at random;`
   - Confusion: none. It is clear. Its definition matches the Dashboard's and the notebook's, but not CONTEXT.md:32 ("A column the person assigned at random"); that difference is harmless.
   - Cost: none.

## Sentences that claim more than their numbers show

- **notebooks.py:81-82**: "so its groups differ only by chance in everything else." This is stated as a certainty. It holds only if the randomisation was carried out as planned, which is exactly what the experiment's own sample-ratio and balance checks (step 2 of 4) test. A softer form would be "so its groups are expected to differ only by chance", or a pointer to those checks.
- **dashboard.py:226** (not changed by this diff, but the new notebook example leads the user to it): "\"greater\" or \"less\" tests one way only, which you say before the run sees its results." For an experiment run this is false, because the direction is never used (stop 1).

## The three costliest stops

1. Stop 1: notebooks.py:198-202, the experiment never reads the example's `"direction": "less"`, and the text never says less than which level.
2. Stop 2: notebooks.py:81-82 and 205-206, a Factor is "set at random", yet `shift` (and `site`/`staff` in dashboard.py:515) appear as Factors.
3. Stop 3: notebooks.py:198-199, "the Factors it is about" hides that two or three Factors mean their interaction, and "stops before its effects" is ambiguous.
