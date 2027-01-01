"""The performance log of a run: made from its Run log, in its Data packet and in its Report
(0.7 build ticket 45). The arithmetic, and the interface of `performance_log`, are
`test_performance_log.py`'s.

These tests set, besides:

- `packet/performance-log.csv` (`performance_log.LOG_FILE`): `log_of` the run's log, each dict
  as JSON, behind a first column `run` that names the run. A run from before the statistics has
  none.
- The Run log's `statistics_kept` rows of a fit on Confirmation have the parameter `ceiling`:
  `ceilings_of` that fit, by the Predictors offered to its Target.
- A category's leading model has a `gain_over_all_rows` on Validation, against the all-rows
  model on the rows that both can predict. A fit of the first branch is set beside the all-rows
  model that serves. Every other row says why it has none.
- The Report has a section `<Target>-performance-log`: the graph of signal recovered, and a
  table with a `<tr data-fit="12" data-part="validation">` for each fit that has a Model card,
  on each part it was scored on. A `<select data-filter="part">` leaves some of its rows, and a
  `<button data-sort="size">` puts them in the order of a column. No test runs the script.
"""

from __future__ import annotations

import csv
import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import performance_log, run_log, suite_models
from eda_helper.clean_dataset import PARTS, VALIDATION, open_clean_dataset
from eda_helper.records import LogRow
from eda_helper.replay_recipe import recipe_from_log
from eda_helper.run_log import statistics_of
from eda_helper.steps_explore_model_rows import comparison_rows_of

import report_checks
from explore_report_parts import flat_text_of, part_of
from explore_searches import through_confirmation
from explore_walks import Written, written_example
from report_checks import elements_of, tree_of
from test_category_searches import (
    SEARCHED, SITES, Routed, routed_by, study_of as category_study, table_of,
)
from test_fit_numbers import Numbered, finished_run
from test_moves import move_study
from test_raw_statistics_in_a_run import ACTION, Confirmed, confirmed_in
from test_steps_explore import _rote_feature_inputs


# The most the log may hold for each fit, on its two parts, in bytes.
MOST_BYTES_A_FIT = 4_096


@pytest.fixture(scope="module")
def confirmed(tmp_path_factory: pytest.TempPathFactory) -> Confirmed:
    """A yes/no Target's run through Confirmation, with costs. No test changes it."""
    return confirmed_in(tmp_path_factory.mktemp("confirmed"))


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> Numbered:
    """A finished run of a number Target, with its packet. No test changes it."""
    return finished_run(tmp_path_factory.mktemp("finished"), lambda folder: move_study(
        folder, models=("ols", "shallow_tree"), interactions=1))


def one_row(log: pd.DataFrame, **wanted: object) -> pd.Series:
    """The one row of `log` with these values in its columns."""
    for name, value in wanted.items():
        log = log[log[name] == value]
    assert len(log) == 1, wanted
    return log.iloc[0]


# --- A row for each, and what the run published ----------------------------------------------


def test_the_log_has_a_row_for_each_of_the_run_s_statistics(confirmed: Confirmed) -> None:
    log, kept = performance_log.log_of(confirmed.rows), statistics_of(confirmed.rows)
    assert len(log) == len(kept)
    # A number stays whole beside a set's rows, which have none.
    assert str(log["number"].dtype) == "Int64"

    def keys(table: pd.DataFrame, number: str, branch: str, policy: pd.Series) -> list[str]:
        return sorted(map(str, zip(
            table[number].fillna(0).tolist(), table["set"], table[branch], table["route"],
            table["part"], policy, strict=True)))

    assert keys(log, "number", "branch", log["policy"]) == keys(
        kept, "fit", "population", kept["policy"].map(lambda policy: policy["name"]))
    assert set(log["search"]) <= set(performance_log.SEARCHES)
    assert set(log["segment"]) == {"all rows"}


def test_each_row_names_its_fit_as_the_register_and_the_card_do(finished: Numbered) -> None:
    log, register = performance_log.log_of(finished.rows()), finished.register()
    fits = log[log["set"] == ""]
    for row in fits.to_dict("records"):
        named = register.loc[row["number"]]
        assert (row["full_name"], row["model"], row["kept"], row["size"]) == (
            named["full_name"], named["model"], named["kept"], len(named["predictors"]))
    names = {card["number"]: card["full_name"] for card in finished.cards().values()}
    kept = fits[fits["kept"].astype(bool)]
    assert dict(zip(kept["number"], kept["full_name"], strict=True)) == names


def test_the_log_agrees_with_the_leaderboard_and_the_confirmation_scores(
        confirmed: Confirmed) -> None:
    log = performance_log.log_of(confirmed.rows)
    log = log[(log["set"] == "") & (log["policy"] == "standard")]
    board = confirmed.table("models", "table:leaderboard-value")
    for row in board.to_dict("records"):
        logged = one_row(log, number=row["number"], part="validation")
        for name in ("auc", "calibration"):
            assert logged[name] == pytest.approx(row[name], rel=1e-9, abs=1e-12), name
        assert (logged["full_name"], logged["size"]) == (row["full_name"],
                                                         row["predictor_count"])
    number_of = dict(zip(board["model"], board["number"], strict=True))
    checked = confirmed.table("confirmation", "table:confirmation-scores-value")
    assert len(checked) > 1
    for row in checked.to_dict("records"):
        logged = one_row(log, number=number_of[row["model"]], part="confirmation")
        assert (logged["rows"], logged["units"]) == (row["rows"], row["units"])
        for name in ("auc", "calibration", "accuracy", "balanced_accuracy", "log_loss",
                     "recall", "precision", "f1"):
            assert logged[name] == pytest.approx(row[name], rel=1e-9, abs=1e-12,
                                                 nan_ok=True), name


def test_the_log_agrees_with_what_replay_reads(finished: Numbered) -> None:
    rows = finished.rows()
    (model,) = {row.model for row in rows if row.action == "model_picked"}
    held = recipe_from_log(rows, model)["raw_statistics"]["validation"]
    logged = one_row(performance_log.log_of(rows), set="", part="validation",
                     number=finished.cards()[model]["number"])
    raw, count = held["raw"], held["rows"]["scored"]
    assert logged["rows"] == count
    assert logged["mean_absolute_error"] == pytest.approx(raw["absolute_error"] / count)
    assert logged["root_mean_squared_error"] == pytest.approx(
        (raw["squared_error"] / count) ** 0.5)
    assert logged["mean_error"] == pytest.approx(raw["error"] / count, abs=1e-12)
    assert logged["r_squared"] == pytest.approx(1 - raw["squared_error"] / raw["variation"])


def test_the_gains_are_those_of_the_kept_predictions(finished: Numbered) -> None:
    held = run_log.kept_predictions_of(finished.packet, "value")
    held = held[held["part"] == "validation"]
    log = performance_log.log_of(finished.rows())
    log = log[(log["set"] == "") & (log["part"] == "validation")]
    cards = finished.cards().values()
    (baseline,) = [card["number"] for card in cards if card["model"] == "baseline"]
    (serves,) = [row.parameters["fallback"] for row in finished.rows()
                 if row.action == "set_frozen"]

    def missed(number: int) -> float:
        """The summed squared miss of the fit with this `number`."""
        return float(((held["actual"] - held[f"fit-{number}"]) ** 2).sum())

    for card in cards:
        logged = one_row(log, number=card["number"])
        for name, reference in (("gain_over_baseline", baseline),
                                ("gain_over_all_rows", serves)):
            assert logged[name] == pytest.approx(
                100 * (1 - missed(card["number"]) / missed(reference)), abs=1e-6), name


def test_a_set_has_rows_of_its_own_beside_the_fit_that_served(confirmed: Confirmed) -> None:
    ((name, held),) = run_log.search_of(confirmed.rows).sets.items()
    log = performance_log.log_of(confirmed.rows)
    log = log[log["policy"] == "standard"]
    for part in ("validation", "confirmation"):
        whole = one_row(log, set=name, route="", part=part)
        fit = one_row(log, set="", number=held["fallback"], part=part)
        assert pd.isna(whole["number"])
        assert whole["full_name"]
        for same in ("size", "rows", "units", "auc", "brier", "gain_over_baseline"):
            assert whole[same] == fit[same], same


def test_a_threshold_from_the_costs_has_a_row_of_its_own(confirmed: Confirmed) -> None:
    log = performance_log.log_of(confirmed.rows)
    priced = log[(log["policy"] == "error_costs") & (log["set"] == "")]
    assert sorted(priced["part"]) == ["confirmation", "validation"]
    for row in priced.to_dict("records"):
        plain = one_row(log, set="", policy="standard", number=row["number"], part=row["part"])
        assert row["auc"] == plain["auc"]
        assert row["recall"] != plain["recall"]


# --- The file in the packet -------------------------------------------------------------------


def csv_rows_in(path: Path) -> list[dict[str, str]]:
    """The lines of the CSV file at `path`, each cell as text."""
    with path.open(encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


def test_the_packet_holds_the_log_and_names_its_run(finished: Numbered) -> None:
    assert performance_log.LOG_FILE == "performance-log.csv"
    log = performance_log.log_of(finished.rows())
    saved = csv_rows_in(finished.packet / performance_log.LOG_FILE)
    assert list(saved[0]) == ["run", *log.columns]
    assert len(saved) == len(log)
    assert {line["run"] for line in saved} == {finished.folder.name}
    for line, row in zip(saved, log.to_dict("records"), strict=True):
        assert (line["full_name"], line["part"]) == (row["full_name"], row["part"])
        assert json.loads(line["reasons"]) == row["reasons"]
        assert float(line["root_mean_squared_error"]) == pytest.approx(
            row["root_mean_squared_error"], rel=1e-9)
        # A measure of another kind of Target is an empty cell.
        assert line["auc"] == line["by_class"] == ""


def test_the_packet_s_readme_says_what_the_log_is(finished: Numbered) -> None:
    text = (finished.packet / "README.md").read_text(encoding="utf-8")
    assert performance_log.LOG_FILE in text


def test_a_run_from_before_the_statistics_has_no_performance_log(finished: Numbered) -> None:
    older = [row for row in finished.rows() if row.action != ACTION]
    assert len(older) < len(finished.rows())
    assert performance_log.log_of(older) is None


def test_the_log_stays_small(finished: Numbered) -> None:
    size = (finished.packet / performance_log.LOG_FILE).stat().st_size
    print(f"The performance log: {size:,} bytes for {len(finished.register())} fits")
    assert size / len(finished.register()) <= MOST_BYTES_A_FIT


# --- A category's model beside the all-rows one ----------------------------------------------


@pytest.fixture(scope="module")
def routed(tmp_path_factory: pytest.TempPathFactory) -> Routed:
    """The models step with a search for each site. Some rows lack a Predictor, so a category's
    model and the all-rows one are compared on fewer rows than either was scored on. No test
    changes it."""
    table, part = table_of(SITES)
    table.loc[np.arange(len(table)) % 11 == 0, "amount"] = np.nan
    return routed_by(category_study(tmp_path_factory.mktemp("routed"), table, part))


def test_a_category_s_model_has_its_gain_over_the_all_rows_model(routed: Routed) -> None:
    log = performance_log.log_of(routed.rows)
    (serves,) = [row.parameters["fallback"] for row in routed.rows
                 if row.action == "set_frozen"]
    (dataset,) = routed.inputs.study_folder.glob("clean-*")
    columns, whole = open_clean_dataset(dataset), routed.search("all rows")
    (all_rows,) = [fit for fit in whole.fits.fits if fit.number == serves]
    register = run_log.register_of(routed.rows)
    for rule in SEARCHED:
        own = routed.search(rule)
        ((number,),) = register[(register["segment_rule"] == rule) & register["kept"]][
            ["number"]].to_numpy()
        (fit,) = [fit for fit in own.fits.fits if fit.number == number]
        rows = comparison_rows_of({"own": own.rows, "all rows": whole.rows},
                                  np.flatnonzero(own.branch.rows), columns,
                                  VALIDATION).positions
        actual = own.rows.values[rows]
        missed, all_rows_missed = (
            ((actual - suite_models.predictions_of(each, read, rows)) ** 2).sum()
            for each, read in ((fit, own.rows), (all_rows, whole.rows)))
        logged = one_row(log, number=number, part="validation")
        assert (logged["segment"], logged["branch"]) == (rule, own.branch.identifier)
        assert logged["gain_over_all_rows"] == pytest.approx(
            100 * (1 - missed / all_rows_missed), abs=1e-6)
        assert logged["gain_over_all_rows"] > 0


def test_a_category_s_other_fits_say_why_they_have_no_gain_over_the_all_rows_model(
        routed: Routed) -> None:
    log = performance_log.log_of(routed.rows)
    others = log[log["segment"].isin(SEARCHED) & ~log["kept"].astype(bool)]
    assert len(others)
    for row in others.to_dict("records"):
        assert pd.isna(row["gain_over_all_rows"])
        assert row["reasons"]["gain_over_all_rows"].endswith(".")


# --- Signal recovered, in a run --------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Repeated:
    """A run through Confirmation of a Study whose rows repeat their Predictor values: the
    log's rows, and the true mean of each row of the Clean dataset."""

    rows: list[LogRow]
    truth: np.ndarray
    predictions: pd.DataFrame


@pytest.fixture(scope="module")
def repeated(tmp_path_factory: pytest.TempPathFactory) -> Repeated:
    """The run: `staff` takes six values at two sites, so many Units share each profile, and
    the truth is a straight line that OLS can learn. No test changes it."""
    rng = np.random.default_rng(45)
    count = 600 * len(PARTS)
    staff, site = rng.integers(0, 6, count), rng.choice(["north", "south"], count)
    truth = 1.5 * staff + 2 * (site == "north")
    table = pd.DataFrame({
        "vendor": "v", "order_date": "2025-01-01", "ship_date": "2025-01-02",
        "value": truth + rng.normal(0, 3, count), "site": site, "staff": staff,
        "unit_id": (np.arange(count) // 4).astype(str)})
    inputs = _rote_feature_inputs(tmp_path_factory.mktemp("repeated"), table,
                                  ["staff", "site"], split_date=None)
    results = through_confirmation(inputs)
    (kept,) = [each.data for each in results["confirmation"].artifacts
               if each.id == "table:confirmation-kept-predictions-value"]
    return Repeated(rows=[*results["models"].log_rows, *results["confirmation"].log_rows],
                    truth=truth, predictions=kept)


def test_on_a_made_study_both_estimates_are_near_the_known_truth(repeated: Repeated) -> None:
    log = performance_log.log_of(repeated.rows)
    checked = log[(log["part"] == "confirmation") & (log["set"] == "")]
    held = repeated.predictions
    truth = repeated.truth[held["row"]]
    assert {"baseline", "ols"} <= set(checked["model"])
    for row in checked.to_dict("records"):
        caught, _ = performance_log.caught_of(
            truth, held[f"fit-{row['number']}"].to_numpy(dtype=float))
        assert row["share_of_best"] == pytest.approx(caught, abs=6), row["full_name"]
        low, high = row["share_of_ceiling_low"], row["share_of_ceiling_high"]
        assert low - 6 <= caught <= high + 6, row["full_name"]
        assert "share_of_ceiling" not in row["reasons"]
    ols = checked[checked["model"] == "ols"]
    assert (ols["share_of_ceiling_low"] < ols["share_of_ceiling_high"]).all()


def test_the_run_logs_a_ceiling_on_confirmation_alone(repeated: Repeated) -> None:
    kept = [row.parameters for row in repeated.rows if row.action == ACTION]
    assert {each["part"] for each in kept if each.get("ceiling")} == {"confirmation"}
    for each in kept:
        if each["part"] == "confirmation" and each["fit"] is not None:
            assert set(each["ceiling"]) == {"low", "high", "reason"}


def test_a_study_whose_rows_never_repeat_can_t_tell_its_ceiling(confirmed: Confirmed) -> None:
    log = performance_log.log_of(confirmed.rows)
    checked = log[log["part"] == "confirmation"]
    assert len(checked)
    for row in checked.to_dict("records"):
        assert pd.isna(row["share_of_ceiling_low"]) and pd.isna(row["share_of_ceiling_high"])
        assert "can't tell" in row["reasons"]["share_of_ceiling"].lower()
        # And its Training rows hold 25 of yes.
        assert pd.isna(row["share_of_best"])
        assert "100" in row["reasons"]["share_of_best"]


def test_the_log_changes_no_score_and_chooses_no_model(repeated: Repeated) -> None:
    logged = [row for row in repeated.rows if row.action in (
        "model_picked", "model_scored", "set_frozen", "option_chosen")]
    assert logged
    for row in logged:
        assert "ceiling" not in json.dumps(dataclasses.asdict(row))
        assert "share_of_best" not in json.dumps(dataclasses.asdict(row))


# --- The Report -------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The small example's run and its Report. No test changes it."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example"), small=True)


@pytest.mark.parametrize("target", ["order_value", "late", "priority"])
def test_the_report_shows_the_log_as_a_table_to_sort_and_filter(example: Written, target: str
                                                                ) -> None:
    part = part_of(example.text, target, "performance-log")
    found = elements_of(tree_of(part))
    packet = example.report_file.parent / "packet"
    log = performance_log.log_of(run_log.read_log(packet))
    log = log[(log["target"] == target) & (log["set"] == "") & log["kept"].astype(bool)]
    shown = {(each.attributes["data-fit"], each.attributes["data-part"]) for each in found
             if each.tag == "tr" and "data-fit" in each.attributes}
    assert shown >= set(zip(log["number"].astype(str), log["part"], strict=True))
    assert "part" in {each.attributes.get("data-filter") for each in found
                      if each.tag == "select"}
    sorted_by = {each.attributes.get("data-sort") for each in found if each.tag == "button"}
    assert {"size", "share_of_best"} <= sorted_by
    # With scripts off every row shows.
    assert not [each for each in found if each.tag == "tr" and "hidden" in each.attributes]
    assert performance_log.LOG_FILE in part


def published_rows(path: Path) -> list[dict[str, object]]:
    """A published table's rows, its numbers read as numbers and an empty cell as NaN."""
    with path.open(encoding="utf-8-sig", newline="") as opened:
        rows = list(csv.DictReader(opened))

    def value_of(text: str) -> object:
        try:
            return float(text) if text else float("nan")
        except ValueError:
            return text

    return [{name: value_of(text) for name, text in row.items()} for row in rows]


@pytest.mark.parametrize("target", ["order_value", "late", "priority"])
def test_the_log_agrees_with_every_kind_of_target_s_published_scores(example: Written,
                                                                     target: str) -> None:
    packet = example.report_file.parent / "packet"
    log = performance_log.log_of(run_log.read_log(packet))
    log = log[(log["target"] == target) & (log["set"] == "") & (log["policy"] == "standard")]
    boards = [published_rows(path)
              for path in (packet / "table").glob(f"leaderboard-{target}*.csv")]
    number_of = {row["model"]: row["number"] for board in boards for row in board}
    checked = published_rows(packet / "table" / f"confirmation-scores-{target}.csv")
    ranked = [(row, "validation") for board in boards for row in board]
    scored = [(row, "confirmation") for row in checked]
    compared = set()
    for row, part in ranked + scored:
        logged = one_row(log, number=number_of[row["model"]], part=part)
        by_class = logged["by_class"]
        if by_class is not None and part == "confirmation":
            logged = logged.to_dict() | by_class[row["class"]]
        # AUC and calibration of three classes are each class's own, which the log leaves out.
        for name in performance_log.NUMBER_MEASURES + performance_log.YES_NO_MEASURES:
            if name in row and not (by_class is not None and name in ("auc", "calibration")):
                value = np.nan if logged[name] is None else logged[name]
                assert value == pytest.approx(row[name], rel=1e-9, abs=1e-9, nan_ok=True), (
                    row["model"], part, name)
                compared.add(name)
    assert len(compared) >= 6


def test_the_report_draws_a_dot_for_each_model_whose_share_can_be_told(example: Written
                                                                       ) -> None:
    packet = example.report_file.parent / "packet"
    log = performance_log.log_of(run_log.read_log(packet))
    log = log[(log["target"] == "order_value") & (log["set"] == "")
              & (log["policy"] == "standard")]
    told = log[log["share_of_best"].notna()]
    assert len(told) > 1
    part = part_of(example.text, "order_value", "performance-log")
    (graph,) = [each for each in elements_of(tree_of(part)) if each.tag == "svg"
                and "signal-recovered" in " ".join(each.attributes.values())]
    dots = [each for each in elements_of(graph) if each.tag == "circle"
            and "point" in each.attributes.get("class", "").split()]
    assert len(dots) == len(told)


def test_the_report_calls_both_readings_estimates_and_gives_each_its_limits(example: Written
                                                                            ) -> None:
    text = flat_text_of(part_of(example.text, "order_value", "performance-log")).lower()
    for said in ("estimate", "at most", "best found", "ceiling", "predictors offered",
                 "chooses no model"):
        assert said in text, said


def test_the_report_with_the_log_has_no_problems(example: Written) -> None:
    assert part_of(example.text, "order_value", "performance-log")
    assert report_checks.problems_in_report(example.report_file, is_effects=False) == []
