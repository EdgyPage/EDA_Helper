"""The leakage audit, `eda_helper/leakage.py`: the Predictors that give their Target away.

- `one_column_findings`: each Predictor's one-column fit on the Training part, scored on the
  Validation part. A column that alone almost predicts the Target (an AUC over 0.95 for a
  yes/no Target, an R² over 0.9 for a measure) is too good to be true; an identifier whose
  one-column skill against the baseline has a Unit-resampled interval that leaves out 0
  predicts. Each column is read one at a time.
- `after_outcome_findings`: a date Predictor later than the outcome's time on any Training
  row was recorded after the outcome.
- `child_of_target_findings`: a Predictor measured by a Node the Target's Node causes, in the
  drawn Causal graph.

Each gives `Finding`s: the column, its Target, the problem (`TOO_GOOD`, `IDENTIFIER`,
`AFTER_OUTCOME` or `CHILD_OF_TARGET`) and a sentence naming the column and why. Every test makes
its own synthetic columns, as `open_clean_dataset` opens them: a measure as float64, a date as
datetime64, any other column as a pandas Categorical (a yes/no column's levels False and True).
"""

from __future__ import annotations

import functools
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import leakage
from eda_helper.graph import AttachedDataset, CausalGraph, Node

ROWS = 4_000
UNITS = 200
TYPES = {"staff": "numeric", "noise": "numeric", "revenue": "numeric",
         "revenue_echo": "numeric", "revenue_band": "categorical", "late": "boolean",
         "late_echo": "numeric", "late_word": "categorical", "customer_id": "identifier",
         "order_id": "identifier", "region": "categorical", "validation_copy": "numeric"}


def orders(rows: int = ROWS, seed: int = 0) -> dict[str, pd.Series]:
    """Synthetic orders, seeded: `revenue`, a measure moved a little by `staff` and by each
    customer's own level, and `late`, a yes/no Target moved a little by `staff`. Beside them,
    the planted columns: `revenue_echo` and `revenue_band` (revenue's own value, nearly, and
    its 50 bands), `late_echo` and `late_word` (late's own value, nearly, and in words), the
    customer's identifier `customer_id` (200 customers, each on many rows of every part), a
    `region` of 20 levels made from the customers, an `order_id` on one row each, a column
    equal to revenue on the Validation rows alone, and plain `noise`."""
    rng = np.random.default_rng(seed)
    units = rng.integers(0, UNITS, rows)
    level = rng.normal(0, 1, UNITS)
    staff = rng.normal(0, 1, rows)
    revenue = 0.5 * staff + 0.8 * level[units] + rng.normal(0, 1, rows)
    late = rng.random(rows) < 1 / (1 + np.exp(-0.6 * staff))
    in_validation = np.arange(rows) % 2 == 1
    bands = pd.qcut(revenue, 50, labels=False)
    copy = np.where(in_validation, revenue, rng.normal(0, 1, rows))
    return {
        "staff": pd.Series(staff),
        "noise": pd.Series(rng.normal(0, 1, rows)),
        "revenue": pd.Series(revenue),
        "revenue_echo": pd.Series(revenue + rng.normal(0, 0.1, rows)),
        "revenue_band": pd.Series(pd.Categorical([f"band {band:02d}" for band in bands])),
        "late": pd.Series(pd.Categorical(late, categories=[False, True])),
        "late_echo": pd.Series(late + rng.normal(0, 0.1, rows)),
        "late_word": pd.Series(pd.Categorical(np.where(late, "late", "on time"))),
        "customer_id": pd.Series(pd.Categorical([f"C{unit:04d}" for unit in units])),
        "order_id": pd.Series(pd.Categorical([f"O{row:06d}" for row in range(rows)])),
        "region": pd.Series(pd.Categorical([f"R{unit % 20:02d}" for unit in units])),
        "validation_copy": pd.Series(copy),
    }


def units_of(columns: dict[str, pd.Series]) -> np.ndarray:
    """Each row's Unit, its customer, as a code from 0."""
    return columns["customer_id"].cat.codes.to_numpy().astype(np.int64)


def found(columns: dict[str, pd.Series], target: str, predictors: list[str],
          types: dict[str, str] | None = None) -> list[leakage.Finding]:
    """The one-column findings for `target` and `predictors`, every other row in the
    Validation part and the rest in the Training part, each customer a Unit."""
    rows = len(columns[target])
    in_validation = np.arange(rows) % 2 == 1
    return leakage.one_column_findings(
        columns, TYPES if types is None else types, target=target, predictors=predictors,
        in_training=~in_validation, in_validation=in_validation, unit_codes=units_of(columns))


@pytest.fixture(scope="module")
def columns() -> dict[str, pd.Series]:
    return orders()


def the_finding(findings: list[leakage.Finding], column: str) -> leakage.Finding:
    """The one finding on `column`."""
    about = [finding for finding in findings if finding.column == column]
    assert len(about) == 1, findings
    return about[0]


# --- A column too good to be true ------------------------------------------------------------


def test_a_column_that_nearly_copies_a_measure_target_is_too_good(
        columns: dict[str, pd.Series]) -> None:
    findings = found(columns, "revenue", ["staff", "revenue_echo", "noise"])
    finding = the_finding(findings, "revenue_echo")
    assert finding.problem == leakage.TOO_GOOD
    assert finding.target == "revenue"
    assert "revenue_echo" in finding.sentence and "revenue" in finding.sentence
    assert "0.9" in finding.sentence


def test_a_column_that_nearly_copies_a_yes_no_target_is_too_good(
        columns: dict[str, pd.Series]) -> None:
    findings = found(columns, "late", ["staff", "late_echo", "noise"])
    finding = the_finding(findings, "late_echo")
    assert finding.problem == leakage.TOO_GOOD
    assert "late_echo" in finding.sentence and "AUC" in finding.sentence
    assert "0.95" in finding.sentence


def test_a_category_column_that_copies_the_target_is_too_good(
        columns: dict[str, pd.Series]) -> None:
    assert the_finding(found(columns, "revenue", ["revenue_band"]),
                       "revenue_band").problem == leakage.TOO_GOOD
    assert the_finding(found(columns, "late", ["late_word"]),
                       "late_word").problem == leakage.TOO_GOOD



def noted(columns: dict[str, pd.Series]) -> tuple[dict[str, pd.Series], list[str]]:
    """`columns` with two free-text notes, each value its own (an order number in it): a
    `late_note` written after the outcome ("refund issued" on each late order), with a rare
    word on 10 late rows, and a `plain_note` whose words have nothing to do with lateness.
    Return them with the notes' raw values."""
    late = columns["late"].to_numpy().astype(bool)
    rows = len(late)
    rng = np.random.default_rng(3)
    late_note = np.where(late, "refund issued after the delivery of order",
                         "customer asked about the delivery window of order").astype(object)
    rare = np.flatnonzero(late)[:10]
    late_note[rare] = "refund issued to zanzibar after the delivery of order"
    late_note = [f"{note} {row}" for row, note in enumerate(late_note)]
    plain = np.array(["parcel left at the door", "box handed to the customer",
                      "driver rang the bell twice"])[rng.integers(0, 3, rows)]
    plain_note = [f"{note} for order {row}" for row, note in enumerate(plain)]
    with_notes = dict(columns)
    with_notes["late_note"] = pd.Series(pd.Categorical(late_note))
    with_notes["plain_note"] = pd.Series(pd.Categorical(plain_note))
    return with_notes, [*late_note, *plain_note]


TEXT_TYPES = TYPES | {"late_note": "free text", "plain_note": "free text"}


def test_a_too_good_text_predictor_is_named_with_its_terms_and_no_raw_value(
        columns: dict[str, pd.Series]) -> None:
    with_notes, raw = noted(columns)
    findings = found(with_notes, "late", ["late_note", "plain_note", "staff"], TEXT_TYPES)
    finding = the_finding(findings, "late_note")
    assert finding.problem == leakage.TOO_GOOD
    assert "refund" in finding.sentence and "issued" in finding.sentence
    # A term in fewer than 20 rows is never shown, and no raw value is.
    assert "zanzibar" not in finding.sentence
    assert not any(value in finding.sentence for value in raw)
    assert [item.column for item in findings] == ["late_note"]

def test_a_predictor_that_helps_honestly_is_left_in(columns: dict[str, pd.Series]) -> None:
    # staff and region each predict revenue a little; noise not at all.
    assert found(columns, "revenue", ["staff", "region", "noise"]) == []
    assert found(columns, "late", ["staff", "noise"]) == []


def test_the_fit_is_on_the_training_part_and_scored_on_the_validation_part(
        columns: dict[str, pd.Series]) -> None:
    # A column equal to the Target only on Validation rows teaches a fit on the Training
    # part nothing, so it scores nothing there.
    assert found(columns, "revenue", ["validation_copy"]) == []


def test_rows_missing_the_target_or_the_predictor_are_left_out_of_the_fit() -> None:
    columns = orders(seed=1)
    revenue = columns["revenue"].to_numpy().copy()
    revenue[::17] = np.nan
    echo = columns["revenue_echo"].to_numpy().copy()
    echo[::23] = np.nan
    columns |= {"revenue": pd.Series(revenue), "revenue_echo": pd.Series(echo)}
    finding = the_finding(found(columns, "revenue", ["revenue_echo"]), "revenue_echo")
    assert finding.problem == leakage.TOO_GOOD


# --- An identifier that predicts --------------------------------------------------------------


def test_an_identifier_that_predicts_is_found(columns: dict[str, pd.Series]) -> None:
    # Each customer's own level carries over from the Training part to the Validation part.
    finding = the_finding(found(columns, "revenue", ["staff", "customer_id"]), "customer_id")
    assert finding.problem == leakage.IDENTIFIER
    assert finding.target == "revenue"
    assert "customer_id" in finding.sentence


def test_an_identifier_on_one_row_each_predicts_nothing(columns: dict[str, pd.Series]) -> None:
    assert found(columns, "revenue", ["order_id"]) == []


def test_only_an_identifier_is_found_for_predicting_short_of_too_good(
        columns: dict[str, pd.Series]) -> None:
    # The same customers' levels, as a column typed categorical, predict as well; a
    # category that predicts is a Predictor doing its job.
    as_category = TYPES | {"customer_id": "categorical"}
    assert found(columns, "revenue", ["customer_id"], as_category) == []


# --- A column recorded after the outcome ------------------------------------------------------


def dated_orders() -> tuple[dict[str, pd.Series], np.ndarray]:
    """Orders with an outcome's time and three date Predictors: `order_date`, always before
    it; `billing_date`, after it on three Training rows; `invoice_date`, after it only on
    Validation rows. Every other row is in the Training part."""
    rows = 400
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(np.arange(rows) % 300, "D")
    outcome = days + pd.Timedelta(days=10)
    billing = np.array(days + pd.Timedelta(days=5))
    billing[[0, 2, 4]] = np.array(outcome + pd.Timedelta(days=3))[[0, 2, 4]]
    invoice = np.array(days + pd.Timedelta(days=5))
    invoice[[1, 3]] = np.array(outcome + pd.Timedelta(days=3))[[1, 3]]
    columns = {"order_date": pd.Series(days), "outcome_date": pd.Series(outcome),
               "billing_date": pd.Series(billing), "invoice_date": pd.Series(invoice),
               "staff": pd.Series(np.arange(rows, dtype=float))}
    return columns, np.arange(rows) % 2 == 0


DATE_TYPES = {"order_date": "date", "outcome_date": "date", "billing_date": "date",
              "invoice_date": "date", "staff": "numeric"}


def test_a_date_later_than_the_outcome_on_a_training_row_was_recorded_after_it() -> None:
    columns, in_training = dated_orders()
    findings = leakage.after_outcome_findings(
        columns, DATE_TYPES, target="late",
        predictors=["order_date", "billing_date", "invoice_date", "staff"],
        outcome_time_column="outcome_date", in_training=in_training)
    finding = the_finding(findings, "billing_date")
    assert finding.problem == leakage.AFTER_OUTCOME
    assert finding.target == "late"
    assert "billing_date" in finding.sentence and "outcome_date" in finding.sentence
    # invoice_date is later only on Validation rows; order_date never; staff isn't a date.
    assert [finding.column for finding in findings] == ["billing_date"]


def test_a_missing_date_on_either_side_is_never_later() -> None:
    columns, in_training = dated_orders()
    outcome = columns["outcome_date"].copy()
    outcome[[0, 2, 4]] = pd.NaT
    columns["outcome_date"] = outcome
    findings = leakage.after_outcome_findings(
        columns, DATE_TYPES, target="late", predictors=["billing_date"],
        outcome_time_column="outcome_date", in_training=in_training)
    assert findings == []


# --- A child of the Target in the drawn Causal graph ------------------------------------------


def node(name: str, columns: list[str]) -> Node:
    return Node(name=name, datasets=[AttachedDataset(dataset="clean-orders-1", columns=columns,
                                                     unit_key="unit_id")])


# Staffing causes Revenue and Review; Revenue causes Review, so Review is Revenue's child.
DRAWN = CausalGraph(version="causal-graph-2",
                    nodes=[node("Staffing", ["staff"]), node("Revenue", ["revenue"]),
                           node("Review", ["review_score", "late"])],
                    edges=[("Staffing", "Revenue"), ("Revenue", "Review"),
                           ("Staffing", "Review")])


def test_a_predictor_measured_by_a_child_of_the_target_s_node_is_found() -> None:
    findings = leakage.child_of_target_findings(DRAWN, target="revenue",
                                                predictors=["staff", "review_score"])
    finding = the_finding(findings, "review_score")
    assert finding.problem == leakage.CHILD_OF_TARGET
    assert finding.target == "revenue"
    for words in ("review_score", "revenue", "Review", "causal-graph-2"):
        assert words in finding.sentence
    assert [finding.column for finding in findings] == ["review_score"]


def test_a_target_in_the_last_node_has_no_child() -> None:
    assert leakage.child_of_target_findings(DRAWN, target="late",
                                            predictors=["staff", "revenue"]) == []


def test_a_predictor_the_graph_doesn_t_draw_is_not_a_child() -> None:
    assert leakage.child_of_target_findings(DRAWN, target="revenue",
                                            predictors=["discount"]) == []


# --- At size ----------------------------------------------------------------------------------


def wide_orders(rows: int, predictors: int) -> tuple[dict[str, pd.Series], list[str]]:
    """`rows` synthetic orders with `predictors` number Predictors of revenue, none too good."""
    rng = np.random.default_rng(3)
    columns = {"revenue": pd.Series(rng.normal(0, 1, rows))}
    names = [f"x{number}" for number in range(predictors)]
    for name in names:
        columns[name] = pd.Series(0.2 * columns["revenue"].to_numpy() + rng.normal(0, 1, rows))
    return columns, names


def checking_job_at(rows_at: Callable[[int], int], predictors_at: Callable[[int], int]
                    ) -> Callable[[int], Callable[[], object]]:
    """The scaling check's job maker: the one-column checks on the orders made at a size."""

    def job_at(size: int) -> Callable[[], object]:
        columns, names = wide_orders(rows_at(size), predictors_at(size))
        rows = len(columns["revenue"])
        in_validation = np.arange(rows) % 2 == 1
        types = dict.fromkeys(columns, "numeric")
        return functools.partial(
            leakage.one_column_findings, columns, types, target="revenue", predictors=names,
            in_training=~in_validation, in_validation=in_validation,
            unit_codes=np.arange(rows) % 5_000)

    return job_at


@pytest.mark.scaling
@pytest.mark.slow
def test_the_one_column_checks_take_at_most_two_and_a_half_times_as_long_at_twice_the_rows(
) -> None:
    scaling.check_time_scales(checking_job_at(lambda rows: rows, lambda rows: 4), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_one_column_checks_take_at_most_two_and_a_half_times_as_long_at_twice_the_columns(
) -> None:
    scaling.check_time_scales(
        checking_job_at(lambda count: scaling.ROWS[0], lambda count: count), (4, 8))


@pytest.mark.scaling
@pytest.mark.slow
def test_the_one_column_checks_hold_their_memory_flat_as_the_predictors_double() -> None:
    scaling.check_peak_flat(
        checking_job_at(lambda count: scaling.ROWS[0], lambda count: count), (4, 8))
