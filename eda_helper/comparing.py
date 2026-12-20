"""Comparing two finished runs of the same Workflow: what differs in their Run files, and
their model scores and step times side by side.

`compared_with_html` writes the body of the "Compared with <run>" section the Report's shell
adds when a Run file's `compare_with` names an earlier run. It shows three things:

- **What differs in the two Run files**, section by section, each key as the earlier run had
  it and as this run has it (`run_file.changes_between`). The Proposals the Toolbox writes
  and `compare_with` itself are left out, and so is the day each Decision was made.
- **Each shared Target's model scores**: every model and measure both runs scored on their
  Validation parts, side by side, each with its interval at its own run's confidence level
  and its n.
- **Each step's seconds** in the two Run summaries, summed over the step's pieces.

Every sentence says what each run found ("here 0.81 ...; in run-explore-look-1 0.78 ...") and
none ranks one run over the other: the two runs may have read, split and chosen on different
rows. Where the two runs read different Clean datasets or split their rows with different
settings, a sentence says so: the two can't be compared row by row.

**The paired difference.** When both runs read the same Clean dataset and the same Split (the
same part for each row, `paired_rows_of`), the run (run.go()) has both runs' saved models
predict the same Validation rows, and hands the numbers over as `PairedTarget`s, through the
loader it gives `compared_with_html` (`PairedLoader`). It compares the model each run chose
(`best_model_of`), then every model both runs fitted under one name on one Predictor list
(`models_compared`). `paired_differences_of` measures each error measure's difference, newer
less earlier, on the same Unit resamples for both runs (seeded by PAIRED_SEED) and with the
weights the scores read, so each estimate is the difference of the two scores shown above.
Where the two runs' misses rise and fall together they cancel, so the interval is usually
narrower than setting the two runs' own intervals side by side. `paired_difference_html` says
each as a sentence, and why a Target or a model isn't compared row by row (`Unpaired`). It
loads no model itself.

Besides that loader, it reads the two runs' folders only, their Run files and Data packets,
never a Clean dataset, so it takes seconds. It refuses a `compare_with` that isn't a finished
run of the same Workflow in this Study, saying why, and that a run.go() run again keeps its
steps from their Checkpoints, writing only the Report again. A run has finished once its Run
summary is in its Data packet, which the runner writes with its Report.
"""

from __future__ import annotations

import copy
import csv
import enum
import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

from . import page
from .artifacts import artifact_id_of, packet_files_of
from .intervals import confidence_of, estimates_with_unit_intervals_of, level_text
from .paths import PACKET_FOLDER, RUN_FILE
from .refusals import refuse
from .run_file import (changes_between, is_time_to_event, read_run_file, target_name,
                       target_units_of)
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .run_summary import latest_piece_lines, packet_line_key
from .segments import BEST_MODELS_PREFIX, error_statistics_of
from .split import VALIDATION
from .text import duration_text, number_text, texts_at_one_precision
from .wording import count_of

# The Run file sections the differences leave out: the Proposals, which the Toolbox writes and
# each run's own Report shows, and `compare_with`, which names the other run.
NOT_COMPARED_SECTIONS = ("proposals", "compare_with")
# Each Target's model scores in a run's Data packet, as explore's models step names them.
SCORES_PREFIX = "table:model-scores"
# What each refusal ends with: compare_with is read only when the Report is written, so the
# steps have run and their Checkpoints are kept.
RERUN_NOTE = (" Then call run.go() again: its steps are kept from their Checkpoints, so only "
              "the Report is written again.")
# The error measures a paired difference leaves out: the large-miss share counts the misses
# past each run's own 90th-percentile miss, so its two runs' shares count against different
# lines and their difference says nothing about these rows. The Report says so.
NOT_PAIRED_MEASURES = ("large_miss_share",)
# What the paired difference's sentences end with: both runs chose on these rows.
PAIRED_CAVEAT = ("Both runs chose their models on these rows, so each run's own score may be "
                 "slightly flattering; the difference is a description of these rows.")
# The seed of the Unit resamples a Report's paired difference draws, so a Report written again
# says the same intervals.
PAIRED_SEED = 0
# The error measures a paired difference writes in the Target's unit, where it has one.
IN_TARGET_UNITS = ("median_error", "p90_error", "bias")
# What each paired measure's sign says, after its difference: the newer run's less the earlier
# run's. A bias or a calibration is read by its distance from 0, so its difference's sign says
# only which way it moved.
PAIRED_SIGNS = {
    "p90_error": "below 0 where the newer run's model misses less on its larger misses",
    "bias": ("its sign says only which way the lean moved: read each run's bias above by its "
             "distance from 0"),
    "skill": "above 0 where the newer run's model misses less, set against the rows' median",
    "auc": "above 0 where the newer run's chances put more yes-and-no pairs in order",
    "calibration": ("its sign says only which way it moved: read each run's calibration "
                    "above by its distance from 0"),
}


@dataclass(frozen=True, kw_only=True)
class _ComparedRun:
    """One of the two runs compared: its folder, its Run file, and where a sentence says its
    numbers were found ("here", or "in" the earlier run's name)."""

    folder: Path
    run_file: dict[str, object]
    where: str

    @property
    def level(self) -> float:
        """The confidence level of the run's intervals."""
        return confidence_of(self.run_file)

    @property
    def targets(self) -> list[str]:
        """The Targets the run's Objective names, in its order."""
        return [target_name(entry["target"]) for entry in self.run_file["objective"]["targets"]]

    @property
    def time_to_event_targets(self) -> set[str]:
        """The time-to-event Targets the run's Objective names."""
        return {target_name(entry["target"]) for entry in self.run_file["objective"]["targets"]
                if is_time_to_event(entry["target"])}


def compared_with_html(study_folder: Path, run: str, earlier: str, *,
                       paired_loader: PairedLoader | None = None) -> str:
    """The "Compared with <run>" section's body for the run `run` of the Study
    `study_folder`, whose Run file's `compare_with` names `earlier`, read from the two runs'
    Run files and Data packets:

    - the Run files' differences;
    - each shared Target's model scores side by side;
    - where the runs read different Clean datasets or split with different settings, a
      sentence saying they can't be compared row by row; otherwise, given the run's
      `paired_loader`, each shared Target's paired difference (`paired_difference_html`);
    - each step's seconds.

    Refused, with the reason, unless `earlier` is a finished run of the same Workflow in
    this Study, and not `run` itself, or where `paired_loader` refuses to open a saved
    model."""
    this_file, earlier_file = _run_files_of(study_folder, run, earlier)
    earlier_name = page.escaped_text(earlier)
    this_run = _ComparedRun(folder=study_folder / run, run_file=this_file, where="here")
    earlier_run = _ComparedRun(folder=study_folder / earlier, run_file=earlier_file,
                               where=f"in {earlier_name}")
    opening = (f"<p>This run beside {earlier_name}, an earlier run of the same Workflow, read "
               "from the two runs' Run files and Data packets. Each number is said as each "
               "run found it: the two runs may have read, split and chosen on different rows, "
               "so neither is put above the other.</p>")
    row_by_row = _not_paired_html(this_run, earlier_run)
    if not row_by_row:
        row_by_row = _paired_html(this_run, earlier_run, paired_loader)
    return "\n".join([opening, _run_file_html(this_run, earlier_run, earlier_name),
                      _scores_html(this_run, earlier_run), row_by_row,
                      _step_times_html(this_run, earlier_run)])


def _run_files_of(study_folder: Path, run: str,
                  earlier: str) -> tuple[dict[str, object], dict[str, object]]:
    """The Run files of the run `run` and of the run `earlier` in the Study `study_folder`,
    each read once, refused unless `earlier` is a finished run of the same Workflow there, and
    not `run` itself."""
    if earlier == run:
        refuse(f"compare_with names {earlier}, which is this run itself. Name an earlier "
               "finished run of the same Workflow in this Study, or set compare_with to "
               f"null.{RERUN_NOTE}")
    runs = [path.name for path in study_folder.iterdir() if (path / RUN_FILE).is_file()]
    if earlier not in runs:
        refuse(f"compare_with names {earlier}, which isn't a run in this Study, "
               f"{study_folder}. Name the folder of a finished run of the same Workflow "
               f"there, or set compare_with to null.{RERUN_NOTE}")
    folder = study_folder / earlier
    this_file = read_run_file(study_folder / run / RUN_FILE)
    earlier_file = read_run_file(folder / RUN_FILE)
    workflow = this_file["workflow"]
    if earlier_file["workflow"] != workflow:
        refuse(f"compare_with names {earlier}, {_run_of(earlier_file['workflow'])}, and this "
               f"is {_run_of(workflow)}: a run is compared only with a run of its own "
               f"Workflow. Name a finished {workflow} run of this Study, or set compare_with "
               f"to null.{RERUN_NOTE}")
    if not packet_files_of(RUN_SUMMARY_ID, folder / PACKET_FOLDER):
        refuse(f"compare_with names {earlier}, which hasn't finished: it has no Report yet. "
               f"Run it to the end first, or name a finished {workflow} run.{RERUN_NOTE}")
    return this_file, earlier_file


def _run_of(workflow: str) -> str:
    """"a prepare run" or "an explore run": a run of `workflow`, with its article."""
    article = "an" if workflow[:1] in "aeiou" else "a"
    return f"{article} {workflow} run"


# --- The Run files ----------------------------------------------------------------------------


def _run_file_html(this_run: _ComparedRun, earlier_run: _ComparedRun,
                   earlier_name: str) -> str:
    """What differs from the earlier run's Run file to this run's, section by section, each
    key as it was in the earlier run and as it is now, in this run."""
    changes = changes_between(_compared_part_of(earlier_run.run_file),
                              _compared_part_of(this_run.run_file))
    heading = "<h3>What differs in the two Run files</h3>"
    if not changes:
        return (f"{heading}<p>The two Run files hold the same settings, leaving out the "
                "Proposals and the day each Decision was made.</p>")
    sections = ""
    for section, lines in changes.items():
        items = "".join(f"<li>{page.escaped_text(line)}</li>" for line in lines)
        sections += f"<li>{page.escaped_text(section)}<ul>{items}</ul></li>"
    return (f"{heading}<p>Each setting that differs, section by section: what it was in "
            f"{earlier_name} and what it is now, in this run. The Proposals, which each "
            "Report shows, and the day each Decision was made are left out.</p>"
            f"<ul>{sections}</ul>")


def _compared_part_of(run_file: dict[str, object]) -> dict[str, object]:
    """A copy of `run_file` holding only what the differences compare: each section left out
    (NOT_COMPARED_SECTIONS) emptied, and each Decision without the day it was made."""
    compared = copy.deepcopy(run_file)
    for section in NOT_COMPARED_SECTIONS:
        compared[section] = None
    for decision in compared["decisions"].values():
        decision.pop("date", None)
    return compared


# --- The model scores -------------------------------------------------------------------------


def _scores_html(this_run: _ComparedRun, earlier_run: _ComparedRun) -> str:
    """Each Target the two runs share, every model and measure both scored on their
    Validation parts side by side, each with its interval at its run's own level and its n."""
    shown = []
    for target in this_run.targets:
        if target not in earlier_run.targets:
            continue
        artifact_id = artifact_id_of(SCORES_PREFIX, target)
        this_lines = _packet_lines(this_run.folder, artifact_id)
        earlier_lines = _packet_lines(earlier_run.folder, artifact_id)
        if not this_lines or not earlier_lines:
            continue
        items = _score_items(this_run, this_lines, earlier_run, earlier_lines)
        shown.append(page.collapsed(f"{target}: {count_of(len(items), 'score')} of its models "
                                    "on the Validation part, open to read",
                                    f"<ul>{''.join(items)}</ul>"))
    heading = "<h3>Each shared Target's model scores</h3>"
    if not shown:
        return (f"{heading}<p>The two runs share no Target with model scores in both Data "
                "packets.</p>")
    levels = ""
    if this_run.level != earlier_run.level:
        levels = (" An interval at a lower level is narrower around the same estimate, so "
                  "where only one of a score's two intervals holds 0, that may come from the "
                  "levels alone.")
    return (f"{heading}<p>Each model and measure both runs scored, here and "
            f"{earlier_run.where}, each with its interval at its own run's confidence level: "
            f"{level_text(this_run.level)} here, {level_text(earlier_run.level)} "
            f"{earlier_run.where}.{levels}</p>{''.join(shown)}")


def _score_items(this_run: _ComparedRun, this_lines: list[dict[str, str]],
                 earlier_run: _ComparedRun, earlier_lines: list[dict[str, str]]) -> list[str]:
    """A list item for each model, class and measure both runs' scores tables hold and either
    run scored, its score in this run beside its score in the earlier run."""
    earlier_by_model = {(line["model"], line["class"]): line for line in earlier_lines}
    items = []
    for line in this_lines:
        earlier_line = earlier_by_model.get((line["model"], line["class"]))
        if earlier_line is None:
            continue
        model = line["model"]
        if line["class"]:
            model = f"{model}, class {line['class']}"
        for measure in _measures_in(line):
            # A measure the earlier run's table lacks, or neither run could score, has
            # nothing to set beside.
            if measure not in earlier_line or (not line[measure] and not earlier_line[measure]):
                continue
            items.append(f'<li class="numbers">{page.escaped_text(model)}, '
                         f"{measure.replace('_', ' ')}: "
                         f"{_score_text(line, measure, this_run)}; "
                         f"{_score_text(earlier_line, measure, earlier_run)}</li>")
    return items


def _measures_in(line: dict[str, str]) -> list[str]:
    """Each measure a scores table's line holds with its interval: `<measure>`,
    `<measure>_low` and `<measure>_high`."""
    return [name for name in line if f"{name}_low" in line and f"{name}_high" in line]


def _score_text(line: dict[str, str], measure: str, run: _ComparedRun) -> str:
    """A score of the run `run` as a sentence writes it: where it was found, then its
    estimate, its interval at the run's level and its n."""
    return (f"{run.where} {number_text(_number_of(line[measure]))} ({level_text(run.level)} "
            f"interval {number_text(_number_of(line[f'{measure}_low']))} to "
            f"{number_text(_number_of(line[f'{measure}_high']))}, "
            f'<span class="n">n = {number_text(_number_of(line["rows"]))}</span>)')


def _number_of(text: str) -> float:
    """A number a Data packet's CSV file writes, or NaN where it writes none."""
    if not text:
        return math.nan
    return float(text)


def _not_paired_html(this_run: _ComparedRun, earlier_run: _ComparedRun) -> str:
    """The sentence on why the two runs can't be compared row by row, where they read different
    Clean datasets (the earlier run's first) or split their rows with different settings;
    nothing where they read the same rows the same way."""
    earlier_read = _clean_datasets_of(earlier_run.run_file)
    this_read = _clean_datasets_of(this_run.run_file)
    if earlier_read != this_read:
        why = (f"the runs read {page.escaped_text(earlier_read)} and "
               f"{page.escaped_text(this_read)}, so their Validation rows aren't the same rows")
    elif _split_settings_of(earlier_run.run_file) != _split_settings_of(this_run.run_file):
        why = ("the runs split their rows with different settings, so a row may sit in "
               "Validation in one run and not in the other")
    else:
        return ""
    return (f"<p>The runs can't be compared row by row: {why}. Their scores are set side by "
            "side above.</p>")


def _clean_datasets_of(run_file: dict[str, object]) -> str:
    """The Clean datasets the run's Run file names, as a sentence lists them."""
    names = [str(name) for name in run_file["inputs"]["clean_datasets"]]
    if not names:
        return "none"
    return ", ".join(names)


def _split_settings_of(run_file: dict[str, object]) -> dict[str, object]:
    """The run's Split settings, all but its notes, which change no row's part."""
    return {key: value for key, value in run_file["split"].items() if key != "notes"}


# --- The paired difference --------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class PairedModel:
    """One model compared in both runs: its name in the earlier run and in the newer run, and
    each run's predictions of the Target's Validation rows, in the rows' order."""

    earlier: str
    newer: str
    earlier_predicted: np.ndarray
    newer_predicted: np.ndarray


class Unpaired(enum.Enum):
    """Why a Target both runs read on the same Split, or one model of it, isn't compared row by
    row, as its sentence says it after "isn't compared row by row: "."""

    TIME_TO_EVENT = ("a time-to-event Target's models predict shares without the event, and "
                     "no paired measure reads those yet")
    NOT_SAVED = ("one of the two runs saved no model of this Target that can predict its "
                 "Validation rows again")
    OTHER_ROWS = ("the two runs' models read different rows: one run leaves out rows the "
                  "other reads, such as rows missing a Predictor only it reads")
    CHOSEN_NOT_SAVED = ("one of the two was saved in no form that can predict these rows "
                        "again, such as a Bayesian network, whose rows come from its Causal "
                        "graph")
    SAME_PREDICTIONS = ("it predicts each of these rows the same in both runs, so each "
                        "difference would be 0")


@dataclass(frozen=True, kw_only=True)
class PairedTarget:
    """What the run (run.go()) hands over for one Target both runs read on the same Split: each
    Validation row's actual value, Unit and weight, and each compared model's predictions of
    those rows (`models_compared` says which).

    `yes_no` where the Target is yes or no, the actual values 0 or 1 and each prediction a
    row's chance of a yes. `weights` are the rows' weights the models' scores read, such as the
    Split's stratum weights, or None where every row counts once, so each difference is of the
    scores the Report shows. `chosen` names the model each run chose (the earlier run's, then
    the newer run's), which `models` leads with where both runs saved it. `measured_in` is the
    Target's unit, such as "days", where the Run file names one."""

    target: str
    actual: np.ndarray
    units: np.ndarray
    models: list[PairedModel]
    yes_no: bool = False
    weights: np.ndarray | None = None
    chosen: tuple[str, str] | None = None
    measured_in: str | None = None


class PairedLoader(Protocol):
    """What the run (run.go()) hands `compared_with_html` to pair a Target: it has both runs'
    saved models predict the same Validation rows."""

    def __call__(self, earlier_folder: Path, target: str) -> list[PairedTarget] | Unpaired:
        """The PairedTargets of `target` between this run and the earlier run in
        `earlier_folder`, or why it isn't compared row by row."""


def best_model_of(run_folder: Path, target: str, label: str = "") -> str | None:
    """The model the run chose for `target` on its Validation part, or for the class `label`
    of a Target of classes: its best-models table's "overall" line; None where the run's Data
    packet holds no such table."""
    for line in _packet_lines(run_folder, artifact_id_of(BEST_MODELS_PREFIX, target, label)):
        if line["segment"] == "overall":
            return line["best_model"]
    return None


def _paired_html(this_run: _ComparedRun, earlier_run: _ComparedRun,
                 paired_loader: PairedLoader | None) -> str:
    """Each Target the two runs share, paired by the run's `paired_loader`, at this run's level
    and in each Target's unit; nothing where the run hands no loader."""
    if paired_loader is None:
        return ""
    measured_in = target_units_of(this_run.run_file["objective"])
    targets: list[PairedTarget] = []
    unpaired = {}
    for name in this_run.targets:
        if name not in earlier_run.targets:
            continue
        if name in this_run.time_to_event_targets:
            unpaired[name] = Unpaired.TIME_TO_EVENT
            continue
        found = paired_loader(earlier_run.folder, name)
        if isinstance(found, Unpaired):
            unpaired[name] = found
            continue
        targets += [target if target.yes_no
                    else replace(target, measured_in=measured_in.get(name))
                    for target in found]
    if not targets and not unpaired:
        return ""
    return paired_difference_html(targets, level=this_run.level, seed=PAIRED_SEED,
                                  unpaired=unpaired)


def paired_rows_of(earlier_parts: np.ndarray, newer_parts: np.ndarray) -> np.ndarray | None:
    """The positions of the Validation rows the two runs' Splits share, given each row's part
    in each run (`split.TRAINING`, `VALIDATION` or `CONFIRMATION`): None where the Splits
    differ (a row sits in another part, or the runs hold different counts of rows), so the
    runs can't be compared row by row. No Confirmation row is ever among them."""
    if len(earlier_parts) != len(newer_parts) or not np.array_equal(earlier_parts,
                                                                    newer_parts):
        return None
    return np.flatnonzero(earlier_parts == VALIDATION)


def models_compared(earlier: dict[str, tuple[str, ...]], newer: dict[str, tuple[str, ...]], *,
                    earlier_best: str, newer_best: str) -> list[tuple[str, str]]:
    """The models a paired difference compares, each as (its name in the earlier run, in the
    newer run): first the model each run chose, then every model both runs fitted under one
    name on one Predictor list, in the earlier run's order, each pair once, whatever either
    run's settings for it: the Predictors decide what the model is. `earlier` and `newer` map
    each of a run's model names to its Predictor list."""
    compared = [(earlier_best, newer_best)]
    for name, predictors in earlier.items():
        if newer.get(name) == predictors and (name, name) not in compared:
            compared.append((name, name))
    return compared


def paired_differences_of(paired: PairedTarget, *, level: float, seed: int) -> pd.DataFrame:
    """Each compared model's difference in each error measure (`segments.error_measures_of`
    names them, all but NOT_PAIRED_MEASURES), newer less earlier, with its interval at
    confidence `level`: both runs measured on the same Unit resamples, seeded by `seed`, as
    many as `intervals.resamples_of` gives for the level, and weighted by `paired.weights` as
    the models' scores are. Where the two runs' misses rise and fall together, they cancel in
    the difference, so its interval is usually narrower than either run's own. A line per
    model and measure: `earlier`, `newer`, `measure`, `difference`, `low`, `high` and `rows`.

    The models are measured one at a time, so memory stays flat as they grow."""
    lines = []
    for model in paired.models:
        estimates = estimates_with_unit_intervals_of(_paired_statistics_of(paired, model),
                                                     paired.units, seed, level)
        lines.extend({"earlier": model.earlier, "newer": model.newer, "measure": measure,
                      "difference": difference, "low": low, "high": high,
                      "rows": len(paired.actual)}
                     for measure, (difference, low, high) in estimates.items())
    return pd.DataFrame(lines, columns=["earlier", "newer", "measure", "difference", "low",
                                        "high", "rows"])


def _paired_statistics_of(paired: PairedTarget, model: PairedModel
                          ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """Each error measure's difference, newer less earlier, on a batch of Unit resamples'
    counts, both runs measured on the same resamples with the same weights."""
    earlier = error_statistics_of(paired.actual, model.earlier_predicted, paired.units,
                                  yes_no=paired.yes_no, weights=paired.weights)
    newer = error_statistics_of(paired.actual, model.newer_predicted, paired.units,
                                yes_no=paired.yes_no, weights=paired.weights)

    def differences(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        earlier_measured = earlier(unit_counts)
        newer_measured = newer(unit_counts)
        return {measure: newer_measured[measure] - values
                for measure, values in earlier_measured.items()
                if measure not in NOT_PAIRED_MEASURES}

    return differences


def paired_difference_html(paired: list[PairedTarget], *, level: float, seed: int,
                           unpaired: dict[str, Unpaired] | None = None) -> str:
    """The paired difference's part of the section.

    It opens by saying how the differences are measured: on the same rows and weights as the
    scores above, at confidence `level` (this run's), the model each run chose first, then
    the models paired by name and Predictors whatever their settings, the share of large
    misses left out, and that both runs chose on these rows. Then, for each Target of
    `paired`, a list item for each compared model: how much less or more (or about the same)
    the newer run's model misses at the median, then each other measure's difference and
    which sign says what. A model that predicts the same in both runs, and a chosen model one
    run didn't save, get a sentence instead. Last, a sentence for each Target `unpaired`
    names, saying why it isn't compared row by row."""
    if unpaired is None:
        unpaired = {}
    heading = "<h3>The paired difference</h3>"
    unpaired_html = "".join(f"<p>{_not_compared_text(page.escaped_text(target), why)}</p>"
                            for target, why in unpaired.items())
    if not paired:
        return f"{heading}{unpaired_html}"
    target_parts = [_paired_target_html(target, level=level, seed=seed) for target in paired]
    return (f"{heading}<p>Both runs read the same Clean dataset and the same Split, so both "
            "runs' models predicted the same Validation rows. Each model is measured on these "
            "rows as its scores above are, with the same weights, so each difference is the "
            "newer run's score less the earlier run's. Each interval is at this run's "
            f"confidence level, {level_text(level)}, from the same resamples of whole Units "
            "for both runs. For each Target, the first line sets the model each run chose "
            "side by side; each line after it, a model both runs fitted under one name on one "
            "Predictor list, whatever their settings. A model of one name on other Predictors "
            "reads other columns, so it is another model and isn't compared row by row. The "
            "large miss share is left out: each run counts the misses past its own p90 error, "
            f"so the two shares count against different lines. {PAIRED_CAVEAT}</p>"
            f"{''.join(target_parts)}{unpaired_html}")


def _not_compared_text(who: str, why: Unpaired) -> str:
    """The sentence on why `who`, a Target or a model, already escaped, isn't compared row by
    row."""
    return f"{who} isn't compared row by row: {page.escaped_text(why.value)}."


def _paired_target_html(target: PairedTarget, *, level: float, seed: int) -> str:
    """One Target's part: its name, then a list item for each compared model, the model each
    run chose first, or the sentence on why that model or one alike in both runs isn't
    compared."""
    differing = [model for model in target.models
                 if not np.array_equal(model.earlier_predicted, model.newer_predicted)]
    differences = paired_differences_of(replace(target, models=differing), level=level,
                                        seed=seed)
    by_pair = dict(list(differences.groupby(["earlier", "newer"], sort=False)))
    items = []
    for model in target.models:
        pair = (model.earlier, model.newer)
        chosen = pair == target.chosen
        if pair in by_pair:
            items.append(_paired_item_html(by_pair[pair], target.measured_in, level=level,
                                           chosen=chosen))
        else:
            who = _pair_text(*pair)
            if chosen:
                who = f"The model each run chose, {who},"
            items.append(f"<li>{_not_compared_text(who, Unpaired.SAME_PREDICTIONS)}</li>")
    if target.chosen is not None and target.chosen not in [(model.earlier, model.newer)
                                                           for model in target.models]:
        who = f"The model each run chose, {_pair_text(*target.chosen)},"
        items.insert(0, f"<li>{_not_compared_text(who, Unpaired.CHOSEN_NOT_SAVED)}</li>")
    return f"<p>{page.escaped_text(target.target)}:</p><ul>{''.join(items)}</ul>"


def _pair_text(earlier: str, newer: str) -> str:
    """A compared pair as a sentence names it: the one name where both runs use it, else the
    earlier run's then the newer run's, escaped."""
    if earlier == newer:
        return page.escaped_text(newer)
    return (f"the earlier run's {page.escaped_text(earlier)} and the newer run's "
            f"{page.escaped_text(newer)}")


def _paired_item_html(lines: pd.DataFrame, measured_in: str | None, *, level: float,
                      chosen: bool) -> str:
    """A list item for one compared model, opening with the rows' n (and, where `chosen`,
    that it is the model each run chose): the median sentence where the Target is a number,
    in the Target's unit `measured_in` where it has one (else an opening naming both runs'
    models), then each other measure's difference, newer less earlier, at confidence
    `level`, with which sign says what."""
    first = lines.iloc[0]
    lead = "The model each run chose. " if chosen else ""
    opening = (f'{lead}On these Validation rows (<span class="n">n = '
               f"{number_text(first['rows'])}</span>), the newer run's "
               f"{page.escaped_text(first['newer'])}")
    earlier = ("" if first["earlier"] == first["newer"]
               else f"the earlier run's {page.escaped_text(first['earlier'])}")
    interval_by_measure = (lines.set_index("measure")[["difference", "low", "high"]]
                           .to_dict("index"))
    median = interval_by_measure.pop("median_error", None)
    if median is None:
        sentences = [f"{opening} against the earlier run's "
                     f"{page.escaped_text(first['earlier'])}:"]
    else:
        sentences = [f"{opening} misses "
                     f"{_median_words_of(median, measured_in, earlier, level)}."]
    sentences += [_measure_sentence_of(measure, found, measured_in, level)
                  for measure, found in interval_by_measure.items()]
    return f'<li class="numbers">{" ".join(sentences)}</li>'


def _median_words_of(median: dict[str, float], measured_in: str | None, earlier: str,
                     level: float) -> str:
    """A median miss's difference, newer less earlier, and its interval at confidence
    `level`, at one precision, in the words its sentence uses after "misses": "by 0.4 days
    less at the median (95% interval 0.2 to 0.6)", "by 0.4 days more ...", or "about the same
    at the median (newer less earlier 0.01 days, 95% interval -0.1 to 0.2)" where the interval
    holds 0, since no change is shown there. `earlier` names the earlier run's model where it
    differs from the newer one's, and is "" where it doesn't."""
    difference, low, high = median["difference"], median["low"], median["high"]
    unit = _unit_text(measured_in)
    if low <= 0 <= high or difference == 0:
        words, shown = "about the same", (difference, low, high)
    elif difference < 0:
        words, shown = "less", (-difference, -high, -low)
    else:
        words, shown = "more", (difference, low, high)
    estimate, low_text, high_text = texts_at_one_precision(*shown)
    bounds = ("" if math.isnan(low) or math.isnan(high)
              else f"{level_text(level)} interval {low_text} to {high_text}")
    if words == "about the same":
        as_earlier = f" as {earlier}" if earlier else ""
        return (f"about the same at the median{as_earlier} (newer less earlier "
                f"{estimate}{unit}{', ' if bounds else ''}{bounds})")
    interval = f" ({bounds})" if bounds else ""
    than_earlier = f" than {earlier}" if earlier else ""
    return f"by {estimate}{unit} {words} at the median{than_earlier}{interval}"


def _measure_sentence_of(measure: str, found: dict[str, float], measured_in: str | None,
                         level: float) -> str:
    """One measure's difference, newer less earlier, named as the scores above name it, in
    the Target's unit where the measure has one, with its interval at confidence `level` and
    which sign says what."""
    unit = _unit_text(measured_in) if measure in IN_TARGET_UNITS else ""
    estimate, low_text, high_text = texts_at_one_precision(found["difference"], found["low"],
                                                           found["high"])
    interval = ""
    if not (math.isnan(found["low"]) or math.isnan(found["high"])):
        interval = f" ({level_text(level)} interval {low_text} to {high_text})"
    return (f"{measure.replace('_', ' ')}, newer less earlier: {estimate}{unit}{interval}, "
            f"{PAIRED_SIGNS[measure]}.")


def _unit_text(measured_in: str | None) -> str:
    """The Target's unit as it follows a number, " days", or nothing where it has none."""
    return f" {page.escaped_text(measured_in)}" if measured_in else ""


# --- The step times ---------------------------------------------------------------------------


def _step_times_html(this_run: _ComparedRun, earlier_run: _ComparedRun) -> str:
    """Each step's seconds in the two runs' Run summaries, summed over its pieces, by its
    title, in this run's order, then each step only the earlier run ran."""
    this_seconds, this_titles = _step_seconds_of(this_run.folder)
    earlier_seconds, earlier_titles = _step_seconds_of(earlier_run.folder)
    titles = earlier_titles | this_titles
    items = []
    for step in dict.fromkeys([*this_seconds, *earlier_seconds]):
        said = [_seconds_text(seconds.get(step), run)
                for seconds, run in [(this_seconds, this_run), (earlier_seconds, earlier_run)]]
        items.append(f"<li>{page.escaped_text(titles[step])} ({', '.join(said)})</li>")
    return ("<h3>Each step's time</h3><p>Each step's seconds in the two Run summaries, summed "
            "over its pieces, each piece from the latest sitting that ran it. A step kept from "
            "its Checkpoint counts the seconds it took when it ran, not 0. A step's time "
            "varies with how busy the computer was, so it can change with no setting "
            "changed.</p>"
            f"<ul>{''.join(items)}</ul>")


def _seconds_text(seconds: float | None, run: _ComparedRun) -> str:
    """A step's seconds in the run `run`, and where; "not run" there where it ran no piece."""
    if seconds is None:
        return f"not run {run.where}"
    return f"{duration_text(seconds)} {run.where}"


def _step_seconds_of(run_folder: Path) -> tuple[dict[str, float], dict[str, str]]:
    """Each step's seconds in the run's Run summary, summed over its pieces' latest lines
    (`run_summary.latest_piece_lines`), and its title, each by the step's name."""
    seconds: dict[str, float] = {}
    titles = {}
    lines = latest_piece_lines(_packet_lines(run_folder, RUN_SUMMARY_ID), key=packet_line_key)
    for line in lines:
        seconds[line["step"]] = seconds.get(line["step"], 0.0) + float(line["seconds"])
        titles[line["step"]] = line["title"]
    return seconds, titles


def _packet_lines(run_folder: Path, artifact_id: str) -> list[dict[str, str]]:
    """Each line of the table `artifact_id` in the run's Data packet, every value the text
    its CSV file writes; none where the Data packet has no such table."""
    files = packet_files_of(artifact_id, run_folder / PACKET_FOLDER)
    if not files:
        return []
    with files[0].open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
