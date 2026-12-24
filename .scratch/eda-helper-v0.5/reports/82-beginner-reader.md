**Beginner reader, ticket 82**

I read the full diff except the tests and the generated `eda_helper/guide.html`, then the whole Target gate guide entry. I printed the gate's stopped and overruled paragraphs from `TargetGate` with made-up numbers: a yes/no Target, and a number Target with Units and a sample. I did not run a Workflow, so I have not seen these sentences in a full Report. Of the cheat sheet and other docstrings, I read only what this ticket changes. All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-82/`.

## Stops

1. **`eda_helper/target_gate.py:283-285` (stopped Report paragraph). Stuck.**
   - Quote: "No plain fit was shown to beat the baseline either (3 compared): no model's best one had a 98.3% interval of its gain wholly above 0."
   - I expected a familiar 95% interval. Nothing here says why it is 98.3%. The overruled paragraph does explain it ("That level allows for the 3 plain fits compared..."), but the stopped one doesn't. I had to find the guide's worked example.
   - "Best one" made me reread. Are the 3 things compared models or fits? If a model can have several fits, the text doesn't say so.
   - No gain is given, so I can't tell a near miss from nothing at all.

2. **`docs/guide/guided-search.md:26`, `eda_helper/run_file.py:82-84`, `eda_helper/notebooks.py:155-157`, `eda_helper/dashboard.py:424`. Stuck.**
   - Quote (guide): "It checks whether two simple models show evidence of predicting a Target, and stops that Target's search where they don't".
   - The Target gate entry now says a plain fit can overrule this. Where I would set `rounds`, I am told the old rule, so I couldn't tell which was true. The ticket already lists these places as left undone.

3. **`docs/guide/target-gate.md:110`. Reread.**
   - Quote: "A stop means these two models did not show clear evidence on these rows."
   - A stop now also means no plain fit was shown to beat the baseline. This contradicts lines 16 and 23-25.
   - The example at line 86 has the same gap: "Shuffles of these rows often gain 0.1 or more by chance, so the search stops."

4. **`eda_helper/target_gate.py:247-252` with `:276-277` (overruled paragraph). Reread.**
   - Quotes: "Its gain over the baseline on Validation was 0.081 (98.3% interval 0.02 to 0.14)", then "The gain is the baseline's score less the better fit's, here −0.005."
   - One paragraph holds two things called "the gain", in two measures, with opposite signs. For a yes/no Target, one is AUC (higher is better) and the other is Brier (lower is better).
   - The guide says not to compare them (line 99). The Report doesn't.
   - The AUC gloss explains an AUC, not a gain in AUC. I had to work out that 0.081 means about 0.58 against the baseline's 0.5.
   - For log loss, nothing says which direction a positive gain is.

5. **`eda_helper/target_gate.py:277-278`. Reread.**
   - Quote: "They let the search go ahead by themselves only where p is at most 0.05."
   - "They" follows a sentence about shuffles (or Units), so I first read it as the shuffles. "The two simple models" would fix it.

6. **"Plain fit" in the Report (`eda_helper/target_gate.py:245`, `eda_helper/report_explore_pruning.py:136`) and `CONTEXT.md:607`. Reread, plus a look-up.**
   - Quote: "but a plain fit, {name}, was shown to beat the baseline".
   - The Report doesn't say what a plain fit is, and the two simple models sound plain too.
   - `CONTEXT.md` defines it as "scored alongside the guided search's winner on the Confirmation part". The gate scores it on Validation before any search, so the glossary confused me more. The guide's line 23-24 is the clear definition.
   - The tests use the name "gradient_boosting (full)". "Full" isn't explained in this sentence.

7. **`docs/guide/target-gate.md:25`. Reread.**
   - Quote: "the whole paired interval of its gain over the baseline is above 0".
   - "Paired" isn't explained here. I guessed it means both models are scored on the same rows. The higher level only comes up about 70 lines later (lines 99-101).

8. **`eda_helper/target_gate.py:290-292` (stopped paragraph). A moment.**
   - Quote: "a weak relation, or one that neither model can use, above all one held by a pair of Predictors together on few rows".
   - "Neither model" comes just after the plain fits, so I had to look back to see which two were meant. "Held by a pair of Predictors together" is less clear than the guide's "only a pair of Predictors together moves the Target".

9. **`eda_helper/target_gate.py:259-260` (sampled runs). A moment.**
   - Quote: "Plain fits do not read the Target gate's sample".
   - In the overruled paragraph this comes before "The check read a sample, 25,000 of the 90,000...", so it refers to a sample I hadn't met yet.

10. **`CHANGES.md:48`. A moment.**
    - Quote: "even if the first check finds no signal".
    - "First check" isn't named as the Target gate. I had to link it to the bullet above.

11. **`eda_helper/target_gate.py:90-95` (`TargetGate` docstring). Reread.**
    - Quote: "`overruled_measure`, one of `RANKING_MEASURE_MEANINGS`, empty where that is `measure`".
    - It took two readings to see that empty means "the same as the gate's own measure".

## Sentences that claim more than their numbers show

- `docs/guide/target-gate.md:16-17`: "unless a plain fit (below) already predicts it." It has only been shown to beat the baseline on Validation, which can happen by chance.
- `CHANGES.md:48`: "**A model that already predicts keeps the search going.**" Same overclaim. The sentence after it is accurate.
- `eda_helper/report_explore_pruning.py:136-138`: "a plain fit, {name}, was shown to beat the baseline, so the search went ahead". It gives no size, interval or chance caveat. The next sentence does point to the search's path, which has them.
- `eda_helper/target_gate.py:246-247`: "was shown to beat the baseline, and that overrules them." Mild: the size follows at once, but the caveat ("this doesn't prove a relation") is the paragraph's last sentence, after all the shuffle detail.
- `docs/guide/target-gate.md:115-116`: "The plain fits add a little to this." The support is 3 more of 630, from a test with no shared Units. It follows a sentence about Unit keys, a case that wasn't measured. The text says "no shared Units" but not that the Unit-key rate is unknown.

These read as honest: "A stop can still be wrong, above all where only a pair of Predictors together moves the Target and the rows are few", and "A plain fit can also beat the baseline by chance, so this doesn't prove a relation."

## The three costliest stops

1. **Stop 1:** the stopped paragraph's unexplained 98.3% interval and "no model's best one", with no gains shown.
2. **Stop 2:** the `rounds` texts (guide, Run file, notebook, Dashboard) still give the old stopping rule.
3. **Stop 4:** two different "gains" in one overruled paragraph, with no warning against comparing them.
