"""The plans of tests/toolbox/adversarial_studies.py give the same tables as when tickets were
measured on them. A change that breaks this test makes those tickets' figures impossible to
repeat: give the new behaviour a plan or an option of its own instead."""

from __future__ import annotations

import numpy as np
import pytest

from adversarial_studies import PLANS, adversarial_study

ROWS = 400
# For each plan with seed [46, 7]: the Target times the rows' numbers, added up, and the sum of
# every number Predictor.
TABLES = {
    "nothing": (9598.86448, 67765.35843),
    "line": (9957.77513, 78816.88848),
    "log": (7867.29713, 478092.0764),
    "inverse": (10151.6759, 50199.78691),
    "square": (8454.63516, 46036.22181),
    "inverse, root": (8875.06425, 478092.0764),
    "log, hinge": (7175.43074, 478092.0764),
    "hinge, root": (7215.6754, 478092.0764),
    "exp, inverse, square": (9146.03495, 478092.0764),
    "exp, inverse, hinge": (8460.51026, 478092.0764),
    "inverse, hinge, root": (8507.67366, 478092.0764),
    "one bend": (9949.28413, 78816.88848),
    "late bend": (8985.49802, 78816.88848),
    "two bends": (10051.6668, 78816.88848),
    "three bends": (8376.83656, 78816.88848),
    "one jump": (10059.6604, 78816.88848),
    "late jump": (9134.1499, 78816.88848),
    "two jumps": (8910.52292, 78816.88848),
    "three jumps": (8781.84581, 78816.88848),
    "bend and jump": (8988.48272, 78816.88848),
    "queue": (9674.22629, 51237.95959),
    "limit by site": (10098.98, 96181.70686),
    "bend faked by averaging": (9278.12603, 105517.4178),
    "ratio": (6757.94679, 483575.1989),
    "ratio with zeros": (-702.873304, 498377.0222),
    "ratio with tiny values": (-2053.74819, 498534.2403),
    "ratio with negatives": (-2477.50588, 498069.9455),
    "ratio with a bend": (6940.78396, 483575.1989),
    "one kind of store": (7656.29577, 237616.6507),
    "store levels": (6799.30512, 237616.6507),
    "two kinds of store": (10632.6938, 237616.6507),
    "three kinds of store": (9051.5127, 237616.6507),
    "two close kinds of store": (9901.85661, 237616.6507),
    "same every day": (7656.29577, 120368.3584),
    "another weekend": (7545.35359, 120368.3584),
    "a weekend in one kind of store": (9988.09849, 237616.6507),
    "a ratio with a bend in one kind of store": (8184.3957, 674806.8404),
}


def test_every_plan_is_pinned() -> None:
    assert list(TABLES) == list(PLANS)


@pytest.mark.parametrize("plan", list(TABLES))
def test_a_plan_still_gives_the_same_table(plan: str) -> None:
    table = adversarial_study([46, 7], rows=ROWS, plan=plan).table
    target = table.pop("value").to_numpy()
    found = (target @ np.arange(1, ROWS + 1), table.select_dtypes("number").to_numpy().sum())
    assert found == pytest.approx(TABLES[plan], rel=1e-6)
