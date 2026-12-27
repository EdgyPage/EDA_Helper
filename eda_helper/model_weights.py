"""A fitted model's weights as two files that open without the Toolbox, and the numpy code that
predicts from them. A model's weights are the numbers it predicts from: a regression's
coefficients, a tree's splits and answers, or the rows kNN keeps.

`write_weights` writes them beside the saved model file: `<name>.npz` holds the model's numbers
as plain arrays, which `np.load(path, allow_pickle=False)` opens, and `<name>.json` its names,
settings and category levels. `predicting_code_of` gives the text of the code that predicts from
the two. The text imports numpy alone, so a script can hold a copy of it. With the Toolbox, save
the text once:

    facts = json.loads(Path("logit.json").read_text(encoding="utf-8"))
    Path("predicting.py").write_text(predicting_code_of(facts), encoding="utf-8")

Then predict without it, `facts` read the same way:

    from predicting import predict
    arrays = dict(np.load("logit.npz", allow_pickle=False))
    columns = {"temperature": np.array([180.5, 191.0]), "supplier": np.array(["A", "Other"])}
    predict(arrays, facts, columns)

The rows are prepared first as the model's were: filled, pooled and transformed as its Model
card lists for each Predictor. Coefficients in the .npz file follow the order
`design_columns_of` gives: the Predictors in turn, a category as one column for each level but
its first. A column the model straightens is given as the dataset holds it: `straightened` in
the JSON file has its power, and the code applies it. Under `settings`, kNN's `rows` is the most
rows it may keep.

`facts["form"]` in the JSON file says which way of predicting the model takes.
`predicting_code_of` picks the code by it, so a reader who only wants predictions can skip this
list:

- **share**: the baseline's one answer for every row;
- **linear**: each design column times its coefficient, added up and put through the model's
  link (what turns the sum into a prediction, such as an exponential), for the regressions, LDA,
  elastic net and the linear SVR;
- **ordered**: the ordered Logit's cut points, where one level's range of scores ends and the
  next begins;
- **normal** and **normal_directions**: naive Bayes's and QDA's bell curve for each class;
- **calibrated**: the linear SVM and the sigmoids, S-shaped curves, that turn its scores into
  chances, one set for each part of the Training rows held back in turn to fit it;
- **kernel_linear** and **kernel_calibrated**: the approximate kernel SVM's kernel columns,
  which measure how near a row is to each of a sample of Training rows, then the **linear** or
  **calibrated** way;
- **forest** and **boosted**: trees, whose answers are averaged or added up;
- **neighbours_tree** and **neighbours_all**: kNN, which searches its kept rows as scikit-learn
  does, through its k-d tree or one by one;
- **cox**: a row's risk and its share without the event at each horizon, NaN past the last day a
  Training Unit was followed.

The files can hold Training values, such as kNN's rows and a tree's thresholds, so they stay in
the Study with the saved model. Only their hashes go in the Data packet.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVR

from .reduction import NeighbourSpace, _NumberScale
from .run_file import hash_of_file
from .suite_models import (BAYESIAN_NETWORK_ROW, KERNEL_SVM, NUMBER_TYPES, TIME_TO_EVENT,
                           FittedModel, ModelRows, _terms_of, settings_of)
from .suite_transforms import straightened_values_of

# The files beside a saved model file, by what follows its name.
ARRAYS_ENDING = ".npz"
FACTS_ENDING = ".json"
WEIGHT_ENDINGS = (ARRAYS_ENDING, FACTS_ENDING)

# What turns a linear model's sum into its prediction, by the model's row.
LINKS = {"ols": "identity", "quantile_median": "identity", "quantile_p90": "identity",
         "robust_regression": "identity", "logit": "logistic", "poisson": "log",
         "gamma_regression": "log", "negative_binomial_regression": "log", "log_ols": "log"}


# --- The code a script copies -----------------------------------------------------------------
#
# Each function below reads numpy and the others of this part alone. `arrays` holds the .npz
# file's arrays by name, in a dict; `facts` is the JSON file read, also a dict; `columns` is a
# dict of numpy arrays, one for each Predictor by name, a measure's numbers or a category's
# levels as text.


def measure_values_of(name: str, columns: dict[str, np.ndarray]) -> np.ndarray:
    """The measure `name` as numbers, every one present."""
    numbers = np.asarray(columns[name], dtype=np.float64)
    if np.isnan(numbers).any():
        raise ValueError(f"{name} has missing values. Fill them as the model's rows were "
                         "filled (its Model card gives any fill), or leave those rows out.")
    return numbers


def level_codes_of(name: str, facts: dict[str, object], columns: dict[str, np.ndarray]
                   ) -> np.ndarray:
    """Each row's level of the category `name` as its position in the model's levels."""
    levels = np.array(facts["levels"][name], dtype=str)
    text = np.asarray(columns[name], dtype=str)
    order = np.argsort(levels)
    places = np.searchsorted(levels[order], text)
    codes = order[np.minimum(places, len(levels) - 1)]
    unknown = levels[codes] != text
    if unknown.any():
        raise ValueError(f"{name} has the level {str(text[unknown][0])!r}, which the model "
                         "doesn't know. Give a rare level the name the model pooled it into. "
                         "The model's .json file lists the levels it knows, under `levels`.")
    return codes


def design_columns_of(facts: dict[str, object], columns: dict[str, np.ndarray]) -> np.ndarray:
    """One column for each measure, straightened first where the model reads it so, and one 0/1
    column for each level of a category but its first."""
    design = []
    for name in facts["predictors"]:
        if name in facts["levels"]:
            codes = level_codes_of(name, facts, columns)
            for code in range(1, len(facts["levels"][name])):
                design.append((codes == code).astype(np.float64))
        else:
            values = measure_values_of(name, columns)
            if name in facts.get("straightened", {}):
                values = straightened_values_of(values, facts["straightened"][name])
            design.append(values)
    return np.column_stack(design)


def matrix_of(facts: dict[str, object], columns: dict[str, np.ndarray]) -> np.ndarray:
    """One column for each Predictor: a measure's numbers, or a category's level codes."""
    matrix = []
    for name in facts["predictors"]:
        if name in facts["levels"]:
            matrix.append(level_codes_of(name, facts, columns).astype(np.float64))
        else:
            matrix.append(measure_values_of(name, columns))
    return np.column_stack(matrix)


def logistic(values: np.ndarray) -> np.ndarray:
    """Log-odds as chances."""
    with np.errstate(over="ignore"):
        return 1 / (1 + np.exp(-values))


def softmax(scores: np.ndarray) -> np.ndarray:
    """Each row's scores as chances that add up to 1."""
    chances = np.exp(scores - scores.max(axis=1, keepdims=True))
    return chances / chances.sum(axis=1, keepdims=True)


def linked_values_of(facts: dict[str, object], values: np.ndarray) -> np.ndarray:
    """A sum put through the model's link: the value itself, its exponential, the chance of
    yes, or each class's chance."""
    if facts["link"] == "log":
        return np.exp(values)
    if facts["link"] == "logistic":
        return logistic(values)
    if facts["link"] == "softmax":
        return softmax(values)
    return values


def class_chances_of(arrays: dict[str, np.ndarray], facts: dict[str, object],
                     chances: np.ndarray) -> np.ndarray:
    """Each class's chance, 0 for a class the model never saw, or for a yes/no Target the
    chance of yes alone."""
    every_class = np.zeros((len(chances), len(facts["classes"])))
    every_class[:, arrays["class_codes"]] = chances
    if facts["target_type"] == "boolean":
        return every_class[:, 1]
    return every_class


def predict_share(arrays: dict[str, np.ndarray], facts: dict[str, object],
                  columns: dict[str, np.ndarray]) -> np.ndarray:
    """The baseline's answer, the same for every row. It reads no Predictor: `columns` says
    only how many rows there are, so give it any one column."""
    rows = len(next(iter(columns.values())))
    if facts["target_type"] in ("categorical", "ordinal"):
        return np.tile(arrays["answer"], (rows, 1))
    return np.full(rows, arrays["answer"][0])


def predict_linear(arrays: dict[str, np.ndarray], facts: dict[str, object],
                   columns: dict[str, np.ndarray]) -> np.ndarray:
    """The design's columns, scaled where the model scaled them, times their coefficients."""
    design = design_columns_of(facts, columns)
    if "mean" in arrays:
        design = (design - arrays["mean"]) / arrays["scale"]
    return linked_values_of(facts, design @ arrays["coefficients"] + arrays["intercept"])


def predict_ordered(arrays: dict[str, np.ndarray], facts: dict[str, object],
                    columns: dict[str, np.ndarray]) -> np.ndarray:
    """Each level's chance: the logistic curve between its two cut points, the first at minus
    infinity and the last at infinity."""
    linear = design_columns_of(facts, columns) @ arrays["coefficients"]
    below = logistic(arrays["cut_points"] - linear[:, None])
    return below[:, 1:] - below[:, :-1]


def predict_normal(arrays: dict[str, np.ndarray], facts: dict[str, object],
                   columns: dict[str, np.ndarray]) -> np.ndarray:
    """Each class's chance from its own bell curve of each design column."""
    design = design_columns_of(facts, columns)
    scores = np.empty((len(design), len(arrays["constants"])))
    for place, constant in enumerate(arrays["constants"]):
        gaps = (design - arrays["means"][place]) ** 2 / arrays["variances"][place]
        scores[:, place] = constant - 0.5 * gaps.sum(axis=1)
    return class_chances_of(arrays, facts, softmax(scores))


def predict_normal_directions(arrays: dict[str, np.ndarray], facts: dict[str, object],
                              columns: dict[str, np.ndarray]) -> np.ndarray:
    """Each class's chance from its own bell curve over all the design columns together, each
    row's gap from the class's mean measured along the class's own directions."""
    design = design_columns_of(facts, columns)
    scores = np.empty((len(design), len(arrays["constants"])))
    for place, constant in enumerate(arrays["constants"]):
        gaps = (design - arrays["means"][place]) @ arrays["directions"][place]
        scores[:, place] = constant - 0.5 * (gaps ** 2).sum(axis=1)
    return class_chances_of(arrays, facts, softmax(scores))


def calibrated_chances_of(arrays: dict[str, np.ndarray], facts: dict[str, object],
                          design: np.ndarray) -> np.ndarray:
    """The SVM's chances: each fold's scores put through that fold's own sigmoid, made to add
    up to 1, and averaged over the folds."""
    classes = len(arrays["class_codes"])
    total = np.zeros((len(design), classes))
    for fold in range(len(arrays["fold_coefficients"])):
        scores = design @ arrays["fold_coefficients"][fold] + arrays["fold_intercepts"][fold]
        chances = logistic(-(arrays["sigmoid_slopes"][fold] * scores
                             + arrays["sigmoid_intercepts"][fold]))
        if classes == 2:
            chances = np.column_stack([1 - chances[:, 0], chances[:, 0]])
        else:
            sums = chances.sum(axis=1, keepdims=True)
            even = np.full_like(chances, 1 / classes)
            chances = np.divide(chances, sums, out=even, where=sums != 0)
        total += chances
    return class_chances_of(arrays, facts, total / len(arrays["fold_coefficients"]))


def predict_calibrated(arrays: dict[str, np.ndarray], facts: dict[str, object],
                       columns: dict[str, np.ndarray]) -> np.ndarray:
    """The linear SVM's chances on the scaled design."""
    design = (design_columns_of(facts, columns) - arrays["mean"]) / arrays["scale"]
    return calibrated_chances_of(arrays, facts, design)


def kernel_columns_of(arrays: dict[str, np.ndarray], facts: dict[str, object],
                      design: np.ndarray) -> np.ndarray:
    """Each row's likeness to the kernel's own rows, mixed and scaled as the fit read them."""
    scaled = (design - arrays["mean"]) / arrays["scale"]
    kernel_rows = arrays["kernel_rows"]
    gaps = -2 * (scaled @ kernel_rows.T)
    gaps += np.einsum("ij,ij->i", scaled, scaled)[:, None]
    gaps += np.einsum("ij,ij->i", kernel_rows, kernel_rows)
    likeness = np.exp(-facts["gamma"] * np.maximum(gaps, 0))
    return (likeness @ arrays["kernel_mix"].T - arrays["column_mean"]) / arrays["column_spread"]


def predict_kernel_linear(arrays: dict[str, np.ndarray], facts: dict[str, object],
                          columns: dict[str, np.ndarray]) -> np.ndarray:
    """The approximate kernel SVM's value, 1,000 rows at a time."""
    design = design_columns_of(facts, columns)
    parts = []
    for start in range(0, len(design), 1000):
        kernel = kernel_columns_of(arrays, facts, design[start:start + 1000])
        parts.append(kernel @ arrays["coefficients"] + arrays["intercept"])
    return np.concatenate(parts)


def predict_kernel_calibrated(arrays: dict[str, np.ndarray], facts: dict[str, object],
                              columns: dict[str, np.ndarray]) -> np.ndarray:
    """The approximate kernel SVM's chances, 1,000 rows at a time."""
    design = design_columns_of(facts, columns)
    parts = []
    for start in range(0, len(design), 1000):
        kernel = kernel_columns_of(arrays, facts, design[start:start + 1000])
        parts.append(calibrated_chances_of(arrays, facts, kernel))
    return np.concatenate(parts)


def leaves_of(arrays: dict[str, np.ndarray], matrix: np.ndarray, root: int) -> np.ndarray:
    """The leaf each row of `matrix` ends in, down the tree that starts at the node `root`. A
    row goes left where its value is at most the node's threshold, or where its level is one
    the node sends left. A leaf's `feature` is -1."""
    nodes = np.full(len(matrix), root)
    moving = np.arange(len(matrix))
    while len(moving):
        moving = moving[arrays["feature"][nodes[moving]] >= 0]
        at = nodes[moving]
        values = matrix[moving, arrays["feature"][at]]
        goes_left = values <= arrays["threshold"][at]
        if "left_levels" in arrays:
            split = arrays["level_split"][at]
            by_level = split >= 0
            goes_left[by_level] = arrays["left_levels"][split[by_level],
                                                        values[by_level].astype(int)]
        nodes[moving] = np.where(goes_left, arrays["left"][at], arrays["right"][at])
    return nodes


def predict_forest(arrays: dict[str, np.ndarray], facts: dict[str, object],
                   columns: dict[str, np.ndarray]) -> np.ndarray:
    """The mean of every tree's leaf, one tree or many. The trees compare 32-bit numbers with
    their thresholds, so the matrix is rounded to 32 bits first."""
    matrix = matrix_of(facts, columns)
    if "ranks" in arrays:
        for place, name in enumerate(facts["predictors"]):
            if name in facts["levels"]:
                matrix[:, place] = arrays["ranks"][place, matrix[:, place].astype(int)]
    matrix = matrix.astype(np.float32)
    total = np.zeros((len(matrix), arrays["leaf_values"].shape[1]))
    for root in arrays["roots"]:
        total += arrays["leaf_values"][leaves_of(arrays, matrix, root)]
    mean = total / len(arrays["roots"])
    if facts["classes"]:
        return class_chances_of(arrays, facts, mean)
    return mean[:, 0]


def predict_boosted(arrays: dict[str, np.ndarray], facts: dict[str, object],
                    columns: dict[str, np.ndarray]) -> np.ndarray:
    """The sum of the starting value and every tree's leaf, put through the model's link. Each
    tree adds to one sum: the only one, or its class's."""
    matrix = matrix_of(facts, columns)
    sums = np.tile(arrays["start"], (len(matrix), 1))
    for root, output in zip(arrays["roots"], arrays["tree_outputs"]):
        sums[:, output] += arrays["leaf_values"][leaves_of(arrays, matrix, root)]
    if not facts["classes"]:
        return linked_values_of(facts, sums[:, 0])
    if facts["link"] == "logistic":
        yes = logistic(sums[:, 0])
        return class_chances_of(arrays, facts, np.column_stack([1 - yes, yes]))
    return class_chances_of(arrays, facts, softmax(sums))


def neighbour_points_of(arrays: dict[str, np.ndarray], facts: dict[str, object],
                        columns: dict[str, np.ndarray]) -> np.ndarray:
    """Each row where kNN measures its distances: every design column scaled, or their
    principal components. The steps are in the fit's own order, so equal rows stay equal to
    the last digit."""
    points = (design_columns_of(facts, columns) - arrays["midpoint"]) / arrays["half_range"]
    points = (points - arrays["mean"]) / arrays["scale"]
    if "component_weights" in arrays:
        return points @ arrays["component_weights"]
    return points


def keep_if_nearer(kept_gaps: np.ndarray, kept_places: np.ndarray, rows: np.ndarray,
                   gaps: np.ndarray, places: np.ndarray) -> None:
    """Offer one training row to each of `rows`, which keeps it in place of its farthest one
    where it is nearer. A row's kept ones lie as a heap, the farthest first and each nearer
    than the one above it, so which of two equally far ones goes is scikit-learn's choice."""
    nearer = gaps < kept_gaps[rows, 0]
    rows, gaps, places = rows[nearer], gaps[nearer], places[nearer]
    spots = np.zeros(len(rows), dtype=int)
    last = kept_gaps.shape[1] - 1
    sinking = np.flatnonzero(2 * spots + 1 <= last)
    while len(sinking):
        row = rows[sinking]
        left = 2 * spots[sinking] + 1
        right = np.minimum(left + 1, last)
        below = np.where(kept_gaps[row, left] >= kept_gaps[row, right], left, right)
        farther = kept_gaps[row, below] > gaps[sinking]
        sinking, row, below = sinking[farther], row[farther], below[farther]
        kept_gaps[row, spots[sinking]] = kept_gaps[row, below]
        kept_places[row, spots[sinking]] = kept_places[row, below]
        spots[sinking] = below
        sinking = sinking[2 * below + 1 <= last]
    kept_gaps[rows, spots] = gaps
    kept_places[rows, spots] = places


def offer_in_order(kept_gaps: np.ndarray, kept_places: np.ndarray, rows: np.ndarray,
                   gaps: np.ndarray, places: np.ndarray) -> None:
    """Offer each of `rows` the training rows of its own line of `places`, in their order. One
    no nearer than the row's farthest at the start is never kept, so it is passed over."""
    lines, across = np.nonzero(gaps < kept_gaps[rows, 0][:, None])
    offers = np.bincount(lines, minlength=len(rows))
    turns = np.arange(len(lines)) - np.repeat(np.cumsum(offers) - offers, offers)
    by_turn = np.argsort(turns, kind="stable")
    ends = np.cumsum(np.bincount(turns))
    for start, end in zip([0, *ends[:-1]], ends):
        line, place = lines[by_turn[start:end]], across[by_turn[start:end]]
        keep_if_nearer(kept_gaps, kept_places, rows[line], gaps[line, place],
                       places[line, place])


def box_gaps_of(arrays: dict[str, np.ndarray], points: np.ndarray, nodes: np.ndarray
                ) -> np.ndarray:
    """Each point's squared distance to the nearest edge of its node's box, 0 inside it."""
    total = np.zeros(len(points))
    for column in range(points.shape[1]):
        values = points[:, column]
        under = np.maximum(arrays["box_low"][nodes, column] - values, 0)
        over = np.maximum(values - arrays["box_high"][nodes, column], 0)
        total += (under + over) ** 2
    return total


def offer_leaves(arrays: dict[str, np.ndarray], points: np.ndarray, rows: np.ndarray,
                 leaves: np.ndarray, kept_gaps: np.ndarray, kept_places: np.ndarray) -> None:
    """Offer each of `rows` every training row of its leaf, in the leaf's order."""
    starts, ends = arrays["node_start"][leaves], arrays["node_end"][leaves]
    steps = np.arange((ends - starts).max(initial=0))
    places = np.minimum(starts[:, None] + steps, ends[:, None] - 1)
    gaps = np.zeros(places.shape)
    for column in range(points.shape[1]):
        gaps += (points[rows, column][:, None] - arrays["training"][places, column]) ** 2
    gaps[starts[:, None] + steps >= ends[:, None]] = np.inf
    offer_in_order(kept_gaps, kept_places, rows, gaps, places)


def nearest_by_tree(arrays: dict[str, np.ndarray], points: np.ndarray, count: int
                    ) -> np.ndarray:
    """The places of each point's `count` nearest training rows. Every point walks the tree of
    boxes at once, the nearer of a node's two boxes first, and skips a box farther than its
    farthest kept row. The boxes under node n are nodes 2n + 1 and 2n + 2."""
    kept_gaps = np.full((len(points), count), np.inf)
    kept_places = np.zeros((len(points), count), dtype=int)
    depth = int(np.log2(len(arrays["node_start"]) + 1)) + 2
    waiting = np.zeros((len(points), depth), dtype=int)
    waiting_gaps = np.zeros((len(points), depth))
    waiting_gaps[:, 0] = box_gaps_of(arrays, points, waiting[:, 0])
    left_to_visit = np.ones(len(points), dtype=int)
    walking = np.arange(len(points))
    while len(walking):
        left_to_visit[walking] -= 1
        top = left_to_visit[walking]
        nodes = waiting[walking, top]
        near = waiting_gaps[walking, top] <= kept_gaps[walking, 0]
        is_leaf = arrays["is_leaf"][nodes]
        offer_leaves(arrays, points, walking[near & is_leaf], nodes[near & is_leaf],
                     kept_gaps, kept_places)
        rows, first = walking[near & ~is_leaf], 2 * nodes[near & ~is_leaf] + 1
        gaps = np.column_stack([box_gaps_of(arrays, points[rows], first),
                                box_gaps_of(arrays, points[rows], first + 1)])
        nearer = (gaps[:, 1] < gaps[:, 0]).astype(int)
        for side in (1 - nearer, nearer):
            waiting[rows, left_to_visit[rows]] = first + side
            waiting_gaps[rows, left_to_visit[rows]] = gaps[np.arange(len(rows)), side]
            left_to_visit[rows] += 1
        walking = walking[left_to_visit[walking] > 0]
    return kept_places


def squared_lengths_of(points: np.ndarray) -> np.ndarray:
    """The sum of each row's squares, by the matrix library's dot product."""
    return (points[:, None, :] @ points[:, :, None]).ravel()


def products_of(points: np.ndarray, block: np.ndarray) -> np.ndarray:
    """Each point times each row of `block`, in pieces small enough for the matrix library to
    work out in one thread: several threads round the last digit differently. OpenBLAS, the
    usual one, shares out a product of more than about 262,000 multiplications, so a piece
    stays under 200,000: 16 points by a multiple of 16 rows of `block`, at least 16."""
    fitting = 200_000 // (16 * points.shape[1])
    across = max(16, fitting - fitting % 16)
    products = np.empty((len(points), len(block)))
    for row in range(0, len(points), 16):
        for column in range(0, len(block), across):
            products[row:row + 16, column:column + across] = (
                points[row:row + 16] @ block[column:column + across].T)
    return products


def nearest_of_all(arrays: dict[str, np.ndarray], points: np.ndarray, count: int
                   ) -> np.ndarray:
    """The places of each point's `count` nearest training rows, every one measured. Rows
    equally near can differ in the last digit, by the matrix library's rounding, and that
    digit picks between them. So the distances are worked out in scikit-learn's own steps, on
    blocks of 256 rows by 256. Tested on Windows with scikit-learn 1.5.2 and 1.9.1, the rows
    picked were the same. Another matrix library or processor could pick another of the rows
    equally near."""
    training = arrays["training"]
    point_lengths, training_lengths = squared_lengths_of(points), squared_lengths_of(training)
    kept_gaps = np.full((len(points), count), np.inf)
    kept_places = np.zeros((len(points), count), dtype=int)
    for start in range(0, len(training), 256):
        block = np.arange(start, min(start + 256, len(training)))
        gaps = -2 * products_of(points, training[block])
        gaps += point_lengths[:, None]
        gaps += training_lengths[block]
        offer_in_order(kept_gaps, kept_places, np.arange(len(points)), np.maximum(gaps, 0),
                       np.broadcast_to(block, gaps.shape))
    return kept_places


def neighbours_answer_of(arrays: dict[str, np.ndarray], facts: dict[str, object],
                         places: np.ndarray) -> np.ndarray:
    """The mean of the nearest training rows' Target, or their share of each class."""
    answers = arrays["training_target"][places]
    if not facts["classes"]:
        return answers.mean(axis=1)
    shares = [(answers == code).mean(axis=1) for code in range(len(arrays["class_codes"]))]
    return class_chances_of(arrays, facts, np.column_stack(shares))


def predict_neighbours_tree(arrays: dict[str, np.ndarray], facts: dict[str, object],
                            columns: dict[str, np.ndarray]) -> np.ndarray:
    """kNN's value or chances, its nearest rows found through the tree, 10,000 rows at a
    time."""
    points = neighbour_points_of(arrays, facts, columns)
    parts = []
    for start in range(0, len(points), 10_000):
        places = nearest_by_tree(arrays, points[start:start + 10_000], facts["neighbours"])
        parts.append(neighbours_answer_of(arrays, facts, places))
    return np.concatenate(parts)


def predict_neighbours_all(arrays: dict[str, np.ndarray], facts: dict[str, object],
                           columns: dict[str, np.ndarray]) -> np.ndarray:
    """kNN's value or chances, each row measured against every training row, 256 rows at a
    time."""
    points = neighbour_points_of(arrays, facts, columns)
    parts = []
    for start in range(0, len(points), 256):
        places = nearest_of_all(arrays, points[start:start + 256], facts["neighbours"])
        parts.append(neighbours_answer_of(arrays, facts, places))
    return np.concatenate(parts)


def predict_cox(arrays: dict[str, np.ndarray], facts: dict[str, object],
                columns: dict[str, np.ndarray]) -> np.ndarray:
    """One column for each of `facts["outputs"]`: the row's risk, then its share without the
    event at each horizon. A level cox didn't keep is read as the one it pools them into."""
    values = []
    for name, level in facts["terms"]:
        if name in facts["levels"]:
            text = np.asarray(columns[name], dtype=str)
            text = np.where(np.isin(text, facts["levels"][name]), text, facts["pooled"][name])
            values.append((text == level).astype(np.float64))
        else:
            values.append(measure_values_of(name, columns))
    risk = (np.column_stack(values) - arrays["centres"]) @ arrays["coefficients"]
    shares = [share ** np.exp(risk) for share in arrays["baseline_shares"]]
    return np.column_stack([risk, *shares])


# The functions each form's text holds, in order, the one that predicts last.
_DESIGN = (measure_values_of, level_codes_of, straightened_values_of, design_columns_of)
_MATRIX = (measure_values_of, level_codes_of, matrix_of)
_NEIGHBOURS = (*_DESIGN, class_chances_of, neighbour_points_of, neighbours_answer_of,
               keep_if_nearer, offer_in_order)
FORM_CODE: dict[str, tuple[Callable[..., object], ...]] = {
    "share": (predict_share,),
    "linear": (*_DESIGN, logistic, softmax, linked_values_of, predict_linear),
    "ordered": (*_DESIGN, logistic, predict_ordered),
    "normal": (*_DESIGN, softmax, class_chances_of, predict_normal),
    "normal_directions": (*_DESIGN, softmax, class_chances_of, predict_normal_directions),
    "calibrated": (*_DESIGN, logistic, class_chances_of, calibrated_chances_of,
                   predict_calibrated),
    "kernel_linear": (*_DESIGN, kernel_columns_of, predict_kernel_linear),
    "kernel_calibrated": (*_DESIGN, logistic, class_chances_of, calibrated_chances_of,
                          kernel_columns_of, predict_kernel_calibrated),
    "forest": (*_MATRIX, class_chances_of, leaves_of, predict_forest),
    "boosted": (*_MATRIX, logistic, softmax, linked_values_of, class_chances_of, leaves_of,
                predict_boosted),
    "neighbours_tree": (*_NEIGHBOURS, box_gaps_of, offer_leaves, nearest_by_tree,
                        predict_neighbours_tree),
    "neighbours_all": (*_NEIGHBOURS, squared_lengths_of, products_of, nearest_of_all,
                       predict_neighbours_all),
    "cox": (measure_values_of, predict_cox),
}


def predicting_code_of(facts: dict[str, object]) -> str:
    """The text of the code that predicts from the weights whose JSON file holds `facts`. It
    imports numpy alone and defines `predict(arrays, facts, columns)`, which reads the .npz
    file's arrays by name, the JSON file, and a dict of each Predictor's values by name. It
    returns a value or a chance of yes for each row, a row of each class's chance, or for cox a
    column for each of `facts["outputs"]`."""
    functions = FORM_CODE[facts["form"]]
    parts = ["import numpy as np\n", *(inspect.getsource(each) for each in functions),
             f"predict = {functions[-1].__name__}\n"]
    return "\n\n".join(parts)


# --- Writing the two files --------------------------------------------------------------------


def write_weights(path: Path, fit: FittedModel, rows: ModelRows | None) -> dict[str, str]:
    """Write `fit`'s weights beside its saved model file `path`, and return each file's
    SHA-256 by its name. `rows` are the rows it was fitted on, or None for cox, which reads a
    follow-up instead."""
    facts: dict[str, object] = {"model": fit.row, "predictor_set": fit.predictor_set,
                                "predictors": list(fit.predictors)}
    if rows is None:
        facts |= {"target_type": TIME_TO_EVENT, "classes": [], "settings": {}}
    else:
        facts |= {"target": rows.target, "target_type": rows.target_type,
                  "classes": list(rows.classes), "settings": settings_of(rows, fit.row)}
        if fit.row == BAYESIAN_NETWORK_ROW:
            # The graph's own regression, on the rows of the graph's columns.
            fit = fit.estimator
            if rows.graph_rows is not None:
                rows = rows.graph_rows
        facts["levels"] = {name: list(rows.levels[name]) for name in fit.predictors
                           if name in rows.levels}
    if fit.straightened:
        facts["straightened"] = fit.straightened
    arrays, form_facts = WEIGHTS_OF[fit.row](fit, rows)
    facts |= form_facts
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        arrays_file = Path(folder) / path.with_suffix(ARRAYS_ENDING).name
        facts_file = Path(folder) / path.with_suffix(FACTS_ENDING).name
        np.savez_compressed(arrays_file, **arrays)
        facts_file.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8", newline="\n")
        hashes = {}
        for file in (arrays_file, facts_file):
            hashes[file.name] = hash_of_file(file)
            file.replace(path.parent / file.name)
    return hashes


def has_weights(row: str) -> bool:
    """Whether the model `row` is one whose weights `write_weights` can write."""
    return row in WEIGHTS_OF or row == BAYESIAN_NETWORK_ROW


def _baseline_weights(fit: FittedModel, rows: ModelRows
                      ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The median, the chance of yes, or each class's share."""
    answer = fit.estimator
    if rows.target_type == "boolean":
        answer = answer[1:]
    return {"answer": answer}, {"form": "share"}


def _sum_weights(row: str, intercept: float, coefficients: np.ndarray
                 ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """A constant and coefficients, in the design's order, with the link of the model `row`."""
    return ({"intercept": np.asarray(intercept), "coefficients": np.asarray(coefficients)},
            {"form": "linear", "link": LINKS[row]})


def _regression_weights(fit: FittedModel, rows: ModelRows
                        ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """A regression's constant and coefficients."""
    coefficients = fit.estimator.coefficients
    return _sum_weights(fit.row, coefficients[0], coefficients[1:])


def _quantile_weights(fit: FittedModel, rows: ModelRows
                      ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """A quantile regression's constant and coefficients, which are all it keeps."""
    return _sum_weights(fit.row, fit.estimator[0], fit.estimator[1:])


def _log_ols_weights(fit: FittedModel, rows: ModelRows
                     ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The constant and coefficients of the regression on the Target's log. Smearing multiplies
    the exponential, so its log joins the constant: the saved `intercept` is the Model card's
    constant plus the log of its `smearing`."""
    coefficients = fit.estimator.fit.coefficients
    smearing = np.mean(np.exp(fit.estimator.residuals))
    return _sum_weights(fit.row, coefficients[0] + np.log(smearing), coefficients[1:])


def _on_every_term(fit: FittedModel, coefficients: np.ndarray, terms: int) -> np.ndarray:
    """`coefficients`, a row for each term the fit kept, with a row of 0 for each it left out
    since it repeats the others."""
    if fit.selected_terms is None:
        return coefficients
    every_term = np.zeros((terms, *coefficients.shape[1:]))
    every_term[list(fit.selected_terms)] = coefficients
    return every_term


def _multinomial_weights(fit: FittedModel, rows: ModelRows
                         ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Each class's constant and coefficients, all 0 for the first class."""
    against_first = _on_every_term(fit, np.asarray(fit.estimator.params),
                                   len(_terms_of(rows, fit.predictors)))
    every_class = np.column_stack([np.zeros(len(against_first)), against_first])
    return ({"intercept": every_class[0], "coefficients": every_class[1:]},
            {"form": "linear", "link": "softmax"})


def _ordered_weights(fit: FittedModel, rows: ModelRows
                     ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The coefficients, and each level's cut points from minus infinity to infinity."""
    model, params = fit.estimator.model, np.asarray(fit.estimator.params)
    slopes = params[:len(params) - (len(rows.classes) - 1)]
    terms = len(_terms_of(rows, fit.predictors)) - 1  # The cut points stand for the constant.
    return ({"coefficients": _on_every_term(fit, slopes, terms),
             "cut_points": model.transform_threshold_params(params)}, {"form": "ordered"})


def _scaler_arrays(scaler: StandardScaler) -> dict[str, np.ndarray]:
    """What a scaler takes from each column and divides it by."""
    return {"mean": scaler.mean_, "scale": scaler.scale_}


def _straight_line_arrays(model: LinearSVR) -> dict[str, np.ndarray]:
    """A scikit-learn straight line's constant and coefficients."""
    return {"intercept": np.asarray(np.ravel(model.intercept_)[0]),
            "coefficients": np.ravel(model.coef_)}


def _scaled_line_weights(fit: FittedModel, rows: ModelRows
                         ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Elastic net's and the linear SVR's scaler, constant and coefficients."""
    scaler, line = fit.estimator[0], fit.estimator[-1]
    return (_scaler_arrays(scaler) | _straight_line_arrays(line),
            {"form": "linear", "link": "identity"})


def _lda_weights(fit: FittedModel, rows: ModelRows
                 ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """LDA's straight lines: one for the chance of the second class, or one for each class."""
    if rows.target_type == "boolean":
        return _straight_line_arrays(fit.estimator), {"form": "linear", "link": "logistic"}
    slopes, intercepts = fit.estimator.coef_.T, fit.estimator.intercept_
    if len(rows.classes) == 2:
        # One line for two classes: the first class's is 0.
        slopes = np.column_stack([np.zeros(len(slopes)), slopes])
        intercepts = np.concatenate([[0.0], intercepts])
    return ({"intercept": intercepts, "coefficients": slopes},
            {"form": "linear", "link": "softmax"})


def _naive_bayes_weights(fit: FittedModel, rows: ModelRows
                         ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Each class's mean and variance of each design column, and its score at its mean."""
    model = fit.estimator
    with np.errstate(divide="ignore"):  # A class with no Training row has a share of 0.
        constants = np.log(model.class_prior_)
    constants -= 0.5 * np.log(2 * np.pi * model.var_).sum(axis=1)
    return ({"means": model.theta_, "variances": model.var_, "constants": constants,
             "class_codes": model.classes_.astype(int)}, {"form": "normal"})


def _qda_weights(fit: FittedModel, rows: ModelRows
                 ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Each class's mean, its directions divided by its spread along each, and its score at
    its mean."""
    model = fit.estimator
    width = model.means_.shape[1]
    directions = np.zeros((len(model.classes_), width, width))
    constants = np.log(model.priors_)
    for place, (rotation, spreads) in enumerate(
            zip(model.rotations_, model.scalings_, strict=True)):
        directions[place, :, :len(spreads)] = rotation * spreads ** -0.5
        constants[place] -= 0.5 * np.log(spreads).sum()
    return ({"means": model.means_, "directions": directions, "constants": constants,
             "class_codes": model.classes_.astype(int)}, {"form": "normal_directions"})


def _calibrated_arrays(model: CalibratedClassifierCV) -> dict[str, np.ndarray]:
    """Each calibration fold's straight lines and the sigmoid each is put through."""
    coefficients, intercepts, slopes, sigmoid_intercepts = [], [], [], []
    for fold in model.calibrated_classifiers_:
        coefficients.append(fold.estimator.coef_.T)
        intercepts.append(fold.estimator.intercept_)
        slopes.append([sigmoid.a_ for sigmoid in fold.calibrators])
        sigmoid_intercepts.append([sigmoid.b_ for sigmoid in fold.calibrators])
    return {"fold_coefficients": np.array(coefficients),
            "fold_intercepts": np.array(intercepts), "sigmoid_slopes": np.array(slopes),
            "sigmoid_intercepts": np.array(sigmoid_intercepts),
            "class_codes": model.classes_.astype(int)}


def _linear_svm_weights(fit: FittedModel, rows: ModelRows
                        ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The linear SVM's scaler, and its calibration folds."""
    scaler, model = fit.estimator[0], fit.estimator[-1]
    return _scaler_arrays(scaler) | _calibrated_arrays(model), {"form": "calibrated"}


def _kernel_svm_weights(fit: FittedModel, rows: ModelRows
                        ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The kernel's own rows and mix, each kernel column's mean and spread, and the linear
    model on them."""
    columns, model = fit.estimator.columns, fit.estimator.model
    arrays = _scaler_arrays(columns.design_scaler) | {
        "kernel_rows": columns.kernel.components_, "kernel_mix": columns.kernel.normalization_,
        "column_mean": columns.column_mean, "column_spread": columns.column_spread}
    gamma = float(columns.kernel.gamma)
    if isinstance(model, LinearSVR):
        return arrays | _straight_line_arrays(model), {"form": "kernel_linear", "gamma": gamma}
    return arrays | _calibrated_arrays(model), {"form": "kernel_calibrated", "gamma": gamma}


def _joined_trees(trees: list[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    """Every tree's nodes in one list, each tree starting at its root and pointing to its
    nodes there."""
    sizes = [len(tree["feature"]) for tree in trees]
    roots = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    joined = {}
    for name in trees[0]:
        joined[name] = np.concatenate([tree[name] for tree in trees])
    offsets = np.repeat(roots, sizes)
    for name in ("left", "right"):
        joined[name] = (joined[name] + offsets).astype(np.int32)
    return joined | {"roots": roots}


def _forest_arrays(estimators: list[object], classes: np.ndarray | None
                   ) -> dict[str, np.ndarray]:
    """The nodes of scikit-learn's decision trees `estimators`, a leaf's value its mean or its
    share of each class."""
    trees = []
    for each in estimators:
        tree = each.tree_
        inner = tree.children_left >= 0
        trees.append({
            "feature": np.where(inner, tree.feature, -1).astype(np.int32),
            "threshold": np.where(inner, tree.threshold, 0.0),
            "left": np.where(inner, tree.children_left, 0),
            "right": np.where(inner, tree.children_right, 0),
            "leaf_values": np.where(inner[:, None], 0.0, tree.value[:, 0, :])})
    arrays = _joined_trees(trees)
    if classes is not None:
        arrays["class_codes"] = classes.astype(int)
    return arrays


def _classes_seen_by(estimator: object, rows: ModelRows) -> np.ndarray | None:
    """The codes of the classes a scikit-learn model was fitted on, None for a number."""
    if rows.target_type in NUMBER_TYPES:
        return None
    return estimator.classes_


def _random_forest_weights(fit: FittedModel, rows: ModelRows
                           ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The random forest's trees."""
    forest = fit.estimator
    return (_forest_arrays(forest.estimators_, _classes_seen_by(forest, rows)),
            {"form": "forest"})


def _shallow_tree_weights(fit: FittedModel, rows: ModelRows
                          ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The shallow tree, a forest of one, and each category's levels' ranks by code, a row for
    each Predictor."""
    tree, ranks = fit.estimator.tree, fit.estimator.ranks
    arrays = _forest_arrays([tree], _classes_seen_by(tree, rows))
    if ranks:
        most_levels = max(len(each) for each in ranks.values())
        arrays["ranks"] = np.zeros((len(fit.predictors), most_levels))
        for place, name in enumerate(fit.predictors):
            if name in ranks:
                arrays["ranks"][place, :len(ranks[name])] = ranks[name]
    return arrays, {"form": "forest"}


def _gradient_boosting_weights(fit: FittedModel, rows: ModelRows
                               ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Gradient boosting's trees, each with the sum it adds to, and for each split of a
    category the levels it sends left."""
    model = fit.estimator
    by_level = np.zeros(len(fit.predictors), dtype=bool)
    if model.is_categorical_ is not None:
        by_level = np.asarray(model.is_categorical_, dtype=bool)
    # scikit-learn puts the categories before the measures, and numbers each category's levels
    # by those its sample held.
    order = np.concatenate([np.flatnonzero(by_level), np.flatnonzero(~by_level)])
    held_levels = []
    if by_level.any():
        held_levels = model._preprocessor.named_transformers_["encoder"].categories_
    trees, left_levels, outputs = [], [], []
    most_levels = max([len(rows.levels[name]) for name in fit.predictors
                       if name in rows.levels], default=0)
    for predictors in model._predictors:
        for output, predictor in enumerate(predictors):
            nodes = predictor.nodes
            inner = nodes["is_leaf"] == 0
            splits_levels = inner & (nodes["is_categorical"] == 1)
            level_split = np.full(len(nodes), -1, dtype=np.int32)
            level_split[splits_levels] = len(left_levels) + np.arange(splits_levels.sum())
            left_levels += [
                _levels_sent_left(node, predictor.raw_left_cat_bitsets,
                                  held_levels[node["feature_idx"]], most_levels)
                for node in nodes[splits_levels]]
            trees.append({
                "feature": np.where(inner, order[nodes["feature_idx"]], -1).astype(np.int32),
                "threshold": np.where(inner & ~splits_levels, nodes["num_threshold"], 0.0),
                "left": np.where(inner, nodes["left"], 0),
                "right": np.where(inner, nodes["right"], 0),
                "leaf_values": np.where(inner, 0.0, nodes["value"]),
                "level_split": level_split})
            outputs.append(output)
    arrays = _joined_trees(trees) | {"start": np.ravel(model._baseline_prediction),
                                     "tree_outputs": np.array(outputs, dtype=np.int32)}
    if left_levels:
        arrays["left_levels"] = np.array(left_levels)
    if rows.target_type not in NUMBER_TYPES:
        arrays["class_codes"] = model.classes_.astype(int)
    return arrays, {"form": "boosted", "link": _boosting_link_of(rows, len(arrays["start"]))}


def _boosting_link_of(rows: ModelRows, outputs: int) -> str:
    """What turns gradient boosting's sums into its prediction."""
    if rows.target_type == "numeric":
        return "identity"
    if rows.target_type == "integer":
        return "log"
    if outputs == 1:
        return "logistic"
    return "softmax"


def _levels_sent_left(node: np.void, left_bits: np.ndarray, held: np.ndarray,
                      most_levels: int) -> np.ndarray:
    """Whether a split of a category sends each level, by its code, left. `left_bits` marks the
    sample's levels `held` that go left, 32 to a number. A level the sample didn't hold goes
    where a missing value would."""
    sent_left = np.full(most_levels, bool(node["missing_go_to_left"]))
    numbers = np.arange(len(held))
    bits = left_bits[node["bitset_idx"]][numbers // 32] >> (numbers % 32).astype(np.uint32)
    sent_left[held.astype(int)] = (bits & 1).astype(bool)
    return sent_left


def _neighbour_scales_of(space: NeighbourSpace) -> dict[str, np.ndarray]:
    """What scales each design column for kNN, and the weights of its principal components
    where the space reads them. A level's 0/1 column has no midpoint or half range to take."""
    midpoints, half_ranges, means, scales = [], [], [], []
    for predictor in space._predictors:
        scale = predictor.scale
        if isinstance(scale, _NumberScale):
            midpoints.append(scale.midpoint)
            half_ranges.append(scale.half_range)
            means.append(scale.mean)
            scales.append(scale.deviation)
        else:
            midpoints += [0.0] * predictor.width
            half_ranges += [1.0] * predictor.width
            means += scale.shares.tolist()
            scales += scale.deviations.tolist()
    arrays = {"midpoint": np.array(midpoints), "half_range": np.array(half_ranges),
              "mean": np.array(means), "scale": np.array(scales)}
    if space._weights is not None:
        arrays["component_weights"] = space._weights
    return arrays


def _knn_weights(fit: FittedModel, rows: ModelRows
                 ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """kNN's Training rows and their Target, in the order its search visits them, and the
    search's tree of boxes where it has one."""
    model = fit.estimator
    arrays = _neighbour_scales_of(fit.neighbour_space)
    facts = {"neighbours": int(model.n_neighbors)}
    if rows.target_type not in NUMBER_TYPES:
        arrays["class_codes"] = model.classes_.astype(int)
    if model._fit_method != "kd_tree":
        return (arrays | {"training": model._fit_X, "training_target": model._y},
                facts | {"form": "neighbours_all"})
    training, order, nodes, boxes = (np.asarray(each) for each in model._tree.get_arrays())
    return (arrays | {
        "training": training[order], "training_target": model._y[order],
        "node_start": nodes["idx_start"], "node_end": nodes["idx_end"],
        "is_leaf": nodes["is_leaf"].astype(bool), "box_low": boxes[0], "box_high": boxes[1],
    }, facts | {"form": "neighbours_tree"})


def _cox_weights(fit: FittedModel, rows: None
                 ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """cox's coefficients, each term's centre and the reference Unit's shares, with the levels
    it kept and the name it pools the others into."""
    cox = fit.estimator
    categories = cox.terms.categories
    return (
        {"coefficients": cox.coefficients, "centres": cox.terms.centres,
         "baseline_shares": np.array(list(cox.baseline.values()))},
        {"form": "cox", "terms": [list(term) for term in cox.terms.terms],
         "levels": {name: list(each.kept) for name, each in categories.items()},
         "pooled": {name: each.other for name, each in categories.items()},
         "outputs": ["risk", *(f"share_without_event_{day}_days" for day in cox.baseline)]})


# What writes each model's arrays and the facts only its form needs, by the model's row.
WEIGHTS_OF: dict[str, Callable[[FittedModel, ModelRows | None],
                               tuple[dict[str, np.ndarray], dict[str, object]]]] = {
    "baseline": _baseline_weights,
    "ols": _regression_weights,
    "logit": _regression_weights,
    "poisson": _regression_weights,
    "gamma_regression": _regression_weights,
    "negative_binomial_regression": _regression_weights,
    "robust_regression": _regression_weights,
    "quantile_median": _quantile_weights,
    "quantile_p90": _quantile_weights,
    "log_ols": _log_ols_weights,
    "multinomial_logit": _multinomial_weights,
    "ordered_logit": _ordered_weights,
    "elastic_net": _scaled_line_weights,
    "linear_svr": _scaled_line_weights,
    "lda": _lda_weights,
    "naive_bayes": _naive_bayes_weights,
    "qda": _qda_weights,
    "linear_svm": _linear_svm_weights,
    KERNEL_SVM: _kernel_svm_weights,
    "random_forest": _random_forest_weights,
    "shallow_tree": _shallow_tree_weights,
    "gradient_boosting": _gradient_boosting_weights,
    "knn": _knn_weights,
    "cox": _cox_weights,
}
