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
rows.

It reads the two runs' folders only, their Run files and Data packets, never a Clean dataset,
so it takes seconds. It refuses a `compare_with` that isn't a finished run of the same
Workflow in this Study, saying why, and that a run.go() run again keeps its steps from their
Checkpoints, writing only the Report again. A run has finished once its Run summary is in its
Data packet, which the runner writes with its Report.
"""

from __future__ import annotations

import copy
import csv
import math
from dataclasses import dataclass
from pathlib import Path

from . import page
from .artifacts import artifact_id_of, packet_files_of
from .intervals import confidence_of, level_text
from .paths import PACKET_FOLDER, RUN_FILE
from .refusals import refuse
from .run_file import changes_between, read_run_file
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .text import duration_text, number_text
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
        return [str(entry["target"]) for entry in self.run_file["objective"]["targets"]]


def compared_with_html(study_folder: Path, run: str, earlier: str) -> str:
    """The "Compared with <run>" section's body for the run `run` of the Study
    `study_folder`, whose Run file's `compare_with` names `earlier`: the Run files'
    differences, each shared Target's model scores side by side and each step's seconds,
    read from the two runs' Run files and Data packets.

    Refused, with the reason, unless `earlier` is a finished run of the same Workflow in
    this Study, and not `run` itself."""
    this_file, earlier_file = _run_files_of(study_folder, run, earlier)
    earlier_name = page.escaped_text(earlier)
    this_run = _ComparedRun(folder=study_folder / run, run_file=this_file, where="here")
    earlier_run = _ComparedRun(folder=study_folder / earlier, run_file=earlier_file,
                               where=f"in {earlier_name}")
    opening = (f"<p>This run beside {earlier_name}, an earlier run of the same Workflow, read "
               "from the two runs' Run files and Data packets. Each number is said as each "
               "run found it: the two runs may have read, split and chosen on different rows, "
               "so neither is put above the other.</p>")
    return "\n".join([opening, _run_file_html(this_run, earlier_run, earlier_name),
                      _scores_html(this_run, earlier_run),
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
            "over its pieces. A step kept from its Checkpoint counts the seconds it took when "
            "it ran, not 0. A step's time varies with how busy the computer was, so it can "
            f"change with no setting changed.</p><ul>{''.join(items)}</ul>")


def _seconds_text(seconds: float | None, run: _ComparedRun) -> str:
    """A step's seconds in the run `run`, and where; "not run" there where it ran no piece."""
    if seconds is None:
        return f"not run {run.where}"
    return f"{duration_text(seconds)} {run.where}"


def _step_seconds_of(run_folder: Path) -> tuple[dict[str, float], dict[str, str]]:
    """Each step's seconds in the run's Run summary, summed over its pieces, and its title,
    each by the step's name."""
    seconds: dict[str, float] = {}
    titles = {}
    for line in _packet_lines(run_folder, RUN_SUMMARY_ID):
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
