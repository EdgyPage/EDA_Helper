"""prepare's steps, in the order its Workflow (`workflows`) lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns, the Study items included.

**What flows from step to step.** prepare reads its Raw data sources (files in the Study's
`raw/`, or, with Batch folders, in `raw/<folder>/`, each folder read as one batch) and stacks
them into one Clean dataset, so every source must have the same columns.

1. `raw_data_profile` profiles each source as read, and lists each one's file, rows and
   columns, in its `profile:raw-data` Artifact, which the later steps read to find the
   sources again.
2. `cleaning_scripts` runs each Cleaning script once over its source, for its record.
3. `type_proposals` profiles the data as the scripts leave it (or keeps step 1's profile,
   where no script ran and there is one batch) and proposes each column's type and missing
   markers, with the Types form.
4. `column_proposals` reads each column's type Decision and hands the runner the typed
   columns to write (a column cache, named for what it is made from); it proposes drops,
   "was missing" columns and each column's role.
5. `data_quality` checks the Run file's data quality rules on the typed columns, and proposes
   removing duplicate rows and the rows that repeat a Unit key. Where it leaves rows out, it
   hands the runner the typed columns again without them (a column cache of its own), which
   the steps after it read in place of step 4's.
6. `transform_proposals` and 7. `split_proposal` read the typed columns, never a Target.
8. `clean_dataset_export` makes every new column a Decision accepted, draws the Split again
   with the same seed, and hands the runner the Clean dataset to write, with the patterns of
   its read columns missing together on its rows.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Iterator
from pathlib import Path

from dataclasses import asdict, dataclass, field, replace
from itertools import chain

import numpy as np
import pandas as pd

from . import column_types, data_quality as quality
from .artifacts import artifact_id_of, artifact_of
from .cache import (
    DATE_TYPES,
    DEFAULT_DATE_FORMAT,
    MEASURE_TYPES,
    NUMBER_TYPES,
    SLICE_ROWS,
    Histogram,
    cached_column,
    histogram_of,
    is_column_folder,
    read_column_index,
    read_raw_files,
    typed_column,
)
from .checkpoints import fingerprint_of
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, WEIGHT_COLUMN, open_clean_dataset
from .cleaning import cleaned_raw_chunks, cleaning_script_records
from .column_types import TYPE_WORDS, UNIT_KEY_PREFIX, ColumnProfile, column_profiles
from .features import FEATURE_CATALOG, TEXT_TYPE
from .intervals import confidence_of
from .missing_data import MOST_PATTERNS, missing_patterns
from .paths import (CLEANING_FOLDER, PROFILE_FILE, RAW_FOLDER, next_version_name,
                    toolbox_version)
from .read import raw_chunks, raw_file_hashes, raw_files_of, source_places
from .run_log import record_action
from .run_log.actions import PERSON, TOOLBOX
from .run_log.lineage import GOING_AHEAD, decision_in
from .run_log.log import settled_text
from .records import (
    ArtifactData,
    ChangeRecord,
    CleanDatasetToWrite,
    CleaningScriptRecord,
    ColumnCacheToWrite,
    Decision,
    LineageEntry,
    LogRow,
    Proposal,
    StepInputs,
    StepResult,
)
from .refusals import refuse
from .run_file import combination_needs_training
from .split import Split, codes_and_levels, method_text, split_of
from .suite_transforms import (
    TRANSFORM_SAMPLE_ROWS,
    asked_transform_proposals,
    combination_proposals,
    date_proposals,
    power_transform_table,
    transform_row,
)
from .text import number_text, percent_text
from .wording import count_of, joined_as_list

RAW_PROFILE_ID = "profile:raw-data"
CLEANING_SCRIPTS_ID = "table:cleaning-scripts"
TYPES_FORM_ID = "table:types-form"
# The characters of a free-text example the Types form shows, after its length.
FREE_TEXT_OPENING = 40
CONFIRMED_TYPES_FORM_ID = "table:types-form-confirmed"
_FEATURE_STATUS = {"on": "on", "proposed": "proposed by a check", "named": "when named"}
PROFILE_ID = "profile:columns"
COLUMN_SUMMARY_ID = "table:column-summary"
MISSING_PATTERNS_ID = "table:missing-patterns"
QUALITY_RULES_ID = "table:quality-rules"
DATA_QUALITY_ID = "profile:data-quality"
# The data quality step's Proposals: removing the exact duplicate rows, and the rows that
# repeat a Unit key, `repeated_unit_key:<column>`.
DUPLICATES_ID = "duplicate_rows"
REPEATED_KEY_PREFIX = "repeated_unit_key:"
POWER_TRANSFORMS_ID = "table:power-transforms"
# What its columns about the power are called there, since prepare proposes none.
SHAPE_COLUMNS = {"proposed": "would_help", "lambda_proposed": "lambda_used",
                 "proposed_as": "used_as"}
TRANSFORM_PREFIX = "transform:"
# Why prepare shows a column's shape and leaves its transform to explore.
WHY_NO_TRANSFORM = (
    "Prepare shows how skewed each number column is, and proposes no transform for one, such "
    "as its log. A linear model asks for errors close to normal, not for normal Predictors, "
    "so a skewed column can serve a model well as it is. Explore tries each skewed column "
    "as it is and transformed, and keeps the transform only where a model predicts better "
    "with it.")
DATE_COLUMNS_ID = "table:date-columns"
HISTOGRAMS_ID = "table:histograms"
# The columns of the histograms' bins table.
HISTOGRAM_COLUMNS = ["column", "measured as", "bin start", "bin end", "rows", "bins"]
COMBINATIONS_ID = "table:combinations"
SPLIT_COVERAGE_ID = "table:split-coverage"
SPLIT_CHECKS_ID = "table:split-checks"
SPLIT_MERGES_ID = "table:split-merges"
SPLIT_PROPOSAL_ID = "split"
# The key of the Split Proposal's change that holds what its Confirmation score will mean.
CONFIRMATION_SENTENCE_KEY = "confirmation_sentence"
# The Split's column for the weight of each row in its stratum.
# A column with at least this share of its rows missing, once read, is offered a "was
# missing" column beside it.
WAS_MISSING_SHARE = 0.01
# How that column is made, as the run log names it, and the start of its Proposal's id.
WAS_MISSING = "was_missing"
WAS_MISSING_PREFIX = f"{WAS_MISSING}:"
# The start of the typed columns' folder name in the Study, and what follows it in the name
# of the typed columns without the rows the data quality step left out.
TYPED_COLUMNS = "typed-columns"
KEPT_ROWS = "kept"
# The types each kind a person tags a column with in the Dashboard may read as.
KIND_TYPES = {"category": ("boolean", "categorical", "ordinal", "identifier", "free text"),
              "number": MEASURE_TYPES, "date": DATE_TYPES}
# The seconds in a day, to read a date as days.
DAY_SECONDS = 86_400
# How many hexadecimal digits of the fingerprint name the typed columns.
NAME_DIGITS = 12
# The Toolbox version a picked seed is always drawn under: the version the seed was first
# picked in, so the same data and Decisions draw the same Split under every later version.
SEED_VERSION = "EDA Helper 0.1.0"


@dataclass(frozen=True, kw_only=True)
class _SourceRead:
    """What reading one source's chunks has found so far: its rows, and its columns as its
    first chunk names them."""

    rows: int
    columns: list[str]


# --- The steps --------------------------------------------------------------------------------


def raw_data_profile(inputs: StepInputs) -> StepResult:
    """Read every Raw data source as strings and profile it, one chunk at a time: each
    source's file, rows and columns, and each column's profile (`column_profiles`). With
    Batch folders, the runner calls it once for each folder, which it reads as one batch."""
    sources = inputs.run_file["inputs"]["raw_data_sources"]
    if len(sources) == 0:
        refuse("This prepare run names no Raw data source, so there is nothing to read. Put "
               "each file in the Study's raw/ folder, name it in the Run file's "
               'inputs.raw_data_sources, such as "orders.zip", and call run.go() again.')
    batch = _batch_of(inputs.run_file["inputs"]["batch_folders"])
    paths = [_source_path(inputs.study_folder, batch, source) for source in sources]
    noted: dict[str, _SourceRead] = {}
    # Hashed before the first row is read, so a change at any time after is noticed.
    files = raw_files_of(paths)
    profiles = column_profiles(_chunks_noted(raw_chunks(paths), noted))
    read = []
    for path, source_files in zip(paths, files, strict=True):
        read.append({"source": path.name,
                     "path": path.relative_to(inputs.study_folder).as_posix(),
                     "rows": noted[path.name].rows, "columns": noted[path.name].columns,
                     "files": source_files})
    rows = sum(source["rows"] for source in read)
    data = {"batch": batch, "sources": read,
            "profiles": [asdict(profile) for profile in profiles]}
    caption = ("Each Raw data source read, with its rows and columns, and each column's "
               "profile as read, before any Cleaning script: its values counted, the type "
               "they read as, its missing markers and up to five example values.")
    if batch is not None:
        caption += f" Read from the Batch folder {batch}, as one batch."
    return StepResult(artifacts=[ArtifactData(
        id=_with_batch(RAW_PROFILE_ID, batch), kind="test result",
        title="The Raw data as read", caption=caption, n=rows, data=data)],
        sizes={"n": rows, "c": len(profiles)})


def cleaning_scripts(inputs: StepInputs) -> StepResult:
    """Run each Cleaning script the Run file names on its Raw data source, every chunk once,
    and return each script's record (`cleaning.cleaning_script_records`), with a Lineage
    entry for each column a script added or changed. A run with no script returns
    nothing."""
    scripts = inputs.run_file["cleaning_scripts"]
    batch = _batch_of(inputs.run_file["inputs"]["batch_folders"])
    (read,) = [read for read in _batches_read(inputs.earlier) if read["batch"] == batch]
    sizes = {"n": sum(source["rows"] for source in read["sources"]),
             "c": len(read["profiles"])}
    if len(scripts) == 0:
        return StepResult(sizes=sizes)
    sources = inputs.run_file["inputs"]["raw_data_sources"]
    paths = [_source_path(inputs.study_folder, batch, source) for source in sources]
    records = cleaning_script_records(paths, inputs.study_folder / CLEANING_FOLDER,
                                      scripts)
    artifact_id = _with_batch(CLEANING_SCRIPTS_ID, batch)
    columns_read = {source["source"]: source["columns"] for source in read["sources"]}
    entries = []
    log_rows: list[LogRow] = []
    for record in records:
        entries += _cleaning_entries(record, columns_read[record.raw_source], artifact_id)
        for column in record.columns_removed:
            record_action(log_rows, "column_left_out", by=PERSON, column=column,
                          evidence=artifact_id,
                          reason=f"The Cleaning script {record.file_name} removed it from "
                                 f"{record.raw_source}, before any type was read.")
    table = pd.DataFrame([_cleaning_row(record) for record in records])
    return StepResult(
        artifacts=[ArtifactData(
            id=artifact_id, kind="table", title="The Cleaning scripts run",
            caption="Each Cleaning script, with its Raw data source, the rows that went in "
                    "and came out, and the columns it added, removed or changed. Its hash, "
                    "kept in the Lineage, changes with any change to its text.",
            n=sum(record.rows_in for record in records), data=table)],
        lineage_entries=entries, log_rows=log_rows, cleaning_scripts=records, sizes=sizes)


def type_proposals(inputs: StepInputs) -> StepResult:
    """Propose each column's type, and its missing markers (a Decision), from the profile of
    the data as the Cleaning scripts leave it, with the Types form: one row per column, made
    to be pasted into Copilot in place of data rows."""
    profiles = _cleaned_profiles(inputs.study_folder, inputs.earlier)
    hints = {entry["column"]: entry["kind"] for entry in inputs.run_file["columns"]["kinds"]}
    by_column = {profile.column: profile for profile in profiles}
    proposals = []
    for proposal in column_types.type_proposals(profiles):
        evidence = proposal.evidence
        column = proposal.columns[0]
        if proposal.id.startswith("type:") and column in hints:
            evidence += _kind_hint_sentence(by_column[column], hints[column])
        proposals.append(replace(proposal, artifact_ids=[TYPES_FORM_ID], evidence=evidence))
    rows = _rows_of(profiles)
    return StepResult(proposals=proposals, sizes={"n": rows, "c": len(profiles)}, artifacts=[
        ArtifactData(id=TYPES_FORM_ID, kind="table", title="The Types form",
                     caption="One row per column: its proposed type, the share of its values "
                             "present that read as that type (a percent, rounded down), how "
                             "many rows were checked (all of them, or only the first rows "
                             "where it has more than "
                             f"{number_text(column_types.MOST_LEVELS_HELD)} distinct values), "
                             "the values proposed as missing markers, how many different "
                             "values it has, and up to five examples. The will get column "
                             "previews the Analysis features for the proposed type. It can be "
                             "pasted into Copilot in place of data rows.",
                     n=rows, data=_types_form(profiles)),
        ArtifactData(id=PROFILE_ID, kind="test result", title="Each column's profile",
                     caption="Each column's profile, as the Cleaning scripts leave it: what "
                             f"the types and the Clean dataset's {PROFILE_FILE} are read from.",
                     n=rows, data={"profiles": [asdict(profile)
                                                for profile in profiles]})])


def column_proposals(inputs: StepInputs) -> StepResult:
    """Read every column as its decided type (the runner writes the typed columns), and
    propose dropping a constant or empty column, a "was missing" column beside a column
    with gaps, and each column's role: an identifier as the Unit key, a column of many
    levels as a Grouping column with its top levels for models (a Decision)."""
    profiles = _profiles_of(inputs.earlier)
    decisions = inputs.run_file["decisions"]
    decided = _decided_types(profiles, decisions)
    proposals = []
    for profile in profiles:
        proposals += _drop_proposals(profile)
        proposals += _was_missing_proposals(profile, decided[profile.column])
    for proposal in column_types.role_proposals(profiles):
        if _is_role_kept(proposal, decided[proposal.columns[0]]["type"]):
            proposals.append(proposal)
    proposals = [replace(proposal, artifact_ids=[COLUMN_SUMMARY_ID]) for proposal in proposals]
    name = _typed_columns_name(inputs.earlier, decided)
    chunks = _chunks_to_type(inputs, decided)
    summary = _column_summary(profiles, decided)
    confirmed_form = []
    if any(decided[profile.column]["type"] != profile.proposed_type for profile in profiles):
        confirmed_form.append(ArtifactData(
            id=CONFIRMED_TYPES_FORM_ID, kind="table", title="The Types form after Decisions",
            caption="The type Decisions and the Analysis features for each confirmed type. "
                    "The profiling counts and examples describe the original proposals.",
            n=_rows_of(profiles), data=_types_form(profiles, decided)))
    return StepResult(
        proposals=proposals,
        artifacts=[ArtifactData(
            id=COLUMN_SUMMARY_ID, kind="table", title="Each column once its type is decided",
            caption="Each column's decided type; its rows; how many rows were checked (all "
                    "of them, or only the first rows where it has more than "
                    f"{number_text(column_types.MOST_LEVELS_HELD)} distinct values); the "
                    "rows missing once read, of the rows checked (NULL or empty, a missing "
                    "marker, or a value that didn't read as its proposed type) and their "
                    "share (a "
                    "fraction); how many different values it has (counted up to 1,000); and "
                    "whether every value present is the same, or it is an identifier.",
            n=_rows_of(profiles), data=summary), *confirmed_form],
        lineage_entries=_cast_entries(profiles, decided, decisions),
        log_rows=_type_log_rows_of(profiles, decided, decisions),
        study_items=[_typed_columns_to_write(inputs, name, chunks, decided)],
        sizes={"n": _rows_of(profiles), "c": len(profiles)})


def data_quality(inputs: StepInputs) -> StepResult:
    """Check each data quality rule in the Run file's `quality_rules` on every row of the typed
    columns (`data_quality.read_rule`), and propose (a Decision) removing the exact duplicate
    rows, and in a second Proposal, which warns, the rows that repeat a Unit key. A rule
    marked "refuse" that a row fails stops the run; a row failing one marked "leave_out" is
    left out, with a count. A Unit key repeats only on rows that aren't duplicate rows. Where
    rows are left out and each Proposal has its Decision, the runner writes the typed columns
    again without them, which the later steps read (`profile:data-quality` names them)."""
    profiles = _profiles_of(inputs.earlier)
    decisions = inputs.run_file["decisions"]
    decided = _decided_types(profiles, decisions)
    typed_name = _typed_columns_name(inputs.earlier, decided)
    folder = _column_folder(inputs, typed_name, "column_proposals")
    entries = inputs.run_file["quality_rules"]
    rules = [quality.read_rule(str(entry["rule"])) for entry in entries]
    columns = open_clean_dataset(folder)
    rows = read_column_index(folder)["rows"]
    faulty = quality.faulty_rows_of(columns, rules, _unit_keys_of(inputs.earlier, decisions))
    failures, duplicates, repeats_by_key = faulty.failures, faulty.copies, faulty.repeats
    _check_failing_rules(entries, failures.counts)
    proposals = []
    if duplicates.any():
        proposals.append(_duplicates_proposal(int(duplicates.sum())))
    for column, repeats in repeats_by_key.items():
        proposals.append(_repeated_key_proposal(column, int(repeats.sum())))
    left_out = faulty.left_out(
        copies=_is_going_ahead(DUPLICATES_ID, decisions),
        repeated=[column for column in repeats_by_key
                  if _is_going_ahead(f"{REPEATED_KEY_PREFIX}{column}", decisions)])
    kept_name = typed_name
    seed_name = _typed_columns_name(inputs.earlier, decided, SEED_VERSION)
    study_items = []
    if left_out.any():
        kept_name = _kept_rows_name(typed_name, inputs.run_file, proposals)
        seed_name = _kept_rows_name(seed_name, inputs.run_file, proposals, SEED_VERSION)
        if all(decision_in(decisions, proposal.id) is not None for proposal in proposals):
            chunks = _rows_kept(_chunks_to_type(inputs, decided), left_out)
            study_items.append(_typed_columns_to_write(inputs, kept_name, chunks, decided))
    found = {"rows": rows, "duplicate_rows": int(duplicates.sum()),
             "repeated_unit_keys": {column: int(repeats.sum())
                                    for column, repeats in repeats_by_key.items()},
             "rows_left_out": int(left_out.sum()), "rows_kept": rows - int(left_out.sum()),
             "typed_columns": kept_name, "picked_seed": int(seed_name[-NAME_DIGITS:], 16)}
    return StepResult(
        proposals=proposals, study_items=study_items,
        log_rows=_removal_log_rows_of(rules, failures.counts, found, decisions),
        artifacts=_data_quality_artifacts(entries, rules, failures.counts, found),
        sizes={"n": rows, "c": len(decided),
               "rule_comparisons": sum(len(rule.comparisons) for rule in rules)})


def transform_proposals(inputs: StepInputs) -> StepResult:
    """Propose transforms, Target-blind, each a new column beside its raw one (a Decision): the
    two Predictors of each date (its day of the week and its days since the first date), and
    each combination the Run file names. Each reads its own columns, never another, so never a
    Target. Each number column's shape is shown with the power transform that would straighten
    it, its interval at the run's confidence level, and none is proposed (`WHY_NO_TRANSFORM`).
    Where the Run file holds a Decision on a column's transform, its Proposal is made for it."""
    folder, decided = _typed_columns_of(inputs)
    level = confidence_of(inputs.run_file)
    predictors = _predictors_of(decided, inputs.run_file["decisions"])
    numbers = [name for name in predictors if decided[name]["type"] in MEASURE_TYPES]
    dates = [name for name in predictors if decided[name]["type"] in DATE_TYPES]
    combinations = [item for item in inputs.run_file["combinations"]
                    if not combination_needs_training(item)]
    combined = list(chain.from_iterable(item["columns"] for item in combinations))
    columns = open_clean_dataset(folder, numbers + dates + combined)
    rows = read_column_index(folder)["rows"]
    table = power_transform_table(columns, numbers, _picked_seed(inputs.earlier), level)
    asked = _transforms_asked_for(decided, inputs.run_file["decisions"])
    proposals = asked_transform_proposals(table, asked, POWER_TRANSFORMS_ID, level)
    proposals += date_proposals(columns, dates, DATE_COLUMNS_ID)
    proposals += combination_proposals(columns, combinations, COMBINATIONS_ID)
    artifacts = [
        _shapes_artifact(table, rows),
        ArtifactData(id=DATE_COLUMNS_ID, kind="table", title="Each date column",
                     caption="Each date column offered as a Predictor, with its first and "
                             "last date and the rows that hold one.",
                     n=rows, data=_date_table(columns, dates))]
    artifacts.append(ArtifactData(
        id=HISTOGRAMS_ID, kind="table",
        title="The bins of each number and date column's histogram",
        caption="Each number and date column's values, counted in fixed bins from its "
                "smallest value to its largest (the Freedman–Diaconis rule, at most 100 "
                "bins), every row read; a date's as days since its first day. Rows with no "
                "value are in no bin.",
        n=rows, data=_histogram_bins(folder, decided)))
    if len(combinations) > 0:
        artifacts.append(ArtifactData(
            id=COMBINATIONS_ID, kind="table", title="The combinations the Run file names",
            caption="Each combination Predictor the Run file names, with its operation and "
                    "the columns it is made from, in order.",
            n=rows, data=pd.DataFrame(
                [{"name": named["name"], "operation": named["operation"],
                  "columns": "; ".join(named["columns"])} for named in combinations])))
    return StepResult(proposals=proposals, artifacts=artifacts,
                      sizes={"n": rows, "c": len(decided), "p_m": len(numbers)})


def _shapes_artifact(table: pd.DataFrame, rows: int) -> ArtifactData:
    """The Artifact of each number column's shape, `power_transform_table`'s `table`, read from
    `rows` rows."""
    return ArtifactData(
        id=POWER_TRANSFORMS_ID, kind="table",
        title="How skewed each number column is",
        caption="Each number column offered as a Predictor: its skew and the "
                "straightness of its normal Q–Q plot, before and after the power "
                "transform that would make it less skewed, with λ and its "
                "interval, read on a seeded sample of "
                f"{number_text(TRANSFORM_SAMPLE_ROWS)} rows, stated in the table, "
                "where it has more (the Statistics guide's \"Skew and the Q–Q "
                "correlation\"). standard_inside says whether a standard "
                "power, such as the log or the square root, lies inside λ's "
                "interval, and so is used in its place. Where it is False, "
                "Box–Cox takes the nearest standard power all the same, and "
                "Yeo–Johnson keeps its own best λ. lambda_used is the λ the "
                "columns ending in _after were worked out at, and used_as is its "
                "name. would_help says whether the power makes the column much "
                "less skewed, and reason says why. Prepare proposes none of "
                "them: explore tries them and keeps one only where a model "
                "predicts better with it.",
        n=rows, data=table.rename(columns=SHAPE_COLUMNS))


def _transforms_asked_for(decided: dict[str, dict[str, object]],
                          decisions: dict[str, dict[str, object]]) -> list[str]:
    """The columns whose power transform the Run file's `decisions` hold a Decision on, the
    rejected ones too; refused where one that goes ahead names no number column of
    `decided`."""
    asked = [proposal_id.removeprefix(TRANSFORM_PREFIX) for proposal_id in decisions
             if proposal_id.startswith(TRANSFORM_PREFIX)]
    for name in asked:
        is_number = name in decided and decided[name]["type"] in MEASURE_TYPES
        if not is_number and _is_going_ahead(f"{TRANSFORM_PREFIX}{name}", decisions):
            refuse(f"The Run file's decisions ask for a transform of {name}, and this data has "
                   f"no number column of that name. Correct {TRANSFORM_PREFIX}{name} under "
                   "decisions, or take it out.")
    return asked


def split_proposal(inputs: StepInputs) -> StepResult:
    """Propose the Split (a Decision): the Training, Validation and Confirmation parts,
    drawn as the Run file's split section says, reading only the columns it names (the
    date, the Unit key and the strata), never a Target. A seed the Run file leaves empty is
    picked from the typed columns' name, so the same data draws the same Split. A Split that
    misses the Run file's balance rule (its floors and rebalance) warns, so its Decision
    needs a reason and `accept_all` leaves it for the person."""
    folder, decided = _typed_columns_of(inputs)
    split, options, named = _split_of_typed_columns(inputs, folder)
    counts = split.part.value_counts()
    dates = [name for name in _predictors_of(decided, inputs.run_file["decisions"])
             if decided[name]["type"] in DATE_TYPES]
    warn = _split_warnings(split, options["date_column"], dates)
    columns = named
    if len(named) == 0:
        columns = [PART_COLUMN]
    change = {"method": split.method, "seed": split.seed,
              "date_column": options["date_column"], "unit_key": options["unit_key"],
              "strata": _strata_of(options, inputs), "shares": options["shares"],
              "block": options["block"], "hold_out_units": options["hold_out_units"],
              CONFIRMATION_SENTENCE_KEY: split.sentence}
    proposal = Proposal(id=SPLIT_PROPOSAL_ID, step="split_proposal", columns=columns,
                        change=change,
                        evidence=_split_evidence(split, counts, named, str(options["block"])),
                        artifact_ids=[SPLIT_COVERAGE_ID, SPLIT_CHECKS_ID, SPLIT_MERGES_ID],
                        warn=warn)
    rows = len(split.part)
    return StepResult(proposals=[proposal], samples=list(split.samples),
                      sizes={"n": rows, "c": len(decided)}, artifacts=[
        ArtifactData(id=SPLIT_COVERAGE_ID, kind="table",
                     title="What each part of the Split holds",
                     caption="The rows, Units and share of each part, by stratum, with the "
                             "rows left out of fitting and scoring (in split_left_out) not "
                             "counted.",
                     n=rows, data=split.coverage),
        ArtifactData(id=SPLIT_CHECKS_ID, kind="table", title="How alike the parts are",
                     caption="For each column the Split was drawn on, how far the Validation "
                             "and Confirmation parts lie from the Training part: the "
                             "standardized mean difference and the KS statistic of a number, "
                             "the largest share gap of a category. Empty where the Split was "
                             "drawn on no such column.",
                     n=rows, data=split.checks),
        ArtifactData(id=SPLIT_MERGES_ID, kind="table", title="Strata merged into \"other\"",
                     caption="Each stratum with too few Units to keep apart, merged into "
                             "\"other\", with its rows and Units. Empty where none was.",
                     n=rows, data=split.merges)])


def clean_dataset_export(inputs: StepInputs) -> StepResult:
    """Export the Clean dataset: the typed columns kept (each one a drop Decision didn't
    take), every new column a Decision accepted (transforms, date Predictors, combinations,
    "was missing" columns), the Split drawn again with its seed, as `part` and its two
    columns beside it, and the profile. The runner writes it, with the run's Lineage and a
    copy of its Run file. Its Artifact holds the kept typed columns' patterns of missing
    together, on the rows the Clean dataset holds."""
    decisions = inputs.run_file["decisions"]
    _check_split_decision(decision_in(decisions, SPLIT_PROPOSAL_ID))
    folder, decided = _typed_columns_of(inputs)
    kept = [name for name in decided if not _is_going_ahead(f"drop:{name}", decisions)]
    made: dict[str, pd.Series] = {}
    records: list[ChangeRecord] = []
    entries: list[LineageEntry] = []
    for proposal in inputs.earlier["transform_proposals"].proposals:
        decision = decision_in(decisions, proposal.id)
        if decision is None or decision.answer not in GOING_AHEAD:
            continue
        change = _kept_change(proposal, decision)
        _check_has_lambda(proposal, change)
        if change["transform"] == "box_cox" and change["lambda"] == 1.0:
            entries.append(_lambda_one_entry(proposal))
            continue
        columns = open_clean_dataset(folder, proposal.columns) | made
        new = transform_row(str(change["transform"])).function(
            columns, proposal, change, proposal.artifact_ids[0])
        kind, settings = _kind_and_settings_of(change)
        _add_new_column(made, records, new.values,
                        replace(new.change_record, kind=kind, settings=settings), kept)
    for proposal in inputs.earlier["column_proposals"].proposals:
        if (proposal.id.startswith(WAS_MISSING_PREFIX)
                and _is_going_ahead(proposal.id, decisions)):
            values, record = _was_missing_column(folder, proposal)
            _add_new_column(made, records, values, record, kept)
    split, options, named = _split_of_typed_columns(inputs, folder)
    for values, record in _split_columns(split, named):
        _add_new_column(made, records, values, record, kept)
    entries.append(_part_entry(named))
    inputs.columns.update(made)
    profile = _profile_artifact(inputs.earlier).data
    columns = open_clean_dataset(folder, kept)
    evidence = _preparation_evidence(inputs, split, options, decided, columns)
    log_rows = _dropped_column_log_rows_of(decided, decisions)
    _log_split(log_rows, inputs, split)
    return StepResult(change_records=records, lineage_entries=entries, log_rows=log_rows,
                      study_items=[
        CleanDatasetToWrite(name=_clean_name_of(inputs), cache_name=folder.name,
                            cached_columns=kept, new_columns=list(made), part=split.part,
                            profile=profile | {"split_cut_dates": split.cut_dates,
                                               "preparation": evidence},
                            split_units=split.units)],
        artifacts=[_missing_patterns_artifact(columns, len(split.part))],
        sizes={"n": len(split.part), "c": len(decided)})


@dataclass(frozen=True, kw_only=True)
class _TrainingColumn:
    """Summarize one typed column across chunks. Omit shares beyond the level budget."""

    kind: str
    missing: int = 0
    present: int = 0
    total: float = 0.0
    minimum: float = math.inf
    maximum: float = -math.inf
    counts: dict[str, int] | None = field(default_factory=dict)

    def add(self, values: pd.Series) -> _TrainingColumn:
        """Count only observed Training levels, even with a shared category dictionary."""
        present = values.count()
        updated = replace(self, missing=self.missing + int(len(values) - present),
                          present=self.present + int(present))
        if self.kind in NUMBER_TYPES and present:
            return replace(updated, total=self.total + float(values.sum()),
                           minimum=min(self.minimum, float(values.min())),
                           maximum=max(self.maximum, float(values.max())))
        if self.kind in ("categorical", "boolean", "ordinal") and self.counts is not None:
            combined = self.counts.copy()
            counts = values.value_counts(sort=False)
            for level, count in counts[counts > 0].items():
                key = str(level)
                combined[key] = combined.get(key, 0) + int(count)
                if len(combined) > column_types.MOST_LEVELS_HELD:
                    return replace(updated, counts=None)
            return replace(updated, counts=combined)
        return updated

    def summary(self) -> dict[str, object]:
        """Means and level shares use nonmissing Training values as their denominator."""
        result = {"type": self.kind, "missing": self.missing, "present": self.present}
        if self.kind in NUMBER_TYPES and self.present and math.isfinite(self.total):
            result["mean"] = self.total / self.present
            if math.isfinite(self.maximum - self.minimum):
                result["range"] = self.maximum - self.minimum
        if self.counts:
            result["shares"] = {key: n / self.present for key, n in self.counts.items()}
        return result


def _raw_training(inputs: StepInputs, sources: list[dict[str, object]],
                  options: dict[str, object], decided: dict[str, dict[str, object]],
                  clean: dict[str, object]) -> tuple[dict[str, object] | None, str | None]:
    """Reuse typed summaries when untouched. Otherwise require a stable partition."""
    scripts = inputs.earlier["cleaning_scripts"].cleaning_scripts
    if not scripts and not _data_quality_found(inputs.earlier)["rows_left_out"]:
        return clean, None
    partition = options["partition_column"]
    if options["method"] != "column" or options["hold_out_units"]:
        return None, ("The Split was made after preparation. We cannot tell which Raw rows "
                      "would have been in Training.")
    if (any(partition not in source["columns"] for source in sources)
            or any(partition in script.columns_changed for script in scripts)):
        return None, f"The partition {partition} was absent or changed during cleaning."
    batches = []
    for batch in _batches_read(inputs.earlier):
        batches.append([inputs.study_folder / source["path"] for source in batch["sources"]])
    return _raw_training_pass(batches, partition, options["partition_map"], decided)


def _raw_training_pass(batches: list[list[Path]], partition: str, mapping: dict[str, list[str]],
                       decided: dict[str, dict[str, object]]
                       ) -> tuple[dict[str, object] | None, str | None]:
    """Read each batch once and compare only columns covering all Raw Training rows."""
    known = list(chain.from_iterable(mapping.values()))
    summaries = {}
    rows = 0
    for paths in batches:
        for _, chunk in raw_chunks(paths):
            values = typed_column(chunk[partition], decided[partition])
            codes, levels = codes_and_levels(values)
            labels = pd.Index(levels)
            if not labels.isin(known)[codes].all():
                return None, (f"Some Raw rows belong to groups in {partition} that the Split "
                              "does not assign to any part.")
            mask = labels.isin(mapping["training"])[codes]
            rows += int(mask.sum())
            for name in chunk.columns.intersection(decided):
                if name not in summaries:
                    summaries[name] = _TrainingColumn(kind=decided[name]["type"])
                typed = typed_column(chunk[name][mask], decided[name])
                summaries[name] = summaries[name].add(typed)
    complete = {}
    incomplete = {}
    for name, summary in summaries.items():
        covered = summary.present + summary.missing
        if covered == rows:
            complete[name] = summary.summary()
        else:
            incomplete[name] = {"covered_rows": covered,
                                "reason": "Some Raw Training rows came from source files "
                                          "without this column."}
    return {"rows": rows, "columns": complete, "incomplete": incomplete}, None


def _preparation_evidence(inputs: StepInputs, split: Split, options: dict[str, object],
                          decided: dict[str, dict[str, object]], columns: dict[str, pd.Series]
                          ) -> dict[str, object]:
    """Keep overall counts and decisions separate from comparable Training statistics."""
    sources = []
    profiles = []
    fields = ("column", "rows", "rows_checked", "missing", "proposed_type", "failed")
    for batch in _batches_read(inputs.earlier):
        sources.extend(batch["sources"])
        for profile in batch["profiles"]:
            counts = {key: profile[key] for key in fields}
            profiles.append(counts | {"batch": batch["batch"]})
    rules = artifact_of(inputs.earlier["data_quality"], QUALITY_RULES_ID).data
    training = (split.part == "training").to_numpy() & ~split.left_out
    summaries = {}
    for name, values in columns.items():
        summary = _TrainingColumn(kind=decided[name]["type"])
        summaries[name] = summary.add(values[training]).summary()
    clean = {"rows": int(training.sum()), "columns": summaries}
    raw, reason = _raw_training(inputs, sources, options, decided, clean)
    is_read_again = raw is not None and raw is not clean
    sources, changed = _sources_read_last(inputs, sources, decided, is_read_again)
    scripts = inputs.earlier["cleaning_scripts"].cleaning_scripts
    exclusions = rules.rename(columns={"failing rows": "excluded"})
    return {"sources": sources, "raw_files_changed": changed, "raw_profiles": profiles,
            "scripts": [_script_without_text(script) for script in scripts],
            "decisions": inputs.run_file["decisions"], "types": decided,
            "quality_rules": exclusions.to_dict("records"),
            "quality": _data_quality_found(inputs.earlier), "clean_rows": len(split.part),
            "split": options, "parts": split.part.value_counts().to_dict(),
            "split_left_out": int(split.left_out.sum()),
            "training": {RAW_FOLDER: raw, "clean": clean, "reason": reason}}


def _sources_read_last(inputs: StepInputs, sources: list[dict[str, object]],
                       decided: dict[str, dict[str, object]], is_read_again: bool
                       ) -> tuple[list[dict[str, object]], list[str]]:
    """`sources` with the files the Clean dataset's columns were read from, and the path in
    the Study of each file that differs between two of prepare's reads: its first, the ones the
    typed columns were written from, and, where `is_read_again`, the comparison with the Raw
    data just made."""
    last = [source["files"] for source in sources]
    readings = []
    for name in (_typed_columns_name(inputs.earlier, decided),
                 str(_data_quality_found(inputs.earlier)["typed_columns"])):
        files = read_raw_files(inputs.study_folder / name)
        if files is not None:
            last = files
            readings.append(files)
    if is_read_again:
        readings.append(raw_files_of([inputs.study_folder / source["path"]
                                      for source in sources]))
    changed = set()
    for files_read in readings:
        for source, files in zip(sources, files_read, strict=True):
            first = raw_file_hashes(source["path"], source["files"])
            later = raw_file_hashes(source["path"], files)
            changed.update(name for name in first.keys() | later.keys()
                           if first.get(name) != later.get(name))
    return ([source | {"files": files} for source, files in zip(sources, last, strict=True)],
            sorted(changed))


def _script_without_text(record: CleaningScriptRecord) -> dict[str, object]:
    """A Cleaning script's record without its text, which the Lineage keeps."""
    history = asdict(record)
    del history["text"]
    return history


def _missing_patterns_artifact(columns: dict[str, pd.Series], rows: int) -> ArtifactData:
    """The most common patterns of the Clean dataset's read columns missing together, on its
    rows, each with its rows (`missing_data.missing_patterns`)."""
    return ArtifactData(
        id=MISSING_PATTERNS_ID, kind="table", title="Columns missing together",
        caption=(f"The {MOST_PATTERNS} most common sets of columns missing on the same rows, "
                 "most rows first, of the columns read into the Clean dataset: each row is "
                 "counted once, under the set of every column it misses, and a row missing "
                 "none is in no set."),
        n=rows, data=missing_patterns(columns))


# --- Data quality ----------------------------------------------------------------------------


def _check_failing_rules(entries: list[dict[str, object]], counts: list[int]) -> None:
    """Refuse the run where a row fails a data quality rule marked "refuse", naming the rule
    and its failing rows."""
    for entry, count in zip(entries, counts, strict=True):
        if entry["if_failing"] == "refuse" and count > 0:
            refuse(f'The data quality rule "{entry["rule"]}" is marked "refuse" in '
                   f"quality_rules, and it fails on {count_of(count, 'row')}, so the run "
                   "stops here. Correct those rows with a Cleaning script, change the rule, "
                   'or mark it "leave_out" to leave its failing rows out with a count, and '
                   "call run.go() again.")


def _data_quality_artifacts(entries: list[dict[str, object]],
                            rules: list[quality.QualityRule], counts: list[int],
                            found: dict[str, object]) -> list[ArtifactData]:
    """The data quality step's two Artifacts: each rule with its failing rows, and what
    `found`: the rows checked, the duplicate rows, each Unit key's repeats, the rows left out
    and kept, and the typed columns the later steps read."""
    rows = int(found["rows"])
    return [
        ArtifactData(
            id=QUALITY_RULES_ID, kind="table",
            title="Each data quality rule, checked on every row",
            caption="Each rule in the Run file's quality_rules: what it does with a failing "
                    "row (leave_out or refuse), the columns it reads, its failing rows, and "
                    "what was done with them. A row missing a value a comparison reads "
                    "doesn't fail it.",
            n=rows, data=_quality_rules_table(entries, rules, counts)),
        ArtifactData(
            id=DATA_QUALITY_ID, kind="test result",
            title="The duplicate rows, repeated Unit keys and rows left out",
            caption="The rows checked; the exact duplicate rows, each repeating an earlier row "
                    "in every column; the rows that repeat each Unit key, not counting "
                    "duplicate rows; the rows left out of the Clean dataset and the rows "
                    "kept; and the folder in the Study holding the columns the later steps "
                    "read, each read as its type, without the rows left out.",
            n=rows, data=found)]


def _removal_log_rows_of(rules: list[quality.QualityRule], counts: list[int],
                  found: dict[str, object], decisions: dict[str, dict[str, object]]
                  ) -> list[LogRow]:
    """A run log row for each cause that left rows out: each of `rules` with the rows that fail
    it (`counts`), and each of the step's Proposals that went ahead, with what it `found`."""
    rows: list[LogRow] = []
    for rule, count in zip(rules, counts, strict=True):
        if count > 0:
            record_action(rows, "rows_removed", by=PERSON, evidence=DATA_QUALITY_ID,
                          parameters={"cause": rule.text, "rows": count},
                          reason=f"They fail the data quality rule {rule.text}, which the Run "
                                 'file marks "leave_out".')
    repeated = {DUPLICATES_ID: ("in every column", found["duplicate_rows"])}
    for column, count in found["repeated_unit_keys"].items():
        repeated[f"{REPEATED_KEY_PREFIX}{column}"] = f"in {column}", count
    for cause, (where, count) in repeated.items():
        if count > 0 and _is_going_ahead(cause, decisions):
            settled = settled_text(decision_in(decisions, cause),
                                   "the Proposal to leave them out")
            record_action(rows, "rows_removed", by=PERSON, evidence=DATA_QUALITY_ID,
                          parameters={"cause": cause, "rows": count},
                          reason=f"Each repeats an earlier row {where}. {settled}")
    return rows


def _quality_rules_table(entries: list[dict[str, object]], rules: list[quality.QualityRule],
                         counts: list[int]) -> pd.DataFrame:
    """One row per data quality rule: its text, what it does with a failing row, the columns
    it reads, its failing rows, and what was done with them."""
    table_rows = []
    for entry, rule, count in zip(entries, rules, counts, strict=True):
        done = "none failed"
        if count > 0:
            done = f"{count_of(count, 'row')} left out"
        table_rows.append({"rule": rule.text, "if_failing": entry["if_failing"],
                           "columns": "; ".join(rule.columns), "failing rows": count,
                           "done": done})
    return pd.DataFrame(table_rows,
                        columns=["rule", "if_failing", "columns", "failing rows", "done"])


def _duplicates_proposal(count: int) -> Proposal:
    """The Proposal to leave the exact duplicate rows out of the Clean dataset."""
    return Proposal(
        id=DUPLICATES_ID, step="data_quality", columns=[],
        change={"leave_out_rows": count},
        evidence=f"{count_of(count, 'duplicate row')} found: each repeats an earlier row in "
                 "every column, a missing value matching a missing one. Accepted, each is left "
                 "out of the Clean dataset and the first row it copies is kept; rejected, "
                 "every copy is kept.",
        artifact_ids=[DATA_QUALITY_ID])


def _repeated_key_proposal(column: str, count: int) -> Proposal:
    """The Proposal to leave out the rows that repeat the Unit key `column`, which warns: one
    row per Unit is what a Unit key says, and whether a repeat is a second line of one Unit or
    a key written wrong is the person's to say."""
    return Proposal(
        id=f"{REPEATED_KEY_PREFIX}{column}", step="data_quality", columns=[column],
        change={"leave_out_rows": count},
        evidence=f"{column} repeats on {count_of(count, 'row')}: each holds a {column} an "
                 "earlier row holds, though the two differ in another column (a duplicate "
                 "row isn't counted here). Accepted, each such row is left out of the Clean "
                 "dataset and each Unit's first row kept; rejected, every row is kept, and "
                 f"{column} names some Units on more than one row.",
        artifact_ids=[DATA_QUALITY_ID],
        warn=[f"{column} was accepted as the Unit key, which names one row per Unit, yet "
              f"the key repeats on {count_of(count, 'row')}. Leaving those rows out keeps "
              "only each Unit's first row, so say why in your Decision."])


def _unit_keys_of(earlier: dict[str, StepResult],
                  decisions: dict[str, dict[str, object]]) -> list[str]:
    """Each column accepted as a Unit key at step 4, each naming one row per Unit: the one
    reader of them in a prepare run (`run_plan.unit_keys_of` reads them, and the Split's, in
    the Run file a Clean dataset copied)."""
    return [proposal.columns[0] for proposal in earlier["column_proposals"].proposals
            if proposal.id.startswith(UNIT_KEY_PREFIX)
            and _is_going_ahead(proposal.id, decisions)]


def _kept_rows_name(typed_name: str, run_file: dict[str, object],
                    proposals: list[Proposal], version: str = "") -> str:
    """The name of the typed columns `typed_name` without the rows the data quality step left
    out, `<typed_name>-kept-<digits>`, the digits from the fingerprint of what chose them: the
    rules, which of the step's Proposals went ahead, and `version`, the Toolbox's unless
    named."""
    chosen = {proposal.id: _is_going_ahead(proposal.id, run_file["decisions"])
              for proposal in proposals}
    fingerprint = fingerprint_of(KEPT_ROWS, [typed_name],
                                 {"quality_rules": run_file["quality_rules"],
                                  "decisions": chosen},
                                 version or toolbox_version(), earlier_fingerprint="")
    return f"{typed_name}-{KEPT_ROWS}-{fingerprint[:NAME_DIGITS]}"


def _rows_kept(chunks: Iterable[pd.DataFrame], left_out: np.ndarray) -> Iterator[pd.DataFrame]:
    """Each chunk of `chunks` without the rows `left_out` marks, counted from the first
    chunk's first row. A row past its end, in Raw data that grew since it was made, is kept."""
    start = 0
    for chunk in chunks:
        end = start + len(chunk)
        marked = left_out[start:end]
        yield chunk[~np.pad(marked, (0, len(chunk) - len(marked)))]
        start = end


# --- Where the data is ------------------------------------------------------------------------


def _batch_of(batch_folders: list[str]) -> str | None:
    """The Batch folder a step reads, as the runner narrows the Run file to one, or None
    where the run names none."""
    if len(batch_folders) > 1:
        raise ValueError("A step that reads Batch folders is called once for each, so the "
                         f"runner gives it one, not {len(batch_folders)}.")
    if len(batch_folders) == 0:
        return None
    return batch_folders[0]


def _source_path(study_folder: Path, batch: str | None, source: str) -> Path:
    """Where the Raw data source `source` is: in the Study's raw/ folder, or in its Split
    folder `batch` there."""
    if batch is None:
        return study_folder / RAW_FOLDER / source
    return study_folder / RAW_FOLDER / batch / source


def _with_batch(artifact_id: str, batch: str | None) -> str:
    """`artifact_id`, with the Batch folder `batch` at its end where there is one, so each
    batch's Artifact has its own id."""
    if batch is None:
        return artifact_id
    return artifact_id_of(artifact_id, batch)


def _chunks_noted(stream: Iterable[tuple[str, pd.DataFrame]],
                  noted: dict[str, _SourceRead]) -> Iterator[pd.DataFrame]:
    """Each chunk of `stream`, while `noted` counts each source's rows and keeps its
    columns."""
    for source, chunk in stream:
        if source not in noted:
            noted[source] = _SourceRead(rows=0, columns=list(chunk.columns))
        noted[source] = replace(noted[source], rows=noted[source].rows + len(chunk))
        yield chunk


def _chunks_only(stream: Iterable[tuple[str, pd.DataFrame]]) -> Iterator[pd.DataFrame]:
    """Each chunk of `stream`, without its source's name."""
    for _, chunk in stream:
        yield chunk


def _batches_read(earlier: dict[str, StepResult]) -> list[dict[str, object]]:
    """What step 1 read of each batch: its Batch folder (None for none), its sources, each
    with its path in the Study, rows and columns, and its profiles."""
    return [artifact.data for artifact in earlier["raw_data_profile"].artifacts]


def _chunks_to_type(inputs: StepInputs, decided: dict[str, dict[str, object]]
                    ) -> Iterator[pd.DataFrame]:
    """Each chunk of the cleaned Raw data, to be read as the types `decided`. pandas can read an
    ISO 8601 time with no zone by the zone of a time before it in its chunk. So where a column
    holds such times, the chunks are the same whatever memory is free, and a Replay script,
    which cuts them so too, reads the same times."""
    has_iso_times = any(
        column["type"] in DATE_TYPES
        and column.get("format", DEFAULT_DATE_FORMAT) == DEFAULT_DATE_FORMAT
        for column in decided.values())
    return _chunks_only(_cleaned_stream(inputs.study_folder, inputs.earlier,
                                        cut_alike=has_iso_times))


def _cleaned_stream(study_folder: Path, earlier: dict[str, StepResult], *,
                    cut_alike: bool = False) -> Iterator[tuple[str, pd.DataFrame]]:
    """Each chunk of every batch's Raw data, as its Cleaning script leaves it, with its
    source's path in the Study. Its index holds each row's place in the Raw data
    (`read.source_places`), which the typed columns keep (`read.SOURCE_ROWS_FILE`). With
    `cut_alike`, the chunks are the same whatever memory is free."""
    before = 0
    records = earlier["cleaning_scripts"].cleaning_scripts
    scripts = sorted({record.file_name for record in records})
    for read in _batches_read(earlier):
        paths = {source["source"]: source["path"] for source in read["sources"]}
        files = [study_folder / path for path in paths.values()]
        positions = {source: before + number for number, source in enumerate(paths)}
        before += len(paths)
        for source, chunk in cleaned_raw_chunks(files, study_folder / CLEANING_FOLDER,
                                                scripts, cut_alike=cut_alike):
            chunk.index = source_places(positions[source], chunk.index)
            yield paths[source], chunk


def _dataset_name(earlier: dict[str, StepResult]) -> str:
    """The Clean dataset's name: its first Raw data source's, without its ending and a number
    at its end ("orders.zip" and "staffing-1.csv" give "orders" and "staffing")."""
    first = _batches_read(earlier)[0]["sources"][0]["source"]
    stem = re.sub(r"\.(csv|zip)$", "", first, flags=re.IGNORECASE)
    return re.sub(r"-[0-9]+$", "", stem)


# --- Profiles and types -----------------------------------------------------------------------


def _cleaned_profiles(study_folder: Path,
                      earlier: dict[str, StepResult]) -> list[ColumnProfile]:
    """Each column's profile, as the Cleaning scripts leave the data. Where no script ran and
    there is one batch, that is step 1's profile; otherwise the cleaned data is read again.
    Refused when the sources' columns differ."""
    batches = _batches_read(earlier)
    if len(earlier["cleaning_scripts"].cleaning_scripts) == 0 and len(batches) == 1:
        _check_same_columns({source["path"]: source["columns"]
                             for source in batches[0]["sources"]})
        return [ColumnProfile(**fields) for fields in batches[0]["profiles"]]
    noted: dict[str, _SourceRead] = {}
    profiles = column_profiles(_chunks_noted(_cleaned_stream(study_folder, earlier), noted))
    _check_same_columns({path: entry.columns for path, entry in noted.items()})
    return profiles


def _check_same_columns(columns_by_source: dict[str, list[str]]) -> None:
    """Refuse sources whose columns differ: prepare stacks them into one Clean dataset."""
    sources = list(columns_by_source)
    first = set(columns_by_source[sources[0]])
    for source in sources[1:]:
        columns = set(columns_by_source[source])
        if columns != first:
            only_here = ", ".join(sorted(columns - first)) or "none"
            only_there = ", ".join(sorted(first - columns)) or "none"
            refuse(f"prepare stacks its Raw data sources into one Clean dataset, so they must "
                   f"have the same columns. {source} has columns {sources[0]} hasn't "
                   f"({only_here}), and lacks some it has ({only_there}). Prepare a source "
                   "with other columns in a run of its own, or make them match with a "
                   "Cleaning script.")


def _profiles_of(earlier: dict[str, StepResult]) -> list[ColumnProfile]:
    """Each column's profile, as step 3 read it."""
    return [ColumnProfile(**fields) for fields in _profile_artifact(earlier).data["profiles"]]


def _profile_artifact(earlier: dict[str, StepResult]) -> ArtifactData:
    """Step 3's Artifact of each column's profile."""
    (artifact,) = [artifact for artifact in earlier["type_proposals"].artifacts
                   if artifact.id == PROFILE_ID]
    return artifact


def _rows_of(profiles: list[ColumnProfile]) -> int:
    """The rows the profiles counted."""
    if len(profiles) == 0:
        return 0
    return profiles[0].rows


def _types_form(profiles: list[ColumnProfile],
                decided: dict[str, dict[str, object]] | None = None) -> pd.DataFrame:
    """Make the Types form's rows and preview features for the type offered or confirmed. A
    free-text column's examples are shown by their lengths and openings
    (`_free_text_example_of`), never whole."""
    rows = []
    for profile in profiles:
        share = None
        if profile.values > 0:
            share = math.floor(1000 * profile.parsed / profile.values) / 10
        distinct = number_text(profile.distinct)
        if not profile.distinct_is_exact:
            distinct = f"{distinct} or more"
        row = {"column": profile.column, "proposed_type": profile.proposed_type,
               "share_parsed": share, "rows_checked": profile.rows_checked,
               "missing_markers": "; ".join(profile.missing_markers),
               "distinct": distinct}
        column_type = profile.proposed_type
        if decided is not None:
            column_type = str(decided[profile.column]["type"])
            row["confirmed_type"] = column_type
        examples = profile.examples
        if column_type == TEXT_TYPE:
            examples = [_free_text_example_of(example) for example in examples]
        row["examples"] = "; ".join(examples)
        row["will get"] = "; ".join(
            f"{entry.name} ({_FEATURE_STATUS[entry.default]})"
            for entry in FEATURE_CATALOG if column_type in entry.column_types
        )
        rows.append(row)
    columns = ["column", "proposed_type", "share_parsed", "rows_checked",
               "missing_markers", "distinct", "examples"]
    if decided is not None:
        columns.append("confirmed_type")
    return pd.DataFrame(rows, columns=[*columns, "will get"])


def _free_text_example_of(value: str) -> str:
    """How the Types form shows one free-text example: its length in characters and words
    and its first `FREE_TEXT_OPENING` characters, "55 characters, 11 words: \"Arrived late,
    the box was crushed on one\"...", never the whole of a longer value."""
    opening = f'"{value[:FREE_TEXT_OPENING]}"'
    if len(value) > FREE_TEXT_OPENING:
        opening += "..."
    words = count_of(len(value.split()), "word")
    return f"{count_of(len(value), 'character')}, {words}: {opening}"


def _kind_hint_sentence(profile: ColumnProfile, kind: str) -> str:
    """A sentence for a column tagged in the Dashboard as a kind its values don't read as;
    empty where they agree."""
    if profile.proposed_type in KIND_TYPES[kind]:
        return ""
    return (f" You tagged {profile.column} as a {kind} column, but its values read as "
            f"{profile.proposed_type}, so that is what is proposed. If the tag is right, "
            "change this Proposal to the type you mean.")


def _is_going_ahead(proposal_id: str, decisions: dict[str, dict[str, object]]) -> bool:
    """Whether a Decision accepted (or changed) the Proposal `proposal_id`."""
    decision = decision_in(decisions, proposal_id)
    return decision is not None and decision.answer in GOING_AHEAD


def _decided_types(profiles: list[ColumnProfile],
                   decisions: dict[str, dict[str, object]]) -> dict[str, dict[str, object]]:
    """Each column's decided type, as the column cache reads it, its missing markers merged
    in from its `missing:` Decision."""
    decided = {}
    for profile in profiles:
        column_type = _decided_type(profile, decision_in(decisions, f"type:{profile.column}"))
        markers = _decided_markers(profile, decision_in(decisions,
                                                        f"missing:{profile.column}"))
        if len(markers) > 0:
            column_type["missing"] = markers
        decided[profile.column] = column_type
    return decided


def _decided_type(profile: ColumnProfile, decision: Decision) -> dict[str, object]:
    """The type `decision` kept for the column of `profile`: the Proposal's as it was; text as
    written when it was rejected; or the type it was changed to, by its name ("integer"), an
    ordinal's order (a list of levels) or the whole type (such as {"type": "date", "format":
    "%d/%m/%Y"})."""
    if decision.answer == "accept":
        return dict(profile.change)
    if decision.answer == "reject":
        return {"type": TEXT_TYPE}
    value = decision.new_value
    if isinstance(value, str):
        return {**profile.change, "type": value}
    if isinstance(value, list):
        return {**profile.change, "type": "ordinal", "order": list(value)}
    if isinstance(value, dict):
        return dict(value)
    refuse(f"type:{profile.column} was changed to {json.dumps(value)}, which isn't a type. "
           f'Decide it again with a type\'s name, such as run.decide("type:{profile.column}", '
           '"integer"), an ordinal\'s levels in order, or the whole type, such as '
           '{"type": "date", "format": "%d/%m/%Y"}.')


def _decided_markers(profile: ColumnProfile, decision: Decision | None) -> list[str]:
    """The missing markers `decision` kept for the column of `profile`: none where it has no
    such Proposal or rejected it."""
    if decision is None or decision.answer == "reject":
        return []
    if decision.answer == "accept":
        return list(profile.missing_markers)
    value = decision.new_value
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(marker) for marker in value]
    refuse(f"missing:{profile.column} was changed to {json.dumps(value)}, which isn't a list "
           f'of values. Decide it again with the values that mean missing, such as '
           f'run.decide("missing:{profile.column}", ["N/A", "-"]).')


def _type_text(column_type: dict[str, object]) -> str:
    """A decided type in words, with its format, the characters removed and its order."""
    text = TYPE_WORDS.get(str(column_type["type"]), str(column_type["type"]))
    if "format" in column_type:
        text += f" in the format {column_type['format']}"
    if len(column_type.get("strip", [])) > 0:
        text += f", once {' and '.join(column_type['strip'])} are removed"
    if len(column_type.get("order", [])) > 0:
        text += f", in the order {', '.join(column_type['order'])}"
    return text


def _cast_entries(profiles: list[ColumnProfile], decided: dict[str, dict[str, object]],
                  decisions: dict[str, dict[str, object]]) -> list[LineageEntry]:
    """A Lineage entry for each column read as the type its Decision kept, and for each
    column's accepted missing markers. A rejected type's "left as it was" entry is the
    runner's."""
    entries = []
    for profile in profiles:
        column = profile.column
        decision = decision_in(decisions, f"type:{column}")
        if decision.answer == "reject":
            continue
        entries.append(LineageEntry(
            column=column, step="type_proposals", raw_columns=[column],
            reason=f"Read from its text as {_type_text(decided[column])}; a value that "
                   "doesn't read as one is missing.",
            artifact_id=TYPES_FORM_ID, decision_id=f"type:{column}",
            accepted_in_bulk=decision.made_in_bulk))
        markers = decision_in(decisions, f"missing:{column}")
        if markers is not None and markers.answer in GOING_AHEAD:
            entries.append(LineageEntry(
                column=column, step="type_proposals", raw_columns=[column],
                reason=f"{', '.join(decided[column].get('missing', []))} read as missing, "
                       "like NULL and empty.",
                artifact_id=TYPES_FORM_ID, decision_id=f"missing:{column}",
                accepted_in_bulk=markers.made_in_bulk))
    return entries


def _type_log_rows_of(profiles: list[ColumnProfile], decided: dict[str, dict[str, object]],
               decisions: dict[str, dict[str, object]]) -> list[LogRow]:
    """A run log row for the type each column is read as, `decided`, and how that was chosen."""
    rows: list[LogRow] = []
    for profile in profiles:
        proposal_id = f"type:{profile.column}"
        decision = decision_in(decisions, proposal_id)
        settled = settled_text(decision, "the type proposed from its values")
        if decision.answer == "reject":
            settled = f"{settled} So it is read as text, as written."
        record_action(rows, "type_chosen", by=PERSON, column=profile.column,
                      evidence=TYPES_FORM_ID, reason=settled,
                      parameters={"type": decided[profile.column], "proposal": proposal_id})
    return rows


def _typed_columns_name(earlier: dict[str, StepResult],
                        decided: dict[str, dict[str, object]], version: str = "") -> str:
    """The typed columns' folder name in the Study, `typed-columns-<dataset>-<digits>`, the
    digits from the fingerprint of what they are made from: the Raw data sources, each
    Cleaning script and its hash, each column's decided type and `version`, the Toolbox's
    unless named. The same data and Decisions give the same name, so a run finds them again
    and never reads another's."""
    sources = []
    for read in _batches_read(earlier):
        sources += [source["path"] for source in read["sources"]]
    scripts = [f"{record.file_name} {record.script_hash}"
               for record in earlier["cleaning_scripts"].cleaning_scripts]
    fingerprint = fingerprint_of(TYPED_COLUMNS, sources + scripts, {"column_types": decided},
                                 version or toolbox_version(), earlier_fingerprint="")
    return f"{TYPED_COLUMNS}-{_dataset_name(earlier)}-{fingerprint[:NAME_DIGITS]}"


def _typed_columns_to_write(inputs: StepInputs, name: str, chunks: Iterable[pd.DataFrame],
                            decided: dict[str, dict[str, object]]) -> ColumnCacheToWrite:
    """The typed columns `name` for the runner to write from `chunks`, with the Raw data they
    are read from."""
    sources = []
    for read in _batches_read(inputs.earlier):
        sources.extend(read["sources"])
    return ColumnCacheToWrite(
        name=name, chunks=chunks, column_types=decided,
        sources=[inputs.study_folder / source["path"] for source in sources],
        raw_files=[source["files"] for source in sources])


def _typed_columns_of(inputs: StepInputs) -> tuple[Path, dict[str, dict[str, object]]]:
    """The typed columns' folder the steps after the data quality step read, which step 4 had
    the runner write, or step 5 without the rows it left out; and each column's decided
    type. Refused when the folder is gone."""
    decided = _decided_types(_profiles_of(inputs.earlier), inputs.run_file["decisions"])
    name = str(_data_quality_found(inputs.earlier)["typed_columns"])
    return _column_folder(inputs, name, "data_quality"), decided


def _data_quality_found(earlier: dict[str, StepResult]) -> dict[str, object]:
    """What the data quality step found and chose, as its `profile:data-quality` holds it:
    among them the typed columns the later steps read and the seed a run picks."""
    (found,) = [artifact.data for artifact in earlier["data_quality"].artifacts
                if artifact.id == DATA_QUALITY_ID]
    return found


def _column_folder(inputs: StepInputs, name: str, step: str) -> Path:
    """The typed columns' folder `name` in the Study, which `step` had the runner write;
    refused when it is gone."""
    folder = inputs.study_folder / name
    if not is_column_folder(folder):
        refuse(f"The typed columns this run read, {folder.name}, are no longer in the Study. "
               f"Delete checkpoints/{step}.json in the run's folder, and call run.go() "
               "again: it reads them again.")
    return folder


def _picked_seed(earlier: dict[str, StepResult]) -> int:
    """The seed a run picks where the Run file names none, which the data quality step
    recorded: the digits ending the name its typed columns have under SEED_VERSION, so the
    same data and Decisions draw the same under every version of the Toolbox."""
    return int(_data_quality_found(earlier)["picked_seed"])


# --- Columns: drops, gaps and roles -----------------------------------------------------------


def _drop_proposals(profile: ColumnProfile) -> list[Proposal]:
    """`drop:<column>` for a column with no value present, or the same value in every row."""
    column = profile.column
    if profile.values == 0:
        evidence = (f"Every one of {column}'s {number_text(profile.rows)} values is missing, "
                    "so it holds nothing to analyse. Accepting leaves it out of the Clean "
                    "dataset; rejecting keeps it.")
    elif profile.is_constant:
        value = list(profile.top_levels)[0]
        evidence = (f'Every value present in {column} is "{value}" '
                    f"({number_text(profile.values)} rows), so it can't tell one row from "
                    "another. Accepting leaves it out of the Clean dataset; rejecting keeps "
                    "it.")
    else:
        return []
    return [Proposal(id=f"drop:{column}", step="column_proposals", columns=[column],
                     change={"drop": True}, evidence=evidence)]


def _missing_rows(profile: ColumnProfile) -> int:
    """The rows of a column missing once its type is read: NULL or empty, a missing marker,
    or a value that doesn't read as its proposed type."""
    return profile.missing + sum(profile.missing_markers.values()) + profile.failed


def _was_missing_proposals(profile: ColumnProfile,
                           column_type: dict[str, object]) -> list[Proposal]:
    """`was_missing:<column>` for a column with at least 1% of its rows missing once read
    (but an identifier, or one with nothing or one value present), of the rows checked."""
    column = profile.column
    missing = _missing_rows(profile)
    rows = profile.rows_checked
    if rows == 0 or missing < WAS_MISSING_SHARE * rows:
        return []
    if profile.values == 0 or profile.is_constant or column_type["type"] == "identifier":
        return []
    opening = f"{number_text(missing)} of {column}'s {number_text(rows)} rows"
    sample = column_types.sample_sentence(column, rows, profile.rows)
    if sample != "":
        opening = f"{sample} {number_text(missing)} of the {number_text(rows)} rows checked"
    return [Proposal(
        id=f"{WAS_MISSING_PREFIX}{column}", step="column_proposals", columns=[column],
        change={"new_column": f"{column}_was_missing"},
        evidence=f"{opening} ({percent_text(missing / rows)}, 1% or more) are missing "
                 "once its type is read: NULL or empty, a missing marker, or a value that "
                 "doesn't read as its type. Accepting makes a yes/no column beside it, "
                 f"{column}_was_missing, true where {column} is missing, so a model can "
                 "learn from which rows lack a value, which can matter in itself. "
                 f"{column} keeps its missing values.")]


def _is_role_kept(proposal: Proposal, decided_type: str) -> bool:
    """Whether a role Proposal still fits its column's decided type: a Unit key an
    identifier, a Grouping column and its top levels a categorical column."""
    if proposal.id.startswith(UNIT_KEY_PREFIX):
        return decided_type == "identifier"
    return decided_type == "categorical"


def _column_summary(profiles: list[ColumnProfile],
                    decided: dict[str, dict[str, object]]) -> pd.DataFrame:
    """The column step's Artifact: each column once its type is decided."""
    rows = []
    for profile in profiles:
        missing = _missing_rows(profile)
        share = None
        if profile.rows_checked > 0:
            share = round(missing / profile.rows_checked, 4)
        rows.append({"column": profile.column,
                     "decided_type": decided[profile.column]["type"],
                     "rows": profile.rows, "rows_checked": profile.rows_checked,
                     "missing": missing, "missing_share": share,
                     "distinct": profile.distinct, "constant": profile.is_constant,
                     "identifier": decided[profile.column]["type"] == "identifier"})
    return pd.DataFrame(rows, columns=["column", "decided_type", "rows", "rows_checked",
                                       "missing", "missing_share", "distinct", "constant",
                                       "identifier"])


def _predictors_of(decided: dict[str, dict[str, object]],
                   decisions: dict[str, dict[str, object]]) -> list[str]:
    """The columns offered as Predictors: each kept (no drop accepted), but an identifier
    and a Unit key."""
    predictors = []
    for name, column_type in decided.items():
        if _is_going_ahead(f"drop:{name}", decisions) or column_type["type"] == "identifier":
            continue
        if _is_going_ahead(f"{UNIT_KEY_PREFIX}{name}", decisions):
            continue
        predictors.append(name)
    return predictors


def _date_table(columns: dict[str, pd.Series], dates: list[str]) -> pd.DataFrame:
    """Each date column's first and last date and the rows that hold one."""
    rows = []
    for name in dates:
        values = columns[name]
        present = int(values.notna().sum())
        first = None
        last = None
        if present > 0:
            first = f"{values.min():%Y-%m-%d}"
            last = f"{values.max():%Y-%m-%d}"
        rows.append({"column": name, "first_date": first, "last_date": last,
                     "rows_present": present})
    return pd.DataFrame(rows, columns=["column", "first_date", "last_date", "rows_present"])


def _histogram_bins(folder: Path, decided: dict[str, dict[str, object]]) -> pd.DataFrame:
    """The bins of each number and date column's histogram (`cache.histogram_of`), in the
    typed columns' order, read a column at a time from the typed columns in `folder`: each
    bin's start and end, its rows, what the bins measure (the column, or a date's days since
    its first day) and how they were chosen."""
    tables = []
    for name, column_type in decided.items():
        if column_type["type"] in MEASURE_TYPES:
            histogram = histogram_of(cached_column(folder, name))
            measured_as = name
        elif column_type["type"] in DATE_TYPES:
            histogram, measured_as = _days_histogram(cached_column(folder, name))
        else:
            continue
        tables.append(pd.DataFrame({
            "column": name, "measured as": measured_as, "bin start": histogram.edges[:-1],
            "bin end": histogram.edges[1:], "rows": histogram.counts, "bins": histogram.rule}))
    if len(tables) == 0:
        return pd.DataFrame(columns=HISTOGRAM_COLUMNS)
    return pd.concat(tables, ignore_index=True)


def _days_histogram(dates: np.ndarray) -> tuple[Histogram, str]:
    """The histogram of a cached date column, `dates`, read as days since its first day,
    and what its bins measure, such as "days since 2024-01-01"."""
    days = np.full(len(dates), np.nan)
    for start in range(0, len(dates), SLICE_ROWS):
        part = np.asarray(dates[start:start + SLICE_ROWS])
        seconds = part.astype("datetime64[s]").astype(np.int64)
        days[start:start + SLICE_ROWS] = np.where(np.isnat(part), np.nan,
                                                  seconds / DAY_SECONDS)
    histogram = histogram_of(days)
    if histogram.n == 0:
        return histogram, "days"
    first_day = math.floor(histogram.edges[0])
    shifted = replace(histogram, edges=histogram.edges - first_day)
    return shifted, f"days since {np.datetime64(first_day, 'D')}"


# --- The Split --------------------------------------------------------------------------------


def _strata_of(options: dict[str, object], inputs: StepInputs) -> list[str]:
    """The Split's strata: the Run file's `strata`, or else the Grouping columns."""
    if options["strata"] is not None:
        return list(options["strata"])
    return _grouping_columns_of(inputs)


def _grouping_columns_of(inputs: StepInputs) -> list[str]:
    """The Grouping columns: those the Run file names, then each a `grouping:` Decision
    accepted."""
    grouping = list(inputs.run_file["columns"]["grouping_columns"])
    for proposal_id in inputs.run_file["decisions"]:
        column = proposal_id.removeprefix("grouping:")
        accepted = proposal_id.startswith("grouping:") and _is_going_ahead(
            proposal_id, inputs.run_file["decisions"])
        if accepted and column not in grouping:
            grouping.append(column)
    return grouping


def _split_options(inputs: StepInputs) -> dict[str, object]:
    """The Run file's split section, with the seed picked where it names none, and the Unit
    key an accepted `unit_key:` Decision names where it names none."""
    options = dict(inputs.run_file["split"])
    if options["seed"] is None:
        options["seed"] = _picked_seed(inputs.earlier)
    if options["unit_key"] is None:
        keys = _unit_keys_of(inputs.earlier, inputs.run_file["decisions"])
        if len(keys) > 1:
            refuse(f"More than one column was accepted as the Unit key ({', '.join(keys)}), "
                   "and the Split keeps each Unit's rows in one part, so it needs one. Name "
                   "it in the Run file's split.unit_key.")
        if len(keys) == 1:
            options["unit_key"] = keys[0]
    return options


def _split_warnings(split: Split, date_column: object, dates: list[str]) -> list[str]:
    """The Split Proposal's warnings: where the data has `dates` but the Split names no
    `date_column`, and where the Split kept misses the Run file's balance rule."""
    warn = []
    if date_column is None and len(dates) > 0:
        warn.append(f"The data has dates ({', '.join(dates)}), but the Run file's split names "
                    "no date_column, so the Split leaves time out, and rows recorded close "
                    "together may land in different parts. Name one in split.date_column, or "
                    "accept with your reason why time doesn't matter here: "
                    'run.decide("split", "accept", reason="...").')
    if split.rule_met is False:
        warn.append(f"None of the Split's {split.draws} draws (each a try at dividing the "
                    "rows) met the balance rule of the Run file's split section (its floors "
                    "and rebalance): the Split kept misses it because "
                    f"{joined_as_list(split.rule_failures)}. Loosen the rule there and call "
                    "run.go() again, or accept with your reason why it is close enough: "
                    'run.decide("split", "accept", reason="...").')
    return warn


def _split_of_typed_columns(inputs: StepInputs, folder: Path
                            ) -> tuple[Split, dict[str, object], list[str]]:
    """The Split of the typed columns in `folder`, as the Run file and the Decisions say,
    with the options it was drawn with and the columns it read, which are only those it
    names: the date, the Unit key, the strata, the groups' Predictors and the partition
    column."""
    options = _split_options(inputs)
    strata = _strata_of(options, inputs)
    named = [options["date_column"], options["unit_key"], *strata,
             options["partition_column"]]
    if options["cluster_strata"] is not None:
        named += list(options["cluster_strata"]["predictors"])
    named = list(dict.fromkeys(name for name in named if name is not None))
    columns = open_clean_dataset(folder, named)
    split = split_of(columns, options, grouping_columns=_grouping_columns_of(inputs),
                     check_columns=strata,
                     name=f"split-{_clean_name_of(inputs).removeprefix('clean-')}",
                     duplicate_groups=_kept_duplicate_groups(inputs, folder))
    return split, options, named


def _kept_duplicate_groups(inputs: StepInputs, folder: Path) -> np.ndarray | None:
    """Each row's group of exact duplicate rows in the typed columns in `folder`, where the
    data quality step proposed leaving duplicate rows out and no Decision accepted it, so
    they were kept and the Split keeps each group in one part; None where none was kept."""
    proposed = any(proposal.id == DUPLICATES_ID
                   for proposal in inputs.earlier["data_quality"].proposals)
    if not proposed or _is_going_ahead(DUPLICATES_ID, inputs.run_file["decisions"]):
        return None
    return quality.duplicate_groups(open_clean_dataset(folder))


def _split_evidence(split: Split, counts: pd.Series, named: list[str], block: str) -> str:
    """Why the Split is as it is: each part's rows, the columns it read, how it was drawn,
    and the rows left out. What its Confirmation score means is in its change, under
    CONFIRMATION_SENTENCE_KEY."""
    read = "no column"
    if len(named) > 0:
        read = ", ".join(named)
    evidence = (f"The Training part holds {number_text(counts.get('training', 0))} "
                f"rows, the Validation part {number_text(counts.get('validation', 0))} and "
                f"the Confirmation part {number_text(counts.get('confirmation', 0))}. It read "
                f"{read}, and no other column. Drawn as {method_text(split.method, block)}, "
                f"with the seed {split.seed}.")
    left_out = int(split.left_out.sum())
    if left_out > 0:
        share = percent_text(split.buffer_share_of_training)
        evidence += (f" {number_text(left_out)} rows keep their part but are left out of "
                     f"fitting and scoring, marked in {LEFT_OUT_COLUMN}: "
                     f"{number_text(split.buffer_rows)} beside a held-out span ({share} of "
                     f"the Training part's rows), and "
                     f"{number_text(split.rows_of_units_held_out)} whose Unit sits in another "
                     "part.")
    if split.rule_met is False:
        evidence += (f" None of {split.draws} draws met the balance rule of the Run file's "
                     "split section (its floors and rebalance), so the draw nearest it was "
                     f"kept. It misses the rule because {joined_as_list(split.rule_failures)}.")
    return evidence


def _clean_name_of(inputs: StepInputs) -> str:
    """The Clean dataset's name, with its next version, such as `clean-orders-1`; the Split
    takes the same version, such as `split-orders-1`."""
    return next_version_name(inputs.study_folder,
                                   f"clean-{_dataset_name(inputs.earlier)}")


def _log_split(log_rows: list[LogRow], inputs: StepInputs, split: Split) -> None:
    """Add to `log_rows` how `split` was drawn, as its Proposal has it, and what came of it."""
    (proposal,) = inputs.earlier["split_proposal"].proposals
    drawn = {name: value for name, value in proposal.change.items()
             if name != CONFIRMATION_SENTENCE_KEY}
    settled = settled_text(decision_in(inputs.run_file["decisions"], proposal.id))
    record_action(log_rows, "split_drawn", by=PERSON, evidence=SPLIT_COVERAGE_ID,
                  parameters=drawn | {"rows": split.part.value_counts().to_dict(),
                                      "left_out": int(split.left_out.sum())},
                  reason="The Split was drawn as the Run file's split section says, with its "
                         f"seed. {settled}")


def _part_entry(named: list[str]) -> LineageEntry:
    """The Lineage entry of `part`, which the Split's Decision accepted, made from the
    columns the Split read (`split_of` refuses a Split that reads none)."""
    return LineageEntry(column=PART_COLUMN, step="split_proposal", raw_columns=named,
                        reason="Each row's part of the Split: Training, Validation or "
                               "Confirmation, drawn as the Split's Proposal says.",
                        artifact_id=SPLIT_COVERAGE_ID, decision_id=SPLIT_PROPOSAL_ID)


def _split_columns(split: Split, named: list[str]
                   ) -> list[tuple[pd.Series, ChangeRecord]]:
    """The Split's two columns beside `part`, each with its change record."""
    left_out = ChangeRecord(
        column=LEFT_OUT_COLUMN, raw_columns=named, artifact_id=SPLIT_COVERAGE_ID,
        proposal_id=SPLIT_PROPOSAL_ID,
        reason="So that models skip each row that could carry what is in one part of the Split "
               "into another: a buffer row beside a held-out span, or a row whose Unit sits in "
               "another part. True marks such a row, which keeps its part.")
    weight = ChangeRecord(
        column=WEIGHT_COLUMN, raw_columns=named, artifact_id=SPLIT_COVERAGE_ID,
        proposal_id=SPLIT_PROPOSAL_ID,
        reason="Each row's stratum weight, so a score weighted by it reflects the mix of "
               "strata in all the data; 0 for a row left out.")
    return [(pd.Series(split.left_out, name=LEFT_OUT_COLUMN), left_out),
            (pd.Series(split.weights, name=WEIGHT_COLUMN), weight)]


def _check_split_decision(decision: Decision) -> None:
    """Refuse to export without an accepted Split."""
    if decision.answer == "reject":
        refuse("The Split was rejected, so the Clean dataset can't be exported: Analysis reads "
               "only a Clean dataset divided into its three parts. Change the Run file's split "
               "section and call run.go() for a new Split, or decide it again with "
               'run.decide("split", "accept").')
    if decision.answer == "change":
        refuse("The Split is accepted or rejected, never changed by its Decision: change the "
               "Run file's split section instead, and run.go() proposes it again.")


# --- New columns ------------------------------------------------------------------------------


def _kept_change(proposal: Proposal, decision: Decision) -> dict[str, object]:
    """The change a transform's Decision kept: the Proposal's, or with what the Decision
    changed: a power transform's λ, given as a number, or keys of the change, given as a
    dict."""
    if decision.answer == "accept":
        return dict(proposal.change)
    value = decision.new_value
    if isinstance(value, dict):
        return {**proposal.change, **value}
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    if is_number and "lambda" in proposal.change:
        return {**proposal.change, "lambda": float(value)}
    refuse(f"{proposal.id} was changed to {json.dumps(value)}, which this Proposal can't "
           "take. Decide it again with a λ for a power transform, such as "
           f'run.decide("{proposal.id}", 0.5), or with the keys of its change to replace, '
           f'such as run.decide("{proposal.id}", {{"transform": "yeo_johnson"}}).')


def _check_has_lambda(proposal: Proposal, change: dict[str, object]) -> None:
    """Refuse a power transform whose `change` has no λ: none was fitted to the column, and its
    Decision gives none."""
    if "lambda" in change and change["lambda"] is None:
        refuse(f"No power was fitted to {proposal.columns[0]}, so {proposal.id} has no λ to "
               "make its column with. Decide it again with a λ of your own, such as "
               f'run.decide("{proposal.id}", 0.5), or reject it.')


@dataclass(frozen=True, kw_only=True)
class PreparedChange:
    """How prepare made a column: the Proposal behind it, the change its Decision kept, such as
    {"transform": "box_cox", "lambda": 0.0}, and whose that change is (`settings_from`): the
    Toolbox's, as proposed, or the person's."""

    proposal: Proposal
    change: dict[str, object]
    settings_from: str


def _kind_and_settings_of(change: dict[str, object]) -> tuple[str, dict[str, object]]:
    """How a `change` prepare made (`_changes_made_of`) made its column, by its name, and what
    it was given, such as "box_cox" and {"lambda": 0.0}."""
    settings = {name: value for name, value in change.items()
                if name not in ("transform", "name")}
    return str(change["transform"]), settings


def _changes_made_of(prepare: dict[str, object], lineage: list[LineageEntry]
                    ) -> dict[str, PreparedChange]:
    """How each column that the prepare run of the Run file `prepare` made was made, by the
    column's name, in the order of its `lineage`."""
    proposals = {entry["id"]: entry for entry in prepare["proposals"]}
    changes = {}
    for entry in lineage:
        decision = decision_in(prepare["decisions"], str(entry.decision_id))
        if entry.left_as_it_was or entry.decision_id not in proposals or decision is None:
            continue
        proposal = Proposal(**proposals[entry.decision_id])
        if "transform" in proposal.change:
            changes[entry.column] = PreparedChange(
                proposal=proposal, change=_kept_change(proposal, decision),
                settings_from=PERSON if decision.answer == "change" else TOOLBOX)
        elif proposal.id.startswith(WAS_MISSING_PREFIX):
            changes[entry.column] = PreparedChange(
                proposal=proposal, change={"transform": WAS_MISSING}, settings_from=TOOLBOX)
    return changes


def _dropped_column_log_rows_of(decided: dict[str, dict[str, object]],
                  decisions: dict[str, dict[str, object]]) -> list[LogRow]:
    """A run log row for each column of `decided` that a Decision left out."""
    rows: list[LogRow] = []
    for name in decided:
        if _is_going_ahead(f"drop:{name}", decisions):
            settled = settled_text(decision_in(decisions, f"drop:{name}"),
                                   "the Proposal to leave it out")
            record_action(rows, "column_left_out", by=PERSON, column=name,
                          evidence=COLUMN_SUMMARY_ID, parameters={"proposal": f"drop:{name}"},
                          reason=f"It holds one value or none. {settled}")
    return rows


def _lambda_one_entry(proposal: Proposal) -> LineageEntry:
    """The "left as it was" entry for a Box–Cox Decision changed to λ 1, which leaves its
    column as it is."""
    column = proposal.columns[0]
    return LineageEntry(column=column, step=proposal.step, raw_columns=[column],
                        reason=f"Its Box–Cox λ was changed to 1, which leaves {column} as it "
                               "is, so no new column was made.",
                        artifact_id=proposal.artifact_ids[0], decision_id=proposal.id,
                        left_as_it_was=True)


def _was_missing_column(folder: Path, proposal: Proposal) -> tuple[pd.Series, ChangeRecord]:
    """The "was missing" column a Decision accepted, true where its column is missing."""
    column = proposal.columns[0]
    name = str(proposal.change["new_column"])
    values = open_clean_dataset(folder, [column])[column].isna().rename(name)
    record = ChangeRecord(column=name, raw_columns=[column], artifact_id=COLUMN_SUMMARY_ID,
                          proposal_id=proposal.id, kind=WAS_MISSING,
                          reason=f"True where {column} is missing, so a model can learn from "
                                 "which rows lack a value.")
    return values, record


def _add_new_column(made: dict[str, pd.Series], records: list[ChangeRecord],
                    values: pd.Series, record: ChangeRecord, kept: list[str]) -> None:
    """Add a new column and its change record to those the export makes; refused where a
    kept column already has its name."""
    if record.column in kept or record.column in made:
        refuse(f"There is already a column named {record.column}, so the new column can't "
               f"take that name. Reject {record.proposal_id}, or rename the column that has "
               "it with a Cleaning script.")
    made[record.column] = values
    records.append(record)


def _cleaning_entries(record: CleaningScriptRecord, columns_read: list[str],
                      artifact_id: str) -> list[LineageEntry]:
    """A Lineage entry for each column the Cleaning script of `record` changed or added."""
    entries = []
    for column in record.columns_changed:
        entries.append(LineageEntry(
            column=column, step="cleaning_scripts", raw_columns=[column],
            artifact_id=artifact_id,
            reason=f"Changed by the Cleaning script {record.file_name}, on the Raw data "
                   f"source {record.raw_source}, before its type was read."))
    for column in record.columns_added:
        entries.append(LineageEntry(
            column=column, step="cleaning_scripts", raw_columns=sorted(columns_read),
            artifact_id=artifact_id,
            reason=f"Added by the Cleaning script {record.file_name}, on the Raw data source "
                   f"{record.raw_source}, from the columns it was given; the script says "
                   "which it reads."))
    return entries


def _cleaning_row(record: CleaningScriptRecord) -> dict[str, object]:
    """One Cleaning script's row in its step's Artifact."""
    return {"file_name": record.file_name, "raw_source": record.raw_source,
            "rows_in": record.rows_in, "rows_out": record.rows_out,
            "columns_added": "; ".join(record.columns_added),
            "columns_removed": "; ".join(record.columns_removed),
            "columns_changed": "; ".join(record.columns_changed)}
