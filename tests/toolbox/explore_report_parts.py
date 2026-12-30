"""Explore's Report written again from changed step results, and the readers of its sections,
that several test files share.
"""

from __future__ import annotations

import copy
import dataclasses
import html
import re
from pathlib import Path

import numpy as np
import pandas as pd

import report_checks
from eda_helper import report
from eda_helper import report_publish, workflows
from eda_helper.records import StepInputs
from explore_walks import Written, read_content
from test_steps_explore import card_id_of


def written_again(example: Written, inputs: StepInputs, name: str) -> Written:
    """Publish changed evidence in its own folder."""
    return publish_example(example, inputs, example.report_file.parent / Path(name).stem)


def publish_example(example: Written, inputs: StepInputs, folder: Path) -> Written:
    folder.mkdir(exist_ok=True)
    plan = workflows.EXPLORE.report(inputs)
    content = read_content(example.report_file.parent)
    content.update({key: inputs.run_file[key] for key in content if key in inputs.run_file})
    entry = report_publish.publish(folder, inputs, plan, workflows.EXPLORE.topics,
                                   content, rebuilt=True)
    return Written(report_file=entry, text=report_checks.published_text(folder), inputs=inputs)


def sections_matching(text: str, pattern: str) -> str:
    matches = re.findall(rf'<section id="{pattern}">(.*?)</section>', text, re.DOTALL)
    assert matches, pattern
    return "\n".join(matches)


def section_of(text: str, anchor: str) -> str:
    return sections_matching(text, re.escape(anchor))


def part_of(text: str, target: str, key: str) -> str:
    if key == "cards":
        return sections_matching(text, rf'card:{card_id_of(target, "")}-[^"]+')
    return section_of(text, f"{report.target_anchor_of(target)}-{key}")


def artifact_of(inputs: StepInputs, artifact_id: str) -> object:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for result in inputs.earlier.values() for item in result.artifacts
             if item.id == artifact_id]
    assert len(found) == 1, artifact_id
    return found[0]


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def flat_text_of(part: str) -> str:
    """A part of the Report as the words a person reads, tags left out and spaces made one."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", part)).split())


# --- The leaderboard -------------------------------------------------------------------------


def with_leaderboard(inputs: StepInputs, artifact_id: str, board: pd.DataFrame) -> StepInputs:
    """A copy of `inputs` whose leaderboard `artifact_id` holds `board`, whichever step made
    it."""
    planted = copy.deepcopy(inputs)
    for step, result in planted.earlier.items():
        if artifact_id in [item.id for item in result.artifacts]:
            planted.earlier[step] = dataclasses.replace(result, artifacts=[
                dataclasses.replace(item, data=board) if item.id == artifact_id else item
                for item in result.artifacts])
            return planted
    raise AssertionError(f"no step made {artifact_id}")


def sized(board: pd.DataFrame) -> pd.DataFrame:
    """The planted leaderboard `board` with the models step's columns on each model's size,
    every model reading three Predictors."""
    return board.assign(predictor_count=3, size_group="3-4", best_with_fewer="",
                        score_with_fewer=np.nan)
