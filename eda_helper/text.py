"""Numbers in the text a person reads, and the colour tokens every page's CSS names.

`number_text` is the one function for writing a number a person reads: a page's tables and
graphs, a Report's claims, a statistics module's sentences. `COLOURS` is the one place a
colour is written, and `tokens_css` the CSS that names each colour as `var(--name)`. The
page module re-exports all of this, so pages and statistics modules share it without the
statistics importing pages.
"""

from __future__ import annotations

import math
from decimal import Decimal

# Every colour a page uses, by its name: the one place a colour is written. The CSS names each
# as var(--name). Two names may hold the same colour, each for its own job.
COLOURS: dict[str, str] = {
    # Text: the only colours text takes, none of them a series or scale colour.
    "text": "#1a1a1a",
    "text-muted": "#595959",  # quieter text: a caption, a note
    "text-link": "#1d4e89",
    "text-on-dark": "#ffffff",  # text on a dark fill, such as a scale's darker steps
    # The page
    "page": "#f7f7f7",  # the page's background
    "surface": "#ffffff",  # behind a figure, a table, a collapsed section, a preview
    "rule": "#d9d9d9",  # a border, the header's line
    "rule-faint": "#ececec",  # a table's lines, a figure's border
    "code-fill": "#f0f0f0",  # behind a block of code
    "focus": "#1a1a1a",  # the ring round what the keyboard is on
    "shadow": "#c4c4c4",  # under a preview
    "chip-fill": "#e3ebf5",  # behind a Citation chip under the mouse or the keyboard
    # A claim's badge, a greyed claim, and a Proposal's edge (each also says so in words)
    "primary-fill": "#dbe8f6",
    "exploratory-fill": "#ececec",
    "greyed-fill": "#f2f2f2",
    "proposal-edge": "#8a8a8a",
    "open-edge": "#1a1a1a",  # an open Proposal, waiting for its Decision
    # A graph's frame and its plain marks
    "grid": "#e6e6e6",
    "axis": "#9e9e9e",
    "reference": "#595959",  # a zero line, a no-effect line, a control chart's centre line
    "limit": "#7a7a7a",  # a control chart's limits, drawn dashed
    "band": "#cfe3f3",  # a quantile band or an interval's area
    "flagged": "#d55e00",  # a point a rule flags, also drawn in its own shape
    # Categories: the Okabe–Ito set, told apart with colour blindness, in the order a graph
    # takes them. Past eight, a graph labels each mark directly.
    "series-1": "#0072b2",  # blue
    "series-2": "#e69f00",  # orange
    "series-3": "#009e73",  # bluish green
    "series-4": "#cc79a7",  # reddish purple
    "series-5": "#56b4e9",  # sky blue
    "series-6": "#d55e00",  # vermillion
    "series-7": "#f0e442",  # yellow
    "series-8": "#000000",  # black
    # Scales: viridis in seven steps, dark to light, its lightness rising evenly. Text on
    # steps 1 to 3 takes text-on-dark.
    "scale-1": "#440154",
    "scale-2": "#443a83",
    "scale-3": "#31688e",
    "scale-4": "#21908c",
    "scale-5": "#35b779",
    "scale-6": "#8fd744",
    "scale-7": "#fde725",
    # The Causal graph: a Node and the edges between them
    "node-fill": "#eef4fa",
    "node-edge": "#4d4d4d",
    "edge": "#7a7a7a",
    "edge-lit": "#1a1a1a",  # an edge on the path the person picked
}

# The minus sign written before a negative number: a true minus, not a hyphen.
MINUS = "\u2212"
TINY_NUMBER = 0.001


def tokens_css() -> str:
    """The CSS that defines each colour token, as var(--name) names it."""
    return ":root{" + ";".join(f"--{name}:{value}" for name, value in COLOURS.items()) + "}"


def number_text(value: float, *, pastable: bool = False, decimals: int | None = None) -> str:
    """Write a number for a person.

    Prose groups thousands, uses a true minus and describes tiny nonzero magnitudes.
    `pastable` writes a decimal literal with a plain minus and no thousands separators.
    By default use four significant figures below 1,000 and whole numbers above.
    Give `decimals` when a measure and its limits need a shared precision.
    """
    if math.isnan(value):
        return "no value"
    if math.isinf(value):
        return "endless"
    if not pastable and 0 < abs(value) < TINY_NUMBER:
        return "below 0.001" if value > 0 else f"above {MINUS}0.001"
    if decimals is not None:
        if round(value, decimals) == 0:
            value = 0.0
        text = f"{value:,.{decimals}f}"
    elif abs(value) >= 1000 or value == round(value):
        text = f"{round(value):,}"
    else:
        text = f"{value:.4g}"
        if text in ("1000", "-1000"):
            text = f"{round(value):,}"
    if pastable:
        if "e" in text:
            return format(Decimal(text), "f")
        return text.replace(",", "")
    return text.replace("-", MINUS)


def signed_number_text(value: float) -> str:
    """A number whose sign matters, such as a gain, as `number_text` writes it, but one nearer 0
    than it writes with its own digits: "above −0.001" of a gain of
    −0.0003 reads as a gain."""
    if 0 < abs(value) < TINY_NUMBER:
        return number_text(value, pastable=True).replace("-", MINUS)
    return number_text(value)


def texts_at_one_precision(first: float, *rest: float) -> list[str]:
    """The texts of numbers one sentence holds, at one precision: `first` as `number_text`
    writes it, each of `rest` to as many decimal places, so an estimate and its interval
    read alike. Where `first` isn't written as plain digits (a word or an exponent), each
    is written as `number_text` writes it."""
    shown = number_text(first)
    if not _plain_digits(shown):
        return [shown, *(number_text(value) for value in rest)]
    places = shown.partition(".")[2]
    return [shown, *(number_text(value, decimals=len(places)) for value in rest)]


def _plain_digits(shown: str) -> bool:
    """Whether a number's text is digits alone, with thousands commas, a sign and a decimal
    point: so its decimal places can be counted."""
    whole, _, places = shown.partition(".")
    return whole.replace(",", "").lstrip(MINUS).isdigit() and (not places or places.isdigit())


def p_value_text(value: float, *, label: bool = True) -> str:
    """Write a p-value to three decimal places and show the cutoff below 0.001."""
    if not math.isfinite(value):
        return number_text(value)
    if value < 0.001:
        return "p < 0.001" if label else "< 0.001"
    shown = number_text(value, decimals=3)
    return f"p = {shown}" if label else shown


def percent_text(proportion: float, *, round_down: bool = False,
                 whole_bare: bool = False) -> str:
    """Write a proportion with one decimal percentage place.

    Use `round_down` where the displayed share must stay at or below the given value, and
    `whole_bare` to write a whole percent with no ".0" ("95%", but "99.9%").
    """
    if not math.isfinite(proportion):
        return number_text(proportion)
    if round_down:
        proportion = math.floor(math.nextafter(proportion * 1000, math.inf)) / 1000
    text = f"{100 * proportion:.1f}%".replace("-", MINUS)
    return text.replace(".0%", "%") if whole_bare else text


def duration_text(value: float, unit: str | None = "second") -> str:
    """Write a duration in its given singular unit, with one decimal place under ten.

    Use `unit=None` where the heading or adjacent value already names the unit.
    """
    if not math.isfinite(value):
        return number_text(value)
    shown = round(value, 1) if abs(value) < 10 else round(value)
    if unit is None:
        return number_text(shown)
    units = unit if abs(shown) == 1 else f"{unit}s"
    return f"{number_text(shown)} {units}"
