"""The 40 made Studies meant to break the Replay scripts of effects and experiment, 20 for each
(0.6 build ticket 34, part 2).

`made_effects(seed)` and `made_experiment(seed)` say what one holds; `estimated_study` and
`experimented_study` prepare its Raw data, which `made_studies.py`'s names and levels make odd,
and run it to its end. What the seeds set, each in turn:

- effects: a number Target, a yes/no one or both; few Units; missing values; odd names and
  levels; what is read from another dataset, and how; the days a dataset read by day is read
  earlier; an earlier cutoff and a limit on the days to the outcome; and which way is better.
  Every one has a number and a category exposure, a Segment for each site, a Confirmation part
  and a second graph, which lacks an arrow.
- experiment: the design, from an A/B test to a half fraction, one run of each combination,
  centre points and batches assigned together; the Target's type; missing values; odd names and
  levels; and which way is better. Every one has a column to check the balance on.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

import eda_helper as eh
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from explore_walks import decide_warned, edit_run_file, go_to_the_end, new_run, opened_run
from made_studies import ODD_LEVELS, ODD_NAMES, prepare_table
from replayed_estimates import targets_estimated_in
from replayed_visits import decided
from test_steps_effects import stub_report_in_place
from test_steps_experiment import experiment_report_kept

SEEDS = range(20)
# Between them these hold each thing a seed sets, as test_replay_made_estimates.py checks. The
# last of effects has Segments and pairs with too few Units for an estimate.
KEPT_EFFECTS = (0, 1, 2, 3, 4, 9, 18)
KEPT_EXPERIMENTS = (0, 1, 2, 3, 4, 5, 6, 7)
UNITS, FEW_UNITS = 1_500, 320
LINKS = ("several rows a key", "two keys, dates with no hour", "by day", "")
BETTER = (None, "lower", "higher")
EFFECTS_TARGETS = (("value",), ("late",), ("value", "late"))
DESIGNS = ("two groups", "two by two", "two by three", "half fraction", "one run each",
           "centre points", "batches", "many levels")
EXPERIMENT_TARGETS = ("numeric", "boolean", "integer")
FIRST_DAY = pd.Timestamp("2024-01-01")
DAYS = 200
SITES = ("north", "south")
TRUE_GRAPH, WRONG_GRAPH = "causal-graph-1", "causal-graph-2"
SECONDS = {"minute": 60, "hour": 3600, "day": 86_400}


class MadeSource(Protocol):
    """What the names and levels of a made Study go by."""

    @property
    def seed(self) -> int: ...

    @property
    def is_odd(self) -> bool: ...


def traits_of(made: object) -> set[tuple[str, object]]:
    """Each thing the seed sets, with what it is here."""
    return {(each.name, getattr(made, each.name)) for each in fields(made)
            if each.name != "seed"}


@dataclass(frozen=True, kw_only=True)
class MadeEffects:
    """What the effects Study of a `seed` holds, each as the module's docstring lists them."""

    seed: int
    targets: tuple[str, ...]
    units: int
    is_missing: bool
    is_odd: bool
    link: str
    keyless_lag_days: int
    has_cutoff: bool
    follow_up_days: int | None
    better: str | None

    @property
    def traits(self) -> set[tuple[str, object]]:
        return traits_of(self)


@dataclass(frozen=True, kw_only=True)
class MadeExperiment:
    """What the experiment of a `seed` holds, each as the module's docstring lists them."""

    seed: int
    design: str
    target_type: str
    is_missing: bool
    is_odd: bool
    better: str | None

    @property
    def traits(self) -> set[tuple[str, object]]:
        return traits_of(self)


def made_effects(seed: int) -> MadeEffects:
    """What the effects Study of `seed` holds."""
    return MadeEffects(
        seed=seed, targets=EFFECTS_TARGETS[seed % 3],
        units=FEW_UNITS if seed % 5 == 4 else UNITS, is_missing=seed % 2 == 1,
        is_odd=seed % 4 in (1, 2), link=LINKS[seed % 4], keyless_lag_days=seed // 4 % 2,
        has_cutoff=seed % 5 == 1, follow_up_days=3 if seed % 5 == 3 else None,
        better=BETTER[seed // 2 % 3])


def made_experiment(seed: int) -> MadeExperiment:
    """What the experiment of `seed` holds."""
    return MadeExperiment(
        seed=seed, design=DESIGNS[seed % 8], target_type=EXPERIMENT_TARGETS[seed % 3],
        is_missing=seed % 2 == 1, is_odd=seed % 4 in (1, 2), better=BETTER[seed // 2 % 3])


@dataclass(frozen=True, kw_only=True)
class Estimated:
    """A Study's folder, the folder of its effects or experiment run, and the Targets."""

    study_folder: Path
    run_folder: Path
    targets: list[str]


# --- effects ----------------------------------------------------------------------------------


def _stamped(times: pd.Series) -> pd.Series:
    return times.dt.strftime("%Y-%m-%d %H:%M:%S")


def _later(times: pd.Series, unit: str, low: float, high: float, rng: np.random.Generator
           ) -> pd.Series:
    """Each of `times`, from `low` to `high` of `unit` later, to the second."""
    seconds = np.round(rng.uniform(low, high, len(times)) * SECONDS[unit])
    return times + pd.to_timedelta(seconds, "s")


def names_of(plain: list[str], study: MadeSource) -> dict[str, str]:
    """The name each of the `plain` columns goes by in the Study."""
    if not study.is_odd:
        return {name: name for name in plain}
    return {name: ODD_NAMES[(place + 5 * study.seed) % len(ODD_NAMES)]
            for place, name in enumerate(plain)}


def levels_of(plain: list[str], study: MadeSource, start: int) -> np.ndarray:
    """The levels a category holds: `plain`, or as many odd ones from the place `start` on."""
    if study.is_odd:
        plain = [ODD_LEVELS[(start + place) % len(ODD_LEVELS)] for place in range(len(plain))]
    return np.array(plain, dtype=object)


def _readings_of(study: MadeEffects, orders: pd.DataFrame, ordered: pd.Series,
                 rng: np.random.Generator) -> tuple[pd.DataFrame | None, np.ndarray]:
    """The other dataset, and the heat each order's Target follows."""
    place = (ordered.dt.normalize() - FIRST_DAY).dt.days.to_numpy()
    days = pd.Series(FIRST_DAY + pd.to_timedelta(np.arange(-3, DAYS + 8), "D"))
    if study.link == "several rows a key":
        several = rng.integers(0, 4, len(orders))
        of_order = np.repeat(np.arange(len(orders)), several)
        read_at = _later(ordered.iloc[of_order].reset_index(drop=True), "hour", 0.5, 5, rng)
        heat = rng.normal(0, 1, len(of_order))
        return pd.DataFrame({
            "order_id": orders["order_id"].to_numpy()[of_order], "read_at": _stamped(read_at),
            "heat": np.round(heat, 4).astype(str)}, dtype=object), 0.4 * several
    if study.link == "two keys, dates with no hour":
        heat = rng.normal(0, 1, (len(days), len(SITES)))
        site = np.searchsorted(SITES, orders["site"].to_numpy(dtype=str))
        return pd.DataFrame({
            "site": np.tile(SITES, len(days)),
            "day": np.repeat(days.dt.strftime("%Y-%m-%d").to_numpy(), len(SITES)),
            "heat": np.round(heat.ravel(), 4).astype(str)}, dtype=object), (
                0.4 * heat[place + 3, site])
    if study.link == "by day":
        heat = rng.normal(0, 1, len(days))
        return pd.DataFrame({
            "day": days.dt.strftime("%Y-%m-%d"), "heat": np.round(heat, 4).astype(str)},
            dtype=object), 0.4 * heat[place + 3]
    return None, np.zeros(len(orders))


def _effects_tables(study: MadeEffects) -> tuple[pd.DataFrame, pd.DataFrame | None,
                                                 dict[str, str]]:
    """The Raw orders and readings of `study`, every value a string, and each plain column's
    name."""
    rng = np.random.default_rng([3434, study.seed])
    count = study.units
    ordered = pd.Series(FIRST_DAY + pd.to_timedelta(
        np.sort(rng.integers(0, DAYS, count)) * SECONDS["day"]
        + rng.integers(0, 12 * 3600, count), "s"))
    baked = _later(ordered, "hour", 6, 12, rng)
    # From a day to four, so a limit of three days leaves some outcomes out.
    shipped = _later(baked, "day", 1, 4, rng)
    grade, mode = rng.integers(0, 2, count), rng.integers(0, 3, count)
    moisture = rng.normal(0, 1, count)
    temperature = 0.6 * moisture + 0.4 * grade + rng.normal(0, 0.8, count)
    orders = pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(count)],
        "ordered_at": _stamped(ordered), "day": ordered.dt.strftime("%Y-%m-%d"),
        "site": np.array(SITES)[rng.integers(0, len(SITES), count)],
        "grade": levels_of(["A", "B"], study, 0)[grade],
        "moisture": np.round(moisture, 4).astype(str), "baked_at": _stamped(baked),
        "temperature": np.round(temperature, 4).astype(str),
        "mode": levels_of(["fast", "slow", "eco"], study, 3)[mode],
        "packed_at": _stamped(_later(baked, "hour", 1, 20, rng)),
        "shipped_at": _stamped(shipped)}, dtype=object)
    readings, followed = _readings_of(study, orders, ordered, rng)
    latent = ((0.3 + 0.5 * grade) * temperature + 0.5 * moisture + 0.4 * (mode == 1)
              + followed + rng.normal(0, 1, count))
    orders["value"] = np.round(50 + 5 * latent, 3).astype(str)
    orders["late"] = np.where(latent + rng.logistic(0, 0.5, count) > 0.6, "yes", "no")
    if study.is_missing:
        for name in ("moisture", "temperature", "mode", "value", "late"):
            orders.loc[rng.random(count) < 0.04, name] = ""
    names = {name: name for name in orders} | names_of(
        ["grade", "moisture", "temperature", "mode"], study)
    return orders.rename(columns=names), readings, names


def _effects_graphs(study: MadeEffects, names: dict[str, str]) -> list[CausalGraph]:
    """The graph the orders were made from, and one that lacks supplier's arrow into the
    Target."""
    def node(name: str, columns: list[str], exposures: list[str], dataset: str = "orders",
             unit_key: str | None = "order_id") -> Node:
        return Node(name=name, exposures=exposures, datasets=[AttachedDataset(
            dataset=f"clean-{dataset}-1", columns=columns, unit_key=unit_key)])

    nodes = [node("supplier", ["ordered_at", names["grade"], names["moisture"]], [])]
    if study.link == "several rows a key":
        nodes.append(node("readings", ["read_at", "heat", "readings: count"],
                          ["readings: count"], "readings"))
    elif study.link:
        nodes.append(node("readings", ["day", "heat"], ["heat"], "readings", None))
    made = [names["temperature"], names["mode"]]
    nodes += [node("oven", ["baked_at", *made], made),
              node("shipping", ["shipped_at", *study.targets], [])]
    edges = [("supplier", "oven"), *((each.name, "shipping") for each in nodes[:-1])]
    return [CausalGraph(version=TRUE_GRAPH, nodes=nodes, edges=edges),
            CausalGraph(version=WRONG_GRAPH, nodes=nodes,
                        edges=[edge for edge in edges if edge != ("supplier", "shipping")])]


def estimated_study(study: MadeEffects, folder: Path) -> Estimated:
    """`study` in the new `folder`, prepared, and its effects run gone to its end."""
    orders, readings, names = _effects_tables(study)
    eh.new_study(folder)
    prepare_table(folder, "orders", orders,
                  {"date_column": "ordered_at", "unit_key": "order_id",
                   "floors": {"rows": 20, "units": 5}}, {})
    datasets = ["clean-orders-1"]
    if readings is not None:
        keyed = study.link == "several rows a key"
        prepare_table(folder, "readings", readings, {
            "date_column": "read_at" if keyed else "day",
            "unit_key": "order_id" if keyed else None},
            {"repeated_unit_key:order_id": decided("reject")} if keyed else {})
        datasets.append("clean-readings-1")
    for graph in _effects_graphs(study, names):
        write_causal_graph(graph, folder)

    def name_the_run(content: dict[str, object]) -> None:
        content["objective"]["question"] = "How much does the oven change what is shipped?"
        content["objective"]["targets"] = [
            {"target": target, "notes": "",
             "predictors": [names[name] for name in ("temperature", "mode", "moisture")],
             **({"better": study.better} if study.better else {})} for target in study.targets]
        content["inputs"]["clean_datasets"] = datasets
        content["inputs"]["causal_graphs"] = [TRUE_GRAPH, WRONG_GRAPH]
        content["columns"]["grouping_columns"] = ["site"]
        content["effects"] |= {"outcome_time_column": "shipped_at",
                               "follow_up_days": study.follow_up_days,
                               "keyless_lag_days": study.keyless_lag_days}
        if study.has_cutoff:
            content["links"]["cutoff_column"] = "packed_at"
        if study.link == "two keys, dates with no hour":
            content["links"]["datasets"] = [{
                "dataset": datasets[1], "keys": ["site", "day"], "known_at": None,
                "fixed": False, "notes": ""}]

    run = new_run(folder, "effects", "made")
    edit_run_file(run._folder, name_the_run)
    with stub_report_in_place():
        go_to_the_end(opened_run(folder, "made"), decide_warned)
    return Estimated(study_folder=folder, run_folder=run._folder,
                     targets=targets_estimated_in(run._folder, study.targets))


# --- experiment -------------------------------------------------------------------------------


def _all_runs(levels: list[int], repeats: int) -> np.ndarray:
    """Each combination of so many `levels` a Factor, `repeats` times, as places."""
    return np.array(list(itertools.product(*map(range, levels))) * repeats)


def _half_fraction() -> np.ndarray:
    """Four Factors of two levels, the fourth set by the other three."""
    runs = _all_runs([2, 2, 2], 40)
    return np.column_stack([runs, runs.sum(axis=1) % 2])


def _with_centre_points() -> np.ndarray:
    """A setting at its two ends and, in fewer runs, midway, each at both levels of another
    Factor. Runs midway on every Factor at once are a response surface's, which experiment
    doesn't read (`designs.OUT_DESIGNS`)."""
    ends = _all_runs([2, 2], 40) * [2, 1]
    return np.vstack([ends, np.column_stack([np.ones(40, dtype=int), np.arange(40) % 2])])


# Each design's runs, a row each: the place of each Factor's level.
_RUNS: dict[str, Callable[[], np.ndarray]] = {
    "two groups": lambda: _all_runs([2], 300), "two by two": lambda: _all_runs([2, 2], 120),
    "two by three": lambda: _all_runs([2, 3], 80), "half fraction": _half_fraction,
    "one run each": lambda: _all_runs([2, 2, 2], 1), "centre points": _with_centre_points,
    "batches": lambda: np.repeat(_all_runs([2, 2], 12), 12, axis=0),
    "many levels": lambda: _all_runs([10], 45)}
# The designs whose Factors are numbers, as a machine's settings are.
_SETTINGS = {"half fraction": (150, 180), "one run each": (10, 20),
             "centre points": (1.5, 2.0, 2.5)}


def _target_of(study: MadeExperiment, latent: np.ndarray, rng: np.random.Generator
               ) -> np.ndarray:
    """The Target's column, every value a string."""
    if study.target_type == "boolean" and study.design != "one run each":
        # One run of each combination is too few for a yes/no model.
        return np.where(latent + rng.logistic(0, 1, len(latent)) > 0.5, "yes", "no")
    if study.target_type == "integer":
        return rng.poisson(np.exp(2 + 0.3 * latent)).astype(str)
    return np.round(50 + 4 * latent + rng.normal(0, 2, len(latent)), 3).astype(str)


def _experiment_table(study: MadeExperiment) -> tuple[pd.DataFrame, list[str]]:
    """The Raw runs of `study`, every value a string, and its Factors' names."""
    rng = np.random.default_rng([4343, study.seed])
    runs = _RUNS[study.design]()
    order = np.arange(len(runs)) if study.design == "batches" else rng.permutation(len(runs))
    runs = runs[order]
    plain = ["temperature", "pressure", "speed", "catalyst"][:runs.shape[1]]
    names = names_of(plain, study)
    table = pd.DataFrame({
        "run_id": [f"r{number:04d}" for number in range(len(runs))],
        "run_date": (FIRST_DAY + pd.to_timedelta(np.arange(len(runs)) // 5, "D"))
        .strftime("%Y-%m-%d"), "age": np.round(rng.normal(5, 1, len(runs)), 3).astype(str)},
        dtype=object)
    for place, name in enumerate(plain):
        settings = _SETTINGS.get(study.design)
        if settings is None:
            count = int(runs[:, place].max()) + 1
            settings = levels_of([f"{name} {number}" for number in range(count)], study,
                                  3 * place)
        table[names[name]] = np.array(settings, dtype=object)[runs[:, place]].astype(str)
    batch = np.arange(len(runs)) // 12
    # Ten levels a whole step apart would leave a yes/no Target all yes at the last.
    step = 0.15 if study.design == "many levels" else 1.0
    latent = step * (runs @ np.array([0.8, -0.5, 0.0, 0.3])[:runs.shape[1]])
    if study.design == "batches":
        table["batch"] = [f"b{number:02d}" for number in batch]
        latent = latent + rng.normal(0, 0.3, batch.max() + 1)[batch]
    table["result"] = _target_of(study, latent, rng)
    if study.is_missing and study.design != "one run each":
        for name in ("result", names["temperature"], "age"):
            table.loc[rng.random(len(runs)) < 0.04, name] = ""
    return table, list(names.values())


def experimented_study(study: MadeExperiment, folder: Path) -> Estimated:
    """`study` in the new `folder`, prepared, and its experiment run gone to its end."""
    table, factors = _experiment_table(study)
    eh.new_study(folder)
    prepare_table(folder, "runs", table, {"date_column": "run_date", "unit_key": "run_id",
                                          "floors": {"rows": 1, "units": 1}}, {})

    def name_the_run(content: dict[str, object]) -> None:
        content["objective"]["question"] = "Which settings change the result?"
        content["objective"]["targets"] = [
            {"target": "result", "predictors": factors, "notes": "",
             **({"better": study.better} if study.better else {})}]
        content["objective"]["hypotheses"] = [
            {"target": "result", "predictors": factors[:1], "claim": "It changes the result.",
             "direction": "two-sided", "notes": ""}]
        content["inputs"]["clean_datasets"] = ["clean-runs-1"]
        content["experiment"] |= {
            "factors": factors, "balance_columns": ["age"],
            "randomized_by": "batch" if study.design == "batches" else None,
            # With every interaction fitted, no run is left to measure the noise by.
            "three_way": [factors] if study.design == "one run each" else []}

    run = new_run(folder, "experiment", "made")
    edit_run_file(run._folder, name_the_run)
    with experiment_report_kept([]):
        go_to_the_end(opened_run(folder, "made"), decide_warned)
    return Estimated(study_folder=folder, run_folder=run._folder, targets=["result"])
