"""A Replay script's own reading of the Raw data gives what prepare's does: the same rows and
values from a CSV file, a folder and a zip, for each type of column it can clean. It names each
file that isn't as the run read it, and says in one sentence why it can't go on."""

from __future__ import annotations

import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import special

from eda_helper import (augmentation, cache, clean_dataset, encodings, features, model_cards,
                        read, replay_functions, replay_recipe, replay_script, report_publish,
                        steps_explore_run_log, suite_models, suite_transforms)
from eda_helper.records import ArtifactData, StepInputs, StepResult
from report_checks import links

COLUMNS = {
    "key": {"type": "identifier"},
    "price": {"type": "numeric", "strip": ["$", ","], "missing": ["N/A"]},
    "count": {"type": "integer"},
    "rush": {"type": "boolean"},
    "site": {"type": "categorical", "missing": ["?"]},
    "size": {"type": "ordinal", "order": ["Small", "Large"]},
    "made": {"type": "date", "format": "%d/%m/%Y"},
    "seen": {"type": "timestamp", "format": "ISO8601"},
    "sent": {"type": "timestamp"},
    "note": {"type": "free text"},
    "lat": {"type": "latitude"},
    "lon": {"type": "longitude"},
}
# Values each type reads, reads another way, or can't read.
VALUES = {
    "price": ["$1,200.50", "12", " 7 ", "N/A", "1_000", "inf", "nan", "1e3", "0.1", "x", ""],
    "count": ["3", "2.5", "-4", "9007199254740993", "NULL", "4.0"],
    "rush": ["Yes", "no", " T ", "0", "maybe", ""],
    "site": ["Łódź", "a, \"b\"", "north ", "north", "?", "\t", "two\nlines"],
    "size": ["Large", "Small", "small", ""],
    "made": ["03/02/2025", "31/02/2025", "2025-02-03", ""],
    "seen": ["2025-01-02 03:04:05", "2025-01-02T03:04", "x"],
    "sent": ["2025-01-02T03:04:05+02:00", "2025-01-02T03:04:05Z", ""],
    "note": ["It arrived late, \"again\"", " late ", "two\nlines", "Łódź", "", "NULL"],
    "lat": ["51.7", "-90", "91", "0", "north", ""],
    "lon": ["19.4", "180", "-180.5", "0", "x", ""],
}


def raw_table(rows: int, seed: int) -> pd.DataFrame:
    """A Raw data table holding `VALUES` at random, and a column no script asks for."""
    rng = np.random.default_rng(seed)
    table = {name: rng.choice(np.array(values, dtype=object), rows)
             for name, values in VALUES.items()}
    keys = [f"K{number}" for number in rng.integers(0, rows, rows)]
    return pd.DataFrame({"unused": "u", "key": keys} | table, dtype=object)


def written(folder: Path, kind: str) -> Path:
    """Two tables as one Raw data source of `kind` in `folder`: ten's file comes after nine's,
    and the one CSV file opens with a byte order mark and holds a blank line."""
    texts = {f"part-{number}.csv": raw_table(300, number).to_csv(index=False)
             for number in (10, 9)}
    if kind == "folder":
        source = folder / "parts"
        source.mkdir()
        for name, text in texts.items():
            (source / name).write_text(text, encoding="utf-8", newline="")
        return source
    if kind == "zip":
        source = folder / "parts.zip"
        with zipfile.ZipFile(source, "w") as archive:
            for name, text in texts.items():
                archive.writestr(name, text)
            archive.writestr("__MACOSX/part-9.csv", "no data")
        return source
    source = folder / "parts.csv"
    header, rest = texts["part-9.csv"].split("\n", 1)
    source.write_text(f"{header}\n\n{rest}", encoding="utf-8-sig", newline="")
    return source


@pytest.mark.parametrize("kind", ["csv", "folder", "zip"])
def test_it_reads_and_cleans_the_raw_data_as_prepare_does(tmp_path: Path, kind: str) -> None:
    source = written(tmp_path, kind)
    chunks = pd.concat([chunk for _, chunk in read.raw_chunks([source])])
    # Prepare left every third row out, so a level first seen there comes later or never.
    kept = chunks.iloc[np.flatnonzero(np.arange(len(chunks)) % 3 != 1)]
    cache.write_column_cache([kept[list(COLUMNS)]], COLUMNS, tmp_path / "cache")
    split = {"source": np.zeros(len(kept), dtype=int), "row": kept.index.to_numpy()}
    files = [source.name]
    if kind == "folder":
        files = [f"{source.name}/part-9.csv", f"{source.name}/part-10.csv"]
    found = replay_functions.cleaned_raw_columns(
        tmp_path, split, {source.name: dict.fromkeys(files, "")}, COLUMNS)
    for name, column in COLUMNS.items():
        expected = cache.cached_column(tmp_path / "cache", name)
        if column["type"] not in cache.CODED_TYPES:
            np.testing.assert_array_equal(found[name].to_numpy(), expected, err_msg=name)
            continue
        np.testing.assert_array_equal(found[name].cat.codes, expected, err_msg=name)
        if column["type"] != "boolean":
            levels = cache.read_levels(tmp_path / "cache", name)
            assert list(found[name].cat.categories) == levels


def test_a_row_the_raw_data_no_longer_holds_is_missing(tmp_path: Path) -> None:
    source = written(tmp_path, "csv")
    split = {"source": np.zeros(2, dtype=int), "row": np.array([0, 5_000])}
    found = replay_functions.cleaned_raw_columns(
        tmp_path, split, {source.name: {source.name: ""}}, COLUMNS)
    assert found["key"].notna().tolist() == [True, False]


def folder_of_orders(study: Path) -> dict[str, dict[str, str]]:
    """Two Raw data files in the folder `orders` of `study`, and their hashes, as a recipe has
    them."""
    (study / "orders").mkdir()
    hashes = {}
    for name in ("orders/1.csv", "orders/2.csv"):
        (study / name).write_bytes(b"km\n1\n")
        hashes[name] = sha256(b"km\n1\n").hexdigest()
    return {"orders": hashes}


def test_a_changed_file_is_named_even_where_another_is_gone(tmp_path: Path) -> None:
    sources = folder_of_orders(tmp_path)
    assert replay_functions.raw_differences_of(tmp_path, sources) == []
    (tmp_path / "orders/1.csv").unlink()
    (tmp_path / "orders/2.csv").write_bytes(b"km\n2\n")
    (sentence,) = replay_functions.raw_differences_of(tmp_path, sources)
    assert "orders/2.csv has changed" in sentence


def test_a_file_added_to_a_folder_since_the_run_is_named(tmp_path: Path) -> None:
    sources = folder_of_orders(tmp_path)
    (tmp_path / "orders/3.csv").write_bytes(b"km\n1\n")
    (sentence,) = replay_functions.raw_differences_of(tmp_path, sources)
    assert "orders/3.csv" in sentence


@pytest.mark.parametrize("lost", ["columns.json", "km.npy", "a row"])
def test_a_clean_dataset_with_a_part_gone_is_one_plain_sentence(tmp_path: Path,
                                                                lost: str) -> None:
    columns = {"km": {"type": "numeric"}}
    folder = tmp_path / "clean-1"
    cache.write_column_cache([pd.DataFrame({"km": ["1", "2"]}, dtype=object)], columns, folder)
    rows = 2
    found = replay_functions.clean_dataset_columns(folder, columns, rows)
    assert found["km"].tolist() == [1, 2]
    if lost == "a row":
        rows = 3
    elif lost == "km.npy":
        for path in folder.glob("*.npy"):
            path.unlink()
    else:
        (folder / lost).unlink()
    with pytest.raises(ValueError, match=r"^The Clean dataset clean-1 isn't as the run"):
        replay_functions.clean_dataset_columns(folder, columns, rows)


def test_a_published_score_with_no_finite_value_stays_out_of_the_recipe() -> None:
    table = pd.DataFrame({"row": ["shallow_tree"], "predictor_set": ["full"], "units": [9],
                          "median_error": [2.5], "r_squared": [-np.inf], "skill": [np.nan]})
    published = steps_explore_run_log.published_scores_of(
        {"validation": table}, {"model": "shallow_tree", "predictor_set": "full"})
    assert published == [{"part": "validation", "measure": "median_error", "value": 2.5}]


def test_the_report_never_says_there_is_no_script_beside_one_there_is() -> None:
    """One Clean dataset's model has a script, and another was prepared before 0.6."""
    html = replay_recipe._replay_html({"cost-shallow_tree-full": None}, {}, ["clean-old-1"],
                                      links())
    assert "The Data packet has one for cost-shallow_tree-full" in html
    assert "There is no Replay script" not in html
    assert "No model fitted on clean-old-1 has a Replay script" in html


# --- The class balances that weight rows ------------------------------------------------------


def class_rows(counts: list[int], seed: int = 25) -> dict[str, object]:
    """The rows of a Target with `counts` Training rows of each class, and 50 Validation rows
    of the first, as `prepare_rows` gives them: a number and a category to predict it from."""
    rng = np.random.default_rng(seed)
    target = np.repeat(np.arange(len(counts)), counts)
    rng.shuffle(target)
    target = np.append(target, np.zeros(50, dtype=int)).astype(np.float64)
    part = np.append(np.zeros(sum(counts), dtype=int), np.ones(50, dtype=int))
    return {"target": target, "target_type": "boolean", "classes": ["no", "yes"], "part": part,
            "is_read_by_baseline": part == 0, "units": np.arange(len(target)), "weight": None,
            "predictors": {"km": rng.normal(target, 1.5),
                           "site": rng.integers(0, 2, len(part))},
            "levels": {"site": ["north", "south"]}}


def balanced(rows: dict[str, object], method: str) -> dict[str, object]:
    """`rows` after a script's step for the class balance `method`."""
    return replay_functions.balance_classes(
        rows, predictors=["km", "site"], method=method, neighbours=5, seed=7,
        working_bytes=2 ** 24)


@pytest.mark.parametrize(("method", "counts"), [
    ("balanced", [300, 60]), ("rare_class_sample", [300, 60]),
    # The sample is drawn past 200,000 rows alone.
    ("rare_class_sample", [204_000, 6_000])])
def test_a_class_balance_reads_the_rows_and_weights_the_toolbox_gives(
        method: str, counts: list[int]) -> None:
    """The fit's weights are the rows' `fit_weight`, apart from `weight`, which the scores
    read. A row the sample left out is in no part."""
    rows = class_rows(counts)
    found = balanced(rows, method)
    training = np.flatnonzero(rows["part"] == 0)
    table = np.column_stack([rows["predictors"][name][training] for name in ("km", "site")])
    expected = augmentation.training_fit_of(table, rows["target"][training], method=method,
                                            seed=7)
    read = np.flatnonzero(found["part"] == 0)
    np.testing.assert_array_equal(read, training[expected.real_positions])
    if expected.weights is None:
        assert found.get("fit_weight") is None
    else:
        np.testing.assert_allclose(found["fit_weight"][read], expected.weights, rtol=1e-12)
    assert found["weight"] is None
    assert (found["part"] == 1).sum() == 50


def test_a_fit_on_balanced_classes_is_the_fit_with_the_rare_class_repeated() -> None:
    """With 1 yes to 4 no, a weight that makes the classes count alike does what four copies of
    each yes do. Whatever the script then does to put the chances back on the real shares of
    the classes moves every row's log-odds alike."""
    rows = class_rows([400, 100])

    def log_odds_of(read: dict[str, object]) -> np.ndarray:
        model = replay_functions.fit_generalized_line(
            read, family="Logit", predictors=["km", "site"], made_predictors=[])
        chances = replay_functions.predict_on_line(model, read)
        return special.logit(chances[np.flatnonzero(rows["part"] == 1)])

    yes = np.flatnonzero((rows["part"] == 0) & (rows["target"] == 1))
    copies = np.tile(yes, 3)
    repeated = rows | {name: np.append(rows[name], rows[name][copies]) for name in (
        "target", "part", "is_read_by_baseline", "units")}
    repeated["predictors"] = {name: np.append(values, values[copies])
                              for name, values in rows["predictors"].items()}

    def chances_apart(read: dict[str, object]) -> float:
        apart = log_odds_of(read) - log_odds_of(repeated)
        return float(np.ptp(apart))

    assert chances_apart(balanced(rows, "balanced")) < 1e-6
    # The test's own check: the plain fit's line has another slope.
    assert chances_apart(rows) > 1e-3


# --- What explore makes that no run of the tests holds ----------------------------------------


ROWS_MADE = 900


def split_and_columns() -> tuple[dict[str, object], dict[str, pd.Series]]:
    """A Split of rows of three Training rows to each other one, and their columns: a yes/no
    Target, a Unit of two rows or so, two numbers and two categories. One number and one
    category miss values, and one level is rare."""
    rng = np.random.default_rng(25)
    part = rng.choice([0, 0, 0, 1], ROWS_MADE)
    km = rng.normal(50, 9, ROWS_MADE)
    km[::17] = np.nan
    site = pd.Categorical.from_codes(rng.choice([-1, 0, 1, 2, 3], ROWS_MADE,
                                                p=[0.2, 0.3, 0.3, 0.17, 0.03]),
                                     ["north", "south", "east", "far"])
    columns = {
        "late": pd.Series(pd.Categorical.from_codes(rng.integers(0, 2, ROWS_MADE),
                                                    [False, True])),
        "customer": pd.Series(pd.Categorical(rng.integers(0, 400, ROWS_MADE).astype(str))),
        "km": pd.Series(km), "kg": pd.Series(rng.normal(10, 2, ROWS_MADE)),
        "site": pd.Series(site),
        "grade": pd.Series(pd.Categorical(rng.choice(["low", "high"], ROWS_MADE),
                                          ["low", "high"], ordered=True))}
    is_kept = np.ones(ROWS_MADE, dtype=bool)
    return {"part": part, "left_out": ~is_kept, "is_read": is_kept,
            "is_read_by_baseline": is_kept, "weight": None}, columns


def toolbox_rows(split: dict[str, object], columns: dict[str, pd.Series]
                 ) -> suite_models.ModelRows:
    """The rows the Toolbox's models read of `columns`, their missing kilometres filled."""
    part = pd.Series(pd.Categorical.from_codes(split["part"], clean_dataset.PARTS))
    named = {name: values.rename(name) for name, values in columns.items()}
    return suite_models.model_rows_of(
        named | {clean_dataset.PART_COLUMN: part}, "late", "boolean",
        {"full": ["km", "kg", "site", "grade"]}, unit_key="customer", seed=0, level=0.95,
        fills={"km": "median"})


def test_the_interactions_a_search_adds_are_read_as_the_toolbox_reads_them() -> None:
    """The search adds an interaction to rows already made, so it keeps every level, and a rule
    of a tree reads each category as the models do, its rare levels in one."""
    split, columns = split_and_columns()
    rows = toolbox_rows(split, columns)
    conditions = [
        {"column": "site", "left": True, "missing_left": False, "threshold": None,
         "left_codes": [0, 4], "known_codes": [0, 1, 2, 3, 4],
         "category_levels": list(rows.levels["site"])},
        {"column": "km", "left": False, "missing_left": True, "threshold": 48.5,
         "left_codes": [], "known_codes": []}]
    items = [{"name": "both", "operation": "combined", "columns": ["site", "grade"],
              "notes": "", "parameters": {}},
             {"name": "rule", "operation": "fitted tree rule", "columns": ["site", "km"],
              "notes": "", "parameters": {"conditions": conditions,
                                          "use_prepared_inputs": True}}]
    part = pd.Series(pd.Categorical.from_codes(split["part"], clean_dataset.PARTS))
    named = {name: values.rename(name) for name, values in columns.items()}
    expected = model_cards.with_interaction_columns(
        rows, named | {clean_dataset.PART_COLUMN: part}, items)
    assert expected.refusals == []

    replay_functions.note_targets_and_units(columns, split, target="late", unit="customer")
    for name, how in (("km", "median"), ("site", "missing_level")):
        replay_functions.fill_missing(columns, split, name=name, how=how)
    replay_functions.add_combined(columns, split, name="both", categories=["site", "grade"])
    replay_functions.add_rule_on_pooled_levels(
        columns, split, name="rule", conditions=conditions, unpooled=[], features=False)
    found = replay_functions.prepare_rows(
        columns, split, target="late", target_type="boolean", unit="customer",
        predictors=["km", "km_was_missing", "kg", "site", "grade", "both", "rule"],
        unpooled=[], features=False, tested=["both", "rule"])
    np.testing.assert_array_equal(found["part"], expected.rows.part)
    assert 0 < found["predictors"]["rule"].sum() < ROWS_MADE
    for name, values in found["predictors"].items():
        np.testing.assert_array_equal(values, expected.rows.predictors[name], err_msg=name)
        assert found["levels"].get(name) == expected.rows.levels.get(name), name


def test_the_mean_target_of_each_class_is_the_toolbox_s() -> None:
    split, columns = split_and_columns()
    training = split["part"] == 0
    units = columns["customer"].cat.codes.to_numpy()
    replay_functions.note_targets_and_units(columns, split, target="late", unit="customer",
                                            split_unit="customer")
    replay_functions.add_target_means(columns, split, names=["mean_1", "mean_2"], source="site",
                                      classes=[0, 1])
    late = columns["late"].cat.codes.to_numpy()
    for code, name in enumerate(["mean_1", "mean_2"]):
        expected = encodings.target_encoding_of(columns["site"], (late == code).astype(float),
                                                training, units=units)
        np.testing.assert_allclose(columns[name], expected, rtol=1e-12)
    np.testing.assert_allclose(columns["mean_1"] + columns["mean_2"], 1)


@pytest.mark.parametrize("fill", ["mean", "median"])
def test_a_product_the_search_added_learns_its_middle_values_on_training(fill: str) -> None:
    """The search takes each number's Training median before any value is filled, and the
    script's columns are filled by then."""
    split, columns = split_and_columns()
    training = (split["part"] == 0) & columns["late"].notna().to_numpy()
    centers = suite_transforms.training_centers_of(columns, ("km", "kg"), training)
    replay_functions.note_targets_and_units(columns, split, target="late", unit="customer")
    replay_functions.fill_missing(columns, split, name="km", how=fill)
    for name, given in (("learned", None), ("given", centers)):
        replay_functions.add_centered_product(columns, split, name=name,
                                              numbers=["km", "kg"], centers=given)
    np.testing.assert_array_equal(columns["learned"], columns["given"])
    if fill == "mean":
        # The test's own check: the filled column's median is another.
        assert np.median(columns["km"][training]) != centers[0]


def test_a_product_the_search_added_is_logged_without_its_middle_values() -> None:
    def product(name: str) -> dict[str, object]:
        return {"name": name, "operation": "centered product", "columns": ["km", "kg"],
                "parameters": {"centers": [50.5, 10.5]}, "made": [name]}

    rows = []
    setup = {"target": "late", "features": [], "interactions": [product("asked")],
             "interaction_names": ["asked"], "search": {"interactions": [product("found")]}}
    steps_explore_run_log._log_interactions(
        rows, setup, [{"interactions": [product("asked"), product("found")]}])
    logged = {row.column: row.parameters for row in rows}
    assert logged["asked"]["settings"] == {"centers": [50.5, 10.5]}
    assert logged["found"]["settings"] == {"centers": None}
    assert [logged[name]["run_made_features"] for name in ("asked", "found")] == [False, True]


def test_a_number_s_features_are_those_the_toolbox_fits() -> None:
    split, columns = split_and_columns()
    fitted = {feature.name: feature for feature in features.fit_features(
        {"km": columns["km"].to_numpy()}, {"km": "numeric"}, split["part"] == 0,
        missing_share=0.01, selected={"km": ["clipping", "quantile bins", "splines"]},
        quantile_bins=4)}
    curves = ["curve_1", "curve_2", "curve_3", "curve_4", "curve_5"]
    replay_functions.add_missing_mark(columns, name="missing indicator", source="km")
    replay_functions.add_clipped(columns, split, name="clipping", source="km")
    replay_functions.add_quantile_bins(columns, split, name="bins", source="km", bins=4)
    replay_functions.add_splines(columns, split, names=curves, source="km")
    columns["quantile bins"] = columns["bins"].cat.codes.replace(-1, np.nan)
    columns["splines"] = np.column_stack([columns[name] for name in curves])
    assert set(fitted) == {"missing indicator", "clipping", "quantile bins", "splines"}
    for name, feature in fitted.items():
        expected = features.apply_feature(feature, {"km": columns["km"].to_numpy()})
        if name == "splines":
            expected = expected[:, :5]
        np.testing.assert_array_equal(columns[name], expected, err_msg=name)


def test_a_feature_learned_by_unit_reads_the_units_of_copies_from_the_packet(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Rows 0 and 1 are copies prepare kept, in a dataset with no Unit key."""
    typed, folder = tmp_path / "typed", tmp_path / "clean-orders-1"
    cache.write_column_cache([pd.DataFrame({"km": ["1", "1", "2", "3"]})],
                             {"km": {"type": "numeric"}}, typed)
    (tmp_path / "run.json").write_text("{}", encoding="utf-8")
    clean_dataset.write_clean_dataset(
        folder, cache_folder=typed, cached_columns=["km"], new_columns={},
        part=pd.Series(["training"] * 4), lineage={}, profile={},
        run_file=tmp_path / "run.json", split_units=np.array([0, 0, 1, 2]))
    profile = {"target": "late", "dataset": folder.name, "split_unit": None,
               "time_to_event": None}
    setup = {"target": "late", "features": [{
        "kind": "target encoding", "sources": ["site"], "names": ["site_mean"],
        "parameters": {"mapping": [{"class_code": None}]}}]}
    log = []
    inputs = StepInputs(study_folder=tmp_path, run_file={"columns": {}}, earlier={
        "models": StepResult(artifacts=[
            ArtifactData(id=f"profile:{kind}-late", kind="test result", title="", caption="",
                         n=4, data=data)
            for kind, data in (("explore", profile), ("models", setup))])})
    steps_explore_run_log._log_features(log, inputs, profile, setup)
    assert log[0].parameters["settings"]["groups_copies"] is True

    monkeypatch.setattr(report_publish, "_rows_models_read",
                        lambda *_: {"models_read:late": np.ones(4, dtype=bool)})
    origin = clean_dataset.CleanOrigin(
        folder=folder, sources=[{"path": "raw/orders.csv", "rows": 4}], scripts=[])
    report_publish._write_rows(tmp_path, inputs, [origin])
    split = replay_functions.read_split(
        tmp_path / replay_script.ROWS_FILE, sources=["raw/orders.csv"], clean_dataset=None,
        left_out=False, weighted=False, read_by="models_read:late",
        baseline_read_by="models_read:late", split_unit="split_unit:late")
    columns = {"late": pd.Series([1.0, 1.0, 0.0, 0.0]),
               "site": pd.Series(pd.Categorical(["north"] * 4))}
    replay_functions.note_targets_and_units(columns, split, target="late", unit=None)
    replay_functions.add_target_means(columns, split, names=["site_mean"], source="site",
                                      classes=[None])
    np.testing.assert_allclose(columns["site_mean"], encodings.target_encoding_of(
        columns["site"], columns["late"].to_numpy(), np.ones(4, dtype=bool),
        units=np.array([0, 0, 1, 2])))
    # The test's own check: the copy would give row 0 another mean.
    assert columns["site_mean"][0] != encodings.target_encoding_of(
        columns["site"], columns["late"].to_numpy(), np.ones(4, dtype=bool),
        units=np.arange(4))[0]


def test_a_script_of_units_of_copies_names_their_column() -> None:
    feature = {"kind": "target encoding", "sources": ["site"], "names": ["site_mean"],
               "fills_its_source": False,
               "settings": {"classes": [None], "unit": "order", "groups_copies": True}}
    column = {"type": {"type": "categorical"}, "changes": [], "sources": [],
              "is_in_dataset": True, "read_as": "categorical"}
    number = column | {"type": {"type": "numeric"}, "read_as": "numeric"}
    model = replay_recipe.ReplayedModel(
        name="late-ols-full", target="late", dataset="clean-orders-1",
        fitted={"row": "ols", "predictors": ["site_mean"], "settings": {},
                "class_balance": "none", "run_made_predictors": True},
        target_read={"target_type": "numeric", "unit_key": None, "time_to_event": None},
        dataset_used={"sources": {}, "cleaning_scripts": [], "is_one_of_several": False,
                      "has_left_out": False, "has_weights": False},
        constants={"seed": 0, "resamples": 10, "interval_ends": [2.5, 97.5]},
        columns={"late": number, "site": column}, features={"site_mean": feature},
        scores=[{"part": "validation", "measure": "median_error", "value": 1.0}])
    assert replay_recipe.reason_without_script_of(model) is None
    steps = {step["function"]: step for step in replay_recipe.recipe_of(model)["steps"]}
    assert steps["read_split"]["parameters"]["split_unit"] == "split_unit:late"
    assert "exact copies" in steps["read_split"]["note"]
    assert steps["note_targets_and_units"]["parameters"] == {"target": "late", "unit": None}
    assert list(steps["read_columns"]["parameters"]["columns"]) == ["late", "site"]


def test_any_steps_can_share_one_functions_file() -> None:
    """A file holds one thing under each name, and is refused where two of its steps read
    different things of one name, such as a balanced fit's and a bag of words'."""
    called = [step.function for step in replay_script.STEPS.values()]
    copied = {each.name for each in replay_script._copied_for(called)}
    assert {function.__name__ for function in called} <= copied


def test_a_place_is_missing_where_one_of_its_degrees_is() -> None:
    columns = {"lat": pd.Series([51.0, np.nan, 50.0]), "lon": pd.Series([19.0, 19.0, np.nan])}
    replay_functions.add_nearest_site(columns, names=["site", "site_km"], lat="lat", lon="lon",
                                      sites=[["Łódź", 51.0, 19.0], ["south", 50.0, 19.0]])
    assert columns["site"].tolist() == ["Łódź", np.nan, np.nan]
    assert columns["site_km"].isna().tolist() == [False, True, True]
