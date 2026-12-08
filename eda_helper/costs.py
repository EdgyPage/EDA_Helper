"""Each method's stated cost: how many operations a method takes, and how much memory, at
a run's sizes, filled in from the shared rule data.

The costs are data, in the `costs` section of `rules.json`, which the Dashboard embeds whole,
so the Toolbox's Python and a page's script can fill in the same numbers by the same rule:
this module's. The section holds three things:

- **`sizes`**: each size a cost may read, such as `n_tr` (Training rows), `q` (a model's
  design terms) or `B` (the resamples of an interval), with what it means. A size the
  Toolbox fixes, such as `B`, has its `default`; a size worked out from others is the least
  of them (`least_of`, such as `m`, the rows a sampled fit reads: the Training rows, at most
  200,000) or their sum (`sum_of`). Every other size is the run's to give.
- **`methods`**: each method the Toolbox runs, every model row among them: its big O as text,
  its time and its memory, and the source of its cost. Time and memory are each a list of
  terms, a term a `coefficient` times each size raised to its power (`{"n_tr": 1, "q": 2}`
  for n_tr·q²), and, where a term has a `log`, times the log (base 2) of that size, counted
  as 1 below a size of 2. Time counts operations: the cost's leading terms, with the
  constant work inside each operation left out. Memory counts bytes, 8 a number. An
  iteration count is at its most unless the run gives the count it measured, so a cost is a
  bound. A term can import another method's terms of the same kind with `from_method`,
  rename their sizes with `sizes` and scale their coefficients with `coefficient`.
- **`steps`**: each Workflow step's cost, the methods it runs, each with how many times it
  calls it, written as a term of sizes too.

A step's operations are the sum of its methods' operations, each times its calls. Its memory
is the largest of its methods', since a step finishes with one call's rows before the next.

A model's cost with the Run file's `suite.settings` filled in is `model_cost_of`: each vetted
setting a cost reads fills the size it stands for (`SETTING_SIZES`), `sample_rows` the size of
its own name, and `settings_to_lower` names the settings behind the largest part of its memory.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .rules import RULES
from .run_file import SAMPLE_ROWS_SETTING

# The costs section of the shared rule data.
COSTS: dict[str, dict[str, object]] = RULES["costs"]
# Each model's own settings a cost reads, by the model's name, then the setting's, each with the
# size it fills. A setting no cost reads, such as kNN's neighbours, changes no stated cost.
SETTING_SIZES: dict[str, dict[str, str]] = {
    "gradient_boosting": {"iterations": "boosting_iterations"},
    "random_forest": {"trees": "trees", "leaves": "leaves", "rows_per_tree": "rows_per_tree"},
    "knn": {"rows": "knn_rows"},
    "elastic_net": {"rows": "elastic_net_rows"},
    "approximate_kernel_svm": {"rows": "kernel_rows", "components": "kernel_components"},
}
# The depth of a model's trees, worked out from its `leaves` setting: a balanced tree's, the
# log (base 2) of its leaves, rounded up.
DEPTH_SIZES = {"gradient_boosting": "boosting_depth", "random_forest": "forest_depth"}


@dataclass(frozen=True, kw_only=True)
class StatedCost:
    """A method's or a step's stated cost at a run's sizes: its count of operations, its
    memory in bytes, and each size it read, filled in."""

    operations: float
    memory_bytes: float
    sizes: dict[str, float]


def method_cost_of(method: str, sizes: dict[str, float]) -> StatedCost:
    """The stated cost of `method`, a key of the costs' methods such as "ols" or
    "validation_scores", filled in with the run's `sizes`, each by its name in the costs'
    sizes: `method_cost_of("lda", {"n_tr": 600_000, "q": 40})` is 200,000 × 40² operations,
    as LDA fits a sample of at most 200,000 Training rows. A size with a default may be left
    out, and one given is read before its default or its rule. A method the costs don't hold,
    a size they don't know, or a size the cost needs that isn't given is a ValueError: the
    calling code is wrong."""
    filled = _filled_sizes(sizes)
    held = _method_of(method)
    terms = [*held["time"], *held["memory"]]
    return StatedCost(operations=_sum_of_terms(held["time"], filled),
                      memory_bytes=_sum_of_terms(held["memory"], filled),
                      sizes=_sizes_named_in(terms, filled))


def step_cost_of(workflow: str, step: str, sizes: dict[str, float]) -> StatedCost:
    """The stated cost of a Workflow's step, by the names `workflows.py` gives them, such as
    ("explore", "models"), filled in with the run's `sizes` as `method_cost_of` fills them:
    the sum of each of its methods' operations times the calls it makes of it, and the
    largest of their memory. A method called no times, such as a model the run doesn't fit,
    adds nothing and needs none of its sizes. Its sizes are every size its methods and calls
    read. A step the costs don't hold is a ValueError."""
    steps = COSTS["steps"].get(workflow, {})
    if step not in steps:
        raise ValueError(f'The stated costs hold no step "{step}" of {workflow}.')
    filled = _filled_sizes(sizes)
    sizes_read = _sizes_named_in(steps[step], filled)
    operations = 0.0
    memory_bytes = 0.0
    for called in steps[step]:
        calls = _term_value(called, filled)
        if calls == 0:
            continue
        cost = method_cost_of(called["method"], filled)
        sizes_read |= cost.sizes
        operations += calls * cost.operations
        memory_bytes = max(memory_bytes, cost.memory_bytes)
    return StatedCost(operations=operations, memory_bytes=memory_bytes, sizes=sizes_read)


def model_cost_of(model: str, sizes: dict[str, float],
                  settings: dict[str, object]) -> StatedCost:
    """The stated cost of the model row `model` at the run's `sizes` (by their names in the
    costs' sizes, as `method_cost_of` takes them: {"n_tr": 600_000, "q": 40}), with the Run
    file's checked `suite.settings` as `settings` filled in. `sample_rows` fills the stated
    sample's size; each of the model's own settings fills the size it stands for, and its
    `leaves` fills its trees' depth too. Another model's settings change nothing; with none,
    it is `method_cost_of(model, sizes)`."""
    return method_cost_of(model, _with_settings(model, sizes, settings))


def settings_to_lower(model: str, sizes: dict[str, float],
                      settings: dict[str, object]) -> list[str]:
    """The settings that would lower the stated memory of `model` most at the run's `sizes`
    with `settings` filled in, as `suite.settings` names them ("sample_rows",
    "random_forest.trees"). They are the settings read by the largest part of its stated
    memory that reads a setting at all; none where no part does."""
    filled = _filled_sizes(_with_settings(model, sizes, settings))
    named = _setting_names_by_size(model)
    terms = sorted(_method_of(model)["memory"], key=lambda term: _term_value(term, filled),
                   reverse=True)
    for term in terms:
        read = [named[size] for size in _rule_sizes_of(term) if size in named]
        if read:
            return list(dict.fromkeys(read))
    return []


def reads_setting(model: str, setting: str) -> bool:
    """Whether the stated cost of `model` reads the size `setting` fills, as `suite.settings`
    names it ("sample_rows", or one of the model's own, such as "trees"): whether the setting
    changes its fit's rows or size."""
    size = SETTING_SIZES.get(model, {}).get(setting, setting)
    held = _method_of(model)
    return any(size in _rule_sizes_of(term) for term in [*held["time"], *held["memory"]])


def _with_settings(model: str, sizes: dict[str, float],
                   settings: dict[str, object]) -> dict[str, float]:
    """The run's `sizes` with `model`'s settings among `settings` each filling its size."""
    filled = dict(sizes)
    if SAMPLE_ROWS_SETTING.name in settings:
        filled[SAMPLE_ROWS_SETTING.name] = settings[SAMPLE_ROWS_SETTING.name]
    own = settings.get(model, {})
    for setting, size in SETTING_SIZES.get(model, {}).items():
        if setting in own:
            filled[size] = own[setting]
    if model in DEPTH_SIZES and "leaves" in own:
        filled[DEPTH_SIZES[model]] = math.ceil(math.log2(max(2, own["leaves"])))
    return filled


def _setting_names_by_size(model: str) -> dict[str, str]:
    """Each size `model`'s settings fill, with the setting's name as `suite.settings` names
    it."""
    named = {SAMPLE_ROWS_SETTING.name: SAMPLE_ROWS_SETTING.name}
    named |= {size: f"{model}.{setting}"
              for setting, size in SETTING_SIZES.get(model, {}).items()}
    if model in DEPTH_SIZES:
        named[DEPTH_SIZES[model]] = f"{model}.leaves"
    return named


def _rule_sizes_of(term: dict[str, object]) -> list[str]:
    """Each size a term reads, and each size those are worked out from, in turn: `m`, the
    rows a sampled fit reads, and `n_tr` and `sample_rows`, the least of which it is."""
    sizes = list(term["powers"])
    if "log" in term:
        sizes.append(term["log"])
    for size in sizes:
        rule = COSTS["sizes"][size]
        sizes += [other for other in rule.get("least_of", rule.get("sum_of", []))
                  if other not in sizes]
    return sizes


def big_o_of(method: str) -> str:
    """The big O of `method` as text, written in the costs' sizes by their names, so a page
    can show it with each size's number beside it: "O(n_tr)" for the baseline."""
    return _method_of(method)["big_o"]


def _method_of(method: str) -> dict[str, object]:
    """The costs' entry for `method`; a ValueError where they hold none."""
    if method not in COSTS["methods"]:
        raise ValueError(f'The stated costs hold no method "{method}".')
    held = COSTS["methods"][method]
    return held | {kind: _terms_of(held[kind], kind) for kind in ("time", "memory")}


def _terms_of(terms: list[dict[str, object]], kind: str) -> list[dict[str, object]]:
    """The concrete terms of one kind of work, expanding references to base methods."""
    expanded = []
    for term in terms:
        if "from_method" not in term:
            expanded.append(term)
            continue
        names = term.get("sizes", {})
        scale = term.get("coefficient", 1)
        original = COSTS["methods"][term["from_method"]][kind]
        expanded.extend(_renamed_term(part, names, scale) for part in original)
    return expanded


def _renamed_term(term: dict[str, object], names: dict[str, str],
                  scale: float) -> dict[str, object]:
    """A base term with each size named in `names` replaced and its coefficient scaled."""
    renamed = {"coefficient": scale * term["coefficient"],
               "powers": {names.get(size, size): power
                          for size, power in term["powers"].items()}}
    if "log" in term:
        renamed["log"] = names.get(term["log"], term["log"])
    return renamed


def _filled_sizes(sizes: dict[str, float]) -> dict[str, float]:
    """The run's `sizes`, with each size it leaves out filled in from its default, or from
    its rule once every size the rule reads is filled, in the costs' order, so a rule reads
    the sizes before it. A size left unfilled is named when a cost needs it."""
    known = COSTS["sizes"]
    unknown = [name for name in sizes if name not in known]
    if unknown:
        raise ValueError(f'The stated costs know no size "{unknown[0]}".')
    filled = dict(sizes)
    for name, size in known.items():
        if name in filled:
            continue
        if "default" in size:
            filled[name] = size["default"]
            continue
        others = size.get("least_of", size.get("sum_of", []))
        if others == [] or not all(other in filled for other in others):
            continue
        if "least_of" in size:
            filled[name] = min(filled[other] for other in others)
        else:
            filled[name] = sum(filled[other] for other in others)
    return filled


def _sizes_named_in(terms: list[dict[str, object]], sizes: dict[str, float]
                    ) -> dict[str, float]:
    """Each size `terms` read, its powers' and its logs', with its number from `sizes`. A
    size not in `sizes` is a ValueError naming it, and the sizes its rule reads if it has
    one."""
    names = []
    for term in terms:
        names += list(term["powers"])
        if "log" in term:
            names.append(term["log"])
    missing = [name for name in names if name not in sizes]
    if missing:
        rule = COSTS["sizes"][missing[0]]
        others = rule.get("least_of", rule.get("sum_of", []))
        worked_out = ""
        if others:
            worked_out = f", or each size it is worked out from: {', '.join(others)}"
        raise ValueError(f'The stated cost needs the size "{missing[0]}"{worked_out}.')
    return {name: sizes[name] for name in names}


def _sum_of_terms(terms: list[dict[str, object]], sizes: dict[str, float]) -> float:
    """The sum of `terms`, each filled in from `sizes`."""
    return sum((_term_value(term, sizes) for term in terms), 0.0)


def _term_value(term: dict[str, object], sizes: dict[str, float]) -> float:
    """One term's value: its coefficient times each size to its power, and times the log
    (base 2, at least 1) of the size its `log` names."""
    _sizes_named_in([term], sizes)
    value = float(term["coefficient"])
    for name, power in term["powers"].items():
        value *= sizes[name] ** power
    if "log" in term:
        value *= math.log2(max(sizes[term["log"]], 2.0))
    return value
