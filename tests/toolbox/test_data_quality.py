"""Data quality rules and duplicates, `eda_helper/data_quality.py`: a rule from the Run file's
`quality_rules`, read by a small fixed grammar (a column name or a number on each side of `<`,
`<=`, `>`, `>=`, `==` or `!=`, a chain such as `0 <= discount <= 1`, joined by `and`) and
never run as Python, checked on every row as whole-column operations; and the exact duplicate
rows and repeated Unit keys a dataset holds. Every test makes its own synthetic columns.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import functools
import inspect
import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import data_quality
from eda_helper.refusals import Refused

OPERATORS = ("<", "<=", ">", ">=", "==", "!=")


def failing(rule: str, columns: dict[str, pd.Series]) -> list[bool]:
    """Whether each row fails `rule`, read and checked as a run checks it."""
    failures = data_quality.rule_failures([data_quality.read_rule(rule)], columns)
    return np.asarray(failures.rows, dtype=bool).tolist()


def discounts() -> dict[str, pd.Series]:
    """A fraction with a gap, one value below 0 and one above 1."""
    return {"discount": pd.Series([0.0, 0.5, 1.0, -0.1, 1.2, np.nan])}


def stays() -> dict[str, pd.Series]:
    """Each stay's start and end dates, one ending before it starts, one with no end."""
    return {"start_date": pd.to_datetime(pd.Series(["2025-01-01", "2025-02-01", "2025-03-01",
                                                    "2025-04-01"])),
            "end_date": pd.to_datetime(pd.Series(["2025-01-05", "2025-01-20", None,
                                                  "2025-04-01"]))}


# --- The grammar reads every form it allows ---------------------------------------------------


def test_a_rule_comparing_two_date_columns_fails_the_rows_that_break_it() -> None:
    assert failing("end_date >= start_date", stays()) == [False, True, False, False]


def test_a_chain_fails_a_value_outside_either_bound() -> None:
    assert failing("0 <= discount <= 1", discounts()) == [False, False, False, True, True,
                                                          False]


def test_a_rule_reads_the_same_without_spaces() -> None:
    assert failing("0<=discount<=1", discounts()) == failing("0 <= discount <= 1", discounts())


@pytest.mark.parametrize(("rule", "expected"), [
    ("discount < 1", [False, False, True, False, True, False]),
    ("discount <= 1", [False, False, False, False, True, False]),
    ("discount > 0", [True, False, False, True, False, False]),
    ("discount >= 0", [False, False, False, True, False, False]),
    ("discount == 0.5", [True, False, True, True, True, False]),
    ("discount != 0.5", [False, True, False, False, False, False]),
    ("1 >= discount", [False, False, False, False, True, False]),
    ("discount > -0.5", [False, False, False, False, False, False]),
])
def test_each_comparison_reads_a_column_or_a_number_on_either_side(
        rule: str, expected: list[bool]) -> None:
    assert failing(rule, discounts()) == expected


def test_rules_joined_by_and_fail_a_row_that_breaks_any_of_them() -> None:
    columns = {"low": pd.Series([1, 1, 5, 1]), "high": pd.Series([2, 0, 6, 2]),
               "units": pd.Series([3, 3, 3, 1000])}
    assert failing("low <= high and units < 100", columns) == [False, True, False, True]


def test_a_row_missing_a_value_the_rule_reads_does_not_fail_it() -> None:
    columns = {"low": pd.Series([1.0, np.nan, 3.0]), "high": pd.Series([np.nan, 0.0, 2.0])}
    assert failing("low <= high", columns) == [False, False, True]


def test_a_rule_names_the_columns_it_reads_in_order_once_each() -> None:
    rule = data_quality.read_rule("0 <= discount <= 1 and end_date >= start_date and "
                                  "discount != 0.5")
    assert list(rule.columns) == ["discount", "end_date", "start_date"]


def test_each_rule_counts_its_own_failing_rows_and_the_rows_failing_any_are_marked() -> None:
    columns = discounts() | {"units": pd.Series([1, 2, 3, 4, 500, 6])}
    rules = [data_quality.read_rule(text)
             for text in ("0 <= discount <= 1", "units < 100", "discount != 0.5")]
    failures = data_quality.rule_failures(rules, columns)
    assert list(failures.counts) == [2, 1, 1]
    assert np.asarray(failures.rows, dtype=bool).tolist() == [False, True, False, True, True,
                                                              False]


# --- The grammar refuses anything else, naming the rule and what it allows --------------------


REFUSED_RULES = [
    "discount",
    "discount >",
    "> 1",
    "discount = 1",
    "discount => 1",
    "1 < 2",
    "discount > 1 or discount < 0",
    "discount > 1 and",
    "and discount > 1",
    "not discount > 1",
    "discount + 1 > 2",
    "discount.real > 1",
    "discount.__class__ > 1",
    "abs(discount) > 1",
    "__import__('os').system('echo hi') > 1",
    "discount > 'text'",
    "discount[0] > 1",
    "discount > 1; discount < 2",
    "",
]


@pytest.mark.parametrize("rule", REFUSED_RULES)
def test_a_rule_outside_the_grammar_is_refused_naming_it_and_what_is_allowed(
        rule: str) -> None:
    with pytest.raises(Refused) as refused:
        data_quality.read_rule(rule)
    message = str(refused.value)
    assert f'"{rule}"' in message
    for operator in OPERATORS:
        assert operator in message
    assert re.search(r"\band\b", message)
    assert "0 <= discount <= 1" in message or "end_date >= start_date" in message


def test_no_rule_reaches_eval_or_exec() -> None:
    reached = []

    def never(*args: object, **kwargs: object) -> object:
        reached.append(args)
        raise AssertionError("a rule reached code that runs text as Python")

    rows = None
    refused = False
    # Patched only while the rules are read and checked, so whatever fails is reported with
    # Python's own eval and exec back in place.
    with pytest.MonkeyPatch.context() as patch:
        for name in ("eval", "exec"):
            patch.setattr(builtins, name, never)
        patch.setattr(pd, "eval", never)
        patch.setattr(pd.DataFrame, "eval", never)
        patch.setattr(pd.DataFrame, "query", never)
        with contextlib.suppress(Exception):
            rows = failing("0 <= discount <= 1 and discount != 0.5", discounts())
        try:
            data_quality.read_rule("__import__('os').system('echo hi') > 1")
        except Refused:
            refused = True
        except Exception:
            pass
    assert reached == []
    assert rows == [False, True, False, True, True, False]
    assert refused


def test_the_module_holds_no_call_that_runs_text_or_reads_an_attribute_by_name() -> None:
    tree = ast.parse(inspect.getsource(data_quality))
    called = {node.func.id for node in ast.walk(tree)
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert called.isdisjoint({"eval", "exec", "compile", "getattr", "__import__"})
    attributes = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert attributes.isdisjoint({"eval", "query", "literal_eval"})


# --- Duplicates and repeated Unit keys --------------------------------------------------------


def test_each_row_repeating_an_earlier_row_in_every_column_is_a_duplicate() -> None:
    columns = {"order_id": pd.Series(["A", "B", "A", "A", "C", "C"]),
               "units": pd.Series([1.0, 2.0, 1.0, 1.0, np.nan, np.nan]),
               "site": pd.Series(["n", "s", "n", "e", "s", "s"])}
    duplicates = np.asarray(data_quality.duplicate_rows(columns), dtype=bool)
    # Row 3 differs in its site; rows 4 and 5 match, a missing value matching a missing one.
    assert duplicates.tolist() == [False, False, True, False, False, True]


def test_each_row_whose_unit_key_an_earlier_row_holds_is_a_repeat() -> None:
    keys = pd.Series(["A", "B", "A", None, None, "B", "A"])
    repeats = np.asarray(data_quality.repeated_keys(keys), dtype=bool)
    # A missing key names no Unit, so it repeats none.
    assert repeats.tolist() == [False, False, True, False, False, True, True]


def test_the_rows_prepare_may_leave_out_are_found_once_and_left_out_as_asked() -> None:
    columns = {"order_id": pd.Series(["A", "A", "A", "B", None, None]),
               "units": pd.Series([1.0, 1.0, 2.0, -3.0, 5.0, 6.0]),
               "site": pd.Series(["n", "n", "n", "s", "e", "w"])}
    faulty = data_quality.faulty_rows_of(columns, [data_quality.read_rule("units >= 0")],
                                         ["order_id", "units"])
    # Row 1 copies row 0, so it isn't a repeat of its key too, and no units repeat.
    assert {name: np.flatnonzero(rows).tolist() for name, rows in faulty.repeats.items()} == {
        "order_id": [2]}
    for asked, left_out in (((False, []), [3]), ((True, []), [1, 3]),
                            ((False, ["order_id", "units"]), [2, 3]),
                            ((True, ["order_id"]), [1, 2, 3])):
        found = faulty.left_out(copies=asked[0], repeated=asked[1])
        assert np.flatnonzero(found).tolist() == left_out


# --- Scaling: whole-column operations, and memory flat as the rules double --------------------


def many_rules(count: int) -> list[data_quality.QualityRule]:
    """`count` different rules over three number columns and two date columns."""
    forms = ("{i} <= a <= {top}", "a < b", "b != {i}", "end >= start and c > -{i}",
             "c <= {top}")
    return [data_quality.read_rule(forms[i % len(forms)].format(i=i, top=1_000 + i))
            for i in range(count)]


def rule_columns(rows: int) -> dict[str, pd.Series]:
    """Three number columns with gaps and two date columns, `rows` of each, seeded."""
    rng = np.random.default_rng(11)
    a = rng.normal(500, 300, rows)
    a[rng.random(rows) < 0.05] = np.nan
    start = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 700, rows), unit="D")
    return {"a": pd.Series(a), "b": pd.Series(rng.normal(600, 300, rows)),
            "c": pd.Series(rng.integers(-50, 1_200, rows).astype(float)),
            "start": pd.Series(start),
            "end": pd.Series(start + pd.to_timedelta(rng.integers(-3, 30, rows), unit="D"))}


def checking_job_at(rules_at: Callable[[int], list[data_quality.QualityRule]],
                    columns_at: Callable[[int], dict[str, pd.Series]]
                    ) -> Callable[[int], Callable[[], object]]:
    """The scaling check's job maker: checking the rules `rules_at` gives at a size on the
    columns `columns_at` gives, both made before the job is timed."""

    def job_at(size: int) -> Callable[[], object]:
        return functools.partial(data_quality.rule_failures, rules_at(size), columns_at(size))

    return job_at


@pytest.mark.scaling
@pytest.mark.slow
def test_checking_rules_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows() -> None:
    scaling.check_time_scales(
        checking_job_at(lambda rows: many_rules(10), rule_columns), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_checking_rules_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rules(
) -> None:
    columns = rule_columns(scaling.ROWS[0])
    scaling.check_time_scales(checking_job_at(many_rules, lambda count: columns), (10, 20))


@pytest.mark.scaling
@pytest.mark.slow
def test_checking_rules_holds_its_memory_flat_as_the_rules_double() -> None:
    columns = rule_columns(scaling.ROWS[0])
    scaling.check_peak_flat(checking_job_at(many_rules, lambda count: columns), (10, 20))


@pytest.mark.scaling
@pytest.mark.slow
def test_finding_duplicates_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows(
) -> None:
    def job_at(rows: int) -> Callable[[], object]:
        columns = rule_columns(rows)
        columns["key"] = pd.Series([f"ORD-{number:07d}" for number in range(rows)])
        return functools.partial(data_quality.duplicate_rows, columns)

    scaling.check_time_scales(job_at, scaling.ROWS)
