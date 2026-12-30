"""experiment's steps, in the order its Workflow (`workflows`) lists them: each a plain function
from `StepInputs` to `StepResult` that writes nothing; the runner writes what it returns.

An experiment reads one Clean dataset, every row of it: its Factors were assigned at random, so
every row answers its hypotheses and no Split is cut (no step reads `split`). What it reads is
the Run file's experiment section: the Factors, each group's planned share, the columns
measured before treatment, the unit that was assigned, the column saying whether a row got its
assignment, and any three-way interaction to fit.

1. `experiment_design` reads the design the experiment ran (`designs.design_of`): its kind,
   each Factor's levels, the rows in each combination of levels, and the terms it can't tell
   apart.
2. `experiment_checks` runs the checks, before any effect is read, each a warning and never a
   stop: the groups' sizes against the planned shares (the sample ratio, over each level of
   one Factor, or each combination of levels of several), and each Factor's groups alike
   before treatment (balance, on each column measured before it).
3. `experiment_effects` reads each Factor's effects on each Target from every row
   (`designs.effects_of`), and tests each term once: by the Type II ANOVA for a number Target,
   by the Logit's Wald test for a yes/no one (a Factor of more levels by its levels' smallest
   p-value, Bonferroni-adjusted over them), and by Lenth's PSE for an unreplicated 2-level
   design with no ANOVA. A term a declared hypothesis names is in the "declared" family,
   Holm-adjusted over every declared hypothesis, with one primary claim; every other term is
   exploratory, Benjamini-Hochberg-adjusted over each Target's. A claim about one Factor opens
   with the Factor clause, "Since <factor> was assigned at random", or says that the groups'
   sizes don't look like the planned assignment where they don't. It says where its effect is
   of being assigned (intent to treat).
4. `best_levels` compares each Factor's levels with the best one, for each Target
   (`best_level.comparison_with_best`), each level's spread read raw and with the other
   Factors held fixed: the Target less its row's combination's mean plus its level's mean.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from .artifacts import artifact_id_of, artifact_of, json_number_of
from .best_level import BestLevelComparison, comparison_with_best, refuse_absent_spread_by
from .clean_dataset import data_columns_of, open_clean_dataset
from .designs import (Balance, Design, DesignEffects, SampleRatio, _cell_name, _codes_of,
                      balance_of, design_of, effects_of, factors_of, read_at_text,
                      sample_ratio_of, tells_factors_apart, term_name,
                      third_levels_run_together)
from .effects_models import LOGIT, OLS, YES_NO_UNITS
from .intervals import (
    benjamini_hochberg_adjusted,
    confidence_of,
    holm_adjusted,
    normal_reach_of,
)
from .records import ArtifactData, Claim, LedgerEntry, LogRow, StepInputs, StepResult
from .refusals import refuse
from .run_file import (better_of, is_time_to_event, one_clean_dataset, spread_by_of,
                       target_units_of)
from .run_log import record_action
from .run_log.actions import PERSON
from .steps_effects_run_log import WHY_MODEL, WHY_SPREAD_BY, best_level_text
from .steps_explore_run_log import log_clean_datasets, log_columns_read, log_versions
from .suite_tests import ledger_id_of
from .text import number_text
from .wording import (as_sentence, count_of, factor_clause_sentence, joined_as_list,
                      level_words)

READ_ID = "test:experiment-read"
CELLS_ID = "table:experiment-cells"
CHECKS_ID = "test:experiment-checks"
SAMPLE_RATIO_ID = "table:sample-ratio"
BALANCE_ID = "table:balance"
# Each Target's effects, its ANOVA and its fit, each prefix followed by the Target's name; each
# Factor's levels against the best, followed by the Target's and the Factor's.
EFFECTS_PREFIX = "table:experiment-effects"
ANOVA_PREFIX = "table:experiment-anova"
FIT_PREFIX = "test:experiment-fit"
BEST_PREFIX = "table:best-level"
# The Test ledger's names of the tests a term is read by, and their Statistics guide entries.
ANOVA_TEST = "Type II ANOVA"
WALD_TEST = "Logit's Wald test"
LENTH_TEST = "Lenth's PSE"
SAMPLE_RATIO_TEST = "Sample ratio check"
TEST_ENTRIES = {ANOVA_TEST: "two-way-anova", WALD_TEST: "logit", LENTH_TEST: "lenth-pse",
                SAMPLE_RATIO_TEST: "sample-ratio-mismatch"}
DECLARED = "declared"
EXPLORATORY = "exploratory"


@dataclass(frozen=True, kw_only=True)
class _TermTest:
    """A term's one test: its method and p-value, and its effect with its interval where it is
    one 2-level contrast."""
    method: str
    p_value: float
    estimate: float | None
    interval: tuple[float, float] | None


@dataclass(frozen=True, kw_only=True)
class _FactorEffect:
    """A Factor's own effect on a Target, claimed once the Ledger is adjusted: the place of its
    Ledger entry, its fit and units, its test, and whether a declared hypothesis names it."""
    entry_index: int
    factor: str
    result: DesignEffects
    units: str
    test: _TermTest
    primary: bool


# --- The steps --------------------------------------------------------------------------------


def experiment_design(inputs: StepInputs) -> StepResult:
    """Open the Clean dataset the Run file names and read the design its Factors ran: its
    kind, each Factor's levels, the rows in each combination of levels, the terms it can't
    tell apart and the combinations with no rows. Refused without one Clean dataset or a
    Factor."""
    name, columns = _clean_dataset_of(inputs)
    design = _design_of(inputs, columns)
    rows = _row_count(columns)
    read = {"clean_dataset": name, "rows": rows, "kind": design.kind,
            "factors": list(design.factors),
            "levels": _level_names(design),
            "replicated": design.replicated, "alias_lines": list(design.alias_lines),
            "warnings": list(design.warnings)}
    cells = design.cells.copy()
    for factor in design.factors:
        cells[factor] = cells[factor].astype(str)
    log: list[LogRow] = []
    log_clean_datasets(log, inputs)
    _log_design(log, design)
    return StepResult(
        log_rows=log,
        artifacts=[
            ArtifactData(id=READ_ID, kind="test result", title="The experiment's design",
                         caption="The Clean dataset the experiment reads, every row of it, "
                                 "and the design its Factors ran.", n=rows, data=read),
            ArtifactData(id=CELLS_ID, kind="table",
                         title="The rows in each combination of the Factors' levels",
                         caption="Each combination of the Factors' levels the design holds, "
                                 "with the rows that ran it.", n=rows, data=cells)],
        sizes={"n": rows, "c": len(data_columns_of(columns))})


def experiment_checks(inputs: StepInputs) -> StepResult:
    """The experiment's checks, before any effect is read, each a warning: the groups' sizes
    against the planned shares (the sample ratio), over one Factor's levels or several
    Factors' combinations of levels, and each Factor's groups alike before treatment on each
    balance column."""
    section = inputs.run_file["experiment"]
    design, columns = design_and_columns_of(inputs)
    groups = _assigned_groups_of(columns, design)
    ratio = sample_ratio_of(groups, section["planned_shares"])
    n, rows = int(ratio.counts.sum()), _row_count(columns)
    planned = _planned_shares(ratio.counts.index, section["planned_shares"])
    ratio_table = pd.DataFrame({"group": [str(group) for group in ratio.counts.index],
                                "rows": ratio.counts.to_numpy(dtype=np.int64),
                                "planned_share": planned})
    balances = {}
    for factor, column in itertools.product(design.factors, section["balance_columns"]):
        balances[factor, column] = balance_of(columns, columns[factor], [column])
    log: list[LogRow] = []
    _log_sample_ratio(log, ratio, design, section["planned_shares"])
    for (factor, column), check in balances.items():
        _log_balance(log, factor, column, check)
    warning = ""
    if ratio.warning is not None:
        warning = ratio.warning
    checks = {"sample_ratio_p_value": json_number_of(ratio.p_value),
              "sample_ratio_warning": warning,
              "balance_columns": list(section["balance_columns"]),
              "balance_warnings": list(itertools.chain.from_iterable(
                  check.warnings for check in balances.values())),
              "n": n}
    artifacts = [
        ArtifactData(id=CHECKS_ID, kind="test result", title="The experiment's checks",
                     caption="The sample ratio check's p-value and warning, and each balance "
                             "warning.", n=n, data=checks),
        ArtifactData(id=SAMPLE_RATIO_ID, kind="table",
                     title="Each group's rows against its planned share",
                     caption="Each group's rows and its planned share (equal shares where the "
                             "Run file plans none), checked by a chi-square test.",
                     n=n, data=ratio_table)]
    if balances:
        artifacts.append(_balance_artifact(balances, rows))
    ledger = [LedgerEntry(method=SAMPLE_RATIO_TEST, family=EXPLORATORY, shown=True,
                          columns=list(design.factors), n=n, p_value=ratio.p_value,
                          artifact_id=SAMPLE_RATIO_ID,
                          note="a check of the groups' sizes, not adjusted")]
    return StepResult(artifacts=artifacts, ledger_entries=ledger, log_rows=log,
                      sizes={"n": rows, "c": len(data_columns_of(columns)),
                             "factors": len(design.factors),
                             "balance_columns": len(section["balance_columns"])})


def experiment_effects(inputs: StepInputs) -> StepResult:
    """Each Factor's effects on each Target, read from every row with their intervals, and
    each term tested once: a term a declared hypothesis names in the declared family,
    Holm-adjusted, with one primary claim; every other term exploratory. Each Factor's own
    effect is claimed inside its Factor clause."""
    section = inputs.run_file["experiment"]
    objective = inputs.run_file["objective"]
    level = confidence_of(inputs.run_file)
    design, columns = design_and_columns_of(inputs)
    hypotheses = objective["hypotheses"]
    artifacts, entries, effects = [], [], []
    log: list[LogRow] = []
    dataset = one_clean_dataset(inputs.run_file)
    for target in targets_of(objective):
        spread_by = spread_by_of(objective, target)
        if spread_by is not None and spread_by not in columns:
            refuse_absent_spread_by(target, spread_by, dataset)
    log_columns_read(log, inputs.study_folder / dataset, targets_of(objective),
                     _columns_read(section, objective))
    log_versions(log, targets_of(objective))
    for target in targets_of(objective):
        result = fitted_effects(columns, design, section, target, level)
        units = _units_of(objective, target, result.yes_no)
        artifacts += _effects_artifacts(result, units)
        _log_fit(log, result, design, section, level)
        tests = _term_tests(result, design, level)
        _refuse_untested(tests, target)
        declared = {_term_of(design, hypothesis): hypothesis for hypothesis in hypotheses
                    if hypothesis["target"] == target}
        for term, test in tests.items():
            hypothesis = declared.get(term)
            entries.append(LedgerEntry(
                method=test.method, family=DECLARED if hypothesis else EXPLORATORY,
                shown=True, target=target,
                columns=list(hypothesis["predictors"]) if hypothesis else list(term),
                n=len(result.fitted), estimate=test.estimate, interval=test.interval,
                p_value=test.p_value, artifact_id=artifact_id_of(EFFECTS_PREFIX, target),
                note=term_name(term)))
            if len(term) == 1:
                effects.append(_FactorEffect(entry_index=len(entries) - 1, factor=term[0],
                                             result=result, units=units, test=test,
                                             primary=hypothesis is not None))
    _refuse_unanswered(hypotheses, entries)
    entries = _adjusted(entries)
    _log_term_tests(log, entries)
    looks_as_planned = _looks_as_planned(inputs)
    claims = [_effect_claim(effect, entries[effect.entry_index], design, level,
                            looks_as_planned=looks_as_planned) for effect in effects]
    return StepResult(artifacts=artifacts, ledger_entries=entries, claims=claims, log_rows=log,
                      sizes={"n": _row_count(columns), "c": len(data_columns_of(columns)),
                             "q": _terms_count(design), "targets": len(targets_of(objective))})


def best_levels(inputs: StepInputs) -> StepResult:
    """Each Factor's levels against the best level of each Target, by Hsu's MCB, each level's
    spread read raw and with the other Factors held fixed; the best level claimed inside its
    Factor's clause where the Objective says which way is better."""
    objective = inputs.run_file["objective"]
    level = confidence_of(inputs.run_file)
    design, columns = design_and_columns_of(inputs)
    artifacts, claims = [], []
    looks_as_planned = _looks_as_planned(inputs)
    log: list[LogRow] = []
    most_periods = 1
    for target in targets_of(objective):
        spread_by = spread_by_of(objective, target)
        if spread_by is not None:
            most_periods = max(most_periods, columns[spread_by].nunique())
        fit = artifact_of(inputs.earlier["experiment_effects"],
                          artifact_id_of(FIT_PREFIX, target)).data
        values = _target_values(columns, target).to_numpy(dtype=float)
        codes = np.column_stack([_codes_of(columns[factor], design.levels[factor])
                                 for factor in design.factors])
        present = ~np.isnan(values) & (codes >= 0).all(axis=1)
        better = better_of(objective, target)
        for factor_index, factor in enumerate(design.factors):
            comparison = _comparison_of(
                values[present], codes[present], factor_index, design, better=better,
                level=level, yes_no=fit["yes_no"],
                periods=None if spread_by is None else columns[spread_by].array[present])
            table_id = artifact_id_of(BEST_PREFIX, target, factor)
            artifacts.append(_best_level_artifact(comparison, table_id, factor, target,
                                                  int(present.sum()), spread_by))
            held_fixed = [] if fit["yes_no"] else [name for name in design.factors
                                                   if name != factor]
            _log_levels(log, artifacts[-1], comparison, factor, target, better, held_fixed,
                        spread_by)
            if comparison.best is not None:
                claims.append(_best_level_claim(
                    comparison, table_id, factor, target, better, int(present.sum()),
                    fit["intent_to_treat"], looks_as_planned=looks_as_planned))
    # A spread read over a level's rows, not across periods, is one period in the costs.
    return StepResult(artifacts=artifacts, claims=claims, log_rows=log,
                      sizes={"n": _row_count(columns), "c": len(data_columns_of(columns)),
                             "mcb_calls": len(artifacts),
                             "k": max(len(levels) for levels in design.levels.values()),
                             "spread_periods": most_periods})


def _balance_artifact(balances: Mapping[tuple[str, str], Balance], rows: int) -> ArtifactData:
    """The table of every balance check, by its Factor and its column."""
    balance = pd.concat([check.table.assign(factor=factor)
                         for (factor, _), check in balances.items()], ignore_index=True)
    balance = balance[["factor", "column", "compared", "standardized_mean_difference"]]
    return ArtifactData(
        id=BALANCE_ID, kind="table",
        title="Each balance column compared between each Factor's groups",
        caption="Each column measured before treatment, its standardized mean difference "
                "between each level of each Factor and its first level.",
        n=rows, data=balance)


# --- The run log ------------------------------------------------------------------------------


def _columns_read(section: Mapping[str, object], objective: Mapping[str, object]
                  ) -> dict[str, str]:
    """Why the experiment reads each column it does, by the Run file's experiment `section` and
    its `objective`."""
    targets = targets_of(objective)
    reasons = dict.fromkeys(section["factors"], "The Run file names it as a Factor.")
    reasons |= dict.fromkeys(section["balance_columns"], "The Run file says it was measured "
                                                         "before treatment.")
    if section["randomized_by"] is not None:
        reasons.setdefault(section["randomized_by"], "The Run file says it is what was "
                                                     "assigned at random.")
    reasons |= dict.fromkeys(targets, "It is a Target.")
    for target in targets:
        if spread_by_of(objective, target) is not None:
            reasons.setdefault(spread_by_of(objective, target), WHY_SPREAD_BY)
    return reasons


def _log_design(log: list[LogRow], design: Design) -> None:
    """Add a row for the design read, whose Factors the Run file names."""
    named, each = "these Factors", "combination of them"
    if len(design.factors) == 1:
        named, each = "this Factor", "level of it"
    runs = f"ran some {each} more than once"
    if not design.replicated:
        runs = f"ran each {each} at most once"
    record_action(log, "design_read", by=PERSON, evidence=READ_ID,
                  parameters={"factors": design.factors, "levels": design.levels,
                              "kind": design.kind, "replicated": design.replicated,
                              "aliases": design.aliases, "empty_cells": design.empty_cells},
                  reason=f"The Run file names {named}, and the rows {runs}.")


def _log_sample_ratio(log: list[LogRow], ratio: SampleRatio, design: Design,
                      planned: Mapping[str, float] | None) -> None:
    """Add a row for the check of the groups' sizes against the `planned` shares."""
    plan = "equal shares, since the Run file plans none"
    if planned is not None:
        plan = "the shares the Run file plans"
    record_action(log, "randomization_checked", evidence=SAMPLE_RATIO_ID,
                  parameters={"check": "sample_ratio", "factors": design.factors,
                              "planned_shares": planned, "p_value": ratio.p_value,
                              "rows": {str(group): int(rows)
                                       for group, rows in ratio.counts.items()},
                              "warnings": [] if ratio.warning is None else [ratio.warning]},
                  reason="But for chance, random assignment gives each group its share of the "
                         f"rows: {plan}.")


def _log_balance(log: list[LogRow], factor: str, column: str, check: Balance) -> None:
    """Add a row for one balance `column` compared between the groups of one `factor`."""
    compared = check.table.set_index("compared")["standardized_mean_difference"]
    record_action(log, "randomization_checked", column=column, evidence=BALANCE_ID,
                  parameters={"check": "balance", "factor": factor,
                              "differences": compared.to_dict(), "warnings": check.warnings},
                  reason=f"The Run file says {column} was measured before treatment, so "
                         f"random assignment of {factor} leaves its groups alike on it, but "
                         "for chance.")


def _log_fit(log: list[LogRow], result: DesignEffects, design: Design,
             section: Mapping[str, object], level: float) -> None:
    """Add a row for the one model a Target's effects are read from, with every effect and each
    term left out, and a row for each of its warnings."""
    effects = result.effects[["effect", "lower", "upper"]].to_dict("index")
    terms = _terms_fitted(result, design, section["three_way"])
    model = LOGIT if result.yes_no else OLS
    why = WHY_MODEL[model]
    if result.yes_no:
        why += " Each effect is in percentage points."
    if result.clustered_by is not None:
        why += (f" The Run file says that {result.clustered_by} was assigned at random, not "
                "each row, so the standard errors are clustered by it.")
    if result.intent_to_treat:
        why += " Some rows didn't get their assignment, so each effect is of being assigned."
    lenth = result.lenth
    evidence = artifact_id_of(EFFECTS_PREFIX, result.target)
    record_action(log, "design_fitted", target=result.target, evidence=evidence, reason=why,
                  parameters={
                      "model": model, "terms": terms,
                      "terms_left_out": _terms_left_out(design, section["three_way"], terms),
                      "clustered_by": result.clustered_by,
                      "randomized_by": section["randomized_by"],
                      "intent_to_treat": result.intent_to_treat,
                      "rows_read": len(result.fitted), "confidence": level,
                      "effects": effects,
                      "lenth_pse": None if lenth is None else lenth.pse,
                      "lenth_margin": None if lenth is None else lenth.margin})
    for warning in result.warnings:
        record_action(log, "warning_given", target=result.target,
                      evidence=artifact_id_of(FIT_PREFIX, result.target),
                      reason=as_sentence(warning))


def _terms_wanted(design: Design, three_way: Sequence[Sequence[str]]) -> list[str]:
    """Each term the model was to have: every Factor, every pair of them, and each interaction
    of `three_way`."""
    wanted = [(factor,) for factor in design.factors]
    wanted += itertools.combinations(design.factors, 2)
    wanted += [tuple(sorted(named, key=design.factors.index)) for named in three_way]
    return [term_name(term) for term in wanted]


def _terms_fitted(result: DesignEffects, design: Design,
                  three_way: Sequence[Sequence[str]]) -> list[str]:
    """Each term the model of `result` fits. With a Factor of more than two levels it fits every
    term, and an interaction with that Factor has no effect of its own to name it by."""
    if any(len(levels) > 2 for levels in design.levels.values()):
        return _terms_wanted(design, three_way)
    return list(dict.fromkeys(term_name(factors_of(str(name), design.factors))
                              for name in result.effects.index))


def _terms_left_out(design: Design, three_way: Sequence[Sequence[str]], fitted: list[str]
                    ) -> dict[str, str]:
    """Why each term the model was to have isn't among those `fitted`, by its name: another
    term the design can't tell it from is."""
    why = {repeated: as_sentence(line) for (_, repeated), line in zip(
        design.aliases, design.alias_lines, strict=True)}
    return {name: why.get(name, "The rows can't tell it apart from the terms fitted.")
            for name in _terms_wanted(design, three_way) if name not in fitted}


def _log_term_tests(log: list[LogRow], entries: list[LedgerEntry]) -> None:
    """Add a row for each term's one test, from its adjusted Test ledger entry."""
    for entry in entries:
        declared = entry.family == DECLARED
        why = ("The Run file declares a hypothesis on this term, so its p-value is adjusted by "
               "Holm over the declared hypotheses.")
        if not declared:
            why = ("No declared hypothesis names this term, so it is exploratory, and its "
                   "p-value is adjusted by Benjamini-Hochberg over the Target's other such "
                   "terms.")
        record_action(log, "term_tested", target=str(entry.target),
                      evidence=str(entry.artifact_id), reason=why,
                      parameters={"term": entry.note, "method": entry.method,
                                  "declared": declared, "p_value": entry.p_value,
                                  "adjusted_p_value": entry.adjusted_p_value})


def _log_levels(log: list[LogRow], table: ArtifactData, comparison: BestLevelComparison,
                factor: str, target: str, better: str | None, held_fixed: list[str],
                spread_by: str | None) -> None:
    """Add a row for one Factor's levels compared with the best, as the published `table`
    holds them; `held_fixed` are the other Factors each level's adjusted spread takes out, and
    `spread_by` the column of periods the spread is read across, named only where there is
    one."""
    if better is None:
        why = ("The Run file doesn't say which way is better, so each level is compared with "
               f"the one with the most rows, {comparison.reference}, and none is called best.")
    else:
        why = (f"The Run file says {better} is better, so each level is compared with the best "
               f"one here, {comparison.best}. {best_level_text(comparison)}")
    levels = table.data.set_index("level")[["estimate", "difference", "low", "high", "spread",
                                            "spread_low", "spread_high", "adjusted_spread"]]
    across = {} if spread_by is None else {"spread_by": spread_by}
    record_action(log, "levels_compared", target=target, column=factor, evidence=table.id,
                  reason=why,
                  parameters=across | {"better": better, "best": comparison.best,
                              "reference": comparison.reference, "held_fixed": held_fixed,
                              "rows_read": table.n, "levels": levels.to_dict("index"),
                              "folded_into_other": comparison.folded,
                              "tied_for_best": comparison.others_tied_for_best,
                              "warnings": comparison.warnings})


# --- What the steps share ---------------------------------------------------------------------


def targets_of(objective: Mapping[str, object]) -> list[str]:
    """The Targets an experiment reads, each a column: the Objective's Targets, then any its
    hypotheses name. A time-to-event Target is refused."""
    named = [entry["target"] for entry in objective["targets"]]
    named += [hypothesis["target"] for hypothesis in objective["hypotheses"]]
    if not named:
        refuse("This experiment run names no Target. Name one in the Run file's "
               'objective.targets, such as {"target": "cycle_time"}, and call run.go() again.')
    for target in named:
        if is_time_to_event(target):
            refuse("An experiment reads a Target of one column, a number or yes/no one; a "
                   "time-to-event Target isn't read here. Name its column of numbers, such as "
                   "the days until the event, as the Target, and call run.go() again.")
    return list(dict.fromkeys(named))


def fitted_effects(columns: Mapping[str, pd.Series], design: Design,
                   section: Mapping[str, object], target: str, level: float) -> DesignEffects:
    """`design`'s effects on `target`, a yes/no Target read as 0 and 1, with the section's
    three-way interactions, unit of randomization and compliance column."""
    return effects_of(with_target_read(columns, target), design, target,
                      three_way=section["three_way"],
                      randomized_by=section["randomized_by"],
                      compliance=section["compliance"], level=level)


def with_target_read(columns: Mapping[str, pd.Series], target: str) -> dict[str, pd.Series]:
    """`columns` with `target` as the fit reads it: a yes/no Target as 0 and 1."""
    return {**columns, target: _target_values(columns, target)}


def design_and_columns_of(inputs: StepInputs) -> tuple[Design, dict[str, pd.Series]]:
    """The design and the Clean dataset's columns, as each step reads them and the Report reads
    them again to draw the experiment's graphs."""
    _, columns = _clean_dataset_of(inputs)
    return _design_of(inputs, columns), columns


def _clean_dataset_of(inputs: StepInputs) -> tuple[str, dict[str, pd.Series]]:
    """The one Clean dataset the run reads: its name and its columns."""
    name = one_clean_dataset(inputs.run_file)
    return name, open_clean_dataset(inputs.study_folder / name)


def _design_of(inputs: StepInputs, columns: Mapping[str, pd.Series]) -> Design:
    """The design of the Factors the Run file's experiment section names."""
    factors = inputs.run_file["experiment"]["factors"]
    if not factors:
        refuse("This experiment run names no Factor. Name the columns the experiment set at "
               'random in the Run file\'s experiment.factors, such as ["temperature"], and '
               "call run.go() again.")
    design = design_of(columns, list(factors))
    _refuse_factors_run_together(design, one_clean_dataset(inputs.run_file))
    return design


def _refuse_factors_run_together(design: Design, dataset: str) -> None:
    """Refused, before anything is fitted, where the runs in `dataset` can't tell the Factors
    apart: centre points, or another design whose settings move together."""
    go_on = (" with a Cleaning script, run prepare again, name the new Clean dataset in the "
             "Run file's inputs.clean_datasets, and call run.go() again.")
    third = third_levels_run_together(design)
    if third is not None:
        runs = count_of(int(third["rows"]), "run")
        refuse(f"{dataset} has {runs} with every Factor at a third level at once "
               f"({_cell_name(design.factors, third)}), as centre points are. This version of "
               "EDA Helper can't fit them: no run has one Factor alone at that level, so the "
               "rows can't say which Factor made a difference there. To go on, leave those "
               f"runs out{go_on} The experiment then compares each Factor's two other levels, "
               "and doesn't check for a curve between them.")
    if not tells_factors_apart(design):
        refuse(f"The runs in {dataset} can't tell {joined_as_list(design.factors)} apart: some "
               "of one Factor's levels were only run along with another's, as in a central "
               "composite design. So no effect of one Factor alone can be read, and this "
               "version of EDA Helper doesn't fit such a design. To go on, leave out the runs "
               f"at those levels{go_on}")


def _looks_as_planned(inputs: StepInputs) -> bool:
    """Whether the sample ratio check found the groups' sizes in line with the plan."""
    checks = artifact_of(inputs.earlier["experiment_checks"], CHECKS_ID).data
    return not checks["sample_ratio_warning"]


def _level_names(design: Design) -> dict[str, list[str]]:
    """Each Factor's levels, by the Factor, as text."""
    names = {}
    for factor, levels in design.levels.items():
        names[factor] = [str(level) for level in levels]
    return names


def _row_count(columns: Mapping[str, pd.Series]) -> int:
    return len(next(iter(columns.values())))


def _target_values(columns: Mapping[str, pd.Series], target: str) -> pd.Series:
    """The Target's column, a yes/no one (which opens as a category of False and True) as 0
    and 1, missing where it is missing."""
    values = columns[target]
    if isinstance(values.dtype, pd.CategoricalDtype) and set(values.cat.categories) <= {
            False, True}:
        codes = values.cat.codes.to_numpy()
        numbers = values.cat.categories.to_numpy(dtype=float)
        return pd.Series(np.where(codes >= 0, numbers[np.maximum(codes, 0)], np.nan),
                         index=values.index, name=target)
    return values


def _units_of(objective: Mapping[str, object], target: str, yes_no: bool) -> str:
    """The units a Target's effects are in: percentage points for a yes/no one, else those
    the Objective names ("" where it names none)."""
    if yes_no:
        return YES_NO_UNITS
    return target_units_of(objective).get(target, "")


# --- The sample ratio -------------------------------------------------------------------------


def _assigned_groups_of(columns: Mapping[str, pd.Series], design: Design) -> pd.Series:
    """Each row's group: its level of a single Factor, or its combination of several
    Factors' levels, named as the design's cells name it ("temperature high, pressure low");
    missing where a Factor is."""
    if len(design.factors) == 1:
        return columns[design.factors[0]]
    sizes = [len(design.levels[factor]) for factor in design.factors]
    codes = [_codes_of(columns[factor], design.levels[factor]) for factor in design.factors]
    usable = np.logical_and.reduce([code >= 0 for code in codes])
    combined = np.full(len(usable), -1, dtype=np.int64)
    combined[usable] = np.ravel_multi_index([code[usable] for code in codes], sizes)
    every_level = [design.levels[factor] for factor in design.factors]
    names = [_cell_name(design.factors, dict(zip(design.factors, cell, strict=True)))
             for cell in itertools.product(*every_level)]
    shown = {_cell_name(design.factors, cell)
             for cell in design.cells[design.factors].to_dict("records")}
    groups = pd.Categorical.from_codes(combined, categories=names)
    return pd.Series(groups).cat.remove_categories(
        [name for name in names if name not in shown])


def _planned_shares(groups: pd.Index, planned: Mapping[str, float] | None) -> list[float]:
    """Each group's planned share: as the Run file plans it, scaled to add to 1, or equal."""
    if planned is None:
        return [1 / len(groups)] * len(groups)
    total = sum(planned[group] for group in groups)
    return [planned[group] / total for group in groups]


# --- The effects ------------------------------------------------------------------------------


def _terms_count(design: Design) -> int:
    """The terms of the design's model: the constant, each Factor's levels but one, and each
    pair's interaction."""
    sizes = [len(design.levels[factor]) - 1 for factor in design.factors]
    pairs = sum(first * second for first, second in itertools.combinations(sizes, 2))
    return 1 + sum(sizes) + pairs


def _effects_artifacts(result: DesignEffects, units: str) -> list[ArtifactData]:
    """A Target's effects table, its ANOVA table where it has one, and its fit's summary."""
    target, n = result.target, len(result.fitted)
    in_units = f"in {units}" if units else "in its units"
    artifacts = [ArtifactData(
        id=artifact_id_of(EFFECTS_PREFIX, target), kind="table",
        title=f"Each term's effect, for {target}",
        caption=f"Each term's effect, {in_units}: a 2-level Factor's second level "
                "less its first, a Factor of more levels each level less its first, with its "
                "interval at the run's confidence level. Where another Factor has more than 2 "
                "levels, the effect is read at that Factor's first level; where it has 2, "
                "midway between them. The interactions' rows say whether a Factor's effect "
                "differs by another's level.",
        n=n, data=result.effects.reset_index())]
    if result.anova is not None:
        anova = result.anova.rename(columns={"sum_sq": "sum_of_squares", "PR(>F)": "p_value"})
        artifacts.append(ArtifactData(
            id=artifact_id_of(ANOVA_PREFIX, target), kind="table",
            title=f"The Type II ANOVA, for {target}",
            caption="Each term tested after the terms that don't contain it.",
            n=n, data=anova.rename_axis("term").reset_index()))
    lenth = result.lenth
    clustered_by = ""
    if result.clustered_by is not None:
        clustered_by = result.clustered_by
    fit = {"target": target, "yes_no": result.yes_no, "units": units,
           "intent_to_treat": result.intent_to_treat, "clustered_by": clustered_by,
           "lenth_pse": None if lenth is None else json_number_of(lenth.pse),
           "lenth_margin": None if lenth is None else json_number_of(lenth.margin),
           "warnings": list(result.warnings), "n": n}
    artifacts.append(ArtifactData(
        id=artifact_id_of(FIT_PREFIX, target), kind="test result",
        title=f"The fit of the design, for {target}",
        caption="How the effects were read: a yes/no Target in percentage points, whether "
                "they are of being assigned, the unit their errors are clustered by, Lenth's "
                "PSE, and the fit's warnings.", n=n, data=fit))
    return artifacts


def _term_tests(result: DesignEffects, design: Design, level: float
                ) -> dict[tuple[str, ...], _TermTest]:
    """Each term's one test, by its Factors: its method, p-value, and its effect with its
    interval where it is one 2-level contrast."""
    rows = {}
    for name, row in result.effects.to_dict("index").items():
        rows.setdefault(factors_of(str(name), design.factors), []).append(row)
    tests = {}
    if result.anova is not None:
        by_name = {term_name(term): term for term in rows}
        for name, p_value in result.anova["PR(>F)"].items():
            term = by_name.get(str(name), factors_of(str(name), design.factors))
            if set(term) <= set(design.factors):
                estimate, interval = _contrast_estimate_of(rows.get(term, []))
                tests[term] = _TermTest(method=ANOVA_TEST, p_value=float(p_value),
                                        estimate=estimate, interval=interval)
        return tests
    for term, effects in rows.items():
        if result.lenth is not None:
            method = LENTH_TEST
            p_values = [_lenth_p(float(row["effect"]), result) for row in effects]
        else:
            method = WALD_TEST
            p_values = [_wald_p(row, level) for row in effects]
        estimate, interval = _contrast_estimate_of(effects)
        tests[term] = _TermTest(method=method, p_value=min(1.0, min(p_values) * len(p_values)),
                                estimate=estimate, interval=interval)
    return tests


def _contrast_estimate_of(effects: list[Mapping[str, float]]
                          ) -> tuple[float | None, tuple[float, float] | None]:
    """A term's effect and interval where it is one contrast, else none."""
    if len(effects) != 1:
        return None, None
    (row,) = effects
    interval = None
    if math.isfinite(row["lower"]) and math.isfinite(row["upper"]):
        interval = (float(row["lower"]), float(row["upper"]))
    return float(row["effect"]), interval


def _wald_p(row: Mapping[str, float], level: float) -> float:
    """A Logit effect's two-sided p-value, from its estimate and its interval's half-width."""
    error = (row["upper"] - row["lower"]) / (2 * normal_reach_of(level))
    return float(2 * stats.norm.sf(abs(row["effect"]) / error))


def _lenth_p(effect: float, result: DesignEffects) -> float:
    """An unreplicated effect's two-sided p-value against Lenth's PSE, on a t distribution of
    a third as many degrees of freedom as effects."""
    return float(2 * stats.t.sf(abs(effect) / result.lenth.pse, len(result.effects) / 3))


def _term_of(design: Design, hypothesis: Mapping[str, object]) -> tuple[str, ...]:
    """The term a hypothesis names: its Factors in the design's order."""
    named = list(hypothesis["predictors"])
    if not set(named) <= set(design.factors):
        return tuple(named)
    return tuple(factor for factor in design.factors if factor in named)


def _adjusted(entries: list[LedgerEntry]) -> list[LedgerEntry]:
    """The entries with their adjusted p-values: the declared ones by Holm over every declared
    hypothesis, the rest by Benjamini-Hochberg over each Target's."""
    adjusted = _adjusted_by_family([(entry.family, entry.target) for entry in entries],
                                   [entry.p_value for entry in entries])
    return [replace(entry, adjusted_p_value=p_value)
            for entry, p_value in zip(entries, adjusted, strict=True)]


def _adjusted_by_family(tests: Sequence[tuple[str, str | None]], p_values: Sequence[float]
                        ) -> list[float]:
    """Each of `p_values` adjusted, given the family and the Target of its test in `tests`: the
    declared ones by Holm over every Target's, the rest by Benjamini-Hochberg over each
    Target's."""
    families: dict[tuple[str, str | None], list[int]] = {}
    for place, (family, target) in enumerate(tests):
        families.setdefault((family, None if family == DECLARED else target), []).append(place)
    adjusted = [float("nan")] * len(p_values)
    for (family, _), places in families.items():
        adjust = holm_adjusted if family == DECLARED else benjamini_hochberg_adjusted
        for place, p_value in zip(places, adjust([p_values[place] for place in places]),
                                  strict=True):
            adjusted[place] = float(p_value)
    return adjusted


def _refuse_untested(tests: Mapping[tuple[str, ...], _TermTest], target: str) -> None:
    """Refused where the runs give a term no test, so its p-value isn't a number."""
    untested = [term_name(term) for term, test in tests.items() if math.isnan(test.p_value)]
    if untested:
        refuse(f"The runs with a value of {target} can't test {joined_as_list(untested)}: too "
               "few combinations of the Factors' levels were run to tell it from the design's "
               "other terms. Name fewer Factors in the Run file's experiment.factors, or leave "
               "out the runs at a level that few combinations hold with a Cleaning script and "
               "run prepare again. Then call run.go() again.")


def _refuse_unanswered(hypotheses: list[Mapping[str, object]],
                       entries: list[LedgerEntry]) -> None:
    """Refused where a declared hypothesis has no Target and term of the design to answer it."""
    missing = [hypothesis["claim"] for hypothesis in hypotheses
               if not _is_answered(hypothesis, entries)]
    if missing:
        refuse(f"No Target and term of this design answers the declared "
               f"{'hypotheses' if len(missing) > 1 else 'hypothesis'} "
               f"{joined_as_list([repr(claim) for claim in missing])}. A hypothesis of an "
               "experiment names a Target and a term: one Factor, or two or three Factors for "
               "their interaction. Name them in the Run file's objective.hypotheses, then call "
               "run.go() again.")


def _is_answered(hypothesis: Mapping[str, object], entries: list[LedgerEntry]) -> bool:
    """Whether a declared entry answers `hypothesis`."""
    return any(entry.family == DECLARED and entry.target == hypothesis["target"]
               and entry.columns == list(hypothesis["predictors"]) for entry in entries)


def _effect_claim(effect: _FactorEffect, entry: LedgerEntry, design: Design,
                  level: float, *, looks_as_planned: bool) -> Claim:
    """A Factor's effect on a Target, inside its Factor clause: a 2-level Factor's second
    level against its first, or a Factor of more levels' level furthest from its first. Unless
    the assignment `looks_as_planned`, it is a difference between groups and no change."""
    factor, result, units = effect.factor, effect.result, effect.units
    levels = design.levels[factor]
    effects = result.effects
    term = claimed_term(effects, factor)
    row, compared = effects.loc[term], levels[1]
    if term != factor:
        named = [name for name in effects.index if str(name).startswith(f"{factor}: ")]
        compared = levels[1 + named.index(term)]
    size, low, high = (float(row[column]) for column in ("effect", "lower", "upper"))
    in_units = f" {'points' if result.yes_no else units}".rstrip()
    interval = ""
    if math.isfinite(low) and math.isfinite(high):
        interval = (f" ({level_words(level, 'interval')} {number_text(low)} to "
                    f"{number_text(high)})")
    # A randomised Factor's effect is a change it made (D46): the Factor clause the claim
    # opens with says what warrants the word.
    read_at = read_at_text(factor, design.levels)
    where = f", {read_at}," if read_at else ""
    text = (f"moving {factor} from {levels[0]} to {compared}{where} changed {result.target} by "
            f"{number_text(size)}{in_units}{interval}")
    if not looks_as_planned:
        text = (f"from {factor} {levels[0]} to {compared}{where or ','} {result.target} "
                f"differs by {number_text(size)}{in_units}{interval}")
    entries = [TEST_ENTRIES[effect.test.method], "factorial-designs",
               "holm" if effect.primary else "benjamini-hochberg"]
    return Claim(
        text=factor_clause_sentence(factor, text, intent_to_treat=result.intent_to_treat,
                                    looks_as_planned=looks_as_planned),
        n=len(result.fitted), primary=effect.primary,
        citations=[artifact_id_of(EFFECTS_PREFIX, result.target)], target=result.target,
        estimate=size, interval=(low, high) if interval else None, effect_in_units=size,
        units=units, guide_entries=entries,
        ledger_id=ledger_id_of(str(entry.artifact_id), entry.note))


def claimed_term(effects: pd.DataFrame, factor: str) -> str:
    """Not a step: which term of `effects`, a Target's effects table indexed by term, gives
    `factor`'s effect in its finding. For a 2-level Factor, that is its own term. For more
    levels, it is the level term whose effect is furthest from zero, the first of any tied.
    The step that states the finding and the Report that shows it both pick the term by this
    one rule."""
    if factor in effects.index:
        return factor
    named = [str(name) for name in effects.index if str(name).startswith(f"{factor}: ")]
    return max(named, key=lambda name: abs(float(effects.at[name, "effect"])))


# --- The best level ---------------------------------------------------------------------------


def _comparison_of(values: np.ndarray, codes: np.ndarray, factor_index: int, design: Design, *,
                   better: str | None, level: float, yes_no: bool,
                   periods: pd.api.extensions.ExtensionArray | None = None
                   ) -> BestLevelComparison:
    """One Factor's levels against the best, over the rows with the Target and every Factor:
    a yes/no Target as a rate; a number Target's spread also read with the other Factors held
    fixed, each row less its combination's mean plus its level's. Each spread is read across
    `periods`, each row's, where given."""
    factor = design.factors[factor_index]
    levels = np.asarray(design.levels[factor], dtype=object)[codes[:, factor_index]]
    if yes_no:
        return comparison_with_best(values.astype(bool), levels, better=better, level=level,
                                    spread_by=periods)
    sizes = [len(design.levels[name]) for name in design.factors]
    cells = np.ravel_multi_index(codes.T, sizes)
    cell_means = _means_by(values, cells)
    level_means = _means_by(values, codes[:, factor_index])
    adjusted = values - cell_means + level_means
    return comparison_with_best(values, levels, better=better, level=level, adjusted=adjusted,
                                spread_by=periods)


def _means_by(values: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Each row's group's mean of `values`."""
    sums = np.bincount(groups, weights=values)
    counts = np.bincount(groups)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (sums / counts)[groups]


def _best_level_artifact(comparison: BestLevelComparison, table_id: str, factor: str,
                         target: str, n: int, spread_by: str | None) -> ArtifactData:
    table = comparison.table.copy()
    table["level"] = table["level"].astype(str)
    notes = " ".join(warning.rstrip(".") + "." for warning in comparison.warnings)
    if comparison.spread_note:
        notes += f" {comparison.spread_note}"
    across = ""
    if spread_by is not None:
        across = (f" across the periods of {spread_by} (the standard deviation of its means "
                  "over them),")
    return ArtifactData(
        id=table_id, kind="table",
        title=f"Each level of {factor} against the reference level, for {target}",
        caption=("Each level's mean (a rate for a yes/no Target) against that of the "
                 f"reference level, {comparison.reference}, by Hsu's multiple comparisons "
                 f"with the best, with its spread{across} raw "
                 f"and with the other Factors held fixed. {notes}").strip(),
        n=n, data=table)


def _best_level_claim(comparison: BestLevelComparison, table_id: str, factor: str,
                      target: str, better: str, n: int, intent_to_treat: bool, *,
                      looks_as_planned: bool) -> Claim:
    """The best level of a Factor, inside its Factor clause, with the levels tied with it."""
    table = comparison.table
    tied = [str(level) for level, is_tied in zip(table["level"], table["tied_for_best"],
                                                  strict=True)
            if is_tied and level != comparison.best]
    with_it = "no other level is tied with it"
    if tied:
        with_it = f"{joined_as_list(tied)} {'is' if len(tied) == 1 else 'are'} tied with it"
    text = (f"{comparison.best} is the best level of {factor} for {target}, where {better} is "
            f"better, and {with_it}")
    return Claim(text=factor_clause_sentence(factor, text, intent_to_treat=intent_to_treat,
                                             looks_as_planned=looks_as_planned),
                 n=n, primary=False, citations=[table_id], target=target,
                 guide_entries=["comparison-with-the-best"])
