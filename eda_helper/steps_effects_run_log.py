"""effects' rows of the run log (`run_log`): what each of its steps read, chose and couldn't
estimate, from what the step itself worked out, with the values a script needs to do the same
again. Each function adds its rows to the `log` it is given, a step's `log_rows`, and names as
evidence the Artifact that holds the same result."""

from __future__ import annotations

import math
from dataclasses import asdict
from itertools import chain
from pathlib import Path

from .artifacts import json_number_of
from .best_level import BestLevelComparison
from .cache import read_column_index
from .effects_models import CONSISTENT, LOGIT, OLS, EffectDependence, NodeEffect
from .graph import (AdjustmentSet, AttachedDataset, CausalGraph, ImpliedIndependence, Node,
                    columns_of, comes_before, event_columns_among, is_searched, node_named,
                    reaches_target_without)
from .graph_data import CheckedIndependence, GraphSearch
from .records import ArtifactData, LogRow
from .run_log import record_action
from .run_log.actions import PERSON
from .run_plan import column_types_of
from .steps_explore_run_log import log_columns_read, log_link, log_versions
from .text import number_text
from .wording import as_sentence, count_of, joined_as_list, size_change_words

# Why each model was the one fitted, in effects and in experiment. A category exposure, whose
# levels are compared instead, has `_why_levels_compared`.
WHY_MODEL = {OLS: "The Target is a number, so it is fitted by least squares (OLS).",
             LOGIT: "The Target is yes or no, so it is fitted by a Logit."}
_CLUSTERED = "clustered"
_MATCHING = "It says which rows are of the same Unit, or go together by a link."
WHY_SPREAD_BY = ("The Run file's spread_by names it: each level's spread is read across its "
                 "values.")


# --- What was read ----------------------------------------------------------------------------


def log_graphs(log: list[LogRow], graphs: list[CausalGraph], modelled: list[CausalGraph],
               evidence: str) -> None:
    """Add a row for each of `graphs` as it was drawn, which `modelled` holds as the models read
    it: a Node with nothing to read is measured there by no dataset."""
    for graph, read in zip(graphs, modelled, strict=True):
        left_out = [node.name for node in read.nodes if not node.datasets]
        reason = "The Run file names this Causal graph."
        if is_searched(graph):
            reason += (" The graph search found it in an earlier run, so its effects are "
                       "estimated on the Confirmation part only.")
        if left_out:
            reason += (f" No model reads {joined_as_list(left_out)}: the Node can't be "
                       "measured, or its dataset was left out.")
        record_action(log, "graph_read", by=PERSON, evidence=evidence, reason=reason,
                      parameters={"graph": graph.version,
                                  "nodes": [_node_as_logged(node) for node in graph.nodes],
                                  "edges": graph.edges, "nodes_left_out": left_out,
                                  "found_by_search": is_searched(graph)})


def _node_as_logged(node: Node) -> dict[str, object]:
    """A Node as the graph draws it, without the person's notes on it."""
    drawn = asdict(node)
    del drawn["notes"]
    return drawn


def log_columns(log: list[LogRow], study_folder: Path, record: dict[str, object],
                graphs: list[CausalGraph], spread_by: list[str]) -> None:
    """Add a row for each column the Unit table is built from, and what prepare did to it, for
    each Target of the step's `record`, with the software versions: what a Replay script needs
    to read the data again. A dataset the links leave out isn't read, so it has no row.
    `spread_by` are the columns the Objective reads a spread across."""
    links = record["links"]
    reasons: dict[str, dict[str, str]] = {}
    for node in chain.from_iterable(graph.nodes for graph in graphs):
        for dataset in node.datasets:
            read = links["datasets"].get(dataset.dataset, {})
            if node.name == graphs[0].nodes[-1].name or not read.get("is_left_out"):
                why = _why_read_at(node, dataset, read)
                reasons[dataset.dataset] = why | reasons.get(dataset.dataset, {})
    keys_named = {}
    for read in links["datasets"].values():
        if read["keys"] is not None:
            keys_named |= dict.fromkeys(read["keys"], _MATCHING)
    cutoffs = dict.fromkeys((links["outcome"], links["cutoff_column"]),
                            "It gives each Unit's cutoff: only what was known by then is read.")
    for dataset in graphs[0].nodes[-1].datasets:
        held = column_types_of(read_column_index(study_folder / dataset.dataset))
        periods = dict.fromkeys(spread_by, WHY_SPREAD_BY)
        for column, reason in (periods | cutoffs | keys_named).items():
            if column in held:
                reasons[dataset.dataset].setdefault(column, reason)
    for name, why in reasons.items():
        log_columns_read(log, study_folder / name, record["targets"], why)
    log_versions(log, record["targets"])


def _why_read_at(node: Node, dataset: AttachedDataset, read: dict[str, object]
                 ) -> dict[str, str]:
    """Why each column of `dataset` that `node` needs is read, by how its link is `read`."""
    made = event_columns_among(node.name, columns_of(node))
    why = {column: f"The graph attaches it to the Node {node.name}."
           for column in dataset.columns if column not in made}
    keys = [] if dataset.unit_key is None else [dataset.unit_key]
    if read.get("keys") is not None:
        keys += read["keys"]
    for key in keys:
        why.setdefault(key, _MATCHING)
    if read.get("known_at") is not None:
        why.setdefault(read["known_at"], "It says when each row was known.")
    return why


def log_links(log: list[LogRow], record: dict[str, object], modelled: list[CausalGraph],
              named: list[str], evidence: str) -> None:
    """Add a row for each dataset read onto the Target's Units, by the links in the step's
    `record`. One of the `named` datasets is linked as the Run file says, so it is the person's.
    The Target's own dataset has a row only where it is one of those."""
    own = {dataset.dataset for dataset in modelled[0].nodes[-1].datasets} - set(named)
    columns: dict[str, dict[str, None]] = {}
    unit_keys = {}
    for graph in modelled:
        for node in graph.nodes[:-1]:
            for dataset in node.datasets:
                if dataset.dataset not in own:
                    columns.setdefault(dataset.dataset, {}).update(
                        dict.fromkeys(dataset.columns))
                    unit_keys[dataset.dataset] = dataset.unit_key
    for name, read_columns in columns.items():
        read = record["links"]["datasets"][name]
        keys = read["keys"]
        if keys is None:
            keys = [] if unit_keys[name] is None else [unit_keys[name]]
        how = "It has no Unit key, so each Unit takes the values of one day."
        if keys:
            how = f"Its rows are matched to the Units by {joined_as_list(keys)}."
        log_link(log, {"dataset": name, "known_at": read["known_at"]}, is_named=name in named,
                 evidence=evidence, how=how,
                 parameters={"keys": keys, "columns": list(read_columns),
                             "known_at": read["known_at"],
                             "is_known_at_named": read["is_known_at_named"]},
                 when=f"Only values known by a Unit's cutoff are read, by {read['known_at']}.")


def log_units(log: list[LogRow], record: dict[str, object], evidence: str) -> None:
    """Add a row for how the Unit table was built, from the step's `record`."""
    options = record["effects"]
    record_action(log, "units_built", by=PERSON, evidence=evidence,
                  parameters={"outcome_time": record["links"]["outcome"],
                              "cutoff_column": record["links"]["cutoff_column"],
                              "follow_up_days": options["follow_up_days"],
                              "keyless_lag_days": options["keyless_lag_days"],
                              "units": record["units"],
                              "units_left_out": record["units_left_out"],
                              "units_without_outcome_time":
                                  record["units_without_outcome_time"]},
                  reason="The graphs say which datasets measure each Node, and the Run file "
                         "says when each Unit's outcome was known and how far back to read.")


def log_data_warnings(log: list[LogRow], left_out: dict[str, str], warnings: list[str],
                      targets: list[str], evidence: str) -> None:
    """Add a row for each dataset `left_out`, by its name with why, and one for each of the
    other `warnings` on each of `targets`, which all read the same Units."""
    for dataset, why in left_out.items():
        record_action(log, "dataset_left_out", dataset=dataset, evidence=evidence,
                      parameters={"left_out": why}, reason=as_sentence(why))
    for target in targets:
        for warning in warnings:
            record_action(log, "warning_given", target=target, evidence=evidence,
                          reason=as_sentence(warning))


# --- The graph against the data ---------------------------------------------------------------


def log_graph_checks(log: list[LogRow], graph: str, checked: list[CheckedIndependence],
                     untested: list[tuple[ImpliedIndependence, str]], evidence: str) -> None:
    """Add a row for each pair of Nodes that `graph` leaves unjoined: those the data `checked`,
    and those `untested`, each with why."""
    for pair in checked:
        measured = pair.measured
        record_action(log, "graph_checked", evidence=evidence,
                      reason=as_sentence(pair.sentence),
                      parameters={"graph": graph, "first_node": pair.first_node,
                                  "second_node": pair.second_node, "given": pair.given_nodes,
                                  "contradicted": pair.contradicted,
                                  "strength": measured.strength, "low": measured.low,
                                  "high": measured.high, "threshold": measured.threshold,
                                  "rows_read": measured.rows})
    for claim, why in untested:
        record_action(log, "graph_not_checked", evidence=evidence, reason=as_sentence(why),
                      parameters={"graph": graph, "first_node": claim.first_node,
                                  "second_node": claim.second_node,
                                  "given": claim.given_nodes})


def log_graph_search(log: list[LogRow], found: GraphSearch, time_limit_minutes: float,
                     evidence: str) -> None:
    """Add a row for the graph search: how far it went and the links it `found`, and not the
    seconds it took, which differ each time."""
    links = count_of(len(found.node_links), "link")
    reason = f"The search ran to its end and found {links} between Nodes."
    if not found.ran:
        reason = "The search didn't run: even its first round would pass the time limit."
    elif found.stopped_early:
        reason = (f"The search stopped before a round that would pass the time limit, with "
                  f"{links} found between Nodes.")
    record_action(log, "graph_searched", evidence=evidence, reason=reason,
                  parameters={"ran": found.ran, "stopped_early": found.stopped_early,
                              "tests": found.tests, "time_limit_minutes": time_limit_minutes,
                              "largest_set_tested": found.largest_set_tested,
                              "found": [[link.cause, link.effect]
                                        for link in found.node_links]})


# --- Each estimate ----------------------------------------------------------------------------


def log_adjustment_set(log: list[LogRow], graph: CausalGraph, found: AdjustmentSet,
                       evidence: str) -> None:
    """Add a row for what the estimate of one exposure holds fixed under `graph`, with why each
    column is held."""
    reasons = {}
    for name in found.nodes:
        reasons |= dict.fromkeys(columns_of(node_named(graph, name)),
                                 _why_node_held(graph, found, name))
    own = [column for column in found.columns if column not in reasons]
    reasons |= dict.fromkeys(own, "The graph marks it as recorded before "
                                  f"{found.exposure_column} in the same Node, "
                                  f"{found.exposure_node}.")
    why = ("If the graph is right, no route between the exposure and the Target but the "
           "exposure's own is open once these columns are held fixed.")
    if not found.columns:
        why = ("If the graph is right, no route between the exposure and the Target but the "
               "exposure's own is open, so nothing is held fixed.")
    why += (" Something that moves both and isn't in the graph could still make them look "
            "related.")
    record_action(log, "adjustment_set_chosen", column=found.exposure_column, evidence=evidence,
                  reason=" ".join([why, *found.notes]),
                  parameters={"graph": graph.version, "node": found.exposure_node,
                              "held_fixed": found.columns, "reasons": reasons,
                              "minimal_held_fixed": found.minimal_columns,
                              "left_out": found.same_node_columns_left_out,
                              "reaches_target": found.reaches_target})


def _why_node_held(graph: CausalGraph, found: AdjustmentSet, name: str) -> str:
    """Why the columns of the Node `name` are held fixed, from where `graph` draws it."""
    exposure, target = found.exposure_node, found.target_node
    if not set(columns_of(node_named(graph, name))) & set(found.minimal_columns):
        return (f"It measures {name}, which the graph draws before {target}. It isn't needed "
                "to remove bias if the graph is right. It is held since it can make the "
                "interval narrower.")
    if not comes_before(graph, name, exposure):
        return (f"It measures {name}, which the graph draws before {target} and not before "
                f"{exposure}. It helps to close the routes to the Target other than the "
                "exposure's own.")
    if reaches_target_without(graph, name, exposure):
        return (f"It measures {name}, which the graph draws before {exposure} and, by another "
                f"route, before {target}, so it could make the two look related.")
    return (f"It measures {name}, which the graph draws before {exposure}. It helps to close "
            "the routes to the Target other than the exposure's own.")


def log_effects(log: list[LogRow], table: ArtifactData, effects: list[NodeEffect], *,
                parts: list[str], level: float, better: dict[str, str]) -> None:
    """Add a row for each of `effects`, the rows of the published `table` in order: how it was
    made on `parts` with its interval at confidence `level`, or why it couldn't be. `better`
    gives the direction that is better for each Target the Run file says one of."""
    verdicts = _verdicts_of(table)
    for place, effect in enumerate(effects):
        about = {"graph": effect.graph, "node": effect.node, "segment": effect.segment,
                 "parts": parts}
        if effect.why_not_estimated:
            record_action(log, "effect_not_estimated", target=effect.target,
                          column=effect.exposure, evidence=table.id, parameters=about,
                          reason=as_sentence(effect.why_not_estimated))
            continue
        parameters = about | _fit_parameters_of(effect, level) | {
            "contrast": _ends_of(effect.contrast_values), "contrast_text": effect.contrast,
            "levels_compared": effect.levels_compared,
            "better": better.get(effect.target), "rows_left_out": effect.rows_left_out,
            "reaches_target": effect.reaches_target, "units": effect.units,
            "estimate": effect.estimate, "low": effect.interval[0], "high": effect.interval[1],
            "p_value": effect.p_value, "adjusted_p_value": effect.adjusted_p_value,
            "risk_ratio": effect.risk_ratio, "risk_ratio_low": effect.risk_ratio_interval[0],
            "risk_ratio_high": effect.risk_ratio_interval[1],
            "minimal_held_fixed": effect.minimal_adjustment,
            "minimal_estimate": effect.minimal_estimate,
            "minimal_low": effect.minimal_interval[0],
            "minimal_high": effect.minimal_interval[1],
            "sensitivity": effect.sensitivity,
            "interval_sensitivity": effect.interval_sensitivity}
        if effect.spread_by is not None:
            levels = effect.comparison.table.set_index("level")
            parameters |= {"spread_by": effect.spread_by, "spreads": levels[
                ["spread", "spread_low", "spread_high"]].to_dict("index")}
        reason = _why_estimated(effect, better.get(effect.target))
        if verdicts is not None:
            change = table.data.iloc[place][["difference", "difference_low",
                                             "difference_high"]]
            parameters |= {"verdict": verdicts[place]} | _change_of(change.tolist())
            reason = " ".join([reason, *_what_verdict_says(
                verdicts[place], effect.estimate, change["difference"])])
        record_action(log, "effect_estimated", target=effect.target, column=effect.exposure,
                      evidence=table.id, parameters=parameters, reason=reason)


def _verdicts_of(table: ArtifactData) -> list[str] | None:
    """The verdict on each row of a table of estimates made again, None for any other table."""
    return table.data["verdict"].tolist() if "verdict" in table.data else None


def _change_of(change: list[float]) -> dict[str, float | None]:
    """How far an estimate made again is from the earlier one, with its interval's two ends."""
    names = ("change_from_earlier", "change_low", "change_high")
    return {name: json_number_of(value) for name, value in zip(names, change, strict=True)}


def _what_verdict_says(verdict: str, again: float, change: float) -> list[str]:
    """What the `verdict` on an estimate made `again` rests on, `change` from the earlier one,
    as a sentence; none where there is no earlier estimate."""
    if not verdict:
        return []
    if verdict == CONSISTENT:
        return ["It is called consistent since the interval of its change from the earlier "
                "estimate holds 0. A wide interval holds 0 easily, so that doesn't show that "
                "the two are the same."]
    size = size_change_words(again - change, again)
    return [f"Beside the earlier estimate, it is {size}. It is called not consistent since the "
            "interval of its change from the earlier estimate leaves out 0."]


def _ends_of(contrast: tuple[float, float]) -> list[float] | None:
    """A contrast's two ends, None where it has none."""
    return None if math.isnan(contrast[0]) else list(contrast)


def _fit_parameters_of(effect: NodeEffect | EffectDependence, level: float
                       ) -> dict[str, object]:
    """What the rows of an effect and of a dependence both say of its model."""
    parameters = {"standard_errors": effect.standard_error_kind,
                  "clusters": effect.days, "held_fixed": effect.adjustment,
                  "rows_read": effect.n, "confidence": level}
    if effect.standard_error_kind == _CLUSTERED:
        by = effect.clustered_by
        parameters["clustered_by"] = f"{by.noun} of {by.dataset}" if by.dataset else by.noun
    if isinstance(effect, NodeEffect):
        parameters["model"] = effect.model
    return parameters


def _why_estimated(effect: NodeEffect, better: str | None) -> str:
    """Why an effect was estimated, by this model and with these standard errors; `better` is
    the direction the Run file says is better for its Target."""
    why = f"The graph names {effect.exposure} as an exposure of {effect.node}."
    if not effect.reaches_target:
        why += (" It draws no path from there to the Target, so the estimate checks the graph "
                "and should stay near 0.")
    if effect.standard_error_kind == _CLUSTERED:
        why += (f" Units that share a {effect.clustered_by.noun} share values the model reads, "
                "so its standard errors are clustered by it.")
    if effect.comparison is not None:
        return f"{why} {_why_levels_compared(effect, better)}"
    why += f" {WHY_MODEL[effect.model]}"
    if effect.minimal_adjustment != effect.adjustment:
        width, minimal = (number_text(high - low) for low, high in (
            effect.interval, effect.minimal_interval))
        fewest = "nothing"
        if effect.minimal_adjustment:
            fewest = joined_as_list(effect.minimal_adjustment)
        why += f" Its interval is {width} wide. With {fewest} held fixed, it is {minimal} wide."
    return why


def _why_levels_compared(effect: NodeEffect, better: str | None) -> str:
    """Which level of a category exposure each other one was compared with and why, which two
    the estimate is of, and why its standard errors aren't clustered."""
    comparison = effect.comparison
    level, reference = (f"{effect.exposure} {name}" for name in effect.levels_compared)
    if effect.is_made_again:
        why = (f"The exposure is a category, and the earlier estimate compared {level} with "
               f"{reference}, so those two are compared again, whichever levels are furthest "
               "apart here.")
    elif comparison.best is not None:
        why = (f"The exposure is a category and the Run file says {better} is better, so each "
               f"level is compared with the best one here, {reference}. "
               f"{best_level_text(comparison)} The estimate is of {level}, the level furthest "
               "from it.")
    else:
        why = ("The exposure is a category and the Run file doesn't say which way is better, "
               f"so each level is compared with the one with the most Units, {reference}, and "
               f"none is called best. The estimate is of {level}, the level furthest from it.")
    why += (" The comparison (Dunnett's method) takes every Unit as independent, so its "
            "standard errors are classical and not clustered.")
    if effect.shares_values_by is not None:
        why += (f" Units that share a {effect.shares_values_by.noun} share values the model "
                "reads, and this comparison can't allow for that, so its interval can be too "
                "narrow.")
    return why


def best_level_text(comparison: BestLevelComparison) -> str:
    """Whether the best level of `comparison` is shown to be better than each other one, as a
    sentence for the log of effects and of experiment."""
    tied = comparison.others_tied_for_best
    if not tied:
        return f"Every other level is shown to be worse than {comparison.best}."
    are = "isn't" if len(tied) == 1 else "aren't"
    return (f"{joined_as_list(tied)} {are} shown to be worse than {comparison.best}, since the "
            "interval of the difference holds 0.")


def log_dependences(log: list[LogRow], table: ArtifactData, tried: list[EffectDependence], *,
                    parts: list[str], level: float) -> None:
    """Add a row for each pair of `tried`, the rows of the published `table` in order: what was
    compared on `parts` with its interval at confidence `level`, or why it wasn't."""
    verdicts = _verdicts_of(table)
    for place, each in enumerate(tried):
        about = {"graph": each.graph, "node": each.node, "modifier_node": each.modifier_node,
                 "modifier": each.modifier, "parts": parts}
        if each.why_not_tested:
            record_action(log, "dependence_not_tested", target=each.target,
                          column=each.exposure, evidence=table.id, parameters=about,
                          reason=as_sentence(each.why_not_tested))
            continue
        parameters = about | _fit_parameters_of(each, level) | {
            "cuts": each.cuts, "groups": each.compared,
            "contrast": _ends_of(each.contrast_values), "group_effects": each.group_effects,
            "found": each.is_found, "difference": each.difference, "low": each.interval[0],
            "high": each.interval[1], "p_value": each.p_value,
            "adjusted_p_value": each.adjusted_p_value, "detectable": each.detectable,
            "listed_with": each.listed_with}
        why = (f"{each.modifier} was settled before {each.exposure}, so the effect can "
               "depend on it.")
        if verdicts is not None:
            parameters["verdict"] = verdicts[place]
            change = table.data.iloc[place][["change_from_earlier", "change_low",
                                             "change_high"]]
            parameters |= _change_of(change.tolist())
            why = " ".join(["The earlier parts found that the effect depends on "
                            f"{each.modifier}, so the same two groups are compared again.",
                            *_what_verdict_says(verdicts[place], each.difference,
                                                change["change_from_earlier"])])
        record_action(log, "dependence_tested", target=each.target, column=each.exposure,
                      evidence=table.id, parameters=parameters, reason=why)


def log_graph_question(log: list[LogRow], effect: NodeEffect, columns: list[str],
                       row: dict[str, object], second: NodeEffect | None, observed: str,
                       evidence: str) -> None:
    """Add a row for one question the data ask of a graph beside `effect`: what they `observed`
    about `columns`, the published table's `row`, and the `second` estimate, which holds those
    columns fixed too, where there is one."""
    held_fixed = [] if second is None or second.why_not_estimated else second.adjustment
    record_action(log, "graph_question_asked", target=effect.target, column=effect.exposure,
                  evidence=evidence, reason=as_sentence(f"{observed} {row['note']}".strip()),
                  parameters={"graph": effect.graph, "node": row["node"], "columns": columns,
                              "question": row["question"],
                              "depends_on_answer": row["depends_on_answer"],
                              "held_fixed_with_column": held_fixed}
                  | {name: json_number_of(row[name]) for name in (
                      "estimate_with_column", "low_with_column", "high_with_column")})
