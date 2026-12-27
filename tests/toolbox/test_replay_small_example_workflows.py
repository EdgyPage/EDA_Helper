"""Every number forecast, periods and describe publish on the small example is made again by
their Replay scripts (0.6 build ticket 35, part 2). `replayed_workflows.py` says what a script
must make again. Each run is the one the end-to-end files make on the whole example."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from explore_walks import (ORDERS_RUNS, decide_warned, go_to_the_end,
                           newly_prepared_small_example, orders_run_walked)
from replayed_workflows import workflow_problems


@pytest.mark.slow
@pytest.mark.parametrize("workflow", ["forecast", "periods", "describe"])
def test_the_script_of_the_small_example_matches(
        workflow: str, tmp_path: Path) -> None:
    study = newly_prepared_small_example(tmp_path / "study")
    # A script draws as many resamples as the Toolbox does, so its run must too.
    orders_run = dataclasses.replace(ORDERS_RUNS[f"example-{workflow}"], fewer_resamples=False)
    orders_run_walked(study, orders_run, lambda run: go_to_the_end(run, decide_warned))
    [ran] = study.glob(f"run-{workflow}-*")
    assert workflow_problems(ran, workflow, tmp_path / "away") == []
