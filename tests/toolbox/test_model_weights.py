"""Weights that open without the Toolbox, `eda_helper/model_weights.py` (0.6 build ticket 23).

- `write_weights(path, fit, rows)` writes a fit beside its saved model file `path`: its numbers
  as plain arrays in `<name>.npz`, which numpy opens with `allow_pickle=False`, and its names,
  settings and category levels in `<name>.json`. It returns each file's SHA-256 by its name.
  `rows` is the ModelRows the fit was made on, or None for cox, which reads none.
- `predicting_code_of(facts)` is the text a Replay script copies for the model whose JSON file
  holds `facts`. It imports nothing but numpy, and defines `predict(arrays, facts, columns)`.
  `columns` holds each Predictor by name: a measure's numbers, or a category's levels as text.
  `predict` gives what `suite_models.predictions_of` gives: a value or a chance of yes for each
  row, or a row of each class's chance. For cox it gives one column for each of the JSON file's
  `outputs`: `risk`, then `share_without_event_<days>_days` for each horizon.

Every comparison runs the copied text on the two files alone, in a process that can import
numpy and Python's own library and nothing else.
"""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import model_weights, suite_models, survival
from eda_helper.clean_dataset import PARTS
from eda_helper.survival import HORIZON_DAYS

ROWS = 2_000
SITES = ["north", "south", "east"]
CLASSES = {"boolean": [False, True], "categorical": ["parcel", "pallet", "letter"],
           "ordinal": ["poor", "fair", "good", "great"]}
# The models that explore can fit on a ModelRows: cox reads a follow-up instead.
FITTABLE = [row.name for row in suite_models.MODELS if row.tier != suite_models.OUT
            and set(row.target_types) - {suite_models.TIME_TO_EVENT}]
TREES = ["shallow_tree", "random_forest", "gradient_boosting"]
# The models that read a design of terms and leave out a made feature that repeats others.
DROPS_REPEATS = [("ols", "numeric"), ("logit", "boolean"), ("quantile_median", "numeric"),
                 ("robust_regression", "numeric"), ("multinomial_logit", "categorical"),
                 ("ordered_logit", "ordinal")]

# Predicts each case in the folder it is given, with every library but numpy refused.
ALONE = '''
import json
import sys
from pathlib import Path

ALLOWED = {"numpy", *sys.stdlib_module_names}


class OnlyNumpy:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] not in ALLOWED:
            raise ImportError(f"{name} is not on this computer")
        return None


sys.meta_path.insert(0, OnlyNumpy())
import numpy as np

for case in sorted(Path(sys.argv[1]).iterdir()):
    with np.load(case / "columns.npz", allow_pickle=False) as held:
        columns = {name: held[name] for name in held.files}
    with np.load(case / "model.npz", allow_pickle=False) as held:
        arrays = {name: held[name] for name in held.files}
    facts = json.loads((case / "model.json").read_text(encoding="utf-8"))
    space = {}
    exec((case / "code.py").read_text(encoding="utf-8"), space)
    np.save(case / "predicted.npy", space["predict"](arrays, facts, columns))
'''


def add_case(cases: Path, name: str, weights: Path, columns: Mapping[str, np.ndarray]) -> None:
    """Put in `cases` what a script has: the two weight files beside the model file `weights`,
    the text it copies, and the rows to predict."""
    case = cases / name
    case.mkdir(parents=True)
    for ending in (".npz", ".json"):
        (case / f"model{ending}").write_bytes(weights.with_suffix(ending).read_bytes())
    facts = json.loads((case / "model.json").read_text(encoding="utf-8"))
    code = model_weights.predicting_code_of(facts)
    assert imported_by(code) <= {"numpy"}, name
    (case / "code.py").write_text(code, encoding="utf-8")
    np.savez(case / "columns.npz", **columns)


def imported_by(code: str) -> set[str]:
    """The modules the text `code` imports."""
    imported = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        if isinstance(node, ast.ImportFrom):
            imported.add(str(node.module))
    return imported


def predicted_alone(cases: Path) -> dict[str, np.ndarray]:
    """Each case's predictions, made in a process with no library but numpy."""
    script = cases.with_name(f"{cases.name}-alone.py")
    script.write_text(ALONE, encoding="utf-8")
    ran = subprocess.run([sys.executable, "-I", str(script), str(cases)], capture_output=True,
                         text=True, check=False)
    assert ran.returncode == 0, ran.stderr
    return {case.name: np.load(case / "predicted.npy", allow_pickle=False)
            for case in cases.iterdir()}


def columns_at(rows: suite_models.ModelRows, predictors: list[str], positions: np.ndarray
               ) -> dict[str, np.ndarray]:
    """The Predictors at `positions` as a script holds them: numbers, or levels as text."""
    columns = {}
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in rows.levels:
            values = np.array(rows.levels[name], dtype=str)[values]
        columns[name] = values
    return columns


def assert_same_predictions(alone: np.ndarray, expected: np.ndarray, target_type: str,
                            case: str) -> None:
    """The predictions agree within 1 part in 1,000,000, and every row's class exactly."""
    assert alone.shape == expected.shape, case
    np.testing.assert_allclose(alone, expected, rtol=1e-6, atol=1e-12, err_msg=case)
    if target_type not in suite_models.NUMBER_TYPES:
        np.testing.assert_array_equal(
            suite_models.predicted_classes_of(alone, target_type),
            suite_models.predicted_classes_of(expected, target_type), err_msg=case)


def check_files_alone(made: Mapping[str, tuple[suite_models.FittedModel,
                                              suite_models.ModelRows]], folder: Path,
                      same: Callable[[np.ndarray, np.ndarray, Path], None] | None = None
                      ) -> None:
    """Write each fit's weights, then hold what its files alone predict for every Validation
    and Confirmation row to what the Toolbox predicts, by `same` where given, which also reads
    the case's folder."""
    expected = {}
    for name, (fit, rows) in made.items():
        path = folder / "models" / f"{name}-full.pkl"
        path.parent.mkdir(exist_ok=True)
        model_weights.write_weights(path, fit, rows)
        positions = np.flatnonzero(rows.part > suite_models.TRAINING)
        # The baseline reads no Predictor, so any columns tell it how many rows there are.
        read = fit.predictors if fit.predictors else list(rows.predictors)
        add_case(folder / "cases", name, path, columns_at(rows, read, positions))
        expected[name] = suite_models.predictions_of(fit, rows, positions)
    alone = predicted_alone(folder / "cases")
    for name, (_, rows) in made.items():
        if same is None:
            assert_same_predictions(alone[name], expected[name], rows.target_type, name)
        else:
            same(alone[name], expected[name], folder / "cases" / name)


def assert_same_but_for_ties(alone: np.ndarray, expected: np.ndarray, case: Path) -> None:
    """At least 95% of the rows of the kNN `case` agree, and each other row's prediction is one
    that picking differently among its equally near training rows can give."""
    with np.load(case / "columns.npz", allow_pickle=False) as held:
        columns = {name: held[name] for name in held.files}
    with np.load(case / "model.npz", allow_pickle=False) as held:
        arrays = {name: held[name] for name in held.files}
    facts = json.loads((case / "model.json").read_text(encoding="utf-8"))
    count, target = facts["neighbours"], arrays["training_target"]
    # Each row's answer as columns: the number itself, or whether it is each class.
    answers = target[:, None].astype(float)
    if alone.ndim == 2:
        answers = (target[:, None] == np.arange(alone.shape[1])).astype(float)
    alone, expected = alone.reshape(len(alone), -1), expected.reshape(len(expected), -1)
    agree = np.isclose(alone, expected, rtol=1e-6, atol=1e-12).all(axis=1)
    assert agree.mean() >= 0.95, f"{case.name}: {agree.mean():.1%} of the rows agree"
    points = model_weights.neighbour_points_of(arrays, facts, columns)
    for row in np.flatnonzero(~agree):
        gaps = ((arrays["training"] - points[row]) ** 2).sum(axis=1)
        last = np.partition(gaps, count - 1)[count - 1]
        nearer, near = gaps < last - 1e-9, np.abs(gaps - last) <= 1e-9
        places = count - nearer.sum()
        assert near.sum() > places, f"{case.name}, row {row}: no tie explains the difference"
        tied = np.sort(answers[near], axis=0)
        certain = answers[nearer].sum(axis=0)
        for found in (alone[row], expected[row]):
            assert (found >= (certain + tied[:places].sum(axis=0)) / count - 1e-6).all()
            assert (found <= (certain + tied[-places:].sum(axis=0)) / count + 1e-6).all()


def category(codes: np.ndarray, levels: list[object], *, ordered: bool = False) -> pd.Series:
    """A category column as the Clean dataset opens one."""
    dtype = pd.CategoricalDtype(levels, ordered=ordered)
    return pd.Series(pd.Categorical.from_codes(codes, dtype=dtype))


def planted_rows(target_type: str, predictors: list[str], *, rows: int = ROWS,
                 settings: dict[str, object] | None = None) -> suite_models.ModelRows:
    """`rows` synthetic rows whose Target of `target_type` rises with `x1`, falls with `x2` and
    shifts by `site` and `lane`. `x1_again` is a made feature that repeats `x1`; `lane` has 40
    levels; `items` is a whole number from 1 to 5; `reading` is a whole number too large for a
    32-bit float to tell from the next one."""
    rng = np.random.default_rng(23)
    x1, x2 = rng.normal(size=rows), rng.normal(size=rows)
    site, lane = rng.integers(0, 3, rows), rng.integers(0, 40, rows)
    items, step = rng.integers(1, 6, rows), rng.integers(0, 12, rows)
    linear = (0.5 + x1 - 0.8 * x2 + np.array([0.0, 1.0, -0.5])[site] + 0.7 * np.sin(lane)
              + 0.2 * items + 0.6 * (step % 2))
    columns = {
        "x1": pd.Series(x1), "x2": pd.Series(x2), "x1_again": pd.Series(x1.copy()),
        "items": pd.Series(items.astype(float)), "reading": pd.Series(2.0**24 + step),
        "site": category(site, SITES),
        "lane": category(lane, [f"lane {number}" for number in range(40)]),
        "unit": category(rng.integers(0, 60, rows), [f"U{number}" for number in range(60)]),
        "part": category(rng.choice(3, size=rows, p=[0.6, 0.2, 0.2]), PARTS),
    }
    if target_type == "numeric":
        value = 4.0 + 2.0 * linear + rng.normal(size=rows)
        columns["target"] = pd.Series(value - value.min() + 1.0)
    elif target_type == "integer":
        columns["target"] = pd.Series(rng.poisson(np.exp(0.4 * linear)).astype(float))
    else:
        levels = CLASSES[target_type]
        noisy = linear + rng.logistic(size=rows)
        cuts = np.quantile(noisy, np.arange(1, len(levels)) / len(levels))
        columns["target"] = category(np.searchsorted(cuts, noisy), levels,
                                     ordered=target_type == "ordinal")
    return suite_models.model_rows_of(
        columns, "target", target_type, {"full": predictors}, unit_key="unit", seed=7,
        level=0.95, settings=settings, unpooled=frozenset({"lane"}),
        generated=frozenset({"x1_again"}.intersection(predictors)))


def fitted(row: str, rows: suite_models.ModelRows) -> suite_models.FittedModel:
    """`row` fitted on the full Predictors, its solver's warnings let pass."""
    fit, warned = suite_models.fit_with_warnings(suite_models.model_row(row), rows, "full")
    assert fit is not None, warned
    return fit


def types_read_by(row: str) -> list[str]:
    """The Target types `row` reads from a ModelRows."""
    return [kind for kind in suite_models.model_row(row).target_types
            if kind != suite_models.TIME_TO_EVENT]


# --- Predictions from the files alone ---------------------------------------------------------


@pytest.mark.per_model
@pytest.mark.parametrize("row", FITTABLE)
def test_each_model_s_files_alone_predict_as_the_toolbox_does(row: str, tmp_path: Path) -> None:
    made = {}
    for target_type in types_read_by(row):
        rows = planted_rows(target_type, ["x1", "x2", "site"])
        if row == suite_models.BAYESIAN_NETWORK_ROW:
            # The graph's regression reads its own rows and its own Predictors, the parents.
            parents = planted_rows(target_type, ["x2", "site"])
            rows = replace(rows, graph_rows=parents, graph_regression=fitted(
                suite_models.EXPLANATORY_ROWS[target_type], parents))
        made[target_type] = (fitted(row, rows), rows)
    check_files_alone(made, tmp_path)


@pytest.mark.parametrize("row", TREES)
def test_a_tree_s_files_alone_send_each_row_down_the_same_branches(row: str, tmp_path: Path
                                                                   ) -> None:
    """A category of 40 levels, and numbers that a library may round before it compares them
    with a threshold."""
    made = {}
    for target_type in types_read_by(row):
        rows = planted_rows(target_type, ["reading", "lane", "x1", "site"])
        made[target_type] = (fitted(row, rows), rows)
    check_files_alone(made, tmp_path)


def test_a_model_that_drops_a_repeated_feature_predicts_from_its_files_alone(
        tmp_path: Path) -> None:
    made = {}
    for row, target_type in DROPS_REPEATS:
        rows = planted_rows(target_type, ["x1", "x1_again", "x2", "site"])
        fit = fitted(row, rows)
        assert fit.aliased_terms == ("x1_again",), row
        made[row] = (fit, rows)
    check_files_alone(made, tmp_path)


def test_knn_s_files_alone_choose_the_same_neighbours_among_equally_near_rows(
        tmp_path: Path) -> None:
    """Five whole numbers at three sites put about 80 Training rows at each place, so which 25
    are the nearest is decided among ties, as it is for any model of counts and categories."""
    made = {}
    for target_type in ("numeric", "categorical"):
        rows = planted_rows(target_type, ["items", "site"])
        made[target_type] = (fitted("knn", rows), rows)
    check_files_alone(made, tmp_path)


def test_knn_s_files_alone_break_ties_as_its_search_of_every_row_does(tmp_path: Path) -> None:
    """The 40 lanes make more design columns than the tree takes, so every row is measured, and
    rounding decides among the equally near ones. On another processor it can pick others,
    which `assert_same_but_for_ties` allows."""
    made = {}
    for target_type in ("numeric", "categorical"):
        rows = planted_rows(target_type, ["items", "lane"], rows=6_000)
        fit = fitted("knn", rows)
        assert fit.estimator._fit_method == "brute"
        made[target_type] = (fit, rows)
    check_files_alone(made, tmp_path, same=assert_same_but_for_ties)


def test_knn_s_files_alone_read_its_principal_components(tmp_path: Path) -> None:
    rng = np.random.default_rng(41)
    latent = rng.normal(size=(ROWS, 3))
    mixed = latent @ rng.normal(size=(3, 24)) + 0.02 * rng.normal(size=(ROWS, 24))
    names = [f"reading_{place}" for place in range(24)]
    columns = {name: pd.Series(mixed[:, place]) for place, name in enumerate(names)}
    columns["target"] = pd.Series(latent[:, 0])
    columns["part"] = category(np.repeat([0, 1], [1_500, 500]), PARTS)
    rows = replace(suite_models.model_rows_of(columns, "target", "numeric", {"full": names},
                                              seed=7, level=0.95), reduce_neighbours=True)
    fit = fitted("knn", rows)
    assert fit.neighbour_space.kept_components is not None
    check_files_alone({"reduced": (fit, rows)}, tmp_path)


@pytest.mark.parametrize("last_day", [np.inf, 200])
def test_cox_s_files_alone_give_each_row_its_risk_and_shares(tmp_path: Path, last_day: float
                                                             ) -> None:
    """A rare level is read as "Other" and a missing one as its own level, as cox reads them. A
    day past the last one followed has no share, there too."""
    rng = np.random.default_rng(29)
    count = 1_200
    age = rng.normal(size=count)
    plan = pd.Series(rng.choice(["a", "b"], count), dtype="object")
    plan[:40] = "rare"
    plan[40:300] = None
    days = np.ceil(rng.exponential(300 * np.exp(-0.7 * age)))
    table = pd.DataFrame({"days": np.minimum(days, last_day),
                          "ended": (rng.random(count) < 0.7) & (days <= last_day)})
    columns = {"age": pd.Series(age), "plan": plan}
    made, _ = suite_models.time_to_event_fits_of(
        survival.durations_of(table, {"duration": "days", "event": "ended"}), columns,
        {"full": ["age", "plan"]}, {"age": "numeric", "plan": "categorical"},
        np.ones(count, dtype=bool), level=0.95)
    (cox,) = [each for each in made if each.saved is not None]
    path = tmp_path / "cox-full.pkl"
    model_weights.write_weights(path, cox.saved, None)
    add_case(tmp_path / "cases", "cox", path, {
        "age": age, "plan": plan.fillna(suite_models.MISSING_LEVEL).to_numpy(dtype=str)})
    facts = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    assert facts["outputs"] == ["risk", *(f"share_without_event_{day}_days"
                                          for day in HORIZON_DAYS)]
    expected = np.column_stack([cox.risk, *(cox.shares[day] for day in HORIZON_DAYS)])
    assert np.isnan(expected[:, -1]).all() == (last_day == 200)
    alone = predicted_alone(tmp_path / "cases")["cox"]
    assert_same_predictions(alone, expected, "numeric", "cox")


# --- The two files and the text a script copies -----------------------------------------------


def test_the_files_are_plain_arrays_and_a_json_file_each_with_its_hash(tmp_path: Path) -> None:
    rows = planted_rows("categorical", ["x1", "lane"], settings={"knn": {"neighbours": 40}})
    path = tmp_path / "knn (searched 3)-full.pkl"
    hashes = model_weights.write_weights(path, fitted("knn", rows), rows)
    arrays_file, names_file = path.with_suffix(".npz"), path.with_suffix(".json")
    assert hashes == {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                      for file in (arrays_file, names_file)}
    assert sorted(file.name for file in tmp_path.iterdir()) == sorted(hashes)
    with np.load(arrays_file, allow_pickle=False) as arrays:
        assert arrays.files
        assert all(arrays[name].dtype.kind in "biuf" for name in arrays.files)
    facts = json.loads(names_file.read_text(encoding="utf-8"))
    assert facts["model"] == "knn"
    assert (facts["target"], facts["target_type"]) == ("target", "categorical")
    assert facts["classes"] == rows.classes
    assert facts["predictors"] == ["x1", "lane"]
    assert facts["levels"] == {"lane": rows.levels["lane"]}
    assert facts["settings"] == suite_models.settings_of(rows, "knn")


# --- How the cost grows -----------------------------------------------------------------------

# Planted rows to fit kNN on, and their double. Six in ten are Training rows, which stays under
# the 20,000 that kNN keeps, so the rows it searches and saves double too.
KNN_ROWS_KEPT = (15_000, 30_000)


def saved_weights(row: str, predictors: list[str], rows: int, folder: Path
                  ) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The arrays and facts of `row`, a number's model fitted on `rows` planted rows, read
    back from its files."""
    made = planted_rows("numeric", predictors, rows=rows)
    path = folder / f"{row}-{rows}.pkl"
    model_weights.write_weights(path, fitted(row, made), made)
    with np.load(path.with_suffix(".npz"), allow_pickle=False) as held:
        arrays = {name: held[name] for name in held.files}
    return arrays, json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))


def new_columns(rows: int) -> dict[str, np.ndarray]:
    """`rows` rows to predict, of the planted Predictors the scaling tests read."""
    rng = np.random.default_rng(31)
    return {"x1": rng.normal(size=rows), "x2": rng.normal(size=rows),
            "site": np.array(SITES)[rng.integers(0, 3, rows)],
            "lane": np.array([f"lane {place}" for place in range(40)])[
                rng.integers(0, 40, rows)]}


def job_on_rows(form_code: Callable[..., np.ndarray],
                weights: tuple[dict[str, np.ndarray], dict[str, object]]
                ) -> Callable[[int], Callable[[], object]]:
    """What gives the job of predicting a number of new rows from `weights`."""
    def job_at(rows: int) -> Callable[[], object]:
        columns = new_columns(rows)
        return lambda: form_code(*weights, columns)
    return job_at


def full_trees(count: int) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """The arrays and facts of `count` trees of 127 nodes, 6 splits deep on two measures, for
    a forest or for boosting."""
    rng = np.random.default_rng(37)
    nodes = np.arange(127)
    inner = nodes < 63
    roots = 127 * np.arange(count)
    offsets = np.repeat(roots, 127)
    arrays = {
        "feature": np.where(np.tile(inner, count), rng.integers(0, 2, 127 * count), -1),
        "threshold": rng.normal(size=127 * count),
        "left": np.tile(np.where(inner, 2 * nodes + 1, 0), count) + offsets,
        "right": np.tile(np.where(inner, 2 * nodes + 2, 0), count) + offsets,
        "roots": roots, "start": np.zeros(1), "tree_outputs": np.zeros(count, dtype=int)}
    return arrays, {"predictors": ["x1", "x2"], "levels": {}, "classes": [],
                    "link": "identity"}


@pytest.mark.slow
@pytest.mark.scaling
@pytest.mark.parametrize("form", ["forest", "boosted"])
def test_predicting_from_trees_scales_with_rows_and_trees(form: str) -> None:
    form_code = model_weights.FORM_CODE[form][-1]

    def weights_of(count: int) -> tuple[dict[str, np.ndarray], dict[str, object]]:
        arrays, facts = full_trees(count)
        values = np.random.default_rng(43).normal(size=127 * count)
        arrays["leaf_values"] = values[:, None] if form == "forest" else values
        return arrays, facts

    def job_at(count: int) -> Callable[[], object]:
        weights, columns = weights_of(count), new_columns(50_000)
        return lambda: form_code(*weights, columns)

    scaling.check_time_scales(job_on_rows(form_code, weights_of(4)), scaling.ROWS)
    scaling.check_time_scales(job_at, (20, 40))
    scaling.check_peak_flat(job_at, (20, 40))


@pytest.mark.slow
@pytest.mark.scaling
@pytest.mark.parametrize(("form", "predictors", "new_rows"), [
    ("neighbours_tree", ["x1", "x2", "site"], (20_000, 40_000)),
    ("neighbours_all", ["x1", "lane"], (512, 1_024))])
def test_predicting_from_neighbours_scales_with_new_and_kept_rows(
        form: str, predictors: list[str], new_rows: tuple[int, int], tmp_path: Path) -> None:
    """At fewer rows than most: kNN's search takes up to a millisecond a row, and answers the
    new rows a block at a time, so the smaller size is two blocks already."""
    form_code = model_weights.FORM_CODE[form][-1]
    weights = saved_weights("knn", predictors, KNN_ROWS_KEPT[0], tmp_path)
    assert weights[1]["form"] == form
    scaling.check_time_scales(job_on_rows(form_code, weights), new_rows)
    scaling.check_peak_flat(job_on_rows(form_code, weights), new_rows)

    def job_at(rows: int) -> Callable[[], object]:
        held, columns = saved_weights("knn", predictors, rows, tmp_path), new_columns(512)
        return lambda: form_code(*held, columns)

    scaling.check_time_scales(job_at, KNN_ROWS_KEPT)


@pytest.mark.slow
@pytest.mark.scaling
def test_writing_the_weights_that_hold_every_training_row_scales_with_rows(
        tmp_path: Path) -> None:
    """kNN's file grows with its Training rows, 4 design columns and the Target here, up to the
    sample kNN keeps, so past it more rows add nothing to the time or the memory."""
    def job_at(rows: int) -> Callable[[], object]:
        made = planted_rows("numeric", ["x1", "x2", "site"], rows=rows)
        fit = fitted("knn", made)
        return lambda: model_weights.write_weights(tmp_path / "knn.pkl", fit, made)

    for sizes in (KNN_ROWS_KEPT, scaling.ROWS):
        scaling.check_time_scales(job_at, sizes)
        scaling.check_peak_grows_at_most(job_at, sizes, scaling.COLUMN_COPIES_BYTES)
