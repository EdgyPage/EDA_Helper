"""explore's Report of the example's full run, copied and run again narrowed by suite.only to
the models NARROWED names (`narrowed`).
"""

from __future__ import annotations

import html
import re

import pytest

import report_checks
from eda_helper import (suite_models, wording)
from explore_walks import (NARROWED, narrowed_written, TARGETS, Written, written_example)
from test_report_explore import (artifact_of, part_of, section_of, shown)


@pytest.fixture(scope="module")
def example_full(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run and its Report, at its full size and suite, as
    `test_report_explore_full.example_full` reads it."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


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
    summary = shown(section_of(narrowed.text, "summary"))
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


def test_every_comparison_in_a_narrowed_report_names_only_the_models_fitted(
        narrowed: Written) -> None:
    plain = shown(narrowed.text)
    fitted = set(fitted_in(narrowed)) | {"baseline"}
    for row in suite_models.MODELS:
        if row.name not in fitted:
            for set_name in ("full", "pruned"):
                assert f"{row.name} ({set_name})" not in plain, row.name
    for target in TARGETS:
        models = shown(part_of(narrowed.text, target, "models"))
        assert any(f"{name} (full)" in models for name in fitted - {"baseline"}), target


def test_a_narrowed_run_s_leads_are_still_found_worded_among_the_models_fit(
        narrowed: Written) -> None:
    leads_part = part_of(narrowed.text, "order_value", "leads")
    found = artifact_of(narrowed.inputs, "table:leads-order_value").data
    assert len(found) >= 1, "the planted Lead at harbour, among the models fit"
    for row in found.to_dict("records"):
        assert re.search(r"among the \d+ models fit", row["sentence"]), row["sentence"]
        assert html.escape(row["sentence"], quote=True) in leads_part


# --- Model cards ------------------------------------------------------------------------------


def test_a_narrowed_report_s_cards_say_suite_only_chose_their_models(narrowed: Written) -> None:
    for target in TARGETS:
        read = shown(part_of(narrowed.text, target, "cards"))
        assert "chosen by suite.only" in read, target
