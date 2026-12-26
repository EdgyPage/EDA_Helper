"""Lineage, `eda_helper/run_log/lineage.py`: every final Predictor's steps back to its Raw
data columns (v1-16 Q104, v1-14 Q98 and Q100, v1-13).

Each test plays the runner on synthetic change records, Proposals and Decisions made here, and
on a Clean dataset's folder in `tmp_path`: price and qty arrive as Raw data strings, are cast,
log_price and revenue are made from them, and log_revenue from revenue.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from eda_helper.run_log import lineage
from eda_helper.records import (
    ChangeRecord,
    CleaningScriptRecord,
    Decision,
    LineageEntry,
    Proposal,
    StepResult,
)
from eda_helper.refusals import Refused


def change_record(column: str, raw_columns: list[str], /, **fields: object) -> ChangeRecord:
    """A complete change record for `column`, made from `raw_columns`, with any field,
    `raw_columns` among them, replaced by `fields`."""
    values = {"column": column, "raw_columns": raw_columns,
              "reason": f"{column} is wanted as a number.", "artifact_id": f"table:{column}",
              "proposal_id": f"change:{column}"}
    values.update(fields)
    return ChangeRecord(**values)


def accepted(proposal_id: str, *, made_in_bulk: bool = False) -> Decision:
    """An accept Decision for `proposal_id`."""
    return Decision(proposal_id=proposal_id, answer="accept", reason="", date="2026-12-03",
                    made_in_bulk=made_in_bulk)


def entry(column: str, step: str, raw_columns: list[str]) -> LineageEntry:
    """A Lineage entry for `column` made by `step` from `raw_columns`."""
    return LineageEntry(column=column, step=step, reason=f"why {column}",
                        raw_columns=raw_columns, artifact_id=f"table:{column}",
                        decision_id=f"change:{column}")


def the_example_lineage() -> list[LineageEntry]:
    """price and qty cast; log_price from price; qty's transform declined; revenue from price
    and qty; log_revenue from revenue."""
    found: list[LineageEntry] = []
    for made in (entry("price", "type_proposals", ["price"]),
                 entry("qty", "type_proposals", ["qty"]),
                 entry("log_price", "transform_proposals", ["price"]),
                 LineageEntry(column="qty", step="transform_proposals",
                              reason="Its skew is small.", raw_columns=["qty"],
                              decision_id="transform:qty", left_as_it_was=True),
                 entry("revenue", "column_proposals", ["price", "qty"]),
                 entry("log_revenue", "transform_proposals", ["revenue"])):
        lineage.add_lineage_entry(found, made)
    return found


# --- The check the runner uses ----------------------------------------------------------------


def raw_columns() -> dict[str, pd.Series]:
    """Two Raw data columns, as strings."""
    return {"price": pd.Series(["1.5", "2.0", "4.25"]), "qty": pd.Series(["3", "1", "2"])}


def test_a_step_that_adds_a_column_without_a_change_record_is_refused() -> None:
    before = raw_columns()
    after = {**before, "revenue": pd.Series([4.5, 2.0, 8.5])}
    with pytest.raises(Refused) as refused:
        lineage.check_change_records("column_proposals", before, after, [])
    message = str(refused.value)
    assert "column_proposals" in message
    assert "revenue" in message
    assert "change record" in message


def test_a_step_that_changes_a_column_without_a_change_record_is_refused() -> None:
    before = raw_columns()
    after = {**before, "price": pd.Series([1.5, 2.0, 4.25])}
    with pytest.raises(Refused, match="price"):
        lineage.check_change_records("type_proposals", before, after, [])


def test_a_step_with_a_change_record_for_each_new_or_changed_column_passes() -> None:
    before = raw_columns()
    after = {**before, "price": pd.Series([1.5, 2.0, 4.25]),
             "revenue": pd.Series([4.5, 2.0, 8.5])}
    records = [change_record("price", ["price"]), change_record("revenue", ["price", "qty"])]
    lineage.check_change_records("type_proposals", before, after, records)


def test_a_column_left_unchanged_needs_no_change_record() -> None:
    before = raw_columns()
    after = {name: column.copy() for name, column in before.items()}
    lineage.check_change_records("raw_data_profile", before, after, [])


def test_only_the_columns_without_a_record_are_named() -> None:
    before = raw_columns()
    after = {**before, "price": pd.Series([1.5, 2.0, 4.25]),
             "revenue": pd.Series([4.5, 2.0, 8.5])}
    with pytest.raises(Refused) as refused:
        lineage.check_change_records("type_proposals", before, after,
                                     [change_record("price", ["price"])])
    assert "revenue" in str(refused.value)
    assert "price (" not in str(refused.value)


@pytest.mark.parametrize(("field", "value", "said"), [
    ("reason", " ", "reason"),
    ("artifact_id", "", "Artifact"),
    ("proposal_id", "", "Proposal"),
    ("raw_columns", [], "no columns it is made from"),
])
def test_a_change_record_missing_a_part_is_refused(field: str, value: object,
                                                   said: str) -> None:
    before = raw_columns()
    after = {**before, "revenue": pd.Series([4.5, 2.0, 8.5])}
    record = change_record("revenue", ["price", "qty"], **{field: value})
    with pytest.raises(Refused, match=said):
        lineage.check_change_records("column_proposals", before, after, [record])


# --- Adding entries ---------------------------------------------------------------------------


def test_an_entry_is_added_at_the_end() -> None:
    found = [entry("price", "type_proposals", ["price"])]
    lineage.add_lineage_entry(found, entry("qty", "type_proposals", ["qty"]))
    assert [made.column for made in found] == ["price", "qty"]


def test_an_entry_without_its_reason_is_refused() -> None:
    blank = LineageEntry(column="price", step="type_proposals", reason="  ",
                         raw_columns=["price"])
    with pytest.raises(Refused, match="reason"):
        lineage.add_lineage_entry([], blank)


def test_an_entry_without_its_raw_data_columns_is_refused() -> None:
    rootless = LineageEntry(column="price", step="type_proposals", reason="why",
                            raw_columns=[])
    with pytest.raises(Refused, match="Raw data columns"):
        lineage.add_lineage_entry([], rootless)


def test_an_entry_from_a_change_record_carries_its_reason_artifact_and_decision() -> None:
    record = change_record("revenue", ["price", "qty"])
    made = lineage.lineage_entry_of(record, "column_proposals", accepted("change:revenue"))
    assert made == LineageEntry(column="revenue", step="column_proposals",
                                reason=record.reason, raw_columns=["price", "qty"],
                                artifact_id="table:revenue", decision_id="change:revenue")


def test_an_entry_accepted_in_bulk_is_marked() -> None:
    record = change_record("price", ["price"])
    made = lineage.lineage_entry_of(record, "type_proposals",
                                    accepted("change:price", made_in_bulk=True))
    assert made.accepted_in_bulk


def test_an_entry_needs_the_decision_on_its_own_proposal() -> None:
    with pytest.raises(ValueError, match="change:qty"):
        lineage.lineage_entry_of(change_record("price", ["price"]), "type_proposals",
                                 accepted("change:qty"))


def test_a_change_its_decision_rejected_is_a_bug() -> None:
    rejected = Decision(proposal_id="change:price", answer="reject", reason="no",
                        date="2026-12-03")
    with pytest.raises(ValueError, match="reject"):
        lineage.lineage_entry_of(change_record("price", ["price"]), "type_proposals",
                                 rejected)


# --- Left as it was ---------------------------------------------------------------------------


def a_transform_proposal() -> Proposal:
    """A Proposal to log-transform price and qty."""
    return Proposal(id="transform:log", step="transform_proposals", columns=["price", "qty"],
                    change={"transform": "log"}, evidence="Both are skewed to the right.",
                    artifact_ids=["graph:skew"])


def test_a_declined_proposal_leaves_each_column_as_it_was_with_the_decision_s_reason() -> None:
    declined = Decision(proposal_id="transform:log", answer="reject",
                        reason="Kept in dollars for the business.", date="2026-12-03")
    made = lineage.left_as_it_was_entries(a_transform_proposal(), declined)
    assert made == [
        LineageEntry(column=column, step="transform_proposals",
                     reason="Kept in dollars for the business.", raw_columns=[column],
                     artifact_id="graph:skew", decision_id="transform:log",
                     left_as_it_was=True)
        for column in ("price", "qty")
    ]


def test_a_declined_proposal_without_a_reason_says_none_was_given() -> None:
    declined = Decision(proposal_id="transform:log", answer="reject", reason="",
                        date="2026-12-03")
    made = lineage.left_as_it_was_entries(a_transform_proposal(), declined)
    assert "no reason was given" in made[0].reason
    lineage.add_lineage_entry([], made[0])


def test_only_a_rejected_proposal_leaves_a_column_as_it_was() -> None:
    with pytest.raises(ValueError, match="reject"):
        lineage.left_as_it_was_entries(a_transform_proposal(), accepted("transform:log"))


# --- Back to the Raw data columns -------------------------------------------------------------


def test_a_predictor_s_lineage_runs_back_through_a_transform_a_combination_and_casts() -> None:
    found = the_example_lineage()
    steps = [(made.column, made.step, made.left_as_it_was)
             for made in lineage.lineage_of(found, "log_revenue")]
    assert steps == [("price", "type_proposals", False), ("qty", "type_proposals", False),
                     ("qty", "transform_proposals", True),
                     ("revenue", "column_proposals", False),
                     ("log_revenue", "transform_proposals", False)]


def test_a_predictor_s_raw_data_columns_are_where_its_lineage_starts() -> None:
    found = the_example_lineage()
    assert lineage.raw_columns_of(found, "log_revenue") == ["price", "qty"]
    assert lineage.raw_columns_of(found, "log_price") == ["price"]
    assert lineage.raw_columns_of(found, "price") == ["price"]


def test_a_column_no_step_touched_is_its_own_raw_data_column() -> None:
    found = the_example_lineage()
    assert lineage.lineage_of(found, "site") == []
    assert lineage.raw_columns_of(found, "site") == ["site"]


def test_a_column_left_as_it_was_after_another_was_made_from_it_isn_t_in_that_one_s_lineage(
) -> None:
    found = [entry("price", "type_proposals", ["price"]),
             entry("log_price", "transform_proposals", ["price"]),
             LineageEntry(column="price", step="transform_proposals", reason="kept",
                          raw_columns=["price"], left_as_it_was=True)]
    assert [made.column for made in lineage.lineage_of(found, "log_price")] == [
        "price", "log_price"]


# --- lineage.json -----------------------------------------------------------------------------


def a_cleaning_script() -> CleaningScriptRecord:
    """The record of one Cleaning script run on the orders Raw data."""
    return CleaningScriptRecord(file_name="orders-1.py", script_hash="ab" * 32,
                                raw_source="orders", rows_in=10, rows_out=9,
                                columns_added=["region"], columns_removed=["junk"],
                                columns_changed=["price"])


def test_the_lineage_reads_back_as_it_was_written(tmp_path: Path) -> None:
    found = the_example_lineage()
    found[0] = dataclasses.replace(found[0], accepted_in_bulk=True)
    written = lineage.write_lineage(tmp_path, found, [a_cleaning_script()])
    assert written == tmp_path / "lineage.json"
    assert lineage.read_lineage(tmp_path) == (found, [a_cleaning_script()])


def test_lineage_json_holds_every_entry_and_each_cleaning_script_s_hash(tmp_path: Path) -> None:
    lineage.write_lineage(tmp_path, the_example_lineage(), [a_cleaning_script()])
    saved = json.loads((tmp_path / "lineage.json").read_text(encoding="utf-8"))
    assert [made["column"] for made in saved["entries"]] == [
        "price", "qty", "log_price", "qty", "revenue", "log_revenue"]
    assert saved["entries"][4]["raw_columns"] == ["price", "qty"]
    assert saved["entries"][4]["decision_id"] == "change:revenue"
    assert saved["entries"][4]["artifact_id"] == "table:revenue"
    assert saved["cleaning_scripts"][0]["script_hash"] == "ab" * 32


def test_lineage_json_is_written_the_toolbox_s_one_way(tmp_path: Path) -> None:
    # Indented one space, each character as it is: the way every JSON file is written.
    lineage.write_lineage(tmp_path, the_example_lineage(), [a_cleaning_script()])
    text = (tmp_path / "lineage.json").read_text(encoding="utf-8")
    assert text.startswith('{\n "entries": [\n  {\n   "column": "price",\n')
    assert text.endswith("\n}")


def test_a_clean_dataset_without_lineage_json_is_refused(tmp_path: Path) -> None:
    with pytest.raises(Refused, match="lineage.json"):
        lineage.read_lineage(tmp_path)


def test_a_lineage_json_that_can_t_be_read_is_refused(tmp_path: Path) -> None:
    (tmp_path / "lineage.json").write_text('{"entries": [{"column": ', encoding="utf-8")
    with pytest.raises(Refused, match="lineage.json"):
        lineage.read_lineage(tmp_path)


# --- A Cleaning script's hash -----------------------------------------------------------------


def test_a_cleaning_script_s_hash_is_the_sha256_of_its_file(tmp_path: Path) -> None:
    script = tmp_path / "orders-1.py"
    script.write_bytes(b"def clean(chunk):\n    return chunk\n")
    first = lineage.script_hash_of(script)
    assert first == hashlib.sha256(script.read_bytes()).hexdigest()
    script.write_bytes(b"def clean(chunk):\n    return chunk.dropna()\n")
    assert lineage.script_hash_of(script) != first


# --- One run's Lineage, from its steps' results -----------------------------------------------


def test_lineage_json_is_the_shape_lineage_json_holds(tmp_path: Path) -> None:
    lineage.write_lineage(tmp_path, the_example_lineage(), [a_cleaning_script()])
    saved = json.loads((tmp_path / "lineage.json").read_text(encoding="utf-8"))
    assert lineage.lineage_json_of(the_example_lineage(), [a_cleaning_script()]) == saved


def decision_json(answer: str, reason: str = "") -> dict[str, object]:
    """A Decision as the Run file's `decisions` holds it, under its Proposal's id."""
    return {"answer": answer, "reason": reason, "date": "2026-12-03", "new_value": None,
            "made_in_bulk": False, "stale": False}


def two_steps() -> dict[str, StepResult]:
    """A cast of price, accepted; a transform of qty, rejected; a step's own entry; and a
    Cleaning script, in the order the steps ran."""
    cast = StepResult(change_records=[change_record("price", ["price"])],
                      proposals=[proposal("change:price", ["price"])],
                      cleaning_scripts=[a_cleaning_script()])
    transform = StepResult(proposals=[proposal("transform:qty", ["qty"])],
                           lineage_entries=[entry("revenue", "prune", ["price", "qty"])])
    return {"type_proposals": cast, "transform_proposals": transform}


def proposal(proposal_id: str, columns: list[str]) -> Proposal:
    """A Proposal `proposal_id` to change `columns`."""
    return Proposal(id=proposal_id, step="a_step", columns=columns, change={}, evidence="")


def test_a_run_s_lineage_is_each_step_s_entries_in_order_with_its_cleaning_scripts() -> None:
    decisions = {"change:price": decision_json("accept"),
                 "transform:qty": decision_json("reject", "Its skew is small.")}
    found, scripts = lineage.run_lineage_of(two_steps(), decisions)
    assert [(made.column, made.step, made.left_as_it_was) for made in found] == [
        ("price", "type_proposals", False), ("qty", "a_step", True),
        ("revenue", "prune", False)]
    assert found[1].reason == "Its skew is small."
    assert scripts == [a_cleaning_script()]


def test_a_rejected_proposal_that_changes_no_column_leaves_nothing_as_it_was() -> None:
    decisions = {"change:price": decision_json("accept"),
                 "transform:qty": decision_json("reject")}
    found, _ = lineage.run_lineage_of(two_steps(), decisions,
                                      changing_no_column=("transform:qty",))
    assert [made.column for made in found] == ["price", "revenue"]


def test_a_stale_rejection_leaves_nothing_as_it_was() -> None:
    decisions = {"change:price": decision_json("accept"),
                 "transform:qty": {**decision_json("reject"), "stale": True}}
    found, _ = lineage.run_lineage_of(two_steps(), decisions)
    assert [made.column for made in found] == ["price", "revenue"]


@pytest.mark.parametrize(("answer", "stale", "answers", "expected"), [
    ("accept", False, lineage.GOING_AHEAD, True),
    ("change", False, lineage.GOING_AHEAD, True),
    ("reject", False, lineage.GOING_AHEAD, False),
    ("accept", True, lineage.GOING_AHEAD, False),
    ("change", False, ("accept",), False),
])
def test_a_decision_stands_when_not_stale_and_answered_as_named(
        answer: str, stale: bool, answers: tuple[str, ...], expected: bool) -> None:
    decisions = {"drop:price": {**decision_json(answer), "stale": stale}}
    assert lineage.stands(lineage.decision_in(decisions, "drop:price"), answers) is expected


def test_no_decision_never_stands() -> None:
    assert not lineage.stands(lineage.decision_in({}, "drop:price"))


@pytest.mark.parametrize(("held", "expected"), [
    ({}, True),
    ({"drop:price": {**decision_json("accept"), "stale": True}}, True),
    ({"drop:price": {**decision_json("reject"), "stale": True}}, True),
    ({"drop:price": decision_json("accept")}, False),
    ({"drop:price": decision_json("change")}, False),
    ({"drop:price": decision_json("reject")}, False),
])
def test_a_proposal_is_open_while_its_decision_is_missing_or_stale(
        held: dict[str, dict[str, object]], expected: bool) -> None:
    assert lineage.is_open(lineage.decision_in(held, "drop:price")) is expected


def test_standing_ids_under_a_prefix_keep_the_run_files_order() -> None:
    decisions = {"leave_out:late:b": decision_json("change"),
                 "leave_out:late:a": decision_json("accept"),
                 "leave_out:late:c": {**decision_json("accept"), "stale": True},
                 "leave_out:early:d": decision_json("accept"),
                 "leave_out:late:e": decision_json("reject")}
    assert lineage.standing_ids_under(decisions, "leave_out:late:") == ["b", "a"]
    assert lineage.standing_ids_under(decisions, "leave_out:late:", ("accept",)) == ["a"]
