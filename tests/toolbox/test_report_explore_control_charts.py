"""The weekly control charts in explore's Report, and the process capability beside them
(`eda_helper/report_explore_control_charts.py`), drawn from the distributions step's results
on the Clean dataset `test_steps_explore_control_charts` writes: each capability shows as its
own section beside its column's control chart, with its graph, every index with its
interval, the benchmark, the Statistics guide's entry and, where the weekly I-MR chart flags
weeks, the warning that the process shifted.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import report, report_explore
from eda_helper.report_pages import CITED
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import StepInputs, StepResult
from eda_helper.report_explore_control_charts import unusual_weeks_html
from eda_helper.suite_control_charts import ControlChart, weekly_chart_of

from test_steps_explore_control_charts import (
    DAY_COUNT, MEASURE, SHIFT_WARNING, TARGET, TARGET_CAPABILITY, Explored, explore_steps_of,
    explored, fills_run_file, write_fills,
)

__all__ = ["explored"]


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def performance_part(folder: Path, content: dict[str, object],
                       results: dict[str, StepResult]) -> str:
    """The Target's process performance section of explore's Report, as the Report draws it from
    `results`."""
    inputs = StepInputs(run_file=content, earlier=results, study_folder=folder)
    links = report.links_of(inputs, [])
    section, = report_explore.process_performance(inputs, links)
    return section.finding


@pytest.fixture(scope="module")
def part(explored: Explored) -> str:
    return performance_part(*explored)


def capability_title(column: str) -> str:
    return f"<title>Capability of {column} against its spec limits</title>"


def test_the_target_s_capability_is_drawn_beside_its_control_chart(part: str) -> None:
    chart = part.index("<b>graph:control-chart-fill_time</b>")
    assert chart < part.index(capability_title(TARGET))
    assert artifact_id_of("table:capability", TARGET) in CITED.findall(part)
    assert 'href="#guide-process-capability"' in part


def test_the_section_gives_every_index_with_its_interval(part: str) -> None:
    text = shown(part)
    for name in ("Pp", "Ppk", "Cp", "Cpk", "Z.bench"):
        assert re.search(
            rf"\b{re.escape(name)} [-\d.,]+ \(90% interval [-\d.,]+ to [-\d.,]+\)",
            text), name
    assert "fall outside the spec limits" in text
    assert "a reference many customers ask for" in text
    assert "capable" not in text.lower().replace("capability", "")


def test_the_section_warns_where_the_i_mr_chart_flags_weeks(part: str) -> None:
    assert SHIFT_WARNING in shown(part)


def test_a_measured_predictor_s_capability_shows_too(part: str) -> None:
    assert capability_title(MEASURE) in part
    assert artifact_id_of("table:capability", TARGET, MEASURE) in CITED.findall(part)


def test_with_no_date_the_section_shows_pp_and_ppk_and_says_why(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_fills(folder, dated=False)
    content = fills_run_file([TARGET_CAPABILITY])
    text = shown(performance_part(folder, content, explore_steps_of(folder, content)))
    assert "Ppk" in text
    assert "these values have no date, so Cp and Cpk don't show" in text
    assert SHIFT_WARNING not in text


# --- Weeks held out, moving ranges, and what the page doesn't chart --------------------------


@pytest.fixture(scope="module")
def held_out_part(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The section where whole weeks went to Validation and Confirmation, with a chart asked
    for the measured Predictor and for the day count, and no specification."""
    folder = tmp_path_factory.mktemp("held-out") / "study"
    write_fills(folder, weeks_held_out=True)
    content = fills_run_file([f"control_chart:{MEASURE}", f"control_chart:{DAY_COUNT}"])
    content["objective"]["targets"][0]["predictors"].append(DAY_COUNT)
    return performance_part(folder, content, explore_steps_of(folder, content))


def test_the_page_says_which_weeks_the_chart_holds_and_why_the_others_are_missing(
        held_out_part: str) -> None:
    text = shown(held_out_part)
    assert text.count("30 of the 40 weeks") >= 2
    assert "Validation" in text and "Confirmation" in text


def test_a_count_of_days_is_not_charted_and_the_page_says_why(held_out_part: str) -> None:
    assert f"control-chart-{TARGET}-{DAY_COUNT}" not in held_out_part
    said = [line for line in re.split(r"(?<=[.])\s|\n", shown(held_out_part))
            if DAY_COUNT in line]
    assert any("counts" in line and "days" in line for line in said), said


def test_with_no_spec_limits_the_page_says_capability_was_not_measured(
        held_out_part: str, part: str) -> None:
    assert "no specification" in shown(held_out_part).lower()
    assert "no specification" not in shown(part).lower()


def test_the_chart_s_name_is_in_words(held_out_part: str) -> None:
    assert "i_mr" not in shown(held_out_part)
    assert "individuals and moving range chart" in shown(held_out_part).lower()


def _weekly_chart(means: list[float], *, days_apart: int = 7) -> ControlChart:
    dates = pd.Series(pd.Timestamp("2024-01-01")
                      + pd.to_timedelta(days_apart * np.arange(len(means)), unit="D"))
    chart = weekly_chart_of(pd.Series(means), dates, [])
    assert chart is not None
    return chart


# Weekly means of which the one in the week of 2024-04-29 leaps past the moving range's limit
# while none passes its own.
LEAPING = [-0.5, 0.5] * 7 + [-0.5, -1.0, -2.0, 2.0, 1.0, 0.5]


def test_a_moving_range_past_its_limit_is_told_and_no_week_is_said_of_its_panel_alone() -> None:
    text = shown(unusual_weeks_html(_weekly_chart(LEAPING), "minutes"))
    assert "the week of 2024-04-29" in text and "moving range" in text.lower()
    (none_beyond,) = re.findall(r"No week[^.]*\.", text)
    assert re.search(r"\b(value|mean)s?\b", none_beyond), none_beyond
    assert "moving range" not in none_beyond.lower(), none_beyond
    assert "is a jump" in text


def test_where_no_week_is_beyond_either_panel_s_limits_the_sentence_names_both() -> None:
    text = shown(unusual_weeks_html(_weekly_chart([10.0, 11.0] * 10), "minutes"))
    assert "No week" in text and "moving range" in text.lower()
    assert "is a jump" not in text
    assert re.search(r"\b(value|mean)s?\b", text), text


def test_with_no_limits_no_week_is_said_to_lie_within_them() -> None:
    text = shown(unusual_weeks_html(_weekly_chart([10.0, 11.0] * 6, days_apart=14), "minutes"))
    assert "No week" not in text
    assert "no limits" in text.lower()
