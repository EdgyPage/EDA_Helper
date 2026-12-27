"""Every Replay script of the made effects and experiment Studies matches (0.6 build ticket
34, part 2).

`made_estimates.py` says what each of the 40 Studies holds, 20 for each Workflow. A run with
`--full`, as CI's nightly is, takes the kept ones, which hold each thing a Study can between
them. All 40 run where the environment variable MADE_STUDIES is `all`. Each is prepared from its
Raw data and run to its end, and its scripts run without the Toolbox. `replayed_estimates.py`
says what a script must make again.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from made_estimates import (KEPT_EFFECTS, KEPT_EXPERIMENTS, SEEDS, estimated_study,
                            experimented_study, made_effects, made_experiment)
from replayed_estimates import effects_problems, experiment_problems

RUNS_ALL = os.environ.get("MADE_STUDIES") == "all"


@pytest.mark.parametrize(("made", "kept"), [(made_effects, KEPT_EFFECTS),
                                            (made_experiment, KEPT_EXPERIMENTS)],
                         ids=["effects", "experiment"])
def test_the_studies_kept_hold_each_thing_the_20_do(made: object, kept: tuple[int, ...]
                                                    ) -> None:
    assert len(SEEDS) == 20
    held = set().union(*(made(seed).traits for seed in SEEDS))
    assert set().union(*(made(seed).traits for seed in kept)) == held


@pytest.mark.slow
@pytest.mark.parametrize("seed", SEEDS if RUNS_ALL else KEPT_EFFECTS)
def test_every_script_of_a_made_effects_study_matches(seed: int, tmp_path: Path) -> None:
    done = estimated_study(made_effects(seed), tmp_path / "study")
    assert effects_problems(done.run_folder, done.targets, tmp_path / "away") == [], (
        made_effects(seed))


@pytest.mark.slow
@pytest.mark.parametrize("seed", SEEDS if RUNS_ALL else KEPT_EXPERIMENTS)
def test_the_script_of_a_made_experiment_matches(seed: int, tmp_path: Path) -> None:
    done = experimented_study(made_experiment(seed), tmp_path / "study")
    assert experiment_problems(done.run_folder, tmp_path / "away") == [], made_experiment(seed)
