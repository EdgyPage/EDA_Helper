"""A Target's `spread_by`: the column of periods, such as a week or a shift, that each level's
spread is read across in place of across rows. An experiment and an effects run each read it,
end to end on a small Study: the spread is the one the periods give, a rate has one, the Replay
script follows it, and a column the data lacks is refused before anything is fitted.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import test_steps_effects as effects_study
import test_steps_effects_segments as segments_study
from eda_helper import best_level, report_experiment, steps_effects
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.graph import write_causal_graph
from eda_helper.records import LogRow, StepResult
from eda_helper.refusals import Refused
from explore_walks import decide_warned, edit_run_file, go_to_the_end, new_run, opened_run
from made_estimates import estimated_study, made_effects
from replayed_estimates import (effects_problems, replay_problems, replayed_in, rows_in,
                                scripts_in)
from report_checks import text_of, tree_of
from test_replay_script import Replayed
from test_report_experiment import (TROUBLED_OBJECTIVE, TROUBLED_ROWS, TROUBLED_SECTION,
                                    troubled_orders)
from test_steps_experiment import (BALANCE_COLUMN, Experimented, best_level_table,
                                   experiment_run)
from test_steps_explore_links import CATEGORY, NUMBER, write_clean

WEEKS = 12
MISSING = 7
# What a Report says where a rate has no period column.
CANT_BE_READ = "Spread can't be read for a rate"
GRAPH = "causal-graph-1"
MADE_BY_DAY = "crew"


def pages_of(run_folder: Path) -> str:
    """The words of every page of a run's Report."""
    return " ".join(text_of(tree_of(page.read_text(encoding="utf-8")))
                    for page in sorted(run_folder.rglob("*.html")))


# --- An experiment on a yes/no Target ---------------------------------------------------------


def objective_with(spread_by: str | None) -> dict[str, object]:
    """The A/B test's Objective, its Target's spread read across `spread_by`."""
    objective = copy.deepcopy(TROUBLED_OBJECTIVE)
    if spread_by is not None:
        objective["targets"][0]["spread_by"] = spread_by
    return objective


def ab_study(folder: Path) -> Path:
    """The A/B test's Clean dataset, with the week of each order, missing for some."""
    orders = troubled_orders()
    weeks = np.random.default_rng(3).integers(0, WEEKS, TROUBLED_ROWS)
    orders["week"] = [f"week {week:02d}" for week in weeks]
    orders.loc[:MISSING - 1, "week"] = None
    eh.new_study(folder)
    write_clean(folder, "clean-orders-1", orders,
                {"order_id": {"type": "identifier"},
                 "order_date": {"type": "date", "format": "%Y-%m-%d"}, "variant": CATEGORY,
                 BALANCE_COLUMN: NUMBER, "took_it": NUMBER, "late": NUMBER, "week": CATEGORY},
                unit_key="order_id", date_column="order_date")
    return folder


@dataclass(frozen=True, kw_only=True)
class MadeRun:
    """The A/B test run to its Report, its rows of the run log and what its script made."""

    run: Experimented
    rows: list[LogRow]
    ran: dict[str, Replayed]

    @property
    def pages(self) -> str:
        """The words of every page of the Report."""
        return pages_of(self.run.run_folder)


@pytest.fixture(scope="module")
def ab_test(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str | None], MadeRun]:
    """The A/B test with each `spread_by`, run once."""
    made: dict[str | None, MadeRun] = {}

    def run_with(spread_by: str | None) -> MadeRun:
        if spread_by not in made:
            folder = tmp_path_factory.mktemp("ab-test")
            run = experiment_run(ab_study(folder / "study"), "new-page",
                                 objective_with(spread_by), TROUBLED_SECTION,
                                 report_experiment.experiment_report)
            made[spread_by] = MadeRun(run=run, rows=rows_in(run.run_folder),
                                     ran=replayed_in(run.run_folder, folder / "away"))
        return made[spread_by]
    return run_with


def test_an_experiment_reads_a_rate_s_spread_across_the_named_periods(
        ab_test: Callable[[str | None], MadeRun]) -> None:
    orders = pd.DataFrame(open_clean_dataset(ab_test("week").run.clean_folder,
                                             ["variant", "week", "late"]))
    orders["late"] = orders["late"].astype(float)
    assert orders["week"].isna().sum() == MISSING
    rates = orders.groupby(["variant", "week"], observed=True)["late"].mean()
    expected = rates.groupby("variant", observed=True).std()
    named = best_level_table(ab_test("week").run.inputs.earlier, "variant")
    unnamed = best_level_table(ab_test(None).run.inputs.earlier, "variant")
    for level, spread in expected.items():
        assert named.at[level, "spread"] == pytest.approx(spread)
    assert unnamed["spread"].isna().all()
    # The levels are still compared over every row, those with no week among them.
    pd.testing.assert_frame_equal(named[["rows", "estimate", "low", "high"]],
                                  unnamed[["rows", "estimate", "low", "high"]])


def test_the_experiment_s_report_says_what_the_spread_is_across(
        ab_test: Callable[[str | None], MadeRun]) -> None:
    assert CANT_BE_READ in ab_test(None).pages
    pages = ab_test("week").pages
    assert CANT_BE_READ not in pages
    assert "across the periods of week" in pages
    assert f"{MISSING} rows with no period are left out of each level's spread" in pages


def test_the_experiment_s_log_says_why_the_period_column_is_read(
        ab_test: Callable[[str | None], MadeRun]) -> None:
    (read,) = [row for row in ab_test("week").rows
               if row.action == "column_read" and row.column == "week"]
    assert "spread_by" in read.reason
    (compared,) = [row for row in ab_test("week").rows if row.action == "levels_compared"]
    assert compared.parameters["spread_by"] == "week"
    for row in ab_test(None).rows:
        assert "spread_by" not in json.dumps(row.parameters)
        assert row.column != "week"


def test_the_experiment_s_script_makes_the_same_spread_again(
        ab_test: Callable[[str | None], MadeRun]) -> None:
    for spread_by in ("week", None):
        made = ab_test(spread_by)
        assert replay_problems(made.ran, {"experiment": made.rows}, has_raw_data=False) == {}


def test_an_experiment_refuses_a_period_column_the_data_lacks_before_it_fits(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted = []
    monkeypatch.setattr("eda_helper.steps_experiment.effects_of",
                        lambda *given, **named: fitted.append(given))
    with pytest.raises(Refused, match="spread_by.*late.*shift.*clean-orders-1"):
        experiment_run(ab_study(tmp_path / "study"), "no-shift", objective_with("shift"),
                       TROUBLED_SECTION, report_experiment.experiment_report)
    assert fitted == []


# --- The comparison itself --------------------------------------------------------------------


def test_levels_with_rows_in_one_period_have_no_spread_and_say_why() -> None:
    levels = np.repeat(np.array(["A", "B"], dtype=object), 50)
    late = np.tile([True, False], 50)
    result = best_level.comparison_with_best(late, levels, better="lower", level=0.95,
                                             spread_by=levels)
    assert result.table["spread"].isna().all()
    assert "two or more periods" in result.spread_note
    assert result.most_consistent is None


# --- An effects run ---------------------------------------------------------------------------


def effects_folder(folder: Path) -> Path:
    """The Study of `test_steps_effects_segments`, each order with the crew on it, which no Node
    holds, and whether its scrap was high: the oven's mode is the exposure, a category."""
    orders = segments_study.orders_table()
    crews = np.random.default_rng(5).integers(0, 20, len(orders))
    orders[MADE_BY_DAY] = [f"crew {crew:02d}" for crew in crews]
    moved = np.random.default_rng(6).normal(0, 1, 20)[crews]
    scrap = orders["scrap"].astype(float) + moved * (orders["mode"] == "fan")
    orders["scrap"] = [f"{value:.4f}" for value in scrap]
    eh.new_study(folder)
    effects_study.write_clean_dataset(
        folder, segments_study.DATASET, orders,
        segments_study.TYPES | {MADE_BY_DAY: {"type": "categorical"}}, "order_id")
    order = ["plant", "oven", "humidity", "rework", "packing", "inspection"]
    write_causal_graph(segments_study.drawn_graph(
        GRAPH, order, [("plant", "oven"), ("plant", "inspection"), ("oven", "inspection")],
        exposures={"oven": "mode"}), folder)
    return folder


def estimated_with(folder: Path, spread_by: str | None) -> dict[str, StepResult]:
    """The effects steps' results on the Study at `folder`, through the Confirmation part."""
    content = segments_study.run_content([GRAPH], [])
    (target,) = content["objective"]["targets"]
    target |= {"predictors": ["mode"], "better": "lower"}
    if spread_by is not None:
        target["spread_by"] = spread_by
    results = segments_study.results_through_node_effects(folder, content)
    results["confirmation"] = steps_effects.confirmation(effects_study.piece_inputs(
        content, ("objective",), results, folder))
    return results


@pytest.fixture(scope="module")
def effects_study_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return effects_folder(tmp_path_factory.mktemp("spread-effects") / "study")


def spreads_logged(results: dict[str, StepResult], step: str) -> dict[str, dict[str, float]]:
    """Each level's spread, in the row of `step`'s one estimate."""
    (row,) = [row for row in results[step].log_rows if row.action == "effect_estimated"]
    return row.parameters["spreads"]


@pytest.mark.parametrize("step, parts", [("node_effects", ("training", "validation")),
                                         ("confirmation", ("confirmation",))])
def test_an_effects_run_reads_each_level_s_spread_across_the_named_periods(
        effects_study_folder: Path, step: str, parts: tuple[str, ...]) -> None:
    """`crew` is a column of the Target's dataset that no Node holds."""
    named = estimated_with(effects_study_folder, MADE_BY_DAY)
    orders = segments_study.orders_table()
    opened = pd.DataFrame(open_clean_dataset(effects_study_folder / segments_study.DATASET,
                                             ["mode", MADE_BY_DAY, "scrap"]))
    opened = opened[orders["part"].isin(parts).to_numpy()]
    spreads = spreads_logged(named, step)
    assert spreads["fan"]["spread"] > 2 * spreads["still"]["spread"]
    # The spread is across 20 crews' means, far below that across the rows, whose own is over 1.
    means = opened.groupby(["mode", MADE_BY_DAY], observed=True)["scrap"].mean()
    for level, spread in means.groupby("mode", observed=True).std().items():
        assert spreads[level]["spread"] == pytest.approx(spread, rel=0.15)
    said = effects_study.artifact_of(
        named["node_effects"], f"{steps_effects.NODE_EFFECTS_ID}-scrap")["sentences"].item()
    assert f"across the periods of {MADE_BY_DAY}" in said
    assert "mode still is the most consistent" in said


def test_an_effects_run_with_no_period_column_says_nothing_of_spread(
        effects_study_folder: Path) -> None:
    results = estimated_with(effects_study_folder, None)
    for step in ("graphs_and_units", "node_effects", "confirmation"):
        for row in results[step].log_rows:
            assert "spread" not in json.dumps(row.parameters)
            assert row.column != MADE_BY_DAY
        assert "spread" not in " ".join(map(repr, results[step].claims))
    table = effects_study.artifact_of(results["node_effects"],
                                      f"{steps_effects.NODE_EFFECTS_ID}-scrap")
    assert "spread" not in table["sentences"].item()


def test_the_effects_log_says_why_the_period_column_is_read(effects_study_folder: Path) -> None:
    results = estimated_with(effects_study_folder, MADE_BY_DAY)
    (read,) = [row for row in results["graphs_and_units"].log_rows
               if row.action == "column_read" and row.column == MADE_BY_DAY]
    assert "spread_by" in read.reason


def test_an_effects_run_refuses_a_period_column_the_data_lacks(
        effects_study_folder: Path) -> None:
    with pytest.raises(Refused, match="spread_by.*scrap.*shift.*clean-orders-1"):
        estimated_with(effects_study_folder, "shift")


def test_an_effects_report_shows_a_rate_s_spread_and_its_script_says_it_leaves_it_out(
        tmp_path: Path) -> None:
    """A made Study of a number and a yes/no Target, whose orders have the day they came in, a
    date that the Target's Node doesn't hold."""
    made = estimated_study(made_effects(2), tmp_path / "study")
    content = json.loads((made.run_folder / "run.json").read_text(encoding="utf-8"))
    for target in content["objective"]["targets"]:
        target["spread_by"] = "day"
    run = new_run(made.study_folder, "effects", "by-day")
    edit_run_file(run._folder, lambda blank: blank.update(
        {name: value for name, value in content.items() if name not in ("run", "seed")}))
    go_to_the_end(opened_run(made.study_folder, "by-day"), decide_warned)
    pages = pages_of(run._folder)
    assert "standard deviation of its means of value across the periods of day" in pages
    assert ("standard deviation of its means of the share of Units where late is yes across "
            "the periods of day") in pages
    assert "each level's spread across the periods of day" in " ".join(
        path.read_text(encoding="utf-8") for path in scripts_in(run._folder).values())
    assert effects_problems(run._folder, made.targets, tmp_path / "away") == []
    assert "each level's spread" not in " ".join(
        path.read_text(encoding="utf-8") for path in scripts_in(made.run_folder).values())


def test_a_period_column_a_node_holds_is_read_from_the_unit_table(
        effects_study_folder: Path) -> None:
    spreads = spreads_logged(estimated_with(effects_study_folder, "site"), "node_effects")
    assert set(spreads) == {"fan", "still"}
    assert all(np.isfinite(each["spread"]) for each in spreads.values())
