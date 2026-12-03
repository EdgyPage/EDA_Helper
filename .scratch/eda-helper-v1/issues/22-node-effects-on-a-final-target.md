# Estimating each Node's effect on a final Target

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/22-node-effects-on-a-final-target` (032f834), file `.scratch/eda-helper-v1/research/22-node-effects-on-a-final-target.md`

## Question

AFK. Given a user-drawn causal graph (a DAG) over business process steps and observational
data, one row per tracked unit joined from each step's dataset, how can each step's effect on
a final outcome be estimated honestly with numpy, pandas, scipy, statsmodels and scikit-learn
only? Cover: the backdoor criterion and choosing an adjustment set from the graph (Pearl), and
how short a numpy/pure-Python implementation of d-separation and a minimal adjustment set is;
total versus direct and indirect effects, and statsmodels' `Mediation` class with its
assumptions; path analysis as a sequence of regressions; what goes wrong when adjusting for a
mediator or a collider; selection bias when units that never reach the last step are dropped
(conditioning on reaching it), and honest options short of survival analysis; time-order
leakage; aggregating many events per unit at a step; and the wording a report should use for
effects that are causal only if the graph is right (sensitivity analysis such as E-values).
Cite Pearl, Hernán & Robins' "Causal Inference: What If", the statsmodels docs, and primary
papers.

## Answer

Resolved by research, 2026-12-03; it also covers the user's Q23–Q24 answers.

- **v1 approach:** one total-effect model per Node, never one big regression with every
  coefficient read as an effect (the Table 2 fallacy, Westreich & Greenland 2013). The user
  picks one exposure per Node; the Toolbox reads the adjustment set from the graph (Pearl's
  backdoor criterion, Henckel et al. 2022's O-set as the most precise valid set, cross-checked
  with a minimal set) and reports a standardized OLS or Logit estimate with robust SEs.
- **Graph code:** d-separation, the backdoor check, the O-set and minimal-set pruning in ~70
  lines of pure Python; the sketch ran correctly on test graphs, collider and M-bias included.
- **No direct/indirect split in v1:** it needs sequential ignorability, and natural effects
  aren't identified when a later step confounds mediator and outcome (Avin, Shpitser & Pearl
  2005). statsmodels `Mediation` handles 0-vs-1 exposure and one mediator, no sensitivity,
  and holds ~4 × rows × replications floats (~32 GB at 1M rows and 1,000 reps).
- **Units that never reach the last Node:** dropping them is selection bias (Hernán et al.
  2004). In order: a fixed cohort and follow-up window so "didn't reach" is observed; a
  Target defined for every Unit, or "reached the end" as its own outcome; inverse-probability
  weighting; Lee bounds; else label it "association among survivors".
- **Upstream Nodes with no Unit key:** `merge_asof(direction="backward")` on the Unit's step
  time bucket, or a background condition. The Unit stays the unit of analysis but the
  effective n is about the bucket count: cluster SEs on the bucket (Moulton 1990; Cameron &
  Miller 2015, warning on few clusters). A Calendar context Node carries trend, season and
  weekday; bucket fixed effects would absorb the exposure. Wording stays at "Units passing on
  days with…" (ecological inference).
- **Timestamp check:** warn, never refuse: per edge, the share of Units whose times run
  against it, with a tolerance; one vectorized subtraction per edge.
- **Wording and sensitivity:** template sentences beginning "If the drawn graph is right and
  complete…", a list of words to avoid, the E-value for binary Targets and the
  Cinelli–Hazlett robustness value for linear ones.
- **Unverified:** the robustness-value formula and E-value conversions for continuous Targets
  and common outcomes come from secondary restatements; "What If" chapter numbers follow the
  published structure; many primary papers cited from bibliographic knowledge.
- The findings end with 11 open questions for ticket 21.
