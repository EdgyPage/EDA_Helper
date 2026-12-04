"""The page module: every page the Toolbox writes (the Report, the Dashboard, the
Statistics guide, the Study overview) is built from its colour table, base CSS, page
shell, shared parts, Citation chip, and its two escapes. Nothing a page loads comes from
outside its own file.

Written by build ticket 08 (the page module); until then a stub.
"""

from __future__ import annotations


def escaped_text(text: str) -> str:
    """`text`, from the person's data or Run file, escaped to show as text in a page. The
    one function that escapes page text."""
    raise NotImplementedError("build ticket 08 writes escaped_text")


def json_in_script(value: object) -> str:
    """`value`, any JSON value, written as JSON that is safe inside a page's `<script>`.
    The one function that escapes JSON in a script."""
    raise NotImplementedError("build ticket 08 writes json_in_script")
