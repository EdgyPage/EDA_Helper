"""explore's second step, `clean_dataset_and_objective`: for each Target, the Clean dataset
that holds it and its Predictors, and its profile (`profile:explore-<target>`): the dataset,
each column's type, the Unit key and the date prepare's Split used, the columns the Causal
graphs the Run file names let it use, the transforms prepare made, the top levels prepare's
Decisions kept and the years of history; the Target's spread in the Training part; the
Objective's hypotheses checked; and one Gaussian graphical model of each Clean dataset's number
Targets and kept number Predictors (`steps_explore` describes the Workflow whole).

Where no one Clean dataset holds a Target and every Predictor offered for it, the first that
holds the Target gives the rows, and each Predictor it lacks is read onto them from the dataset
that holds it, by its link (`links.py`): the last value known before the row's cutoff. A dataset
with several rows a key is also summed up over the rows known by then (`links.summaries_of`),
for the search's Predictor lists: a summary is no Predictor offered, so no other step reads it.
The rows, their order and their Split parts don't change. The columns read are written as a
Derived set, `links-<dataset>-<n>`, and `record:links-<dataset>` says what each link shows.
"""

from __future__ import annotations

from collections.abc import Container, Iterable
from dataclasses import asdict, dataclass, field, replace
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import survival
from .artifacts import artifact_id_of
from .cache import exact_quantiles
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, PARTS, TRAINING,
                            VALIDATION, data_columns_of, eligible_part_rows, open_clean_dataset,
                            rows_in_parts)
from .features import PLACE_TYPES, TEXT_TYPE
from .graphical_models import gaussian_graphical_model_of
from .run_log.lineage import decision_in, read_lineage, stands
from .graph import (CausalGraph, GraphColumn, UsableColumns, node_names_of, read_causal_graph,
                    usable_columns_of)
from .links import (COUNT_SUMMARY, SUMMARIZED_TYPES, SUMMARY_LISTS, TIME_SUMMARY,
                    DatasetLeftOut, Home, Link, LinkableDataset, LinkedRead, LinkedReads,
                    LinkEvidence, Matches, Summary, date_column_of, evidence_of, has_summaries,
                    home_of, is_timed_by_day, lacking_by_home, linked_reads_of, matches_of,
                    no_predictor_left_text, node_orders_of, on_a_date_text, rests_on_a_date,
                    rows_at, summaries_of, typical_lead_of)
from .model_cards import with_top_levels
from .paths import RUN_FILE, derived_set_names
from .records import (ArtifactData, DerivedSetToWrite, LineageEntry, StepInputs,
                      StepResult)
from .refusals import refuse
from .run_file import read_run_file, target_name, target_units_of
from .run_plan import (LEAVE_OUT_PREFIX, GraphLimit, link_rows_and_cutoffs_of,
                       linked_column_name_of, may_have_kept_copies, prepared_split_unit,
                       summary_column_name_of, unit_key_of, without_columns_the_graph_bars,
                       without_repeated_marks)
from .steps_explore import (
    BOX_NAMES, BOX_QUANTILES, GRAPH_COLUMNS, MEASURE_TYPES, PROFILE, SEED,
    STEP_TWO, _analysis_columns, _check_types, _column_types_of,
    TIME_TO_EVENT_TYPE, _feature_origins, _left_out_of, _objective_as_read, _opened_columns,
    _raw_columns_of,
    _rote_unit_codes, _target_columns_of, _targets_of, _time_to_event_of,
)
from .steps_explore_run_log import LINKS_RECORD, log_datasets
from .steps_prepare import SPLIT_PROPOSAL_ID, _changes_made_of
from .suite_transforms import numbers_of
from .wording import count_of, joined_as_list, sample_size_text


NUMBER_GRAPH_FIT = "record:number-graph"
# What a Derived set of columns read from linked datasets is named, before its dataset's name.
LINKED_SET_KIND = "links"
# The dtypes a Derived set writes as these types; a column's own dtype gives any other.
DERIVED_DTYPES = {"boolean": "boolean", "integer": "Int64"}
DAYS_A_YEAR = 365.25


@dataclass(frozen=True, kw_only=True)
class _CleanDataset:
    """A Clean dataset named in the Run file, with each column's type, the Derived sets named
    that were made from it and each column's source (`_column_types_of`)."""

    name: str
    types: dict[str, str]
    derived: list[str]
    sources: dict[str, str]


@dataclass(frozen=True, kw_only=True)
class _SummaryColumn:
    """One summary read onto a Clean dataset's rows: its `column`, the Predictor list that adds
    it (`list_name`), and the Predictors offered that it is read beside, `beside_predictors`: a
    Target offered none of them doesn't read it."""

    column: str
    list_name: str
    beside_predictors: list[str]


@dataclass(frozen=True, kw_only=True)
class _LinkedColumns:
    """The columns read from other datasets onto one Clean dataset's rows, for the Derived set
    `derived_set`: `columns` and their `types`, by the name each was given; `names`, that name
    by the one offered; the `summaries` among them; their `lineage`; the `record` of what each
    link shows; and the datasets `left_out`, whose Predictors the run goes on without."""

    derived_set: str
    record: ArtifactData
    left_out: list[DatasetLeftOut]
    columns: dict[str, pd.Series] = field(default_factory=dict)
    types: dict[str, str] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    summaries: list[_SummaryColumn] = field(default_factory=list)
    lineage: list[LineageEntry] = field(default_factory=list)

    def summary_lists_for(self, offered: Container[str]) -> dict[str, list[str]]:
        """The summary columns a Target `offered` these Predictors reads, by the list that adds
        them, in the order of SUMMARY_LISTS."""
        lists: dict[str, list[str]] = {name: [] for name in SUMMARY_LISTS}
        for summary in self.summaries:
            if any(name in offered for name in summary.beside_predictors):
                lists[summary.list_name].append(summary.column)
        return {name: columns for name, columns in lists.items() if columns}


def clean_dataset_and_objective(inputs: StepInputs) -> StepResult:
    """Read the Clean dataset and the Objective: for each Target, the Clean dataset holding
    it and its Predictors, each column's type, its Unit key, date and transforms, and the
    Target's spread in the Training part. Fit one Gaussian graphical model
    for the number columns used in each Clean dataset."""
    clean_datasets = inputs.run_file["inputs"]["clean_datasets"]
    if len(clean_datasets) == 0:
        refuse("This explore run names no Clean dataset, so there is nothing to read. Name "
               'one in the Run file\'s inputs.clean_datasets, such as "clean-orders-1", and '
               "call run.go() again.")
    result = StepResult()
    named = inputs
    run_file, limits = without_columns_the_graph_bars(inputs.run_file, inputs.study_folder)
    run_file, marks = without_repeated_marks(run_file, inputs.study_folder)
    inputs = replace(inputs, run_file=run_file)
    datasets = _clean_datasets_of(inputs)
    homes = {target: _home_of(inputs, target, datasets) for target in _targets_of(inputs)}
    linked = _linked_by_dataset(inputs, list(homes.values()), datasets)
    for columns in linked.values():
        result.artifacts.append(columns.record)
        result.lineage_entries.extend(columns.lineage)
    by_dataset: dict[str, list[dict[str, object]]] = {}
    for target, home in homes.items():
        # A dataset's links are read for every Target it gives rows to, so a Target that
        # lacks nothing there has none.
        columns = linked.get(home.dataset) if home.lacking else None
        profile = _profile_of_target(inputs, target, datasets[home.dataset], columns)
        if target in limits:
            profile["graph_columns"] = _graph_columns_of(profile, limits[target], columns)
            result.artifacts.append(_graph_columns_artifact(profile, limits[target]))
        by_dataset.setdefault(profile["dataset"], []).append(profile)
        objective = _objective_as_read(inputs.run_file["objective"], profile)
        _check_hypotheses(inputs.run_file | {"objective": objective}, target,
                          profile["predictors"], [] if columns is None else columns.left_out)
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(PROFILE, target), kind="test result",
            title=f"What explore reads for {target}",
            caption=(f"{_holding_text(profile)}; each column's type, the Unit key, the "
                     "date and the years of history the later steps read."),
            n=profile["rows"], data=profile))
        result.artifacts.append(_target_by_part_artifact(inputs.study_folder, profile))
        result.lineage_entries.extend(_top_levels_entries(profile))
    for dataset, profiles in by_dataset.items():
        read = linked[dataset].columns if dataset in linked else {}
        fit = _number_graph_fit(inputs.study_folder, profiles, read)
        result.artifacts.append(fit)
        result.lineage_entries.extend(_number_graph_lineage(inputs.study_folder, fit, read))
    _add_derived_sets(result, linked, by_dataset)
    log_datasets(named, result, marks,
                 {target: limit.offered.left_out for target, limit in limits.items()})
    return result


def _add_derived_sets(result: StepResult, linked: dict[str, _LinkedColumns],
                      by_dataset: dict[str, list[dict[str, object]]]) -> None:
    """Add to `result` the Derived set of each dataset's `linked` columns, and name it in the
    profiles (`by_dataset`) of the Targets that read them."""
    for dataset, columns in linked.items():
        if not columns.columns:
            continue
        # Named only now: until this step ends, the runner hasn't written the Derived set.
        for profile in by_dataset[dataset]:
            if "linked_columns" in profile:
                profile["derived_sets"] = [*profile["derived_sets"], columns.derived_set]
        result.study_items.append(DerivedSetToWrite(
            name=columns.derived_set, clean_dataset=dataset, columns=[],
            linked_columns=columns.columns))


def _graph_columns_of(profile: dict[str, object], limit: GraphLimit,
                      linked: _LinkedColumns | None) -> dict[str, object]:
    """What the Causal graphs of `limit` let the Target of `profile` read, by the names its
    models read them under: the `readable` columns, of the Predictors offered, of its own
    dataset and of the summaries of `linked` datasets; the `nodes` each is read at, by graph,
    with each graph's `node_order`; and why each other one is `left_out`. A summary of a column
    goes where the column does."""
    names_read = profile.get("linked_columns", {})
    links = [] if linked is None else linked.record.data["links"]
    row_summaries = _usable_row_summaries_of(links, limit)
    nodes: dict[str, dict[str, list[str]]] = {}
    readable: list[str] = []
    for usable in (limit.offered, limit.not_offered, row_summaries):
        readable += [names_read.get(name, name) for name in usable.names]
        for version, placed in usable.nodes.items():
            nodes.setdefault(version, {}).update(
                {names_read.get(name, name): at for name, at in placed.items()})
    for link in links:
        for name, summary in link["summaries"].items():
            if summary["column"] in names_read:
                readable.append(name)
                for placed in nodes.values():
                    placed[name] = placed[names_read[summary["column"]]]
    return {"readable": readable, "nodes": nodes,
            "node_order": {graph.version: node_names_of(graph) for graph in limit.graphs},
            "left_out": limit.left_out | row_summaries.left_out}


def _usable_row_summaries_of(links: list[dict[str, object]], limit: GraphLimit
                             ) -> UsableColumns:
    """Which of the summaries that `links` make of a dataset's rows themselves, such as their
    count, the Target of `limit` may use: each goes where the date that says when the rows were
    known does."""
    summaries = []
    for link in links:
        dataset, date = link["dataset"], link["known_at"]
        made_from = () if date is None else (GraphColumn(name=date, dataset=dataset),)
        summaries += [GraphColumn(name=name, dataset=dataset, made_from=made_from)
                      for name, summary in link["summaries"].items()
                      if summary["column"] is None]
    return usable_columns_of(limit.graphs, target=limit.target, offered=summaries)


def _graph_columns_artifact(profile: dict[str, object], limit: GraphLimit) -> ArtifactData:
    """The table of the columns offered for the Target of `profile`: whether the run uses each,
    the Nodes it is read at and why it isn't used; then each date or summary that the run would
    have read by itself and the graph leaves out."""
    target, graph_columns = profile["target"], profile["graph_columns"]
    names_read = profile.get("linked_columns", {})
    read = {*profile["predictors"], *profile["text_predictors"], *profile["place_predictors"]}
    rows = []
    for name in dict.fromkeys([*limit.offered.names, *limit.offered.left_out]):
        column = names_read.get(name, name)
        why = graph_columns["left_out"].get(name, "")
        if not why and column not in read:
            why = (f"The graph lets {target} use it, but the run doesn't read it. The Run plan "
                   "says why.")
        at = dict.fromkeys(chain.from_iterable(
            placed.get(column, []) for placed in graph_columns["nodes"].values()))
        rows.append({"column": name, "used": "no" if why else "yes",
                     "node": ", ".join(at), "why": why})
    by_itself = [profile["split_date"],
                 *chain.from_iterable(profile.get("summary_lists", {}).values())]
    rows += [{"column": name, "used": "no", "node": "", "why": graph_columns["left_out"][name]}
             for name in dict.fromkeys(by_itself)
             if name in graph_columns["left_out"] and name not in limit.offered.left_out]
    versions = joined_as_list([graph.version for graph in limit.graphs])
    return ArtifactData(
        id=artifact_id_of(GRAPH_COLUMNS, target), kind="table",
        title=f"The columns that the Causal graph lets {target} use",
        caption=" ".join([
            f"Each column offered to predict {target}, read against {versions}. A column can "
            "predict the Targets of its own Node and of the Nodes downstream of it, so the "
            f"models of {target} read those of its own Node and of the Nodes upstream. Where "
            "several graphs are named, each that places the Target has to allow a column. node "
            "is where a used column is read. For one that no Node lists, that is the Toolbox's "
            "choice: its dataset's one Node, or the Target's own. why says what keeps another "
            "one out.",
            *limit.offered.warnings]),
        n=len(rows), data=pd.DataFrame(rows, columns=["column", "used", "node", "why"]))


def _holding_text(profile: dict[str, object]) -> str:
    """Which dataset holds the profile's Target and Predictors, as its caption opens."""
    target, dataset = profile["target"], profile["dataset"]
    if "linked_columns" not in profile:
        return f"The Clean dataset {dataset} holds {target} and its Predictors"
    return (f"The Clean dataset {dataset} holds {target}, and the Predictors it lacks are read "
            "onto its rows from linked datasets")


def _number_graph_fit(study_folder: Path, profiles: list[dict[str, object]],
                      linked: dict[str, pd.Series]) -> ArtifactData:
    """Fit the number columns offered across the Targets sharing one Clean dataset, those read
    from other datasets among them (`linked`, by name)."""
    profile = profiles[0]
    dataset = profile["dataset"]
    sources: dict[str, str] = {}
    for item in profiles:
        for name in [item["target"], *item["predictors"]]:
            if item["types"][name] in MEASURE_TYPES:
                sources[name] = item["column_sources"][name]
    fitted_once = _own_transforms_among(sources, profiles)
    sources = {name: source for name, source in sources.items() if name not in fitted_once}
    unit = profile["split_unit"]
    split_names = [PART_COLUMN, LEFT_OUT_COLUMN]
    if unit is not None:
        split_names.append(unit)
    folder = study_folder / dataset
    split = open_clean_dataset(folder, split_names)
    training = np.flatnonzero(eligible_part_rows(split, TRAINING))
    units, _ = _rote_unit_codes(folder, profile, split, unit, len(split[PART_COLUMN]))
    data = {"dataset": dataset, "first_target": profile["target"], "column_sources": sources,
            "fitted_once": fitted_once,
            "marked_left_out": int((split[PART_COLUMN] == TRAINING).sum()) - len(training)}
    rows = 0
    if units is None:
        data.update(columns=[], edges=[], penalty=None, sample=None,
                    unsampled=None, incomplete=None,
                    why_not_fitted=("The graph needs the saved Unit groups for the Training "
                                    "rows. Export the Clean dataset again from Prepare to "
                                    "save them."))
    else:
        columns = _opened_columns(study_folder, profile, [
            name for name in sources if name not in linked], training)
        columns |= {name: linked[name].iloc[training] for name in sources if name in linked}
        # Each column on the eligible Training rows alone, numbered from 0, with their Units.
        numbers = {name: numbers_of(columns.pop(name)) for name in sources}
        fit = gaussian_graphical_model_of(numbers, unit_codes=units[training], seed=SEED)
        rows = fit.rows
        data.update(columns=fit.columns, edges=[asdict(edge) for edge in fit.edges],
                    penalty=fit.penalty, unsampled=fit.sample.population - fit.sample.size,
                    incomplete=fit.sample.size - rows, sample=sample_size_text(fit.sample),
                    why_not_fitted=fit.why_not_fitted)
    return ArtifactData(
        id=artifact_id_of(NUMBER_GRAPH_FIT, dataset), kind="test result",
        title=f"Gaussian graphical model for {dataset}",
        caption="Adjusted relationships between number columns on the Training sample.",
        n=rows, data=data)


def _own_transforms_among(names: Iterable[str], profiles: list[dict[str, object]]
                          ) -> dict[str, str]:
    """Of `names`, each column to leave out of the number graph since its transform partner,
    such as its own log, is among them too, with the partner kept. Every transform prepare
    makes keeps or reverses the order, so on the graph's rank scale the two are one column.
    A Target is kept before a Predictor, then the column as read before the one made."""
    targets = {str(profile["target"]) for profile in profiles}
    made: set[str] = set()
    partners: dict[str, str] = {}
    for profile in profiles:
        made.update(profile["transform_changes"])
        partners.update(profile["transforms"])
    # The column to keep comes first; the sort leaves the rest in the order offered.
    ordered = sorted(names, key=lambda name: (name not in targets, name in made))
    left_out: dict[str, str] = {}
    for name in ordered:
        partner = partners.get(name)
        if name not in left_out and partner in ordered:
            left_out[partner] = name
    return left_out


def _number_graph_lineage(study_folder: Path, fit: ArtifactData,
                          linked: dict[str, pd.Series]) -> list[LineageEntry]:
    """Attach evidence for named Derived sets that supply fitted number columns. A `linked`
    column has its own entry already, which says where it was read from."""
    dataset = fit.data["dataset"]
    by_source: dict[str, list[str]] = {}
    for name in fit.data["columns"]:
        source = fit.data["column_sources"][name]
        if source != dataset and name not in linked:
            by_source.setdefault(source, []).append(name)
    lineage = []
    for source, names in by_source.items():
        raw = _feature_origins(study_folder, study_folder / dataset, [source], names)
        for name in names:
            if not raw[name]:
                continue
            lineage.append(LineageEntry(
                column=name, step=STEP_TWO, raw_columns=raw[name], artifact_id=fit.id,
                reason=f"The number graph read this column from {source}", left_as_it_was=True))
    return lineage


def _predictors_named(run_file: dict[str, object], target: str) -> list[str]:
    """The Predictors the Objective offers `target`, less each one a Decision left out."""
    left_out = _left_out_of(run_file, target)
    for entry in run_file["objective"]["targets"]:
        if target_name(entry["target"]) == target:
            return [name for name in entry["predictors"] if name not in left_out]
    refuse(f"The Objective has no Target named {target!r}. Check the Target's name in the Run "
           "file's objective.targets.")


def _clean_datasets_of(inputs: StepInputs) -> dict[str, _CleanDataset]:
    """Each Clean dataset named in the Run file, by its name and in its order."""
    named = inputs.run_file["inputs"]
    datasets = {}
    for name in named["clean_datasets"]:
        types, derived, sources = _column_types_of(inputs.study_folder, name,
                                                   named["derived_sets"])
        datasets[name] = _CleanDataset(name=name, types=types, derived=derived,
                                       sources=sources)
    return datasets


def _home_of(inputs: StepInputs, target: str, datasets: dict[str, _CleanDataset]) -> Home:
    """The Clean dataset of `datasets` that gives `target` its rows, and the Predictors offered
    for it that it lacks (`links.home_of`); refused where none holds it."""
    target_columns = _target_columns_of(target, _time_to_event_of(inputs.run_file, target))
    home = home_of({name: clean.types for name, clean in datasets.items()}, target_columns,
                   _predictors_named(inputs.run_file, target))
    if home is None:
        refuse("No Clean dataset named in the Run file holds "
               f"{joined_as_list(target_columns)}. Check the Target's name against the "
               "Clean dataset's columns, or name the Clean dataset that holds it in "
               "inputs.clean_datasets.")
    return home


def _profile_of_target(inputs: StepInputs, target: str, clean: _CleanDataset,
                       linked: _LinkedColumns | None) -> dict[str, object]:
    """What explore reads for `target` from `clean`, its Clean dataset: each column's type, its
    Unit key, date, transforms, top levels and raw columns, its rows by part, its years of
    history, and the units the Objective names for it
    ("" for none), with its free-text Predictors apart in `text_predictors` and its latitudes
    and longitudes in `place_predictors`, since only the models step reads them, through
    their features, and a time-to-event Target's columns in `time_to_event` (None for a
    column Target); refused where a column's type can't take its role. `linked` holds the
    Predictors that `clean` lacks, None where it lacks none: each is read under the name it was
    given there, which `linked_columns` keeps by the name offered, and one whose dataset was
    left out isn't read. `summary_lists` keeps the summaries that the search may add to them, by
    Predictor list, where there are any."""
    predictors = _predictors_named(inputs.run_file, target)
    types, sources = clean.types, clean.sources
    names_read = {}
    if linked is not None:
        without = set(chain.from_iterable(each.columns for each in linked.left_out))
        predictors = [name for name in predictors if name not in without]
        if not predictors:
            refuse(no_predictor_left_text(target, linked.left_out))
        names_read = {name: linked.names[name] for name in predictors if name in linked.names}
        predictors = [names_read.get(name, name) for name in predictors]
        types = types | linked.types
        sources = sources | dict.fromkeys(linked.types, linked.derived_set)
    time_to_event = _time_to_event_of(inputs.run_file, target)
    names = [*_target_columns_of(target, time_to_event), *predictors]
    _check_types(target, predictors, types, time_to_event)
    text = [name for name in predictors if types[name] == TEXT_TYPE]
    places = [name for name in predictors if types[name] in PLACE_TYPES]
    read = [name for name in predictors if name not in (*text, *places)]
    profile = _profile_of_dataset(inputs.study_folder, clean.name, clean.derived,
                                  target, read, types, time_to_event, sources=sources)
    profile["text_predictors"] = text
    profile["place_predictors"] = places
    profile["feature_types"] = types
    profile["column_sources"] = {name: sources[name] for name in names}
    profile["units"] = target_units_of(inputs.run_file["objective"]).get(target, "")
    if names_read:
        profile["linked_columns"] = names_read
        profile["raw_columns"] |= {column: [name] for name, column in names_read.items()}
        summary_lists = linked.summary_lists_for(names_read)
        if summary_lists:
            profile["summary_lists"] = summary_lists
    return profile


# --- The columns of linked datasets -----------------------------------------------------------


def _linked_by_dataset(inputs: StepInputs, homes: list[Home],
                       datasets: dict[str, _CleanDataset]) -> dict[str, _LinkedColumns]:
    """For each Clean dataset of `homes` that lacks a Predictor offered for a Target read from
    it, those Predictors, read from the other datasets onto its rows."""
    lacking = lacking_by_home(homes)
    if not lacking:
        return {}
    linkable = {name: _linkable(inputs, clean) for name, clean in datasets.items()}
    graphs = [read_causal_graph(inputs.study_folder, version)
              for version in inputs.run_file["inputs"]["causal_graphs"]]
    names = derived_set_names(inputs.study_folder, LINKED_SET_KIND, list(lacking))
    linked = {}
    for name, offered in lacking.items():
        reads = linked_reads_of(inputs.run_file, linkable[name], list(linkable.values()),
                                offered, graphs)
        linked[name] = _linked_onto(inputs, linkable, linkable[name], reads, names[name],
                                    graphs)
    return linked


def _linkable(inputs: StepInputs, clean: _CleanDataset) -> LinkableDataset:
    """`clean` as its links are read, with the Unit key prepare used for it."""
    prepare = read_run_file(inputs.study_folder / clean.name / RUN_FILE)
    return LinkableDataset(
        name=clean.name, types=clean.types, prepare=prepare,
        columns=_columns_of(inputs.study_folder, clean.sources, list(clean.types)),
        unit_key=unit_key_of(prepare, clean.types))


def _linked_onto(inputs: StepInputs, datasets: dict[str, LinkableDataset],
                 home: LinkableDataset, reads: LinkedReads, derived_set: str,
                 graphs: list[CausalGraph]) -> _LinkedColumns:
    """The columns `reads` gives the rows of `home`, each its last value known before the row's
    cutoff, and the summaries of the rows known by then. Every link's evidence is kept in the
    record, with each dataset left out and the orders in which the datasets can be added as
    Nodes, by each of `graphs` and by time."""
    targets, cutoffs = link_rows_and_cutoffs_of(home, reads)
    record = ArtifactData(
        id=artifact_id_of(LINKS_RECORD, home.name), kind="test result",
        title=f"The columns read onto the rows of {home.name} from other datasets",
        caption=("For each linked dataset, how its rows were matched, how many rows read "
                 "nothing and why, and what was checked about the link."),
        n=len(cutoffs[0]), data={
            "dataset": home.name, "derived_set": derived_set if reads.reads else None,
            "cutoff": reads.cutoff_text, "outcome_column": reads.outcome,
            "cutoff_column": reads.cutoff_column,
            "reads_split_date": (reads.outcome is not None and inputs.run_file["effects"][
                "outcome_time_column"] is None),
            "links": [], "left_out": [each.warning for each in reads.left_out]})
    linked = _LinkedColumns(derived_set=derived_set, record=record, left_out=reads.left_out)
    # The order of the Nodes is read on the Training rows, as every choice but a score's is.
    training = np.asarray(home.columns[PART_COLUMN] == TRAINING)
    # A summary never takes a name that a column has, whichever dataset gives it.
    taken = set(home.types)
    for read in reads.reads:
        taken.update(_linked_names_of(read).values())
    for read in reads.reads:
        dataset = datasets[read.link.dataset]
        matches = _read_link(dataset, read, targets, cutoffs[1], training, linked)
        rests = np.zeros(len(cutoffs[0]), dtype=bool)
        if read.known_at is not None:
            rests = rests_on_a_date(matches.last_rows, dataset.columns[read.known_at],
                                    cutoffs[0])
        record.data["links"][-1] |= {
            "rows_on_a_date": int(rests.sum()),
            "on_a_date": _on_a_date_text(home, dataset, reads, read, rests)}
        if has_summaries(matches, training):
            in_days = read.known_at is not None and is_timed_by_day(home, dataset, reads, read)
            _add_summaries(dataset, read, matches, cutoffs[1], linked, taken, in_days=in_days)
    record.data["node_orders"] = node_orders_of(home.name, record.data["links"], graphs)
    already_there = sorted(home.types.keys() & linked.types.keys())
    if already_there:
        refuse(f"{home.name} or a Derived set named with it already has the columns that "
               f"explore would read from other datasets: {joined_as_list(already_there)}. "
               "Offer those names as Predictors instead, or take that Derived set out of "
               "inputs.derived_sets.")
    return linked


def _linked_names_of(read: LinkedRead) -> dict[str, str]:
    """The name each column of `read` is given on the Target's rows, by its own name."""
    return {name: linked_column_name_of(read.link, name, is_timed=read.known_at is not None)
            for name in read.columns}


def _read_link(dataset: LinkableDataset, read: LinkedRead, targets: pd.DataFrame,
               cutoffs: np.ndarray, training: np.ndarray, linked: _LinkedColumns) -> Matches:
    """Read the columns `read` names from `dataset` onto the rows of `targets`, by their
    `cutoffs`, and add to `linked` each column, its Lineage and what the link shows, with how
    long before the cutoff its values were typically known, on the rows `training` marks. Return
    the rows of `dataset` that each may read."""
    link, known_at = read.link, read.known_at
    table = _table_of(dataset, data_columns_of(dataset.types))
    matches = matches_of(link, targets, table, cutoffs, time_column=known_at)
    rows = matches.last_rows
    evidence = evidence_of(link, targets, table, cutoffs, seed=SEED, time_column=known_at)
    top_levels = _top_levels_of(dataset.prepare, read.columns)
    new_names = _linked_names_of(read)
    for name, column in new_names.items():
        linked.names[name] = column
        linked.types[column] = dataset.types[name]
        linked.columns[column] = _values_at(table[name], rows, dataset.types[name],
                                            top_levels.get(name)).rename(column)
        linked.lineage.append(LineageEntry(
            column=column, step=STEP_TWO, raw_columns=[name], artifact_id=linked.record.id,
            reason=_linked_reason(link, name, known_at, evidence, top_levels.get(name))))
    lead = None
    if known_at is not None:
        lead = typical_lead_of(table[known_at], rows[training], cutoffs[training])
    linked.record.data["links"].append(
        _link_record_of(read, new_names, evidence, rows) | {
            "typical_lead_hours": lead, "summaries": {}, "levels_kept": {
                name: {"levels": kept["levels"], "other": kept["other"]}
                for name, kept in top_levels.items()}})
    return matches


def _add_summaries(dataset: LinkableDataset, read: LinkedRead, matches: Matches,
                   cutoffs: np.ndarray, linked: _LinkedColumns, taken: set[str], *,
                   in_days: bool) -> None:
    """Add to `linked` each summary of the rows of `dataset` that `matches` gives, with its
    Lineage, under a name not `taken`, and name it in the link's record, the last there."""
    numbers = {name: numbers_of(dataset.columns[name]) for name in read.columns
               if dataset.types[name] in SUMMARIZED_TYPES}
    known_at = None if read.known_at is None else dataset.columns[read.known_at]
    for summary in summaries_of(matches, numbers, known_at, cutoffs, in_days=in_days):
        name = summary_column_name_of(read.link, summary)
        while name in taken:
            name = f"{name}_summary"
        taken.add(name)
        if summary.column is not None:
            raw_columns = [summary.column]
            beside_predictors = [summary.column]
        else:
            # What is of the rows themselves is read from when they were known.
            raw_columns = [] if read.known_at is None else [read.known_at]
            beside_predictors = read.columns
        linked.types[name] = "numeric"
        linked.columns[name] = pd.Series(summary.values, name=name)
        linked.summaries.append(_SummaryColumn(column=name, list_name=summary.kind,
                                               beside_predictors=beside_predictors))
        linked.lineage.append(LineageEntry(
            column=name, step=STEP_TWO, raw_columns=raw_columns, artifact_id=linked.record.id,
            reason=_summary_reason(read, summary)))
        linked.record.data["links"][-1]["summaries"][name] = {"kind": summary.kind,
                                                              "column": summary.column}


def _summary_reason(read: LinkedRead, summary: Summary) -> str:
    """Why a summary's column holds what it does: its dataset, link and rule, and what it holds
    where a row reads nothing."""
    link = read.link
    rows = f"the rows of {link.dataset} with the row's {joined_as_list(link.keys)}"
    if read.known_at is not None:
        rows = f"{rows} known before the row's cutoff, by their {read.known_at}"
    else:
        rows = f"{rows}, whose values the Run file says never change"
    if summary.kind == COUNT_SUMMARY:
        reason = f"The count of {rows}: 0 where there are none."
        if read.known_at is not None:
            reason = f"{reason} {read.known_at} only decides which rows count."
        return reason
    if summary.kind == TIME_SUMMARY:
        whole = "whole days, since a date has no hour" if summary.unit == "days" else "hours"
        return (f"The time from the last of {rows}, to that cutoff, in {whole}. Missing where "
                "there are none.")
    return f"The {summary.kind} {summary.column} of {rows}. Missing where there are none."


def _on_a_date_text(home: LinkableDataset, dataset: LinkableDataset, reads: LinkedReads,
                    read: LinkedRead, rests: np.ndarray) -> str:
    """The warning of the rows of `home` whose row of `dataset` only a date places on the day of
    their cutoff, those `rests` marks; "" where there are none."""
    if not rests.any():
        return ""
    in_training = eligible_part_rows(home.columns, TRAINING)
    return on_a_date_text(home, dataset, reads, read, int((rests & in_training).sum()),
                          int(in_training.sum()))


def _linked_reason(link: Link, column: str, known_at: str | None, evidence: LinkEvidence,
                   kept: dict[str, object] | None) -> str:
    """Why the linked column holds what it does: its dataset, link and rule."""
    keys = joined_as_list(link.keys)
    if known_at is not None:
        reason = (f"The last value of {column} in {link.dataset} known before the row's "
                  f"cutoff, by its {known_at}, among the rows with the same {keys}.")
    else:
        reason = (f"The value of {column} in {link.dataset} at the row with the same {keys}. "
                  "The Run file says that its values never change.")
        if evidence.rows_per_key_most > 1:
            reason += " Where several rows have the same key, it is the last one listed."
    if kept is not None:
        reason += (f" Read with its {count_of(len(kept['levels']), 'most common level')} and "
                   f"the rest as \"{kept['other']}\", as prepare's Decision on "
                   f"{kept['decision']} kept them.")
    return reason


def _values_at(column: pd.Series, rows: np.ndarray, column_type: str,
               kept: dict[str, object] | None) -> pd.Series:
    """`column` at `rows`, missing where a row is -1, with only its top levels where prepare's
    Decision kept those, and of a dtype a Derived set writes as `column_type`."""
    taken = rows_at(column, rows)
    if kept is not None:
        return with_top_levels(taken, kept["levels"], kept["other"])
    return taken.astype(DERIVED_DTYPES.get(column_type, taken.dtype))


def _link_record_of(read: LinkedRead, new_names: dict[str, str], evidence: LinkEvidence,
                    rows: np.ndarray) -> dict[str, object]:
    """What the Report says of one link: the columns read by it, each by the name it was given,
    why some rows read nothing, how many different rows were read, and its evidence."""
    return {"dataset": read.link.dataset, "keys": read.link.keys, "known_at": read.known_at,
            "known_at_text": read.known_at_text, "later_dates": read.later_dates,
            "columns": new_names,
            "target_rows": evidence.target_rows, "no_key": evidence.rows_without_key,
            "no_match": (evidence.target_rows - evidence.rows_without_key
                         - evidence.rows_matched),
            "no_cutoff": evidence.rows_without_cutoff,
            "no_known_time": evidence.rows_without_known_time,
            "only_after_cutoff": (evidence.rows_matched - evidence.rows_without_cutoff
                                  - evidence.rows_without_known_time
                                  - evidence.rows_known_before),
            "rows_that_read": evidence.rows_known_before,
            "distinct_rows_read": int(np.count_nonzero(np.bincount(rows[rows >= 0]))),
            "marks": [mark.text for mark in evidence.marks], "evidence": evidence.text}


def _table_of(dataset: LinkableDataset, names: list[str]) -> pd.DataFrame:
    """The columns `names` of `dataset` as one table that copies none of them."""
    return pd.DataFrame({name: dataset.columns[name] for name in names}, copy=False)


def _columns_of(study_folder: Path, sources: dict[str, str], names: list[str]
                ) -> dict[str, pd.Series]:
    """The columns `names`, each mapped from the Clean dataset or Derived set that `sources`
    says holds it."""
    by_folder: dict[str, list[str]] = {}
    for name in names:
        by_folder.setdefault(sources[name], []).append(name)
    columns: dict[str, pd.Series] = {}
    for folder, names_there in by_folder.items():
        columns |= open_clean_dataset(study_folder / folder, names_there)
    return columns


def _profile_of_dataset(study_folder: Path, dataset: str, derived: list[str], target: str,
                        predictors: list[str], types: dict[str, str],
                        time_to_event: dict[str, str] | None, *,
                        sources: dict[str, str]
                        ) -> dict[str, object]:
    """`_profile_made`'s profile, from the Clean dataset `dataset` that holds the Target."""
    folder = study_folder / dataset
    prepare_run_file = read_run_file(folder / RUN_FILE)
    lineage, _ = read_lineage(folder)
    columns = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    split_unit, known_split_unit = prepared_split_unit(prepare_run_file)
    date_column = date_column_of(prepare_run_file, types)
    names = [*_target_columns_of(target, time_to_event), *predictors]
    transforms = _transforms_of(lineage, names)
    if date_column is not None:
        date_folder = study_folder / sources[date_column]
        dates = open_clean_dataset(date_folder, [date_column])[date_column]
        columns[date_column] = dates.iloc[np.flatnonzero(eligible_part_rows(columns, TRAINING))]
    parts = pd.Series(columns[PART_COLUMN]).value_counts()
    read_types = {name: types[name] for name in [*names, *transforms] if name in types}
    if time_to_event:
        read_types[target] = TIME_TO_EVENT_TYPE
    return {"target": target, "dataset": dataset, "derived_sets": derived,
            "target_type": read_types[target],
            "time_to_event": time_to_event, "predictors": predictors,
            "types": read_types,
            "unit_key": unit_key_of(prepare_run_file, types), "date_column": date_column,
            "split_date": prepare_run_file["split"]["date_column"],
            "split_unit": split_unit,
            "known_split_unit": known_split_unit,
            "split_method": _prepared_split_method(prepare_run_file),
            "minimum_bin_units": (prepare_run_file["split"].get("floors") or {}).get(
                "units", 1),
            "kept_copies": may_have_kept_copies(prepare_run_file),
            "years_of_history": _years_of(columns, date_column),
            "transforms": {name: other for name, other in transforms.items()
                           if other in types},
            "transform_changes": _transform_changes_of(prepare_run_file, lineage),
            "top_levels": _top_levels_of(prepare_run_file, predictors),
            "raw_columns": {name: _raw_columns_of(lineage, name) for name in names},
            "rows": len(columns[PART_COLUMN]),
            "eligible_training": int(eligible_part_rows(columns, TRAINING).sum()),
            "rows_by_part": {part: int(parts.get(part, 0))
                             for part in (TRAINING, VALIDATION, CONFIRMATION)}}


def _prepared_split_method(prepare: dict[str, object]) -> str:
    """The method Prepare used when it is recorded on the saved Split Proposal."""
    for item in prepare["proposals"]:
        if item["id"] == SPLIT_PROPOSAL_ID:
            return item["change"]["method"]
    return prepare["split"]["method"]


def _persistence_profile(inputs: StepInputs, profile: dict[str, object]) -> dict[str, object]:
    """Extend the date span to all eligible parts for the later test of persistence."""
    date = profile["date_column"]
    if date is None:
        return profile
    folder = inputs.study_folder / profile["dataset"]
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    eligible = rows_in_parts(split, PARTS)
    columns = _opened_columns(inputs.study_folder, profile, [date], np.flatnonzero(eligible))
    return profile | {"years_of_history": _years_of(columns, date)}


def _years_of(columns: dict[str, pd.Series], date_column: str | None) -> float:
    """The years the date column spans, from its first day to its last; 0 without one."""
    if date_column is None:
        return 0.0
    days = columns[date_column].to_numpy().astype("datetime64[D]")
    days = days[~np.isnat(days)]
    if len(days) == 0:
        return 0.0
    return round(float((days.max() - days.min()).astype(int) + 1) / DAYS_A_YEAR, 3)


def _transforms_of(lineage: list[LineageEntry], names: list[str]) -> dict[str, str]:
    """For each of `names` that is a transform prepare made, or that prepare transformed, the
    other column of the pair: the before beside the after."""
    pairs = {}
    for entry in lineage:
        if entry.decision_id is not None and entry.decision_id.startswith("transform:"):
            raw = entry.decision_id.removeprefix("transform:")
            if entry.column in names or raw in names:
                pairs[entry.column] = raw
                pairs[raw] = entry.column
    return pairs


def _transform_changes_of(prepare_run_file: dict[str, object],
                          lineage: list[LineageEntry]) -> dict[str, dict[str, object]]:
    """The change each transform prepare made kept, by the column it made: its Proposal's,
    or as its Decision changed it, such as `{"transform": "box_cox", "lambda": 0.0}`, which a
    Model card shows beside the Predictor."""
    return {name: made.change
            for name, made in _changes_made_of(prepare_run_file, lineage).items()
            if made.proposal.id.startswith("transform:")}


def _top_levels_of(prepare_run_file: dict[str, object],
                   predictors: list[str]) -> dict[str, dict[str, object]]:
    """Each Predictor whose `top_levels:` Proposal prepare's Decision accepted or changed: the
    levels kept, and the level the rest are read as."""
    proposals = {entry["id"]: entry for entry in prepare_run_file["proposals"]}
    kept = {}
    for name in predictors:
        proposal_id = f"top_levels:{name}"
        decision = decision_in(prepare_run_file["decisions"], proposal_id)
        if proposal_id not in proposals or not stands(decision):
            continue
        change = proposals[proposal_id]["change"]
        if decision.answer == "change" and isinstance(decision.new_value, dict):
            change = change | decision.new_value
        if decision.answer == "change" and isinstance(decision.new_value, list):
            change = change | {"top_levels": decision.new_value}
        kept[name] = {"levels": [str(level) for level in change["top_levels"]],
                      "other": str(change["other"]), "decision": proposal_id,
                      "in_bulk": decision.made_in_bulk}
    return kept


def _top_levels_entries(profile: dict[str, object]) -> list[LineageEntry]:
    """A Lineage entry for each Predictor read with only its top levels, for this Target."""
    entries = []
    for name, kept in profile["top_levels"].items():
        entries.append(LineageEntry(
            column=name, step=STEP_TWO,
            reason=(f"Read with its {count_of(len(kept['levels']), 'most common level')} and "
                    f"the rest as \"{kept['other']}\" in {profile['target']}'s tests and "
                    f"models, as prepare's Decision on {kept['decision']} kept them; the Clean "
                    "dataset keeps every level."),
            raw_columns=profile["raw_columns"][name],
            artifact_id=artifact_id_of(PROFILE, profile["target"]),
            decision_id=kept["decision"],
            accepted_in_bulk=kept["in_bulk"]))
    return entries


def _check_hypotheses(run_file: dict[str, object], target: str, predictors: list[str],
                      datasets_left_out: list[DatasetLeftOut]) -> None:
    """Refuse a declared hypothesis on `target` naming a Predictor a Decision left out, one of
    `datasets_left_out` holds or it isn't offered, and two declared hypotheses naming one
    Predictor in different directions."""
    directions: dict[str, set[str]] = {}
    left_out = _left_out_of(run_file, target)
    for hypothesis in run_file["objective"]["hypotheses"]:
        if hypothesis["target"] != target:
            continue
        dropped = [name for name in hypothesis["predictors"] if name in left_out]
        if dropped:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names "
                   f"{', '.join(dropped)}, which a Decision on the Run plan left out of "
                   f"{target}'s Predictors. Take {', '.join(dropped)} out of the hypothesis, "
                   f"or keep it by rejecting the Proposal "
                   f"{LEAVE_OUT_PREFIX}{target}:{dropped[0]}, and call run.go() again.")
        for each in datasets_left_out:
            unread = [name for name in hypothesis["predictors"] if name in each.columns]
            if unread:
                refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names "
                       f"{joined_as_list(unread)}, which this run can't read. {each.why} Or "
                       "take the hypothesis out of the Run file.")
        absent = [name for name in hypothesis["predictors"] if name not in predictors]
        if absent:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names Predictors "
                   f"{target} isn't offered: {', '.join(absent)}. Offer them for {target}, "
                   "or take them out of the hypothesis.")
        for name in hypothesis["predictors"]:
            directions.setdefault(name, set()).add(hypothesis["direction"])
    for name, named in directions.items():
        if len(named) > 1:
            refuse(f"The declared hypotheses on {target} name {name} in different directions: "
                   f"{', '.join(sorted(named))}. Give {name} one direction in every "
                   "hypothesis that names it.")


def _target_by_part_artifact(study_folder: Path, profile: dict[str, object]) -> ArtifactData:
    """The Target's spread or follow-up on eligible Training rows."""
    target = profile["target"]
    time_to_event = profile["time_to_event"]
    names = _target_columns_of(target, time_to_event)
    columns = _analysis_columns(study_folder, profile, names)
    what = "quantiles (or each level's share)"
    if time_to_event is not None:
        summary = _follow_up_summary(pd.DataFrame(columns), time_to_event)
        what = "follow-up (its rows with an event, those censored, and the days followed)"
    else:
        summary = _summary_of(columns[target], profile["target_type"])
    return ArtifactData(
        id=artifact_id_of("table:target-by-part", target), kind="table",
        title=f"{target} in the Training part",
        caption=(f"{target}'s {what} on eligible Training rows."),
        n=len(columns[names[0]]), data=pd.DataFrame([{"part": TRAINING} | summary]))


def _follow_up_summary(table: pd.DataFrame, time_to_event: dict[str, str]) -> dict[str, object]:
    """Eligible Training follow-up, with events, censoring and days followed."""
    durations = survival.durations_of(table, time_to_event)
    events = int(durations.event.sum())
    days = exact_quantiles(durations.time, BOX_QUANTILES)
    return {"rows": len(table), "missing": len(table) - len(durations.rows),
            "events": events, "censored": len(durations.rows) - events,
            **{f"days {box}": day for box, day in zip(BOX_NAMES, days, strict=True)}}


def _summary_of(series: pd.Series, column_type: str) -> dict[str, object]:
    """A column's rows, missing values, and its five quantiles (a measure) or each level's
    share of the rows with a value (any other type)."""
    summary = {"rows": len(series), "missing": int(series.isna().sum())}
    if column_type in MEASURE_TYPES:
        quantiles = exact_quantiles(numbers_of(series), BOX_QUANTILES)
        return summary | dict(zip(BOX_NAMES, quantiles, strict=True))
    shares = series.value_counts(normalize=True, sort=False)
    return summary | {f"share {level}": float(share) for level, share in shares.items()}
