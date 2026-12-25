# 07: Can every model be replayed, and how closely?

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: 05
Findings: [07-can-every-model-replay](../research/07-can-every-model-replay.md), from `research/v06-07-can-every-model-replay` at `19f0835`.

## Question

D08 leaves no failure option. For every model and every kind of feature explore can publish, can a
throwaway script without `eda_helper` match its predictions and scores, and within what tolerance?

Build the scripts by hand on the example Study. Record for each model and feature: matched or not, the
largest difference, the lines of code needed, and what the run failed to record. Cover each model with
the Toolbox's own fitting, group aggregates, lags, encodings, made-up rows for class balance, and the
intervals as well as the scores. Try both the oldest and newest supported libraries. List what must
change in the Toolbox for the rest to match.

## Answer

**On the computer that made the run, yes, every one.** All 25 models explore can fit, all 30 kinds of
feature, and five complete scripts from Raw data to Confirmation matched within 1 part in 1,000,000. The
worst gap was 2 in 100 million. The rule was committed before any replay ran.

**On another processor, not yet.** Under another processor's matrix code four things broke:

- Quantile regression, by up to 9% of a prediction, since its solver stops short of the answer.
- Prediction intervals of a skewed Target, which use the same fits.
- The approximate kernel SVM for classes, since its solver stops too loosely.
- Trees or SMOTE that read a TF-IDF component that was only rounding noise.

Each has a mend tried on a small scale, and each mend moves published numbers once. The findings also
name about ten things a run must record. The row list matters most, since the rows one model reads
depend on every Predictor list.

- A script is about 400 lines for a plain model and 600 for the hardest.
- Cox has no Confirmation score, as explore never makes one.
- **Not tested:** the newest libraries, Linux, a real other processor, more than 6,000 rows and cleaning
  scripts.

**The maintainer's check.** The shallow tree and gradient boosting scripts were rerun without the Toolbox,
and every check passed. The scripts open the published numbers only after they have worked out their own.
One published prediction moved by 1 in 100,000 made the script fail, and so did one byte added to the
Raw data file.

The findings' questions for the user go to [13](13-tracing-every-number.md), and its scripts are the
starting point for [12](12-the-replay-script-s-shape.md).
