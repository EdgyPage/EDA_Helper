"""Leads, `eda_helper/leads.py`: on synthetic Validation rows with a site hit by a condition
no column measures (`harbour`), a Segment becomes a Lead only when every model shares its gap;
a Segment whose gap a column explains (`lakeside`), or whose data checks find a problem
(`quay`, `pier`), is only a partial Lead naming that check; with under 3 years of history
every Lead is partial, its persistence not testable; and each sentence passes the banned
check."""

from __future__ import annotations

import dataclasses
from functools import cache

import numpy as np
import pandas as pd
import pytest

from eda_helper import leads, segments
from eda_helper.refusals import Refused
from eda_helper.wording import banned_phrases_in

# The planted Validation rows: twelve sites of 400 rows from 20 Units each, where a delivery's
# minutes are 50 plus 10 a staff member, missed by about 5 minutes. At harbour the miss is
# five times wider, which no column measures: the Lead. At lakeside the wide misses are rain,
# a column the models leave out. At quay a third of the staff values are missing, and at pier
# a third of the rows repeat another row: both data problems. At west only one model, `plain`,
# misses more, so not every model shares the gap.
SITES = ("north", "south", "east", "west", "hill", "valley", "ridge", "inland", "harbour",
         "lakeside", "quay", "pier")
ROWS_PER_SITE = 400
SITES_READ = ("site = north", "site = west", "site = harbour", "site = lakeside", "site = quay",
              "site = pier")
PREDICTORS = ["staff", "rain"]
MODELS = ("plain", "other")


def planted_rows(seed: int = 0, *, harbour_wide: bool = True) -> pd.DataFrame:
    """The planted Validation rows, with `actual` and two models' predictions, `plain` and
    `other`; with `harbour_wide` False, harbour is missed like any other site."""
    rng = np.random.default_rng(seed)
    site = np.repeat(SITES, ROWS_PER_SITE)
    unit = np.array([f"{name}-{number}" for name, number
                     in zip(site, rng.integers(0, 20, len(site)), strict=True)])
    staff = rng.integers(2, 12, len(site)).astype(float)
    rain = (rng.random(len(site)) < 0.3).astype(float)
    wide = np.isin(site, ["quay", "pier"])
    if harbour_wide:
        wide = wide | (site == "harbour")
    expected = 50 + 10 * staff
    actual = (expected + rng.normal(0, 1, len(site)) * np.where(wide, 25.0, 5.0)
              + np.where(site == "lakeside", 60 * rain, 0.0))
    plain = expected + np.where(site == "west", rng.normal(0, 25, len(site)), 0.0)
    rows = pd.DataFrame({"site": site, "unit": unit, "staff": staff, "rain": rain,
                         "actual": actual, "plain": plain, "other": 0.97 * expected + 2})
    # Pier's first third of rows are made copies of its second third, and quay's first third
    # lose their staff value.
    at_pier = np.flatnonzero(site == "pier")
    copies = at_pier[: ROWS_PER_SITE // 3]
    rows.loc[copies, ["staff", "rain", "actual", "plain", "other"]] = (
        rows.loc[at_pier[ROWS_PER_SITE // 3: 2 * (ROWS_PER_SITE // 3)],
                 ["staff", "rain", "actual", "plain", "other"]].to_numpy())
    at_quay = np.flatnonzero(site == "quay")
    rows.loc[at_quay[: ROWS_PER_SITE // 3], "staff"] = np.nan
    return rows


def found_in(rows: pd.DataFrame) -> list[segments.Segment]:
    """The naive Segments of the sites the tests read (every other site's misses are like
    north's, and leaving them out keeps the tables quick), and the same rows as harbour's
    named as the tree would name them."""
    found = [segment for segment in segments.naive_segments_of(rows, ["site"], None)
             if segment.name in SITES_READ]
    harbour = np.flatnonzero((rows["site"] == "harbour").to_numpy())
    return [*found, segments.Segment(name="site in {harbour}", kind="tree", columns=["site"],
                                     rows=harbour)]


def tables_of(rows: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Each model's Segment table of the planted rows' Segments."""
    found = found_in(rows)
    return {model: segments.segment_table_of(found, rows["actual"].to_numpy(),
                                             rows[model].to_numpy(), rows["unit"].to_numpy(),
                                             None, yes_no=False, seed=5, level=0.95)
            for model in MODELS}


@cache
def validation_rows() -> pd.DataFrame:
    """The planted Validation rows, made once."""
    return planted_rows()


@cache
def validation_tables() -> dict[str, pd.DataFrame]:
    """Each model's Segment table of the planted Validation rows, made once."""
    return tables_of(validation_rows())


@cache
def later_tables(harbour_wide: bool) -> dict[str, pd.DataFrame]:
    """Each model's Segment table on later rows, a year on, made once for each."""
    return tables_of(planted_rows(1, harbour_wide=harbour_wide))


def leads_found(years_of_history: float = 2.0,
                later: dict[str, pd.DataFrame] | None = None,
                tables: dict[str, pd.DataFrame] | None = None) -> dict[str, leads.Lead]:
    """The Leads in the planted Validation rows, by Segment, `other` as the model chosen best
    overall."""
    rows = validation_rows()
    if tables is None:
        tables = validation_tables()
    found = leads.leads_of(found_in(rows), tables, rows, rows["actual"].to_numpy(),
                           rows["other"].to_numpy(), rows["unit"].to_numpy(), PREDICTORS,
                           years_of_history=years_of_history, later_tables=later, seed=3,
                           level=0.95)
    return {lead.segment: lead for lead in found}


@cache
def two_years_of_leads() -> dict[str, leads.Lead]:
    """The planted rows' Leads with two years of history, made once."""
    return leads_found()


def test_a_site_hit_by_a_condition_no_column_measures_is_a_lead() -> None:
    found = two_years_of_leads()
    assert "site = harbour" in found
    assert found["site = harbour"].data_problems == []


def test_only_segments_where_every_model_shares_the_gap_are_leads() -> None:
    found = two_years_of_leads()
    assert set(found) == {"site = harbour", "site = lakeside", "site = quay", "site = pier"}
    # plain misses more at west, other doesn't: a model's weakness, not a Lead.
    plain = validation_tables()["plain"].set_index("segment")
    assert plain.loc["site = west", "gap"] > 0
    assert plain.loc["site = west", "bh_adjusted_p_value"] < 0.05
    assert "site = west" not in found


def test_with_two_years_every_lead_is_partial_with_persistence_not_testable() -> None:
    found = two_years_of_leads()
    assert found["site = harbour"].not_passed == ["persistence_not_testable"]
    for lead in found.values():
        assert "persistence_not_testable" in lead.not_passed


def test_a_segment_whose_gap_a_column_explains_is_no_lead_only_a_partial_one() -> None:
    lakeside = two_years_of_leads()["site = lakeside"]
    assert lakeside.not_passed == ["columns", "persistence_not_testable"]
    assert lakeside.gap_closed_by_columns >= leads.GAP_SHARE_A_COLUMN_EXPLAINS
    # At harbour the misses are noise no column predicts: the trees close little or none of it.
    assert two_years_of_leads()["site = harbour"].gap_closed_by_columns < 0.2
    with_three_years = leads_found(3.0, later_tables(harbour_wide=True))
    assert with_three_years["site = lakeside"].not_passed == ["columns"]


def test_a_segment_with_missing_values_gathered_there_names_its_data_check() -> None:
    quay = two_years_of_leads()["site = quay"]
    assert quay.not_passed == ["persistence_not_testable", "data_checks"]
    assert len(quay.data_problems) == 1
    assert quay.data_problems[0].startswith("staff is missing in 33.2% of the Validation rows "
                                            "here, against 0.0% elsewhere")


def test_a_segment_with_repeated_rows_gathered_there_names_its_data_check() -> None:
    pier = two_years_of_leads()["site = pier"]
    assert pier.not_passed == ["persistence_not_testable", "data_checks"]
    assert len(pier.data_problems) == 1
    assert pier.data_problems[0].startswith("33.2% of the Validation rows here repeat an "
                                             "earlier row")


def test_a_lead_holds_the_90th_percentile_errors_of_the_model_chosen_best_overall() -> None:
    harbour = two_years_of_leads()["site = harbour"]
    other = validation_tables()["other"].set_index("segment")
    assert harbour.error_here == pytest.approx(other.loc["site = harbour", "p90_error"])
    assert harbour.error_overall == pytest.approx(other.loc["overall", "p90_error"])
    assert harbour.error_here > harbour.error_overall


def test_segments_of_the_same_rows_give_one_lead() -> None:
    assert "site in {harbour}" not in two_years_of_leads()


@pytest.mark.parametrize("duplicates", [False, True])
def test_period_leads_read_columns_together_and_keep_the_ranked_order(duplicates: bool) -> None:
    rows = np.arange(300)
    levels = ["one", "two", "three"]
    a = pd.Series(pd.Categorical.from_codes(rows % 3, categories=levels))
    other_codes = rows % 3 if duplicates else rows // 100
    b = pd.Series(pd.Categorical.from_codes(other_codes, categories=levels))
    opened = []

    def read(name: str, period: pd.Series, positions: np.ndarray | None = None) -> pd.Series:
        if positions is not None:
            return period.iloc[positions]
        opened.append(name)
        return period

    validation = pd.DataFrame({"staff": rows % 7})
    found = segments.naive_segments_of(
        validation, [], None, period_columns={"a": lambda at=None: read("a", a, at),
                                              "b": lambda at=None: read("b", b, at)})
    opened.clear()
    ranked = ["a = one", "b = two", "a = three", "b = one", "a = two", "b = three"]
    scores = pd.DataFrame({"segment": ranked, "ranked": True, "gap": 1.0,
                           "bh_adjusted_p_value": 0.001})
    given = leads.leads_of(found, {"plain": scores, "other": scores}, validation,
                           rows % 9, np.zeros(len(rows)), rows, ["staff"],
                           years_of_history=2.0, later_tables=None, seed=1, level=0.95)
    expected = ranked[:3] if duplicates else ranked
    assert [lead.segment for lead in given] == expected
    assert opened == ["a", "b", "a", "b"]


def test_with_three_years_a_gap_that_persisted_makes_a_lead_that_passed_every_check() -> None:
    found = leads_found(3.0, later_tables(harbour_wide=True))
    assert found["site = harbour"].not_passed == []


def test_with_three_years_a_gap_gone_from_later_rows_did_not_persist() -> None:
    found = leads_found(3.0, later_tables(harbour_wide=False))
    assert found["site = harbour"].not_passed == ["not_persisted"]


def test_the_same_seed_finds_the_same_leads() -> None:
    assert leads_found() == two_years_of_leads()


def test_a_lead_s_sentence_is_the_fixed_wording_and_passes_the_banned_check() -> None:
    harbour = two_years_of_leads()["site = harbour"]
    sentence = leads.lead_sentence_of(harbour, "41 minutes", "17 minutes")
    assert sentence.startswith("Partial Lead for qualitative research, not a finding: at "
                               "site = harbour, every model misses by more (90th-percentile "
                               "error 41 minutes here, against 17 minutes overall).")
    assert "not testable with this much history" in sentence
    assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []
    full = leads_found(3.0, later_tables(harbour_wide=True))["site = harbour"]
    sentence = leads.lead_sentence_of(full, "41 minutes", "17 minutes")
    assert sentence.startswith("Lead for qualitative research, not a finding:")
    assert "it persisted into later data" in sentence
    assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []


def test_a_narrowed_run_s_lead_is_still_found_and_worded_among_the_models_fit() -> None:
    # A run the Run file's suite.only narrowed fits only the models it names: a Lead's "every
    # model" is then every one of those, and its sentence says how many.
    partial = two_years_of_leads()["site = harbour"]
    full = leads_found(3.0, later_tables(harbour_wide=True))["site = harbour"]
    for lead, opening in ((partial, "Partial Lead for"), (full, "Lead for")):
        sentence = leads.lead_sentence_of(lead, "41 minutes", "17 minutes", models_fit=3)
        assert sentence.startswith(f"{opening} qualitative research, not a finding: at "
                                   "site = harbour"), sentence
        assert "among the 3 models fit" in sentence
        assert "(90th-percentile error 41 minutes here, against 17 minutes overall)" in sentence
        assert sentence.endswith("Something here may not be measured.")
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []
        assert "models fit" not in leads.lead_sentence_of(lead, "41 minutes", "17 minutes"), (
            "a run of every default model says nothing of a narrowing")


def test_every_partial_lead_s_sentence_and_data_problem_passes_the_banned_check() -> None:
    for lead in two_years_of_leads().values():
        sentence = leads.lead_sentence_of(lead, "40 minutes", "17 minutes")
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []
        for problem in lead.data_problems:
            assert banned_phrases_in(problem, is_effects=False, inside_conditional=False) == []


def test_one_model_s_table_is_refused() -> None:
    with pytest.raises(Refused, match="at least two models"):
        leads_found(tables={"other": validation_tables()["other"]})


def test_three_years_without_later_tables_is_refused() -> None:
    with pytest.raises(Refused, match="Confirmation part"):
        leads_found(3.0, None)


def test_later_tables_missing_a_segment_that_would_be_a_lead_are_refused() -> None:
    later = {model: table[table["segment"] != "site = harbour"]
             for model, table in later_tables(harbour_wide=True).items()}
    with pytest.raises(Refused, match="site = harbour"):
        leads_found(3.0, later)


def test_rows_of_different_lengths_are_refused() -> None:
    rows = validation_rows()
    with pytest.raises(Refused, match="one row"):
        leads.leads_of(found_in(rows), validation_tables(), rows, rows["actual"].to_numpy(),
                       rows["other"].to_numpy()[:-1], rows["unit"].to_numpy(), PREDICTORS,
                       years_of_history=2.0, later_tables=None, seed=3, level=0.95)


def test_the_gap_closed_column_is_explained_below_0_and_at_its_threshold() -> None:
    words = leads.GAP_CLOSED_WORDS
    assert f"at {leads.GAP_SHARE_A_COLUMN_EXPLAINS} or more" in words
    assert "below 0" in words
    assert banned_phrases_in(words, is_effects=False, inside_conditional=False) == []


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(leads).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == leads.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
