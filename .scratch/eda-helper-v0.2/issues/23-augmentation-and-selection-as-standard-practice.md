# Augmentation and selection as standard practice

Type: grilling
Status: open
Release: 0.3
Blocked by: 10, 22, 24

## Question

How do augmentation and selection become standard practice, kept only where they make a model
better, without spending the Report's honesty? From 22's findings, settle which techniques the
Toolbox tries by default and for which models and Targets; that they touch the Training part
only; how a variant is chosen on the Validation part (with the winner's curse sentence v1 already
gives), and how the chosen one is confirmed once on the Confirmation part beside the plain fit;
how calibration is checked and repaired after resampling; that every test, interval and n in the
Report counts real rows only; the search's cost and its cap in the Run summary; how the Run file
turns a technique on, off or pins it; and how a Model card records the augmentation and selection
a model was fitted with. Fitting with weights, from the fog, is settled here.

Settled in 01 (Q27 to Q29): the six guardrails, held by tests; selection covers Predictors, the
augmentation technique and its settings, and Training rows (scored always on the whole Validation
and Confirmation parts); justified defaults with a cap, widened in the Run file up to a full
overnight sweep that the Run plan estimates and checkpoints resume. Left here: the defaults
themselves and their justifications, the cap, the sweep's levels and their Run file form, the row
selection rules (which outliers, which years) and their Report wording; and, from 24 (Q30), the
dimensionality reduction suite as a third kind of variant: which techniques run by default,
how components are chosen, and how a component model's loadings show on its Model card.
