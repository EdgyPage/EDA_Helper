"""Numbers in text and the colour tokens, `eda_helper/text.py`: how every number a person reads
is written, and the colour table every page's CSS names. The page module re-exports both, so a
page and a statistics module write a number the same way."""

from __future__ import annotations

import re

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
