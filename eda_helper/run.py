"""A run of a Workflow, its public methods, and the one runner that writes everything.

A Run's `apply_edit`, `go`, `decide` and `accept_all` are what a Workflow notebook calls, and
its `model` loads one of the run's fitted models afterwards (`predictions.FittedModel`).
The runner calls each step with its `records.StepInputs`, takes its `records.StepResult`, and
writes what it returns; no step writes anything itself.

**What `go` does**, step by step in the Workflow's order (`workflows.py`):

- **Skips a step done before**: one whose Checkpoint was saved under its fingerprint now
  (`step_fingerprints_of`, each fingerprint made from the one before), its result read
  back from the Checkpoint. A step done before is kept even after one that runs again, where
  only that step's `own_reads` changed.
- **Runs a step in pieces**: a step that reads the Objective is called once for
  each Target, with the Objective narrowed to that Target and its declared hypotheses; a step
  that reads the inputs is called once for each Batch folder, as a batch. Each piece is
  checkpointed as it finishes, so a run that stops inside a step carries on at the piece it
  stopped on. A Decision step (◆) is called once, on every Target, as the Run plan must be.
  Clean datasets, Raw data sources and Causal graphs reach a step as whole lists.
- **Takes each piece's result**: it refuses a column added or changed without a complete
  change record (`lineage.check_change_records`), or made from a Proposal no Decision accepts
  yet; writes each Artifact into the Data packet, `packet/` (`artifacts.write_artifact`);
  records the piece's Run summary line (`run_summary.run_summary_row_of`: its sitting, its
  start and end in UTC, its seconds, the memory Python allocated at its peak, its size and
  its stated work), which its Checkpoint keeps too, and each opening of the Confirmation part,
  warning past one; and prints its progress. Each line inside the piece a long step writes
  (`checkpoints.inner_part`) is recorded as it ends and printed as its Progress line
  (`run_summary.progress_line`), so a run that stops keeps them. A sitting is one call of
  `go` that runs steps: a piece kept from its Checkpoint keeps the line of the sitting that
  ran it, and a piece run again in a later sitting adds its lines beside the earlier ones.
- **Adds to the run log**, `packet/run-log.csv` (`run_log`): each Decision made or changed
  since the last `go`, before anything runs, then what each step chose, once it is done.
- **Writes the Study items the step made** once every piece is done (a step writes
  nothing): a column cache (`cache.write_column_cache`), kept when one is already
  written under its name, which says what it is made from; a Clean dataset
  (`clean_dataset.write_clean_dataset`) or a Derived set (`write_derived_set`), each with the
  run's Lineage so far and a copy of its Run file, so the Study's overview traces it to its
  run. Once a Clean dataset is written, the column caches it supersedes (those of the same
  data read under other Decisions) are deleted. Then it **writes the step's Proposals** into
  the Run file, first marking stale each Decision whose Proposal now proposes something
  else, and keeping, marked, each decided Proposal it no longer makes, and saves the step's
  Checkpoint.
- **Stops at a Decision step** until each of its Proposals has a Decision that isn't stale, and
  at a rejected Run plan: no later step runs before. A Decision is held to its
  Proposal's checks (a Refuse is never accepted, a Warn needs a reason), and the Run plan's
  to `run_plan.check_run_plan_decision`, whether `decide`, `accept_all`, an edit or a hand
  wrote it.
- **At the end**, writes the Report from the Workflow's Report function and
  the Artifacts of the Run summary (`table:run-summary`) and of each opening of the
  Confirmation part, which the Report is given under `RUN_RECORD`, with the Run plan's
  warnings for the Test ledger. The Report is given the Analyst notes of the run's
  `notes.md` too (`notes.py`), under `NOTES_SECTION`; then `notes.md`, written by the first
  Report, gains a heading for each section of the Report it has none for, and is copied into
  the Data packet, so the notes travel with it. The run folder's `notes.md` is the one the
  person edits: the packet's copy is written over on each `go`. Where `compare_with` names an
  earlier run, the Report is given a loader of the paired difference too, under
  `PAIRED_SECTION` (`predictions.paired_targets_of`): the two runs' saved models predicting
  the same Validation rows.
  Open `overview.html` in the run's folder
  to browse its Topics. The overview and its links keep opening the preceding Report
  until the new pages and their own Data packet pass verification.
  Every time, it writes the run's Lineage, `lineage.json` in the run's folder, the
  Study's overview, which lists what each run wrote and read, and the run's take-away
  Dashboard.

**The take-away Dashboard**, `dashboard-<run>.html` in the run's folder, is the Toolbox's
Dashboard with the run's inputs embedded, to carry to a computer whose browser runs scripts:
`write_take_away` writes it again each time the Toolbox changes the Run file (the Study's
`new_run`, `decide`, `accept_all`, `apply_edit`, and `go` each time it stops or finishes), so
it matches the Run file unless you edit `run.json` by hand. It carries no data row. An edit
saved from it may hold Causal graphs, which `apply_edit` writes as the Study's next versions.

**Columns.** `StepInputs.columns` holds the columns earlier steps of this `go` made; a step
opens a Clean dataset or Derived set it reads from the Study's folder itself. A step adds or
changes a column by putting it in the `columns` it was given, with its change record. Those
columns live in memory only, so a step done before that made some runs again when a later
step runs.

**Shared with the Study.** `step_fingerprints_of` and `write_overview` (the Study's overview
page) are called by `study.py` too. They are here
so that the Study imports the Run and nothing here imports the Study.
"""

from __future__ import annotations

import copy
import dataclasses
import datetime
import json
import re
import shutil
import tempfile
import time
import tracemalloc
import warnings
import weakref
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

import pandas as pd

from . import page, report_history, report_publish, report_share, run_plan
from .report_exposure import has_historical_report
from .report import NOTES_SECTION, PAIRED_SECTION, RUN_FOLDER_SECTION
from .report_figures import MODEL_CURVE_SECTION
from .report_results import OPENINGS_ID, RUN_RECORD
from .notes import NOTES_FILE, read_notes
from .artifacts import artifact_of, packet_files_of, write_artifact
from .cache import is_column_folder, read_column_index, read_raw_files, write_column_cache
from .checkpoints import (
    fingerprint_of,
    lines_inside,
    piece_lines,
    piece_results,
    retained_evidence,
    saved_result,
    steps_to_run,
    write_checkpoint,
    write_piece_checkpoint,
)
from .clean_dataset import (CLEAN_NAME, raw_files_changed_text, write_clean_dataset,
                            write_derived_set)
from .graph import (GRAPH_VERSION_STEM, CausalGraph, causal_graph_files, causal_graph_text,
                    read_causal_graph, version_number_of, write_causal_graph)
from .graph_menu import (ModelCurveDrawing, datasets_requests_read, model_curve_alternatives,
                         request_problems, run_tables_in)
from .run_log import read_log, record_action
from .run_log.actions import PERSON
from .run_log.log import settled_text, with_answers, with_step_rows, write_log
from .run_log.register import write_register
from .performance_log import write_performance_log
from .run_log.lineage import (
    GOING_AHEAD,
    check_change_records,
    decision_in,
    is_open,
    lineage_json_of,
    run_lineage_of,
    script_hash_of,
    stands,
    write_lineage,
)
from .fit_numbers import numbered_fits
from .paths import (CLEANING_FOLDER, DASHBOARD, OVERVIEW, PACKET_FOLDER, RAW_FOLDER, RUN_FILE,
                    TOOLBOX_FOLDER, next_version_name, toolbox_version)
from .model_cards import card_id_of, model_id_of
from .model_weights import WEIGHT_ENDINGS, has_weights, write_weights
from .predict_script import build_scripts
from .interactions import saved_interaction_of
from .predictions import (MODELS_FOLDER, FittedModel, load_model_file,
                          model_path_of, model_target_folder_of, open_saved_model,
                          paired_targets_of, read_model_hashes, read_model_rows,
                          saved_fit_names, write_model_file, write_model_hashes)
from .records import ArtifactData, ChangeRecord, Decision, GraphRequest, LineageEntry
from .records import Proposal, StepInputs
from .records import CleaningScriptRecord, CleanDatasetToWrite, ColumnCacheToWrite
from .records import DerivedSetToWrite, LedgerEntry, LogRow, ModelToWrite, RunSummaryRow
from .records import StepResult
from .refusals import Refused, refuse
from .run_summary import (WHOLE_PIECE, dataset_sizes_of, inner_row_of, progress_line,
                          run_summary_artifact, run_summary_row_of, sizes_of)
from .run_file import (
    DECISION_KEYS,
    HISTORY_FOLDER,
    INPUT_KEYS,
    MODEL_GRAPH_KIND,
    RUN_PLAN_ID,
    causal_graphs_of_edit,
    changes_between,
    fits_models,
    graph_model_parts,
    replace_step_proposals,
    retained_proposals,
    models_fitted_by,
    read_edit,
    read_run_file,
    runs_of,
    target_name,
    warnings_in_run_file,
    write_run_file,
)
from .steps_explore_confirmation import confirmation as explore_confirmation
from .steps_explore_features import FEATURE_PROPOSAL_PREFIX
from .steps_explore_model_rows import FitCheckpoints
from .steps_explore_models import _model_results_of, models as explore_models
from .steps_explore_run_log import name_weight_files
from .steps_explore_segments import segments_and_leads
from .suite_models import BAYESIAN_NETWORK_ROW, VALIDATION
from .suite_models import FittedModel as ModelFit
from .text import duration_text, number_text
from .understanding import MODEL_CURVE_ROWS, model_curve_of
from .wording import count_of, joined_as_list
from .workflows import WORKFLOWS, Step, Workflow, run_file_sections, workflow_of

# The runner's own record of the run, in its folder: each piece's Run summary line, with its
# step's title, and each opening of the Confirmation part.
RECORD_FILE = "run-record.json"
# The step that opens the Confirmation part, in explore and effects.
CONFIRMATION_STEP = "confirmation"
# The take-away Dashboard's script element holding the run's inputs, and what comes after
# it: the Dashboard's own script, which reads it.
TAKE_AWAY_INPUTS_ID = "run-inputs"
PAGE_SCRIPT_START = "\n<script>\n"
# The answers that let a Proposal's change go ahead.
MEBIBYTE = 2**20

# The inputs of a Run file that a run may have made: the rest are the person's.
MADE_BY_RUNS = ("clean_datasets", "derived_sets", "causal_graphs")
# The overview's own CSS, after the page module's, and what it says above its table.
OVERVIEW_CSS = "td{vertical-align:top}"
OVERVIEW_COLUMNS = ["Run", "Workflow", "Objective", "Targets", "Reads", "Read by"]
OVERVIEW_INTRODUCTION = (
    "Every run of this Study: the question its Objective asks, its Targets, what it reads, "
    "and the runs that read what it made. What a run reads is named by its version: Raw data "
    "in raw/, Cleaning scripts, Clean datasets, Derived sets (columns a run made for later "
    "runs, such as a Period column) and Causal graphs. A Clean dataset or Derived set keeps "
    "a copy of the Run file that made it, so it is traced to its run; anything else is "
    "traced to no run. "
    "The Toolbox writes this page again each time the Study is opened, a run is started or "
    "opened, or a run writes something for later runs, so edit nothing here.")


class Run:
    """One run of a Workflow, with its Run file, Report and Data packet. Get one from a
    Study's `new_run` or `open_run`."""

    # The run's folder in its Study, which the Study sets.
    _folder: Path

    def apply_edit(self, path: str | Path) -> None:
        """Apply an edit you saved from the Dashboard (the file at `path`, such as
        `run.edit.json`) to this run's Run file.

        It first prints what will change, section by section. If the Run file has changed
        since the Dashboard read it, it refuses, naming the run, so no change is lost: make the
        edit again from the Run file as it is now. The Run file as it was before the edit is
        kept in the run's `history/` folder, so no earlier version is lost. An edit saved from
        the run's own Dashboard may hold Causal graphs drawn there: each is written into the
        Study as its next version, such as `causal-graph-3.json`, and the printout says which.
        """
        edit_path = Path(path)
        run_path = self._folder / RUN_FILE
        current = read_run_file(run_path)
        proposed = read_edit(edit_path, run_path)
        _check_new_decisions(current, proposed)
        _sync_interaction_combinations(proposed)
        graphs = _graphs_of_edit(self._folder.parent, causal_graphs_of_edit(edit_path),
                                 edit_path.name)
        changes = changes_between(current, proposed)
        print(_edit_text(edit_path.name, changes, graphs))
        if not (changes or graphs.new):
            return
        for drawn_graph in graphs.new:
            write_causal_graph(drawn_graph, self._folder.parent)
        if changes:
            write_run_file(proposed, run_path)
            applied = (f"Applied. The Run file as it was is kept in "
                       f"{self._folder / HISTORY_FOLDER}. Call run.go() to run with it.")
        else:
            applied = ("Applied. To use a Causal graph in an effects run, name its version "
                       "under Inputs, in Causal graphs (inputs.causal_graphs in run.json).")
        write_take_away(self._folder)
        print(applied)

    def export_topics(self, destination: str | Path) -> Path:
        """Copy published Topics, notes and supporting evidence to a new folder.

        Apply any pending Dashboard selection with run.apply_edit first. Check
        report.export_topics in run.json for a list of Topic keys such as ["eda"].
        Use null only to share every published Topic. This reads the original
        publication even after a rebuild. No step runs. Open the returned overview and
        review the notes and evidence before sharing the whole folder.
        """
        content = read_run_file(self._folder / RUN_FILE)
        return report_share.export_topics(self._folder, Path(destination),
                                          content["report"]["export_topics"])

    def copy_with_notes(self, destination: str | Path) -> Path:
        """Copy the published Report to a new folder, each page with a Notes button.

        A reader writes Reader notes with the button: notes on a page, kept in the reader's
        browser and never in the Report. The copy starts with none. To see notes you wrote
        on the original, save them to a file there and open that file in the copy.

        `destination` is a folder that doesn't exist yet, such as "report-with-notes". A name
        alone makes it in the folder Python works from: in the run's own notebook, the run's
        folder.

        The copy is the whole Report with its Data packet. The published files stay as they
        are, and no step runs. Open the returned overview in a browser and choose Notes at
        the bottom right of any page.

        It copies a Report whose entry page is overview.html, such as one published with
        report.reader_notes set to false. It refuses a run that has only report.html, which an
        earlier version wrote: start a new run to publish a Report it can copy. It also
        refuses a Report with a missing file or a changed page: restore the run's folder from a
        complete copy, or call `go()`, which publishes the Report again.
        """
        return report_share.copy_with_notes(self._folder, Path(destination))

    def snapshot_report(self, name: str) -> Path:
        """Save the latest published Report, including its notes and evidence.

        Use a new name such as "baseline". Open the returned overview in a browser.
        Changes since publication appear only after you publish again with run.go().
        """
        return report_history.snapshot(self._folder, name)

    def rebuild_report(self) -> Path:
        """Make a separate Report from this run's saved results and current notes.

        Open the returned overview in a browser. The original Report stays in place.
        If a step's results are missing or incompatible, this stops without running it.
        """
        content = read_run_file(self._folder / RUN_FILE)
        fingerprints = step_fingerprints_of(self._folder.parent, content)
        results = report_history.saved_results(self._folder, fingerprints)
        with report_history.rebuild_folder(self._folder) as output:
            return _write_report(self._folder, workflow_of(content), content, results, {},
                                 rebuilt=True, output=output)

    def go(self) -> None:
        """Run the Workflow's steps in order, until a Proposal needs your Decision or the
        run is done and its Report written.

        A step already done with the same inputs is skipped, so a run that stopped, or that
        you come back to later, carries on where it left off. It prints each step, and each
        Target (and each Batch folder, where the Run file names some), as it goes. When it
        stops at a Proposal, answer it with `decide` or `accept_all`, then call `go` again.
        With every step done before, as after adding a Graph request to a finished run or a
        note to its notes.md, it runs no step and writes the Report again, saying "Report
        rebuilt; no step ran."

        The first `go` that writes the Report also writes notes.md in the run's folder, for
        your notes on the Report. Open it in Jupyter's text editor or any other, and under each
        `## <id>` line write what you want to say about that section; the next `go` shows it
        there, labelled as the analyst's. A section's id is not the label the Report shows it
        by: each page ends with a list of its sections with no note yet, each by its label
        beside the exact `## <id>` line to copy. A note under a line that names no section of
        the Report doesn't show, and nothing says so. A graph you asked for in the Run file's
        `graphs` is a section of its own, listed with its `## graph:<id>` line, which you add
        at the end of notes.md; a graph the Report draws on its own takes no note of its own.
        Your text shows as you typed it: markdown such as `**bold**` is not rendered. Edit the
        run folder's notes.md, not the copy in its Data packet, which each `go` writes over.
        """
        _go(self._folder)

    def decide(self, proposal_id: str, answer: object, *, reason: str = "") -> None:
        """Give your Decision on one Proposal, by its id, such as "type:order_date".

        `answer` is "accept" or "reject", or, to change the Proposal, the value to use
        instead, such as "date" for a column's type or ["Low", "Medium", "High"] for an
        ordinal's order. `reason` says why, in your own words; it is kept in the Run file
        and shown in the Report. A Proposal that carries a warning needs a reason.

        A fitted interaction accepts only "accept" or "reject". Acceptance saves its
        recipe under `combinations` in the Run file. The next `go()` rebuilds the Predictors
        in the Models step from that recipe.
        """
        run_path = self._folder / RUN_FILE
        content = read_run_file(run_path)
        proposals = {entry["id"]: Proposal(**entry) for entry in content["proposals"]}
        if proposal_id not in proposals:
            refuse(f'No Proposal of this run has the id "{proposal_id}". '
                   f"{_open_ids_text(content)}")
        if answer is None or answer == "change":
            if proposal_id.startswith("interaction:"):
                refuse("Accept or reject the fitted interaction. Write a different combination "
                       "in the Run file to fit it separately.")
            refuse(f'To change {proposal_id}, give the value to use instead as the answer, '
                   f'such as run.decide("{proposal_id}", "date") for a column\'s type.')
        word = "change"
        new_value = answer
        if answer in ("accept", "reject"):
            word = answer
            new_value = None
        decision = Decision(proposal_id=proposal_id, answer=word, reason=reason,
                            date=datetime.date.today().isoformat(), new_value=new_value)
        _check_decision(proposals[proposal_id], decision)
        content["decisions"][proposal_id] = _decision_json(decision)
        _sync_interaction_combinations(content)
        write_run_file(content, run_path)
        write_take_away(self._folder)
        print(f"Decided {proposal_id}: {word}. {_open_ids_text(content)}")

    def accept_all(self) -> None:
        """Accept, at once, every open Proposal that needs no reason, for a first pass.

        Each Decision is marked "accepted in bulk", and the Report says how many there were.
        A Proposal that fails its own check is skipped and stays open for your Decision: one
        that carries a warning, such as a Split that misses its balance rule, needs `decide`
        with your reason. One that carries a refusal can't be accepted while it does: change
        what it names in the Run file, and the next `go` proposes it again; or reject it with
        `decide`. The Run plan,
        the list of what an explore, effects or periods run will make by Target and Grouping
        column, is refused this way when it gives a column a role it can't take, such as an
        identifier as a Grouping column.
        """
        run_path = self._folder / RUN_FILE
        content = read_run_file(run_path)
        today = datetime.date.today().isoformat()
        accepted = []
        left = []
        for entry in content["proposals"]:
            proposal = Proposal(**entry)
            if not is_open(decision_in(content["decisions"], proposal.id)):
                continue
            decision = Decision(proposal_id=proposal.id, answer="accept", reason="",
                                date=today, made_in_bulk=True)
            # The Proposal's own checks decide what is left: a Refuse, or a Warn, which
            # needs a reason.
            try:
                _check_decision(proposal, decision)
            except Refused:
                left.append(proposal)
                continue
            content["decisions"][proposal.id] = _decision_json(decision)
            accepted.append(proposal)
        _sync_interaction_combinations(content)
        write_run_file(content, run_path)
        write_take_away(self._folder)
        print(_accepted_in_bulk_text(accepted, left))

    def model(self, target: str, model: str, predictors: str = "full") -> FittedModel:
        """Load one of the models this run saved, after the run, to read its Model card or to
        predict on new data.

        `target` is the Target the model predicts, such as "delivery_days". `model` is the
        model's name, such as "ols", as the Statistics guide's Model library page lists it.
        `predictors` names the fit's Predictor set (the card's `predictor_set`). For most
        models, "full" uses every Predictor offered and "pruned" uses those your pruning
        Decisions kept. For `bayesian_network`, use "full" to load the Target's regression
        on the columns of the Nodes with arrows into its Node. The Leaderboard's "ols (full)"
        is `model="ols"`, `predictors="full"`. A search's candidate, such as the
        Leaderboard's "ols (searched 1)", can't be opened here: its Model card in the Report
        says what it was fitted with. If a Model card says why the Toolbox refused to score
        a fit on Validation, the run didn't save that fit for `run.model()` to open.

        It loads the model the run saved in its `models/` folder, when the file is the same as
        the run left it and the installed libraries can read it. If they can't read it, it
        fits the model again at the choices the run made, never searching again: from its
        Model card and the run's Clean dataset (a `bayesian_network` from the run's settings,
        Clean dataset and seed). It prints which it did. A saved file changed since the run
        is refused, saying so, and is never fitted again in its place.

        The saved file of a kNN or baseline model holds Training rows, so the run's `models/`
        folder is kept out of its Data packet: leave it out of whatever you share too.
        A saved model can run code when loaded. Open models only from runs you trust.

        It returns a fitted model whose `card` is its Model card. Print the fitted model to
        read its card in plain words.
        """
        return open_saved_model(self._folder, target, model, predictors)

    def build_scripts(self, model: str) -> list[Path]:
        """Build a model's scripts again from their recipes, such as after you changed or
        deleted one.

        `model` is the model's number in the run, such as "7", or its identifier, such as
        "late-logit-full": the Target late, the model logit and the full Predictor set. Its
        Model card in the Report gives both.
        For a run of effects, experiment, forecast, periods or describe, it is a script's name
        without `.py`, such as "effects-delivery_days" or "forecast".

        A recipe is the list of a script's steps, a `.json` file in the run's Data packet. This
        reads the recipes and nothing else, so it works without the Study's data or the saved
        models. Running a script can still need them, as the script's opening says. It
        writes over each script and the functions file beside it, so copy a script you edited to
        another name first.

        It returns the scripts' paths: the Replay script, which makes the model and its scores
        again, then the one that predicts new rows, where the model has one. No script is run:
        the Data packet's README.md says how to run each. It refuses a name with no recipe, and
        says which names have one. Where it can't build one of the scripts, it builds the other,
        then stops with an error that says why and which it built. The script it couldn't build
        stays as it was.
        """
        return build_scripts(self._folder, model)


# --- go ---------------------------------------------------------------------------------------


def _go(run_folder: Path) -> None:
    """Run the Workflow of the run in `run_folder`, as `Run.go` says."""
    run_path = run_folder / RUN_FILE
    content = read_run_file(run_path)
    workflow = workflow_of(content)
    report_path = run_folder / OVERVIEW
    if has_historical_report(run_folder):
        refuse("This run has a historical report.html. Use run.rebuild_report() for a "
               "separate Report or start a new run to repeat the analysis.")
    retired = _retire_model_proposals(content)
    if _sync_interaction_combinations(content) or retired:
        write_run_file(content, run_path)
    # A warning never stops the run: it is said first, and the run goes on as written.
    for warning in warnings_in_run_file(content):
        print(f"Warning: {warning}")
    _check_graph_requests(run_folder.parent, content)
    fingerprints = step_fingerprints_of(run_folder.parent, content)
    anything_to_run = len(steps_to_run(run_folder, list(fingerprints), fingerprints)) > 0
    sitting = _sitting_of(_read_record(run_folder / RECORD_FILE))
    columns: dict[str, pd.Series] = {}
    results: dict[str, StepResult] = {}
    stopped = ran_a_step = False
    _log_answers(run_folder, content)
    for number, step in enumerate(workflow.steps, start=1):
        name = step.function.__name__
        label = f"Step {number} of {len(workflow.steps)}: {step.title}"
        saved = saved_result(run_folder, name, fingerprints[name])
        if saved is not None and not (anything_to_run and len(saved.change_records) > 0):
            print(f"{label}: done before, kept from its Checkpoint.")
            results[name] = saved
        else:
            print(label)
            if saved is not None:
                print("  It runs again, to make the columns it made before: a run keeps "
                      "those in memory only.")
            results[name] = _run_step(run_folder, workflow, step, fingerprints[name],
                                      content, columns, results, sitting)
            ran_a_step = True
            content = read_run_file(run_path)
            fingerprints = step_fingerprints_of(run_folder.parent, content)
        _log_step(run_folder, name, results, content)
        if step.decision and _is_waiting_at(label, results[name], content, run_folder):
            stopped = True
            break
    _write_run_lineage(run_folder, workflow, results, content)
    if not stopped:
        _write_report(run_folder, workflow, content, results, columns, rebuilt=not ran_a_step)
    elif report_path.is_file():
        print(f"The Report at {report_path} is from an earlier run.go() that ran to the end; "
              "it is written again when this run does.")
    write_overview(run_folder.parent)
    write_take_away(run_folder)


def _run_step(run_folder: Path, workflow: Workflow, step: Step, fingerprint: str,
              content: dict[str, object], columns: dict[str, pd.Series],
              earlier: dict[str, StepResult], sitting: int) -> StepResult:
    """Run `step` of `workflow` piece by piece in this `sitting`, each piece it saved before
    under its `fingerprint` now kept with its own sitting's Run summary line, then write the
    Study items it made, write its Proposals into the Run file and save its Checkpoint with
    every piece's line; return its whole result. `columns` gains the columns it makes."""
    name = step.function.__name__
    saved_pieces = piece_results(run_folder, name, fingerprint)
    saved_lines = piece_lines(run_folder, name, fingerprint)
    datasets = dataset_sizes_of(content, run_folder.parent)
    results = []
    lines = []
    for piece, piece_content in _pieces_of(step, content):
        saved = saved_pieces.get(piece)
        if saved is not None and len(saved.change_records) == 0:
            print(f"  {_piece_text(piece)}: done before, kept from its Checkpoint.")
            results.append(saved)
            lines.append(saved_lines[piece])
            continue
        sections = step.sections_of(piece_content)
        inputs = StepInputs(columns=dict(columns), run_file=sections, earlier=dict(earlier),
                            study_folder=run_folder.parent)
        start = datetime.datetime.now(datetime.UTC)
        sizes = sizes_of(piece_content, datasets)
        write_inner = partial(_record_inner_line, run_folder, step, sitting,
                              (int(sizes.get("n", 0)), int(sizes.get("c", 0))))
        with lines_inside(write_inner):
            result, seconds, peak = _take_piece_result(run_folder, step, inputs, content)
        line = run_summary_row_of(
            workflow=workflow.name, step=name, piece=_piece_text(piece), sitting=sitting,
            start=start, seconds=round(seconds, 3), memory_peak_mib=round(peak, 1),
            sizes=sizes | result.sizes)
        _record_piece(run_folder, step, line)
        columns.update(inputs.columns)
        # A Checkpoint keeps no linked columns, so a run stopped before they are written has to
        # read them again.
        if not any(isinstance(item, DerivedSetToWrite) and item.linked_columns
                   for item in result.study_items):
            write_piece_checkpoint(run_folder, name, fingerprint, piece, result, line=line)
        results.append(result)
        lines.append(line)
    merged = _merged(results)
    if name == "models":
        _keep_models_of_targets(run_folder, content)
    _write_study_items(run_folder, workflow, {**earlier, name: merged}, content, columns)
    merged = dataclasses.replace(
        merged, proposals=_write_proposals(run_folder / RUN_FILE, name, merged.proposals))
    write_checkpoint(run_folder, name, fingerprint, merged, lines=lines,
                     sections=step.sections_of(content))
    return merged


def _merged(results: list[StepResult]) -> StepResult:
    """A step's result, from those of its pieces. A piece saved before the run log leaves the
    step, and so the run, without one."""
    merged = StepResult()
    for result in results:
        run_plan.add_result(merged, result)
    if any(result.log_rows is None for result in results):
        return dataclasses.replace(merged, log_rows=None)
    return merged


def _log_opening(result: StepResult, targets: list[str]) -> None:
    """Put a row that the Confirmation part was opened for each of `targets` before the log rows
    of `result`, a piece of the step that opens it."""
    opened: list[LogRow] = []
    for target in targets:
        record_action(opened, "confirmation_opened", target=target,
                      reason="What was found on the other parts is checked on this one.")
    result.log_rows[:0] = opened


def _log_step(run_folder: Path, step_name: str, results: dict[str, StepResult],
              content: dict[str, object]) -> None:
    """Add to the run log what the step `step_name` chose, now it is done, and any answer to its
    Proposals the Run file `content` holds. A run with a step saved before the run log has none:
    a log that began part way would leave out what came before."""
    if any(result.log_rows is None for result in results.values()):
        return
    result = results[step_name]
    packet = run_folder / PACKET_FOLDER
    targets = _target_names_of(content)
    proposals = [Proposal(**entry) for entry in content["proposals"]
                 if entry["step"] == step_name]
    earlier_rows = read_log(packet)
    made = [*result.log_rows, *_rows_of_changes(result, content)]
    rows = with_step_rows([] if earlier_rows is None else earlier_rows, step_name, made,
                          proposals, targets)
    rows = with_answers(rows, proposals, content["decisions"], targets)
    write_log(packet, rows)
    write_register(packet, rows, run_folder.name)
    write_performance_log(packet, rows, run_folder.name)


def _rows_of_changes(result: StepResult, content: dict[str, object]) -> list[LogRow]:
    """A run log row for each Cleaning script a step ran and each column it added or changed,
    as the Run file `content` names the script or answers the Proposal."""
    rows: list[LogRow] = []
    for script in result.cleaning_scripts:
        record_action(rows, "cleaning_script_run", by=PERSON,
                      parameters={"script": script.file_name, "sha256": script.script_hash,
                                  "source": script.raw_source, "rows_in": script.rows_in,
                                  "rows_out": script.rows_out,
                                  "columns_added": script.columns_added,
                                  "columns_removed": script.columns_removed,
                                  "columns_changed": script.columns_changed},
                      reason="The Run file names this Cleaning script.")
    for record in result.change_records:
        parameters = {"sources": record.raw_columns, "proposal": record.proposal_id}
        if record.kind:
            parameters |= {"kind": record.kind, "settings": record.settings}
        settled = settled_text(decision_in(content["decisions"], record.proposal_id))
        record_action(rows, "column_changed", by=PERSON, column=record.column,
                      evidence=record.artifact_id, parameters=parameters,
                      reason=f"{record.reason} {settled}")
    return rows


def _log_answers(run_folder: Path, content: dict[str, object]) -> None:
    """Add to the run log, where the run has one, each Decision made or changed since the last
    `go`, before what it changes runs."""
    packet = run_folder / PACKET_FOLDER
    rows = read_log(packet)
    if rows is not None:
        proposals = [Proposal(**entry) for entry in content["proposals"]]
        write_log(packet, with_answers(rows, proposals, content["decisions"],
                                       _target_names_of(content)))


def _target_names_of(content: dict[str, object]) -> list[str]:
    """The name of each Target in the Run file `content`."""
    objective = content.get("objective", {})
    return [target_name(entry["target"]) for entry in objective.get("targets", [])]


def _take_piece_result(run_folder: Path, step: Step, inputs: StepInputs,
                       content: dict[str, object]) -> tuple[StepResult, float, float]:
    """Call `step` on one piece's `inputs` and take its result. Explore's models step writes
    each Target's model files and index during the call, and keeps each fit under its design
    (`_fit_and_write_models`). Check change records and Decisions
    before writing Artifacts or other Workflows' model files. Return the result, seconds and
    peak MiB from `_measured_call`."""
    name = step.function.__name__
    columns_before = dict(inputs.columns)
    run_piece = partial(step.function, inputs)
    if step.function is explore_models:
        run_piece = partial(_fit_and_write_models, run_folder, inputs)
    elif step.function in (segments_and_leads, explore_confirmation):
        files = _FitFiles(study_folder=inputs.study_folder, run_folder=run_folder)
        saved = FitCheckpoints(run_folder=run_folder, load=files.load)
        run_piece = partial(step.function, inputs, saved=saved)
    result, seconds, peak = _measured_call(run_piece)
    check_change_records(name, columns_before, inputs.columns, result.change_records)
    for record in result.change_records:
        _check_accepted(step, record, content)
    if name == "models" and step.function is not explore_models:
        _write_step_models(run_folder, result, _model_folders_of(inputs.run_file))
    # Models runs in one piece. Recover only the dedicated feature checks before
    # its piece Checkpoint replaces the finished one. Shared tables describe this pass.
    if name == "models" and step.decision:
        targets = {target_name(item["target"]) for item in content["objective"]["targets"]}
        kept = [item for item in retained_proposals(content, name, result.proposals)
                if item.id.startswith(FEATURE_PROPOSAL_PREFIX)
                and item.id.split(":", 2)[1] in targets]
        if kept:
            result.artifacts.extend(retained_evidence(run_folder, name, kept, result.artifacts))
    if name == CONFIRMATION_STEP:
        _log_opening(result, _target_names_of(inputs.run_file))
    for artifact in result.artifacts:
        write_artifact(artifact, run_folder / PACKET_FOLDER)
    return result, seconds, peak


def _fit_and_write_models(run_folder: Path, inputs: StepInputs) -> StepResult:
    """Save one branch's fit files at a time before gathering the all-Target Decision. Each
    fit is kept under its design in the run's Checkpoints, a plain fit's file written as it
    is made (`_FitFiles`), so the pass after the Decision, or a sitting after a stop, reads
    it back (D13). A branch of these Targets that this pass didn't search keeps no model."""
    result = StepResult()
    written: set[Path] = set()
    files = _FitFiles(study_folder=inputs.study_folder, run_folder=run_folder)
    saved = FitCheckpoints(run_folder=run_folder, save=files.save, load=files.load)
    with numbered_fits(run_folder):
        for target, found in _model_results_of(inputs, saved):
            # One branch's models at a time: the Target's first, then each category's.
            folders = {model_path_of(target, "", "", 0, item.branch).parent
                       for item in found.study_items if isinstance(item, ModelToWrite)}
            _write_step_models(run_folder, found, folders, files.on_disk)
            written |= folders
            files.on_disk.clear()
            run_plan.add_result(result, found)
            del found
    saved_in = {Path(path).parent for path in read_model_hashes(run_folder)}
    of_these_targets = _branch_folders_among(saved_in, _model_folders_of(inputs.run_file))
    not_searched = of_these_targets - written
    _keep_models_in(run_folder, saved_in - not_searched)
    return result


@dataclass(frozen=True, kw_only=True)
class _FileOfFit:
    """A model file that holds a fit already: a weak reference to the fit, so the fit
    the step's end hands over is told apart from another on the same path, and the file's
    hash."""

    fit: weakref.ReferenceType[ModelFit]
    sha256: str

    def holds(self, fit: ModelFit) -> bool:
        """Whether this file holds `fit` itself."""
        return self.fit() is fit


@dataclass(frozen=True, kw_only=True)
class _FitFiles:
    """The files of explore's models step: each fit written to
    its place under the run's `models/` folder (`save`), and read back from
    there while it holds the bytes of the hash recorded (`load`). `on_disk` holds each file
    one Target's fits wrote or read back, by its path under `models/`, so the step's end
    writes no fit twice (`_write_step_models`)."""

    study_folder: Path
    run_folder: Path
    on_disk: dict[str, _FileOfFit] = field(default_factory=dict)

    def save(self, target: str, fit: ModelFit, *, branch: str = "") -> str:
        """Write `target`'s `fit`, of the `branch` with this label, to its file and give the
        file's hash."""
        relative = model_path_of(target, fit.row, fit.predictor_set, fit.number, branch)
        sha256 = write_model_file(_model_file_path(self.run_folder, relative), fit)
        self._hold(relative, fit, sha256)
        return sha256

    def load(self, target: str, row: str, predictor_set: str, sha256: str,
             number: int | None, *, branch: str = "") -> ModelFit | None:
        """`target`'s fit of `row` on `predictor_set`, its `number` in the run, of the `branch`
        with this label, from its file, or None where the file is gone, holds another fit
        since, or can't be read."""
        relative = model_path_of(target, row, predictor_set, number, branch)
        try:
            fit = load_model_file(self.study_folder,
                                  _model_file_path(self.run_folder, relative), sha256)
        except (OSError, Refused):
            return None
        if (not isinstance(fit, ModelFit) or fit.row != row
                or fit.predictor_set != predictor_set):
            return None
        fit = dataclasses.replace(fit, number=number)
        self._hold(relative, fit, sha256)
        return fit

    def _hold(self, relative: Path, fit: ModelFit, sha256: str) -> None:
        """Note that the file at `relative` under `models/` holds `fit`, of hash `sha256`."""
        self.on_disk[relative.as_posix()] = _FileOfFit(fit=weakref.ref(fit), sha256=sha256)


def _write_step_models(run_folder: Path, result: StepResult, replaced: set[Path],
                       on_disk: dict[str, _FileOfFit] | None = None) -> None:
    """Save a piece's model files one at a time and put each hash on its Model card; a fit
    whose file `on_disk` holds, written or read back already (`_FitFiles`), keeps that file.

    Write the index before checkpointing the piece, so a resumed models step can keep
    the files and cards of each piece it already finished.
    """
    if on_disk is None:
        on_disk = {}
    hashes = read_model_hashes(run_folder)
    kept = {path: sha256 for path, sha256 in hashes.items()
            if Path(path).parent not in replaced}
    other_items = []
    result.study_items.reverse()
    while result.study_items:
        item = result.study_items.pop()
        if isinstance(item, ModelToWrite):
            _write_step_model(run_folder, item, result, kept, on_disk)
        else:
            other_items.append(item)
        del item
    result.study_items.extend(other_items)
    if kept != hashes:
        write_model_hashes(run_folder, kept)
        _remove_unlisted_model_files(run_folder, set(hashes) - set(kept))


def _write_step_model(run_folder: Path, item: ModelToWrite, result: StepResult,
                      hashes: dict[str, str],
                      on_disk: dict[str, _FileOfFit]) -> None:
    """Write one model file, unless `on_disk` holds this fit's file already, and its weights
    beside it. Record the file's hash on the Model card and in the index, the weights' hashes
    on the card, and their paths in the model's log rows."""
    fit = item.fit
    if not isinstance(fit, ModelFit):
        raise ValueError("The models step handed the runner a value other than a fitted model.")
    relative = model_path_of(item.target, fit.row, fit.predictor_set, fit.number, item.branch)
    path = _model_file_path(run_folder, relative)
    file = on_disk.get(relative.as_posix())
    if file is not None and file.holds(fit):
        sha256 = file.sha256
    else:
        sha256 = write_model_file(path, fit)
    hashes[relative.as_posix()] = sha256
    weight_files = {}
    if has_weights(fit.row):
        weight_files = write_weights(path, fit, item.rows)
        name_weight_files(result.log_rows, model_id_of(item.target, fit.name, item.branch),
                          [(Path(MODELS_FOLDER) / relative.with_name(name)).as_posix()
                           for name in weight_files])
    card = artifact_of(result, card_id_of(item.target, fit.name, item.branch),
                       missing_ok=True)
    if card is not None:
        card.data["sha256"] = sha256
        card.data["weight_files"] = weight_files


def _model_file_path(run_folder: Path, relative: Path) -> Path:
    """The model file at `relative` under the run's `models/` folder, refused where the
    folder leads outside the run."""
    path = run_folder.resolve() / MODELS_FOLDER / relative
    if path.resolve() != path:
        refuse("The models folder must be inside this run. Move it back before saving.")
    return path


def _model_folders_of(run_file: dict[str, object]) -> set[Path]:
    """The folders under `models/` of the Targets named in the Run file."""
    targets = run_file["objective"]["targets"]
    return {model_target_folder_of(target_name(target["target"])) for target in targets}


def _keep_models_of_targets(run_folder: Path, content: dict[str, object]) -> None:
    """Keep the model index limited to this run's current Targets, every branch of each."""
    targets = _model_folders_of(content)
    saved_in = {Path(path).parent for path in read_model_hashes(run_folder)}
    _keep_models_in(run_folder, _branch_folders_among(saved_in, targets))


def _branch_folders_among(folders: set[Path], targets: set[Path]) -> set[Path]:
    """Those of `folders`, each under `models/`, that hold a branch of one of the `targets`: the
    Target's own folder, for its first branch, or one inside it."""
    return {folder for folder in folders if targets & {folder, folder.parent}}


def _keep_models_in(run_folder: Path, folders: set[Path]) -> None:
    """Keep only the models of the index that are in `folders`, each under `models/`."""
    old = read_model_hashes(run_folder)
    kept = {path: sha256 for path, sha256 in old.items() if Path(path).parent in folders}
    if kept != old:
        write_model_hashes(run_folder, kept)
        _remove_unlisted_model_files(run_folder, set(old) - set(kept))


def _remove_unlisted_model_files(run_folder: Path, dropped: set[str]) -> None:
    """Delete the model files of `dropped`, paths the index no longer lists, and the weights
    beside each, so the models folder holds exactly the index's models: a rerun's models may be
    named differently from the ones they replace. Leave any path outside the models folder
    alone."""
    models = (run_folder / MODELS_FOLDER).resolve()
    for relative in dropped:
        path = (models / relative).resolve()
        if path.is_relative_to(models):
            for file in (path, *(path.with_suffix(ending) for ending in WEIGHT_ENDINGS)):
                file.unlink(missing_ok=True)


def _record_piece(run_folder: Path, step: Step, line: RunSummaryRow) -> None:
    """Record one piece of `step` in the runner's record: its Run summary `line`, after every
    line before it, an earlier sitting's of the same piece among them, with the step's title;
    and an opening of the Confirmation part, warning past one. Print that it is done."""
    record = _with_line(run_folder, step, line)
    if line.step == CONFIRMATION_STEP:
        record["confirmation_openings"].append(
            {"step": line.step, "piece": line.piece,
             "date": datetime.date.today().isoformat()})
    _write_json(run_folder / RECORD_FILE, record)
    print(f"  {line.piece}: done in {duration_text(line.seconds, None)} s, Python's memory "
          f"peak {number_text(round(line.memory_peak_mib))} MiB (columns read from their files "
          "not counted).")
    if line.step == CONFIRMATION_STEP:
        _warn_past_one_opening(record, line.piece)


def _record_inner_line(run_folder: Path, step: Step, sitting: int, size: tuple[int, int],
                       piece: str, start: datetime.datetime, seconds: float) -> None:
    """Record the line inside the running piece of `step` named `piece`, which started at
    `start` and took `seconds` in this `sitting`, its piece's rows by columns `size` and
    Python's memory peak in the piece so far, as it ends; print its Progress line."""
    peak = tracemalloc.get_traced_memory()[1] / MEBIBYTE if tracemalloc.is_tracing() else 0.0
    line = inner_row_of(step=step.function.__name__, piece=piece, sitting=sitting,
                        start=start, seconds=round(seconds, 3),
                        memory_peak_mib=round(peak, 1), rows=size[0], columns=size[1])
    _write_json(run_folder / RECORD_FILE, _with_line(run_folder, step, line))
    print(f"  {progress_line(line)}")


def _with_line(run_folder: Path, step: Step, line: RunSummaryRow
               ) -> dict[str, list[dict[str, object]]]:
    """The runner's record of the run in `run_folder` with `line` of `step` added at its end,
    with the step's title."""
    record = _read_record(run_folder / RECORD_FILE)
    record["step_times"].append({**dataclasses.asdict(line), "title": step.title})
    return record


def _sitting_of(record: dict[str, list[dict[str, object]]]) -> int:
    """The sitting a call of `go()` is, from the runner's `record`: one after the latest
    sitting that ran a piece, so a call that runs no piece takes no number."""
    return max([line["sitting"] for line in record["step_times"]], default=0) + 1


def _measured_call(call: Callable[[], StepResult]) -> tuple[StepResult, float, float]:
    """The piece's result, its seconds and its peak Python allocations in MiB."""
    was_tracing = tracemalloc.is_tracing()
    if was_tracing:
        tracemalloc.reset_peak()
    else:
        tracemalloc.start()
    started = time.perf_counter()
    try:
        result = call()
        seconds = time.perf_counter() - started
        peak = tracemalloc.get_traced_memory()[1] / MEBIBYTE
    finally:
        if not was_tracing:
            tracemalloc.stop()
    return result, seconds, peak


def _pieces_of(step: Step, content: dict[str, object]
               ) -> list[tuple[tuple[str, ...], dict[str, object]]]:
    """Each piece `step` is called on, by its name, with the Run file narrowed to it: one per
    Target when it reads the Target list, times one per Batch folder when it reads the inputs.
    A Decision step, or a list that is empty, makes one piece of everything. A step can
    read the whole Objective together by setting `per_target=False`."""
    pieces = [((), content)]
    if step.decision:
        return pieces
    if step.per_target and ("objective" in step.reads or "objective.targets" in step.reads):
        by_target = []
        for piece, piece_content in pieces:
            for target in piece_content["objective"]["targets"]:
                by_target.append(((*piece, target_name(target["target"])),
                                  _with_target(piece_content, target)))
        if by_target:
            pieces = by_target
    if "inputs" in step.reads:
        by_folder = []
        for piece, piece_content in pieces:
            for folder in piece_content["inputs"]["batch_folders"]:
                narrowed = copy.deepcopy(piece_content)
                narrowed["inputs"]["batch_folders"] = [folder]
                by_folder.append(((*piece, folder), narrowed))
        if by_folder:
            pieces = by_folder
    return pieces


def _with_target(content: dict[str, object], target: dict[str, object]) -> dict[str, object]:
    """A copy of the Run file `content` whose Objective names `target` alone, with its own
    declared hypotheses."""
    narrowed = copy.deepcopy(content)
    objective = narrowed["objective"]
    objective["targets"] = [copy.deepcopy(target)]
    objective["hypotheses"] = [hypothesis for hypothesis in objective["hypotheses"]
                               if hypothesis["target"] == target["target"]]
    return narrowed


def _piece_text(piece: tuple[str, ...]) -> str:
    """A piece's name as the progress and the run times say it: its Targets and Split
    folders, or "all" for a piece of everything."""
    if not piece:
        return WHOLE_PIECE
    return ", ".join(piece)


def _retire_model_proposals(content: dict[str, object]) -> bool:
    """Keep decided full Explore Proposals as history when switching to EDA."""
    if content["workflow"] != "explore" or fits_models(content):
        return False
    retired = {item["step"] for item in content["proposals"]
               if item["step"] in ("models", "collinearity_and_pruning")
               and not item["no_longer_made"]}
    for step in sorted(retired):
        replace_step_proposals(content, step, [])
    return bool(retired)


def _write_proposals(run_path: Path, step_name: str,
                     proposals: list[Proposal]) -> list[Proposal]:
    """Put `proposals`, the Proposals the step `step_name` made, in the Run file in place of
    the ones it made before (`run_file.replace_step_proposals`), and return the step's
    Proposals as they now stand, each decided one it no longer makes kept and marked."""
    for proposal in proposals:
        if proposal.step != step_name:
            raise ValueError(f"The step {step_name} made the Proposal {proposal.id} with "
                             f"step {proposal.step!r}; a Proposal names the step that made it.")
    content = read_run_file(run_path)
    standing = replace_step_proposals(content, step_name, proposals)
    eda_explore = content["workflow"] == "explore" and not fits_models(content)
    if eda_explore and step_name == "collinearity_and_pruning":
        standing = proposals
    _sync_interaction_combinations(content)
    write_run_file(content, run_path)
    return standing


def _sync_interaction_combinations(content: dict[str, object]) -> bool:
    """Save accepted interactions and withdraw entries whose Decisions were reopened."""
    previous = content["combinations"]
    decisions = content["decisions"]
    combinations = []
    for item in previous:
        origin = item.get("parameters", {}).get("decision_id")
        decision = decision_in(decisions, origin)
        if decision is None or stands(decision, ("accept",)):
            combinations.append(item)
    saved = {item.get("parameters", {}).get("decision_id") for item in combinations}
    names = {item["name"] for item in combinations}
    for proposal in content["proposals"]:
        origin = proposal["id"]
        if not origin.startswith("interaction:") or origin in saved:
            continue
        if not stands(decision_in(decisions, origin), ("accept",)):
            continue
        item = saved_interaction_of(proposal)
        if item["name"] in names:
            refuse(f"A combination already uses {item['name']!r}. Rename that entry before "
                   "accepting the interaction.")
        combinations.append(item)
        names.add(item["name"])
    content["combinations"] = combinations
    return combinations != previous


def _check_accepted(step: Step, record: ChangeRecord, content: dict[str, object]) -> None:
    """Refuse the column of `record` unless a Decision that isn't stale accepted (or
    changed) the Proposal it was made from."""
    decision = decision_in(content["decisions"], record.proposal_id)
    if decision is None:
        state = "has no Decision yet"
    elif decision.stale:
        state = "has a stale Decision, asked again since the Proposal changed"
    elif decision.answer not in GOING_AHEAD:
        state = "was rejected"
    else:
        return
    refuse(f'The step "{step.title}" made the column {record.column} from the Proposal '
           f"{record.proposal_id}, which {state}, so the data would change before you "
           "decided. If you mean to accept it, decide it with "
           f'run.decide("{record.proposal_id}", "accept") and call run.go() again. If you '
           "rejected it, the step should not have made the column: that is a fault in the "
           "step, not in what you did.")


# --- Stopping at a Decision -------------------------------------------------------------------


def _is_waiting_at(label: str, result: StepResult, content: dict[str, object],
                   run_folder: Path) -> bool:
    """Whether the run waits at the Decision step `label` names, whose result is `result`:
    while one of its Proposals has no Decision, or a stale one, and at a rejected Run plan.
    It prints why. A Decision on one of them that its Proposal's checks don't allow (written
    by hand, say) is refused."""
    open_proposals = []
    for proposal in result.proposals:
        decision = decision_in(content["decisions"], proposal.id)
        if is_open(decision):
            open_proposals.append(proposal)
        else:
            _check_decision(proposal, decision)
    if open_proposals:
        print(_open_proposals_text(label, open_proposals))
        if any(proposal.id == RUN_PLAN_ID for proposal in open_proposals):
            print(run_plan.comparison_at_decision(run_folder, content))
        return True
    for proposal in result.proposals:
        decision = decision_in(content["decisions"], proposal.id)
        if proposal.id == RUN_PLAN_ID and decision.answer == "reject":
            because = ""
            if decision.reason.strip():
                because = f' ("{decision.reason}")'
            print(f"The Run plan was rejected{because}, so the run stops before "
                  "anything it plans. Change the Run file's Objective or columns, in the "
                  "Dashboard or the Workflow notebook, then call run.go() for a new Run "
                  f'plan; or decide it again with run.decide("{proposal.id}", "accept").')
            return True
    return False


def _open_proposals_text(label: str, open_proposals: list[Proposal]) -> str:
    """What the run prints when it stops at a Decision step: each open Proposal with its
    evidence and checks, and how to answer."""
    lines = [f"{label}: the run waits here for your Decision on these Proposals "
             f"({len(open_proposals)}):"]
    for proposal in open_proposals:
        lines.append(f"- {proposal.id}, on {', '.join(proposal.columns)}: proposes "
                     f"{json.dumps(proposal.change, ensure_ascii=False)}. "
                     f"{proposal.evidence}")
        lines += [f"  A warning, so its Decision needs your reason: {sentence}"
                  for sentence in proposal.warn]
        lines += [f"  Refused by the Toolbox, so it can't be accepted until you change what "
                  f"this names in the Run file: {sentence}" for sentence in proposal.refuse]
    first = open_proposals[0]
    example = f'run.decide("{first.id}", "accept")'
    if first.warn or first.refuse:
        example = f'run.decide("{first.id}", <answer>, reason="...")'
    fitted = [proposal for proposal in open_proposals if proposal.id.startswith("interaction:")]
    answers = '"accept", "reject", or the value to use instead'
    if len(fitted) == len(open_proposals):
        answers = '"accept" or "reject"'
    lines.append(f"Answer each with run.decide, such as {example}: the answer is "
                 f'{answers}, and reason="..." says '
                 "why. Or accept every one that needs no reason with run.accept_all(). "
                 "You can answer them in the Dashboard too. Then call run.go() again.")
    if fitted:
        lines.append("Accept or reject each fitted interaction. Accepting saves its recipe "
                     "under combinations in the Run file.")
    return "\n".join(lines)


# --- Decisions --------------------------------------------------------------------------------


def _check_decision(proposal: Proposal, decision: Decision) -> None:
    """Refuse a Decision its Proposal's checks don't allow: accepting or
    changing a Proposal that refuses; and, on one that warns, a Decision made in bulk or one
    without a reason. Rejecting a Proposal that refuses is allowed. The Run plan's Decision
    is checked by its own rule, `run_plan.check_run_plan_decision`, which says so in the
    Run plan's words."""
    if proposal.id == RUN_PLAN_ID:
        run_plan.check_run_plan_decision(proposal, decision)
        return
    if proposal.id.startswith("interaction:") and decision.answer == "change":
        refuse("Accept or reject the fitted interaction. Write a different combination "
               "in the Run file to fit it separately.")
    if decision.answer in GOING_AHEAD and proposal.refuse:
        refusals = "\n".join(f"- {sentence}" for sentence in proposal.refuse)
        refuse(f"The Toolbox can't accept or change {proposal.id} while its check refuses "
               f"it:\n{refusals}\nChange what this names in the Run file, in the Dashboard "
               "or the Workflow notebook, and run.go() proposes it again; or reject it.")
    if proposal.warn and decision.made_in_bulk:
        refuse(f"accept_all doesn't decide {proposal.id}, which warns: it needs your reason. "
               f'Decide it with run.decide("{proposal.id}", <answer>, reason="..."): the '
               'answer is "accept", "reject", or the value to use instead, such as a change '
               "its warning gives.")
    if proposal.warn and not decision.reason.strip():
        warnings_text = "\n".join(f"- {sentence}" for sentence in proposal.warn)
        refuse(f"{proposal.id} carries a warning:\n{warnings_text}\nSo its Decision needs a "
               f'reason, in your own words: run.decide("{proposal.id}", <answer>, '
               'reason="..."): the answer is "accept", "reject", or the value to use '
               "instead, such as a change the warning gives.")


def _check_new_decisions(current: dict[str, object], proposed: dict[str, object]) -> None:
    """Refuse an edit with a new or changed Decision its Proposal's checks don't allow."""
    proposals = {entry["id"]: Proposal(**entry) for entry in proposed["proposals"]}
    for proposal_id, entry in proposed["decisions"].items():
        if proposal_id in proposals and current["decisions"].get(proposal_id) != entry:
            _check_decision(proposals[proposal_id],
                            Decision(proposal_id=proposal_id, **entry))


def _decision_json(decision: Decision) -> dict[str, object]:
    """A Decision as the Run file's `decisions` holds it, under its Proposal's id."""
    return {key: getattr(decision, key) for key in DECISION_KEYS}


def _open_ids_text(content: dict[str, object]) -> str:
    """A sentence naming every Proposal that waits for a Decision, and what to call next."""
    open_ids = [entry["id"] for entry in content["proposals"]
                if is_open(decision_in(content["decisions"], entry["id"]))]
    if not open_ids:
        return "No Proposal waits for a Decision now: call run.go() to carry on."
    return (f"These wait for a Decision: {', '.join(open_ids)}. Answer them, then call "
            "run.go() to carry on.")


def _accepted_in_bulk_text(accepted: list[Proposal], left: list[Proposal]) -> str:
    """What `accept_all` prints: how many it accepted, and each Proposal it `left` open
    because it fails its own check, and why: each that carries a warning, then each the
    Toolbox refuses."""
    warned = [proposal for proposal in left if not proposal.refuse]
    refused = [proposal for proposal in left if proposal.refuse]
    lines = [f"Proposals accepted in bulk: {len(accepted)}, each marked so in the Run file; "
             "the Report says how many."]
    if left:
        lines.append("Skipped, since each carries a warning or a refusal, and left open for "
                     f"your Decision: {count_of(len(left), 'Proposal')}.")
    if warned:
        lines.append("Left for you, since each carries a warning and needs your reason:")
        for proposal in warned:
            lines += [f"- {proposal.id}: {sentence}" for sentence in proposal.warn]
        lines.append(f'Decide each with run.decide, such as run.decide("{warned[0].id}", '
                     '<answer>, reason="..."): the answer is "accept", "reject", or the value '
                     "to use instead, such as a change its warning gives.")
    if refused:
        lines.append("Not accepted, since the Toolbox refuses each: change what it names in "
                     "the Run file, and run.go() proposes it again; or reject it with "
                     "run.decide.")
        for proposal in refused:
            lines += [f"- {proposal.id}: {sentence}" for sentence in proposal.refuse]
    lines.append("Then call run.go() to carry on.")
    return "\n".join(lines)


# --- The Lineage, the run's record and the Report ---------------------------------------------


def _write_run_lineage(run_folder: Path, workflow: Workflow, results: dict[str, StepResult],
                       content: dict[str, object]) -> None:
    """Write the run's Lineage so far, `lineage.json` in the run's folder, as
    `_run_lineage_of` gives it."""
    lineage, cleaning_scripts = _run_lineage_of(workflow, results, content)
    write_lineage(run_folder, lineage, cleaning_scripts)


def _run_lineage_of(workflow: Workflow, results: dict[str, StepResult],
                    content: dict[str, object]
                    ) -> tuple[list[LineageEntry], list[CleaningScriptRecord]]:
    """The run's Lineage so far, and each Cleaning script's record, as
    `lineage.run_lineage_of` gives them from each step's result in the Workflow's order,
    once each column a step made is held to a Decision that accepted it; the Run plan's
    Proposal changes no column."""
    in_order = {}
    for step in workflow.steps:
        name = step.function.__name__
        if name in results:
            for record in results[name].change_records:
                _check_accepted(step, record, content)
            in_order[name] = results[name]
    return run_lineage_of(in_order, content["decisions"],
                          changing_no_column=(RUN_PLAN_ID,))


# --- The Study items a step made --------------------------------------------------------------


def _write_study_items(run_folder: Path, workflow: Workflow, results: dict[str, StepResult],
                       content: dict[str, object], columns: dict[str, pd.Series]) -> None:
    """Write each Study item the last step in `results` made, in order, into the Study: a
    column cache, a Clean dataset or a Derived set, each of the last two with the run's
    Lineage so far and a copy of its Run file. A Clean dataset's superseded column caches
    are then deleted. The columns a Clean dataset or Derived set names as made by the step
    are taken from `columns`. Each is printed."""
    study_folder = run_folder.parent
    items = list(results.values())[-1].study_items
    for item in items:
        folder = study_folder / item.name
        if isinstance(item, ColumnCacheToWrite):
            _write_column_cache_item(folder, item)
            continue
        lineage_json = lineage_json_of(*_run_lineage_of(workflow, results, content))
        if isinstance(item, CleanDatasetToWrite):
            write_clean_dataset(
                folder, cache_folder=study_folder / item.cache_name,
                cached_columns=item.cached_columns,
                new_columns=_columns_named(item.new_columns, columns, item.name),
                part=item.part, lineage=lineage_json, profile=item.profile,
                run_file=run_folder / RUN_FILE, split_units=item.split_units)
            print(f"  Wrote the Clean dataset {item.name}: {folder}")
            changed = item.profile.get("preparation", {}).get("raw_files_changed", [])
            if changed:
                print(f"  Warning: {raw_files_changed_text(changed)}")
            _delete_superseded_caches(study_folder, item.cache_name)
        elif isinstance(item, DerivedSetToWrite):
            write_derived_set(folder, study_folder / item.clean_dataset,
                              _columns_named(item.columns, columns, item.name)
                              | item.linked_columns, lineage_json)
            item.linked_columns.clear()
            shutil.copyfile(run_folder / RUN_FILE, folder / RUN_FILE)
            print(f"  Wrote the Derived set {item.name}: {folder}")


def _delete_superseded_caches(study_folder: Path, cache_name: str) -> None:
    """Delete each column cache in the Study that `cache_name`, the one a Clean dataset was
    just exported from, supersedes: one of the same data, its name the same but for the
    hex digits at its end, which come from other Decisions (`typed-columns-orders-<hex>`).
    Another dataset's caches are kept. Print each deleted."""
    stem, suffix = cache_name.rsplit("-", 1)
    superseded = re.compile(f"{re.escape(stem)}-[0-9a-f]{{{len(suffix)}}}")
    for path in sorted(study_folder.iterdir()):
        if path.name != cache_name and path.is_dir() and superseded.fullmatch(path.name):
            shutil.rmtree(path)
            print(f"  Deleted {path.name}: the columns read before under other Decisions. "
                  "A Clean dataset keeps its own copy of its columns, and a run that needs "
                  "these reads them again.")


def _write_column_cache_item(folder: Path, item: ColumnCacheToWrite) -> None:
    """Write the column cache `item` into `folder`, unless one read from the same Raw data
    bytes is written there already: its name says what else it is made from, so it is the
    same. Print which."""
    if is_column_folder(folder) and read_raw_files(folder) == item.raw_files:
        print(f"  Every column was read as its decided type before, into {folder.name}; "
              "reused it.")
        return
    write_column_cache(item.chunks, item.column_types, folder, item.sources)
    print(f"  Read every column as its decided type, into {folder.name} in the Study.")


def _columns_named(names: list[str], columns: dict[str, pd.Series],
                   item_name: str) -> dict[str, pd.Series]:
    """The columns `names` lists, from the columns this run's steps made; a step that names
    one it didn't make is a fault in the step."""
    absent = [name for name in names if name not in columns]
    if absent:
        raise ValueError(f"{item_name} names columns no step of this run made: "
                         f"{', '.join(absent)}. A step puts each column it makes in its "
                         "StepInputs.columns.")
    return {name: columns[name] for name in names}


def _check_graph_requests(study_folder: Path, content: dict[str, object]) -> None:
    """Refuse, before any step runs, every Graph request of the Run file `content` that can't
    be drawn (`graph_menu.request_problems`), all at once: checked against the columns of the
    datasets in `study_folder` the requests read, where they are written, and by their kind
    alone where they aren't yet. A request that passes here and still can't be drawn, such as
    one from a run table no step wrote, the Report lists as not drawn."""
    names = datasets_requests_read(content)
    column_types = _graph_column_types(study_folder, names)
    read_from = f"of {joined_as_list(names)}" if column_types is not None else ""
    problems = []
    for number, item in enumerate(content.get("graphs", []), start=1):
        problems += request_problems(item, f"graphs item {number}", column_types, read_from)
    if problems:
        refuse(" ".join(problems) + " This go() ran no step, so no work is lost: fix them in "
               "the Run file's graphs and run go() again.")


def _graph_column_types(study_folder: Path, names: list[str]) -> dict[str, str] | None:
    """The available Clean and Derived column types, once all inputs have been written."""
    folders = [study_folder / name for name in names]
    if not folders or not all(is_column_folder(folder) for folder in folders):
        return None
    column_types = {}
    for folder in reversed(folders):
        column_types |= run_plan.column_types_of(read_column_index(folder))
    return column_types


def _load_model_curve(run_folder: Path, content: dict[str, object],
                      request: GraphRequest) -> ModelCurveDrawing:
    """Draw the requested fit's curve on its original Validation data."""
    try:
        model = graph_model_parts(request.model)
        if model is None:
            refuse("Choose a model this run fitted for the Target.")
        if "validation" not in request.parts:
            refuse("Model curves use Validation rows. Include Validation in the graph's parts.")
        saved = open_saved_model(run_folder, str(request.y), *model, allow_refit=False)
        rows = read_model_rows(run_folder, saved.card, for_curve=True)
        curve = model_curve_of(saved._fit, rows, str(request.x))
    except Refused as failure:
        types = _graph_column_types(run_folder.parent, datasets_requests_read(content))
        if types is None:
            types = {}
        alternatives = model_curve_alternatives(request, types)
        refuse(f"{failure} {alternatives}")
    available = int((rows.part == VALIDATION).sum())
    drawn = min(available, MODEL_CURVE_ROWS)
    return ModelCurveDrawing(curve=curve, rows_drawn=drawn, rows_left_out=available - drawn,
                             yes_no=rows.target_type == "boolean")


def _write_report(run_folder: Path, workflow: Workflow, content: dict[str, object],
                  results: dict[str, StepResult], columns: dict[str, pd.Series], *,
                  rebuilt: bool, output: Path | None = None) -> Path:
    """Write the run's Report from the Workflow's Report function, given
    the sections it reads, every step's result, and the runner's own record under RUN_RECORD:
    its Artifacts (the Run summary, each opening of the Confirmation part) and a Test ledger
    entry for each warning of a decided Run plan, with its reason. Each graph the Report
    function drew is written into the Data packet beside it. The Report is given the Analyst
    notes of the run's notes.md, and, where the Run file's `compare_with` names an earlier run,
    the loader of the paired difference; then notes.md gains a heading for each section the
    Report has and it lacks, and is copied into the Data packet. Where `rebuilt`, no step ran,
    and it says so before naming the Report."""
    record = _read_record(run_folder / RECORD_FILE)
    current = [entry for entry in record["step_times"] if entry["step"] in results]
    lines = [_line_of(entry) for entry in current]
    titles = {entry["step"]: entry["title"] for entry in current}
    openings = pd.DataFrame(record["confirmation_openings"], columns=["step", "piece", "date"])
    run_record = StepResult(ledger_entries=_run_plan_warning_entries(content), artifacts=[
        run_summary_artifact(
            lines, titles, estimate=_estimate_of(results),
            drift_artifacts=results.get("unusual_rows_and_drift", StepResult()).artifacts,
            model_artifacts=results.get("models", StepResult()).artifacts),
        ArtifactData(id=OPENINGS_ID, kind="table",
                     title="Each opening of the Confirmation part",
                     caption="Each time a step opened the Confirmation part, by Target. It is "
                             "meant to be opened once.",
                     n=len(openings), data=openings),
    ])
    destination = run_folder if output is None else output
    for artifact in run_record.artifacts:
        write_artifact(artifact, destination / PACKET_FOLDER)
    # The run's folder name goes with the sections, as each graph's Source line names it, and
    # the Analyst notes, whatever sections the Workflow's Report reads.
    notes_path = destination / NOTES_FILE
    sections = {**run_file_sections(workflow.report_reads, content),
                RUN_FOLDER_SECTION: run_folder.name, NOTES_SECTION: read_notes(notes_path)}
    if any(item["kind"] == MODEL_GRAPH_KIND for item in sections.get("graphs", [])):
        sections[MODEL_CURVE_SECTION] = partial(_load_model_curve, run_folder, content)
    if content.get("compare_with") is not None:
        sections[PAIRED_SECTION] = partial(paired_targets_of, run_folder)
    inputs = StepInputs(columns=dict(columns), run_file=sections,
                        earlier={**results, RUN_RECORD: run_record},
                        study_folder=run_folder.parent)
    plan = workflow.report(inputs)
    report_path = report_publish.publish(run_folder, inputs, plan, workflow.topics,
                                         content, rebuilt=rebuilt, output=output,
                                         fillers=_topic_fillers())
    if rebuilt:
        print("Report rebuilt; no step ran.")
    print(f"The run is done. Its Report is {report_path}: open it in a browser.")
    return report_path


def _topic_fillers() -> dict[str, list[str]]:
    """The Workflows that fill each Topic, by the Topic's key, in `WORKFLOWS`' order."""
    fillers: dict[str, list[str]] = {}
    for name, workflow in WORKFLOWS.items():
        for contribution in workflow.topics:
            fillers.setdefault(contribution.key, []).append(name)
    return fillers


def _estimate_of(results: dict[str, StepResult]) -> pd.DataFrame | None:
    """The Run plan's time estimate table among the steps' `results`, or None for a Workflow
    with no Run plan, or a plan made before a Clean dataset was named."""
    if run_plan.STEP not in results:
        return None
    estimate = artifact_of(results[run_plan.STEP], run_plan.ESTIMATE_ARTIFACT_ID,
                           missing_ok=True)
    return None if estimate is None else estimate.data


def _run_plan_warning_entries(content: dict[str, object]) -> list[LedgerEntry]:
    """A Test ledger entry for each warning of the Run plan, with its Decision's reason, once
    the Run file `content` holds a Decision on it; none before."""
    entries = []
    for entry in content["proposals"]:
        decision = decision_in(content["decisions"], entry["id"])
        if entry["id"] == RUN_PLAN_ID and decision is not None:
            entries += run_plan.warning_ledger_entries(Proposal(**entry), decision)
    return entries


def _warn_past_one_opening(record: dict[str, list[dict[str, object]]], piece_text: str) -> None:
    """Warn when the Confirmation part has been opened more than once for one piece."""
    count = len([opening for opening in record["confirmation_openings"]
                 if opening["piece"] == piece_text])
    if count > 1:
        warnings.warn(
            f"The Confirmation part has now been opened {count} times for {piece_text}. It "
            "is meant to be opened once, to confirm: a score from a later opening may follow "
            "choices made after seeing the first, so it can't be read as a fair check. The "
            "Report says how many times it was opened.", stacklevel=6)


def _line_of(entry: dict[str, object]) -> RunSummaryRow:
    """A Run summary line, from its entry in the runner's record, which holds its step's
    title beside it."""
    fields = {key: value for key, value in entry.items() if key != "title"}
    return RunSummaryRow(**fields)


def _read_record(record_file: Path) -> dict[str, list[dict[str, object]]]:
    """The runner's record of the run, or an empty one before its first step."""
    if not record_file.is_file():
        return {"step_times": [], "confirmation_openings": []}
    return json.loads(record_file.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict[str, object]) -> None:
    """Write `value` to `path` as indented JSON."""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8",
                    newline="\n")


# --- The take-away Dashboard, and the Causal graphs an edit brings back -------------------


def take_away_name(folder_name: str) -> str:
    """The file name of the take-away Dashboard of the run in the folder `folder_name`, such as
    `dashboard-run-explore-orders-1.html`."""
    return f"{Path(DASHBOARD).stem}-{folder_name}.html"


def write_take_away(run_folder: Path) -> None:
    """Write the take-away Dashboard of the run in `run_folder` into its folder, replacing the
    last one, so it always matches the Run file: the Toolbox's Dashboard, whole, with the run's
    inputs embedded before its script (`_take_away_inputs_of`), for a computer whose browser
    runs scripts though the Study isn't there."""
    inputs = (f'<script type="application/json" id="{TAKE_AWAY_INPUTS_ID}">'
              f"{page.json_in_script(_take_away_inputs_of(run_folder))}</script>")
    dashboard = (TOOLBOX_FOLDER / DASHBOARD).read_text(encoding="utf-8")
    (run_folder / take_away_name(run_folder.name)).write_text(
        dashboard.replace(PAGE_SCRIPT_START, f"\n{inputs}{PAGE_SCRIPT_START}", 1),
        encoding="utf-8", newline="\n")


def _take_away_inputs_of(run_folder: Path) -> dict[str, object]:
    """What the take-away Dashboard embeds of the run in `run_folder` and its Study, and never
    a data row: the Run file, as `read_run_file` reads it; each Clean dataset's columns and the
    types prepare confirmed; each Causal graph the Study holds, by version; and the text of the
    Run plan's table of counts, the one Data packet table the Dashboard reads, or None
    before the run makes it; for a Workflow that fits models, what its Model library reads of
    the run's sizes (`run_plan.model_library_of`), or None; the names of its fitted models by
    Target; and the id and title of each Data packet table a Graph menu kind draws from
    (`graph_menu.run_tables_in`)."""
    study_folder = run_folder.parent
    clean_datasets = []
    for folder in sorted(study_folder.iterdir()):
        if CLEAN_NAME.fullmatch(folder.name) is not None and is_column_folder(folder):
            types = run_plan.column_types_of(read_column_index(folder))
            clean_datasets.append({"name": folder.name, "columns": [
                {"name": name, "type": column_type} for name, column_type in types.items()]})
    causal_graphs = []
    for path in causal_graph_files(study_folder):
        # A file that isn't JSON is left out, as the page could open none of it; the page
        # refuses one of the wrong shape, as graph.py does.
        try:
            causal_graphs.append({"version": path.stem,
                                  "values": json.loads(path.read_text(encoding="utf-8"))})
        except ValueError:
            continue
    plan_files = packet_files_of(run_plan.PLAN_ARTIFACT_ID, run_folder / PACKET_FOLDER)
    plan_table = plan_files[0].read_text(encoding="utf-8") if plan_files else None
    run_file = read_run_file(run_folder / RUN_FILE)
    model_library = None
    if fits_models(run_file):
        model_library = run_plan.model_library_of(run_file, study_folder)
    return {"run_file": run_file, "clean_datasets": clean_datasets,
            "causal_graphs": causal_graphs, "run_plan_table": plan_table,
            "model_library": model_library,
            "fitted_models": _fitted_graph_models(run_folder, run_file),
            "run_tables": run_tables_in(run_folder / PACKET_FOLDER)}


def _fitted_graph_models(run_folder: Path, run_file: dict[str, object]) -> dict[str, list[str]]:
    """The saved Leaderboard names, by Target, without opening any fits or data."""
    if run_file["workflow"] != "explore":
        return {}
    fitted: dict[str, list[str]] = {}
    for row in run_file["objective"]["targets"]:
        target = target_name(row["target"])
        names = [name for name in saved_fit_names(run_folder, target)
                 if graph_model_parts(name) is not None]
        if names:
            fitted[target] = names
    return fitted


@dataclass(frozen=True, kw_only=True)
class _EditGraphs:
    """The Causal graphs an edit holds: those it writes into the Study, each named its next
    version in turn (`new`), and the versions of those the Study holds already, which it
    leaves out (`already_held`)."""

    new: list[CausalGraph]
    already_held: list[str]


def _edit_text(edit_name: str, changes: dict[str, list[str]], graphs: _EditGraphs) -> str:
    """What `apply_edit` prints an edit, `edit_name`, will change: the Run file, section by
    section (`changes`), and the Causal graphs it writes into the Study and leaves out as held
    already (`graphs`)."""
    if not (changes or graphs.new or graphs.already_held):
        return f"{edit_name} changes nothing in the Run file."
    lines = [f"{edit_name} leaves the Run file as it is."]
    if changes:
        lines = [f"{edit_name} changes the Run file so:"]
        for section, section_lines in changes.items():
            lines += [f"  {section}:", *[f"    {line}" for line in section_lines]]
    if graphs.new:
        versions = "version" if len(graphs.new) == 1 else "versions"
        lines.append(f"It writes {count_of(len(graphs.new), 'Causal graph')} drawn in the "
                     f"Dashboard into the Study, as the Study's next {versions}:")
        lines += [f"  {drawn.version}: {count_of(len(drawn.nodes), 'Node')} and "
                  f"{count_of(len(drawn.edges), 'edge')}" for drawn in graphs.new]
    if graphs.already_held:
        lines.append(f"It leaves out {count_of(len(graphs.already_held), 'Causal graph')} the "
                     f"Study already holds as {joined_as_list(graphs.already_held, 'and')}: "
                     "a graph is written once.")
    return "\n".join(lines)


def _graphs_of_edit(study_folder: Path, drawn: list[dict[str, object]], edit_name: str
                    ) -> _EditGraphs:
    """The Causal graphs an edit holds, `drawn`, each read as `graph.read_causal_graph` reads
    its file and named the Study's next version in turn, so one it refuses is refused before
    anything is written. A graph the Study already holds, as an edit applied twice would
    bring, isn't written again."""
    versions_by_text = {path.read_text(encoding="utf-8"): path.stem
                     for path in causal_graph_files(study_folder)}
    number = version_number_of(next_version_name(study_folder, GRAPH_VERSION_STEM))
    graphs = _EditGraphs(new=[], already_held=[])
    # graph.py reads a Causal graph from its file alone, so each is read from a file of its
    # own in a folder outside the Study.
    with tempfile.TemporaryDirectory() as staging:
        for place, values in enumerate(drawn, start=1):
            version = f"{GRAPH_VERSION_STEM}-{number + len(graphs.new)}"
            Path(staging, f"{version}.json").write_text(json.dumps(values), encoding="utf-8")
            try:
                read = read_causal_graph(Path(staging), version)
            except Refused as refusal:
                refuse(f"{edit_name} holds a Causal graph the Toolbox can't write, so nothing "
                       f"of it is applied: graph {place} of the {len(drawn)} kept in the "
                       f"Dashboard, named here as the version it would be: {refusal} Draw it "
                       "again in the Dashboard, and save the edit again.")
            text = causal_graph_text(read)
            if text in versions_by_text:
                graphs.already_held.append(versions_by_text[text])
                continue
            versions_by_text[text] = version
            graphs.new.append(read)
    return graphs


# --- A run's fingerprints, and the Study's overview ----------------------------------------


def step_fingerprints_of(study_folder: Path, run_file: dict[str, object]) -> dict[str, str]:
    """Each step's fingerprint, by step, in its Workflow's order, for the run whose Run file
    is `run_file` in the Study `study_folder`: the one function for a run's fingerprints, which
    the runner and the Study's `open_run` both call.

    Each step's fingerprint (`checkpoints.fingerprint_of`) is made from the Run file sections
    and keys it reads (`workflows.Step.sections_of`); the Study items it reads, by their
    versions, when it reads `inputs`; each Cleaning script, by its name and the hash of its
    text, when it reads `cleaning_scripts`, since a person edits a script in place; the
    Toolbox's version; and the step before it.

    A step's `own_reads` are in its own fingerprint and not in the one the next step's is made
    from, so a change to one alone keeps each later step that doesn't read it. What such a step
    makes again can still change a Proposal, so a later step that reads the Decision on it takes
    in the Proposal's change too: the same answer to a changed Proposal is a changed input."""
    workflow = workflow_of(run_file)
    version = toolbox_version()
    fingerprints = {}
    earlier_fingerprint = ""
    made_again_alone = set()
    for step in workflow.steps:
        name = step.function.__name__
        data_versions = []
        if "inputs" in step.reads:
            for key in INPUT_KEYS:
                data_versions += run_file["inputs"][key]
        if "cleaning_scripts" in step.reads:
            data_versions += [_cleaning_script_version(study_folder, script)
                              for script in run_file["cleaning_scripts"]]
        if step.function is explore_models and _reads_study_graphs(run_file):
            data_versions += [path.stem for path in causal_graph_files(study_folder)]
        sections = step.sections_of(run_file)
        if step.reuse_on_rejection:
            sections["decisions"] = {
                proposal_id: decision for proposal_id, decision in sections["decisions"].items()
                if (decision["answer"] != "reject"
                    or not proposal_id.startswith(step.reuse_on_rejection))
            }
        if made_again_alone and "decisions" in sections:
            sections["proposals"] = {
                entry["id"]: entry["change"] for entry in run_file["proposals"]
                if entry["step"] in made_again_alone and entry["id"] in sections["decisions"]}
        fingerprints[name] = fingerprint_of(name, data_versions, sections, version,
                                            earlier_fingerprint=earlier_fingerprint)
        if step.own_reads:
            made_again_alone.add(name)
            handed_on = _without_keys(sections, step.own_reads)
            earlier_fingerprint = fingerprint_of(name, data_versions, handed_on, version,
                                                 earlier_fingerprint=earlier_fingerprint)
        else:
            earlier_fingerprint = fingerprints[name]
    return fingerprints


def step_sections_of(run_file: dict[str, object]) -> dict[str, dict[str, object]]:
    """What each step of `run_file`'s Workflow reads of it, by step, for `open_run` to say
    which keys changed since a step ran."""
    return {step.function.__name__: step.sections_of(run_file)
            for step in workflow_of(run_file).steps}


def _without_keys(sections: dict[str, object], reads: tuple[str, ...]) -> dict[str, object]:
    """`sections` without the keys `reads` names, each as `section.key`."""
    remaining = dict(sections)
    for read in reads:
        section, _, key = read.partition(".")
        remaining[section] = {name: value for name, value in remaining[section].items()
                              if name != key}
    return remaining


def _reads_study_graphs(run_file: dict[str, object]) -> bool:
    """Whether the Explore models may read a graph selected from the Study."""
    suite = run_file.get("suite", {})
    only = suite.get("only")
    named = models_fitted_by(suite.get("add", []), only)
    return only == "best" or BAYESIAN_NETWORK_ROW in named


def _cleaning_script_version(study_folder: Path, script: str) -> str:
    """A Cleaning script's version, for a fingerprint: its name and the hash of its text, or
    its name alone while the Study has no script of that name (the step refuses it then)."""
    path = study_folder / CLEANING_FOLDER / script
    if not path.is_file():
        return script
    return f"{script}:{script_hash_of(path)}"


def write_overview(study_folder: Path) -> None:
    """Write the Study's overview page, `overview.html`, again: a table of every run, with
    its Objective's question and Targets, what it reads (each Study item by its version, with
    the run that made it), and the runs that read what it made. `new_study`, `open_study`,
    `new_run` and `open_run` write it, and so does the runner once a run writes a Study item.

    A Study item's maker is known by the copy of the Run file it keeps, `run.json`, as a
    Clean dataset or Derived set does: the run whose Run file, now or in its `history/`, is
    that text."""
    runs = runs_of(study_folder)
    run_files = {}
    unreadable = {}
    for run in runs:
        try:
            run_path = study_folder / run.folder_name / RUN_FILE
            run_files[run.folder_name] = read_run_file(run_path)
        except Refused as refusal:
            unreadable[run.folder_name] = str(refusal)
    makers = _runs_that_made(study_folder, [run.folder_name for run in runs])
    rows = []
    for run in runs:
        if run.folder_name in unreadable:
            cells = [run.folder_name, run.workflow,
                     f"Its Run file can't be read: {unreadable[run.folder_name]}", "", "", ""]
            rows.append(_overview_cells([page.escaped_text(cell) for cell in cells]))
        else:
            rows.append(_overview_row(run.folder_name, run_files, makers))
    text = page.page(f"Study overview: {study_folder.name}",
                     _overview_body(study_folder.name, rows), [OVERVIEW_CSS], [])
    (study_folder / OVERVIEW).write_text(text, encoding="utf-8", newline="\n")


def _overview_body(study_name: str, rows: list[dict[str, page.HtmlCell]]) -> str:
    """The overview page's body: its heading, what it shows, and the table of runs, each
    row's cells in `rows`, or how to start a run when there is none."""
    heading = f"<header><h1>Study overview: {page.escaped_text(study_name)}</h1></header>"
    if not rows:
        return (f"{heading}\n<main><p>No run yet. Start one with the Study's new_run, such "
                'as study.new_run("prepare", "orders").</p></main>')
    table = page.data_table(pd.DataFrame(rows, columns=OVERVIEW_COLUMNS))
    return f"{heading}\n<main><p>{OVERVIEW_INTRODUCTION}</p>\n{table}</main>"


def _overview_row(folder_name: str, run_files: dict[str, dict[str, object]],
                  makers: dict[str, list[str]]) -> dict[str, page.HtmlCell]:
    """The overview's row for the run in `folder_name`, from every readable Run file in
    `run_files` and the runs that made each Study item, `makers`."""
    run_file = run_files[folder_name]
    question = run_file["objective"]["question"]
    if not question:
        question = "No question written yet"
    targets = [target_name(target["target"]) for target in run_file["objective"]["targets"]]
    no_targets = "none yet"
    if run_file["workflow"] == "prepare":
        no_targets = "not used by prepare"
    reads = _reads_of(run_file, makers)
    made = {item for item, item_makers in makers.items() if folder_name in item_makers}
    fed = [other for other, other_file in run_files.items()
           if other != folder_name and made & set(_items_read(other_file))]
    reads_html = "nothing yet"
    if reads:
        reads_html = "<br>".join(page.escaped_text(line) for line in reads)
    cells = [page.escaped_text(folder_name), page.escaped_text(run_file["workflow"]),
             page.escaped_text(question), page.escaped_text(_listed(targets, no_targets)),
             reads_html, page.escaped_text(_listed(fed, "no run yet"))]
    return _overview_cells(cells)


def _overview_cells(cells_html: list[str]) -> dict[str, page.HtmlCell]:
    """A row of the overview's table, each cell's HTML by its column."""
    return {column: page.HtmlCell(html=cell)
            for column, cell in zip(OVERVIEW_COLUMNS, cells_html, strict=True)}


def _listed(names: list[str], when_none: str) -> str:
    """`names` joined by commas, or `when_none` when there are none."""
    if not names:
        return when_none
    return ", ".join(names)


def _items_read(run_file: dict[str, object]) -> list[str]:
    """The Study items a Run file reads that a run may have made, by their versions: its
    Clean datasets, Derived sets and Causal graphs."""
    items = []
    for key in MADE_BY_RUNS:
        items += run_file["inputs"][key]
    return items


def _reads_of(run_file: dict[str, object], makers: dict[str, list[str]]) -> list[str]:
    """What a run reads, a line each, for the overview: its Raw data sources, its split
    folders and Cleaning scripts, then each Study item with the run that made it."""
    inputs = run_file["inputs"]
    lines = [f"{RAW_FOLDER}/{source}" for source in inputs["raw_data_sources"]]
    lines += inputs["batch_folders"]
    lines += [f"{CLEANING_FOLDER}/{script}" for script in run_file["cleaning_scripts"]]
    for item in _items_read(run_file):
        item_makers = makers.get(item, [])
        if item_makers:
            lines.append(f"{item}, made by {', '.join(item_makers)}")
        else:
            lines.append(f"{item}, traced to no run")
    return lines


def _runs_that_made(study_folder: Path, run_folder_names: list[str]) -> dict[str, list[str]]:
    """The runs that made each Study item that keeps a copy of the Run file that made it, by
    the item's name: each run whose Run file, now or kept in its `history/` folder, is the
    same text as the item's copy."""
    runs_by_text: dict[bytes, list[str]] = {}
    for folder_name in run_folder_names:
        run_folder = study_folder / folder_name
        texts = {path.read_bytes() for path in (run_folder / HISTORY_FOLDER).glob("*.json")}
        if (run_folder / RUN_FILE).is_file():
            texts.add((run_folder / RUN_FILE).read_bytes())
        for text in texts:
            runs_by_text.setdefault(text, []).append(folder_name)
    makers = {}
    for path in sorted(study_folder.iterdir()):
        copy = path / RUN_FILE
        if path.name not in run_folder_names and copy.is_file():
            makers[path.name] = runs_by_text.get(copy.read_bytes(), [])
    return makers
