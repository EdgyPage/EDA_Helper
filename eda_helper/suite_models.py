"""The models table, the Model library: one row per model the suite can fit, each with its two
functions, what it is for, the Target types it applies to, its tier, its family and its vetted
settings: the always-run rows, and the proposed, named and out rows in the same shape. Each
row's data is the shared rule data's (`rules.json`'s models section), which the Statistics
guide's Model library page lists too; `MODELS` joins each row to its functions. The tiers, the
rows' data and their vetted settings are read in `run_file`, whose check of `suite` reads them
too.

The always-run rows, fitted for every Target:

- **the baseline**: the Training part's median for a number Target, each class's share
  otherwise (its most common class, as a chance);
- **the explanatory model** by Target type: OLS with HC3 standard errors (number), Logit
  (yes/no), Poisson (count) or, on the stated sample, the multinomial Logit (up to
  `MOST_CLASSES` classes) and the ordered Logit, which has no constant;
- **gradient boosting** (scikit-learn's HistGradientBoosting, on the Poisson loss for counts);
- **a shallow tree**, readable as rules, whose pairs of columns split on together are
  candidates for a combination Predictor;
- for a number Target, **quantile regression** at the median and the 90th percentile;
- for a time-to-event Target, Kaplan-Meier over every Training Unit as the baseline and the
  **Cox proportional hazards** model on each list of Predictors, which read the Target's
  follow-up rather than one column and so are fitted and scored apart, by
  `time_to_event_fits_of` and `time_to_event_scores_of`: Harrell's C on the Validation
  part, with an interval resampling whole Units, and the calibration at each horizon.

statsmodels explains (coefficients, standard errors, intervals) and scikit-learn predicts. OLS,
Logit and Poisson stream through every Training row (`streamed_fits`); the others are fitted
on a seeded sample of at most 200,000 Training rows (the Run file's `suite.settings.sample_rows`
changes it), stated with the fit. Quantile regression caps that sample at 50,000 Training
rows. Each fit reads its own vetted settings from the Run file's
`suite.settings` where it sets them, and its defaults otherwise (`model_rows_of`'s `settings`).

The work runs in this order, and only the last step opens the Confirmation part:

1. `model_rows_of` reads one Target and its lists of Predictors (the full list and the
   pruned one, both fitted, never one picked by p-value): complete rows only, counted in each
   part, with a category's rare levels pooled into "Other" for the models alone. A
   category's missing values are read as their own level, and each number Predictor the Run
   file's `columns.fills` names is filled, worked out on the Training part only, beside its
   missing indicator (`missing_data`); the Clean dataset keeps its missing values.
2. `fitted_models_of` fits every row the Target's type takes, on each list. A fit that fails
   or that the library warns about gives a warning with a proposed alternative, never a
   silent switch to another model.
3. `validation_scores_of` scores each model on the Validation part, each measure with an
   interval resampling whole Units, every measure of a model read from one set of resamples
   (`intervals.estimates_with_unit_intervals_of`): a Segment's error measures
   (`segments.error_statistics_of`, led by the median and 90th-percentile miss, or the AUC
   and calibration) and the skill against the baseline; for a number Target the mean
   absolute error, the root mean squared error and R² beside them, with each model's error
   distribution (`error_distribution_of`); for a Target of classes accuracy, balanced
   accuracy, each class's precision, recall and F1, and log loss, each row called its most
   likely class (`predicted_classes_of`), with each model's confusion matrix
   (`confusion_matrix_of`) and calibration curve. Where the rows carry the Split's stratum
   weights, every overall score is weighted by them, so it estimates the real mix even where
   the Split's floors over-drew a small stratum.
4. `confirmation_scores_of` scores the chosen models (best overall and best per Segment, from
   `segments.best_models_of`) once, together, on the Confirmation part, by the same
   measures.

The other three tiers, each a row of the same shape:

- **proposed**, each fitted only once a Decision accepts its Proposal, never switched in
  silently: a Gamma model and log-OLS (with smearing) for a positive number Target whose
  misses grow with its level, read from Box–Cox on OLS's residuals; the negative binomial
  model for counts spread wider than Poisson's, by the overdispersion check written here
  (statsmodels ships none); robust regression where rows with large misses pull OLS; elastic
  net for a long list of Predictors, its intervals only on the Validation part, which picked
  nothing; and a size-capped random forest where gradient boosting beats the straight-line
  model. `model_checks_of` makes the checks' table, the Artifact, after the Validation scores;
  `model_proposals_of` turns each check that fires into a Proposal citing it;
- **run when named** in the Run file's `suite`, which only adds: naive Bayes,
  LDA, QDA, kNN, the linear SVM, the linear SVR and the approximate kernel SVM, each on a
  stated sample but naive Bayes, which streams;
- **out**, never run, kept as rows so the Statistics guide says why: a kernel SVM, an
  uncapped random forest, hierarchical clustering on rows and deep learning.

`fitted_models_of(rows, added)` fits the always-run rows and each row `added` names: the
models `suite` names and those whose Proposals were accepted. Explore's Segments and
Confirmation steps, which only predict, call it again on the same rows, with a third
argument, `quantile_coefficients`: each quantile regression, the slowest fit, is then rebuilt
from the coefficients table explore's models step made, so it is fitted only once.

For each fitted model's Model card (`model_cards`), `tree_rules_of` writes the shallow tree's
rules. `understanding.permutation_importances_of` measures how much a model leans on each
Predictor on a stated Validation sample.
"""

from __future__ import annotations

import itertools
import math
import warnings
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from typing import NoReturn

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import linalg, special, stats
from sklearn import config_context
from sklearn.base import BaseEstimator
from sklearn.calibration import CalibratedClassifierCV
from sklearn.discriminant_analysis import (LinearDiscriminantAnalysis,
                                           QuadraticDiscriminantAnalysis)
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.exceptions import ConvergenceWarning as SklearnConvergenceWarning
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import ElasticNetCV
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC, LinearSVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from statsmodels.discrete.discrete_model import MultinomialResults
from statsmodels.duration.hazard_regression import PHReg
from statsmodels.miscmodels.ordinal_model import OrderedModel, OrderedResults
from statsmodels.regression.quantile_regression import (QuantReg, QuantRegResults,
                                                        hall_sheather, kernels)
from statsmodels.robust.norms import HuberT
from statsmodels.robust.scale import mad
from statsmodels.tools.sm_exceptions import ConvergenceWarning, IterationLimitWarning

from . import fit_numbers
from .cache import exact_quantiles, histogram_of, stated_sample
from .checkpoints import fingerprint_of, inner_part, rows_fingerprint
from .clean_dataset import PART_COLUMN, PARTS, unit_numbers_in_code_order_of
from .column_types import MANY_LEVELS
from .intervals import (estimates_with_unit_intervals_of, level_text, normal_reach_of,
                        percentile_interval_of, significance_level_of, unit_codes_of,
                        weighted_quantiles_of)
from .missing_data import (MISSING_LEVEL, MISSING_LEVEL_FILL, Fill, fill_lineage_sentence,
                           fitted_fill)
from .paths import toolbox_version
from .records import LineageEntry, Proposal, Sample
from .reduction import NeighbourSpace, fit_neighbour_space
from .refusals import Refused, refuse
from .run_file import (ALWAYS_RUN, LATER_KEYS, MODEL_DATA, OUT, SAMPLE_ROWS_SETTING, SETTINGS,
                       ModelSetting)
from .segments import (MISS_ROUNDING, error_statistics_of, ranking_measures_of,
                       ranking_values_of)
from .streamed_fits import (COLLINEAR_SHARE, StreamedFit, glm_fit,
                            independent_generated_terms, ols_fit)
from .survival import (COX_TIES, Durations, calibration_of, concordance_of, kaplan_meier_of,
                       reference_shares_of)
from .suite_transforms import (PowerLambda, is_yes_no_column, residual_box_cox_lambda,
                               smeared_means, straightened_values_of)
from .text import number_text, percent_text
from .wording import count_of, joined_as_list, noun_of_list

# The step a Lineage entry of pooled levels names.
STEP = "models"
MODEL_PROPOSAL_PREFIX = "model:"
BAYESIAN_NETWORK_ROW = "bayesian_network"
# The Target types the models read (`column_types`' type names): numbers, whole-number counts,
# yes/no, categories and ordered categories; and a Target of kind time to event, whose
# follow-up the baseline and cox read apart (`time_to_event_fits_of`).
TIME_TO_EVENT = "time_to_event"
TARGET_TYPES = ("numeric", "integer", "boolean", "categorical", "ordinal", TIME_TO_EVENT)
NUMBER_TYPES = ("numeric", "integer")
CLASS_TYPES = ("categorical", "ordinal")
# Each part's code in the Split's part column, in the order of PARTS.
TRAINING, VALIDATION, CONFIRMATION = 0, 1, 2
# A category's level with fewer complete Training rows than this is pooled into one level for
# the models: its coefficient would be too loose to read, and a Logit could split on it alone.
RARE_LEVEL_ROWS = 100
# A category keeps at most this many levels, its largest; the Run plan warns past the same.
MOST_LEVELS = MANY_LEVELS
POOLED_LEVEL = "Other"
# The most classes a multinomial Logit is fitted for: up to about six.
MOST_CLASSES = 6
# For boosting and naive Bayes, tests of one row alone and in batches matched through
# seven classes. At eight the library's class probabilities changed in their last bits.
_MAX_BATCH_INDEPENDENT_CLASSES = 7
# The shallow tree: how deep it grows, and the fewest rows a leaf holds, at least
# TREE_LEAF_ROWS and TREE_LEAF_SHARE of the rows it is fitted on.
TREE_DEPTH = SETTINGS["shallow_tree"]["depth"].default
TREE_LEAF_ROWS = 100
TREE_LEAF_SHARE = 0.01
# A fit stops when it converges. Each limit below is only for one that can't. The counts beside
# them are the most a converging fit took on the example Study or the tests' planted data.
# The multinomial Logit's Newton steps (6) and robust regression's weighted fits (23).
MOST_ITERATIONS = 500
# The ordered Logit's search (at most 154, and 325 on 80 terms of very different spreads).
ORDERED_LOGIT_ITERATIONS = 10_000
# liblinear's passes, for the linear SVM (7), the linear SVR (1,738) and the approximate kernel
# SVM (1,855 for classes, 49,219 for a number).
LIBLINEAR_ITERATIONS = 1_000_000
# The elastic net's passes at each penalty, on each tuning fold and in the final fit (18).
ELASTIC_NET_ITERATIONS = 100_000
# Quantile regression's steps (17 to 53 on 50,000 rows of 20 to 80 Predictors).
QUANTILE_ITERATIONS = 100_000
# What rounding can make of a 0 in the quantile solver: a miss, as a share of the numbers it
# is worked out from, and a slope, as a share of one row's weight.
_MISS_ROUNDING = 1e-13
_SLOPE_ROUNDING = 1e-10
# A direction of the design whose spread is under this share of the largest repeats the others.
_REPEATED_SHARE = 1e-8
# The quantile solver's first stage ends once its gap, the most its loss can still fall, is
# this share of the loss, and at most after this many steps.
_START_GAP = 1e-8
_START_STEPS = 60
# Of the way to where a row's weight would reach a bound, how much that stage goes in a step.
_SHORT_OF_BOUND = 0.9995
# Where many rows tie, that stage tells them apart by moving each Target value by up to this
# share of the largest distance from the median.
_TIE_BREAK_SHARE = 1e-6
# A matrix of rows nearer than this to having no inverse can't start the second stage.
_START_CONDITION = 1e8
# How many rows of a weighted copy of the design the solver holds at a time.
_GRAM_ROWS = 4_096
# How a solver's run ended (`SolverStop.stop`): it converged, it reached the iteration limit
# without converging, or its library ended it before either.
CONVERGED = "converged"
AT_LIMIT = "limit"
BY_SOLVER = "solver"
# The fits one model's record names (`SolverStop.fit`): the one its predictions read, those a
# penalty is chosen on, and each of the calibrated SVMs', by its fold's number from 1.
FINAL_FIT = "final"
TUNING_FOLDS = "tuning folds"
CALIBRATION_FOLD = "calibration fold"
# How many rows are predicted at once, so predicting any number of rows holds a few columns.
PREDICT_ROWS = 100_000
# The equal-count bins of a calibration curve.
CALIBRATION_BINS = 10
# A measure this near 0, as a share of its scale, is rounding (`zero_where_rounding`).
ROUNDING = 1e-12
# A yes/no Target's row is predicted yes where its chance of a yes is at least this: the most
# likely class. Setting it from what each kind of miss costs isn't done yet.
YES_AT = 0.5
# How far the log loss holds each chance from 0 and 1, as scikit-learn's log_loss does: a
# float's machine precision, so a chance of exactly 0 gives a large loss, not an endless one.
LOG_LOSS_EPSILON = float(np.finfo(np.float64).eps)
# The percentiles of a number Target's errors that its error distribution's table gives, and
# that table's and its histogram bins' columns.
ERROR_PERCENTILES = (0.05, 0.25, 0.5, 0.75, 0.95)
ERROR_PERCENTILE_COLUMNS = ("model", "rows", "p5", "p25", "p50", "p75", "p95")
ERROR_BIN_COLUMNS = ("model", "bin start", "bin end", "rows", "bins")
COEFFICIENT_COLUMNS = ("class", "term", "coefficient", "standard_error", "p_value",
                       "interval_low", "interval_high")
# The quantile regression rows: each fitted once by the explore Workflow's models step, and
# rebuilt from its coefficients table by the Segments and Confirmation steps, which only
# predict from it.
QUANTILE_ROWS = ("quantile_median", "quantile_p90")
QUANTILE_SAMPLE_ROWS = 50_000
# The library warnings a fit reports to the person; others (a library's notice that an
# argument will change) are passed on as warnings to the developer.
DEVELOPER_WARNINGS = (DeprecationWarning, FutureWarning)
# The Target types a model of chances reads: yes/no, categories and ordered categories.
CHANCE_TYPES = ("boolean", *CLASS_TYPES)
# The confidence level of scores made with no level named: the Objective's default.
DEFAULT_LEVEL = LATER_KEYS["section_keys"]["objective"]["confidence"]
# The always-run explanatory model of each Target type, which the bend check sets gradient
# boosting against.
EXPLANATORY_ROWS = {"numeric": "ols", "integer": "poisson", "boolean": "logit",
                    "categorical": "multinomial_logit", "ordinal": "ordered_logit"}
# The overdispersion check proposes the negative binomial model when α's interval lies above 0
# and the counts spread at least this many times as widely as Poisson's: a first guess with
# no source, so that a spread too slight to change a reading isn't proposed at a million rows,
# where α's interval leaves out 0 for almost any spread.
WIDER_SPREAD = 1.2
# The skew check proposes neither the Gamma model nor log-OLS when the residual Box–Cox λ's
# interval lies wholly within these bounds, even below 1: λ that near 1, which leaves the
# Target as it is, says the misses grow at most slightly with the Target's level. With many
# rows the interval is narrow enough to leave out 1 even for growth that slight. The bounds are
# the user's, with no published source.
NEAR_ONE = (0.9, 1.1)
# Elastic net is proposed for a list of Predictors of at least this many terms, a category
# counting one term for each level after the first: a first guess with no source.
MANY_TERMS = 20
# Elastic net: the share of its penalty that sets coefficients to 0 (the lasso's), the rest
# shrinking them (ridge's); the folds of its stated sample its penalty is chosen on, each
# Unit's rows kept in one fold; and the Training rows of that sample, since scoring a hundred
# penalties on each fold holds a hundred predictions of each row left out (112 MB at 200,000
# rows of four terms).
ELASTIC_NET_L1_SHARE = SETTINGS["elastic_net"]["l1_ratio"].default
ELASTIC_NET_FOLDS = 5
ELASTIC_NET_ROWS = SETTINGS["elastic_net"]["rows"].default
# The size-capped random forest (an uncapped one passes 2 GB at a million rows): its
# trees, the most leaves a tree grows, and the rows each tree is grown on, drawn with
# replacement from the stated sample, so its size is the same whatever the rows.
FOREST_TREES = SETTINGS["random_forest"]["trees"].default
FOREST_LEAVES = SETTINGS["random_forest"]["leaves"].default
FOREST_ROWS_PER_TREE = SETTINGS["random_forest"]["rows_per_tree"].default
# kNN: the neighbours it reads, and the stated sample of Training rows it keeps, which every
# prediction searches; and the megabytes scikit-learn may use at once for distances, where
# its own default is 1,024.
KNN_NEIGHBOURS = SETTINGS["knn"]["neighbours"].default
KNN_ROWS = SETTINGS["knn"]["rows"].default
KNN_WORKING_MEGABYTES = 64
# Robust regression stops when the sum of Huber's ρ changes by no more than this, as
# statsmodels' RLM does by default.
HUBER_TOLERANCE = 1e-8
# The linear SVM gives no chances itself: they are calibrated, by Platt's sigmoid, on this
# many folds of its stated sample. Its penalty on misses, by default.
SVM_FOLDS = 3
SVM_C = SETTINGS["linear_svm"]["C"].default
# The linear SVR's penalty on misses and the miss it ignores, by default.
SVR_C = SETTINGS["linear_svr"]["C"].default
SVR_EPSILON = SETTINGS["linear_svr"]["epsilon"].default
# The approximate kernel SVM's kernel columns and the most Training rows it reads; the rows
# its kernel columns are made for at once, and the least of its columns whose spread is
# measured at once (at least 2, so each column's sums run in the same order as over all of
# them, and the spread is the very one scikit-learn's scaler gives).
KERNEL_SVM = "approximate_kernel_svm"
KERNEL_COMPONENTS = SETTINGS[KERNEL_SVM]["components"].default
KERNEL_ROWS = SETTINGS[KERNEL_SVM]["rows"].default
KERNEL_COLUMN_FLOOR = SETTINGS[KERNEL_SVM]["components"].low
KERNEL_CHUNK_ROWS = 1000
KERNEL_SCALE_COLUMNS = 10
# The model checks' table, the Artifact the proposed models cite: one row per proposed model
# a Target's type can take, with the measure its check read and why it was or wasn't proposed.
CHECK_COLUMNS = ("target", "model", "check", "measure", "estimate", "interval_low",
                 "interval_high", "threshold", "rows", "proposed", "reason")


@dataclass(frozen=True, kw_only=True)
class ModelRows:
    """The rows every model of one Target reads, made once by `model_rows_of` so every model
    on every list of Predictors is fitted and scored on the same rows.

    `values` is each row's Target as a number: the measure itself, or its class's position
    in `classes` (for yes/no, "no" then "yes"), NaN where missing. `predictors` holds each
    Predictor of every list in `predictor_sets`, row for row: a measure as it is, a category
    as its codes into `levels`, after pooling. `part` is each row's part of the Split (0
    Training, 1 Validation, 2 Confirmation), or -1 for a row missing the Target, a Predictor
    or its Unit, or marked to be left out, which no model reads; `counts` says how many each
    part left out, and why, and `no_target` how many of its rows not marked miss the Target, by
    part. `units` is each row's Unit as a code, numbered as
    `intervals.unit_codes_of` numbers them, or None when there is no Unit key (each row is
    then its own Unit). `pooled` lists each level pooled, and `sample` is the stated sample of
    the complete Training rows the sampled fits read. `quantile_sample` is the sample
    the quantile fits share, capped at 50,000 Training rows.
    `level` is the run's confidence level,
    which every interval of every model, score and check on these rows is at. `filled` marks
    each row holding a value a fill gave, in any Predictor (a category's missing level
    counts), which no score counts as observed; `fills` is each fill applied, and
    `fill_rows` the rows the models read that hold each fill's value, by its column. A
    filled number Predictor's indicator, where it varies on the Training rows the models
    read, is a measure in `predictors`, listed right after its Predictor in each list holding
    it; `unvarying_indicators` names each left out since it doesn't. `left_out_column`
    is the column that marked rows to leave out, such as the Split's `split_left_out`, or
    None; `weights` is each row's weight, such as the Split's `split_stratum_weight`, or
    None. Every overall score on the Validation and Confirmation parts reads the weights
    (`validation_scores_of`, `confirmation_scores_of`), so it estimates the real mix; no fit
    reads them, and a Segment's own scores (`segments.segment_table_of`) don't. `settings`
    holds each model's vetted settings the Run file's `suite.settings` sets, by the model's
    name, then the setting's; each fit reads its own (`settings_of`), its default where it is
    left out. `reduce_neighbours` has a kNN fit read its design's principal components where
    the design is wide (`reduction.fit_neighbour_space`), in place of every column."""

    target: str
    target_type: str
    values: np.ndarray
    classes: list[str]
    predictor_sets: dict[str, list[str]]
    predictors: Mapping[str, np.ndarray]
    levels: dict[str, list[str]]
    part: np.ndarray
    units: np.ndarray | None
    counts: pd.DataFrame
    pooled: pd.DataFrame
    sample: Sample
    quantile_sample: Sample
    seed: int
    level: float
    filled: np.ndarray
    fills: list[Fill] = field(default_factory=list)
    fill_rows: dict[str, int] = field(default_factory=dict)
    unvarying_indicators: list[str] = field(default_factory=list)
    left_out_column: str | None = None
    weights: np.ndarray | None = None
    settings: dict[str, dict[str, int | float | str]] = field(default_factory=dict)
    generated: frozenset[str] = frozenset()
    graph_rows: ModelRows | None = None
    graph_regression: FittedModel | None = None
    graph_version: str | None = None
    reduce_neighbours: bool = False
    no_target: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class SolverStop:
    """How one fit's solver ended. `fit` is FINAL_FIT, TUNING_FOLDS (every fit a penalty was
    chosen on, together) or CALIBRATION_FOLD and its number. `stop` is CONVERGED, AT_LIMIT or
    BY_SOLVER; the tuning folds share one, AT_LIMIT if any of their fits reached its limit.
    `iterations` is how many it took, or None where its library doesn't say, and `limit` is the
    most it could take."""

    fit: str
    stop: str
    iterations: int | None
    limit: int


@dataclass(frozen=True, kw_only=True)
class FittedModel:
    """One model fitted on the Training part. `name` is its row's name and its list of
    Predictors, such as "ols (full)". `sample` is the stated sample it was fitted on, or None
    when it streamed through every complete Training row; `rows_used` counts the rows it read.
    `coefficients` is an explanatory model's table (one row per class and term, with its
    standard error, p-value and interval at the rows' confidence level); `tree` is the shallow
    tree's table of nodes, and `split_pairs` the pairs of columns it splits on one below the
    other. `estimator` is what its row's predict function reads: for a quantile regression,
    the array of its coefficients, the `coefficient` column of `coefficients`. `convergence`
    says how each of an iterating model's solver runs ended, in fitting order. It is empty for
    a model that doesn't iterate, a streamed GLM (refused unless it settles) and a quantile
    regression rebuilt from its coefficients. `neighbour_space` is what a kNN fit reads its rows
    through, fitted on its own sample; None for any other model. `straightened` is the power
    each number Predictor it names is read through before anything else
    (`suite_transforms.straightened_values_of`), learned on Training rows; None for a fit that
    reads every one as it is. `number` is the fit's in its run (`fit_numbers`); None where none
    was given, and for a fit saved before fits had one."""

    name: str
    row: str
    predictor_set: str
    predictors: list[str]
    sample: Sample | None
    rows_used: int
    estimator: (StreamedFit | np.ndarray | MultinomialResults | OrderedResults
                | BaseEstimator | _ShallowTree | _LogOls | _HuberFit | _KernelSvm | CoxModel
                | FittedModel)
    coefficients: pd.DataFrame | None = None
    tree: pd.DataFrame | None = None
    split_pairs: list[tuple[str, str]] = field(default_factory=list)
    selected_terms: tuple[int, ...] | None = None
    aliased_terms: tuple[str, ...] = ()
    convergence: tuple[SolverStop, ...] = ()
    neighbour_space: NeighbourSpace | None = None
    straightened: dict[str, dict[str, object]] | None = None
    number: int | None = None


@dataclass(frozen=True, kw_only=True)
class ModelFits:
    """What `fitted_models_of` gives: each model fitted, and a warning for each that failed or
    that its library warned about, each with a proposed alternative."""

    fits: list[FittedModel]
    warnings: list[str]


@dataclass(frozen=True, kw_only=True)
class KeptFits:
    """Where `fitted_models_of` keeps each fit it makes, so a later call on the same design
    reads it back rather than fitting it again (explore's models step, D13). `read` gives the
    fit of the model `row` on the list of Predictors `set_name` of `rows` as it was made, None
    where it failed, with the warnings it gave, or None where none is kept for that design;
    `write` keeps one just made, in the same form."""

    read: Callable[[ModelRow, ModelRows, str],
                   tuple[FittedModel | None, list[str]] | None]
    write: Callable[[ModelRow, ModelRows, str, tuple[FittedModel | None, list[str]]], None]


@dataclass(frozen=True, kw_only=True)
class ModelScores:
    """Models scored on one part of the Split (`part`, "validation" or "confirmation"):
    `table` has one row per model (per model and class, for a Target of several classes), each
    measure with its interval at the rows' confidence level as `<measure>`, `<measure>_low`
    and `<measure>_high`;
    `predictions` holds each model's predictions for the rows at `positions`, for the
    Segments' tables; `calibration` each chance model's calibration curve, and `confusion`
    each such model's confusion matrix (`confusion_matrix_of`), by model; for a number Target,
    `error_percentiles` and `error_bins` hold each model's error distribution
    (`error_distribution_of`), empty for a Target of classes. When requested,
    `ranking_draws` holds each model's two ranking keys per Unit resample. `level` is the
    confidence level every interval of the scores is at, the rows'. `refusals` gives the
    reason for each fit left out of Validation scoring, by name."""

    part: str
    table: pd.DataFrame
    positions: np.ndarray
    predictions: dict[str, np.ndarray]
    calibration: dict[str, pd.DataFrame]
    confusion: dict[str, pd.DataFrame]
    error_percentiles: pd.DataFrame
    error_bins: pd.DataFrame
    ranking_draws: dict[str, np.ndarray] = field(default_factory=dict)
    refusals: dict[str, str] = field(default_factory=dict)
    level: float = DEFAULT_LEVEL


@dataclass(frozen=True, kw_only=True)
class ModelRow:
    """One row of the models table: the model's `name`, as the Run file and a Report name it;
    `title`, the words a sentence uses; `purpose`, what it is for, in one line; its `fit`
    function, which takes the rows and the name of a list of Predictors and returns the
    fitted model; its `predict` function, which takes the fitted model, the rows and the row
    positions to predict, and returns a value or a chance of yes for each row, or each class's
    chance as a row of columns; the `target_types` it applies to; its `tier`, one of
    `run_file.TIERS`; its `family`, the kind of model it is, which several rows may share; its
    vetted `settings`; `out_reason`, why an out row is out (None for any other row), which its
    refusal says; its Statistics guide entry's file name in docs/guide/, without `.md`; and
    `alternative`, what its warning proposes instead when it fails or its library warns, or,
    for an out row, what to run instead. Its stated cost is its entry, under its name, in the
    rule data's costs section (`costs.big_o_of`). Its `batch_independent` rule is a fixed
    answer or a check on the fit and its rows. When true, predicting a row alone gives
    exactly the same bytes as predicting it alongside other rows."""

    name: str
    title: str
    purpose: str
    fit: Callable[[ModelRows, str], FittedModel]
    predict: Callable[[FittedModel, ModelRows, np.ndarray], np.ndarray]
    target_types: tuple[str, ...]
    tier: str
    family: str
    settings: tuple[ModelSetting, ...]
    out_reason: str | None
    guide_entry: str
    alternative: str
    batch_independent: bool | Callable[[FittedModel, ModelRows], bool]

    def predicts_independently(self, fit: FittedModel, rows: ModelRows) -> bool:
        """Can permutation importance reuse this fit's predictions across batches?"""
        if callable(self.batch_independent):
            return self.batch_independent(fit, rows)
        return self.batch_independent


@dataclass(frozen=True, kw_only=True)
class ModelCode:
    """The part of a ModelRow written in Python, including whether predictions are
    independent of the batch. The advice in each warning stays here because the
    multinomial Logit warning uses the class limit set by `MOST_CLASSES`."""

    fit: Callable[[ModelRows, str], FittedModel]
    predict: Callable[[FittedModel, ModelRows, np.ndarray], np.ndarray]
    alternative: str
    batch_independent: bool | Callable[[FittedModel, ModelRows], bool] = False


# --- The rows a model reads -------------------------------------------------------------------


def model_rows_of(columns: Mapping[str, pd.Series], target: str, target_type: str,
                  predictor_sets: dict[str, list[str]], *, unit_key: str | None = None,
                  seed: int, level: float, left_out: str | None = None,
                  weights: str | None = None, settings: dict[str, object] | None = None,
                  fills: dict[str, str] | None = None,
                  generated: frozenset[str] = frozenset(),
                  unpooled: frozenset[str] = frozenset()) -> ModelRows:
    """The rows the models of `target` read, from a Clean dataset's `columns` as
    `clean_dataset.open_clean_dataset` gives them, its part column among them.

    `target_type` is the Target's type ("numeric", "integer", "boolean", "categorical" or
    "ordinal"); `predictor_sets` names each list of Predictors, such as
    `{"full": [...], "pruned": [...]}`; `unit_key` is the Unit key's column, whose Units the
    scores' intervals resample; `level` is the run's confidence level, which every interval
    on the rows is at. A row missing the Target, its Unit, or a number Predictor of any list
    that `fills` doesn't name is left out of every model, and counted. `left_out`
    names a true-or-false column whose true rows are left out too, and counted apart, such
    as the Split's `split_left_out`; `weights` names a column of each row's weight, such as
    the Split's `split_stratum_weight`, carried on the rows as `ModelRows.weights`, which
    weigh every overall score (no fit reads them). A category's levels with fewer than
    `RARE_LEVEL_ROWS` complete Training rows, or beyond its `MOST_LEVELS` largest, are pooled
    into one level, "Other", for the models alone.

    `fills` is the Run file's `columns.fills` as written: how each column's missing values
    are filled, for the models alone. A category's missing values are read as their own
    level, `missing_data.MISSING_LEVEL`, by default, where the Training part misses it; a
    number Predictor is filled only where named, with its Training mean, median or mode,
    beside its indicator where that varies on the Training rows the models read. Each fill
    is worked out on the Training rows holding the Target, holding the Unit key where there is
    one and not marked in `left_out` (`fill_training_rows_of`), so no other part moves it;
    `columns` is left as measured. A fill of a column no list reads changes nothing.

    `settings` is the Run file's `suite.settings` as written (checked by `run_file`): each
    model's vetted settings by its name, and `sample_rows`, the shared upper limit on Training
    rows for sampled fits (`SAMPLE_ROWS` by default). Quantile fits also use their own limit.
    None fits every model at its defaults."""
    if settings is None:
        settings = {}
    _check_model_request(columns, target, target_type, predictor_sets,
                         [name for name in (unit_key, left_out, weights) if name is not None])
    names = _every_predictor_of(predictor_sets)
    values, classes = target_numbers_of(columns[target], target_type)
    complete = ~np.isnan(values)
    units = None
    if unit_key is not None:
        key = columns[unit_key]
        complete &= key.notna().to_numpy()
        units = unit_codes_of(unit_numbers_in_code_order_of(key))
    marked = np.zeros(len(values), dtype=bool)
    if left_out is not None:
        marked = columns[left_out].isin([True]).to_numpy()
    row_weights = None
    if weights is not None:
        row_weights = columns[weights].to_numpy(dtype=np.float64)
    part_codes = np.asarray(columns[PART_COLUMN].array.codes)
    after_fills = _after_fills_of(columns, names, fills or {},
                                  fill_training_rows_of(columns, target, unit_key=unit_key,
                                                        left_out=left_out))
    for name in names:
        complete &= ~_missing_rows_of(after_fills.columns[name])
    part = np.where(complete & ~marked, part_codes, -1).astype(np.int8)
    no_target = np.bincount(part_codes[np.isnan(values) & ~marked], minlength=len(PARTS))
    training = part == TRAINING
    _check_training_rows(int(training.sum()), target)
    after_fills, unvarying = _without_unvarying_indicators(after_fills, training)
    predictors, levels, pooled = _pooled_predictors_of(
        after_fills.columns, names, training, unpooled, keep_missing=bool(generated))
    sample_rows = settings.get(SAMPLE_ROWS_SETTING.name, SAMPLE_ROWS_SETTING.default)
    sample = stated_sample(int(training.sum()), sample_rows, seed)
    return ModelRows(target=target, target_type=target_type, values=values, classes=classes,
                     predictor_sets=_with_indicators(predictor_sets, after_fills.fills),
                     predictors=predictors | after_fills.indicators, levels=levels,
                     part=part, units=units,
                     counts=_part_counts_of(part_codes, complete, marked), pooled=pooled,
                     sample=sample,
                     quantile_sample=_quantile_sample_of(sample, target_type),
                     seed=seed, level=level,
                     filled=after_fills.filled, fills=after_fills.fills,
                     fill_rows=_fill_rows_of(columns, after_fills.fills, part),
                     unvarying_indicators=unvarying,
                     left_out_column=left_out, weights=row_weights, generated=generated,
                     no_target=dict(zip(PARTS, no_target.tolist(), strict=True)),
                     settings={model: dict(values) for model, values in settings.items()
                               if model != SAMPLE_ROWS_SETTING.name})


def with_numbers_beside(rows: ModelRows, columns: Mapping[str, pd.Series], names: list[str]
                        ) -> tuple[ModelRows, dict[str, list[str]]]:
    """`rows` holding the number columns `names` of `columns` too, which none of its lists
    names, and the Predictors each gives a list: itself and any indicator of its fill. No row is
    left out for one: a missing value is filled with the median of the Training rows the
    models read. They count as generated, so a fit leaves out a term that repeats others, as
    one fill's indicator repeats another's of the same rows."""
    training = rows.part == TRAINING
    after_fills = _after_fills_of(columns, names, dict.fromkeys(names, "median"), training)
    after_fills, _ = _without_unvarying_indicators(after_fills, training)
    fill_rows = _fill_rows_of(columns, after_fills.fills, rows.part)
    values = {name: after_fills.columns[name].to_numpy(dtype=np.float64) for name in names}
    beside = replace(
        rows, predictors=rows.predictors | values | after_fills.indicators,
        generated=rows.generated.union(values, after_fills.indicators),
        fills=[*rows.fills, *after_fills.fills], fill_rows=rows.fill_rows | fill_rows,
        filled=rows.filled | after_fills.filled)
    return beside, _with_indicators({name: [name] for name in names}, after_fills.fills)


def fitting_rows_of(rows: ModelRows, training: np.ndarray, *,
                    synthetic: Mapping[str, np.ndarray] | None = None,
                    target: np.ndarray | None = None) -> ModelRows:
    """`rows` as a fit reads them: its Training rows are only the complete ones at
    the positions `training`, plus any added rows. Every other row keeps its part, so the fit's
    predictions read `rows` as they are.

    The added rows are `synthetic`, each Predictor's values by name, with `target`, their
    Target's numbers in the same order (as `values` holds them). A Predictor `synthetic`
    doesn't give is missing in the added rows, so only a fit on the Predictors it gives
    reads them. The added rows are Training rows to the fit alone: every n, test and
    interval reads `rows`, which never holds them."""
    part = np.where(rows.part == TRAINING, -1, rows.part).astype(np.int8)
    part[training] = TRAINING
    fitted = replace(rows, part=part)
    if synthetic is not None and target is not None and len(target):
        added = len(target)
        units = None
        if rows.units is not None:
            units = np.concatenate([rows.units, rows.units.max() + 1 + np.arange(added)])
        predictors = {}
        for name, values in rows.predictors.items():
            extra = synthetic.get(name)
            if extra is None:
                extra = np.full(added, np.nan if values.dtype.kind == "f" else 0)
            predictors[name] = np.concatenate([values, extra.astype(values.dtype)])
        weights = None if rows.weights is None else np.concatenate([rows.weights,
                                                                    np.ones(added)])
        fitted = replace(fitted, values=np.concatenate([rows.values, target]),
                         predictors=predictors, units=units, weights=weights,
                         part=np.concatenate([part, np.full(added, TRAINING, dtype=np.int8)]),
                         filled=np.concatenate([rows.filled, np.zeros(added, dtype=bool)]))
    count = int((fitted.part == TRAINING).sum())
    # The stated sample's cap, where it held fewer than every complete Training row.
    cap = rows.sample.size if rows.sample.size < rows.sample.population else count
    sample = stated_sample(count, min(count, cap), rows.seed)
    return replace(fitted, sample=sample,
                   quantile_sample=_quantile_sample_of(sample, rows.target_type))


def settings_of(rows: ModelRows, model: str, *,
                requested: dict[str, int | float | str] | None = None
                ) -> dict[str, int | float | str]:
    """The Run file's settings or a candidate's own request, with omitted defaults filled in."""
    if requested is None:
        requested = rows.settings.get(model, {})
    return {name: held.default for name, held in SETTINGS.get(model, {}).items()} | requested


def _check_model_request(columns: Mapping[str, pd.Series], target: str, target_type: str,
                         predictor_sets: dict[str, list[str]], others: list[str]) -> None:
    """Refuse a Target type the models don't read, a column that isn't there (of the
    Predictors, the Target, and `others`, such as the Unit key), an empty list of Predictors,
    or the Target offered as its own Predictor."""
    _check_target_type(target_type)
    named = [target, PART_COLUMN, *_every_predictor_of(predictor_sets), *others]
    for name in named:
        if name not in columns:
            refuse(f"The models read the column {name!r}, which the Clean dataset doesn't "
                   "have. Check the Run file's Target, Predictors and Unit key.")
    for set_name, predictors in predictor_sets.items():
        if not predictors:
            refuse(f"The list of Predictors {set_name!r} is empty, and each list needs at "
                   "least one Predictor.")
        if target in predictors:
            refuse(f"The list of Predictors {set_name!r} holds the Target itself, "
                   f"{target!r}, which can't explain itself. Take it out of the list.")


def _check_target_type(target_type: str) -> None:
    """Refuse a Target type no model reads, such as a date."""
    if target_type not in TARGET_TYPES:
        refuse(f"The models read a Target typed as one of {', '.join(TARGET_TYPES)} (a "
               f"decimal or whole number, yes/no, a category, an ordered category or a time to "
               f"event), and "
               f"this Target's type is {target_type!r}. A date isn't modelled as a Target: use "
               "the columns prepare makes from it, such as its day of the week.")


def _check_training_rows(training_rows: int, target: str) -> None:
    """Refuse when no complete row is left in the Training part."""
    if training_rows == 0:
        refuse(f"No row of the Training part has {target!r} and every Predictor present, so "
               "no model can be fitted. Offer Predictors with fewer missing values.")


def _every_predictor_of(predictor_sets: dict[str, list[str]]) -> list[str]:
    """Every Predictor named in any list, once each, in the order first named."""
    names = []
    for predictors in predictor_sets.values():
        for name in predictors:
            if name not in names:
                names.append(name)
    return names


def target_numbers_of(series: pd.Series, target_type: str) -> tuple[np.ndarray, list[str]]:
    """Each row's Target as a number, NaN where missing, and its classes: a measure as it is,
    with no classes; a coded Target as each row's class position, refused when its column
    isn't coded as its type says."""
    is_coded = isinstance(series.dtype, pd.CategoricalDtype)
    if target_type in NUMBER_TYPES and not is_coded:
        return np.asarray(series.to_numpy(), dtype=np.float64), []
    categories = []
    if is_coded:
        categories = list(series.dtype.categories)
    if target_type == "boolean" and categories == [False, True]:
        return _class_numbers_of(series), ["no", "yes"]
    if target_type in CLASS_TYPES and is_coded and categories != [False, True]:
        return _class_numbers_of(series), [str(level) for level in categories]
    kinds = {"numeric": "a number", "integer": "a whole number", "boolean": "a yes/no column",
             "categorical": "a category", "ordinal": "an ordered category"}
    refuse(f"The Target {series.name!r} was named as {kinds[target_type]}, but its column "
           f"isn't {kinds[target_type]} (it is stored as {series.dtype}). Check the Target's "
           "type in the Clean dataset.")


def _class_numbers_of(series: pd.Series) -> np.ndarray:
    """A coded column's codes as numbers, NaN where missing."""
    codes = np.asarray(series.array.codes)
    return np.where(codes >= 0, codes, np.nan)


def _fill_rows_of(columns: Mapping[str, pd.Series], fills: list[Fill],
                  part: np.ndarray) -> dict[str, int]:
    """How many of the rows the models read, by their `part`, each of `fills` fills."""
    read = part >= 0
    return {fill.column: int((_missing_rows_of(columns[fill.column]) & read).sum())
            for fill in fills}


def _missing_rows_of(series: pd.Series) -> np.ndarray:
    """Which rows of a Predictor are missing: NaN in a measure, -1 in a category's codes.
    Refused for a date or text, which no model reads as it is."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return np.asarray(series.array.codes) < 0
    if pd.api.types.is_float_dtype(series.dtype):
        return np.isnan(series.to_numpy())
    refuse(f"The Predictor {series.name!r} is stored as {series.dtype}, which no model reads. "
           "A date is read through the columns prepare makes from it, such as its day of the "
           "week or its days since the first date.")


def fill_training_rows_of(columns: Mapping[str, pd.Series], target: str, *,
                          unit_key: str | None = None,
                          left_out: str | None = None) -> np.ndarray:
    """The Training rows the models of `target` would read if no Predictor were missing:
    those holding the Target and the Unit key `unit_key`, where there is one, and unmarked in
    the column `left_out`, where there is one. Each fill is worked out on these rows, and a
    fill Proposal counts the rows each Predictor costs on them."""
    rows = np.asarray(columns[PART_COLUMN].array.codes) == TRAINING
    rows &= columns[target].notna().to_numpy()
    if unit_key is not None:
        rows &= columns[unit_key].notna().to_numpy()
    if left_out is not None:
        rows &= ~columns[left_out].isin([True]).to_numpy()
    return rows


@dataclass(frozen=True, kw_only=True)
class _AfterFills:
    """The Predictors as the models read them after their fills: `columns`, each Predictor
    by name, filled where a fill applies and as measured otherwise; `indicators`, each
    indicator by its name, 1.0 where its Predictor was missing; `fills`, each fill applied;
    and `filled`, each row holding a filled value in any Predictor."""

    columns: dict[str, pd.Series]
    indicators: dict[str, np.ndarray]
    fills: list[Fill]
    filled: np.ndarray


def _after_fills_of(columns: Mapping[str, pd.Series], names: list[str],
                    fills: dict[str, str], training: np.ndarray) -> _AfterFills:
    """The Predictors `names` after their fills (`model_rows_of`), each worked out on the
    rows `training` marks and read one at a time, so beside the filled columns and their
    indicators, memory holds one Predictor's missing rows whatever their number. A Predictor
    missing nowhere is left as it is; a category the Training rows never miss keeps its
    missing rows, which no level could stand for. Each filled number gets its indicator here;
    `_without_unvarying_indicators` leaves out those the models' Training rows don't vary."""
    after_fills = _AfterFills(columns={}, indicators={}, fills=[],
                              filled=np.zeros(len(training), dtype=bool))
    for name in names:
        series = columns[name]
        after_fills.columns[name] = series
        is_category = isinstance(series.dtype, pd.CategoricalDtype)
        if name not in fills and not is_category:
            continue
        missing = _missing_rows_of(series)
        fill = fitted_fill(series, fills.get(name, MISSING_LEVEL_FILL), training)
        missed_in_training = bool((missing & training).any())
        if not missing.any() or (is_category and not missed_in_training):
            continue
        if is_category:
            codes = np.where(missing, len(series.dtype.categories), series.array.codes)
            after_fills.columns[name] = pd.Series(pd.Categorical.from_codes(
                codes, [*series.dtype.categories, MISSING_LEVEL]), name=name)
        else:
            values = series.to_numpy(dtype=np.float64, copy=True)
            values[missing] = fill.value
            after_fills.columns[name] = pd.Series(values, name=name)
            after_fills.indicators[fill.indicator] = missing.astype(np.float64)
        after_fills.filled[missing] = True
        after_fills.fills.append(fill)
    return after_fills


def _without_unvarying_indicators(after_fills: _AfterFills, training: np.ndarray
                                  ) -> tuple[_AfterFills, list[str]]:
    """`after_fills` less each indicator that never varies on `training`, the Training rows
    the models read, and the names left out. Such an indicator, as where those rows never
    miss its Predictor or each misses it, is a constant beside the model's own, which no fit
    can tell apart from it; its fill stays, read with no indicator, so a replay reads none."""
    unvarying = [name for name, values in after_fills.indicators.items()
                 if values[training].min() == values[training].max()]
    if not unvarying:
        return after_fills, []
    return replace(after_fills,
                   indicators={name: values for name, values in after_fills.indicators.items()
                               if name not in unvarying},
                   fills=[replace(fill, indicator=None) if fill.indicator in unvarying
                          else fill for fill in after_fills.fills]), unvarying


def _with_indicators(predictor_sets: dict[str, list[str]],
                     fills: list[Fill]) -> dict[str, list[str]]:
    """Each list of Predictors with each fill's indicator right after its Predictor, in
    every list holding it."""
    indicators = {fill.column: fill.indicator for fill in fills if fill.indicator is not None}
    with_indicators = {}
    for set_name, predictors in predictor_sets.items():
        listed = []
        for name in predictors:
            listed.append(name)
            if name in indicators and indicators[name] not in predictors:
                listed.append(indicators[name])
        with_indicators[set_name] = listed
    return with_indicators


def _part_counts_of(part_codes: np.ndarray, complete: np.ndarray,
                    marked: np.ndarray) -> pd.DataFrame:
    """Each part's rows, the complete rows the models read, and the rows left out: in all
    (`left_out`), for a missing value (`incomplete`), and because a column marked them
    (`marked_left_out`), a marked row counted as marked even where it misses a value too."""
    rows = np.bincount(part_codes, minlength=len(PARTS))
    kept = np.bincount(part_codes[complete & ~marked], minlength=len(PARTS))
    marked_rows = np.bincount(part_codes[marked], minlength=len(PARTS))
    return pd.DataFrame({"part": PARTS, "rows": rows, "complete": kept,
                         "left_out": rows - kept, "incomplete": rows - kept - marked_rows,
                         "marked_left_out": marked_rows})


def _pooled_predictors_of(columns: Mapping[str, pd.Series], names: list[str],
                          training: np.ndarray, unpooled: frozenset[str], *, keep_missing: bool
                          ) -> tuple[dict[str, np.ndarray],
                                                         dict[str, list[str]], pd.DataFrame]:
    """Each Predictor's values as the models read them, each category's levels after
    pooling, and a table of each level pooled with its complete Training rows."""
    predictors = {}
    levels = {}
    pooled = []
    for name in names:
        series = columns[name]
        if not isinstance(series.dtype, pd.CategoricalDtype):
            predictors[name] = series.to_numpy()
            continue
        codes = np.asarray(series.array.codes)
        level_names = [str(level) for level in series.dtype.categories]
        observed = codes[training & (codes >= 0)]
        counts = np.bincount(observed, minlength=len(level_names))
        order = np.arange(len(level_names))
        if keep_missing and not (series.cat.ordered or is_yes_no_column(series)):
            order = pd.unique(observed)
        kept = _kept_codes_of(counts, level_names, name in unpooled, order,
                              keep_missing=keep_missing)
        levels[name] = [level_names[code] for code in kept]
        if kept == list(range(len(level_names))):
            predictors[name] = codes
            continue
        kept_codes = set(kept)
        left = [code for code in range(len(level_names)) if code not in kept_codes]
        # A Validation-only level must not add an unsupported term to the Training design.
        fallback = 0
        if not keep_missing or not kept or counts[left].any():
            fallback = len(kept)
            levels[name].append(_pooled_level_name(levels[name]))
        predictors[name] = _codes_after_pooling(codes, kept, len(level_names), fallback)
        pooled += [{"predictor": name, "level": level_names[code],
                    "training_rows": int(counts[code])} for code in left]
    return predictors, levels, pd.DataFrame(pooled,
                                            columns=["predictor", "level", "training_rows"])


def _kept_codes_of(counts: np.ndarray, levels: list[str], unpooled: bool, order: np.ndarray, *,
                   keep_missing: bool) -> list[int]:
    """The codes of the levels a category keeps, in code order: those with at least
    RARE_LEVEL_ROWS complete Training rows, and among them its MOST_LEVELS largest."""
    if unpooled:
        return order[counts[order] > 0].tolist()
    largest_first = order[np.argsort(-counts[order], kind="stable")[:MOST_LEVELS]]
    kept = {int(code) for code in largest_first if counts[code] >= RARE_LEVEL_ROWS}
    if keep_missing and MISSING_LEVEL in levels:
        missing = levels.index(MISSING_LEVEL)
        if counts[missing]:
            kept.add(missing)
            order = np.append(order[order != missing], missing)
    return [int(code) for code in order if code in kept]


def _pooled_level_name(kept_levels: list[str]) -> str:
    """The name of the pooled level: "Other", or "Other (pooled)" beside a kept "Other"."""
    if POOLED_LEVEL in kept_levels:
        return f"{POOLED_LEVEL} (pooled)"
    return POOLED_LEVEL


def _codes_after_pooling(codes: np.ndarray, kept: list[int], level_count: int,
                         fallback: int) -> np.ndarray:
    """Each row's code among kept levels, the fitted fallback, or -1 for missing."""
    mapping = np.full(level_count, fallback, dtype=np.int16)
    mapping[kept] = np.arange(len(kept), dtype=np.int16)
    return np.where(codes >= 0, mapping[np.maximum(codes, 0)], -1).astype(np.int16)


def pooling_lineage_of(rows: ModelRows, artifact_id: str, *,
                       model_scope: str = "the models") -> list[LineageEntry]:
    """A Lineage entry for each Predictor whose rare levels were pooled for `model_scope`,
    citing `artifact_id`, the Artifact of `rows.pooled` (`pooled_levels_lineage_of`)."""
    others = {name: levels[-1] for name, levels in rows.levels.items()}
    return pooled_levels_lineage_of(rows.pooled, others, artifact_id, model_scope=model_scope)


def pooled_levels_lineage_of(pooled: pd.DataFrame, others: Mapping[str, str],
                             artifact_id: str, *, model_scope: str,
                             counted: str = "rows") -> list[LineageEntry]:
    """A Lineage entry for each Predictor of `pooled` (its `predictor` and `level` columns)
    whose rare levels were pooled for `model_scope` into the level `others` names, citing
    `artifact_id`, the Artifact of `pooled`; a level is rare by its complete Training
    `counted` ("rows", or "Units" for cox, which counts Units). Pooling is applied by the
    model's design, and the Clean dataset keeps every level."""
    entries = []
    for name, group in pooled.groupby("predictor", sort=False):
        listed = _first_five_listed([str(level) for level in group["level"]])
        reason = (f"For {model_scope} only, {number_text(len(group))} of {name}'s levels "
                  f"({listed}) were pooled into one level, {others[name]!r}: each had "
                  f"fewer than {number_text(RARE_LEVEL_ROWS)} complete Training {counted}, "
                  f"or was not among {name}'s {number_text(MOST_LEVELS)} largest levels. "
                  "The Clean dataset keeps every level.")
        entries.append(LineageEntry(column=str(name), step=STEP, reason=reason,
                                    raw_columns=[str(name)], artifact_id=artifact_id))
    return entries


def fill_lineage_of(rows: ModelRows, artifact_id: str) -> list[LineageEntry]:
    """A Lineage entry for each Predictor a fill gave a value on a row the models read,
    citing `artifact_id`, the Artifact of the fills (`fills_table_of`): what it was filled
    with, on how many rows, and the indicator marking them. A fill is for the models alone;
    the Clean dataset keeps its missing values."""
    return [LineageEntry(column=fill.column, step=STEP,
                         reason=(f"For the models only, "
                                 f"{fill_lineage_sentence(fill, rows.fill_rows[fill.column])}. "
                                 "The Clean dataset keeps its missing values."),
                         raw_columns=[fill.column], artifact_id=artifact_id)
            for fill in rows.fills if rows.fill_rows[fill.column] > 0]


def fills_table_of(rows: ModelRows) -> pd.DataFrame:
    """Each fill the models read: its Predictor, its fill, the value it gives (as text, every
    digit kept), its indicator ("" where none is read) and the rows the models read that hold
    its value."""
    table = []
    for fill in rows.fills:
        indicator = ""
        if fill.indicator is not None:
            indicator = fill.indicator
        table.append({"predictor": fill.column, "fill": fill.how, "value": str(fill.value),
                      "indicator": indicator, "rows": rows.fill_rows[fill.column]})
    return pd.DataFrame(table, columns=["predictor", "fill", "value", "indicator", "rows"])


def complete_rows_sentence(rows: ModelRows) -> str:
    """What the models read, in a sentence a Report shows beside them: the rows of the
    Training and Validation parts holding every value, out of each part's rows, what was
    filled to keep rows, and what was left out. A Predictor with a fill but no value missing on
    those rows isn't named."""
    counts = rows.counts.set_index("part")
    part_counts = [f"{number_text(counts.at[part, 'complete'])} of "
                   f"{number_text(counts.at[part, 'rows'])} {part} rows"
                   for part in ("training", "validation")]
    filled_columns = [fill.column for fill in rows.fills if rows.fill_rows[fill.column] > 0]
    present_words = "present"
    if filled_columns:
        present_words = "present or filled"
    read = (f"The models read only rows with {rows.target} and the Unit key present and "
            f"every Predictor of every list {present_words}, so each list's models read the "
            f"same rows: {part_counts[0]} and {part_counts[1]}.")
    if filled_columns:
        verb = "was"
        if len(filled_columns) > 1:
            verb = "were"
        read += (f" Where {_first_five_listed(filled_columns)} {verb} missing, a fill worked "
                 "out on the Training part gave a value, for the models alone.")
    both_parts = counts.loc["training"] + counts.loc["validation"]
    marked = int(both_parts["marked_left_out"])
    if marked == 0:
        return f"{read} The rest were left out."
    return (f"{read} The rest were left out: {count_of(marked, 'row')} marked in "
            f"{rows.left_out_column}, and {count_of(int(both_parts['incomplete']), 'row')} "
            f"missing a value.")


def _first_five_listed(names: list[str], joining: str = "and") -> str:
    """Up to five names as a sentence lists them (`wording.joined_as_list`), then how many
    more; `joining` ("and" or "or") joins the last two."""
    if len(names) > 5:
        return joined_as_list([*names[:5], f"{number_text(len(names) - 5)} more"])
    return joined_as_list(names, joining)


# --- Fitting ----------------------------------------------------------------------------------


def fitted_models_of(rows: ModelRows, added: list[str] | None = None,
                     quantile_coefficients: dict[str, pd.DataFrame] | None = None, *,
                     kept: set[str] | None = None,
                     refused: frozenset[str] = frozenset(),
                     kept_fits: KeptFits | None = None) -> ModelFits:
    """Every always-run model the Target's type takes, and each model `added` names (those the
    Run file's `suite` names and those whose Proposals a Decision accepted), fitted on each
    list of Predictors in turn. A fit that is refused gives no model and a warning; a fit its
    library warns about is kept with a warning. Each warning proposes what to do instead. A
    model added that doesn't read this Target's type is left out with a warning; an out model,
    or a name the table lacks, is refused.

    `quantile_coefficients`, where given, holds each quantile regression's coefficients table
    from an earlier call on the same rows, by model name, such as "quantile_median (full)":
    each quantile model is then rebuilt from its table rather than fitted again, which gives
    exactly the same predictions, since a prediction reads only the coefficients; one with no
    table (its earlier fit failed, and that call gave
    its warning) is left out with no warning.

    `kept`, where given (the Run file's `suite.only` and the baseline), names the only rows
    fitted: an always-run row outside it is neither fitted nor warned about.
    `refused` names the individual fits to skip on replay, including their Predictor lists.

    `kept_fits`, where given, keeps each fit under its design (`KeptFits`): a fit it holds
    is read back, as it was made, with the warnings it gave, and each fit made is kept.

    Each model's fit is one part of the running piece's work, "<model> fit <k>/<n>", or
    "<model> read back <k>/<n>" for one `kept_fits` gave, its line written as it ends
    (`checkpoints.inner_part`)."""
    if added is None:
        added = []
    fits = []
    fit_warnings = []

    def fit_line() -> str:
        action = "fit" if read_back is None else "read back"
        return f"{model_name_of(row.name, set_name)} {action}"

    fitted_rows = [row for row in rows_for(rows.target_type, added)
                   if kept is None or row.name in kept]
    planned = [(name, row) for name, row in itertools.product(rows.predictor_sets, fitted_rows)
               if not refused or model_name_of(row.name, name) not in refused]
    for k, (set_name, row) in enumerate(planned, start=1):
        with inner_part(rows.target, fit_line, k, len(planned)):
            read_back = None if kept_fits is None else kept_fits.read(row, rows, set_name)
            if read_back is None:
                fit, warnings_of_fit = fit_or_rebuild(row, rows, set_name,
                                                      quantile_coefficients)
                if kept_fits is not None:
                    kept_fits.write(row, rows, set_name, (fit, warnings_of_fit))
            else:
                fit, warnings_of_fit = read_back
        if fit is not None:
            fits.append(fit)
        fit_warnings += warnings_of_fit
    for name in added:
        row = model_row(name)
        if rows.target_type not in row.target_types:
            fit_warnings.append(_not_for_this_target_sentence(row, rows))
    return ModelFits(fits=fits, warnings=fit_warnings)


def fit_or_rebuild(row: ModelRow, rows: ModelRows, set_name: str,
                   quantile_coefficients: dict[str, pd.DataFrame] | None
                   ) -> tuple[FittedModel | None, list[str]]:
    """The model `row` on the list of Predictors `set_name` of `rows`, with its warnings
    (`fit_with_warnings`); a quantile one is rebuilt from its table in
    `quantile_coefficients` where that is given, and is None with no warning where it holds
    no table (its earlier fit failed, and that call gave the warning)."""
    if quantile_coefficients is not None and row.name in QUANTILE_ROWS:
        table = quantile_coefficients.get(model_name_of(row.name, set_name))
        return (None if table is None
                else quantile_model_of(row.name, rows, set_name, table)), []
    return fit_with_warnings(row, rows, set_name)


def merged_fits(first: ModelFits, second: ModelFits) -> ModelFits:
    """The fits and warnings of `first`, then those of `second`."""
    return ModelFits(fits=[*first.fits, *second.fits],
                     warnings=[*first.warnings, *second.warnings])


def _not_for_this_target_sentence(row: ModelRow, rows: ModelRows) -> str:
    """The warning for a model named to run on a Target whose type it doesn't read."""
    target_types = _first_five_listed(list(row.target_types), "or")
    return (f"{row.title} was named to run, but it reads only Targets typed as "
            f"{target_types}, and {rows.target} is typed as {rows.target_type}, so it wasn't "
            f"fitted for {rows.target}.")


def fit_with_warnings(row: ModelRow, rows: ModelRows, set_name: str, *,
                      purpose: str | None = None) -> tuple[FittedModel | None, list[str]]:
    """One row's fit, or None, with the warnings for the person it gave. The fit takes its
    number here as it begins, where the fits are numbered (`fit_numbers`): `purpose` says what
    it is for, where that isn't to be the Target's model on the list `set_name`."""
    # The baseline reads none, whichever list it stands beside.
    predictors = [] if row.name == "baseline" else rows.predictor_sets[set_name]
    number = fit_numbers.begin_on_rows(
        row.name, rows, predictors,
        effective_settings_of(rows, row.name, rows.sample.population), purpose or set_name)
    fit, messages = _fit_or_failure(row, rows, set_name)
    if fit is None:
        fit_numbers.record_failure(number, " ".join(messages))
        return None, messages
    fit = replace(fit, number=number)
    fit_numbers.record_rows(number, fit.rows_used, fit.sample)
    return fit, messages


def _fit_or_failure(row: ModelRow, rows: ModelRows, set_name: str
                    ) -> tuple[FittedModel | None, list[str]]:
    """`fit_with_warnings`, once the fit has its number."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            fit = row.fit(rows, set_name)
        except (Refused, np.linalg.LinAlgError) as failure:
            return None, [_failed_fit_sentence(row, set_name, str(failure))]
        except ValueError as failure:
            # A setting the Run file gives, outside its range, that the library can't fit
            # with: the check warned of it, and the run goes on without this model.
            if row.name not in rows.settings:
                raise
            return None, [_failed_fit_sentence(
                row, set_name, f"its library can't fit it with the settings the Run file's "
                               f"suite.settings gives it ({failure}).")]
    library_warnings = _library_warnings_of(caught, row.name, set_name)
    library_warnings += _unestimated_sentences(row, rows, set_name, fit.aliased_terms)
    if (isinstance(fit.estimator, StreamedFit) and fit.estimator.standard_error_kind == "HC3"
            and np.isnan(fit.estimator.standard_errors).all()):
        library_warnings.append(f"{row.title} on the {noun_of_list('Predictors', set_name)}"
                                " made predictions. One Training row fixes a coefficient, so "
                                "HC3 standard errors and coefficient intervals are "
                                "unavailable.")
    return fit, library_warnings


def _library_warnings_of(caught: list[warnings.WarningMessage], row_name: str,
                         set_name: str) -> list[str]:
    """The warnings for the person from those `caught` while fitting `row_name` on the list
    `set_name`, each said once; a warning meant for the developer is raised again as it is."""
    library_warnings = []
    for caught_warning in caught:
        if issubclass(caught_warning.category, DEVELOPER_WARNINGS):
            warnings.warn(caught_warning.message, caught_warning.category, stacklevel=3)
            continue
        sentence = library_warning_sentence(row_name, set_name,
                                            caught_warning.category.__name__)
        if sentence not in library_warnings:
            library_warnings.append(sentence)
    return library_warnings


@contextmanager
def _warnings_noted() -> Iterator[list[warnings.WarningMessage]]:
    """The warnings given inside the block, for a fit whose library says how it ended only by
    a warning. Each is given again at the block's end, so whoever called the fit sees it."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        yield caught
    for each in caught:
        warnings.warn_explicit(each.message, each.category, each.filename, each.lineno)


def _count_of_warnings(caught: list[warnings.WarningMessage], category: type[Warning]) -> int:
    """How many of the warnings `caught` are of `category`."""
    return sum(issubclass(each.category, category) for each in caught)


def _stop_of(reached_limit: bool) -> str:
    """How a fit ended (`SolverStop.stop`) whose solver ends only by converging or at its
    limit, from whether it reached the limit without converging."""
    return AT_LIMIT if reached_limit else CONVERGED


def _liblinear_stop(fit: str, model: LinearSVC | LinearSVR) -> SolverStop:
    """How liblinear's fit of `model` ended. Like scikit-learn's own warning, it counts a fit
    that took as many passes as it could as stopped at its limit."""
    iterations = int(model.n_iter_)
    return SolverStop(fit=fit, stop=_stop_of(iterations >= model.max_iter),
                      iterations=iterations, limit=model.max_iter)


def _calibration_stops(model: CalibratedClassifierCV) -> tuple[SolverStop, ...]:
    """How the fit on each of a calibrated linear SVM's folds ended, in fitting order."""
    return tuple(_liblinear_stop(f"{CALIBRATION_FOLD} {number}", fold.estimator)
                 for number, fold in enumerate(model.calibrated_classifiers_, start=1))


def _unestimated_sentences(row: ModelRow, rows: ModelRows, set_name: str,
                           aliased: tuple[str, ...]) -> list[str]:
    """The warnings for the terms `aliased` a fit of `row` on `rows` could not estimate,
    whose coefficients have blank errors: one for any fill's indicator, which never varies on
    the rows the fit read (a quantile fit's sample, where it reads one) or repeats other terms
    there, and one for any other generated term, which repeats what the fit holds or never
    varies."""
    indicators = {fill.indicator for fill in rows.fills}
    filled = [term for term in aliased if term in indicators]
    generated = [term for term in aliased if term not in indicators]
    opening = (f"{row.title} on the {noun_of_list('Predictors', set_name)} could not estimate "
               "separate coefficients")
    sentences = []
    if filled:
        read = "the Training rows it read"
        sample = rows.quantile_sample
        if row.name in QUANTILE_ROWS and sample.size < sample.population:
            read = (f"the sample of {count_of(sample.size, 'Training row')} it read, of "
                    f"{number_text(sample.population)}")
        sentences.append(f"{opening} for {_first_five_listed(filled)}, each marking the rows "
                         f"a fill gave a value. Each never varies on {read}, or repeats "
                         "other terms there, so its coefficient and standard error are "
                         "blank in the table of coefficients.")
    if generated:
        sentences.append(f"{opening} for {_first_five_listed(generated)}. On the Training rows "
                         "these generated terms repeat information already in the fit or "
                         "never vary.")
    return sentences


def placeholder_zeros_of(coefficients: pd.DataFrame, unestimated: Sequence[str]
                         ) -> pd.Series:
    """Which rows of the table `coefficients` hold the 0 that stands for a term the fit
    couldn't estimate, one of `unestimated`. Any other 0 is an estimate."""
    return coefficients["term"].isin(unestimated) & (coefficients["coefficient"] == 0)


def _failed_fit_sentence(row: ModelRow, set_name: str, reason: str) -> str:
    """The warning for a model that wasn't fitted, with its proposed alternative."""
    return (f"{row.title} on the {noun_of_list('Predictors', set_name)} wasn't fitted: "
            f"{reason} Proposed instead: {row.alternative}")


def library_warning_sentence(row_name: str, set_name: str, warning_name: str) -> str:
    """The warning for a model its library warned about while fitting, such as a fit that
    stopped before it converged, with its proposed alternative."""
    row = model_row(row_name)
    return (f"{row.title} on the {noun_of_list('Predictors', set_name)} was fitted, but its "
            f"library warned ({warning_name}) while fitting it, often that the fit stopped "
            "before it converged, so read its coefficients and scores with care. Proposed "
            f"instead: {row.alternative}")


def model_name_of(row: str, set_name: str) -> str:
    """A fitted model's name: its row's and its list of Predictors', such as "ols (full)"."""
    return f"{row} ({set_name})"


def _training_target_of(rows: ModelRows) -> np.ndarray:
    """The Target with every row outside the complete Training rows missing, so a streamed
    fit reads the Training part alone, every column left where it is."""
    return np.where(rows.part == TRAINING, rows.values, np.nan)


def _sample_positions_of(rows: ModelRows, sample: Sample | None = None) -> np.ndarray:
    """The row positions of the stated sample of complete Training rows."""
    sample = rows.sample if sample is None else sample
    return np.flatnonzero(rows.part == TRAINING)[sample.rows]


def _levels_in(rows: ModelRows, predictors: list[str]) -> dict[str, list[str]]:
    """The levels of each category among `predictors`."""
    return {name: rows.levels[name] for name in predictors if name in rows.levels}


def _streamed_model(row: str, rows: ModelRows, set_name: str, fit: StreamedFit) -> FittedModel:
    """A streamed fit as a fitted model, its coefficients table from the fit."""
    return FittedModel(name=model_name_of(row, set_name), row=row, predictor_set=set_name,
                       predictors=rows.predictor_sets[set_name], sample=None,
                       rows_used=fit.rows_used, estimator=fit,
                       aliased_terms=fit.aliased_terms,
                       coefficients=_coefficients_table_of(fit))


def _coefficients_table_of(fit: StreamedFit) -> pd.DataFrame:
    """A streamed fit's coefficients table: one row per term, with its standard error, p-value
    and interval."""
    return pd.DataFrame({"class": "", "term": fit.terms, "coefficient": fit.coefficients,
                         "standard_error": fit.standard_errors, "p_value": fit.p_values,
                         "interval_low": fit.interval_low, "interval_high": fit.interval_high})


def _sampled_model(row: str, rows: ModelRows, set_name: str,
                   estimator: (MultinomialResults | OrderedResults | np.ndarray
                               | BaseEstimator | _HuberFit | _KernelSvm),
                   coefficients: pd.DataFrame | None = None,
                   sample: Sample | None = None) -> FittedModel:
    """A model fitted on a stated sample of Training rows: the stated sample, or a smaller
    `sample` of its own."""
    sample = rows.sample if sample is None else sample
    return FittedModel(name=model_name_of(row, set_name), row=row, predictor_set=set_name,
                       predictors=rows.predictor_sets[set_name], sample=sample,
                       rows_used=sample.size, estimator=estimator, coefficients=coefficients)


def fit_baseline(rows: ModelRows, set_name: str) -> FittedModel:
    """The baseline every model is measured against: the Training part's median for a number
    Target, which the misses' measures favour, else each class's share of the Training rows,
    a chance that ranks no row above another. It reads no Predictor."""
    training = rows.values[rows.part == TRAINING]
    if rows.target_type in NUMBER_TYPES:
        estimate = np.array(exact_quantiles(training, [0.5]))
    else:
        estimate = np.bincount(training.astype(int), minlength=len(rows.classes)) / len(
            training)
    return FittedModel(name=model_name_of("baseline", set_name), row="baseline",
                       predictor_set=set_name,
                       predictors=[], sample=None, rows_used=len(training), estimator=estimate)


def predict_baseline(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The baseline's prediction for every row: the median, the chance of yes, or each
    class's chance."""
    estimate = fit.estimator
    if rows.target_type in NUMBER_TYPES:
        return np.full(len(positions), estimate[0])
    if rows.target_type == "boolean":
        return np.full(len(positions), estimate[1])
    return np.tile(estimate, (len(positions), 1))


def fit_ols(rows: ModelRows, set_name: str) -> FittedModel:
    """OLS of a number Target, streamed through every complete Training row, with HC3
    standard errors, which allow the spread to change from row to row."""
    predictors = rows.predictor_sets[set_name]
    fit = ols_fit(_training_target_of(rows), _columns_in(rows, predictors),
                  standard_errors="HC3", level=rows.level, levels=_levels_in(rows, predictors),
                  generated=rows.generated.intersection(predictors))
    return _streamed_model("ols", rows, set_name, fit)


def fit_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """Logit of a yes/no Target, streamed through every complete Training row, with HC0
    standard errors."""
    return _glm_model("logit", "Logit", rows, set_name)


def fit_poisson(rows: ModelRows, set_name: str) -> FittedModel:
    """Poisson regression of a count Target, streamed through every complete Training row,
    with HC0 standard errors, which stay right when the counts spread more than Poisson's."""
    return _glm_model("poisson", "Poisson", rows, set_name)


def _glm_model(row: str, family: str, rows: ModelRows, set_name: str) -> FittedModel:
    """A streamed GLM of `family` on one list of Predictors."""
    predictors = rows.predictor_sets[set_name]
    fit = glm_fit(family, _training_target_of(rows), _columns_in(rows, predictors),
                  standard_errors="HC0", level=rows.level, levels=_levels_in(rows, predictors),
                  generated=rows.generated.intersection(predictors))
    return _streamed_model(row, rows, set_name, fit)


def predict_ols(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """OLS's predicted value."""
    return _design_of(rows, fit.predictors, positions) @ fit.estimator.coefficients


def predict_logit(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Logit's chance of yes, through the inverse of the log-odds."""
    return special.expit(_design_of(rows, fit.predictors, positions)
                         @ fit.estimator.coefficients)


def predict_log_link(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """A log-link model's expected value (Poisson regression's and the negative binomial
    model's count, the Gamma model's measure), through the inverse of the log."""
    return np.exp(_design_of(rows, fit.predictors, positions) @ fit.estimator.coefficients)


def fit_multinomial_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """The multinomial Logit of a Target of up to MOST_CLASSES classes, on the stated sample:
    each class's coefficients against the first class's."""
    if len(rows.classes) > MOST_CLASSES:
        refuse(f"The Target has {number_text(len(rows.classes))} classes, more than the "
               f"{number_text(MOST_CLASSES)} a multinomial Logit is fitted for, where its "
               "coefficients grow too many to read.")
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = _regression_class_codes_of(rows, positions)
    design, terms, selected, aliased = _independent_sample_design(
        rows, predictors, positions, constant=True)
    results = sm.MNLogit(target, design).fit(disp=False, maxiter=MOST_ITERATIONS)
    reach = normal_reach_of(rows.level) * results.bse.T.ravel()
    params = results.params.T.ravel()
    table = pd.DataFrame({"class": np.repeat(rows.classes[1:], len(terms)),
                          "term": terms * (len(rows.classes) - 1), "coefficient": params,
                          "standard_error": results.bse.T.ravel(),
                          "p_value": results.pvalues.T.ravel(),
                          "interval_low": params - reach, "interval_high": params + reach})
    fit = _sampled_model("multinomial_logit", rows, set_name, results, table)
    # Newton's steps end only by converging or at the limit.
    ended = results.mle_retvals
    stop = SolverStop(fit=FINAL_FIT, stop=_stop_of(not ended["converged"]),
                      iterations=int(ended["iterations"]), limit=MOST_ITERATIONS)
    return replace(fit, selected_terms=selected, aliased_terms=aliased, convergence=(stop,))


def predict_multinomial_logit(fit: FittedModel, rows: ModelRows,
                              positions: np.ndarray) -> np.ndarray:
    """Each class's chance from the multinomial Logit, the first class's linear predictor 0.
    statsmodels' own predict overflows on a row with a large linear predictor and leaves its
    chances missing. The softmax keeps them."""
    linear = (_prediction_design(fit, rows, positions, constant=True)
              @ np.asarray(fit.estimator.params))
    return special.softmax(np.column_stack([np.zeros(len(linear)), linear]), axis=1)


def fit_ordered_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """The ordered Logit of an ordered Target, on the stated sample, with no constant: its
    cut points between levels take the constant's place."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = _regression_class_codes_of(rows, positions)
    design, terms, selected, aliased = _independent_sample_design(
        rows, predictors, positions, constant=False)
    exog = design if design.shape[1] else None
    results = _OrderedLogit(target, exog, distr="logit").fit(
        method="bfgs", disp=False, maxiter=ORDERED_LOGIT_ITERATIONS)
    table, unestimated = _statsmodels_table(results, terms, rows.level)
    fit = _sampled_model("ordered_logit", rows, set_name, results, table)
    return replace(fit, selected_terms=selected, aliased_terms=aliased + unestimated,
                   convergence=(_bfgs_stop(results.mle_retvals),))


def _bfgs_stop(ended: dict[str, object]) -> SolverStop:
    """How the ordered Logit's search ended, from what BFGS returned: its `warnflag` is 1 at
    the iteration limit, and 2 or 3 where it lost precision or met a value that isn't a
    number. It gives no count of its iterations."""
    if ended["converged"]:
        stop = CONVERGED
    elif ended["warnflag"] == 1:
        stop = AT_LIMIT
    else:
        stop = BY_SOLVER
    return SolverStop(fit=FINAL_FIT, stop=stop,
                      iterations=ORDERED_LOGIT_ITERATIONS if stop == AT_LIMIT else None,
                      limit=ORDERED_LOGIT_ITERATIONS)


class _OrderedLogit(OrderedModel):
    """statsmodels' ordered Logit, with its likelihood's own gradient, which the optimizer
    reads at each step in place of statsmodels' numerical one (the likelihood worked out twice
    per parameter), and its logistic distribution worked out by SciPy's `expit` directly,
    without `stats.logistic`'s checks on every call. The optimum agrees with statsmodels' to
    its tolerance (the user, 2026-12-09: a 4th significant digit may move); the standard errors
    still come from statsmodels' numerical Hessian at that optimum.

    Its saved file leaves out the distribution, `stats.logistic`, which would carry SciPy's
    global random state into the file and so make two identical runs save different bytes;
    a loaded fit takes the same distribution back."""

    def __getstate__(self) -> dict[str, object]:
        """The model's attributes without its distribution, which holds the global random
        state and nothing the fit needs saved."""
        state = dict(self.__dict__)
        del state["distr"]
        return state

    def __setstate__(self, state: dict[str, object]) -> None:
        """The saved attributes, with the logistic distribution the model was made with."""
        self.__dict__.update(state)
        self.distr = stats.logistic

    def cdf(self, x: np.ndarray) -> np.ndarray:
        """The logistic distribution's cumulative chance at `x`, 0 at -inf and 1 at inf."""
        return special.expit(x)

    def score(self, params: np.ndarray) -> np.ndarray:
        """The gradient of the log-likelihood: each row's chance is the distribution between
        its level's two thresholds less its linear prediction, the first threshold a
        parameter and each later one the last plus the exponential of its parameter."""
        low, upp = self._bounds(params)
        chance = self.prob(low, upp) + 1e-20
        upper, lower = self.pdf(upp) / chance, self.pdf(low) / chance
        levels = self.k_levels
        # How each threshold, -inf first and inf last, moves with each threshold parameter.
        moves = np.zeros((levels + 1, levels - 1))
        moves[1:levels, 0] = 1.0
        for parameter, step in enumerate(np.exp(params[-(levels - 1):][1:]), start=1):
            moves[parameter + 1:levels, parameter] = step
        thresholds = (np.bincount(self.endog + 1, upper, levels + 1)
                      - np.bincount(self.endog, lower, levels + 1)) @ moves
        if self.k_vars == 0:
            return thresholds
        return np.concatenate((-(upper - lower) @ self.exog, thresholds))


def predict_ordered_logit(fit: FittedModel, rows: ModelRows,
                          positions: np.ndarray) -> np.ndarray:
    """Each level's chance from the ordered Logit."""
    design = _prediction_design(fit, rows, positions, constant=False)
    return fit.estimator.model.predict(fit.estimator.params, exog=design)


def _independent_sample_design(rows: ModelRows, predictors: list[str], positions: np.ndarray, *,
                               constant: bool
                               ) -> tuple[np.ndarray, list[str], tuple[int, ...] | None,
                                          tuple[str, ...]]:
    """Select independent generated terms with the same rank rule as the streamed fits."""
    terms = _terms_of(rows, predictors)
    generated = rows.generated.intersection(predictors)
    if not generated:
        return (_design_of(rows, predictors, positions, constant=constant),
                terms[0 if constant else 1:], None, ())
    design = _design_of(rows, predictors, positions)
    selection = independent_generated_terms(
        np.linalg.qr(design, mode="r"), predictors, rows.levels, generated)
    if selection is None:
        return design[:, 0 if constant else 1:], terms[0 if constant else 1:], None, ()
    retained = set(selection)
    aliases = tuple(term for index, term in enumerate(terms) if index not in retained)
    start = 0 if constant else 1
    return (design[:, selection[start:]], [terms[index] for index in selection[start:]],
            tuple(index - start for index in selection[start:]), aliases)


def _prediction_design(fit: FittedModel, rows: ModelRows, positions: np.ndarray, *,
                       constant: bool) -> np.ndarray:
    """Make the same independent columns the original fit read."""
    design = _design_of(rows, fit.predictors, positions, constant=constant)
    if fit.selected_terms is not None:
        return design[:, fit.selected_terms]
    return design


def fit_quantile_median(rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression at the median, on the stated sample."""
    return _quantile_model("quantile_median", 0.5, rows, set_name)


def fit_quantile_p90(rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression at the 90th percentile, on the stated sample."""
    return _quantile_model("quantile_p90", 0.9, rows, set_name)


def _quantile_model(row: str, quantile: float, rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression of a number Target at `quantile`, on the stated sample. A generated
    term that repeats the others is left out of the fit, with a coefficient of 0."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows, rows.quantile_sample)
    design, kept_terms, _, aliased = _independent_sample_design(
        rows, predictors, positions, constant=True)
    with _warnings_noted() as caught:
        line = least_loss_line_of(rows.values[positions], design, quantile=quantile)
    stop = CONVERGED
    if _count_of_warnings(caught, IterationLimitWarning):
        stop = AT_LIMIT
    elif _count_of_warnings(caught, ConvergenceWarning):  # Rounding hid the next step.
        stop = BY_SOLVER
    coefficients, unestimated = _statsmodels_table(line.results, kept_terms, rows.level)
    if aliased:
        coefficients = (coefficients.set_index("term").reindex(_terms_of(rows, predictors))
                        .reset_index().fillna({"class": "", "coefficient": 0.0})
                        [coefficients.columns])
    # The model keeps only its coefficients table; the fit's results, which hold the sample's
    # rows of every Predictor, are let go, since a prediction reads only the coefficients.
    return replace(quantile_model_of(row, rows, set_name, coefficients),
                   aliased_terms=aliased + unestimated,
                   convergence=(SolverStop(fit=FINAL_FIT, stop=stop,
                                           iterations=line.iterations,
                                           limit=QUANTILE_ITERATIONS),))


@dataclass(frozen=True, kw_only=True)
class QuantileLine:
    """The line of least loss, as statsmodels' results, and the steps its solver took."""

    results: QuantRegResults
    iterations: int


def least_loss_line_of(target: np.ndarray, design: np.ndarray, *,
                       quantile: float) -> QuantileLine:
    """The quantile regression of `target` on `design`, whose first column is the constant,
    solved exactly: to within rounding, no line has a smaller loss on these rows (each miss
    weighted by `quantile` above the line and by the rest of 1 below it). statsmodels' own fit
    stops short of that line, at a place that rounding in the last digit sets.

    Where several lines share the least loss, it is the one whose predictions of these rows
    sum to the most: the upper of two middle rows, say. Where those sums tie too, it is the
    one whose first coefficient that differs is the largest, so the order of the rows never
    changes the answer. It warns as statsmodels does where it reaches `QUANTILE_ITERATIONS` or
    can't go on, and then gives the line it had reached."""
    # Neither the Target's unit nor a Predictor's size or place may change the answer, so the
    # solver reads the Target from its median and the design as unrelated columns of one size.
    middle = np.median(target)
    centered = target - middle
    farthest = np.abs(centered).max()
    if farthest == 0:
        farthest = 1.0
    size = np.abs(design).max(axis=0)
    scale = np.where(size > 0, size, 1.0)
    term_weights, columns = _unrelated_columns_of(design / scale)
    term_weights[size == 0] = 0
    # What settles a tie, in turn: the mean prediction, then each term's coefficient.
    goals = np.vstack([columns.mean(axis=0),
                       term_weights[size > 0]
                       / np.abs(term_weights[size > 0]).max(axis=1, keepdims=True)])
    through, iterations = _rows_on_least_loss_line(centered / farthest, columns, goals,
                                                   quantile)
    column_coefficients = np.linalg.solve(columns[through], centered[through])
    coefficients = term_weights @ column_coefficients / scale
    coefficients[0] += middle

    misses = _misses_of(centered, columns, through, np.linalg.inv(columns[through]))
    covariance = _quantile_covariance_of(misses, centered, columns, quantile)
    to_terms = term_weights / scale[:, None]
    model = QuantReg(target, design)
    model.rank = columns.shape[1]
    return QuantileLine(
        results=QuantRegResults(model, coefficients,
                                normalized_cov_params=to_terms @ covariance @ to_terms.T),
        iterations=iterations)


def _unrelated_columns_of(design: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The matrix that makes unrelated columns, each with a mean square of 1, from `design`'s
    terms, and those columns, which span it. A term that repeats others adds no column."""
    _, spread, directions = np.linalg.svd(np.linalg.qr(design, mode="r"), full_matrices=False)
    kept = spread > _REPEATED_SHARE * spread[0]
    term_weights = directions[kept].T / spread[kept] * math.sqrt(len(design))
    return term_weights, design @ term_weights


def _rows_on_least_loss_line(target: np.ndarray, columns: np.ndarray, goals: np.ndarray,
                             quantile: float) -> tuple[np.ndarray, int]:
    """The rows the line of least loss passes through, one per column, and the steps taken to
    find them. A line through as many rows always has the least loss, so the simplex method
    goes from one such line to a better one by changing one row at a time. Of lines with the
    same loss, the better has the larger first goal that differs: each row of `goals` times
    the line's coefficients is one goal.

    Its steps grow with the columns as well as each step's work, so it starts from
    `_line_near_least_loss`, a few steps or none from the answer."""
    # The second column settles which row comes first where rows tie, so no step is repeated.
    tie_break = np.random.default_rng(0).random(len(target))
    freedom, steps = _line_near_least_loss(target + _TIE_BREAK_SHARE * tie_break, columns,
                                           quantile)
    through = _independent_rows_of(columns, freedom)
    target_and_tie_break = np.column_stack([target, tie_break])
    seen = set()
    while True:
        exchange = _row_exchange_of(target_and_tie_break, columns, goals, through, quantile)
        if exchange is None:
            return through, steps
        if steps >= QUANTILE_ITERATIONS:
            warnings.warn("The quantile regression reached its iteration limit.",
                          IterationLimitWarning, stacklevel=2)
            return through, steps
        leaving, joining = exchange
        line = np.sort(through).tobytes()
        if joining is None or line in seen:  # Rounding can also lead it round in a circle.
            warnings.warn("Rounding left the quantile regression no next step.",
                          ConvergenceWarning, stacklevel=2)
            return through, steps
        seen.add(line)
        through[leaving] = joining
        steps += 1


def _line_near_least_loss(target: np.ndarray, columns: np.ndarray,
                          quantile: float) -> tuple[np.ndarray, int]:
    """How far each row's weight is from its nearer bound at a line within `_START_GAP` of the
    least loss, and the steps taken to it. A row off the best line has its weight at a bound,
    so the rows farthest from one are the rows that line passes through.

    This is the Frisch-Newton interior point method of Portnoy and Koenker (1997), with
    Mehrotra's correction. Each step solves one weighted least squares fit, at a cost of rows
    times columns squared, and the steps hardly grow with either: 13 to 33 where measured."""
    count = len(target)
    # Each row's weight in the loss, moved to run from 0 to 1: 1 above the line, 0 below. Its
    # miss is `above` less `below`, and both weights' products with them fall to 0 together.
    weight, rest = np.full(count, 1 - quantile), np.full(count, quantile)
    miss = target - columns @ (columns.T @ target / count)
    padding = np.abs(miss).mean()
    above = np.maximum(miss, 0) + padding
    below = above - miss
    most_steps = min(_START_STEPS, QUANTILE_ITERATIONS)
    for step in range(most_steps):
        gap = (below @ weight + above @ rest) / (2 * count)
        if gap <= _START_GAP * np.abs(above - below).mean():
            return np.minimum(weight, rest), step
        looseness = 1 / (above / rest + below / weight)
        try:
            factor = linalg.cho_factor(_weighted_gram_of(columns, looseness))
        except (linalg.LinAlgError, ValueError):  # Rounding: the simplex steps do the rest.
            return np.minimum(weight, rest), step

        def direction_to(rest_product: np.ndarray | float, weight_product: np.ndarray | float,
                         ) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
            """The changes in `weight`, `above` and `below` that keep the weights balanced and
            take `above * rest` and `below * weight` to the products given, then how much of
            the change in the weights, and of that in the misses, stays within bounds."""
            aim_above, aim_below = rest_product / rest, weight_product / weight
            pull = above - below - aim_above + aim_below
            line = linalg.cho_solve(factor, columns.T @ (looseness * pull))
            weight_change = looseness * (pull - columns @ line)
            above_change = aim_above - above + above / rest * weight_change
            below_change = aim_below - below - below / weight * weight_change
            return (weight_change, above_change, below_change,
                    min(_step_within(weight, weight_change),
                        _step_within(rest, -weight_change)),
                    min(_step_within(above, above_change), _step_within(below, below_change)))

        # The first direction aims straight for 0. How far it gets sets how fast the second
        # lets the products fall, and the second allows for the first's curvature.
        weight_change, above_change, below_change, weight_step, miss_step = direction_to(
            0.0, 0.0)
        reached = ((below + miss_step * below_change) @ (weight + weight_step * weight_change)
                   + (above + miss_step * above_change) @ (rest - weight_step * weight_change)
                   ) / (2 * count)
        product = gap * (reached / gap) ** 3
        weight_change, above_change, below_change, weight_step, miss_step = direction_to(
            product + weight_change * above_change, product - weight_change * below_change)
        weight = weight + weight_step * weight_change
        rest = rest - weight_step * weight_change
        above = above + miss_step * above_change
        below = below + miss_step * below_change
    return np.minimum(weight, rest), most_steps


def _step_within(values: np.ndarray, change: np.ndarray) -> float:
    """How much of `change`, at most all of it, keeps every one of `values` above 0."""
    falling = change < 0
    if not falling.any():
        return 1.0
    return min(1.0, _SHORT_OF_BOUND * float((values[falling] / -change[falling]).min()))


def _weighted_gram_of(columns: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """`columns.T @ (weights * columns)`, a block of rows at a time, so no weighted copy of
    the whole design is held."""
    gram = np.zeros((columns.shape[1],) * 2)
    roots = np.sqrt(weights)
    for start in range(0, len(columns), _GRAM_ROWS):
        block = columns[start:start + _GRAM_ROWS] * roots[start:start + _GRAM_ROWS, None]
        gram += block.T @ block
    return gram


def _independent_rows_of(columns: np.ndarray, freedom: np.ndarray) -> np.ndarray:
    """One row per column of `columns`, none a mix of the others, from those of the most
    `freedom`: the freest few a column, and more of them only where those repeat each other."""
    count, width = columns.shape
    candidates = 4 * width
    while candidates < count:
        freest = np.argpartition(-freedom, candidates)[:candidates]
        rows = freest[_pivot_rows_of(columns[freest] * freedom[freest, None])]
        if np.linalg.cond(columns[rows]) < _START_CONDITION:
            return rows
        candidates *= 4
    return _pivot_rows_of(columns)


def _pivot_rows_of(columns: np.ndarray) -> np.ndarray:
    """One row per column of `columns`, each the farthest from a mix of those before it."""
    _, pivots = linalg.qr(columns.T, mode="r", pivoting=True)
    return pivots[:columns.shape[1]]


def _row_exchange_of(target_and_tie_break: np.ndarray, columns: np.ndarray,
                     goals: np.ndarray, through: np.ndarray,
                     quantile: float) -> tuple[int, int | None] | None:
    """One step of the simplex method from the line through the rows `through`: which of them
    to leave, by its place in `through`, and the row to pass through instead, or None for that
    row where rounding hides it. None where no line has a smaller loss, nor the same loss and
    a larger first goal that differs."""
    inverse = np.linalg.inv(columns[through])
    target, tie_break = target_and_tie_break.T
    miss = _misses_of(target, columns, through, inverse)
    tie_break = tie_break - columns @ (inverse @ tie_break[through])
    above = np.where(miss == 0, tie_break > 0, miss > 0)
    weights = np.where(above, quantile, quantile - 1)
    weights[through] = 0
    # The weight each row on the line would need for the loss to be level there. One outside
    # quantile - 1 to quantile means the loss falls as the line leaves that row, by as much as
    # the weight is outside. At a bound the loss is level, and the goals settle the tie.
    level_weights = -(weights @ columns) @ inverse
    over, under = level_weights - quantile, quantile - 1 - level_weights
    gain_below = _first_goal_gain_of(goals, inverse)
    falls_below = (over > _SLOPE_ROUNDING) | (
        (np.abs(over) <= _SLOPE_ROUNDING) & (gain_below > 0))
    falls_above = (under > _SLOPE_ROUNDING) | (
        (np.abs(under) <= _SLOPE_ROUNDING) & (gain_below < 0))
    if not (falls_below | falls_above).any():
        return None
    fall = np.full(len(through), -np.inf)
    fall[falls_below] = over[falls_below]
    fall[falls_above] = under[falls_above]
    leaving = int(np.argmax(fall / np.linalg.norm(inverse, axis=0)))
    move = -inverse[:, leaving] if falls_below[leaving] else inverse[:, leaving]
    # The loss falls until the rows the line has crossed weigh more than the fall. The row
    # where it stops falling is the next one on the line.
    speed = columns @ move
    speed[through] = 0
    crossed = np.flatnonzero((np.abs(speed) > _SLOPE_ROUNDING * np.linalg.norm(move))
                             & ((speed > 0) == above))
    distance = miss[crossed] / speed[crossed]
    crossed = crossed[np.lexsort((tie_break[crossed] / speed[crossed], distance))]
    crossed_weight = np.cumsum(np.abs(speed[crossed]))
    stops_falling = np.flatnonzero(crossed_weight >= fall[leaving] - _SLOPE_ROUNDING)
    if len(stops_falling) == 0:
        return leaving, None
    return leaving, int(crossed[stops_falling[0]])


def _misses_of(target: np.ndarray, columns: np.ndarray, through: np.ndarray,
               inverse: np.ndarray) -> np.ndarray:
    """How far each row's Target is above the line through the rows `through`, whose columns'
    inverse is `inverse`: 0 where rounding could have made it. Each row is judged by the sizes
    of its own numbers, since one far row's size would hide the misses of all the others."""
    misses = target - columns @ (inverse @ target[through])
    line_size = np.linalg.norm(np.abs(inverse) @ np.abs(target[through]))
    sizes = np.abs(target) + np.sqrt(np.einsum("ij,ij->i", columns, columns)) * line_size
    misses[np.abs(misses) <= _MISS_ROUNDING * sizes] = 0
    misses[through] = 0
    return misses


def _first_goal_gain_of(goals: np.ndarray, inverse: np.ndarray) -> np.ndarray:
    """For each row on the line, how much the first goal that changes gains as the line moves
    below that row and stays on the others."""
    gains = -goals @ inverse
    gains[np.abs(gains) <= _SLOPE_ROUNDING * np.abs(inverse).sum(axis=0)] = 0
    first = np.argmax(gains != 0, axis=0)
    return gains[first, np.arange(gains.shape[1])]


def _quantile_covariance_of(misses: np.ndarray, target: np.ndarray, columns: np.ndarray,
                            quantile: float) -> np.ndarray:
    """The coefficients' covariance on `_unrelated_columns_of`'s columns, by statsmodels'
    default for quantile regression: robust to a spread that changes from row to row, with
    the density of the misses at 0 from an Epanechnikov kernel of Hall and Sheather's width.
    Where the middle half of the misses is all 0, the Target's spread alone sets the width."""
    count = len(misses)
    reach = hall_sheather(count, quantile)
    low, high = np.percentile(misses, [25, 75])
    spread = np.std(target)
    if high > low:
        spread = min(spread, (high - low) / 1.34)
    width = spread * (stats.norm.ppf(quantile + reach) - stats.norm.ppf(quantile - reach))
    if not width > 0:
        return np.full((columns.shape[1],) * 2, math.nan)
    density = kernels["epa"](misses / width).sum() / (count * width)
    weights = np.where(misses > 0, quantile, 1 - quantile) / density
    return _weighted_gram_of(columns, weights**2) / count**2


def _quantile_sample_of(sample: Sample, target_type: str) -> Sample:
    """The quantile fit's stated Training sample, subject to its lower size limit."""
    if target_type not in NUMBER_TYPES or sample.size <= QUANTILE_SAMPLE_ROWS:
        return sample
    return stated_sample(sample.population, QUANTILE_SAMPLE_ROWS, sample.seed)


def quantile_model_of(row: str, rows: ModelRows, set_name: str,
                       coefficients: pd.DataFrame) -> FittedModel:
    """A quantile regression as the coefficients table its fit made, one row per term in the
    design's order (`_terms_of`). `_quantile_model` builds it so after fitting; the Segments
    and Confirmation steps rebuild it so from the models step's table, with no fit. The table
    keeps every digit, in memory and in a Checkpoint, so the predictions are the same. The
    saved table leaves a coefficient that couldn't be estimated blank, which predicts as 0."""
    coefficients = coefficients.fillna({"coefficient": 0.0})
    return _sampled_model(row, rows, set_name, coefficients["coefficient"].to_numpy(),
                          coefficients, sample=rows.quantile_sample)


def predict_quantile(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """A quantile regression's predicted median or 90th percentile, from its coefficients."""
    return _design_of(rows, fit.predictors, positions) @ fit.estimator


def _statsmodels_table(results: OrderedResults | QuantRegResults, terms: list[str],
                       level: float) -> tuple[pd.DataFrame, tuple[str, ...]]:
    """A sampled statsmodels fit's coefficients table, the first `len(terms)` parameters,
    each interval at confidence `level`, and the terms whose variance came out 0 or below,
    such as a fill's indicator that never varies on the sample: their standard error,
    p-value and interval are blank, like an aliased term's."""
    count = len(terms)
    estimated = np.diag(np.asarray(results.cov_params()))[:count] > 0
    # Only an unestimated term's square root and ratio are invalid, and each is blanked below.
    with np.errstate(invalid="ignore", divide="ignore"):
        interval = np.asarray(results.conf_int(alpha=significance_level_of(level)))[:count]
        errors = np.asarray(results.bse)[:count]
        p_values = np.asarray(results.pvalues)[:count]
    blank = np.where(estimated, 1.0, np.nan)
    table = pd.DataFrame({"class": "", "term": terms,
                          "coefficient": np.asarray(results.params)[:count],
                          "standard_error": errors * blank, "p_value": p_values * blank,
                          "interval_low": interval[:, 0] * blank,
                          "interval_high": interval[:, 1] * blank})
    return table, tuple(term for term, kept in zip(terms, estimated, strict=True) if not kept)


def _regression_class_codes_of(rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The classes of a multinomial or ordered Logit, which needs at least two."""
    if len(rows.classes) < 2:
        refuse("The Target has only one class. This model needs at least two classes.")
    return _class_codes_of(rows, positions)


def _class_codes_of(rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The sample's Target classes as codes, refused when a class has no row in the sample,
    since the model would then give it no chance at all."""
    target = rows.values[positions].astype(int)
    missing = [rows.classes[code] for code in range(len(rows.classes))
               if code not in set(np.unique(target).tolist())]
    if missing:
        refuse(f"The Target's class {missing[0]!r} has no row among the Training rows "
               "sampled, so the model can't give it a chance.")
    return target


def fit_gradient_boosting(rows: ModelRows, set_name: str) -> FittedModel:
    """Gradient boosting (scikit-learn's HistGradientBoosting) on the stated sample: on the
    absolute error for a number Target, so it predicts the middle the misses are measured
    from; on the Poisson loss for a count; a classifier otherwise. Categories are read as
    categories. Its iterations, leaves, learning rate and least rows a leaf are its
    settings'."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    categories = [name in rows.levels for name in predictors]
    if not any(categories):
        categories = None
    chosen = settings_of(rows, "gradient_boosting")
    library_arguments = {"max_iter": chosen["iterations"], "max_leaf_nodes": chosen["leaves"],
                         "learning_rate": chosen["learning_rate"],
                         "min_samples_leaf": chosen["min_leaf_rows"],
                         "categorical_features": categories, "random_state": rows.seed}
    if rows.target_type == "numeric":
        model = HistGradientBoostingRegressor(loss="absolute_error", **library_arguments)
    elif rows.target_type == "integer":
        model = HistGradientBoostingRegressor(loss="poisson", **library_arguments)
    else:
        model = HistGradientBoostingClassifier(**library_arguments)
    model.fit(_matrix_of(rows, predictors, positions, {}), rows.values[positions])
    return _sampled_model("gradient_boosting", rows, set_name, model)


def predict_gradient_boosting(fit: FittedModel, rows: ModelRows,
                              positions: np.ndarray) -> np.ndarray:
    """Gradient boosting's value, or its chances."""
    return _predicted_by(fit.estimator, rows, _matrix_of(rows, fit.predictors, positions, {}))


def _within_batch_independent_classes(fit: FittedModel, rows: ModelRows) -> bool:
    """Gradient boosting and naive Bayes can reuse predictions for Targets with up to
    seven classes. Gradient boosting can also reuse them for number Targets."""
    return len(rows.classes) <= _MAX_BATCH_INDEPENDENT_CLASSES


@dataclass(frozen=True, kw_only=True)
class _ShallowTree:
    """The shallow tree and, for each category, each level's rank, the order its levels are
    split in."""

    tree: DecisionTreeRegressor | DecisionTreeClassifier
    ranks: dict[str, np.ndarray]


def fit_shallow_tree(rows: ModelRows, set_name: str) -> FittedModel:
    """A tree of at most its `depth` setting's levels (TREE_DEPTH by default) on the stated
    sample, each leaf holding at least
    TREE_LEAF_ROWS rows and TREE_LEAF_SHARE of them, so it reads as a few rules. A category's
    levels are put in order of the Target's mean among them (Breiman's order, which finds the
    best split of a category in one pass), so a split sends a set of levels one way. The pairs
    of columns it splits on, one below the other, are combination candidates."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = rows.values[positions]
    ranks = {name: _level_ranks_of(rows.predictors[name][positions], target,
                                   len(rows.levels[name]), rows.target_type)
             for name in predictors if name in rows.levels}
    leaf_rows = max(TREE_LEAF_ROWS, math.ceil(TREE_LEAF_SHARE * len(positions)))
    depth = settings_of(rows, "shallow_tree")["depth"]
    if rows.target_type in NUMBER_TYPES:
        tree = DecisionTreeRegressor(max_depth=depth, min_samples_leaf=leaf_rows,
                                     random_state=rows.seed)
    else:
        tree = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=leaf_rows,
                                      random_state=rows.seed)
    tree.fit(_matrix_of(rows, predictors, positions, ranks), target)
    return FittedModel(name=model_name_of("shallow_tree", set_name), row="shallow_tree",
                       predictor_set=set_name, predictors=predictors, sample=rows.sample,
                       rows_used=rows.sample.size,
                       estimator=_ShallowTree(tree=tree, ranks=ranks),
                       tree=_tree_table_of(tree, predictors, rows, ranks),
                       split_pairs=_split_pairs_of(tree, predictors))


def predict_shallow_tree(fit: FittedModel, rows: ModelRows,
                         positions: np.ndarray) -> np.ndarray:
    """The shallow tree's value, or its chances."""
    matrix = _matrix_of(rows, fit.predictors, positions, fit.estimator.ranks)
    return _predicted_by(fit.estimator.tree, rows, matrix)


def _level_ranks_of(codes: np.ndarray, target: np.ndarray, level_count: int,
                    target_type: str) -> np.ndarray:
    """Each level's rank by the Target's mean among its rows (for a Target of several
    unordered classes, by the share of its most common class), a level with no row last."""
    if target_type == "categorical":
        common = np.bincount(target.astype(int)).argmax()
        target = (target == common).astype(float)
    sums = np.bincount(codes, weights=target, minlength=level_count)
    counts = np.bincount(codes, minlength=level_count)
    means = np.full(level_count, np.inf)
    np.divide(sums, counts, out=means, where=counts > 0)
    return np.argsort(np.argsort(means, kind="stable"), kind="stable").astype(float)


def _tree_table_of(tree: DecisionTreeRegressor | DecisionTreeClassifier, predictors: list[str],
                   rows: ModelRows, ranks: dict[str, np.ndarray]) -> pd.DataFrame:
    """One row per node of the tree, in its own order: its depth, the rule that sends rows to
    its left child ("" for a leaf), its rows and what it predicts."""
    nodes = tree.tree_
    depths = np.zeros(nodes.node_count, dtype=int)
    table = []
    for node in range(nodes.node_count):
        rule = ""
        if nodes.children_left[node] >= 0:
            for child in (nodes.children_left[node], nodes.children_right[node]):
                depths[child] = depths[node] + 1
            rule = _rule_of(predictors[nodes.feature[node]], nodes.threshold[node], rows, ranks)
        table.append({"node": node, "depth": int(depths[node]), "split": rule,
                      "rows": int(nodes.n_node_samples[node]),
                      "prediction": _node_prediction_of(nodes.value[node][0], rows)})
    return pd.DataFrame(table)


def _rule_of(name: str, threshold: float, rows: ModelRows,
             ranks: dict[str, np.ndarray]) -> str:
    """The rule that sends a node's rows left: "staff ≤ 8.5", or "site in {harbour, quay}"."""
    return _condition_text(_split_conditions_of(name, threshold, rows, ranks)[0])


def _split_conditions_of(name: str, threshold: float, rows: ModelRows,
                         ranks: dict[str, np.ndarray], levels_open: list[str] | None = None
                         ) -> tuple[dict[str, object], dict[str, object]]:
    """The conditions a split on the column `name` sends its rows left and right by: a
    measure `{"column", "at_most"}` and `{"column", "above"}` `threshold`, a category
    `{"column", "in"}` the levels whose rank (`ranks`) is at most, and above, `threshold`,
    of `levels_open` where given (those an earlier split left), else of all its levels."""
    if name not in ranks:
        return {"column": name, "at_most": threshold}, {"column": name, "above": threshold}
    if levels_open is None:
        levels_open = rows.levels[name]
    rank_of = dict(zip(rows.levels[name], ranks[name], strict=True))
    return ({"column": name, "in": [level for level in levels_open
                                    if rank_of[level] <= threshold]},
            {"column": name, "in": [level for level in levels_open
                                    if rank_of[level] > threshold]})


def _node_prediction_of(value: np.ndarray, rows: ModelRows) -> str:
    """What a node predicts: its value, or its most likely class and that class's share."""
    if rows.target_type in NUMBER_TYPES:
        return number_text(value[0])
    shares = value / value.sum()
    likeliest = int(np.argmax(shares))
    return f"{rows.classes[likeliest]} ({percent_text(shares[likeliest])})"


def _split_pairs_of(tree: DecisionTreeRegressor | DecisionTreeClassifier,
                    predictors: list[str]) -> list[tuple[str, str]]:
    """Each pair of different columns the tree splits on with one split directly below the
    other, in name order, once each: candidates for a combination Predictor."""
    nodes = tree.tree_
    pairs = set()
    for node in range(nodes.node_count):
        if nodes.children_left[node] < 0:
            continue
        for child in (nodes.children_left[node], nodes.children_right[node]):
            if nodes.children_left[child] >= 0:
                pair = sorted({predictors[nodes.feature[node]],
                               predictors[nodes.feature[child]]})
                pairs.add(tuple(pair))
    return sorted(pair for pair in pairs if len(pair) == 2)


def _predicted_by(estimator: BaseEstimator, rows: ModelRows, matrix: np.ndarray) -> np.ndarray:
    """A scikit-learn model's prediction: the value for a number Target; else each class's
    chance, a class missing from what it was fitted on given none, and for yes/no the chance
    of yes alone."""
    if rows.target_type in NUMBER_TYPES:
        return estimator.predict(matrix)
    chances = np.zeros((len(matrix), len(rows.classes)))
    chances[:, estimator.classes_.astype(int)] = estimator.predict_proba(matrix)
    if rows.target_type == "boolean":
        return chances[:, 1]
    return chances


def _columns_in(rows: ModelRows, predictors: list[str]) -> dict[str, np.ndarray]:
    """The Predictors' columns, every row, as a streamed fit reads them."""
    return {name: rows.predictors[name] for name in predictors}


def _terms_of(rows: ModelRows, predictors: list[str]) -> list[str]:
    """A design's terms: the constant, then each Predictor, a category as one term for each
    of its levels but the first, named "<column>=<level>", as `streamed_fits` names them."""
    terms = ["constant"]
    for name in predictors:
        if name in rows.levels:
            terms += [f"{name}={level}" for level in rows.levels[name][1:]]
        else:
            terms.append(name)
    return terms


def _design_of(rows: ModelRows, predictors: list[str], positions: np.ndarray,
               constant: bool = True) -> np.ndarray:
    """The design at `positions`, its columns in `_terms_of`'s order, the constant left out
    when `constant` is False."""
    columns = []
    if constant:
        columns.append(np.ones(len(positions)))
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in rows.levels:
            columns += [(values == code).astype(np.float64)
                        for code in range(1, len(rows.levels[name]))]
        else:
            columns.append(np.asarray(values, dtype=np.float64))
    if not columns:
        return np.empty((len(positions), 0))
    return np.column_stack(columns)


def _matrix_of(rows: ModelRows, predictors: list[str], positions: np.ndarray,
               ranks: dict[str, np.ndarray]) -> np.ndarray:
    """The Predictors at `positions` as scikit-learn reads them: one column each, a measure as
    it is, a category as its code, or as its level's rank where `ranks` gives one."""
    columns = []
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in ranks:
            values = ranks[name][values]
        columns.append(np.asarray(values, dtype=np.float64))
    return np.column_stack(columns)


def predictions_of(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """A fitted model's predictions for the rows at `positions`, PREDICT_ROWS at a time: a
    value or a chance of yes for each row, or a row of each class's chance."""
    return np.concatenate([_predicted_chunk_of(fit, rows, part)
                           for part in _chunks_of(positions)])


def _predicted_chunk_of(fit: FittedModel, rows: ModelRows, positions: np.ndarray
                        ) -> np.ndarray:
    """`fit`'s predictions for the rows at `positions`, the columns it straightens read through
    their powers at those rows alone."""
    if not fit.straightened:
        return model_row(fit.row).predict(fit, rows, positions)
    chunk = replace(rows, predictors={name: rows.predictors[name][positions]
                                      for name in fit.predictors})
    straightened = straightened_rows_of(chunk, fit.straightened)
    return model_row(fit.row).predict(fit, straightened, np.arange(len(positions)))


def straightened_rows_of(rows: ModelRows, powers: dict[str, dict[str, object]]) -> ModelRows:
    """`rows` with each number Predictor `powers` names read through its power, as a model that
    straightens it is fitted on."""
    if not powers:
        return rows
    return replace(rows, predictors={
        **rows.predictors, **{name: straightened_values_of(rows.predictors[name], power)
                              for name, power in powers.items()}})


def _chunks_of(positions: np.ndarray) -> list[np.ndarray]:
    """`positions` cut into chunks of at most PREDICT_ROWS, so work done a chunk at a time
    holds a few columns of that many rows at once."""
    return [positions[start:start + PREDICT_ROWS]
            for start in range(0, len(positions), PREDICT_ROWS)]


# --- The shallow tree's rules -----------------------------------------------------------------


def tree_rules_of(fit: FittedModel, rows: ModelRows) -> list[dict[str, object]]:
    """The shallow tree's rules, one per leaf, left to right: each `{"rule", "conditions",
    "prediction"}`. `conditions` are what a row meets to reach the leaf, at most one of each
    kind per column split on along the way: `{"column", "at_most"}` and `{"column", "above"}`
    for a measure, `{"column", "in"}` for a category, the levels a row may hold. `prediction`
    is what the leaf predicts, as `predictions_of` gives it: a value, a chance of yes, or each
    class's chance by name. `rule` says both in words, as the tree table's splits do."""
    nodes = fit.estimator.tree.tree_
    rules = []
    # Each node still to visit, with the conditions that reach it; the left child is visited
    # first, so the leaves come left to right.
    to_visit = [(0, {})]
    while to_visit:
        node, conditions = to_visit.pop()
        if nodes.children_left[node] < 0:
            rules.append(_leaf_rule_of(fit, rows, node, list(conditions.values())))
            continue
        name = fit.predictors[nodes.feature[node]]
        left, right = _split_conditions_of(name, float(nodes.threshold[node]), rows,
                                           fit.estimator.ranks,
                                           conditions.get((name, "in"), {}).get("in"))
        to_visit += [(nodes.children_right[node], _narrowed(conditions, right)),
                     (nodes.children_left[node], _narrowed(conditions, left))]
    return rules


def _narrowed(conditions: dict[tuple[str, str], dict[str, object]],
              condition: dict[str, object]) -> dict[tuple[str, str], dict[str, object]]:
    """`conditions`, by column and kind, with `condition` added: the tighter of an earlier
    bound of its kind and its own, or its levels in place of the earlier ones (a split's
    levels are already of those an earlier split left)."""
    column = str(condition["column"])
    if "at_most" in condition:
        earlier = conditions.get((column, "at_most"), {}).get("at_most", math.inf)
        return conditions | {(column, "at_most"): {
            "column": column, "at_most": min(condition["at_most"], earlier)}}
    if "above" in condition:
        earlier = conditions.get((column, "above"), {}).get("above", -math.inf)
        return conditions | {(column, "above"): {
            "column": column, "above": max(condition["above"], earlier)}}
    return conditions | {(column, "in"): condition}


def _leaf_rule_of(fit: FittedModel, rows: ModelRows, node: int,
                  conditions: list[dict[str, object]]) -> dict[str, object]:
    """One leaf's rule: its conditions, its prediction, and both in words."""
    tree = fit.estimator.tree
    value = tree.tree_.value[node][0]
    if rows.target_type in NUMBER_TYPES:
        prediction = float(value[0])
        predicted = number_text(prediction)
    else:
        chances = np.zeros(len(rows.classes))
        chances[tree.classes_.astype(int)] = value / value.sum()
        prediction = {name: float(chance) for name, chance in zip(rows.classes, chances,
                                                                   strict=True)}
        likeliest = int(np.argmax(chances))
        predicted = (f"{rows.classes[likeliest]}, a {percent_text(chances[likeliest])} "
                     "chance")
        if rows.target_type == "boolean":
            prediction = float(chances[1])
            predicted = f"a {percent_text(prediction)} chance of {rows.classes[1]}"
    columns = [condition["column"] for condition in conditions]
    # A column's lower bound is written before its upper one: "items > 1.5 and items ≤ 2.5".
    in_order = sorted(conditions, key=lambda condition: (columns.index(condition["column"]),
                                                         "at_most" in condition))
    words = "For every row"
    if in_order:
        words = f"Where {' and '.join(_condition_text(each) for each in in_order)}"
    return {"rule": f"{words}, it predicts {predicted}", "conditions": conditions,
            "prediction": prediction}


def _condition_text(condition: dict[str, object]) -> str:
    """One condition of a rule in words, as `_rule_of` writes a split: "staff ≤ 8.5", "staff >
    8.5" or "site in {harbour, quay}"."""
    name = condition["column"]
    if "in" in condition:
        return f"{name} in {{{', '.join(condition['in'])}}}"
    if "at_most" in condition:
        return f"{name} ≤ {number_text(condition['at_most'])}"
    return f"{name} > {number_text(condition['above'])}"


def row_losses_of(actual: np.ndarray, predicted: np.ndarray, target_type: str) -> np.ndarray:
    """The absolute miss or log loss of each scored row."""
    if target_type in NUMBER_TYPES:
        return np.abs(actual - predicted)
    return _log_losses_of(_chances_of(predicted, target_type), actual.astype(np.int64))


def _log_losses_of(chances: np.ndarray, codes: np.ndarray) -> np.ndarray:
    """Each row's log loss: minus the log of its chance (`chances`, one column per class) of
    its actual class (`codes`), the chance held LOG_LOSS_EPSILON from 0 and 1."""
    return -np.log(np.clip(chances[np.arange(len(codes)), codes], LOG_LOSS_EPSILON,
                           1 - LOG_LOSS_EPSILON))


# --- The proposed models ----------------------------------------------------------------------


def fit_gamma_regression(rows: ModelRows, set_name: str) -> FittedModel:
    """The Gamma model of a number Target above zero, with the log link, streamed through every
    complete Training row, with HC0 standard errors: its spread grows with its mean, and each
    coefficient, exponentiated, multiplies the Target's mean."""
    return _glm_model("gamma_regression", "Gamma", rows, set_name)


def fit_negative_binomial_regression(rows: ModelRows, set_name: str) -> FittedModel:
    """The negative binomial model of a count Target, with the log link, streamed through every
    complete Training row, with HC0 standard errors: Poisson regression with its spread let
    grow wider, by α, estimated with the coefficients (its standard errors treat α as known,
    as statsmodels' do)."""
    return _glm_model("negative_binomial_regression", "negative binomial", rows, set_name)


@dataclass(frozen=True, kw_only=True)
class _LogOls:
    """OLS of a Target's log, and its residuals on the Training rows it was fitted on, which
    smearing reads to bring its predictions back to the Target's units."""

    fit: StreamedFit
    residuals: np.ndarray


def _has_values_at_or_below_zero(rows: ModelRows) -> bool:
    """Whether the Target holds a zero or a negative in the Training part, where a log and
    the Gamma model can't read it."""
    return bool(np.any(rows.values[rows.part == TRAINING] <= 0))


def fit_log_ols(rows: ModelRows, set_name: str) -> FittedModel:
    """OLS of a number Target's log, streamed through every complete Training row, with HC3
    standard errors. Its coefficients are on the log scale; its predictions are brought back to
    the Target's units by smearing (`suite_transforms.smeared_means`), which reads its
    residuals. Refused for a Target with a zero or a negative in the Training part."""
    predictors = rows.predictor_sets[set_name]
    training = rows.part == TRAINING
    if _has_values_at_or_below_zero(rows):
        refuse(f"{rows.target} has zeros or negatives in the Training part, and a log takes "
               "only values above zero.")
    log_target = np.full(len(rows.values), np.nan)
    log_target[training] = np.log(rows.values[training])
    fit = ols_fit(log_target, _columns_in(rows, predictors), standard_errors="HC3",
                  level=rows.level, levels=_levels_in(rows, predictors),
                  generated=rows.generated.intersection(predictors))
    residuals = [log_target[part] - _design_of(rows, predictors, part) @ fit.coefficients
                 for part in _chunks_of(np.flatnonzero(training))]
    return FittedModel(name=model_name_of("log_ols", set_name), row="log_ols",
                       predictor_set=set_name, predictors=predictors, sample=None,
                       rows_used=fit.rows_used,
                       estimator=_LogOls(fit=fit, residuals=np.concatenate(residuals)),
                       aliased_terms=fit.aliased_terms,
                       coefficients=_coefficients_table_of(fit))


def log_ols_smearing_of(fit: FittedModel) -> float:
    """Log-OLS's smearing factor (`suite_transforms.smeared_means`): what exp of its
    prediction of the log is multiplied by to give its predicted mean."""
    return float(smeared_means(np.zeros(1), fit.estimator.residuals)[0])


def predict_log_ols(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Log-OLS's predicted mean in the Target's units: exp of its prediction of the log, times
    the smearing factor its residuals give."""
    design = _design_of(rows, fit.predictors, positions)
    return smeared_means(design @ fit.estimator.fit.coefficients, fit.estimator.residuals)


def fit_robust_regression(rows: ModelRows, set_name: str) -> FittedModel:
    """Robust regression of a number Target by Huber's weights, on the stated sample: a row
    whose miss is large is given less weight, so a few such rows pull it less than they pull
    OLS. Fitted as statsmodels' RLM fits it (`_huber_fit`), without RLM's copies of the rows,
    which pass 500 MB on 200,000 rows."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    design, _, selected, aliased = _independent_sample_design(
        rows, predictors, positions, constant=True)
    fit = _huber_fit(rows.values[positions], design)
    terms = _terms_of(rows, predictors)
    if selected is not None:
        coefficients = np.zeros(len(terms))
        errors = np.full(len(terms), np.nan)
        coefficients[list(selected)] = fit.coefficients
        errors[list(selected)] = fit.standard_errors
        fit = replace(fit, coefficients=coefficients, standard_errors=errors)
    reach = normal_reach_of(rows.level) * fit.standard_errors
    table = pd.DataFrame({"class": "", "term": terms,
                          "coefficient": fit.coefficients,
                          "standard_error": fit.standard_errors,
                          "p_value": 2 * stats.norm.sf(np.abs(fit.coefficients
                                                              / fit.standard_errors)),
                          "interval_low": fit.coefficients - reach,
                          "interval_high": fit.coefficients + reach})
    stop = SolverStop(fit=FINAL_FIT, stop=fit.stop, iterations=fit.iterations,
                      limit=MOST_ITERATIONS)
    return replace(_sampled_model("robust_regression", rows, set_name, fit, table),
                   aliased_terms=aliased, convergence=(stop,))


@dataclass(frozen=True, kw_only=True)
class _HuberFit:
    """Huber's robust regression: each term's coefficient and its standard error (Huber's
    first, "H1", as statsmodels' RLM gives by default), the scale of the misses the weights
    are measured in, the weighted fits it took, and how it ended (`SolverStop.stop`)."""

    coefficients: np.ndarray
    standard_errors: np.ndarray
    scale: float
    iterations: int
    stop: str


def _huber_fit(target: np.ndarray, design: np.ndarray) -> _HuberFit:
    """Huber's robust regression of `target` on `design` (its constant column included), by
    iteratively reweighted least squares, step for step as statsmodels' RLM with HuberT and
    its defaults: from OLS, the scale is the misses' median absolute size over 0.6745, each
    row weighted by Huber's weight of its miss over the scale; it stops when the sum of
    Huber's ρ changes by no more than 1e-8, or after MOST_ITERATIONS fits. A scale of 0, a
    fit that misses over half the rows by nothing, stops it as it stops RLM: no miss can be
    measured against that scale, so the standard errors are missing. RLM warns that such a
    fit didn't converge, so it counts as stopped by the solver."""
    norm = HuberT()
    coefficients = np.linalg.lstsq(design, target, rcond=None)[0]
    residuals = target - design @ coefficients
    scale = float(mad(residuals, center=0))
    deviance = _huber_deviance_of(norm, residuals, np.ones(len(target)), design.shape[1])
    iterations = 1
    stop = BY_SOLVER
    while scale > 0:
        root = np.sqrt(norm.weights(residuals / scale))
        coefficients = np.linalg.lstsq(design * root[:, None], target * root, rcond=None)[0]
        residuals = target - design @ coefficients
        scale = float(mad(residuals, center=0))
        before = deviance
        deviance = _huber_deviance_of(norm, residuals, root ** 2, design.shape[1])
        iterations += 1
        if abs(deviance - before) <= HUBER_TOLERANCE:
            stop = CONVERGED
            break
        if iterations >= MOST_ITERATIONS:
            stop = AT_LIMIT
            break
    errors = (_huber_standard_errors(norm, residuals / scale, scale, design) if scale > 0
              else np.full(design.shape[1], np.nan))
    return _HuberFit(coefficients=coefficients, scale=scale, iterations=iterations,
                     stop=stop, standard_errors=errors)


def _huber_deviance_of(norm: HuberT, residuals: np.ndarray, weights: np.ndarray,
                       terms: int) -> float:
    """What RLM's stopping rule reads after a weighted fit: the sum of Huber's ρ of each miss
    over the weighted fit's own residual variance, as statsmodels works it."""
    variance = float(weights @ residuals ** 2) / (len(residuals) - terms)
    return float(np.sum(norm(residuals / variance)))


def _huber_standard_errors(norm: HuberT, scaled: np.ndarray, scale: float,
                           design: np.ndarray) -> np.ndarray:
    """Huber's H1 standard errors, from each row's miss over the scale, `scaled`: the OLS
    covariance, (X'X)⁻¹, times the spread of Huber's ψ over the square of its slope's mean,
    with Huber's small-sample factor, as statsmodels' RLM gives them. A term that the others
    repeat has none: its coefficient is one of many that fit as well."""
    rows, terms = design.shape
    slopes = norm.psi_deriv(scaled)
    factor = 1 + terms / rows * np.var(slopes) / np.mean(slopes) ** 2
    spread = np.sum(norm.psi(scaled) ** 2) * scale ** 2 / (rows - terms)
    inverse, repeated = _inverse_product_of(design)
    errors = np.sqrt(factor ** 2 * spread / np.mean(slopes) ** 2 * np.diag(inverse))
    return np.where(repeated, np.nan, errors)


def _inverse_product_of(design: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(X'X)⁻¹ of `design`, and which columns the others repeat, to `COLLINEAR_SHARE` of their
    size. With any repeated, X'X has no inverse, and rounding alone, which differs from one
    processor to another, says whether numpy finds one or stops. The Moore-Penrose inverse is
    given then, which holds each other column's own number."""
    sizes = np.linalg.norm(design, axis=0)
    scales = np.where(sizes > 0, sizes, 1.0)
    _, strengths, directions = np.linalg.svd(np.linalg.qr(design, mode="r") / scales)
    empty = strengths <= COLLINEAR_SHARE * strengths[0]
    if not empty.any():
        return np.linalg.inv(design.T @ design), np.zeros(design.shape[1], dtype=bool)
    kept = directions[~empty] / strengths[~empty][:, None]
    inverse = kept.T @ kept / np.outer(scales, scales)
    return inverse, (np.abs(directions[empty]) > COLLINEAR_SHARE).any(axis=0)


def predict_robust_regression(fit: FittedModel, rows: ModelRows,
                              positions: np.ndarray) -> np.ndarray:
    """Robust regression's predicted value."""
    return _design_of(rows, fit.predictors, positions) @ fit.estimator.coefficients


def fit_elastic_net(rows: ModelRows, set_name: str) -> FittedModel:
    """Elastic net of a number Target on its own stated sample of its `rows` setting's
    Training rows (ELASTIC_NET_ROWS by default), its `l1_ratio` setting the share of its
    penalty that sets coefficients to 0: each Predictor term scaled to the same spread, every
    coefficient shrunk and the weakest set to 0, its penalty chosen on ELASTIC_NET_FOLDS folds
    of the sample (each Unit's rows in one fold). Its coefficients are given in the Target's
    units with no standard error or interval: the Target picked which terms it kept, so
    intervals from the same rows would be too narrow. `elastic_net_inference_of` gives
    intervals for the terms elastic net kept only if OLS can fit them on the Validation part."""
    predictors = rows.predictor_sets[set_name]
    chosen = settings_of(rows, "elastic_net")
    sample, positions = _smaller_sample_of(rows, chosen["rows"])
    design = _design_of(rows, predictors, positions, constant=False)
    model = make_pipeline(StandardScaler(), ElasticNetCV(
        l1_ratio=chosen["l1_ratio"], cv=_folds_of(rows, positions),
        max_iter=ELASTIC_NET_ITERATIONS))
    with _warnings_noted() as caught:
        model.fit(design, rows.values[positions])
    scaler, net = model[0], model[-1]
    slopes = net.coef_ / scaler.scale_
    constant = net.intercept_ - float(slopes @ scaler.mean_)
    terms = _terms_of(rows, predictors)
    no_interval = np.full(len(terms), np.nan)
    table = pd.DataFrame({"class": "", "term": terms,
                          "coefficient": np.concatenate([[constant], slopes]),
                          "standard_error": no_interval, "p_value": no_interval,
                          "interval_low": no_interval, "interval_high": no_interval})
    return replace(_sampled_model("elastic_net", rows, set_name, model, table, sample=sample),
                   convergence=_elastic_net_stops(net, caught))


def _elastic_net_stops(net: ElasticNetCV, caught: list[warnings.WarningMessage]
                       ) -> tuple[SolverStop, SolverStop]:
    """How the elastic net's fits on its tuning folds ended, together, and its final fit,
    from the warnings `caught`: scikit-learn gives one for each fit that reached the limit,
    and counts only the final fit's passes."""
    fits_at_limit = _count_of_warnings(caught, SklearnConvergenceWarning)
    final_at_limit = fits_at_limit > 0 and net.n_iter_ >= net.max_iter
    folds_at_limit = fits_at_limit - 1 if final_at_limit else fits_at_limit
    return (SolverStop(fit=TUNING_FOLDS, stop=_stop_of(folds_at_limit > 0),
                       iterations=None, limit=net.max_iter),
            SolverStop(fit=FINAL_FIT, stop=_stop_of(final_at_limit),
                       iterations=int(net.n_iter_), limit=net.max_iter))


def _smaller_sample_of(rows: ModelRows, size: int) -> tuple[Sample, np.ndarray]:
    """A stated sample of `size` complete Training rows, seeded by the rows' seed, for a model
    that holds more per row than the stated sample allows, and its row positions."""
    training = np.flatnonzero(rows.part == TRAINING)
    sample = stated_sample(len(training), size, rows.seed)
    return sample, training[sample.rows]


def _folds_of(rows: ModelRows, positions: np.ndarray) -> int | list[tuple[np.ndarray,
                                                                         np.ndarray]]:
    """The folds elastic net's penalty is chosen on: each Unit's rows in one fold, so a Unit
    is never both fitted and scored, or ELASTIC_NET_FOLDS blocks of rows in their order when
    there is no Unit key or too few Units."""
    if rows.units is None:
        return ELASTIC_NET_FOLDS
    units = rows.units[positions]
    if len(np.unique(units)) < ELASTIC_NET_FOLDS:
        return ELASTIC_NET_FOLDS
    return list(GroupKFold(n_splits=ELASTIC_NET_FOLDS).split(positions, groups=units))


def elastic_net_inference_of(fit: FittedModel, rows: ModelRows) -> pd.DataFrame:
    """Intervals for the terms elastic net kept, from the one part of the Split that played no
    part in picking them (a selection that reads the Target is honest only behind a Split):
    OLS of the Target on the kept terms, with HC3 standard errors, over the complete rows of
    the Validation part. A coefficients table, as every explanatory model's is."""
    table = fit.coefficients
    kept = [term for term, coefficient in zip(table["term"][1:], table["coefficient"][1:],
                                              strict=True) if coefficient != 0]
    if not kept:
        refuse("Elastic net kept no Predictor term, so there is nothing to fit on the "
               "Validation part. Read OLS and gradient boosting, which read every Predictor.")
    positions = np.flatnonzero(rows.part == VALIDATION)
    design = _design_of(rows, fit.predictors, positions, constant=False)
    terms = _terms_of(rows, fit.predictors)[1:]
    columns = {term: design[:, terms.index(term)] for term in kept}
    generated = list(rows.generated.intersection(fit.predictors))
    generated_terms = frozenset(_terms_of(rows, generated)[1:])
    return _coefficients_table_of(ols_fit(rows.values[positions], columns,
                                          standard_errors="HC3", level=rows.level,
                                          generated=generated_terms.intersection(kept)))


def predict_on_design(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The value or the chances of a scikit-learn model fitted on the design without its
    constant (each category one 0/1 column for each level after the first)."""
    design = _design_of(rows, fit.predictors, positions, constant=False)
    return _predicted_by(fit.estimator, rows, design)


def fit_random_forest(rows: ModelRows, set_name: str) -> FittedModel:
    """A size-capped random forest on the stated sample: its `trees` setting's trees
    (FOREST_TREES by default) of at most its `leaves` setting's leaves (FOREST_LEAVES), each
    grown on its `rows_per_tree` setting's rows (FOREST_ROWS_PER_TREE) drawn with replacement,
    so its memory is the same at any number of rows. A category is read as its codes."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    chosen = settings_of(rows, "random_forest")
    library_arguments = {"n_estimators": chosen["trees"], "max_leaf_nodes": chosen["leaves"],
                         "max_samples": min(chosen["rows_per_tree"], len(positions)),
                         "random_state": rows.seed}
    if rows.target_type in NUMBER_TYPES:
        model = RandomForestRegressor(**library_arguments)
    else:
        model = RandomForestClassifier(**library_arguments)
    model.fit(_matrix_of(rows, predictors, positions, {}), rows.values[positions])
    return _sampled_model("random_forest", rows, set_name, model)


def predict_random_forest(fit: FittedModel, rows: ModelRows,
                          positions: np.ndarray) -> np.ndarray:
    """The random forest's value, or its chances."""
    return _predicted_by(fit.estimator, rows, _matrix_of(rows, fit.predictors, positions, {}))


# --- The models run when named ----------------------------------------------------------------


def fit_naive_bayes(rows: ModelRows, set_name: str) -> FittedModel:
    """Gaussian naive Bayes of a Target of classes, streamed through every complete Training
    row a chunk at a time: each class's own spread of each design column, read as if the
    columns were unrelated within a class."""
    predictors = rows.predictor_sets[set_name]
    positions = np.flatnonzero(rows.part == TRAINING)
    model = GaussianNB()
    classes = np.arange(len(rows.classes))
    for part in _chunks_of(positions):
        model.partial_fit(_design_of(rows, predictors, part, constant=False),
                          rows.values[part].astype(int), classes=classes)
    return FittedModel(name=model_name_of("naive_bayes", set_name), row="naive_bayes",
                       predictor_set=set_name, predictors=predictors, sample=None,
                       rows_used=len(positions), estimator=model)


def fit_lda(rows: ModelRows, set_name: str) -> FittedModel:
    """LDA (linear discriminant analysis) of a Target of classes, on the stated sample: each
    class a bell curve over the design columns, every class sharing one spread."""
    return _classifier_on_design("lda", LinearDiscriminantAnalysis(), rows, set_name)


def fit_qda(rows: ModelRows, set_name: str) -> FittedModel:
    """QDA (quadratic discriminant analysis) of a Target of classes, on the stated sample: as
    LDA, but each class with its own spread. Refused when a class has no spread along some
    direction of its design (a column it holds at one value), where its chances are missing
    or degenerate: a spread within `matrix_rank`'s tolerance of the class's largest."""
    fit = _classifier_on_design("qda", QuadraticDiscriminantAnalysis(), rows, set_name)
    if any(_has_no_spread_along_some_direction(spreads) for spreads in fit.estimator.scalings_):
        refuse(f"a class of {rows.target} holds a Predictor at one value (or a fixed mix of "
               "Predictors) on the stated sample, so QDA can't measure that class's own spread "
               "and gives no chances for any row.")
    return fit


def fit_linear_svm(rows: ModelRows, set_name: str) -> FittedModel:
    """The linear SVM (support vector machine) of a Target of classes, on the stated sample:
    each design column scaled to the same spread, its chances calibrated by Platt's sigmoid on
    SVM_FOLDS folds, since an SVM gives none itself; its `C` setting weighs the misses against
    the coefficients' size."""
    model = make_pipeline(StandardScaler(), _calibrated_linear_svm(
        rows.seed, settings_of(rows, "linear_svm")["C"]))
    fit = _classifier_on_design("linear_svm", model, rows, set_name)
    return replace(fit, convergence=_calibration_stops(model[-1]))


def _calibrated_linear_svm(seed: int, c: float) -> CalibratedClassifierCV:
    """The linear SVM at the penalty `c`, its chances calibrated by Platt's sigmoid on
    SVM_FOLDS folds."""
    return CalibratedClassifierCV(
        LinearSVC(C=c, random_state=seed, max_iter=LIBLINEAR_ITERATIONS), cv=SVM_FOLDS)


def _has_no_spread_along_some_direction(spreads: np.ndarray) -> bool:
    """Whether one class's spreads along its design's directions (QDA's `scalings_`) hold one
    within `numpy.linalg.matrix_rank`'s tolerance of the largest: the class's spread isn't of
    full rank."""
    tolerance = spreads.max() * len(spreads) * np.finfo(float).eps
    return bool((spreads <= tolerance).any())


def _classifier_on_design(row: str, model: BaseEstimator, rows: ModelRows,
                          set_name: str) -> FittedModel:
    """A scikit-learn classifier fitted on the stated sample's design without its constant,
    refused when a class has no row in the sample."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = _class_codes_of(rows, positions)
    model.fit(_design_of(rows, predictors, positions, constant=False), target)
    return _sampled_model(row, rows, set_name, model)


def fit_knn(rows: ModelRows, set_name: str) -> FittedModel:
    """kNN (k nearest neighbours) on its own stated sample of its `rows` setting's Training
    rows (KNN_ROWS by default), which it keeps and every prediction searches: the mean of its
    `neighbours` setting's nearest rows' Target (KNN_NEIGHBOURS), or their share of each class.
    It reads each row through the space fitted on that sample
    (`reduction.fit_neighbour_space`): each design column scaled to the same spread, or, where
    `rows.reduce_neighbours` asks for it and the design is wide, its principal components."""
    predictors = rows.predictor_sets[set_name]
    chosen = settings_of(rows, "knn")
    sample, positions = _smaller_sample_of(rows, chosen["rows"])
    count = chosen["neighbours"]
    if rows.target_type in NUMBER_TYPES:
        neighbours = KNeighborsRegressor(n_neighbors=count)
    else:
        neighbours = KNeighborsClassifier(n_neighbors=count)
    columns = _neighbour_columns_of(rows, predictors, positions)
    every_row = np.arange(len(positions))
    space = fit_neighbour_space(columns, every_row, seed=rows.seed,
                                reduce=rows.reduce_neighbours)
    neighbours.fit(space.transform(columns, every_row).to_numpy(), rows.values[positions])
    return replace(_sampled_model("knn", rows, set_name, neighbours, sample=sample),
                   neighbour_space=space)


def _neighbour_columns_of(rows: ModelRows, predictors: list[str], positions: np.ndarray
                          ) -> dict[str, pd.Series]:
    """The Predictors at `positions` as `reduction.fit_neighbour_space` reads them: a measure
    as numbers, a category as a pandas category of its levels."""
    columns = {}
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in rows.levels:
            columns[name] = pd.Series(pd.Categorical.from_codes(values,
                                                                categories=rows.levels[name]))
        else:
            columns[name] = pd.Series(np.asarray(values, dtype=np.float64))
    return columns


def predict_knn(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """kNN's value or chances, each row read through the fit's own space and its distances
    worked out within KNN_WORKING_MEGABYTES at once. A fit version 0.4 saved, which a paired
    difference between runs may open, has no space: its own scaler reads the design it was
    fitted on. No new fit is made that way."""
    if fit.neighbour_space is None:
        design = _design_of(rows, fit.predictors, positions, constant=False)
    else:
        columns = _neighbour_columns_of(rows, fit.predictors, positions)
        design = fit.neighbour_space.transform(columns, np.arange(len(positions))).to_numpy()
    with config_context(working_memory=KNN_WORKING_MEGABYTES):
        return _predicted_by(fit.estimator, rows, design)


def _knn_uses_tree(fit: FittedModel, rows: ModelRows) -> bool:
    """Brute force can break ties differently after a change in batch size, and the scores on
    principal components can round differently."""
    space = fit.neighbour_space
    if space is None or space.kept_components is not None:
        return False
    # The fitted search method is private to scikit-learn. Keep the original batches
    # if the library no longer tells us which search its automatic choice fitted.
    return getattr(fit.estimator, "_fit_method", None) in ("kd_tree", "ball_tree")


def fit_linear_svr(rows: ModelRows, set_name: str) -> FittedModel:
    """The linear SVR (support vector regression) of a number Target, on the stated sample:
    each design column scaled to the same spread, then the straight line that makes least the
    sum of its misses beyond its `epsilon` setting (SVR_EPSILON by default), each counted by
    its size, plus a penalty on its coefficients' size, its `C` setting (SVR_C) weighing the
    misses against the penalty."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    chosen = settings_of(rows, "linear_svr")
    model = make_pipeline(StandardScaler(), _linear_svr(rows.seed, chosen["C"],
                                                        chosen["epsilon"]))
    model.fit(_design_of(rows, predictors, positions, constant=False), rows.values[positions])
    return replace(_sampled_model("linear_svr", rows, set_name, model),
                   convergence=(_liblinear_stop(FINAL_FIT, model[-1]),))


def _linear_svr(seed: int, c: float, epsilon: float) -> LinearSVR:
    """The linear SVR at the penalty `c` and the miss it ignores, `epsilon`."""
    return LinearSVR(C=c, epsilon=epsilon, random_state=seed, max_iter=LIBLINEAR_ITERATIONS)


@dataclass(frozen=True, kw_only=True)
class _KernelColumns:
    """How the approximate kernel SVM makes its kernel columns, each part fitted in turn: the
    design's `design_scaler`, the Nystroem `kernel`, and each kernel column's mean
    (`column_mean`) and spread (`column_spread`) as scikit-learn's scaler measures them."""

    design_scaler: StandardScaler
    kernel: Nystroem
    column_mean: np.ndarray
    column_spread: np.ndarray

    def of(self, design: np.ndarray) -> np.ndarray:
        """The scaled kernel columns of the rows of `design`, scaled where they lie."""
        columns = self.kernel.transform(self.design_scaler.transform(design))
        columns -= self.column_mean
        columns /= self.column_spread
        return columns


@dataclass(frozen=True, kw_only=True)
class _KernelSvm:
    """The approximate kernel SVM: how it makes its kernel `columns`, and the linear SVR or the
    linear SVM (`model`) fitted on them. For classes, `fold_iterations` counts the solver's
    iterations for each calibration fold, in fitting order."""

    columns: _KernelColumns
    model: CalibratedClassifierCV | LinearSVR

    @property
    def fold_iterations(self) -> tuple[int, ...]:
        """Each fitted classifier records its own iteration count. A number has no folds."""
        if isinstance(self.model, LinearSVR):
            return ()
        return tuple(int(fold.estimator.n_iter_) for fold in self.model.calibrated_classifiers_)

    @property
    def kernel_rows(self) -> int:
        """The scaler saw every row of the complete, unweighted design after sampling."""
        return int(self.columns.design_scaler.n_samples_seen_)

    @property
    def kernel_columns(self) -> int:
        """The number actually made, at most one per sampled row."""
        return len(self.columns.kernel.components_)


def kernel_column_cap(sample_rows: int) -> int:
    """The most kernel columns for a Target of classes on `sample_rows` Training rows.

    The smallest calibration fit reads two thirds of the sample, rounded down. Its
    solver can take many iterations with fewer than four rows per kernel column.
    """
    fold_rows = sample_rows * (SVM_FOLDS - 1) // SVM_FOLDS
    return max(KERNEL_COLUMN_FLOOR, fold_rows // 4)


def effective_settings_of(rows: ModelRows, model: str, training_rows: int, *,
                          requested: dict[str, int | float | str] | None = None
                          ) -> dict[str, int | float | str]:
    """The settings a fit of `model` on `training_rows` Training rows really uses: those
    `settings_of` gives, unless the kernel SVM's column cap for a Target of classes narrows
    the draw or the request. Then `rows` and `components` are the counts the fit reads and
    makes. The Model card keeps the requested settings."""
    settings = settings_of(rows, model, requested=requested)
    if model != KERNEL_SVM or rows.target_type not in CHANCE_TYPES:
        return settings
    sample = min(settings["rows"], training_rows)
    cap = kernel_column_cap(sample)
    if cap >= SETTINGS[KERNEL_SVM]["components"].high and settings["components"] <= cap:
        return settings
    return settings | {"rows": sample, "components": min(settings["components"], cap, sample)}


def fit_approximate_kernel_svm(rows: ModelRows, set_name: str) -> FittedModel:
    """The approximate kernel SVM on its own stated sample of its `rows` setting's Training
    rows (KERNEL_ROWS by default): its scaled kernel columns (`_kernel_columns_fitted_on`, at
    its `components` and `gamma` settings) fed to the linear SVR for a number Target or to the
    linear SVM for classes. Only the latter limits `components` by `kernel_column_cap`."""
    predictors = rows.predictor_sets[set_name]
    chosen = settings_of(rows, KERNEL_SVM)
    sample, positions = _smaller_sample_of(rows, chosen["rows"])
    components = effective_settings_of(rows, KERNEL_SVM, sample.size)["components"]
    if rows.target_type in NUMBER_TYPES:
        target = rows.values[positions]
        model = _linear_svr(rows.seed, SVR_C, SVR_EPSILON)
    else:
        target = _class_codes_of(rows, positions)
        model = _calibrated_linear_svm(rows.seed, SVM_C)
    kernel, columns = _kernel_columns_fitted_on(
        _design_of(rows, predictors, positions, constant=False), rows.seed,
        components, chosen["gamma"])
    model.fit(columns, target)
    fitted = _KernelSvm(columns=kernel, model=model)
    stops = ((_liblinear_stop(FINAL_FIT, model),) if isinstance(model, LinearSVR)
             else _calibration_stops(model))
    return replace(_sampled_model(KERNEL_SVM, rows, set_name, fitted, sample=sample),
                   convergence=stops)


def _kernel_columns_fitted_on(design: np.ndarray, seed: int, components: int,
                              gamma: float | str) -> tuple[_KernelColumns, np.ndarray]:
    """How to make the kernel columns, fitted on `design`, and its rows' scaled kernel columns:
    each design column scaled to the same spread, then `components` columns approximating
    the RBF kernel, each row's likeness to that many rows picked from `design` (Nystroem's
    method), its width `gamma`, a number, or "scale" for 1 over the product of the design
    columns' count and their variance, and these columns scaled as well.
    The kernel columns, the rows by `components`, are the most the model holds: they are
    made KERNEL_CHUNK_ROWS rows at a time, their spread measured KERNEL_SCALE_COLUMNS columns
    at a time, and scaled where they lie."""
    design_scaler = StandardScaler().fit(design)
    scaled = design_scaler.transform(design)
    if gamma == "scale":
        gamma = 1.0 / (scaled.shape[1] * scaled.var())
    kernel = Nystroem(kernel="rbf", gamma=gamma, n_components=components,
                      random_state=seed).fit(scaled)
    columns = np.empty((len(scaled), kernel.components_.shape[0]))
    for start in range(0, len(scaled), KERNEL_CHUNK_ROWS):
        columns[start:start + KERNEL_CHUNK_ROWS] = kernel.transform(
            scaled[start:start + KERNEL_CHUNK_ROWS])
    column_mean, column_spread = _column_spreads_of(columns)
    columns -= column_mean
    columns /= column_spread
    return _KernelColumns(design_scaler=design_scaler, kernel=kernel, column_mean=column_mean,
                          column_spread=column_spread), columns


def _column_spreads_of(columns: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each column's mean and spread, as scikit-learn's scaler measures them, measured on
    blocks of at least KERNEL_SCALE_COLUMNS columns, so the scaler's working copy is a block's,
    not every column's."""
    width = columns.shape[1]
    edges = np.linspace(0, width, max(1, width // KERNEL_SCALE_COLUMNS) + 1).astype(int)
    scalers = [StandardScaler().fit(columns[:, low:high])
               for low, high in zip(edges[:-1], edges[1:], strict=True)]
    return (np.concatenate([scaler.mean_ for scaler in scalers]),
            np.concatenate([scaler.scale_ for scaler in scalers]))


def predict_approximate_kernel_svm(fit: FittedModel, rows: ModelRows,
                                   positions: np.ndarray) -> np.ndarray:
    """The approximate kernel SVM's value or chances, its kernel columns made KERNEL_CHUNK_ROWS
    rows at a time."""
    parts = fit.estimator
    predicted = []
    for start in range(0, len(positions), KERNEL_CHUNK_ROWS):
        design = _design_of(rows, fit.predictors, positions[start:start + KERNEL_CHUNK_ROWS],
                            constant=False)
        predicted.append(_predicted_by(parts.model, rows, parts.columns.of(design)))
    return np.concatenate(predicted)


# --- The out models ---------------------------------------------------------------------------


def fit_kernel_svm(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused, with why and what to run instead."""
    _refuse_out_row("kernel_svm")


def fit_uncapped_random_forest(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused, with why and what to run instead."""
    _refuse_out_row("uncapped_random_forest")


def fit_hierarchical_clustering(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused, with why and what to run instead."""
    _refuse_out_row("hierarchical_clustering")


def fit_deep_learning(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused, with why and what to run instead."""
    _refuse_out_row("deep_learning")


def fit_bayesian_network(rows: ModelRows, set_name: str) -> FittedModel:
    """The graph's fitted regression for this Target, presented as a Model library row."""
    fit = rows.graph_regression
    if fit is None:
        refuse("The Bayesian network needs a drawn Causal graph with a fit for this Target.")
    return replace(fit, name=model_name_of(BAYESIAN_NETWORK_ROW, set_name),
                   row=BAYESIAN_NETWORK_ROW, predictor_set=set_name, estimator=fit)


def predict_bayesian_network(fit: FittedModel, rows: ModelRows,
                             positions: np.ndarray) -> np.ndarray:
    """Predict this Target from its own regression on the graph's parent columns."""
    regression = fit.estimator
    return model_row(regression.row).predict(regression, rows.graph_rows or rows, positions)


def fit_energy_based_models(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused by a direct fit call."""
    _refuse_out_row("energy_based_models")


def fit_hidden_markov_models(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused by a direct fit call."""
    _refuse_out_row("hidden_markov_models")


def fit_markov_random_fields(rows: ModelRows, set_name: str) -> NoReturn:
    """Out: refused by a direct fit call."""
    _refuse_out_row("markov_random_fields")


def predict_out_row(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> NoReturn:
    """Out: an out model is never fitted, so this only refuses."""
    _refuse_out_row(fit.row)


def _refuse_out_row(name: str) -> NoReturn:
    """Refuse to run the out row `name`, saying why it is out and what to run instead."""
    row = model_row(name)
    refuse(f"{row.title} is out of the suite and can't be run: {row.out_reason} (its "
           f"Statistics guide entry says more). Run instead: {row.alternative}")


# --- Scores -----------------------------------------------------------------------------------


def validation_scores_of(fits: list[FittedModel], rows: ModelRows, seed: int, *,
                         keep_ranking_draws: bool = False) -> ModelScores:
    """Each model scored on the complete rows of the Validation part, which models are
    judged on, the baseline among them: a Segment's error measures over every Validation row
    (`segments.error_measures_of`) and the skill against the baseline, each with an interval
    at the rows' confidence level resampling whole Units, seeded by `seed`.

    Where `rows.weights` holds the Split's stratum weights, every score is weighted by them,
    the error measures, the skill, the share at or below a quantile model and the calibration
    curves alike, and each resample keeps its rows' weights: a score over a part whose floors
    over-drew a small stratum then estimates the real mix, not the part's. Without weights,
    every row counts once. `keep_ranking_draws` retains each model's ranking keys on these same
    resamples for the winning model checks."""
    return _scores_of(fits, rows, VALIDATION, seed, keep_ranking_draws=keep_ranking_draws)


def confirmation_scores_of(fits: list[FittedModel], chosen: list[str], rows: ModelRows,
                           seed: int, *, keep_ranking_draws: bool = False) -> ModelScores:
    """The `chosen` models, by name (the best overall and the best in each Segment, from
    `segments.best_models_of`), scored together, once, on the complete rows of the
    Confirmation part, with the baseline for their skill. The one function that reads the
    Confirmation part: a model is never praised on the data it was chosen on. Each call is
    one opening of the Confirmation part, which the runner counts for the Report when the
    confirmation step runs. Scores are weighted by `rows.weights` where given, as
    `validation_scores_of`'s are. `keep_ranking_draws` retains each model's ranking keys
    on these same resamples for the winning model checks."""
    by_name = {fit.name: fit for fit in fits}
    for name in chosen:
        if name not in by_name:
            refuse(f"The model {name!r} wasn't fitted, so it can't be confirmed. Confirm one "
                   f"of the models fitted: {', '.join(by_name)}.")
    scored = [_baseline_in(fits)]
    for name in chosen:
        if by_name[name] not in scored:
            scored.append(by_name[name])
    return _scores_of(scored, rows, CONFIRMATION, seed, keep_ranking_draws=keep_ranking_draws)


def search_gain_of(scores: ModelScores, winner: str, plain: str,
                   target_type: str) -> tuple[float, tuple[float, float]]:
    """How much better the search's `winner` scores than the `plain` fit on the part
    `scores` were scored on, by the leading ranking measure, larger better (the plain fit's
    median error less the winner's; the winner's AUC less the plain fit's), with its interval
    at the scores' level. Both models were scored together on the same Unit resamples, with
    their ranking keys kept (`keep_ranking_draws`), so the interval is of each resample's
    paired difference, narrower than the two intervals side by side. A Target of several
    classes has no single leading measure on the leaderboards, so it has no gain here."""
    if target_type not in (*NUMBER_TYPES, "boolean"):
        refuse(f"The search's gain is measured for a number or yes/no Target, and "
               f"{target_type} is neither.")
    yes_no = target_type == "boolean"
    leading = ranking_measures_of(yes_no)[0]
    table = scores.table.set_index("model")
    if yes_no:
        gain = table.at[winner, leading] - table.at[plain, leading]
    else:
        gain = table.at[plain, leading] - table.at[winner, leading]
    # A ranking key is smaller-better, so the plain fit's less the winner's is the gain.
    paired = scores.ranking_draws[plain][:, 0] - scores.ranking_draws[winner][:, 0]
    return float(gain), percentile_interval_of(paired, scores.level)


def _baseline_in(fits: list[FittedModel]) -> FittedModel:
    """The baseline among `fits`, refused when there is none to measure skill against."""
    for fit in fits:
        if fit.row == "baseline":
            return fit
    refuse("The models scored hold no baseline, and every model's skill is measured against "
           "it. Score them with the baseline fitted beside them.")


@dataclass(frozen=True, kw_only=True)
class ScoreRefusal:
    """Why a fit has no Validation score, saved in place of its score."""

    reason: str


class SkippedFitWarning(UserWarning):
    """A skipped candidate's explanation, for the search's path in the Report."""


def scoring_note(refusal: str) -> str:
    """The reason in a skipped fit's warning, when scoring supplied one."""
    if not refusal:
        return ""
    return f" {refusal}"


def chance_refusal_of(target_type: str, predicted: np.ndarray) -> ScoreRefusal | None:
    """One missing chance, for any class, leaves the fit out of the comparison."""
    if target_type in CHANCE_TYPES and not np.isfinite(predicted).all():
        return ScoreRefusal(reason="A predicted chance is missing on at least one Validation "
                            "row, so this fit can't be scored.")
    return None


def _scores_of(fits: list[FittedModel], rows: ModelRows, part: int, seed: int, *,
               keep_ranking_draws: bool) -> ModelScores:
    """`fits` scored on the complete rows of one part of the Split."""
    positions = np.flatnonzero(rows.part == part)
    if len(positions) == 0:
        refuse(f"The {PARTS[part]} part has no complete row to score the models on.")
    actual = rows.values[positions]
    units = rows.units[positions] if rows.units is not None else positions
    weights = rows.weights[positions] if rows.weights is not None else None
    baseline_fit = _baseline_in(fits)
    baseline = predictions_of(baseline_fit, rows, positions)
    unit_count = len(np.unique(units))
    table = []
    predictions = {}
    refusals = {}
    calibration, confusion = {}, {}
    percentiles, bins = [], []
    ranking_batches: dict[str, list[np.ndarray]] = {}
    for fit in fits:
        predicted = baseline if fit is baseline_fit else predictions_of(fit, rows, positions)
        if part == VALIDATION:
            refusal = chance_refusal_of(rows.target_type, predicted)
            if refusal is not None:
                refusals[fit.name] = refusal.reason
                continue
        predictions[fit.name] = predicted
        observe = None
        if keep_ranking_draws:
            observe = partial(_append_ranking_draws, ranking_batches.setdefault(fit.name, []),
                              rows.target_type)
        for measured in _measured_rows_of(fit, rows, (actual, predicted, baseline), units,
                                          seed, weights, observe=observe):
            table.append({"model": fit.name, "row": fit.row, "predictor_set": fit.predictor_set,
                          "class": measured.pop("class"), "rows": len(positions),
                          "units": unit_count} | measured)
        if rows.target_type in NUMBER_TYPES:
            found_percentiles, found_bins = error_distribution_of(fit.name, actual - predicted,
                                                                  weights)
            percentiles.append(found_percentiles)
            bins.append(found_bins)
            continue
        _add_class_details(rows, fit.name, (actual, predicted, baseline), weights,
                           calibration, confusion)
    error_bins = (pd.concat(bins, ignore_index=True) if bins
                  else pd.DataFrame(columns=ERROR_BIN_COLUMNS))
    ranking_draws = {name: np.concatenate(batches) if batches else np.empty((0, 2))
                     for name, batches in ranking_batches.items()}
    return ModelScores(part=PARTS[part], table=pd.DataFrame(table), positions=positions,
                       refusals=refusals,
                       predictions=predictions, calibration=calibration, confusion=confusion,
                       error_percentiles=pd.DataFrame(percentiles,
                                                      columns=ERROR_PERCENTILE_COLUMNS),
                       error_bins=error_bins, ranking_draws=ranking_draws, level=rows.level)


def _add_class_details(rows: ModelRows, model: str,
                       scored: tuple[np.ndarray, np.ndarray, np.ndarray],
                       weights: np.ndarray | None, calibration: dict[str, pd.DataFrame],
                       confusion: dict[str, pd.DataFrame]) -> None:
    """Record one scored model's calibration curves and confusion matrix."""
    actual, predicted, baseline = scored
    for class_name, actual_here, predicted_here, _ in _scored_columns_of(
            rows, actual, predicted, baseline):
        calibration[_curve_name(model, class_name)] = calibration_curve_of(
            actual_here, predicted_here, weights)
    confusion[model] = confusion_matrix_of(
        actual.astype(np.int64), predicted_classes_of(predicted, rows.target_type),
        _class_names_of(rows))


def ranking_keys_of(measured: dict[str, np.ndarray], target_type: str) -> np.ndarray:
    """Smaller-is-better ranking keys for a batch of scored draws.

    Number and yes/no keys follow the leaderboards. A whole Target of classes uses log loss,
    since its existing leaderboards rank one class against the rest.
    """
    yes_no = target_type == "boolean"
    if target_type in NUMBER_TYPES or yes_no:
        leading, breaker = ranking_measures_of(yes_no)
        return np.column_stack(ranking_values_of(measured[leading], measured[breaker],
                                                 yes_no=yes_no))
    loss = measured["log_loss"]
    return np.column_stack((loss, np.zeros_like(loss)))


def _append_ranking_draws(batches: list[np.ndarray], target_type: str,
                          measured: dict[str, np.ndarray]) -> None:
    """Keep only the ranking keys from the batch already used for scoring."""
    batches.append(ranking_keys_of(measured, target_type))


def prediction_ranking_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                          target_type: str, weights: np.ndarray | None
                          ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """Rebuild the scoring measures needed for ranking an older checkpoint."""
    if target_type in NUMBER_TYPES:
        return error_statistics_of(actual, predicted, units, weights=weights)
    chances = _chances_of(predicted, target_type)
    code = int(target_type == "boolean")
    return class_statistics_of(actual.astype(np.int64), chances,
                               predicted_classes_of(predicted, target_type), code,
                               chances[:, code], units, weights=weights)


@dataclass(frozen=True, kw_only=True)
class FeatureValidation:
    """The single unbinned fit and Validation data shared by its feature comparisons."""

    model: ModelRow
    positions: np.ndarray
    actual: np.ndarray
    units: np.ndarray
    weights: np.ndarray | None
    plain: Callable[[np.ndarray], np.ndarray]
    point: np.ndarray


def _feature_keys_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                     target_type: str, weights: np.ndarray | None
                     ) -> Callable[[np.ndarray], np.ndarray]:
    """A feature check's smaller-is-better keys of one fit for a batch of Unit draws. A number
    Target's is the mean absolute error, not the leaderboards' median one: a median reads only
    the misses near the middle, and misses most curves that a paired mean finds. Other
    Targets take the leaderboards' keys (`ranking_keys_of`)."""
    if target_type not in NUMBER_TYPES:
        statistics = prediction_ranking_of(actual, predicted, units, target_type, weights)

        def leaderboard_keys_of(draws: np.ndarray) -> np.ndarray:
            keys = ranking_keys_of(statistics(draws), target_type)
            # Several classes have the log loss alone: their second key is always 0.
            return keys if target_type == "boolean" else keys[:, :1]

        return leaderboard_keys_of
    unit_codes = unit_codes_of(units)
    row_weights = np.ones(len(actual)) if weights is None else weights
    unit_misses = np.bincount(unit_codes, weights=np.abs(actual - predicted) * row_weights)
    unit_weights = np.bincount(unit_codes, weights=row_weights)

    def keys_of(draws: np.ndarray) -> np.ndarray:
        return (draws @ unit_misses / (draws @ unit_weights))[:, None]

    return keys_of


def feature_validation_of(original: ModelRows, model: str, units: np.ndarray
                          ) -> FeatureValidation:
    """Fit the unbinned model once, and keep its ranking on the Validation rows. Refused, with
    the reason, where there are none or the fit fails."""
    positions = np.flatnonzero(original.part == VALIDATION)
    if not len(positions):
        refuse("No Validation row can be scored.")
    row = model_row(model)
    plain_fit, messages = fit_with_warnings(row, original, "full",
                                            purpose=fit_numbers.FEATURE_CHECK)
    if plain_fit is None:
        refuse(" ".join(messages))
    actual = original.values[positions]
    held_units = units[positions]
    weights = None if original.weights is None else original.weights[positions]
    plain = _feature_keys_of(
        actual, predictions_of(plain_fit, original, positions), held_units,
        original.target_type, weights)
    once = np.ones((1, len(np.unique(held_units))), dtype=np.int32)
    point = plain(once)[0]
    return FeatureValidation(model=row, positions=positions, actual=actual, units=held_units,
                             weights=weights, plain=plain, point=point)


def compare_feature_on_validation(
        original: FeatureValidation, candidate: ModelRows, feature: str, *, gain_level: float
        ) -> tuple[np.ndarray, np.ndarray, tuple[float, float], tuple[float, float]]:
    """Compare fits on the same Validation rows and whole-Unit draws, without and with the
    `feature` that `candidate` adds, named in words. Refused, with the reason, where the fit
    with it fails.

    A smaller ranking key and a positive paired improvement favor the candidate. The
    improvement's interval is at `gain_level`, higher than the run's where many features are
    tried: the normal one, from the spread of the improvement over the draws, since a level
    that high would need far more draws for its percentiles.
    """
    positions = original.positions
    if not np.array_equal(positions, np.flatnonzero(candidate.part == VALIDATION)):
        refuse("The feature changes which Validation rows can be scored.")
    changed_fit, messages = fit_with_warnings(original.model, candidate, "full",
                                              purpose=fit_numbers.feature_check_of(feature))
    if changed_fit is None:
        refuse(" ".join(messages))
    changed = _feature_keys_of(
        original.actual, predictions_of(changed_fit, candidate, positions), original.units,
        candidate.target_type, original.weights)

    once = np.ones((1, len(np.unique(original.units))), dtype=np.int32)
    plain_key = original.point
    changed_key = changed(once)[0]
    if candidate.target_type in NUMBER_TYPES:
        scale = float(np.max(np.abs(original.actual)))
        tolerance = MISS_ROUNDING * scale
        same = np.abs(changed_key - plain_key) <= tolerance
        changed_key[same] = plain_key[same]
    if tuple(changed_key) >= tuple(plain_key):
        return plain_key, changed_key, (math.nan, math.nan), (math.nan, math.nan)

    def measures(draws: np.ndarray) -> dict[str, np.ndarray]:
        score = changed(draws)[:, 0]
        # A draw where every row is of one class ranks neither fit, so it has no gain.
        with np.errstate(invalid="ignore"):
            return {"score": score, "gain": original.plain(draws)[:, 0] - score}

    gains = []

    def keep_gains(measured: dict[str, np.ndarray]) -> None:
        gains.append(measured["gain"])

    estimates = estimates_with_unit_intervals_of(
        measures, original.units, candidate.seed, candidate.level,
        observe=keep_gains)
    _, score_low, score_high = estimates["score"]
    gain = float(plain_key[0] - changed_key[0])
    reach = math.nan
    if gains:
        reach = normal_reach_of(gain_level) * float(np.std(np.concatenate(gains), ddof=1))
    return plain_key, changed_key, (score_low, score_high), (gain - reach, gain + reach)


def _scored_columns_of(rows: ModelRows, actual: np.ndarray, predicted: np.ndarray,
                       baseline: np.ndarray) -> list[tuple[str, np.ndarray, np.ndarray,
                                                           np.ndarray]]:
    """What a calibration curve is drawn for, as (class, actual, predicted, baseline): the
    whole Target once, or for a Target of several classes each class against the rest, as a
    yes/no Target."""
    if rows.target_type not in CLASS_TYPES:
        return [("", actual, predicted, baseline)]
    return [(name, (actual == code).astype(np.float64), predicted[:, code], baseline[:, code])
            for code, name in enumerate(rows.classes)]


def _curve_name(model: str, class_name: str) -> str:
    """A calibration curve's name: the model's, and the class's when there are several."""
    if class_name == "":
        return model
    return f"{model}: {class_name}"


def _class_names_of(rows: ModelRows) -> list[str]:
    """The Target's classes as a confusion matrix names them: each class, or "no" and "yes"
    for a yes/no Target."""
    if rows.target_type == "boolean":
        return ["no", "yes"]
    return list(rows.classes)


def _measured_rows_of(fit: FittedModel, rows: ModelRows,
                      scored: tuple[np.ndarray, np.ndarray, np.ndarray], units: np.ndarray,
                      seed: int, weights: np.ndarray | None, *,
                      observe: Callable[[dict[str, np.ndarray]], None] | None
                      ) -> list[dict[str, object]]:
    """One model's measures over `scored`, its rows' (actual, predicted, baseline), each with
    its interval at the rows' confidence level resampling whole Units, every measure of a row
    measured on the same resamples, weighted by `weights` where given: one row for a number or a
    yes/no Target, and one per class for a Target of several classes, each with its `class` (""
    for the whole Target)."""
    actual, predicted, baseline = scored
    if rows.target_type in NUMBER_TYPES:
        statistics = number_statistics_of(
            actual, predicted, baseline, units, weights=weights,
            quantile_row=fit.row in QUANTILE_ROWS)
        measures = estimates_with_unit_intervals_of(statistics, units, seed, rows.level,
                                                    observe=observe)
        return [{"class": ""} | _measure_columns_of(measures)]
    codes = actual.astype(np.int64)
    chances = _chances_of(predicted, rows.target_type)
    baselines = _chances_of(baseline, rows.target_type)
    predicted_classes = predicted_classes_of(predicted, rows.target_type)
    scored_classes = [(1, "")]
    if rows.target_type in CLASS_TYPES:
        scored_classes = list(enumerate(rows.classes))
    measured = []
    for code, class_name in scored_classes:
        statistics = class_statistics_of(codes, chances, predicted_classes, code,
                                         baselines[:, code], units, weights=weights)
        measures = estimates_with_unit_intervals_of(statistics, units, seed, rows.level,
                                                    observe=observe)
        measured.append({"class": class_name} | _measure_columns_of(measures))
        # The log loss ranks the whole Target, so the first class already measured it.
        observe = None
    return measured


def _measure_columns_of(measures: dict[str, tuple[float, float, float]]) -> dict[str, float]:
    """Each measure's (estimate, low, high) as the scores table's three columns:
    `<measure>`, `<measure>_low` and `<measure>_high`."""
    flat = {}
    for name, (estimate, low, high) in measures.items():
        flat |= {name: estimate, f"{name}_low": low, f"{name}_high": high}
    return flat


def _chances_of(predicted: np.ndarray, target_type: str) -> np.ndarray:
    """Each row's chance of each class, one column per class: a yes/no model's chance of a
    yes as the two columns no and yes, a model of several classes' as they are."""
    if target_type == "boolean":
        return np.column_stack([1 - predicted, predicted])
    return predicted


def predicted_classes_of(predicted: np.ndarray, target_type: str) -> np.ndarray:
    """Each row's predicted class, as its code: the most likely class, which for a yes/no
    Target is yes (1) where its chance of a yes is `YES_AT` or more. Choosing the line from
    what each kind of miss costs isn't done here."""
    if target_type == "boolean":
        return (predicted >= YES_AT).astype(np.int64)
    return np.argmax(predicted, axis=1)


def _unit_sums_of(columns: list[np.ndarray], units: np.ndarray,
                  weights: np.ndarray | None) -> np.ndarray:
    """Each Unit's sum of each of `columns`, each row times its weight where `weights` are
    given: one row per Unit (numbered as `intervals.unit_codes_of` numbers them) and one
    column per column. A Unit resample's sums are its Unit counts times these."""
    unit_codes = unit_codes_of(units)
    unit_count = int(unit_codes.max()) + 1
    sums = []
    for column in columns:
        weighted = np.asarray(column, dtype=np.float64)
        if weights is not None:
            weighted = weighted * weights
        sums.append(np.bincount(unit_codes, weights=weighted, minlength=unit_count))
    return np.column_stack(sums)


def number_statistics_of(actual: np.ndarray, predicted: np.ndarray, baseline: np.ndarray,
                         units: np.ndarray, *, weights: np.ndarray | None,
                         quantile_row: bool) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """A number Target's measures as one function of a batch of Unit resamples' counts
    (`intervals.unit_resampled_intervals_of`), every measure on every resample at once, each
    row weighted by `weights` where given: a Segment's error measures
    (`segments.error_statistics_of`), led by the median and 90th-percentile miss; then
    `skill_against_baseline`, 1 less the summed misses over the baseline's;
    `mean_absolute_error`; `root_mean_squared_error`, the square root of the mean squared
    miss; `r_squared`, 1 less the summed squared misses over the summed squared distances of
    the actual values from their mean; and `share_at_or_below`, the share of rows at or below
    the prediction, for a quantile model (`quantile_row`) and NaN for any other."""
    error_measures = error_statistics_of(actual, predicted, units, weights=weights)
    misses = actual - predicted
    # R² reads distances from the mean, which a shift leaves as they are; centred first, the
    # sums of squares keep their digits.
    centred = actual - actual.mean()
    unit_sums = _unit_sums_of(
        [np.ones(len(actual)), np.abs(misses), np.square(misses), centred, np.square(centred),
         np.abs(actual - baseline), actual <= predicted], units, weights)

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        rows, absolute, squared, total, total_squares, baseline_absolute, at_or_below = (
            unit_counts @ unit_sums).T
        spread = total_squares - total ** 2 / rows
        share = np.full(len(rows), math.nan)
        if quantile_row:
            share = at_or_below / rows
        with np.errstate(invalid="ignore", divide="ignore"):
            r_squared = 1 - squared / spread
        return error_measures(unit_counts) | {
            "skill_against_baseline": _skill_of(absolute, baseline_absolute),
            "mean_absolute_error": absolute / rows,
            "root_mean_squared_error": np.sqrt(squared / rows),
            "r_squared": np.where(spread <= 0, math.nan, r_squared),
            "share_at_or_below": share}

    return statistics


def _skill_of(misses: np.ndarray, baseline_misses: np.ndarray) -> np.ndarray:
    """1 less the summed `misses` over the baseline's, on each resample: NaN where the
    baseline misses nothing, and exactly 0 where only rounding parts the two."""
    with np.errstate(invalid="ignore", divide="ignore"):
        skill = 1 - misses / baseline_misses
    return np.where(baseline_misses == 0, math.nan, zero_where_rounding(skill))


def zero_where_rounding(values: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """`values`, exactly 0 where one is only rounding beside `scale`, such as the baseline's
    skill against itself."""
    return np.where(np.abs(values) < ROUNDING * scale, 0.0, values)


def importances_without_rounding(importances: pd.DataFrame) -> pd.DataFrame:
    """The table of permutation `importances`, each fall and interval end 0 where it is only
    rounding beside the model's largest fall (or 1, where that is larger): the score didn't
    move, as when the model never uses the Predictor."""
    scale = max(1.0, importances["importance"].abs().max())
    return importances.assign(**{
        measure: zero_where_rounding(importances[measure].to_numpy(dtype=float), scale)
        for measure in ("importance", "interval_low", "interval_high")})


def class_statistics_of(codes: np.ndarray, chances: np.ndarray, predicted_classes: np.ndarray,
                        code: int, baseline: np.ndarray, units: np.ndarray, *,
                        weights: np.ndarray | None
                        ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """A Target of classes' measures for the class `code`, as one function of a batch of Unit
    resamples' counts (`intervals.unit_resampled_intervals_of`), every measure on every
    resample at once, each row weighted by `weights` where given. `codes` are each row's
    actual class, `chances` each row's chance of each class (one column per class),
    `predicted_classes` each row's predicted class (`predicted_classes_of`), and `baseline`
    the baseline's chance of the class `code`.

    The class against the rest, as a yes/no: a Segment's error measures
    (`segments.error_statistics_of`: AUC, calibration, large-miss share) and
    `skill_against_baseline`, the Brier skill score. The class's `precision` (the share of
    rows predicted as it that are it), `recall` (the share of rows of it predicted as it)
    and `f1` (their harmonic mean), NaN where nothing is predicted as it or nothing is it.
    The model's own over every class, the same for each class: `accuracy`, the share
    predicted right; `balanced_accuracy`, the mean of each class's recall over the classes
    present; and `log_loss`, minus the mean of the log of each row's chance of its actual
    class, each chance held `LOG_LOSS_EPSILON` from 0 and 1."""
    is_class = (codes == code).astype(np.float64)
    error_measures = error_statistics_of(is_class, chances[:, code], units, yes_no=True,
                                 weights=weights)
    classes = chances.shape[1]
    is_right = predicted_classes == codes
    columns = [np.ones(len(codes)), is_right, _log_losses_of(chances, codes),
               (predicted_classes == code) & (codes == code), predicted_classes == code,
               is_class,
               np.square(is_class - chances[:, code]), np.square(is_class - baseline)]
    columns += [codes == level for level in range(classes)]
    columns += [is_right & (codes == level) for level in range(classes)]
    unit_sums = _unit_sums_of(columns, units, weights)

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        sums = unit_counts @ unit_sums
        rows, right, loss, hits, predicted_as, actually, misses, baseline_misses = (
            sums[:, :8].T)
        in_class = sums[:, 8:8 + classes]
        present = in_class > 0
        recalls = sums[:, 8 + classes:] / np.where(present, in_class, 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            measures = {"precision": hits / predicted_as, "recall": hits / actually,
                        "f1": 2 * hits / (predicted_as + actually),
                        "skill_against_baseline": _skill_of(misses, baseline_misses)}
        return error_measures(unit_counts) | measures | {
            "accuracy": right / rows,
            "balanced_accuracy": (recalls * present).sum(axis=1) / present.sum(axis=1),
            "log_loss": loss / rows}

    return statistics


def confusion_matrix_of(codes: np.ndarray, predicted_classes: np.ndarray,
                        classes: list[str]) -> pd.DataFrame:
    """A confusion matrix: one row per actual class (`actual`, from `codes`), with its `rows`,
    the rows of it predicted as each class (`predicted <class>`, from `predicted_classes`),
    and each of those as a share of the row (`share predicted <class>`), so a row's shares
    sum to 1 and its share predicted as itself is the class's recall. Counts rows as they
    are, unweighted."""
    counts = np.zeros((len(classes), len(classes)), dtype=np.int64)
    np.add.at(counts, (codes, predicted_classes), 1)
    totals = counts.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        shares = counts / totals[:, np.newaxis]
    table = {"actual": classes, "rows": totals}
    table |= {f"predicted {name}": counts[:, column] for column, name in enumerate(classes)}
    table |= {f"share predicted {name}": shares[:, column]
              for column, name in enumerate(classes)}
    return pd.DataFrame(table)


def error_distribution_of(model: str, errors: np.ndarray,
                          weights: np.ndarray | None) -> tuple[dict[str, object], pd.DataFrame]:
    """The distribution of a number Target's errors, each actual less predicted, for the
    model `model`: its row of the percentiles table (its rows, then the 5th, 25th, 50th, 75th
    and 95th percentiles, weighted by `weights` where given, as every overall score is) and
    its histogram's bins (`cache.histogram_of`, the Freedman–Diaconis rule's, counting rows
    as they are), one row per bin. A median above 0 says the model predicts too low."""
    if weights is None:
        found = exact_quantiles(errors, list(ERROR_PERCENTILES))
    else:
        found = weighted_quantiles_of(errors, weights, list(ERROR_PERCENTILES))
    percentiles = dict(zip(ERROR_PERCENTILE_COLUMNS, [model, len(errors), *found],
                           strict=True))
    histogram = histogram_of(errors)
    bins = pd.DataFrame({"model": model, "bin start": histogram.edges[:-1],
                         "bin end": histogram.edges[1:], "rows": histogram.counts,
                         "bins": histogram.rule}, columns=ERROR_BIN_COLUMNS)
    return percentiles, bins


def _weighted_mean_of(values: np.ndarray, weights: np.ndarray | None) -> float:
    """The mean of `values`, each row counting as its weight where `weights` are given."""
    if weights is None:
        return float(values.mean())
    return float(np.average(values, weights=weights))


def calibration_curve_of(actual: np.ndarray, chance: np.ndarray,
                         weights: np.ndarray | None = None) -> pd.DataFrame:
    """A calibration curve: the rows cut into CALIBRATION_BINS bins of about equal rows by
    their predicted chance of yes, rows with the same chance always in one bin, so tied
    chances can leave fewer bins; and in each its rows, its lowest and highest chance, the mean
    chance (`predicted_share`) and the share that were yes (`actual_share`). A model whose
    chances can be read as they stand has the two shares close in every bin. With `weights`,
    such as the Split's stratum weights, both shares are weighted means, so each bin's
    shares are the real mix's; the bins still count rows as they are."""
    order = np.argsort(chance, kind="stable")
    _, firsts, counts = np.unique(chance[order], return_index=True, return_counts=True)
    # Tied rows all go to the bin their middle row falls in.
    sizes = [len(tenth) for tenth in np.array_split(order, CALIBRATION_BINS)]
    bin_of_place = np.repeat(np.arange(CALIBRATION_BINS), sizes)
    bin_of_row = np.repeat(bin_of_place[firsts + (counts - 1) // 2], counts)
    ends = np.flatnonzero(np.diff(bin_of_row)) + 1
    table = []
    for number, in_bin in enumerate(np.split(order, ends), start=1):
        if len(in_bin) == 0:
            continue
        in_bin_weights = None
        if weights is not None:
            in_bin_weights = weights[in_bin]
        table.append({"bin": number, "rows": len(in_bin),
                      "chance_low": float(chance[in_bin].min()),
                      "chance_high": float(chance[in_bin].max()),
                      "predicted_share": _weighted_mean_of(chance[in_bin], in_bin_weights),
                      "actual_share": _weighted_mean_of(actual[in_bin], in_bin_weights)})
    return pd.DataFrame(table, columns=["bin", "rows", "chance_low", "chance_high",
                                        "predicted_share", "actual_share"])


# --- A time-to-event Target's models --------------------------------------------------------

# The most Newton steps statsmodels' PHReg takes fitting cox: its own default. The tests'
# planted data converged within 6.
COX_ITERATIONS = 100
# The models' scores of a time-to-event Target, and their calibration at each horizon.
TIME_TO_EVENT_SCORE_COLUMNS = ("row", "model", "predictor_set", "rows", "events", "harrell_c",
                               "harrell_c_low", "harrell_c_high")
HORIZON_CALIBRATION_COLUMNS = ("model", "horizon", "predicted", "observed", "lower", "upper")


@dataclass(frozen=True, kw_only=True)
class CoxCategory:
    """How cox reads one category Predictor, fixed on the Training rows: a missing value is
    its own level (MISSING_LEVEL), the levels it keeps are `kept`, and every other level is
    read as `other`, the name the levels `pooled` on Training share, as the other models pool
    them; its `first` level has no term of its own."""

    kept: list[str]
    pooled: list[str]
    other: str
    first: str

    def levels_of(self, column: pd.Series) -> np.ndarray:
        """Each row's level of `column`, as cox's terms read it."""
        levels = column.astype("object").where(column.notna(), MISSING_LEVEL).astype(str)
        return levels.where(levels.isin(self.kept), self.other).to_numpy()


@dataclass(frozen=True, kw_only=True)
class CoxTerms:
    """The terms cox reads from its Predictors `names`, fixed on the Training rows: a number
    as it is, NaN where missing; a category, one of `categories`, by its levels after its
    first. `terms` are (Predictor, level) pairs, the level "" for a number, and `centres`
    each term's mean over the Training Units (a category level's, the share of them at that
    level), which it is centred on, so a Unit's risk is read against the reference Unit's,
    at every centre (`CoxModel`)."""

    names: list[str]
    categories: dict[str, CoxCategory]
    terms: list[tuple[str, str]]
    centres: np.ndarray

    def design_of(self, columns: Mapping[str, pd.Series]) -> np.ndarray:
        """Each row's centred terms, one column per term, from `columns`."""
        read = {}
        for name in self.names:
            if name in self.categories:
                read[name] = self.categories[name].levels_of(columns[name])
            else:
                read[name] = pd.to_numeric(columns[name], errors="coerce").to_numpy(dtype=float)
        values = []
        for name, level in self.terms:
            if name in self.categories:
                values.append((read[name] == level).astype(float))
            else:
                values.append(read[name])
        rows = len(columns[self.names[0]]) if self.names else 0
        design = np.column_stack(values) if values else np.zeros((rows, 0))
        return design - self.centres


def cox_pooled_levels_of(categories: Mapping[str, CoxCategory]) -> pd.DataFrame:
    """Each level the cox `categories` pool, by its `predictor` and `level`."""
    pooled = []
    for name, category in categories.items():
        pooled += [{"predictor": name, "level": level} for level in category.pooled]
    return pd.DataFrame(pooled, columns=["predictor", "level"])


@dataclass(frozen=True, kw_only=True)
class CoxModel:
    """What a cox fit predicts from: its `terms`, each term's log hazard ratio
    (`coefficients`), and `baseline`, the reference Unit's share without the event at each
    of `HORIZON_DAYS`, nan past the last day a Training Unit was followed
    (`survival.reference_shares_of`): the share of a Unit at every term's centre,
    which, a category's centre being the share of Training Units at its level, is a blend
    of the Training Units, not a real one; not the Kaplan-Meier baseline model's. A Unit's
    risk is its log hazard ratio against the reference Unit."""

    terms: CoxTerms
    coefficients: np.ndarray
    baseline: dict[int, float]

    @property
    def width(self) -> int:
        """How many numbers a row's prediction works with: its Predictors, its terms, and
        its shares with what each is worked from."""
        return len(self.terms.names) + len(self.terms.terms) + 2 * len(self.baseline)

    def risk_of(self, design: np.ndarray) -> np.ndarray:
        """Each row's risk, its log hazard ratio against the reference Unit."""
        return design @ self.coefficients

    def shares_of(self, risk: np.ndarray) -> dict[int, np.ndarray]:
        """Each row's share without the event at each horizon: the reference Unit's share
        raised to e to the power of its risk."""
        return {day: share ** np.exp(risk) for day, share in self.baseline.items()}


@dataclass(frozen=True, kw_only=True)
class TimeToEventFit:
    """One model of a time-to-event Target, fitted on the Training rows: its `name` ("cox
    (full)"), its `row` and its list's name, `set_name`; `risk`, each table row's risk, higher
    for an event sooner (the same for every row for the baseline); `shares`, each table row's
    predicted share without the event at each of `HORIZON_DAYS`; and `saved`, cox's fit as
    the run saves it and its Model card reads it (`CoxModel` its estimator, `coefficients`
    each term's with its interval), None for the baseline. `number` is the fit's in its run
    (`fit_numbers`), or None."""
    name: str
    row: str
    set_name: str
    risk: np.ndarray
    shares: dict[int, np.ndarray]
    saved: FittedModel | None = None
    number: int | None = None


@dataclass(frozen=True, kw_only=True)
class TimeToEventScores:
    """A time-to-event Target's models scored on the Validation rows: `table`, each model's
    Harrell's C with its interval (TIME_TO_EVENT_SCORE_COLUMNS), and `calibration`, each
    model's mean predicted share without the event at each horizon against the Kaplan-Meier
    share observed and its band (HORIZON_CALIBRATION_COLUMNS)."""
    table: pd.DataFrame
    calibration: pd.DataFrame


def complete_follow_up_of(durations: Durations, columns: Mapping[str, pd.Series],
                          names: list[str], types: Mapping[str, str]) -> np.ndarray:
    """For each Unit `durations` kept, whether every number Predictor of `names` has a value
    in its row: a category's missing value is its own level, so it leaves no row out."""
    complete = np.ones(len(durations.rows), dtype=bool)
    for name in names:
        if types[name] not in CHANCE_TYPES:
            values = pd.to_numeric(columns[name], errors="coerce").to_numpy(dtype=float)
            complete &= ~np.isnan(values[durations.rows])
    return complete


def time_to_event_fits_of(durations: Durations, columns: Mapping[str, pd.Series],
                          predictor_sets: dict[str, list[str]], types: Mapping[str, str],
                          training: np.ndarray, *, level: float, cox: bool = True,
                          target: str = ""
                          ) -> tuple[list[TimeToEventFit], list[str]]:
    """A time-to-event Target's models on each list of `predictor_sets`, fitted on the
    Training Units of `durations` (`training`, a mask over the Units it kept), with the
    warnings for the person their fits gave: the baseline, Kaplan-Meier over every Training
    Unit, which gives each Unit the same risk and share; and, where `cox`, the Cox
    proportional hazards model (statsmodels `PHReg`, Efron's ties) of the list's terms
    (`CoxTerms`), each Unit's risk its terms times the hazard's coefficients, each with its
    interval at confidence `level`, and its share at a horizon the reference Unit's share
    (`CoxModel`) raised to e to the power of its risk. A cox fit that fails is left out
    with a warning, never switched for another model. Each takes its number as it begins, for
    the Target named `target` (`fit_numbers`)."""
    training_units = durations.at(training)
    (curve,) = kaplan_meier_of(training_units)
    rows = len(next(iter(columns.values())))
    fits, warned = [], []
    for set_name, names in predictor_sets.items():
        number = _begin_follow_up(training_units, "baseline", [], set_name, target)
        fits.append(TimeToEventFit(
            name=model_name_of("baseline", set_name), row="baseline", set_name=set_name,
            number=number, risk=np.zeros(rows),
            shares={day: np.full(rows, share) for day, (share, _, _) in
                    curve.at_horizons.items()}))
        if cox:
            terms = _cox_terms_of(columns, names, types, training_units.rows)
            fit, cox_warnings = _cox_fit_of(training_units, terms, columns, set_name, level,
                                            target)
            if fit is not None:
                fits.append(fit)
            warned += cox_warnings
    return fits, warned


def _begin_follow_up(training_units: Durations, model: str, predictors: list[str],
                     set_name: str, target: str, *, design: np.ndarray | None = None
                     ) -> int | None:
    """The number of a time-to-event `model` that begins now on the Training Units
    `training_units`, told apart by their follow-up and the `design` it reads of them; None
    where the fits aren't numbered."""
    if not fit_numbers.are_numbered():
        return None
    count = len(training_units.rows)
    read = [training_units.rows, training_units.time, training_units.event,
            training_units.entry, *([] if design is None else [design])]
    fingerprint = fingerprint_of("fit", [], {
        "target": target, "model": model, "predictors": predictors,
        "read": [rows_fingerprint(array) for array in read]}, toolbox_version(),
        earlier_fingerprint="")
    return fit_numbers.begin(model, target, predictors, {}, set_name, design=fingerprint,
                             sample={
        "size": count, "population": count, "method": "every Training Unit followed",
        "seed": 0, "fingerprint": rows_fingerprint(training_units.rows)})


def _cox_terms_of(columns: Mapping[str, pd.Series], names: list[str],
                  types: Mapping[str, str], training_rows: np.ndarray) -> CoxTerms:
    """The terms of the Predictors `names` (`CoxTerms`), each category's levels kept by
    `_kept_codes_of` and every term's centre read on the Training rows `training_rows`."""
    categories, terms = {}, []
    for name in names:
        if types[name] not in CHANCE_TYPES:
            terms.append((name, ""))
            continue
        category = _cox_category_of(columns[name], training_rows)
        categories[name] = category
        read = category.levels_of(columns[name])
        terms += [(name, level) for level in sorted(set(read[training_rows]))
                  if level != category.first]
    uncentred = CoxTerms(names=list(names), categories=categories, terms=terms,
                         centres=np.zeros(len(terms)))
    design = uncentred.design_of(columns)
    return replace(uncentred, centres=np.nanmean(design[training_rows], axis=0))


def _cox_category_of(column: pd.Series, training_rows: np.ndarray) -> CoxCategory:
    """How cox reads the category `column`, its levels kept by `_kept_codes_of` on the
    Training rows `training_rows` and its first level the first, in sorted order, that
    they read."""
    levels = column.astype("object").where(column.notna(), MISSING_LEVEL).astype(str)
    codes, level_names = pd.factorize(levels)
    counts = np.bincount(codes[training_rows], minlength=len(level_names))
    kept = [str(level_names[code]) for code in _kept_codes_of(
        counts, list(level_names), False, np.arange(len(level_names)), keep_missing=False)]
    other = _pooled_level_name(kept)
    read = levels.where(levels.isin(kept), other).to_numpy()
    return CoxCategory(kept=kept, other=other, first=min(set(read[training_rows])),
                       pooled=[str(level) for level, count in
                               zip(level_names, counts, strict=True)
                               if count and level not in kept])


def _cox_fit_of(training_units: Durations, terms: CoxTerms, columns: Mapping[str, pd.Series],
                set_name: str, level: float, target: str
                ) -> tuple[TimeToEventFit | None, list[str]]:
    """cox on the list `set_name`'s `terms` of `columns`, fitted on the Training Units
    `training_units`, its coefficients' intervals at confidence `level`, with the warnings
    for the person its fit gave. It is numbered as a fit of `target`."""
    name = model_name_of("cox", set_name)
    design = terms.design_of(columns)
    number = _begin_follow_up(training_units, "cox", list(terms.names), set_name, target,
                              design=design[training_units.rows])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            result = PHReg(training_units.time, design[training_units.rows],
                           status=training_units.event.astype(float), ties=COX_TIES,
                           entry=training_units.entry if training_units.entry.any() else None
                           ).fit(maxiter=COX_ITERATIONS)
        except (np.linalg.LinAlgError, ValueError) as failure:
            reason = _failed_fit_sentence(model_row("cox"), set_name, f"{failure}.")
            fit_numbers.record_failure(number, reason)
            return None, [reason]
    log_ratios = np.asarray(result.params, dtype=float)
    model = CoxModel(terms=terms, coefficients=log_ratios, baseline=reference_shares_of(
        training_units, design[training_units.rows] @ log_ratios))
    intervals = np.asarray(result.conf_int(alpha=1 - level), dtype=float).reshape(-1, 2)
    coefficients = pd.DataFrame({
        "term": [f"{predictor}={level_name}" if level_name else predictor
                 for predictor, level_name in terms.terms],
        "predictor": [predictor for predictor, _ in terms.terms],
        "level": [level_name for _, level_name in terms.terms],
        "coefficient": model.coefficients, "interval_low": intervals[:, 0],
        "interval_high": intervals[:, 1], "centre": terms.centres})
    # Newton's steps end only by converging or at the limit, where statsmodels warns. PHReg
    # gives no count of them.
    reached_limit = _count_of_warnings(caught, ConvergenceWarning) > 0
    stop = SolverStop(fit=FINAL_FIT, stop=_stop_of(reached_limit),
                      iterations=COX_ITERATIONS if reached_limit else None,
                      limit=COX_ITERATIONS)
    saved = FittedModel(name=name, row="cox", predictor_set=set_name,
                        predictors=list(terms.names), sample=None,
                        rows_used=len(training_units.rows), estimator=model,
                        coefficients=coefficients, convergence=(stop,), number=number)
    risk = model.risk_of(design)
    return (TimeToEventFit(name=name, row="cox", set_name=set_name, number=number, risk=risk,
                           shares=model.shares_of(risk), saved=saved),
            _library_warnings_of(caught, "cox", set_name))


def time_to_event_scores_of(fits: list[TimeToEventFit], scored: Durations, units: np.ndarray,
                            *, level: float, seed: int) -> TimeToEventScores:
    """Each of `fits` scored on the Validation Units `scored`: Harrell's C of its risk, with
    its interval at confidence `level` resampling whole `units` (one a table row), and its
    calibration at each horizon (`survival.calibration_of`). The baseline orders no pair, so
    its C is 0.5, a coin's toss, the mark every model should pass."""
    rows, calibrated = [], []
    for fit in fits:
        concordance = concordance_of(scored, fit.risk, units=units, level=level, seed=seed)
        rows.append((fit.row, fit.name, fit.set_name, len(scored.time), int(scored.event.sum()),
                     concordance.estimate, *concordance.interval))
        calibration = calibration_of(scored, fit.shares, level=level)
        calibration.insert(0, "model", fit.name)
        calibrated.append(calibration)
    return TimeToEventScores(
        table=pd.DataFrame(rows, columns=list(TIME_TO_EVENT_SCORE_COLUMNS)),
        calibration=pd.concat(calibrated, ignore_index=True)[
            list(HORIZON_CALIBRATION_COLUMNS)])


def fit_cox(rows: ModelRows, set_name: str) -> NoReturn:
    """cox reads a time-to-event Target's follow-up, which no ModelRows holds: refused."""
    _refuse_time_to_event_row("cox")


def predict_cox(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> NoReturn:
    """cox predicts from a time-to-event Target's follow-up, which no ModelRows holds:
    refused."""
    _refuse_time_to_event_row(fit.row)


def _refuse_time_to_event_row(name: str) -> NoReturn:
    """Refuse to fit `name` on one column's rows, saying what fits it."""
    refuse(f"{model_row(name).title} reads a time-to-event Target's follow-up, its start and "
           "its event, not one column: explore's models step fits it on each list of "
           "Predictors.")


# --- The checks that propose a model ----------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Overdispersion:
    """How much more widely a count Target spreads around a Poisson fit than Poisson's own
    spread (the Statistics guide's "Overdispersion check" entry). `alpha` is the share of the
    mean's square the variance adds (the variance is the mean plus α times its square), by
    Cameron and Trivedi's regression, with its interval at the rows' confidence level from
    `interval_low` to `interval_high`; `pearson_ratio` is Pearson's χ² over its degrees of
    freedom, near 1 where the spread is Poisson's; `rows_used` counts the Training rows
    read."""

    alpha: float
    interval_low: float
    interval_high: float
    pearson_ratio: float
    rows_used: int


def overdispersion_of(rows: ModelRows, fit: FittedModel) -> Overdispersion:
    """The overdispersion of a count Target around its Poisson regression `fit`, over every
    complete Training row a chunk at a time, since statsmodels ships no such check.
    Cameron and Trivedi's (1990) regression, without a constant, of ((y - μ)² - y) / μ on μ, μ
    each row's expected count: its slope is α, with a standard error robust to its misses'
    spread (HC0)."""
    positions = np.flatnonzero(rows.part == TRAINING)
    sums = np.zeros(6)
    for part in _chunks_of(positions):
        sums += _overdispersion_sums_of(rows.values[part], predict_log_link(fit, rows, part))
    cross, squares, middle_squares, middle_cross, fourth_powers, pearson = sums
    alpha = cross / squares
    middle = middle_squares - 2 * alpha * middle_cross + alpha ** 2 * fourth_powers
    reach = normal_reach_of(rows.level) * math.sqrt(middle) / squares
    return Overdispersion(alpha=float(alpha), interval_low=float(alpha - reach),
                          interval_high=float(alpha + reach),
                          pearson_ratio=float(pearson / fit.estimator.residual_df),
                          rows_used=len(positions))


def _overdispersion_sums_of(counts: np.ndarray, means: np.ndarray) -> np.ndarray:
    """One chunk's sums for the overdispersion check, with z = ((y - μ)² - y) / μ, in order:
    the sums of z times μ and of μ squared (α is their ratio); of μ² times z², μ³ times z, and
    μ⁴ (the sandwich's middle, the sum of μ² times (z - α times μ)², once α is known); and
    Pearson's χ², the sum of (y - μ)² / μ."""
    scaled = ((counts - means) ** 2 - counts) / means
    return np.array([scaled @ means, means @ means, np.sum(means ** 2 * scaled ** 2),
                     np.sum(means ** 3 * scaled), np.sum(means ** 4),
                     np.sum((counts - means) ** 2 / means)])


def _first_set_of(rows: ModelRows) -> str:
    """The first list of Predictors, the full one, which the checks read."""
    return list(rows.predictor_sets)[0]


def _checks_table_row(rows: ModelRows, model: str, *, check: str, measure: str,
                      estimate: float, interval: tuple[float, float], threshold: float,
                      checked_rows: int, proposed: bool, reason: str) -> dict[str, object]:
    """One row of the model checks' table, in CHECK_COLUMNS."""
    return {"target": rows.target, "model": model, "check": check, "measure": measure,
            "estimate": estimate, "interval_low": interval[0], "interval_high": interval[1],
            "threshold": threshold, "rows": checked_rows, "proposed": proposed,
            "reason": reason}


def _unchecked_row(rows: ModelRows, model: str, *, check: str, measure: str,
                   reason: str) -> dict[str, object]:
    """A row of the model checks' table for a check that couldn't be made: no measure, no
    rows read, nothing proposed, and `reason` saying why."""
    return _checks_table_row(rows, model, check=check, measure=measure, estimate=math.nan,
                             interval=(math.nan, math.nan), threshold=math.nan, checked_rows=0,
                             proposed=False, reason=reason)


def skew_checks_of(rows: ModelRows) -> list[dict[str, object]]:
    """The check that proposes the Gamma model and log-OLS for a number Target (chosen
    from the residuals, never from the Target's own spread): Box–Cox λ from OLS's residuals on
    the first list of Predictors, on the stated sample (`suite_transforms
    .residual_box_cox_lambda`). Both are proposed when λ's interval lies below 1, where 1
    leaves the Target as it is and 0 is its log: a sign the misses grow with the Target's level.
    An interval lying wholly within `NEAR_ONE`, 0.9 to 1.1, proposes nothing even so: the
    growth it shows is slight. Neither is proposed for a Target with a zero or a negative in
    the Training part. One row each, gamma_regression then log_ols."""
    names = ("gamma_regression", "log_ols")
    check = "misses growing with the Target"
    measure = "residual Box–Cox λ"
    if _has_values_at_or_below_zero(rows):
        reason = (f"{rows.target} has zeros or negatives in the Training part, and the Gamma "
                  "model and a log take only values above zero, so neither is proposed.")
        return [_unchecked_row(rows, name, check=check, measure=measure, reason=reason)
                for name in names]
    set_name = _first_set_of(rows)
    positions = _sample_positions_of(rows)
    power = residual_box_cox_lambda(
        rows.values[positions], _design_of(rows, rows.predictor_sets[set_name], positions),
        rows.level)
    proposed = power.interval[1] < 1.0 and not _is_near_one(power)
    return [_checks_table_row(rows, name, check=check, measure=measure,
                              estimate=power.estimate, interval=power.interval, threshold=1.0,
                              checked_rows=len(positions), proposed=proposed,
                              reason=_skew_reason(rows, name, power, len(positions), proposed))
            for name in names]


def _skew_reason(rows: ModelRows, name: str, power: PowerLambda, sampled: int,
                 proposed: bool) -> str:
    """Why the Gamma model or log-OLS (`name`) was or wasn't proposed, from λ."""
    low, high = power.interval
    found = (f"Box–Cox on OLS's residuals puts λ, the power that leaves the most even misses, "
             f"at {number_text(power.estimate)} ({level_text(rows.level)} interval "
             f"{number_text(low)} to "
             f"{number_text(high)}, on {number_text(sampled)} sampled Training rows), where 1 "
             f"leaves {rows.target} as it is and 0 is its log")
    if not proposed and high < 1.0:
        return (f"{found}. The interval lies below 1 but wholly within "
                f"{number_text(NEAR_ONE[0])} to {number_text(NEAR_ONE[1])}: the best power is "
                f"so near 1, which leaves {rows.target} as it is, that any growth of the "
                "misses with its level is slight, and nothing is proposed.")
    if not proposed:
        return (f"{found}. The interval doesn't lie below 1, so there is no clear sign the "
                f"misses grow with {rows.target}'s level, and nothing is proposed.")
    if name == "gamma_regression":
        model = ("The Gamma model, whose spread grows with its mean and whose coefficients "
                 "multiply the mean, is proposed beside OLS")
    else:
        model = (f"OLS on {rows.target}'s log, its predictions brought back from the log "
                 "by smearing, is proposed beside OLS")
    return (f"{found}. The interval lies below 1, a sign the misses grow with "
            f"{rows.target}'s level (below 0, they grow even faster than a log evens out). "
            f"{model}; the Validation part scores both, and says how well each reads it "
            "(see the Statistics guide entry \"Box–Cox from a model's residuals\").")


def _is_near_one(power: PowerLambda) -> bool:
    """Whether λ's interval lies wholly within `NEAR_ONE`, so near 1 that any growth of
    the misses with the Target's level is slight."""
    return NEAR_ONE[0] <= power.interval[0] and power.interval[1] <= NEAR_ONE[1]


def overdispersion_check_of(rows: ModelRows, fits: ModelFits) -> dict[str, object]:
    """The check that proposes the negative binomial model for a count Target: its spread
    around Poisson regression on the first list of Predictors (`overdispersion_of`). Proposed
    when α's interval lies above 0 and the counts spread at least WIDER_SPREAD times as widely
    as Poisson's."""
    set_name = _first_set_of(rows)
    by_name = {fit.name: fit for fit in fits.fits}
    check = "counts spread wider than Poisson's"
    measure = "overdispersion α"
    if model_name_of("poisson", set_name) not in by_name:
        reason = (f"Poisson regression on the {noun_of_list('Predictors', set_name)} wasn't "
                  "fitted (its warning says why), so the counts' spread couldn't be checked "
                  "against it.")
        return _unchecked_row(rows, "negative_binomial_regression", check=check,
                              measure=measure, reason=reason)
    spread = overdispersion_of(rows, by_name[model_name_of("poisson", set_name)])
    is_above_zero = spread.interval_low > 0
    proposed = is_above_zero and spread.pearson_ratio >= WIDER_SPREAD
    return _checks_table_row(rows, "negative_binomial_regression", check=check, measure=measure,
                             estimate=spread.alpha,
                             interval=(spread.interval_low, spread.interval_high),
                             threshold=0.0, checked_rows=spread.rows_used, proposed=proposed,
                             reason=_overdispersion_reason(spread, set_name, is_above_zero,
                                                           proposed, rows.level))


def _overdispersion_reason(spread: Overdispersion, set_name: str, is_above_zero: bool,
                           proposed: bool, level: float) -> str:
    """Why the negative binomial model was or wasn't proposed, from the spread found."""
    found = (f"Around Poisson regression on the {noun_of_list('Predictors', set_name)}, the "
             f"counts' variance is {number_text(spread.pearson_ratio)} times what Poisson's "
             "allows (the Pearson "
             f"ratio), and the overdispersion α, how much of the mean's square the variance "
             f"adds (0 for Poisson), is {number_text(spread.alpha)} ({level_text(level)} "
             "interval "
             f"{number_text(spread.interval_low)} to {number_text(spread.interval_high)}, "
             f"{number_text(spread.rows_used)} Training rows; see the Statistics guide entry "
             "\"The overdispersion check\")")
    if proposed:
        return (f"{found}. Poisson regression's coefficients and their HC0 intervals still "
                "hold, but it reads single counts as less scattered than they are, so its "
                "chances of a high or a low count are too narrow. The negative binomial model, "
                "whose variance grows faster with the mean, is proposed beside it; the "
                "Validation part scores both.")
    if not is_above_zero:
        return (f"{found}. α's interval reaches 0 (α can't truly be below 0; an estimate "
                "below it is noise), so there is no clear sign the counts spread wider than "
                "Poisson's, and nothing is proposed.")
    return (f"{found}. α's interval lies above 0, but a spread under "
            f"{number_text(WIDER_SPREAD)} times Poisson's is too slight to change a reading, "
            "so nothing is proposed.")


def outlier_check_of(rows: ModelRows) -> dict[str, object]:
    """The check that proposes robust regression for a number Target: on the stated sample,
    robust regression (Huber's weights) and OLS on the first list of Predictors, and the term
    whose coefficient differs most between them, in OLS's standard errors (HC3). Proposed when
    the robust coefficient lies outside OLS's interval: a few rows with large misses pull
    OLS."""
    set_name = _first_set_of(rows)
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    check = "rows with large misses pulling OLS"
    measure = "robust regression's largest shift, in OLS's standard errors"
    try:
        ols = ols_fit(rows.values[positions],
                      {name: rows.predictors[name][positions] for name in predictors},
                      standard_errors="HC3", level=rows.level,
                      levels=_levels_in(rows, predictors),
                      generated=rows.generated.intersection(predictors))
        robust = fit_robust_regression(rows, set_name).estimator.coefficients
    except (Refused, np.linalg.LinAlgError) as failure:
        return _unchecked_row(rows, "robust_regression", check=check, measure=measure,
                              reason=f"The check couldn't be made: {failure}")
    observed = np.isfinite(ols.standard_errors) & (ols.standard_errors > 0)
    if not observed.any():
        return _unchecked_row(rows, "robust_regression", check=check, measure=measure,
                              reason="No OLS terms have a positive standard error.")
    shifts = np.full(len(robust), -np.inf)
    np.divide(np.abs(robust - ols.coefficients), ols.standard_errors,
              where=observed, out=shifts)
    term = int(np.argmax(shifts))
    reach = (ols.interval_high[term] - ols.coefficients[term]) / ols.standard_errors[term]
    proposed = bool(shifts[term] > reach)
    return _checks_table_row(rows, "robust_regression", check=check, measure=measure,
                             estimate=float(shifts[term]), interval=(math.nan, math.nan),
                             threshold=float(reach), checked_rows=len(positions),
                             proposed=proposed,
                             reason=_outlier_reason(ols, robust[term], term,
                                                    float(shifts[term]), len(positions),
                                                    proposed, rows.level))


def _outlier_reason(ols: StreamedFit, robust: float, term: int, shift: float, sampled: int,
                    proposed: bool, level: float) -> str:
    """Why robust regression was or wasn't proposed, from the term it moves most."""
    name = ols.terms[term]
    low, high = ols.interval_low[term], ols.interval_high[term]
    found = (f"On the stated sample of {number_text(sampled)} Training rows, the term robust "
             f"regression moves most from OLS is '{name}': {number_text(robust)} against OLS's "
             f"{number_text(ols.coefficients[term])} ({level_text(level)} interval "
             f"{number_text(low)} to "
             f"{number_text(high)}), {number_text(shift)} of OLS's standard errors apart")
    if proposed:
        return (f"{found}, outside OLS's interval: a sign that a few rows with large misses, "
                "or misses spread more on one side, pull OLS. Robust regression, which gives "
                "such rows less weight, is proposed beside OLS; the Validation part scores "
                "both.")
    return (f"{found}, inside OLS's interval, so there is no clear sign that rows with large "
            "misses pull OLS, and nothing is proposed.")


def many_predictors_check_of(rows: ModelRows) -> dict[str, object]:
    """The check that proposes elastic net for a number Target: the terms of the first list
    of Predictors (a category counting one term for each level after the first). Proposed at
    MANY_TERMS or more."""
    set_name = _first_set_of(rows)
    terms = len(_terms_of(rows, rows.predictor_sets[set_name])) - 1
    proposed = terms >= MANY_TERMS
    found = (f"The {set_name} list holds {number_text(terms)} Predictor terms (a category "
             "counts one term for each level after the first)")
    if proposed:
        reason = (f"{found}, at least {number_text(MANY_TERMS)}. Elastic net, which shrinks "
                  "every coefficient and sets the weakest to 0, is proposed to find a shorter "
                  "list. Elastic net uses the Target to choose terms, so its own coefficients "
                  "come with no intervals. The Report gives intervals for the terms it keeps "
                  "only if OLS can fit them on the Validation part. Those rows played no part "
                  "in choosing the terms.")
    else:
        reason = (f"{found}, fewer than {number_text(MANY_TERMS)}, so OLS reads them all and "
                  "nothing is proposed.")
    return _checks_table_row(rows, "elastic_net", check="many Predictors",
                             measure="Predictor terms", estimate=terms,
                             interval=(math.nan, math.nan), threshold=MANY_TERMS,
                             checked_rows=0, proposed=proposed, reason=reason)


def bend_check_of(rows: ModelRows, scores: ModelScores) -> dict[str, object]:
    """The check that proposes the size-capped random forest for any Target: on the Validation
    `scores`, gradient boosting's skill against the baseline beside the explanatory model's
    (EXPLANATORY_ROWS), both on the first list of Predictors, each class apart for a Target of
    several. Proposed when gradient boosting's interval lies wholly above the explanatory
    model's, for some class: the Target bends, or Predictors work together, in ways a
    straight line misses."""
    set_name = _first_set_of(rows)
    straight_row = EXPLANATORY_ROWS[rows.target_type]
    table = scores.table
    boosting = table[table["model"] == model_name_of("gradient_boosting", set_name)]
    straight = table[table["model"] == model_name_of(straight_row, set_name)]
    check = "a bend a straight line misses"
    measure = "gradient boosting's skill against the baseline"
    if boosting.empty or straight.empty:
        straight_title = _title_inside_sentence(model_row(straight_row).title)
        reason = (f"Gradient boosting or {straight_title} on the "
                  f"{noun_of_list('Predictors', set_name)} wasn't scored, so they couldn't be "
                  "compared.")
        return _unchecked_row(rows, "random_forest", check=check, measure=measure,
                              reason=reason)
    pairs = boosting.merge(straight, on="class", suffixes=("", "_straight"))
    gaps = pairs["skill_against_baseline_low"] - pairs["skill_against_baseline_high_straight"]
    # The class where gradient boosting's interval lies furthest above the other's; a class
    # with no interval (too few rows) counts as furthest below.
    pair = pairs.loc[gaps.fillna(-np.inf).idxmax()]
    proposed = bool(pair["skill_against_baseline_low"]
                    > pair["skill_against_baseline_high_straight"])
    return _checks_table_row(rows, "random_forest", check=check, measure=measure,
                             estimate=float(pair["skill_against_baseline"]),
                             interval=(float(pair["skill_against_baseline_low"]),
                                       float(pair["skill_against_baseline_high"])),
                             threshold=float(pair["skill_against_baseline_high_straight"]),
                             checked_rows=int(pair["rows"]), proposed=proposed,
                             reason=_bend_reason(pair, model_row(straight_row).title, proposed,
                                                 rows.level))


def _bend_reason(pair: pd.Series, straight_title: str, proposed: bool, level: float) -> str:
    """Why the random forest was or wasn't proposed, from the two models' skills."""
    class_words = ""
    if pair["class"] != "":
        class_words = f" for the class {pair['class']}"
    found = (f"On the Validation part{class_words}, gradient boosting's skill against the "
             f"baseline is {number_text(pair['skill_against_baseline'])} "
             f"({level_text(level)} interval "
             f"{number_text(pair['skill_against_baseline_low'])} to "
             f"{number_text(pair['skill_against_baseline_high'])}), and "
             f"{_title_inside_sentence(straight_title)}'s is "
             f"{number_text(pair['skill_against_baseline_straight'])} "
             f"({number_text(pair['skill_against_baseline_low_straight'])} to "
             f"{number_text(pair['skill_against_baseline_high_straight'])})")
    if min(pair["skill_against_baseline_low"], pair["skill_against_baseline_low_straight"]) < 0:
        found += " (a skill below 0 is worse than the baseline's)"
    if proposed:
        return (f"{found}: the intervals lie apart, a sign the Target bends with its "
                "Predictors, or two of them work together, in ways a straight line misses. A "
                "size-capped random forest, built a different way from gradient boosting, is "
                "proposed beside them: if its Validation scores also beat "
                f"{_title_inside_sentence(straight_title)}'s, the bend is less likely to be a "
                "quirk of gradient boosting.")
    return (f"{found}: gradient boosting's interval doesn't lie above the other's, so nothing "
            "is proposed.")


def _title_inside_sentence(title: str) -> str:
    """A model's title as it reads inside a sentence: "the ordered Logit", not "The ...". """
    if title.startswith("The "):
        return f"the {title.removeprefix('The ')}"
    return title


def model_checks_of(rows: ModelRows, fits: ModelFits, scores: ModelScores) -> pd.DataFrame:
    """The model checks' table, the Artifact every model Proposal cites: one row, in
    CHECK_COLUMNS, for each proposed model the Target's type can take, with the measure its
    check read and why it was or wasn't proposed. `fits` are the always-run models
    (`fitted_models_of`) and `scores` their Validation scores (`validation_scores_of`). A
    number Target gets the skew, outlier and many-Predictors checks, a count the
    overdispersion check, and every Target the bend check."""
    found = []
    if rows.target_type == "numeric":
        found += skew_checks_of(rows)
        found.append(outlier_check_of(rows))
        found.append(many_predictors_check_of(rows))
    if rows.target_type == "integer":
        found.append(overdispersion_check_of(rows, fits))
    found.append(bend_check_of(rows, scores))
    return pd.DataFrame(found, columns=list(CHECK_COLUMNS))


def model_proposals_of(checks: pd.DataFrame, artifact_id: str) -> list[Proposal]:
    """A `model:<target>:<row>` Proposal for each row of `model_checks_of`'s `checks` that is
    proposed, citing the table's Artifact, `artifact_id`, its evidence the check's reason. Its
    change, {"add_model": "<row>"}, adds the model beside the always-run ones once a Decision
    accepts it, as the Run file's `suite` adds a model: nothing is ever switched for it."""
    proposals = []
    for check in checks.to_dict("records"):
        if check["proposed"]:
            proposals.append(Proposal(
                id=f"{MODEL_PROPOSAL_PREFIX}{check['target']}:{check['model']}", step=STEP,
                columns=[check["target"]], change={"add_model": check["model"]},
                evidence=check["reason"], artifact_ids=[artifact_id]))
    return proposals


# --- The table --------------------------------------------------------------------------------


def model_row(name: str) -> ModelRow:
    """The models table's row named `name`."""
    for row in MODELS:
        if row.name == name:
            return row
    refuse(f"There is no model named {name!r}. The models are "
           f"{', '.join(row.name for row in MODELS)}.")


def rows_for(target_type: str, added: list[str] | None = None) -> list[ModelRow]:
    """The rows a Target of `target_type` takes, in the table's order: every always-run row
    its type allows, and each row `added` names that its type allows (a model the Run file's
    `suite` names, or one whose Proposal a Decision accepted). Naming only adds: no always-run
    row is ever left out. An out row, or a name the table lacks, is refused."""
    _check_target_type(target_type)
    if added is None:
        added = []
    for name in added:
        if model_row(name).tier == OUT:
            _refuse_out_row(name)
    return [row for row in MODELS if target_type in row.target_types
            and (row.tier == ALWAYS_RUN or row.name in added)]


# Only opt into batch independence where the prediction bytes have been checked.
# Even a change in batch size can affect the last bits of a matrix product.
MODEL_CODE: dict[str, ModelCode] = {
    "baseline": ModelCode(
        fit=fit_baseline, predict=predict_baseline,
        alternative=(
            "check that the Training part holds rows with the Target and "
            "every Predictor present.")),
    "cox": ModelCode(
        fit=fit_cox, predict=predict_cox,
        alternative=(
            "leave out a Predictor that sorts the Units who had the event from "
            "those who didn't on its own, or merge its rare levels; the "
            "Kaplan-Meier curves and the grid's one-term Cox models still read "
            "each Predictor meanwhile.")),
    "ols": ModelCode(
        fit=fit_ols, predict=predict_ols,
        alternative=(
            "if a Predictor repeats others, read the pruned list's OLS, which "
            "leaves such Predictors out; if one row fixes a coefficient, merge "
            "that row's level into another; gradient boosting and the shallow "
            "tree still predict the Target meanwhile.")),
    "logit": ModelCode(
        fit=fit_logit, predict=predict_logit,
        alternative=(
            "merge the level, or leave out the Predictor, that sorts yes from no "
            "on its own; gradient boosting and the shallow tree still give each "
            "row's chance of yes meanwhile.")),
    "multinomial_logit": ModelCode(
        fit=fit_multinomial_logit, predict=predict_multinomial_logit,
        alternative=(
            f"if the Target has more than {number_text(MOST_CLASSES)} classes, "
            f"merge them into at most {number_text(MOST_CLASSES)}; if a class "
            "had no row in the sample, merge it into a neighbouring class; "
            "gradient boosting and the shallow tree still give each class's "
            "chance meanwhile.")),
    "ordered_logit": ModelCode(
        fit=fit_ordered_logit, predict=predict_ordered_logit,
        alternative=(
            "merge neighbouring levels of the Target that hold few rows; "
            "gradient boosting and the shallow tree still give each level's "
            "chance meanwhile.")),
    "poisson": ModelCode(
        fit=fit_poisson, predict=predict_log_link,
        alternative=(
            "if the Target holds negative or fractional values, set its type "
            "to numeric so OLS is fitted instead; gradient boosting and the "
            "shallow tree still predict it meanwhile.")),
    "gradient_boosting": ModelCode(
        fit=fit_gradient_boosting, predict=predict_gradient_boosting,
        batch_independent=_within_batch_independent_classes,
        alternative="read the explanatory model and the shallow tree, which still run."),
    "shallow_tree": ModelCode(
        fit=fit_shallow_tree, predict=predict_shallow_tree, batch_independent=True,
        alternative=(
            "read the explanatory model and gradient boosting, which still run; "
            "the tree's combination candidates are missing from this run.")),
    "quantile_median": ModelCode(
        fit=fit_quantile_median, predict=predict_quantile,
        alternative=(
            "read OLS and gradient boosting, which still predict the Target's "
            "middle.")),
    "quantile_p90": ModelCode(
        fit=fit_quantile_p90, predict=predict_quantile,
        alternative=(
            "read the 90th-percentile error of the other models' misses, which "
            "the Validation scores still give.")),
    "gamma_regression": ModelCode(
        fit=fit_gamma_regression, predict=predict_log_link,
        alternative=(
            "for a Target with zeros or negatives, read OLS and quantile "
            "regression, which always run and read them; refused for another "
            "reason, log-OLS reads the same shape through the Target's log.")),
    "log_ols": ModelCode(
        fit=fit_log_ols, predict=predict_log_ols,
        alternative=(
            "for a Target with zeros or negatives, read OLS and quantile "
            "regression, which always run and read them; refused for another "
            "reason, the Gamma model reads the same shape without a log.")),
    "negative_binomial_regression": ModelCode(
        fit=fit_negative_binomial_regression, predict=predict_log_link,
        alternative=(
            "read Poisson regression, which always runs: its coefficients and "
            "their HC0 intervals still hold for counts that spread more than "
            "Poisson's; gradient boosting still predicts the counts.")),
    "robust_regression": ModelCode(
        fit=fit_robust_regression, predict=predict_robust_regression,
        alternative=(
            "read quantile regression at the median, which always runs and also "
            "gives rows with large misses little pull.")),
    "elastic_net": ModelCode(
        fit=fit_elastic_net, predict=predict_on_design,
        alternative=(
            "read the pruned list's OLS, which leaves out Predictors that repeat "
            "others; gradient boosting still reads every Predictor.")),
    "random_forest": ModelCode(
        fit=fit_random_forest, predict=predict_random_forest, batch_independent=True,
        alternative="read gradient boosting, which always runs and fits the same shapes."),
    "naive_bayes": ModelCode(
        fit=fit_naive_bayes, predict=predict_on_design,
        batch_independent=_within_batch_independent_classes,
        alternative=(
            "read the explanatory model and gradient boosting, which always run "
            "and give each class's chance.")),
    "lda": ModelCode(
        fit=fit_lda, predict=predict_on_design,
        alternative=(
            "if a class had no row in the sample, merge it with a class like "
            "it; the explanatory model and gradient boosting, which always run, "
            "still give each class's chance.")),
    "qda": ModelCode(
        fit=fit_qda, predict=predict_on_design,
        alternative=(
            "if a class had no row in the sample, too few to measure its own spread, "
            "or a Predictor it holds at one value, merge it with a class like it, leave "
            "that Predictor out, or name LDA in the Run file's suite, which shares one "
            "spread across the classes.")),
    "knn": ModelCode(
        fit=fit_knn, predict=predict_knn, batch_independent=_knn_uses_tree,
        alternative=(
            "read gradient boosting, which always runs and also reads shapes no "
            "straight line fits.")),
    "linear_svm": ModelCode(
        fit=fit_linear_svm, predict=predict_on_design,
        alternative=(
            "if a class had no row in the sample, merge it with a class like "
            "it; the Logit, which always runs, draws the same kind of straight "
            "boundary with chances of its own.")),
    "linear_svr": ModelCode(
        fit=fit_linear_svr, predict=predict_on_design,
        alternative=(
            "read OLS and quantile regression at the median, which always run "
            "and draw the same kind of straight line.")),
    KERNEL_SVM: ModelCode(
        fit=fit_approximate_kernel_svm, predict=predict_approximate_kernel_svm,
        alternative=(
            "for a Target of classes, if a class had no row in the sample, "
            "merge it with a class like it; for any Target, gradient boosting, "
            "which always runs, also reads bent shapes.")),
    "kernel_svm": ModelCode(
        fit=fit_kernel_svm, predict=predict_out_row,
        alternative=(
            "gradient boosting, which always runs and reads bent shapes in "
            "memory that grows with the rows, not with their square; or the "
            "approximate kernel SVM, which runs when the Run file's suite names "
            "it: \"add\": [\"approximate_kernel_svm\"].")),
    "uncapped_random_forest": ModelCode(
        fit=fit_uncapped_random_forest, predict=predict_out_row,
        alternative=(
            "the size-capped random forest, by its name in the Run file's suite, "
            "or gradient boosting, which always runs.")),
    "hierarchical_clustering": ModelCode(
        fit=fit_hierarchical_clustering, predict=predict_out_row,
        alternative=(
            "the Segments step, which finds groups of rows from where the models "
            "miss, and the periods Workflow, which groups weeks, not rows.")),
    "deep_learning": ModelCode(
        fit=fit_deep_learning, predict=predict_out_row,
        alternative=(
            "gradient boosting, which always runs and reads bent shapes and "
            "Predictors working together on tables of numbers and "
            "categories.")),
    BAYESIAN_NETWORK_ROW: ModelCode(
        fit=fit_bayesian_network, predict=predict_bayesian_network,
        alternative="draw a Causal graph whose columns are in this Clean dataset."),
    "energy_based_models": ModelCode(
        fit=fit_energy_based_models, predict=predict_out_row,
        alternative="gradient boosting for prediction on a table of mixed data."),
    "hidden_markov_models": ModelCode(
        fit=fit_hidden_markov_models, predict=predict_out_row,
        alternative="the periods Workflow for changes in the observed data over time."),
    "markov_random_fields": ModelCode(
        fit=fit_markov_random_fields, predict=predict_out_row,
        alternative="the Bayesian network on a drawn Causal graph."),
}


def _row_of(data: dict[str, object]) -> ModelRow:
    """The models table's row of one row of the shared rule data, joined to its functions."""
    code = MODEL_CODE[data["name"]]
    return ModelRow(name=data["name"], title=data["title"], purpose=data["purpose"],
                    fit=code.fit, predict=code.predict,
                    batch_independent=code.batch_independent,
                    target_types=tuple(data["target_types"]), tier=data["tier"],
                    family=data["family"], settings=tuple(SETTINGS[data["name"]].values()),
                    out_reason=data.get("out_reason"), guide_entry=data["guide_entry"],
                    alternative=code.alternative)


MODELS = tuple(_row_of(data) for data in MODEL_DATA)
