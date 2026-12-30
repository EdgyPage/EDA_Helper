"""Measure a serial sweep of the shipped Workflows on the wide synthetic Study.

Run this file with --full -n 0 -s --workflow-growth-out PROFILE.json. The three points
use actual Raw order counts and the same width, seeded generator and Run file templates.
Study generation is outside the measured sweep. With --workflow-growth-every-model, explore
names every model neither always run nor out, fits a Target of each type and accepts the
models step's Proposals, and each model's fits and predictions are timed
(docs/runtime-growth.md).
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import re
import sys
import time
import zipfile
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from pathlib import Path

import pytest

import eda_helper as eh
import end_to_end
import test_memory_budget as wide
from explore_walks import (decide_the_dates, edit_run_file, experiment_on_the_orders,
                           forecast_the_orders, new_run, printed_by)
from eda_helper import (bayesian_network, example, intervals, model_cards, run_file,
                        run_summary, search, steps_explore_model_time_to_event, suite_models,
                        workflows)
from eda_helper import run as run_module
from eda_helper.graph import (AttachedDataset, CausalGraph, Node, check_causal_graph,
                              write_causal_graph)
from eda_helper.paths import PACKET_FOLDER, RAW_FOLDER, RUN_FILE
from eda_helper.report_history import PUBLICATION
from eda_helper.run import Run
from eda_helper.runtime_growth import compare_rows
from eda_helper.steps_explore_models import OPTIONAL_MODEL_PROPOSAL_PREFIXES

WORKLOAD = "wide synthetic orders and staffing"


# The memory test's runs, and the two Workflows it doesn't run, on the same Clean orders.
RUNS = wide.RUNS | {
    "experiment": ("experiment", "channel-and-priority", experiment_on_the_orders),
    "forecast": ("forecast", "site-values", forecast_the_orders),
}
RUN_ORDER = (*wide.PREPARE_RUNS, "describe", *wide.RUNS_AT_ONCE, "experiment", "forecast")
SETTING_KEYS = ("inputs", "objective", "columns", "split", "suite", "effects", "periods",
                "experiment", "forecast", "combinations", "cleaning_scripts", "graphs")
# The Report's seconds apart from analysis, as each Report's publication.json records them.
REPORT_METRICS = ("graph_seconds", "assembly_seconds", "verification_seconds")
# Every model whose tier is neither "always run" nor out: the every-model mode names each.
EVERY_MODEL = tuple(str(row["name"]) for row in run_file.MODEL_DATA
                    if row["tier"] not in ("always run", run_file.OUT))
# The every-model mode's Target of each type the suite fits (a number, a count, yes/no, a
# category, an ordinal and a time to an event) with its Predictors, the full build of
# 2026-12-19's, on the example's columns of the wide orders.
EVERY_MODEL_TARGETS = (
    ("order_value", ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                     "fuel_cost"]),
    ("items", ["site", "channel", "priority", "distance_km"]),
    ("late", ["site", "channel", "priority", "items", "distance_km"]),
    ("channel", ["site", "priority", "items", "distance_km"]),
    ("priority", ["site", "channel", "items"]),
    ({"duration": "travel_minutes", "event": "late"}, ["site", "channel", "priority", "items"]),
)
# The every-model mode's Causal graph of the orders alone, drawn before explore so its suite
# can fit the Bayesian network: the order's measures, then its value and whether it was late,
# each Target's type as the suite reads it. The effects run's graph spans staffing too, so
# explore, on the orders, can't use it; this one takes the next version.
NETWORK_TARGET_TYPES = {"order_value": "numeric", "late": "boolean"}
EVERY_MODEL_GRAPH = CausalGraph(
    version="causal-graph-2",
    nodes=[Node(name=name,
                datasets=[AttachedDataset(dataset="clean-orders-1", columns=columns)])
           for name, columns in (("order", ["site", "channel", "priority", "items",
                                            "distance_km"]),
                                 ("value", ["order_value"]), ("lateness", ["late"]))],
    edges=[("order", "value"), ("order", "lateness")],
)


def raw_order_size(archive: Path) -> tuple[int, list[str]]:
    """Count Raw order records and read their shared headings outside the timing."""
    rows = 0
    headings = []
    with zipfile.ZipFile(archive) as source:
        for name in source.namelist():
            with source.open(name) as member, io.TextIOWrapper(member, encoding="utf-8") as txt:
                reader = csv.reader(txt)
                columns = next(reader)
                if headings:
                    assert columns == headings
                headings = columns
                rows += sum(1 for _ in reader)
    return rows, headings


def _study_at(folder: Path, scale: float) -> tuple[eh.Study, Path]:
    """Create one isolated Study with scaled order rates and the original wide columns."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example, "QUIET_DAY_ORDERS",
                      {site: scale * rate for site, rate in example.QUIET_DAY_ORDERS.items()})
        patch.setattr(example, "_raw_orders", wide.wider_raw_orders)
        study = eh.example_study(folder)
    return study, folder / RAW_FOLDER / "orders.zip"


def _step_work(done: end_to_end.Ran) -> list[dict[str, object]]:
    """Keep measured times and stated operation estimates from the Run summary."""
    lines = end_to_end.packet_rows(done, "table/run-summary.csv")
    planned = workflows.BUILT_WORKFLOWS[done.workflow].steps
    planned_steps = {step.function.__name__ for step in planned}
    assert {line["step"] for line in lines} == planned_steps
    return [{"step": line["step"], "piece": line["piece"], "rows": int(line["rows"]),
             "columns": int(line["columns"]), "seconds": float(line["seconds"]),
             "operations": float(line["operations"]) if line["operations"] else None,
             "stated_cost": line["big_o"]} for line in lines]


def _execution_evidence(folder: Path) -> dict[str, object]:
    """Read final Decisions and Model card fit settings, omitting fitted values and row data."""
    content = run_file.read_run_file(folder / RUN_FILE)
    decisions = {
        name: {key: decision[key] for key in ("answer", "new_value", "stale")}
        for name, decision in sorted(content["decisions"].items())
    }
    cards = []
    directory = folder / PACKET_FOLDER / model_cards.CARD_PREFIX
    fields = ("target", "model", "predictor_set", "settings", "sample")
    for file in sorted(directory.glob("*.json")):
        card = json.loads(file.read_text(encoding="utf-8"))
        # A Bayesian network's card has a shape of its own: keep the fields a card holds.
        fit = {key: card[key] for key in fields if key in card}
        fit["predictor_names"] = [predictor["name"] for predictor in card.get("predictors", [])]
        cards.append(fit)
    return {"decisions": decisions, "model_cards": cards}


def test_records_realized_choices_and_fit_samples(tmp_path: Path) -> None:
    content = run_file.starting_run_file("explore")
    content["decisions"] = {"drop:notes": {
        "answer": "accept", "reason": "", "date": "2026-12-04", "new_value": None,
        "made_in_bulk": False, "stale": False}}
    run_file.write_run_file(content, tmp_path / RUN_FILE)
    cards = tmp_path / PACKET_FOLDER / model_cards.CARD_PREFIX
    cards.mkdir(parents=True)
    sample = {"population": 80_000, "size": 50_000, "method": "seeded", "seed": 2024}
    card = {"target": "order_value", "model": "quantile_median", "predictor_set": "full",
            "settings": [{"setting": "max_iter", "value": 1000, "default": 1000}],
            "sample": sample, "predictors": [{"name": "items"}], "coefficients": []}
    (cards / "order_value-quantile_median-full.json").write_text(json.dumps(card),
                                                               encoding="utf-8")

    recorded = _execution_evidence(tmp_path)

    assert recorded["decisions"] == {
        "drop:notes": {"answer": "accept", "new_value": None, "stale": False}}
    assert recorded["model_cards"] == [
        {key: card[key] for key in ("target", "model", "predictor_set", "settings", "sample")}
        | {"predictor_names": ["items"]}]


def _answer_what_waits(run: Run) -> None:
    """Accept every Proposal that needs no reason, then decide the billing date and each
    warned Proposal as the README walks them."""
    printed_by(run.accept_all)
    printed_by(lambda: decide_the_dates(run))


def _go_to_the_end(run: Run, answer: Callable[[Run], None]) -> list[float]:
    """Call `go`, then `answer` at each stop, until the run is done; return each sitting's
    seconds, its call of `go`."""
    printed = []
    sittings = []
    for _ in range(8):
        started = time.perf_counter()
        printed.append(printed_by(run.go))
        sittings.append(time.perf_counter() - started)
        if "The run is done" in printed[-1]:
            return sittings
        answer(run)
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def _answer_default_explore(run: Run) -> None:
    """Close optional Model proposals with the default fits and fills."""
    content = run_file.read_run_file(run._folder / RUN_FILE)
    for proposal in content["proposals"]:
        proposal_id = proposal["id"]
        if (proposal["step"] == "models"
                and proposal_id.startswith(OPTIONAL_MODEL_PROPOSAL_PREFIXES)
                and proposal_id not in content["decisions"]):
            run.decide(proposal_id, "reject", reason="Measure the default model sweep.")
    _answer_what_waits(run)


def test_default_profile_closes_optional_explore_work_first(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run = Run()
    run._folder = tmp_path
    actions = []
    content = {
        "proposals": [{"step": "models", "id": "model:cost:random_forest"},
                      {"step": "models", "id": "fill:cost"},
                      {"step": "models", "id": "model:cost:ols"},
                      {"step": "run_plan_proposal", "id": "run-plan"}],
        "decisions": {"model:cost:ols": {"answer": "reject"}},
    }

    def read_run_file(path: Path) -> dict[str, object]:
        return content

    def record_decision(proposal_id: str, answer: str, *, reason: str) -> None:
        actions.append((proposal_id, answer))

    def answer_remaining(opened: Run) -> None:
        actions.append("answer remaining")

    monkeypatch.setattr(run_file, "read_run_file", read_run_file)
    monkeypatch.setattr(run, "decide", record_decision)
    monkeypatch.setattr(sys.modules[__name__], "_answer_what_waits", answer_remaining)

    _answer_default_explore(run)

    assert actions == [("model:cost:random_forest", "reject"), ("fill:cost", "reject"),
                       "answer remaining"]


def _every_model(content: dict[str, object]) -> None:
    """explore's wide Run file widened to a Target of each type the suite fits and its suite
    naming every model neither always run nor out."""
    content["objective"]["question"] = (
        "What goes with each order measure, and where do the models miss?")
    content["objective"]["targets"] = [
        {"target": target, "predictors": predictors, "notes": ""}
        for target, predictors in EVERY_MODEL_TARGETS]
    content["suite"]["add"] = list(EVERY_MODEL)


def _every_model_unmet(parts: list[dict[str, object]]) -> list[str]:
    """What the every-model mode was to fit and didn't, by its timed `parts`: each named
    model never fitted, and each Target type with no fit."""
    fits = [part for part in parts if part["what"] == "fit"]
    fitted = {part["model"] for part in fits}
    types = {part["target_type"] for part in fits}
    unmet = [f"{model} was never fitted." for model in EVERY_MODEL if model not in fitted]
    unmet += [f"No {kind} Target was fitted." for kind in suite_models.TARGET_TYPES
              if kind not in types]
    return unmet


def _fit_target(args: tuple[object, ...], kwargs: dict[str, object]) -> tuple[str, str]:
    """A model fit's Target and its type, from its rows, the fit's first argument."""
    return str(args[0].target), str(args[0].target_type)


def _predict_target(args: tuple[object, ...], kwargs: dict[str, object]) -> tuple[str, str]:
    """A model prediction's Target and its type, from its rows, its second argument."""
    return str(args[1].target), str(args[1].target_type)


def _search_target(args: tuple[object, ...], kwargs: dict[str, object]) -> tuple[str, str]:
    """The search's Target, the scope of its Checkpoints, and the Target's type."""
    return kwargs["saved"].scope, args[0].target_type


def _network_target(args: tuple[object, ...], kwargs: dict[str, object]) -> tuple[str, str]:
    """The network's Target, the column it keeps rows for, and that Target's type."""
    target = kwargs.get("keep_rows_for")
    if target is None:
        return "", ""
    return str(target), NETWORK_TARGET_TYPES.get(str(target), "")


def _time_to_event_target(args: tuple[object, ...], kwargs: dict[str, object]
                          ) -> tuple[str, str]:
    """The time-to-event fits and scores read one Target, named by the step's piece."""
    return "", suite_models.TIME_TO_EVENT


@contextlib.contextmanager
def _model_timers() -> Iterator[list[dict[str, object]]]:
    """Time each model's fit and predict wherever a step calls them, the search's fits
    included, the time-to-event fits and scores, and the search as a whole, by step, what
    was timed, model and Target, as the full build of 2026-12-19 did. Yield the list the
    seconds and calls are written into on exit, when every timed call is restored. The
    rows overlap: the search's total holds the fits it made."""
    totals: dict[tuple[str, ...], list[float]] = {}
    step = {"name": ""}

    def timed(call: Callable[..., object], what: str, model: str,
              target_of: Callable[..., tuple[str, str]]) -> Callable[..., object]:
        def timed_call(*args: object, **kwargs: object) -> object:
            started = time.perf_counter()
            try:
                return call(*args, **kwargs)
            finally:
                key = (step["name"], what, model, *target_of(args, kwargs))
                total = totals.setdefault(key, [0.0, 0])
                total[0] += time.perf_counter() - started
                total[1] += 1
        return timed_call

    taken = run_module._take_piece_result

    def take_piece(run_folder: Path, piece_step: object, *args: object,
                   **kwargs: object) -> object:
        step["name"] = piece_step.function.__name__
        return taken(run_folder, piece_step, *args, **kwargs)

    models = [(model, model.fit, model.predict) for model in suite_models.MODELS]
    parts: list[dict[str, object]] = []
    try:
        for model, fit, predict in models:
            object.__setattr__(model, "fit", timed(fit, "fit", model.name, _fit_target))
            object.__setattr__(model, "predict",
                               timed(predict, "predict", model.name, _predict_target))
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(run_module, "_take_piece_result", take_piece)
            patch.setattr(search, "run_search",
                          timed(search.run_search, "search", "", _search_target))
            patch.setattr(bayesian_network, "fit_network",
                          timed(bayesian_network.fit_network, "fit", bayesian_network.MODEL,
                                _network_target))
            for what, name in (("fit", "time_to_event_fits_of"),
                               ("score", "time_to_event_scores_of")):
                patch.setattr(steps_explore_model_time_to_event, name, timed(
                    getattr(steps_explore_model_time_to_event, name), what, "cox",
                    _time_to_event_target))
            yield parts
    finally:
        for model, fit, predict in models:
            object.__setattr__(model, "fit", fit)
            object.__setattr__(model, "predict", predict)
        parts.extend({"step": key[0], "what": key[1], "model": key[2], "target": key[3],
                      "target_type": key[4], "seconds": total[0], "calls": total[1]}
                     for key, total in totals.items())


def _report_seconds(run_folder: Path) -> float:
    """The seconds of every Report the run built apart from its analysis: each
    publication.json's graphs, assembly and verification."""
    seconds = 0.0
    for path in run_folder.rglob(PUBLICATION):
        metrics = json.loads(path.read_text(encoding="utf-8"))["metrics"]
        seconds += sum(float(metrics.get(key) or 0.0) for key in REPORT_METRICS)
    return seconds


def _run_named(study: eh.Study, name: str, *, accept_explore_additions: bool = False,
               every_model: bool = False) -> dict[str, object]:
    """Time one Workflow run, including Report generation and automatic test Decisions, with
    its sittings, its Reports' seconds and its models' timed fits and predictions."""
    workflow, slug, change = RUNS[name]
    if workflow == "effects":
        write_causal_graph(wide.wide_staffing_graph(), study._folder)
    if workflow == "explore" and every_model:
        write_causal_graph(EVERY_MODEL_GRAPH, study._folder)
    run = new_run(study._folder, workflow, slug)

    def configure(content: dict[str, object]) -> None:
        change(content)
        if workflow == "prepare":
            content["split"]["seed"] = example.SEED
        if workflow == "explore" and every_model:
            _every_model(content)

    edit_run_file(run._folder, configure)
    content = run_file.read_run_file(run._folder / RUN_FILE)
    answer = _answer_what_waits
    if workflow == "explore" and not (accept_explore_additions or every_model):
        answer = _answer_default_explore
    with _model_timers() as parts:
        started = time.perf_counter()
        sittings = _go_to_the_end(run, answer)
        seconds = time.perf_counter() - started
    done = end_to_end.Ran(run=run, workflow=workflow)
    print(f"  {name} completed", flush=True)
    settings = {key: content[key] for key in SETTING_KEYS if key in content}
    if "objective" in settings:
        settings["interval_resamples"] = intervals.resamples_of(
            settings["objective"]["confidence"])
    return {"workflow": workflow, "run": name, "seconds": seconds, "sittings": sittings,
            "report_seconds": _report_seconds(done.folder), "settings": settings,
            "pieces": _step_work(done), "parts": parts, **_execution_evidence(done.folder)}


def _sample_at(folder: Path, scale: float, *, accept_explore_additions: bool,
               every_model: bool = False) -> dict[str, object]:
    """Measure the same run order at one size and keep the serial Workflow totals."""
    study, archive = _study_at(folder, scale)
    rows, columns = raw_order_size(archive)
    assert rows > 0
    assert len(columns) == 40
    print(f"Measuring {rows:,} orders with {len(columns)} Raw columns", flush=True)
    observations = [_run_named(study, name, accept_explore_additions=accept_explore_additions,
                               every_model=every_model)
                    for name in RUN_ORDER]
    seconds = dict.fromkeys(workflows.BUILT_WORKFLOWS, 0.0)
    for observation in observations:
        seconds[observation["workflow"]] += observation["seconds"]
    assert all(value > 0 for value in seconds.values()), seconds
    return {"rows": rows, "columns": columns, "order_rate_scale": scale,
            "seconds": seconds, "runs": observations}


def _measure_points(folder: Path, scales: tuple[float, ...], resamples: int | None, *,
                    accept_explore_additions: bool = False,
                    every_model: bool = False) -> list[dict[str, object]]:
    """Measure every size with normal settings or the requested verification count."""
    def measure() -> list[dict[str, object]]:
        return [_sample_at(folder / f"study-{index}", scale,
                           accept_explore_additions=accept_explore_additions,
                           every_model=every_model)
                for index, scale in enumerate(scales)]

    if resamples is None:
        return measure()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", resamples)
        return measure()


def test_verification_resamples_apply_to_each_point_and_then_reset(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def sample(folder: Path, scale: float, **policy: bool) -> dict[str, object]:
        return {"resamples": intervals.resamples_of(0.95)}

    monkeypatch.setattr(sys.modules[__name__], "_sample_at", sample)
    normal = intervals.resamples_of(0.95)
    scales = (0.125, 0.25, 0.5)
    assert _measure_points(tmp_path, scales, 20) == [{"resamples": 20}] * len(scales)
    assert _measure_points(tmp_path, scales, None) == [{"resamples": normal}] * len(scales)
    assert intervals.resamples_of(0.95) == normal


def _growth_bounds(specs: list[str]) -> dict[str, float]:
    """Choose an expected upper multiple for each named Workflow."""
    bounds = {}
    for spec in specs:
        name, separator, value = spec.partition("=")
        if not separator or name not in workflows.BUILT_WORKFLOWS or name in bounds:
            raise ValueError(f"Pass one WORKFLOW=RATIO bound per Workflow: {spec!r}.")
        limit = float(value)
        if not math.isfinite(limit) or limit <= 0:
            raise ValueError(f"The {name} bound must be a finite, positive ratio.")
        bounds[name] = limit
    return bounds


def _measured_doublings(samples: dict[int, dict[str, float]]) -> list[dict[str, object]]:
    """Report observed adjacent multiples at the generator's actual row counts."""
    sizes = sorted(samples)
    observed = []
    for smaller, larger in zip(sizes, sizes[1:]):
        comparison = compare_rows(samples, baseline_rows=smaller, rows=larger)
        observed.append({"from_rows": smaller, "to_rows": larger,
                         "row_multiple": larger / smaller,
                         "ratios": comparison.ratios,
                         "sweep_ratio": comparison.sweep_ratio})
    return observed


def _check_growth(doublings: list[dict[str, object]], bounds: dict[str, float]) -> None:
    """Fail with the measured comparison while leaving the full profile available."""
    misses = []
    for point in doublings:
        for name, limit in bounds.items():
            ratio = point["ratios"][name]
            if ratio > limit:
                sizes = f'{point["from_rows"]:,} to {point["to_rows"]:,} rows'
                misses.append(f"{name}, {sizes}: observed {ratio:.2f}x, bound {limit:g}x")
    assert not misses, "\n".join(misses)


def test_doubling_bounds_compare_ratios_and_identify_misses() -> None:
    baseline = dict.fromkeys(workflows.BUILT_WORKFLOWS, 1.0) | {"prepare": 2, "explore": 5}
    doubled = baseline | {"prepare": 4, "explore": 14}
    measured = _measured_doublings({10: baseline, 20: doubled})
    assert measured[0]["sweep_ratio"] == pytest.approx(23 / 12)
    bounds = _growth_bounds(["prepare=2.5", "explore=3"])
    _check_growth(measured, bounds)
    with pytest.raises(AssertionError, match="explore, 10 to 20 rows: observed 2.80x"):
        _check_growth(measured, bounds | {"explore": 2.5})


@pytest.mark.slow
def test_serial_workflow_growth(tmp_path: Path, pytestconfig: pytest.Config) -> None:
    """Write measured doubles and a named baseline for offline runtime comparisons."""
    output = pytestconfig.getoption("--workflow-growth-out")
    if output is None:
        pytest.skip("Pass --workflow-growth-out PROFILE.json to measure Workflow growth.")
    assert pytestconfig.getoption("numprocesses") == 0, "Run this benchmark with -n 0."
    destination = Path(output)
    assert destination.parent.is_dir(), destination.parent
    assert not destination.exists(), "Choose a new profile file."
    revision = pytestconfig.getoption("--workflow-growth-revision")
    if revision is not None:
        assert re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision), (
            "Pass the full commit printed by git rev-parse HEAD.")
    scale = pytestconfig.getoption("--workflow-growth-scale")
    scales = (scale, 2 * scale, 4 * scale)
    assert scale > 0 and math.isfinite(scales[-1]), "Pass a finite positive order scale."
    resamples = pytestconfig.getoption("--workflow-growth-resamples")
    accept_additions = pytestconfig.getoption("--workflow-growth-accept-model-additions")
    every_model = pytestconfig.getoption("--workflow-growth-every-model")
    default_resamples = intervals.resamples_of(0.95)
    explore_policy = "default Explore models"
    if accept_additions:
        explore_policy = "accepted Explore additions"
    if every_model:
        explore_policy = "every model named, a Target of each type, additions accepted"
    workload = f"{WORKLOAD} ({explore_policy})"
    if resamples is not None:
        assert 2 <= resamples < default_resamples, (
            f"Pass a resample count from 2 to {default_resamples - 1}.")
        workload += f" (verification with {resamples:,} resamples)"
    bounds = _growth_bounds(pytestconfig.getoption("--workflow-growth-bound"))
    measured = _measure_points(tmp_path, scales, resamples,
                               accept_explore_additions=accept_additions,
                               every_model=every_model)
    baseline = measured[1]
    counts = [point["rows"] for point in measured]
    assert len(set(counts)) == len(scales) and counts == sorted(counts)
    assert all(point["columns"] == baseline["columns"] for point in measured)
    assert all([run["settings"] for run in point["runs"]]
               == [run["settings"] for run in baseline["runs"]] for point in measured)
    samples = {point["rows"]: point["seconds"] for point in measured}
    doublings = _measured_doublings(samples)
    work_note = ("stated operation estimates from Run summaries using the run's resample "
                 "count unless a step records its own count")
    profile = {
        "version": 1,
        "workload": workload,
        "measured_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "software": dict(run_summary.software_versions()),
        "source": {"reported_revision": revision, "tracked_changes": None},
        "seeds": {"example": example.SEED, "wide_columns": wide.WIDE_SEED},
        "run_order": RUN_ORDER,
        "explore_model_policy": explore_policy,
        "base_order_rate_scale": scale,
        "baseline_rows": baseline["rows"],
        "column_count": len(baseline["columns"]),
        "resample_policy": "product default" if resamples is None else "reduced verification",
        "default_confidence_resamples": default_resamples if resamples is None else resamples,
        "operation_counts": work_note,
        "samples": samples,
        "observed_doublings": doublings,
        "expected_doubling_bounds": bounds,
        "measurements": measured,
    }
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(profile, handle, indent=2, allow_nan=False)
        handle.write("\n")
    _check_growth(doublings, bounds)
    if every_model:
        unmet = []
        for point in measured:
            unmet += [f'{point["rows"]:,} rows: {line}'
                      for line in _every_model_unmet(_explore_parts(point))]
        assert not unmet, "\n".join(unmet)


def _explore_parts(point: dict[str, object]) -> list[dict[str, object]]:
    """The timed model parts of one measured point's explore runs."""
    parts = []
    for run in point["runs"]:
        if run["workflow"] == "explore":
            parts += run["parts"]
    return parts


@pytest.mark.parametrize(
    "workflow, step, sizes, changed, extra_work",
    [
        ("prepare", "raw_data_profile", {"n": 250_000, "c": 40},
         {"n": 500_000}, 250_000 * 40),
        ("describe", "missingness", {"n_selected": 250_000, "c": 40},
         {"n_selected": 500_000}, 250_000 * 40**2),
        ("explore", "clean_dataset_and_objective", {"n": 250_000, "c": 40},
         {"n": 500_000}, 250_000 * 40),
        ("periods", "weekly_distances",
         {"n": 250_000, "p_m": 8, "W": 104, "series": 24, "searches": 1},
         {"n": 500_000}, 250_000 * (math.log2(250_000) + 10)),
        ("effects", "graphs_and_units", {"n": 250_000, "c": 40},
         {"n": 500_000}, 250_000 * (math.log2(250_000) + 42)),
    ],
)
def test_stated_row_growth_at_fixed_workflow_counts(
        workflow: str, step: str, sizes: dict[str, float], changed: dict[str, float],
        extra_work: float) -> None:
    """The predictable operations add one more row pass, plus sorting where used."""
    before = run_summary.step_operations_of(workflow, sizes)[step]
    after = run_summary.step_operations_of(workflow, sizes | changed)[step]
    assert after - before == pytest.approx(extra_work)


# --- The every-model mode -------------------------------------------------------------------


def test_the_every_model_mode_is_an_option(pytestconfig: pytest.Config) -> None:
    # Off unless asked for; the profile's own command sets it, which this test then reads.
    assert isinstance(pytestconfig.getoption("--workflow-growth-every-model"), bool)


def test_every_model_names_each_model_neither_always_run_nor_out_and_a_target_of_each_type(
        ) -> None:
    named = [str(row["name"]) for row in run_file.MODEL_DATA
             if row["tier"] not in ("always run", run_file.OUT)]
    content = run_file.starting_run_file("explore")
    wide.explore_the_wide_orders(content)

    _every_model(content)

    assert content["suite"]["add"] == named
    targets = [target["target"] for target in content["objective"]["targets"]]
    assert len(targets) == len(suite_models.TARGET_TYPES)
    assert len({json.dumps(target, sort_keys=True) for target in targets}) == len(targets)
    assert [target for target in targets if isinstance(target, dict)] == [
        {"duration": target["duration"], "event": target["event"]}
        for target in targets if isinstance(target, dict)]
    assert sum(isinstance(target, dict) for target in targets) == 1


def test_the_every_model_graph_is_drawn_on_the_every_model_targets_columns() -> None:
    check_causal_graph(EVERY_MODEL_GRAPH)
    columns = {name for target, predictors in EVERY_MODEL_TARGETS
               for name in ([target] if isinstance(target, str) else []) + predictors}
    drawn = bayesian_network.graph_columns_of(EVERY_MODEL_GRAPH)
    assert set(drawn) <= columns
    assert set(NETWORK_TARGET_TYPES) <= set(drawn)
    assert _network_target((), {"keep_rows_for": "late"}) == ("late", "boolean")


def _part(what: str, model: str, target_type: str) -> dict[str, object]:
    return {"step": "models", "what": what, "model": model, "target": "a target",
            "target_type": target_type, "seconds": 1.0, "calls": 1}


def test_what_the_every_model_mode_left_unrun_is_named() -> None:
    named = [str(row["name"]) for row in run_file.MODEL_DATA
             if row["tier"] not in ("always run", run_file.OUT)]
    every = [_part("fit", name, "numeric") for name in named]
    every += [_part("fit", "ols", kind) for kind in suite_models.TARGET_TYPES]

    assert _every_model_unmet(every) == []

    missing = [part for part in every
               if part["model"] != "knn" and part["target_type"] != "ordinal"]
    missing.append(_part("predict", "knn", "numeric"))
    unmet = _every_model_unmet(missing)
    assert len(unmet) == 2
    assert any("knn" in line for line in unmet)
    assert any("ordinal" in line for line in unmet)


def _models_step() -> None:
    """Stands for explore's models step: its name is the step's name."""


_models_step.__name__ = "models"


def test_model_timers_add_up_each_models_fits_and_predictions_by_step_and_target(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = SimpleNamespace(target="late", target_type="boolean")
    model = SimpleNamespace(name="knn", fit=lambda rows, *_, **__: "fitted",
                            predict=lambda fitted, rows, *_, **__: [0])
    fit, predict = model.fit, model.predict
    monkeypatch.setattr(suite_models, "MODELS", (model,))

    def take_piece(run_folder: Path, step: object, *args: object, **kwargs: object) -> None:
        fitted = suite_models.MODELS[0].fit(rows, "full")
        for _ in range(3):
            suite_models.MODELS[0].predict(fitted, rows, None)
        search.run_search(SimpleNamespace(target_type="boolean"), [], None, None,
                          saved=search.SavedSearch())
        steps_explore_model_time_to_event.time_to_event_fits_of(
            None, {}, {}, {}, None, level=0.95)

    monkeypatch.setattr(run_module, "_take_piece_result", take_piece)
    monkeypatch.setattr(search, "run_search", lambda *_, **__: None)
    monkeypatch.setattr(steps_explore_model_time_to_event, "time_to_event_fits_of",
                        lambda *_, **__: None)
    searched = search.run_search

    with _model_timers() as parts:
        run_module._take_piece_result(Path("run-explore-1"),
                                      SimpleNamespace(function=_models_step))

    assert (model.fit, model.predict) == (fit, predict)
    assert run_module._take_piece_result is take_piece
    assert search.run_search is searched
    found = {(part["step"], part["what"], part["model"], part["target"],
              part["target_type"]): part["calls"] for part in parts}
    assert found[("models", "fit", "knn", "late", "boolean")] == 1
    assert found[("models", "predict", "knn", "late", "boolean")] == 3
    assert [part["calls"] for part in parts if part["what"] == "search"] == [1]
    assert [part["target_type"] for part in parts
            if part["what"] == "fit" and part["model"] != "knn"] == [suite_models.TIME_TO_EVENT]
    assert all(part["seconds"] >= 0 for part in parts)


def test_each_sitting_of_a_run_is_timed() -> None:
    printed = iter(["Stopped at a Decision.", "Stopped at a Decision.", "The run is done."])
    run = SimpleNamespace(go=lambda: print(next(printed)))
    answered = []

    sittings = _go_to_the_end(run, answered.append)

    assert len(sittings) == 3
    assert all(seconds >= 0 for seconds in sittings)
    assert answered == [run, run]


def test_a_runs_report_time_is_every_report_it_built_apart_from_analysis(
        tmp_path: Path) -> None:
    for generation, seconds in (("report-1", (1.0, 2.0, 0.5)), ("report-2", (0.25, 0.25, 0.5))):
        folder = tmp_path / "reports" / generation
        folder.mkdir(parents=True)
        metrics = dict(zip(("graph_seconds", "assembly_seconds", "verification_seconds"),
                           seconds))
        (folder / PUBLICATION).write_text(json.dumps({"metrics": metrics}), encoding="utf-8")

    assert _report_seconds(tmp_path) == pytest.approx(4.5)
    assert _report_seconds(tmp_path / "reports" / "none") == 0
