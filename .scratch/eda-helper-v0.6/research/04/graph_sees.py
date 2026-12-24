"""Can the graph's check and search see a pure interaction? The Toolbox's own functions on planted
cases. Fixed before the first run:

- 100 samples a case (seeds 0 to 99), 5,000 Training and 5,000 Validation rows, noise 1.
- grade (Receiving) and temp (Baking) come before y (Ship). The drawn graph has no edges at all.
- "Seen" by the check: it calls grade-y or temp-y contradicted, on Validation. "Seen" by the search:
  it links Receiving or Baking to Ship.
- The trial fix: a product column (of the two columns' normal scores), tested against y given both
  columns, by the same function, against the same threshold. "Seen": it reaches the threshold.
- Added after the first run, changing no other column: the check of grade-y given temp, as when the
  drawn graph has only Baking -> Ship.
- A share is given with its 95% Wilson interval."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from eda_helper import graph_data          # first, so it sets one thread
import numpy as np
from scipy import stats

ROWS, SAMPLES, SIZE = 10_000, 100, 0.3


def made(case, rng):
    z = rng.normal(size=(3, ROWS))
    grade, temp, noise = z
    sign = np.where(grade > 0, 1.0, -1.0)
    if case == "nothing":
        return grade, temp, noise
    if case == "both main effects, no interaction":
        return grade, temp, SIZE * grade + SIZE * temp + noise
    if case == "pure interaction, two numbers":
        return grade, temp, SIZE * grade * temp + noise
    if case == "pure interaction, yes/no grade":
        return sign, temp, SIZE * sign * temp + noise
    if case == "temp's main effect, grade only modifies":
        return sign, temp, SIZE * temp + SIZE * sign * temp + noise
    if case == "both main effects and interaction":
        return sign, temp, SIZE * (sign + temp + sign * temp) + noise
    if case == "temp's effect is a U, no interaction":
        return grade, temp, SIZE * (temp ** 2 - 1) + noise
    temp = 0.7 * grade + np.sqrt(1 - 0.49) * temp          # related and curved, no interaction
    return grade, temp, SIZE * (grade ** 2 - 1) + noise


CASES = ["nothing", "both main effects, no interaction", "pure interaction, two numbers",
         "pure interaction, yes/no grade", "temp's main effect, grade only modifies",
         "both main effects and interaction", "temp's effect is a U, no interaction",
         "related and curved, no interaction"]


def share(count, n=SAMPLES):
    low, high = stats.binomtest(int(count), n).proportion_ci(method="wilson")
    return f"{count / n:4.2f} ({low:.2f}-{high:.2f})"


print(f"{'case':42}{'check: grade-y':>18}{'check: temp-y':>18}{'grade-y | temp':>18}{'search: grade':>18}"
      f"{'search: temp':>18}{'product':>18}")
for case in CASES:
    seen = np.zeros(6, dtype=int)
    for seed in range(SAMPLES):
        grade, temp, y = made(case, np.random.default_rng([seed, CASES.index(case)]))
        pair = graph_data.normal_scores_of(grade) * graph_data.normal_scores_of(temp)
        columns = {"grade": grade, "temp": temp, "y": y}
        nodes = {"Receiving": ["grade"], "Baking": ["temp"], "Ship": ["y"]}
        parts = [np.arange(ROWS // 2), np.arange(ROWS // 2, ROWS)]
        training, validation = (graph_data.cross_product_table(
            columns, nodes, nominal=[], part=part, level=0.95, rows=rows)
            for part, rows in zip(["Training", "Validation"], parts))
        check = graph_data.graph_check(validation, [("Receiving", "Ship", []), ("Baking", "Ship", []),
                                                    ("Receiving", "Ship", ["Baking"])])
        search = graph_data.graph_search(training, validation, drawn={})
        links = {(link.cause, link.effect) for link in search.node_links}
        widened = graph_data.cross_product_table(
            columns | {"pair": pair}, {"Receiving": ["grade"], "Baking": ["temp"], "Pair": ["pair"],
                                       "Ship": ["y"]},
            nominal=[], part="Validation", level=0.95, rows=parts[1])
        product = graph_data.partial_correlation(widened, ["pair"], ["y"], ["grade", "temp"])
        seen += [check.independences[0].contradicted, check.independences[1].contradicted,
                 check.independences[2].contradicted,
                 ("Receiving", "Ship") in links, ("Baking", "Ship") in links,
                 product.reaches_threshold]
    print(f"{case:42}" + "".join(f"{share(count):>18}" for count in seen), flush=True)
print("threshold", round(product.threshold, 3))
