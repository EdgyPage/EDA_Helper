"""explore's `predictors_against_targets` step: the test grid of each Target against its
Predictors with each effect size, the declared hypotheses tested apart with Holm's
adjustment, the differences where a Predictor is missing, the association matrix, and the
tests the suite names (`steps_explore` says how the claims are adjusted).

A time-to-event Target's grid is its own (`_time_to_event_grid_of`): Kaplan-Meier curves by
level with the log-rank test for a category Predictor, a one-term Cox model for a number
Predictor, each with its hazard ratio and its restricted mean difference in days, ranked by
that difference and adjusted by Benjamini-Hochberg across them; with the follow-up whole and
each category Predictor's curves and levels, which the Report's time-to-event part reads.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import intervals, segments_survival, survival
from .artifacts import artifact_id_of, json_number_of
from .associations import association_matrix
from .missing_data import MissingDifference, missing_difference_sentence, missing_differences
from .records import ArtifactData, Claim, LedgerEntry, StepInputs, StepResult
from .run_file import better_of, smallest_difference_of
from .run_plan import add_result
from .run_summary import gathered_sizes
from .steps_explore import (
    CATEGORY_TYPES, MEASURE_TYPES, SEED, YES_NO_TYPES, _analysis_columns, _arguments_of,
    _check_suite_names, _interval_of, _objective_as_read, _profile_of, _target_columns_of,
    _targets_of,
)
from .suite_tests import (
    RANKING_COLUMNS, STANDARD_TESTS, TESTS, Outcome, grid_of, two_way_anova,
)
from .text import number_text, p_value_text, percent_text
from .wording import count_of, joined_as_list, not_detected_sentence


# The pairs of a Target and a Predictor the test grid tests, by kind, as the stated costs
# name them: both numbers, a number and a category of two levels or of more, both categories.
NUMBER_PAIRS, TWO_GROUP_PAIRS, MANY_GROUP_PAIRS, TABLE_PAIRS = (
    "number_pairs", "two_group_pairs", "many_group_pairs", "table_pairs")
# The suite's name that takes arguments after a colon for the two-way ANOVA.
TWO_WAY_ANOVA = "two_way_anova"
# The Test ledger's method for a Target's difference where a Predictor is missing, and the
# Statistics guide entry its ledger row links.
MISSINGNESS = "missingness"
MISSINGNESS_ENTRY = "missingness-and-the-target"
# The Statistics guide entry of the two-way ANOVA, a named test no tests table has a row for.
TWO_WAY_ANOVA_ENTRY = "two-way-anova"
# The Statistics guide entry a not-detected claim links for its detectable difference, and
# the opening of `wording.not_detected_sentence`'s clauses on it, which such a claim takes
# after its own sentences, since they already give its estimate and interval.
DETECTABLE_ENTRY = "detectable-difference"
DETECTABLE_CLAUSES = "With these rows,"
# What a not-detected claim says before those clauses, which are read from its interval and
# so carry any warning given on it.
NOT_DETECTED_OPENING = ("Not detected: the interval holds 0, and the figures after this are "
                        "read from it.")
# A time-to-event Target's tests, by the name the Test ledger and its ranking give each, with
# the Statistics guide entry each links, and the restricted mean's entry.
LOG_RANK, COX = "log-rank", "cox"
TIME_TO_EVENT_ENTRIES = {LOG_RANK: "log-rank", COX: "cox"}
RESTRICTED_MEAN_ENTRY = "rmst"
# A time-to-event Target's follow-up whole, and each category Predictor's Kaplan-Meier curves
# and the figures of each level, which the Report's time-to-event part reads.
FOLLOW_UP = "profile:follow-up"
CURVES = "table:kaplan-meier"
LEVELS = "table:time-to-event-levels"


def predictors_against_targets(inputs: StepInputs) -> StepResult:
    """Each Predictor against each Target: the test grid, the association matrix, and the
    Target's difference where each Predictor is missing, each interval and test at the run's
    confidence level. The grid's exploratory tests and the missingness findings of a Target
    are one family, adjusted together. A time-to-event Target's grid is its own
    (`_time_to_event_grid_of`)."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    level = intervals.confidence_of(inputs.run_file)
    result = StepResult()
    met = []
    for target in _targets_of(inputs):
        profile = _profile_of(inputs.earlier, target)
        predictors = profile["predictors"]
        time_to_event = profile["time_to_event"]
        names = [*_target_columns_of(target, time_to_event), *predictors]
        if profile["unit_key"] is not None:
            names.append(profile["unit_key"])
        columns = _analysis_columns(inputs.study_folder, profile, names)
        met.append(_pair_sizes_of(columns, profile))
        if time_to_event is not None:
            add_result(result, _time_to_event_grid_of(
                columns, profile, level, better_of(inputs.run_file["objective"], target)))
            continue
        objective = _objective_as_read(inputs.run_file["objective"], profile)
        declared = _declared_predictors(objective, target)
        rest = [name for name in predictors if name not in declared]
        units_of = {target: profile["units"]}
        smallest = smallest_difference_of(inputs.run_file["objective"], target)
        exploratory = StepResult()
        if rest:
            exploratory = grid_of(columns, {target: rest}, SEED, profile["unit_key"],
                                  level=level, units_of=units_of)
            exploratory = _with_detectable(exploratory, smallest, level, {})
        add_result(exploratory, _missingness_of(columns, profile, level))
        add_result(result, _adjusted_as_one_family(exploratory, target))
        if declared:
            directions = _declared_directions(objective, target)
            tested = grid_of(columns, {target: declared}, SEED, profile["unit_key"],
                             level=level, units_of=units_of,
                             directions_of={target: directions})
            tested = _with_detectable(tested, smallest, level, _holm_levels_of(tested, level))
            add_result(result, _as_declared(tested, objective, target))
        result.artifacts.append(_associations_artifact(columns, target, predictors, level))
        add_result(result, _named_tests_of(inputs.run_file["suite"]["add"], profile,
                                           columns, level))
    return replace(result, sizes=gathered_sizes(met))


# --- Predictors against Targets ---------------------------------------------------------------


def _declared_predictors(objective: dict[str, object], target: str) -> list[str]:
    """The Predictors of `target` a declared hypothesis names, in the order named."""
    named = []
    for hypothesis in objective["hypotheses"]:
        if hypothesis["target"] == target:
            named += hypothesis["predictors"]
    return list(dict.fromkeys(named))


def _declared_directions(objective: dict[str, object], target: str) -> dict[str, str]:
    """Each Predictor of `target` a declared hypothesis names, with the direction its
    hypothesis declares ("two-sided", "greater" or "less"), which `_check_hypotheses` holds
    to one a Predictor."""
    directions = {}
    for hypothesis in objective["hypotheses"]:
        if hypothesis["target"] == target:
            for name in hypothesis["predictors"]:
                directions.setdefault(name, hypothesis["direction"])
    return directions


def _as_declared(tested: StepResult, objective: dict[str, object], target: str) -> StepResult:
    """The grid's result on the Predictors declared hypotheses name, made the declared family:
    its ranking table's p-values adjusted by Holm across them, its ledger entries "declared",
    and its claims primary, each saying the hypothesis it answers."""
    ranked_id = artifact_id_of("table:tests-ranked", target)
    artifacts = []
    holm = {}
    for artifact in tested.artifacts:
        if artifact.id == ranked_id:
            ranking = _with_holm(artifact.data)
            holm = {str(predictor): json_number_of(adjusted) for predictor, adjusted in zip(
                ranking["predictor"], ranking["adjusted p-value"], strict=True)}
            artifact = replace(
                artifact, id=artifact_id_of(ranked_id, "declared"), data=ranking,
                caption=(f"Each Predictor a declared hypothesis on {target} names, ranked by "
                         "the size of its effect, with Holm's adjusted p-value across the "
                         "declared hypotheses' tests."))
        artifacts.append(artifact)
    entries = [replace(entry, family="declared") if entry.adjusted_p_value is None
               else replace(entry, family="declared", adjusted_p_value=holm[entry.columns[0]])
               for entry in tested.ledger_entries]
    claims = []
    declared = _declared_predictors(objective, target)
    for claim, predictor in zip(tested.claims, declared, strict=True):
        text = claim.text
        for hypothesis in objective["hypotheses"]:
            if hypothesis["target"] == target and predictor in hypothesis["predictors"]:
                text += f" Declared before the run as: \"{hypothesis['claim']}\""
        claims.append(replace(claim, primary=True, text=text))
    return replace(tested, artifacts=artifacts, ledger_entries=entries, claims=claims)


def _holm_levels_of(tested: StepResult, level: float) -> dict[str, float]:
    """The level Holm's step-down judges each of the declared tests `tested` at, by its Test
    ledger id: the run's significance level over the number of tests not yet passed, so the
    smallest p-value of three is judged at a third of it."""
    p_values = {entry.artifact_id: entry.p_value for entry in tested.ledger_entries
                if entry.adjusted_p_value is not None and entry.p_value is not None}
    ordered = sorted(p_values, key=p_values.get)
    bar = intervals.significance_level_of(level)
    return {ledger_id: bar / (len(ordered) - rank) for rank, ledger_id in enumerate(ordered)}


def _with_detectable(tested: StepResult, smallest: float | None, level: float,
                     judged_at_of: dict[str, float]) -> StepResult:
    """`tested`, each claim whose interval in the Target's units holds 0 followed by
    `NOT_DETECTED_OPENING` and the clauses of `wording.not_detected_sentence`: the difference
    its rows would have found 80% of the time, judged at its level in `judged_at_of` (by Test
    ledger id; 1 minus `level` where absent), which the claim names where it isn't that,
    and, with a `smallest` difference the Objective states, the power to find it and, where
    the 90% interval sits within it, that the groups are alike, or, on a one-sided test,
    that it gives no power."""
    return replace(tested, claims=[_with_detectable_clauses(claim, smallest, level,
                                                            judged_at_of)
                                   for claim in tested.claims])


def _with_detectable_clauses(claim: Claim, smallest: float | None, level: float,
                             judged_at_of: dict[str, float]) -> Claim:
    """`claim` with `_with_detectable`'s clauses, where its effect wasn't detected: its
    interval in the Target's units holds 0 and has at least one finite end to read."""
    if claim.effect_in_units is None or claim.interval is None:
        return claim
    low, high = claim.interval
    if not low <= 0 <= high:
        return claim
    if math.isinf(low) and math.isinf(high):
        return claim
    judged_at = judged_at_of.get(claim.ledger_id, intervals.significance_level_of(level))
    if math.isinf(low) or math.isinf(high):
        figures = _one_sided_figures(claim, level, judged_at)
    else:
        figures = _two_sided_figures(claim, smallest, level, judged_at)
    sentence = not_detected_sentence(
        f"an effect on {claim.target}", _in_units(claim.effect_in_units, claim.units),
        (number_text(low), number_text(high)), claim.n, level=level, **figures)
    clauses = sentence[sentence.index(DETECTABLE_CLAUSES):]
    if judged_at != intervals.significance_level_of(level):
        clauses += (" As one of the declared hypotheses, it is judged at Holm's level, "
                    f"{percent_text(judged_at)}.")
    if smallest is not None and "smallest_difference" not in figures:
        clauses += (" Its test is one-sided, so it gives no power to find the smallest "
                    "difference you said matters.")
    return replace(claim, text=f"{claim.text} {NOT_DETECTED_OPENING} {clauses}",
                   guide_entries=[*claim.guide_entries, DETECTABLE_ENTRY])


def _one_sided_figures(claim: Claim, level: float, judged_at: float) -> dict[str, str]:
    """`not_detected_sentence`'s figures for a claim tested one-sided, as a declared
    hypothesis can be, judged at `judged_at`: its interval has one finite bound, so its
    detectable difference is read from that bound's reach from the estimate, a one-sided
    test's at twice the two-sided level. It gets no power to find a stated difference nor the
    alike sentence, both written of two-sided tests."""
    low, high = claim.interval
    bound = high if math.isinf(low) else low
    detectable = intervals.detectable_difference_of(
        abs(bound - claim.effect_in_units), level=2 * level - 1, judged_at=2 * judged_at)
    return {"detectable": _in_units(detectable, claim.units)}


def _two_sided_figures(claim: Claim, smallest: float | None, level: float,
                       judged_at: float) -> dict[str, object]:
    """`not_detected_sentence`'s figures for a claim tested two-sided, judged at `judged_at`:
    its detectable difference, and with a `smallest` difference the Objective states, the
    power to find it and whether its 90% interval sits within it."""
    low, high = claim.interval
    half_width = (high - low) / 2
    detectable = intervals.detectable_difference_of(half_width, level=level,
                                                    judged_at=judged_at)
    figures: dict[str, object] = {"detectable": _in_units(detectable, claim.units)}
    if smallest is not None:
        figures |= {"smallest_difference": _in_units(smallest, claim.units),
                    "power": intervals.power_to_find(smallest, half_width, level=level,
                                                     judged_at=judged_at),
                    "alike": intervals.is_alike(_interval_at_90(claim, level), smallest)}
    return figures


def _interval_at_90(claim: Claim, level: float) -> tuple[float, float]:
    """A claim's interval at 90%, the level the two one-sided tests at 5% read, from its
    interval at `level`: each end's reach from the estimate scaled by the two levels' z."""
    estimate = claim.effect_in_units
    low, high = claim.interval
    scale = intervals.normal_reach_of(0.90) / intervals.normal_reach_of(level)
    return (estimate - (estimate - low) * scale, estimate + (high - estimate) * scale)


def _in_units(value: float, units: str) -> str:
    """A number in a claim's `units`, as "0.6 days", or bare where it names none."""
    return f"{number_text(value)} {units}".strip()


def _missingness_of(columns: dict[str, pd.Series], profile: dict[str, object],
                    level: float) -> StepResult:
    """For a number or yes/no Target, its difference where each Predictor is missing on 1%
    of its rows or more (`missing_data.missing_differences`, resampling the Unit key, or rows
    where there is none, at confidence `level`): each an Artifact, a Test ledger entry and an
    exploratory claim. Each entry carries its p-value as its adjusted one until
    `_adjusted_as_one_family` adjusts it with the grid's."""
    target = str(profile["target"])
    if profile["target_type"] not in (*MEASURE_TYPES, *YES_NO_TYPES):
        return StepResult()
    yes_no = profile["target_type"] in YES_NO_TYPES
    row_units = np.arange(len(columns[target]))
    if profile["unit_key"] is not None:
        key = columns[profile["unit_key"]]
        row_units = key.to_numpy()
        if isinstance(key.dtype, pd.CategoricalDtype):
            row_units = np.asarray(key.array.codes)
    differences = missing_differences(columns, target, profile["predictors"], row_units,
                                      yes_no=yes_no, seed=SEED, level=level)
    bases = [artifact_id_of("test:missingness", target, item.predictor)
             for item in differences]
    ids = _distinct_test_ids(bases, [(item.predictor, 0) for item in differences])
    result = StepResult()
    for difference, artifact_id in zip(differences, ids, strict=True):
        add_result(result, _missingness_result(difference, artifact_id,
                                               str(profile["units"]), level))
    return result


def _missingness_result(difference: MissingDifference, artifact_id: str,
                        target_units: str, level: float) -> StepResult:
    """One missingness finding as an Artifact, a Test ledger entry and an exploratory claim,
    whose sentence writes the Target's `target_units` after a mean difference, points after a
    difference in rate."""
    rows = difference.rows_missing + difference.rows_present
    interval = _interval_of(*difference.interval)
    p_value = json_number_of(difference.p_value)
    sentence = missing_difference_sentence(difference, units=target_units)
    text = (f"{sentence} Of the {count_of(rows, 'row')} holding {difference.target}, "
            f"{number_text(difference.rows_missing)} miss {difference.predictor}; the "
            f"interval resamples whole Units.")
    note = ("Counted with the grid's tests of the Target in the Benjamini-Hochberg "
            "adjustment. The p-value is read from the interval's resamples.")
    return StepResult(
        artifacts=[ArtifactData(
            id=artifact_id, kind="test result",
            title=f"{difference.target} where {difference.predictor} is missing",
            caption=(f"{difference.target}'s {difference.measure} between the rows missing "
                     f"{difference.predictor} and the rows holding it, with its "
                     f"{intervals.level_text(level)} interval resampling whole Units (seed "
                     f"{SEED}). {note}"),
            n=rows,
            data={"target": difference.target, "predictor": difference.predictor,
                  "measure": difference.measure,
                  "estimate": json_number_of(difference.estimate),
                  "interval": [json_number_of(bound) for bound in difference.interval],
                  "p-value": p_value, "rows missing": difference.rows_missing,
                  "rows present": difference.rows_present})],
        ledger_entries=[LedgerEntry(
            method=MISSINGNESS, family="exploratory", shown=True, target=difference.target,
            columns=[difference.predictor], n=rows,
            estimate=json_number_of(difference.estimate), interval=interval,
            p_value=p_value, adjusted_p_value=p_value, artifact_id=artifact_id, note=note)],
        claims=[Claim(text=text, n=rows, primary=False, citations=[artifact_id],
                      target=difference.target, estimate=json_number_of(difference.estimate),
                      interval=interval,
                      guide_entries=[MISSINGNESS_ENTRY, "benjamini-hochberg"],
                      ledger_id=artifact_id if p_value is not None else None)])


def _adjusted_as_one_family(tested: StepResult, target: str) -> StepResult:
    """`tested`, the grid's exploratory tests of `target` and its missingness findings, with
    Benjamini-Hochberg's adjustment made across them together: every ledger entry that
    carries an adjusted p-value (each pair's main test, each finding) adjusted again with the
    rest, and the ranking table's adjusted p-values set to its Predictors' entries'."""
    entries = list(tested.ledger_entries)
    members = [index for index, entry in enumerate(entries)
               if entry.adjusted_p_value is not None]
    adjusted = intervals.benjamini_hochberg_adjusted([entries[index].p_value
                                                      for index in members])
    for index, adjusted_p_value in zip(members, adjusted, strict=True):
        entries[index] = replace(entries[index], adjusted_p_value=adjusted_p_value)
    findings = [entry for entry in entries if entry.method == MISSINGNESS]
    if not findings:
        return tested
    by_predictor = {entry.columns[0]: entry.adjusted_p_value for entry in entries
                    if entry.method != MISSINGNESS and entry.adjusted_p_value is not None}
    ranked_id = artifact_id_of("table:tests-ranked", target)
    artifacts = []
    for artifact in tested.artifacts:
        if artifact.id == ranked_id:
            ranking = artifact.data.copy()
            ranking["adjusted p-value"] = [by_predictor.get(str(predictor), math.nan)
                                           for predictor in ranking["predictor"]]
            artifact = replace(artifact, data=ranking, caption=(
                f"{artifact.caption} The adjustment also counts "
                f"{count_of(len(findings), 'difference')} in {target} where a Predictor is "
                "missing."))
        artifacts.append(artifact)
    return replace(tested, artifacts=artifacts, ledger_entries=entries)


def _with_holm(ranking: pd.DataFrame) -> pd.DataFrame:
    """A copy of the ranking, its adjusted p-values Holm's across its tested Predictors."""
    ranking = ranking.copy()
    tested = ranking["p-value"].notna()
    ranking.loc[tested, "adjusted p-value"] = intervals.holm_adjusted(
        ranking.loc[tested, "p-value"].to_list())
    return ranking


def _pair_sizes_of(columns: dict[str, pd.Series], profile: dict[str, object]
                   ) -> dict[str, float]:
    """The pairs of the Target and each of its Predictors the test grid tests, by kind (both
    numbers, a number and a category of two levels or of more, both categories), and the
    levels of the widest category among them (`k`), as `columns` give them."""
    target = profile["target"]
    levels = {name: int(columns[name].nunique()) for name in [target, *profile["predictors"]]
              if profile["types"][name] in CATEGORY_TYPES}
    sizes: dict[str, float] = dict.fromkeys(
        [NUMBER_PAIRS, TWO_GROUP_PAIRS, MANY_GROUP_PAIRS, TABLE_PAIRS], 0)
    for predictor in profile["predictors"]:
        grouped = [levels[name] for name in (target, predictor) if name in levels]
        if len(grouped) == 0:
            sizes[NUMBER_PAIRS] += 1
        elif len(grouped) == 2:
            sizes[TABLE_PAIRS] += 1
        elif grouped[0] <= 2:
            sizes[TWO_GROUP_PAIRS] += 1
        else:
            sizes[MANY_GROUP_PAIRS] += 1
    sizes["k"] = max(levels.values(), default=0)
    return sizes


def _associations_artifact(columns: dict[str, pd.Series], target: str,
                           predictors: list[str], level: float) -> ArtifactData:
    """The association matrix of the Target and its Predictors, every pair measured, each
    interval at confidence `level`."""
    names = [target, *predictors]
    matrix = association_matrix({name: columns[name] for name in names}, SEED, level)
    return ArtifactData(
        id=artifact_id_of("table:associations", target), kind="table",
        title=f"How {target} and its Predictors go together, pair by pair",
        caption=(f"Every pair of {target} and its Predictors, each measured as its two types "
                 f"call for, with a {intervals.level_text(level)} interval (seed {SEED}), on "
                 "the eligible Training rows."),
        n=len(columns[target]), data=matrix)


def _named_tests_of(added: list[str], profile: dict[str, object],
                    columns: dict[str, pd.Series], level: float) -> StepResult:
    """The tests `suite.add` names for this Target: a standard value's test, or the two-way
    ANOVA of a number Target offered both its Predictors, each interval at confidence
    `level`."""
    target = profile["target"]
    outcomes = []
    added = list(dict.fromkeys(added))
    for row in STANDARD_TESTS:
        for parts in _arguments_of(added, row.name):
            if parts[1] == target:
                outcome = row.function(columns[target], float(parts[2]), level)
                outcomes.append((outcome, [], (":".join(parts), 0)))
    for parts in _arguments_of(added, TWO_WAY_ANOVA):
        if _takes_two_way_anova(profile, parts[1:3]):
            terms = two_way_anova(columns[target], columns[parts[1]], columns[parts[2]],
                                  interaction=len(parts) == 4)
            outcomes += [(outcome, parts[1:3], (":".join(parts), ordinal))
                         for ordinal, outcome in enumerate(terms)]
    bases = [artifact_id_of("test:named", target, outcome.test, outcome.predictor)
             for outcome, _, _ in outcomes]
    ids = _distinct_test_ids(bases, [key for _, _, key in outcomes])
    result = StepResult()
    for (outcome, read, _), artifact_id in zip(outcomes, ids, strict=True):
        add_result(result, _named_test_result(outcome, read, artifact_id))
    return result


def _distinct_test_ids(bases: list[str], keys: list[tuple[str, int]]) -> list[str]:
    """Keep an unambiguous test ID, and number colliding IDs in identity order."""
    available = Counter(base.casefold() for base in bases)
    taken = set(available)
    numbers: Counter[str] = Counter()
    ids = bases.copy()
    for index in sorted(range(len(bases)), key=keys.__getitem__):
        base = bases[index]
        folded = base.casefold()
        if available[folded] == 1:
            continue
        number = numbers[folded] + 1
        candidate = f"{base}-{number}"
        while candidate.casefold() in taken:
            number += 1
            candidate = f"{base}-{number}"
        taken.add(candidate.casefold())
        numbers[folded] = number
        ids[index] = candidate
    return ids


def _takes_two_way_anova(profile: dict[str, object], pair: list[str]) -> bool:
    """Whether the Target is a number offered both of `pair` as category Predictors."""
    if profile["types"][profile["target"]] not in MEASURE_TYPES:
        return False
    return all(name in profile["predictors"] and profile["types"][name] in CATEGORY_TYPES
               for name in pair)


def _named_test_result(outcome: Outcome, read: list[str], artifact_id: str) -> StepResult:
    """A named test's outcome as an Artifact, a Test ledger entry and an exploratory claim,
    grouped apart from the grid's tests."""
    effect = outcome.in_units
    if effect is None:
        effect = outcome.standardized
    data = {"test": outcome.test, "target": outcome.target, "predictor": outcome.predictor,
            "statistic": json_number_of(outcome.statistic),
            "df": [json_number_of(df) for df in outcome.df],
            "p-value": json_number_of(outcome.p_value), "n": outcome.n,
            "measure": effect.measure, "estimate": json_number_of(effect.estimate),
            "95% interval": [json_number_of(bound) for bound in effect.interval],
            "note": outcome.note}
    interval = _interval_of(*effect.interval)
    note = "Named in the Run file's suite.add; not adjusted with the grid's tests."
    text = (f"{outcome.test} of {outcome.target} against {outcome.predictor}: "
            f"{effect.measure}. {note}")
    p_value = json_number_of(outcome.p_value)
    return StepResult(
        artifacts=[ArtifactData(id=artifact_id, kind="test result",
                                title=f"{outcome.test}: {outcome.target}, {outcome.predictor}",
                                caption=note, n=outcome.n, data=data)],
        ledger_entries=[LedgerEntry(
            method=outcome.test, family="exploratory", shown=True, target=outcome.target,
            columns=read, n=outcome.n, estimate=json_number_of(effect.estimate),
            interval=interval, p_value=p_value,
            artifact_id=artifact_id, note=note)],
        claims=[Claim(text=text, n=outcome.n, primary=False, citations=[artifact_id],
                      target=outcome.target, estimate=json_number_of(effect.estimate),
                      interval=interval, guide_entries=[_guide_entry_of(outcome.test)],
                      ledger_id=artifact_id if p_value is not None else None)])


def _guide_entry_of(test: str) -> str:
    """The Statistics guide entry of a test explore runs, by its name: a row of the tests
    tables', or the two-way ANOVA's."""
    entries = [row.guide_entry for row in [*TESTS, *STANDARD_TESTS] if row.name == test]
    if entries:
        return entries[0]
    return TWO_WAY_ANOVA_ENTRY


# --- A time-to-event Target's grid ------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _TimeToEventTest:
    """One Predictor's test against a time-to-event Target: the `test` (`LOG_RANK` or
    `COX`), its `statistic` in words and its p-value, on `n` Units; the hazard ratio
    (`hazard`, as `hazard_measure` says) and the restricted mean difference in days
    (`restricted`, as `restricted_measure` says), each with its interval; and its
    `warnings`: on the hazards' proportionality, and where the restricted mean's horizon
    passes a compared group's last day followed; and `chosen`, the sentence saying how a
    category's two levels compared were chosen (empty for a number)."""
    predictor: str
    test: str
    statistic: str
    p_value: float
    n: int
    hazard: survival.Estimate
    hazard_measure: str
    restricted: survival.Estimate
    restricted_measure: str
    warnings: list[str]
    chosen: str = ""


def _time_to_event_grid_of(columns: dict[str, pd.Series], profile: dict[str, object],
                           level: float, better: str | None) -> StepResult:
    """A time-to-event Target's grid: each Predictor's test as an Artifact, a Test ledger
    entry and an exploratory claim, ranked by its restricted mean difference with
    Benjamini-Hochberg's adjustment across them; then the follow-up whole and each category
    Predictor's curves and figures (`_follow_up_artifacts_of`). A category is tested by
    `_log_rank_test_of` where its rows hold two levels or more, a number by `_cox_test_of`
    where they hold a spread; a Predictor with neither isn't tested. A category's levels
    compared are the best and the worst by the Target's `better` ("higher" or "lower" days),
    the longest and the shortest without the event where it names none. One row per Unit is
    followed, its first, where the profile names a Unit key."""
    target = str(profile["target"])
    durations = survival.durations_of(pd.DataFrame(columns), profile["time_to_event"],
                                      unit=profile["unit_key"])
    tests, drawn = [], {}
    for name in profile["predictors"]:
        if profile["types"][name] in CATEGORY_TYPES:
            groups = _levels_as_text(columns[name])
            levels = _drawn_levels_of(durations, groups)
            if len(levels) >= 2:
                drawn[name] = (groups, levels)
                tests.append(_log_rank_test_of(durations, groups, levels, name, level,
                                               better))
            continue
        numbers = pd.to_numeric(columns[name], errors="coerce").astype(float)
        if numbers.nunique() >= 2:
            tests.append(_cox_test_of(durations, numbers, name, level))
    adjusted = intervals.benjamini_hochberg_adjusted([test.p_value for test in tests])
    result = StepResult(artifacts=[_time_to_event_ranking(target, tests, adjusted)])
    for test, adjusted_p_value in zip(tests, adjusted, strict=True):
        add_result(result, _time_to_event_test_result(target, test, adjusted_p_value, level))
    add_result(result, _follow_up_artifacts_of(durations, drawn, profile, level))
    return result


def _log_rank_test_of(durations: survival.Durations, groups: pd.Series, levels: list[str],
                      name: str, level: float, better: str | None) -> _TimeToEventTest:
    """The category `name`'s log-rank test across its `levels` drawn, its rows' levels as
    text `groups`, against the Target's follow-up `durations`, with the hazard ratio and the
    restricted mean difference of the best level against the worst by `better`: the
    shortest restricted mean time to the event against the longest where `better` is
    "lower", else the longest against the shortest; and the sentence saying which."""
    longest, shortest = _extreme_levels_of(durations, groups, levels, level)
    best, worst = (shortest, longest) if better == "lower" else (longest, shortest)
    chosen_as = {"lower": "the best and the worst for this Target, where fewer days is better",
                 "higher": "the best and the worst for this Target, where more days is better",
                 None: "the longest and the shortest without the event"}[better]
    log_rank = survival.log_rank_of(durations, groups)
    return _TimeToEventTest(
        predictor=name, test=LOG_RANK, p_value=log_rank.p_value,
        n=int(pd.notna(groups.to_numpy()[durations.rows]).sum()),
        statistic=(f"chi-square {number_text(log_rank.statistic)} on "
                   f"{count_of(log_rank.degrees_of_freedom, 'degree')} of freedom"),
        hazard=survival.hazard_ratio_of(durations, groups, best, worst, level=level),
        hazard_measure=f"hazard ratio ({best} over {worst})",
        restricted=survival.restricted_mean_difference_of(durations, groups, best, worst,
                                                          level=level),
        restricted_measure=_restricted_measure(f"{best} less {worst}"),
        warnings=_past_last_day_warnings(durations, groups, [best, worst]),
        chosen=(f"The two levels compared were chosen as {chosen_as}, so their difference is "
                "the largest among the levels."))


def _cox_test_of(durations: survival.Durations, numbers: pd.Series, name: str,
                 level: float) -> _TimeToEventTest:
    """The number `name`'s one-term Cox model against the Target's follow-up `durations`:
    its hazard ratio per one more, the restricted mean difference of the rows above its
    median against the rest (at or above it against those below, where none is above), and
    a warning where its hazards may not be proportional."""
    middle = float(numbers.median())
    higher = numbers > middle
    upper, lower = f"above {number_text(middle)}", f"{number_text(middle)} or under"
    if not higher.any():
        higher = numbers >= middle
        upper, lower = f"{number_text(middle)} or more", f"under {number_text(middle)}"
    halves = pd.Series(np.where(higher, upper, lower),
                       dtype="object").where(numbers.notna(), None)
    cox = survival.cox_of(durations, numbers, level=level)
    has_value = numbers.notna().to_numpy()[durations.rows]
    proportional = survival.proportional_hazards_warning(durations.at(has_value), numbers,
                                                         level=level)
    warnings = [] if proportional is None else [proportional]
    warnings += _past_last_day_warnings(durations, halves, [upper, lower])
    return _TimeToEventTest(
        predictor=name, test=COX, p_value=float(cox.p_value), n=int(has_value.sum()),
        statistic="the Wald test of its one term", hazard=cox,
        hazard_measure=f"hazard ratio per one more {name}",
        restricted=survival.restricted_mean_difference_of(durations, halves, upper, lower,
                                                          level=level),
        restricted_measure=_restricted_measure(f"{name} {upper} less {lower}"),
        warnings=warnings)


def _levels_as_text(values: pd.Series) -> pd.Series:
    """A category's levels as text, a missing value as None, so a yes/no's levels read as
    the category's do."""
    return values.astype("object").astype(str).where(values.notna(), None)


def _drawn_levels_of(durations: survival.Durations, groups: pd.Series) -> list[str]:
    """The levels of `groups` the survival methods read: the `survival.KAPLAN_MEIER_LEVELS`
    largest among the rows `durations` kept, largest first."""
    kept = groups.to_numpy()[durations.rows]
    counts = pd.Series(kept).value_counts()
    return [str(level) for level in counts.index[:survival.KAPLAN_MEIER_LEVELS]]


def _extreme_levels_of(durations: survival.Durations, groups: pd.Series, levels: list[str],
                       level: float) -> tuple[str, str]:
    """Of `levels`, the one with the longest restricted mean time to the event and the one
    with the shortest, each read against the largest level."""
    first, *rest = levels
    against_first = {first: 0.0} | {
        other: survival.restricted_mean_difference_of(durations, groups, other, first,
                                                      level=level).estimate
        for other in rest}
    return (max(against_first, key=against_first.get),
            min(against_first, key=against_first.get))


def _past_last_day_warnings(durations: survival.Durations, groups: pd.Series,
                            compared: list[str]) -> list[str]:
    """A warning where the restricted mean's horizon passes the last day any of the
    `compared` levels of `groups` was followed, since no Unit of that level is followed past
    that day; none where every one was followed past it."""
    horizon = survival.HORIZON_DAYS[-1]
    kept = groups.to_numpy()[durations.rows]
    last_days = {name: float(durations.time[kept == name].max()) for name in compared}
    short = [(name, day) for name, day in last_days.items() if day < horizon]
    if not short:
        return []
    days = joined_as_list([f"{name} at {number_text(day)} days" for name, day in short])
    return [f"The restricted mean reads to {number_text(horizon)} days, past the last day "
            f"followed of {days}: past that day no Unit of the group is followed, so take the "
            "difference as a rough guide."]


def _restricted_measure(compared: str) -> str:
    """The measure of a restricted mean difference in days, with what it compares."""
    return (f"restricted mean difference to {number_text(survival.HORIZON_DAYS[-1])} days "
            f"({compared})")


def _time_to_event_ranking(target: str, tests: list[_TimeToEventTest],
                           adjusted: list[float]) -> ArtifactData:
    """A time-to-event Target's Predictors ranked by the size of their restricted mean
    difference in days, as the grid's ranking table holds its columns, the hazard ratio in
    place of a standardized effect."""
    rows = [[test.predictor, test.test, test.restricted_measure, test.restricted.estimate,
             *test.restricted.interval, test.hazard_measure, test.hazard.estimate,
             *test.hazard.interval, test.p_value, adjusted_p_value, test.n, "", math.nan,
             None, "the restricted mean difference in days", ""]
            for test, adjusted_p_value in zip(tests, adjusted, strict=True)]
    ranking = pd.DataFrame(rows, columns=RANKING_COLUMNS[1:])
    ranking = ranking.iloc[ranking["estimate"].abs().sort_values(
        ascending=False, na_position="last").index].reset_index(drop=True)
    ranking.insert(0, "rank", range(1, len(ranking) + 1))
    return ArtifactData(
        id=artifact_id_of("table:tests-ranked", target), kind="table",
        title=f"{target}'s Predictors ranked by effect size",
        caption=(f"Each Predictor of {target}, ranked by the size of its restricted mean "
                 "difference in days, with its hazard ratio and Benjamini-Hochberg's adjusted "
                 "p-value across them."),
        n=int(ranking["n"].max()) if len(ranking) else 0, data=ranking)


def _time_to_event_test_result(target: str, test: _TimeToEventTest, adjusted_p_value: float,
                               level: float) -> StepResult:
    """One Predictor's test against a time-to-event Target as an Artifact, a Test ledger
    entry carrying its hazard ratio, and an exploratory claim that says its hazard ratio and
    its restricted mean difference, each with its interval at confidence `level`."""
    artifact_id = artifact_id_of("test:grid", target, test.predictor, test.test)
    hazard = _interval_of(*test.hazard.interval)
    restricted = test.restricted
    restricted_low, restricted_high = restricted.interval
    note = ("Exploratory, with Benjamini-Hochberg's adjustment across the Target's Predictors. "
            "The restricted mean is the mean days without the event within "
            f"{segments_survival.RESTRICTED_SPAN}.")
    if test.chosen:
        note += f" {test.chosen}"
    said = " ".join([note, *test.warnings])
    in_units = {"measure": test.restricted_measure,
                "estimate": json_number_of(restricted.estimate),
                "95% interval": [json_number_of(bound) for bound in restricted.interval],
                "interval method": "Wald, from the Kaplan-Meier curve's variance",
                "n": test.n}
    data = {"test": test.test, "target": target, "predictor": test.predictor,
            "statistic": test.statistic, "p-value": json_number_of(test.p_value),
            "n": test.n, "hazard ratio": {
                "measure": test.hazard_measure,
                "estimate": json_number_of(test.hazard.estimate),
                "95% interval": [json_number_of(bound) for bound in test.hazard.interval]},
            "in units": in_units, "note": said}
    interval_words = intervals.level_text(level)
    text = (f"{test.predictor} against {target}: by the {_test_words(test.test)} "
            f"({test.statistic}, {p_value_text(test.p_value)}), the {test.hazard_measure} is "
            f"{number_text(test.hazard.estimate)} ({interval_words} interval "
            f"{number_text(hazard[0])} to {number_text(hazard[1])}), and the "
            f"{test.restricted_measure} is {number_text(restricted.estimate)} days on average "
            f"({number_text(restricted_low)} to {number_text(restricted_high)}). {said}")
    entries = [TIME_TO_EVENT_ENTRIES[test.test], RESTRICTED_MEAN_ENTRY, "benjamini-hochberg"]
    return StepResult(
        artifacts=[ArtifactData(id=artifact_id, kind="test result",
                                title=f"{test.predictor} against {target}", caption=note,
                                n=test.n, data=data)],
        ledger_entries=[LedgerEntry(
            method=test.test, family="exploratory", shown=True, target=target,
            columns=[test.predictor], n=test.n,
            estimate=json_number_of(test.hazard.estimate), interval=hazard,
            p_value=json_number_of(test.p_value),
            adjusted_p_value=json_number_of(adjusted_p_value), artifact_id=artifact_id,
            note=f"The estimate is the {test.hazard_measure}.")],
        claims=[Claim(text=text, n=test.n, primary=False, citations=[artifact_id],
                      target=target, estimate=json_number_of(test.hazard.estimate),
                      interval=hazard, guide_entries=entries, ledger_id=artifact_id)])


def _test_words(test: str) -> str:
    """A time-to-event test, as a claim names it."""
    return "log-rank test" if test == LOG_RANK else "one-term Cox model"


def _follow_up_artifacts_of(durations: survival.Durations,
                            drawn: dict[str, tuple[pd.Series, list[str]]],
                            profile: dict[str, object], level: float) -> StepResult:
    """What the Report's time-to-event part draws and reads: the follow-up whole
    (`FOLLOW_UP`: the Units followed, censored, entered late and left out, with the warnings
    on them), and the Kaplan-Meier curves (`CURVES`) and each level's figures (`LEVELS`) of
    every Unit together and of each category Predictor `drawn`, by its rows' levels as text
    and its levels drawn."""
    target = str(profile["target"])
    follow_up = {"target": target, "followed": len(durations.time),
                 "censored": durations.censored, "delayed": durations.delayed,
                 "left_out": durations.left_out, "warnings": durations.warnings,
                 "horizons": list(survival.HORIZON_DAYS), "unit_key": profile["unit_key"],
                 "by": list(drawn)}
    result = StepResult()
    views = [("", [(None, np.ones(len(durations.time), dtype=bool))])]
    for name, (groups, levels) in drawn.items():
        kept = groups.to_numpy()[durations.rows]
        views.append((name, [(each, kept == each) for each in levels]))
    for name, parts in views:
        curves, rows = [], []
        for each, in_level in parts:
            part = durations.at(in_level)
            curve = replace(survival.kaplan_meier_of(part, level=level)[0], group=each)
            curves.append(curve)
            rows.append(_level_row(curve, part, level))
        whose = f"{target} by {name}" if name else target
        result.artifacts.extend([
            ArtifactData(id=artifact_id_of(CURVES, target, name), kind="table",
                         title=f"The Kaplan-Meier curves of {whose}",
                         caption=(f"Each step of each curve: from each day on, the share of "
                                  "Units still without the event, with its "
                                  f"{intervals.level_text(level)} log-log band."),
                         n=len(durations.time), data=_curves_table(curves)),
            ArtifactData(id=artifact_id_of(LEVELS, target, name), kind="table",
                         title=f"How long until the event, {whose}",
                         caption=("Each curve's Units, events and censored Units, its median "
                                  "days to the event, its share without the event at each "
                                  "horizon, and its restricted mean days without the event, "
                                  f"each with its {intervals.level_text(level)} interval. A "
                                  "share is blank past the last day any of the curve's Units "
                                  "was followed, unless the curve has fallen to 0."),
                         n=len(durations.time), data=pd.DataFrame(rows))])
    result.artifacts.insert(0, ArtifactData(
        id=artifact_id_of(FOLLOW_UP, target), kind="test result",
        title=f"The follow-up of {target}",
        caption=("The Units followed until the event or the data's end, those censored there, "
                 "those that entered late, and the rows left out for no usable follow-up."),
        n=len(durations.time), data=follow_up))
    return result


def _level_row(curve: survival.Curve, part: survival.Durations, level: float
               ) -> dict[str, object]:
    """One curve's row of the `LEVELS` table, its level "every Unit" for the curve of every
    Unit (`curve.group` None)."""
    name = curve.group
    if name is None:
        name = "every Unit"
    row = {"level": name, "units": len(part.time), "events": int(part.event.sum()),
           "censored": part.censored}
    row |= segments_survival.figures_of(curve, survival.restricted_mean_of(part, level=level))
    for day, (share, low, high) in curve.at_horizons.items():
        row |= {f"share at {day} days": share, f"share at {day} days low": low,
                f"share at {day} days high": high}
    return row


def _curves_table(curves: list[survival.Curve]) -> pd.DataFrame:
    """Every step of `curves`, one row each: its group ("" for the curve of every Unit,
    whose `group` is None), day, share and band."""
    steps = []
    for curve in curves:
        group = curve.group
        if group is None:
            group = ""
        steps.append(pd.DataFrame({"group": group, "day": curve.time, "share": curve.share,
                                   "lower": curve.lower, "upper": curve.upper}))
    return pd.concat(steps, ignore_index=True)
