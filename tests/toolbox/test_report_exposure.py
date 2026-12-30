"""What an earlier Report made available within one Study."""

from collections.abc import Callable, Sequence
from pathlib import Path

import pandas as pd
import pytest
from scaling import ROWS, check_peak_flat, check_time_scales, new_folder_in

from eda_helper import paths, report_exposure
from eda_helper.records import LineageEntry
from eda_helper.study import new_study
from eda_helper.report_exposure import ExposureScope, prior_exposure, record_exposure
from eda_helper.report_overview import _exposure_history


def published_run(study: Path) -> Path:
    new_study(study).new_run("describe", "orders")
    run = study / "run-describe-orders-1"
    (run / "report.html").write_text("Order findings", encoding="utf-8")
    return run


def scope(dataset: str = "clean-orders-1", target: str = "cost",
          ids: list[str | None] | pd.Series | None = None,
          lineage: Sequence[LineageEntry] | None = (),
          parts: Sequence[str] | pd.Series = ("training", "validation", "confirmation")
          ) -> ExposureScope:
    return ExposureScope(dataset=dataset, target=target, row_ids=ids,
                         columns={"part": pd.Series(parts)},
                         lineage=None if lineage is None else list(lineage))


def test_replacing_a_report_with_training_only_keeps_earlier_availability(
        tmp_path: Path) -> None:
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [scope()])
    (run / "report.html").write_text("Training only", encoding="utf-8")
    record_exposure(run, [])

    finding, = prior_exposure(study, scope())
    assert finding.status == "possible"
    assert finding.run == run.name
    assert finding.dataset == "clean-orders-1"
    assert finding.target == "cost"


def test_replacing_an_unrecorded_report_keeps_unknown_history(tmp_path: Path) -> None:
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [], replacing=True)
    record_exposure(run, [], replacing=True)
    finding, = prior_exposure(study, scope())
    assert finding.status == "unknown"


@pytest.mark.parametrize("missing", [1, 2])
def test_missing_publication_metadata_leaves_a_gap(tmp_path: Path, missing: int) -> None:
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [scope()])
    record_exposure(run, [scope()])
    (run / f"exposure-{missing}.json").unlink()
    record_exposure(run, [])
    assert sorted(item.status for item in prior_exposure(study, scope())) == [
        "possible", "unknown"]


def test_an_earlier_record_checked_against_each_dataset_is_listed_once_at_its_worst(
        tmp_path: Path) -> None:
    # An effects run reads two datasets. The earlier orders Report shares rows with the
    # orders scope (possible); against the staffing scope its overlap can't be ruled out
    # (unknown). The overview lists that record once, as possible.
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [scope(ids=["x", "y", "z"])])
    findings = report_exposure.prior_exposure_of(
        study, [scope(dataset="clean-staffing-1"), scope(ids=["x", "y", "z"])])
    assert [(item.run, item.dataset, item.target, item.status) for item in findings] == [
        (run.name, "clean-orders-1", "cost", "possible")]


def test_records_of_different_targets_stay_apart(tmp_path: Path) -> None:
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [scope(), scope(target="weight")])
    findings = report_exposure.prior_exposure_of(study, [scope(), scope(target="weight")])
    assert sorted((item.target, item.status) for item in findings) == [
        ("cost", "possible"), ("weight", "possible")]


@pytest.mark.parametrize(("ids", "expected"), [
    (["w", "z", "x"], "possible"),
    (["z", "x", "w"], "disjoint"),
    (None, "unknown"),
    (["w", None, "z"], "possible"),
    (["w", None, "x"], "unknown"),
])
def test_changed_version_compares_held_out_identities_across_the_split(
        tmp_path: Path, ids: list[str | None] | None, expected: str) -> None:
    study = tmp_path / "orders"
    record_exposure(published_run(study), [scope(ids=["x", "y", "z"])])
    finding, = prior_exposure(study, scope(dataset="clean-orders-2", ids=ids))
    assert finding.status == expected


@pytest.mark.parametrize("working_bytes", [1, 192, 4096])
def test_partial_earlier_keys_across_batches(tmp_path: Path, working_bytes: int) -> None:
    study = tmp_path / "orders"
    earlier = scope(ids=pd.Series(["a", None, "b", "c", "d"], index=range(5, 10)),
                    parts=("validation",) * 5)
    record_exposure(published_run(study), [earlier], working_bytes=working_bytes)
    for key, expected in [("d", "possible"), ("a", "possible"), ("e", "unknown")]:
        current = scope(dataset="clean-orders-2", ids=["a", "f", key])
        finding, = prior_exposure(study, current, working_bytes=working_bytes)
        assert finding.status == expected


def test_same_version_without_keys_uses_the_split_and_excludes_left_out_rows(
        tmp_path: Path) -> None:
    study = tmp_path / "orders"
    earlier = scope()
    earlier.columns["split_left_out"] = pd.Series([False, True, False])
    record_exposure(published_run(study), [earlier])
    current = scope(parts=("confirmation", "validation", "training"))
    finding, = prior_exposure(study, current)
    assert finding.status == "disjoint"


def test_lineage_connects_renamed_targets_but_spares_unrelated_ones(tmp_path: Path) -> None:
    study = tmp_path / "orders"
    scaled = LineageEntry(column="cents", step="scale", reason="Units", raw_columns=["cost"])
    logged = LineageEntry(column="log_cost", step="log", reason="Skew", raw_columns=["cents"])
    record_exposure(published_run(study), [scope(target="log_cost", lineage=[scaled, logged])])
    finding, = prior_exposure(study, scope())
    assert finding.status == "possible"
    assert finding.target == "log_cost"
    assert prior_exposure(study, scope(target="weight")) == []


def test_untraceable_variable_warns_broadly(tmp_path: Path) -> None:
    study = tmp_path / "orders"
    record_exposure(published_run(study), [scope(target="score", lineage=None)])
    finding, = prior_exposure(study, scope(target="weight"))
    assert finding.status == "possible"


def test_missing_history_is_unknown_even_when_another_study_has_the_same_run(
        tmp_path: Path) -> None:
    other = published_run(tmp_path / "other")
    record_exposure(other, [scope()])
    study = tmp_path / "orders"
    run = published_run(study)
    finding, = prior_exposure(study, scope())
    assert finding.status == "unknown"
    assert finding.run == run.name


@pytest.mark.scaling
@pytest.mark.parametrize("dimension", ["rows", "scopes", "history"])
def test_exposure_scales(tmp_path: Path, dimension: str) -> None:
    def job_at(size: int) -> Callable[[], object]:
        rows = size if dimension == "rows" else ROWS[0]
        scopes = size if dimension == "scopes" else 1
        history = size if dimension == "history" else 1
        study = new_folder_in(tmp_path) / str(size)
        run = published_run(study)
        parts = pd.Series(["training", "validation", "training", "confirmation"] * (rows // 4))
        ids = pd.Series(range(rows), dtype="string")
        earlier = [scope(target=f"cost{i}", ids=ids, parts=parts) for i in range(scopes)]
        if dimension == "scopes":
            return lambda: record_exposure(run, earlier)
        for _ in range(history):
            record_exposure(run, earlier)
        current = scope(dataset="clean-orders-2", target="cost0",
                        ids=pd.Series(range(rows, rows * 2), dtype="string"), parts=parts)

        def lookup() -> None:
            findings = prior_exposure(study, current)
            assert [item.status for item in findings] == ["disjoint"] * history

        return lookup

    check_time_scales(job_at, ROWS if dimension == "rows" else (3, 6))
    if dimension != "rows":
        check_peak_flat(job_at, (4, 8))


def test_has_historical_report_reads_an_older_runs_report_file(tmp_path: Path) -> None:
    assert not report_exposure.has_historical_report(tmp_path)
    (tmp_path / paths.OVERVIEW).write_text("", encoding="utf-8")
    assert report_exposure.has_report(tmp_path)
    assert not report_exposure.has_historical_report(tmp_path)
    (tmp_path / paths.REPORT_FILE).write_text("", encoding="utf-8")
    assert report_exposure.has_historical_report(tmp_path)


def test_one_check_reads_an_older_runs_report_file() -> None:
    folder = Path(report_exposure.__file__).parent
    checks = [path.name for path in folder.rglob("*.py")
              if "REPORT_FILE).is_file()" in path.read_text(encoding="utf-8")]
    assert checks == ["report_exposure.py"]


def test_exposure_evidence_is_not_named_as_report_evidences_evidence() -> None:
    assert not hasattr(report_exposure, "_Evidence")


def test_a_run_lists_itself_only_for_a_report_it_wrote_before(tmp_path: Path) -> None:
    """0.6's beginner reader, stop 8. The Report being written has no record yet, so a run's
    own entry is an earlier Report of its own, which showed its held-out results too."""
    study = tmp_path / "orders"
    run = published_run(study)
    record_exposure(run, [scope()])
    (own,) = report_exposure.prior_exposure_of(study, [scope()], run=run.name)
    assert own.is_own and own.status == "possible"
    (other,) = report_exposure.prior_exposure_of(study, [scope()], run="run-later-1")
    assert not other.is_own
    html = _exposure_history([own])
    assert f"Run {run.name} itself, whose Report was written before this one" in html
    assert "itself" not in _exposure_history([other])
