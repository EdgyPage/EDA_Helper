"""The Statistics guide's and the glossary's words the user settled on 2026-12-09 (build ticket
37 of 0.4): each entry or definition read from `docs/guide/` and `CONTEXT.md` says only what
the Toolbox measures, and the entries each printed word needs are there."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import build_guide

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "docs" / "guide"
GLOSSARY = ROOT / "CONTEXT.md"


def entry_text(name: str) -> str:
    """A guide entry's Markdown, its lines joined so a sentence reads on one line."""
    return " ".join((GUIDE / f"{name}.md").read_text(encoding="utf-8").split())


def entries() -> list[build_guide.Entry]:
    """Every guide entry, read as the guide's build reads it."""
    return [build_guide.entry_of(path.stem, path.read_text(encoding="utf-8"))
            for path in sorted(GUIDE.glob("*.md")) if not path.stem.startswith("_")]


def glossary_entry(word: str) -> str:
    """The glossary's definition of `word`, from its bold heading to the next one, joined."""
    text = GLOSSARY.read_text(encoding="utf-8")
    found = re.search(rf"^\*\*{re.escape(word)}\*\*:\n(.*?)(?=^\*\*|^#|\Z)", text,
                      re.MULTILINE | re.DOTALL)
    assert found is not None, f"CONTEXT.md has no entry for {word}"
    return " ".join(found.group(1).split())


# --- The guide's entries ----------------------------------------------------------------------


@pytest.mark.parametrize("reading", ["Benchmark", "Erratic best", "Steady but off target"])
def test_the_readings_advice_says_may(reading: str) -> None:
    # A spread comparison doesn't show cause (Q19): each reading's advice says "may".
    text = (GUIDE / "comparison-with-the-best.md").read_text(encoding="utf-8")
    found = re.search(rf"^- \*\*{re.escape(reading)}\*\*: (.*)$", text, re.MULTILINE)
    assert found is not None, reading
    assert re.search(r"\bmay\b", found.group(1), re.IGNORECASE), found.group(1)


def test_seasonal_naive_says_what_was_measured_not_that_a_method_adds_nothing() -> None:
    # Q20: "adds nothing", read from one Validation window, overstates.
    assert "adds nothing" not in entry_text("seasonal-naive")


def test_no_guide_entry_states_proportional_hazards_as_fact() -> None:
    # Q20: one hazard ratio can't show the ratio holds "at any moment".
    said = [entry.name for entry in entries()
            if "at any moment" in entry_text(entry.name)]
    assert said == []
    assert "at any moment" not in (ROOT / "eda_helper" / "guide.html").read_text(
        encoding="utf-8")


def test_the_rmst_entry_says_its_horizon_is_fixed_and_what_it_compares() -> None:
    # Q2 kept; Q12: the best and the worst levels by the Target's `better`, warned where the
    # horizon passes a group's last day.
    text = entry_text("rmst")
    assert "365 days" in text and "fixed" in text, text
    assert "`better`" in text, text
    assert "last day" in text, text


def test_the_top_terms_entry_claims_no_check_on_confirmation() -> None:
    # Ticket 11: ticket 10 removed top_terms_of's Confirmation arm, so the entry no longer
    # says its terms are checked on Confirmation (Q25's pass rule went with that check).
    text = " ".join(entry_text("top-terms").split())
    assert not re.search(r"checked[^.]*on Confirmation", text), text
    assert "On Confirmation" not in text, text


def test_the_top_terms_entry_gives_the_plain_odds_before_the_formula() -> None:
    # Q30.
    text = entry_text("top-terms")
    assert text.index("odds of a term") < text.index("log((y")


def test_the_nearest_site_entry_qualifies_its_claim_with_usually() -> None:
    # Q25: at ties the ball tree may name another of the nearest sites.
    text = entry_text("nearest-site")
    found = re.search(r"[^.]*the same as checking every site[^.]*\.", text)
    assert found is not None and "usually" in found.group(0), text


def test_haversine_is_a_green_belt_entry() -> None:
    # Q29: a distance formula needing no statistics.
    (entry,) = [entry for entry in entries() if entry.name == "haversine-distance"]
    assert entry.level == "Green Belt"


def test_ljung_box_has_an_entry() -> None:
    # Q28: the forecast's Report prints it.
    assert any("Ljung-Box" in entry.title for entry in entries())


@pytest.mark.parametrize("runs_as", ["charts_place.hexbin_chart",
                                     "charts_experiment.half_normal_chart",
                                     "charts_experiment.effects_pareto_chart"])
def test_each_new_graph_has_an_entry_that_runs_as_it(runs_as: str) -> None:
    # Q28: the place hexbin, the half-normal plot and the Pareto of standardized effects.
    assert any(runs_as in entry.runs_as for entry in entries()), runs_as


def test_the_pareto_entry_has_its_weighted_interval_and_runs_as_its_chart() -> None:
    # Q28.
    (entry,) = [entry for entry in entries() if entry.name == "pareto-chart"]
    assert "charts_quality.pareto_chart" in entry.runs_as
    assert "weighted" in entry_text("pareto-chart")


# Build ticket 17 of report-readability-build: the entries 15's readers found out of date.


def test_the_weekly_line_entry_says_forecast_draws_it_of_weekly_sums_on_its_own() -> None:
    # 15's reader, stop 8: the entry said the line is only ever a mean, drawn only when asked.
    text = entry_text("weekly-line")
    assert "Only when you ask for it" not in text, text
    assert "forecast" in text and "sum" in text, text


def test_the_pareto_of_standardized_effects_entry_says_where_the_report_draws_it() -> None:
    # 15's reader, stops 6 and 8: it is drawn on Hypothesis tests, for declared Targets, and
    # its example tooltip and its "beside the line" are not what the chart shows.
    text = entry_text("pareto-of-standardized-effects")
    for gone in ("for every factorial design it reads", "beside the effects' table",
                 "The chart says so beside the line", "less its level hi"):
        assert gone not in text, gone
    assert "Hypothesis tests" in text, text


@pytest.mark.parametrize("name", ["adjustment-sets", "if-the-drawn-graph-is-right",
                                  "total-effect-model", "e-value"])
def test_the_effects_entries_call_an_interval_an_interval_never_a_ci(name: str) -> None:
    # 15's reader, stop 10: effects' Report now writes "95% interval", as its entries quote it.
    assert not re.search(r"\bCI\b", entry_text(name)), name


def test_process_capability_points_to_its_chart() -> None:
    # Q28.
    assert "capability_chart" in entry_text("process-capability")


def test_every_entry_keeps_its_source_checked_line() -> None:
    # Q26: kept as every entry's convention.
    for path in sorted(GUIDE.glob("*.md")):
        if not path.stem.startswith("_"):
            assert re.search(r"^Source checked: (yes|no)$",
                             path.read_text(encoding="utf-8"), re.MULTILINE), path.name


def test_the_shipped_guide_matches_the_sources_and_their_anchors() -> None:
    shipped = (ROOT / "eda_helper" / "guide.html").read_text(encoding="utf-8")
    assert shipped == build_guide.guide_page(ROOT)


def test_the_split_explains_what_whole_population_describe_exposes() -> None:
    text = entry_text("the-split")
    assert "opened only by a run's last step" not in text
    assert "Describe" in text
    assert re.search(r"whole.population|all (eligible )?rows", text, re.IGNORECASE)
    assert re.search(r"expos|already seen|already opened", text, re.IGNORECASE)


def test_the_sample_ratio_check_is_a_warning_to_investigate() -> None:
    text = entry_text("sample-ratio-mismatch")
    assert "assigned or recorded went wrong" not in text
    assert "more than chance allows" not in text
    assert re.search(r"investigate|check how|look into", text, re.IGNORECASE)
    assert re.search(r"(does not|doesn't|cannot|can't) (prove|show|establish|tell)", text)


# --- The glossary -----------------------------------------------------------------------------


def test_forecast_is_a_workflow_in_the_glossary() -> None:
    # Q31: ticket 23 builds forecast as a Workflow.
    assert "forecast" in glossary_entry("Workflow")
    assert glossary_entry("forecast")


def test_the_factor_entry_says_the_change_goes_with_the_target() -> None:
    # Q31: "goes with", not "causes".
    text = glossary_entry("Factor")
    assert "goes with" in text, text
    assert not re.search(r"\bcaus\w*", text), text


def test_most_consistent_reads_the_raw_spread() -> None:
    # Q31: as built.
    assert "raw" in glossary_entry("Most consistent")


def test_how_we_know_holds_the_source_line_at_both_scales() -> None:
    # Report readability build 13, from 02's beginner reader (stops 4 and 9): How we know
    # holds the Source line, by the glossary's own word, and folds a section's method and
    # each figure's beside its graph.
    text = glossary_entry("How we know")
    assert "Source line" in text, text
    assert "provenance" not in text.lower(), text
    assert re.search(r"\bfigure", text), text


def test_the_source_line_is_no_longer_said_to_sit_under_every_graph() -> None:
    # Build 13 (stop 3): the Source line is folded into How we know, not shown under a graph.
    text = glossary_entry("Source line")
    assert "line under every graph" not in text, text
    assert "How we know" in text, text


def test_a_reader_note_is_its_own_word_and_says_where_it_is_kept() -> None:
    entry = glossary_entry("Reader note")
    assert "Analyst note" in entry and "browser" in entry
    assert "Reader note" in glossary_entry("Analyst note")
    guide = entry_text("reader-note")
    assert "browser" in guide and "`report.reader_notes`" in guide
    assert "copy_with_notes" in guide


def test_the_glossary_says_provenance_only_to_avoid_it() -> None:
    lines = [line for line in GLOSSARY.read_text(encoding="utf-8").splitlines()
             if "provenance" in line.lower()]
    assert all(line.startswith("_Avoid_:") for line in lines), lines


def test_the_glossary_says_what_consistent_needs_that_measured_doesn_t() -> None:
    # Build ticket 16 (05's reader, stop 4): Decide's headings rest on "consistent", "measured"
    # and "different", which no entry defined.
    text = glossary_entry("Consistent")
    assert "rows set aside" in text, text
    assert re.search(r"\bmeasured\b", text, re.IGNORECASE), text
    assert re.search(r"\btest", text), text


# --- The beginner readers' stops of 0.5's build (ticket 77) ----------------------------------


@pytest.mark.parametrize(("name", "claimed"), [
    ("shuffle-test", "the relation is unlikely to be noise"),
    ("shuffle-test", "A shuffle test shuffled Yield"),
    ("leaderboard", "just as good a choice"),
    ("random-forest", "the Target bends, or Predictors work together"),
    ("random-forest", "the bend is less likely to be a quirk"),
    ("approximate-kernel-svm", "says the bends help"),
    ("intrinsic-dimension", "can hold most of what tells one row from another"),
    ("intrinsic-dimension", "says each column adds something of its own"),
    ("total-effect-model", "so it isn't in that column's estimate"),
    # The entries of the search and its screens (ticket 66).
    ("redundant-predictor", "because something else carries it"),
    ("redundant-predictor", "It relates to the Target as its near-copy does"),
    ("redundant-predictor", "wherever you put it"),
    ("redundant-predictor", "would be useful if its near-copy were missing"),
    ("interaction-information", "would score almost as high"),
    ("target-gate", "already predicts it"),
    ("target-gate", "The test is as valid on the sample as on every row"),
    ("target-gate", "The settings matter within each machine"),
    ("target-gate", "a wrong pass costs computing time"),
    ("target-gate", "The plain fits add a little to this"),
    ("target-gate", "A stop means these two models did not show clear evidence"),
    ("stability-selection", "matter little"),
    ("leaderboard", "are within each other's intervals"),
    ("leaderboard", "the plain fit does about as well on the Confirmation part"),
    # 66's own reader (ticket 89).
    ("robust-regression", "A gap means that some rows"),
    ("robust-regression", "where they differ, some rows pull"),
    ("relieff", "More noise helped because"),
    ("one-se-rule", "held each time"),
    # What these entries said of 0.5's numbers, which 0.6's ticket 46 mended.
    ("cox", "The sum stops just before the last day"),
    ("arima", "The Toolbox compares them all the same"),
    ("arima", "the choice can change with the measure's units"),
    ("concordance", "Two Units with the same time are never a pair"),
    ("concordance", "C doesn't read late entry"),
    ("kaplan-meier", "it repeats the curve's last value"),
    ("seasonal-naive", "The 5% is rough"),
    ("seasonal-naive", "at lags up to a year"),
    ("ljung-box", "It reads lags up to a year"),
    ("ljung-box", "the Toolbox reads up to a year"),
    ("top-terms", "count the rows for that"),
])
def test_an_entry_no_longer_claims_more_than_its_evidence(name: str, claimed: str) -> None:
    assert claimed not in entry_text(name)


def test_the_shuffle_test_entry_explains_the_shuffle_inside_units_ties_and_rounding() -> None:
    # 50's reader, and 72's, stop 9.
    text = entry_text("shuffle-test")
    assert re.search(r"inside (?:each|a|its|their) Units?", text), text
    assert re.search(r"\bties\b", text), text
    assert re.search(r"\b(?:un)?round(?:ed|ing)\b", text), text


def test_the_leaderboard_entry_says_an_interval_holding_0_can_hide_a_gain_or_loss() -> None:
    # 26's reader: not shown apart isn't shown alike.
    assert re.search(r"(?:can|could|may|might) still [^.]*\b(?:gain|loss|better|worse)",
                     entry_text("leaderboard"))


def test_the_approximate_kernel_svm_entry_says_which_way_each_score_is_better() -> None:
    # 35's reader.
    text = entry_text("approximate-kernel-svm")
    assert re.search(r"\b(?:lower|smaller) [^.]*\berror", text), text
    assert re.search(r"\b(?:higher|larger) [^.]*\bAUC", text), text


def test_the_approximate_kernel_svm_entry_says_what_to_do_where_memory_is_short() -> None:
    # 36's reader.
    text = entry_text("approximate-kernel-svm")
    assert "guided search leaves out settings" in text, text
    assert "Where memory is short, lower `rows` or `components`" in text, text
    assert "`suite.pin`" in text, text


@pytest.mark.parametrize("name", ["robust-regression", "ordered-logit", "quantile-regression",
                                  "elastic-net"])
def test_each_iterative_fit_s_entry_says_what_a_fit_that_did_not_converge_means(
        name: str) -> None:
    # 65's reader, stops 2 and 4: the Model card says it, and the entry had nothing on it.
    text = entry_text(name)
    assert re.search(r"\bconverg", text), text
    assert "Model card" in text, text
    if name != "elastic-net":
        assert re.search(r"\bsolver\b[^.]*\bstop|\bstop[^.]*\bsolver\b", text), text


@pytest.mark.parametrize("name", ["intrinsic-dimension", "k-nearest-neighbours"])
def test_the_neighbour_entries_describe_the_scaled_design_then_name_it_and_say_why_15(
        name: str) -> None:
    # 30's reader, stop 8.
    text = entry_text(name)
    assert text.index("each number Predictor") < text.index("scaled design"), text
    paragraph, = [" ".join(block.split()) for block in
                  (GUIDE / f"{name}.md").read_text(encoding="utf-8").split("\n\n")
                  if "more than 15" in " ".join(block.split())]
    assert re.search(r"\b(?:since|because|scikit-learn|chose|chosen|picked)\b", paragraph
                     ), paragraph


def test_the_intrinsic_dimension_entry_says_whether_a_low_estimate_keeps_too_few() -> None:
    # 30's reader, stop 10.
    assert "too few" in entry_text("intrinsic-dimension")


def test_the_total_effect_entry_says_what_naming_a_duration_does_to_other_estimates() -> None:
    # 74's reader, stops 1, 2 and 9.
    text = entry_text("total-effect-model")
    assert re.search(r"never (?:there|at)[^.]*\b(?:fixed|every estimate|other estimates)"
                     r"|\bfixed\b[^.]*never (?:there|at)", text), text
    assert "each further hour from first start to last end" in text, text
    assert "outcome time" in text, text


# --- The beginner readers' stops in the search and its entries (ticket 66) -------------------


@pytest.mark.parametrize("claimed", [
    "A fit now stops when it converges",
    "Predictors no model needs",
    "Explore rules things out",
    "The search changes its Predictor list only on evidence",
    "is clearly better on Validation",
    "change less from one run to the next",
    "clearly beats its best fit",
    "kNN is left out where its nearest rows show nothing",
    "can move a little from 0.4's",
    "can differ from 0.4's only where a Study is large enough",
])
def test_the_change_notes_claim_no_more_than_was_measured(claimed: str) -> None:
    # The readers of 36, 53, 54, 56, 60 and 65.
    notes = " ".join((ROOT / "CHANGES.md").read_text(encoding="utf-8").split())
    assert claimed not in notes


def test_the_change_notes_say_a_longer_leaderboard_can_change_what_confirmation_checks(
        ) -> None:
    # 62's reader, stop 7.
    notes = " ".join((ROOT / "CHANGES.md").read_text(encoding="utf-8").split())
    advice = notes[notes.index("To measure more fits, raise `suite.leaderboard`"):]
    assert "Confirmation" in " ".join(advice.split(". ")[:2]), advice[:300]


def paragraph_with(name: str, words: str) -> str:
    """The one paragraph of the guide entry `name` that holds `words`, on one line."""
    blocks = (GUIDE / f"{name}.md").read_text(encoding="utf-8").split("\n\n")
    found, = [text for text in (" ".join(block.split()) for block in blocks) if words in text]
    return found


def test_the_target_gate_entry_s_example_of_weak_evidence_is_searched_anyway() -> None:
    assert "anyway" in paragraph_with("target-gate", "30 of 99 shuffles")


def test_the_guide_and_the_glossary_say_the_target_gate_stops_no_search() -> None:
    for said in (entry_text("target-gate"), entry_text("guided-search"),
                 glossary_entry("Target gate"), glossary_entry("Plain fit")):
        assert not re.search(r"\bsearch stops|stops that Target's search|\boverrul", said), said
    assert "anyway" in glossary_entry("Target gate")


def test_the_guided_search_entry_names_what_each_target_type_is_judged_by() -> None:
    text = entry_text("guided-search")
    for measure in ("mean absolute", "AUC", "log loss"):
        assert measure in text, measure


def test_the_target_gate_entry_says_what_to_do_about_drift() -> None:
    # 72's reader, stop 6: turning the check off doesn't answer the drift.
    paragraph = paragraph_with("target-gate", "it can be the drift alone")
    assert re.search(r"\b(?:date|Period|later rows|over time|in time)\b",
                     paragraph.partition("it can be the drift alone")[2]), paragraph


def test_the_one_standard_error_entry_is_green_belt_and_counts_its_trials() -> None:
    # 55's reader, stop 11 and its over-claims: 160 made-up samples, and the logistic model's
    # smallest list held on every one.
    assert "Level: Green Belt" in entry_text("one-se-rule")
    trials = paragraph_with("one-se-rule", "The smallest list is never the pick")
    assert "160" in trials and re.search(r"\bLogit\b|\blogistic\b", trials), trials


def test_the_relieff_entry_says_how_many_datasets_it_tried() -> None:
    # 52's reader, stop 7: three seeds of each made-up dataset.
    found = " ".join(entry_text("relieff").split("made-up")[1:])
    assert re.search(r"\b(?:3|three)\b[^.]*\b(?:datasets|draws|seeds|tries|samples)\b", found)


def test_the_successive_halving_entry_says_what_to_do_where_memory_is_short() -> None:
    # 36's reader: a default can be lowered, or the model left out of the search.
    text = entry_text("successive-halving")
    assert "memory" in text
    assert "`suite.settings`" in text and "`suite.pin`" in text, text


def test_the_robust_regression_entry_says_what_a_gap_from_ols_means() -> None:
    # 77's reader, stop 28.
    paragraph = " ".join(entry_text("robust-regression").partition(
        "Compare its coefficients with OLS's")[2].split()[:80])
    assert re.search(r"\bsome rows\b|\ba few rows\b", paragraph), paragraph
    assert re.search(r"\blook at\b", paragraph, re.IGNORECASE), paragraph


def test_the_neighbour_entry_shows_the_pin_and_what_it_gives_up() -> None:
    # 54's reader, stops 5 and 6.
    text = entry_text("k-nearest-neighbours")
    assert '"knn": {}' in text, text
    assert re.search(r"\bpin\w*\b[^.]*\b(?:skips|without) the search", text), text
