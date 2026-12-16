"""Compare the serial run time of Workflows at different sizes of a measured workload.

Use `python -m eda_helper.runtime_growth PROFILE.json --rows N --columns P` to preview
ratios for the same workload before running it. A ratio of 2 means twice the time of the
named baseline. The profile is a local JSON file from a serial Workflow measurement.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
from dataclasses import dataclass
from pathlib import Path

from .run_summary import compare_components as compare_components
from .text import number_text
from .workflows import BUILT_WORKFLOWS

PROFILE_VERSION = 1


@dataclass(frozen=True, kw_only=True)
class RuntimeComparison:
    """Workflows and their serial total in multiples of the baseline's run time."""

    ratios: dict[str, float]
    sweep_ratio: float
    position: str


@dataclass(frozen=True, kw_only=True)
class _Profile:
    """The measurements and citation details read from one runtime profile."""

    workload: str
    measured_at: str
    toolbox: str
    python: str
    source: str
    columns: int
    baseline_rows: int
    samples: dict[int, dict[str, float]]
    measurements: object


def compare_rows(samples: dict[int, dict[str, float]], *,
                 baseline_rows: int, rows: int) -> RuntimeComparison:
    """Compare the proposed row count to a measured baseline, holding the workload fixed.

    Use each Workflow's observed time at a measured count. Between counts, interpolate its
    log time against log rows. Outside that range, extend the slope of the nearest pair.
    Weight the serial total by each Workflow's share of measured baseline time.
    """
    _positive_integer(rows, "The proposed row count")
    _positive_integer(baseline_rows, "The baseline row count")
    _validate_samples(samples)
    if baseline_rows not in samples:
        raise ValueError("The baseline row count needs a measurement.")
    baseline = samples[baseline_rows]
    if rows in samples:
        ratios = {name: samples[rows][name] / baseline[name] for name in BUILT_WORKFLOWS}
        position = "measured"
    else:
        ratios, position = _project_ratios(samples, baseline, rows)
    if not all(_is_measured_time(ratio) for ratio in ratios.values()):
        raise ValueError("The projected runtime ratios are outside the supported range.")
    scale = max(baseline.values())
    weights = {name: time / scale for name, time in baseline.items()}
    total = math.fsum(weights.values())
    sweep = math.fsum(ratios[name] * (weights[name] / total) for name in BUILT_WORKFLOWS)
    return RuntimeComparison(ratios=ratios, sweep_ratio=sweep, position=position)


def _project_ratios(samples: dict[int, dict[str, float]], baseline: dict[str, float],
                    rows: int) -> tuple[dict[str, float], str]:
    """Project each Workflow from the bounding pair, or the nearest pair at an end."""
    lo, hi = _bounding_sizes(samples, rows)
    log_span = math.log(hi) - math.log(lo)
    if log_span == 0:
        raise ValueError("The nearest measured row counts are too close to estimate growth.")
    slope_fraction = (math.log(rows) - math.log(lo)) / log_span
    ratios = {}
    for name in BUILT_WORKFLOWS:
        start, end = math.log(samples[lo][name]), math.log(samples[hi][name])
        projected = start + (end - start) * slope_fraction - math.log(baseline[name])
        try:
            ratios[name] = math.exp(projected)
        except OverflowError as error:
            raise ValueError(
                "The projected runtime ratios are outside the supported range.") from error
    position = "interpolated" if lo < rows < hi else "extrapolated"
    return ratios, position


def _bounding_sizes(samples: dict[int, dict[str, float]], rows: int) -> tuple[int, int]:
    """Find the measured pair around the requested rows, or the nearest end pair."""
    sizes = sorted(samples)
    if len(sizes) < 2:
        raise ValueError("Projecting run time needs measurements at two or more row counts.")
    index = bisect.bisect_left(sizes, rows)
    right = min(max(index, 1), len(sizes) - 1)
    return sizes[right - 1], sizes[right]


def _positive_integer(value: object, name: str) -> int:
    """Read a positive integer count for the requested dimension."""
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} must be a positive whole number.")
    return value


def _is_measured_time(value: object) -> bool:
    """Check that a time can be used in a finite runtime ratio."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return value > 0 and math.isfinite(value)
    except OverflowError:
        return False


def _validate_samples(samples: dict[int, dict[str, float]]) -> None:
    """Require a positive runtime for every Workflow at each measured row count."""
    if not isinstance(samples, dict) or not samples:
        raise ValueError("The runtime profile needs at least one measured row count.")
    for size, times in samples.items():
        _positive_integer(size, "A measured row count")
        if not isinstance(times, dict) or times.keys() != BUILT_WORKFLOWS.keys():
            raise ValueError(
                "Each measurement must include exactly the Workflows whose steps are built.")
        if not all(_is_measured_time(value) for value in times.values()):
            raise ValueError("Measured Workflow times must be finite and greater than zero.")


def _profile_text(value: object, name: str) -> str:
    """Read a citation field that can be displayed on one line."""
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"The runtime profile needs a printable {name}.")
    return value


def _profile_source(value: object) -> str:
    """Label the reported source revision and tracked changes when known."""
    if not isinstance(value, dict) or value.get("reported_revision") is None:
        return "Source revision unavailable."
    revision = _profile_text(value["reported_revision"], "reported source revision")
    label = f"Reported Git revision {revision}."
    tracked = value.get("tracked_changes")
    if tracked is True:
        return f"{label} The measured code includes local changes."
    if tracked is False:
        return label
    return f"{label} Local changes are unknown."


def _read_profile(path: Path) -> _Profile:
    """Read the citation and samples from a local runtime profile."""
    with path.open(encoding="utf-8") as source:
        content = json.load(source)
    if not isinstance(content, dict) or type(content.get("version")) is not int:
        raise ValueError("The runtime profile needs a whole-number version.")
    if content["version"] != PROFILE_VERSION:
        raise ValueError("The runtime profile version is unsupported.")
    software = content.get("software")
    raw_samples = content.get("samples")
    if not isinstance(software, dict) or not isinstance(raw_samples, dict):
        raise ValueError("The runtime profile needs software versions and measured samples.")
    samples = {}
    for key, times in raw_samples.items():
        if not key.isascii() or not key.isdecimal() or key.startswith("0"):
            raise ValueError("A measured row count must be a positive whole number.")
        samples[int(key)] = times
    return _Profile(
        workload=_profile_text(content.get("workload"), "workload name"),
        measured_at=_profile_text(content.get("measured_at_utc"), "measurement date"),
        toolbox=_profile_text(software.get("The Toolbox"), "Toolbox version"),
        python=_profile_text(software.get("Python"), "Python version"),
        source=_profile_source(content.get("source")),
        columns=_positive_integer(content.get("column_count"), "The profile's column count"),
        baseline_rows=_positive_integer(content.get("baseline_rows"), "The baseline row count"),
        samples=samples,
        measurements=content.get("measurements"),
    )


def _model_route(card: object) -> tuple[str, ...] | None:
    """Read what was fitted, ignoring sample population and size within a method."""
    if not isinstance(card, dict) or "sample" not in card:
        return None
    identity = tuple(card.get(key) for key in ("target", "model", "predictor_set"))
    if not all(isinstance(value, str) for value in identity):
        return None
    predictors = card.get("predictor_names", [])
    if not isinstance(predictors, list) or not all(
            isinstance(name, str) for name in predictors):
        return None
    sample = card["sample"]
    if sample is None:
        return (*identity, "full data", *predictors)
    if not isinstance(sample, dict) or not isinstance(sample.get("method"), str):
        return None
    return (*identity, "sample " + sample["method"], *predictors)


def _model_routes(runs: object) -> set[tuple[str, ...]] | None:
    """Read the model routes for a point with Model card evidence for all its runs."""
    if not isinstance(runs, list) or not runs:
        return None
    routes = set()
    for run in runs:
        if not isinstance(run, dict) or not isinstance(run.get("run"), str):
            return None
        cards = run.get("model_cards")
        if not isinstance(cards, list):
            return None
        for card in cards:
            route = _model_route(card)
            if route is None:
                return None
            routes.add((run["run"], *route))
    return routes


def _model_routes_changed(measurements: object, compared_sizes: set[int]) -> bool:
    """Check the available Model card evidence for the measurements used in the ratio."""
    if not isinstance(measurements, list):
        return False
    earlier = None
    for point in measurements:
        if not isinstance(point, dict):
            continue
        rows = point.get("rows")
        if not isinstance(rows, int) or rows not in compared_sizes:
            continue
        routes = _model_routes(point.get("runs"))
        if routes is None:
            continue
        if earlier is not None and earlier != routes:
            return True
        earlier = routes
    return False


def _model_note(profile: _Profile, rows: int, position: str) -> str:
    """Flag observed model changes in the measurements used for this comparison."""
    compared_sizes = {profile.baseline_rows, rows}
    if position != "measured":
        compared_sizes.update(_bounding_sizes(profile.samples, rows))
    if not _model_routes_changed(profile.measurements, compared_sizes):
        return ""
    return ("The compared measurements used different models, sets of Predictors or "
            "sampling methods. The ratios can reflect these changes as well as row growth.")


def _preview(path: Path, rows: int, columns: int) -> str:
    """Format the estimate as a citable table with its scope and reference size."""
    profile = _read_profile(path)
    if columns != profile.columns:
        raise ValueError(f"You requested {number_text(columns)} columns. "
                         f"The profile covers {number_text(profile.columns)} columns. "
                         "Use a profile measured at the requested width.")
    result = compare_rows(profile.samples, baseline_rows=profile.baseline_rows, rows=rows)
    first, last = min(profile.samples), max(profile.samples)
    lines = [
        f"Runtime profile {_profile_text(path.name, 'file name')} for {profile.workload}",
        f"Measured {profile.measured_at} with Toolbox {profile.toolbox} "
        f"and Python {profile.python}.",
        profile.source,
        f"Baseline {number_text(profile.baseline_rows)} Raw order rows "
        f"× {number_text(columns)} columns.",
        f"Measured row counts span {number_text(first)} to {number_text(last)}.",
        f"{number_text(rows)} rows ({result.position}).",
        "",
        "| Workflow | Time relative to baseline |",
        "| --- | ---: |",
    ]
    lines.extend(f"| {name.capitalize()} | {number_text(ratio)}× |"
                 for name, ratio in result.ratios.items())
    lines.extend([
        f"| Serial sweep | {number_text(result.sweep_ratio)}× |",
        "",
        "Each Workflow is compared with the same Workflow at baseline. The serial sweep "
        "compares the total time when the Workflows run one after another.",
        "",
        "Applies to the profile's workload, columns, models, settings and run order. "
        "Ratios can change when a fit or sampling rule changes or another machine "
        "speeds up some Workflows more than others.",
    ])
    if result.position == "extrapolated":
        lines.append("This estimate extends beyond the sizes measured in the profile.")
    model_note = _model_note(profile, rows, result.position)
    if model_note:
        lines.append(model_note)
    return "\n".join(lines)


def main() -> None:
    """Print a baseline-relative preview for the proposed number of rows and columns."""
    parser = argparse.ArgumentParser(description="Compare run time with a measured baseline.")
    parser.add_argument("profile", type=Path, help="A local runtime profile JSON file.")
    parser.add_argument("--rows", required=True, type=int, help="Proposed Raw order row count.")
    parser.add_argument("--columns", required=True, type=int, help="Proposed Raw order width.")
    args = parser.parse_args()
    try:
        print(_preview(args.profile, args.rows, args.columns))
    except OSError:
        parser.error("The runtime profile could not be read.")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
