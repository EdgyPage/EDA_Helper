"""The chosen rule in explore's whole models step, beside today's ratios and the planted ratio
given untested. One job is one Study and one arm; an arm's ratios are put in memory where the
interaction stage hands its Proposals to the search."""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import ratios as r

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01-scripts"))

import measure as baseline  # noqa: E402
import numpy as np  # noqa: E402
import stage  # noqa: E402

from eda_helper import interactions, steps_explore_interactions, steps_explore_models  # noqa: E402
from eda_helper.artifacts import artifact_id_of, artifact_of  # noqa: E402
from eda_helper.clean_dataset import PARTS  # noqa: E402
from eda_helper.records import ModelToWrite, Proposal  # noqa: E402
from eda_helper.suite_models import predictions_of  # noqa: E402
from eda_helper.suite_transforms import numbers_of  # noqa: E402

ORIGINAL = {"evidence": steps_explore_interactions._interaction_evidence_of,
            "operations": interactions._operations_of,
            "values": interactions.training_combination_values_of}


def put_in_memory(study: dict, listed: list[tuple[str, str, str]]) -> None:
    """Have the stage test no ratio of its own and propose those `listed` (first column, second
    and form), the strongest first, with floors learned on Training."""
    training = study["parts"][0]
    floors = {name: r.floor_of(study["table"][name].to_numpy()[training])
              for pair in listed for name in pair[:2]}
    made = {f"made_{first}_{second}_{form.replace(' ', '_')}": (first, second, form)
            for first, second, form in listed}

    def evidence_with(inputs: object, *given: object) -> object:
        result = ORIGINAL["evidence"](inputs, *given)
        own = [Proposal(id=f"interaction:value-{name}", step="models", columns=[first, second],
                        change={"transform": "combination", "operation": "ratio", "name": name,
                                "columns": [first, second], "target": "value"},
                        evidence="made in memory", artifact_ids=[])
               for name, (first, second, _) in made.items()]
        result.proposals[:0] = own
        return result

    def values_of(columns: dict, sources: list[str], change: dict, *given: object,
                  **named: object) -> dict[str, np.ndarray]:
        if change["name"] not in made:
            return ORIGINAL["values"](columns, sources, change, *given, **named)
        first, second, form = made[change["name"]]
        return {change["name"]: r.form_of(
            form, *(numbers_of(columns[name]) for name in (first, second)),
            (floors[first], floors[second]))}

    interactions._operations_of = lambda *given: [
        item for item in ORIGINAL["operations"](*given) if item[0] != "ratio"]
    interactions.training_combination_values_of = values_of
    steps_explore_interactions._interaction_evidence_of = evidence_with


def as_it_is() -> None:
    """Put the Toolbox's own functions back."""
    steps_explore_interactions._interaction_evidence_of = ORIGINAL["evidence"]
    interactions._operations_of = ORIGINAL["operations"]
    interactions.training_combination_values_of = ORIGINAL["values"]


def measure(job: dict, folder: Path) -> dict:
    """The pick of one arm: its fresh gain over the baseline, percent of the truth caught, and
    whether it reads a form of the planted pair."""
    study = stage.study_of(job)
    training, validation, fresh = study["parts"]
    listed = []
    if job["arm"] == "told":
        listed = [(*study["pair"], job["told"])]
    elif job["arm"] != "today":
        ranks, _, _ = stage.today_of(study)
        found, _ = stage.evidence_of(study, ranks)
        kept = stage.rules_of(found)[job["arm"]]
        kept.sort(key=lambda at: -abs(found["bent training"][at]))
        listed = [(found["first"][at], found["second"][at], found["form"][at]) for at in kept]
    whole = study["table"].copy()
    whole["value"] = study["target"] > 0.5 if study["is_yes_no"] else study["target"]
    whole["unit_id"] = [f"u{code}" for code in study["units"]]
    part = np.repeat(PARTS, [len(training), len(validation), len(fresh)])
    cell = {"target_type": "boolean" if study["is_yes_no"] else "numeric"}
    as_it_is()
    if job["arm"] != "today":
        put_in_memory(study, listed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = steps_explore_models.models(baseline.inputs_of(folder / "study", whole, part,
                                                                cell))
        as_it_is()
        written = {item.fit.name: item for item in result.study_items
                   if isinstance(item, ModelToWrite)}
        board = artifact_of(result, artifact_id_of("table:leaderboard", "value")).data
        pick = str(board["model"].iloc[0])
        item = written[pick]
        predicted = np.asarray(predictions_of(item.fit, item.rows, fresh), dtype=float)
    setup = artifact_of(result, artifact_id_of(baseline.MODELS_RUN, "value")).data
    made = {entry["name"]: [entry["operation"], *entry["columns"]]
            for entry in setup["search"]["interactions"]}
    target, expected = study["target"], study["expected"][fresh]
    is_yes_no = study["is_yes_no"]
    seen = target[training]
    level = np.full(len(fresh), seen.mean() if is_yes_no else np.median(seen))
    loss, base = (r.losses_of(target[fresh], values, is_yes_no=is_yes_no).mean()
                  for values in (predicted, level))
    caught = None
    if expected.std() > 1e-9:
        caught = float(100 * (1 - np.mean((expected - predicted) ** 2) / expected.var()))
    return {"pick": pick, "gain": float(100 * (1 - loss / base)), "caught": caught,
            "pair": study["pair"], "listed": listed, "searched": made,
            "reads": [made[name] for name in map(str, item.fit.predictors) if name in made],
            "baseline": pick.startswith("baseline")}
