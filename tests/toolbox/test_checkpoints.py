"""Checkpoints, `eda_helper/checkpoints.py`: what each step of a run saves, so a run that stops
or crashes resumes where it got to (v1-14 Q97).

Each test plays the runner on a run folder in `tmp_path`, with steps named here and synthetic
results, never a Workflow's real steps: it works out each step's fingerprint as the runner
will, saves checkpoints, and asks which steps a run would run next.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import checkpoints
from eda_helper.records import (
    ArtifactData,
    ChangeRecord,
    Claim,
    CleaningScriptRecord,
    LedgerEntry,
    LineageEntry,
    Proposal,
    RunSummaryRow,
    Sample,
    StepResult,
)
from eda_helper.refusals import Refused


def every_kind_of_table() -> pd.DataFrame:
    """A small table with one column of each kind an Artifact's table may hold, and a named
    index of text."""
    return pd.DataFrame(
        {
            "count": np.array([3, 1, 4], dtype="int64"),
            "small count": np.array([1, 5, 9], dtype="int8"),
            "mean": [2.5, float("nan"), -0.0],
            "share": np.array([0.1, 0.2, 0.3], dtype="float32"),
            "late": [True, False, True],
            "site": ["north", None, "east"],
            "note": np.array(["a", None, 1.5], dtype=object),
            "size": pd.Categorical(["small", "large", None], categories=["small", "large"],
                                   ordered=True),
            "first day": pd.to_datetime(["2024-01-01 00:00", None, "2025-12-31 06:30"]),
            "gap": pd.to_timedelta(["1 day", "2 hours", None]),
            "staff": pd.array([4, None, 7], dtype="Int64"),
            "label": pd.array(["a", None, "c"], dtype="string"),
            "checked": pd.array([True, None, False], dtype="boolean"),
        },
        index=pd.Index(["first", "second", "third"], name="row"),
    )


def every_kind_of_result() -> StepResult:
    """A StepResult holding every record a step returns, with every field set away from its
    default."""
    return StepResult(
        proposals=[Proposal(id="type:order_date", step="type_proposals", columns=["order_date"],
                            change={"type": "date", "format": "%Y-%m-%d"},
                            evidence="Every value reads as a date.",
                            artifact_ids=["table:order_date-types"], refuse=["A refusal."],
                            warn=["A warning."])],
        artifacts=[
            ArtifactData(id="table:revenue-quantiles", kind="table", title="Revenue",
                         caption="Quantiles of revenue.", n=730, data=every_kind_of_table(),
                         svg="<svg></svg>"),
            ArtifactData(id="test:welch-site", kind="test result", title="Welch's test",
                         caption="Revenue by site.", n=2190,
                         data={"statistic": 2.25, "p_value": 0.031, "groups": ["a", "b"],
                               "nested": {"df": 12.5, "missing": None}}),
        ],
        change_records=[ChangeRecord(column="log_revenue", raw_columns=["revenue"],
                                     reason="Revenue is skewed.", artifact_id="graph:revenue",
                                     proposal_id="transform:revenue")],
        lineage_entries=[LineageEntry(column="revenue", step="transform_proposals",
                                      reason="Left as it was.", raw_columns=["revenue"],
                                      artifact_id="graph:revenue",
                                      decision_id="transform:revenue", left_as_it_was=True,
                                      accepted_in_bulk=True)],
        ledger_entries=[LedgerEntry(method="welch_anova", family="declared", shown=True,
                                    target="revenue", columns=["site"], n=2190, estimate=0.25,
                                    interval=(0.125, 0.375), p_value=0.01,
                                    adjusted_p_value=0.02, artifact_id="test:welch-site",
                                    note="A note.")],
        claims=[Claim(text="Revenue differs by site.", n=2190, primary=True,
                      citations=["test:welch-site"], target="revenue", estimate=12.5,
                      interval=(10.0, 15.0), effect_in_units=12.5, units="dollars",
                      effect_standardized=0.4, standardized_measure="Hedges' g",
                      guide_entries=["guide-welch-anova"], assumptions={"equal sizes": False},
                      greyed_reason="A reason.")],
        cleaning_scripts=[CleaningScriptRecord(file_name="orders-1.py", script_hash="ab12",
                                               raw_source="orders", rows_in=100, rows_out=98,
                                               columns_added=["a"], columns_removed=["b"],
                                               columns_changed=["c"])],
        samples=[Sample(rows=np.array([5, 0, 99], dtype="int64"), population=100, size=3,
                        method="seeded random rows", seed=7)],
    )


def assert_same_value(loaded: object, saved: object) -> None:
    """Whether a value loaded from a checkpoint is the value saved, exactly: the same type,
    and a table or array with the same dtypes and values."""
    assert type(loaded) is type(saved)
    if isinstance(saved, pd.DataFrame):
        pd.testing.assert_frame_equal(loaded, saved, check_exact=True)
    elif isinstance(saved, np.ndarray):
        assert loaded.dtype == saved.dtype
        np.testing.assert_array_equal(loaded, saved)
    elif dataclasses.is_dataclass(saved):
        for field in dataclasses.fields(saved):
            assert_same_value(getattr(loaded, field.name), getattr(saved, field.name))
    elif isinstance(saved, list | tuple):
        assert len(loaded) == len(saved)
        for loaded_part, saved_part in zip(loaded, saved, strict=True):
            assert_same_value(loaded_part, saved_part)
    else:
        assert loaded == saved


def test_a_saved_result_loads_back_exactly(tmp_path: Path) -> None:
    result = every_kind_of_result()
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1", result)

    loaded = checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1")

    assert_same_value(loaded, result)


@pytest.mark.parametrize("table", [
    pd.DataFrame({"revenue": [1.5, 2.5, 3.5]},
                 index=pd.date_range("2024-01-01", periods=3, freq="W-MON", name="week")),
    pd.DataFrame({0.25: [1, 2], 0.75: [3, 4]}, index=pd.Index([10, 20], name="site")),
    pd.DataFrame(index=pd.RangeIndex(2, 8, 2)),
    pd.DataFrame({"revenue": pd.Series([], dtype="float64"),
                  "site": pd.Series([], dtype="category")}),
], ids=["dated index with a frequency", "number labels", "no columns", "no rows"])
def test_a_table_s_labels_and_shape_load_back_exactly(tmp_path: Path,
                                                      table: pd.DataFrame) -> None:
    artifact = ArtifactData(id="table:t", kind="table", title="T", caption="C.", n=0,
                            data=table)
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                 StepResult(artifacts=[artifact]))

    loaded = checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1")

    pd.testing.assert_frame_equal(loaded.artifacts[0].data, table, check_exact=True)


def test_a_table_it_can_t_save_exactly_is_an_error_not_a_loss(tmp_path: Path) -> None:
    # A step that returns a column a Checkpoint can't hold is a bug in the Toolbox: it raises
    # ValueError, the Toolbox's one error for a bug, and saves nothing.
    table = pd.DataFrame({"when": pd.date_range("2024-01-01", periods=2, tz="UTC")})
    artifact = ArtifactData(id="table:t", kind="table", title="T", caption="C.", n=2,
                            data=table)

    with pytest.raises(ValueError, match="when"):
        checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                     StepResult(artifacts=[artifact]))

    assert checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1") is None


def test_labels_on_two_levels_and_a_sample_of_text_rows_are_errors_too(
        tmp_path: Path) -> None:
    table = pd.DataFrame({"count": [1, 2]},
                         index=pd.MultiIndex.from_tuples([("a", 1), ("b", 2)]))
    artifact = ArtifactData(id="table:t", kind="table", title="T", caption="C.", n=2,
                            data=table)
    with pytest.raises(ValueError, match="more than one level"):
        checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                     StepResult(artifacts=[artifact]))
    sample = Sample(rows=np.array(["a", "b"]), population=2, size=2,
                    method="seeded random rows", seed=7)
    with pytest.raises(ValueError, match="sample's rows"):
        checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                     StepResult(samples=[sample]))


def test_a_checkpoint_file_is_json_written_the_toolbox_s_one_way(tmp_path: Path) -> None:
    # Indented one space, each character as it is: the way every JSON file is written.
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                 every_kind_of_result())

    text = (tmp_path / "checkpoints" / "distributions.json").read_text(encoding="utf-8")

    assert text.startswith('{\n "step": "distributions",\n')
    assert text == json.dumps(json.loads(text), ensure_ascii=False, indent=1)


def a_fingerprint(**changed: object) -> str:
    """A step's fingerprint over a fixed set of inputs, with any of them `changed`."""
    inputs: dict[str, object] = {
        "step": "distributions", "data_versions": ["clean-orders-3"],
        "sections": {"targets": ["revenue"], "objective": {"question": "Why?"}},
        "toolbox_version": "EDA Helper 0.1.0", "earlier_fingerprint": "before"}
    inputs.update(changed)
    return checkpoints.fingerprint_of(inputs["step"], inputs["data_versions"],
                                      inputs["sections"], inputs["toolbox_version"],
                                      earlier_fingerprint=inputs["earlier_fingerprint"])


def test_a_fingerprint_is_the_same_for_the_same_inputs_however_its_sections_are_ordered(
) -> None:
    reordered = {"objective": {"question": "Why?"}, "targets": ["revenue"]}

    assert a_fingerprint() == a_fingerprint()
    assert a_fingerprint(sections=reordered) == a_fingerprint()


@pytest.mark.parametrize("changed", [
    {"step": "models"},
    {"data_versions": ["clean-orders-4"]},
    {"data_versions": ["clean-orders-3", "causal-graph-1"]},
    {"sections": {"targets": ["revenue", "cost"], "objective": {"question": "Why?"}}},
    {"sections": {"targets": ["revenue"]}},
    {"toolbox_version": "EDA Helper 0.2.0"},
    {"earlier_fingerprint": "an earlier step changed"},
], ids=["step", "data version", "another dataset", "a section", "a section dropped",
        "Toolbox version", "earlier step"])
def test_a_fingerprint_changes_with_each_of_its_inputs(changed: dict[str, object]) -> None:
    assert a_fingerprint(**changed) != a_fingerprint()


# A small Workflow of four steps, each with the Run file sections it reads, in order.
SECTIONS_READ = {
    "run_plan_proposal": ["objective", "targets"],
    "distributions": ["targets"],
    "models": ["models"],
    "segments_and_leads": ["models", "grouping_columns"],
}
STEPS = list(SECTIONS_READ)
RUN_FILE: dict[str, object] = {
    "objective": {"question": "What drives revenue?"},
    "targets": ["revenue", "cost"],
    "models": ["ols", "gamma"],
    "grouping_columns": ["site"],
}
TOOLBOX_VERSION = "EDA Helper 0.1.0"


def fingerprints_of(run_file: dict[str, object],
                    toolbox_version: str = TOOLBOX_VERSION) -> dict[str, str]:
    """Each step's fingerprint, worked out as the runner does: from the sections it reads,
    the Toolbox's version and the step before it."""
    fingerprints = {}
    earlier = ""
    for step in STEPS:
        sections = {name: run_file[name] for name in SECTIONS_READ[step]}
        earlier = checkpoints.fingerprint_of(step, ["clean-orders-3"], sections,
                                             toolbox_version, earlier_fingerprint=earlier)
        fingerprints[step] = earlier
    return fingerprints


def a_result(text: str) -> StepResult:
    """A small result a step might return, told apart by its claim's text."""
    return StepResult(claims=[Claim(text=text, n=10, primary=False, citations=[])])


def a_line(piece: str = "revenue", operations: float = 2.4e9) -> RunSummaryRow:
    """The Run summary line of one piece, as the runner measures it."""
    return RunSummaryRow(step="models", piece=piece, sitting=1, start="2026-12-05T14:03:22Z",
                         end="2026-12-05T14:03:25Z", seconds=2.5, memory_peak_mib=12.3,
                         rows=1_000, columns=12, big_o="O(n·c), n = 1,000, c = 12",
                         operations=operations)


def finish_every_step(run_folder: Path, fingerprints: dict[str, str]) -> None:
    """Save a Checkpoint for every step, as a run that got to the end does."""
    for step in STEPS:
        checkpoints.write_checkpoint(run_folder, step, fingerprints[step], a_result(step))


def test_a_run_that_has_saved_nothing_runs_every_step(tmp_path: Path) -> None:
    assert checkpoints.steps_to_run(tmp_path, STEPS, fingerprints_of(RUN_FILE)) == STEPS


def test_a_run_whose_inputs_are_unchanged_runs_no_step_again(tmp_path: Path) -> None:
    finish_every_step(tmp_path, fingerprints_of(RUN_FILE))

    assert checkpoints.steps_to_run(tmp_path, STEPS, fingerprints_of(RUN_FILE)) == []


@pytest.mark.parametrize(("section", "new_value", "first_step_to_run"), [
    ("objective", {"question": "What drives cost?"}, "run_plan_proposal"),
    ("targets", ["revenue"], "run_plan_proposal"),
    ("models", ["ols"], "models"),
    ("grouping_columns", ["site", "region"], "segments_and_leads"),
])
def test_changing_one_section_redoes_the_first_step_that_reads_it_and_every_step_after(
        tmp_path: Path, section: str, new_value: object, first_step_to_run: str) -> None:
    finish_every_step(tmp_path, fingerprints_of(RUN_FILE))
    edited = {**RUN_FILE, section: new_value}

    to_run = checkpoints.steps_to_run(tmp_path, STEPS, fingerprints_of(edited))

    assert to_run == STEPS[STEPS.index(first_step_to_run):]


def test_changing_the_toolbox_version_redoes_every_step(tmp_path: Path) -> None:
    finish_every_step(tmp_path, fingerprints_of(RUN_FILE))

    to_run = checkpoints.steps_to_run(tmp_path, STEPS,
                                      fingerprints_of(RUN_FILE, "EDA Helper 0.2.0"))

    assert to_run == STEPS


def test_a_run_stopped_mid_step_resumes_at_that_step_after_its_last_saved_target(
        tmp_path: Path) -> None:
    fingerprints = fingerprints_of(RUN_FILE)
    checkpoints.write_checkpoint(tmp_path, "run_plan_proposal",
                                 fingerprints["run_plan_proposal"], a_result("plan"))
    checkpoints.write_piece_checkpoint(tmp_path, "distributions", fingerprints["distributions"],
                                      ("revenue",), a_result("revenue"), line=a_line())
    # ...and the run stopped, or crashed, before the Target cost.

    to_run = checkpoints.steps_to_run(tmp_path, STEPS, fingerprints)
    done = checkpoints.piece_results(tmp_path, "distributions", fingerprints["distributions"])

    assert to_run == STEPS[1:]
    assert list(done) == [("revenue",)]
    assert_same_value(done[("revenue",)], a_result("revenue"))


def test_a_long_step_keeps_each_target_s_and_each_model_s_result_in_the_order_saved(
        tmp_path: Path) -> None:
    fingerprint = fingerprints_of(RUN_FILE)["models"]
    for piece in [("revenue", "ols"), ("revenue", "gamma"), ("cost", "ols")]:
        checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprint, piece,
                                          a_result(" ".join(piece)), line=a_line())

    done = checkpoints.piece_results(tmp_path, "models", fingerprint)

    assert list(done) == [("revenue", "ols"), ("revenue", "gamma"), ("cost", "ols")]
    assert_same_value(done[("revenue", "gamma")], a_result("revenue gamma"))


def test_targets_saved_before_an_earlier_step_s_inputs_changed_are_done_again(
        tmp_path: Path) -> None:
    # The models step stopped after one Target; then the Targets changed, which distributions
    # reads. models reads the distributions' result, so its saved Target is no longer good.
    before = fingerprints_of(RUN_FILE)
    finish_every_step(tmp_path, before)
    checkpoints.write_piece_checkpoint(tmp_path, "models", before["models"], ("revenue", "ols"),
                                      a_result("revenue ols"), line=a_line())
    after = fingerprints_of({**RUN_FILE, "targets": ["revenue"]})

    assert checkpoints.piece_results(tmp_path, "models", after["models"]) == {}


def test_a_step_saved_whole_keeps_no_pieces_and_a_new_piece_starts_it_afresh(
        tmp_path: Path) -> None:
    fingerprint = fingerprints_of(RUN_FILE)["models"]
    checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprint, ("revenue",),
                                      a_result("revenue"), line=a_line())
    checkpoints.write_checkpoint(tmp_path, "models", fingerprint, a_result("models"))

    assert checkpoints.piece_results(tmp_path, "models", fingerprint) == {}

    checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprint, ("cost",),
                                      a_result("cost"), line=a_line())

    assert list(checkpoints.piece_results(tmp_path, "models", fingerprint)) == [("cost",)]
    assert checkpoints.saved_result(tmp_path, "models", fingerprint) is None


def test_saving_leaves_only_the_step_s_checkpoint_file(tmp_path: Path) -> None:
    checkpoints.write_checkpoint(tmp_path, "models", "fingerprint-1", a_result("models"))
    checkpoints.write_piece_checkpoint(tmp_path, "segments_and_leads", "fingerprint-2",
                                      ("revenue",), a_result("revenue"), line=a_line())

    saved = sorted(path.name for path in (tmp_path / "checkpoints").iterdir())

    assert saved == ["models.json", "segments_and_leads.json"]


def test_a_checkpoint_that_can_t_be_read_is_refused_saying_what_to_do(tmp_path: Path) -> None:
    checkpoints.write_checkpoint(tmp_path, "models", "fingerprint-1", a_result("models"))
    (tmp_path / "checkpoints" / "models.json").write_text('{"step": "mod', encoding="utf-8")

    with pytest.raises(Refused, match="Delete it"):
        checkpoints.steps_to_run(tmp_path, ["models"], {"models": "fingerprint-1"})


def test_how_far_a_run_got_before_its_first_step() -> None:
    text = checkpoints.progress_text(Path("no-run-folder"), STEPS, fingerprints_of(RUN_FILE))

    assert text == (
        "None of this run's 4 steps is done yet. Call run.go() to start at "
        "run_plan_proposal.\n"
        "  next   run_plan_proposal\n"
        "  to do  distributions\n"
        "  to do  models\n"
        "  to do  segments_and_leads")


def test_how_far_a_run_got_when_it_stopped_inside_a_step(tmp_path: Path) -> None:
    fingerprints = fingerprints_of(RUN_FILE)
    checkpoints.write_checkpoint(tmp_path, "run_plan_proposal",
                                 fingerprints["run_plan_proposal"], a_result("plan"))
    checkpoints.write_checkpoint(tmp_path, "distributions", fingerprints["distributions"],
                                 a_result("distributions"))
    for piece in [("revenue", "ols"), ("revenue", "gamma")]:
        checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprints["models"], piece,
                                          a_result(" ".join(piece)), line=a_line())

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints)

    assert text == (
        "2 of this run's 4 steps are done, each saved as a Checkpoint. Call run.go() to "
        "carry on at models.\n"
        "  done   run_plan_proposal\n"
        "  done   distributions\n"
        "  next   models: already done for revenue with ols; revenue with gamma. It keeps "
        "those and does the rest.\n"
        "  to do  segments_and_leads")


def test_how_far_a_run_got_when_a_step_s_inputs_have_changed(tmp_path: Path) -> None:
    finish_every_step(tmp_path, fingerprints_of(RUN_FILE))
    edited = {**RUN_FILE, "models": ["ols"]}

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints_of(edited))

    assert text == (
        "2 of this run's 4 steps are done, each saved as a Checkpoint. Call run.go() to "
        "carry on at models.\n"
        "  done   run_plan_proposal\n"
        "  done   distributions\n"
        "  next   models: runs again from its start, because something it reads (a dataset, "
        "a Run file section, an earlier step's result) or the Toolbox's version has changed "
        "since it ran.\n"
        "  to do  segments_and_leads: runs again, because a step before it runs again.")


def test_how_far_a_run_got_when_every_step_is_done(tmp_path: Path) -> None:
    finish_every_step(tmp_path, fingerprints_of(RUN_FILE))

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints_of(RUN_FILE))

    assert text == (
        "All 4 of this run's steps are done, each saved as a Checkpoint. run.go() has no "
        "step left to run.\n"
        "  done   run_plan_proposal\n"
        "  done   distributions\n"
        "  done   models\n"
        "  done   segments_and_leads")


# --- The Run summary's lines ------------------------------------------------------------------


def test_each_piece_keeps_its_run_summary_line_and_it_loads_back_exactly(tmp_path: Path
                                                                        ) -> None:
    fingerprint = fingerprints_of(RUN_FILE)["models"]
    counted = a_line("revenue")
    not_counted = a_line("cost", operations=float("nan"))
    checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprint, ("revenue",),
                                       a_result("revenue"), line=counted)
    checkpoints.write_piece_checkpoint(tmp_path, "models", fingerprint, ("cost",),
                                       a_result("cost"), line=not_counted)

    lines = checkpoints.piece_lines(tmp_path, "models", fingerprint)

    assert list(lines) == [("revenue",), ("cost",)]
    assert lines[("revenue",)] == counted
    assert np.isnan(lines[("cost",)].operations)
    assert checkpoints.piece_lines(tmp_path, "models", "another fingerprint") == {}


def test_a_step_saved_whole_keeps_every_piece_s_line(tmp_path: Path) -> None:
    lines = [a_line("revenue"), a_line("cost")]
    checkpoints.write_checkpoint(tmp_path, "models", "fingerprint-1", a_result("models"),
                                 lines=lines)

    saved = json.loads((tmp_path / "checkpoints" / "models.json").read_text(encoding="utf-8"))

    assert saved["run_summary"] == [dataclasses.asdict(line) for line in lines]
