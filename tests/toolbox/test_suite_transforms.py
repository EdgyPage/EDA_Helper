"""The transforms table, `eda_helper/suite_transforms.py`: each λ, interval and new column held
to samples drawn from distributions whose right transform is known, and every Proposal made
from Predictors alone, never a Target."""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import optimize, stats

from eda_helper import suite_transforms
from eda_helper.records import Proposal
from eda_helper.refusals import Refused
from eda_helper.text import number_text

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guide"

ROWS = 2000


def _lognormal(seed: int, rows: int = ROWS) -> np.ndarray:
    """Values whose log is normal: Box–Cox's right λ is 0, the log."""
    return np.random.default_rng(seed).lognormal(mean=3.0, sigma=0.8, size=rows)


def _square_root_normal(seed: int, rows: int = ROWS) -> np.ndarray:
    """Values whose square root is normal (and positive): Box–Cox's right λ is 0.5."""
    roots = np.random.default_rng(seed).normal(loc=6.0, scale=2.0, size=rows)
    return roots[roots > 0] ** 2


def test_box_cox_rounds_lognormal_values_to_the_log() -> None:
    power = suite_transforms.box_cox_lambda(_lognormal(1), level=0.95)
    low, high = power.interval
    assert low < 0.0 < high
    assert power.proposed == 0.0
    assert power.proposed_as == "log"
    assert power.standard_inside


def test_box_cox_rounds_square_root_normal_values_to_the_square_root() -> None:
    power = suite_transforms.box_cox_lambda(_square_root_normal(2), level=0.95)
    low, high = power.interval
    assert low < 0.5 < high
    assert not low < 0.0 < high
    assert power.proposed == 0.5
    assert power.proposed_as == "square root"


def test_box_cox_offers_the_nearest_standard_value_when_none_is_inside() -> None:
    # Values whose 0.25th power is normal: at 20,000 rows the interval holds neither 0 nor 0.5.
    roots = np.random.default_rng(3).normal(loc=4.0, scale=0.8, size=20_000)
    power = suite_transforms.box_cox_lambda(roots[roots > 0] ** 4, level=0.95)
    low, high = power.interval
    assert low < 0.25 < high
    assert not power.standard_inside
    assert power.proposed_as in ("log", "square root")
    assert abs(power.proposed - power.estimate) <= 0.25


def _from_yeo_johnson(transformed: np.ndarray, lam: float) -> np.ndarray:
    """The values whose Yeo–Johnson transform with λ `lam` (not 0 or 2) is `transformed`."""
    values = np.empty_like(transformed)
    up = transformed >= 0
    values[up] = (lam * transformed[up] + 1) ** (1 / lam) - 1
    values[~up] = 1 - (1 - (2 - lam) * transformed[~up]) ** (1 / (2 - lam))
    return values


def test_the_yeo_johnson_interval_covers_the_true_lambda_about_95_times_in_100() -> None:
    rng = np.random.default_rng(4)
    covered = 0
    for _ in range(200):
        values = _from_yeo_johnson(rng.normal(loc=1.0, scale=1.0, size=400), 0.5)
        low, high = suite_transforms.yeo_johnson_lambda(values, level=0.95).interval
        covered += low < 0.5 < high
    assert 180 <= covered <= 198


def test_yeo_johnson_proposes_its_estimate_and_never_rounds_it_to_log1p() -> None:
    values = _from_yeo_johnson(np.random.default_rng(5).normal(1.0, 1.0, ROWS), 0.5)
    power = suite_transforms.yeo_johnson_lambda(values, level=0.95)
    assert power.proposed == power.estimate
    assert power.proposed_as == f"Yeo–Johnson λ {number_text(power.estimate)}"


def _design_and_line(seed: int, rows: int = ROWS) -> tuple[np.ndarray, np.ndarray]:
    """A design with its intercept column and two Predictors, one a site's three levels as
    0/1 columns, and the straight-line part of a model on it."""
    rng = np.random.default_rng(seed)
    site = rng.integers(0, 3, rows)
    distance = rng.uniform(0.0, 10.0, rows)
    design = np.column_stack([np.ones(rows), site == 1, site == 2, distance]).astype(float)
    return design, design @ np.array([2.0, 1.5, -1.0, 0.15])


def test_residual_box_cox_finds_the_log_of_a_target_whose_log_is_a_straight_line() -> None:
    design, line = _design_and_line(6)
    target = np.exp(line + np.random.default_rng(7).normal(0.0, 0.3, len(line)))
    power = suite_transforms.residual_box_cox_lambda(target, design, level=0.95)
    low, high = power.interval
    assert low < 0.0 < high
    assert power.proposed_as == "log"


def test_residual_box_cox_finds_the_square_root_of_a_target_whose_root_is_a_line() -> None:
    design, line = _design_and_line(8)
    roots = line + 3.0 + np.random.default_rng(9).normal(0.0, 0.4, len(line))
    power = suite_transforms.residual_box_cox_lambda(roots ** 2, design, level=0.95)
    low, high = power.interval
    assert low < 0.5 < high
    assert power.proposed_as == "square root"


def test_residual_box_cox_reads_a_target_far_from_0_as_it_reads_it_in_other_units() -> None:
    """λ doesn't change with the Target's units. A Target of mean 250 and SD 16 is nearly flat
    at a low power, where its sums of squares once cancelled to nothing and gave a wrong end."""
    for seed in range(12):
        rng = np.random.default_rng(seed)
        predictor = rng.normal(size=600)
        target = 250 + 16 * np.sqrt(0.5) * (predictor + rng.normal(size=600))
        design = np.column_stack([np.ones(600), predictor])
        power = suite_transforms.residual_box_cox_lambda(target, design, level=0.95)
        near_1 = suite_transforms.residual_box_cox_lambda(target / 250, design, level=0.95)
        assert power.interval == pytest.approx(near_1.interval, abs=1e-4), seed
        assert power.interval[0] < power.estimate < power.interval[1]


def test_smearing_recovers_the_mean_on_the_raw_scale() -> None:
    design, line = _design_and_line(10, rows=20_000)
    # Errors far from normal: smearing assumes nothing of their shape.
    errors = np.random.default_rng(11).gamma(shape=2.0, scale=0.3, size=len(line)) - 0.6
    target = np.exp(line + errors)
    coefficients, *_ = np.linalg.lstsq(design, np.log(target), rcond=None)
    log_predictions = design @ coefficients
    residuals = np.log(target) - log_predictions
    true_means = np.exp(line) * np.mean(np.exp(errors))
    smeared = suite_transforms.smeared_means(log_predictions, residuals)
    assert np.median(np.abs(smeared / true_means - 1)) < 0.02
    # Undoing the log alone gives the median-like value, well below the mean.
    assert np.median(np.exp(log_predictions) / true_means) < 0.95


def _proposal(proposal_id: str, columns: list[str], change: dict[str, object]) -> Proposal:
    """A Proposal as prepare's transform step makes one, for a row's function to apply."""
    return Proposal(id=proposal_id, step="transform_proposals", columns=columns, change=change,
                    evidence="")


DATES = pd.Series(pd.to_datetime(["2024-01-03", "2024-01-06", None, "2024-01-01 18:30"],
                                 format="ISO8601"), name="order_date")
EXAMPLES = {
    "box_cox": ({"revenue": pd.Series([1.0, 10.0, 100.0], name="revenue")},
                _proposal("transform:revenue", ["revenue"],
                          {"transform": "box_cox", "lambda": 0.0})),
    "yeo_johnson": ({"refunds": pd.Series([-2.0, 0.0, 3.0], name="refunds")},
                    _proposal("transform:refunds", ["refunds"],
                              {"transform": "yeo_johnson", "lambda": 0.5})),
    "day_of_week": ({"order_date": DATES},
                    _proposal("day_of_week:order_date", ["order_date"],
                              {"transform": "day_of_week"})),
    "days_since_first_date": ({"order_date": DATES},
                              _proposal("days_since_first_date:order_date", ["order_date"],
                                        {"transform": "days_since_first_date",
                                         "first_date": "2024-01-01"})),
    "combination": ({"revenue": pd.Series([10.0, 5.0, 8.0], name="revenue"),
                     "orders": pd.Series([2.0, 0.0, np.nan], name="orders")},
                    _proposal("combination:revenue_per_order", ["revenue", "orders"],
                              {"transform": "combination", "name": "revenue_per_order",
                               "operation": "ratio"})),
    "strip_currency": ({"price": pd.Series(["$1,234.50", "12%", None], name="price")},
                       _proposal("strip_currency:price", ["price"],
                                 {"transform": "strip_currency", "strip": ["$", ",", "%"]})),
}


def test_every_row_has_an_example_here_and_a_statistics_guide_entry() -> None:
    names = [row.name for row in suite_transforms.TRANSFORMS]
    assert sorted(names) == sorted(EXAMPLES)
    for row in suite_transforms.TRANSFORMS:
        assert (GUIDE / f"{row.guide_entry}.md").is_file(), row.guide_entry
        assert row.tier in ("always", "proposed", "run when named", "out")


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_every_transform_returns_a_new_column_beside_its_raw_one_with_its_change_record(
        name: str) -> None:
    columns, proposal = EXAMPLES[name]
    made = suite_transforms.transform_row(name).function(columns, proposal, proposal.change,
                                                         "table:transforms")
    assert made.values.name not in proposal.columns
    assert len(made.values) == len(columns[proposal.columns[0]])
    record = made.change_record
    assert record.column == made.values.name
    assert record.raw_columns == proposal.columns
    assert record.proposal_id == proposal.id
    assert record.artifact_id == "table:transforms"
    assert record.reason


def test_an_unknown_transform_is_refused_with_the_names_it_could_be() -> None:
    with pytest.raises(Refused, match="box_cox"):
        suite_transforms.transform_row("winsorize")


def test_box_cox_makes_the_log_square_root_reciprocal_or_its_power() -> None:
    columns, proposal = EXAMPLES["box_cox"]
    values = columns["revenue"].to_numpy()
    for lam, name, expected in [(0.0, "revenue_log", np.log(values)),
                                (0.5, "revenue_sqrt", np.sqrt(values)),
                                (-1.0, "revenue_reciprocal", 1 / values),
                                (0.25, "revenue_box_cox", (values ** 0.25 - 1) / 0.25)]:
        made = suite_transforms.box_cox(columns, proposal, {"lambda": lam}, "table:t")
        assert made.values.name == name
        np.testing.assert_allclose(made.values.to_numpy(), expected)


def test_box_cox_refuses_a_column_with_zeros() -> None:
    columns = {"refunds": pd.Series([0.0, 1.0, 2.0], name="refunds")}
    proposal = _proposal("transform:refunds", ["refunds"], {"lambda": 0.0})
    with pytest.raises(Refused, match="Yeo–Johnson"):
        suite_transforms.box_cox(columns, proposal, proposal.change, "table:t")


def test_yeo_johnson_makes_scipys_transform_and_keeps_missing_values_missing() -> None:
    values = pd.Series([-2.0, 0.0, np.nan, 3.0], name="refunds")
    proposal = _proposal("transform:refunds", ["refunds"], {"lambda": 0.5})
    made = suite_transforms.yeo_johnson({"refunds": values}, proposal, proposal.change, "t:t")
    expected = stats.yeojohnson(np.array([-2.0, 0.0, 3.0]), lmbda=0.5)
    np.testing.assert_allclose(made.values.to_numpy()[[0, 1, 3]], expected)
    assert np.isnan(made.values.iloc[2])
    assert made.values.name == "refunds_yeo_johnson"


def test_a_date_gives_its_day_of_the_week_and_its_days_since_the_first_date() -> None:
    columns, proposal = EXAMPLES["day_of_week"]
    days = suite_transforms.day_of_week(columns, proposal, proposal.change, "t:t").values
    assert list(days.astype(object).iloc[[0, 1, 3]]) == ["Wednesday", "Saturday", "Monday"]
    assert pd.isna(days.iloc[2])
    assert list(days.cat.categories) == ["Monday", "Tuesday", "Wednesday", "Thursday",
                                         "Friday", "Saturday", "Sunday"]
    columns, proposal = EXAMPLES["days_since_first_date"]
    since = suite_transforms.days_since_first_date(columns, proposal, proposal.change, "t:t")
    np.testing.assert_array_equal(since.values.to_numpy(), [2.0, 5.0, np.nan, 0.0])


def test_combinations_make_a_ratio_product_difference_or_sum() -> None:
    columns = {"a": pd.Series([6.0, 4.0, 1.0], name="a"),
               "b": pd.Series([2.0, 0.0, np.nan], name="b"),
               "c": pd.Series([1.0, 1.0, 1.0], name="c")}
    for operation, made_from, expected in [("ratio", ["a", "b"], [3.0, np.nan, np.nan]),
                                           ("difference", ["a", "b"], [4.0, 4.0, np.nan]),
                                           ("product", ["a", "b", "c"], [12.0, 0.0, np.nan]),
                                           ("sum", ["a", "b", "c"], [9.0, 5.0, np.nan])]:
        proposal = _proposal(f"combination:{operation}", made_from,
                             {"name": operation, "operation": operation})
        made = suite_transforms.combination(columns, proposal, proposal.change, "t:t")
        assert made.values.name == operation
        np.testing.assert_array_equal(made.values.to_numpy(), expected)


def test_currency_and_percentages_lose_their_symbols_and_become_numbers() -> None:
    columns, proposal = EXAMPLES["strip_currency"]
    made = suite_transforms.strip_currency(columns, proposal, proposal.change, "t:t")
    np.testing.assert_array_equal(made.values.to_numpy(), [1234.5, 12.0, np.nan])
    assert made.values.name == "price_number"


def test_a_new_column_never_takes_the_name_of_one_already_there() -> None:
    columns, proposal = EXAMPLES["box_cox"]
    taken = dict(columns, revenue_log=pd.Series([0.0, 0.0, 0.0], name="revenue_log"))
    with pytest.raises(Refused, match="revenue_log"):
        suite_transforms.box_cox(taken, proposal, proposal.change, "t:t")


class _Untouchable:
    """A stand-in for a Target that fails the moment anything reads it."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"the Target was read (.{name})")

    def __len__(self) -> int:
        raise AssertionError("the Target was read (len)")


def _prepare_columns() -> dict[str, pd.Series]:
    """Predictors as prepare's transform step sees them, and a Target it must never read."""
    rng = np.random.default_rng(12)
    refunds = rng.exponential(5.0, ROWS) * (rng.random(ROWS) < 0.6)
    return {"revenue": pd.Series(_lognormal(13), name="revenue"),
            "refunds": pd.Series(refunds, name="refunds"),
            "staff": pd.Series(rng.normal(20.0, 3.0, ROWS), name="staff"),
            "order_date": pd.Series(pd.date_range("2024-03-01", periods=ROWS, freq="h"),
                                    name="order_date"),
            "site": pd.Series(pd.Categorical(rng.choice(["north", "south"], ROWS)),
                              name="site"),
            "late": _Untouchable()}


PREDICTORS = ["revenue", "refunds", "staff", "order_date", "site"]


def test_skewed_predictors_are_proposed_the_log_or_yeo_johnson_where_there_are_zeros() -> None:
    table = suite_transforms.power_transform_table(_prepare_columns(), PREDICTORS, seed=0,
                                                   level=0.95)
    assert list(table["predictor"]) == ["revenue", "refunds", "staff"]
    rows = table.set_index("predictor")
    assert rows.loc["revenue", "transform"] == "box_cox"
    assert rows.loc["revenue", "proposed_as"] == "log"
    assert rows.loc["refunds", "transform"] == "yeo_johnson"
    assert bool(rows.loc["revenue", "proposed"]) and bool(rows.loc["refunds", "proposed"])
    assert not bool(rows.loc["staff", "proposed"])
    assert abs(rows.loc["revenue", "skew_after"]) < abs(rows.loc["revenue", "skew"])
    assert rows.loc["revenue", "qq_correlation_after"] > rows.loc["revenue", "qq_correlation"]

    proposals = suite_transforms.power_transform_proposals(table, "table:transforms",
                                                           level=0.95)
    by_id = {proposal.id: proposal for proposal in proposals}
    assert sorted(by_id) == ["transform:refunds", "transform:revenue"]
    assert by_id["transform:revenue"].change == {"transform": "box_cox", "lambda": 0.0}
    assert by_id["transform:refunds"].change["transform"] == "yeo_johnson"
    for proposal in proposals:
        assert proposal.artifact_ids == ["table:transforms"]
        assert "p-value" not in proposal.evidence
        assert "never a Target" in proposal.evidence


def fails_to_bracket(*_: object, **__: object) -> float:
    """What SciPy's search for a power does with a column it finds no best power for: it raises
    its own `BracketError`, as `bracket` does here where every power is as good."""
    return optimize.bracket(lambda _: 0.0)[0]


def test_a_column_no_power_can_be_fitted_to_still_shows_its_shape(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suite_transforms.stats, "yeojohnson_normmax", fails_to_bracket)
    refunds = _prepare_columns()["refunds"]
    row = suite_transforms.power_transform_table(
        {"refunds": refunds}, ["refunds"], seed=0, level=0.95).iloc[0]
    present = refunds.dropna().to_numpy(dtype=float)
    assert row["skew"] == pytest.approx(stats.skew(present, bias=False))
    assert "refunds" in row["reason"]


def test_the_table_states_its_seeded_sample_and_draws_the_same_one_each_time() -> None:
    columns = {"revenue": pd.Series(_lognormal(14, rows=250_000), name="revenue")}
    first = suite_transforms.power_transform_table(columns, ["revenue"], seed=3, level=0.95)
    again = suite_transforms.power_transform_table(columns, ["revenue"], seed=3, level=0.95)
    assert first.loc[0, "rows"] == 250_000
    assert first.loc[0, "rows_sampled"] == suite_transforms.TRANSFORM_SAMPLE_ROWS
    assert first.loc[0, "seed"] == 3
    pd.testing.assert_frame_equal(first, again)


def test_a_date_predictor_is_proposed_its_day_of_week_and_its_days_since_the_first_date(
        ) -> None:
    proposals = suite_transforms.date_proposals(_prepare_columns(), PREDICTORS, "table:dates")
    assert [proposal.id for proposal in proposals] == ["day_of_week:order_date",
                                                       "days_since_first_date:order_date"]
    assert proposals[1].change == {"transform": "days_since_first_date",
                                   "first_date": "2024-03-01"}


def test_a_combination_named_in_the_run_file_is_proposed_with_what_it_leaves_missing() -> None:
    columns = {"revenue": pd.Series([10.0, 5.0, 8.0, 1.0], name="revenue"),
               "orders": pd.Series([2.0, 0.0, np.nan, 1.0], name="orders"),
               "late": _Untouchable()}
    named = [{"name": "revenue_per_order", "operation": "ratio",
              "columns": ["revenue", "orders"], "notes": ""}]
    [proposal] = suite_transforms.combination_proposals(columns, named, "table:combinations")
    assert proposal.id == "combination:revenue_per_order"
    assert proposal.columns == ["revenue", "orders"]
    assert proposal.change == {"transform": "combination", "name": "revenue_per_order",
                               "operation": "ratio"}
    assert "1 row" in proposal.evidence and "orders is 0" in proposal.evidence


def test_a_combination_of_a_column_that_isnt_there_is_refused() -> None:
    named = [{"name": "x", "operation": "sum", "columns": ["revenue", "cost"], "notes": ""}]
    with pytest.raises(Refused, match="cost"):
        suite_transforms.combination_proposals(
            {"revenue": pd.Series([1.0], name="revenue")}, named, "table:c")


def test_a_combination_with_an_unknown_operation_or_the_wrong_number_of_columns_is_refused(
        ) -> None:
    columns = {"a": pd.Series([1.0], name="a"), "b": pd.Series([2.0], name="b")}
    for operation, made_from, message in [("mean", ["a", "b"], "ratio"),
                                          ("ratio", ["a"], "exactly two")]:
        named = [{"name": "x", "operation": operation, "columns": made_from, "notes": ""}]
        with pytest.raises(Refused, match=message):
            suite_transforms.combination_proposals(columns, named, "table:c")
        proposal = _proposal("combination:x", made_from, {"name": "x", "operation": operation})
        with pytest.raises(Refused, match=message):
            suite_transforms.combination(columns, proposal, proposal.change, "table:c")


# --- One way: records and numbers in text ----------------------------------------------------


def test_a_skew_left_as_it_is_is_written_as_number_text_writes_it() -> None:
    values = 100.0 - np.random.default_rng(4).gamma(10.0, size=ROWS)
    columns = {"distance": pd.Series(values, name="distance")}
    row = suite_transforms.power_transform_table(columns, ["distance"], seed=0,
                                                 level=0.95).iloc[0]
    assert -1.0 < row["skew"] < 0.0
    skew = number_text(row["skew"])
    assert row["reason"] == f"Its skew, {skew}, is within ±1: left as it is."


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(suite_transforms).values()
               if dataclasses.is_dataclass(value)
               and value.__module__ == suite_transforms.__name__]
    assert records
    for record in records:
        assert record.__dataclass_params__.frozen, record.__name__
        assert all(field.kw_only for field in dataclasses.fields(record)), record.__name__


def test_no_number_here_is_written_by_a_format_spec() -> None:
    # Every number a person reads goes through `text.number_text`; a date's own spec, such as
    # `%Y-%m-%d`, writes no number.
    tree = ast.parse(Path(suite_transforms.__file__).read_text(encoding="utf-8"))
    specs = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FormattedValue) and node.format_spec is not None:
            spec = node.format_spec.values[0]
            if not (isinstance(spec, ast.Constant) and spec.value.startswith("%")):
                specs.append(f"line {node.lineno}: {ast.unparse(node.value)}")
    assert specs == []


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_box_cox_s_interval_is_scipy_s_at_the_level(level: float) -> None:
    values = _lognormal(1)
    _, _, interval = stats.boxcox(values, alpha=1 - level)
    power = suite_transforms.box_cox_lambda(values, level=level)
    assert power.interval == pytest.approx(interval)


def test_the_profile_interval_widens_with_the_level_and_the_evidence_names_it() -> None:
    values = _from_yeo_johnson(np.random.default_rng(5).normal(1.0, 1.0, ROWS), 0.5)
    narrow = suite_transforms.yeo_johnson_lambda(values, level=0.90).interval
    wide = suite_transforms.yeo_johnson_lambda(values, level=0.99).interval
    assert wide[0] < narrow[0] < narrow[1] < wide[1]
    columns = {"wait": pd.Series(_lognormal(6), name="wait")}
    table = suite_transforms.power_transform_table(columns, ["wait"], seed=1, level=0.99)
    proposal = suite_transforms.power_transform_proposals(table, "table:t", level=0.99)[0]
    assert "(99% interval" in proposal.evidence


def _training_combination(columns: dict[str, pd.Series], operation: str, sources: list[str],
                          training_rows: np.ndarray, **encoding: np.ndarray) -> list[pd.Series]:
    """Apply the named combination with the rows allowed to fit it."""
    proposal = _proposal("combination:feature", sources,
                         {"transform": "combination", "operation": operation,
                          "name": "feature"})
    made = suite_transforms.training_combination_of(
        columns, proposal, proposal.change, "table:combinations",
        training_rows=training_rows, **encoding)
    for column in made:
        record = column.change_record
        assert record.column == column.values.name
        assert record.raw_columns == sources
        assert record.artifact_id == "table:combinations"
        assert record.proposal_id == proposal.id
        assert record.reason
    return [column.values for column in made]


def test_deviation_from_group_uses_the_training_mean_on_every_part() -> None:
    columns = {
        "items": pd.Series([2.0, 6.0, 20.0, 24.0, 1000.0, 10.0, 10.0, 8.0]),
        "site": pd.Series(pd.Categorical(
            ["north", "north", "south", "south", "north", "north", "south", "west"])),
    }
    training = np.array([True, True, True, True, False, False, False, False])
    made, = _training_combination(columns, "deviation from group", ["items", "site"], training)

    np.testing.assert_array_equal(made, [-2.0, 2.0, -2.0, 2.0, 996.0, 6.0, -12.0, np.nan])


def test_slope_by_level_pools_levels_by_training_popularity() -> None:
    training_levels = np.repeat(np.arange(10), np.arange(10, 0, -1))
    validation_levels = np.concatenate([np.arange(11), np.repeat(9, 20)])
    levels = np.concatenate([training_levels, validation_levels])
    columns = {"items": pd.Series(4.0, index=np.arange(len(levels))),
               "site": pd.Series(pd.Categorical(levels))}
    training = np.arange(len(levels)) < len(training_levels)
    made = _training_combination(columns, "slope by level", ["items", "site"], training)

    held_out = pd.concat(made, axis=1).loc[~training].to_numpy()
    assert held_out.shape[1] == 10
    assert len({column.name for column in made}) == 10
    np.testing.assert_array_equal(np.sort(held_out, axis=1)[:, -2:],
                                  np.tile([0.0, 4.0], (len(held_out), 1)))
    assert np.unique(held_out[:10], axis=0).shape[0] == 10
    np.testing.assert_array_equal(held_out[10], held_out[9])


def test_combined_preserves_input_order_and_pools_by_training_popularity() -> None:
    counts = np.arange(16, 0, -1)
    weekday = np.repeat([f"day {day}" for day in range(16)], counts)
    held_out = ["day 0", "day 14", "day 15", "new day", *(["day 15"] * 20)]
    columns = {
        "site": pd.Series(pd.Categorical(["north"] * (len(weekday) + len(held_out)))),
        "day": pd.Series(pd.Categorical([*weekday, *held_out])),
    }
    training = np.arange(len(columns["site"])) < len(weekday)
    combined, = _training_combination(columns, "combined", ["site", "day"], training)

    result = combined.loc[~training].astype(object).tolist()
    assert result[:2] == ["north | day 0", "north | day 14"]
    assert combined.nunique() == 16
    assert not pd.isna(result[2])
    assert result[2] == result[3]
    assert result[2] != "north | day 15"


@pytest.mark.parametrize("level_count", [50, 51])
def test_combined_target_encoding_uses_training_levels_and_leaves_out_the_units_own_values(
        level_count: int,
) -> None:
    # Repeat level 0 so it is among the most common without relying on a tie break.
    levels = np.repeat(np.concatenate([np.arange(level_count), [0]]), 3)
    # Each Training level has a Unit with two observations, and a second Unit with one.
    units = np.concatenate([levels * 2 + np.tile([0, 0, 1], level_count + 1),
                            [level_count * 2, level_count * 2 + 1]])
    target = np.tile([2.0, 6.0, 10.0], level_count + 1)
    values = np.concatenate([target, [1000.0, -1000.0]])
    columns = {"site": pd.Series(pd.Categorical(["north"] * len(units))),
               "day": pd.Series(pd.Categorical([*levels, 0, level_count]))}
    training = np.arange(len(values)) < len(target)
    made, = _training_combination(columns, "combined", ["site", "day"], training,
                                  target=values, units=units)

    if level_count == 50:
        assert made.iloc[0] == "north | 0"
        assert made.nunique() == 16
    else:
        # Unit 0 sees only the other Unit's 10, Unit 1 sees the average of 2 and 6,
        # and the new Unit at the same level sees all three Training Targets.
        np.testing.assert_allclose(made.iloc[[0, 1, 2, -2, -1]],
                                   [10.0, 10.0, 4.0, 6.0, 6.0])


def test_training_product_reuses_the_exact_median_at_finite_extremes() -> None:
    from eda_helper.cache import exact_quantiles

    largest = np.finfo(float).max
    numbers = np.array([-largest, largest, 2.0])
    quantiles = exact_quantiles(numbers[:2], [0.25, 0.5, 0.75])
    np.testing.assert_allclose(quantiles, [-largest / 2, 0, largest / 2], rtol=1e-15)
    smallest = np.nextafter(0.0, 1.0)
    assert exact_quantiles(np.full(2, smallest), [0.5]) == [smallest]
    columns = {"a": pd.Series(numbers), "b": pd.Series([-1.0, 1.0, 2.0])}
    change = {"name": "centered", "operation": "product", "center_on_training": True}
    result = suite_transforms.training_combination_values_of(
        columns, ["a", "b"], change, np.array([True, True, False]))
    np.testing.assert_array_equal(result["centered"], [largest, largest, 4.0])


def test_invalid_saved_training_flag_names_the_expected_type() -> None:
    from eda_helper.refusals import Refused

    columns = {"a": pd.Series([1.0]), "b": pd.Series([2.0])}
    change = {"name": "centered", "operation": "product", "center_on_training": "true"}
    with pytest.raises(Refused, match="center_on_training.*true or false"):
        suite_transforms.training_combination_values_of(
            columns, ["a", "b"], change, np.array([True]))


def test_a_power_that_leaves_only_rounding_between_the_values_straightens_nothing() -> None:
    """The rows of each site, counted: Box-Cox's best power is near -10, which turns every
    count into the same number but for rounding."""
    counts = np.array([140, 143, 146, 150, 150, 171])
    values = np.repeat(counts, counts).astype(float)
    straightened = suite_transforms.straightened_values_of(
        values, suite_transforms.fitted_power_of(values))
    assert np.ptp(straightened) < 1e-14
    assert suite_transforms.straightening_power_of(values) is None
