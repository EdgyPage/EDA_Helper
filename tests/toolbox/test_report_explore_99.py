"""explore's Report of the small example's run, run again from its models step at the
confidence level 0.99 (`example_at_99`), its bootstraps drawn `RESAMPLES` times.
"""

from __future__ import annotations

import re

import pytest

import report_checks
from test_report import claim_blocks_of
from explore_walks import (Written, written_at_99)
from test_report_explore import _tested_predictor_claims
from explore_report_parts import shown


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
    """The small example's explore run at the confidence level 0.99, its bootstraps drawn
    `RESAMPLES` times."""
    return written_at_99(tmp_path_factory)


@pytest.mark.slow
def test_a_run_at_99_writes_its_level_and_never_95(example_at_99: Written) -> None:
    plain = shown(example_at_99.text)
    assert ("Every interval here is a 99% interval. Hypothesis tests are judged at 1%."
            in plain)
    # The Methods appendix's guide entries keep their worked examples' own "95%".
    # A figure such as 51.95% is no level.
    assert not re.search(r"(?<![\d.])95%",
                         report_checks.text_outside_methods_of(example_at_99.text))
    assert "99% interval" in plain
