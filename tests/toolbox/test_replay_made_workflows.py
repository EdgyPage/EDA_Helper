"""Every Replay script of the made forecast, periods and describe Studies matches (0.6 build
ticket 35, part 2).

`made_workflows.py` says what each of the 60 Studies holds, 20 for each Workflow. A run with
`--full`, as CI's nightly is, takes the kept ones, which hold each thing a Study can between
them. All 60 run where the environment variable MADE_STUDIES is `all`. Each is prepared from its
Raw data and run to its end, and its script runs without the Toolbox. `replayed_workflows.py`
says what a script must make again.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

import made_workflows
from made_workflows import (KEPT_DESCRIBES, KEPT_FORECASTS, KEPT_PERIODS, SEEDS, made_describe,
                            made_forecast, made_periods)
from replayed_workflows import workflow_problems
from test_replay_made_estimates import RUNS_ALL

KEPT = {"forecast": (made_forecast, made_workflows.forecast_study, KEPT_FORECASTS),
        "periods": (made_periods, made_workflows.periods_study, KEPT_PERIODS),
        "describe": (made_describe, made_workflows.describe_study, KEPT_DESCRIBES)}


@pytest.mark.parametrize("workflow", KEPT)
def test_the_studies_kept_hold_each_thing_the_20_of_a_workflow_do(workflow: str) -> None:
    made, _, kept = KEPT[workflow]
    assert len(SEEDS) == 20
    held = set().union(*(made(seed).traits for seed in SEEDS))
    assert set().union(*(made(seed).traits for seed in kept)) == held


@pytest.mark.slow
@pytest.mark.parametrize(("workflow", "seed"), [
    (workflow, seed) for workflow, (_, _, kept) in KEPT.items()
    for seed in (SEEDS if RUNS_ALL else kept)])
def test_the_script_of_a_made_study_matches(workflow: str, seed: int, tmp_path: Path) -> None:
    made: Callable[[int], object]
    made, study_of, _ = KEPT[workflow]
    walked = study_of(made(seed), tmp_path / "study")
    assert workflow_problems(walked.run_folder, workflow, tmp_path / "away") == [], made(seed)
