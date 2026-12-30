"""Fold-local Predictor reductions and their replay on other rows, and the space k-nearest
neighbours reads: the design as it is, or as many components as its rows span."""

import math
from dataclasses import FrozenInstanceError
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling
from pandas.testing import assert_frame_equal
from scipy.spatial.distance import cdist, pdist, squareform

from eda_helper import collinearity, predictions, reduction
from eda_helper.refusals import Refused


@pytest.mark.parametrize("model", ["knn", "naive_bayes", "linear_svm", "lda", "qda"])
@pytest.mark.parametrize(("mixed", "expected"), [(False, "pca"), (True, "famd")])
def test_rotation_is_available_for_models_that_try_it_by_default(
    model: str, mixed: bool, expected: str,
) -> None:
    choices = reduction.reduction_choices(model, "boolean", max_vif=1, terms=3, mixed=mixed)
    assert set(choices) == {expected}


@pytest.mark.parametrize(
    ("model", "target_type", "max_vif", "terms", "class_count", "expected"),
    [
        ("shallow_tree", "boolean", 10, 20, 2, set()),
        ("shallow_tree", "boolean", float("inf"), 20, 2, {"cluster_means"}),
        ("logit", "boolean", 10, 100, 2, set()),
        ("logit", "boolean", 10.01, 100, 2, {"cluster_means", "pca"}),
        ("logit", "boolean", 10, 101, 2, {"pca"}),
        ("ols", "numeric", 1, 20, 0, {"pls"}),
        ("poisson", "integer", 1, 20, 0, set()),
        ("multinomial_logit", "categorical", 1, 20, 2, set()),
        ("multinomial_logit", "categorical", 1, 20, 3, {"lda"}),
    ],
)
def test_reduction_choices_use_the_training_vif_term_and_target_limits(
    model: str, target_type: str, max_vif: float, terms: int, class_count: int,
    expected: set[str],
) -> None:
    choices = reduction.reduction_choices(
        model, target_type, max_vif=max_vif, terms=terms, class_count=class_count,
    )
    assert set(choices) == expected


def test_cluster_means_keep_member_names_and_standardize_in_training_units() -> None:
    columns = {
        "temperature": pd.Series([1.0, 1.0, 3.0, 3.0] * 2 + [3.0]),
        "pressure": pd.Series([80.0, 80.0, 120.0, 120.0] * 2 + [140.0]),
        "shift_length": pd.Series([5.0, 9.0, 5.0, 9.0] * 2 + [7.0]),
    }
    training = np.arange(8)
    training_columns = {name: column.iloc[training] for name, column in columns.items()}
    proposals = collinearity.pruning_proposals(
        training_columns, list(columns), [], "table:collinearity",
    )
    groups = [proposal.columns for proposal in proposals]
    assert groups == [["temperature", "pressure"]]
    fit = reduction.fit_reduction(columns, training, method="cluster_means", groups=groups)
    scores = fit.transform(columns, np.array([8, 0, 3]))
    assert scores.shape == (3, 2)
    assert scores["shift_length"].tolist() == [7.0, 5.0, 9.0]
    component = scores.columns.drop("shift_length").item()
    members = fit.loadings[fit.loadings["component"] == component]
    assert set(members["predictor"]) == {"temperature", "pressure"}
    # The new row is one Training standard deviation above the temperature mean
    # and two above the pressure mean, giving a mean score of 1.5.
    np.testing.assert_allclose(scores[component], [1.5, -1.0, 1.0])


@pytest.mark.parametrize(("correlation", "n_components"), [(0.78, 2), (0.84, 1)])
def test_pca_keeps_the_smallest_training_basis_explaining_at_least_ninety_percent(
    correlation: float, n_components: int,
) -> None:
    first = np.array([-1.0, -1.0, 1.0, 1.0])
    independent = np.array([-1.0, 1.0, -1.0, 1.0])
    second = correlation * first + np.sqrt(1 - correlation**2) * independent
    columns = {
        "temperature": pd.Series([*first, 6.0, 2.0]),
        "pressure": pd.Series([*second, 2.0, 6.0]),
    }
    training = np.arange(4)
    fit = reduction.fit_reduction(columns, training, method="pca")
    training_scores = fit.transform(columns, training)
    assert training_scores.shape == (4, n_components)
    # Both Training columns have unit variance and the first axis follows their sum.
    retained = training_scores.to_numpy().var(axis=0).sum() / 2
    assert retained == pytest.approx(1 if n_components == 2 else 0.92)
    assert set(fit.loadings["predictor"]) == set(columns)
    assert set(fit.loadings["component"]) == set(training_scores.columns)

    future = np.array([5, 4])
    held_out_scores = fit.transform(columns, future)
    np.testing.assert_allclose(np.abs(held_out_scores.iloc[:, 0]), np.sqrt(32))
    changed = {"temperature": columns["temperature"].copy(), "pressure": columns["pressure"]}
    changed["temperature"].iloc[future] = [1e9, -1e9]
    refitted = reduction.fit_reduction(changed, training, method="pca")
    assert_frame_equal(fit.loadings, refitted.loadings)
    assert_frame_equal(held_out_scores, refitted.transform(columns, future))


def test_famd_uses_training_level_frequencies_and_keeps_mixed_predictor_labels() -> None:
    columns = {
        "days": pd.Series([0.0, 0.0, 0.0, 4.0, 1.0, 1.0]),
        "site": pd.Series(pd.Categorical(["west", "west", "west", "east", "west", "east"])),
    }
    training = np.arange(4)
    future = np.array([4, 5])
    fit = reduction.fit_reduction(columns, training, method="famd")
    scores = fit.transform(columns, future)
    assert scores.shape == (2, 1)
    assert set(fit.loadings["component"]) == set(scores.columns)
    assert set(fit.loadings["predictor"]) == {"days", "site"}
    assert set(fit.loadings.loc[fit.loadings["predictor"] == "site", "level"]) == {
        "west", "east",
    }
    # The number and category each contribute unit inertia and lie on one axis.
    # At the Training mean of days, the score difference is the category contrast
    # divided by sqrt(2), using probabilities 3/4 and 1/4 for its two indicators.
    assert abs(scores.iloc[0, 0] - scores.iloc[1, 0]) == pytest.approx(np.sqrt(8 / 3))

    changed = {
        "days": pd.Series([0.0, 0.0, 0.0, 4.0, -1e9, 1e9]),
        "site": pd.Series(pd.Categorical(["west", "west", "west", "east", "north", "north"])),
    }
    refitted = reduction.fit_reduction(changed, training, method="famd")
    assert_frame_equal(fit.loadings, refitted.loadings)
    assert_frame_equal(scores, refitted.transform(columns, future))


def _projection_data() -> tuple[dict[str, pd.Series], np.ndarray, np.ndarray]:
    units = np.tile(np.arange(8), 12)
    class_codes = np.repeat(np.arange(3), 32)
    rng = np.random.default_rng(24)
    columns = {
        "temperature": pd.Series(
            np.array([-4.0, 4.0, 0.0])[class_codes] + rng.normal(scale=0.15, size=96),
        ),
        "pressure": pd.Series(
            np.array([-3.0, -3.0, 6.0])[class_codes] + rng.normal(scale=0.15, size=96),
        ),
        "shift_length": pd.Series(rng.normal(scale=5, size=96)),
    }
    return columns, np.array(["slow", "regular", "fast"])[class_codes], units


@pytest.mark.parametrize("method", ["pls", "lda"])
def test_supervised_folds_leave_whole_units_and_future_rows_out_of_the_fit(method: str) -> None:
    columns, classes, units = _projection_data()
    target = columns["shift_length"].to_numpy(copy=True) if method == "pls" else classes
    training = np.flatnonzero(units < 6)
    folds_of = partial(
        reduction.reduction_folds_of, training=training, method=method, units=units, folds=3,
    )
    folds = list(folds_of(columns, target))
    assert len(folds) == 3
    held_out = np.concatenate([fold.held_out for fold in folds])
    np.testing.assert_array_equal(np.sort(held_out), training)
    for fold in folds:
        scored_units = np.unique(units[fold.held_out])
        np.testing.assert_array_equal(
            np.sort(fold.held_out), training[np.isin(units[training], scored_units)],
        )
        excluded = np.union1d(fold.held_out, np.flatnonzero(units >= 6))
        changed_columns = {name: values.copy() for name, values in columns.items()}
        changed_columns["temperature"].iloc[excluded] += 1e8
        changed_target = target.copy()
        changed_target[excluded] = 1e8 if method == "pls" else "new"
        for changed in folds_of(changed_columns, changed_target):
            if np.array_equal(changed.held_out, fold.held_out):
                assert_frame_equal(fold.fit.loadings, changed.fit.loadings)
                original_scores = fold.fit.transform(columns, fold.held_out)
                assert_frame_equal(
                    original_scores, changed.fit.transform(columns, fold.held_out),
                )
                assert set(fold.fit.loadings["component"]) == set(original_scores.columns)
                assert set(fold.fit.loadings["predictor"]) == set(columns)
                break
        else:
            pytest.fail("Changing excluded values changed the Unit fold assignment.")


def test_pls_uses_the_training_target_in_its_projection() -> None:
    columns, _, units = _projection_data()
    training = np.flatnonzero(units < 6)
    target = columns["shift_length"].to_numpy()
    for fold in reduction.reduction_folds_of(
        columns, target, training, method="pls", units=units, folds=3,
    ):
        scores = fold.fit.transform(columns, fold.held_out).iloc[:, 0]
        assert abs(np.corrcoef(scores, target[fold.held_out])[0, 1]) > 0.95


def test_lda_replays_class_separation_on_units_it_did_not_fit() -> None:
    columns, classes, units = _projection_data()
    training = np.flatnonzero(units < 6)
    for fold in reduction.reduction_folds_of(
        columns, classes, training, method="lda", units=units, folds=3,
    ):
        scores = fold.fit.transform(columns, fold.held_out)
        assert scores.shape == (len(fold.held_out), 2)
        scored_classes = classes[fold.held_out]
        centres = scores.groupby(scored_classes).mean()
        within = scores - centres.loc[scored_classes].set_axis(scores.index)
        radius = np.linalg.norm(within, axis=1).max()
        for first, second in [("slow", "regular"), ("slow", "fast"), ("regular", "fast")]:
            assert np.linalg.norm(centres.loc[first] - centres.loc[second]) > 4 * radius


def _pca_fit_at(rows: int, width: int) -> partial:
    rng = np.random.default_rng(24)
    columns = {f"predictor_{index}": pd.Series(rng.normal(size=rows)) for index in range(width)}
    return partial(
        reduction.fit_reduction, columns, np.arange(rows), method="pca", working_bytes=2**20,
    )


@pytest.mark.slow
@pytest.mark.scaling
def test_pca_fit_scales_with_training_rows_and_keeps_working_memory_flat() -> None:
    job_at = partial(_pca_fit_at, width=8)
    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_flat(job_at, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_pca_fit_scales_with_the_number_of_columns_at_fixed_row_count() -> None:
    scaling.check_time_scales(partial(_pca_fit_at, 50_000), (8, 16))


@pytest.mark.slow
def test_rows_past_the_model_sample_cap_still_contribute_to_pca() -> None:
    trend = np.tile([-1.0, -1.0, 1.0, 1.0], 125_000)
    independent = np.tile([-1.0, 1.0, -1.0, 1.0], 125_000)
    second = trend.copy()
    second[200_000:] = independent[200_000:]
    trend[-1] = 1000.0
    columns = {"trend": pd.Series(trend), "staffing": pd.Series(second)}
    fit = reduction.fit_reduction(
        columns, np.arange(len(trend)), method="pca", working_bytes=2**20,
    )
    # Just the first 200,000 rows are collinear. The full two-axis projection
    # preserves distances after standardizing, including the last Training value.
    future = {"trend": pd.Series([0.0, 1.0]), "staffing": pd.Series([0.0, 0.0])}
    scores = fit.transform(future, np.arange(2))
    assert scores.shape == (2, 2)
    n = len(trend)
    variance = (n - 1 + 1000**2) / n - (999 / n)**2
    score_distance = np.linalg.norm(scores.iloc[1] - scores.iloc[0])
    assert score_distance == pytest.approx(1 / np.sqrt(variance))


# --- The space k-nearest neighbours reads -----------------------------------------------------

SEED = 41


def _numbers(matrix: np.ndarray) -> dict[str, pd.Series]:
    return {f"measure_{index}": pd.Series(matrix[:, index]) for index in range(matrix.shape[1])}


def _sheet(rows: int, width: int = 40) -> dict[str, pd.Series]:
    """Three independent normals mixed linearly into `width` columns, with a little noise."""
    rng = np.random.default_rng(71)
    latent = rng.normal(size=(rows, 3))
    mixed = latent @ rng.normal(size=(3, width))
    return _numbers(mixed + 0.02 * rng.normal(size=(rows, width)))


def _noise(rows: int, width: int) -> dict[str, pd.Series]:
    return _numbers(np.random.default_rng(72).normal(size=(rows, width)))


def _with_sites(columns: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """`columns` and a category of three levels that follows the first of them."""
    codes = np.digitize(next(iter(columns.values())), [-1.0, 1.0])
    sites = pd.Categorical.from_codes(codes, categories=["north", "south", "west"])
    return columns | {"site": pd.Series(sites)}


def _knn_design(columns: dict[str, pd.Series], training: np.ndarray,
                rows: np.ndarray) -> np.ndarray:
    """The design kNN reads, worked out apart from the Toolbox: a measure as it is, a category
    as one 0/1 column per level but its first, each scaled by its Training mean and spread."""
    parts = []
    for values in columns.values():
        if isinstance(values.dtype, pd.CategoricalDtype):
            parts += [(values == level).to_numpy(dtype=float)
                      for level in values.cat.categories[1:]]
        else:
            parts.append(values.to_numpy(dtype=float))
    design = np.column_stack(parts)
    spread = design[training].std(axis=0)
    return (design[rows] - design[training].mean(axis=0)) / np.where(spread > 0, spread, 1)


def _two_nn_of(points: np.ndarray) -> float:
    """TwoNN's maximum likelihood estimate from every pair of distinct rows."""
    distances = squareform(pdist(points))
    np.fill_diagonal(distances, np.inf)
    nearest = np.sort(distances, axis=1)[:, :2]
    return len(points) / np.log(nearest[:, 1] / nearest[:, 0]).sum()


def _contrast_of(points: np.ndarray) -> float:
    """The median over every row of (farthest - nearest) / nearest distance."""
    distances = squareform(pdist(points))
    farthest = distances.max(axis=1)
    np.fill_diagonal(distances, np.inf)
    nearest = distances.min(axis=1)
    return float(np.median((farthest - nearest) / nearest))


def _description_of(space: reduction.NeighbourSpace) -> tuple[object, ...]:
    return (space.intrinsic_dimension, space.contrast, space.reduced_contrast,
            space.design_columns, space.kept_components)


def test_a_three_dimensional_sheet_in_forty_columns_keeps_about_three_components() -> None:
    columns = _sheet(2_000)
    space = reduction.fit_neighbour_space(columns, np.arange(1_200), seed=SEED)
    assert space.design_columns == 40
    assert 2 <= space.kept_components <= 4
    scores = space.transform(columns, np.arange(1_200, 2_000))
    assert scores.shape == (800, space.kept_components)


@pytest.mark.parametrize("width", [12, 15])
def test_a_design_of_at_most_fifteen_columns_is_left_as_is(width: int) -> None:
    columns = _sheet(200, width)
    training, later = np.arange(150), np.arange(150, 200)
    space = reduction.fit_neighbour_space(columns, training, seed=SEED)
    assert space.design_columns == width
    assert space.kept_components is None
    assert space.reduced_contrast is None
    # The measures still describe a design that isn't reduced.
    design = _knn_design(columns, training, training)
    assert space.intrinsic_dimension == pytest.approx(_two_nn_of(design), rel=1e-6)
    assert space.contrast == pytest.approx(_contrast_of(design), rel=1e-6)
    np.testing.assert_allclose(
        space.transform(columns, later), _knn_design(columns, training, later), atol=1e-9)


def test_the_fifteen_columns_count_a_category_as_knn_reads_it() -> None:
    training = np.arange(150)
    # A category of three levels is two columns, so 13 measures and it are 15, and 14 are 16.
    as_is = _with_sites(_noise(200, 13))
    space = reduction.fit_neighbour_space(as_is, training, seed=SEED)
    assert (space.design_columns, space.kept_components) == (15, None)
    np.testing.assert_allclose(
        space.transform(as_is, np.arange(200)),
        _knn_design(as_is, training, np.arange(200)), atol=1e-9)
    reduced = reduction.fit_neighbour_space(
        _with_sites(_noise(200, 14)), training, seed=SEED)
    assert reduced.design_columns == 16
    assert reduced.kept_components is not None


def test_later_rows_are_scored_on_the_training_components_scaled_as_knn_reads_them() -> None:
    columns = _with_sites(_sheet(220, 30))
    training, later = np.arange(0, 180), np.arange(180, 220)
    space = reduction.fit_neighbour_space(columns, training, seed=SEED)
    design = _knn_design(columns, training, training)
    _, sizes, axes = np.linalg.svd(design, full_matrices=False)
    shares = np.cumsum(sizes**2) / np.sum(sizes**2)
    # As many components as the dimension rounds up to, or as hold 90% of the variance if fewer.
    kept = min(math.ceil(_two_nn_of(design)), int(np.argmax(shares >= 0.9)) + 1)
    assert space.kept_components == kept
    spread = (design @ axes[:kept].T).std(axis=0)
    expected_training = design @ axes[:kept].T / spread
    expected_later = _knn_design(columns, training, later) @ axes[:kept].T / spread
    # An axis may point either way, so compare what kNN reads: later to Training distances.
    np.testing.assert_allclose(
        cdist(space.transform(columns, later), space.transform(columns, training)),
        cdist(expected_later, expected_training), rtol=1e-6)
    # 180 rows are fewer than the 200 the contrast samples, so every row is read.
    assert space.intrinsic_dimension == pytest.approx(_two_nn_of(design), rel=1e-6)
    assert space.contrast == pytest.approx(_contrast_of(design), rel=1e-6)
    assert space.reduced_contrast == pytest.approx(_contrast_of(expected_training), rel=1e-6)


def test_the_components_are_capped_at_the_retained_share_of_the_variance() -> None:
    # One shared factor carries 99% of the variance, and the noise around it many dimensions.
    rng = np.random.default_rng(73)
    columns = _numbers(rng.normal(size=(400, 1)) + 0.1 * rng.normal(size=(400, 20)))
    space = reduction.fit_neighbour_space(columns, np.arange(400), seed=SEED)
    assert space.intrinsic_dimension > 2
    assert space.kept_components == 1


def test_noise_is_described_and_never_refused() -> None:
    columns = _noise(1_200, 40)
    space = reduction.fit_neighbour_space(columns, np.arange(1_200), seed=SEED)
    # 15 found every pure-noise design's contrast below 1.85, the limit it proposed.
    assert space.contrast < 1.85
    assert space.intrinsic_dimension > 10
    assert space.kept_components > 10
    assert np.isfinite(space.transform(columns, np.arange(1_200)).to_numpy()).all()


def test_only_the_training_rows_shape_the_space() -> None:
    columns = _with_sites(_sheet(300, 20))
    training = np.arange(200)
    space = reduction.fit_neighbour_space(columns, training, seed=SEED)
    changed = {name: values.copy() for name, values in columns.items()}
    for name, values in changed.items():
        values.iloc[200:] = "west" if name == "site" else 1e6
    again = reduction.fit_neighbour_space(changed, training, seed=SEED)
    assert _description_of(again) == _description_of(space)
    assert_frame_equal(again.transform(columns, np.arange(300)),
                       space.transform(columns, np.arange(300)), check_exact=True)


def test_a_space_is_measured_on_a_seeded_sample_of_at_most_five_thousand_rows() -> None:
    columns = _noise(5_001, 6)

    def dimension(rows: int, seed: int) -> float:
        return reduction.fit_neighbour_space(
            columns, np.arange(rows), seed=seed).intrinsic_dimension

    # At 5,000 rows every row is read, whatever the seed; one more and the seed picks them.
    assert dimension(5_000, 1) == pytest.approx(dimension(5_000, 2), rel=1e-12)
    assert dimension(5_001, 1) == dimension(5_001, 1)
    assert dimension(5_001, 1) != pytest.approx(dimension(5_001, 2), rel=1e-12)


@pytest.mark.parametrize("width", [12, 30])
def test_a_saved_space_reads_back_exactly(width: int, tmp_path: Path) -> None:
    columns = _with_sites(_sheet(300, width))
    space = reduction.fit_neighbour_space(columns, np.arange(200), seed=SEED)
    # Saved and loaded as a run's model file is, by the one loader the offline policy allows.
    run = tmp_path / "run-explore-space-1"
    run.mkdir()
    (run / "run.json").write_text("{}", encoding="utf-8")
    path = (run / predictions.MODELS_FOLDER
            / predictions.model_path_of("target", "space", "full", 1))
    sha256 = predictions.write_model_file(path, space)
    read_back = predictions.load_model_file(tmp_path, path, sha256)
    assert _description_of(read_back) == _description_of(space)
    later = np.arange(299, 199, -1)
    assert_frame_equal(read_back.transform(columns, later), space.transform(columns, later),
                       check_exact=True)
    with pytest.raises(FrozenInstanceError):
        read_back.kept_components = 1


def test_a_constant_column_adds_no_distance() -> None:
    columns = _sheet(180, 20)
    training = np.arange(180)
    space = reduction.fit_neighbour_space(columns, training, seed=SEED)
    padded = columns | {"plant": pd.Series(np.full(180, 7.0))}
    with_constant = reduction.fit_neighbour_space(padded, training, seed=SEED)
    assert with_constant.design_columns == 21
    assert with_constant.kept_components == space.kept_components
    assert _description_of(with_constant)[:3] == pytest.approx(_description_of(space)[:3])
    np.testing.assert_allclose(pdist(with_constant.transform(padded, training)),
                               pdist(space.transform(columns, training)), rtol=1e-6)


@pytest.mark.parametrize("width", [12, 20])
def test_duplicate_rows_leave_the_measures_as_the_distinct_rows_give_them(width: int) -> None:
    columns = _sheet(60, width)
    distinct = reduction.fit_neighbour_space(columns, np.arange(60), seed=SEED)
    repeated = reduction.fit_neighbour_space(columns, np.tile(np.arange(60), 3), seed=SEED)
    assert repeated.kept_components == distinct.kept_components
    assert repeated.intrinsic_dimension == pytest.approx(distinct.intrinsic_dimension)
    assert repeated.contrast == pytest.approx(distinct.contrast)
    if width == 20:
        assert repeated.reduced_contrast == pytest.approx(distinct.reduced_contrast)


@pytest.mark.parametrize("width", [12, 20])
def test_rows_that_are_all_alike_are_left_as_is_with_nothing_measured(width: int) -> None:
    columns = _numbers(np.full((50, width), 3.0))
    space = reduction.fit_neighbour_space(columns, np.arange(50), seed=SEED)
    assert _description_of(space) == (None, None, None, width, None)
    scores = space.transform(columns, np.arange(50))
    np.testing.assert_array_equal(scores, np.zeros((50, width)))


def test_the_batch_size_moves_nothing_a_neighbour_space_says() -> None:
    columns = _with_sites(_sheet(300, 20))
    rows = np.arange(300)
    whole = reduction.fit_neighbour_space(columns, rows, seed=SEED)
    batched = reduction.fit_neighbour_space(columns, rows, seed=SEED, working_bytes=4_096)
    assert _description_of(batched) == pytest.approx(_description_of(whole))
    np.testing.assert_allclose(batched.transform(columns, rows), whole.transform(columns, rows),
                               atol=1e-8)


def test_a_design_past_the_fit_memory_limit_is_refused_in_the_neighbours_own_words() -> None:
    columns = {"site": pd.Series(pd.Categorical(np.arange(1_500)))}
    with pytest.raises(Refused, match="fit memory limit: it has 1,499 columns") as refusal:
        reduction.fit_neighbour_space(columns, np.arange(1_500), seed=SEED)
    assert "LDA" not in str(refusal.value)


def _neighbour_space_at(rows: int, width: int) -> partial:
    columns = _sheet(rows, width)
    return partial(reduction.fit_neighbour_space, columns, np.arange(rows), seed=SEED,
                   working_bytes=2**20)


@pytest.mark.slow
@pytest.mark.scaling
def test_a_neighbour_space_scales_with_training_rows_and_keeps_working_memory_flat() -> None:
    job_at = partial(_neighbour_space_at, width=20)
    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_flat(job_at, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_a_neighbour_space_scales_with_the_number_of_columns_at_fixed_row_count() -> None:
    scaling.check_time_scales(partial(_neighbour_space_at, 50_000), (20, 40))
