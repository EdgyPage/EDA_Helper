"""The paired difference between two explore runs, wired through the runner (build ticket 45):
where a run's `compare_with` names an earlier run of the same Clean dataset and Split, run.go()
has both runs' saved models predict the same Validation rows, and the "Compared with" section
says how much less or more the newer run's model misses, with its interval.

The walk is the smaller example's explore run (`explore_walks.walked_example`), then a second
explore run of order_value on fewer Predictors and models, comparing with the first: walked
once for the code that makes it, and each Report written again from the runs' Checkpoints.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import report_checks
import walked_runs
from explore_walks import (SOURCES, TARGETS, UNITS, Written, decide_warned, edit_run_file,
                           fewer_resamples, go_to_the_end, new_explore_run, report_written,
                           stub_report_in_place, walked_example)
from test_comparing import RANKING_WORDS, lines_holding, section_of, shown

# The second run: order_value on its first five Predictors, fitting three models.
NEWER_PREDICTORS = TARGETS["order_value"][:5]
NEWER_MODELS = ["baseline", "ols", "shallow_tree"]
NEWER_SLUG = "second-look"
# A difference's interval as a sentence writes it: " (0.2 to 0.6)".
INTERVAL = re.compile(r"\(-?[0-9][0-9,.]* to -?[0-9][0-9,.]*\)")


def compared_walk(tree: Path, factory: pytest.TempPathFactory) -> None:
    """The smaller example's explore run, then a second explore run of order_value comparing
    with it, both walked to their end with the stub Report."""
    run_folder = walked_example(factory, tree, small=True)
    newer = new_explore_run(run_folder.parent, {"order_value": NEWER_PREDICTORS},
                            slug=NEWER_SLUG, units=UNITS)

    def compared(content: dict[str, object]) -> None:
        content["suite"]["only"] = NEWER_MODELS
        content["compare_with"] = run_folder.name

    edit_run_file(newer._folder, compared)
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(newer, decide_warned)


def compared_runs_in(factory: pytest.TempPathFactory) -> Path:
    """The newer run's folder of `compared_walk`, copied into a folder of its own."""
    into = factory.mktemp("compared")
    walked_runs.copied_build(factory, "compared-small-example",
                             lambda tree: compared_walk(tree, factory), into,
                             sources=(*SOURCES, Path(__file__)))
    (newer_folder,) = (into / "study").glob(f"run-explore-{NEWER_SLUG}-*")
    return newer_folder


@pytest.fixture(scope="module")
def compared(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The newer run's Report, comparing with the earlier run on the same Split."""
    return report_written(compared_runs_in(tmp_path_factory))


@pytest.fixture(scope="module")
def split_otherwise(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The newer run's Report, its Run file's Split settings changed after the walk."""
    newer_folder = compared_runs_in(tmp_path_factory)
    edit_run_file(newer_folder, lambda content: content["split"].update(seed=5))
    return report_written(newer_folder)


def test_two_runs_on_one_split_show_the_paired_difference_with_its_interval(
        compared: Written) -> None:
    section = section_of(compared.text)
    assert "<h3>The paired difference</h3>" in section
    medians = lines_holding(section, "Validation rows, the newer run's", " at the median")
    assert medians
    assert all(INTERVAL.search(line) for line in medians), medians
    assert lines_holding(section, "newer less earlier:")
    assert not lines_holding(section, "can't be compared row by row")


def test_the_paired_difference_ranks_neither_run_and_passes_every_report_check(
        compared: Written) -> None:
    paired = section_of(compared.text).split("<h3>The paired difference</h3>")[1]
    paired = paired.split("<h3>")[0]
    assert RANKING_WORDS.findall(shown(paired)) == []
    assert report_checks.problems_in_report(compared.report_file, is_effects=False) == []


def test_the_same_pair_split_with_other_settings_says_it_can_t_be_paired(
        split_otherwise: Written) -> None:
    section = section_of(split_otherwise.text)
    assert lines_holding(section, "can't be compared row by row",
                         "the runs split their rows with different settings")
    assert "The paired difference" not in section
