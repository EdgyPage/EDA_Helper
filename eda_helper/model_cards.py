"""Model cards: the written record of each fitted model, so it can be read, checked and rebuilt
after the run. `model_card_of` makes one model's card, an Artifact
`model-card:<target>-<model>-<predictors>` whose data is the card as JSON values: the copy the
Data packet holds, and the one a Report's section shows in plain words. It holds no data row.

Every card holds the Predictors in the model's order, each with its Lineage, its transform's
setting (such as a Box–Cox λ), the levels pooled into "Other" for the models and its fill; every
setting the Run file may set for its model, with its default beside it; the seed and the stated
sample it was fitted on; and whether the Run file's `suite.only` chose it. Beyond that:

- **a closed-form model** (CLOSED_FORMS) holds its formula written out, its link function
  and every coefficient with its interval at the run's confidence level, with each category
  Predictor's first level, the one the constant holds, so it can be rebuilt by hand; log-OLS
  also holds its smearing factor;
- **the shallow tree** holds its rules (`suite_models.tree_rules_of`);
- **any other model** holds the libraries' versions.

Every card holds its permutation importances on a stated Validation sample
(`understanding.permutation_importances_of`).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .artifacts import artifact_id_of, id_name_of, json_number_of
from .records import ArtifactData, Sample
from .run_file import SETTINGS
from .run_summary import software_versions
from .suite_models import (FittedModel, ModelRows, log_ols_smearing_of,
                           settings_of, tree_rules_of)
from .text import number_text
from .understanding import Importances, permutation_importances_of

# The prefix of a Model card's id.
CARD_PREFIX = "model-card"


@dataclass(frozen=True, kw_only=True)
class ClosedForm:
    """How a closed-form model's card writes its formula: `link`, what the formula's result
    is on the Target's scale ("identity" the value itself, "logit" the log-odds of a yes,
    "log" a log: of the Target's mean, or, for log-OLS, of the Target itself), and `left`, the
    formula's left side, "{target}" standing for the Target and "{yes}" for a yes/no Target's
    yes."""

    link: str
    left: str


# The models whose card holds their formula, by row.
CLOSED_FORMS = {
    "ols": ClosedForm(link="identity", left="{target}"),
    "quantile_median": ClosedForm(link="identity", left="the median of {target}"),
    "quantile_p90": ClosedForm(link="identity", left="the 90th percentile of {target}"),
    "logit": ClosedForm(link="logit", left="the log-odds of {target} being {yes}"),
    "poisson": ClosedForm(link="log", left="the log of the mean of {target}"),
    "negative_binomial_regression": ClosedForm(link="log",
                                               left="the log of the mean of {target}"),
    "gamma_regression": ClosedForm(link="log", left="the log of the mean of {target}"),
    "log_ols": ClosedForm(link="log", left="the log of {target}")}
# The model whose card holds its rules.
TREE_ROW = "shallow_tree"


def card_id_of(target: str, model: str = "") -> str:
    """The id of `target`'s Model card of the fitted model `model`, such as "ols (full)":
    `model-card:<target>-ols-full`; without `model`, the prefix every card of `target` has."""
    return artifact_id_of(f"{CARD_PREFIX}:{id_name_of(target)}", model)


def model_card_of(fit: FittedModel, rows: ModelRows, *, chosen_by_only: bool = False,
                  lineage: dict[str, list[str]] | None = None,
                  transforms: dict[str, dict[str, object]] | None = None,
                  importances: Importances | None = None) -> ArtifactData:
    """The Model card of `fit`, fitted on `rows`, as an Artifact whose data is its JSON copy.

    `chosen_by_only` says the Run file's `suite.only` chose the model. `lineage` gives each
    Predictor's Lineage, each step in words, back to its Raw data columns, and `transforms`
    the change each transformed Predictor's Decision kept (such as `{"transform": "box_cox",
    "lambda": 0.0}`), by the Predictor's name; a Predictor neither names has an empty Lineage
    and no transform. Pass `importances` when the same evidence also selects model curves."""
    if lineage is None:
        lineage = {}
    if transforms is None:
        transforms = {}
    card: dict[str, object] = {
        "target": rows.target, "model": fit.row, "predictor_set": fit.predictor_set,
        "seed": rows.seed, "level": rows.level, "sample": _sample_json(fit.sample),
        "chosen_by_only": chosen_by_only,
        "settings": [{"setting": name, "value": value,
                      "default": SETTINGS[fit.row][name].default}
                     for name, value in settings_of(rows, fit.row).items()],
        "predictors": [_predictor_json(name, rows, lineage, transforms)
                       for name in fit.predictors]}
    if rows.graph_version is not None:
        card["causal_graph"] = rows.graph_version
    if fit.row in CLOSED_FORMS:
        card |= _formula_json(fit, rows)
    elif fit.row == TREE_ROW:
        card["rules"] = tree_rules_of(fit, rows)
    else:
        card["versions"] = dict(software_versions())
    if importances is None:
        importances = permutation_importances_of(fit, rows)
    card["importances"] = _importances_json(importances)
    return ArtifactData(
        id=card_id_of(rows.target, fit.name), kind="test result",
        title=f"The Model card of {fit.name}, for {rows.target}",
        caption=("What the model is and how it was fitted, so it can be read, checked and "
                 "rebuilt: its Predictors in order with their transforms, pooled levels and "
                 "fills, its settings beside their defaults, its seed and sample, and its "
                 "permutation importances. A formula or tree rules are included where "
                 "available. The card holds no data row."),
        n=fit.rows_used, data=card)


def _importances_json(importances: Importances) -> dict[str, object]:
    """Write the measure, Validation sample, individual and grouped drops, and intervals."""
    table = []
    for row in importances.table.to_dict("records"):
        predictors = row["predictors"]
        table.append({"predictor": predictors[0] if len(predictors) == 1 else None,
                      "predictors": predictors, "importance": json_number_of(row["importance"]),
                      "interval_low": json_number_of(row["interval_low"]),
                      "interval_high": json_number_of(row["interval_high"])})
    return {"sample": _sample_json(importances.sample), "measure": importances.measure,
            "table": table, "sentences": importances.sentences}


def _sample_json(sample: Sample | None) -> dict[str, object] | None:
    """A stated sample as a card holds it, without its rows; None for every row."""
    if sample is None:
        return None
    return {"population": sample.population, "size": sample.size, "method": sample.method,
            "seed": sample.seed}


def _predictor_json(name: str, rows: ModelRows, lineage: dict[str, list[str]],
                    transforms: dict[str, dict[str, object]]) -> dict[str, object]:
    """One Predictor's entry: its name, Lineage, transform, levels pooled and fill."""
    pooled = rows.pooled.loc[rows.pooled["predictor"] == name, "level"]
    fill = None
    for each in rows.fills:
        if each.column == name:
            value = each.value if isinstance(each.value, str) else json_number_of(each.value)
            fill = {"how": each.how, "value": value, "indicator": each.indicator}
    return {"name": name, "lineage": list(lineage.get(name, [])),
            "transform": transforms.get(name), "pooled": [str(level) for level in pooled],
            "fill": fill}


def _formula_json(fit: FittedModel, rows: ModelRows) -> dict[str, object]:
    """A closed-form model's formula written out, its link, each coefficient with its
    interval and each category Predictor's first level, which has no term of its own; for
    log-OLS, its smearing factor too."""
    table = fit.coefficients
    coefficients = [{"term": str(row["term"]),
                     "coefficient": json_number_of(row["coefficient"]),
                     "interval_low": json_number_of(row["interval_low"]),
                     "interval_high": json_number_of(row["interval_high"])}
                    for row in table.to_dict("records")]
    yes = rows.classes[1] if len(rows.classes) > 1 else ""
    closed_form = CLOSED_FORMS[fit.row]
    left = closed_form.left.format(target=rows.target, yes=yes)
    formula: dict[str, object] = {
        "formula": f"{left} = {_right_side_of(table)}", "link": closed_form.link,
        "coefficients": coefficients,
        "first_levels": {name: str(rows.levels[name][0]) for name in fit.predictors
                         if name in rows.levels}}
    if fit.row == "log_ols":
        formula["smearing"] = log_ols_smearing_of(fit)
    return formula


def _right_side_of(table: pd.DataFrame) -> str:
    """A coefficients table as the right side of its formula: the constant, then each term's
    coefficient times its term, "+" or "-" between them; a category's level as "[site =
    south]", which is 1 on its rows and 0 on the rest."""
    right_side = ""
    for row in table.assign(text=terms_text_of(table["term"])).to_dict("records"):
        coefficient = float(row["coefficient"])
        size = number_text(abs(coefficient), pastable=True)
        if row["term"] != "constant":
            size = f"{size} × {row['text']}"
        if not right_side:
            right_side = size if coefficient >= 0 else f"-{size}"
        else:
            right_side += f" + {size}" if coefficient >= 0 else f" - {size}"
    return right_side


def terms_text_of(terms: pd.Series) -> pd.Series:
    """A coefficients table's terms as the formula writes them: a category's level,
    "site=south", as "[site = south]", which is 1 on its rows and 0 on the rest; any other
    term as it is."""
    parts = terms.astype(str).str.partition("=")
    return parts[0].where(parts[1] == "", "[" + parts[0] + " = " + parts[2] + "]")
