"""Compare the serial run time of Workflows at different sizes of a measured workload.

Use `python -m eda_helper.runtime_growth PROFILE.json --rows N --columns P` to preview
ratios for the same workload before running it. A ratio of 2 means twice the time of the
named baseline. The profile is a local JSON file from a serial Workflow measurement.

`python -m eda_helper.runtime_growth PROFILE.json --rates eda_helper/rates.json` writes the
rates the Toolbox ships (`run_summary.RATES_FILE`), from which a first run's Run plan
estimates its time: each Workflow's steps' seconds per million Operations at the lowest, the
median and the highest of the profile's measured runs. The file names no computer, only that
the rates were measured on the reference machine at the profile's commit. Writing them is the
maintainer's step after a new baseline, not a user's.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from statistics import median

from .checkpoints import is_inner
from .run_summary import MILLION, REFERENCE_MACHINE
from .text import duration_text, number_text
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
    revision: str | None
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
    source = content.get("source")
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
        source=_profile_source(source),
        revision=source.get("reported_revision") if isinstance(source, dict) else None,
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


# What each measured run of a profile holds, which the profile's report reads: its pieces
# are its steps' seconds, one per step piece, and its parts are its models' timed fits,
# predictions, scores and searches.
_RUN_KEYS = ("workflow", "run", "seconds", "sittings", "report_seconds", "pieces", "parts")
# What identifies one timed part of a model's work: its step, what was timed (fit, predict,
# score or search), the model, and its Target and the Target's type.
_PART_KEY = ("step", "what", "model", "target", "target_type")


def _measured_runs(profile: _Profile) -> dict[int, list[dict[str, object]]]:
    """Each measured row count's runs, smallest count first, each run checked to hold what
    the report reads."""
    if not isinstance(profile.measurements, list) or not profile.measurements:
        raise ValueError("The runtime profile needs its measurements to report them.")
    measured = {}
    for point in profile.measurements:
        if not isinstance(point, dict) or point.get("rows") not in profile.samples:
            raise ValueError("Each measurement needs a row count the samples hold.")
        runs = point.get("runs")
        if not isinstance(runs, list):
            raise ValueError("Each measurement needs its runs.")
        if not all(isinstance(run, dict) and set(_RUN_KEYS) <= run.keys() for run in runs):
            raise ValueError("Each measured run needs its seconds, sittings, Report seconds, "
                             "steps and timed model parts. Measure the profile again.")
        measured[point["rows"]] = runs
    return dict(sorted(measured.items()))


def _table(headings: list[str], rows: list[list[str]]) -> list[str]:
    """A Markdown table's lines: its headings, its rule, then its rows."""
    lines = ["| " + " | ".join(headings) + " |", "|" + "---|" * len(headings)]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return lines


def _growth_headings(counts: list[int]) -> list[str]:
    """The headings of the seconds at each row count, then of the growth between counts."""
    seconds = [f"seconds at {number_text(rows)} rows" for rows in counts]
    growth = [f"{number_text(smaller)} to {number_text(larger)}"
              for smaller, larger in zip(counts, counts[1:])]
    return seconds + growth


def _growth_cells(values: list[float | None]) -> list[str]:
    """The seconds at each row count, then how many times the seconds grew between counts;
    a count where nothing was measured is left blank."""
    cells = ["" if value is None else duration_text(value, unit=None) for value in values]
    for smaller, larger in zip(values, values[1:]):
        if smaller is None or larger is None or smaller <= 0:
            cells.append("")
        else:
            cells.append(f"{number_text(round(larger / smaller, 2))}×")
    return cells


def _summed(counts: list[int], keyed: list[tuple[int, tuple[str, ...], float]]
            ) -> dict[tuple[str, ...], list[float | None]]:
    """Seconds added up by key at each row count, keys in the order first seen; None where
    a key has nothing at a count."""
    totals: dict[tuple[str, ...], list[float | None]] = {}
    for rows, key, seconds in keyed:
        values = totals.setdefault(key, [None] * len(counts))
        position = counts.index(rows)
        if values[position] is None:
            values[position] = seconds
        else:
            values[position] += seconds
    return totals


def _workflows_section(profile: _Profile, measured: dict[int, list[dict[str, object]]]
                       ) -> list[str]:
    """Each Workflow's seconds at each row count with its growth between counts, then where
    each run's time went: its steps (analysis), its Reports and the rest, by sitting."""
    counts = list(measured)
    rows = []
    for name in BUILT_WORKFLOWS:
        seconds = [profile.samples[count][name] for count in counts]
        rows.append([name, *_growth_cells(seconds)])
    sweeps = [math.fsum(profile.samples[count].values()) for count in counts]
    rows.append(["serial sweep", *_growth_cells(sweeps)])
    lines = ["## Workflows against each other", "",
             "Each Workflow's runs, Reports included, one after another at each Raw order "
             "count, and how many times their seconds grew between counts.", "",
             *_table(["Workflow", *_growth_headings(counts)], rows), "",
             "Where each run's seconds went: analysis is its steps' seconds (its Run "
             "summary), Report its Reports' graphs, assembly and verification, and other the "
             "rest: the Run file, Proposals, Decisions, Checkpoints and the Dashboard. A "
             "sitting is one call of `go`.", ""]
    split = []
    for count, runs in measured.items():
        for run in runs:
            analysis = math.fsum(piece["seconds"] for piece in _own_pieces(run))
            other = run["seconds"] - analysis - run["report_seconds"]
            sittings = ", ".join(duration_text(seconds, unit=None)
                                 for seconds in run["sittings"])
            split.append([number_text(count), run["run"], duration_text(run["seconds"], None),
                          duration_text(analysis, None),
                          duration_text(run["report_seconds"], None),
                          duration_text(other, None), sittings])
    headings = ["rows", "run", "seconds", "analysis", "Report", "other", "each sitting"]
    return [*lines, *_table(headings, split), ""]


def _own_pieces(run: dict[str, object]) -> list[dict[str, object]]:
    """The run's step pieces, without the lines inside a piece (a fit's or a stage's
    summary), whose seconds their piece's own line already holds."""
    return [piece for piece in run["pieces"] if not is_inner(str(piece["piece"]))]


def _steps_section(measured: dict[int, list[dict[str, object]]]) -> list[str]:
    """Each Workflow's steps, their pieces added up, at each row count with their growth."""
    counts = list(measured)
    lines = ["## Steps within each Workflow", "",
             "Each step's seconds, its pieces and the Workflow's runs added up.", ""]
    for name in BUILT_WORKFLOWS:
        keyed = []
        for count, runs in measured.items():
            for run in runs:
                if run["workflow"] == name:
                    keyed += [(count, (piece["step"],), piece["seconds"])
                              for piece in _own_pieces(run)]
        steps = _summed(counts, keyed)
        rows = [[step, *_growth_cells(values)] for (step,), values in steps.items()]
        lines += [f"### {name}", "", *_table(["step", *_growth_headings(counts)], rows), ""]
    return lines


def _models_section(measured: dict[int, list[dict[str, object]]]) -> list[str]:
    """Each model's fits and predictions in explore, by step and Target, and the search's
    total, at each row count with their growth, the slowest at the largest count first."""
    counts = list(measured)
    keyed = []
    calls = {}
    for count, runs in measured.items():
        for run in runs:
            if run["workflow"] != "explore":
                continue
            for part in run["parts"]:
                key = tuple(str(part[name]) for name in _PART_KEY)
                keyed.append((count, key, part["seconds"]))
                calls[count, key] = calls.get((count, key), 0) + part["calls"]
    parts = _summed(counts, keyed)
    largest = counts[-1]
    order = sorted(parts, key=lambda key: -(parts[key][-1] or 0.0))
    rows = [[*key, str(calls.get((largest, key), "")), *_growth_cells(parts[key])]
            for key in order]
    headings = ["step", "what", "model", "Target", "Target type",
                f"calls at {number_text(largest)} rows", *_growth_headings(counts)]
    return ["## Models within explore", "",
            "Timed around each model's fit and predict wherever a step calls them, the "
            "search's fits included, and around the time-to-event fits and scores and the "
            "search as a whole. The search's total holds the fits it made, so the rows "
            "overlap and don't add up to the step.", "", *_table(headings, rows), ""]


def profile_report(path: Path) -> str:
    """The runtime profile at `path` as a Markdown report: the Workflows against each
    other, the steps within each Workflow, and the models within explore, each at every
    measured Raw order count with how it grew between counts, cited by the profile's file
    name, measurement date, software and revision."""
    profile = _read_profile(path)
    _validate_samples(profile.samples)
    measured = _measured_runs(profile)
    counts = ", ".join(number_text(count) for count in measured)
    lines = [
        f"# Runtime profile {_profile_text(path.name, 'file name')}", "",
        f"{profile.workload}. Measured {profile.measured_at} with Toolbox {profile.toolbox} "
        f"and Python {profile.python}. {profile.source}", "",
        f"Raw order counts {counts}, each {number_text(profile.columns)} columns wide.", "",
    ]
    lines += _workflows_section(profile, measured)
    lines += _steps_section(measured)
    lines += _models_section(measured)
    return "\n".join(lines)


def _run_rates(run: dict[str, object]) -> dict[str, float]:
    """Each step's seconds per million Operations in the measured run `run`: its pieces'
    seconds over their Operations, a piece that counts none left out; none for a step that
    counts none."""
    pieces = run["pieces"]
    if not isinstance(pieces, list) or not all(isinstance(piece, dict) for piece in pieces):
        raise ValueError("Each measured run needs its timed pieces. Measure the profile again.")
    seconds: dict[str, float] = {}
    operations: dict[str, float] = {}
    for piece in pieces:
        if piece.get("operations") is None:
            continue
        step = piece["step"]
        seconds[step] = seconds.get(step, 0.0) + piece["seconds"]
        operations[step] = operations.get(step, 0.0) + piece["operations"]
    return {step: MILLION * seconds[step] / operations[step] for step in seconds
            if operations[step] > 0}


def _spread(observed: dict[str, list[float]]) -> dict[str, dict[str, float]]:
    """Each step's lowest, median and highest of its `observed` rates."""
    return {step: {"low": min(values), "median": median(values), "high": max(values)}
            for step, values in observed.items()}


def rates_from_profile(path: Path) -> dict[str, object]:
    """The rates the Toolbox ships, from the runtime profile at `path`: each Workflow's steps'
    seconds per million Operations at the lowest, median and highest of its measured runs,
    with where they were measured, on the reference machine at the profile's commit."""
    profile = _read_profile(path)
    if profile.revision is None:
        raise ValueError("The runtime profile needs its reported revision to write rates.")
    observed: dict[str, dict[str, list[float]]] = {}
    for run in chain.from_iterable(_measured_runs(profile).values()):
        for step, rate in _run_rates(run).items():
            observed.setdefault(run["workflow"], {}).setdefault(step, []).append(rate)
    rates = {name: _spread(observed[name]) for name in BUILT_WORKFLOWS if name in observed}
    return {"measured": f"on {REFERENCE_MACHINE} at commit "
                        f"{_profile_text(profile.revision, 'reported revision')}",
            "unit": "seconds per million Operations", "rates": rates}


def main() -> None:
    """Print a baseline-relative preview for the proposed number of rows and columns, or
    write the profile's report or the rates the Toolbox ships."""
    parser = argparse.ArgumentParser(description="Compare run time with a measured baseline.")
    parser.add_argument("profile", type=Path, help="A local runtime profile JSON file.")
    parser.add_argument("--rows", type=int, help="Proposed Raw order row count.")
    parser.add_argument("--columns", type=int, help="Proposed Raw order width.")
    parser.add_argument("--report", type=Path, metavar="REPORT.md",
                        help="Write the profile's report here instead of a preview.")
    parser.add_argument("--rates", type=Path, metavar="RATES.json",
                        help="Write the rates the Toolbox ships here instead of a preview "
                             "(the maintainer's step after a new baseline).")
    args = parser.parse_args()
    is_preview = args.report is None and args.rates is None
    if is_preview and (args.rows is None or args.columns is None):
        parser.error("Pass --rows and --columns for a preview, --report for the report, or "
                     "--rates for the shipped rates.")
    try:
        if args.report is not None:
            args.report.write_text(profile_report(args.profile) + "\n", encoding="utf-8")
        if args.rates is not None:
            args.rates.write_text(json.dumps(rates_from_profile(args.profile), indent=1) + "\n",
                                  encoding="utf-8")
        if is_preview:
            print(_preview(args.profile, args.rows, args.columns))
    except OSError:
        parser.error("The runtime profile could not be read.")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
