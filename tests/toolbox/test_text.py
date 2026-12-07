"""Numbers in text and the colour tokens, `eda_helper/text.py`: how every number a person reads
is written, and the colour table every page's CSS names. The page module re-exports both, so a
page and a statistics module write a number the same way."""

from __future__ import annotations

import re

import pytest

from eda_helper import page, text

OKABE_ITO = {"#000000", "#e69f00", "#56b4e9", "#009e73", "#f0e442", "#0072b2", "#d55e00",
             "#cc79a7"}
# R's viridis(7), dark to light.
VIRIDIS_7 = ["#440154", "#443a83", "#31688e", "#21908c", "#35b779", "#8fd744", "#fde725"]


def test_a_number_is_written_as_every_report_number_is() -> None:
    # Four significant figures, thousands with commas, and a true minus (U+2212), as the
    # graphs' labels, the claims and the Test ledger write them.
    assert text.number_text(12_345) == "12,345"
    assert text.number_text(12_345.678) == "12,346"
    assert text.number_text(-0.0123456) == "−0.01235"
    assert text.number_text(3.14159) == "3.142"
    assert text.number_text(float("nan")) == "no value"
    assert text.number_text(float("-inf")) == "endless"
    assert text.MINUS == "−"


@pytest.mark.parametrize(("value", "shown"), [
    (1.11e-15, "below 0.001"),
    (-1.11e-15, "above \u22120.001"),
    (0, "0"),
    (0.001, "0.001"),
    (-0.001, "\u22120.001"),
])
def test_prose_states_the_magnitude_of_tiny_numbers(value: float, shown: str) -> None:
    assert text.number_text(value) == shown


@pytest.mark.parametrize(("value", "shown"), [
    (999.96, "1,000"),
    (-999.96, "\u22121,000"),
])
def test_prose_groups_numbers_that_round_to_a_thousand(value: float, shown: str) -> None:
    assert text.number_text(value) == shown


@pytest.mark.parametrize(("value", "shown"), [
    (-0.25, "-0.25"),
    (-12_345, "-12345"),
    (-1.11e-15, "-0.00000000000000111"),
])
def test_copyable_numbers_read_as_numeric_literals(value: float, shown: str) -> None:
    assert text.number_text(value, pastable=True) == shown


@pytest.mark.parametrize(("value", "shown"), [
    (0.35, "p = 0.350"),
    (0.001, "p = 0.001"),
    (0.000999, "p < 0.001"),
])
def test_p_values_keep_three_decimals_and_state_the_cutoff(value: float, shown: str) -> None:
    assert text.p_value_text(value) == shown


@pytest.mark.parametrize(("proportion", "shown"), [
    (0.17, "17.0%"),
    (0.1756, "17.6%"),
])
def test_percentages_keep_one_decimal(proportion: float, shown: str) -> None:
    assert text.percent_text(proportion) == shown


@pytest.mark.parametrize(("value", "unit", "shown"), [
    (1, "second", "1 second"),
    (2.001, "year", "2 years"),
    (1.49, "year", "1.5 years"),
    (12.6, "minute", "13 minutes"),
])
def test_durations_use_only_the_precision_needed(value: float, unit: str, shown: str) -> None:
    assert text.duration_text(value, unit) == shown


def test_page_re_exports_the_public_numeric_formatters() -> None:
    assert page.p_value_text is text.p_value_text
    assert page.percent_text is text.percent_text
    assert page.duration_text is text.duration_text


def test_every_colour_is_a_hex_value_written_once_in_the_table() -> None:
    for name, value in text.COLOURS.items():
        assert re.fullmatch(r"[a-z0-9-]+", name), name
        assert re.fullmatch(r"#[0-9a-f]{6}", value), f"{name}: {value}"
    tokens = text.tokens_css()
    assert tokens.startswith(":root{")
    for name, value in text.COLOURS.items():
        assert f"--{name}:{value}" in tokens


def test_categories_take_the_okabe_ito_set_and_scales_viridis_from_dark_to_light() -> None:
    series = [value for name, value in text.COLOURS.items() if name.startswith("series-")]
    assert set(series) == OKABE_ITO
    assert len(series) == 8
    scale = [value for name, value in text.COLOURS.items() if name.startswith("scale-")]
    assert scale == VIRIDIS_7


def test_no_text_colour_shares_a_series_or_scale_colour_s_value() -> None:
    series_and_scale_colours = set()
    for name, value in text.COLOURS.items():
        if name.startswith(("series-", "scale-")):
            series_and_scale_colours.add(value)
    for name, value in text.COLOURS.items():
        if name.startswith("text"):
            assert value not in series_and_scale_colours, name


def test_the_page_module_writes_numbers_and_tokens_with_the_same_functions() -> None:
    assert page.number_text is text.number_text
    assert page.tokens_css is text.tokens_css
    assert page.MINUS is text.MINUS
    assert page.COLOURS is text.COLOURS
