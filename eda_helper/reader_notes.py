"""Reader notes: the overlay a Report's page carries, in which a reader writes notes.

The overlay, `reader_notes.html`, is one small button until the reader opens it. Its notes stay
in the reader's browser and in the file they save, so the Report's own files never change.
A Reader note isn't the Analyst note (`notes`), which is part of the Report."""

import json
import re
from collections.abc import Mapping
from functools import lru_cache

from .page import ELEMENT_SCRIPT, json_in_script
from .paths import READER_NOTES_PAGE, TOOLBOX_FOLDER

TEMPLATE = TOOLBOX_FOLDER / READER_NOTES_PAGE
_DATA_START = '<script type="application/json" id="reader-notes-data">'
_DATA = re.compile(rf"{re.escape(_DATA_START)}(.*?)</script>", re.DOTALL)


@lru_cache(maxsize=1)
def _template() -> str:
    """The overlay's HTML, the same on every page, with the element builder its script uses."""
    html = TEMPLATE.read_text(encoding="utf-8")
    return html.replace("ELEMENT_SCRIPT", ELEMENT_SCRIPT, 1)


def page_name_of(html: str) -> str | None:
    """What the overlay of the page `html` calls the page, or None for a page with none."""
    data = _DATA.search(html)
    return None if data is None else json.loads(data[1])["page"]


def page_name_in(run_name: str, filename: str) -> str:
    """What the overlay calls a page of a run, `<run folder>/<page file>`, such as
    `run-explore-orders-1/eda.html`. A reader's notes are kept by it, so a new publication of
    the run, and a copy of one, keep the names."""
    return f"{run_name}/{filename}"


def with_overlay(html: str, *, page: str, review: Mapping[str, object] | None = None) -> str:
    """The page `html` with the overlay before its `</body>`, in place of any it has.

    `page` names the page, for a Report's page as `page_name_in` does. `review` is what a
    review made for development adds, which the overlay's script lists."""
    before, body_end, after = html.rpartition("</body>")
    if not body_end:
        raise ValueError(f"The page {page} has no </body> to put the Reader notes before.")
    before = before.partition(_DATA_START)[0]
    data = json_in_script({**(review or {}), "page": page})
    return f"{before}{_DATA_START}{data}</script>\n{_template()}{body_end}{after}"
