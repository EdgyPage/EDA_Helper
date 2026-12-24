# EDA Helper 0.5: decision log

Append only: a changed decision is a new entry that says what it supersedes. D01-D18 are the
user's answers in the charting grill of 2026-12-19; "as recommended" means the user took the
recommendation put to them.

## D01 - The version

The Toolbox stays 0.4.0 unless a ticket changes what a model does (a result the byte check
catches, D08); then it is 0.5.0, and the user raises it when that ticket opens a version item.
Nothing is exported to `main` in this map. The user: "we're not exporting to main yet but this
can be .5 if we change toolbox behavior of the models".

## D02 - The Run summary is the one record of a run

No new log. The Run summary keeps every sitting's lines, and a long step's lines for each
Target, model fit and search stage, each written as it ends, so a stopped or crashed run's
record holds what finished. It ships with the Toolbox in the Data packet. (As recommended.)

## D03 - Progress lines

A run prints a Progress line for each Target, model fit and search stage of a long step, as
"[02:14:07] models · order_value · knn fit 9/14 (41 s)", beside each piece's line as today.
Each Progress line is a Run summary line: a run prints no progress it doesn't record. Finer
counts (each prediction call, each importance pass) go in the line's counted work, never as
printed lines. The user: no "untracktable print statements except where a high level summary
is helpful eg model x fit 2/60 timestamp".

## D04 - The Runtime profile is the dev-side benchmark

`tests/toolbox/test_workflow_growth.py`'s Runtime profile is the one benchmark: it gains a
mode that names every model and runs every Target type, and its profiles are kept in a
committed, dev-only history folder, as `ci-history/` is. The full build's `make.py` and
`timings.py` retire into it; its comparison of Workflows and steps becomes the profile's
report. Never exported. (As recommended.)

## D05 - Optimize at low row counts

The user: "optimize for performance at low row counts with scaling counts and the time will
follow". Work is judged at the scaling tests' sizes, by how its cost grows between them.
Memory at size is held to the standard by projection; no million-row run.

## D06 - No threading

The user: "We're going to avoid parallel processing and threading because I can't guarantee
that behavior." The Toolbox stays single-threaded (its maths libraries pinned to one thread at
import). No threading flag for tests either: they already run in separate single-threaded
processes. (As recommended.)

## D07 - A speed-up should move no number

Prefer changes that leave every output the same. The user: "chunking changes may have
unintended consequences on seed performance, so I'd prefer b but it may have unintended
consequences on outputs for comparabiltiy." A change that moves a result is allowed only when
it is stated where the result is read (the Model card, the Run summary) and in `CHANGES.md`,
and it makes the version 0.5.0 (D01).

## D08 - The byte check is the gate

A dev tool runs a set of small runs across the seven Workflows on two commits and compares
their Reports and Data packets once per-run noise (the Report folder's random name, times,
memory, the hashes and fingerprints that hold them) is taken out. A pass is a pure speed-up; a
fail is a result change, named in its ticket. Numbers equal within floating-point rounding
count as the same only as an exception the user grants in a ticket. (As recommended.)

## D09 - Random draws don't depend on chunks

Chunked work draws its random numbers by row or Unit, never by chunk, so a different chunk
size gives the same draws. Written into `docs/agents/standards.md`. (As recommended.)

## D10 - The reporting schema is the Topic list

"Generalize our reporting schema" means the Topic list every Report is planned from. The Data
packet's layout (`graph/`, `table/`, `profile/`, `model-card/`, `test/`, `record/`) is
already one layout across Workflows and stays. (As recommended.)

## D11 - Every Report lists every Topic

A Report's index lists every Topic the Toolbox has. A Topic the run didn't fill is a row
giving why and what would fill it ("Model selection: run explore with a Target"); no empty
pages. (As recommended.)

## D12 - How this run ran

A Report has a Topic for its Run summary, "How this run ran", rather than only the evidence
library. (As recommended.)

## D13 - Each fit is kept under its own fingerprint

Explore's models step keeps each model fit under a fingerprint of its design (Target, list of
Predictors, model, settings and the rows it read), so the pass after its Decision refits only
what changed, and a stopped run reads back every fit it finished. No cheaper first pass: that
would change what the Decision proposes from. The step stays one piece. (As recommended.)

## D14 - The cost of permutation importance and kNN

Measure first (05), then a decision ticket (06) brings the user the numbers and the options:
importance only for the models the leaderboard keeps, a smaller stated sample for the costliest
models, fewer shuffles. The user: "keep knn in .5": kNN's cost is decided in this map, not
left for later. Any option chosen moves results (D07).

## D15 - Memory at size: research first

One research ticket finds why each step over the bound reads whole columns and which reads
can stream or sample within the standard; task tickets by Workflow follow from it. (As
recommended.)

## D16 - A first run's estimate

The Toolbox ships a rate for each method, in seconds per million Operations, from the Runtime
profile. The Run plan estimates a run with no earlier finished runs from those rates and says
it is on the reference machine; the Study's own finished runs replace them. The rates hold
nothing about the work computer. (As recommended.)

## D17 - The 0.5 notes drain into this map

Shared Topic wording, Diagnostics and Hypothesis testing, the two module splits, the Model
card pickle's hash and the unexplained time in `segments_and_leads` are each a ticket or part
of one. (As recommended.)

## D18 - The runtime target follows profiling

No time target is set before 05 measures where the time goes. (As recommended.)

## D19 - The reduction and stop rules are verified before any ships

From the grill of 2026-12-20 on the research report "Model cost at scale and when to stop
fitting variants" (kept as `research/model-cost-and-search-stopping.md`). The dimension
reduction procedure and the search's stop rules are tested empirically, on data whose answer
is known, before any becomes a Toolbox change. Each ends verified (a task ticket that changes
results, with its byte check and `CHANGES.md` line, opening the version item, D01), verified
with changes, or rejected with its evidence. Nothing reaches `eda_helper/` from the research
itself. The user: "keep it all in .5": the tickets are this map's, in stage 4 beside 05.

## D20 - The research harness lives on research branches

The experiments are scripts on `research/<ticket>` branches that call the Toolbox's own
functions (halving, search, reduction, suite_models); the findings come to dev as
`.scratch/eda-helper-v0.5/research/*.md`. A rule that becomes a ticket brings its own tests.

## D21 - Planted data carries the verdicts

Three sources, none downloaded: planted synthetic scenarios with known answers (the verdicts);
the Runtime profile's wide orders data (do the rules behave sensibly on realistic data); and
scikit-learn's bundled offline datasets and generators (published results). Scenarios: (a) a
low-dimensional signal inside wide data, (b) every column relevant, (c) pure noise, (d)
unscaled and categorical columns, (e) one clear winner, and one close tie within noise. Each
at 2k, 5k and 20k rows with 20 seeds, every rate with its interval.

## D22 - Decisions small, costs across the caps

The rules' choices are checked at 2k to 20k rows. Their cost is checked with single-model
timings on each side of each row cap (kNN's 20k kept rows, the kernel SVM's 50k, the first
halving rung's 25k, importance's 20k, gradient boosting's early stopping above 10k), at most
one 250k run per model, in the background. Never a whole Workflow at size.

## D23 - Pass criteria

The reduction procedure: its intrinsic-dimension estimate within ±20% of the planted
dimension; on low-dimensional planted data, kNN on the reduced columns no worse than on all of
them (paired Validation interval); kNN refused in at least 90% of noise seeds and wrongly
refused in at most 10% of good-data seeds; components kept within ±1 of the best number; its
thresholds tuned on half the seeds and judged on the other half. Stop rules, against a
reference search that fits every candidate, judged on a held-out Confirmation part: S1 picks
exactly what the reference picks with about 31% fewer fits; S2, S3 and S5 pick within one
standard error of the reference's best in at least 95% of seeds with fewer fits; S3 also
chooses more consistently across seeds than today's "smaller loss even when the intervals
overlap".

## D24 - Which rules now

The reduction procedure, S1, S2, S3 and S5. S4 (racing), S6 (Makarova-style termination), S7
(Hyperband brackets) and S8 (adaptive importance repeats) wait: they need new scoring code or
a statistics review first. The exact rank-one kNN distance update for permutation importance
goes to 05, as a speed-up that must move no number.

## D25 - A funnel that only removes, and a shuffle test for noise

The user, 2026-12-20: explore is an exhaustive EDA on correct leads, and knowing a Target or a
Predictor is noise is honest information. Iterative searches are fine so long as the search
space shrinks. So explore may run in rounds, each of which can only remove Targets,
Predictors or models, never add them; the rounds stop when one removes nothing or after a cap.
The costly resampled intervals (05: importance's and the Segment tables') run on the survivors
only. Rounds read Training and Validation rows only; Confirmation chooses nothing. A rule in
the Run file sets the rounds (a level, a cap, or `off`, which is today's single pass), and the
Report says what each round ruled out and why. Noise is judged by a seeded shuffle
(permutation) test with a stated error rate, never by a cut-off tuned on planted data; one
module holds it for every caller (the Target gate, Predictor screening, kNN's refusal and
permutation importance). Verified first (D19): research ticket 27.

Amended by D26 (no screen assumed; every option measured) and D27 (removals shorten
prediction lists only; the record keeps every Predictor with its class).

## D26 - No screen is assumed; every one is measured, and models are read by their size

The user, 2026-12-20: no assumption about which cleaning or screening works on real data.
The search, Predictor screening included, is exhaustive and independently measured, and
predictive performance trumps all. So no screen is chosen in advance, by research on planted
data or otherwise: each screen 27 verifies as sound (its false keeps bounded) is an option of
the search's predictors stage, its survivors scored on Validation like any option, and the
best by Validation is kept; Confirmation stays untouched. The screens are cheap; the cost is
fitting their survivor sets, which the funnel's rounds (D25) bound. Models are read in the
context of how many Predictors they use: the leaderboard and Report bucket them by Predictor
count, so a model's score sits beside the best one with fewer Predictors.

## D27 - Removals shorten prediction lists; the record keeps every Predictor

The user, 2026-12-20, after reading on AutoML's feature selection (AutoGluon's pruning,
DataRobot's competing lists, auto-sklearn's search over preprocessing): explore serves three
aims, discovery (keep every credible relationship and its evidence), prediction (each model's
smallest competitive list) and interpretation (say which relationships survived, were
redundant, depended on a partner, or remain uncertain). So the funnel's rounds (D25) remove
Predictors from prediction lists only. Nothing leaves the record: every Predictor a round
removes is classified as noise (no association), redundant (associated, but adding nothing
given another, such as a near-copy or a collinear cluster's member), interaction-only (adding
only with a partner) or uncertain, with its evidence, and the Report states it. Whether each
model family keeps its own list (AutoGluon's per-model acceptance) waits on 27's measurement.

## D28 - Lists are picked by the paired interval

The user, 2026-12-20, on 18's findings: D26's "the best by Validation is kept" becomes "the
full Predictor list is kept unless another list is clearly better by the paired Validation
interval" (18: 0.987 within one Confirmation SE, steadier across seeds, no cost on truth rows).
The smallest list within one SE of a model's best is shown beside it, never picked (18). Ticket
60.

## D29 - 06's choices: importance, Segment tables, the budget, convergence

The user, 2026-12-20, on 05's to 18's findings (the maintainer's recommendations, but 6):

- Permutation importance's intervals use 500 Unit resamples, not 2,000.
- Permutation importance is measured for the Leaderboard's models, and for any other fit D27's
  classes (redundant with which, interaction-only with which) need; every other Model card
  says it wasn't measured.
- Segment tables are made for the Leaderboard's top 5 models, not every compared model.
- The search's budget counts the halving's repeat rounds as free where the loss cache makes
  them free of fits (16: about 44% more candidates for the same budget).
- **Convergence is a fit's stop condition.** An iteration limit stays only for the edge case
  where a fit doesn't converge, and the Model card then says the fit stopped at the limit
  without converging (LinearSVR, from 17; any model with the same limit).
- `KNN_ROWS` and the importance sample stay as they are.

Each is a result change (D07) with its `CHANGES.md` line.

## D30 - No cap on run times; the version is 0.5.0

The user, 2026-12-20: no hard cap on run times, except strictly for testing iteration. 05's
2.5-hour figure for explore's every-model full build is a benchmark the Runtime profile reports
against, not a limit the Toolbox enforces (D18). The version is 0.5.0: the first result-changing
ticket to merge raises `eda_helper/version.txt` and opens `CHANGES.md`'s 0.5.0 section. 07's
optional numbering of explore's Units by code everywhere is not taken: 20's memory fix stands
alone. The beginner readers' wording stops (03, 08, 09, 10, 11, 28) are applied by the
maintainer and shown to the user to review: a first explore run's estimate says plainly which
steps it counts ("this counts 3 of 9 steps; the model steps aren't estimated yet"), and an
Experiment Report's index lists its checks before its effects.

## D31 - Each model family keeps its own Predictor list

The user, 2026-12-21, on 27's measurements: "Yes, keep a list per family". This settles
D27's open clause. In the rounds, compare each family's choices with its full list on
Validation, using D28's paired interval. Confirmation chooses nothing. Ticket 56.

## D32 - Research leakage now and decide implementation later

The user, 2026-12-21, on 29's tract 7: "Research now, decide implementation later".
The Run plan already proposes leaving out a Predictor that predicts almost alone.
Measure what that check catches and misses, including genuine strong Predictors it flags.
Ticket 67 reports the evidence. Changing the Toolbox waits for a separate decision.

## D33 - One cycle by default

The user delegated the default to the maintainer on 2026-12-21, asking for AutoML practice.
Keep the full list in contention and adopt a shorter list for a family only on Validation
evidence (D28, D31). [AutoGluon's optional feature pruning](https://auto.gluon.ai/1.5/api/autogluon.tabular.TabularPredictor.fit.html)
also checks the effect on each model's Validation score. The number of cycles is our choice.
In [27](research/27-noise-funnel.md), one cycle kept every planted Lead in 121 of 126 samples
and saved 81% of importance intervals. Repeated shortening kept every Lead in 116 and saved
70%. Ticket 53 defaults to `one` (gate, lists, fits, comparison with the baseline).
Keep `off`, `gate` and `shrink` as explicit choices. Confirmation never selects a list.

## D34 - Show the evidence when the Target gate stops a search

The user delegated this choice on 2026-12-21. Ticket 51 shows the baseline, linear and
nearest-neighbour Validation scores beside the reason the search stopped. Name the measure,
the shuffle count, the seed and p. Say what these two models failed to show on these rows.
A [permutation test](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.permutation_test_score.html)
can miss a relationship that the models cannot use. In 27 the gate missed weak planted
relations on small samples. Keep the Target in the record and say how to run without the gate.

## D35 - One shared choice within a Family

The user clarified D31 on 2026-12-21: "All models in a family share one list, even if
they favor different Predictors". For example, OLS and elastic net both belong to the
linear Family. This differs from the experiment in 27, which allowed one list per named
model. Its seven improvements in 160 samples cannot be attributed to Family sharing.

The user left the comparison to the maintainer. In 56 take the best eligible fit in the
Family on each distinct list. Apply D28 to the best alternative and the best full-list
fit, even when different models win. Use the same Validation rows and loss for both.
Keep the full list on a tie. Honour explicit Run file pins separately. Use the comparisons
made in 53, with no extra fits. Test the case where two members prefer different lists.

## D36 - Three questions in one table in Model selection

The user chose a table per Target, linked to the evidence (29, tract 4). In 53 account
for every offered Predictor, including those the chosen fit does without. Show separately:

- How did it relate to the Target on its own? Link to the Training association evidence.
- Did adding it to the others improve prediction? Use a paired Validation comparison only
  when that Predictor alone changed. If whole lists differed, give the list comparison and
  say the individual contribution was not isolated.
- Which fitted models relied on it? Link to their Model cards and permutation importance.
  Distinguish a fit that did not use it, a measurement that was omitted, and an interval
  that left the answer uncertain. Identify the class or whole Target each measure covers.

The same evidence supplies the class and partner where D27 calls for them. No additional
fits just to populate a cell. Leave the details in their existing Topics and Data packet.

## D37 - Effects keeps the event counts, and a run can read them

The user, 2026-12-23: "keep the event counts". v1-21's Q69 decided that a Node's events are offered
as Predictors: whether one happened, how many, and how long they lasted where the data has start
and end times. The code has built them since, and no effects run reads them. They stay, and
[74](issues/74-a-nodes-events-as-exposures.md) connects them.

## D38 - A long history scores only the models it needs on Confirmation

The user, 2026-12-23, agreed to the maintainer's recommendation. With three or more years of
history, Confirmation scores the models chosen on Validation and those with Segment tables, which
the Leads' persistence reads, in place of every compared model. The Confirmation table gets
shorter. [75](issues/75-long-histories-score-fewer-models.md) makes the change.

## D39 - Five faults found while planning 0.6 are mended in 0.5

The user, 2026-12-23: "write up the five fixes as 0.5 tickets". 0.6's research found them, and the maintainer
ran each again at `8b59d26`: the Target gate stops a search a plain fit would justify
([82](issues/82-a-plain-fit-can-overrule-the-target-gate.md)), and effects misreads keys written two ways
([83](issues/83-keys-written-two-ways.md)), a Node with no Unit key
([84](issues/84-a-keyless-node-read-past-the-outcome.md)), missing times
([85](issues/85-events-and-outcomes-with-no-time.md)) and Segments the exposure affects
([86](issues/86-segments-the-exposure-affects.md)). How each is mended is the maintainer's choice, in its
ticket. [66](issues/66-the-beginner-readers-stops.md) still goes last, after these.

## D40 - The Family's paired rule stays

[81](issues/81-measuring-the-family-list-rule.md) measured it on 240 samples against the rule before
56, the lowest Validation loss, and both lists competing. None was shown better on held-out rows
([findings](research/81-family-list-rule.md)). The change of pick in 56's byte check is rare: 2 of 240
samples, one each way. The paired rule's lists are steadier and a little longer. Only five of the
Model library's models were searched there, so it says nothing of kNN, forests or SVMs.

## D41 - 0.5's changed sentences and Reports stay as they are

The user, 2026-12-24, offered the [changed sentences](reports/changed-sentences.md) and the 10 choices
in [89's report](reports/89-persona-sweep.md): "I won't be giving any changes". So the sentences stand as
written, the two mends that add content stay, and none of the 10 is made in 0.5, an experiment's effect
read at the other Factors' first level among them. 0.5 doesn't ask again.
