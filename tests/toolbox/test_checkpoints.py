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
from statistics import median

import numpy as np
import pandas as pd
import pytest

import scaling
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


def test_nested_checkpoints_keep_their_scope_and_leave_the_outer_step_intact(
    tmp_path: Path,
) -> None:
    checkpoints.write_checkpoint(tmp_path, "models", "outer", StepResult())
    scope = ("search", "order/value")
    fit = ("stage", "predictors", "logit", "full")
    result = {"loss": 0.7, "seconds": 1.25}
    checkpoints.write_nested_checkpoint(tmp_path, "models", scope, fit, "first", result)
    checkpoints.write_nested_checkpoint(tmp_path, "models", scope, ("stage", "predictors"),
                                       "first", {"choice": "full", "seconds": 1.25})

    assert checkpoints.nested_result(tmp_path, "models", scope, fit, "first") == result
    assert checkpoints.nested_result(tmp_path, "models", scope, fit, "edited") is None
    other = ("search", "other")
    assert checkpoints.nested_result(tmp_path, "models", other, fit, "first") is None
    assert checkpoints.saved_result(tmp_path, "models", "outer") == StepResult()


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


def test_a_checkpoint_keeps_a_claims_ledger_id_and_reads_a_claim_from_before_it(
        tmp_path: Path) -> None:
    result = every_kind_of_result()
    original = result.claims[0]
    result.claims[0] = dataclasses.replace(original, ledger_id="test:welch-site")
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1", result)

    loaded = checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1")
    assert loaded is not None
    assert loaded.claims == result.claims

    checkpoint = tmp_path / "checkpoints" / "distributions.json"
    saved = json.loads(checkpoint.read_text(encoding="utf-8"))
    del saved["result"]["claims"][0]["ledger_id"]
    checkpoint.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")

    loaded = checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1")
    assert loaded is not None
    assert loaded.claims == [original]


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


# What each step reads of the Run file now, for `progress_text`: these Checkpoints were saved
# without theirs, so there is no key to name.
READS_BY_STEP = dict.fromkeys(STEPS, {})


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


def test_saving_leaves_only_the_step_s_checkpoint_files(tmp_path: Path) -> None:
    # Its JSON, and its arrays in a NumPy .npz file beside it: nothing half-written.
    checkpoints.write_checkpoint(tmp_path, "models", "fingerprint-1", a_result_of_rows(10))
    checkpoints.write_piece_checkpoint(tmp_path, "segments_and_leads", "fingerprint-2",
                                      ("revenue",), a_result_of_rows(10), line=a_line())

    saved = sorted(path.name for path in (tmp_path / "checkpoints").iterdir())

    assert saved == ["models.json", "models.npz", "segments_and_leads.json",
                     "segments_and_leads.npz"]


def test_a_checkpoint_that_can_t_be_read_is_refused_saying_what_to_do(tmp_path: Path) -> None:
    checkpoints.write_checkpoint(tmp_path, "models", "fingerprint-1", a_result("models"))
    (tmp_path / "checkpoints" / "models.json").write_text('{"step": "mod', encoding="utf-8")

    with pytest.raises(Refused, match="Delete it"):
        checkpoints.steps_to_run(tmp_path, ["models"], {"models": "fingerprint-1"})


def test_how_far_a_run_got_before_its_first_step() -> None:
    text = checkpoints.progress_text(Path("no-run-folder"), STEPS, fingerprints_of(RUN_FILE),
                                     READS_BY_STEP)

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

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints, READS_BY_STEP)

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

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints_of(edited), READS_BY_STEP)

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

    text = checkpoints.progress_text(tmp_path, STEPS, fingerprints_of(RUN_FILE), READS_BY_STEP)

    assert text == (
        "All 4 of this run's steps are done, each saved as a Checkpoint. run.go() has no "
        "step left to run.\n"
        "  done   run_plan_proposal\n"
        "  done   distributions\n"
        "  done   models\n"
        "  done   segments_and_leads")


def test_a_step_kept_between_two_that_run_again_is_done(tmp_path: Path) -> None:
    # 0.5 build ticket 78: a key only the Run plan and the models step read has changed.
    before = fingerprints_of(RUN_FILE)
    finish_every_step(tmp_path, before)
    now = {step: fingerprint if step == "distributions" else f"changed {fingerprint}"
           for step, fingerprint in before.items()}

    assert checkpoints.steps_to_run(tmp_path, STEPS, now) == [
        "run_plan_proposal", "models", "segments_and_leads"]
    heading, *lines = checkpoints.progress_text(tmp_path, STEPS, now,
                                               READS_BY_STEP).splitlines()
    assert heading.startswith("1 of this run's 4 steps is done")
    assert "run_plan_proposal" in heading and "models" in heading, "where the run goes on from"
    kept = [line for line in lines if "distributions" in line]
    assert kept == ["  done   distributions"]
    for step in ("run_plan_proposal", "models", "segments_and_leads"):
        (line,) = [line for line in lines if line[9:].startswith(step)]
        assert "runs again" in line, line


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


# --- The arrays in a .npz file beside the JSON ------------------------------------------------


def a_result_of_rows(rows: int) -> StepResult:
    """A result whose arrays grow with `rows`, as explore's `distributions` step's do: a table
    of decimals, whole numbers and a category, and a sample of that many row numbers."""
    rng = np.random.default_rng(19)
    table = pd.DataFrame({
        "revenue": rng.normal(100.0, 15.0, rows),
        "quantity": rng.integers(0, 50, rows),
        "site": pd.Categorical(rng.choice(["north", "east", "south"], rows)),
    })
    artifact = ArtifactData(id="table:revenue-draws", kind="table", title="Revenue",
                            caption="Every draw of revenue.", n=rows, data=table)
    sample = Sample(rows=np.arange(rows, dtype="int64"), population=rows, size=rows,
                    method="seeded random rows", seed=7)
    return StepResult(artifacts=[artifact], samples=[sample],
                      claims=[Claim(text="Revenue varies.", n=rows, primary=False,
                                    citations=["table:revenue-draws"])])


def test_a_checkpoint_s_json_keeps_only_the_small_fields(tmp_path: Path) -> None:
    # A thousand times the rows leaves the JSON the same size: its arrays are in the .npz.
    sizes = {}
    for rows in (100, 100_000):
        folder = tmp_path / str(rows)
        checkpoints.write_checkpoint(folder, "distributions", "fingerprint-1",
                                     a_result_of_rows(rows))
        checkpoints.write_piece_checkpoint(folder, "models", "fingerprint-2", ("revenue",),
                                           a_result_of_rows(rows), line=a_line())
        sizes[rows] = {step: (folder / "checkpoints" / f"{step}.json").stat().st_size
                       for step in ("distributions", "models")}

    for step in ("distributions", "models"):
        assert sizes[100_000][step] <= sizes[100][step] + 100


def test_a_result_and_its_pieces_load_back_exactly_from_their_npz(tmp_path: Path) -> None:
    whole, revenue, cost = a_result_of_rows(1_000), a_result_of_rows(500), a_result_of_rows(7)
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1", whole)
    checkpoints.write_piece_checkpoint(tmp_path, "models", "fingerprint-2", ("revenue",),
                                       revenue, line=a_line("revenue"))
    checkpoints.write_piece_checkpoint(tmp_path, "models", "fingerprint-2", ("cost",), cost,
                                       line=a_line("cost"))

    assert_same_value(checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1"),
                      whole)
    pieces = checkpoints.piece_results(tmp_path, "models", "fingerprint-2")
    assert list(pieces) == [("revenue",), ("cost",)]
    assert_same_value(pieces[("revenue",)], revenue)
    assert_same_value(pieces[("cost",)], cost)


def test_a_piece_saved_again_replaces_its_arrays_and_keeps_the_others(tmp_path: Path) -> None:
    revenue, cost, redone = a_result_of_rows(500), a_result_of_rows(7), a_result_of_rows(30)
    for piece, result in ((("revenue",), revenue), (("cost",), cost), (("revenue",), redone)):
        checkpoints.write_piece_checkpoint(tmp_path, "models", "fingerprint-2", piece, result,
                                           line=a_line(piece[0]))
    checkpoints.write_piece_checkpoint(tmp_path, "alone", "fingerprint-3", ("cost",), cost,
                                       line=a_line("cost"))

    pieces = checkpoints.piece_results(tmp_path, "models", "fingerprint-2")
    assert list(pieces) == [("cost",), ("revenue",)]
    assert_same_value(pieces[("cost",)], cost)
    assert_same_value(pieces[("revenue",)], redone)
    folder = tmp_path / "checkpoints"
    with (np.load(folder / "models.npz", allow_pickle=False) as both,
          np.load(folder / "alone.npz", allow_pickle=False) as alone):
        assert len(both.files) == 2 * len(alone.files)


def change_every_array(npz: Path) -> None:
    """Rewrite a Checkpoint's .npz with each of its arrays changed, as a file that was
    replaced or damaged after its step finished."""
    with np.load(npz, allow_pickle=False) as saved:
        arrays = {name: saved[name] for name in saved.files}
    changed = {}
    for name, values in arrays.items():
        if values.dtype.kind == "b":
            changed[name] = ~values
        elif values.dtype.kind in "iuf":
            changed[name] = values + 1
        else:
            changed[name] = values[::-1].copy()
    np.savez(npz, **changed)


def test_a_changed_array_makes_its_step_run_again(tmp_path: Path) -> None:
    # The fingerprint covers the arrays too: a Checkpoint whose .npz no longer holds what its
    # step saved is not that step's result.
    checkpoints.write_checkpoint(tmp_path, "distributions", "fingerprint-1",
                                 a_result_of_rows(1_000))
    change_every_array(tmp_path / "checkpoints" / "distributions.npz")

    assert checkpoints.steps_to_run(tmp_path, ["distributions"],
                                    {"distributions": "fingerprint-1"}) == ["distributions"]
    assert checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1") is None


def test_a_changed_array_makes_a_long_step_do_its_pieces_again(tmp_path: Path) -> None:
    checkpoints.write_piece_checkpoint(tmp_path, "models", "fingerprint-2", ("revenue",),
                                       a_result_of_rows(1_000), line=a_line())
    change_every_array(tmp_path / "checkpoints" / "models.npz")

    assert checkpoints.piece_results(tmp_path, "models", "fingerprint-2") == {}
    assert checkpoints.piece_lines(tmp_path, "models", "fingerprint-2") == {}


def a_checkpoint_from_before_npz() -> dict[str, object]:
    """A step's Checkpoint as the Toolbox wrote it before its arrays moved to a .npz: one
    JSON file, its table's values and its sample's rows written inline."""
    empty = {"proposals": [], "artifacts": [], "change_records": [], "lineage_entries": [],
             "ledger_entries": [], "claims": [], "cleaning_scripts": [], "samples": []}
    table = {"index": {"name": None, "range": [0, 2, 1]},
             "labels": {"name": None, "labels": {"dtype": "object", "values": ["revenue"]},
                        "frequency": None},
             "columns": [{"dtype": "float64", "values": [1.5, 2.5]}]}
    artifact = {"id": "table:revenue", "kind": "table", "title": "Revenue",
                "caption": "Revenue.", "n": 2, "data": {"table": table}, "svg": None}
    sample = {"rows": {"dtype": "int64", "shape": [2], "values": [0, 1]}, "population": 2,
              "size": 2, "method": "seeded random rows", "seed": 7}
    return {**empty, "artifacts": [artifact], "samples": [sample]}


def test_a_checkpoint_from_before_npz_is_stale_and_its_step_runs_again(tmp_path: Path) -> None:
    # The Comments record the choice: an older Checkpoint is not read back, nor refused; its
    # step runs again as if its inputs had changed.
    folder = tmp_path / "checkpoints"
    folder.mkdir()
    old_whole = {"step": "distributions", "fingerprint": "fingerprint-1", "finished": True,
                 "result": a_checkpoint_from_before_npz(), "pieces": [], "run_summary": []}
    old_pieces = {"step": "models", "fingerprint": "fingerprint-2", "finished": False,
                  "result": None,
                  "pieces": [{"piece": ["revenue"], "result": a_checkpoint_from_before_npz(),
                              "run_summary": dataclasses.asdict(a_line())}]}
    for step_file in (old_whole, old_pieces):
        (folder / f"{step_file['step']}.json").write_text(
            json.dumps(step_file, ensure_ascii=False, indent=1), encoding="utf-8")
    fingerprints = {"distributions": "fingerprint-1", "models": "fingerprint-2"}

    assert checkpoints.steps_to_run(tmp_path, ["distributions", "models"],
                                    fingerprints) == ["distributions", "models"]
    assert checkpoints.saved_result(tmp_path, "distributions", "fingerprint-1") is None
    assert checkpoints.piece_results(tmp_path, "models", "fingerprint-2") == {}
    assert checkpoints.piece_lines(tmp_path, "models", "fingerprint-2") == {}


def a_finished_run_of_rows(rows: int, run_folder: Path) -> dict[str, str]:
    """Save `distributions` whole and one piece of `models`, each with arrays of `rows` rows,
    in `run_folder`, and give each step's fingerprint."""
    fingerprints = {"distributions": "fingerprint-1", "models": "fingerprint-2"}
    checkpoints.write_checkpoint(run_folder, "distributions", fingerprints["distributions"],
                                 a_result_of_rows(rows))
    checkpoints.write_piece_checkpoint(run_folder, "models", fingerprints["models"],
                                       ("revenue",), a_result_of_rows(rows), line=a_line())
    return fingerprints


@pytest.mark.scaling
@pytest.mark.parametrize("dimension", ["proposals", "artifacts", "rows"])
def test_retained_evidence_growth(tmp_path: Path, dimension: str) -> None:
    def job_at(size: int):
        folder = tmp_path / str(size)
        count = size if dimension == "proposals" else 1
        tables = size if dimension == "artifacts" else 1
        rows = size if dimension == "rows" else 1
        check = ArtifactData(id="table:feature-check-cost", kind="table", title="Check",
                             caption="Score", n=1, data=pd.DataFrame({"score": [0.2]}))
        choices = [Proposal(id=f"feature:cost:{i}", step="models", columns=["price"],
                            change={}, evidence="Score", artifact_ids=[check.id])
                   for i in range(count)]
        other = ArtifactData(id="table:unused", kind="table", title="Other", caption="Other",
                             n=rows, data=pd.DataFrame({"value": np.arange(rows)}))
        artifacts = [dataclasses.replace(other, id=f"table:unused-{i}") for i in range(tables)]
        result = StepResult(proposals=choices, artifacts=[check, *artifacts])
        checkpoints.write_checkpoint(folder, "models", "first", result)
        kept = [dataclasses.replace(item, no_longer_made=True) for item in choices]

        def recover() -> None:
            found, = checkpoints.retained_evidence(folder, "models", kept, [])
            assert found.id == check.id

        return recover

    sizes = (262_144, 524_288) if dimension == "rows" else (512, 1024)
    jobs = [(size, size, job_at(size)) for size in sizes]
    cost = scaling.report_cost(jobs, rows=1, repeats=5)
    small, large = cost.samples
    print(dimension, sizes, cost.observed_range, median(cost.ratios),
          small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= scaling.allowed_growth()
    if dimension == "rows":
        # Doubling the unused array adds 2 MiB on disk. It must stay out of memory.
        assert large.peak_bytes - small.peak_bytes < 256 * 1024
    else:
        assert large.peak_bytes <= scaling.allowed_growth() * small.peak_bytes


@pytest.mark.scaling
def test_loading_a_checkpoint_without_its_arrays_keeps_the_peak_flat(tmp_path: Path) -> None:
    # Which steps run next, how far the run got, and each piece's Run summary line read only
    # the JSON: none of them reads the arrays, so doubling them leaves the peak where it was.
    def loading_job_at(rows: int):
        run_folder = tmp_path / str(rows)
        fingerprints = a_finished_run_of_rows(rows, run_folder)
        steps = ["distributions", "models"]

        def load() -> None:
            checkpoints.steps_to_run(run_folder, steps, fingerprints)
            checkpoints.progress_text(run_folder, steps, fingerprints, dict.fromkeys(steps, {}))
            checkpoints.piece_lines(run_folder, "models", fingerprints["models"])
        return load

    scaling.check_peak_flat(loading_job_at, (100_000, 200_000))


@pytest.mark.scaling
@pytest.mark.slow
def test_saving_a_checkpoint_scales_with_its_rows(tmp_path: Path) -> None:
    def saving_job_at(rows: int):
        result = a_result_of_rows(rows)
        return lambda: checkpoints.write_checkpoint(tmp_path, "distributions",
                                                    "fingerprint-1", result)

    scaling.check_time_scales(saving_job_at, scaling.ROWS)
