"""The one way the Toolbox refuses: `refuse(message)`.

A refusal stops whatever was asked, before anything is written, and says in plain words what
was wrong and what to do instead. Every refusal in the Toolbox goes through `refuse`, so each
one stops the same way, as a `Refused`, which a caller can tell apart from a bug in the
Toolbox (a bug raises one of Python's own errors).
"""

from __future__ import annotations

from typing import NoReturn


class Refused(Exception):
    """The Toolbox refused what was asked. The message says why, and what to do instead."""


def refuse(message: str) -> NoReturn:
    """Stop with `message`, a plain sentence or two that says what was wrong and what to do
    instead, such as "orders.txt isn't a CSV file or a zip of CSV files, so it can't be read."
    """
    raise Refused(message)
