"""Measure a serial sweep of the shipped Workflows on the wide synthetic Study.

Run this file with --full -n 0 -s --workflow-growth-out PROFILE.json. The three points
use actual Raw order counts and the same width, seeded generator and Run file templates.
Study generation is outside the measured sweep.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
import time
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

import eda_helper as eh
import test_end_to_end as end_to_end
import test_memory_budget as wide
from explore_walks import decide_the_dates, edit_run_file, new_run, printed_by
from eda_helper import example, intervals, model_cards, run_file, run_summary, workflows
from eda_helper.graph import write_causal_graph
from eda_helper.paths import PACKET_FOLDER, RAW_FOLDER, RUN_FILE
from eda_helper.run import Run
from eda_helper.runtime_growth import compare_rows
from eda_helper.steps_explore_models import OPTIONAL_MODEL_PROPOSAL_PREFIXES

WORKLOAD = "wide synthetic orders and staffing"


RUNS = wide.RUNS
RUN_ORDER = (*wide.PREPARE_RUNS, "describe", *wide.RUNS_AT_ONCE)
SETTING_KEYS = ("inputs", "objective", "columns", "split", "suite", "effects", "periods",
                "combinations", "cleaning_scripts", "graphs")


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
        fit = {key: card[key] for key in fields}
        fit["predictor_names"] = [predictor["name"] for predictor in card["predictors"]]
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


def _go_to_the_end(run: Run, answer: Callable[[Run], None]) -> None:
    """Call `go`, then `answer` at each stop, until the run is done."""
    printed = []
    for _ in range(8):
        printed.append(printed_by(run.go))
        if "The run is done" in printed[-1]:
            return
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


def _run_named(study: eh.Study, name: str, *,
               accept_explore_additions: bool = False) -> dict[str, object]:
    """Time one Workflow run, including Report generation and automatic test Decisions."""
    workflow, slug, change = RUNS[name]
    if workflow == "effects":
        write_causal_graph(wide.wide_staffing_graph(), study._folder)
    run = new_run(study._folder, workflow, slug)

    def configure(content: dict[str, object]) -> None:
        change(content)
        if workflow == "prepare":
            content["split"]["seed"] = example.SEED

    edit_run_file(run._folder, configure)
    content = run_file.read_run_file(run._folder / RUN_FILE)
    started = time.perf_counter()
    answer = _answer_what_waits
    if workflow == "explore" and not accept_explore_additions:
        answer = _answer_default_explore
    _go_to_the_end(run, answer)
    done = end_to_end.Ran(run=run, workflow=workflow)
    seconds = time.perf_counter() - started
    print(f"  {name} completed", flush=True)
    settings = {key: content[key] for key in SETTING_KEYS if key in content}
    if "objective" in settings:
        settings["interval_resamples"] = intervals.resamples_of(
            settings["objective"]["confidence"])
    return {"workflow": workflow, "run": name, "seconds": seconds, "settings": settings,
            "pieces": _step_work(done), **_execution_evidence(done.folder)}


def _sample_at(folder: Path, scale: float, *,
               accept_explore_additions: bool) -> dict[str, object]:
    """Measure the same run order at one size and keep the serial Workflow totals."""
    study, archive = _study_at(folder, scale)
    rows, columns = raw_order_size(archive)
    assert rows > 0
    assert len(columns) == 40
    print(f"Measuring {rows:,} orders with {len(columns)} Raw columns", flush=True)
    observations = [_run_named(study, name, accept_explore_additions=accept_explore_additions)
                    for name in RUN_ORDER]
    seconds = dict.fromkeys(workflows.BUILT_WORKFLOWS, 0.0)
    for observation in observations:
        seconds[observation["workflow"]] += observation["seconds"]
    assert all(value > 0 for value in seconds.values()), seconds
    return {"rows": rows, "columns": columns, "order_rate_scale": scale,
            "seconds": seconds, "runs": observations}


def _measure_points(folder: Path, scales: tuple[float, ...], resamples: int | None, *,
                    accept_explore_additions: bool = False) -> list[dict[str, object]]:
    """Measure every size with normal settings or the requested verification count."""
    def measure() -> list[dict[str, object]]:
        return [_sample_at(folder / f"study-{index}", scale,
                           accept_explore_additions=accept_explore_additions)
                for index, scale in enumerate(scales)]

    if resamples is None:
        return measure()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(intervals, "RESAMPLES", resamples)
        return measure()


def test_verification_resamples_apply_to_each_point_and_then_reset(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def sample(folder: Path, scale: float, *,
               accept_explore_additions: bool) -> dict[str, object]:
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
    default_resamples = intervals.resamples_of(0.95)
    explore_policy = ("accepted Explore additions" if accept_additions
                      else "default Explore models")
    workload = f"{WORKLOAD} ({explore_policy})"
    if resamples is not None:
        assert 2 <= resamples < default_resamples, (
            f"Pass a resample count from 2 to {default_resamples - 1}.")
        workload += f" (verification with {resamples:,} resamples)"
    bounds = _growth_bounds(pytestconfig.getoption("--workflow-growth-bound"))
    measured = _measure_points(tmp_path, scales, resamples,
                               accept_explore_additions=accept_additions)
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


@pytest.mark.parametrize(
    "workflow, step, sizes, changed, extra_work",
    [
        ("prepare", "raw_data_profile", {"n": 250_000, "c": 40},
         {"n": 500_000}, 250_000 * 40),
        ("describe", "missingness", {"n": 250_000, "c": 40},
         {"n": 500_000}, 250_000 * 40**2),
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
