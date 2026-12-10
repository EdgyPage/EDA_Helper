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

import pytest

from eda_helper import report, report_explore, report_explore_distributions
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import StepInputs, StepResult

from test_steps_explore_control_charts import (
    MEASURE, SHIFT_WARNING, TARGET, TARGET_CAPABILITY, Explored, explore_steps_of, explored,
    fills_run_file, write_fills,
)

__all__ = ["explored"]


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def distributions_part(folder: Path, content: dict[str, object],
                       results: dict[str, StepResult]) -> str:
    """The Target's distributions part of explore's Report, as the Report draws it from
    `results`."""
    inputs = StepInputs(run_file=content, earlier=results, study_folder=folder)
    links = report.links_of(inputs, [])
    (profile,) = report_explore._profiles_of(inputs)
    return report_explore_distributions._distributions_html(inputs, links, profile)


@pytest.fixture(scope="module")
def part(explored: Explored) -> str:
    return distributions_part(*explored)


def capability_title(column: str) -> str:
    return f"<title>Capability of {column} against its spec limits</title>"


def test_the_target_s_capability_is_drawn_beside_its_control_chart(part: str) -> None:
    chart = part.index("<b>graph:control-chart-fill_time</b>")
    assert chart < part.index(capability_title(TARGET))
    assert artifact_id_of("table:capability", TARGET) in report.CITED.findall(part)
    assert 'href="#guide-process-capability"' in part


def test_the_section_gives_every_index_with_its_interval(part: str) -> None:
    text = shown(part)
    for name in ("Pp", "Ppk", "Cp", "Cpk", "Z.bench"):
        assert re.search(
            rf"\b{re.escape(name)} [-\d.,]+ \(90\.0% interval [-\d.,]+ to [-\d.,]+\)",
            text), name
    assert "fall outside the spec limits" in text
    assert "a benchmark many customers ask for" in text
    assert "capable" not in text.lower().replace("capability", "")


def test_the_section_warns_where_the_i_mr_chart_flags_weeks(part: str) -> None:
    assert SHIFT_WARNING in shown(part)


def test_a_measured_predictor_s_capability_shows_too(part: str) -> None:
    assert capability_title(MEASURE) in part
    assert artifact_id_of("table:capability", TARGET, MEASURE) in report.CITED.findall(part)


def test_with_no_date_the_section_shows_pp_and_ppk_and_says_why(
        tmp_path: Path) -> None:
    folder = tmp_path / "study"
    write_fills(folder, dated=False)
    content = fills_run_file([TARGET_CAPABILITY])
    text = shown(distributions_part(folder, content, explore_steps_of(folder, content)))
    assert "Ppk" in text
    assert "these values have no date, so Cp and Cpk don't show" in text
    assert SHIFT_WARNING not in text
