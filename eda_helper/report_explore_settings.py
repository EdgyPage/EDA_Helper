"""The settings a Run file changes, atop each Target's *Models* part in explore's Report and
marked beside the models they change, and the part's interactions.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from . import interactions, page, report
from .report_decided import life_link
from .report_results import decision_of
from .report_statements import claim_html, proposal_html
from .artifacts import artifact_id_of
from .costs import reads_setting
from .records import Proposal, StepInputs
from .report_explore_shared import MODELS
from .run_file import SAMPLE_ROWS_SETTING, SETTINGS, ModelSetting
from .run_plan import FITTED_MODEL_NAME
from .steps_explore import MODELS_PROFILE
from .steps_explore_interactions import (
    ACCEPTED_INTERACTIONS, INTERACTION_SCREEN, INTERACTION_TESTS,
    interaction_notes_of,
)
from .suite_models import RARE_LEVEL_ROWS, model_row
from .wording import count_of, joined_as_list


def _interactions_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Read the interaction comparison, its full packet evidence and Decisions."""
    tested = artifact_id_of(INTERACTION_TESTS, target)
    screen = artifact_id_of(INTERACTION_SCREEN, target)
    saved = artifact_id_of(ACCEPTED_INTERACTIONS, target)
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    notes = [] if setup is None else interaction_notes_of(setup.data)
    history = [f"<p>{page.escaped_text(note)}</p>" for note in notes]
    if saved in links.artifacts:
        citation = report.citation_chips([saved], links)
        history.append(f"<p>Original evidence for accepted interactions. {citation}</p>")
    if tested not in links.artifacts:
        return history
    sample = page.escaped_text(links.artifacts[screen].caption)
    citations = report.citation_chips([screen, tested], links)
    opening = (f"<p>{sample} Each tested interaction is fitted beside its original "
               "Predictors on Training and compared on Validation. A positive gain means "
               f"a lower miss or log loss. {citations}</p>")
    models = inputs.earlier[MODELS]
    claims = [claim for claim in models.claims if tested in claim.citations]
    shown = [opening, *history]
    table = links.artifacts[tested].data
    skipped = table.loc[table["gain"].isna()]
    if not skipped.empty:
        notes = []
        for row in skipped.to_dict("records"):
            recipe = interactions.interaction_operation_of(row["operation"]) or "Candidate"
            columns = (row["first"], row["second"])
            pair = joined_as_list([column for column in columns if column])
            note = page.escaped_text(f"{recipe} for {pair}. {row['note']}")
            notes.append(f"<li>{note}</li>")
        title = f"{count_of(len(skipped), 'comparison')} with no measured Validation gain"
        shown.append(page.collapsed(title, f"<ul>{''.join(notes)}</ul>"))
    if claims:
        shown.extend(claim_html(
            replace(claim, guide_entries=[_interaction_guide(links)]), links,
            effect_label="Validation prediction gain", own_digits=True) for claim in claims)
    proposals = [item for item in models.proposals
                 if item.id.startswith("interaction:") and tested in item.artifact_ids]
    shown.extend(_interaction_decisions_html(proposals, inputs, links))
    return [page.collapsed("Interaction screen, tests and Decisions", "".join(shown))]


def _interaction_decisions_html(proposals: list[Proposal], inputs: StepInputs,
                                links: report.ReportLinks) -> list[str]:
    """What accepting an interaction does, then each of `proposals` with its Decision."""
    if not proposals:
        return []
    shown = ["<p>Accept or reject each fitted recipe. Accepting saves the recipe "
             "under <code>combinations</code> in the Run file. Call "
             "<code>run.go()</code> to rebuild its Predictors in Models using the "
             "saved recipe. Write a separate combination to try a different one.</p>"]
    if any(proposal.change["operation"] == "combined" for proposal in proposals):
        shown.append("<p>In a combined category you accept, the models read every level "
                     f"with fewer than {RARE_LEVEL_ROWS} Training rows as one level. The "
                     "guided search reads those levels apart, so models with the accepted "
                     "category can predict less well than the search's did.</p>")
    for proposal in proposals:
        decision = decision_of(proposal.id, inputs)
        recipe = interactions.interaction_operation_of(proposal.change["operation"])
        displayed = replace(proposal, change={**proposal.change, "operation": recipe})
        shown.append(proposal_html(displayed, decision, links))
    return shown


def _interaction_guide(links: report.ReportLinks) -> str:
    """Link the Guide's comparison method when the bundled Guide includes it."""
    if "interaction-features" in links.guide_titles:
        return "interaction-features"
    return "unit-resampled-interval"


# The lead-in to the lines of the settings a Run file changes, atop a Target's models part.
SETTINGS_LEAD_IN = ("Settings the Run file changes from their defaults, one a line; a † beside "
                    "a model's name in the tables below links to its line.")


@dataclass(frozen=True, kw_only=True)
class _ChangedSetting:
    """One setting the Run file's `suite.settings` changes from its default: the `model` it
    is of, or "sample_rows" for the setting every sampled model shares, the `setting` and the
    `value` it is set to."""

    model: str
    setting: ModelSetting
    value: object

    @property
    def sentence(self) -> str:
        """Its line: "Gradient boosting: 300 iterations (default 100), set in the Run file."."""
        whose = "Every sampled model"
        if self.model != SAMPLE_ROWS_SETTING.name:
            whose = model_row(self.model).title
        return (f"{whose}: {self.setting.shown_as(self.value)} (default "
                f"{self.setting.default_text}), set in the Run file.")


def _changed_settings_of(run_file: dict[str, object],
                         fitted: list[str]) -> list[_ChangedSetting]:
    """Each setting the Run file's `suite.settings` changes from its default, of the models
    `fitted` for a Target (by their rows' names), in the order written; `sample_rows` where a
    fitted model reads the stated sample."""
    changed = []
    for model, values in run_file["suite"]["settings"].items():
        if model == SAMPLE_ROWS_SETTING.name:
            if values != SAMPLE_ROWS_SETTING.default and any(
                    reads_setting(row, model) for row in fitted):
                changed.append(_ChangedSetting(model=model, setting=SAMPLE_ROWS_SETTING,
                                               value=values))
        elif model in fitted:
            changed += [_ChangedSetting(model=model, setting=SETTINGS[model][name], value=value)
                        for name, value in values.items()
                        if value != SETTINGS[model][name].default]
    return changed


def _setting_anchor(target: str, changed: _ChangedSetting) -> str:
    """The anchor of a changed setting's line in the Target's models part."""
    return f"{report.target_anchor_of(target)}-setting-{changed.model}-{changed.setting.name}"


def _settings_lines(changed: list[_ChangedSetting], target: str) -> list[str]:
    """A lead-in saying what the lines are and what † marks, then one line for each setting
    `changed`, each at its own anchor; nothing where none is changed."""
    if not changed:
        return []
    return [f"<p>{page.escaped_text(SETTINGS_LEAD_IN)}</p>",
            *[f'<p id="{_setting_anchor(target, each)}">{page.escaped_text(each.sentence)}</p>'
              for each in changed]]


def _setting_marks_of(changed: list[_ChangedSetting], fitted: list[str],
                      target: str) -> dict[str, str]:
    """The anchor each fitted model's mark links to, by its row's name: its first own setting
    changed, or the stated sample's where it reads it and only that is changed."""
    marks: dict[str, str] = {}
    for each in changed:
        if each.model != SAMPLE_ROWS_SETTING.name:
            marks.setdefault(each.model, _setting_anchor(target, each))
    for each in changed:
        if each.model == SAMPLE_ROWS_SETTING.name:
            for row in fitted:
                if reads_setting(row, each.model):
                    marks.setdefault(row, _setting_anchor(target, each))
    return marks


def _with_model_links(table: pd.DataFrame, marks: dict[str, str],
                      identifiers: dict[str, str] | None = None) -> pd.DataFrame:
    """`table` with each name in its `model` column linked to the model's life in the run log,
    by its identifier (`identifiers`, by name), and each model whose settings changed marked by
    a link to its line (`marks`, by row name)."""
    if identifiers is None:
        identifiers = {}
    if not marks and not identifiers:
        return table
    marked = table.copy()
    cells = {model: _linked_name(str(model), marks, identifiers.get(model))
             for model in table["model"].unique()}
    marked["model"] = table["model"].map(cells)
    return marked


def identifiers_of(board: pd.DataFrame) -> dict[str, str]:
    """Each model's identifier by its name on the leaderboard `board`; none for a run before EDA
    Helper 0.6, whose leaderboard held none."""
    if "model_id" not in board:
        return {}
    return dict(zip(board["model"], board["model_id"], strict=True))


def _linked_name(model: str, marks: dict[str, str], identifier: str | None) -> page.HtmlCell:
    """A fitted model's name as a table cell, linked to its life where it has an `identifier`,
    with a mark linking to its settings' line where `marks` holds its row."""
    name = page.escaped_text(model) if identifier is None else life_link(identifier, model)
    matched = FITTED_MODEL_NAME.match(model)
    anchor = marks.get(matched["row"]) if matched is not None else None
    if anchor is not None:
        mark = page.link_html(f"#{anchor}", "†", title="A setting changed in the Run file, "
                                                       "said at the top of this part")
        name = f"{name} {mark}"
    return page.HtmlCell(html=name)
