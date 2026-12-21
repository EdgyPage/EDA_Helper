# Beginner reader · Pre-push corrections D56–D76

## Stops

1. **Stuck** at `eda_helper/shuffle_test.py:78`. I got “p < 0.001, kept at
   0.00015” and “p < 0.001, not kept at 0.00015” with 9,999 shuffles. I
   expected to check each verdict against the threshold. The displayed
   p-values hide the difference between 0.0001 and 0.0002.
2. **Stuck** at `docs/guide/segment-clusters.md:20–24`. The Report shows
   “how far the top five models on the Validation Leaderboard miss”, yet
   a group “always uses the model chosen best overall”. I expected to know
   which errors I would see for a cluster. What does the winner alone supply?
3. **Reread** at `eda_helper/shuffle_test.py:78–79`. “p = 0.050, kept at
   0.05. A tie counts against keeping the relation.” I first took “tie” to
   mean p equalling the threshold. The guide clarified that a shuffled score
   tied with the real score counts against keeping the relation.
4. **Reread** at `docs/guide/leads.md:20–21`. “A separate check for an
   interaction can give a Lead without a shared gap.” I expected to learn
   what earns that Lead. I needed `CONTEXT.md:145–150` to find the reduction
   in one model's median miss and the requirement to close at least half the gap.
5. **Reread** at `docs/guide/tree-on-errors-and-scan.md:28–30`. “Highest
   ranked model retained for interactions” left me unsure whether that model
   was selected to try interactions or kept after trying them.
6. **A moment** at `docs/guide/shuffle-test.md:62–65`. “With two p-values
   of 0.04” follows a 50-Predictor example. I had to infer that the new
   example has only two tests in total.

## Strength of claims

I found no new causal or certainty claims stronger than the evidence. The
Lead example attributes the errors to the winner and leaves the cause open.
The single-test bound states its assumptions and avoids displaying a false
zero at tiny thresholds.

## Priorities and scope

My three costliest stops were 1, 2 and 3, in that order. I reviewed the
changed contexts, rendered synthetic timing sections and tried shuffle
sentences. The 32- and 40-second sittings reconcile with the 52-second
step total once I subtract 20 seconds of repeated work. I did not run a
full Workflow or inspect the generated guide.

## Maintainer follow-up

The guide now distinguishes the errors available in every table from the
single overall winner assigned to an unranked group. It gives the size of
the gap an interaction must close, specifies that the fit beat its plain
version and separates the two-test example from the 50-test example.

The shuffle sentence distinguishes an equal score from a p-value at the
threshold. It explains that the unrounded p decides. The shared formatter
still shows very small p-values as “p < 0.001”, so that display alone
cannot reproduce a decision below 0.001. Changing the precision across
the Report is outside this correction.

## Standards

The README now defines Validation Leaderboard when it first uses the term
and includes both ways to earn a Lead. The Report assembles each sentence
from named parts in one f-string. The Run plan and Report share
`run_summary.estimate_has_range`, beside the formatter. The walk checks
distinguish the two sources and preserve any limit on coverage.

## Spec

The elastic-net warning and its docstring make no assumption about Split
sizes. The sittings count includes only sittings with completed pieces.
The Toolbox ships the rates from the Runtime profile. The guide distinguishes
the refusal above the Report's ranking from the unranked row below the ranked
fits in the Data packet. It distinguishes a refused plain fit with a Model
card from a candidate that drops out of the search.
