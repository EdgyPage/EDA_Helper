"""suite.only = "best" on the example Study at its full size and suite (`explored_full`,
`explore_walks.walked_example`): a run fits each family's best from the latest finished run's
top slots. A file of its own, as its test runs the models step again on the full example, so
pytest-xdist runs it beside the other files' walks.
"""

from __future__ import annotations


import pytest

from eda_helper import steps_explore_models
from eda_helper.artifacts import artifact_id_of

from explore_walks import (Explored, explored_example, fewer_resamples, TUTORIAL_TARGETS)
from test_steps_explore import (artifact, BASELINE_ROW, fitted_rows_of, leaderboard,
                                leaderboard_size, LEADERBOARD_VIEWS, narrowed_inputs)


@pytest.fixture(scope="module")
def explored_full(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The example Study's explore run, at its full size and suite, as
    `test_steps_explore_full.explored_full` reads it."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


# --- suite.only: a run narrowed to a list, or to the best of an earlier run ------------------


def best_of_each_family(explored: Explored, target: str) -> set[str]:
    """The best of each family in the top slots (its Run file's suite.leaderboard) of each
    of the example run's leaderboards of `target`, by their Run file names, all but the
    baseline."""
    scores = artifact(explored, artifact_id_of("table:model-scores", target)).data
    row_of = dict(zip(scores["model"], scores["row"], strict=False))
    size = leaderboard_size(explored)
    best = set()
    for view_target, label in LEADERBOARD_VIEWS:
        if view_target == target:
            board = leaderboard(explored, target, label)
            top = board[board["slot"] <= size]
            best |= {row_of[model] for model in top.drop_duplicates("family")["model"]}
    return best - {BASELINE_ROW}


def test_a_best_run_fits_each_family_s_best_from_the_latest_finished_run_s_top_slots(
        explored_full: Explored) -> None:
    # The example's explore run is the Study's one finished explore run: "best" reads its
    # leaderboards.
    with fewer_resamples():
        result = steps_explore_models.models(narrowed_inputs(explored_full, "best"))
    for target in TUTORIAL_TARGETS:
        expected = best_of_each_family(explored_full, target)
        assert len(expected) >= 2, target
        assert fitted_rows_of(result, target) == expected, target
