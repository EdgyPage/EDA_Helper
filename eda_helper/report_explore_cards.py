"""The *Model cards* part of each Target's section in explore's Report: each fitted model's
card in plain words, linking its JSON copy in the Data packet: its Predictors, settings, seed
and sample, and its formula, rules or permutation importances.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import features, intervals, page, report
from .artifacts import artifact_id_of, packet_path_of
from .augmentation import OVERSAMPLING
from .model_cards import card_id_of, cox_terms_text_of, model_id_of, terms_text_of
from .paths import PACKET_FOLDER
from .predict_script import scripts_html
from .records import ArtifactData, Sample, StepInputs
from .reduction import CONTRAST_ROWS
from .report_decided import life_link
from .report_explore_leaderboards import _poor_chances_text
from .report_explore_shared import MODELS, YES_NO_TYPES, _artifacts_from
from .run_file import SETTINGS
from .run_log.log import number_and_name_of
from .run_plan import BASELINE_ROW
from .run_summary import NOT_KNOWN
from .steps_explore import WITH_INTERACTIONS
from .suite_models import (AT_LIMIT, BY_SOLVER, CALIBRATION_FOLD, CONVERGED, FINAL_FIT,
                           NUMBER_TYPES, TUNING_FOLDS, importances_without_rounding, model_row,
                           placeholder_zeros_of)
from .suite_transforms import power_by_hand_text_of, power_text_of, transform_row
from .text import number_text, signed_number_text
from .wording import count_of, joined_as_list, sample_size_text


# --- Model cards ------------------------------------------------------------------------------


IMPORTANCE_ENTRY = "permutation-importance"
NEIGHBOUR_ENTRIES = ("k-nearest-neighbours", "principal-component-analysis",
                     "intrinsic-dimension", "relative-contrast")
# The entries on the check that can refuse k-nearest neighbours.
NEIGHBOUR_CHECK_ENTRIES = ("target-gate", "shuffle-test")
# What each closed-form model's formula gives, by its link function, and how its prediction
# comes from it.
LINK_SENTENCES = {
    "identity": "The formula gives the prediction itself.",
    "logit": ("The formula gives the log-odds of a yes; the chance of a yes is 1 / (1 + e to "
              "the power of minus the log-odds)."),
    "log": "The formula gives a log; the prediction is e to the power of it."}


def cards_html(inputs: StepInputs, links: report.ReportLinks,
                profile: dict[str, object]) -> str:
    """Each fitted model's Model card, in plain words, then a link to the Statistics guide's
    entry on permutation importance where a card shows it and the guide page holds it. A
    time-to-event Target's cards are cox's alone: where the run fitted no cox, why
    (`_no_cox_html`)."""
    target = str(profile["target"])
    cards = _artifacts_from(inputs, MODELS, card_id_of(target))
    if not cards:
        scores = links.artifacts.get(artifact_id_of("table:model-scores", target))
        if profile["time_to_event"] is not None and scores is not None:
            return _no_cox_html(inputs, links, target)
        return "<p>No model was fitted, so there is no Model card.</p>"
    parts = ["<p>Each fitted model's Model card: what it read and how it was fitted, so it can "
             "be checked and rebuilt. Each card's JSON copy in the Data packet holds the same, "
             "and no data row. After each model's name, (full) says it was fitted on every "
             "Predictor, and (pruned) on those the collinearity Decision keeps. Only some "
             "cards have an importance table; the others say why they have none.</p>"]
    if any(card.data.get("importances", {}).get("table") for card in cards):
        parts.append("<p>A negative permutation importance means shuffling gave a better "
                     "score. When the interval includes zero, the evidence leaves it unclear "
                     "whether shuffling helps or hurts the score. The table shows tiny "
                     "changes as above −0.001 or below 0.001.</p>")
    parts += [f"<p>{page.link_html(f'#card:{card.id}', card.title)}</p>" for card in cards]
    shows_importances = any("importances" in card.data for card in cards)
    if shows_importances and IMPORTANCE_ENTRY in links.guide_titles:
        parts.append(f"<p>{report.guide_links((IMPORTANCE_ENTRY,), links)}</p>")
    return "\n".join(parts)


def _baseline_prediction(target_type: str | None) -> str:
    """Describe only what the saved Target type supports."""
    if target_type is None:
        return "the same result for every row (the saved Target type is unavailable)"
    if target_type in NUMBER_TYPES:
        return "the Training part's median, the same for every row"
    return "each class's share of the Training rows, the same for every row"


def card_html(card: ArtifactData, links: report.ReportLinks, target_type: str | None) -> str:
    """One Model card: its model, its JSON copy's link, its number in the run with its full
    name, its Target, its identifier, which links
    its life in the run log, why the search refused it or ruled it out where it did, the warning
    where it is the chosen model and its chances scored no better than the baseline's, whether
    `suite.only` chose it (or, for the baseline, what it predicts), its Predictors, how the
    search chose their list and their preparation where it compared any, what each one
    straightened does, what kNN reads of them, its settings, seed and sample, any fit that
    stopped without converging, the decision from your stated costs where it uses this model,
    then its formula or rules and its permutation importances, and its scripts in the Data
    packet, or why it has none."""
    data = card.data
    data_file = packet_path_of(card, PACKET_FOLDER)[0]
    name = f"{model_row(str(data['model'])).title} ({data['predictor_set']})"
    identifier = _identifier_of(data)
    parts = [f"<p><b>{page.escaped_text(name)}</b>. Data packet: "
             f"{page.packet_link(data_file)}</p>", _numbered_html(data),
             f"<p>Its Target: {report.column_html(str(data['target']), links)}. "
             f"Its identifier: {life_link(identifier, identifier)}.</p>"]
    parts.append(_category_html(data))
    if "not_saved" in data:
        parts.append(_not_saved_html(data, links))
    parts.append(_poor_chances_html(card, links))
    if data["chosen_by_only"]:
        parts.append("<p>This model was chosen by suite.only in the Run file, which narrowed "
                     "the models fitted.</p>")
    if "causal_graph" in data:
        version = page.escaped_text(data["causal_graph"])
        parts.append(f"<p>This model used the Study's Causal graph {version}.json. "
                     'For this model, "full" means the columns of the Nodes with arrows '
                     "into the Target's Node.</p>")
    if data["model"] == BASELINE_ROW:
        predicts = _baseline_prediction(target_type)
        parts.append(f"<p>It predicts {predicts}, and is fitted in every run as the yardstick "
                     f"the other models are scored against. "
                     f"{report.guide_links(('baseline-model',), links)}</p>")
    compact = data["predictor_set"] == WITH_INTERACTIONS
    parts.append(_card_predictors_html(data["predictors"], links, compact=compact))
    parts.append(_search_choices_html(data, links, target_type))
    if "neighbour_space" in data:
        balance = data.get("weights", {}).get("class_balance", "none")
        parts.append(_neighbour_space_html(data["neighbour_space"], links,
                                           balanced=balance in OVERSAMPLING))
    settings = [f"{SETTINGS[data['model']][each['setting']].shown_as(each['value'])} (default "
                f"{SETTINGS[data['model']][each['setting']].default_text})"
                for each in data["settings"]]
    if settings:
        parts.append(f"<p>Its settings: {page.escaped_text('; '.join(settings))}.</p>")
    else:
        parts.append("<p>It has no settings to choose.</p>")
    if "kernel_columns" in data:
        parts.append(_kernel_fit_html(data, links))
    else:
        parts.append(_training_rows_html(data))
    parts.append(_unconverged_html(data.get("convergence", [])))
    if data.get("decision") is not None:
        parts.append(_card_decision_html(data["decision"], links))
    parts.append(_card_fit_html(data, links, compact=compact))
    parts.append(scripts_html(identifier, links))
    return f'<div class="model-card">{"".join(parts)}</div>'


def _numbered_html(data: dict[str, object]) -> str:
    """The model's number in the run with its full name, from its card's `data`; empty for a run
    from before fits had numbers."""
    if data.get("number") is None:
        return ""
    named = page.escaped_text(number_and_name_of(data["number"], data["full_name"]))
    return (f"<p>{named}. Its files and "
            "scripts are named by this number, and the Data packet's model-register.csv lists "
            "every model the run tried by its number.</p>")


def _identifier_of(data: dict[str, object]) -> str:
    """The card's model identifier, worked out for a card saved without one."""
    if "model_id" in data:
        return str(data["model_id"])
    return model_id_of(str(data["target"]), f"{data['model']} ({data['predictor_set']})")


def _category_html(data: dict[str, object]) -> str:
    """Which rows alone the model is for, where it is of a category's own search; empty on any
    other card."""
    if "segment_rule" not in data:
        return ""
    return ("<p>It is the model of one category's own search: it was fitted on, and is only "
            f"for, the rows where {page.escaped_text(data['segment_rule'])}. The all-rows "
            "model serves these rows too, and the run doesn't choose between the two.</p>")


def _poor_chances_html(card: ArtifactData, links: report.ReportLinks) -> str:
    """The warning on the chosen model's card where its chances scored no better than the
    baseline's; empty on any other card."""
    warning = _poor_chances_text(str(card.data["target"]), links, card.id)
    return f'<p class="warning">{page.escaped_text(warning)}</p>' if warning else ""


def _not_saved_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """Why the search refused a card's fit or ruled it out, and that the run didn't save it.
    Where k-nearest neighbours' own check refused it, the guide's entries on that check
    follow."""
    # A fit whose importances weren't measured has the one reason for both.
    reason = data.get("not_saved_reason", data["importances"].get("not_measured", ""))
    entries = ""
    if "refused_by_neighbour_check" in data:
        entries = f" {report.guide_links(NEIGHBOUR_CHECK_ENTRIES, links)}"
    return (f"<p>{page.escaped_text(reason)} The run did not save this fit for "
            f"prediction.{entries}</p>")


def _neighbour_space_html(space: dict[str, object], links: report.ReportLinks, *,
                          balanced: bool) -> str:
    """What k-nearest neighbours reads of each row, and the two measures of the distances
    between the rows it keeps, which only describe them. `balanced` is whether class balancing
    added some of those rows."""
    columns, kept = space["design_columns"], space["kept_components"]
    counted = ("Each number Predictor is one column, and a category is one 0/1 column for "
               "each level after the first, all scaled to the same spread.")
    read = f"This model reads its {count_of(columns, 'column')} as is. {counted}"
    if kept is not None:
        read = (f"This model reads {count_of(kept, 'principal component')} (combined scores "
                "worked out from its columns) in place of "
                f"{count_of(columns, 'column')}. {counted}")
    measures = []
    if space["intrinsic_dimension"] is not None:
        measures.append(
            f"The intrinsic dimension is {number_text(space['intrinsic_dimension'])}: an "
            "estimate of how many separate directions the rows spread in.")
    if space["contrast"] is not None:
        on_components = ""
        if space["reduced_contrast"] is not None:
            on_components = (f", and {number_text(space['reduced_contrast'])} on the "
                             "components")
        measures.append(
            f"The relative contrast is {number_text(space['contrast'])} on the columns"
            f"{on_components}. For one row, it is how much farther away the farthest row is "
            "than the nearest, as a multiple of the nearest distance: at 1, the farthest row "
            "is twice as far as the nearest. The number given is the median over a sample of "
            f"up to {number_text(CONTRAST_ROWS)} rows. Near 0, every row is about equally far "
            "away. No value is good or bad by itself.")
    if measures:
        added = " and those class balancing added" if balanced else ""
        measures.append("These measures of distance only describe the rows this model "
                        f"keeps (its Training rows{added}), and neither is a reason to "
                        "leave the model out.")
    return (f"<p>{page.escaped_text(' '.join([read, *measures]))} "
            f"{report.guide_links(NEIGHBOUR_ENTRIES, links)}</p>")


def _search_choices_html(data: dict[str, object], links: report.ReportLinks,
                         target_type: str | None) -> str:
    """How the search chose the model's Predictor list and its preparation, where it compared
    any, what each flag it reads says, what each column it straightens does, and which of its
    interactions were made from straightened columns."""
    reasons = [data[name] for name in ("list_choice", "preparation_choice") if name in data]
    reasons += [features.flag_text_of(item) for item in data.get("features", [])
                if item["kind"] in features.FLAG_KINDS]
    shown = "".join(f"<p>{page.escaped_text(reason)}</p>" for reason in reasons)
    if "straightened" in data:
        shown += _straightened_html(data["straightened"], links, str(data["target"]),
                                    target_type)
    return shown + _straightened_pairs_html(data.get("interactions", []), links)


def _straightened_html(entries: list[dict[str, object]], links: report.ReportLinks,
                       target: str, target_type: str | None) -> str:
    """Sentences for each column the model straightens first: by which power, how to work it
    by hand, and how the prediction differs along the column in its own units, in the unit
    `target`, of `target_type`, is predicted in."""
    sentences = []
    for entry in entries:
        name = entry["predictor"]
        effect = entry["effect"]
        if isinstance(effect, dict):
            changes = [f"{signed_number_text(change)} for {label}"
                       for label, change in effect.items()]
            changed = f"each class's chance changes by {joined_as_list(changes)}"
        elif target_type in YES_NO_TYPES:
            changed = (f"the predicted chance of a yes changes by {signed_number_text(effect)} "
                       "(a chance runs from 0 to 1)")
        else:
            unit = " in the Target's own units" if target_type in NUMBER_TYPES else ""
            changed = f"the prediction changes by {signed_number_text(effect)}{unit}"
        sentences.append(
            f"The column {name} was straightened first, {power_text_of(entry['power'])}. "
            f"{power_by_hand_text_of(name, entry['power'])} "
            f"When {name} goes from {number_text(entry['low'])} to "
            f"{number_text(entry['high'])} in its own units (its lower and upper Training "
            f"quartiles), {changed} on average, the model's other Predictors, any "
            f"interaction made from {name} among them, held as they are.")
    # Every entry's effect is averaged over the same rows.
    sample = sample_size_text(_sample_of(entries[0]["sample"]))
    sentences.append(f"Each of these changes is a mean over Training rows, {sample}. It is "
                     "how the model's predictions differ, not what changing the column would "
                     f"do to {target}.")
    return (f"<p>{page.escaped_text(' '.join(sentences))} "
            f"{report.guide_links(('box-cox', 'yeo-johnson'), links)}</p>")


def _straightened_pairs_html(interactions: list[dict[str, object]], links: report.ReportLinks
                             ) -> str:
    """A sentence for each interaction the model reads that was made from straightened columns,
    with each one's power; empty where none was."""
    sentences = []
    for item in interactions:
        powers = item.get("parameters", {}).get("straightened")
        if powers:
            columns = joined_as_list([f"{name} ({power_text_of(power)})"
                                      for name, power in powers.items()])
            by_hand = " ".join(power_by_hand_text_of(name, power)
                               for name, power in powers.items())
            sentences.append(f"The interaction {item['name']} was made from its skewed columns "
                             f"straightened first: {columns}. {by_hand}")
    if not sentences:
        return ""
    return (f"<p>{page.escaped_text(' '.join(sentences))} "
            f"{report.guide_links(('box-cox', 'yeo-johnson'), links)}</p>")


def _training_rows_html(data: dict[str, object]) -> str:
    """The Training rows or Units and the run's seed."""
    rows_text = "every complete Training row"
    if "training_units" in data:
        rows_text = (f"the {number_text(int(data['training_units']))} Training Units with "
                     "every number Predictor present")
    if data["sample"] is not None:
        sample = _sample_of(data["sample"])
        rows_text = f"a stated sample of the complete Training rows, {sample_size_text(sample)}"
        if sample.size >= sample.population:
            rows_text = f"every complete Training row, n = {number_text(sample.size)}"
    return f"<p>Fitted on {page.escaped_text(rows_text)}; the run's seed is {data['seed']}.</p>"


def _kernel_fit_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """The kernel SVM's actual rows, columns and iterations for a Target of classes."""
    real = count_of(data["sample"]["population"], "complete Training row")
    rows = count_of(data["kernel_rows"], "row")
    columns = count_of(data["kernel_columns"], "kernel column")
    note = page.escaped_text(data.get("kernel_column_note", ""))
    counts = joined_as_list([number_text(count) for count in data["fold_iterations"]])
    return (f"<p>The model started with {real}. If class balancing adds rows, the model "
            "includes them before applying the <code>rows</code> setting. Above that "
            "limit it samples at random without replacement. "
            f"This fit used {rows} to set the column limit. "
            f"The run's seed is {data['seed']}.</p>"
            f"<p>The fit used {columns}. {note} "
            f"The solver took {counts} iterations in the three calibration folds, in order. "
            f"{report.guide_links(('approximate-kernel-svm',), links)}</p>")


def _unconverged_html(stops: list[dict[str, object]]) -> str:
    """Which of the model's fits stopped without converging, where each stopped and what that
    means for reading it, or nothing where every one converged. `stops` is the card's
    `convergence`."""
    unconverged = [stop for stop in stops if stop["stop"] != CONVERGED]
    if not unconverged:
        return ""
    sentences = []
    for how in (AT_LIMIT, BY_SOLVER):
        for ended in _fits_by_sentence(unconverged, how):
            sentences.append(f"{_fits_named(ended)} {_stop_text(ended[0])}.")
    if unconverged[0]["fit"] == TUNING_FOLDS and len(unconverged) == 1:
        sentences.append("The final fit, which its predictions come from, converged, but "
                         "another strength might have been chosen.")
    else:
        if any(stop["stop"] == BY_SOLVER for stop in unconverged):
            sentences.append("A solver, the routine that works out the fit, can stop early "
                             "where its steps stop improving the fit or start to repeat, or "
                             "where a number it needs can't be worked out. The model's "
                             "Statistics guide entry says when.")
        sentences.append("A fit converges when more iterations would barely change it, so "
                         "this one could still have changed. Its scores measure the model as "
                         "it was fitted, so you can compare them with the other models'. Its "
                         "coefficients, if it has any, are less settled: compare them with "
                         "those of a model that converged before you rest a conclusion on "
                         "them.")
    return f"<p>{' '.join(sentences)}</p>"


def _fits_by_sentence(unconverged: list[dict[str, object]], how: str
                      ) -> list[list[dict[str, object]]]:
    """The fits of `unconverged` that ended as `how`, in the groups one sentence each tells of:
    the calibration folds together, and any other fit alone."""
    ended = [stop for stop in unconverged if stop["stop"] == how]
    folds = [stop for stop in ended if stop["fit"].startswith(CALIBRATION_FOLD)]
    return ([folds] if folds else []) + [[stop] for stop in ended if stop not in folds]


def _fits_named(ended: list[dict[str, object]]) -> str:
    """The fits of one group as the start of a sentence, such as "The fits in calibration
    folds 1 and 3"."""
    fit = ended[0]["fit"]
    if fit == FINAL_FIT:
        return "The final fit"
    if fit == TUNING_FOLDS:
        return "At least one fit on the tuning folds, which choose the penalty's strength,"
    numbers = [stop["fit"].removeprefix(CALIBRATION_FOLD).strip() for stop in ended]
    if len(numbers) == 1:
        return f"The fit in calibration fold {numbers[0]}"
    return f"The fits in calibration folds {joined_as_list(numbers)}"


def _stop_text(stop: dict[str, object]) -> str:
    """Where a fit that didn't converge stopped: at its limit, or before it by its solver."""
    if stop["stop"] == AT_LIMIT:
        return (f"stopped at the limit of {count_of(stop['limit'], 'iteration')} without "
                "converging")
    return "was stopped early by its solver, before its iteration limit, without converging"


def _card_decision_html(decision: dict[str, object], links: report.ReportLinks) -> str:
    """How the decision from your stated costs, which uses this model, decides each row: a
    yes where its chance of a yes is at or above the threshold chosen on Validation, with
    that threshold's interval and any warning, or by the cost-weighted rule."""
    warning = f" {decision['warning']}" if decision.get("warning") else ""
    if decision["rule"] != "threshold":
        return ("<p>The decision from your stated costs uses this model: it decides each row "
                "by the cost-weighted rule, as the class of least expected cost under this "
                f"model's chances.{page.escaped_text(warning)} "
                f"{report.guide_links(('cost-weighted-rule',), links)}</p>")
    if decision["threshold"] is None:
        return ("<p>The decision from your stated costs uses this model and a threshold on "
                "its chance of a yes, but no threshold could be chosen."
                f"{page.escaped_text(warning)} "
                f"{report.guide_links(('threshold-from-costs',), links)}</p>")
    threshold = number_text(float(decision["threshold"]))
    interval = ""
    if decision.get("threshold_low") is not None and decision.get("threshold_high") is not None:
        interval = (f" (interval {number_text(float(decision['threshold_low']))} to "
                    f"{number_text(float(decision['threshold_high']))}, from choosing it "
                    "again in each resample)")
    return ("<p>The decision from your stated costs uses this model: it decides a row a yes "
            f"where this model's chance of a yes is at or above a threshold of {threshold}"
            f"{interval}, chosen on the Validation part.{page.escaped_text(warning)} "
            f"{report.guide_links(('threshold-from-costs',), links)}</p>")


def _no_cox_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> str:
    """Why a time-to-event Target has no Model card: cox, the only one of its models with a
    card, was not fitted, its fit failing (with the fit's own warnings) or the Run file's
    `suite.only` leaving it out."""
    opening = ("This Target's models are scored in the Models part above. Of a time-to-event "
               "Target's models, only cox has a Model card, and this run fitted no cox")
    warned = links.artifacts.get(artifact_id_of("table:model-warnings", target))
    title = model_row("cox").title
    failures = [] if warned is None else [
        str(warning) for warning in warned.data["warning"]
        if str(warning).startswith(title) and "wasn't fitted" in str(warning)]
    if failures:
        reason = f": its fit failed. {' '.join(failures)}"
    elif inputs.run_file["suite"]["only"] is not None:
        reason = ": the Run file's suite.only left it out."
    else:
        reason = "."
    return f"<p>{page.escaped_text(opening + reason)}</p>"


def _card_fit_html(data: dict[str, object], links: report.ReportLinks, *,
                   compact: bool = False) -> str:
    """Read the saved importance, then the formula or rules, then the software versions."""
    parts = []
    if "importances" in data:
        parts.append(_card_importances_html(data, links))
    if "baseline" in data:
        parts.append(_cox_formula_html(data, links))
    elif "formula" in data and compact:
        parts.append("<p>The linked Model card gives the formula, each coefficient and "
                     "its available interval.</p>")
    elif "formula" in data:
        parts.append(_card_formula_html(data, links))
    elif "rules" in data:
        items = "".join(f"<li>{page.escaped_text(rule['rule'])}</li>" for rule in data["rules"])
        parts.append(f"<p>Its rules, one for each leaf; each row meets exactly one:</p>"
                     f"<ul>{items}</ul>")
    if "versions" in data:
        parts.append("<p>Fitted with this software, whose names the Run summary's Software "
                     f"list explains:</p>{software_html(data['versions'])}")
    return "".join(parts)


def software_html(versions: dict[str, str]) -> str:
    """Software `versions` by name (`run_summary.software_versions`), one to a line, and why
    any reads "not known"."""
    lines = "".join(f"<li>{page.escaped_text(name)}: {page.escaped_text(version)}</li>"
                    for name, version in versions.items())
    listed = f"<ul>{lines}</ul>"
    if NOT_KNOWN in versions.values():
        listed += (f'<p>A value reads "{NOT_KNOWN}" where the threadpoolctl package isn\'t '
                   "installed or can't read it. That changes no result.</p>")
    return listed


def _sample_of(sample: dict[str, object]) -> Sample:
    """A card's stated sample as a Sample, its rows left out, as a card holds it."""
    return Sample(rows=np.arange(0), **sample)


def _card_predictors_html(predictors: list[dict[str, object]],
                          links: report.ReportLinks, *, compact: bool = False) -> str:
    """A card's Predictors in the model's order, each linking its Lineage where the page
    gives it one (a fill's missing indicator has none of its own: its Predictor's fill is in
    that Predictor's), with its transform and λ, linking the transform's Statistics guide
    entry, the levels pooled for this model and its fill."""
    if not predictors:
        return "<p>It reads no Predictor.</p>"
    items = []
    for entry in predictors:
        notes = []
        transform = None if compact else entry["transform"]
        if transform is not None and "lambda" in transform:
            entry_name = transform_row(str(transform["transform"])).guide_entry
            notes.append(f"made by the {report.guide_link(entry_name, links)} with λ "
                         f"{number_text(float(transform['lambda']), pastable=True)}")
        elif transform is not None:
            notes.append("made by a transform prepare's Decision accepted")
        if entry["pooled"] and not compact:
            notes.append(page.escaped_text(
                f"levels pooled into one for this model: {', '.join(entry['pooled'])}"))
        fill = None if compact else entry["fill"]
        if fill is not None:
            notes.append(page.escaped_text(_card_fill_text(fill)))
        notes_text = ""
        if notes:
            notes_text = f": {'; '.join(notes)}"
        name = f"<code>{page.escaped_text(str(entry['name']))}</code>"
        if entry["name"] in links.predictors:
            name = report.predictor_link(str(entry["name"]))
        items.append(f"<li>{name}{notes_text}</li>")
    return f"<p>Its Predictors, in the model's order:</p><ul>{''.join(items)}</ul>"


def _card_fill_text(fill: dict[str, object]) -> str:
    """A card's fill in words: what the missing values were filled with, and the column
    marking them."""
    if isinstance(fill["value"], str):
        return f"missing values read as their own level, {fill['value']}"
    value = number_text(fill["value"])
    text = f"missing values filled with the Training {fill['how']}, {value}"
    if fill["indicator"] is not None:
        text += f", which {fill['indicator']} marks"
    return text


def _card_formula_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """A closed-form model's formula, what it gives, each category's first level, and every
    coefficient with its interval at the run's confidence level, its terms written as the
    formula writes them."""
    level = intervals.level_text(float(data["level"]))
    sentences = [page.escaped_text(LINK_SENTENCES[str(data["link"])])]
    if "smearing" in data:
        sentences.append(f"The prediction is then multiplied by its smearing factor, "
                         f"{number_text(float(data['smearing']))}, so it estimates the mean. "
                         f"{report.guide_links(('smearing',), links)}")
    bracket = ("A term in brackets, such as [site = south], is 1 on that level's rows and 0 "
               "on the rest; each category's first level has no term, as the constant holds "
               "it")
    first_levels = [f"{column} = {level_name}"
                    for column, level_name in data["first_levels"].items()]
    if first_levels:
        bracket += f": {joined_as_list(first_levels)}"
    sentences.append(page.escaped_text(f"{bracket}."))
    table = pd.DataFrame(data["coefficients"]).rename(columns={
        "interval_low": f"{level} interval low", "interval_high": f"{level} interval high"})
    if table[f"{level} interval low"].isna().any():
        sentences.append("An empty interval means it was unavailable for that coefficient.")
    unestimated = placeholder_zeros_of(table, data.get("unestimated", []))
    if unestimated.any():
        table["coefficient"] = table["coefficient"].mask(unestimated)
        sentences.append("An empty coefficient couldn't be estimated: its term never varies "
                         "on the rows the fit read, or repeats what other terms say. The "
                         "formula counts it as 0.")
    table["term"] = terms_text_of(table["term"])
    shown = page.data_table(table, p_value_columns=page.P_VALUE_COLUMNS)
    return (f"<p>Its formula, which rebuilds each prediction by hand: "
            f"<code>{page.escaped_text(str(data['formula']))}</code>. "
            f"{' '.join(sentences)}</p>"
            f'<div class="table-scroll">{shown}</div>')


def _cox_formula_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """cox's formula, which gives a Unit's log hazard ratio against the reference Unit (a
    Unit at every term's centre), how to work its share without the event from it and the
    reference Unit's share, each category's first level, every coefficient with its hazard
    ratio, their intervals and its centre, and the reference Unit's share without the event
    at each horizon."""
    level = intervals.level_text(float(data["level"]))
    bracket = ("A term in brackets, such as [region = south], is 1 on that level's rows and 0 "
               "on the rest; each category's first level has no term")
    first_levels = [f"{column} = {level_name}"
                    for column, level_name in data["first_levels"].items()]
    if first_levels:
        bracket += f": {joined_as_list(first_levels)}"
    sentences = [
        "The formula gives a Unit's log hazard ratio: how many times its hazard (its rate of "
        "the event, among the Units still without it) is the reference Unit's, on a log "
        "scale. The reference Unit has every term at its centre, the term's mean over the "
        "Training Units: for a number, its Training mean; for a term in brackets, the share "
        "of Training Units at that level, so the reference Unit is a blend of the Training "
        "Units, not a real one. A Unit's share without the event at a horizon is the "
        "reference Unit's share there (in the last table) raised to e to "
        "the power of its log hazard ratio, so the formula alone doesn't give it. This "
        "reference Unit's share is not the baseline model's Kaplan-Meier curve of the Models "
        "part. The numbers shown are rounded; the card's JSON copy holds them in full.",
        f"{bracket}.",
        "Each term's hazard ratio is e to the power of its coefficient: above 1, the event "
        "comes sooner for each 1 more of the term; below 1, later."]
    table = pd.DataFrame(data["coefficients"]).astype(
        {"coefficient": float, "interval_low": float, "interval_high": float})
    if ((table["interval_low"] < 0) & (table["interval_high"] > 0)).any():
        sentences.append("Where a coefficient's interval holds 0 (its hazard ratio's holds "
                         "1), the data don't show whether that term brings the event sooner "
                         "or later.")
    shown = _cox_coefficients_shown(table, level)
    if np.isinf(shown.filter(like="hazard ratio").to_numpy(dtype=float)).any():
        sentences.append("A hazard ratio shown as endless is too large to write: its "
                         "coefficient is above about 709, and e to that power is past the "
                         "largest number the table can hold. A coefficient that large means "
                         "the data hardly pin the term down, often because few Units are at "
                         "that level. Read the term as unmeasured, not as a huge effect, and "
                         "consider leaving it out of the Predictors.")
    reference = pd.DataFrame(data["baseline"]).rename(columns={
        "horizon": "horizon (days)", "share": "reference Unit's share without the event"})
    blank = (" A share is blank past the last day a Training Unit was followed, as nothing "
             "was seen there." if reference.iloc[:, 1].isna().any() else "")
    return (f"<p>Its formula, which gives each Unit's log hazard ratio: "
            f"<code>{page.escaped_text(str(data['formula']))}</code>. "
            f"{page.escaped_text(' '.join(sentences))} "
            f"{report.guide_links(('cox',), links)}</p>"
            f'<div class="table-scroll">{page.data_table(shown)}</div>'
            f"<p>The reference Unit's share without the event at each horizon:{blank}</p>"
            f"{page.data_table(reference)}")



def _cox_coefficients_shown(table: pd.DataFrame, level: str) -> pd.DataFrame:
    """cox's coefficients table as its card shows it: each term as the formula writes it, its
    coefficient, interval, hazard ratio, the ratio's interval and its centre. A coefficient
    past survival.LARGEST_LOG_RATIO has a hazard ratio past the largest number a float holds,
    so it is endless, with no overflow warning."""
    with np.errstate(over="ignore"):
        ratios = {key: np.exp(table[key])
                  for key in ("coefficient", "interval_low", "interval_high")}
    return pd.DataFrame({
        "term": cox_terms_text_of(table), "coefficient": table["coefficient"],
        f"{level} interval low": table["interval_low"],
        f"{level} interval high": table["interval_high"],
        "hazard ratio": ratios["coefficient"],
        f"hazard ratio's {level} interval low": ratios["interval_low"],
        f"hazard ratio's {level} interval high": ratios["interval_high"],
        "centre": table["centre"]})


def _card_importances_html(data: dict[str, object], links: report.ReportLinks) -> str:
    """Read the Validation score drops, their paired intervals and the saved findings, or why
    they weren't measured. A fit the run didn't save has its reason first on the card."""
    importances = data["importances"]
    not_saved = "not_saved" in data
    if not data["predictors"] and not not_saved:
        return "<p>Permutation importance has no Predictors to shuffle in this model.</p>"
    if "not_measured" in importances:
        if importances["measured_earlier"]:
            return ""
        opening = ("" if not_saved else
                   f"{page.escaped_text(importances['not_measured'])} ")
        return (f"<p>{opening}Permutation importance was not measured for this card.</p>")
    sentences = "".join(f"<p>{page.escaped_text(sentence)}</p>"
                        for sentence in importances["sentences"])
    if not importances["table"]:
        return f"<p>Permutation importance on Validation.</p>{sentences}"
    sample = sample_size_text(_sample_of(importances["sample"]))
    measure = importances["measure"]
    measure_name = {"median_error": "median miss", "auc": "AUC",
                    "log_loss": "log loss"}[measure]
    if measure == "median_error":
        unit = links.units.get(data["target"], "")
        if unit:
            measure_name = f"{measure_name} in {unit}"
    level = intervals.level_text(float(data["level"]))
    header = ("<p>Permutation importance on complete Validation rows, "
              f"{page.escaped_text(sample)}. Each Predictor or group was shuffled five times. "
              f"{_importance_interval_text(importances, level)}"
              "A positive value means shuffling made the score worse.</p>")
    table = _importance_table(importances["table"], links, f"Importance ({measure_name})")
    return f"{header}{sentences}{page.data_table(table)}"


def _importance_interval_text(importances: dict[str, object], level: str) -> str:
    """Describe the draws and any missing intervals from the evidence the card saved."""
    resamples = importances["resamples"]
    if resamples == 0:
        return "These rows cover only one Unit, so there is no interval. "
    text = (f"The run drew {count_of(resamples, 'Unit resample')} per Predictor or group "
            f"for the {level} interval. Each resample uses the same Units before and "
            "after shuffling. ")
    if any(row["interval_low"] is None for row in importances["table"]):
        text += ("A blank interval means the score change was unavailable in at least "
                 "one resample. ")
        if importances["measure"] == "auc":
            text += ("AUC needs both a yes and a no in each resample. Even when Validation "
                     "has both, a resample can contain only yeses or only noes. ")
    return text


def _importance_table(entries: list[dict[str, object]], links: report.ReportLinks,
                      change: str) -> pd.DataFrame:
    """Name all members of a shuffled group and link their Lineage, a fall or an interval's
    end 0 where it is only rounding."""
    rows = []
    for entry in importances_without_rounding(pd.DataFrame(entries)).to_dict("records"):
        linked = [report.predictor_link(name) if name in links.predictors
                  else page.escaped_text(name) for name in entry["predictors"]]
        rows.append({"Predictor or group": page.HtmlCell(html=", ".join(linked)),
                     change: entry["importance"], "Interval low": entry["interval_low"],
                     "Interval high": entry["interval_high"]})
    return pd.DataFrame(rows)
