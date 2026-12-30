"""What explore's Report says of the guided search: the winner beside the plain fit, the
search's path, the Target gate, what the rounds ruled out, and the beginner readers' stops on
them. The example's Report is the one `test_report_explore.py` reads
(`explore_walks.walked_example`), written again with a search's results planted, as the walk
runs with the search off.
"""

from __future__ import annotations

import copy
import dataclasses
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import report_checks
from eda_helper import (intervals, model_cards, report, report_explore, report_explore_cards,
                        report_explore_leaderboards, report_explore_pruning, screens, search,
                        segments, steps_explore, suite_models, text)
from eda_helper.artifacts import artifact_id_of, packet_path_of
from eda_helper.paths import PACKET_FOLDER
from eda_helper.records import ArtifactData, StepInputs
from test_segments import LONE_WINNER, number_candidates
from explore_walks import Written, written_example
from explore_searches import (PATH_TABLE, RUNGS_TABLE, SEARCH_PROFILE, STAGES_TABLE, board_in,
                              mixed_study, path_item, planted_screens, recorded_search,
                              searched, with_test_grid, yes_no_list_study)
from test_steps_explore_search import (RULED_OUT, PREDICTOR_RECORD, class_study, gate_study,
                                       near_copies_study, product_study, record_of)
from test_steps_explore_search_lists import rote_list_study
from test_steps_explore import SEARCH_GAIN, card_id_of
from explore_report_parts import (artifact_of, flat_text_of, part_of, publish_example, shown,
                                  sized, with_leaderboard, written_again)


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The same run and Report of a smaller example fitting only SMALL_SUITE, as
    `test_steps_explore.explored` runs it: for the tests that read the Report's shape,
    not what the run finds."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example-small"),
                           small=True)


# --- The search beside the plain fit ----------------------------------------------------------


# What the Report says where the winner's gain over the plain fit has an interval holding 0:
# that no difference was shown, never that the two do as well (the user's answer of
# 2026-12-09, Q15).
NOT_CONFIRMED = "no difference was shown"
# Words that claim the two are equal, which an interval holding 0 doesn't show.
AS_GOOD = ("about as well", "just as good")
# What the Report says where the plain fit is clearly better on Confirmation.
PLAIN_FIT_BETTER = "the plain fit did better on the Confirmation part"


def with_search_gain(inputs: StepInputs, low: float, high: float) -> StepInputs:
    """A copy of `inputs` whose Confirmation step compares order_value's leaderboard winner
    with its best plain fit at a gain from `low` to `high`."""
    planted = copy.deepcopy(inputs)
    board = artifact_of(planted, artifact_id_of("table:leaderboard", "order_value")).data
    plain = board.loc[board["plain_fit"].astype(bool), "model"].iloc[0]
    gain_id = artifact_id_of(SEARCH_GAIN, "order_value")
    gain = ArtifactData(id=gain_id, kind="table", title="The search's gain over the plain fit",
                        caption="The winner's gain over the plain fit on Confirmation.",
                        n=100, data=pd.DataFrame([{
                            "winner": board["model"].iloc[0], "plain_fit": plain,
                            "measure": "median_error", "gain": (low + high) / 2,
                            "gain_low": low, "gain_high": high}]))
    confirmation = planted.earlier["confirmation"]
    kept = [item for item in confirmation.artifacts if item.id != gain_id]
    planted.earlier["confirmation"] = dataclasses.replace(confirmation,
                                                          artifacts=[*kept, gain])
    return planted


def written_with_search_gain(example: Written, low: float, high: float, folder: Path
                            ) -> Written:
    """The Report written in `folder` from `with_search_gain(example.inputs, low, high)`,
    beside a copy of the example's Data packet holding the planted gain: the walks run with
    the search off, so their Confirmation writes no gain of its own."""
    planted = with_search_gain(example.inputs, low, high)
    return publish_example(example, planted, folder)


def test_a_search_gain_whose_interval_includes_0_is_said_not_confirmed(
        example: Written, tmp_path: Path) -> None:
    written = written_with_search_gain(example, -0.4, 0.9, tmp_path)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert NOT_CONFIRMED in confirmation
    # A size with no sign beside a signed interval read as outside it (0.6's ticket 30).
    assert "scored 0.25 lower in median error" in confirmation
    assert "interval from 0.4 higher to 0.9 lower" in confirmation
    assert "Checked on Confirmation" in confirmation


def test_a_confirmed_search_gain_says_nothing_of_the_plain_fit_doing_as_well(
        example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, 0.2, 0.9),
                            "gain-confirmed.html")
    assert NOT_CONFIRMED not in shown(part_of(written.text, "order_value", "confirmation"))


def test_a_search_gain_holding_0_claims_no_equality(example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, -0.4, 0.9),
                            "gain-unconfirmed.html")
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert NOT_CONFIRMED in confirmation
    # A size with no sign beside a signed interval read as outside it (0.6's ticket 30).
    assert "scored 0.25 lower in median error" in confirmation
    assert "interval from 0.4 higher to 0.9 lower" in confirmation
    assert not any(words in confirmation for words in AS_GOOD), confirmation


def test_a_plain_fit_clearly_better_on_confirmation_gets_its_own_sentence(
        example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, -0.9, -0.2),
                            "plain-fit-better.html")
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert PLAIN_FIT_BETTER in confirmation, confirmation
    assert NOT_CONFIRMED not in confirmation


def test_the_leaderboard_shows_each_candidate_s_stage_choices_and_the_plain_fit(
        example: Written) -> None:
    candidates = number_candidates(LONE_WINNER)
    candidates["plain_fit"] = candidates["model"] == "ols (full)"
    for stage in search.stage_options_of("numeric"):
        candidates[stage] = "plain fit's"
    candidates["interactions"] = ["0" if plain else "10" for plain in candidates["plain_fit"]]
    board = sized(segments.leaderboard_of(candidates, size=10, yes_no=False))
    planted = with_leaderboard(example.inputs, artifact_id_of("table:leaderboard",
                                                               "order_value"), board)
    written = written_again(example, planted, "stage-choices.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    models = part_of(written.text, "order_value", "models")
    after = models[models.index("The leaderboard of"):]
    top = after[after.index("<table"):after.index("</table>")]
    assert re.search(r"<th[^>]*>\s*interactions\s*</th>", top), "a stage's choice"
    assert "plain fit" in shown(top), "the plain fit's row, marked"


# --- The search's path: what was tried, and why the winner won --------------------------------


# The sentence on choosing the best of many candidates on Validation, with its count.
WINNERS_CURSE = ("Choosing the best of {count} candidates on the Validation part flatters its "
                 "score there; the Confirmation part's score, checked once, is the fair one.")
# The planted path of order_value's search: each stage's options, the scores each stand-in
# had there and its choice, the halving's rounds, and the best score by fits spent.
PLANTED_STAGES = {"rote_features": (["off", "on"], {"ols": "on", "gradient_boosting": "off"}),
                  "interactions": (["0", "10", "25"], {"ols": "10", "gradient_boosting": "0"}),
                  "predictors": (["full", "pruned"], {"ols": "pruned",
                                                      "gradient_boosting": "full"})}
PLANTED_RUNGS = [("ols", 1, 6, 2), ("ols", 2, 2, 1), ("ols", 3, 1, 0),
                 ("gradient_boosting", 1, 9, 3), ("gradient_boosting", 2, 3, 1),
                 ("gradient_boosting", 3, 1, 0)]
PLANTED_CANDIDATES = 15


def path_part(text: str, target: str) -> str:
    """The search path on the Model selection Topic."""
    return part_of(text, target, "search")


def tables_in(part: str) -> list[str]:
    """Each table's HTML in `part`."""
    return re.findall(r"<table\b.*?</table>", part, re.DOTALL)


def cells_of(row: str) -> list[str]:
    """Each cell's shown text in one table row's HTML."""
    return [shown(cell).strip() for cell in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", row,
                                                       re.DOTALL)]


def rows_of(table: str) -> list[list[str]]:
    """Each row of `table` as its cells' shown text."""
    return [cells_of(row) for row in re.findall(r"<tr\b.*?</tr>", table, re.DOTALL)]


def path_artifacts(target: str, past_budget: str | None) -> list[ArtifactData]:
    """The planted path of `target`'s search, as the models step would make it."""
    trials = [{"stage": stage, "option": option, "stand_in": stand_in,
               "validation_score": 10.0 - place, "validation_low": 9.0 - place,
               "validation_high": 11.0 - place, "chosen": choices[stand_in] == option,
               "same_list_as": "", "predictors": "amount, site",
               "rote_features_left_out": False, "components": None,
               "predictor_count": 5 - place if stage == "predictors" else None}
              for stage, (options, choices) in PLANTED_STAGES.items()
              for stand_in in choices for place, option in enumerate(options)]
    rungs = pd.DataFrame(PLANTED_RUNGS, columns=["model", "rung", "entered", "went_on"])
    path = pd.DataFrame({"fits_spent": [1, 2, 4, 8, 15, 21],
                         "best_validation_score": [12.0, 11.0, 9.5, 9.5, 8.25, 8.0]})
    return [
        ArtifactData(id=artifact_id_of(STAGES_TABLE, target), kind="table",
                     title="The search's stages", caption="Each option each stand-in tried.",
                     n=100, data=pd.DataFrame(trials)),
        ArtifactData(id=artifact_id_of(RUNGS_TABLE, target), kind="table",
                     title="The halving's rounds", caption="Candidates in each round.",
                     n=100, data=rungs),
        ArtifactData(id=artifact_id_of(PATH_TABLE, target), kind="table",
                     title="The best score so far", caption="By fits spent.", n=100, data=path),
        ArtifactData(id=artifact_id_of(SEARCH_PROFILE, target), kind="test result",
                     title="The search", caption="Its candidates and budget.", n=100,
                     data={"candidates": PLANTED_CANDIDATES, "past_budget": past_budget,
                           "training_rows": 9_000, "emptied_lists": []})]


def written_with_path(example: Written, folder: Path, past_budget: str | None = None, *,
                      skipped: str | None = None
                      ) -> Written:
    """The Report written in `folder` from the example's inputs with order_value's search path
    planted in its models step, beside a copy of the example's Data packet holding it: the
    walks run with the search off, so they make no path of their own."""
    planted = copy.deepcopy(example.inputs)
    made = path_artifacts("order_value", past_budget)
    if skipped is not None:
        stages, _, _, profile = made
        made[0] = dataclasses.replace(stages, data=stages.data.drop(index=0))
        profile.data["skipped"] = [skipped]
    models = planted.earlier["models"]
    planted.earlier["models"] = dataclasses.replace(models,
                                                    artifacts=[*models.artifacts, *made])
    return publish_example(example, planted, folder)


def assert_stage_tables(part: str, stages: dict[str, tuple[list[str], set[str]]]) -> None:
    """Each stage of `stages` (its options, and the options chosen) has a table of its own in
    `part`, every option a row and each choice marked "(frozen)"."""
    tables = tables_in(part)
    for stage, (options, chosen) in stages.items():
        found = [table for table in tables
                 if all(any(option in cells for cells in rows_of(table)) or
                        any(f"{option} (frozen)" in cells for cells in rows_of(table))
                        for option in options)]
        assert found, stage
        assert any(all(any(f"{option} (frozen)" in cells for cells in rows_of(table))
                       for option in chosen) for table in found), stage
    assert len(tables) >= len(stages) + 1, "one table per stage, and the halving's"


def assert_rung_rows(part: str, rungs: list[tuple[str, int, int, int]]) -> None:
    """Every round of `rungs`, a model's candidates entering it and going on, is a row of one
    of `part`'s tables."""
    rows = [cells for table in tables_in(part) for cells in rows_of(table)]
    for model, rung, entered, went_on in rungs:
        assert any(any(model in cell for cell in cells) and str(rung) in cells and
                   str(entered) in cells and str(went_on) in cells for cells in rows), (
            model, rung)


def assert_path_graph(part: str) -> None:
    """`part` draws the best Validation score so far against the fits spent."""
    assert re.search(r'<svg[^>]*class="chart[^"]*"', part), "the graph, drawn"
    assert "Best Validation score so far by scores asked for" in shown(part)


def test_the_search_s_path_shows_each_stage_the_rungs_the_graph_and_the_count(
        example: Written, tmp_path: Path) -> None:
    written = written_with_path(example, tmp_path)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    part = path_part(written.text, "order_value")
    assert_stage_tables(part, {stage: (options, set(choices.values()))
                               for stage, (options, choices) in PLANTED_STAGES.items()})
    assert_rung_rows(part, PLANTED_RUNGS)
    assert_path_graph(part)
    assert WINNERS_CURSE.format(count=PLANTED_CANDIDATES) in " ".join(shown(part).split())
    assert "past its budget" not in shown(part)


def test_the_search_path_distinguishes_tried_options_from_scored_ones(
        example: Written, tmp_path: Path) -> None:
    skipped = "ols had no Validation score with option off at the rote features stage."
    written = written_with_path(example, tmp_path, skipped=skipped)
    path = " ".join(shown(path_part(written.text, "order_value")).split())
    assert skipped in path
    assert "It scored each option" not in path
    assert "Each rote features option's Validation score" not in path
    assert "15 candidates" in path


def searched_path_of(inputs: StepInputs) -> str:
    """The search's path as Model selection writes it after the models step of `inputs`."""
    inputs.earlier["models"] = searched(inputs)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    _, path = report_explore.model_selection(inputs, report.links_of(inputs, predictors))
    return path.finding


def rows_by_option(table: str) -> dict[str, list[str]]:
    """The first row of each option in a stage's `table`, its choice's mark left out."""
    rows = {}
    for cells in rows_of(table):
        if len(cells) > 1:
            rows.setdefault(cells[1].removesuffix(" (frozen)"), cells)
    return rows


def sentences_of(part: str) -> list[str]:
    """Each sentence `part` shows."""
    return re.split(r"(?<=[.])\s+", flat_text_of(part))


def assert_says_best_of(part: str, lists: int) -> None:
    """`part` says once that a choice is the best of `lists` different lists, so its score
    flatters it and Confirmation is the check."""
    (said,) = [sentence for sentence in sentences_of(part) if "different lists" in sentence]
    assert re.search(rf"\b{lists}\b", said), said
    assert "Confirmation" in said, said


def test_the_predictors_table_says_what_each_list_is_holds_and_shares(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    signals = ["signal_0", "signal_1", "signal_2"]
    planted_screens(monkeypatch, {"mutual_information": signals, "relief": signals,
                                  "stability": ["signal_2"]}, unconverged_fits=1_234)
    monkeypatch.setattr(screens, "STABILITY_ROWS", 97)
    part = searched_path_of(with_test_grid(yes_no_list_study(tmp_path)))
    (table,) = [table for table in tables_in(part) if "mutual_information" in shown(table)]
    rows = rows_by_option(table)
    assert "43" in rows["full"]
    assert "3" in rows["mutual_information"] and "relief" in rows["mutual_information"]
    assert "1" in rows["stability"]
    assert "<code>stability</code>: signal_2" in part, "each list's Predictors, to open"
    assert "relief" not in rows, "one fit, one row"
    for entry in ("mutual-information", "relieff", "stability-selection"):
        assert f'href="#guide-{entry}"' in part, entry
    said = sentences_of(part)
    assert any("grid" in sentence and re.search(r"\bkept no", sentence) for sentence in said)
    # Elastic net fits a number Target alone: it didn't run here, which isn't keeping nothing.
    about_elastic_net = [sentence for sentence in said if "elastic_net" in sentence]
    assert any("number Target" in sentence for sentence in about_elastic_net)
    # What to know of how stability selection ran: its sample, and the fits that hadn't settled.
    assert any("97" in sentence and "sample" in sentence for sentence in said)
    assert any("1,234" in sentence and "converged" in sentence for sentence in said)
    assert_says_best_of(part, 3)


def list_trials(tries: list[tuple[str, str, float, bool]]) -> pd.DataFrame:
    """A predictors stage's trials: each stand-in, option, Validation score and choice."""
    return pd.DataFrame([{"stand_in": stand_in, "option": option, "validation_score": score,
                          "chosen": chosen} for stand_in, option, score, chosen in tries])


def test_a_long_list_s_predictors_are_named_up_to_a_bound_beside_the_file_with_them_all(
        ) -> None:
    stages = path_artifacts("order_value", None)[0]
    names = [f"measure_{place:02}" for place in range(21)]
    rows = stages.data.iloc[:1].assign(predictors=", ".join(names))
    listed = report_explore_leaderboards._listed_predictors_html(stages, rows)
    assert "measure_19 and more" in listed and "measure_20" not in listed
    assert packet_path_of(stages, "packet")[0] in listed


def test_the_notes_on_a_list_s_choice_say_what_each_model_s_choice_rests_on() -> None:
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False),
        ("gradient_boosting", "full", 3.0, False), ("gradient_boosting", "relief", 2.0, True),
        ("gradient_boosting", "stability", 2.0, False)])))
    assert "ols kept the full list (every Predictor)" in notes
    assert "For gradient_boosting, the lists relief and stability score the same" in notes
    assert "The list gradient_boosting took was chosen from 3 different lists" in notes


def test_the_best_of_several_isn_t_said_where_every_model_kept_every_predictor() -> None:
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False)])))
    assert "kept the full list" in notes and "different lists" not in notes


def test_the_path_shows_knn_s_own_lists_in_a_table_with_its_reason_under_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    recorded = recorded_search(monkeypatch)
    part = searched_path_of(mixed_study(tmp_path))
    (stage,) = [stage for stage in recorded.stages if stage.stage == search.NEIGHBOUR_STAGE]
    (table,) = [table for table in tables_in(part) if "reduced" in shown(table)]
    rows = rows_by_option(table)
    assert set(stage.options) <= set(rows)
    for trial in stage.trials:
        assert text.number_text(trial.validation_score) in rows[trial.option], trial.option
    assert "reduced (frozen)" in shown(table)
    assert "components" in rows_of(table)[0]
    kept = rows["reduced"][rows_of(table)[0].index("components")]
    assert 2 <= int(kept) <= 4, "three planted dimensions"
    (comparison,) = stage.comparisons
    before, under = part.split(table)
    assert comparison.reason in flat_text_of(under)
    assert comparison.reason not in flat_text_of(before)
    assert_says_best_of(under, len(stage.options))


def gated_search_sections(folder: Path, **study: object) -> tuple[list[str], str]:
    """The Model selection sections of a searched `gate_study` made with `study`, as HTML, and
    the text they show."""
    inputs = gate_study(folder, **study)
    if study.get("kind") == "boolean":
        inputs.run_file["suite"]["only"] = ["logit"]
    inputs.earlier["models"] = searched(inputs)
    sections = report_explore.model_selection(inputs, report.links_of(inputs,
                                                                      ["staff", "load"]))
    findings = [section.finding for section in sections]
    return findings, flat_text_of("\n".join(findings))


@pytest.mark.parametrize(("kind", "measure"), [("numeric", "median absolute error"),
                                               ("boolean", "Brier score")])
def test_a_search_on_weak_evidence_says_so_and_that_it_ran_anyway(
        tmp_path: Path, kind: str, measure: str) -> None:
    findings, text = gated_search_sections(tmp_path, kind=kind)
    assert "search stopped" not in text
    evidence = text[re.search(r"[^.]*\bthe search ran anyway\b", text).start():]
    for told in (measure, "baseline", "linear fit", "nearest-neighbour fit", "99 shuffles",
                 f"seed {steps_explore.SEED}", "p = ", "can miss"):
        assert told in evidence, told
    assert ("dollars" in evidence) == (kind == "numeric"), "a number Target's own unit"
    assert 'href="#guide-target-gate"' in "".join(findings)
    assert "Best Validation score so far by scores asked for" in text, "beside its path"


@pytest.mark.parametrize(("study", "said"), [
    ({"signal": 2.0}, "The Target gate found evidence that something predicts value."),
    ({"unit_rows": 160, "one_value_a_unit": True}, "The Target gate could not check value.")])
def test_a_search_that_goes_ahead_says_what_the_gate_found_beside_its_path(
        tmp_path: Path, study: dict[str, object], said: str) -> None:
    findings, text = gated_search_sections(tmp_path, **study)
    assert said in text
    assert "Best Validation score so far by scores asked for" in text
    assert 'href="#guide-target-gate"' in "".join(findings)


def ruled_out_section(inputs: StepInputs) -> tuple[str, str]:
    """The section "What explore left out" of Model selection after the models step of
    `inputs`, as HTML and as the text it shows."""
    inputs.earlier["models"] = searched(inputs)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    sections = report_explore.model_selection(inputs, report.links_of(inputs, predictors))
    (found,) = [section for section in sections if section.label == "What explore left out"]
    markup = "".join([found.finding, found.graph, found.how_we_know, found.detail])
    return markup, flat_text_of(markup)


def test_the_report_gives_every_predictor_s_class_evidence_and_the_lists_tried(
        tmp_path: Path) -> None:
    inputs = near_copies_study(tmp_path)
    markup, text = ruled_out_section(inputs)
    models = inputs.earlier["models"]
    record = record_of(models)
    (table,) = [table for table in tables_in(markup) if "noise_39" in shown(table)
                and "signal_0" in shown(table) and "redundant" in shown(table)]
    rows = {cells[0]: cells for cells in rows_of(table)}
    for name, row in record.iterrows():
        cells = " ".join(rows[name])
        if not row["in_pick"]:
            assert row["kind"] in cells, name
        if pd.notna(row["partner"]):
            assert row["partner"] in cells, name
    for question in ("association", "contribution", "reliance"):
        assert any(question in cell for cell in " ".join(rows_of(table)[0]).lower().split()), (
            question)
    # 46 rows are more than a long table shows: it is folded under a sentence of its counts.
    before = markup[:markup.index(table)]
    assert before.count("<details") > before.count("</details>")
    counts = record["kind"].value_counts()
    opening = flat_text_of(before)
    assert re.search(rf"\b{counts['noise']}\b[^.]*\bnoise\b", opening), opening
    assert re.search(rf"\b{counts['redundant']}\b[^.]*\bredundant\b", opening), opening
    # The gate's p, then each list with its size.
    assert "p = " in text or "p < " in text
    (cycle,) = path_item(models, RULED_OUT)["cycles"]
    listed = [cells for table in tables_in(markup) for cells in rows_of(table)]
    for name, predictors in cycle["lists"].items():
        assert any(name in cells and str(len(predictors)) in cells for cells in listed), name
    for entry in ("redundant-predictor", "interaction-information"):
        assert f'href="#guide-{entry}"' in markup, entry
    # Where each answer's evidence is: the Training associations and the pick's Model card.
    # The associations are on another Topic's page, so they are cited: a link to a Target's
    # section must be to one of this page's own, or publishing refuses the Report.
    assert 'data-artifact="table:tests-ranked-value"' in markup
    assert "#target-" not in markup
    pick = board_in(models).iloc[0]["model"]
    assert f'href="#card:{card_id_of("value", pick)}"' in markup
    assert "0.5" in text, "the change in how a result is chosen, stated where it is read"


def test_the_report_names_each_dropped_model_with_its_interval(tmp_path: Path) -> None:
    inputs = product_study(tmp_path)
    inputs.run_file["suite"]["rounds"] = "one"
    markup, said = ruled_out_section(inputs)
    (ols,) = [row for row in path_item(inputs.earlier["models"], RULED_OUT)["models"]
              if row["dropped"]]
    assert ols["model"] == "ols"
    for value in (ols["fit"], *(text.number_text(ols[name])
                                for name in ("gain", "gain_low", "gain_high"))):
        assert value in said, value
    # Each kept model's importance is evidence for the record, so its card is linked.
    for kept in path_item(inputs.earlier["models"], RULED_OUT)["models"]:
        link = f'href="#card:{card_id_of("value", kept["fit"])}"'
        assert (link in markup) is not kept["dropped"], kept["fit"]
    assert not re.search(r"\bround [34]\b", said, re.IGNORECASE), "no numbered round"
    # Each Data packet file the section links is one the step's Artifacts are saved as.
    linked = set(re.findall(rf'href="({PACKET_FOLDER}/[^"]+)"', markup))
    saved = {file for step in inputs.earlier.values() for artifact in step.artifacts
             for file in packet_path_of(artifact, PACKET_FOLDER)}
    assert f"{PACKET_FOLDER}/profile/ruled-out-value.json" in linked
    assert linked <= saved


def test_a_report_with_what_the_rounds_ruled_out_publishes(example: Written,
                                                           tmp_path: Path) -> None:
    """Publishing checks each link the section makes. The small walks run with the search off,
    so what a small search's rounds made is planted in the example's models step."""
    study = product_study(tmp_path)
    study.run_file["suite"]["rounds"] = "one"
    made = searched(study)
    planted = copy.deepcopy(example.inputs)
    models = planted.earlier["models"]
    ruled_out = copy.deepcopy(path_item(made, RULED_OUT))
    best = board_in(models, "order_value").iloc[0]["model"]
    for compared in ruled_out["models"]:
        compared["fit"] = best
    # Whether two lists are compared can turn on the last digits a computer gives, so plant one.
    ruled_out["list_comparisons"] = [
        {"cycle": 1, "model": "ols", "alternative_list": "relief", "current_list": "full",
         "gain": 0.5, "gain_low": -0.1, "gain_high": 1.1, "differing_predictor_count": 2}]
    added = [dataclasses.replace(item, id=artifact_id_of(RULED_OUT, "order_value"),
                                 data=ruled_out)
             if item.id == artifact_id_of(RULED_OUT, "value") else
             dataclasses.replace(item, id=item.id.replace("-value", "-order_value"))
             for item in made.artifacts
             if item.id in {artifact_id_of(prefix, "value")
                            for prefix in (RULED_OUT, PREDICTOR_RECORD, STAGES_TABLE)}]
    planted.earlier["models"] = dataclasses.replace(models,
                                                    artifacts=[*models.artifacts, *added])
    written = publish_example(example, planted, tmp_path / "published")
    assert "What explore left out" in written.text
    assert "packet/profile/ruled-out-order_value.json" in written.text


def test_the_section_on_what_was_left_out_gives_a_weak_target_s_p_and_every_predictor(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path)
    inputs.run_file["suite"]["rounds"] = "one"
    _, text = ruled_out_section(inputs)
    (gate_text,) = re.findall(r"Before the search, the Target gate(?:[^.]|\.\d)*\.", text)
    assert "p = " in gate_text
    assert "ran anyway" in gate_text and "stopped" not in text
    assert "staff" in text and "load" in text


def test_the_report_has_nothing_ruled_out_where_the_rounds_are_off(tmp_path: Path) -> None:
    inputs = gate_study(tmp_path, signal=2.0)
    inputs.run_file["suite"]["rounds"] = "off"
    inputs.earlier["models"] = searched(inputs)
    sections = report_explore.model_selection(inputs, report.links_of(inputs,
                                                                      ["staff", "load"]))
    assert "What explore left out" not in [section.label for section in sections]


def test_a_refused_fit_is_explained_in_the_comparison_search_and_card(tmp_path: Path) -> None:
    inputs = class_study(tmp_path, noise=0.0)
    inputs.run_file["suite"].update(only=["multinomial_logit", "shallow_tree"], rounds="off")
    inputs.earlier["models"] = searched(inputs)
    links = report.links_of(inputs, ["staff", "site"])
    comparison, path = report_explore.model_selection(inputs, links)
    search_text = shown(path.finding)
    assert "log loss across all classes" in search_text
    assert "only for this stand-in" in search_text
    assert "plain fit can still rank" in search_text
    models = shown(comparison.finding)
    assert "Every model is fitted on the Training part and scored" not in models
    assert "multinomial_logit (full) has no rank" in models
    logit = links.artifacts[card_id_of("value", "multinomial_logit (full)")]
    card = shown(report_explore_cards.card_html(logit, links, "categorical"))
    assert "Permutation importance was not measured" in card
    assert "did not save this fit for prediction" in card


def test_a_search_past_its_budget_says_so_in_its_path(example: Written, tmp_path: Path) -> None:
    budget_warning = search.past_budget_warning(2.0, 600.0)
    written = written_with_path(example, tmp_path, past_budget=budget_warning)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert budget_warning in " ".join(shown(path_part(written.text, "order_value")).split())


# --- The beginner readers' stops on the search and its rounds (0.5 build ticket 66) ----------


def planted_path_links(*, compared: bool = False) -> report.ReportLinks:
    """The links of a page with order_value's planted search path, `compared` where its search
    compared two Predictor lists."""
    made = path_artifacts("order_value", None)
    if compared:
        made[-1].data["comparisons"] = ["For ols, the search kept the full list."]
    return dataclasses.replace(report_checks.links(0.95),
                               artifacts={item.id: item for item in made},
                               made_by=dict.fromkeys([item.id for item in made], "models"))


def test_the_search_s_list_rule_gives_its_level_and_its_exception_on_the_page() -> None:
    # 60's reader, stops 2 and 3.
    text = flat_text_of(report_explore_leaderboards._search_path_html(
        planted_path_links(compared=True), "order_value"))
    rule = text[text.index("Choosing between Predictor lists"):]
    assert re.search(r"\b95%", rule[:600]), rule[:600]
    assert "smallest loss" in rule[:900], rule[:900]


def test_the_page_never_calls_a_score_read_again_a_fit_spent() -> None:
    # 64's reader, stop 7: the count holds scores that needed no fit.
    text = flat_text_of(report_explore_leaderboards._search_path_html(planted_path_links(),
                                                                      "order_value"))
    assert "fits spent" not in text.lower()


def test_lists_that_score_alike_are_no_sign_that_a_predictor_has_no_use() -> None:
    # 73's reader, stop 9: the note said only that they hold different Predictors. 89's reader,
    # S4: told that those "didn't change" the score, it took them for useless.
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False),
        ("ols", "stability", 2.0, False)])))
    assert re.search(r"\bdoesn't show that a Predictor\b[^.]*\bno use\b", notes), notes
    assert "didn't change" not in notes


def test_a_shorter_list_names_the_predictors_it_leaves_out() -> None:
    # 73's reader, stop 8: three long lists all stopped at the same 20 names.
    stages = path_artifacts("order_value", None)[0]
    names = [f"measure_{place:02}" for place in range(25)]
    full = stages.data.iloc[:1].assign(option="full", predictors=", ".join(names))
    pruned = full.assign(option="pruned", predictors=", ".join(names[:23]))
    listed = flat_text_of(report_explore_leaderboards._listed_predictors_html(
        stages, pd.concat([full, pruned], ignore_index=True)))
    of_pruned = listed[listed.index("pruned"):]
    assert re.search(r"leaves out[^.]*\bmeasure_23\b[^.]*\bmeasure_24\b", of_pruned), of_pruned


def test_the_leaderboard_s_smaller_model_columns_say_what_they_hold() -> None:
    # 55's reader, stop 4: "median_error with fewer" is a raw name with words added.
    board = sized(segments.leaderboard_of(number_candidates(LONE_WINNER), size=10,
                                          yes_no=False))
    headers = list(report_explore_leaderboards._board_as_shown(board, "median_error", False))
    assert "median_error with fewer" not in headers and "best with fewer" not in headers
    fewer = [header for header in headers if "fewer Predictors" in header]
    assert len(fewer) == 2, headers
    assert all("model" in header for header in fewer), fewer


def test_the_sizes_sentence_says_why_a_zero_coefficient_counts() -> None:
    # 55's comment: the fit reads the Predictor's column.
    sentence = report_explore_leaderboards.SIZES_SENTENCE
    assert re.search(r"\bcoefficient\b[^.]*\breads\b", sentence), sentence


def test_a_plain_fit_is_said_to_rank_on_its_own_score_whichever_list_the_search_kept() -> None:
    # 60's reader, stop 1: the search kept "full" and the board ranked "pruned" first.
    board = pd.DataFrame({"plain_fit": [True, False]})
    sentence = report_explore_leaderboards._search_sentence(board)
    assert "own score" in sentence and "list" in sentence, sentence


def test_a_tie_is_said_to_be_an_overlap_of_intervals() -> None:
    # 26's and 77's readers: a tied model's score can lie outside the winner's interval.
    for tied in ([False, True, True], [False, False, True]):
        board = pd.DataFrame({"slot": [1, 2, 3], "tied_with_winner": tied})
        sentence = report_explore_leaderboards._ties_sentence(board)
        assert "overlap" in sentence, sentence
        assert "within" not in sentence, sentence


def test_an_interaction_only_predictor_gets_the_caution_noise_has() -> None:
    # 53's reader: no relation was found alone, which doesn't mean there is none.
    meanings = report_explore_pruning.CLASS_MEANINGS
    described = meanings[meanings.index("interaction-only"):meanings.index("and uncertain")]
    assert re.search(r"doesn't mean|found alone|was shown alone", described), described
    assert "only together with" not in described


@pytest.fixture(scope="module")
def weak_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`gate_study` after its models step, whose Target gate found weak evidence and whose
    search kept no model."""
    inputs = gate_study(tmp_path_factory.mktemp("weak"))
    inputs.run_file["suite"]["rounds"] = "one"
    inputs.earlier["models"] = searched(inputs)
    return inputs


@pytest.fixture(scope="module")
def dropped_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`product_study` after its models step, whose rounds dropped OLS and kept kNN."""
    inputs = product_study(tmp_path_factory.mktemp("dropped"))
    inputs.run_file["suite"]["rounds"] = "one"
    inputs.earlier["models"] = searched(inputs)
    return inputs


def model_selection_parts(inputs: StepInputs) -> dict[str, str]:
    """Each section of Model selection after the models step of `inputs`, by its label, as the
    text it shows."""
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    return {section.label: flat_text_of("".join([section.finding, section.graph,
                                                 section.how_we_know, section.detail]))
            for section in report_explore.model_selection(
                inputs, report.links_of(inputs, predictors))}


def test_a_target_s_predictors_say_why_they_are_uncertain_where_no_model_was_kept(
        weak_run: StepInputs) -> None:
    # 53's reader, stop 7: the reason was two paragraphs up, not in the row.
    record = record_of(weak_run.earlier["models"])
    for name in ("staff", "load"):
        assert "no model was kept" in record.loc[name, "evidence"], record.loc[name, "evidence"]


def test_the_section_on_what_was_left_out_claims_no_more_in_its_heading(
        dropped_run: StepInputs) -> None:
    # 53's reader: "ruled out" sounds like proof of absence.
    labels = list(model_selection_parts(dropped_run))
    assert not [label for label in labels if "ruled out" in label], labels
    assert [label for label in labels if "left out" in label], labels


def test_a_dropped_model_s_gain_names_its_measure(dropped_run: StepInputs) -> None:
    # 53's reader, stop 4: "loss" wasn't tied to a measure. It is the mean absolute miss here,
    # where the leaderboard ranks by the median miss.
    (text,) = [text for text in model_selection_parts(dropped_run).values()
               if "Each model against the baseline" in text]
    caption = text[text.index("Each model against the baseline"):]
    assert re.search(r"\bmean absolute (?:miss|error)\b", caption[:700]), caption[:700]


def yes_no_pick_study(folder: Path, monkeypatch: pytest.MonkeyPatch, *, poor_chances: bool,
                      rounds: str = "one") -> StepInputs:
    """A yes/no `gate_study` after its models step at `rounds`, whose chosen model is a logit
    that ranks rows well, with `poor_chances` where asked for."""
    logit = suite_models.model_row("logit")

    def predict(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        # The same order of the rows, so the same AUC, at chances all above 0.9.
        return 0.9 + 0.09 * logit.predict(fit, rows, positions)

    if poor_chances:
        monkeypatch.setattr(suite_models, "MODELS", tuple(
            dataclasses.replace(row, predict=predict) if row.name == "logit" else row
            for row in suite_models.MODELS))
    inputs = gate_study(folder, signal=2.0, kind="boolean")
    inputs.run_file["suite"].update(only=["logit"], rounds=rounds)
    inputs.earlier["models"] = searched(inputs)
    assert board_in(inputs.earlier["models"]).iloc[0]["model"].startswith("logit"), "by AUC"
    return inputs


@pytest.mark.parametrize("poor_chances", [True, False])
def test_the_report_says_where_a_yes_no_pick_s_chances_are_no_better_than_the_baseline_s(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, poor_chances: bool) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=poor_chances)
    said = " ".join(model_selection_parts(inputs).values())
    warned = re.search(r"[^.]*\branks rows better than chance\b[^.]*\.[^.]*\.?", said)
    assert (warned is not None) == poor_chances, said
    if poor_chances:
        assert "own shares" in warned.group() and "probabilities" in warned.group()


@pytest.mark.parametrize("rounds", ["one", "gate", "off"])
def test_a_pick_s_poor_chances_are_said_beside_the_leaderboard_and_on_its_card_alone(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rounds: str) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=True, rounds=rounds)
    models = inputs.earlier["models"]
    pick = board_in(models).iloc[0]["model"]
    links = report.links_of(inputs, ["staff", "load"])
    scores = links.artifacts[artifact_id_of("table:model-scores", "value")].data
    losses = scores.set_index("model")["log_loss"]
    prefix = model_cards.card_id_of("value")
    cards = {item.id: flat_text_of(report_explore_cards.card_html(item, links, "boolean"))
             for item in models.artifacts if item.id.startswith(prefix)}
    chosen = cards.pop(card_id_of("value", pick))
    parts = model_selection_parts(inputs)
    places = [parts[next(label for label in parts if "Candidate comparison" in label)], chosen]
    if rounds != "off":
        places.append(parts["What explore left out"])
    for said in places:
        warning = said[said.index(f"{pick}, the chosen model,"):][:900]
        for told in ("on Validation", "own shares", "probabilities",
                     text.number_text(losses[pick]),
                     text.number_text(losses["baseline (full)"])):
            assert told in warning, told
        # At "gate" and "off" no interval has shown that its order beats chance.
        assert ("ranks rows better than chance" in warning) == (rounds == "one")
    assert cards and not [said for said in cards.values() if "the chosen model" in said]


def test_a_baseline_pick_has_no_warning_about_its_chances(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=True)
    links = report.links_of(inputs, ["staff", "load"])
    board = links.artifacts[artifact_id_of("table:leaderboard", "value")]
    baseline_first = board.data.sort_values(
        "model", key=lambda names: ~names.str.startswith("baseline"), kind="stable")
    links.artifacts[board.id] = dataclasses.replace(board, data=baseline_first)
    assert report_explore_leaderboards._winner_warnings_of("value", links, {}) == []


def test_each_model_s_gain_shows_the_level_of_its_interval(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=False)
    (logit,) = path_item(inputs.earlier["models"], RULED_OUT)["models"]
    links = report.links_of(inputs, ["staff", "load"])
    fits = links.artifacts[artifact_id_of("table:model-scores", "value")].data["row"]
    compared = int((fits == "logit").sum())
    assert logit["gain_level"] == pytest.approx(1 - 0.05 / compared)
    said = model_selection_parts(inputs)["What explore left out"]
    assert "interval level" in said
    assert intervals.level_text(logit["gain_level"]) in said


def test_the_gate_level_says_that_knn_s_own_check_can_still_leave_it_out(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path, signal=2.0)
    inputs.run_file["suite"].update(only=["ols"], rounds="gate")
    _, said = ruled_out_section(inputs)
    assert "leaves nothing out" not in said
    assert re.search(r"k-nearest neighbours[^.]*\bits own check\b", said), said


def test_the_model_cards_opening_says_that_only_some_have_an_importance_table(
        dropped_run: StepInputs) -> None:
    # 62's reader, stop 12.
    (text,) = [text for text in model_selection_parts(dropped_run).values()
               if "Each fitted model's Model card" in text]
    assert re.search(r"\b(?:[Oo]nly some|[Nn]ot every|[Ss]ome)\b[^.]*\bimportance table\b",
                     text[text.index("Each fitted model's Model card"):]), text


def test_a_comparison_many_predictors_share_is_said_once_above_the_record(
        tmp_path: Path) -> None:
    # 53's reader, stop 1, the costliest: each noise row repeated the same two comparisons, and
    # a useful Predictor's row opened by saying that it made the score worse.
    inputs = near_copies_study(tmp_path)
    inputs.earlier["models"] = searched(inputs)
    record = record_of(inputs.earlier["models"])
    shared = record.loc[record["contribution"].str.contains("not isolated"), "contribution"]
    assert len(shared) > 40, "the planted study's lists differ by many Predictors"
    for name, said in shared.items():
        # 66's reader, stop 1: a row names the comparison and doesn't repeat its numbers.
        assert not re.search(r"\d+\.\d", said), (name, said)
        assert "cycle 1, " in said, (name, said)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    (section,) = [section for section in report_explore.model_selection(
        inputs, report.links_of(inputs, predictors)) if "noise_39" in section.finding
        and "contribution beyond the others" in section.finding]
    (table,) = [table for table in tables_in(section.finding)
                if "contribution beyond the others" in table]
    above = flat_text_of(section.finding[:section.finding.index(table)])
    (told,) = re.findall(r"[^.]*\bcycle 1\b(?:[^.]|\.\d)*interval(?:[^.]|\.\d)*\.", above)[:1]
    assert "full" in told and "list" in told, told


@pytest.fixture(scope="module")
def rote_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`rote_list_study` after its models step, where mutual information kept only the rote
    feature, which the tree stand-in's lists leave out."""
    with pytest.MonkeyPatch.context() as patch:
        planted_screens(patch, {"mutual_information": ["vendor_frequency"],
                                "relief": ["signal_0", "vendor_frequency"],
                                "stability": ["signal_0"]})
        inputs = rote_list_study(tmp_path_factory.mktemp("rote"))
        inputs.earlier["models"] = searched(inputs)
    return inputs


def test_a_list_emptied_of_its_rote_features_is_no_other_name_for_full(rote_run: StepInputs
                                                                       ) -> None:
    # 73's reader, stop 1, the costliest: `mutual_information` looked as if it kept everything.
    table = path_item(rote_run.earlier["models"], STAGES_TABLE)
    trees = table[(table["stage"] == "predictors")
                  & (table["stand_in"] == search.TREE_STAND_IN)]
    full = trees.set_index("option").loc["full"]
    assert "mutual_information" not in full["same_list_as"], full["same_list_as"]
    path = " ".join(model_selection_parts(rote_run).values())
    assert re.search(r"\bmutual_information\b[^.]*\bonly\b[^.]*\brote features?\b", path), path


def test_the_path_says_which_case_of_the_budget_this_target_is_in_and_why(
        rote_run: StepInputs) -> None:
    # 64's reader, stop 1: a general rule, where the page knows this Target's Training rows.
    path = " ".join(model_selection_parts(rote_run).values())
    assert re.search(r"[Tt]his Target has [\d,]+ (?:complete )?Training rows", path), path
