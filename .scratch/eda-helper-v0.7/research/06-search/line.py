"""Where the line is: on which tables the rows can tell the planted form from plain lines at all, whatever the search.

`python line.py <out.json> <first seed> <tables a plan> <rows,rows> <kind,kind>`. For each planted table of ticket 46's
open plans, the Target is drawn afresh 200 times on the same rows from the truth's own mean and noise. Each time the
answer key (the planted signal, its one slope fitted on Training) and a line in every Predictor are both fitted on
Training and set side by side on Validation. `told` is how often the answer key loses less there by 2 standard errors
or more, a Unit at a time, and `better` how often it loses less at all. No search is run and no choice of any search is
read: where the answer key is seldom told from plain lines, no rule that judges on Validation can be asked to find it."""

from __future__ import annotations

import quiet  # noqa: F401 - first

import json
import sys

import numpy as np

import hard46
from hard_studies import FAMILIES, hard_study
from model import plain

if __name__ == "__main__":
    out, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    sizes, kinds = [int(v) for v in sys.argv[4].split(",")], sys.argv[5].split(",")
    results = []
    for number in range(count):
        for rows in sizes:
            for kind in kinds:
                for plan in hard46.open_plans():
                    if FAMILIES[hard46.FAMILY[plan]].kind == "nothing":
                        continue
                    study = hard_study(
                        [first, list(FAMILIES).index(hard46.FAMILY[plan]), rows, number],
                        plan=plan,
                        training=rows,
                        **hard46.TYPES[kind],
                    )
                    yes_no = kind != "number"
                    whole = study.table.drop(columns="value")
                    y = study.table["value"].to_numpy(float)
                    parts = {
                        name: study.parts[name] for name in ("training", "validation", "fresh")
                    }
                    whole = hard46.filled(whole, whole.iloc[parts["training"]])
                    units = np.unique(study.units[parts["validation"]], return_inverse=True)[1]
                    lines = plain(
                        whole.iloc[parts["training"]].reset_index(drop=True),
                        y[parts["training"]],
                        yes_no,
                    )
                    signal = np.asarray(study.truth.signal_of(study.table), float)
                    mean = np.asarray(study.truth.expected_of(study.table), float)
                    told = hard46.told(lines, whole, y, signal, mean, parts, yes_no, units)
                    results.append(
                        {
                            "plan": plan,
                            "kind": kind,
                            "rows": rows,
                            "number": number,
                            **told,
                            "rarer": float(
                                min(
                                    y[parts["training"]].sum(),
                                    len(y[parts["training"]]) - y[parts["training"]].sum(),
                                )
                            )
                            if yes_no
                            else None,
                        }
                    )
                    with open(out, "w") as file:
                        json.dump(results, file)
