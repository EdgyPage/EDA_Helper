"""Every number effects and experiment publish on the small example is made again by their
Replay scripts (0.6 build ticket 34, part 2). `replayed_estimates.py` says what a script must
make again."""

from __future__ import annotations

import pytest

from explore_walks import (decide_the_dates, edit_run_file, estimated_small_example,
                           experiment_on_the_orders, fewer_resamples, go_to_the_end, new_run)
from replayed_estimates import effects_problems, experiment_problems, rows_in


def test_every_script_of_the_small_example_matches(tmp_path_factory: pytest.TempPathFactory
                                                   ) -> None:
    folder = tmp_path_factory.mktemp("small-example")
    study = estimated_small_example(tmp_path_factory, folder / "study")
    [estimated] = study.glob("run-effects-*")
    targets = sorted({row.target for row in rows_in(estimated)
                      if row.action == "effect_estimated"})
    assert targets
    assert effects_problems(estimated, targets, folder / "away-effects") == []
    run = new_run(study, "experiment", "channels")
    edit_run_file(run._folder, experiment_on_the_orders)
    with fewer_resamples():
        go_to_the_end(run, decide_the_dates)
    assert experiment_problems(run._folder, folder / "away-experiment") == []
