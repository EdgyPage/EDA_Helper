"""explore's Report of the example's run at the confidence level 0.99 (`example_at_99`), its
bootstraps drawn `RESAMPLES` times.
"""

from __future__ import annotations

import re

import pytest

import report_checks
import eda_helper as eh
from eda_helper import intervals
from eda_helper.records import (StepInputs)
from test_report import claim_blocks_of
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           HYPOTHESIS, inputs_kept, new_explore_run, prepared_example,
                           printed_by, RESAMPLES, SUITE_ADD, TARGETS, UNITS, Written)
from test_report_explore import (_tested_predictor_claims, shown)


# --- The Test ledger, numbers and escaping ----------------------------------------------------


@pytest.mark.slow
def test_a_claim_finishes_its_interval_and_n_with_the_ledgers_p_value(
        example_at_99: Written) -> None:
    root = report_checks.tree_of(example_at_99.text)
    tested = _tested_predictor_claims(example_at_99)
    tiny = [(claim, entry) for claim, entry in tested
            if entry.p_value is not None and entry.p_value < 0.001
            and claim.interval is not None
            and claim.effect_in_units is not None and claim.units == "dollars"
            and claim.interval[0] != float("-inf") and claim.interval[1] != float("inf")]
    assert tiny
    claim, _ = tiny[0]
    blocks = claim_blocks_of(root, claim.text)
    assert blocks
    for block in blocks:
        sentence = report_checks.text_of(block)
        assert re.search(r"\(99(?:\.0)?% interval [^;]*, n = [\d,]+; p < 0\.001", sentence)


# --- The run's confidence level ---------------------------------------------------------------


@pytest.fixture(scope="module")
def example_at_99(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run at the confidence level 0.99, its bootstraps drawn
    `RESAMPLES` times."""
    folder = prepared_example(tmp_path_factory,
                              tmp_path_factory.mktemp("example-99") / "study")
    slug = "first-look-explore"
    first = new_explore_run(folder, TARGETS, slug=slug, hypotheses=[HYPOTHESIS],
                            grouping=["site"], suite_add=SUITE_ADD, units=UNITS)

    def set_the_level(content: dict[str, object]) -> None:
        content["objective"]["confidence"] = 0.99

    edit_run_file(first._folder, set_the_level)
    opened = []
    printed_by(lambda: opened.append(eh.open_study(folder).open_run(slug)))
    kept: list[StepInputs] = []
    with (inputs_kept(kept), fewer_resamples(), pytest.MonkeyPatch.context() as patch):
        patch.setattr(intervals, "MORE_RESAMPLES", RESAMPLES)
        go_to_the_end(opened[0], decide_warned)
    report_file = opened[0]._folder / "report.html"
    return Written(report_file=report_file, text=report_file.read_text(encoding="utf-8"),
                   inputs=kept[-1])


@pytest.mark.slow
def test_a_run_at_99_writes_its_level_and_never_95(example_at_99: Written) -> None:
    plain = shown(example_at_99.text)
    assert ("Every interval here is a 99.0% interval. Hypothesis tests are judged at 1.0%."
            in plain)
    # The Methods appendix's guide entries keep their worked examples' own "95%".
    assert "95.0%" not in report_checks.text_outside_methods_of(example_at_99.text)
    assert "99.0% CI" in plain and "99.0% interval" in plain
