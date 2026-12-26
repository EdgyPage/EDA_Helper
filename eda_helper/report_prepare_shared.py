"""What prepare's step results hold, read the same way by each part of prepare's Report: each
step's result, its Artifacts and sources, the column profiles and summaries, and the Clean
dataset's name and columns.
"""

from __future__ import annotations

from pathlib import Path

from . import report
from .report_results import decision_of
from .clean_dataset import PART_COLUMN
from .run_log.lineage import stands
from .paths import RUN_FILE
from .records import ArtifactData, StepInputs, StepResult
from .run_file import read_run_file
from .steps_prepare import COLUMN_SUMMARY_ID, PROFILE_ID, RAW_PROFILE_ID


def _result(inputs: StepInputs, step: str) -> StepResult:
    """The result of prepare's step `step`."""
    return inputs.earlier[step]


def _artifacts_of(inputs: StepInputs, step: str, artifact_id: str) -> list[ArtifactData]:
    """The Artifacts of `step` whose id is `artifact_id`, or starts with it and a "-" (one
    for each Batch folder)."""
    return [artifact for artifact in _result(inputs, step).artifacts
            if artifact.id == artifact_id or artifact.id.startswith(f"{artifact_id}-")]


def _sources_of(inputs: StepInputs) -> list[dict[str, object]]:
    """Each Raw data source step 1 read, from every Batch folder: its file name, its path in
    the Study, its rows and its columns."""
    sources = []
    for artifact in _artifacts_of(inputs, "raw_data_profile", RAW_PROFILE_ID):
        sources += artifact.data["sources"]
    return sources


def _profiles(links: report.ReportLinks) -> list[dict[str, object]]:
    """Each column's profile, as step 3 read it: its fields as `column_types.ColumnProfile`
    names them, as JSON values (the Artifact's data, as its file holds it)."""
    return links.artifacts[PROFILE_ID].data["profiles"]


def _summary_rows(links: report.ReportLinks) -> dict[str, dict[str, object]]:
    """Each column's row of the column summary, by its name: its decided type, rows, missing
    rows and distinct count."""
    summary = links.artifacts[COLUMN_SUMMARY_ID].data
    return {row["column"]: row for row in summary.to_dict("records")}


def _is_dropped(column: str, inputs: StepInputs) -> bool:
    """Whether a Decision accepted (or changed) dropping `column` from the Clean dataset, as
    the export reads it."""
    decision = decision_of(f"drop:{column}", inputs)
    return stands(decision)


def _clean_dataset_columns(inputs: StepInputs) -> list[str]:
    """The Clean dataset's columns, each given its Lineage on the page: each column read
    (but one dropped), each new column the export made, and `part`. It reads the profile
    from the results, since the page's links are made from these columns."""
    profiles = inputs.earlier["type_proposals"].artifacts
    (profile,) = [artifact for artifact in profiles if artifact.id == PROFILE_ID]
    kept = [entry["column"] for entry in profile.data["profiles"]
            if not _is_dropped(entry["column"], inputs)]
    made = [record.column for record in _result(inputs, "clean_dataset_export").change_records]
    return [*kept, *made, PART_COLUMN]


def _clean_dataset_name(inputs: StepInputs) -> str | None:
    """The name of the Clean dataset this run exported: as the export handed it to the
    runner, or, where the export was kept from its Checkpoint, the Study's Clean dataset whose
    copy of the Run file holds this run's inputs and Decisions (the newest version, where
    several do); None where there is none."""
    items = _result(inputs, "clean_dataset_export").study_items
    if len(items) > 0:
        return items[0].name
    if inputs.study_folder is None:
        return None
    made = [folder for folder in inputs.study_folder.glob("clean-*")
            if _is_made_by(folder / RUN_FILE, inputs)]
    if len(made) == 0:
        return None
    return max(made, key=_version_of).name


def _version_of(folder: Path) -> int:
    """The version a Clean dataset's folder name ends in: 3 for `clean-orders-3`."""
    return int(folder.name.rsplit("-", 1)[-1])


def _is_made_by(copied_run_file: Path, inputs: StepInputs) -> bool:
    """Whether the Run file copied into a Clean dataset holds this run's inputs and
    Decisions."""
    if not copied_run_file.is_file():
        return False
    copied = read_run_file(copied_run_file)
    return (copied.get("inputs") == inputs.run_file["inputs"]
            and copied.get("decisions") == inputs.run_file["decisions"])
