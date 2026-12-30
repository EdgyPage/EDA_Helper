"""explore's Report of the small example's run, copied and run again from its models step
narrowed by suite.only to the models NARROWED names (`narrowed`).
"""

from __future__ import annotations

import html
import re

import pytest

import report_checks
from eda_helper import report_explore_shared, suite_models, wording
from explore_walks import NARROWED, narrowed_written, TARGETS, Written
from explore_report_parts import artifact_of, part_of, shown
from test_report_explore import overview


# --- A run narrowed by the Run file's suite.only ----------------------------------------------


@pytest.fixture(scope="module")
def narrowed(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run, copied and run again narrowed to the models NARROWED
    names."""
    return narrowed_written(tmp_path_factory)


def fitted_in(written: Written) -> list[str]:
    """The models of NARROWED that read some Target of the run's, by their Run file names."""
    types = {artifact_of(written.inputs, f"profile:explore-{target}").data["target_type"]
             for target in TARGETS}
    return [name for name in NARROWED
            if types & set(suite_models.model_row(name).target_types)]


def names_model(words: str, name: str) -> bool:
    """Whether `words` name the model `name`, by its Run file name or its title."""
    row = suite_models.model_row(name)
    return re.search(rf"(?<![a-z_]){re.escape(name)}(?![a-z_])", words) is not None or (
        row.title in words)


def test_a_narrowed_report_passes_every_honesty_check(narrowed: Written) -> None:
    assert report_checks.problems_in_report(narrowed.report_file, is_effects=False) == []


def test_a_narrowed_report_opens_saying_how_many_models_it_fit_and_which(
        narrowed: Written) -> None:
    summary = shown(overview(narrowed.text))
    match = re.search(r"This run fit (\d+) of (\d+) models: ([^.]*)", summary)
    assert match is not None, summary[:600]
    fitted = fitted_in(narrowed)
    assert int(match.group(1)) == len(fitted), "Poisson regression fits no Target, so isn't"
    assert int(match.group(2)) > len(fitted)
    for name in fitted:
        assert names_model(match.group(3), name), name
    assert not names_model(match.group(3), "poisson")
    assert wording.banned_phrases_in(match.group(0), is_effects=False,
                                     inside_conditional=False) == []


# The Run summary's earlier lines: the copied run's first sitting, which fit every model.
EARLIER_LINES = re.compile(r'<details class="collapsed"><summary>Open the [^<]*earlier lines?, '
                           r".*?</details>", re.DOTALL)


def test_every_comparison_in_a_narrowed_report_names_only_the_models_fitted(
        narrowed: Written) -> None:
    assert EARLIER_LINES.search(narrowed.text), "the copied run's first sitting is kept"
    plain = shown(EARLIER_LINES.sub("", narrowed.text))
    fitted = set(fitted_in(narrowed)) | {"baseline"}
    for row in suite_models.MODELS:
        if row.name not in fitted:
            for set_name in ("full", "pruned"):
                assert f"{row.name} ({set_name})" not in plain, row.name
    for target in TARGETS:
        models = shown(part_of(narrowed.text, target, "models"))
        assert any(f"{name} (full)" in models for name in fitted - {"baseline"}), target


def test_a_narrowed_run_s_leads_say_how_many_models_have_segment_tables(
        narrowed: Written) -> None:
    leads_part = part_of(narrowed.text, "order_value", "leads")
    found = artifact_of(narrowed.inputs, "table:leads-order_value").data
    profile = artifact_of(narrowed.inputs, "profile:segments-order_value").data
    count = len(profile["compared_models"][""])
    assert len(found) >= 1, "the planted Lead at harbour"
    for row in found.to_dict("records"):
        assert f"the {count} models with Segment tables" in row["sentence"], row["sentence"]
        shown = html.escape(wording.shown_lead_sentence(row["sentence"]), quote=True)
        assert shown in leads_part


# --- Model cards ------------------------------------------------------------------------------


def test_a_narrowed_report_s_cards_say_suite_only_chose_their_models(narrowed: Written) -> None:
    for target in TARGETS:
        read = shown(part_of(narrowed.text, target, "cards"))
        assert "chosen by suite.only" in read, target


def test_a_column_name_with_a_backslash_is_set_as_code() -> None:
    text = report_explore_shared._with_columns_as_code(
        r"Reads back\slash and \1.", ["back\\slash", r"\1"])
    assert text == r"Reads <code>back\slash</code> and <code>\1</code>."
