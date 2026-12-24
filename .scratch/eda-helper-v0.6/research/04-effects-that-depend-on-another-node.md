# 04: Testing whether one Node's effect depends on another

Read against the code at `8b59d26`. How each claim is known: **[code]** read in the code;
**[measured]** run here on synthetic data, scripts in [`04/`](04/); **[source]** from a source opened
for this ticket, listed at the end; **[inferred]** my reasoning, not tested.

"Exposure" is the column whose effect is estimated. "Modifier" is a column that effect may depend on.

## In short

**Recommended.** For each exposure, test each allowed modifier in one model that holds what the graph
says to hold. Let every number column's own effect bend in that model, then test whether the exposure's
effect changes with the modifier, both steadily and by thirds of it. Report the difference between the
groups' effects with its interval. Correct over every pair tried, then estimate the finds again on
Confirmation.

**A modifier must be settled before the exposure.** Never use a column the exposure may have changed. So
of two columns, the later one is the exposure and the earlier one the modifier: "does oven temperature's
effect depend on supplier grade?", not the reverse.

**A graph's arrow doesn't say effects add up.** A modifier with its own arrow into the Target
contradicts nothing. One with no arrow does, and the Report asks about it.

**What it costs.** One more regression for each exposure and modifier. More tries find less: with a true
effect just large enough to find, 91% were found among 10 tried, 73% among 50 and 55% among 200
[measured].

**What it can't claim.**

- That changing the modifier would change the effect. The modifier may only go with the real cause.
- That no find means no dependence.
- Anything, if the graph leaves out a common cause of the exposure and the Target.

**Three faults today** [measured, one planted Study or case each]:

1. A Segment made from a column the exposure affects gives a false effect, with no warning.
2. The graph's check and search are blind to a pure interaction.
3. Segments' effects are listed side by side and nothing tests their difference.

## What the code does today

- `effects_models._exposure_effects_of` fits the same model again on each Segment's rows, over the
  every-Unit contrast. `_ols_estimate_of` says it holds no product of terms [code].
- **Nothing tests the difference between Segments.** The one function that compares two estimates,
  `difference_from_earlier_of`, is for Confirmation against the earlier estimate, and takes them as
  independent [code].
- Segments come only from Grouping and Period columns that a Node holds (`steps_effects._segments_of`).
  A number column can't be one unless it is grouped first [code].
- Each Target's effects and Segment effects share one Benjamini-Hochberg family [code].
- **The graph isn't asked whether a Segment is allowed.** The adjustment set is read for the exposure
  alone. `graph.is_valid_adjustment` could answer, but only tests call it [code].
- The what-if network fits each column on its parents with the plain OLS or Logit rows, so its
  scenarios can't show an effect that depends on another column either [code].

**The false Segment effect.** Temperature had no effect on scrap. Both it and unmeasured humidity caused
rework, and humidity caused scrap. Effects, with rework as a Grouping column, said [measured,
[`04/today.py`](04/today.py)]:

| Rows | Temperature's "effect" on scrap | 95% interval |
|---|---|---|
| Every Unit | 0.007 | -0.035 to 0.049 |
| rework = no | **-0.41** | -0.47 to -0.36 |
| rework = yes | **-0.62** | -0.69 to -0.54 |

Both false effects carry the words "if the drawn graph is right and complete". On that graph,
`is_valid_adjustment` answers that rework may not be held.

### Can the check and the search see a pure interaction?

**No.** They measure how two columns move together on average, and a pure interaction averages to zero.
Share of 100 samples where each saw the link, 5,000 rows a part, using the Toolbox's functions
[measured, [`04/graph_sees.py`](04/graph_sees.py)]. An interval for 0.00 is 0.00 to 0.04, and for 1.00 is
0.96 to 1.00.

| Planted | Check: grade | Check: temp | Search: grade | Search: temp | Trial product test |
|---|---|---|---|---|---|
| Nothing | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Two main effects, no interaction | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| **Pure interaction**, two numbers | **0.00** | **0.00** | **0.00** | **0.00** | 1.00 |
| **Pure interaction**, yes/no grade | **0.00** | **0.00** | **0.00** | **0.01** (0.00-0.05) | 1.00 |
| Temp has a main effect, grade only modifies | **0.00** | 1.00 | **0.00** | 1.00 | 1.00 |
| All three | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Temp's effect is a U, no interaction | **0.00** | **0.00** | **0.00** | **0.00** | 0.00 |
| Grade's effect is a U, temp related to it | 0.00 | 0.00 | 0.00 | 0.00 | 0.24 (0.17-0.33) |

- Checking grade given temp was also blind (0.00) in every row but the two where grade has its own main
  effect.
- Row 5 matters most here: a missing arrow for a column that only modifies is never reported.
- **An extra finding:** a U-shaped effect is missed too, since a tested number enters as one straight
  line.
- This is a known limit. Search methods of this kind assume every link shows between two columns, and
  exclusive-or relations break that. One remedy tests a column against pairs [source: Marx 2021; Ramazi
  and Kalantari, abstract only].
- **It can be made to see one.** The trial adds a product column to the same table and tests it given
  both columns. Its false finds in the last row come from the 10 bins leaving some of the curve behind,
  so it needs the smoother main effects below.
- Do it as a separate pass, not inside the search, which drops a link at its first test [inferred].

## What a graph says about effect modification

- **An arrow makes no claim of adding up.** The standard drawing has no mark for an interaction. One
  proposal adds a Node for the product [source: the E x G paper].
- **Dependence can come without a causal modifier.** Hair color can modify a drug's effect only because
  it goes with a gene [source: VanderWeele 2009]. So a modifier with no arrow into the Target may be a
  stand-in.
- **Two different claims** [source: VanderWeele 2009; VanderWeele and Knol 2014]:

| Claim | What must be right |
|---|---|
| **The effect differs** between groups | What confounds the exposure is held fixed, and so is the modifier |
| **Changing the modifier would change** the effect | That, and what confounds the modifier is held fixed too |

- The two agree when both hold and the modifier comes before the exposure [source: VanderWeele 2009].
- **The rule for the first claim:** some set of measured columns, together with the modifier, must meet
  the backdoor criterion [source: Pearl, Glymour and Jewell, Rule 2]. That rules out anything the exposure
  causes.
- **The scale matters.** If both columns affect the Target, there is an interaction on at least one scale
  [source: VanderWeele and Knol]. A log-odds step of 1 is 7 points from a 4.7% base and 23 points from
  50%, with no product in the Logit. The Report should keep percentage points, as effects does now, and
  say so.

## Which columns may be a modifier

| Column | Allowed? | Why |
|---|---|---|
| At a Node before the exposure, or one it doesn't lead to, recorded before the exposure | **Yes** | It can't be a result of the exposure |
| Already in the adjustment set | **Yes** | The safest: already held |
| In the exposure's own Node | Only if marked recorded before it | As for adjustment today |
| At a Node the exposure leads to | **No** | Fault 1 above |
| Drawn before the exposure, but its time is after it | **No**, and ask | Times are true (D03) |
| Drawn after the exposure, but its time is before it | Not used by default, and ask | The time supports it, the graph doesn't |
| No time, or the same time | Only if the user says it is fixed beforehand | It can't be ordered |
| After the outcome, or made from the Target | **Never** | It may be a result of the outcome |
| Day-level, with no Unit key | **Yes**, clustered by day | Below |

- Judge time Unit by Unit, and count the Units out of order. A recording time may be later than the
  fact, as ticket 03 found.
- **Adding the modifier can break a sound set**, by opening a path between two unmeasured causes [source:
  Cinelli, Model 7]. That was rare: 0 of 2,172 random graphs, then 7 of 13,391 with half the other Nodes
  unmeasured [measured, [`04/modifier_sets.py`](04/modifier_sets.py)].
- **One rule found a valid set every time one existed**, in 15,556 of 15,556 graphs: hold every measured
  Node, not caused by the exposure, that leads to the exposure, the Target or the modifier once the
  exposure's own arrows are cut [measured]. Try the usual set with the modifier first, then this one,
  else refuse and say why.
- **Swap roles rather than give up.** If the pair is refused because the modifier comes later, test the
  later column's effect by the earlier one.

## The methods compared

2,000 rows, tests at 0.05, share of 500 samples [measured, [`04/candidate_tests.py`](04/candidate_tests.py),
[`04/second_round.py`](04/second_round.py)]. The rule was fixed first: false finds must stay near 0.05 in
every case with nothing to find.

**False finds in the first round.** The first two methods read today's table by eye.

| Method | All straight | Exposure's own effect curved | Confounder's effect curved |
|---|---|---|---|
| One group's interval leaves out 0, another's doesn't | 0.00 | **0.69** | 0.00 |
| Two groups' intervals don't overlap | 0.02 | **1.00** | 0.01 |
| Difference between separately fitted groups | 0.04 | **1.00** | 0.05 |
| Product, straight main effects | 0.05 | **1.00** | **1.00** |
| Product, main effects in 10 bins | 0.05 | **0.99** | **0.49** |
| Double machine learning, then product (100 samples) | 0.03 (0.01-0.08) | **1.00** (0.96-1.00) | 0.10 (0.06-0.17) |

The curved cases have the modifier related to the curved column. **None was fit to use.** The cause is
known: a missing square makes a false product when columns are related [source: Ganzach 1997], and straight
main effects can inflate false finds, which bending them mostly fixes [source: Zhang 2020, abstract only].

Reading by eye also misses real ones: "one is clear and the other isn't" caught a real half-size
dependence in 0.23 (0.19-0.27) of samples, where the tests caught 0.99 or more.

**Second round**, new seeds, main effects as a smooth curve and 10 bins. False finds were 0.02 to 0.06 in
all six cases, now with steps and uneven spread too. The highest interval end was 0.09, so all pass the
rule. Real ones found:

| Planted, at small sizes | Steady change | By thirds | **Both (recommended)** |
|---|---|---|---|
| Steady, 0.06 | 0.73 (0.69-0.77) | 0.55 (0.51-0.59) | 0.59 (0.55-0.64) |
| Only above the modifier's 80th percentile, 0.15 | 0.44 (0.40-0.49) | 0.35 (0.31-0.39) | 0.38 (0.33-0.42) |
| At both ends, not the middle, 0.06 | **0.04** (0.03-0.06) | 0.30 (0.26-0.34) | 0.25 (0.21-0.29) |
| Yes/no modifier, 0.06 | 0.73 (0.69-0.77) | 0.73 (0.69-0.77) | 0.73 (0.69-0.77) |

"Both" gives up some power on a steady change so as not to be blind to one at the ends. That fits "no
assumed screens".

| Method | Assumes | Cost | Verdict |
|---|---|---|---|
| Segments' difference | Nothing curved in the exposure; rows enough in each | None extra | Good to show, not to test with |
| Product, straight | Every main effect is straight | One fit | **No** |
| **Product and thirds, bent main effects** | Other columns' effects add up; enough rows across the overlap | One fit, about 16 terms a number column | **Yes** |
| Double machine learning, R-learner | The exposure's own effect is straight; overlap | About 0.4 s at 2,000 rows, 10 boosted fits | Not first; perhaps a later cross-check |
| Causal forest | As above, plus enough rows to search | A forest; I know of none in the allowed libraries | **No** |

- **Double machine learning** predicts the exposure and the Target from the other columns on held-out
  folds, then relates what is left [source: Chernozhukov 2018]. The R-learner does this for effects that
  vary [source: Nie and Wager]. A regression on groups then gives intervals [source: Semenova and
  Chernozhukov]. It protects against curved confounders, not a curved exposure, as measured above.
- **Forests' overall tests can be weaker than a named question.** In its authors' own example the overall
  tests found little, and asking about one named column found more [source: Athey and Wager].
- **Conditional independence tests.** The common residual test sees only the average relation, so it
  shares the graph check's blindness. A weighted one sees more, at a cost in power where the plain one
  already works [source: Scheidegger 2022].
- **Size.** Ten number columns took 151 terms and 0.56 s at 10,000 rows [measured]. By arithmetic, about
  a minute each at 1,000,000. Build the held columns once for each exposure and add each modifier's to
  them.

**Interactions need more rows.** With two equal groups, the difference between their effects has twice
the standard error of the overall effect. So the same size needs 4 times the rows, and half the size
needs 16 [inferred, by algebra].

**Shared days.** Where a day's value is shared by its orders and days differ by grade, HC3 errors gave
0.27 (0.22-0.32) false finds, and errors clustered by day 0.05 (0.03-0.08) [measured, 300 samples]. Use the
day clusters effects already has. The same will hold for shared batches [inferred].

## How many modifiers can be tried

8,000 rows to search and 2,000 for Confirmation [measured, [`04/many_modifiers.py`](04/many_modifiers.py)];
200 samples, or 100 where 200 were tried. The planted size is 0.04, about 3.6 standard errors.

| Tried | Any false claim with nothing there, uncorrected | The same, Benjamini-Hochberg | Real ones found, Benjamini-Hochberg | Holm |
|---|---|---|---|---|
| 10 | 0.29 (0.24-0.36) | 0.06 (0.03-0.10) | 0.91 (0.88-0.94) | 0.84 (0.81-0.88) |
| 50 | 0.86 (0.81-0.90) | 0.04 (0.02-0.08) | 0.73 (0.69-0.76) | 0.60 (0.56-0.64) |
| 200 | 1.00 (0.96-1.00) | 0.03 (0.01-0.08) | 0.55 (0.49-0.60) | 0.45 (0.39-0.51) |

- **No cap is needed, only the full count.** Showing just the smallest p-value without the count is as
  bad as no correction: 1.00 false at 200.
- With 3 real ones among 50 or 200, Benjamini-Hochberg made a false claim in about 15% of samples, but on average
  4% of its claims were false. That is what it promises.
- **Finds look too large.** At 200 tried they came out 1.21 times their true size, and 1.06 times on
  Confirmation. So the Report leads with Confirmation's figure.
- **Look-alikes are found too.** About 1 to 3 columns a sample that only go with the real modifier were
  claimed as well. List modifiers that go together as one find.
- **Give these tests their own family** for each Target, beside the effects' one, so that hundreds of
  tries don't weaken the effects [inferred]. Every graph, exposure and modifier tried counts, including
  the refused ones by name. Pairs the user named before the run form a small family of their own.
- If only some Targets' families are shown, the level inside each should shrink by the share shown
  [source: Benjamini and Bogomolov].

## When the data contradicts the graph

The graph still says what to adjust for (D03). The Toolbox never edits it.

| What the data shows | What effects does | What it asks |
|---|---|---|
| A modifier with an arrow into the Target | Reports it. No contradiction | Nothing |
| A modifier with **no path** to the Target | Reports the difference, marked as not in the graph | "Does it act on the Target, or go with something that does?" |
| An earlier column and the Target stay related, against the graph | Keeps the graph's estimate first. Beside it, the estimate holding that column too, if it is allowed | "Is an arrow missing?" |
| The two estimates disagree by more than their interval | Says the effect depends on the answer, and leads with neither | The same |
| Times run against an arrow | Doesn't use the column as a modifier; keeps the estimate, with a warning | "Is the arrow, the key or the attachment wrong?" |
| The modifier is related to the exposure where the graph says it isn't | Withholds the modifier claim if the modifier may come later | "Did the exposure change it?" |

- **Don't adjust for whatever the data suggests by itself.** Relation alone can't tell a common cause
  from a common result, and holding a common result creates bias [source: Cinelli]. Time rules out some,
  not all.
- An estimate under a contradicted graph is still an estimate **under that graph**. It shouldn't be the
  Report's headline until the user answers [inferred].
- "Not contradicted" must say what was looked for: straight-line links, and pairs if the new pass ran.

## Worked example

8,000 orders. Temperature raises scrap for grade B only. The drawn graph is Receiving, then Baking, then
Ship, with no arrow from Receiving to Ship. Figures are from [`04/today.py`](04/today.py) [measured].

**Today** the Report gives three claims and no comparison: 0.293 for every Unit, 0.001 for grade A
(-0.038 to 0.039) and 0.665 for grade B (0.619 to 0.711). The check does contradict the graph here, at
0.060 against a threshold of 0.045, because grade also had a slight average effect. It says nothing of
temperature.

**A Report could print:**

> **Oven temperature's effect on scrap depends on supplier grade.** If the drawn graph is right and
> complete, moving temperature from 194.9 to 208.6 changes scrap by 0.665 for grade B and by 0.001 for
> grade A. The difference is 0.679 (95% interval 0.614 to 0.743).
>
> This was 1 of *N* pairs tried on scrap, and it holds after correcting for all of them. On the
> Confirmation orders the difference was *D* (*low* to *high*).
>
> This says where temperature matters. It doesn't say that changing the grade would change it: grade may
> go with something else that does.
>
> **A question about your graph.** It has no arrow from Receiving to Ship, but grade changes what
> temperature does to scrap. Does grade act on scrap directly, or does it go with something not drawn?
> Holding grade fixed as well, temperature's effect for every order is 0.275, not 0.293.

*N*, *D* and its interval weren't run. The difference isn't exactly 0.665 less 0.001, since it comes from
one model of all the orders. The Report should take the groups' effects from that model too, so the
figures add up.

**When nothing is found:**

> No dependence was found among the *N* pairs tried. A difference smaller than *S* could have been missed.

**When it is refused:**

> Temperature's effect wasn't split by rework. Your graph says temperature affects rework, so comparing
> orders by rework could create a difference that isn't there.

**When a model holds a product,** an effect "for every Unit" should be the average over the Units, not
the coefficient. A model that leaves a true product out weights groups by how much the exposure varies in
them [inferred, by algebra].

## What I could not determine

- How the recommended test does on a yes/no Target, a category exposure, or a modifier with many levels.
  Only number Targets and number or yes/no modifiers were run. The first needs the Logit with products
  and the difference in percentage points.
- How often real modifiers act without a main effect. That needs real data; ticket 02 asks it too.
- How the test does with many confounders, some with interactions of their own. Holding exposure by
  confounder too cut false credit to a stand-in from 0.21 to 0.06 [measured], but which to hold is open.
- False finds at 1,000,000 rows, where a tiny leftover curve could pass any test. A smallest size worth
  reporting may be needed, as the graph check has.
- The pair pass over a whole graph: its false finds and cost weren't measured beyond one pair.
- Whether three-way dependence is worth a search. Not looked at.

**About the runs.** All are synthetic, with normal columns and clean noise. Some second-round runs took
about 100 seconds, and one was stopped at 115, over the minute planned; its last part was run again with
fewer samples. The second round was designed after seeing the first, on new seeds. `graph_sees.py` and
`modifier_sets.py` were each extended once after a first look, as they say. To run `today.py` or
`modifier_sets.py`, put the repo's top folder on `PYTHONPATH`, with `PYTHONUTF8=1`.

## Sources

Opened and read, in the parts used:

- Pearl, Glymour and Jewell 2016, *Causal Inference in Statistics: A Primer*, chapter 3:
  https://bayes.cs.ucla.edu/PRIMER/primer-ch3.pdf
- VanderWeele 2009, interaction and effect modification (a course's copy):
  https://people.montefiore.uliege.be/kvansteen/GeneticEpi/ac1415/VanderWeele2009.pdf
- VanderWeele and Knol 2014, a tutorial on interaction:
  https://hsph.harvard.edu/wp-content/uploads/2024/10/InteractionTutorial_EM-1.pdf
- Cinelli, Forney and Pearl 2022, good and bad controls: https://ftp.cs.ucla.edu/pub/stat_ser/r493.pdf
- Marx, Gretton and Mooij 2021, a weaker faithfulness assumption: https://arxiv.org/pdf/2010.14265
- Scheidegger, Hörrmann and Bühlmann 2022, the weighted covariance test: https://arxiv.org/pdf/2111.04361
- Chernozhukov and others 2018, double machine learning: https://arxiv.org/pdf/1608.00060
- Nie and Wager, the R-learner: https://arxiv.org/pdf/1712.04912
- Semenova and Chernozhukov, abstract and introduction: https://arxiv.org/pdf/1702.06240
- Athey and Wager 2019, causal forests, an application: https://arxiv.org/pdf/1902.07409
- Ganzach 1997, misleading interaction terms, abstract and introduction:
  https://www.tau.ac.il/~yoavgn/files/misleading_interactions.pdf

Read only through a fetching tool's summary of the page:

- "A proposal for capturing interaction and effect modification using DAGs" (the E x G paper), PMC9365632
  through Europe PMC: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9365632/fullTextXML
- Benjamini and Bogomolov, families of hypotheses: https://ar5iv.labs.arxiv.org/html/1106.3670

Abstract only: Zhang and others 2020, misspecified main effects, https://doi.org/10.1002/sim.8505; Ramazi
and Kalantari, https://proceedings.mlr.press/v337/ramazi26a.html

Could not open, so not relied on: VanderWeele and Robins 2007, four types of effect modification;
Vansteelandt and others 2008, robust tests of interactions; Gelman's note on 16 times the sample; Knol and
others 2011 and Altman and Bland 2003, on comparing subgroups' intervals.
