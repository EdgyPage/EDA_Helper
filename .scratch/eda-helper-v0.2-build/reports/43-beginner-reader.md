Beginner reader report for ticket 43. I read copilot/09-graphs-and-notes.md and copilot/11-describe-and-comparing-runs.md in the worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b43, diffed against ccf43b2. I only skimmed the two task tomls (evaluation input, which no user sees) and the test_copilot_files.py change (not user-facing). I checked doubtful lines against the Toolbox source. I edited nothing.

## Stops

### copilot/09-graphs-and-notes.md

1. **L12-14:** "A **run** is one run of a Workflow (`"explore"`, `"effects"`, `"periods"` or `"describe"` here)"
   - The file never defines Workflow, so the definition reads as circular.
   - I couldn't tell why "prepare" is missing. workflows.py:132 shows the prepare Report reads no `graphs`, but the file doesn't say so.
   - Held me: a moment.

2. **L20-21:** "**Part**: the rows a graph draws. `"training"` and `"validation"` are the two parts a graph draws; the Confirmation part, opened only to confirm, is drawn by no graph."
   - I expected "part of the Split". As written, "Part" is defined by graphs, the word Split never appears, and "opened" is unexplained.
   - I looked up Split in CONTEXT.md:141.
   - Held me: a reread plus a lookup.

3. **L22-23:** "`table:calibration-late-gradient_boosting`"
   - I had to guess that "late" is a Target's name and not "a later version".
   - Held me: a moment.

4. **L26-27:** "shown at the end of the graph's Source line"
   - "Source line" is undefined here. I looked it up in CONTEXT.md:329.
   - Held me: a moment.

5. **L38 and L42:** `"bar"` has `y` = category; `"heatmap"` has `y` = category.
   - I expected a bar chart's category on x, the way it is drawn. Writing the category column into `y` felt backwards, and R2 (L62-64) only settles which category goes first for the heatmap.
   - Held me: a reread.

6. **L45:** "`"effects"` | each Node's estimate under each Causal graph"
   - It doesn't say an estimate of what (the change in the Target).
   - Held me: a moment.

7. **L69-70, R5:** "`table` is the Data packet table's id exactly as the person gives it"
   - Nothing says where the person finds such an id (in the Report? in the Data packet folder?).
   - Held me: a moment.

8. **L74-75, R8:** "For "The box graph draws a number column by a category column, but ...": swap `y` and `x`, or choose a kind from "The kinds that fit"."
   - P4 (L56) sends every refusal that names a graph or kind to R8-R11. But R8 quotes only the box version of the misfit sentence. rules.json's `misfit` template is "The {kind} graph draws {takes}, but {given}.", so a hexbin or weekly_line misfit matches no rule.
   - No rule covers `unknown_kind`, `table_misfit`, `group_not_category` or `too_few_values` either.
   - Held me: a reread.

9. **L77, R10:** "spell the column as the list it gives"
   - "It" means the refusal's list of columns. It also seems to compete with R6's "spelled as they write them".
   - Held me: a moment.

10. **L88-92, R15:** "`graph:calibration-calibration-late-ols-validation`"
    - The doubled "calibration" looked like a typo until I rebuilt it from R15 (kind + table id without `table:`).
    - Then I stopped harder. A calibration curve is for a yes/no model's chances, and OLS fits a number Target. rules.json:3797-3801 gives `ols` `target_types: ["numeric"]`, and suite_models.py:811 says "OLS of a number Target". So `table:calibration-late-ols` is a table the Toolbox never writes.
    - Same id in W3, L139 and L145. (The T0905 task uses `gradient_boosting`, which is fine.)
    - Held me: stuck.

11. **L96-97, A1:** "Tell the person no step reads `graphs` or `notes.md`: `run.go()` runs no step and writes the Report again"
    - If no step reads `graphs`, I wondered what draws them. The answer is the Report, from saved data.
    - "Runs no step" holds only when every step is already done (run.py:229-232: "With every step done before ..."). The file doesn't give that condition.
    - Held me: a reread.

12. **L98, A2:** "graph kinds and notes are theirs"
    - I worked out that this means "don't invent graphs or notes". Then W1 does exactly that (see Overclaims 1).
    - Held me: a moment.

13. **L175, C5:** "Each note's heading is a section's id or `graph:` and the graph's id."
    - The grammar ("`graph:` and the graph's id") needed a second read.
    - Held me: a reread.

14. **L1:** "(EDA Helper 0.1.0)"
    - The test comment calls these "the four files 0.2 adds", and version.txt says 0.1.0. I didn't know which to trust. The version is the user's decision.
    - Held me: a moment.

### copilot/11-describe-and-comparing-runs.md

15. **L14-15:** "in a folder named `run-<workflow>-<name>-<n>`"
    - It doesn't say what `<n>` is (a counter?).
    - Held me: a moment.

16. **L19-21:** "it shows ... the strongest pairs of columns, columns that overlap, groups of rows alike"
    - It doesn't say strongest by what measure.
    - "Columns that overlap" (collinear, which I know only by name) and "groups of rows alike" are two different groupings in one breath.
    - Held me: a reread.

17. **L25-27:** "each strong pair as a declared hypothesis, and each cluster of columns that overlap as a suggested Target"
    - I had to work out why a cluster of collinear columns becomes a Target with its overlapping partners as Predictors. Modelling weight_kg from volume_l and pallets, which W2 L109-110 says "overlap", looks like predicting a column from near-copies of itself. The file never says why.
    - "Cluster" here vs "groups of rows" at L21 confused me again.
    - Held me: stuck.

18. **L32, Patterns header:** "| Section | Copy |"
    - The "Copy" column holds rules and worked patterns ("W1, R1 to R3"). "Copy" reads as "the text to copy".
    - Held me: a moment.

19. **L42-43 and L47, R1 vs R3:** "keep `confidence` and `notes` as they are" vs "every other input stays `[]` and `notes` `""`"
    - Two `notes` with opposite rules. I had to see that one is `objective.notes` and the other `inputs.notes`.
    - Held me: a reread.

20. **L58-59, R8:** "such as a later one the describe run didn't read"
    - It doesn't say why this matters: the describe run has opened the Confirmation part, so the same dataset isn't a fresh test. The describe Report says this (report_describe.py:400-403); the Copilot file drops the reason.
    - It also doesn't say what to write if the person names no dataset.
    - Held me: a reread.

21. **L69, R12:** "For "a describe run, and this is an explore run" (any two Workflows)"
    - I had to see that the quote is one example of a pattern.
    - Held me: a moment.

22. **L79-80, A2:** "the Toolbox writes its suggestions there, and the person their answers"
    - "There" spans three sections. Only `proposals` and `decisions` fit, and `workflow` fits neither.
    - Held me: a moment.

23. **L108:** "Spearman rho 0.41 on its Training rows and 0.39 on its Confirmation rows"
    - Spearman I know only roughly. No interval and no n are given, so I can't judge 0.41.
    - Held me: a moment.

24. **L150, Output 3:** "and for two Clean datasets in a describe run, the second run."
    - Too terse: I had to look back to R2 to learn that it means the `study.new_run("describe", ...)` call.
    - Held me: a moment.

## Overclaims (claiming more than the numbers show)

1. **09 L109:** "Depot N's spread is the widest."
   - A worked example writes a finding into the person's note. No number backs it, and A2 (L98) forbids it ("notes are theirs").
   - Copilot following W1 will invent analyst conclusions.

2. **09 L96-97, A1:** "`run.go()` runs no step and writes the Report again". Same in 09 L167 ("no step runs, only the Report is written again") and 11 L76-77.
   - Stated as certain, but true only when every step is already done (run.py:229-232).
   - In 11's W3 (L124) the person's run-explore-by-depot-2 may never have run, and then go() runs every step.

3. **11 L25:** "each strong pair as a declared hypothesis"
   - "Strong" is given no size. The Report's real rule (report_describe.py:397-398) is that the interval leaves out 0 on the same side on both parts. That is about sign, not strength.

4. **11 L21:** "the strongest pairs of columns"
   - Strongest by what measure, and how many? It gives no measure and no cut-off.

5. **11 L110:** "these columns overlap, a collinear cluster."
   - This is Toolbox text, copied in. It gives no measure of how much the columns overlap.

## The three costliest stops

1. **09 R15/W3 (L88-92, L139, L145), `table:calibration-late-ols`:** the doubled "calibration" first, then a calibration curve for OLS, which fits only number Targets (rules.json:3797-3801). That table can't exist. Stuck.
2. **11 L25-27 with W2 L109-110:** why a cluster of collinear columns becomes a Target whose Predictors are the columns it overlaps, and the clash between "cluster of columns" and "groups of rows alike" (L21). Stuck.
3. **09 R8 (L74-75) under P4 (L56):** every graph refusal is sent to R8-R11, but R8 matches only the box misfit. Other kinds' misfits and the `unknown_kind`, `table_misfit`, `group_not_category` and `too_few_values` refusals have no rule. A reread, and Copilot would be left guessing.
