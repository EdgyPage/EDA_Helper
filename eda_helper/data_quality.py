"""Rules a person writes about their data's values, such as an end date on or after its start
date, checked on every row; and the duplicate rows and repeated Unit keys a dataset holds.

A rule is read by a small fixed grammar, never run as Python: a column name or a number on
each side of `<`, `<=`, `>`, `>=`, `==` or `!=`, a chain such as `0 <= discount <= 1`, and
comparisons joined by `and`. `read_rule` reads one, refusing anything else; `rule_failures`
checks rules on every row, each comparison one whole-column operation. A comparison with a
missing value on either side holds for that row: a missing value is counted on its column's
card, not by a rule.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from operator import eq, ge, gt, le, lt, ne
from typing import NoReturn

import numpy as np
import pandas as pd

from .refusals import refuse
from .suite_transforms import is_number_dtype
from .wording import joined_as_list

# What a rule may hold, as every refusal of one says.
GRAMMAR = ('A rule compares a column with a number or with another column by <, <=, >, >=, == '
           'or !=, such as "end_date >= start_date"; chains comparisons, such as '
           '"0 <= discount <= 1"; and joins comparisons with "and", such as '
           '"items > 0 and 0 <= discount <= 1". A column is written as the data names it, in '
           "letters, digits and _, and a number in digits, such as 3, -2 or 0.5.")

# Each comparison a rule may make, by its operator.
COMPARED_BY = {
    "<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}

# What every refusal of a rule asks the person to do.
CHANGE_THE_RULE = "Change the rule in quality_rules in the Run file, and call run.go() again."

# The word that joins comparisons.
JOINING = "and"

# One piece of a rule, after any spaces: an operator, a number or a word (a column, or "and").
# The operators of two characters come first, so "<=" isn't read as "<" and "=".
_PIECE = re.compile(r"\s*(?:(?P<operator><=|>=|==|!=|<|>)"
                    r"|(?P<number>[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+))"
                    r"|(?P<word>[^\W0-9]\w*))")


@dataclass(frozen=True, kw_only=True)
class Comparison:
    """One comparison of a rule: a column's name or a number on each side of its operator."""

    left: str | float
    operator: str
    right: str | float


@dataclass(frozen=True, kw_only=True)
class QualityRule:
    """A data quality rule as read: its `text`, as the Run file writes it, and its
    comparisons, each of which a row must meet."""

    text: str
    comparisons: tuple[Comparison, ...]

    @property
    def columns(self) -> tuple[str, ...]:
        """The columns the rule reads, in the order it names them, each once."""
        names = []
        for comparison in self.comparisons:
            names += [side for side in (comparison.left, comparison.right)
                      if isinstance(side, str)]
        return tuple(dict.fromkeys(names))


@dataclass(frozen=True, kw_only=True)
class RuleFailures:
    """What checking rules found: `counts`, each rule's failing rows, in the rules' order;
    and `rows`, whether each row fails any of them."""

    counts: list[int]
    rows: np.ndarray


def read_rule(text: str) -> QualityRule:
    """The data quality rule `text`, read by the grammar `GRAMMAR` describes; refused, naming
    the rule and what a rule may hold, when it is anything else."""
    pieces = _pieces_of(text)
    comparisons: list[Comparison] = []
    clause: list[tuple[str, str]] = []
    for piece in [*pieces, ("word", JOINING)]:
        if piece != ("word", JOINING):
            clause.append(piece)
            continue
        if len(clause) == 0:
            _refuse_rule(text, f'"{JOINING}" stands only between two comparisons')
        comparisons += _comparisons_of(text, clause)
        clause = []
    return QualityRule(text=text, comparisons=tuple(comparisons))


def rule_failures(rules: Sequence[QualityRule], columns: Mapping[str, pd.Series]
                  ) -> RuleFailures:
    """Which rows fail each of `rules`, checked on `columns`, the data's columns by name, each
    comparison one operation over whole columns. A row fails a rule where it fails any of
    its comparisons; a comparison with a missing value on either side holds. Refused, naming
    the rule, where it reads a column `columns` lacks, one that isn't a number or a date, or
    compares a date with a number."""
    rows = len(next(iter(columns.values())))
    failing = np.zeros(rows, dtype=bool)
    counts = []
    for rule in rules:
        fails = np.zeros(rows, dtype=bool)
        for comparison in rule.comparisons:
            fails |= _failing(rule, comparison, columns)
        counts.append(int(fails.sum()))
        failing |= fails
    return RuleFailures(counts=counts, rows=failing)


@dataclass(frozen=True, kw_only=True)
class FaultyRows:
    """The rows of a dataset that prepare may leave out: those that fail a rule (`failures`),
    those that repeat an earlier row in every column (`copies`), and by each Unit key that
    repeats, those that hold a key an earlier row holds, no copy among them (`repeats`)."""

    failures: RuleFailures
    copies: np.ndarray
    repeats: dict[str, np.ndarray]

    def left_out(self, *, copies: bool, repeated: Sequence[str]) -> np.ndarray:
        """Which rows to leave out: those that fail a rule; where `copies`, those that repeat an
        earlier row; and those that repeat one of the keys `repeated`."""
        is_left_out = self.failures.rows
        if copies:
            is_left_out = is_left_out | self.copies
        for column in repeated:
            if column in self.repeats:
                is_left_out = is_left_out | self.repeats[column]
        return is_left_out


def faulty_rows_of(columns: Mapping[str, pd.Series], rules: Sequence[QualityRule],
                   unit_keys: Sequence[str]) -> FaultyRows:
    """The rows of `columns`, all the columns of a dataset, that fail one of `rules`, repeat
    another row, or repeat one of `unit_keys`."""
    copies = duplicate_rows(columns)
    repeats = {}
    for column in unit_keys:
        is_repeat = np.zeros(len(copies), dtype=bool)
        is_repeat[~copies] = repeated_keys(columns[column][~copies])
        if is_repeat.any():
            repeats[column] = is_repeat
    return FaultyRows(failures=rule_failures(rules, columns), copies=copies, repeats=repeats)


def duplicate_groups(columns: Mapping[str, pd.Series]) -> np.ndarray:
    """Each row's group of exact duplicate rows, as a whole number a row shares with every row
    equal to it in each of `columns`, a missing value matching a missing one. Read one column
    at a time, each as integer codes folded into one code per row, so it holds a few integers
    a row whatever the columns."""
    combined = np.zeros(len(next(iter(columns.values()))), dtype=np.int64)
    for series in columns.values():
        codes, levels = pd.factorize(series, use_na_sentinel=True)
        # A missing value is code -1, so each code is moved up one to keep it apart.
        combined, _ = pd.factorize(combined * (len(levels) + 1) + codes.astype(np.int64) + 1)
        combined = combined.astype(np.int64)
    return combined


def duplicate_rows(columns: Mapping[str, pd.Series]) -> np.ndarray:
    """Whether each row repeats an earlier row in every one of `columns`, a missing value
    matching a missing one: the exact duplicate rows, each one's first row not among them."""
    return pd.Series(duplicate_groups(columns)).duplicated(keep="first").to_numpy()


def repeated_keys(keys: pd.Series) -> np.ndarray:
    """Whether each row's Unit key, in `keys`, is held by an earlier row too. A missing key
    names no Unit, so it repeats none."""
    return (keys.duplicated(keep="first") & keys.notna()).to_numpy()


# --- Reading a rule ---------------------------------------------------------------------------


def _pieces_of(text: str) -> list[tuple[str, str]]:
    """Each piece of the rule `text`, as its kind ("operator", "number" or "word") and its
    text; refused where a piece is none of those, or there is none."""
    pieces = []
    position = 0
    while text[position:].strip():
        found = _PIECE.match(text, position)
        if found is None:
            fragment = text[position:].split()[0]
            _refuse_rule(text, f'"{fragment}" is not a column, a number, an operator or '
                               f'"{JOINING}"')
        kind = str(found.lastgroup)
        pieces.append((kind, found.group(kind)))
        position = found.end()
    if len(pieces) == 0:
        _refuse_rule(text, "it holds no comparison")
    return pieces


def _comparisons_of(text: str, clause: list[tuple[str, str]]) -> list[Comparison]:
    """The comparisons of one clause of the rule `text`, the pieces between two `and`s: a
    column or a number, then an operator and a column or a number, once or more."""
    well_formed = len(clause) >= 3 and len(clause) % 2 == 1
    for index, (kind, _) in enumerate(clause):
        # An operand stands at each even position, an operator at each odd one.
        if (kind == "operator") != (index % 2 == 1):
            well_formed = False
    for (kind, piece), (next_kind, next_piece) in zip(clause, clause[1:]):
        if kind != "operator" and next_kind != "operator":
            _refuse_rule(text, f'no operator stands between "{piece}" and "{next_piece}", '
                               f'and "{JOINING}" is the only word that joins comparisons')
    if not well_formed:
        written = " ".join(piece for _, piece in clause)
        _refuse_rule(text, f'"{written}" isn\'t a column or a number on each side of an '
                           "operator")
    comparisons = []
    for index in range(1, len(clause), 2):
        left, right = clause[index - 1], clause[index + 1]
        if left[0] == "number" and right[0] == "number":
            _refuse_rule(text, f"{left[1]} {clause[index][1]} {right[1]} compares two "
                               "numbers, and a comparison reads a column")
        comparisons.append(Comparison(left=_operand(left), operator=clause[index][1],
                                      right=_operand(right)))
    return comparisons


def _operand(piece: tuple[str, str]) -> str | float:
    """One side of a comparison: a column's name, or a number."""
    kind, written = piece
    if kind == "number":
        return float(written)
    return written


def _refuse_rule(text: str, why: str) -> NoReturn:
    """Refuse the rule `text`, saying why and what a rule may hold."""
    refuse(f'The data quality rule "{text}" can\'t be read: {why}. {GRAMMAR} {CHANGE_THE_RULE}')


# --- Checking a rule --------------------------------------------------------------------------


def _failing(rule: QualityRule, comparison: Comparison, columns: Mapping[str, pd.Series]
             ) -> np.ndarray:
    """Whether each row fails one comparison of `rule`: both its values present, and the
    comparison false."""
    left = _values_of(rule, comparison.left, columns)
    right = _values_of(rule, comparison.right, columns)
    if _is_date(left) != _is_date(right):
        date_column, other = ((comparison.left, comparison.right) if _is_date(left)
                              else (comparison.right, comparison.left))
        compared = "a number"
        if isinstance(other, str):
            compared = f"the number column {other}"
        refuse(f'The data quality rule "{rule.text}" compares the date column {date_column} '
               f"with {compared}: a date is compared with another date column only. "
               f"{CHANGE_THE_RULE}")
    present = ~(pd.isna(left) | pd.isna(right))
    holds = np.asarray(COMPARED_BY[comparison.operator](left, right), dtype=bool)
    return present & ~holds


def _values_of(rule: QualityRule, side: str | float, columns: Mapping[str, pd.Series]
               ) -> np.ndarray | float:
    """One side of a comparison as values: a number as it is, a column as its values;
    refused where the data lacks the column, or it is neither a number nor a date."""
    if not isinstance(side, str):
        return side
    if side not in columns:
        refuse(f'The data quality rule "{rule.text}" reads {side}, a column the data doesn\'t '
               f"hold. Its columns are {joined_as_list(list(columns))}. {CHANGE_THE_RULE}")
    column = columns[side]
    if not (is_number_dtype(column.dtype) or pd.api.types.is_datetime64_any_dtype(column)):
        refuse(f'The data quality rule "{rule.text}" reads {side}, which isn\'t a number or a '
               f"date column, so a rule can't compare it. {CHANGE_THE_RULE}")
    return column.to_numpy()


def _is_date(values: np.ndarray | float) -> bool:
    """Whether one side of a comparison is a date column."""
    return isinstance(values, np.ndarray) and np.issubdtype(values.dtype, np.datetime64)
