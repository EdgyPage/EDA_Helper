"""The steps of the experiment Workflow, `eda_helper/steps_experiment.py`, as a person runs
them on a Study whose prepare run has written its Clean dataset: they read the design, run the
experiment's checks first, read each Factor's effects with every row (an experiment run cuts no
Split), answer each declared hypothesis once with Holm's adjustment, mark everything else
exploratory, and compare each Factor's levels with the best one, their spread adjusted by the
other Factors.

The tests run a synthetic Study, made once for the file: a replicated 2 x 2 factorial of
temperature and pressure on cycle_time, each combination run 120 times in a random order, with
a machine's age measured before each run and alike across the groups. Two hypotheses were
declared, one for each Factor.

The run's Report is a stub here, which keeps the step results it is given, so these tests read
what the steps found; `test_report_experiment.py` reads the Report written from them. What the
steps find is held to `designs` and `best_level` run on the Clean dataset's every row.
"""

from __future__ import annotations

import contextlib
import dataclasses
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import report_checks
from eda_helper import (
    best_level,
    designs,
    report,
    report_experiment,
    steps_experiment,
    workflows,
)
from eda_helper.report_results import RUN_RECORD
from eda_helper.clean_dataset import data_columns_of, open_clean_dataset
from eda_helper.intervals import holm_adjusted
from eda_helper.records import ArtifactData, Claim, LedgerEntry, StepInputs, StepResult
from eda_helper.refusals import Refused
from explore_walks import edit_run_file, go_to_the_end, prepared_study, printed_by
from test_steps_explore_links import write_clean

# The factorial's Factors, its Target and the column measured before each run.
FACTORS = ["temperature", "pressure"]
TARGET = "cycle_time"
BALANCE_COLUMN = "machine_age"
# Each combination of the factorial's levels is run this many times.
REPLICATES = 120
# The factorial's Objective: its Target, lower being better, and one declared hypothesis for
# each Factor.
FACTORIAL_OBJECTIVE = {
    "targets": [{"target": TARGET, "predictors": FACTORS, "better": "lower", "notes": ""}],
    "hypotheses": [
        {"target": TARGET, "predictors": ["temperature"],
         "claim": "Running hot shortens the cycle.", "direction": "two-sided", "notes": ""},
        {"target": TARGET, "predictors": ["pressure"],
         "claim": "Running at high pressure lengthens the cycle.", "direction": "two-sided",
         "notes": ""},
    ],
}
FACTORIAL_SECTION = {"factors": FACTORS, "balance_columns": [BALANCE_COLUMN]}
# What the experiment's steps do, in order, each said by a step's title: the checks come
# before any effect is read.
STEP_WORK = [
    ("read the design", re.compile(r"design", re.IGNORECASE)),
    ("run the checks", re.compile(r"sample ratio|balance|checks?\b", re.IGNORECASE)),
    ("read the effects", re.compile(r"effects?|ANOVA", re.IGNORECASE)),
    ("compare each Factor's levels with the best", re.compile(r"\bbest\b", re.IGNORECASE)),
]
# The columns a comparison with the best level shows, one row per level.
BEST_LEVEL_COLUMNS = ("level", "estimate", "low", "high", "tied_for_best", "spread",
                      "adjusted_spread", "reading")


@dataclasses.dataclass
class Experimented:
    """An experiment run of a Study, run through its steps to its Report: the Study's, the
    run's and the Clean dataset's folders, the Run file's Objective and experiment section, and
    the inputs the Report was given (every step's result, by step name)."""

    study_folder: Path
    run_folder: Path
    clean_folder: Path
    objective: dict[str, object]
    section: dict[str, object]
    inputs: StepInputs


def factorial_runs(seed: int = 8) -> pd.DataFrame:
    """A replicated 2 x 2 factorial in a random order: a high temperature takes 4 off the cycle
    time and a high pressure adds 3, each run's noise of standard deviation 2; the machine's age
    is drawn alike for every run, before it."""
    rng = np.random.default_rng(seed)
    cells = np.tile(np.arange(4), REPLICATES)
    rng.shuffle(cells)
    temperature = np.where(cells % 2 == 1, "high", "low")
    pressure = np.where(cells // 2 == 1, "high", "low")
    rows = cells.size
    cycle_time = (50 - 4 * (temperature == "high") + 3 * (pressure == "high")
                  + rng.normal(0, 2, rows))
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 360, rows), "D")
    return pd.DataFrame({
        "run_id": [f"r{number}" for number in range(rows)],
        "run_date": days.strftime("%Y-%m-%d"), "temperature": temperature,
        "pressure": pressure, BALANCE_COLUMN: np.round(rng.normal(5, 1, rows), 2),
        TARGET: np.round(cycle_time, 2)})


@contextlib.contextmanager
def experiment_report_kept(kept: list[StepInputs],
                           report_of: Callable[[StepInputs], report.ReportPlan] | None = None
                           ) -> Iterator[None]:
    """The experiment Workflow with its Report `report_of` (a stub Report when None), each
    StepInputs it is given kept in `kept`, for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPlan:
        kept.append(inputs)
        if report_of is None:
            return report_checks.stub_report(inputs)
        return report_of(inputs)

    with pytest.MonkeyPatch.context() as patch:
        topics = workflows.EXPERIMENT.topics if report_of else ()
        patch.setitem(workflows.WORKFLOWS, "experiment",
                      dataclasses.replace(workflows.EXPERIMENT, report=kept_and_written,
                                          topics=topics))
        yield


def experiment_run(folder: Path, slug: str, objective: dict[str, object],
                   section: dict[str, object],
                   report_of: Callable[[StepInputs], report.ReportPlan] | None = None
                   ) -> Experimented:
    """An experiment run `slug` of the prepared Study in `folder`, its Objective's Targets and
    hypotheses `objective` and its Run file's experiment section `section` (the keys it leaves
    out at their defaults), run to the end."""
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("experiment", slug)))
    run_folder = folder / f"run-experiment-{slug}-1"
    (clean_folder,) = folder.glob("clean-*")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["objective"].update(objective)
        content["experiment"].update(section)

    edit_run_file(run_folder, name_the_data)
    kept: list[StepInputs] = []
    with experiment_report_kept(kept, report_of):
        printed = go_to_the_end(started[0])
    assert "The run is done" in printed[-1], printed
    return Experimented(study_folder=folder, run_folder=run_folder, clean_folder=clean_folder,
                        objective=objective, section=section, inputs=kept[-1])


def prepared_factorial(folder: Path) -> Path:
    """A Study in `folder` whose prepare run has written the factorial's Clean dataset."""
    return prepared_study(folder, {"runs.csv": factorial_runs()}, date_column="run_date")


def artifacts_of(results: dict[str, StepResult]) -> list[ArtifactData]:
    """Every Artifact the steps made."""
    return [artifact for result in results.values() for artifact in result.artifacts]


def ledger_of(results: dict[str, StepResult]) -> list[LedgerEntry]:
    """Every Test ledger entry the steps made."""
    return [entry for result in results.values() for entry in result.ledger_entries]


def claims_of(results: dict[str, StepResult]) -> list[Claim]:
    """Every claim the steps made."""
    return [claim for result in results.values() for claim in result.claims]


def tables_with(results: dict[str, StepResult], columns: tuple[str, ...]) -> list[pd.DataFrame]:
    """Each table the steps made that holds every one of `columns`."""
    return [artifact.data for artifact in artifacts_of(results)
            if isinstance(artifact.data, pd.DataFrame)
            and set(columns) <= set(artifact.data.columns)]


def best_level_table(results: dict[str, StepResult], factor: str) -> pd.DataFrame:
    """The one table comparing `factor`'s levels with the best, indexed by level: the Artifact
    holding `BEST_LEVEL_COLUMNS` whose id or title names `factor`."""
    found = [artifact.data for artifact in artifacts_of(results)
             if isinstance(artifact.data, pd.DataFrame)
             and set(BEST_LEVEL_COLUMNS) <= set(artifact.data.columns)
             and (factor in artifact.id or factor in artifact.title)]
    assert len(found) == 1, (factor, len(found))
    (table,) = found
    return table.set_index(table["level"].astype(str))


def factor_clause(factor: str) -> str:
    """How a claim about `factor` opens."""
    return f"Since {factor} was assigned at random"


@pytest.fixture(scope="module")
def factorial(tmp_path_factory: pytest.TempPathFactory) -> Experimented:
    folder = prepared_factorial(tmp_path_factory.mktemp("factorial") / "study")
    return experiment_run(folder, "two-by-two", FACTORIAL_OBJECTIVE, FACTORIAL_SECTION)


@pytest.fixture(scope="module")
def every_row(factorial: Experimented) -> dict[str, pd.Series]:
    """Every row of the factorial's Clean dataset."""
    return open_clean_dataset(factorial.clean_folder)


# --- The Workflow's steps ---------------------------------------------------------------------


def test_experiment_is_built_from_its_own_steps_and_report() -> None:
    workflow = workflows.WORKFLOWS["experiment"]
    assert "experiment" in workflows.BUILT_WORKFLOWS
    assert workflow.steps
    assert {step.function.__module__ for step in workflow.steps} == {steps_experiment.__name__}
    assert workflow.report is report_experiment.experiment_report


def test_the_steps_read_the_design_check_it_then_read_effects_and_the_best_levels() -> None:
    titles = [step.title for step in workflows.WORKFLOWS["experiment"].steps]
    at = 0
    for work, said in STEP_WORK:
        doing = [number for number, title in enumerate(titles) if said.search(title)]
        later = [number for number in doing if number >= at]
        assert later, f"No step from step {at + 1} on says it does this: {work}. {titles}"
        at = later[0]


def test_no_step_reads_the_split_since_every_row_answers_the_hypotheses() -> None:
    workflow = workflows.WORKFLOWS["experiment"]
    reads = {read.partition(".")[0] for step in workflow.steps for read in step.reads}
    assert "split" not in reads
    assert {"objective", "inputs", "experiment"} <= reads


# --- A run of the factorial -------------------------------------------------------------------


def test_a_factorial_run_reads_end_to_end(factorial: Experimented) -> None:
    names = [step.function.__name__ for step in workflows.WORKFLOWS["experiment"].steps]
    assert list(factorial.inputs.earlier) == [*names, RUN_RECORD]
    assert artifacts_of(factorial.inputs.earlier)


def test_each_effect_is_read_from_every_row_of_the_clean_dataset(
        factorial: Experimented, every_row: dict[str, pd.Series]) -> None:
    design = designs.design_of(every_row, FACTORS)
    expected = designs.effects_of(every_row, design, TARGET, level=0.95).effects
    columns = ("effect", "lower", "upper")
    found = [table for table in tables_with(factorial.inputs.earlier, columns)
             if len(table) == len(expected)]
    assert any(all(np.allclose(np.sort(table[column].to_numpy(dtype=float)),
                               np.sort(expected[column].to_numpy(dtype=float)))
                   for column in columns)
               for table in found), expected


def test_every_declared_hypothesis_is_answered_once_with_holm_s_adjustment(
        factorial: Experimented, every_row: dict[str, pd.Series]) -> None:
    declared = [entry for entry in ledger_of(factorial.inputs.earlier)
                if entry.family == "declared"]
    hypotheses = FACTORIAL_OBJECTIVE["hypotheses"]
    assert len(declared) == len(hypotheses)
    for hypothesis in hypotheses:
        answering = [entry for entry in declared if entry.target == hypothesis["target"]
                     and entry.columns == hypothesis["predictors"]]
        assert len(answering) == 1, hypothesis
    raw = [entry.p_value for entry in declared]
    assert all(p_value is not None for p_value in raw)
    assert np.allclose([entry.adjusted_p_value for entry in declared], holm_adjusted(raw))
    assert {entry.n for entry in declared} == {len(every_row[TARGET])}


def test_everything_not_declared_is_marked_exploratory(factorial: Experimented) -> None:
    ledger = ledger_of(factorial.inputs.earlier)
    undeclared = [entry for entry in ledger if entry.family != "declared"]
    assert undeclared, "the interaction no hypothesis declared is in the Test ledger"
    assert {entry.family for entry in undeclared} == {"exploratory"}
    assert any(set(entry.columns) == set(FACTORS) for entry in undeclared), (
        "the temperature x pressure interaction, declared by no hypothesis, is exploratory")


def test_each_declared_hypothesis_has_one_primary_claim_inside_its_factor_s_clause(
        factorial: Experimented, every_row: dict[str, pd.Series]) -> None:
    primary = [claim for claim in claims_of(factorial.inputs.earlier) if claim.primary]
    hypotheses = FACTORIAL_OBJECTIVE["hypotheses"]
    assert len(primary) == len(hypotheses)
    for hypothesis in hypotheses:
        (factor,) = hypothesis["predictors"]
        opening = [claim for claim in primary if claim.text.startswith(factor_clause(factor))]
        assert len(opening) == 1, (factor, [claim.text for claim in primary])
        assert opening[0].n == len(every_row[TARGET])


def test_no_claim_opens_the_factor_clause_for_a_column_that_is_no_factor(
        factorial: Experimented) -> None:
    for claim in claims_of(factorial.inputs.earlier):
        opened = re.match(r"Since (.+?) was assigned at random", claim.text)
        if opened:
            assert opened.group(1) in FACTORS, claim.text
    assert not any(factor_clause(BALANCE_COLUMN) in claim.text
                   for claim in claims_of(factorial.inputs.earlier))


def test_each_factor_s_levels_are_compared_with_the_best_level(
        factorial: Experimented, every_row: dict[str, pd.Series]) -> None:
    values = every_row[TARGET].to_numpy(dtype=float)
    for factor in FACTORS:
        levels = np.asarray(every_row[factor].astype(object))
        expected = best_level.comparison_with_best(values, levels, better="lower",
                                                   level=0.95).table.set_index("level")
        table = best_level_table(factorial.inputs.earlier, factor)
        assert set(table.index) == set(expected.index.astype(str)), factor
        for column in ("estimate", "low", "high"):
            shown = table.loc[expected.index.astype(str), column].to_numpy(dtype=float)
            assert np.allclose(shown, expected[column].to_numpy(dtype=float)), (factor, column)


def test_each_level_s_spread_is_adjusted_by_the_other_factors(factorial: Experimented) -> None:
    """The other Factor moves cycle_time by 3, so a level's raw spread holds it and its
    adjusted spread doesn't: each level's adjusted spread is clearly the smaller."""
    for factor in FACTORS:
        table = best_level_table(factorial.inputs.earlier, factor)
        adjusted = table["adjusted_spread"].to_numpy(dtype=float)
        raw = table["spread"].to_numpy(dtype=float)
        assert np.isfinite(adjusted).all(), factor
        assert (adjusted < 0.9 * raw).all(), (factor, raw, adjusted)


def test_the_best_level_of_each_factor_is_the_one_with_the_shorter_cycle(
        factorial: Experimented) -> None:
    for factor, (best, worse) in {"temperature": ("high", "low"),
                                  "pressure": ("low", "high")}.items():
        table = best_level_table(factorial.inputs.earlier, factor)
        assert bool(table.loc[best, "tied_for_best"]), factor
        assert not bool(table.loc[worse, "tied_for_best"]), factor


# --- Runs the experiment can't fit ------------------------------------------------------------


def settings_run(folder: Path, runs: list[tuple[float, float]]) -> None:
    """Start the experiment run `settings` of temperature and pressure at `runs`, each made 10
    times, in a new Study in `folder` whose Clean dataset is written with no prepare run."""
    settings = np.array(runs * 10)
    rng = np.random.default_rng(5)
    rows = pd.DataFrame({
        "run_id": [f"r{number}" for number in range(len(settings))],
        "run_date": "2024-01-01", "temperature": settings[:, 0], "pressure": settings[:, 1],
        TARGET: settings[:, 0] / 10 + rng.normal(0, 1, len(settings))})
    eh.new_study(folder)
    number = {"type": "numeric"}
    write_clean(folder, "clean-runs-1", rows, {
        "run_id": {"type": "identifier"}, "run_date": {"type": "date", "format": "%Y-%m-%d"},
        "temperature": number, "pressure": number, TARGET: number},
        unit_key="run_id", date_column="run_date")
    printed_by(lambda: eh.open_study(folder).new_run("experiment", "settings"))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-runs-1"]
        content["objective"]["targets"] = [
            {"target": TARGET, "predictors": FACTORS, "notes": ""}]
        content["experiment"]["factors"] = FACTORS

    edit_run_file(folder / "run-experiment-settings-1", name_the_data)


CORNERS = [(150, 2), (150, 4), (180, 2), (180, 4)]


@pytest.mark.parametrize(("others", "said"), [
    ([(165, 3)], ["clean-runs-1 has 10 runs with every Factor at a third level at once "
                  "(temperature 165.0, pressure 3.0), as centre points are",
                  "can't fit them", "no run has one Factor alone at that level",
                  "doesn't check for a curve"]),
    ([(165, 3), (144, 3), (186, 3), (165, 1.6), (165, 4.4)],
     ["can't tell temperature and pressure apart", "central composite design"])],
    ids=["centre points", "central composite"])
def test_runs_at_a_middle_setting_of_every_factor_are_refused_before_any_fit(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, others: list[tuple[float, float]],
        said: list[str]) -> None:
    """It stopped after the fit with "A p-value must be between 0 and 1", which says neither
    what the design has nor what to do."""
    settings_run(tmp_path / "study", CORNERS + others)
    fitted = []
    monkeypatch.setattr(steps_experiment, "effects_of", lambda *_, **__: fitted.append(1))
    with pytest.raises(Refused) as refusal:
        eh.open_study(tmp_path / "study").open_run("settings").go()
    message = str(refusal.value)
    for part in [*said, "with a Cleaning script", "run prepare again", "run.go() again"]:
        assert part in message, message
    assert fitted == []


def test_the_runs_left_once_the_centre_points_are_out_go_to_the_end(tmp_path: Path) -> None:
    settings_run(tmp_path / "study", CORNERS)
    with experiment_report_kept([]):
        printed = go_to_the_end(eh.open_study(tmp_path / "study").open_run(
            "settings"))
    assert "The run is done" in printed[-1]


@pytest.mark.filterwarnings("ignore:covariance of constraints", "ignore:invalid value",
                            "ignore:The design matrix is rank-deficient")
def test_a_term_too_few_combinations_can_test_is_named(tmp_path: Path) -> None:
    settings_run(tmp_path / "study", [(1, 1), (1, 3), (2, 1), (2, 2), (3, 2)])
    with pytest.raises(Refused, match=f"with a value of {TARGET} can't test .*too few"):
        go_to_the_end(eh.open_study(tmp_path / "study").open_run("settings"))


# --- What the experiment's columns are --------------------------------------------------------


def test_no_step_counts_the_split_s_own_columns(factorial: Experimented) -> None:
    held = open_clean_dataset(factorial.clean_folder)
    assert "part" in held
    counted = {factorial.inputs.earlier[step.__name__].sizes["c"] for step in (
        steps_experiment.experiment_design, steps_experiment.experiment_checks,
        steps_experiment.experiment_effects, steps_experiment.best_levels)}
    assert counted == {len(data_columns_of(held))} != {len(held)}
