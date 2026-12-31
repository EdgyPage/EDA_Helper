"""A Replay script's own reading of the Raw data gives what prepare's does: the same rows and
values from a CSV file, a folder and a zip, for each type of column it can clean. It names each
file that isn't as the run read it, and says in one sentence why it can't go on."""

from __future__ import annotations

import ast
import contextlib
import json
import re
import zipfile
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from eda_helper import (cache, clean_dataset, encodings, features, model_cards, read,
                        replay_functions, replay_recipe, replay_script, report_publish,
                        steps_explore_run_log, suite_models, suite_transforms)
from eda_helper.links import COUNT_SUMMARY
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
    assert replay_functions.changed_files_of(tmp_path, sources) == []
    (tmp_path / "orders/1.csv").unlink()
    (tmp_path / "orders/2.csv").write_bytes(b"km\n2\n")
    assert replay_functions.changed_files_of(tmp_path, sources) == ["orders/2.csv"]


def test_a_file_added_to_a_folder_since_the_run_is_named(tmp_path: Path) -> None:
    sources = folder_of_orders(tmp_path)
    (tmp_path / "orders/3.csv").write_bytes(b"km\n1\n")
    assert replay_functions.changed_files_of(tmp_path, sources) == []
    assert replay_functions.added_files_of(tmp_path, sources) == ["orders/3.csv"]


def what_is_said_of_the_orders(study: Path, capsys: pytest.CaptureFixture[str]
                               ) -> tuple[str, list[str]]:
    """What `read_columns` prints of the two files of `folder_of_orders`, and the differences it
    keeps. With no Clean dataset there, it stops where a file is gone."""
    sources = {"orders": {name: sha256(b"km\n1\n").hexdigest()
                          for name in ("orders/1.csv", "orders/2.csv")}}
    differences: list[str] = []
    split = {"row": np.array([0, 1]), "source": np.array([0, 0])}
    with contextlib.suppress(ValueError):
        replay_functions.read_columns(study, split, differences, sources=sources,
                                      clean_dataset="clean-orders-1",
                                      columns={"km": {"type": "numeric"}})
    return capsys.readouterr().out, differences


def test_a_line_on_raw_data_names_its_dataset_and_says_what_is_so_of_each_file(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder_of_orders(tmp_path)
    said, differences = what_is_said_of_the_orders(tmp_path, capsys)
    assert "Each Raw data file of clean-orders-1 is the one the run read." in said
    assert differences == []
    (tmp_path / "orders/2.csv").write_bytes(b"km\n2\n")
    said, (sentence,) = what_is_said_of_the_orders(tmp_path, capsys)
    assert "Of the Raw data of clean-orders-1, orders/2.csv has changed" in sentence
    assert "Each Raw data file of" not in said
    assert "Raw data files of clean-orders-1 that are as the run read them: 1 of 2." in said
    (tmp_path / "orders/2.csv").unlink()
    said, _ = what_is_said_of_the_orders(tmp_path, capsys)
    assert "Raw data files of clean-orders-1 that are as the run read them: 1 of 2." in said


def test_a_dataset_whose_files_are_gone_is_never_said_to_be_the_run_s(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    said, _ = what_is_said_of_the_orders(tmp_path, capsys)
    assert "the run read" not in said


# --- Another dataset's rows, matched ----------------------------------------------------------


def said_of_a_join(capsys: pytest.CaptureFixture[str], **given: object) -> str:
    """What a join of two bakes, both of order 1 and on its own day, onto two orders prints."""
    days = pd.Series(pd.to_datetime(["2025-03-01", "2025-03-01"]).astype("datetime64[s]"))
    columns = {"order": pd.Series([1.0, 2.0]), "shipped": days}
    linked = {"order": pd.Series([1.0, 1.0]), "baked": days, "heat": pd.Series([3.0, 5.0])}
    replay_functions.add_linked_columns(
        columns, linked, dataset="clean-bakes-1", keys=["order"], known_at="baked",
        outcome_time="shipped", **given)
    return capsys.readouterr().out


COUNTED = {"bakes_count": {"kind": COUNT_SUMMARY, "column": None}}


def test_the_line_on_matched_rows_says_what_the_others_get_and_what_the_run_had(
        capsys: pytest.CaptureFixture[str]) -> None:
    said = said_of_a_join(capsys, last_values={"heat": "heat_last"}, summaries=COUNTED,
                          rows_that_read=1, rows_on_a_date=1)
    assert "1 of 2 rows read at least one row of clean-bakes-1, as many as in the run." in said
    assert "gets missing values, and 0 in bakes_count" in said
    assert "1 row read one dated the cutoff's own day" in said
    assert "the run had" not in said


def test_the_line_on_matched_rows_says_where_the_run_had_another_number(
        capsys: pytest.CaptureFixture[str]) -> None:
    said = said_of_a_join(capsys, last_values={"heat": "heat_last"}, rows_that_read=2)
    assert "1 of 2 rows read at least one row of clean-bakes-1, where the run had 2." in said
    assert "gets missing values." in said and "0 in" not in said
    assert "1 row read one dated the cutoff's own day" in said and "where the run had 0" in said
    counted = said_of_a_join(capsys, summaries=COUNTED, rows_that_read=1, rows_on_a_date=1)
    assert "gets 0 in bakes_count." in counted and "missing" not in counted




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


# --- What explore makes that no run of the tests holds ----------------------------------------


ROWS_MADE = 900
# The modules whose steps a script of any Workflow may hold.
SHARED_STEPS = ("eda_helper.replay_functions", "eda_helper.replay_tables")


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
        rows, SimpleNamespace(levels={}), setup,
        [{"interactions": [product("asked"), product("found")]}])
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
    steps_explore_run_log._log_features(log, inputs, profile, setup, {})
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


NUMBER = {"type": {"type": "numeric"}, "read_as": "numeric", "changes": [], "sources": [],
          "is_in_dataset": True}
CATEGORY = NUMBER | {"type": {"type": "categorical"}, "read_as": "categorical"}


def an_ols(predictors: list[str], **parts: object) -> replay_recipe.ReplayedModel:
    """An OLS of the number `late` on `predictors`, with these `parts` of what the log says."""
    return replay_recipe.ReplayedModel(
        name="late-ols-full", target="late", dataset="clean-orders-1",
        fitted={"row": "ols", "predictors": predictors, "settings": {},
                "class_balance": "none", "run_made_predictors": True},
        target_read={"target_type": "numeric", "unit_key": None, "time_to_event": None},
        dataset_used={"sources": {}, "cleaning_scripts": [], "is_one_of_several": False,
                      "has_left_out": False, "has_weights": False},
        constants={"seed": 0, "resamples": 10, "interval_ends": [2.5, 97.5]},
        columns={"late": NUMBER, "km": NUMBER, "kg": NUMBER, "site": CATEGORY,
                 "grade": CATEGORY},
        scores=[{"part": "validation", "measure": "median_error", "value": 1.0}], **parts)


def feature_of(kind: str, source: str, name: str, **settings: object) -> dict[str, object]:
    """What the log says of the feature `name`, whose source is read filled."""
    return {"kind": kind, "sources": [source], "names": [name], "fills_its_source": True,
            "settings": settings}


def interaction_of(operation: str, name: str, sources: list[str], *, searched: bool = False,
                   **settings: object) -> dict[str, object]:
    """What the log says of the interaction `name`."""
    return {"operation": operation, "sources": sources, "name": name, "settings": settings,
            "tried_by_the_search": searched, "run_made_features": True}


def script_of(model: replay_recipe.ReplayedModel, folder: Path) -> str:
    """The text of the script of `model`, each comment on one line."""
    assert replay_recipe.reason_without_script_of(model) is None
    recipe = folder / f"{model.name}.json"
    recipe.write_text(json.dumps(replay_recipe.recipe_of(model)), encoding="utf-8")
    script, _ = replay_script.write_script(recipe)
    text = script.read_text(encoding="utf-8")
    ast.parse(text)
    return re.sub(r"\n +# (?!\d+\. )", " ", text)


def test_a_script_of_units_of_copies_names_their_column() -> None:
    model = an_ols(["site_mean"], features={"site_mean": feature_of(
        "target encoding", "site", "site_mean", classes=[None], unit="order",
        groups_copies=True)})
    assert replay_recipe.reason_without_script_of(model) is None
    steps = {step["function"]: step for step in replay_recipe.recipe_of(model)["steps"]}
    assert steps["read_split"]["parameters"]["split_unit"] == "split_unit:late"
    assert "exact copies" in steps["read_split"]["note"]
    assert steps["note_targets_and_units"]["parameters"] == {"target": "late", "unit": None}
    assert list(steps["read_columns"]["parameters"]["columns"]) == ["late", "site"]


# --- A power, before 0.7 and since ------------------------------------------------------------


@pytest.mark.parametrize("since", ["before 0.7", "0.7"])
def test_a_script_fits_a_power_on_the_rows_its_run_did(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, since: str) -> None:
    """A run log from before 0.7 doesn't say which rows a power read: a seeded sample."""
    model = an_ols(["km", "km by kg"], interactions={"km by kg": interaction_of(
        "centered product", "km by kg", ["km", "kg"], searched=True, centers=None,
        straightened={"km": None})})
    model.fitted["straightened"] = ["km"]
    if since == "0.7":
        model.constants["power_rows"] = "every Training row"
    script_of(model, tmp_path)
    steps = {step["function"]: step["parameters"]
             for step in replay_recipe.recipe_of(model)["steps"]}
    seed = {} if since == "0.7" else {"seed": 0}
    for name in ("add_centered_product", "straighten_columns"):
        assert {key: value for key, value in steps[name].items() if key == "seed"} == seed

    monkeypatch.setattr(suite_transforms, "TRANSFORM_SAMPLE_ROWS", 60)
    km = np.exp(np.random.default_rng(3).normal(size=400))
    training = np.arange(400) < 300
    read = km[training]
    if since == "before 0.7":
        read = read[cache.stated_sample(300, 60, 0).rows]
    made = replay_functions.straighten_columns(
        {"part": np.where(training, suite_models.TRAINING, suite_models.VALIDATION),
         "predictors": {"km": km}},
        **steps["straighten_columns"])["predictors"]["km"]
    power = {"transform": "box_cox", "lambda": stats.boxcox_normmax(read, method="mle"),
             "lowest": km[training].min()}
    np.testing.assert_allclose(made, suite_transforms.straightened_values_of(km, power))


# --- What a script says of its own steps ------------------------------------------------------


@pytest.mark.parametrize("prepared", [True, False])
def test_a_rule_s_step_says_who_gave_its_thresholds(tmp_path: Path, prepared: bool) -> None:
    """Two rules, of the search and of the Run file, each under what is true of it."""
    settings = {"use_prepared_inputs": prepared, "conditions": [
        {"column": "km", "left": False, "missing_left": False, "threshold": 48.5,
         "left_codes": [], "known_codes": []}]}
    rules = {name: interaction_of("fitted tree rule", name, ["km"], searched=searched,
                                  **settings)
             for name, searched in (("given", False), ("found", True))}
    text = script_of(an_ols(["km", *rules], interactions=rules), tmp_path)
    before_given, after_given = text.split('name="given"')
    before_found = after_given.split('name="found"')[0]
    assert "The Run file gave this rule" in before_given
    assert "search found" not in before_given
    assert "The run's search found this rule on Training rows" in before_found
    assert "The Run file gave" not in before_found
    assert text.count("This script doesn't look for them again.") == 2


@pytest.mark.parametrize("is_target_mean", [True, False])
def test_joined_categories_say_only_what_this_script_makes(tmp_path: Path,
                                                           is_target_mean: bool) -> None:
    text = script_of(an_ols(["both"], interactions={"both": interaction_of(
        "combined", "both", ["site", "grade"], is_target_mean=is_target_mean)}), tmp_path)
    says_mean = "Add the mean Target of the rows that hold the same levels" in text
    says_levels = "Add the categories joined into one" in text
    assert (says_mean, says_levels) == (is_target_mean, not is_target_mean)
    assert ("no row's own Target is in what it reads" in text) is is_target_mean


def test_joined_categories_past_the_most_levels_are_the_toolbox_s_means() -> None:
    split, columns = split_and_columns()
    rng = np.random.default_rng(3)
    columns["route"] = pd.Series(pd.Categorical(rng.integers(0, 40, ROWS_MADE).astype(str)))
    replay_functions.note_targets_and_units(columns, split, target="late", unit="customer")
    training = split["part"] == 0
    made = suite_transforms.training_combination_values_of(
        columns, ["route", "grade"], {"name": "both", "operation": "combined"}, training,
        target=np.where(training, split["target"], np.nan), units=split["units"])["both"]
    # The test's own check: there are too many for a level each.
    assert not isinstance(made, pd.Categorical)
    replay_functions.add_combined_means(columns, split, name="both",
                                        categories=["route", "grade"])
    np.testing.assert_allclose(columns["both"], made, rtol=1e-12)


def test_a_script_marks_a_missing_number_once_and_says_why_features_come_first(
        tmp_path: Path) -> None:
    fills = {"km": {"how": "median", "indicator": "km_was_missing"},
             "kg": {"how": "mean", "indicator": "kg_was_missing"},
             "site": {"how": "missing_level", "indicator": None}}
    model = an_ols(["km", "km_was_missing", "km_clipped", "kg", "kg_was_missing"], fills=fills,
                   features={"km_was_missing": feature_of("missing indicator", "km",
                                                          "km_was_missing"),
                             "km_clipped": feature_of("clipping", "km", "km_clipped")})
    made = {step["parameters"]["name"]: step["parameters"]
            for step in replay_recipe.recipe_of(model)["steps"]
            if step["function"] == "fill_missing"}
    assert made == {"km": {"name": "km", "how": "median", "mark": False},
                    "kg": {"name": "kg", "how": "mean"}}
    text = script_of(model, tmp_path)
    assert "The steps above come first" in text
    assert "a step above made that column already" in text
    assert "It is made before the step that fills the column" in text
    # No category is filled, so nothing is said of one.
    assert "a level of their own" not in text
    plain = script_of(an_ols(["kg", "kg_was_missing"], fills=fills), tmp_path)
    assert "The steps above come first" not in plain and "`mark`" not in plain

    split, columns = split_and_columns()
    marked = columns["km"].isna().astype(float)
    replay_functions.note_targets_and_units(columns, split, target="late", unit="customer")
    replay_functions.fill_missing(columns, split, name="km", how="median", mark=False)
    assert "km_was_missing" not in columns
    assert marked.any() and columns["km"].notna().all()


def test_the_log_says_whether_joined_categories_are_a_mean_and_names_every_slope() -> None:
    def item(name: str, operation: str) -> dict[str, object]:
        return {"name": name, "operation": operation, "columns": ["site", "grade"]}

    items = [item("few", "combined"), item("many", "combined"), item("km by site",
                                                                     "slope by level")]
    fit = SimpleNamespace(predictors=["few", "many", "km by site=north", "km by site_other"])
    read = model_cards._interactions_read(fit, {"interactions": items,
                                                "search_interactions": []})
    log = []
    steps_explore_run_log._log_interactions(
        log, SimpleNamespace(levels={"few": ["a", "b"]}),
        {"target": "late", "features": [], "interactions": items,
         "search": {"interactions": []}}, [{"interactions": read}])
    settings = {row.column: row.parameters["settings"] for row in log}
    assert settings == {"few": {"is_target_mean": False}, "many": {"is_target_mean": True},
                        "km by site=north": {}, "km by site_other": {}}


@pytest.mark.parametrize("workflow_steps", [
    name for name in replay_script._STEP_MODULES
    if name not in SHARED_STEPS])
def test_any_steps_can_share_one_functions_file(workflow_steps: str) -> None:
    """A file holds one thing under each name, and is refused where two of its steps read
    different things of one name, such as a balanced fit's and a bag of words'. A script is
    one Workflow's, so it holds the steps every script shares and those of one Workflow."""
    called = [step.function for step in replay_script.STEPS.values()
              if step.function.__module__ in {*SHARED_STEPS, workflow_steps}]
    copied = {each.name for each in replay_script._copied_for(called)}
    assert {function.__name__ for function in called} <= copied


def test_a_place_is_missing_where_one_of_its_degrees_is() -> None:
    columns = {"lat": pd.Series([51.0, np.nan, 50.0]), "lon": pd.Series([19.0, 19.0, np.nan])}
    replay_functions.add_nearest_site(columns, names=["site", "site_km"], lat="lat", lon="lon",
                                      sites=[["Łódź", 51.0, 19.0], ["south", 50.0, 19.0]])
    assert columns["site"].tolist() == ["Łódź", np.nan, np.nan]
    assert columns["site_km"].isna().tolist() == [False, True, True]


def test_a_linked_dataset_from_before_0_6_is_named_with_what_to_do() -> None:
    link = {"onto": "clean-orders-1", "keys": ["site"], "columns": {"heat": "ovens_heat"},
            "summaries": {}, "levels_kept": {}, "known_at": None, "outcome_time": None,
            "earlier_cutoff": None}
    model = an_ols(["km", "ovens_heat"], links={"clean-ovens-1": link},
                   linked_used={"clean-ovens-1": {"sources": {}}})
    reason = replay_recipe.reason_without_script_of(model)
    assert "clean-ovens-1" in reason and "Run prepare again" in reason
