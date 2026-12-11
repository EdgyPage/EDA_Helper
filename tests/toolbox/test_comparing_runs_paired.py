"""The paired difference between two explore runs, wired through the runner (build ticket 45):
where a run's `compare_with` names an earlier run of the same Clean dataset and Split, run.go()
has both runs' saved models predict the same Validation rows, and the "Compared with" section
says how much less or more the newer run's model misses, with its interval.

The walk is the smaller example's explore run (`explore_walks.walked_example`), then a second
explore run of order_value on fewer Predictors and models, comparing with the first: walked
once for the code that makes it, and each Report written again from the runs' Checkpoints.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np
import pytest

import report_checks
import walked_runs
from explore_walks import (SOURCES, TARGETS, UNITS, Written, decide_warned, edit_run_file,
                           fewer_resamples, go_to_the_end, new_explore_run, report_written,
                           stub_report_in_place, walked_example)
from test_comparing import RANKING_WORDS, lines_holding, section_of, shown

from eda_helper import comparing, predictions
from eda_helper.artifacts import artifact_id_of, packet_files_of
from eda_helper.paths import PACKET_FOLDER, RUN_FILE
from eda_helper.run_file import read_run_file
from eda_helper.split import VALIDATION

# The second run: order_value on its first five Predictors, fitting three models.
NEWER_PREDICTORS = TARGETS["order_value"][:5]
NEWER_MODELS = ["baseline", "ols", "shallow_tree"]
NEWER_SLUG = "second-look"
# A difference's interval as a sentence writes it: "(95% interval 0.2 to 0.6)".
INTERVAL = re.compile(
    r"\([0-9.]+% interval [\u2212-]?[0-9][0-9,.]* to [\u2212-]?[0-9][0-9,.]*\)")
# The paired difference's Target, the one Target both runs fit.
PAIRED_TARGET = "order_value"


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
    medians = lines_holding(section, "Validation rows (", "the newer run's", " at the median")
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


def earlier_folder_of(newer_folder: Path) -> Path:
    """The folder of the run the newer run's Run file compares with."""
    return newer_folder.parent / str(read_run_file(newer_folder / RUN_FILE)["compare_with"])


def scores_of(run_folder: Path) -> dict[str, dict[str, str]]:
    """The run's model scores of PAIRED_TARGET on its Validation part, each line by its model,
    as its Data packet's table writes them."""
    (path, *_) = packet_files_of(artifact_id_of(comparing.SCORES_PREFIX, PAIRED_TARGET),
                                 run_folder / PACKET_FOLDER)
    with path.open(encoding="utf-8", newline="") as handle:
        return {line["model"]: line for line in csv.DictReader(handle)}


def test_each_paired_estimate_is_the_difference_of_the_two_scores_shown_above(
        compared: Written) -> None:
    # The scores weight each row by the Split's stratum weights; the paired difference must
    # measure the same way, so its estimate is the newer score less the earlier one.
    newer_folder = compared.report_file.parent
    earlier_folder = earlier_folder_of(newer_folder)
    (paired,) = predictions.paired_targets_of(newer_folder, earlier_folder, PAIRED_TARGET)
    assert paired.weights is not None
    differences = comparing.paired_differences_of(paired, level=0.95,
                                                  seed=comparing.PAIRED_SEED)
    newer, earlier = scores_of(newer_folder), scores_of(earlier_folder)
    assert set(differences["rows"]) == {int(newer[paired.chosen[1]]["rows"])}
    for line in differences.itertuples():
        shown_difference = (float(newer[line.newer][line.measure])
                            - float(earlier[line.earlier][line.measure]))
        assert line.difference == pytest.approx(shown_difference, rel=1e-6, abs=1e-9), line


def test_the_paired_difference_compares_each_run_s_best_models_choice_first(
        compared: Written) -> None:
    newer_folder = compared.report_file.parent
    earlier_folder = earlier_folder_of(newer_folder)
    (paired,) = predictions.paired_targets_of(newer_folder, earlier_folder, PAIRED_TARGET)
    chosen = (comparing.best_model_of(earlier_folder, PAIRED_TARGET),
              comparing.best_model_of(newer_folder, PAIRED_TARGET))
    assert paired.chosen == chosen
    assert (paired.models[0].earlier, paired.models[0].newer) == chosen


def test_the_paired_difference_predicts_and_measures_validation_rows_only(
        compared: Written, monkeypatch: pytest.MonkeyPatch) -> None:
    # The rows are rebuilt whole, as the run built them (a lag or a grid cell reads every row),
    # but only Validation rows are predicted: a count of the parts each prediction reads.
    newer_folder = compared.report_file.parent
    parts_read: list[np.ndarray] = []
    predicting = predictions.predictions_of

    def counted(fit: object, rows: object, positions: np.ndarray) -> np.ndarray:
        parts_read.append(rows.part[positions])
        return predicting(fit, rows, positions)

    monkeypatch.setattr(predictions, "predictions_of", counted)
    (paired,) = predictions.paired_targets_of(newer_folder, earlier_folder_of(newer_folder),
                                              PAIRED_TARGET)
    assert parts_read
    read = np.concatenate(parts_read)
    assert set(np.unique(read).tolist()) == {VALIDATION}
    assert len(read) == len(paired.actual) * len(parts_read)
