# Whether an effect depends on another column

Level: Beyond
Kind: Method
Runs as: `effects_models.effect_dependences_of`
Source checked: yes

## What it is

Oven temperature may raise scrap for one supplier grade and do nothing for another. One figure for every
Unit hides that. This method asks, for each exposure (the column an effects run moves), whether the
Target's change with it is larger for some Units than for others, by another column. That other column is
called the modifier. An engineer would call this an interaction between the two.

## When the Toolbox runs or proposes it

effects always runs it, in its Node effects step, for each Target, each Causal graph you drew, each
exposure and every other column that was settled before the exposure. You don't name the pairs.

A column may be a modifier only where something shows that the exposure can't have changed it:

- At a Node with a path of arrows to the exposure's Node. The pair isn't tried if more than 1 Unit in 100
  was there after the exposure's Node by over an hour. The Report then asks whether the arrow, the key or
  the attached data is wrong.
- At a Node with no path of arrows either way, where at least 99 Units in 100 were there first. With no
  times, or the same time, the pair isn't tried.
- At the exposure's own Node, where the graph marks it as recorded before the exposure.
- Never at the Target's Node, and never at a Node that the exposure's Node leads to. Comparing Units by a column
  the exposure changed can show a difference that isn't there.

Where the exposure came first instead, the two swap: the later column becomes the exposure and the
earlier one the modifier. The Report lists each pair that wasn't tried, and why.

A Node's time is read at the event its values come from: for a Unit inspected twice, whose second result is
the one used, the second inspection's time. If either Node's times are only dates, days are
compared.

## What it assumes, and how the Toolbox checks

- That the drawn graph is right and complete. Nothing in the data can confirm it.
- That holding the modifier fixed too leaves no route open: no path, other than the exposure's own effect,
  that links the exposure to the Target. Holding one more column can open a route, by linking two columns
  that were unrelated. The Toolbox checks the graph. It holds the exposure's adjustment set and the
  modifier. Where that opens a route, it holds instead every measured Node that leads to the exposure, the
  Target or the modifier and that the exposure doesn't change. If that leaves one open too, the pair isn't
  tried.
- That the other columns' effects add up.
- Enough Units. A group needs 30, and with standard errors clustered by day the Units need 30 days.
  A category with more than 8 levels keeps its 7 largest, and the rest count as one group that isn't
  compared.
- That the exposure is a number or yes/no. A category exposure isn't tried.

Relations needn't be straight lines. A bend left out can pass for a dependence, so each number column's own
effect may bend and step in the model.

Every pair tried on a Target counts in one family, adjusted together by Benjamini-Hochberg, apart from the
estimates' own family.

## Its effect size, and how to read it

The difference between two groups' effects, in the Target's units, or in percentage points for a yes/no
Target. For example: "If the drawn graph is right and complete, on the Confirmation part, scrap changes by
0.67 with grade = B and by 0.00 with grade = A, a difference of 0.67 (95% interval 0.58 to 0.76; n = 1,600
Units), as temperature goes from 195 to 209, its 25th to 75th percentile on the Training and Validation
parts, with the columns the graph calls for held fixed." The Report names those columns under it.

A category is compared by its levels and a number by its thirds. The groups named are the two whose
effects differ by the most of their difference's standard errors. Both effects and the difference come from one model, so they
add up.

Each find is estimated again on the Confirmation part, and that figure comes first. A find picked from
many tends to look too large where it was picked. The find is then called consistent with the earlier
estimate, or not, by the rule the effects themselves are read by: consistent where the interval of the change
between the two figures holds 0. The overview gives both figures. It says "Consistent" or "Different", and
for a different one whether it is smaller, larger or of the other sign, and by how much.

The Report also says what could have been missed, for the pair that needs the largest difference to be found. It
gives the true difference between the two groups compared that the pair's test would find at least 80% of the
time, judged at the strictest level the adjustment sets, the smallest p-value's. A smaller difference is missed
more often. The more pairs, the larger the figure gets. With three groups or more, the figure assumes the
pattern hardest to find: the other groups' effects lie about halfway between the two, and the effect is the
same all through each group.

Columns that go closely together, such as a supplier's grade and its certificate, are listed as one find
under the stronger. Closely means that their groups correlate at 0.5 or more.

## What it can't tell you

- That changing the modifier would change anything. Grade may only go with something else that does. The
  method says which groups differ, not why.
- That a pair not found has none. The Report says what could have been missed.
- Which of two columns that go together is the one that matters. If the exposure goes with two columns and
  its effect depends on one, the other can be found too.
- Whether three columns act together. Only pairs are tried.

## Going further

The model holds each number column as a cubic curve that may turn at its quartiles, with a step at each
tenth. To that it adds the exposure times the modifier: steadily for a number, and by group. A steady product
alone misses a change at both ends of a number that isn't in its middle, and the thirds see it. A Wald test
asks at once whether all of these are zero, with standard errors robust to uneven spread, or clustered by
day.

For a yes/no Target the model is a Logit, and the test is of the change in percentage points. This matters:
where grade alone makes scrap common, the same step on the Logit's own scale is more points. So a dependence
in points can be there with none on the Logit's scale. Points are what the Report states, so points are what is
tested.

For two groups of about the same size and spread, the difference between their effects has about twice the
standard error of the one figure for every Unit, so finding a difference of the same size takes about 4 times
the Units. Where one group is much smaller, it takes more.

Two finds go closely together where some score of one's groups and some score of the other's correlate at 0.5
or more (the first canonical correlation).

## Sources

- VanderWeele, T. J. (2009). On the distinction between interaction and effect modification.
  Epidemiology, 20(6), 863-871. Read as a course's copy at
  people.montefiore.uliege.be/kvansteen/GeneticEpi/ac1415/VanderWeele2009.pdf. That an effect may differ
  between groups of a column that changes nothing itself.
- VanderWeele, T. J., & Knol, M. J. (2014). A tutorial on interaction. Epidemiologic Methods, 3(1), 33-72.
  hsph.harvard.edu/wp-content/uploads/2024/10/InteractionTutorial_EM-1.pdf. That the answer depends on the
  scale, and what each claim needs held fixed.
- Pearl, J., Glymour, M., & Jewell, N. P. (2016). Causal Inference in Statistics: A Primer, chapter 3.
  bayes.cs.ucla.edu/PRIMER/primer-ch3.pdf. The rule for an effect within groups of a column.
- Cinelli, C., Forney, A., & Pearl, J. (2022). A crash course in good and bad controls.
  ftp.cs.ucla.edu/pub/stat_ser/r493.pdf. That holding one more column can open a route.
- Ganzach, Y. (1997). Misleading interaction and curvilinear terms. Psychological Methods, 2(3), 235-247.
  tau.ac.il/~yoavgn/files/misleading_interactions.pdf. That a bend left out can pass for a product of two
  related columns (its abstract and introduction).
