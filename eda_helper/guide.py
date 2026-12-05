"""The Statistics guide: `guide()` prints where its page is, and `entries_of` copies the
entries a Report uses from that page into the Report's Methods appendix, so they match the
version that ran.

The page, `guide.html` beside this file, is built on dev from one Markdown file per entry by
`tools/build_guide.py`, which writes each entry as a `<section>` at its anchor, `anchor_of`.
"""

from __future__ import annotations

import re

from .paths import GUIDE_PAGE, TOOLBOX_FOLDER

# The guide's page, shipped in the Toolbox's folder.
PAGE = TOOLBOX_FOLDER / GUIDE_PAGE
# What starts every entry's anchor on the page, and in a Report: `#guide-welch-t`.
ANCHOR_PREFIX = "guide-"


def guide() -> None:
    """Print where the Statistics guide is: `guide.html` in the Toolbox's folder, one page
    that opens in a browser with no network. It explains each test, transform and model a
    Report can use, in plain words, with a worked example of each, and the ideas behind how
    a Report is written, such as why it gives every estimate with its interval."""
    print(f"The Statistics guide is {PAGE}. Open it in a browser.")


def anchor_of(name: str) -> str:
    """The anchor of the entry `name` (its Markdown file's name, such as "welch-t"), on the
    guide's page and in a Report's Methods appendix, such as "guide-welch-t"."""
    return f"{ANCHOR_PREFIX}{name}"


def entries_of(names: list[str]) -> list[str]:
    """The HTML of each entry `names` lists, by its Markdown file's name, in that order,
    copied whole from the guide's page: each a `<section>` at its anchor, with its heading,
    its facts and its parts. A name the page has no entry for is a ValueError."""
    shown = PAGE.read_text(encoding="utf-8")
    entries = []
    for name in names:
        found = re.search(rf'<section id="{re.escape(anchor_of(name))}">.*?</section>', shown,
                          re.DOTALL)
        if found is None:
            raise ValueError(f"The Statistics guide has no entry {name!r}, at "
                             f"#{anchor_of(name)}.")
        entries.append(found.group())
    return entries
