"""The one way the Toolbox refuses, `eda_helper/refusals.py`: `refuse(message)` stops with the
message, as a `Refused` the caller can tell from a bug in the Toolbox."""

from __future__ import annotations

import pytest

from eda_helper import refusals


def test_a_refusal_stops_with_its_message_word_for_word() -> None:
    message = "orders.txt isn't a CSV file or a zip of CSV files, so it can't be read."
    with pytest.raises(refusals.Refused) as refused:
        refusals.refuse(message)
    assert str(refused.value) == message


def test_a_refusal_is_not_one_of_python_s_own_errors() -> None:
    # A caller catching ValueError or TypeError for a bug never swallows a refusal.
    assert issubclass(refusals.Refused, Exception)
    for builtin in (ValueError, TypeError, KeyError, RuntimeError, OSError):
        assert not issubclass(refusals.Refused, builtin)
