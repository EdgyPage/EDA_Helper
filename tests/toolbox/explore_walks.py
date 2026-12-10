"""The explore walks the explore tests read, and the helpers that walk them.

A walk is a run of a Study taken from its first `go` to its Report as a person takes it: `go`,
then `accept_all` or `decide`, then `go` again. Each walk a module-scoped fixture reads is made
once for the code that makes it and kept on disk between test sessions (`walked_runs`, keyed on
the Toolbox and this module, the SOURCES), and copied into each fixture that reads it: the
example Study's prepare walk (`prepared_example`) and explore walks (`walked_example`: at its
full size and suite, or at a tenth of its orders fitting SMALL_SUITE), that run narrowed by
suite.only (`narrowed_written`) or at the confidence level 0.99 (`written_at_99`), and the
planted Markov blankets' (`planted_blanket_walked`); and the models step run again with more of
the example's values missing (`planted_models_of`, `report_fills_models`), kept as its
Checkpoint keeps it (`kept_result`). test_steps_explore's and test_report_explore's files read
the same explore walks: the steps' tests the stub Report's step results (`explored_example`),
the Report's tests the real Report the runner writes from the same run's Checkpoints
(`written_example`). Every walk's code is here, so a change to it makes the walks again.

The suite's bootstraps draw RESAMPLES resamples in every walk rather than 2,000; the steps are
the real ones.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import io
import json
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import cache as column_cache
from eda_helper import (clean_dataset, intervals, report, report_explore, report_explore_models,
                        run_file, steps_explore, steps_explore_confirmation,
                        steps_explore_dataset, steps_explore_model_rows, steps_explore_models,
                        steps_explore_segments, suite_models, workflows)
from eda_helper import example as example_data
from eda_helper.checkpoints import saved_result, write_checkpoint
from eda_helper.records import StepInputs, StepResult
from eda_helper.run import Run

import walked_runs
from test_run_plan import prepare_run_file


# The test modules whose code makes the walks kept between sessions (`walked_runs`): this one;
# the planted Markov blankets' also take test_run_plan's prepare Run file.
SOURCES = (Path(__file__),)
BLANKET_SOURCES = (*SOURCES, Path(__file__).with_name("test_run_plan.py"))
# The bootstraps' resamples in every walk: enough for an interval, few enough to run fast.
RESAMPLES = 20


STUB_REPORT = "<!DOCTYPE html><title>explore's stub Report</title>"


TARGETS = {
    "order_value": ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                    "fuel_cost", "order_date_day_of_week"],
    "late": ["site", "channel", "priority", "items", "distance_km_log"],
    "priority": ["site", "channel", "items"],
}


# The units the Run file names for a Target (0.2 ticket 19 Q16); late and priority name none.
UNITS = {"order_value": "dollars"}
# The stated costs of a decision, in dollars, by actual class and then decided class: missing a
# late order costs 400 and a false alarm 50, so a calibrated model's cheapest cutoff for
# deciding "yes" is near 50 / 450, far below 0.5; and deciding a High priority order is Low or
# Medium costs far more than the other misses, so the cost-weighted rule decides High more
# often than the most likely class does.
COSTS = {"units": "dollars",
         "late": {"no": {"no": 0, "yes": 50}, "yes": {"no": 400, "yes": 0}},
         "priority": {"Low": {"Low": 0, "Medium": 20, "High": 40},
                      "Medium": {"Low": 150, "Medium": 0, "High": 20},
                      "High": {"Low": 600, "Medium": 300, "High": 0}}}


HYPOTHESIS = {"target": "order_value", "predictors": ["priority"],
              "claim": "Orders of higher priority are worth more.", "notes": ""}


# A declared hypothesis per direction: one the data bear out one-sided, one whose estimate goes
# the other way, and one on a test with no one-sided form, which is tested two-sided.
GREATER = {"target": "order_value", "predictors": ["items"], "direction": "greater",
           "claim": "Orders of more items are worth more.", "notes": ""}


OTHER_WAY = {"target": "late", "predictors": ["distance_km_log"], "direction": "less",
             "claim": "Orders that travel farther are late less often.", "notes": ""}


TWO_SIDED_ONLY = {"target": "late", "predictors": ["priority"], "direction": "less",
                  "claim": "Orders of higher priority are late less often.", "notes": ""}


HYPOTHESES = [HYPOTHESIS, GREATER, OTHER_WAY, TWO_SIDED_ONLY]


SUITE_ADD = ["western_electric_2", "two_way_anova:site:channel", "one_proportion:late:0.1",
             "control_chart:distance_km", "naive_bayes"]


# The models the small explore run fits: a regression for each Target's type and one tree.
SMALL_SUITE = ["baseline", "ols", "logit", "ordered_logit", "shallow_tree"]


@contextlib.contextmanager
def fewer_resamples() -> Iterator[None]:
    """The suite's bootstraps at RESAMPLES resamples, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", RESAMPLES)
        yield


@contextlib.contextmanager
def stub_report_in_place(results: list[dict[str, StepResult]], *,
                         winner_charts: bool = False) -> Iterator[None]:
    """The prepare and explore Workflows with a stub Report, which keeps the results it is
    given in `results`. When requested, it registers just the winner graphs in the packet."""

    def stub_report(inputs: StepInputs) -> report.ReportPage:
        results.append(inputs.earlier)
        charts = []
        if winner_charts and "confirmation" in inputs.earlier:
            links = report.links_of(inputs, [])
            for profile in report_explore._profiles_of(inputs):
                report_explore_models._winner_warnings_of(profile, links,
                                                          inputs.run_file["suite"])
            charts = list(links.drawn.values())
        return report.ReportPage(text=STUB_REPORT, charts=charts)

    with pytest.MonkeyPatch.context() as patch:
        for name, workflow in (("prepare", workflows.PREPARE), ("explore", workflows.EXPLORE)):
            patch.setitem(workflows.WORKFLOWS, name,
                          dataclasses.replace(workflow, report=stub_report))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def edit_run_file(run_folder: Path, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = run_file.read_run_file(run_folder / "run.json")
    change(content)
    run_file.write_run_file(content, run_folder / "run.json")


def read_content(run_folder: Path) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run_folder / "run.json")


def go_to_the_end(run: Run, decide: Callable[[Run], None] | None = None) -> list[str]:
    """Call `go`, and after each stop `accept_all` (and `decide`, where given), until the run
    is done; return what each `go` printed."""
    printed = []
    for _ in range(8):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return printed
        printed_by(run.accept_all)
        if decide is not None:
            printed_by(lambda: decide(run))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def decide_warned(run: Run) -> None:
    """Accept, with a reason, each open Proposal that warns (accept_all leaves those)."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["warn"] and proposal["id"] not in content["decisions"]:
            run.decide(proposal["id"], "accept", reason="Checked; the numbers are as expected.")


def prepared_study(folder: Path, raw: dict[str, pd.DataFrame] | None = None,
                   date_column: str = "order_date") -> Path:
    """A Study in `folder` whose prepare run has written its Clean dataset: the example
    Study's, or one from the Raw data `raw` names, by file name. Return its folder."""
    if raw is None:
        study = eh.example_study(folder)
        sources = ["orders.zip"]
    else:
        study = eh.new_study(folder)
        for name, table in raw.items():
            table.to_csv(folder / "raw" / name, index=False)
        sources = list(raw)
    printed_by(lambda: study.new_run("prepare", "first-look"))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = sources
        content["split"]["date_column"] = date_column

    run_folder = folder / "run-prepare-first-look-1"
    edit_run_file(run_folder, name_the_data)
    run = opened_run(folder, "first-look")

    def decide_dates(run: Run) -> None:
        content = read_content(run._folder)
        if "type:billing_date" in [p["id"] for p in content["proposals"]] and (
                "type:billing_date" not in content["decisions"]):
            run.decide("type:billing_date", {"type": "date", "format": "%d/%m/%Y"},
                       reason="Billing is on the first of each month.")
        decide_warned(run)

    with stub_report_in_place([]):
        go_to_the_end(run, decide_dates)
    return folder


def prepared_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """`prepared_study(folder)` for the example Study, its prepare run walked once for the
    code that makes it (`walked_runs`) and copied into `folder`."""
    return walked_runs.copied_build(factory, "prepared-example", prepared_study, folder,
                                    sources=SOURCES)


def prepared_small_example(factory: pytest.TempPathFactory, folder: Path) -> Path:
    """`prepared_example`, of an example Study whose sites take a tenth of the orders (about
    5,000): the same columns, problems and Split, prepared once for the code
    that makes it."""

    def prepared_small(tree: Path) -> Path:
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(example_data, "QUIET_DAY_ORDERS",
                          {site: orders / 10 for site, orders in
                           example_data.QUIET_DAY_ORDERS.items()})
            return prepared_study(tree)

    return walked_runs.copied_build(factory, "prepared-small-example", prepared_small, folder,
                                    sources=SOURCES)


def opened_run(folder: Path, slug: str) -> Run:
    """The run `slug` of the Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run(slug)))
    return opened[0]


def new_explore_run(folder: Path, targets: dict[str, list[str]], *, slug: str = "explore",
                    hypotheses: list[dict[str, object]] | None = None,
                    grouping: list[str] | None = None,
                    suite_add: list[str] | None = None,
                    units: dict[str, str] | None = None,
                    costs: dict[str, object] | None = None) -> Run:
    """A new explore run of the Study in `folder`, reading its Clean dataset, with `targets`
    and their Predictors, the `units` named for some of them, and the stated `costs` of
    deciding some of them, where given. Its `suite.search` is "off": a test of the search
    turns it on in a run of its own, so no walk repeats the search. Its
    `suite.interaction_models` is 1: only the setting's own tests fit more."""
    if units is None:
        units = {}
    printed_by(lambda: _study(folder).new_run("explore", slug))
    (run_folder,) = folder.glob(f"run-explore-{slug}-*")
    (clean_folder,) = folder.glob("clean-*")

    def write_objective(content: dict[str, object]) -> None:
        content["objective"]["question"] = ("What goes with each Target, and where do models "
                                            "miss?")
        content["objective"]["targets"] = [
            {"target": target, "predictors": predictors, "notes": ""}
            for target, predictors in targets.items()]
        for entry in content["objective"]["targets"]:
            if entry["target"] in units:
                entry["units"] = units[entry["target"]]
        content["objective"]["hypotheses"] = hypotheses or []
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = grouping or []
        content["suite"]["add"] = suite_add or []
        content["objective"]["costs"] = costs or {}
        content["suite"]["search"] = "off"
        content["suite"]["interaction_models"] = 1

    edit_run_file(run_folder, write_objective)
    return opened_run(folder, slug)


def _study(folder: Path) -> eh.study.Study:
    """The Study in `folder`, opened quietly."""
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder)))
    return opened[0]


@dataclasses.dataclass
class Explored:
    """The example Study's explore run, run to its end: the Study's and run's folders, what
    each `go` printed, what the packet held at each stop, every step's result, and the models
    each call scoring the Confirmation part was given, by Target."""

    study_folder: Path
    run_folder: Path
    printed: list[str]
    packet_at_stops: list[list[str]]
    results: dict[str, StepResult]
    confirmed: dict[str, list[list[str]]]


def packet_files(run_folder: Path) -> list[str]:
    """Every file of the run's Data packet, by its path in the packet."""
    packet = run_folder / "packet"
    if not packet.is_dir():
        return []
    return sorted(path.relative_to(packet).as_posix() for path in packet.rglob("*.*"))


# What a shared walk kept beside its Study: its run's folder in the Study, what each `go`
# printed, the packet at each stop and the models each Confirmation scoring was given.
WALK_RECORD = "walk.json"


def walked_example(factory: pytest.TempPathFactory, into: Path, *,
                   small: bool = False) -> Path:
    """The example's explore run `explored_to_the_end` walks, at its full size and suite, or,
    where `small`, of `prepared_small_example` fitting SMALL_SUITE: walked once for the code
    that makes it (`walked_runs`) and copied into `into`, its Study at `into / "study"`, its
    WALK_RECORD beside it. It holds the stub Report: each fixture writes its own Report from
    the run's Checkpoints (`report_rebuilt`). Return the run's folder."""

    def walk(tree: Path) -> None:
        if small:
            folder = prepared_small_example(factory, tree / "study")
            walked = explored_to_the_end(folder, only=SMALL_SUITE,
                                         decide=keep_hypotheses_predictors)
        else:
            walked = explored_to_the_end(prepared_example(factory, tree / "study"))
        record = {"run_folder": walked.run_folder.relative_to(tree).as_posix(),
                  "printed": walked.printed, "packet_at_stops": walked.packet_at_stops,
                  "confirmed": walked.confirmed}
        (tree / WALK_RECORD).write_text(json.dumps(record), encoding="utf-8")

    name = "explored-small-example" if small else "explored-example"
    walked_runs.copied_build(factory, name, walk, into, sources=SOURCES)
    record = json.loads((into / WALK_RECORD).read_text(encoding="utf-8"))
    return into / record["run_folder"]


def report_rebuilt(run_folder: Path) -> None:
    """Call `go` on the explore run in `run_folder`, done before, so the Workflow's Report,
    as the caller has set it, is written again from the run's Checkpoints: no step runs."""
    run = opened_run(run_folder.parent, run_folder.name)
    with fewer_resamples():
        printed = printed_by(run.go)
    assert "Report rebuilt; no step ran." in printed, printed


def explored_example(factory: pytest.TempPathFactory, into: Path, *,
                     small: bool = False) -> Explored:
    """`walked_example`'s run, as `explored_to_the_end` gave it: its stub Report written again
    from its Checkpoints, which gives every step's result."""
    run_folder = walked_example(factory, into, small=small)
    record = json.loads((into / WALK_RECORD).read_text(encoding="utf-8"))
    results: list[dict[str, StepResult]] = []
    with stub_report_in_place(results, winner_charts=True):
        report_rebuilt(run_folder)
    return Explored(study_folder=run_folder.parent, run_folder=run_folder,
                    printed=record["printed"], packet_at_stops=record["packet_at_stops"],
                    results=results[-1], confirmed=record["confirmed"])


def keep_hypotheses_predictors(run: Run) -> None:
    """`decide_warned`, but rejecting each Proposal to leave a Predictor out: on the smaller
    example the Run plan offers to leave out items, which a declared hypothesis names."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        if proposal["id"].startswith("leave_out:") and proposal["id"] not in (
                content["decisions"]):
            run.decide(proposal["id"], "reject", reason="A declared hypothesis names it.")
    decide_warned(run)


def example_explore_run(folder: Path, *, only: list[str] | None = None) -> Run:
    """A new explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named: the one place the shared walks'
    suite settings are written."""
    run = new_explore_run(folder, TARGETS, slug="first-look-explore", hypotheses=HYPOTHESES,
                          grouping=["site"], suite_add=SUITE_ADD, units=UNITS,
                          costs=COSTS)
    if only is not None:
        edit_run_file(run._folder, lambda content: content["suite"].update(only=only))
    return run


def explored_to_the_end(folder: Path, *, only: list[str] | None = None,
                        decide: Callable[[Run], None] = decide_warned) -> Explored:
    """The explore run of the prepared Study in `folder` with TARGETS, HYPOTHESES and
    SUITE_ADD, fitting `only` those models where named, run to its end with a stub Report,
    `decide` deciding what `accept_all` leaves at each stop."""
    run = example_explore_run(folder, only=only)
    results: list[dict[str, StepResult]] = []
    printed = []
    packet_at_stops = []
    confirmed: dict[str, list[list[str]]] = {}
    scored_there = steps_explore_confirmation.confirmation_scores_of

    def counted(fits: list[suite_models.FittedModel], chosen: list[str],
                rows: suite_models.ModelRows, seed: int, *, keep_ranking_draws: bool = False
                ) -> suite_models.ModelScores:
        confirmed.setdefault(rows.target, []).append(list(chosen))
        return scored_there(fits, chosen, rows, seed, keep_ranking_draws=keep_ranking_draws)

    with (stub_report_in_place(results, winner_charts=True), fewer_resamples(),
          pytest.MonkeyPatch.context() as patch):
        patch.setattr(steps_explore_confirmation, "confirmation_scores_of", counted)
        for _ in range(8):
            printed.append(printed_by(run.go))
            packet_at_stops.append(packet_files(run._folder))
            if "The run is done" in printed[-1]:
                break
            printed_by(run.accept_all)
            printed_by(lambda: decide(run))
    return Explored(study_folder=folder, run_folder=run._folder, printed=printed,
                    packet_at_stops=packet_at_stops, results=results[-1],
                    confirmed=confirmed)


# --- suite.only: a run narrowed to a list, or to the best of an earlier run ------------------


# A narrowed run's list: gradient boosting for every Target, OLS for the number Target, the
# Logit for the yes/no one and the ordered Logit for the ordered category; Poisson regression
# reads only a count Target, which this run has none of.
NARROWED = ["gradient_boosting", "ols", "logit", "ordered_logit", "poisson"]


def narrowed_run_file(content: dict[str, object], only: list[str] | str) -> None:
    """Narrow the Run file `content` to `only` (a list of models, or "best"), with no model
    added beyond it: none named in suite.add, no model Proposal accepted."""
    content["suite"]["only"] = only
    models = {row.name for row in suite_models.MODELS}
    content["suite"]["add"] = [name for name in content["suite"]["add"] if name not in models]
    content["decisions"] = {proposal_id: decision
                            for proposal_id, decision in content["decisions"].items()
                            if not proposal_id.startswith("model:")}


# --- Fills: a model's missing values given a value, on the Training part only ----------------


# The share of each column's rows the fills' tests make missing, beyond those the example
# already misses: enough that order_value's and late's complete rows would drop more than 10%
# of the Training part, distance_km costing more rows than travel_minutes; with distance_km
# filled, order_value's drop under 10% again.
PLANTED_MISSING = {"distance_km": 0.15, "distance_km_log": 0.15, "travel_minutes": 0.04}


ACCEPTED = {"answer": "accept", "reason": "Fill them rather than drop the rows.",
            "date": "2026-12-06", "new_value": None, "made_in_bulk": False, "stale": False}


@contextlib.contextmanager
def planted_missing() -> Iterator[None]:
    """The Clean dataset explore's steps open with PLANTED_MISSING's share of each column's
    rows missing, the same rows each time it is opened, for as long as the block runs."""
    opened = clean_dataset.open_clean_dataset

    def with_missing(folder: Path, names: list[str] | None = None) -> dict[str, pd.Series]:
        columns = opened(folder, names)
        for seed, (name, share) in enumerate(PLANTED_MISSING.items()):
            if name in columns:
                values = columns[name].to_numpy(dtype=np.float64, copy=True)
                values[np.random.default_rng(seed).random(len(values)) < share] = np.nan
                columns[name] = pd.Series(values, name=name)
        return columns

    with pytest.MonkeyPatch.context() as patch:
        for module in (steps_explore, steps_explore_dataset, steps_explore_model_rows,
                       steps_explore_segments):
            patch.setattr(module, "open_clean_dataset", with_missing)
        yield


def models_with_planted_missing(inputs: StepInputs) -> StepResult:
    """The models step run on `inputs` with PLANTED_MISSING planted."""
    with planted_missing(), fewer_resamples():
        return steps_explore_models.models(inputs)


def order_value_models_planted(explored: Explored,
                               change: Callable[[dict[str, object]], None] | None = None
                               ) -> StepResult:
    """The models step of the example's explore run run again for order_value alone, with
    PLANTED_MISSING planted and its Run file changed by `change`, where given."""
    content = read_content(explored.run_folder)
    content["objective"]["targets"] = [entry for entry in content["objective"]["targets"]
                                       if entry["target"] == "order_value"]
    if change is not None:
        change(content)
    return models_with_planted_missing(StepInputs(run_file=content, earlier=explored.results,
                                                  study_folder=explored.study_folder))


# --- Markov blankets found from the Split ----------------------------------------------------


def _blanket_part(rows: int, seed: int, *, other_parent_weight: float,
                  held_out_weight: float) -> pd.DataFrame:
    """A child of delay and order_size, and a separate Target with its own Predictor."""
    rng = np.random.default_rng(seed)
    (staff, delay_noise, order_size, refund_noise, validation_noise, traffic,
     duration_noise) = rng.normal(size=(7, rows))
    delay = 0.8 * staff + delay_noise
    return pd.DataFrame({
        "staff": staff, "delay": delay, "order_size": order_size,
        "refund": 1.2 * delay + other_parent_weight * order_size + refund_noise,
        "validation_only": held_out_weight * delay + validation_noise,
        "traffic": traffic, "duration": traffic + duration_noise,
        "site": rng.choice(["north", "south", "east"], size=rows),
    })


def planted_blanket_run(folder: Path) -> Run:
    """Make an Explore run with a known Split and no drawn Causal graph."""
    eh.new_study(folder)
    rows_by_part = [4000, 2200, 1300]
    training = _blanket_part(rows_by_part[0], 31, other_parent_weight=1, held_out_weight=0)
    validation = _blanket_part(
        rows_by_part[1], 52, other_parent_weight=0.15, held_out_weight=1.5)
    confirmation = _blanket_part(
        rows_by_part[2], 73, other_parent_weight=1.5, held_out_weight=0)
    table = pd.concat([training, validation, confirmation], ignore_index=True)
    table["unit_id"] = (np.arange(len(table)) // 5).astype(str)
    types = {name: {"type": "numeric"} for name in table}
    types["site"] = {"type": "categorical"}
    types["unit_id"] = {"type": "identifier"}
    cache_folder = folder / "cache-orders"
    column_cache.write_column_cache([table.astype("string")], types, cache_folder)
    prepare_path = folder / "prepare.json"
    run_file.write_run_file(prepare_run_file("unit_id"), prepare_path)
    clean_dataset.write_clean_dataset(
        folder / "clean-orders-1", cache_folder=cache_folder, cached_columns=list(table),
        new_columns={}, part=pd.Series(np.repeat(clean_dataset.PARTS, rows_by_part)),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    run = new_explore_run(folder, {
        "delay": ["staff", "order_size", "refund", "validation_only", "site"],
        "duration": ["traffic", "site"],
    })
    edit_run_file(run._folder, lambda content: content["suite"].update(only=["ols"]))
    return run


@dataclasses.dataclass
class Written:
    """An explore run's Report as the runner wrote it, its text, and the inputs it was
    written from."""

    report_file: Path
    text: str
    inputs: StepInputs


@contextlib.contextmanager
def inputs_kept(kept: list[StepInputs]) -> Iterator[None]:
    """explore's Workflow with its real Report, each StepInputs it is given kept in `kept`,
    for as long as the block runs."""

    def kept_and_written(inputs: StepInputs) -> report.ReportPage:
        kept.append(inputs)
        return report_explore.explore_report(inputs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "explore",
                      dataclasses.replace(workflows.EXPLORE, report=kept_and_written))
        yield


def written_example(factory: pytest.TempPathFactory, into: Path, *,
                    small: bool = False) -> Written:
    """The explore run `walked_example` walks once for the steps' and the Report's tests,
    copied into `into`, and the Report the runner writes from its Checkpoints."""
    return report_written(walked_example(factory, into, small=small))


def report_written(run_folder: Path) -> Written:
    """The explore run in `run_folder`, done before, and the Report the runner writes again
    from its Checkpoints."""
    kept: list[StepInputs] = []
    with inputs_kept(kept):
        report_rebuilt(run_folder)
    report_file = run_folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1])


def run_folder_in(folder: Path) -> Path:
    """The one explore run's folder of the Study in `folder`."""
    (run_folder,) = folder.glob("run-explore-*")
    return run_folder


def narrowed_written(factory: pytest.TempPathFactory) -> Written:
    """The example's full explore run (`written_example`), copied and run again narrowed to
    the models NARROWED names, and its Report: walked once for the code that makes it."""

    def walk(tree: Path) -> None:
        written_example(factory, tree)
        run = opened_run(tree / "study", "first-look-explore")
        edit_run_file(run._folder, lambda content: narrowed_run_file(content, NARROWED))
        # The rerun reaches the Confirmation part again, which warns that it was opened twice.
        with fewer_resamples(), warnings.catch_warnings():
            warnings.filterwarnings("ignore", "The Confirmation part has now been opened",
                                    UserWarning)
            go_to_the_end_keeping_the_list(run)

    into = factory.mktemp("narrowed")
    walked_runs.copied_build(factory, "narrowed-example", walk, into, sources=SOURCES)
    return report_written(run_folder_in(into / "study"))


def written_at_99(factory: pytest.TempPathFactory) -> Written:
    """The example's explore run at the confidence level 0.99, its bootstraps drawn
    RESAMPLES times, and its Report: walked once for the code that makes it."""

    def walk(tree: Path) -> None:
        folder = prepared_example(factory, tree / "study")
        slug = "first-look-explore"
        first = new_explore_run(folder, TARGETS, slug=slug, hypotheses=[HYPOTHESIS],
                                grouping=["site"], suite_add=SUITE_ADD, units=UNITS)

        def set_the_level(content: dict[str, object]) -> None:
            content["objective"]["confidence"] = 0.99

        edit_run_file(first._folder, set_the_level)
        with fewer_resamples(), more_resamples_as_few():
            go_to_the_end(opened_run(folder, slug), decide_warned)

    into = factory.mktemp("example-99")
    walked_runs.copied_build(factory, "explored-example-99", walk, into, sources=SOURCES)
    with more_resamples_as_few():
        return report_written(run_folder_in(into / "study"))


@contextlib.contextmanager
def more_resamples_as_few() -> Iterator[None]:
    """The bootstraps at a level past 97.5% drawn RESAMPLES times too, for as long as the
    block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "MORE_RESAMPLES", RESAMPLES)
        yield


def kept_result(factory: pytest.TempPathFactory, name: str,
                result_of: Callable[[], StepResult]) -> StepResult:
    """`result_of()`, a step's result, made once for the code that makes it (`walked_runs`)
    and kept as the step's Checkpoint keeps it: all but its study items and sizes."""

    def build(tree: Path) -> None:
        write_checkpoint(tree, name, name, result_of())

    into = factory.mktemp(name)
    walked_runs.copied_build(factory, name, build, into, sources=SOURCES)
    result = saved_result(into, name, name)
    assert result is not None, name
    return result


def planted_models_of(factory: pytest.TempPathFactory, explored_full: Explored, *,
                      filled: bool = False) -> StepResult:
    """`order_value_models_planted` of the full example's explore run (`explored_full`), the
    fill it proposes accepted where `filled`: made once for the code that makes it."""

    def accept_the_fill(content: dict[str, object]) -> None:
        content["decisions"]["fill:order_value"] = dict(ACCEPTED)

    return kept_result(factory, "filled-models" if filled else "planted-models",
                       lambda: order_value_models_planted(
                           explored_full, accept_the_fill if filled else None))


def report_fills_models(factory: pytest.TempPathFactory, example_full: Written) -> StepResult:
    """The models step of the full example's explore run (`example_full`, its Report's
    inputs) run again with PLANTED_MISSING planted and the Run file's columns.fills filling
    distance_km with its median: made once for the code that makes it."""

    def models() -> StepResult:
        content = read_content(example_full.report_file.parent)
        content["columns"]["fills"] = {"distance_km": "median"}
        planted = copy.deepcopy(example_full.inputs)
        return models_with_planted_missing(dataclasses.replace(planted, run_file=content))

    return kept_result(factory, "report-fills-models", models)


def planted_blanket_walked(factory: pytest.TempPathFactory) -> Run:
    """The planted Markov blankets' explore run (`planted_blanket_run`) gone to its end,
    rejecting each warned Proposal: walked once for the code that makes it."""

    def keep_columns(run: Run) -> None:
        content = read_content(run._folder)
        for proposal in content["proposals"]:
            if proposal["warn"] and proposal["id"] not in content["decisions"]:
                run.decide(proposal["id"], "reject", reason="Checked the recording time.")

    def walk(tree: Path) -> None:
        run = planted_blanket_run(tree / "study")
        with fewer_resamples():
            go_to_the_end(run, keep_columns)

    into = factory.mktemp("blanket")
    walked_runs.copied_build(factory, "planted-blanket", walk, into, sources=BLANKET_SOURCES)
    run_folder = run_folder_in(into / "study")
    return opened_run(run_folder.parent, run_folder.name)


def go_to_the_end_keeping_the_list(run: eh.run.Run) -> None:
    """Call `go` until the run is done, rejecting each model Proposal (so the run fits only
    the models its list names) and accepting the rest."""
    for _ in range(8):
        if "The run is done" in printed_by(run.go):
            return
        content = run_file.read_run_file(run._folder / "run.json")
        for proposal in content["proposals"]:
            if proposal["id"].startswith("model:") and proposal["id"] not in (
                    content["decisions"]):
                printed_by(lambda proposal_id=proposal["id"]: run.decide(
                    proposal_id, "reject", reason="The run fits only the models it names."))
        printed_by(run.accept_all)
        printed_by(lambda: decide_warned(run))
    raise AssertionError("The narrowed run never finished.")
