Beginner reader: ticket 48 (the 0.3 release check), diff `git -C <worktree> diff 01bc481`

The only changed text a user sees is `CHANGES.md` (Unreleased). `eda_helper/guide.html` was rebuilt and has no diff. `docs/agents/standards.md`, `tests/toolbox/test_end_to_end.py` and the ticket are not user-facing. So I read the new and changed bullets of `CHANGES.md` the way a first-time user would. Line numbers are that file's.

## Stops

1. Line 13: "Set the guided search (`suite.search`), its budget in minutes (`suite.budget`), models whose choices are fixed (`suite.pin`), stratum fit weights (`suite.fit_weights`)…"
   - I expected each key to say what I would set it to.
   - "stratum fit weights" gives no values and no reason to change it. CONTEXT.md's Stratum entry says every row already carries its stratum's weight, so I can't tell what this key turns on or off. The code checks it against a fixed list of allowed values, and the note gives none of them.
   - Cost: stuck (CONTEXT.md lookup counted).

2. Line 74: "it tries fills, rote features, interactions…"
   - "Rote" is an odd word here. It could mean "memorised" or "automatic".
   - Cost: a moment (CONTEXT.md lookup counted: "a standard transformation for a column's type").

3. Line 74: "giving the promising ones larger Training samples"
   - I had to work out that this is a staged elimination: settings that score well early get more rows.
   - Cost: a reread.

4. Line 75: "The budget, 20 minutes unless `suite.budget` says otherwise, guides how much it tries: a run past it warns and carries on."
   - I expected a budget to be a limit. Here it is a soft target.
   - Cost: a reread.

5. Line 80: "(with the Study's own holiday calendar)"
   - Where do I give or edit that calendar? Is it inferred from the data?
   - Cost: a moment.

6. Line 81: "leave-one-Unit-out target encoding"
   - Target encoding is past Green Belt level. I guessed it means each Unit is encoded without its own rows.
   - Cost: a moment.

7. Line 84: "start over at each forward Split boundary"
   - "Forward" Split is not explained.
   - Cost: a moment.

8. Line 90: "tests the top candidates on Validation with paired intervals over whole Units"
   - Paired on what? Resampled by Unit?
   - Cost: a reread.

9. Line 94: "The search can try a Target's Markov blanket, found on Training and measured again on Validation, as a Predictor list."
   - The term is past Green Belt level.
   - Cost: a moment (CONTEXT.md lookup counted).

10. Line 95: "A Predictor that may be the Target's child warns of leakage"
    - "Child" only makes sense for a graph. This bullet is about a search in the data, not a drawn Causal graph.
    - I couldn't tell how a data search decides "child", or why a child is leakage.
    - Cost: stuck.

11. Line 96: "Reductions are cluster means, PCA and FAMD, and PLS and LDA projections fitted in Unit folds"
    - Five abbreviations with nothing spelled out. I know PCA by name only, and FAMD, PLS and LDA not at all. LDA could also be topic modelling, which I would expect in the free-text section.
    - Cost: stuck (needs the Statistics guide).

12. Lines 99–101: "the search can try class weights, a capped rare-class sample and named Training row omissions. Every added row is marked, and calibration is checked on real rows only."
    - None of the three methods listed adds rows, so "added row" and "real rows" have nothing to refer to.
    - The code (`augmentation.py`) has random oversampling and SMOTE / SMOTE-NC, and the note doesn't name them.
    - "Capped rare-class sample": capped at what? Oversampled or undersampled?
    - "Named Training row omissions": named by whom, and where?
    - "Before and after repair": what is being repaired?
    - Cost: stuck.

13. Line 105: "Explore chooses the threshold or cost-weighted rule on Validation, with intervals"
    - Intervals on what: the threshold, or the expected cost?
    - Cost: a reread.

14. Line 109: "draws model curves for the best model's top Predictors, and learning curves for … the models named for a curve"
    - "Model curve" is not explained. I guessed a partial-dependence-style curve.
    - "Named for a curve": named where? I found `learning_curve:<model>` only by grepping `run_file.py`.
    - Cost: a reread.

15. Lines 114–117: "Drift checks compare each Predictor across Split parts and years, and adversarial validation measures how well a model tells the parts apart from Predictors alone"
    - "Adversarial validation" is past my level. The sentence explains it, but only after a reread.
    - Cost: a reread.

16. Line 118: "An undirected graph of number columns, drawn with thicker arcs for stronger partial correlations"
    - "Arcs" suggests curved or directed lines. I expected "lines" or "edges".
    - Is "partial correlation" covered in the guide?
    - Cost: a moment.

17. Lines 120–121: "Effects compares each Target's Markov blanket on Training with each drawn Causal graph's."
    - The possessive at the end ("graph's") had to be parsed.
    - I also can't tell what the comparison yields: agreement, or a list of differences.
    - Cost: a reread.

18. Lines 121–123: "Explore fits a Bayesian network on the latest compatible Causal graph when named, and Effects gives each drawn graph a Bayesian network Validation score"
    - "When named": what is named, and where?
    - "Compatible": compatible with what?
    - Which score is it, and is higher better?
    - Cost: stuck.

19. Lines 124–125: "lists energy-based models, hidden Markov models and Markov random fields on mixed data as out: named, they are skipped with the reason."
    - "As out: named," reads as broken grammar. Does "on mixed data" apply to all three or only to Markov random fields?
    - Cost: a reread.

20. Lines 65–67: "Set the intervals' coverage with `suite.coverage` (0.9 by default); a Grouping column's levels with enough Validation rows get their own."
    - Their own what: coverage, or intervals?
    - What counts as "enough"?
    - Cost: a reread.

21. Lines 134–136: "gives its p-value, and its adjusted p-value where adjusted, after the effect, its interval and its row count."
    - "After" attaches to the wrong thing on first read. I thought it meant the p-value is computed after the effect, not printed after it.
    - When is a p-value adjusted?
    - Cost: a reread.

22. Lines 140–145: "Use `run.model(...)` to open a model … The card records everything the model was fitted with, so `run.model` fits the recorded choices again, never a new search."
    - "Open" suggests loading a saved fit. "Fits … again" says it refits.
    - Would a refit give the same numbers? How long does it take?
    - Cost: a reread.

## Sentences that claim more than their numbers show

- Line 77: "The Report's 'The search's path' shows … why the winner won." This promises a cause for the selection. Only score differences on Validation can back it.
- Line 116: "Explore's Segments say whether the models miss them more." "Say whether" reads as a yes/no verdict, with no size or interval mentioned.
- Lines 116–117: "naming the Predictors that do." This reads as though those Predictors drive the drift. Adversarial importance only shows they separate the parts.
- Lines 90–91: "Each kept interaction is a Proposal". "Kept" implies the interaction passed a test, but no effect size or threshold is mentioned.
- Line 95: "A Predictor that may be the Target's child". This draws a causal direction from a data search, even with the hedge.
- Lines 143–145: "The card records everything the model was fitted with, so `run.model` fits the recorded choices again". This implies the refit gives the same model, which isn't stated or shown.

## Three costliest stops

1. Class balance (lines 99–101). "Every added row is marked … real rows only" refers to added rows, but none of the methods listed adds rows. Oversampling and SMOTE are missing from the note, and "capped rare-class sample" and "named Training row omissions" are unexplained.
2. Graphs of related columns (lines 118–125). It packs in Markov-blanket comparison with no stated result, "when named" and "latest compatible" with no referent, a Bayesian network score with no direction, and the broken "as out: named," clause.
3. `suite.fit_weights` (line 14). "Stratum fit weights" gives no values and no effect. It also seems to clash with CONTEXT.md, which says rows already carry their stratum's weight.

I edited no files.
