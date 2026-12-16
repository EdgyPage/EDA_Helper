"""Run all seven Workflows on one full example Study for offline review.

    .venv/Scripts/python tools/review_study.py Prototype/practice

Add --resume after an interruption to skip published Reports and continue the
unfinished run from its Checkpoints. Keep the Study unchanged between calls.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests" / "toolbox"),
                str(ROOT / "tests")]

# Import the Toolbox before the walk helpers import the numerical libraries.
import eda_helper as eh  # noqa: E402
import explore_walks as walks  # noqa: E402
import report_checks  # noqa: E402
from eda_helper.graph import write_causal_graph  # noqa: E402
from eda_helper.run_file import starting_run_file  # noqa: E402


def review_study(folder: Path, *, resume: bool = False) -> None:
    """Use the tutorial and full walks' Run files with normal Toolbox settings."""
    marker = folder / ".review-study"
    if resume:
        if not marker.is_file():
            raise ValueError(f"{folder} has no review Study to resume.")
    else:
        folder.mkdir(parents=True)
        eh.example_study(folder)
        marker.touch(exist_ok=False)

    # Borrow only the Run file edits. The test walks shorten the bootstraps
    # and interrupt publication, and the effects walk prepares staffing again.
    runs = [
        ("prepare", "orders", walks.tutorial_run_file("split")),
        ("prepare", "staffing", walks.name_the_staffing),
        ("explore", "order-value", walks.tutorial_run_file("objective")),
        *((item.workflow, item.name, item.change) for item in walks.ORDERS_RUNS.values()),
    ]
    for workflow, name, settings in runs:
        run_folder = folder / f"run-{workflow}-{name}-1"
        if resume and report_checks.report_path(run_folder).is_file():
            print(f"Already published {run_folder.name}", flush=True)
            continue
        print(f"Running {run_folder.name}", flush=True)
        started = time.perf_counter()
        if workflow == "effects" and not (folder / f"{walks.GRAPH}.json").exists():
            write_causal_graph(walks.staffing_graph(), folder)
        if not run_folder.exists():
            walks.new_run(folder, workflow, name)
        if walks.read_content(run_folder) == starting_run_file(workflow):
            if isinstance(settings, dict):
                walks.write_run_file(settings, run_folder, as_an_edit=False)
            else:
                walks.edit_run_file(run_folder, settings)
        run = walks.opened_run(folder, run_folder.name)
        walks.go_to_the_end(run, walks.decide_the_dates)
        print(f"Published {report_checks.report_path(run_folder)} "
              f"in {time.perf_counter() - started:.1f} s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("destination", type=Path, help="new Study folder under Prototype/")
    parser.add_argument("--resume", action="store_true", help="continue a review Study")
    args = parser.parse_args()
    review_study(args.destination, resume=args.resume)


if __name__ == "__main__":
    main()
