# 01: kNN's predictions are the single largest cost in Explore's models step

Status: out-of-scope
Type: task

## What prompted it

The full prototype build of 2026-12-19 named every model that isn't always run (`suite.add`,
14 models) on the example Study's Clean orders, 50,183 rows, six Targets. Its timers wrapped
each model's fit and predict (the build's `Prototype/full-build-2026-12-19/`, git-ignored:
`performance.md` and `part-times.json`). The timers' counts span both sittings of the models
step (ticket 02).

kNN's predictions took 41.4 minutes over 1,795 calls of up to `PREDICT_ROWS` rows, 1.4 s
each, against 1.2 s for all 56 of its fits. Nearly all of it is the models step: 532 s for
channel, 323 s items, 683 s late, 632 s order_value, 283 s priority. Confirmation and
`segments_and_leads` together spent under 30 s on it. The next largest single costs were the
approximate kernel SVM's fits (24.7 minutes, 65 fits) and the guided search (24.3 minutes,
which holds fits of its own); every linear model, GLM, LDA, QDA, naive Bayes and tree took
seconds.

## Where the time goes, as read from the code

- `suite_models.fit_knn` keeps a stated sample of `KNN_ROWS` (20,000) Training rows, and
  `predict_knn` searches all of them for each row it predicts, by brute force, within
  `KNN_WORKING_MEGABYTES`. `rules.json` states it: O(n_v·m_k·q) to predict.
- `steps_explore_models._model_evidence_of` runs `understanding.permutation_importances_of`
  on every fit, each model on each list of Predictors, for its Model card. That predicts up to
  `IMPORTANCE_ROWS` (20,000) Validation rows once, then `IMPORTANCE_REPEATS` (5) times for each
  Predictor and each collinear cluster: about 180 predictions for order_value's 36 full
  Predictors.
- So each kNN fit's card costs on the order of 20,000 × 20,000 × q distance terms, a hundred
  or more times over. The other models predict in time linear in the rows.

kNN is "run when named", so only a person who names it pays this.

## The task

Make kNN's evidence cost what its other work costs, without changing what its Model card
says beyond its stated sample. Directions to weigh, not decided:

- a smaller stated sample of rows for kNN's permutation importance (the card already states
  its sample);
- a smaller kept sample (`KNN_ROWS`) where the Training rows allow it; a tree index won't
  help, since sklearn's default `algorithm="auto"` already picks brute force for a design of
  this many columns;
- importance for the models the leaderboard keeps, not every fit (which changes what every
  model's card holds: the user's decision).

Keep the run's results the same where the sample is unchanged; a scaling test
(`tools/run_tests.py scaling`) holds the new bound. Per the 0.5 notes, this waits for the
version that takes up performance.

## Comments

- 2026-12-19, the maintainer: moved to the 0.5 map, `.scratch/eda-helper-v0.5/map.md`, as its ticket 05 and 06 (06 decides kNN's cost in 0.5). Not resolved here.
