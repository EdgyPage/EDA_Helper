"""Every script of the made Studies meant to break one matches: each Replay script (0.6 build
ticket 25), and each that predicts new rows (ticket 26).

`made_studies.py` says what each of the 40 holds. A run with `--full`, as CI's nightly is, takes
the KEPT ones, which hold each thing a Study can between them. All 40 run where the environment
variable MADE_STUDIES is `all`. Each is prepared, explored and its scripts run without the
Toolbox, and each model the run gave a score must have one that matches. Each model the run
saved must give the orders held back, as a new file, the predictions and intervals the run gave
them, whether the other dataset's rows are read from the Study or from a file given.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import run_log
from eda_helper.run_log.log import standing_rows
from explore_walks import opened_run, printed_by
from made_studies import KEPT, SEEDS, MadeStudy, explored_study, made_study
from test_predict_script import (assert_it_predicts, predicted_by_each,
                                 published_predictions_of, raw_rows_of, with_joined_columns)
from test_replay_models import (Explored, predicting_scripts_of, ran_without_the_toolbox,
                                table_at)

RUN = SEEDS if os.environ.get("MADE_STUDIES") == "all" else KEPT
READINGS = "clean-readings-1"


def test_the_studies_kept_hold_each_thing_the_40_do() -> None:
    assert len(SEEDS) == 40
    held = set().union(*(made_study(seed).traits for seed in SEEDS))
    assert set().union(*(made_study(seed).traits for seed in KEPT)) == held


@pytest.fixture(scope="module", params=RUN)
def made(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
         ) -> tuple[MadeStudy, Explored]:
    """A made Study, explored once for each test of it. No test changes it."""
    study = made_study(request.param)
    return study, explored_study(study, tmp_path_factory.mktemp("made") / "study")


@pytest.mark.slow
def test_every_script_of_a_made_study_matches(made: tuple[MadeStudy, Explored], tmp_path: Path
                                              ) -> None:
    study, explored = made
    scripts = explored.scripts
    log = standing_rows(run_log.read_log(explored.packet))
    # A fit that gives no chance for some row has no score, so there is none to make again.
    scored = {row.model for row in log if row.action == "model_fitted"} - {
        row.model for row in log if row.action == "model_not_scored"}
    assert scored
    differing = dict.fromkeys(sorted(scored - set(scripts)), "no script")
    ran = ran_without_the_toolbox(scripts.values(), tmp_path / "away")
    for model, left in ran.items():
        if left.result is None:
            differing[model] = left.printed
        elif left.result["verdict"] != "matches":
            differing[model] = left.result["differences"]
    assert differing == {}, study


@pytest.mark.slow
def test_every_saved_model_of_a_made_study_predicts_as_the_run_did(
        made: tuple[MadeStudy, Explored], tmp_path: Path) -> None:
    study, explored = made
    cards = {model: card for model, card in explored.cards().items() if "weight_files" in card}
    scripts = predicting_scripts_of(explored)
    assert cards
    differing = dict.fromkeys(sorted(set(cards) - set(scripts)), "no script")
    new = new_orders_of(explored)
    folder = tmp_path / "away"
    folder.mkdir()
    new.to_csv(folder / "new.csv", index=False)
    given = f"{READINGS}={explored.study_folder / 'raw' / 'readings.csv'}"
    ways = [[]] if study.link == "none" else [[], [given], [given, "--without-study-rows"]]
    asked = [(model, more) for model in cards if model in scripts for more in ways]
    left = predicted_by_each(
        [[scripts[model], folder / "new.csv", folder / f"{place}.csv",
          # The baseline reads no Predictor, so no other dataset.
          *(more if cards[model]["predictors"] else [])]
         for place, (model, more) in enumerate(asked)], folder)
    expected = {model: expected_of(explored, card, new, folder)
                for model, card in cards.items() if model in scripts}
    for (model, more), ran in zip(asked, left, strict=True):
        table, rows = expected[model]
        said = f"{model} {more}"
        if ran.table is None:
            differing[said] = ran.printed
            continue
        try:
            assert_it_predicts(ran.table.iloc[rows], table, said)
        except AssertionError as error:
            differing[said] = str(error)
    assert differing == {}, study


def new_orders_of(explored: Explored) -> pd.DataFrame:
    """The Study's orders as a new file, without what the Target is read from."""
    raw = table_at(explored.study_folder / "raw" / "orders.csv")
    return raw.drop(columns=[name for name in ("value", "closed_on") if name in raw])


def expected_of(explored: Explored, card: dict[str, object], new: pd.DataFrame, folder: Path
                ) -> tuple[pd.DataFrame, np.ndarray]:
    """What the script of the model of `card` must give, and of which of the `new` rows: what
    the run published of the rows held back, or for cox, the shares the Toolbox predicts of
    every row, given what the run joined to it."""
    if card["model"] != "cox":
        published = published_predictions_of(explored.run_folder, card)
        return published, raw_rows_of(explored.run_folder, card, published.index)
    source = folder / "joined.csv"
    with_joined_columns(explored.run_folder, card, new).to_csv(source, index=False)
    written = []
    printed_by(lambda: written.append(opened_run(explored.study_folder, "models").model(
        card["target"], "cox", card["predictor_set"]).predict(source)))
    table = table_at(written[0])
    shares = [name for name in table if name.startswith("share_without_event_")]
    assert shares
    return table[shares].replace("", "nan").astype(float), np.arange(len(new))
