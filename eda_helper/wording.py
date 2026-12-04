"""The one banned-wording list a test reads, and the fixed sentences every Report reuses.

Written by build ticket 21 (wording); until then a stub.
"""

from __future__ import annotations


def banned_phrases_in(text: str, *, is_effects: bool, inside_conditional: bool) -> list[str]:
    """Every banned phrase in `text`, given whether it is an effects run's text and whether
    it sits inside "if the drawn graph is right". The one reader of the banned list."""
    raise NotImplementedError("build ticket 21 writes banned_phrases_in")
