"""May a column at Node M split X's effect? Rule 2 of Pearl, Glymour and Jewell needs a valid adjustment
set that holds M. Checked over 3,000 random graphs of 5 or 6 Nodes (seed 5, edge chance 0.4, each Node
but X, M and the Target unmeasured with chance 0.2), fixed before the first run. That
run met no set that M broke, so a second setting was added, with half the other Nodes unmeasured and
20,000 graphs:

- how often the Toolbox's own set stops being valid once M is added;
- whether one rule finds a valid set with M whenever some measured set has one: every measured Node, not
  caused by X, that leads to X, the Target or M once X's own arrows are cut. Tried against every set."""
from eda_helper import graph
from itertools import combinations
import numpy as np

for graphs, unmeasured in [(3_000, 0.2), (20_000, 0.5)]:
    print(f"{graphs} graphs, chance unmeasured {unmeasured}")
    rng = np.random.default_rng(5)
    asked = broken = possible = rule_right = rule_wrong = after = 0
    for _ in range(graphs):
        size = int(rng.integers(5, 7))
        names = [f"N{index}" for index in range(size)]
        parents = {name: {names[j] for j in range(i) if rng.random() < 0.4} for i, name in enumerate(names)}
        target = names[-1]
        x, m = (str(name) for name in rng.choice(names[:-1], 2, replace=False))
        measured = {name for name in names if name in (x, m, target) or rng.random() > unmeasured}
        caused = graph._descendants_of(parents, {x})
        valid = lambda held: graph._is_backdoor_set(parents, x, target, set(held))
        if m in caused:
            after += 1
            assert not valid({m})
            continue
        allowed = measured - caused - {x, target}
        own = graph._o_set(parents, x, target)
        if own is None or not own <= measured:
            own = graph._stand_in_set(parents, x, target, measured)
        if valid(own):
            asked += 1
            broken += not valid(own | {m})
        others = sorted(allowed - {m})
        exists = any(valid({m, *held}) for count in range(len(others) + 1)
                     for held in combinations(others, count))
        cut = graph._without_edges_out_of(parents, x)
        ruled = valid((graph._ancestors_of(cut, {x, target, m}) & allowed) | {m})
        possible += exists
        rule_right += exists and ruled
        rule_wrong += exists != ruled
    print(f"M is caused by X: {after}. Own set valid: {asked}; no longer valid with M added: {broken}.")
    print(f"Some set with M is valid: {possible}; the one rule finds one: {rule_right}; disagreements: {rule_wrong}.")
