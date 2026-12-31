"""The plain records every step and writer shares.

A step is a plain function from a `StepInputs` to a `StepResult` that writes nothing: it returns
its Proposals, its Artifacts as data, its change records and Lineage entries, its Test ledger
entries and its claims, and one runner writes them all. Every shape a step, the runner and a
Report's writer pass between them is one of these records, so every file codes against one
contract. Each record is a frozen dataclass built by keyword.

The guided search shares its candidates and stage results with the Report and Model cards.
The analysis and chart code share the records that hold the data for the fixed graphs.

Values bound for the Run file (a Proposal's change, a Decision's new value) are JSON values:
text, numbers, true or false, None, and lists and dicts of them.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .text import number_text


@dataclass(frozen=True, kw_only=True)
class ExposureScope:
    """A Target and its Split in dataset order. Row identities must span versions."""

    dataset: str
    target: str | None
    row_ids: list[str | None] | pd.Series | None
    columns: dict[str, pd.Series]
    lineage: list[LineageEntry] | None


@dataclass(frozen=True, kw_only=True)
class Exposure:
    """An earlier Report's run and the evidence for overlap with the current held-out rows.
    `is_own` says that it is the current run, whose Report was written before."""

    run: str
    dataset: str | None = None
    target: str | None = None
    status: str = "unknown"
    is_own: bool = False

# A Source line's `made_by` for a graph a person asked for, not one a step drew.
GRAPH_REQUEST = "Graph request"


@dataclass(frozen=True, kw_only=True)
class Proposal:
    """A change the Toolbox suggests, with the evidence for it, written in the Run file's
    `proposals` list.

    `id` is stable from run to run, such as `type:order_date`, so a Decision keyed by it
    finds it again. `step` names the step that made it. `change` says what would change, as
    JSON values, such as `{"type": "date", "format": "%Y-%m-%d"}`. `evidence` sums up why, in
    a plain sentence, and `artifact_ids` are the Artifacts that show it. A Run plan's Proposal
    also lists its checks: each `refuse` sentence names a column role the
    Toolbox won't run, so the Proposal can't be accepted until it is fixed; each `warn`
    sentence needs a Decision with a reason. `no_longer_made` marks a decided Proposal a later
    pass of its step no longer made: kept with its evidence from the pass that made it, since
    its Decision still stands.
    """

    id: str
    step: str
    columns: list[str]
    change: dict[str, object]
    evidence: str
    artifact_ids: list[str] = field(default_factory=list)
    refuse: list[str] = field(default_factory=list)
    warn: list[str] = field(default_factory=list)
    no_longer_made: bool = False


@dataclass(frozen=True, kw_only=True)
class Decision:
    """The person's answer to a Proposal, written in the Run file's `decisions`, keyed by the
    Proposal's id.

    `answer` is "accept", "change" or "reject"; `new_value` is the changed value, as JSON
    values, for "change" only. `date` is the day it was made, written as 2026-12-03.
    `made_in_bulk` marks a Decision `accept_all` wrote. `stale` marks one whose Proposal's
    evidence has since changed enough to change the Proposal, so it is asked again.
    """

    proposal_id: str
    answer: str
    reason: str
    date: str
    new_value: object = None
    made_in_bulk: bool = False
    stale: bool = False


@dataclass(frozen=True, kw_only=True)
class ChangeRecord:
    """What a step returns for each column it adds or changes; the runner refuses a new or
    changed column without one.

    `column` is the new or changed column; `raw_columns` are the Raw data columns it is made
    from; `reason` says why, in a plain sentence; `artifact_id` is the Artifact that is its
    evidence; `proposal_id` is the Proposal whose Decision accepted it. For a column a script
    can make again from those, `kind` is how it was made, by the name in
    `suite_transforms.TRANSFORMS` or "was_missing", and `settings` what that was given.
    """

    column: str
    raw_columns: list[str]
    reason: str
    artifact_id: str
    proposal_id: str
    kind: str = ""
    settings: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class LineageEntry:
    """One step in a Predictor's Lineage, back to its Raw data columns: a cast, a
    cleaning, a transform, a combination, a pruning, or leaving it as it was.

    `decision_id` is the id of the Proposal whose Decision accepted the step, which is also
    the key its Decision is written under; `artifact_id` is its evidence. `left_as_it_was`
    marks an entry where a Proposal offered a change and the Decision declined it.
    `accepted_in_bulk` marks one whose Decision `accept_all` wrote.
    """

    column: str
    step: str
    reason: str
    raw_columns: list[str]
    artifact_id: str | None = None
    decision_id: str | None = None
    left_as_it_was: bool = False
    accepted_in_bulk: bool = False


@dataclass(frozen=True, kw_only=True)
class RawFileRecord:
    """One Raw data file as it was read: the `source` it belongs to, a CSV file, a zip or a
    folder of CSV files; its own `name`; its size in `bytes`; and the SHA-256 of its bytes."""

    source: str
    name: str
    bytes: int
    sha256: str


@dataclass(frozen=True, kw_only=True)
class CleaningScriptRecord:
    """What the Lineage records of one Cleaning script run on one Raw data source:
    its file name, such as `orders-1.py`, and the hash of its text, `script_hash`; the rows
    that went in and came out; the columns it added, removed or changed; and its `text` as it
    ran, empty in a record an older version wrote."""

    file_name: str
    script_hash: str
    raw_source: str
    rows_in: int
    rows_out: int
    columns_added: list[str] = field(default_factory=list)
    columns_removed: list[str] = field(default_factory=list)
    columns_changed: list[str] = field(default_factory=list)
    text: str = ""


@dataclass(frozen=True, kw_only=True)
class ArtifactData:
    """One Artifact as data, before the runner writes it into the Data packet.

    `id` is stable, such as `table:revenue-quantiles`, and is what a Citation names. `kind` is
    "table", "test result" or "graph". `n` is the number of rows behind it, after every
    filter. `data` is a table, or a test result as JSON values; a graph's `data` is the table
    or values it draws, and `svg` is the graph itself.
    """

    id: str
    kind: str
    title: str
    caption: str
    n: int
    data: pd.DataFrame | dict[str, object]
    svg: str | None = None


@dataclass(frozen=True, kw_only=True)
class Sample:
    """A seeded sample of rows, for work that can't read every row, stated wherever it is used:
    the row numbers drawn, out of `population` rows (N), `size` of them (n), how
    they were drawn, and the seed."""

    rows: np.ndarray
    population: int
    size: int
    method: str
    seed: int


@dataclass(frozen=True, kw_only=True)
class LedgerEntry:
    """One test the run made, or one data Decision, for the Report's Test ledger, whether the
    Report shows its result or not.

    `method` is the test's name in its suite table; `columns` are the Predictors or other
    columns it read. `interval` is the estimate's interval at the run's confidence level.
    `family` is "declared" (Holm over the declared hypotheses) or "exploratory"
    (Benjamini-Hochberg over the rest), and `adjusted_p_value` is the p-value after that
    adjustment. `note` holds anything else the ledger must say, such as a Warn's reason.
    """

    method: str
    family: str
    shown: bool
    target: str | None = None
    columns: list[str] = field(default_factory=list)
    n: int | None = None
    estimate: float | None = None
    interval: tuple[float, float] | None = None
    p_value: float | None = None
    adjusted_p_value: float | None = None
    artifact_id: str | None = None
    note: str = ""


@dataclass(frozen=True, kw_only=True)
class Claim:
    """One claim a Report makes, with everything it must carry.

    `n` is after every filter; `interval` is the estimate's interval at the run's confidence
    level. The effect is given in business units first (`effect_in_units`, in `units` such as
    "dollars"), then standardized (`effect_standardized`, by `standardized_measure` such as
    "Hedges' g"). `primary` marks a claim about a declared hypothesis, or the Confirmation
    part's check of one; any other is exploratory. `checked_on_confirmation` marks a chosen
    model's score on the Confirmation part, which a Report labels "Checked on Confirmation": the
    run chose the model itself, so the claim is never primary, and `primary` stays False beside
    it.
    `citations` are the ids of the Artifacts behind it; `guide_entries` are the Statistics
    guide entries it links, such as `guide-welch-t`.
    `assumptions` maps each assumption checked to whether it held. `greyed_reason` says why
    the claim is shown greyed, where no test's assumptions hold.
    `ledger_id` is the ID of the hypothesis test's row in the Test ledger, if there is one.
    """

    text: str
    n: int
    primary: bool
    citations: list[str]
    target: str | None = None
    estimate: float | None = None
    interval: tuple[float, float] | None = None
    effect_in_units: float | None = None
    units: str = ""
    effect_standardized: float | None = None
    standardized_measure: str = ""
    guide_entries: list[str] = field(default_factory=list)
    assumptions: dict[str, bool] = field(default_factory=dict)
    greyed_reason: str | None = None
    checked_on_confirmation: bool = False
    ledger_id: str | None = None


@dataclass(frozen=True, kw_only=True)
class ColumnCacheToWrite:
    """A column cache a step hands the runner to write, since a step writes nothing:
    `name`, its folder in the Study; `chunks`, the Raw data strings, read only as the
    runner writes them; `column_types`, each column's decided type; and `sources`, the Raw
    data the chunks come from, as `cache.write_column_cache` takes them. Its name says what it
    is made from, so the runner keeps a column cache already written under it rather than write
    it again, where that one was read from the same bytes: `raw_files`, each source's files as
    the run's first step read them (`read.raw_files_of`)."""

    name: str
    chunks: Iterable[pd.DataFrame]
    column_types: dict[str, dict[str, object]]
    sources: list[Path]
    raw_files: list[list[dict[str, object]]]


@dataclass(frozen=True, kw_only=True)
class CleanDatasetToWrite:
    """A Clean dataset a step hands the runner to write: `name`, its folder in
    the Study with its version, such as `clean-orders-3`; `cache_name`, the column cache whose
    `cached_columns` it keeps; `new_columns`, the names of the columns the step made, each put
    in its `StepInputs.columns` with its change record; `part`, each row's part of the Split;
    `profile`, as JSON values, and optional `split_units`, the Split's row-aligned Unit codes.
    The runner adds the run's Lineage and a copy of its Run file."""

    name: str
    cache_name: str
    cached_columns: list[str]
    new_columns: list[str]
    part: pd.Series
    profile: dict[str, object]
    split_units: np.ndarray | None = None


@dataclass(frozen=True, kw_only=True)
class DerivedSetToWrite:
    """A Derived set a step hands the runner to write: `name`, its folder in the
    Study with its version, such as `periods-weekly-2`; `clean_dataset`, the Clean dataset it
    is made from, row for row, such as `clean-orders-3`; and `columns`, the names of the
    columns the step made, each put in its `StepInputs.columns` with its change record. The
    runner adds the run's Lineage.

    `linked_columns` holds the columns a step read from other datasets onto the Clean dataset's
    rows, by name. No Decision made them, so they have no change record: the step gives each its
    Lineage entry. The runner empties it once the Derived set is written, to free the memory."""

    name: str
    clean_dataset: str
    columns: list[str]
    linked_columns: dict[str, pd.Series] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ModelToWrite:
    """A fitted model the runner saves in its run, outside the Data packet.

    The runner checks `fit` against the fitted-model type. This lower layer holds
    the fit without needing to import the model suite. `rows` are the rows it was fitted on
    and scored on, which its weights are written with, or None for cox, which reads a
    follow-up instead. `branch` is the label of the branch whose search made it
    (`branch.Branch.label`), "" for the Target's first.
    """

    target: str
    fit: object
    rows: object = None
    branch: str = ""


@dataclass(frozen=True, kw_only=True)
class StepInputs:
    """What a step reads: the columns it reads, by name; its Run file sections,
    by section name; the results of the steps before it, by step name; and the Study's folder,
    where a step that reads Raw data or a Clean dataset reads it, and never writes. A step
    that reads nothing from disk has no folder."""

    columns: dict[str, pd.Series] = field(default_factory=dict)
    run_file: dict[str, object] = field(default_factory=dict)
    earlier: dict[str, StepResult] = field(default_factory=dict)
    study_folder: Path | None = None


@dataclass(frozen=True, kw_only=True)
class LogRow:
    """One row of the run log: one thing decided, by the person or by the Toolbox.

    `number` is its place, from 1, and `step` the step that decided it. `target`, `model` (a
    model's identifier, its Model card's name), `column` and `dataset` say what it is about,
    each "" where it doesn't apply. `action` is one of `run_log.ACTIONS`, taken `by` "person" or
    "toolbox"; `answer`, what was chosen; `parameters`, as JSON values, what a script needs to
    do the same again; `reason`, why, in a plain sentence; `evidence`, an Artifact's id; and
    `replaces`, the number of an earlier row this one overrules, or None."""

    number: int
    action: str
    by: str
    reason: str
    parameters: dict[str, object]
    step: str = ""
    target: str = ""
    model: str = ""
    column: str = ""
    dataset: str = ""
    answer: str = ""
    evidence: str = ""
    replaces: int | None = None


@dataclass(frozen=True, kw_only=True)
class StepResult:
    """What a step returns, for the runner to write: its Proposals, its Artifacts
    as data, a change record for each column it adds or changes, its Lineage entries, its Test
    ledger entries, its claims, a record of each Cleaning script it ran, each sample it drew,
    a row of the run log for each choice it made (`log_rows`, None in a Checkpoint of a version
    before the log), the items it made (a column cache, Clean dataset, Derived set or fitted
    model), which the runner writes as the step finishes, and the sizes it met. A Checkpoint
    keeps every field but two: `study_items`, which are in the Study once the step is done, and
    `sizes`, which the Checkpoint's Run summary line already holds.

    `sizes` are the step's own counts, by the size names of the stated costs
    (`costs.sizes` in `rules.json`), such as `{"q": 40, "lda_fits": 3}`: what it ran, never a
    cap's default, for the Run summary to count its stated work with."""

    proposals: list[Proposal] = field(default_factory=list)
    artifacts: list[ArtifactData] = field(default_factory=list)
    change_records: list[ChangeRecord] = field(default_factory=list)
    lineage_entries: list[LineageEntry] = field(default_factory=list)
    ledger_entries: list[LedgerEntry] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    cleaning_scripts: list[CleaningScriptRecord] = field(default_factory=list)
    samples: list[Sample] = field(default_factory=list)
    log_rows: list[LogRow] | None = field(default_factory=list)
    study_items: list[
        ColumnCacheToWrite | CleanDatasetToWrite | DerivedSetToWrite | ModelToWrite
    ] = field(default_factory=list)
    sizes: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class RunSummaryRow:
    """One line of a run's Run summary: one piece of one step, as the runner measured it.

    `step` is the step's name, such as `models`, and `piece` the piece's, as the run's
    progress names it: its Target, model or Batch folder, or "all" where the step ran once on
    everything. `sitting` counts the calls of `go()` that ran the run, from 1: a run that
    stopped and carried on later runs its later pieces in sitting 2, and each piece keeps the
    times of the sitting that ran it. `start` and `end` are in UTC, to the second, written as
    2026-12-05T14:03:22Z; `seconds` is how long it took, and `memory_peak_mib` the most memory
    Python had allocated while it ran, in MiB. `rows` by `columns` is the size of what it read.
    `big_o` is the step's stated cost with this piece's sizes filled in, such as
    "O(n·p²), n = 196,400, p = 38", and `operations` the count of work that cost comes to.
    Nothing in it says which computer ran it.
    """

    step: str
    piece: str
    sitting: int
    start: str
    end: str
    seconds: float
    memory_peak_mib: float
    rows: int
    columns: int
    big_o: str
    operations: float


@dataclass(frozen=True, kw_only=True)
class GraphRequest:
    """One graph a person asks a run's Report for, from the Graph menu, as the Run file's
    `graphs` list holds it.

    `kind` is the Graph menu's kind, such as "box"; `y` and `x` are the columns it draws, and
    `group` the Grouping column whose levels split it, each None where the kind takes none.
    `parts` are the parts of the Split it draws: "training", "validation" or both, never the
    Confirmation part. `table` is the Data packet table it draws from, such as
    `table:model-scores`, its `y` and `x` then that table's columns; None for a graph drawn
    from the Clean dataset's and Derived sets' columns. `artifact_id` is its Artifact's id,
    made from what it asks for, never its place in the list, so moving it keeps its id.
    For a model curve, `model` names the fitted model, `y` names the Target column, and
    `x` names the Predictor column.
    """

    kind: str
    y: str | None
    x: str | None
    group: str | None
    parts: list[str]
    table: str | None
    artifact_id: str
    model: str | None = None


@dataclass(frozen=True, kw_only=True)
class SourceLine:
    """Where one graph came from, written under it and in its SVG file's description.

    `run` is the run's folder, such as `run-explore-orders-2`. `datasets` are the data it
    read, each by its version: the Clean dataset and any Derived sets (`clean-orders-3`,
    `periods-weekly-2`), or, for a prepare run, its Raw data sources. `columns` are the
    columns it draws; `rows_drawn` the rows behind it, counted as `rows_noun`, plural, such as
    "rows" or "orders", or None for a diagram that draws no rows; `rows_left_out` those it
    left out, and `left_out_because` why, such as
    "missing order_value". `made_by` is the step that drew it, by name, such as
    `distributions`, or `GRAPH_REQUEST` for a graph a person asked for. `artifact_id` is the
    graph's Artifact id. For a graph drawn for a tested claim, `test` is the test's name and
    `ledger_id` is its Test ledger row ID.
    """

    run: str
    datasets: list[str]
    columns: list[str]
    rows_drawn: int | None
    rows_noun: str
    rows_left_out: int
    left_out_because: str
    made_by: str
    artifact_id: str
    test: str | None = None
    ledger_id: str | None = None


def source_line_text(line: SourceLine) -> str:
    """`line` as the one line written under its graph, such as "Source: run-explore-orders-2;
    data: clean-orders-3; columns: delivery_days, site; drawn from 196,400 rows; 1,200 left
    out (missing delivery_days or site); drawn by the distributions step; Artifact
    graph:box-delivery_days-by-site." For a tested claim, the end of the line reads, for
    example, "drawn by the distributions step; test Welch's t-test; Test ledger row
    test:delivery-days-by-site; Artifact graph:box-delivery_days-by-site."
    """
    made_by = f"drawn by the {line.made_by} step"
    if line.made_by == GRAPH_REQUEST:
        made_by = "drawn for your Graph request"
    rows = _rows_text(line)
    test = f"; test {line.test}" if line.test else ""
    ledger = f"; Test ledger row {line.ledger_id}" if line.test and line.ledger_id else ""
    return (f"Source: {line.run}; data: {', '.join(line.datasets)}; columns: "
            f"{', '.join(line.columns)}; {rows}; {made_by}{test}{ledger}; "
            f"Artifact {line.artifact_id}.")


def _rows_text(line: SourceLine) -> str:
    """The rows a Source line's graph drew and left out, such as "drawn from 196,400 rows;
    1,200 left out (missing delivery_days)"; "draws no rows" for a diagram."""
    if line.rows_drawn is None:
        return "draws no rows"
    noun = line.rows_noun.removesuffix("s") if line.rows_drawn == 1 else line.rows_noun
    left_out = "none left out"
    if line.rows_left_out:
        left_out = f"{number_text(line.rows_left_out)} left out ({line.left_out_because})"
    return f"drawn from {number_text(line.rows_drawn)} {noun}; {left_out}"


@dataclass(frozen=True, kw_only=True)
class SearchCandidate:
    """One fitted model in the guided search, with its family, choices and settings.

    `stage_choices` maps each stage's name to the option the candidate uses. Successive
    halving compares candidates in rounds and refits the best on larger Training samples
    in the next round. `rung` is the last round the candidate reached. Its score and
    interval come from Validation at that rung, and `number` is that of the fit they are of
    (`fit_numbers`), None where it has none.
    """

    model: str
    family: str
    stage_choices: dict[str, str]
    settings: dict[str, int | float | str]
    rung: int
    validation_score: float
    validation_interval: tuple[float, float]
    number: int | None = None


@dataclass(frozen=True, kw_only=True)
class StageTrial:
    """The Validation score and interval for one option fitted with one model, `stand_in`: a
    stand-in, or any model whose fit helps choose its Family's Predictor list. `number` is the
    fit's in its run (`fit_numbers`), None where it has none."""

    option: str
    stand_in: str
    validation_score: float
    validation_interval: tuple[float, float]
    number: int | None = None


@dataclass(frozen=True, kw_only=True)
class UnscoredTrial:
    """One `option` a model, `stand_in`, tried at a stage that got no Validation score: its
    fit's `number`, None where no fit began, and the `refusal` that stopped its scoring, if one
    did."""

    option: str
    stand_in: str
    number: int | None = None
    refusal: str = ""


@dataclass(frozen=True, kw_only=True)
class StageComparison:
    """One stand-in model's, or Family's, `current` option against the `alternative` with the
    smallest loss.

    `gain` is how much the alternative lowers the Validation loss, and `interval` its paired
    interval on the same rows. Both are None where the two couldn't be compared, and the gain
    alone where only its interval was kept. `reason` says which option the stage took and why.
    `stand_in` names the stand-in or the Family.
    """

    stand_in: str
    current: str
    alternative: str
    gain: float | None
    interval: tuple[float, float] | None
    reason: str


@dataclass(frozen=True, kw_only=True)
class SearchStageResult:
    """One stage's options and trials, with the option each stand-in model chose.

    `choices` maps each stand-in model's name to its chosen option. `comparisons` holds the
    paired comparisons that decided a choice, where the stage made any, and `unscored` each
    option tried that has no trial.
    """

    stage: str
    options: list[str]
    trials: list[StageTrial]
    choices: dict[str, str]
    comparisons: list[StageComparison] = field(default_factory=list)
    unscored: list[UnscoredTrial] = field(default_factory=list)


@dataclass(frozen=True, kw_only=True)
class ModelCurve:
    """A fitted model's predictions when one Predictor varies for the same sampled rows.

    At each value in `values`, set the Predictor to that value for every sampled row and
    keep its other values fixed. For example, vary order size while keeping the same orders.
    `average_predictions` gives the sample average at each value. Each line in
    `individual_predictions` gives one sampled row's predictions in the same value order.
    """

    model: str
    predictor: str
    values: list[float]
    average_predictions: list[float]
    individual_predictions: list[list[float]]


@dataclass(frozen=True, kw_only=True)
class LearningCurve:
    """The Validation score and interval from a refit at each Training row count."""

    model: str
    training_rows: list[int]
    validation_scores: list[float]
    validation_intervals: list[tuple[float, float]]


@dataclass(frozen=True, kw_only=True)
class CostCurve:
    """Expected cost per row and its interval at each decision threshold.

    Each threshold is a predicted probability used as a cutoff for the decision. Costs
    are in the given units. `chosen_threshold` is the cutoff selected on Validation.
    """

    thresholds: list[float]
    expected_costs: list[float]
    intervals: list[tuple[float, float]]
    chosen_threshold: float
    units: str


@dataclass(frozen=True, kw_only=True)
class SearchPath:
    """The best Validation score found so far at each recorded count of completed fits."""

    fits_spent: list[int]
    best_validation_scores: list[float]


@dataclass(frozen=True, kw_only=True)
class UndirectedEdge:
    """An association between two columns after accounting for the other columns in the graph.

    `partial_correlation` measures that association.
    """

    first: str
    second: str
    partial_correlation: float
