"""Find Markov blankets and estimate an undirected graph of partial correlations."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
from sklearn.covariance import GraphicalLassoCV
from sklearn.model_selection import GroupKFold

from .cache import stated_sample
from .graph import CausalGraph, columns_of
from .graph_data import CrossProductTable, PartialCorrelation, normal_scores_of
from .graph_data import partial_correlation
from .records import Sample, UndirectedEdge
from .text import number_text

# The most Training rows used for the Gaussian graphical model's fit.
GRAPHICAL_LASSO_ROWS = 200_000
# The number of Unit-grouped folds that choose its penalty.
GRAPHICAL_LASSO_FOLDS = 5
# Edges with an absolute partial correlation below this threshold are hidden.
VISIBLE_PARTIAL_CORRELATION = 0.02


@dataclass(frozen=True, kw_only=True)
class MarkovBlanket:
    """Predictors selected on Training, with measurements by Predictor on Validation.

    `found_children` lists Predictors whose Training associations suggest they
    could be effects of the Target.
    """

    predictors: list[str]
    found_children: list[str]
    validation: dict[str, PartialCorrelation]


@dataclass(frozen=True, kw_only=True)
class BlanketComparison:
    """The data's and drawn graph's Markov blankets compared by column."""

    both: list[str]
    only_in_graph: list[str]
    only_in_data: list[str]
    sentence: str


@dataclass(frozen=True, kw_only=True)
class GaussianGraphicalModel:
    """The columns fitted, their visible edges, and the Training sample the fit reads.

    `sample.rows` gives zero-based positions in the `training` array. Use
    `training[sample.rows]` to get the original column positions before dropping rows
    with missing or non-finite values. `rows` counts the complete sampled rows.
    `penalty` is the chosen penalty, or None when the fit could not run.
    """

    columns: list[str]
    edges: list[UndirectedEdge]
    sample: Sample
    rows: int
    penalty: float | None
    why_not_fitted: str | None = None


def markov_blanket_of(training: CrossProductTable, validation: CrossProductTable, *,
                      target: str, predictors: list[str]) -> MarkovBlanket:
    """Grow and shrink the Target's blanket on Training.

    The search uses Incremental Association Markov Blanket (IAMB). On Validation,
    it measures each kept Predictor after adjusting for the other kept Predictors.
    For example, given two number arrays and the row positions for each part:

        columns = {"delay": delay, "staff": staff}
        nodes = {"Delay": ["delay"], "Staff": ["staff"]}
        train = graph_data.cross_product_table(columns, nodes, nominal=[], level=0.95,
                                               part="Training", rows=training_rows)
        valid = graph_data.cross_product_table(columns, nodes, nominal=[], level=0.95,
                                               part="Validation", rows=validation_rows)
        blanket = markov_blanket_of(train, valid, target="delay", predictors=["staff"])
    """
    candidates = [name for name in dict.fromkeys(predictors) if name != target]
    marginal = {name: partial_correlation(training, [target], [name], [])
                for name in candidates}
    blanket: list[str] = []
    strongest = _strongest_link(marginal.items())
    while strongest is not None:
        blanket.append(strongest)
        candidates.remove(strongest)
        tested = ((name, partial_correlation(training, [target], [name], blanket))
                  for name in candidates)
        strongest = _strongest_link(tested)

    for name in list(blanket):
        given = [other for other in blanket if other != name]
        if not partial_correlation(training, [target], [name], given).reaches_threshold:
            blanket.remove(name)

    measured = {}
    for name in blanket:
        given = [other for other in blanket if other != name]
        measured[name] = partial_correlation(validation, [target], [name], given)
    unrelated = [name for name in blanket if marginal[name].falls_below_threshold]
    children = _children_of(training, target, blanket, unrelated)
    return MarkovBlanket(predictors=blanket, found_children=children, validation=measured)


def _strongest_link(tested: Iterable[tuple[str, PartialCorrelation]]) -> str | None:
    """The strongest candidate reaching its threshold, in input order at a tie."""
    strongest = None
    strength = 0.0
    for name, measured in tested:
        if measured.reaches_threshold and measured.strength > strength:
            strongest = name
            strength = measured.strength
    return strongest


def _children_of(table: CrossProductTable, target: str, blanket: list[str],
                 unrelated: list[str]) -> list[str]:
    """Each member that reveals a previously below-threshold link to another member."""
    children = []
    for name in blanket:
        for other in unrelated:
            if other == name:
                continue
            measured = partial_correlation(table, [target], [other], [name])
            if measured.reaches_threshold:
                children.append(name)
                break
    return children


def blanket_comparison_of(graph: CausalGraph, *, target: str,
                          blanket: MarkovBlanket) -> BlanketComparison:
    """Compare the Training Predictors with columns of the Target Node's drawn blanket.

    Pass the same Target column name used to find the blanket, such as `target="delay"`
    for a Node named "Delay". The result counts shared columns out of all distinct
    columns across both blankets and gives Validation measurements for links found
    only by the Training search.
    """
    drawn = _drawn_blanket(graph, target)
    found = set(blanket.predictors)
    both = [name for name in drawn if name in found]
    only_in_graph = [name for name in drawn if name not in found]
    only_in_data = [name for name in blanket.predictors if name not in drawn]
    total = len(both) + len(only_in_graph) + len(only_in_data)
    sentence = (f"The data and the drawn graph agree on {number_text(len(both))} "
                f"of {number_text(total)} distinct columns across the two blankets.")
    for name in only_in_data:
        sentence += _extra_link_text(name, blanket.validation[name])
    return BlanketComparison(both=both, only_in_graph=only_in_graph,
                             only_in_data=only_in_data, sentence=sentence)


def _drawn_blanket(graph: CausalGraph, target: str) -> list[str]:
    """Columns of the Target Node's parents, children and the children's other parents."""
    columns = {node.name: columns_of(node) for node in graph.nodes}
    targets = {name for name, names in columns.items() if target in names}
    children = {child for parent, child in graph.edges if parent in targets}
    parents = {parent for parent, child in graph.edges if child in targets or child in children}
    neighbors = (parents | children) - targets
    drawn: dict[str, None] = {}
    for name, names in columns.items():
        if name in neighbors:
            drawn.update(dict.fromkeys(names))
    return list(drawn)


def _extra_link_text(name: str, measured: PartialCorrelation) -> str:
    """A Training link missing from the drawn graph, with its Validation measurement."""
    if measured.why_not_testable is not None:
        return (f" The data finds a link the graph lacks between {name} and the Target. "
                "The Training search selected this link. "
                f"Validation could not measure it because {measured.why_not_testable}.")
    weak_on_validation = (
        " The Validation strength is below its threshold." if measured.falls_below_threshold
        else ""
    )
    return (f" The data finds a link the graph lacks between {name} and the Target "
            f"({number_text(measured.strength)}, {number_text(measured.low)} to "
            f"{number_text(measured.high)}). The Training search selected this link. "
            "The numbers give the Validation strength and confidence interval."
            f"{weak_on_validation}")


def gaussian_graphical_model_of(columns: dict[str, np.ndarray], *, training: np.ndarray,
                                unit_codes: np.ndarray | None, seed: int
                                ) -> GaussianGraphicalModel:
    """Fit a Gaussian graphical model on number columns from the sampled Training positions.

    Supply number arrays in original row order. For example, pass `columns={"delay": delay,
    "staff": staff}`, `training=training_rows` with the original row positions for Training,
    and a fixed `seed`. Pass one `unit_codes` entry per original row, aligned with the column
    arrays. With `unit_codes=None`, each row is its own Unit.

    Choose the penalty on five folds of whole Units. An edge shows a fitted association
    between two columns after adjusting for the other fitted columns.
    """
    sample = stated_sample(len(training), GRAPHICAL_LASSO_ROWS, seed)
    positions = _complete_number_rows(columns, training[sample.rows])
    names, scores = _normal_score_sample(columns, positions)
    rows = len(positions)
    if len(names) < 2:
        return GaussianGraphicalModel(
            columns=names, edges=[], sample=sample, rows=rows, penalty=None,
            why_not_fitted="The Gaussian graphical model needs at least two varying number "
            "columns in the complete sampled Training rows.")

    units = positions
    if unit_codes is not None:
        units = unit_codes[positions]
    if len(np.unique(units)) < GRAPHICAL_LASSO_FOLDS:
        folds_needed = number_text(GRAPHICAL_LASSO_FOLDS)
        return GaussianGraphicalModel(
            columns=names, edges=[], sample=sample, rows=rows, penalty=None,
            why_not_fitted=f"The Gaussian graphical model needs at least {folds_needed} Units "
            "in the complete sampled Training rows.")

    # Pass the actual splits so both supported scikit-learn versions can use the groups
    # without enabling metadata routing. Fit one fold at a time to bound sample copies.
    folds = list(GroupKFold(n_splits=GRAPHICAL_LASSO_FOLDS).split(scores, groups=units))
    if not _columns_vary_in_every_fit(scores, folds):
        return GaussianGraphicalModel(
            columns=names, edges=[], sample=sample, rows=rows, penalty=None,
            why_not_fitted="The Gaussian graphical model needs each number column to vary "
            f"in the fitting rows of all {number_text(GRAPHICAL_LASSO_FOLDS)} Unit folds. "
            "When a held-aside group contains all of a column's variation, the other "
            "groups cannot estimate that column's relationships.")
    estimator = GraphicalLassoCV(cv=folds, n_jobs=1)
    try:
        estimator.fit(scores)
    except (FloatingPointError, np.linalg.LinAlgError):
        return GaussianGraphicalModel(
            columns=names, edges=[], sample=sample, rows=rows, penalty=None,
            why_not_fitted="The Gaussian graphical model could not estimate the adjusted "
            "relationships on the sampled Training rows.")
    if not _penalty_was_scored(estimator):
        return GaussianGraphicalModel(
            columns=names, edges=[], sample=sample, rows=rows, penalty=None,
            why_not_fitted="The Gaussian graphical model could not score its chosen penalty "
            f"on all {number_text(GRAPHICAL_LASSO_FOLDS)} Unit folds.")
    return GaussianGraphicalModel(
        columns=names, edges=_edges_of(names, estimator.precision_), sample=sample,
        rows=rows, penalty=float(estimator.alpha_))


def _complete_number_rows(columns: dict[str, np.ndarray], positions: np.ndarray) -> np.ndarray:
    """Sample positions with a finite value in every supplied number column."""
    complete = np.ones(len(positions), dtype=bool)
    for values in columns.values():
        complete &= np.isfinite(values[positions])
    return positions[complete]


def _normal_score_sample(columns: dict[str, np.ndarray], positions: np.ndarray
                         ) -> tuple[list[str], np.ndarray]:
    """Average ranks for ties, on the normal scale, for each varying complete column."""
    rows = len(positions)
    names = []
    scores = np.empty((rows, len(columns)), order="F")
    if rows:
        for name, values in columns.items():
            sampled = values[positions]
            if sampled.min() == sampled.max():
                continue
            scores[:, len(names)] = normal_scores_of(sampled)
            names.append(name)
    return names, scores[:, :len(names)]


def _penalty_was_scored(estimator: GraphicalLassoCV) -> bool:
    """Whether the chosen penalty has a finite mean across the Unit folds."""
    tried = estimator.cv_results_
    chosen = tried["alphas"] == estimator.alpha_
    return bool(np.isfinite(tried["mean_test_score"][chosen]).any())


def _columns_vary_in_every_fit(scores: np.ndarray,
                              folds: list[tuple[np.ndarray, np.ndarray]]) -> bool:
    """Check each fold's fitting rows once, with one sampled column at a time."""
    for fit_rows, _ in folds:
        for values in scores.T:
            if np.ptp(values[fit_rows]) == 0:
                return False
    return True


def _edges_of(names: list[str], precision: np.ndarray) -> list[UndirectedEdge]:
    """Normalize the negative off-diagonal precision entries to partial correlations."""
    diagonal = np.sqrt(precision.diagonal())
    partial = -precision / np.outer(diagonal, diagonal)
    edges = []
    for index, first in enumerate(names):
        for second in range(index + 1, len(names)):
            strength = float(partial[index, second])
            if abs(strength) >= VISIBLE_PARTIAL_CORRELATION:
                edges.append(UndirectedEdge(first=first, second=names[second],
                                            partial_correlation=strength))
    return edges
