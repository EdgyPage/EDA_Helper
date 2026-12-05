"""The plain records every step and writer shares.

A step is a plain function from a `StepInputs` to a `StepResult` that writes nothing: it returns
its Proposals, its Artifacts as data, its change records and Lineage entries, its Test ledger
entries and its claims, and one runner writes them all (v1-16 Q102). Every shape a step, the
runner and a Report's writer pass between them is one of these records, so the build's tickets
code against one contract. Each is a dataclass built by keyword, with nothing but its fields.

Values bound for the Run file (a Proposal's change, a Decision's new value) are JSON values:
text, numbers, true or false, None, and lists and dicts of them.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(kw_only=True)
class Proposal:
    """A change the Toolbox suggests, with the evidence for it, written in the Run file's
    `proposals` list (v1-14 Q96).

    `id` is stable from run to run, such as `type:order_date`, so a Decision keyed by it
    finds it again. `step` names the step that made it. `change` says what would change, as
    JSON values, such as `{"type": "date", "format": "%Y-%m-%d"}`. `evidence` sums up why, in
    a plain sentence, and `artifact_ids` are the Artifacts that show it. A Run plan's Proposal
    also lists its checks (v1-31 Q129): each `refuse` sentence names a column role the
    Toolbox won't run, so the Proposal can't be accepted until it is fixed; each `warn`
    sentence needs a Decision with a reason.
    """

    id: str
    step: str
    columns: list[str]
    change: dict[str, object]
    evidence: str
    artifact_ids: list[str] = field(default_factory=list)
    refuse: list[str] = field(default_factory=list)
    warn: list[str] = field(default_factory=list)


@dataclass(kw_only=True)
class Decision:
    """The person's answer to a Proposal, written in the Run file's `decisions`, keyed by the
    Proposal's id (v1-14 Q96, Q98).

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


@dataclass(kw_only=True)
class ChangeRecord:
    """What a step returns for each column it adds or changes; the runner refuses a new or
    changed column without one (v1-16 Q104).

    `column` is the new or changed column; `raw_columns` are the Raw data columns it is made
    from; `reason` says why, in a plain sentence; `artifact_id` is the Artifact that is its
    evidence; `proposal_id` is the Proposal whose Decision accepted it.
    """

    column: str
    raw_columns: list[str]
    reason: str
    artifact_id: str
    proposal_id: str


@dataclass(kw_only=True)
class LineageEntry:
    """One step in a Predictor's Lineage, back to its Raw data columns (v1-13): a cast, a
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


@dataclass(kw_only=True)
class CleaningScriptRecord:
    """What the Lineage records of one Cleaning script run on one Raw data source (gap G2):
    its file name, such as `orders-1.py`, and the hash of its text, `script_hash`; the rows
    that went in and came out; and the columns it added, removed or changed."""

    file_name: str
    script_hash: str
    raw_source: str
    rows_in: int
    rows_out: int
    columns_added: list[str] = field(default_factory=list)
    columns_removed: list[str] = field(default_factory=list)
    columns_changed: list[str] = field(default_factory=list)


@dataclass(kw_only=True)
class ArtifactData:
    """One Artifact as data, before the runner writes it into the Data packet (v1-16 Q105).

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


@dataclass(kw_only=True)
class Sample:
    """A seeded sample of rows, for work that can't read every row, stated wherever it is used
    (v1-13 Q49): the row numbers drawn, out of `population` rows (N), `size` of them (n), how
    they were drawn, and the seed."""

    rows: np.ndarray
    population: int
    size: int
    method: str
    seed: int


@dataclass(kw_only=True)
class LedgerEntry:
    """One test the run made, or one data Decision, for the Report's Test ledger, whether the
    Report shows its result or not (v1-13 Q49).

    `method` is the test's name in its suite table; `columns` are the Predictors or other
    columns it read. `interval` is the estimate's 95% interval. `family` is "declared" (Holm
    over the declared hypotheses) or "exploratory" (Benjamini-Hochberg over the rest), and
    `adjusted_p_value` is the p-value after that adjustment. `note` holds anything else the
    ledger must say, such as a Warn's reason.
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


@dataclass(kw_only=True)
class Claim:
    """One claim a Report makes, with everything it must carry (v1-13 Q49, Q51; v1-18).

    `n` is after every filter; `interval` is the estimate's 95% interval. The effect is given
    in business units first (`effect_in_units`, in `units` such as "dollars"), then
    standardized (`effect_standardized`, by `standardized_measure` such as "Hedges' g").
    `primary` marks a claim about a declared hypothesis, or the Confirmation part's check of
    one; any other is exploratory. `checked_on_confirmation` marks a chosen model's score on
    the Confirmation part, which a Report labels "Checked on Confirmation": the run chose the
    model itself, so the claim is never primary, and `primary` stays False beside it.
    `citations` are the ids of the Artifacts behind it; `guide_entries` are the Statistics
    guide entries it links, such as `guide-welch-t`.
    `assumptions` maps each assumption checked to whether it held. `greyed_reason` says why
    the claim is shown greyed, where no test's assumptions hold.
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


@dataclass(kw_only=True)
class ColumnCacheToWrite:
    """A column cache a step hands the runner to write, since a step writes nothing (v1-16
    Q102): `name`, its folder in the Study; `chunks`, the Raw data strings, read only as the
    runner writes them; and `column_types`, each column's decided type, as
    `cache.write_column_cache` takes them. Its name says what it is made from, so the runner
    keeps a column cache already written under it rather than write it again."""

    name: str
    chunks: Iterable[pd.DataFrame]
    column_types: dict[str, dict[str, object]]


@dataclass(kw_only=True)
class CleanDatasetToWrite:
    """A Clean dataset a step hands the runner to write (v1-14 Q100): `name`, its folder in
    the Study with its version, such as `clean-orders-3`; `cache_name`, the column cache whose
    `cached_columns` it keeps; `new_columns`, the names of the columns the step made, each put
    in its `StepInputs.columns` with its change record; `part`, each row's part of the Split;
    and `profile`, as JSON values. The runner adds the run's Lineage and a copy of its Run
    file."""

    name: str
    cache_name: str
    cached_columns: list[str]
    new_columns: list[str]
    part: pd.Series
    profile: dict[str, object]


@dataclass(kw_only=True)
class DerivedSetToWrite:
    """A Derived set a step hands the runner to write (v1-23 Q47): `name`, its folder in the
    Study with its version, such as `periods-weekly-2`; `clean_dataset`, the Clean dataset it
    is made from, row for row, such as `clean-orders-3`; and `columns`, the names of the
    columns the step made, each put in its `StepInputs.columns` with its change record. The
    runner adds the run's Lineage."""

    name: str
    clean_dataset: str
    columns: list[str]


@dataclass(kw_only=True)
class StepInputs:
    """What a step reads (v1-16 Q102): the columns it reads, by name; its Run file sections,
    by section name; the results of the steps before it, by step name; and the Study's folder,
    where a step that reads Raw data or a Clean dataset reads it, and never writes. A step
    that reads nothing from disk has no folder."""

    columns: dict[str, pd.Series] = field(default_factory=dict)
    run_file: dict[str, object] = field(default_factory=dict)
    earlier: dict[str, StepResult] = field(default_factory=dict)
    study_folder: Path | None = None


@dataclass(kw_only=True)
class StepResult:
    """What a step returns, for the runner to write (v1-16 Q102): its Proposals, its Artifacts
    as data, a change record for each column it adds or changes, its Lineage entries, its Test
    ledger entries, its claims, a record of each Cleaning script it ran, each sample it drew,
    and the Study items it made (a column cache, a Clean dataset, a Derived set), which the
    runner writes as the step finishes. A Checkpoint keeps every field but `study_items`:
    each is in the Study once the step is done."""

    proposals: list[Proposal] = field(default_factory=list)
    artifacts: list[ArtifactData] = field(default_factory=list)
    change_records: list[ChangeRecord] = field(default_factory=list)
    lineage_entries: list[LineageEntry] = field(default_factory=list)
    ledger_entries: list[LedgerEntry] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    cleaning_scripts: list[CleaningScriptRecord] = field(default_factory=list)
    samples: list[Sample] = field(default_factory=list)
    study_items: list[ColumnCacheToWrite | CleanDatasetToWrite | DerivedSetToWrite] = field(
        default_factory=list)
