"""explore's Report of the example's full run walked again with the search at "default" from
the models step on (`example_searched`), in a file of its own so pytest-xdist (`--dist
loadscope`) runs its walk on its own worker: the walk waits for the full example's and then
reruns the models step on, which on one worker with `test_report_explore.py`'s tests made that
file the longest chain of CI's slowest shard.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest

import walked_runs
from explore_walks import SOURCES, opened_run, report_written, run_folder_in
from test_report_explore import (  # noqa: F401  (helpers the walk and its checks share)
    RUNGS_TABLE,
    SEARCH_PROFILE,
    STAGES_TABLE,
    TARGETS,
    WINNERS_CURSE,
    Written,
    artifact_id_of,
    artifact_of,
    assert_path_graph,
    assert_rung_rows,
    assert_stage_tables,
    decide_warned,
    edit_run_file,
    fewer_resamples,
    go_to_the_end,
    path_part,
    report_checks,
    shown,
    written_example,
)


@pytest.fixture(scope="module")
def example_searched(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's full explore run walked again with the search at "default" from the
    models step on, and its Report: the walks run with the search off."""

    def walk(tree: Path) -> None:
        written_example(tmp_path_factory, tree)
        run = opened_run(tree / "study", "first-look-explore")
        edit_run_file(run._folder, lambda content: content["suite"].update(search="default"))
        # The rerun reaches the Confirmation part again, which warns that it was opened twice.
        with fewer_resamples(), warnings.catch_warnings():
            warnings.filterwarnings("ignore", "The Confirmation part has now been opened",
                                    UserWarning)
            go_to_the_end(run, decide_warned)

    into = tmp_path_factory.mktemp("searched")
    walked_runs.copied_build(tmp_path_factory, "searched-example", walk, into,
                             sources=(*SOURCES, Path(__file__)))
    return report_written(run_folder_in(into / "study"))


@pytest.mark.slow
def test_the_example_at_default_shows_each_target_s_search_path(
        example_searched: Written) -> None:
    written = example_searched
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    for target in TARGETS:
        stages = artifact_of(written.inputs, artifact_id_of(STAGES_TABLE, target)).data
        rungs = artifact_of(written.inputs, artifact_id_of(RUNGS_TABLE, target)).data
        tried = artifact_of(written.inputs, artifact_id_of(SEARCH_PROFILE, target)).data
        part = path_part(written.text, target)
        assert_stage_tables(part, {
            stage: (sorted(set(rows["option"].astype(str))),
                    set(rows.loc[rows["chosen"].astype(bool), "option"].astype(str)))
            for stage, rows in stages.groupby("stage")})
        assert_rung_rows(part, [(row.model, row.rung, row.entered, row.went_on)
                                for row in rungs.itertuples()])
        assert_path_graph(part)
        first = rungs[rungs["rung"] == 1]["entered"].sum()
        assert tried["candidates"] == first, "every candidate entered the first round"
        assert WINNERS_CURSE.format(count=tried["candidates"]) in " ".join(
            shown(part).split()), target
