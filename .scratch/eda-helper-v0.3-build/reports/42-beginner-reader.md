Beginner reader report for ticket 42 (Copilot files 08 and 02), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342, diff against e7b22b8.

Scope: this diff changes only `copilot/08-choosing-models.md` and `copilot/02-writing-a-run-file.md`. The rest is task TOML and tests, which nobody using the Toolbox reads. No docstring, Report sentence or Statistics guide entry changed, so I didn't run a Workflow. I checked claims in the two files against `eda_helper/run_file.py`, `rules.json`, `search.py` and `report_explore_models.py`.

## Stops: copilot/08-choosing-models.md

1. **L18** "**Search**: explore's tries of each model's choices, scored on the Validation part."
   - I expected a definition of what a "choice" is. You only find out it means the stages in R8 (fills, predictors, ...) 60 lines later.
   - "Validation part" is used but never defined in 08. Only the Training part is.
   - Cost: a reread.

2. **L27** "Each row: a model's name, Target types, tier, family, stated cost and settings."
   - "Stated cost" is now load-bearing, because R7 plans the budget "by each model's stated cost on the page". Nothing says what unit the cost is in or how it relates to minutes.
   - The diff dropped the old line saying how settings look on the page (`iterations = 100 (20 to 1,000)`). R12's "`is outside <least> to <most>`" relies on those ranges, so I couldn't see where a range comes from.
   - Cost: a moment.

3. **L72-75 (R7)** "`suite.budget` is minutes of work, such as `"90 minutes"`, or `null` for the default. The search plans its tries to fit it ... past it, the run warns and still finishes."
   - "Minutes of work" made me ask: are these clock minutes or not? The real warning (`search.py:122`) says "The search took 31.2 minutes, past its budget of 20 minutes", which is clock time. The `run_file.py` docstring says "The amount sets no clock deadline".
   - The default is not given. It is 20 minutes (`search.DEFAULT_BUDGET_MINUTES`). So for "search for longer" (P5), neither I nor Copilot knows what "larger" is measured against, and C5 forbids making up a number.
   - Cost: stuck. I had to read `search.py` to settle it.

4. **L76-77 (R8)** "a pinned model skips the search, its omitted choices the plain fit's."
   - The clause has its verb left out. I had to reconstruct "its omitted choices take the plain fit's".
   - "Plain fit" is only glossed in R7 as what `"off"` does. Nothing says it means the Run file's choices plus accepted Proposals.
   - Cost: a reread.

5. **L78-85 (R8 stage list)**. Most values are names with no meaning attached:
   - `"blanket"`, `"famd"`, `"pls"`, `"cluster_means"`, `"rare_class_sample"`.
   - `encoding`: `"none"`, 50, 10. 50 and 10 of what? Maximum levels?
   - `reduction`'s `"lda"` has the same name as the run-when-named model `lda` on L34.
   - `fills` here allows `"none"` and `"iterative"`, but R10 allows only mean/median/mode/missing_level for `columns.fills`. Two different sets for one word.
   - `interactions`: 0, 10, 25 here, while R11's `suite.interactions` is any count with a warning past 25. Does a pin override the suite value?
   - `weights` allows `"smote"`, but R9 says smote runs only when `suite.add` names it. Does pinning smote also need `suite.add`?
   - Cost: stuck. I could not write a pin for anything except W3's exact example.

6. **L86-89 (R9)** "`"without_unusual_rows"`, `"without_years:2019,2020"` and `"learning_curve:logit"`"
   - `without_years` gets no gloss. The Dashboard has one: "a separate fit leaving out those years".
   - `without_unusual_rows` gets no gloss either. Unusual by what? Is it tied to `mahalanobis`?
   - I couldn't tell whether 2019,2020 and logit are placeholders or literals. C5 ("each number is the person's") suggests placeholders, but they aren't marked like `<model>` is elsewhere.
   - Cost: a reread.

7. **L95-98 (R11)**
   - "`suite.fit_weights` is `null`, or `"stratum"` to give each group the Split drew by its original share."
     - I parsed "the Split drew by its original share" twice. I read it as "each stratum the Split drew, weighted by its original share".
     - "Share" of what? Rows? Influence on the fit? `run_file.py` says "share of influence in the fit".
   - "how many interactions are kept, 10": kept out of what, and chosen how?
   - Cost: a reread.

8. **L102-110 (R12)**. Each branch is compressed to a fragment:
   - "`is outside <least> to <most>`: the most or least, as asked, or keep it." I had to fill in "write ...".
   - "memory: a lower setting, in range." The memory warning's text isn't quoted the way the other branches' texts are ("would hold about <n> MB" in 0.2), so you can't match it against what you see.
   - "`names it`" is a three-word fragment of `runs only where suite.add or suite.only names it`. Taken alone it could match many sentences.
   - Cost: a reread.

9. **L111-116 (R13)** "the halving's rounds" and "two stand-in models"
   - Halving (successive halving) is beyond Green Belt and isn't defined in 08.
   - Which two models are the stand-ins, and why two? Not said.
   - "(frozen)" means "kept for later stages", but you only learn that from the Report's own text, not from here.
   - Cost: a reread, close to stuck on halving.

10. **L120 (A1)** "Copy each section you change whole, every key in `run.json` kept unless asked."
    - W3 (L145-147) writes `suite` without `winner_*`, `fit_weights`, `interactions` and `coverage`.
    - If the person's run.json holds those keys, W3 shows the opposite of A1.
    - Cost: a moment.

11. **L165** "For P9 alone, reply in plain sentences, citing each Artifact id you read, with no block."
    - "Artifact id" is not in 08's Terms. You can only infer it from the `table:...` names in R13.
    - Cost: a moment.

## Stops: copilot/02-writing-a-run-file.md

12. **Terms (L8-23), removed by this diff**
    - The diff dropped the term "Dashboard: the page that edits a Run file and draws a Causal graph".
    - Output L164 still says "edit it in the Dashboard", and P8 still says "my Causal graph". Both are now undefined in a file meant to be "loaded alone".
    - Cost: a moment.

13. **L22** "**Period**: a span of time unlike those beside it."
    - Unlike in what way? The old text said "whose Predictors differ".
    - Cost: a moment.

14. **L80 (R16)** "`objective.costs`, explore, for a class Target: by Target, actual class, then decided class, a number or column name, with `"units"` (W1)."
    - "Decided class" is a new phrase that isn't glossed.
    - "A number or column name": I had to guess that a column name means a cost that varies by row (`run_file.py` says so).
    - In W1 (L100), `"units": "dollars"` sits next to the Target name inside `costs`. It looks like a second Target called "units".
    - That makes three "units" in one file:
      - the Term **Unit** (one thing followed);
      - R3's Target key `"units"`;
      - the costs' business `"units"`.
    - I only decoded `{"yes": {"no": 400}}` as "missing a late order costs 400" by matching it to P9's phrase.
    - Cost: stuck.

15. **L81-83 (R17)**
    - "`"holidays"`, a CSV of dates in `holidays/`": in which folder is `holidays/`? The Study's, per `run_file.py`.
    - "`"lags"`, earlier values per Unit": it leaves out that lags need a Unit key and a date (`run_file.py` L40). Copilot will write lags for a Study that has neither.
    - Cost: a moment.

16. **L72-73 (R12)** "`effects.what_if` lists each `node` with the `value` to imagine for every Unit (W5)."
    - "Node" is not defined in 02 (it is a Causal graph word).
    - "To imagine for every Unit": I read this as "set every Unit to this value" (an intervention). That should be said plainly.
    - Cost: a moment.

17. **L124** "### W3: periods (W1's `objective`, without `costs`)"
    - W1's objective is about the explore Target `late` with a hypothesis on `distance_km`. W3 reads `clean-sales-1` with `sale_date`.
    - Copying W1's objective into a periods run gives a nonsensical pairing. It also leaves open whether `hypotheses` should be kept.
    - The removed W3 objective (`units_sold` by `region`) matched its own data.
    - Cost: a reread, then a guess.

18. **L153-154 (Step 1)** "Done when you have it, by R15 if missing; go to 2."
    - "By R15 if missing" is elliptical. It means "ask for it (R15) if it is missing".
    - Cost: a moment.

## Sentences that claim more than their numbers show

- `copilot/08-choosing-models.md` L115-116, R13: "Choosing the best of many candidates flatters a Validation score; the Confirmation part's is the fair one."
  - "The fair one" reads as a certainty. The Confirmation score is unbiased for the pick, but it is still one sample, with its own interval.
  - The same phrasing goes into Copilot's replies, through task T0809's model answer: "the Confirmation part's score, checked once, is the fair one."
- `copilot/08-choosing-models.md` L66-67, R6: "5 to 50 read well". A judgement presented as a rule. It is a mild case.

No changed line claims a cause or a "significant" result.

## The three costliest stops

1. **08 R8's pin stages and choices (L76-85).** Most values are unexplained. `lda`, `fills`, `interactions` and `smote` clash with R10, R11, R9 and the model list. I could not write a pin beyond copying W3.
2. **02 R16 and W1's `costs` (L80, L100).** "Decided class" is unglossed, `"units"` sits beside Target names, and "units" has three meanings in one file. I could only decode the matrix by working backward from P9.
3. **08 R7's budget (L72-75).** "Minutes of work" vs the clock-time past-budget warning, and no stated default (20 minutes). Copilot can't size "search for longer" without making up a number, which C5 forbids.

General note: both files sit at 8,996 of 9,000 characters. Most stops above (R8's elided verb, R12's fragments, Step 1's "by R15 if missing", and the dropped Dashboard and Causal graph terms) are cuts made to fit that limit.

Files read:
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/copilot/08-choosing-models.md
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/copilot/02-writing-a-run-file.md
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/eda_helper/run_file.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/eda_helper/search.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/eda_helper/rules.json
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b342/tools/copilot_tasks/08-choosing-models.toml
