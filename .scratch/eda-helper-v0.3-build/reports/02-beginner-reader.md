# Beginner reader report for ticket 02

I read the changed glossary entries, record docstrings and Source line wording as a Python-literate analyst new to EDA Helper.

## Stops a wording edit can resolve

- `CONTEXT.md:117` — “whose combination of Predictor values is rare compared with the other rows.” I first read “rare” as counting exact matches, which would make nearly every combination of continuous measurements rare. An example where both values are common on their own but seldom occur together would ground the definition. **Reread.**
- `CONTEXT.md:237` — “makes the other columns add no information about a Target once the set is known.” I had to read this twice to see that the remaining columns are being compared after I already know the blanket columns’ values. Saying that directly would help. “Parents” and “children” then sent me to the Causal graph entry. A short explanation of which arrows point into and out of the Target would save that lookup. The distinction between a set found from the data and one read from the graph helped. **Reread.**
- `CONTEXT.md:242` — “describes each Node’s possible values given the values of its parent Nodes.” I expected a Bayesian network to assign probabilities, but “possible values” sounded like a list of allowable values. Saying that the model describes how likely the values are given the parent values would make the distinction clear. **Reread.**
- `CONTEXT.md:332` — “marks ties with the winner and each family’s best.” I initially read this as two kinds of tie, including ties with each family’s best. Separate the two marks: fits tied with the overall winner and the best fit in each family. **Reread.**
- `CONTEXT.md:346` — “on behalf of other models that may use its choice.” I could not picture what the other models take from the stand-in. An example where a stand-in compares two ways to fill missing values and another model uses the selected fill would show that the choice carries forward. `CONTEXT.md:354` also sent me back to resolve “a different fill” as a way of filling missing values. **Reread.**
- `CONTEXT.md:358` — “planned fits and share of the stated work.” I could not tell whether the share meant minutes, number of fits or computing work. The Operation entry resolved the term. Identify the share as a fraction of the planned operations here. **Stuck until lookup.**
- `CONTEXT.md:382` and `eda_helper/records.py:467` — “average prediction at different values of one Predictor” and “one sampled row’s predictions at those same values.” I first expected each average to use the rows already observed at that Predictor value. The individual lines made that reading impossible for a continuous Predictor. An example that changes order size for the same sampled orders while keeping their other values would explain both lines and averages. In `GraphRequest` at `eda_helper/records.py:361`, explicitly calling `y` the Target column would also help distinguish the requested column from the predictions drawn on that axis. **Stuck on how the graph is made.**
- `CONTEXT.md:393` and `:397` — “for a stated share of comparable new rows.” I had to distinguish the range or set shown for one row from coverage counted across many rows. An example such as a 90% prediction set aiming to contain the observed class for about 90 of 100 comparable new rows would show the denominator. The analogous numeric example would distinguish a prediction interval from an interval for a fitted mean. **Reread.**
- `eda_helper/records.py:427` — “last round of successive halving it reached.” I know what an integer round number is, but I did not know what gets halved or why later rounds matter. A short description of screening candidates in rounds and carrying better candidates forward to larger Training samples would make `rung` readable. **Stuck until lookup.**
- `eda_helper/records.py:480`, `:490` and `:512` — “in the order of the Training row counts,” “expected cost per row … at each threshold,” and “partial correlation after adjusting for the other columns.” I had to infer that the first record pairs each Training size with the score from a refit at that size, that the second threshold is a predicted probability used to make a decision, and that the edge describes association between two columns after accounting for the other columns in the graph. Naming those relationships directly would help. **A reread for each.**

The new Source line fragment, “test Welch’s t-test; Test ledger row test:delivery-days-by-site,” told me where to look up the test. There was no point where I needed the p-value in the caption itself. The docstring example at `eda_helper/records.py:404` shows the no-test case. Adding a tested example there would let me see both forms without reading the formatter.

## Stops that affect a claim

- `CONTEXT.md:362` — “The minutes allowed for the guided search.” I read this as a cutoff. If I entered 30 minutes, I would expect the search to stop by then. The recorded decision says the budget guides the work and an overrun warns. The wording should convey that behavior without promising a wall-clock limit. **Reread.**
- `CONTEXT.md:333` — “the best fit from each other family in the top 10.” With a Leaderboard set to show five or twenty entries, I cannot tell whether ten is still the cutoff for Confirmation. Clarifying that sentence requires settling which limit it means. **Stuck.**

I read no changed Report or Statistics guide sentence that claims more than its numbers show. The changed Source line identifies a test and ledger row without asserting a result.

## Three costliest stops

1. Working out which rows the model curve averages and what each individual line changes.
2. Working out how the Confirmation rule applies when the displayed Leaderboard length changes.
3. Finding out what advances from one successive-halving round to the next.
