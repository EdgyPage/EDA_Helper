"""The text part of explore's Report: a synthetic run with a free-text Predictor fits its
features and shows the terms that set a yes/no Target's levels apart, and no raw text value
appears in the Report, the Data packet or the run's Dashboard."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper.records import StepInputs
from test_report_explore import inputs_kept, part_of
from test_steps_explore import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                                new_explore_run, prepared_study)

ROWS = 2_400
# A word on 10 late rows: past the yes/no Target's ranking, but under the privacy floor.
RARE_WORD = "zanzibar"


def commented_orders(rows: int = ROWS) -> pd.DataFrame:
    """Synthetic orders over two years, seeded: an order number, a site, `late` (yes on about
    a fifth of the orders) and `comment`, free text that says "damaged" on most late orders
    and "fine" on most others, each value its own by its order number, and RARE_WORD on 10
    late orders."""
    rng = np.random.default_rng(1414)
    days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    late = rng.random(rows) < 0.2
    says_damaged = np.where(late, rng.random(rows) < 0.7, rng.random(rows) < 0.05)
    words = np.where(says_damaged, "the parcel arrived damaged and wet",
                     np.where(rng.random(rows) < 0.5, "the box arrived fine and dry",
                              "the driver handed the box over at the door"))
    words = words.astype(object)
    words[np.flatnonzero(late)[:10]] = f"the parcel went to {RARE_WORD} and arrived damaged"
    return pd.DataFrame({
        "order_date": days[np.arange(rows) % len(days)].strftime("%Y-%m-%d"),
        "order_id": [f"R{row:06d}" for row in range(rows)],
        "site": rng.choice(["north", "south", "east"], rows),
        "late": np.where(late, "yes", "no"),
        "comment": [f"{text} for order {row}" for row, text in enumerate(words)],
    })


@dataclasses.dataclass
class TextRun:
    """The explore run's folder, its Report's text, the Study's folder and the raw comments."""

    run_folder: Path
    study_folder: Path
    text: str
    raw: list[str]


@pytest.fixture(scope="module")
def text_run(tmp_path_factory: pytest.TempPathFactory) -> TextRun:
    raw = commented_orders()
    folder = prepared_study(tmp_path_factory.mktemp("text") / "study",
                            raw={"orders.csv": raw})
    run = new_explore_run(folder, {"late": ["site", "comment"]}, slug="text")
    edit_run_file(run._folder, lambda content: content["suite"].update(
        only=["baseline", "logit"]))
    kept: list[StepInputs] = []
    with inputs_kept(kept), fewer_resamples():
        go_to_the_end(run, decide_warned)
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    return TextRun(run_folder=run._folder, study_folder=folder, text=text,
                   raw=list(raw["comment"]))


def test_a_yes_no_target_s_text_part_shows_the_terms_that_set_its_levels_apart(
        text_run: TextRun) -> None:
    shown = part_of(text_run.text, "late", "text")
    assert "damaged" in shown
    assert RARE_WORD not in text_run.text


def test_no_raw_text_value_appears_in_the_report_the_packet_or_the_dashboard(
        text_run: TextRun) -> None:
    files = [path for path in text_run.run_folder.rglob("*")
             if path.suffix in (".html", ".json", ".csv", ".txt", ".md")]
    files += list(text_run.study_folder.glob("dashboard-run-explore-text-*.html"))
    assert any(path.name == "report.html" for path in files)
    for path in files:
        written = path.read_text(encoding="utf-8", errors="replace")
        assert RARE_WORD not in written, path
        leaked = [value for value in text_run.raw if value in written]
        assert not leaked, (path, leaked[:3])
