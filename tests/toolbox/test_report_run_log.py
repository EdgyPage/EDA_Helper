"""The Topic "How this run decided" (0.6 build ticket 45): the run log as a page of every
Report.

These tests set what the page holds, through the Topic each Workflow contributes, published
from a log made here:

- The log's table: a `<tr data-row="12">` for each row, by its number, with `data-action`,
  `data-target`, `data-model`, `data-column` and `data-by`, each the row's own value.
- A filter for each of the five: a `<select data-filter="action">` whose first choice, "",
  shows every row, and whose others are the values the log holds. The page's script hides each
  row that doesn't match every filter. No test here runs the script.
- A model's life: an element with `data-life="<its identifier>"` and an id to link to, which
  holds an element with `data-row` for each row of that model, in order.

`how_this_run_decided_problems` reads a finished run's page the same way, for the tests that
walk a Workflow. `test_run_log.py` holds the page of a real explore run, and the links to it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest
import report_checks
import scaling
from report_checks import Element, elements_of, text_of, tree_of

from eda_helper import page, report, run_log, workflows
from eda_helper.records import ArtifactData, StepInputs, StepResult
from eda_helper.report_decided import how_this_run_decided
from eda_helper.report_publish import publish
from eda_helper.report_topics import TOPICS
from eda_helper.run_file import starting_run_file
from eda_helper.run_log import LogRow, record_action
from eda_helper.run_log.actions import SEARCH_STEPS, about_the_log
from eda_helper.run_log.log import standing_rows, write_log

NAME = "How this run decided"
FILTERS = ("action", "target", "model", "column", "by")
# Text that would break a page if it were written as it is.
HOSTILE = 'site </script><b title="x">'
LEADERBOARD, JUDGED = "table:leaderboard-cost", "table:ruled-out-late"


def topic_key() -> str:
    """The key of the Topic named "How this run decided"."""
    keys = [key for key, topic in TOPICS.items() if topic.name == NAME]
    assert len(keys) == 1, f"TOPICS holds {len(keys)} Topics named {NAME!r}"
    return keys[0]


# --- Reading the page -------------------------------------------------------------------------


def plain(text: str) -> str:
    return " ".join(text.split())


def pages_of(run_folder: Path) -> list[Element]:
    """The published pages of the Topic, each as a tree."""
    folder = report_checks.publication_folder(run_folder)
    first = report_checks.topic_path(run_folder, topic_key())
    paths = [first, *sorted(folder.glob(f"{first.stem}-*.html"))]
    return [tree_of(path.read_text(encoding="utf-8")) for path in paths]


def having(roots: list[Element], attribute: str) -> list[Element]:
    """The elements that have `attribute`, in the pages' order."""
    return [element for root in roots for element in elements_of(root)
            if attribute in element.attributes]


def table_rows(roots: list[Element]) -> list[Element]:
    """The rows of the log's table."""
    return [element for element in having(roots, "data-row") if element.tag == "tr"
            and "data-action" in element.attributes]


def filters_of(roots: list[Element]) -> dict[str, list[str]]:
    """Each filter's choices, by what it filters."""
    return {select.attributes["data-filter"]: [
                option.attributes.get("value", text_of(option))
                for option in elements_of(select) if option.tag == "option"]
            for select in having(roots, "data-filter")}


def lives_of(roots: list[Element]) -> dict[str, list[Element]]:
    """The rows of each model's life, by its identifier."""
    lives = having(roots, "data-life")
    named = [life.attributes["data-life"] for life in lives]
    assert len(named) == len(set(named)), named
    return {name: having([life], "data-row") for name, life in zip(named, lives, strict=True)}


def numbers_of(elements: list[Element]) -> list[int]:
    return [int(element.attributes["data-row"]) for element in elements]


def how_this_run_decided_problems(run_folder: Path, workflow: str) -> list[str]:
    """What keeps the published Report of the finished run at `run_folder`, a run of the
    Workflow named `workflow`, from showing its run log: a table row for each of the log's
    rows but those of the fits it tried, of the statistics behind their scores and of its
    search's steps, a life for each model it names, and what its log leaves out."""
    rows = run_log.read_log(run_folder / "packet")
    if rows is None:
        return ["The run has no log."]
    rows = [row for row in rows
            if row.action not in ("model_tried", "statistics_kept", *SEARCH_STEPS)]
    roots = pages_of(run_folder)
    problems = []
    shown = numbers_of(table_rows(roots))
    if shown != [row.number for row in rows]:
        problems.append(f"The table shows {len(shown)} rows of {len(rows)}, or out of order.")
    if set(lives_of(roots)) != {row.model for row in rows if row.model}:
        problems.append("The page doesn't hold one life for each model of the log.")
    if left_out_of(workflow) not in plain(" ".join(text_of(root) for root in roots)):
        problems.append("The page doesn't say what the log leaves out.")
    return problems


def left_out_of(workflow: str) -> str:
    """What the packet's README says a log of `workflow` doesn't hold."""
    said = re.search(r"It doesn't hold [^.]*\.", plain(about_the_log(workflow)))
    assert said is not None, workflow
    return said.group()


# --- A log made here --------------------------------------------------------------------------


def _fitted(rows: list[LogRow], target: str, model: str, reason: str,
            replaces: int | None = None) -> LogRow:
    return record_action(
        rows, "model_fitted", target=target, model=model, reason=reason, replaces=replaces,
        parameters={"row": "ols", "predictor_set": "full", "predictors": [HOSTILE],
                    "settings": {}, "rows_read": {"training": 300}, "class_balance": "none",
                    "straightened": [], "preparation": "as_is",
                    "reads_interactions": False, "filled": [], "run_made_predictors": False})


def explore_rows() -> list[LogRow]:
    """The log of a small explore run of two Targets. `cost` has a model picked, which was
    fitted twice, and one left out of the ranking. `late` has a model dropped, one refused,
    whose fit this short log leaves out, and its baseline picked. A Predictor, a dataset
    and an earlier pick were left behind."""
    rows: list[LogRow] = []
    record_action(rows, "dataset_used", by="person", dataset="clean-orders-1", step="search",
                  reason="The Run file names this Clean dataset.",
                  parameters={"sources": [], "has_left_out": False, "has_weights": False,
                              "cleaning_scripts": [], "is_one_of_several": True})
    record_action(rows, "dataset_left_out", step="search", parameters={"left_out": "depots"},
                  reason="The depots have no key the orders hold, so none of them is read.")
    record_action(rows, "proposal_made", step="collinearity", evidence=JUDGED,
                  parameters={"proposal": "prune:depot,hub"},
                  reason="The Run file gives what would change.")
    record_action(rows, "proposal_accepted", by="person", step="collinearity",
                  parameters={"proposal": "prune:depot,hub"},
                  reason="The hub is where the depot is.")
    for target in ("cost", "late"):
        record_action(rows, "target_read", by="person", target=target, dataset="clean-orders-1",
                      evidence=LEADERBOARD, step="search",
                      reason="The Run file's Objective names this Target.",
                      parameters={"target_type": "number", "unit_key": None,
                                  "time_to_event": None})
        record_action(rows, "column_read", target=target, column=HOSTILE, step="models",
                      reason=f"At least one model of {target} reads it as a Predictor.",
                      parameters={"type": "categorical", "sources": [], "is_in_dataset": True,
                                  "changes": [], "read_as": "categorical"})
        record_action(rows, "constants_used", target=target, step="models",
                      reason="Every fit used these numbers.",
                      parameters={"constants": {"seed": 7}, "versions": {"numpy": "2.0"}})
    first = _fitted(rows, "cost", "cost-ols-full", "Fitted before the Proposals' answers.")
    pick = record_action(rows, "model_picked", target="cost", model="cost-tree-full",
                         evidence=LEADERBOARD, reason="It ranked first before the answers.")
    # Another model's rows come between this one's.
    _fitted(rows, "late", "late-logit-full", "Fitted late-logit-full, on 1 Predictor.")
    _fitted(rows, "cost", "cost-tree-full", "Fitted cost-tree-full, on 1 Predictor.")
    _fitted(rows, "late", "late-baseline-full", "Fitted late-baseline-full, on none.")
    _fitted(rows, "cost", "cost-ols-full", "Fitted cost-ols-full, on 1 Predictor.",
            replaces=first.number)
    record_action(rows, "model_scored", target="cost", model="cost-ols-full",
                  evidence=LEADERBOARD, parameters={"part": "validation", "scores": []},
                  reason="Scored on the validation part, on rows it wasn't fitted on.")
    record_action(rows, "model_refused", target="late", model="late-knn-full", evidence=JUDGED,
                  reason="Nearest neighbours needs more rows than this Target has.")
    record_action(rows, "model_dropped", target="late", model="late-logit-full",
                  evidence=JUDGED,
                  parameters={"gain": -0.02, "gain_low": -0.05, "gain_high": 0.01},
                  reason="The search dropped late-logit-full: its gain's interval holds 0.")
    record_action(rows, "predictor_removed", target="late", column="humidity",
                  evidence=JUDGED, parameters={"cycle": 1},
                  reason="After cycle 1, no Predictor screen kept humidity.")
    record_action(rows, "model_unranked", target="cost", model="cost-tree-full",
                  evidence=LEADERBOARD, reason="The rounds dropped it, so it has no rank.")
    record_action(rows, "model_picked", target="cost", model="cost-ols-full",
                  evidence=LEADERBOARD, replaces=pick.number,
                  reason="cost-ols-full ranks first on Validation.")
    record_action(rows, "model_picked", target="late", model="late-baseline-full",
                  evidence=JUDGED, reason="late-baseline-full ranks first on Validation.")
    return rows


def prepare_rows() -> list[LogRow]:
    """The log of a small prepare run: one column a person left out, one they kept."""
    rows: list[LogRow] = []
    for column in ("fax_number", "site"):
        record_action(rows, "proposal_made", column=column, step="column_proposals",
                      reason="The Run file gives what would change.",
                      parameters={"proposal": f"drop:{column}"})
    record_action(rows, "proposal_accepted", by="person", column="fax_number",
                  step="column_proposals", reason="Nobody sends a fax.",
                  parameters={"proposal": "drop:fax_number"})
    record_action(rows, "proposal_rejected", by="person", column="site",
                  step="column_proposals", reason="The sites differ.",
                  parameters={"proposal": "drop:site"})
    return rows


def _published(folder: Path, workflow: str, rows: list[LogRow] | None) -> Path:
    """The folder of a run of `workflow` whose log holds `rows`, with the Report of this Topic
    alone published in it."""
    folder.mkdir()
    if rows is not None:
        write_log(folder / "packet", rows)
    content = starting_run_file(workflow)
    tables = [ArtifactData(id=name, kind="table", title="Scores", caption="Each model's score.",
                           n=2, data=pd.DataFrame({"model": ["ols", "tree"], "miss": [1.5, 2]}))
              for name in (LEADERBOARD, JUDGED)]
    inputs = StepInputs(run_file={**content, report.NOTES_SECTION: {}},
                        earlier={"models": StepResult(artifacts=tables)},
                        study_folder=folder.parent)
    key = topic_key()
    contribution = next(item for item in workflows.WORKFLOWS[workflow].topics
                        if item.key == key)
    plan = report.ReportPlan(context="<p>Orders</p>", links=report.links_of(inputs, []))
    publish(folder, inputs, plan, (contribution,), content, rebuilt=False)
    return folder


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The folder of the small explore run, published. No test changes it."""
    return _published(tmp_path_factory.mktemp("decided") / "run", "explore", explore_rows())


# --- The Topic --------------------------------------------------------------------------------


def test_the_topic_is_named_how_this_run_decided_and_asks_its_question() -> None:
    topic = TOPICS[topic_key()]
    assert topic.question.endswith("?")
    assert re.search(r"\bdecide[ds]?\b|\bwhy\b", topic.question), topic.question


@pytest.mark.parametrize("workflow", workflows.WORKFLOWS)
def test_every_workflow_contributes_the_topic_with_no_condition(workflow: str) -> None:
    key = topic_key()
    contributed = [item for item in workflows.WORKFLOWS[workflow].topics if item.key == key]
    assert len(contributed) == 1
    assert contributed[0].applies is None or contributed[0].applies({})


# --- The table and its filters ----------------------------------------------------------------


def test_the_table_holds_every_row_of_the_log_in_order_with_its_reason(explored: Path) -> None:
    rows = explore_rows()
    shown = table_rows(pages_of(explored))
    assert numbers_of(shown) == [row.number for row in rows]
    for element, row in zip(shown, rows, strict=True):
        assert plain(row.reason) in plain(text_of(element)), row
        assert row.by in text_of(element).lower(), row


@pytest.mark.parametrize("filtered", FILTERS)
def test_each_filter_offers_what_the_log_holds_and_leaves_the_rows_that_match(
        explored: Path, filtered: str) -> None:
    rows = explore_rows()
    roots = pages_of(explored)
    choices = filters_of(roots)[filtered]
    held = {getattr(row, filtered) for row in rows} - {""}
    assert choices[0] == ""
    assert sorted(choices[1:]) == sorted(held)
    shown = table_rows(roots)
    for choice in held:
        kept = [element for element in shown
                if element.attributes.get(f"data-{filtered}") == choice]
        assert numbers_of(kept) == [row.number for row in rows
                                    if getattr(row, filtered) == choice], choice


def test_the_page_has_the_five_filters_and_each_is_labelled(explored: Path) -> None:
    roots = pages_of(explored)
    assert sorted(filters_of(roots)) == sorted(FILTERS)
    labelled = {label.attributes.get("for") for root in roots for label in elements_of(root)
                if label.tag == "label"}
    inside = {id(select) for root in roots for label in elements_of(root)
              if label.tag == "label" for select in elements_of(label)}
    for select in having(roots, "data-filter"):
        assert (id(select) in inside or select.attributes.get("id") in labelled
                or select.attributes.get("aria-label")), select.attributes


def test_the_page_s_script_reads_the_filters_and_the_rows(explored: Path) -> None:
    html = report_checks.topic_path(explored, topic_key()).read_text(encoding="utf-8")
    script = " ".join(re.findall(r"<script>(.*?)</script>", html, re.DOTALL))
    assert "data-filter" in script or "dataset.filter" in script
    assert "'change'" in script or "'input'" in script
    assert "hidden" in script


# --- One model's life -------------------------------------------------------------------------


@pytest.mark.parametrize("model", ["cost-ols-full", "cost-tree-full", "late-logit-full",
                                   "late-knn-full", "late-baseline-full"])
def test_a_model_s_life_holds_every_row_of_its_identifier_in_order(explored: Path, model: str
                                                                   ) -> None:
    """This log holds no fit of `late-knn-full`, only why it was refused."""
    rows = [row for row in explore_rows() if row.model == model]
    assert rows
    life = lives_of(pages_of(explored))[model]
    own = [element for element in life
           if int(element.attributes["data-row"]) in {row.number for row in rows}]
    assert numbers_of(own) == [row.number for row in rows]
    for element, row in zip(own, rows, strict=True):
        assert plain(row.reason) in plain(text_of(element)), row


def test_a_life_holds_no_other_model_s_rows_nor_another_target_s(explored: Path) -> None:
    rows = {row.number: row for row in explore_rows()}
    lives = lives_of(pages_of(explored))
    assert set(lives) == {row.model for row in rows.values() if row.model}
    for model, life in lives.items():
        numbers = numbers_of(life)
        assert numbers == sorted(set(numbers)), model
        target = model.partition("-")[0]
        for number in numbers:
            assert rows[number].model in (model, ""), (model, number)
            assert rows[number].target in (target, ""), (model, number)


def test_a_step_a_later_row_overruled_says_which_one(explored: Path) -> None:
    rows = explore_rows()
    lives = lives_of(pages_of(explored))
    overruled = [(rows[row.replaces - 1], row) for row in rows if row.replaces is not None]
    assert overruled
    for old, new in overruled:
        (step,) = [element for element in lives[old.model]
                   if element.attributes["data-row"] == str(old.number)]
        said = plain(text_of(step)).replace(plain(old.reason), "")
        assert re.search(rf"\brow {new.number}\b", said, re.IGNORECASE), said


def test_a_life_ends_at_its_target_s_leaderboard_where_the_run_has_one(explored: Path) -> None:
    lives = {life.attributes["data-life"]: life
             for life in having(pages_of(explored), "data-life")}
    ending = "Its place, where it has a rank, is on the Leaderboard"
    assert ending in plain(text_of(lives["cost-ols-full"]))
    # This run's packet holds no Leaderboard of `late`.
    assert ending not in plain(text_of(lives["late-logit-full"]))


def test_each_step_of_a_life_links_its_evidence(explored: Path) -> None:
    folder = report_checks.publication_folder(explored)
    rows = {row.number: row for row in explore_rows()}
    linked = 0
    for life in lives_of(pages_of(explored)).values():
        for element in life:
            evidence = rows[int(element.attributes["data-row"])].evidence
            if evidence:
                hrefs = {link.attributes["href"] for link in elements_of(element)
                         if link.tag == "a"
                         and link.attributes.get("data-artifact") == evidence}
                assert hrefs, element.attributes
                assert all((folder / href).is_file() for href in hrefs), hrefs
                linked += 1
    assert linked


# --- What the page opens on -------------------------------------------------------------------


def _opening_of(run_folder: Path) -> str:
    """What the page's article says before the first filter."""
    said: list[str] = []

    def read(element: Element) -> bool:
        """Add the text under `element`; whether the first filter was reached."""
        for child in element.children:
            if isinstance(child, str):
                said.append(child)
            elif "data-filter" in child.attributes or read(child):
                return True
        return False

    first = pages_of(run_folder)[0]
    (article,) = [element for element in elements_of(first) if element.tag == "article"]
    assert read(article), "the page's article has no filter"
    return plain(" ".join(said))


def test_the_page_opens_on_the_model_picked_for_each_target_and_what_was_left_out(
        explored: Path) -> None:
    opening = _opening_of(explored)
    rows = explore_rows()
    asked_first = {"model_picked", "model_dropped", "model_refused", "model_unranked",
                   "predictor_removed", "dataset_left_out"}
    for row in standing_rows(rows):
        if row.action in asked_first:
            assert plain(row.reason) in opening, row
    overruled = [row for row in rows if row not in standing_rows(rows)]
    assert overruled
    for row in overruled:
        assert plain(row.reason) not in opening, row


def test_a_column_a_person_left_out_is_named_first_with_who_and_why(tmp_path: Path) -> None:
    opening = _opening_of(_published(tmp_path / "run", "prepare", prepare_rows()))
    assert "fax_number" in opening and "Nobody sends a fax." in opening
    assert "person" in opening.lower()
    # The person kept this one.
    assert "The sites differ." not in opening


def test_a_pruning_answer_names_the_column_it_dropped_and_not_the_one_it_kept(tmp_path: Path
                                                                              ) -> None:
    rows: list[LogRow] = []
    record_action(rows, "proposal_accepted", by="person", step="collinearity", target="cost",
                  parameters={"proposal": "prune:cost:depot,hub", "columns_dropped": ["hub"]},
                  reason="The hub is where the depot is.")
    record_action(rows, "proposal_changed", by="person", step="collinearity", target="cost",
                  parameters={"proposal": "prune:cost:rain,wet", "new_value": ["rain"]},
                  reason="Rain is measured.")
    opening = _opening_of(_published(tmp_path / "run", "explore", rows))
    assert "hub , Target cost, Proposal prune:cost:depot,hub, proposal accepted" in opening
    assert ('prune:cost:rain,wet , Target cost, proposal changed, new value ["rain"], '
            'the columns to keep') in opening


def test_a_pruned_column_is_said_to_leave_the_pruned_list_alone(tmp_path: Path) -> None:
    # Accepting a pruning Proposal only makes the pruned list: the model picked can read the
    # column all the same.
    rows: list[LogRow] = []
    record_action(rows, "proposal_accepted", by="person", step="collinearity", target="cost",
                  parameters={"proposal": "prune:cost:depot,hub", "columns_dropped": ["hub"]},
                  reason="The hub is where the depot is.")
    opening = _opening_of(_published(tmp_path / "pruned", "explore", rows))
    assert "pruned list" in opening
    assert "can still read" in opening
    # A column dropped from the dataset is left out of every model.
    dropped = _opening_of(_published(tmp_path / "dropped", "prepare", prepare_rows()))
    assert "fax_number" in dropped
    assert "pruned list" not in dropped


def test_a_dropped_column_has_the_toolbox_s_reason_beside_the_person_s_answer(
        tmp_path: Path) -> None:
    rows = prepare_rows()
    record_action(rows, "column_left_out", by="person", column="fax_number",
                  evidence=LEADERBOARD, parameters={"proposal": "drop:fax_number"},
                  reason="It holds one value or none.")
    opening = _opening_of(_published(tmp_path / "run", "prepare", rows))
    assert ("fax_number , column left out, by the person, row 5, and proposal accepted, by the "
            "person, row 3: It holds one value or none. Nobody sends a fax.") in opening
    assert opening.count("It holds one value or none.") == 1


def test_the_rows_a_cleaning_script_dropped_are_listed_by_count_and_script(tmp_path: Path
                                                                           ) -> None:
    rows: list[LogRow] = []
    for script, rows_out in (("orders-1.py", 93), ("sites-1.py", 100)):
        source = script.replace("-1.py", ".csv")
        record_action(rows, "cleaning_script_run", by="person",
                      reason="The Run file names this Cleaning script.",
                      parameters={"script": script, "sha256": "ab", "source": source,
                                  "rows_in": 100, "rows_out": rows_out, "columns_added": [],
                                  "columns_removed": [], "columns_changed": []})
    opening = _opening_of(_published(tmp_path / "run", "prepare", rows))
    assert ("orders-1.py , cleaning script run, 7 rows dropped from orders.csv, by the person, "
            "row 1") in opening
    # The other one dropped none.
    assert "sites-1.py" not in opening


def test_the_page_opens_on_each_dataset_columns_were_read_from(tmp_path: Path) -> None:
    """A join is a choice that every model rests on, so the page says it before the table."""
    rows: list[LogRow] = []
    record_action(rows, "link_used", by="person", dataset="clean-bakes-1", evidence=JUDGED,
                  parameters={"keys": ["order_id"], "columns": {
                      "oven_temp": "bakes_oven_temp_last_by_order_id"},
                      "known_at": "baked_at"},
                  reason="Its rows are matched to the Target's by order_id.")
    opening = _opening_of(_published(tmp_path / "run", "explore", rows))
    assert "clean-bakes-1" in opening
    assert "Its rows are matched to the Target's by order_id." in opening
    assert "by the person, row 1" in opening


def _choice_rows() -> list[LogRow]:
    """The log of a run whose choices leave columns out in each way a run can: what the Run file
    doesn't offer, a Family's list, k-nearest neighbours' own, and the rote features."""
    rows: list[LogRow] = []
    record_action(rows, "columns_not_offered", by="person", target="cost",
                  dataset="clean-orders-1", parameters={"columns": ["fax", "late"]},
                  reason="The Run file's Objective doesn't name them as Predictors of cost.")
    record_action(rows, "search_option_chosen", target="cost", answer="off",
                  evidence=LEADERBOARD, reason="It chose to go without them.",
                  parameters={"stage": "rote_features", "stand_in": "ols",
                              "compared_with": ["on"], "columns_left_out": ["day_month"]})
    record_action(rows, "predictor_list_chosen", target="cost", answer="pruned",
                  evidence=LEADERBOARD, reason="The linear Family's best fit is on it.",
                  parameters={"stage": "family_predictors", "family": "linear",
                              "compared_with": ["full"], "columns_left_out": ["hub"]})
    record_action(rows, "predictor_list_chosen", target="cost", answer="relief",
                  evidence=LEADERBOARD, reason="Its loss was the smallest.",
                  parameters={"stage": "knn_predictors", "stand_in": "knn",
                              "compared_with": ["full"], "columns_left_out": ["depot", "hub"]})
    record_action(rows, "predictor_list_chosen", target="cost", answer="full",
                  evidence=LEADERBOARD, reason="No other list was shown better.",
                  parameters={"stage": "family_predictors", "family": "forests",
                              "compared_with": ["pruned"], "columns_left_out": []})
    return rows


def test_each_column_a_choice_left_out_is_named_first_with_whose_choice_it_was(
        tmp_path: Path) -> None:
    opening = _opening_of(_published(tmp_path / "run", "explore", _choice_rows()))
    assert ("fax and late , Target cost, columns not offered, by the person, row 1: The Run "
            "file's Objective doesn't name them") in opening
    assert ("day_month , Target cost, for ols and the models that take its choice, search "
            "option chosen, chosen: off, by the Toolbox, row 2: ") in opening
    assert ("hub , Target cost, for the linear Family, predictor list chosen, chosen: pruned, "
            "by the Toolbox, row 3: ") in opening
    assert "depot and hub , Target cost, for knn, predictor list chosen, " in opening
    assert "Another model can still read it." in opening
    # This Family's list leaves nothing out.
    assert "No other list was shown better." not in opening


def test_the_column_filter_finds_each_row_that_leaves_the_column_out(tmp_path: Path) -> None:
    roots = pages_of(_published(tmp_path / "run", "explore", _choice_rows()))
    assert filters_of(roots)["column"] == ["", "day_month", "depot", "fax", "hub", "late"]
    named = {int(row.attributes["data-row"]): json.loads(row.attributes["data-columns"])
             for row in table_rows(roots) if "data-columns" in row.attributes}
    assert named == {1: ["fax", "late"], 2: ["day_month"], 3: ["hub"], 4: ["depot", "hub"]}
    assert all("depot" in text_of(row) for row in table_rows(roots)
               if "depot" in row.attributes.get("data-columns", ""))
    html = page.LOG_FILTERS_SCRIPT
    assert "dataset.columns" in html and "'column'" in html


def test_a_model_dropped_and_unranked_is_one_line_with_both_reasons(tmp_path: Path) -> None:
    rows: list[LogRow] = []
    record_action(rows, "model_unranked", target="late", model="late-ols-full",
                  evidence=JUDGED, reason="It has no rank, since the search dropped its model.")
    # A choice made again can come after what followed from it.
    record_action(rows, "model_dropped", target="late", model="late-ols-full", evidence=JUDGED,
                  parameters={"gain": -0.02, "gain_low": -0.05, "gain_high": 0.01},
                  reason="Its gain's interval holds 0.")
    opening = _opening_of(_published(tmp_path / "run", "explore", rows))
    assert ("late-ols-full , Target late, model dropped, by the Toolbox, row 2, and model "
            "unranked, by the Toolbox, row 1: Its gain's interval holds 0. It has no rank, "
            "since the search dropped its model.") in opening
    assert opening.count("late-ols-full ,") == 1


def test_a_pick_for_a_class_names_the_class(tmp_path: Path) -> None:
    rows: list[LogRow] = []
    for label in ("Low", "High"):
        record_action(rows, "model_picked", target="cost", model="cost-ols-full",
                      evidence=LEADERBOARD, parameters={"class": label},
                      reason=f"For the class {label}, it ranks first.")
    opening = _opening_of(_published(tmp_path / "run", "explore", rows))
    for label in ("Low", "High"):
        assert f"Target cost, class {label}, model picked" in opening


def test_a_picked_model_and_its_life_have_its_number_and_full_name(tmp_path: Path) -> None:
    rows = explore_rows()
    named = next(row for row in standing_rows(rows)
                 if row.action == "model_fitted" and row.model == "cost-ols-full")
    named.parameters.update(fit=12, full_name="Least squares for cost on every Predictor")
    run_folder = _published(tmp_path / "run", "explore", rows)
    name = "Model 12: Least squares for cost on every Predictor"
    assert f"cost-ols-full ({name}), Target cost" in _opening_of(run_folder)
    (life,) = [each for each in having(pages_of(run_folder), "data-life")
               if each.attributes["data-life"] == "cost-ols-full"]
    assert plain(text_of(life)).startswith(name)


def test_a_life_opens_on_its_settings_those_changed_first_and_the_score_that_ranks_it(
        tmp_path: Path) -> None:
    rows: list[LogRow] = explore_rows()[:7]
    record_action(rows, "model_fitted", target="cost", model="cost-knn-full", reason="Fitted.",
                  parameters={"row": "gradient_boosting", "predictor_set": "full",
                              "predictors": ["depot"], "rows_read": {"training": 9},
                              "settings": {"iterations": 100, "leaves": 7},
                              "class_balance": "none", "straightened": [],
                              "preparation": "as_is", "reads_interactions": False,
                              "filled": [], "run_made_predictors": False})
    record_action(rows, "model_dropped", target="cost", model="cost-knn-full", evidence=JUDGED,
                  parameters={"gain": -0.0003, "gain_low": -0.05, "gain_high": 0.01},
                  reason="Dropped.")
    record_action(rows, "model_scored", target="cost", model="cost-knn-full",
                  evidence=LEADERBOARD, reason="Scored.",
                  parameters={"part": "validation", "scores": [
                      {"part": "validation", "measure": f"{name}{end}", "value": value}
                      for name in ("p90_error", "median_error")
                      for end, value in (("", 5.0), ("_low", 4.0), ("_high", 6.0))]})
    (life,) = having(pages_of(_published(tmp_path / "run", "explore", rows)), "data-life")
    said = plain(text_of(life))
    opening = said[:said.index("model fitted")]
    assert "Reads: depot" in opening
    assert ("Settings: 7 leaves a tree (the default is 31); at the default, 100 iterations"
            in opening)
    assert "Score that ranks it, on Validation: median error 5 (interval 4 to 6)" in opening
    assert "−0.0003 (interval −0.05 to 0.01)" in opening
    # The parameters by their names in the log stay, folded.
    assert "Its parameters" in said and "predictor_set: full" in said


# --- It reads the log and adds nothing --------------------------------------------------------


def test_every_sentence_of_a_row_is_the_log_s_reason_or_its_action_s_meaning(explored: Path
                                                                             ) -> None:
    rows = {row.number: row for row in explore_rows()}
    roots = pages_of(explored)
    elements = [*table_rows(roots), *(each for life in lives_of(roots).values()
                                      for each in life)]
    assert elements
    for element in elements:
        row = rows[int(element.attributes["data-row"])]
        said = plain(text_of(element))
        for given in (row.reason, run_log.ACTIONS[row.action].meaning):
            said = said.replace(plain(given), " ")
        assert re.search(r"\w\.(?:\s|$)", said) is None, said


def test_the_page_gives_the_meaning_of_each_action_it_shows(explored: Path) -> None:
    said = plain(" ".join(text_of(root) for root in pages_of(explored)))
    for action in {row.action for row in explore_rows()}:
        assert plain(run_log.ACTIONS[action].meaning) in said, action


# --- What the log doesn't hold ----------------------------------------------------------------


@pytest.mark.parametrize("workflow", workflows.WORKFLOWS)
def test_each_workflow_s_page_shows_its_log_and_what_the_log_leaves_out(
        tmp_path: Path, workflow: str) -> None:
    rows = explore_rows() if workflow == "explore" else prepare_rows()
    folder = _published(tmp_path / "run", workflow, rows)
    assert how_this_run_decided_problems(folder, workflow) == []


def test_a_run_with_no_log_still_publishes_and_says_it_has_none(tmp_path: Path) -> None:
    folder = _published(tmp_path / "run", "explore", None)
    text = report_checks.published_text(folder)
    assert "holds no run log" in text and "before the run log was added" in text
    assert "data-life=" not in text and "<select data-filter=" not in text
    assert report_checks.problems_in_report(folder / report_checks.OVERVIEW,
                                            is_effects=False) == []


# --- The page's rules -------------------------------------------------------------------------


def test_the_page_passes_the_report_s_rules_and_loads_nothing_from_outside(explored: Path
                                                                           ) -> None:
    """The offline policy and the page rules, on a log that holds a name with markup in it."""
    assert pages_of(explored)
    assert report_checks.problems_in_report(explored / report_checks.OVERVIEW,
                                            is_effects=False) == []


@pytest.mark.parametrize("view", page.VIEWS)
def test_every_view_shows_each_model_picked_and_dropped(explored: Path, view: str) -> None:
    html = report_checks.topic_path(explored, topic_key()).read_text(encoding="utf-8")
    shown = plain(text_of(report_checks.in_view(html, view)))
    for row in standing_rows(explore_rows()):
        if row.action in ("model_picked", "model_dropped"):
            assert plain(row.reason) in shown, row


# --- At size ----------------------------------------------------------------------------------


def test_a_log_of_hundreds_of_rows_keeps_one_table_and_every_life(tmp_path: Path) -> None:
    """The example Study's searched run logs 377 rows."""
    rows = explore_rows()
    for number in range(350):
        _fitted(rows, "cost", f"cost-ols-searched-{number + 1}", "Fitted once more.")
    folder = _published(tmp_path / "run", "explore", rows)
    assert how_this_run_decided_problems(folder, "explore") == []
    roots = pages_of(folder)
    # The filters work on the page they are on, so the whole table is on that one.
    (with_filters,) = [root for root in roots if having([root], "data-filter")]
    assert len(table_rows([with_filters])) == len(table_rows(roots))


def _topic_of(models: int) -> Callable[[], object]:
    """The job that writes the Topic of a log of `models` fits, each of a model of its own."""
    rows: list[LogRow] = []
    for number in range(models):
        _fitted(rows, "cost", f"cost-ols-searched-{number + 1}", "Fitted once.")
    inputs = StepInputs(run_file=starting_run_file("explore"), earlier={},
                        study_folder=Path("study"))
    links = replace(report.links_of(inputs, []), workflow="explore", log=rows)
    return lambda: how_this_run_decided(inputs, links)


@pytest.mark.scaling
def test_the_topic_s_time_follows_the_log_s_rows() -> None:
    scaling.check_time_scales(_topic_of, (1_000, 2_000))


@pytest.mark.scaling
def test_the_topic_s_memory_follows_the_log_s_rows() -> None:
    """The page holds the whole log, so its memory grows with the rows, and no faster."""
    smaller, larger = (scaling.peak_bytes_of(_topic_of(count)) for count in (1_000, 2_000))
    assert larger <= 2.5 * smaller
