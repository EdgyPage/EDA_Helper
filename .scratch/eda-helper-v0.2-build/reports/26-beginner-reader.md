Beginner-reader report: build ticket 26 (the Model library's rows, its guide page, and the renames gamma -> gamma_regression and negative_binomial -> negative_binomial_regression)

What I read: `git diff 1d99ef1` in <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b26. That covers the ModelSetting, ModelRow and ModelCode docstrings and the module docstring in eda_helper/suite_models.py; the "Model library" section of eda_helper/guide.html, which I turned into plain text; each row's title, purpose, family, settings and out_reason in eda_helper/rules.json; the out-row refusals and the refusal of the old name, which I ran with the repo's .venv; and the two renamed "Runs as:" lines in docs/guide/. I did not run a whole explore Workflow. For the rename in the Report I relied on the test diffs: the Proposal id is now `model:order_value:gamma_regression` and the score row is `gamma_regression (full)`.

## Stops

1. eda_helper/guide.html, Model library table, "Stated cost" column, e.g. `O((glm_passes+1)·n_tr·q²) + O(q³)`, `O(6·m_e·q²) + O(6·alphas·coordinate_sweeps·q²) + O(alphas·m_e·q)`, `O(m·p·log 255) + O(boosting_iterations·K·p·m·boosting_depth)`. The intro paragraph (tools/build_guide.py:95) says only "its stated cost is in big O, in the sizes a Run plan states".
   - Expected: a key on the page for n_tr, n_v, m, m_e, m_k, q, p, K, glm_passes, alphas, boosting_depth, forest_depth and the rest.
   - Confused: none of these is defined anywhere on the guide page. I found their meanings only in rules.json's costs.sizes. For example, q is "terms of a model's design … each category's levels but one", and m_e is "rows the elastic net reads". A reader with only the guide open cannot read this column.
   - Held me: stuck.

2. tools/build_guide.py:95-96, "each vetted setting shows its default, then the least and most it may be set to". Also eda_helper/suite_models.py:135, ModelSetting, "its `name`, as the Run file's `suite.settings` names it".
   - Expected: I can write `suite.settings: {"knn": {"neighbours": 50}}` and the fit uses 50.
   - Confused: I found no code that passes suite.settings to a fit. run_file._settings_problems checks only the shape (a number, text or true/false). It does not check the range, and no step reads the values. The map lists "32 Model settings" as a later ticket. Today a setting is accepted and silently ignored.
   - Held me: stuck. I had to grep to find out whether the page was true.

3. Model library, Settings column: `l1_ratio 0.5 (0.05 to 1)`, `C 1 (0.01 to 100)`, `learning_rate 0.1 (0.01 to 0.3)`, `leaves 31 (8 to 127)`, `min_leaf_rows 20`, `rows 50,000`.
   - Expected: one phrase per setting saying what it controls.
   - Confused: the page gives only bare names. l1_ratio and C (regularization) are past Green Belt. The linear-svm entry never mentions C at all; the elastic-net entry explains `l1_ratio` only inside a formula (line 68). `rows` under elastic_net and under knn does not say which rows. The cost column calls those same rows m_e and m_k, so I could not tell whether `rows` = m_e.
   - Held me: stuck on C. A reread for the others.

4. Model library rows for gradient_boosting and random_forest: the Settings column shows `leaves 31` and `leaves 1,000`, but the Stated cost column uses `boosting_depth` and `forest_depth`.
   - Expected: the cost to name the same knobs as the settings.
   - Confused: only rules.json explains it ("the depth of a balanced tree of gradient boosting's 31 leaves", default 5). The names `iterations` (setting) and `boosting_iterations` (cost) also differ for the same number. Similarly, the shallow_tree cost `O(3·p·m·log m)` hard-codes 3 although its row says `depth 3 (2 to 5)`.
   - Held me: a reread, then a lookup.

5. eda_helper/rules.json:4038, kernel_svm purpose: "Curved boundaries between classes, found by comparing rows with one another." Its Target types read "numeric, integer, boolean, categorical, ordinal".
   - Expected: a model of "boundaries between classes" to take only class Targets, like linear_svm (boolean, categorical, ordinal).
   - Confused: the purpose and the Target types disagree.
   - Held me: a moment.

6. Model library, hierarchical_clustering row: Target types "none".
   - Expected: a list of types.
   - Confused: I had to work out that "none" means it takes no Target (it is unsupervised). Nothing says so.
   - Held me: a moment.

7. Model library, the Family column: "forests", "support vector machines" and "neural networks" are plural; "single tree" and "baseline" are singular; "discriminant and Bayes" groups naive Bayes with LDA/QDA.
   - Expected: one form, and a word on what a family is used for.
   - Confused: the intro says only "Its family is the kind of model it is". Nothing on the page uses family, so I wondered what it is for.
   - Held me: a moment.

8. The old name refused: running `model_row('gamma')` gives "There is no model named 'gamma'. The models are baseline, ols, … gamma_regression, …".
   - Expected: since this is a rename, the message to say "now gamma_regression".
   - Confused: someone with last version's Run file or notes has to scan a list of 25 names. The same is true of the Run file's `not_a_model` sentence for `suite.add` / `suite.only`.
   - Held me: a moment.

9. docs/main-readme.md:653, 711, 724 and 726: "proposes `model:order_value:gamma`", `run.decide("model:order_value:gamma", "reject", …)`, "such as `["gamma"]`".
   - Expected: the README (it ships to main) to name the ids the Toolbox now makes.
   - Confused: those ids no longer exist, so a reader copying them gets a refusal. The ticket records this as left undone and outside its Files, but it is what a user reads.
   - Held me: stuck, if followed literally.

10. Table name vs. title: the table shows only `gamma_regression` and `negative_binomial_regression`, while the Contents, the entries and the Report sentences say "The Gamma model" and "The negative binomial model". The suite_models.py:2014-2016 sentence also says "The Gamma model … is proposed beside OLS".
    - Expected: the title in the table too, or the name in the entry's heading.
    - Confused: to connect the two I had to follow the link or read "Runs as:" (docs/guide/gamma-regression.md:5).
    - Held me: a moment.

11. tools/build_guide.py:80-81, the About section: "Ideas come first … Then the Methods".
    - Expected: About to mention that the Model library now comes before the Ideas.
    - Confused: About no longer describes the page's order.
    - Held me: a moment.

12. eda_helper/suite_models.py, ModelRow docstring: "Its stated cost is the costs' entry under its name (`costs.big_o_of`)."
    - Expected: "the costs section's entry" or "its entry in rules.json's costs section".
    - Confused: "the costs' entry" reads as possessive with no noun I know.
    - Held me: a reread.

13. Model library, the linear_svm settings cell: `C 1 (0.01 to 100)`.
    - Expected: a number formatted like the others.
    - Confused: a capital-letter name followed by the bare "1" read first as a word or footnote. It is C = 1.0 shown by number_text.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- tools/build_guide.py:95-96: "each vetted setting shows its default, then the least and most it may be set to". Nothing sets these yet (see stop 2), so "may be set to" claims a capability, and "least and most" claims a range check that does not exist.
- eda_helper/suite_models.py:135: "its `name`, as the Run file's `suite.settings` names it". Same issue.
- eda_helper/rules.json:3744, gradient_boosting purpose: "Strong predictions from many small trees". "Strong" is a ranking with no measure behind it.
- eda_helper/rules.json:3674, baseline purpose: "which every model should beat". This is normative, not a finding; a model may fail to beat it, and the Report's skill score exists to show that.
- eda_helper/rules.json:3946, naive_bayes purpose: "quick, and a check on the others". It does not say what it checks, or how.
- eda_helper/rules.json:4048, kernel_svm out_reason: "a million rows need far more memory than the 1 GB (2 GB at peak) … on any computer". No figure is given. The hierarchical clustering reason gives one ("about 4 TB at a million rows").

## The three costliest stops

1. Stop 1: the Stated cost column's sizes are undefined on the guide page.
2. Stop 2: the page and ModelSetting say settings "may be set to" a range, but nothing applies or range-checks suite.settings yet.
3. Stop 3: the setting names (C, l1_ratio, learning_rate, leaves, rows) are unexplained, and C is absent from its own guide entry.
