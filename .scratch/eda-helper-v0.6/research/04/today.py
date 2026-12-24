"""What effects says today, with the Toolbox's own functions, on two planted Studies of 8,000 orders;
then the proposed test on the first. One draw each, seed fixed at 4 before the first run.

A. Oven temperature raises scrap only for grade B. The drawn graph is Receiving -> Baking -> Ship, so it
   says grade reaches scrap only through the oven.
B. Temperature doesn't touch scrap. It and humidity (not measured) both cause rework, and humidity
   causes scrap. Rework is a Grouping column, though it comes after the exposure.
C. A day's temperature shared by every order of the day, grade by order, no modification, and a shock
   each day that differs by grade: how often the product test cries wolf with each standard error.
   300 samples (seeds 0 to 299), 150 days of 20 orders, tests at 0.05."""
from eda_helper import effects_models, graph, graph_data     # first, so it sets one thread
import candidate_tests as base
import second_round as second
import numpy as np
import pandas as pd
from scipy import stats

UNITS = 8_000
G = graph


def drawn(version, columns, edges, exposure):
    nodes = [G.Node(name=name, datasets=[G.AttachedDataset(dataset="clean-1", columns=held, unit_key="order")],
                    exposures=[exposure] if exposure in held else []) for name, held in columns.items()]
    return G.CausalGraph(version=version, nodes=nodes, edges=edges)


def show(table, picture, segments, target):
    for effect in effects_models.node_effects_of(
            table, [picture], targets=[target], day_columns={}, dropped_out_share=0.0,
            segments=segments, level=0.95):
        print(f"[{effect.segment}] {effect.estimate:.3f} ({effect.interval[0]:.3f} to "
              f"{effect.interval[1]:.3f}) p={effect.p_value:.2g}\n   {effect.claim}")
        print("   notes:", " ".join(effect.sentences)[:900])


rng = np.random.default_rng(4)
print("=== A")
is_b = rng.random(UNITS) < 0.4
temp = 200 + 4 * is_b + 10 * rng.normal(size=UNITS)
scrap = 5 + np.where(is_b, 0.05, 0.0) * (temp - 200) + rng.normal(size=UNITS)
table = pd.DataFrame({"grade": np.where(is_b, "B", "A"), "temp": temp, "scrap": scrap})
picture = drawn("causal-graph-1", {"Receiving": ["grade"], "Baking": ["temp"], "Ship": ["scrap"]},
                [("Receiving", "Baking"), ("Baking", "Ship")], "temp")
show(table, picture, {f"grade = {level}": (table["grade"] == level).to_numpy() for level in "AB"}, "scrap")
print("holds fixed:", graph.adjustment_set(picture, "Baking", "temp").columns)
print("grade's Node may be held beside it:", graph.is_valid_adjustment(picture, "Baking", ["Receiving"]))
codes = {"grade": is_b.astype(np.int8), "temp": temp, "scrap": scrap}
check = graph_data.graph_check(graph_data.cross_product_table(
    codes, {"Receiving": ["grade"], "Baking": ["temp"], "Ship": ["scrap"]}, nominal=["grade"],
    part="Validation", level=0.95), [("Receiving", "Ship", ["Baking"])])
print(check.sentence, check.independences[0].sentence)
g = is_b.astype(float)
held = np.column_stack([np.ones(UNITS), second.spline(temp), base.binned(temp)[:, 1:], g])
design = np.column_stack([held, temp * g])
beta, covariance, where = base.fitted(design, scrap)
low, high = np.quantile(temp, [0.25, 0.75])
change, error = beta[-1] * (high - low), np.sqrt(covariance[-1, -1]) * (high - low)
print(f"difference between grades' effects, {low:.1f} to {high:.1f}: {change:.3f} "
      f"({change - 1.96 * error:.3f} to {change + 1.96 * error:.3f}), p={2 * stats.norm.sf(change / error):.2g}")

print("=== B")
humid = rng.normal(size=UNITS)
temp = 200 + 10 * rng.normal(size=UNITS)
rework = (temp - 200) / 10 + humid + 0.5 * rng.normal(size=UNITS) > 0.5
scrap = 5 + humid + rng.normal(size=UNITS)
table = pd.DataFrame({"temp": temp, "rework": np.where(rework, "yes", "no"), "scrap": scrap})
picture = drawn("causal-graph-1", {"Baking": ["temp"], "Rework": ["rework"], "Ship": ["scrap"]},
                [("Baking", "Rework"), ("Rework", "Ship")], "temp")
show(table, picture, {f"rework = {level}": (table["rework"] == level).to_numpy() for level in ("no", "yes")},
     "scrap")
print("rework's Node may be held:", graph.is_valid_adjustment(picture, "Baking", ["Rework"]))

print("=== C")
count = np.zeros(2, dtype=int)
for seed in range(300):
    rng = np.random.default_rng([seed, 99])
    day = np.repeat(np.arange(150), 20)
    x = rng.normal(size=150)[day]
    m = np.where(rng.random(len(day)) < 0.5, 1.0, -1.0)
    shock = 0.4 * rng.normal(size=(2, 150))
    y = 0.3 * x + 0.3 * m + shock[0][day] + shock[1][day] * m + rng.normal(size=len(day))
    design = np.column_stack([np.ones(len(day)), x, m, x * m])
    beta, covariance, _ = base.fitted(design, y)
    count[0] += abs(beta[3]) > 1.96 * np.sqrt(covariance[3, 3])
    bread = np.linalg.inv(design.T @ design)
    sums = np.zeros((150, 4))
    np.add.at(sums, day, design * (y - design @ beta)[:, None])
    clustered = bread @ (sums.T @ sums) @ bread * 150 / 149
    count[1] += abs(beta[3]) > stats.t.ppf(0.975, 149) * np.sqrt(clustered[3, 3])
print("HC3", base.share(count[0], 300), " clustered by day", base.share(count[1], 300))
