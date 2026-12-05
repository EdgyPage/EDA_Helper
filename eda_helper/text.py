"""Numbers in the text a person reads, and the colour tokens every page's CSS names.

`number_text` is the one function for writing a number a person reads: a page's tables and
graphs, a Report's claims, a statistics module's sentences. `COLOURS` is the one place a
colour is written, and `tokens_css` the CSS that names each colour as `var(--name)`. The
page module re-exports all of this, so pages and statistics modules share it without the
statistics importing pages.
"""

from __future__ import annotations

import math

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


def tokens_css() -> str:
    """The CSS that defines each colour token, as var(--name) names it."""
    return ":root{" + ";".join(f"--{name}:{value}" for name, value in COLOURS.items()) + "}"


def number_text(value: float) -> str:
    """`value` as a page's tables write it, the format of every number a Report shows: a
    whole number with commas (12,345), one of 1,000 or more rounded to a whole number with
    commas, any other to four significant figures (0.2500 is 0.25), a negative with a true
    minus sign (U+2212), "no value" for NaN and "endless" for infinity. It is the one
    function for writing a number a person reads: the graphs' labels and tooltips, the
    Report's claims and its Test ledger call it too. The Data packet's files keep every
    digit."""
    if math.isnan(value):
        return "no value"
    if math.isinf(value):
        return "endless"
    if value == round(value) and abs(value) < 1e15:
        text = f"{round(value):,}"
    elif abs(value) >= 1000:
        text = f"{value:,.0f}"
    else:
        text = f"{value:.4g}"
    return text.replace("-", MINUS)
