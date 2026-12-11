"""What 0.4 adds to the Copilot files for writing a Run file, reading a Report and choosing
models: `copilot/02-writing-a-run-file.md`, `copilot/05-reading-a-report.md` and
`copilot/08-choosing-models.md` (0.4 build ticket 32, G7).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, notebook cells calling only
public names, dev and held-out tasks, file 02's JSON blocks taking the Run file check) run
over the whole folder in `test_copilot_files.py`, and every task's good answer passes in
`test_copilot_eval.py`; the simulated rounds run once, in ticket 35. This file pins what 0.4
adds to the three files:

- 02 teaches a time-to-event Target in both its shapes, a Target's `better`,
  `smallest_difference` and `spread_by`, `columns.locations`, a `capability:` request in
  `suite.add`, and the text and location settings of `columns.features`, each in a JSON block.
- 05 teaches reading the detectable difference, groups called "alike", capability, the best
  level and its four readings, and Kaplan-Meier curves with their censored rows.
- 08 teaches `cox` and scoring it by Harrell's C.
- None names a planning record, and each task set asks for what the file now teaches, in dev
  and in held-out.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import copilot_eval
from eda_helper.best_level import READINGS
from eda_helper.run_file import BETTER, DURATION_EVENT_KEYS, LOCATION_KEYS, START_END_KEYS

ROOT = Path(__file__).resolve().parents[2]
WRITING_A_RUN_FILE = ROOT / "copilot" / "02-writing-a-run-file.md"
READING_A_REPORT = ROOT / "copilot" / "05-reading-a-report.md"
CHOOSING_MODELS = ROOT / "copilot" / "08-choosing-models.md"
# The file 05 split its model and data parts into (0.4 build ticket 39).
MODEL_AND_DATA_PARTS = ROOT / "copilot" / "18-a-report-s-model-and-data-parts.md"
BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
# What a shipped file never names: a planning record, its tickets, gaps or questions.
PLANNING_RECORD = re.compile(r"\.scratch|\bticket\b|\bG\d+\b|\bD\d\d\b|\bQ\d+\b|"
                             r"\bv0\d?b-\d+|build map", re.IGNORECASE)
# A Target's optional keys 0.4 adds.
TARGET_OPTIONS = ("better", "smallest_difference", "spread_by")
# The text settings and the location settings of `columns.features`.
TEXT_SETTINGS = ("terms", "word_pairs", "tfidf")
LOCATION_SETTINGS = ("radius_km", "location_clusters")
CAPABILITY = "capability:"


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def named(text: str, word: str) -> bool:
    return f"`{word}`" in text or f'"{word}"' in text


def json_blocks(path: Path) -> list[dict[str, object]]:
    return [json.loads(code) for found, code in BLOCK.findall(text_of(path))
            if found == "json"]


def targets_shown(path: Path) -> list[dict[str, object]]:
    return [target for sections in json_blocks(path)
            for target in sections.get("objective", {}).get("targets", [])]


def features_shown(path: Path) -> list[dict[str, object]]:
    return [sections.get("columns", {}).get("features", {}) for sections in json_blocks(path)]


def tasks_of(stem: str) -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / f"{stem}.toml"
    return copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)


def edits_where(stem: str, wanted) -> list[copilot_eval.Task]:
    """The Run file edit tasks with an expected (path, value) that `wanted` accepts."""
    return [task for task in tasks_of(stem) if task.kind == "run_file_edit"
            and any(wanted(path, value) for path, value in task.expect.items())]


def reports_saying(stem: str, words: str) -> list[copilot_eval.Task]:
    """The Report explanation tasks whose pasted Report says `words`."""
    return [task for task in tasks_of(stem)
            if task.kind == "report_explanation" and words.lower() in task.report.lower()]


def target_key_is(key: str):
    pattern = re.compile(rf"objective\.targets\.\d+\.{key}")
    return lambda path, value: pattern.fullmatch(path) is not None


def time_to_event_target(path: str, value: object) -> bool:
    if re.fullmatch(r"objective\.targets\.\d+\.target", path):
        return isinstance(value, dict)
    shape = "|".join(START_END_KEYS + DURATION_EVENT_KEYS)
    return re.fullmatch(rf"objective\.targets\.\d+\.target\.({shape})", path) is not None


def locations(path: str, value: object) -> bool:
    return path == "columns.locations" or path.startswith("columns.locations.")


def as_list(value: object) -> list[object]:
    return value if isinstance(value, list) else [value]


def names_time_to_event(text: str) -> bool:
    return "time-to-event" in text.lower() or "time to event" in text.lower()


def capability_request(path: str, value: object) -> bool:
    return path.startswith("suite.add") and any(
        isinstance(item, str) and item.startswith(CAPABILITY) for item in as_list(value))


def feature_setting(settings: tuple[str, ...]):
    return lambda path, value: any(
        path == f"columns.features.{name}" or path.startswith(f"columns.features.{name}.")
        for name in settings)


def cox_requested(path: str, value: object) -> bool:
    return (path.split(".")[:2] in (["suite", "add"], ["suite", "only"])
            and "cox" in as_list(value))


# What 02's new tasks edit, by name.
NEW_EDITS = {
    "better": target_key_is("better"),
    "smallest_difference": target_key_is("smallest_difference"),
    "spread_by": target_key_is("spread_by"),
    "time_to_event": time_to_event_target,
    "locations": locations,
    "capability": capability_request,
    "text_settings": feature_setting(TEXT_SETTINGS),
    "location_settings": feature_setting(LOCATION_SETTINGS),
}


# File 02, writing a Run file.

def test_writing_a_run_file_names_a_target_s_better_smallest_difference_and_spread_by() -> None:
    text = text_of(WRITING_A_RUN_FILE)
    for key in TARGET_OPTIONS:
        assert f"`{key}`" in text, key
    for way in BETTER:
        assert named(text, way), way


def test_writing_a_run_file_names_both_shapes_of_a_time_to_event_target() -> None:
    text = text_of(WRITING_A_RUN_FILE)
    assert names_time_to_event(text)
    for key in START_END_KEYS + DURATION_EVENT_KEYS:
        assert named(text, key), key


def test_writing_a_run_file_names_locations_and_capability() -> None:
    text = text_of(WRITING_A_RUN_FILE)
    assert "`columns.locations`" in text
    for key in LOCATION_KEYS:
        assert named(text, key), key
    assert CAPABILITY in text


@pytest.mark.parametrize("setting", TEXT_SETTINGS + LOCATION_SETTINGS)
def test_writing_a_run_file_names_each_text_and_location_setting(setting: str) -> None:
    assert named(text_of(WRITING_A_RUN_FILE), setting), setting


def test_writing_a_run_file_shows_a_target_s_new_keys_in_a_json_block() -> None:
    shown = {key for target in targets_shown(WRITING_A_RUN_FILE) for key in target}
    assert set(TARGET_OPTIONS) <= shown


def test_writing_a_run_file_shows_each_time_to_event_shape_in_a_json_block() -> None:
    shapes = [set(target["target"]) - {"censor_date"}
              for target in targets_shown(WRITING_A_RUN_FILE)
              if isinstance(target.get("target"), dict)]
    assert set(START_END_KEYS) - {"censor_date"} in shapes
    assert set(DURATION_EVENT_KEYS) in shapes


def test_writing_a_run_file_shows_locations_capability_and_settings_in_json_blocks() -> None:
    blocks = json_blocks(WRITING_A_RUN_FILE)
    assert any(sections.get("columns", {}).get("locations") for sections in blocks)
    assert any(isinstance(item, str) and item.startswith(CAPABILITY)
               for sections in blocks for item in sections.get("suite", {}).get("add", []))
    shown = {key for features in features_shown(WRITING_A_RUN_FILE) for key in features}
    assert set(TEXT_SETTINGS) & shown
    assert set(LOCATION_SETTINGS) & shown


# File 05, reading a Report.

@pytest.mark.parametrize("words", ("detectable difference", "alike", "capability", "Cpk",
                                   "best level", "Kaplan-Meier", "censored"))
def test_reading_a_report_teaches_each_new_reading(words: str) -> None:
    text = text_of(READING_A_REPORT) + text_of(MODEL_AND_DATA_PARTS)
    assert words.lower() in text.lower(), words


@pytest.mark.parametrize("reading", READINGS.values())
def test_reading_a_report_names_each_of_the_best_level_s_four_readings(reading: str) -> None:
    assert reading in text_of(READING_A_REPORT) + text_of(MODEL_AND_DATA_PARTS), reading


# File 08, choosing models.

def test_choosing_models_names_cox_and_harrell_s_c() -> None:
    text = text_of(CHOOSING_MODELS)
    assert named(text, "cox")
    assert "Harrell's C" in text
    assert "Kaplan-Meier" in text
    assert names_time_to_event(text)


# The three files.

@pytest.mark.parametrize("path", (WRITING_A_RUN_FILE, READING_A_REPORT, CHOOSING_MODELS),
                         ids=lambda p: p.stem)
def test_the_file_names_no_planning_record(path: Path) -> None:
    assert PLANNING_RECORD.findall(text_of(path)) == []


# Their tasks.

@pytest.mark.parametrize("wanted", NEW_EDITS.values(), ids=list(NEW_EDITS))
def test_writing_a_run_file_tasks_edit_each_new_key(wanted) -> None:
    assert edits_where("02-writing-a-run-file", wanted)


def test_writing_a_run_file_s_new_tasks_sit_in_dev_and_held_out() -> None:
    found = edits_where("02-writing-a-run-file", lambda path, value: any(
        wanted(path, value) for wanted in NEW_EDITS.values()))
    assert {task.split for task in found} == {"dev", "held_out"}


@pytest.mark.parametrize("words", ("detectable", "alike", "Cpk", "Kaplan-Meier"))
def test_reading_a_report_tasks_explain_each_new_reading(words: str) -> None:
    assert reports_saying("05-reading-a-report", words), words


def test_reading_a_report_tasks_explain_a_best_level_reading() -> None:
    assert any(reports_saying("05-reading-a-report", reading) for reading in READINGS.values())


def test_reading_a_report_s_new_tasks_sit_in_dev_and_held_out() -> None:
    found = [task for words in ("detectable", "alike", "Cpk", "Kaplan-Meier",
                                *READINGS.values())
             for task in reports_saying("05-reading-a-report", words)]
    assert {task.split for task in found} == {"dev", "held_out"}


def test_choosing_models_tasks_ask_for_cox_and_read_harrell_s_c() -> None:
    edits = edits_where("08-choosing-models", cox_requested)
    reads = reports_saying("08-choosing-models", "Harrell's C")
    assert edits
    assert reads
    assert {task.split for task in edits + reads} == {"dev", "held_out"}
