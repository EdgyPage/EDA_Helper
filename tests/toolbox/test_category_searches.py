"""A search for each category of a column the user names (0.7 build ticket 13): one on every
row, which reads that column, and one on the rows of each category with enough of them, which
doesn't.

These tests set this interface:

- `suite.routing` in the Run file is "auto" (its default), "off", or the name of a category
  column of the Clean dataset, whether it is offered as a Predictor or not. Any other column is
  refused by name: one that isn't there, one of numbers, the Target, the Unit key, and one the
  Run file's Causal graphs bar the Target from.
- `branch.FEWEST_TRAINING_ROWS` and `branch.FEWEST_RARER_OUTCOMES`: how many Training rows that
  hold the Target a category needs for a search of its own, and for a yes/no Target how many of
  its rarer outcome.
- The models step searches the branch of all rows first, whose models read the named column,
  and then each category's branch, one after another, each let go before the next begins. A
  category's branch may read every column the first may but the named one. Its rule is
  `site is north`. Every branch of a Target has an `identifier` of its own,
  `<Target>-branch-<n>`, counted in the order they are opened.
- The branches of a split share out every row of the branch above. So the Run log has a
  `branch_opened` row too for each category with no search and for the rows with no category
  (`site is missing`). Its `not_searched` is true, its new parameter `unsupported` is one of the
  UNSUPPORTED codes below, and its reason says that the all-rows model serves these rows.
- The first branch's `branch_opened` row has the new parameter `routing`, the setting, but where
  that is "off". For "auto" the reason says that it acts as "off" for now.
- The split's `option_chosen` row, about the first branch, names in `opens` each branch it
  opened.
- The table `artifact_id_of(CATEGORY_SEARCHES, target)` has a line for each category searched:
  its `branch`, its `rule`, the number `fit` of its own leading model and `all_rows_fit` of the
  all-rows model, and the loss of each, `loss` and `all_rows_loss`, on the same
  `validation_rows`: the category's that both can predict. A category whose own model loses has
  its line too. Which model serves a category is ticket 15's.
- `RowIndex.rows_of(conditions, within=rows)` finds the rows among the positions `rows` alone.
- Each category's leading model has a Model card, a `model_fitted` row and a Replay script. Its
  scores are its own category's.
"""

from __future__ import annotations

import dataclasses
import gc
import json
import weakref
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import (branch, graph, run_log, segments, steps_explore_dataset,
                        steps_explore_models, suite_models)
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.branch import Branch
from eda_helper.clean_dataset import PARTS, VALIDATION, open_clean_dataset
from eda_helper.records import LogRow, StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.segments import SegmentCondition
from eda_helper.steps_explore import STEP_TWO
from eda_helper.steps_explore_model_rows import FitCheckpoints, comparison_rows_of
from eda_helper.steps_explore_search import SearchedBranch, search_branch
from tools.side_by_side import results_in, run_side_by_side

from explore_searches import SMALL_BUDGET
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, prepared_study)
from report_checks import file_names_in
from test_bayesian_network import drawn_graph
from test_fit_numbers import Numbered, finished_run
from test_moves import move_study
from test_replay_script import RAW_FILE, TOLERANCE, finished, orders
from test_steps_explore import _rote_feature_inputs


CATEGORY_SEARCHES = "table:category-searches"
TOO_FEW_ROWS, TOO_FEW_OUTCOMES, NO_VALIDATION_ROWS, UNSEEN, MISSING = UNSUPPORTED = (
    "too_few_rows", "too_few_outcomes", "no_validation_rows", "unseen", "missing")
PREDICTORS = ["staff", "orders", "amount"]
NOTHING_KEPT = FitCheckpoints(run_folder=None)
# Each site's rows in each part, None for the rows with no site. Two sites can be searched.
SITES = {"north": (480, 160, 160), "south": (440, 160, 160), "depot": (120, 40, 40),
         "kiosk": (420, 0, 40), "popup": (0, 40, 40), None: (40, 40, 40)}
SEARCHED = ["site is north", "site is south"]
NOT_SEARCHED = {"site is depot": TOO_FEW_ROWS, "site is kiosk": NO_VALIDATION_ROWS,
                "site is popup": UNSEEN, "site is missing": MISSING}


# --- The Studies ------------------------------------------------------------------------------


def table_of(sites: dict[str | None, tuple[int, int, int]]) -> tuple[pd.DataFrame, np.ndarray]:
    """Rows of each of `sites` in each part, and each row's part, four rows a Unit. Each
    site's Target follows the log of a skewed `orders`. North's follows `staff` up, and every
    other site's follows it down, and `amount`. South's `orders` are a hundred times north's, so
    what a model learns of a column's spread or its power differs between the two."""
    counts = [(part, site, rows[place]) for place, part in enumerate(PARTS)
              for site, rows in sites.items()]
    part = np.repeat([part for part, _, _ in counts], [count for _, _, count in counts])
    site = np.repeat(np.array([site for _, site, _ in counts], dtype=object),
                     [count for _, _, count in counts])
    # The sites' rows are mixed within a part, whole Units at a time.
    rng = np.random.default_rng(13)
    order = np.concatenate([start * 4 + np.arange(4)
                            for start in rng.permutation(len(part) // 4)])
    order = order[np.argsort(pd.Categorical(part[order], PARTS).codes, kind="stable")]
    part, site = part[order], site[order]
    north = site == "north"
    staff, amount = rng.normal(size=(2, len(part)))
    skewed = np.exp(rng.normal(size=len(part)))
    value = np.where(north, 6 * staff, -3 * staff + 2 * amount) + 2 * np.log(skewed)
    # The dates and the vendor are only there for `_rote_feature_inputs`, which types them.
    return pd.DataFrame({
        "vendor": "v", "order_date": "2025-01-01", "ship_date": "2025-01-02",
        "value": value + rng.normal(scale=0.4, size=len(part)), "site": site, "staff": staff,
        "orders": np.where(north, skewed, 100 * skewed), "amount": amount,
        "unit_id": (np.arange(len(part)) // 4).astype(str)}), part


def study_of(folder: Path, table: pd.DataFrame, part: np.ndarray, *, routing: str = "site",
             models: tuple[str, ...] = ("ols",), predictors: list[str] = PREDICTORS,
             kinds: dict[str, str] | None = None) -> StepInputs:
    """What the models step reads of a Study of `table`, whose Run file names `routing`."""
    folder.mkdir(exist_ok=True)
    inputs = _rote_feature_inputs(folder, table, predictors, split_date=None,
                                  part=pd.Series(part), kinds=kinds)
    inputs.run_file["suite"].update(only=list(models), search="default", budget=SMALL_BUDGET,
                                    rounds="gate", interactions=1, routing=routing)
    return inputs


@dataclasses.dataclass(frozen=True)
class Routed:
    """What the models step made of `inputs`: each search it ran, in order, and its result."""

    inputs: StepInputs
    searches: list[SearchedBranch]
    result: StepResult

    @property
    def rows(self) -> list[LogRow]:
        return self.result.log_rows

    def opened(self) -> dict[str, LogRow]:
        """The row that opened each branch, by its rule."""
        return {row.parameters["rule"]: row for row in self.rows
                if row.action == "branch_opened"}

    def search(self, rule: str) -> SearchedBranch:
        """The one search of the branch of `rule`."""
        (found,) = [each for each in self.searches if each.branch.rule == rule]
        return found


def routed_by(inputs: StepInputs) -> Routed:
    """The models step on `inputs`, each search it runs noted."""
    searches = []

    def noted(*given: object, **named: object) -> SearchedBranch:
        searches.append(search_branch(*given, **named))
        return searches[-1]

    with pytest.MonkeyPatch.context() as patch, fewer_resamples():
        patch.setattr(steps_explore_models, "search_branch", noted)
        result = steps_explore_models.models(inputs)
    return Routed(inputs=inputs, searches=searches, result=result)


@pytest.fixture(scope="module")
def routed(tmp_path_factory: pytest.TempPathFactory) -> Routed:
    """The models step told to route by `site`, which isn't offered as a Predictor. No test
    changes it."""
    return routed_by(study_of(tmp_path_factory.mktemp("routed"), *table_of(SITES),
                              models=("ols", "shallow_tree")))


# --- One search on every row, and one for each category ---------------------------------------


def test_a_named_column_of_n_categories_makes_n_and_one_searches(routed: Routed) -> None:
    assert [each.branch.rule for each in routed.searches][0] == "all rows"
    assert sorted(each.branch.rule for each in routed.searches[1:]) == SEARCHED


def test_the_all_rows_models_read_the_named_column_and_a_category_s_models_don_t(
        routed: Routed) -> None:
    # `site` isn't offered: naming it gives it to the all-rows models, so that a category's own
    # model never wins by knowing a column its rival wasn't told of.
    whole, *categories = routed.searches
    plain = [fit for fit in whole.fits.fits if fit.name == "ols (full)"]
    assert [fit.predictors for fit in plain if "site" in fit.predictors]
    assert whole.rows.levels["site"]
    assert len(categories) == 2
    for each in categories:
        assert not [name for name in each.rows.predictors if "site" in name]
        assert set(PREDICTORS) <= set(each.rows.predictors)


def test_the_branches_of_a_split_share_out_every_row_and_no_row_is_in_two(
        routed: Routed) -> None:
    opened = {rule: row.parameters["rows"] for rule, row in routed.opened().items()}
    whole = opened.pop("all rows")
    assert set(opened) == {*SEARCHED, *NOT_SEARCHED}
    for part in ("training", "validation"):
        assert sum(rows[part] for rows in opened.values()) == whole[part]
    north, south = (routed.search(rule).branch.rows for rule in SEARCHED)
    assert not (north & south).any()
    (dataset,) = routed.inputs.study_folder.glob("clean-*")
    site = open_clean_dataset(dataset, ["site"])["site"]
    for rows, name in ((north, "north"), (south, "south")):
        np.testing.assert_array_equal(rows, (site == name).to_numpy(dtype=bool))


def test_each_search_adds_to_the_lineage_of_a_column_that_another_made_too(
        tmp_path: Path) -> None:
    table, part = table_of(SITES)
    table.loc[table.index % 5 == 0, "staff"] = np.nan
    inputs = study_of(tmp_path, table, part)
    inputs.run_file["columns"]["fills"] = {"staff": "median"}
    found = routed_by(inputs)
    reasons = [entry.reason for entry in found.result.lineage_entries
               if entry.column == "staff"]
    for rule in SEARCHED:
        own = [reason for reason in reasons
               if reason.startswith(f"For the search where {rule}: ")]
        assert len(own) == 1, rule
    assert len(reasons) == 1 + len(SEARCHED)


def test_every_branch_has_a_name_of_its_own_under_the_first(routed: Routed) -> None:
    found = run_log.search_of(routed.rows).branches
    assert len(found) == 1 + len(SEARCHED) + len(NOT_SEARCHED)
    assert [each.identifier for each in found] == [
        f"value-branch-{number}" for number in range(1, len(found) + 1)]
    first, *others = found
    assert (first.rule, first.parent, first.depth) == ("all rows", "", 0)
    assert {(each.parent, each.depth) for each in others} == {("value-branch-1", 1)}
    for each in routed.searches:
        (logged,) = [one for one in found if one.identifier == each.branch.identifier]
        assert logged.rule == each.branch.rule


def test_the_split_is_a_choice_that_names_the_branches_it_opened(routed: Routed) -> None:
    found = run_log.search_of(routed.rows)
    splits = [row for row in found.steps_at("value-branch-1") if row.parameters.get("opens")]
    assert len(splits) == 1
    assert splits[0].action == "option_chosen"
    assert splits[0].parameters["opens"] == [each.identifier for each in found.branches[1:]]
    assert "site" in splits[0].parameters["option"]
    # The person named it, so the residuals weren't asked.
    assert "suite.routing" in splits[0].reason
    places = [row.parameters["place"] for row in routed.rows if "place" in row.parameters]
    assert sorted(places) == list(range(1, len(places) + 1))


# --- Which categories have no search ----------------------------------------------------------


def test_a_category_with_no_search_says_which_of_the_reasons_and_what_serves_it(
        routed: Routed) -> None:
    opened = routed.opened()
    assert {rule: row.parameters["unsupported"] for rule, row in opened.items()
            if row.parameters.get("not_searched")} == NOT_SEARCHED
    for rule in NOT_SEARCHED:
        assert "all-rows model" in opened[rule].reason, rule
    assert f"{branch.FEWEST_TRAINING_ROWS}" in opened["site is depot"].reason
    assert "Validation" in opened["site is kiosk"].reason
    assert "Training" in opened["site is popup"].reason
    assert len({opened[rule].reason for rule in NOT_SEARCHED}) == len(NOT_SEARCHED)
    for rule in SEARCHED:
        assert "unsupported" not in opened[rule].parameters
    # The all-rows model reads the named column, and learned nothing of a site Training lacks.
    # A missing site is a level of its own, which it learned.
    assert {rule for rule in NOT_SEARCHED
            if "predicts none of these rows" in opened[rule].reason} == {"site is popup"}


def test_each_search_keeps_the_raw_counts_of_its_own_rows_alone(whole: Numbered) -> None:
    register = whole.register()
    kept = [row.parameters for row in whole.rows() if row.action == "statistics_kept"
            and row.parameters["part"] == "validation" and row.parameters["fit"] is not None]
    # No fit has its counts twice, and each has them under the branch that made it.
    assert len({(each["fit"], each["policy"]["name"]) for each in kept}) == len(kept)
    branch_of = dict(zip(register["number"], register["branch"], strict=True))
    assert all(each["population"] == branch_of[each["fit"]] for each in kept)
    rule_of = dict(zip(register["branch"], register["segment_rule"], strict=True))
    most = {rule: max(each["rows"]["scored"] for each in kept
                      if rule_of[each["population"]] == rule) for rule in SEARCHED}
    assert most == {f"site is {site}": SITES[site][1] for site in ("north", "south")}


def test_the_limits_are_400_training_rows_and_40_of_the_rarer_outcome() -> None:
    assert (branch.FEWEST_TRAINING_ROWS, branch.FEWEST_RARER_OUTCOMES) == (400, 40)


def test_a_category_needs_its_fewest_rows_with_the_target_known(tmp_path: Path) -> None:
    table, part = table_of({"enough": (400, 40, 40), "short": (396, 40, 40),
                            "unknown": (400, 40, 40)})
    training = part == "training"
    table.loc[np.flatnonzero(training & (table["site"] == "unknown"))[:1], "value"] = np.nan
    found = routed_by(study_of(tmp_path, table, part, predictors=[*PREDICTORS, "site"]))
    assert [each.branch.rule for each in found.searches] == ["all rows", "site is enough"]
    # Offered as a Predictor too, the column is still no category's to read.
    assert "site" in found.searches[0].rows.predictors
    assert "site" not in found.searches[1].rows.predictors
    opened = found.opened()
    for rule in ("site is short", "site is unknown"):
        assert opened[rule].parameters["unsupported"] == TOO_FEW_ROWS


def test_a_yes_no_target_needs_its_fewest_of_the_rarer_outcome(tmp_path: Path) -> None:
    # "often" has 39 of "no", its rarer outcome, and "seldom" 39 of "yes".
    sites = {"enough": (400, 80, 40), "seldom": (400, 80, 40), "often": (400, 80, 40)}
    table, part = table_of(sites)
    is_yes = np.zeros(len(table), dtype=bool)
    for site, yeses in (("enough", 40), ("seldom", 39), ("often", 361)):
        for name in PARTS:
            rows = np.flatnonzero((table["site"] == site) & (part == name))
            is_yes[rows[:round(yeses * len(rows) / 400)]] = True
    table["value"] = np.where(is_yes, "true", "false")
    found = routed_by(study_of(tmp_path, table, part, models=("logit",),
                               kinds={"value": "boolean"}))
    assert [each.branch.rule for each in found.searches] == ["all rows", "site is enough"]
    opened = found.opened()
    for rule in ("site is seldom", "site is often"):
        assert opened[rule].parameters["unsupported"] == TOO_FEW_OUTCOMES
        assert f"{branch.FEWEST_RARER_OUTCOMES}" in opened[rule].reason


# --- Each search is a job of its own ----------------------------------------------------------


def without_numbers(value: object) -> object:
    """`value`, a search's record, without the number of any fit, which counts the run's."""
    if isinstance(value, dict):
        return {key: without_numbers(item) for key, item in value.items() if key != "number"}
    if isinstance(value, list):
        return [without_numbers(item) for item in value]
    return value


def check_same_fits(found: SearchedBranch, alone: SearchedBranch, rows: np.ndarray) -> None:
    """`found`, a category's search, is `alone`, a search whose rows are those at the positions
    `rows`: the same features, powers, lists and choices, and the same fits and predictions."""
    assert without_numbers(found.record) == without_numbers(alone.record)
    np.testing.assert_array_equal(found.rows.part[rows], alone.rows.part)
    read = np.flatnonzero(alone.rows.part >= 0)
    assert any("searched" in fit.name for fit in found.fits.fits)
    for ours, theirs in zip(found.fits.fits, alone.fits.fits, strict=True):
        assert (ours.name, ours.rows_used) == (theirs.name, theirs.rows_used)
        np.testing.assert_array_equal(
            suite_models.predictions_of(ours, found.rows, rows[read]),
            suite_models.predictions_of(theirs, alone.rows, read), err_msg=ours.name)


@pytest.mark.parametrize("site", ["north", "south"])
def test_a_category_s_search_gets_what_a_study_of_its_rows_alone_gets(
        routed: Routed, tmp_path: Path, site: str) -> None:
    # So its features, powers and lists are learned on its own Training rows.
    table, part = table_of(SITES)
    rows = np.flatnonzero(table["site"] == site)
    found = routed.search(f"site is {site}")
    inputs = study_of(tmp_path, table.iloc[rows].reset_index(drop=True), part[rows],
                      models=("ols", "shallow_tree"), routing="off")
    with fewer_resamples():
        alone = search_branch(inputs, Branch(target="value", columns=found.branch.columns),
                              NOTHING_KEPT)
    check_same_fits(found, alone, rows)


def predicted_by(searched: SearchedBranch) -> dict[str, list[float]]:
    """What each fit of a search predicts for the Validation rows its models read."""
    rows = np.flatnonzero(searched.rows.part == PARTS.index(VALIDATION))
    return {fit.name: suite_models.predictions_of(fit, searched.rows, rows).tolist()
            for fit in searched.fits.fits}


def search_as_a_job(job: dict[str, object], folder: Path) -> dict[str, object]:
    """The search of one site in a process of its own, from a Study it writes in `folder`."""
    table, part = table_of(SITES)
    inputs = study_of(folder / "study", table, part, models=("ols", "shallow_tree"))
    wanted = Branch(target="value", rule=f"site is {job['site']}",
                    rows=(table["site"] == job["site"]).to_numpy(),
                    columns=tuple(job["columns"]))
    with fewer_resamples():
        return predicted_by(search_branch(inputs, wanted, NOTHING_KEPT))


def test_the_searches_run_side_by_side_give_what_one_after_another_gives(
        routed: Routed, tmp_path: Path) -> None:
    searches = {site: routed.search(f"site is {site}") for site in ("south", "north")}
    jobs = {site: {"site": site, "columns": list(each.branch.columns)}
            for site, each in searches.items()}
    run_side_by_side(jobs, search_as_a_job, tmp_path / "results", processes=2)
    assert results_in(tmp_path / "results") == {
        site: predicted_by(each) for site, each in searches.items()}


def test_one_branch_s_columns_and_fits_are_let_go_before_the_next_begins(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = study_of(tmp_path, *table_of(SITES))
    held, still_held = [], []

    def noted(*given: object, **named: object) -> SearchedBranch:
        gc.collect()
        still_held.append([rule for rule, rows in held if rows() is not None])
        searched = search_branch(*given, **named)
        held.append((searched.branch.rule, weakref.ref(searched.rows)))
        return searched

    monkeypatch.setattr(steps_explore_models, "search_branch", noted)
    with fewer_resamples():
        for _, found in steps_explore_models._model_results_of(inputs, NOTHING_KEPT):
            del found
    assert still_held == [[], [], []]


# --- Each category's model beside the all-rows model ------------------------------------------


def median_miss_at(searched: SearchedBranch, number: int, rows: np.ndarray) -> float:
    """The median miss at the positions `rows` of the fit with this `number`."""
    (fit,) = [fit for fit in searched.fits.fits if fit.number == number]
    predicted = suite_models.predictions_of(fit, searched.rows, rows)
    return float(np.median(np.abs(searched.rows.values[rows] - predicted)))


def test_each_category_s_model_is_scored_beside_the_all_rows_model_on_the_same_rows(
        tmp_path: Path) -> None:
    # North's own model doesn't read `site`, so it can predict a row the split gave it. Rows
    # with no `amount` can't be read by either.
    table, part = table_of(SITES)
    table.loc[np.arange(len(table)) % 11 == 0, "amount"] = np.nan
    found = routed_by(study_of(tmp_path, table, part))
    compared = artifact_of(found.result, artifact_id_of(CATEGORY_SEARCHES, "value")).data
    assert sorted(compared["rule"]) == SEARCHED
    (answer,) = [row.parameters for row in found.rows if row.action == "set_frozen"]
    (dataset,) = found.inputs.study_folder.glob("clean-*")
    columns = open_clean_dataset(dataset)
    whole = found.search("all rows")
    for row in compared.to_dict("records"):
        own = found.search(row["rule"])
        assert row["branch"] == own.branch.identifier
        assert row["all_rows_fit"] == answer["fallback"]
        rows = comparison_rows_of({"own": own.rows, "all rows": whole.rows},
                                  np.flatnonzero(own.branch.rows), columns,
                                  VALIDATION).positions
        assert 0 < row["validation_rows"] == len(rows) < 160
        assert row["loss"] == pytest.approx(median_miss_at(own, row["fit"], rows), rel=1e-9)
        assert row["all_rows_loss"] == pytest.approx(
            median_miss_at(whole, row["all_rows_fit"], rows), rel=1e-9)
    # Its own slope serves each site better than one slope for both.
    assert (compared["loss"] < compared["all_rows_loss"]).all()


def test_a_category_whose_own_model_loses_keeps_its_fits_and_its_line(tmp_path: Path) -> None:
    # One relation holds everywhere, so a site's own model has fewer rows to learn it from.
    table, part = table_of({"north": (400, 160, 40), "south": (4_000, 400, 40)})
    rng = np.random.default_rng(3)
    table["value"] = table["staff"] + table["amount"] + rng.normal(scale=8, size=len(table))
    # North's Training rows are read wrongly, and its Validation rows aren't.
    misread = (table["site"] == "north") & (part == "training")
    table.loc[misread, "value"] += 20 * table.loc[misread, "staff"]
    found = routed_by(study_of(tmp_path, table, part))
    compared = artifact_of(found.result, artifact_id_of(CATEGORY_SEARCHES, "value")).data
    lost = compared.set_index("rule").loc["site is north"]
    assert lost["loss"] > lost["all_rows_loss"]
    register = run_log.register_of(found.rows).set_index("number")
    assert register.at[lost["fit"], "segment_rule"] == "site is north"
    assert register.at[lost["fit"], "kept"]


# --- What the setting says --------------------------------------------------------------------


def told(routed: Routed) -> list[tuple[str, str]]:
    """Each Artifact's id and all that it holds, as text."""
    return [(each.id, each.data.to_csv() if isinstance(each.data, pd.DataFrame)
             else json.dumps(each.data, default=str)) for each in routed.result.artifacts]


def test_auto_acts_as_off_and_says_so_and_off_says_nothing_new(tmp_path: Path) -> None:
    found = {}
    for routing in ("auto", "off"):
        inputs = move_study(tmp_path / routing)
        inputs.run_file["suite"]["routing"] = routing
        found[routing] = routed_by(inputs)
    auto, off = found["auto"], found["off"]
    assert [each.branch.rule for each in auto.searches + off.searches] == ["all rows"] * 2
    assert told(auto) == told(off)
    (opened_auto,), (opened_off,) = auto.opened().values(), off.opened().values()
    assert opened_auto.parameters == opened_off.parameters | {"routing": "auto"}
    assert "routing" not in opened_off.parameters
    assert '"auto"' in opened_auto.reason and '"off"' in opened_auto.reason
    others = [[row for row in each.rows if row.action != "branch_opened"]
              for each in (auto, off)]
    assert others[0] == others[1]


def test_a_named_column_is_told_from_automatic_and_disabled_routing(routed: Routed) -> None:
    opened = routed.opened()
    assert opened["all rows"].parameters["routing"] == "site"
    assert not [rule for rule in SEARCHED if "routing" in opened[rule].parameters]


@pytest.mark.parametrize("name", ["warehouse", "staff", "value", "unit_id"])
def test_a_column_that_can_t_make_categories_is_refused_by_name(tmp_path: Path, name: str
                                                                ) -> None:
    inputs = study_of(tmp_path, *table_of(SITES), routing=name)
    with pytest.raises(Refused, match=name) as refused, fewer_resamples():
        steps_explore_models.models(inputs)
    assert "suite.routing" in str(refused.value)


def test_a_column_the_causal_graph_bars_is_refused(tmp_path: Path) -> None:
    # The site is decided after the Target, so a split by it would give the Target away.
    inputs = study_of(tmp_path, *table_of(SITES))
    graph.write_causal_graph(drawn_graph(
        {"Staff": PREDICTORS, "Value": ["value"], "Site": ["site"]},
        [("Staff", "Value"), ("Value", "Site")]), tmp_path)
    inputs.run_file["inputs"]["causal_graphs"] = ["causal-graph-1"]
    with pytest.raises(Refused, match="site") as refused, fewer_resamples():
        inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
        steps_explore_models.models(inputs)
    assert "suite.routing" in str(refused.value) and "downstream" in str(refused.value)


# --- A branch's rows come from its parent's ---------------------------------------------------


@pytest.mark.parametrize("conditions", [
    [], [SegmentCondition(column="site", levels=["north"])],
    [SegmentCondition(column="site", levels=["missing"])],
    [SegmentCondition(column="site", levels=["north"]),
     SegmentCondition(column="staff", low=0.0)],
], ids=["every row", "a site", "no site", "a site and a range"])
def test_the_index_finds_a_child_s_rows_among_its_parent_s_alone(
        tmp_path: Path, conditions: list[SegmentCondition]) -> None:
    study_of(tmp_path, *table_of(SITES), routing="off")
    (dataset,) = tmp_path.glob("clean-*")
    index = segments.RowIndex(dataset, None)
    # A parent no rule here describes: a child found in the whole dataset would leave it.
    parent = np.arange(0, 2_000, 3)
    found = index.rows_of(conditions, within=parent)
    np.testing.assert_array_equal(found, np.intersect1d(index.rows_of(conditions), parent))
    assert 0 < len(found) <= len(parent)
    assert len(index.rows_of(conditions, within=parent[:0])) == 0


def split_at(folder: Path, sites: int) -> Callable[[], object]:
    """Split 96,000 rows into this many `sites`, none with enough rows for a search."""
    share = 96_000 // sites // 6
    table, part = table_of({f"site {n}": (4 * share, share, share) for n in range(sites)})
    inputs = study_of(folder, table, part)
    profile = steps_explore_models._profile_of(inputs.earlier, "value")
    index = segments.RowIndex(folder / str(profile["dataset"]), None)
    index.levels_of("site")
    return lambda: steps_explore_models._category_split_of(inputs, profile, "site", index)


@pytest.mark.scaling
@pytest.mark.slow
def test_a_split_scales_as_its_categories_double(tmp_path: Path) -> None:
    scaling.check_time_scales(lambda sites: split_at(scaling.new_folder_in(tmp_path), sites),
                              (2_000, 4_000), turns=5)


# --- A whole run ------------------------------------------------------------------------------


def routed_study(folder: Path) -> StepInputs:
    return study_of(folder, *table_of(SITES))


@pytest.fixture(scope="module")
def whole(tmp_path_factory: pytest.TempPathFactory) -> Numbered:
    """A run routed by `site`, in one sitting. No test changes it."""
    return finished_run(tmp_path_factory.mktemp("whole"), routed_study)


def test_every_fit_of_every_search_has_a_number_and_a_row_that_names_its_branch(
        whole: Numbered) -> None:
    register = whole.register()
    assert register["number"].tolist() == list(range(1, len(whole.begun) + 1))
    assert sorted(set(register["segment_rule"])) == ["all rows", *SEARCHED]
    assert register.groupby("segment_rule")["branch"].nunique().eq(1).all()
    assert register["branch"].nunique() == 3
    for rule, fits in register.groupby("segment_rule"):
        # A category's best model is kept, and the fits it beat are in the register beside it.
        assert fits["kept"].any() and not fits["kept"].all(), rule


def test_the_run_keeps_its_index_of_rows_in_its_own_folder(whole: Numbered) -> None:
    assert (whole.folder / segments.ROW_INDEX_FOLDER).is_dir()


def test_a_run_stopped_in_a_category_s_search_and_carried_on_ends_the_same(
        whole: Numbered, tmp_path: Path) -> None:
    def go(run: object) -> None:
        def stopping(inputs: StepInputs, wanted: Branch, saved: FitCheckpoints
                     ) -> SearchedBranch:
            searched = search_branch(inputs, wanted, saved)
            if wanted.rule == SEARCHED[0]:
                raise KeyboardInterrupt
            return searched

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(steps_explore_models, "search_branch", stopping)
            with pytest.raises(KeyboardInterrupt):
                run.go()
        run.go()

    carried_on = finished_run(tmp_path, routed_study, go)
    pd.testing.assert_frame_equal(carried_on.register(), whole.register(), check_exact=True)
    for name in ("run-log.csv", "model-register.csv"):
        assert (carried_on.packet / name).read_bytes() == (whole.packet / name).read_bytes()


# --- A script makes one category's model again ------------------------------------------------


@pytest.fixture(scope="module")
def walked_run(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The folder of an explore run of the Replay script's small Study, prepared from Raw data
    and routed by its site."""
    folder = prepared_study(tmp_path_factory.mktemp("replay") / "study", {RAW_FILE: orders()})
    run = new_explore_run(folder, {"order_value": ["priority", "distance_km"]}, slug="models")

    def change(content: dict[str, object]) -> None:
        narrowed_run_file(content, ["ols"])
        content["suite"].update(routing="site", budget=SMALL_BUDGET)

    edit_run_file(run._folder, change)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return run._folder


def test_a_script_makes_one_category_s_model_again_and_matches(walked_run: Path, tmp_path: Path
                                                               ) -> None:
    packet = walked_run / "packet"
    rows = run_log.read_log(packet)
    register = run_log.register_of(rows).set_index("number")
    models = {row.parameters["fit"]: row.model for row in rows
              if row.action == "model_fitted" and row.parameters["row"] == "ols"}
    # A site whose name a Windows code page can't hold.
    (number, *_) = [number for number in models
                    if register.at[number, "segment_rule"] == "site is Łódź"]
    script = packet / "replay" / f"{file_names_in(packet)[models[number]]}.py"
    ran = finished(script, tmp_path / "away")
    assert ran.result["verdict"] == "matches", ran.result["differences"]
    scores = [score for score in ran.result["scores"] if score["part"] == VALIDATION]
    assert scores
    for score in scores:
        assert score["reproduced"] == pytest.approx(score["published"], rel=TOLERANCE,
                                                    abs=1e-9), score
    # The all-rows model of the same kind has other scores, so these are the site's own.
    (all_rows, *_) = [row for row in rows if row.action == "model_scored"
                      and row.parameters["part"] == VALIDATION
                      and row.model == "order_value-ols-full"]
    assert {score["measure"]: score["published"] for score in scores} != {
        score["measure"]: score["value"] for score in all_rows.parameters["scores"]}
