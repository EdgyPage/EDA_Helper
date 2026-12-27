"""Questions 2 and 4: which forms, how many places and which proof. One job is one Study: every
form of every number pair gets every kind of evidence, `rules_of` turns that into what each rule
keeps, and the small models say what `WORTH_RULES` are worth on fresh rows."""

from __future__ import annotations

from itertools import combinations, product
from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd
from scipy import stats

from eda_helper import interactions
from eda_helper.clean_dataset import PART_COLUMN

from adversarial_studies import adversarial_study
from shaped_studies import columns_of, shaped_study

FRESH = 4000
FORM_SETS = {"one way": ("ratio",), "both ways": ("ratio", "reverse"), "share": ("share",),
             "log ratio": ("log ratio",), "both ways, share": ("ratio", "reverse", "share"),
             "every form": r.FORMS}
# "best form" sends one form a pair, the strongest on Training; its proof counts what it sends.
FORM_RULES = (*FORM_SETS, "best form")
# Which pairs are sent to Validation. "ten" and "twenty-five" are the first by today's screen;
# "ten by slope" the first by the forms' own Training slopes beside bent mains; "gate" every
# pair with a form whose Training slope passes at 10% false finds over all pairs and forms.
PLACES = ("ten", "twenty-five", "all", "ten by slope", "gate")
# "loss" is today's proof. "square" is it by squared miss. "slope" is the feature's slope on
# Validation beside its pair's two lines, one-sided in Training's direction; "bent slope" beside
# every column, each free to bend. "twice" asks Training's bent slope to pass at 5% over every
# pair and form, then Validation's as "bent slope".
PROOFS = ("loss", "square", "slope", "bent slope", "twice")
TODAY = "today"
READY = "both ways | ten | loss"
WORTH_RULES = (
    TODAY, READY, "share | ten | loss", "every form | ten | loss", "every form | all | loss",
    "both ways | ten | bent slope", "share | ten | bent slope", "every form | ten | bent slope",
    "every form | all | bent slope", "best form | gate | bent slope",
    "both ways | gate | bent slope", "share | gate | bent slope",
    "best form | all | slope", "best form | gate | twice", "both ways | gate | twice",
    "both ways, share | gate | bent slope")


def study_of(job: dict) -> dict:
    """The job's Study: its table, Target, truth, Units, planted pair and parts."""
    rows, number = job["rows"], job["number"]
    unit = job.get("rows_a_unit", 1)
    is_yes_no = job["yes_no"]
    parts = r.parts_of(rows, rows // 3 // unit * unit, FRESH)
    total = parts[2][-1] + 1
    kind = "boolean" if is_yes_no else "numeric"
    seed = [202, job["cell"], number]
    pair = None
    if job["source"] == "adversarial":
        study = adversarial_study(seed, rows=total, plan=job["plan"], target_type=kind,
                                  noise=job.get("noise", "normal"), rows_a_unit=unit,
                                  background=job.get("background", 0.0))
        table, units = study.table, study.units
        expected = study.truth.expected_of(table)
        if study.truth.shape == "ratio":
            pair = tuple(sorted(study.truth.predictors))
    else:
        study = shaped_study(seed, rows=total, truth=job["plan"], share=0.2, target_type=kind,
                             zeros=job["zeros"])
        table, units, pair = study.table, np.arange(total), study.pair
        expected = study.signal * np.sqrt(0.2)
        if is_yes_no:
            # The cut that gives half a yes on average, as the generator's does on its own rows.
            cuts = np.linspace(-2, 2, 4001)
            means = [stats.norm.cdf((expected[::20] - cut) / np.sqrt(0.8)).mean() for cut in cuts]
            cut = cuts[np.argmin(np.abs(np.array(means) - 0.5))]
            expected = stats.norm.cdf((expected - cut) / np.sqrt(0.8))
    target = table.pop("value").to_numpy(dtype=float)
    table = table.drop(columns="order_date", errors="ignore")
    if job.get("wide"):
        extra = columns_of(total, np.random.default_rng([*seed, 1]))
        for name in list(extra):
            if extra[name].dtype == float:
                table[f"more_{name}"] = extra[name]
    return {"table": table, "target": target, "expected": expected, "units": units,
            "pair": pair, "parts": parts, "is_yes_no": is_yes_no}


def with_shared_draws() -> None:
    """Let the Toolbox's proof use one set of resamples for all of a Study's tests, in place of
    drawing the same ones again for each: the same intervals but for the draw, much sooner."""
    held = {}

    def paired_gain_of(gains: np.ndarray, unit_codes: np.ndarray, unit_count: int,
                       settings: object, weights: object
                       ) -> tuple[float, tuple[float, float], float]:
        sums = np.bincount(unit_codes, weights=gains, minlength=unit_count)
        totals = np.bincount(unit_codes, minlength=unit_count)
        draws = settings.draws.draws_per_test
        if (unit_count, draws) not in held:
            held.clear()
            held[unit_count, draws] = np.random.default_rng(settings.seed).poisson(
                1.0, (draws, unit_count)).astype(np.float32)
        drawn = held[unit_count, draws]
        means = (drawn @ sums.astype(np.float32)) / (drawn @ totals.astype(np.float32))
        low, high = np.quantile(means, [0.025, 0.975])
        fewer = min(np.count_nonzero(means <= 0), np.count_nonzero(means >= 0))
        return (float(sums.sum() / totals.sum()), (float(low), float(high)),
                min(1.0, 2 * (fewer + 1) / (draws + 1)))

    interactions._paired_gain_of = paired_gain_of


def today_of(study: dict) -> tuple[dict[tuple[str, str], int], list[tuple[str, str]], dict]:
    """The Toolbox's own screen and proof as they are: each number pair's place, the ratios
    kept, and what the stage cost and kept in all."""
    table, target = study["table"], study["target"]
    training, validation, _ = study["parts"]
    used = np.concatenate([training, validation])
    columns = {}
    for name in table:
        values = table[name].iloc[used].reset_index(drop=True)
        columns[name] = values.astype("category") if values.dtype == object else values
    seen = pd.Series(target[used])
    columns["value"] = seen > 0.5 if study["is_yes_no"] else seen
    columns[PART_COLUMN] = pd.Series(np.repeat(["training", "validation"],
                                               [len(training), len(validation)]))
    screen = interactions.screen_of(columns, "value", list(table), seed=0, keep=10)
    tested = interactions.test_interactions_of(
        columns, "value", "boolean" if study["is_yes_no"] else "numeric", screen.kept, seed=0,
        level=0.95, artifact_id="table:x", units=study["units"][used])
    ranks = {(row.first, row.second): int(row.rank) for row in screen.table.itertuples()}
    held = tested.table[tested.table["kept"].astype(bool)]
    kept = [(row.first, row.second) for row in held.itertuples() if row.operation == "ratio"]
    return ranks, kept, {"fits": int(tested.table["fitted_models"].sum()), "kept": len(held)}


def evidence_of(study: dict, ranks: dict[tuple[str, str], int]
                ) -> tuple[pd.DataFrame, np.ndarray]:
    """One row a form of a number pair, with every kind of evidence, and its values."""
    table, target, units = study["table"], study["target"], study["units"]
    training, validation, _ = study["parts"]
    numbers = [name for name in table if table[name].dtype == float]
    values = {name: table[name].to_numpy() for name in numbers}
    floors = {name: r.floor_of(values[name][training]) for name in numbers}
    listed, made, slopes = [], [], {"training": [], "validation": []}
    by_loss, by_square = [], []
    parts = {"training": training, "validation": validation}
    for first, second in combinations(sorted(numbers), 2):
        forms = np.column_stack([r.form_of(form, values[first], values[second],
                                           (floors[first], floors[second])) for form in r.FORMS])
        mains = np.column_stack([np.ones(len(table)), values[first], values[second]])
        for name, rows in parts.items():
            slopes[name].append(r.slopes_of(target[rows], mains[rows], forms[rows], units[rows]))
        ranked, squared = r.loss_gains_of(target, mains, forms, training, validation,
                                          is_yes_no=study["is_yes_no"])
        by_loss.append(ranked)
        by_square.append(squared)
        made.append(forms)
        listed += [(first, second, form, ranks[first, second]) for form in r.FORMS]
    features = np.column_stack(made)
    found = pd.DataFrame(listed, columns=["first", "second", "form", "rank"])
    design = r.additive_design_of(table, training, bent=True)
    for name, rows in parts.items():
        found[f"slope {name}"] = np.concatenate(slopes[name])
        found[f"bent {name}"] = r.slopes_of(target[rows], design[rows], features[rows],
                                            units[rows])
    found["p loss"] = r.bootstrap_p_of(np.column_stack(by_loss), units[validation], 0)
    found["p square"] = r.bootstrap_p_of(np.column_stack(by_square), units[validation], 1)
    return found, features


def rules_of(found: pd.DataFrame) -> dict[str, list[int]]:
    """The rows of `found` each rule keeps, by "forms | places | proof"."""
    found = found.reset_index(drop=True)
    strength = found["bent training"].abs().fillna(0)
    p_training = pd.Series(2 * stats.norm.sf(strength))
    pairs = found["first"] + "\n" + found["second"]
    for kind in ("slope", "bent"):
        turned = np.sign(found[f"{kind} training"]) * found[f"{kind} validation"]
        found[f"p {kind}"] = stats.norm.sf(turned.fillna(-9))
    columns = {"loss": "p loss", "square": "p square", "slope": "p slope", "bent slope": "p bent",
               "twice": "p bent"}
    kept = {}
    for forms, places in product(FORM_RULES, PLACES):
        offered = np.ones(len(found), dtype=bool)
        if forms != "best form":
            offered = found["form"].isin(FORM_SETS[forms]).to_numpy()
        adjusted = np.ones(len(found))
        adjusted[offered] = r.adjusted_of(p_training[offered].to_numpy())
        if places == "ten":
            sent = offered & (found["rank"] <= 10)
        elif places == "twenty-five":
            sent = offered & (found["rank"] <= 25)
        elif places == "ten by slope":
            best = strength[offered].groupby(pairs[offered]).max().nlargest(10).index
            sent = offered & pairs.isin(best)
        elif places == "gate":
            sent = offered & (adjusted <= 0.10)
        else:
            sent = offered
        sent = np.asarray(sent)
        if forms == "best form":
            first = strength[sent].groupby(pairs[sent]).idxmax()
            sent = np.isin(np.arange(len(found)), first)
        for proof in PROOFS:
            tried = sent & (adjusted <= r.LEVEL) if proof == "twice" else sent
            at = np.flatnonzero(tried)
            passed = r.adjusted_of(found[columns[proof]].to_numpy()[at]) <= r.LEVEL
            kept[f"{forms} | {places} | {proof}"] = at[passed].tolist()
    return kept


def measure(job: dict, folder: Path) -> dict:
    """One Study's evidence, what `WORTH_RULES` keep, and what each is worth."""
    study = study_of(job)
    with_shared_draws()
    ranks, today, cost = today_of(study)
    found, features = evidence_of(study, ranks)
    kept = rules_of(found)
    kept[TODAY] = [int(at) for at in found.index if found["form"][at] == "ratio"
                   and (found["first"][at], found["second"][at]) in today]
    worth, known = {}, {}

    def worth_with(columns: np.ndarray, key: object) -> dict[str, float]:
        if key not in known:
            known[key] = r.worth_of(study["table"], columns, study["target"], study["expected"],
                                    study["parts"], is_yes_no=study["is_yes_no"])
        return known[key]

    worth["none"] = worth_with(features[:, []], ())
    for rule in WORTH_RULES:
        worth[rule] = worth_with(features[:, kept[rule]], tuple(sorted(kept[rule])))
    if study["pair"]:
        planted = (found["first"] == study["pair"][0]) & (found["second"] == study["pair"][1])
        for form in r.FORMS:
            at = np.flatnonzero(planted & (found["form"] == form))
            worth[f"told {form}"] = worth_with(features[:, at], tuple(at.tolist()))
    numbers = found.round(6).replace({np.nan: None}).to_dict("list")
    return {"pair": study["pair"], "evidence": numbers, "kept": {
        rule: kept[rule] for rule in WORTH_RULES}, "today": cost, "worth": worth}
