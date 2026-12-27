"""Every Replay script of the made Studies meant to break one matches (0.6 build ticket 25).

`made_studies.py` says what each of the 40 holds. A run with `--full`, as CI's nightly is, takes
the KEPT ones, which hold each thing a Study can between them. All 40 run where the environment
variable MADE_STUDIES is `all`. Each is prepared, explored and its scripts run without the
Toolbox, and each model the run gave a score must have one that matches.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from eda_helper import run_log
from eda_helper.run_log.log import standing_rows
from made_studies import KEPT, SEEDS, explored_study, made_study
from test_replay_models import ran_without_the_toolbox

RUN = SEEDS if os.environ.get("MADE_STUDIES") == "all" else KEPT


def test_the_studies_kept_hold_each_thing_the_40_do() -> None:
    assert len(SEEDS) == 40
    held = set().union(*(made_study(seed).traits for seed in SEEDS))
    assert set().union(*(made_study(seed).traits for seed in KEPT)) == held


@pytest.mark.slow
@pytest.mark.parametrize("seed", RUN)
def test_every_script_of_a_made_study_matches(seed: int, tmp_path: Path) -> None:
    explored = explored_study(made_study(seed), tmp_path / "study")
    scripts = explored.scripts
    log = standing_rows(run_log.read_log(explored.packet))
    # A fit that gives no chance for some row has no score, so there is none to make again.
    scored = {row.model for row in log if row.action == "model_fitted"} - {
        row.model for row in log if row.action == "model_not_scored"}
    assert scored
    differing = dict.fromkeys(sorted(scored - set(scripts)), "no script")
    ran = ran_without_the_toolbox(scripts.values(), tmp_path / "away")
    for model, left in ran.items():
        if left.result is None:
            differing[model] = left.printed
        elif left.result["verdict"] != "matches":
            differing[model] = left.result["differences"]
    assert differing == {}, made_study(seed)
