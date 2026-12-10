"""explore's `predictors_against_targets` step: the test grid of each Target against its
Predictors with each effect size, the declared hypotheses tested apart with Holm's
adjustment, the differences where a Predictor is missing, the association matrix, and the
tests the suite names (`steps_explore` says how the claims are adjusted).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import replace

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of, json_number_of
from .associations import association_matrix
from .missing_data import MissingDifference, missing_difference_sentence, missing_differences
from .records import ArtifactData, Claim, LedgerEntry, StepInputs, StepResult
from .run_file import target_name
from .run_plan import add_result
from .run_summary import gathered_sizes
from .steps_explore import (
    CATEGORY_TYPES, MEASURE_TYPES, SEED, YES_NO_TYPES, _analysis_columns, _arguments_of,
    _check_suite_names, _interval_of, _profile_of, _targets_of,
)
from .suite_tests import STANDARD_TESTS, TESTS, Outcome, grid_of, two_way_anova
from .text import number_text, percent_text
from .wording import count_of, not_detected_sentence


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


def predictors_against_targets(inputs: StepInputs) -> StepResult:
    """Each Predictor against each Target: the test grid, the association matrix, and the
    Target's difference where each Predictor is missing, each interval and test at the run's
    confidence level. The grid's exploratory tests and the missingness findings of a Target
    are one family, adjusted together."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    level = intervals.confidence_of(inputs.run_file)
    result = StepResult()
    met = []
    for target in _targets_of(inputs):
        profile = _profile_of(inputs.earlier, target)
        predictors = profile["predictors"]
        names = [target, *predictors]
        if profile["unit_key"] is not None:
            names.append(profile["unit_key"])
        columns = _analysis_columns(inputs.study_folder, profile, names)
        met.append(_pair_sizes_of(columns, profile))
        declared = _declared_predictors(inputs.run_file["objective"], target)
        rest = [name for name in predictors if name not in declared]
        units_of = {target: profile["units"]}
        smallest = _smallest_difference_of(inputs.run_file["objective"], target)
        exploratory = StepResult()
        if rest:
            exploratory = grid_of(columns, {target: rest}, SEED, profile["unit_key"],
                                  level=level, units_of=units_of)
            exploratory = _with_detectable(exploratory, smallest, level, {})
        add_result(exploratory, _missingness_of(columns, profile, level))
        add_result(result, _adjusted_as_one_family(exploratory, target))
        if declared:
            directions = _declared_directions(inputs.run_file["objective"], target)
            tested = grid_of(columns, {target: declared}, SEED, profile["unit_key"],
                             level=level, units_of=units_of,
                             directions_of={target: directions})
            tested = _with_detectable(tested, smallest, level, _holm_levels_of(tested, level))
            add_result(result, _as_declared(tested, inputs.run_file["objective"], target))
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


def _smallest_difference_of(objective: dict[str, object], target: str) -> float | None:
    """The smallest difference in `target` the Objective says matters, or None where it
    states none."""
    for entry in objective["targets"]:
        if target_name(entry["target"]) == target and "smallest_difference" in entry:
            return float(entry["smallest_difference"])
    return None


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
                 "the Training and Validation rows."),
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
