"""The search on ticket 46's open plans, beside the fitted answer key.

The tables are made by tests/toolbox/hard_studies.py on seeds of this ticket's own (the first is 5646, and 5656 for the
one confirming run), never 46's. A sealed plan is never opened. A missing number gets Training's median and a flag
beside it, as 46 gave every method. The search reads Training and Validation; Confirmation is left unread.

`python hard46.py <out.json> <first seed> <tables a plan> <rows,rows> <kind,kind> [plan ...]`, a kind one of number,
half, tenth and fiftieth (a yes in 50%, 10% and 2%). It writes after every table. With `DIAGNOSE=0` in the environment a
table under the bar is left without its cause, which is quicker."""

from __future__ import annotations

import quiet  # noqa: F401 - first

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = next(
    p
    for p in Path(__file__).resolve().parents
    if (p / "tests" / "toolbox" / "hard_studies.py").exists()
)
sys.path.insert(0, str(ROOT / "tests" / "toolbox"))
sys.path.insert(0, str(ROOT))  # the made tables read the Toolbox's example columns

from hard_checks import fitted_truth  # noqa: E402
from hard_studies import FAMILIES, hard_study, open_plans  # noqa: E402

import fits  # noqa: E402
import score  # noqa: E402
from model import plain  # noqa: E402
from search import Rules, gain_of, searched  # noqa: E402

TYPES = {
    "number": {"target_type": "numeric"},
    "half": {"target_type": "boolean"},
    "tenth": {"target_type": "boolean", "yes_share": 0.1},
    "fiftieth": {"target_type": "boolean", "yes_share": 0.02},
}
FAMILY = {plan: name for name, family in FAMILIES.items() for plan in family.plans}
BAR = 0.95


def filled(table, training):
    for name in [c for c in training if training[c].isna().any()]:
        table = table.assign(
            **{
                f"{name}_missing": table[name].isna(),
                name: table[name].fillna(training[name].median()),
            }
        )
    return table


def told(model, whole, y, signal, mean, parts, yes_no: bool, units, draws: int = 200) -> dict:
    """Whether these rows can tell the truth from the model that was found, by a rule that reads no choice of the
    search's. The Target is drawn afresh on the same rows, by the truth's own mean and noise, `draws` times. Each time
    the answer key (its one slope fitted on Training) and the found model (its slopes fitted on Training) are set side
    by side on Validation. `better` is how often the answer key loses less there, and `told` how often by 2 standard
    errors or more. Where the truth itself is seldom told from the model found, no rule that judges on Validation
    could have chosen it: that is what "noise" means in this report."""
    rng = np.random.default_rng([56, 46, len(y)])
    t, v = parts["training"], parts["validation"]
    answer = lambda rows: np.column_stack([np.ones(rows.stop - rows.start), signal[rows]])
    A, B = (answer(t), answer(v)), (model.design(whole.iloc[t]), model.design(whole.iloc[v]))
    spread = float(np.std(y[t] - mean[t])) if not yes_no else 0.0
    better = clearly = 0
    for _ in range(draws):
        if yes_no:
            drawn = (rng.random(len(mean)) < mean).astype(float)
        else:
            drawn = mean + spread * rng.normal(size=len(mean))
        lost = []
        for train, held in (A, B):
            beta = fits.fitted(train, drawn[t], yes_no)
            lost.append(fits.lost(held @ beta, drawn[v], yes_no))
        fall = lost[1] - lost[0]
        fall = np.bincount(units, weights=fall)[np.unique(units)]
        better += fall.sum() > 0
        clearly += fall.sum() > 2 * fall.std(ddof=1) * np.sqrt(len(fall))
    return {"better": better / draws, "told": clearly / draws}


def one(
    first: int, plan: str, kind: str, rows: int, number: int, rules=None, diagnose: bool = True
) -> dict:
    study = hard_study(
        [first, list(FAMILIES).index(FAMILY[plan]), rows, number],
        plan=plan,
        training=rows,
        **TYPES[kind],
    )
    yes_no = kind != "number"
    whole = study.table.drop(columns="value")
    y = study.table["value"].to_numpy(float)
    parts = {name: study.parts[name] for name in ("training", "validation", "fresh")}
    whole = filled(whole, whole.iloc[parts["training"]])
    t, v, f = (whole.iloc[parts[name]].reset_index(drop=True) for name in parts)
    yt, yv, yf = (y[parts[name]] for name in parts)
    units = np.unique(study.units[parts["validation"]], return_inverse=True)[1]
    own = np.unique(study.units[parts["training"]], return_inverse=True)[1]
    own = (
        own if len(np.unique(own)) < len(own) else None
    )  # None where every row is its own Unit
    truth = np.asarray(study.truth.expected_of(study.table), float)[parts["fresh"]]
    out = {
        "plan": plan,
        "kind": kind,
        "rows": rows,
        "number": number,
        "says": study.truth.says,
        "planted": FAMILIES[FAMILY[plan]].kind != "nothing",
    }
    start = time.process_time()
    found = searched(
        t,
        yt,
        v,
        yv,
        yes_no,
        units=units,
        units_training=own,
        **({"rules": rules} if rules else {}),
    )
    out["cpu"] = round(time.process_time() - start, 1)
    out["search says"], out["log"] = found.model.says(t), found.log
    out["found"] = len(found.model.terms)
    if out["planted"]:
        # As tickets 46 and 53 score it: 100 less the squared miss of the true mean (or chance) on fresh rows, as a
        # share of how far the truth itself spreads. "Could be" is the planted form with its constants fitted on Training.
        recovered = lambda mean: float(
            100 * (1 - np.mean((np.asarray(mean, float) - truth) ** 2) / np.var(truth))
        )
        out["recovered"] = recovered(found.model.mean(f))
        out["could be"] = recovered(
            np.asarray(fitted_truth(study)(study.table), float)[parts["fresh"]]
        )
        signal = np.asarray(study.truth.signal_of(study.table), float)
        X = lambda rows: np.column_stack([np.ones(rows.stop - rows.start), signal[rows]])
        beta = fits.fitted(X(parts["training"]), yt, yes_no)
        eta = X(parts["fresh"]) @ beta
        by_key = 1 / (1 + np.exp(-eta)) if yes_no else eta
        out["possible"] = score.caught(by_key, yf, truth, yt, yes_no)
        out["search"] = score.caught(found.model.mean(f), yf, truth, yt, yes_no)
        out["plain"] = score.caught(plain(t, yt, yes_no).mean(f), yf, truth, yt, yes_no)
        under = out["recovered"] < BAR * out["could be"]
        if diagnose and under:
            out["told"] = told(
                found.model,
                whole,
                y,
                signal,
                np.asarray(study.truth.expected_of(study.table), float),
                parts,
                yes_no,
                units,
            )
        # The menu is asked about only where the rows could have told: a table that is noise needs no further cause.
        # (`LED=0` in the environment leaves the menu unasked: at 5,000 rows that search takes minutes a table.)
        if (
            diagnose
            and under
            and out["told"]["told"] >= 0.5
            and os.environ.get("LED", "1") == "1"
        ):
            # Under the bar: what the menu holds, by a search that is shown the signal without its noise, and whether
            # Validation can tell that model from the one found.
            led = searched(
                t,
                signal[parts["training"]],
                v,
                signal[parts["validation"]],
                False,
                Rules(level=1.0, most=8),
            ).model
            # What the menu holds: how much of the signal itself that model draws on the fresh rows, so that the
            # Target's noise has no part in it.
            now = signal[parts["fresh"]]
            out["menu"] = 100 * (
                1 - ((now - led.eta(f)) ** 2).sum() / ((now - now.mean()) ** 2).sum()
            )
            out["menu says"] = led.says(t)
            led = type(led)(led.base, yes_no, led.terms).fit(t, yt)
            out["led caught"] = score.caught(led.mean(f), yf, truth, yt, yes_no)
            out["led recovered"] = recovered(led.mean(f))
            out["led gain"] = gain_of(found.model.lost(v, yv), led.lost(v, yv), units)
    return out


if __name__ == "__main__":
    path, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    sizes, kinds = [int(v) for v in sys.argv[4].split(",")], sys.argv[5].split(",")
    plans = sys.argv[6:] or open_plans()
    results = (
        json.load(open(path)) if os.path.exists(path) else []
    )  # a run that stopped is taken up where it stopped
    done = {(t["plan"], t["kind"], t["rows"], t["number"]) for t in results}
    for number in range(count):  # The order the sizes and kinds are given in.
        for rows in sizes:
            for kind in kinds:
                for plan in plans:
                    if (plan, kind, rows, number) in done:
                        continue
                    try:
                        results.append(
                            one(
                                first,
                                plan,
                                kind,
                                rows,
                                number,
                                diagnose=os.environ.get("DIAGNOSE", "1") == "1",
                            )
                        )
                    except Exception as failed:  # A table that fails is written down as failed, and the run goes on.
                        results.append(
                            {
                                "plan": plan,
                                "kind": kind,
                                "rows": rows,
                                "number": number,
                                "failed": repr(failed)[:300],
                                "planted": FAMILIES[FAMILY[plan]].kind != "nothing",
                            }
                        )
                    with open(path, "w") as file:
                        json.dump(results, file, default=float)
