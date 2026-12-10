"""Baseline-relative comparisons of measured Workflow runtimes."""

import json
import sys
from pathlib import Path

import pytest

from eda_helper.runtime_growth import compare_rows, main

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
