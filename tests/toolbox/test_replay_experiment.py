"""The Replay script of an experiment run (0.6 build ticket 34, part 2).

Publishing leaves one script in the Data packet's `replay` folder, whatever the number of
Targets: `experiment.json`, its recipe, `experiment.py` and its functions file.
`test_replay_script.py` describes the files, and `replayed_estimates.py` what a script's result
holds. It is made from the run log alone.

It prints the ANOVA table's sums of squares and F beside the published ones, which the packet
holds and the log doesn't, so it compares none of them. Where it doesn't compare the interval of
a level's spread, it says so.
"""

from __future__ import annotations

import csv
import dataclasses
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import replay_script, report_experiment
from eda_helper.records import LogRow
from eda_helper.replay_recipe import recipe_from_log, write_replay_scripts
from made_estimates import experimented_study, made_experiment
from replayed_estimates import (COMPARED, numbers_of, replay_problems, replayed_in, rows_in,
                                scores_of, scripts_in, shape_problems, table_problems,
                                unsorted_numbers_of, words_of)
from report_checks import links, text_of, topic_path, tree_of
from test_replay_script import Replayed
from test_report_experiment import (TROUBLED_OBJECTIVE, TROUBLED_SECTION, three_pressures,
                                    troubled_orders)
from test_run_log import files_not_made_again
from test_steps_experiment import (BALANCE_COLUMN, FACTORIAL_OBJECTIVE, FACTORIAL_SECTION,
                                   Experimented, experiment_run, prepared_factorial)
from test_steps_explore_links import CATEGORY, NUMBER, write_clean

SCRIPT = "experiment"
# The made experiment of one run a combination, whose effects are told apart by Lenth's method.
UNREPLICATED = 4
RUNS = ("two by two", "troubled", "three levels", "one run each")
FROM_RAW_DATA = ("two by two", "three levels", "one run each")
ANOVA_COLUMNS = ("sum_of_squares", "F")
_ = three_pressures  # The fixture this module's own reads.


@dataclass(frozen=True, kw_only=True)
class Ran:
    """An experiment run gone to its end, and what its script left."""

    run_folder: Path
    ran: dict[str, Replayed]

    @property
    def rows(self) -> list[LogRow]:
        return rows_in(self.run_folder)


def troubled_run(folder: Path) -> Experimented:
    """An A/B test on a yes/no Target, some of whose rows didn't get their assignment, from a
    Clean dataset that holds no Raw data sources."""
    eh.new_study(folder)
    label = {"type": "identifier"}
    write_clean(folder, "clean-orders-1", troubled_orders(),
                {"order_id": label, "order_date": {"type": "date", "format": "%Y-%m-%d"},
                 "variant": CATEGORY, BALANCE_COLUMN: NUMBER, "took_it": NUMBER,
                 "late": NUMBER}, unit_key="order_id", date_column="order_date")
    return experiment_run(folder, "new-page", TROUBLED_OBJECTIVE, TROUBLED_SECTION)


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory, request: pytest.FixtureRequest
         ) -> Callable[[str], Ran]:
    """Each of RUNS by its name, run once."""
    made: dict[str, Ran] = {}

    def run_of(name: str) -> Ran:
        if name not in made:
            folder = tmp_path_factory.mktemp(name.replace(" ", "-"))
            if name == "two by two":
                run_folder = experiment_run(
                    prepared_factorial(folder / "study"), "two-by-two", FACTORIAL_OBJECTIVE,
                    FACTORIAL_SECTION, report_experiment.experiment_report).run_folder
            elif name == "troubled":
                run_folder = troubled_run(folder / "study").run_folder
            elif name == "three levels":
                run_folder = request.getfixturevalue("three_pressures").run_folder
            else:
                run_folder = experimented_study(made_experiment(UNREPLICATED),
                                                folder / "study").run_folder
            made[name] = Ran(run_folder=run_folder, ran=replayed_in(run_folder,
                                                                    folder / "away"))
        return made[name]
    return run_of


@pytest.fixture(params=RUNS)
def experimented(request: pytest.FixtureRequest, runs: Callable[[str], Ran]) -> Ran:
    """Each run in turn."""
    return runs(request.param)


# --- Every number -----------------------------------------------------------------------------


def test_each_number_an_experiment_publishes_is_made_again(
        experimented: Ran, request: pytest.FixtureRequest) -> None:
    has_raw_data = any(name in request.node.name for name in FROM_RAW_DATA)
    assert replay_problems(experimented.ran, {SCRIPT: experimented.rows},
                           has_raw_data=has_raw_data) == {}


def test_the_runs_between_them_publish_each_kind_of_number(runs: Callable[[str], Ran]) -> None:
    """The study's own check: no number is left untested since no run has one."""
    rows = [row for name in RUNS for row in runs(name).rows]
    fits = [row.parameters for row in rows if row.action == "design_fitted"]
    assert {fit["model"] for fit in fits} == {"OLS", "Logit"}
    assert any(fit["intent_to_treat"] for fit in fits)
    for action in ("randomization_checked", "design_fitted", "term_tested", "levels_compared"):
        for name in COMPARED[action]:
            assert numbers_of(rows, {action: (name,)}), (action, name)


def test_an_estimate_added_with_no_part_of_the_script_is_found(experimented: Ran) -> None:
    """A number the log gains that no list names, or one a table gains that the script doesn't
    compare, fails here until the script makes it."""
    assert unsorted_numbers_of(experimented.rows) == set()
    assert experimented.ran, "the run has no Replay script"
    assert table_problems(experimented.run_folder, experimented.ran.values()) == []


def test_the_log_names_every_term_the_design_s_model_fits(runs: Callable[[str], Ran]) -> None:
    """An interaction with a Factor of three levels is fitted and tested by the ANOVA and has no
    row of its own among the effects. A script that fits the logged terms must fit it too."""
    rows = runs("three levels").rows
    [fit] = [row for row in rows if row.action == "design_fitted"]
    tested = {row.parameters["term"] for row in rows if row.action == "term_tested"}
    assert "temperature x pressure" in tested
    assert tested <= set(fit.parameters["terms"])
    assert fit.parameters["terms_left_out"] == {}


def test_the_anova_table_is_printed_beside_the_published_one(runs: Callable[[str], Ran]
                                                             ) -> None:
    ran = runs("two by two")
    [path] = (ran.run_folder / "packet" / "table").glob("experiment-anova-*.csv")
    with path.open(encoding="utf-8", newline="") as opened:
        table = pd.DataFrame(csv.DictReader(opened)).replace("", None)
    assert SCRIPT in ran.ran, "the run has no Replay script"
    printed = ran.ran[SCRIPT].printed
    shown = np.array([float(text) for text in re.findall(
        r"(?<![\w.])-?\d+(?:\.\d+)?(?:e[-+]?\d+)?(?![\w.])", printed)])
    for name in ANOVA_COLUMNS:
        for value in table[name].dropna().astype(float):
            # Once as published, and once as made again.
            assert np.isclose(shown, value, rtol=1e-3, atol=0).sum() >= 2, (name, value)
        assert name not in {score["measure"] for score in scores_of(ran.ran[SCRIPT])}


# --- What the script says ---------------------------------------------------------------------


def test_the_script_says_what_it_doesn_t_compare(experimented: Ran) -> None:
    script = scripts_in(experimented.run_folder).get(SCRIPT)
    assert script is not None, "the run has no Replay script"
    said = words_of(script.read_text(encoding="utf-8")).lower()
    measures = {score["measure"] for score in scores_of(experimented.ran[SCRIPT])}
    assert "spread_low" in measures or re.search(r"interval of (?:each|a|the) .{0,20}spread",
                                                 said)
    [fit] = [row for row in experimented.rows if row.action == "design_fitted"]
    if fit.parameters["model"] == "OLS" and fit.parameters["lenth_pse"] is None:
        assert "anova" in said


def said_by(ran: Ran) -> str:
    """The words of the run's script."""
    return words_of(scripts_in(ran.run_folder)[SCRIPT].read_text(encoding="utf-8"))


def test_the_script_says_who_said_the_factors_were_assigned_at_random(experimented: Ran
                                                                      ) -> None:
    assert "The Run file says that the Factors were assigned at random" in said_by(experimented)


def test_the_script_says_so_where_the_groups_sizes_look_wrong(experimented: Ran) -> None:
    [check] = [row for row in experimented.rows if row.action == "randomization_checked"
               and row.parameters["check"] == "sample_ratio"]
    note = words_of("the groups' sizes didn't look like the planned assignment")
    assert (note in said_by(experimented)) == bool(check.parameters["warnings"])


def test_the_script_and_the_packet_name_where_it_starts(experimented: Ran) -> None:
    [used] = [row for row in experimented.rows if row.action == "dataset_used"]
    says = f"It starts from the Clean dataset {used.dataset}, since the run doesn't say"
    if used.parameters["sources"]:
        says = "It starts from the Raw data"
    readme = (experimented.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    for text in (said_by(experimented), words_of(readme)):
        assert words_of(says) in text


def test_the_script_is_two_files_of_steps_and_copies_and_is_built_from_the_log_alone(
        experimented: Ran, tmp_path: Path) -> None:
    assert list(scripts_in(experimented.run_folder)) == [SCRIPT]
    assert shape_problems(experimented.run_folder) == []
    assert files_not_made_again(experimented.run_folder / "packet", tmp_path / "again") == []


# --- The Report and the packet ----------------------------------------------------------------


def test_a_script_that_can_t_be_made_is_said_and_stops_nothing(runs: Callable[[str], Ran],
                                                               tmp_path: Path) -> None:
    rows = [row if row.action != "design_fitted" else dataclasses.replace(
        row, parameters={name: value for name, value in row.parameters.items()
                         if name != "terms"}) for row in runs("two by two").rows]
    said = text_of(tree_of(write_replay_scripts(tmp_path, rows, links(),
                                                workflow="experiment")))
    assert not (tmp_path / "replay").exists()
    assert "has no Replay script" in said
    assert "terms" in said


def test_a_step_the_builder_refuses_costs_the_script_and_not_the_report(
        runs: Callable[[str], Ran], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rows = runs("two by two").rows
    step = recipe_from_log(rows, SCRIPT)["steps"][-1]["function"]
    monkeypatch.delitem(replay_script.STEPS, step)
    said = text_of(tree_of(write_replay_scripts(tmp_path, rows, links(),
                                                workflow="experiment")))
    assert f"{SCRIPT} has no Replay script" in said
    assert step in said
    assert f"replay/{SCRIPT}.py" not in said
    assert not list(tmp_path.rglob("*.py"))
    readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert [line for line in readme.splitlines() if SCRIPT in line and step in line]


def test_the_report_names_the_script_and_never_says_it_matched(runs: Callable[[str], Ran]
                                                               ) -> None:
    ran = runs("two by two")
    for key in ("effect_estimation", "how_this_run_decided"):
        page = text_of(tree_of(topic_path(ran.run_folder, key).read_text(encoding="utf-8")))
        assert f"replay/{SCRIPT}.py" in page, key
        assert "README.md" in page or "python replay/" in page, key
        assert "The Toolbox hasn't run" in page, key
        for claim in ("script matched", "script matches"):
            assert claim not in page.lower(), (key, claim)


def test_the_packet_s_readme_says_how_to_run_the_script(experimented: Ran) -> None:
    readme = (experimented.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    assert f"python replay/{SCRIPT}.py" in readme
    assert "makes one model and its scores again" not in readme
