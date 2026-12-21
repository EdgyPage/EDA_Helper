"""Baseline-relative comparisons of measured Workflow runtimes."""

import json
import sys
from pathlib import Path

import pytest

from eda_helper import runtime_growth
from eda_helper.costs import COSTS
from eda_helper.runtime_growth import compare_rows, main
from eda_helper.workflows import BUILT_WORKFLOWS

REPO = Path(__file__).resolve().parents[2]

@pytest.fixture
def samples() -> dict[int, dict[str, float]]:
    return {
        400: {"prepare": 8, "describe": 16, "explore": 27, "periods": 4, "effects": 4,
              "forecast": 4, "experiment": 4},
        100: {"prepare": 2, "describe": 1, "explore": 12, "periods": 4, "effects": 1,
              "forecast": 1, "experiment": 1},
        1600: {"prepare": 32, "describe": 64, "explore": 108, "periods": 16, "effects": 16,
               "forecast": 16, "experiment": 16},
    }


def test_each_workflow_and_the_sweep_are_one_at_the_named_baseline(
        samples: dict[int, dict[str, float]]) -> None:
    result = compare_rows(samples, baseline_rows=400, rows=400)

    assert result.ratios == {
        "prepare": 1, "describe": 1, "explore": 1, "periods": 1, "effects": 1, "forecast": 1,
        "experiment": 1,
    }
    assert result.sweep_ratio == pytest.approx(1)
    assert result.position == "measured"


def test_measured_sweep_uses_each_workflows_baseline_share(
        samples: dict[int, dict[str, float]]) -> None:
    result = compare_rows(samples, baseline_rows=100, rows=400)

    assert result.ratios == {
        "prepare": 4, "describe": 16, "explore": 2.25, "periods": 1, "effects": 4,
        "forecast": 4, "experiment": 4,
    }
    assert result.sweep_ratio == pytest.approx(67 / 22)
    assert result.position == "measured"


def test_interpolation_combines_workflows_with_different_growth(
        samples: dict[int, dict[str, float]]) -> None:
    result = compare_rows(samples, baseline_rows=100, rows=200)

    assert result.ratios == pytest.approx({
        "prepare": 2, "describe": 4, "explore": 1.5, "periods": 1, "effects": 2, "forecast": 2,
        "experiment": 2,
    })
    assert result.sweep_ratio == pytest.approx(18 / 11)
    assert result.position == "interpolated"


def test_uniformly_slower_measurements_keep_the_runtime_ratios(
        samples: dict[int, dict[str, float]]) -> None:
    slower = {size: {workflow: 5 * seconds for workflow, seconds in times.items()}
              for size, times in samples.items()}

    original = compare_rows(samples, baseline_rows=100, rows=200)
    result = compare_rows(slower, baseline_rows=100, rows=200)

    assert result.ratios == pytest.approx(original.ratios)
    assert result.sweep_ratio == pytest.approx(original.sweep_ratio)


@pytest.mark.parametrize(("rows", "expected"), [(50, 59 / 88), (3200, 268 / 11)])
def test_extrapolation_uses_the_nearest_two_measurements(
        samples: dict[int, dict[str, float]], rows: int, expected: float) -> None:
    result = compare_rows(samples, baseline_rows=100, rows=rows)

    assert result.sweep_ratio == pytest.approx(expected)
    assert result.position == "extrapolated"


@pytest.mark.parametrize("rows", [0, -100, float("inf"), float("nan")])
def test_invalid_proposed_row_counts_are_refused(
        samples: dict[int, dict[str, float]], rows: float) -> None:
    with pytest.raises(ValueError):
        compare_rows(samples, baseline_rows=100, rows=rows)


def test_the_named_baseline_must_be_measured(samples: dict[int, dict[str, float]]) -> None:
    with pytest.raises(ValueError):
        compare_rows(samples, baseline_rows=200, rows=400)


def test_an_incomplete_measurement_cannot_be_used_for_a_full_sweep(
        samples: dict[int, dict[str, float]]) -> None:
    del samples[400]["effects"]

    with pytest.raises(ValueError):
        compare_rows(samples, baseline_rows=100, rows=400)


@pytest.mark.parametrize("seconds", [0, -2, float("inf"), float("nan")])
def test_profiles_require_positive_finite_workflow_measurements(
        samples: dict[int, dict[str, float]], seconds: float) -> None:
    samples[400]["effects"] = seconds

    with pytest.raises(ValueError):
        compare_rows(samples, baseline_rows=100, rows=400)


def test_profiles_require_positive_measured_row_counts(
        samples: dict[int, dict[str, float]]) -> None:
    samples[0] = samples[100]

    with pytest.raises(ValueError):
        compare_rows(samples, baseline_rows=100, rows=400)


def test_an_empty_profile_cannot_be_used_for_a_full_sweep() -> None:
    with pytest.raises(ValueError):
        compare_rows({}, baseline_rows=100, rows=100)


def test_projection_needs_more_than_the_baseline_measurement(
        samples: dict[int, dict[str, float]]) -> None:
    with pytest.raises(ValueError):
        compare_rows({100: samples[100]}, baseline_rows=100, rows=200)


@pytest.fixture
def profile_path(tmp_path: Path, samples: dict[int, dict[str, float]]) -> Path:
    path = tmp_path / "wide-profile.json"
    profile = {
        "version": 1,
        "workload": "wide synthetic orders and staffing",
        "measured_at_utc": "2026-12-07T18:57:00+00:00",
        "software": {"The Toolbox": "0.2", "Python": "3.13"},
        "source": {"reported_revision": "f" * 40, "tracked_changes": None},
        "baseline_rows": 400,
        "column_count": 40,
        "samples": samples,
    }
    path.write_text(json.dumps(profile), encoding="utf-8")
    return path


def test_preview_cites_its_profile_and_measured_baseline(
        profile_path: Path, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runtime_growth", str(profile_path),
                                    "--rows", "400", "--columns", "40"])

    main()

    output = capsys.readouterr().out
    assert f"Reported Git revision {'f' * 40}. Local changes are unknown." in output
    assert "Runtime profile wide-profile.json for wide synthetic orders and staffing" in output
    assert "Baseline 400 Raw order rows × 40 columns." in output
    assert "| Serial sweep | 1× |" in output
    assert "Each Workflow is compared with the same Workflow at baseline." in output
    assert "the Workflows run one after another." in output
    assert str(profile_path.parent) not in output
    assert "The compared measurements used different models" not in output


def test_preview_refuses_a_different_column_count(
        profile_path: Path, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["runtime_growth", str(profile_path),
                                    "--rows", "400", "--columns", "39"])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    assert "You requested 39 columns. The profile covers 40 columns." in capsys.readouterr().err


@pytest.mark.parametrize(
    ("rows", "fit_change", "warn"),
    [
        (100, {"model": "quantile_p90"}, True),
        (200, {"target": "late"}, True),
        (50, {"predictor_set": "pruned"}, True),
        (200, {"predictor_names": ["weight_kg"]}, True),
        (50, {"sample": None}, True),
        (200, {"sample": {"method": "stratified", "population": 100, "size": 50}}, True),
        (200, {"sample": {"method": "seeded", "population": 300, "size": 90}}, False),
        (800, {"model": "quantile_p90"}, False),
    ],
)
def test_preview_flags_only_model_route_changes_in_compared_measurements(
        profile_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        rows: int, fit_change: dict[str, object], warn: bool) -> None:
    fit = {"target": "order_value", "model": "quantile_median", "predictor_set": "full",
           "predictor_names": ["items"],
           "sample": {"method": "seeded", "population": 100, "size": 50}}
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    profile["measurements"] = [
        {"rows": 100, "runs": [{"run": "explore", "model_cards": [fit | fit_change]}]},
        {"rows": 400, "runs": [{"run": "explore", "model_cards": [fit]}]},
        {"rows": 1_600, "runs": [{"run": "explore", "model_cards": [fit]}]},
    ]
    profile_path.write_text(json.dumps(profile), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["runtime_growth", str(profile_path),
                                    "--rows", str(rows), "--columns", "40"])

    main()

    output = capsys.readouterr().out
    assert "| Serial sweep |" in output
    assert ("The compared measurements used different models" in output) is warn


# --- The profile's report -------------------------------------------------------------------


def _run_at(workflow: str, scale: float) -> dict[str, object]:
    """One run's observation as the every-model profile records it: its steps' times, its
    sittings, its Report's seconds apart from analysis, and, for explore, each model's fits
    and predictions by step and Target (`parts`), the search's total among them."""
    pieces = [{"step": "first_step", "piece": "all", "rows": 10, "columns": 4,
               "seconds": 0.5 * scale, "operations": None, "stated_cost": "n"}]
    parts: list[dict[str, object]] = []
    if workflow == "explore":
        pieces = [
            {"step": "clean_dataset_and_objective", "piece": "all", "rows": 10, "columns": 4,
             "seconds": 2.0, "operations": None, "stated_cost": "n"},
            {"step": "models", "piece": "late", "rows": 10, "columns": 4,
             "seconds": 2.0 * scale, "operations": None, "stated_cost": "n"},
            {"step": "models", "piece": "order_value", "rows": 10, "columns": 4,
             "seconds": 4.0 if scale == 1 else 11.0, "operations": None, "stated_cost": "n"},
            # A line inside the piece above, its seconds already in the piece's own: 03's
            # summary of one fit, which no total adds again.
            {"step": "models", "piece": "order_value · knn (full) fit 2/9", "rows": 10,
             "columns": 4, "seconds": 3.0 * scale, "operations": None,
             "stated_cost": "counted in its piece's line"},
        ]
        parts = [
            {"step": "models", "what": "fit", "model": "random_forest", "target": "late",
             "target_type": "boolean", "seconds": scale ** 2, "calls": round(4 * scale)},
            {"step": "models", "what": "predict", "model": "knn", "target": "late",
             "target_type": "boolean", "seconds": 2.0 if scale == 1 else 3.0, "calls": 10},
            {"step": "models", "what": "search", "model": "", "target": "", "target_type": "",
             "seconds": 3.0 * scale, "calls": 1},
        ]
    return {"workflow": workflow, "run": workflow, "seconds": 10.0 * scale,
            "sittings": [6.0 * scale, 4.0 * scale], "report_seconds": 1.5 * scale,
            "settings": {}, "pieces": pieces, "parts": parts, "decisions": {},
            "model_cards": []}


@pytest.fixture
def every_model_profile(tmp_path: Path) -> Path:
    """A two-point profile: every Workflow doubles but explore, which triples; explore's
    models step grows 2.5 times, random forest's fits 4 times, kNN's predictions 1.5 times
    and the search twice."""
    path = tmp_path / "every-model.json"
    measured = []
    for rows, scale in ((100, 1.0), (200, 2.0)):
        runs = [_run_at(workflow, scale) for workflow in BUILT_WORKFLOWS]
        measured.append({"rows": rows, "order_rate_scale": scale, "runs": runs,
                         "seconds": {run["workflow"]: run["seconds"] for run in runs}})
    measured[1]["seconds"]["explore"] = 30.0
    measured[1]["runs"][list(BUILT_WORKFLOWS).index("explore")]["seconds"] = 30.0
    profile = {
        "version": runtime_growth.PROFILE_VERSION,
        "workload": "wide synthetic orders and staffing (every model named)",
        "measured_at_utc": "2026-12-19T18:57:00+00:00",
        "software": {"The Toolbox": "0.4.0", "Python": "3.13"},
        "source": {"reported_revision": "f" * 40, "tracked_changes": False},
        "baseline_rows": 100,
        "column_count": 40,
        "samples": {str(point["rows"]): point["seconds"] for point in measured},
        "measurements": measured,
    }
    path.write_text(json.dumps(profile), encoding="utf-8")
    return path


def _section(text: str, heading: str) -> str:
    """The report's text under `## heading`, up to the next heading of that level."""
    start = text.index(f"## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def _row(section: str, *words: str) -> str:
    """The first table line of `section` holding every one of `words`, any case."""
    for line in section.splitlines():
        if line.startswith("|") and all(word.lower() in line.lower() for word in words):
            return line
    raise AssertionError(f"No table row holds {words}:\n{section}")


def test_the_report_compares_the_workflows_and_how_each_grows_between_counts(
        every_model_profile: Path) -> None:
    report = runtime_growth.profile_report(every_model_profile)

    workflows = _section(report, "Workflows against each other")
    assert "3×" in _row(workflows, "explore")
    assert "2×" in _row(workflows, "describe")
    for column in ("analysis", "report", "sitting"):
        assert column in workflows.lower(), column
    assert "200" in workflows
    assert "−" not in workflows, "a line inside a piece was added to the analysis again"


def test_the_report_compares_the_steps_within_each_workflow(every_model_profile: Path) -> None:
    steps = _section(runtime_growth.profile_report(every_model_profile),
                     "Steps within each Workflow")

    assert "2.5×" in _row(steps, "models")
    assert "1×" in _row(steps, "clean_dataset_and_objective")


def test_the_report_compares_the_models_within_explore(every_model_profile: Path) -> None:
    models = _section(runtime_growth.profile_report(every_model_profile),
                      "Models within explore")

    assert "4×" in _row(models, "random_forest", "fit")
    assert "1.5×" in _row(models, "knn", "predict")
    assert "2×" in _row(models, "search")
    assert "late" in models


def test_the_report_cites_its_profile(every_model_profile: Path) -> None:
    report = runtime_growth.profile_report(every_model_profile)

    assert "every-model.json" in report
    assert "2026-12-19" in report
    assert "f" * 40 in report
    assert str(every_model_profile.parent) not in report


def test_the_docs_say_how_to_run_the_every_model_mode_and_where_its_output_goes() -> None:
    guide = (REPO / "docs" / "runtime-growth.md").read_text(encoding="utf-8")
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")

    assert "--workflow-growth-every-model" in guide
    assert "runtime-history/" in guide
    assert "runtime-history/" in agents


# --- The shipped rates (08, D16) ------------------------------------------------------------
# The profile's tool writes the rates the Toolbox ships, `eda_helper/rates.json`: for each
# Workflow's step, its seconds per million Operations at the lowest, median and highest of the
# profile's measured runs. The file names no computer: only that the rates were measured on
# the reference machine at a commit.

# Seconds per million Operations of explore's models step at each measured row count.
MODELS_RATES = {100: 2.0, 200: 5.0, 400: 3.0}
DESCRIBE_RATE = 7.0


def _rated_run(workflow: str, rows: int) -> dict[str, object]:
    """One run's observation with counted pieces: explore's models step at `MODELS_RATES`
    over two counted pieces and one piece that counts no operations, its distributions at
    0.5 throughout; describe's distributions at `DESCRIBE_RATE`; every other Workflow one
    step that counts nothing."""
    def piece(step: str, name: str, seconds: float, operations: float | None
              ) -> dict[str, object]:
        return {"step": step, "piece": name, "rows": rows, "columns": 4, "seconds": seconds,
                "operations": operations, "stated_cost": "n"}

    pieces = [piece("first_step", "all", 0.5, None)]
    if workflow == "explore":
        rate = MODELS_RATES[rows]
        pieces = [piece("distributions", "all", 0.5 * 4, 4e6),
                  piece("models", "late", rate * 1, 1e6),
                  piece("models", "order_value", rate * 3, 3e6),
                  # Its seconds have no count beside them, so they are no part of a rate.
                  piece("models", "travel_minutes until late", 100.0, None)]
    elif workflow == "describe":
        pieces = [piece("distributions", "all", DESCRIBE_RATE * 2, 2e6)]
    seconds = sum(float(each["seconds"]) for each in pieces)
    return {"workflow": workflow, "run": workflow, "seconds": seconds, "sittings": [seconds],
            "report_seconds": 1.0, "settings": {}, "pieces": pieces, "parts": [],
            "decisions": {}, "model_cards": []}


@pytest.fixture
def rated_profile(tmp_path: Path) -> Path:
    """A three-point profile whose pieces count their operations."""
    path = tmp_path / "rated.json"
    measured = []
    for rows in MODELS_RATES:
        runs = [_rated_run(workflow, rows) for workflow in BUILT_WORKFLOWS]
        measured.append({"rows": rows, "runs": runs,
                         "seconds": {run["workflow"]: run["seconds"] for run in runs}})
    profile = {
        "version": runtime_growth.PROFILE_VERSION,
        "workload": "wide synthetic orders and staffing (every model named)",
        "measured_at_utc": "2026-12-19T18:57:00+00:00",
        "software": {"The Toolbox": "0.4.0", "Python": "3.13.77"},
        "source": {"reported_revision": "e" * 40, "tracked_changes": False},
        "baseline_rows": 100,
        "column_count": 40,
        "samples": {str(point["rows"]): point["seconds"] for point in measured},
        "measurements": measured,
    }
    path.write_text(json.dumps(profile), encoding="utf-8")
    return path


def _write_rates(profile: Path, rates: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """The rates the profile's tool writes from `profile` to `rates`, read back."""
    monkeypatch.setattr(sys, "argv", ["runtime_growth", str(profile), "--rates", str(rates)])
    main()
    return json.loads(rates.read_text(encoding="utf-8"))


def test_the_tool_writes_each_step_s_seconds_per_million_operations(
        rated_profile: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rates = _write_rates(rated_profile, tmp_path / "rates.json", monkeypatch)["rates"]

    # The lowest, the median and the highest of the step's rate in each measured run; a
    # piece that counts no operations is left out of its step's rate.
    assert rates["explore"]["models"] == pytest.approx({"low": 2.0, "median": 3.0, "high": 5.0})
    assert rates["explore"]["distributions"] == pytest.approx(
        {"low": 0.5, "median": 0.5, "high": 0.5})
    assert rates["describe"]["distributions"] == pytest.approx(
        {"low": DESCRIBE_RATE, "median": DESCRIBE_RATE, "high": DESCRIBE_RATE})
    # A step that never counts its operations has no rate.
    assert all("first_step" not in steps for steps in rates.values())


def test_the_rates_say_only_the_reference_machine_and_the_commit(
        rated_profile: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "rates.json"
    _write_rates(rated_profile, path, monkeypatch)
    text = path.read_text(encoding="utf-8")

    assert "reference machine" in text
    assert "e" * 40 in text
    # Nothing about the computer or its software, nor when it was measured.
    for word in ("Python", "3.13.77", "0.4.0", "The Toolbox", "2026-12-19", str(tmp_path)):
        assert word not in text, word


def test_the_shipped_rates_are_what_the_tool_writes_from_the_latest_profile(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    latest = sorted((REPO / "runtime-history").glob("*.json"))[-1]
    written = _write_rates(latest, tmp_path / "rates.json", monkeypatch)
    shipped = json.loads((REPO / "eda_helper" / "rates.json").read_text(encoding="utf-8"))

    assert written == shipped
    # Every explore step the stated costs count has a rate, so a first explore run has a time.
    assert set(COSTS["steps"]["explore"]) <= set(shipped["rates"]["explore"])
