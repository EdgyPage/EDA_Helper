"""Text features' methods, `eda_helper/text_features.py`: characters, words and
empty-or-missing; digits, emails and web addresses masked before any term is counted; the bag
of words fitted on a Training sample and replayed on new rows, with its memory warning; TF-IDF
reduced to components in the shape the Predictor reductions take; the top terms by group, by
the log-odds ratio with an informative Dirichlet prior, found on Training and checked on
Confirmation; and the privacy floor, under which no term is shown or carried.

The methods read synthetic comments made here: a vocabulary of made-up words, stop words in
every row, a number, an email and a web address in many rows, and terms planted by group, by
Training or not, and by how many rows and Units hold them, so each kept, ranked or hidden term
is known before the method runs.

Scaling (rows 250,000 to 500,000, both past the 200,000-row sample, so the fit reads the same
sample at each and only the replay and the counting grow): the bag of words' fit and replay,
and the top terms, along rows; the bag of words along `terms` (50 to 100). The fit's peak is
held flat as rows double and as `terms` doubles. See the ratios with
`.venv/Scripts/python -B -m pytest tests/toolbox/test_text_features.py --full -m scaling -n 0
-rP`.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

import scaling
from eda_helper import text_features

SEED = 11
ROWS = 6_000
UNITS = 300
BASE_WORDS_PER_ROW = 6
# Each group's planted terms, in about 40% of its rows and 2% of the others'.
PLANTED = {"north": ("frostbite", "glacier"), "south": ("sunburn", "desert")}
GROUPS = ("north", "south", "east")
# Strongly north, but in 10 rows: under the privacy floor of 20 rows.
FEW_ROWS_TERM = "zygote"
# Strongly north, in 40 rows, but of 3 Units: under the privacy floor of 5 Units.
FEW_UNITS_TERM = "quokka"
# In many rows and Units, but only outside Training.
OUTSIDE_TERM = "outsider"
# The parts of the one email and the one web address many rows hold.
EMAIL = "helpdesk@example.net"
WEB_ADDRESS = "www.acmeparts.org"
MASKED_PARTS = ("helpdesk", "example", "acmeparts", "net", "org", "www")
UNICODE_TERM = "café"
LOADINGS_COLUMNS = ["component", "predictor", "level", "loading"]


def made_up_words(count: int) -> list[str]:
    """`count` letter-only words, none an English stop word, none a planted term."""
    syllables = ["ba", "ke", "mi", "lo", "tu", "ra", "ne", "si", "po", "du", "ga", "fe"]
    words = [first + second + third for first in syllables for second in syllables
             for third in ("n", "r", "l")]
    return [word for word in words if word not in ENGLISH_STOP_WORDS][:count]


BASE_WORDS = made_up_words(60)


def comments(rows: int = ROWS, *, units: int = UNITS, seed: int = SEED,
             plant: bool = True) -> pd.DataFrame:
    """A table of `rows` comments by `units` Units, with each row's group, Unit and part
    (Training or Confirmation, by Unit: seven Units in ten are Training). Each comment holds
    six made-up words, "the" and "and", and an order number; with `plant`, the planted terms
    above."""
    rng = np.random.default_rng(seed)
    unit = np.arange(rows) % units
    group = np.asarray(GROUPS)[rng.integers(0, len(GROUPS), rows)]
    training = unit % 10 < 7
    picks = rng.integers(0, len(BASE_WORDS), (rows, BASE_WORDS_PER_ROW))
    words = np.asarray(BASE_WORDS)[picks]
    numbers = rng.integers(10_000, 99_999, rows)
    text = [f"the {' '.join(row)} and order {number}" for row, number in zip(words, numbers)]
    if plant:
        draws = rng.random((rows, 4))
        for position in range(rows):
            extra = []
            for planted_group, terms in PLANTED.items():
                share = 0.4 if group[position] == planted_group else 0.02
                if draws[position, 0 if planted_group == "north" else 1] < share:
                    extra.append(" ".join(terms))
            if draws[position, 2] < 0.1:
                extra.append(f"contact {EMAIL} or visit {WEB_ADDRESS}")
            if draws[position, 3] < 0.05:
                extra.append(UNICODE_TERM)
            if not training[position] and draws[position, 3] > 0.8:
                extra.append(OUTSIDE_TERM)
            text[position] = " ".join([text[position], *extra])
        north_training = np.flatnonzero((group == "north") & training)
        for position in north_training[:10]:
            text[position] += f" {FEW_ROWS_TERM}"
        few_units = np.flatnonzero(training & np.isin(unit, (0, 1, 2)))[:40]
        group[few_units] = "north"
        for position in few_units:
            text[position] += f" {FEW_UNITS_TERM}"
    return pd.DataFrame({"comment": text, "group": group,
                         "unit": np.char.add("u", unit.astype(str)), "training": training})


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return comments()


def training_of(table: pd.DataFrame) -> np.ndarray:
    return np.flatnonzero(table["training"].to_numpy())


def confirmation_of(table: pd.DataFrame) -> np.ndarray:
    return np.flatnonzero(~table["training"].to_numpy())


def bag_of(table: pd.DataFrame, **settings: object) -> text_features.BagOfWords:
    return text_features.fit_bag_of_words(table["comment"], table["unit"].to_numpy(),
                                          training_of(table), **settings)


def top_terms(table: pd.DataFrame, groups: pd.Series | None = None) -> pd.DataFrame:
    return text_features.top_terms_of(
        table["comment"], table["group"] if groups is None else groups,
        table["unit"].to_numpy(), training_of(table))


def shown_strings(*frames: pd.DataFrame) -> set[str]:
    """Every text cell and column name of `frames`."""
    shown: set[str] = set()
    for frame in frames:
        shown.update(str(name) for name in frame.columns)
        for name in frame.columns:
            if frame[name].dtype == object:
                shown.update(str(value) for value in frame[name])
    return shown


# --- Characters, words and empty-or-missing ------------------------------------------------


def test_characters_words_and_empty_or_missing_are_counted_on_each_row() -> None:
    values = pd.Series(["late again", "ab  cd\tef", "   ", "", None], name="comment")
    features = text_features.basic_features_of(values)
    assert list(features.columns) == ["characters", "words", "empty_or_missing"]
    assert features["characters"].tolist() == [10, 9, 3, 0, 0]
    assert features["words"].tolist() == [2, 3, 0, 0, 0]
    assert features["empty_or_missing"].tolist() == [0, 0, 1, 1, 1]


# --- Masking -------------------------------------------------------------------------------


def test_digits_emails_and_web_addresses_become_placeholder_tokens() -> None:
    values = pd.Series([
        "call 555 1234 or mail ann.lee@example.com, see https://example.org/page",
        "call 867 5309 or mail bob@example.net, see www.example.net",
    ])
    masked = text_features.masked_text_of(values)
    for value in masked:
        assert not any(character.isdigit() for character in value)
        assert "@" not in value
        for part in ("ann", "lee", "bob", "example", "https", "www"):
            assert part not in value.split()
            assert part not in value
    assert masked.iloc[0] == masked.iloc[1]


# --- The bag of words ----------------------------------------------------------------------


def test_the_bag_of_words_keeps_terms_past_the_floor_of_50_rows_and_20_units() -> None:
    rng = np.random.default_rng(SEED)
    rows = 4_000
    unit = np.arange(rows) % 400
    text = np.asarray([" ".join(rng.choice(BASE_WORDS[:20], 4)) for _ in range(rows)],
                      dtype=object)
    # 45 rows of 45 Units: under 50 rows. 80 rows of 10 Units: under 20 Units.
    # 80 rows of 40 Units: kept.
    for word, positions in (("kiwi", np.arange(45) * 10),
                            ("mango", np.flatnonzero(unit < 10)[:80]),
                            ("papaya", np.flatnonzero(unit < 40)[:80])):
        text[positions] = [f"{value} {word}" for value in text[positions]]
    fit = text_features.fit_bag_of_words(pd.Series(text, name="comment"), unit,
                                         np.arange(rows), terms=200)
    assert "papaya" in fit.terms
    assert "kiwi" not in fit.terms
    assert "mango" not in fit.terms


def test_the_bag_of_words_keeps_the_top_terms_by_training_row_count(
        table: pd.DataFrame) -> None:
    every = bag_of(table, terms=200)
    top = bag_of(table, terms=10)
    assert len(top.terms) == 10
    counts = every.transform(table["comment"].iloc[training_of(table)]).sum()
    kept = counts[list(top.terms)]
    left = counts.drop(index=list(top.terms))
    assert kept.min() >= left.max()
    assert kept.is_monotonic_decreasing


def test_the_bag_of_words_reads_lower_cased_unicode_words_without_stop_words(
        table: pd.DataFrame) -> None:
    fit = bag_of(table, terms=200)
    assert UNICODE_TERM in fit.terms
    assert "the" not in fit.terms and "and" not in fit.terms
    shouted = table.assign(comment=table["comment"].str.upper())
    assert set(bag_of(shouted, terms=200).terms) == set(fit.terms)


def test_the_bag_of_words_leaves_out_the_study_s_own_stop_words(tmp_path: Path,
                                                               table: pd.DataFrame) -> None:
    assert text_features.stop_words_of(tmp_path) == ()
    (tmp_path / "stop-words.txt").write_text(f"{BASE_WORDS[0].upper()}\n\n{BASE_WORDS[1]}\n",
                                             encoding="utf-8")
    stop_words = text_features.stop_words_of(tmp_path)
    assert set(stop_words) == {BASE_WORDS[0], BASE_WORDS[1]}
    assert BASE_WORDS[0] in bag_of(table, terms=200).terms
    fit = bag_of(table, terms=200, stop_words=stop_words)
    assert BASE_WORDS[0] not in fit.terms and BASE_WORDS[1] not in fit.terms


def test_pairs_of_words_are_terms_only_when_named(table: pd.DataFrame) -> None:
    assert not any(" " in term for term in bag_of(table, terms=200).terms)
    assert " ".join(PLANTED["south"]) in bag_of(table, terms=200, pairs=True).terms


def test_the_bag_of_words_is_fitted_on_training_rows_only(table: pd.DataFrame) -> None:
    assert OUTSIDE_TERM in bag_of(table.assign(training=True), terms=200).terms
    assert OUTSIDE_TERM not in bag_of(table, terms=200).terms


def test_the_bag_of_words_reads_a_sample_of_at_most_its_sample_rows(
        table: pd.DataFrame) -> None:
    assert bag_of(table).sample_rows == len(training_of(table))
    assert bag_of(table, sample_rows=1_000).sample_rows == 1_000
    assert text_features.TEXT_SAMPLE_ROWS == 200_000


def test_the_bag_of_words_never_counts_a_number_an_email_or_a_web_address(
        table: pd.DataFrame) -> None:
    fit = bag_of(table, terms=200, pairs=True)
    for term in fit.terms:
        assert not any(character.isdigit() for character in term)
        assert "@" not in term
        assert not set(term.split()) & set(MASKED_PARTS)


def test_the_bag_of_words_replays_each_term_as_a_zero_or_one_column(
        table: pd.DataFrame) -> None:
    fit = bag_of(table)
    assert len(fit.terms) == text_features.TERMS
    new = pd.Series(["Frostbite GLACIER frostbite, again", None, "nothing known here"],
                    name="comment")
    replayed = fit.transform(new)
    assert list(replayed.columns) == list(fit.terms)
    assert len(replayed) == 3
    assert set(np.unique(replayed.to_numpy())) <= {0, 1}
    assert replayed.loc[0, "frostbite"] == 1 and replayed.loc[0, "glacier"] == 1
    assert replayed.iloc[1].sum() == 0
    assert replayed.iloc[2].sum() == 0


def test_the_bag_of_words_warns_past_its_memory_allowance_and_names_terms() -> None:
    assert text_features.bag_of_words_memory_warning(100_000, 50) is None
    warning = text_features.bag_of_words_memory_warning(10_000_000, 200)
    assert warning is not None
    assert "terms" in warning


# --- TF-IDF --------------------------------------------------------------------------------


def test_tf_idf_is_reduced_to_20_components_in_the_reductions_shape(
        table: pd.DataFrame) -> None:
    training = training_of(table)
    fit = text_features.fit_tfidf(table["comment"], table["unit"].to_numpy(), training)
    assert text_features.TFIDF_COMPONENTS == 20
    assert fit.method == "tfidf"
    assert fit.components == tuple(f"tfidf_{number}" for number in range(1, 21))
    assert list(fit.loadings.columns) == LOADINGS_COLUMNS
    assert set(fit.loadings["predictor"]) == {"comment"}
    assert set(fit.loadings["component"]) == set(fit.components)
    confirmation = confirmation_of(table)
    scores = fit.transform({"comment": table["comment"]}, confirmation)
    assert list(scores.columns) == list(fit.components)
    assert len(scores) == len(confirmation)
    assert np.isfinite(scores.to_numpy()).all()
    again = fit.transform({"comment": table["comment"]}, confirmation)
    pd.testing.assert_frame_equal(scores, again)


@pytest.mark.parametrize("notes", [2, 5, 12])
def test_text_with_few_words_gives_no_tf_idf_component_that_is_rounding_noise(
        notes: int) -> None:
    # Each row holds one of a few fixed notes of five words of their own and one they share:
    # the text varies in as many directions as there are notes, fewer than its words or 20.
    # Every further component is rounding noise, about 1e-16 of the first.
    rows = 3_000
    phrases = [" ".join([*BASE_WORDS[5 * note:5 * note + 5], "shared"])
               for note in range(notes)]
    picks = np.random.default_rng(SEED).choice(notes, size=rows,
                                               p=np.arange(1, notes + 1) / (
                                                   notes * (notes + 1) / 2))
    text = pd.Series(np.asarray(phrases)[picks], name="comment")
    units = np.char.add("u", (np.arange(rows) % UNITS).astype(str))
    fit = text_features.fit_tfidf(text, units, np.arange(rows))

    assert fit.components == tuple(f"tfidf_{number}" for number in range(1, notes + 1))
    assert tuple(fit.loadings["component"].unique()) == fit.components
    scores = fit.transform({"comment": text}, np.arange(rows))
    assert tuple(scores.columns) == fit.components
    size = np.linalg.norm(scores.to_numpy(), axis=0)
    assert (size > 1e-9 * size[0]).all()


# --- The top terms by group ----------------------------------------------------------------


@pytest.fixture(scope="module")
def ranked(table: pd.DataFrame) -> pd.DataFrame:
    return top_terms(table)


def test_the_planted_terms_rank_first_for_their_group(ranked: pd.DataFrame) -> None:
    for group, planted in PLANTED.items():
        terms = ranked.loc[ranked["group"] == group, "term"].tolist()
        assert set(terms[:2]) == set(planted)


def test_at_most_15_terms_are_shown_for_each_level(ranked: pd.DataFrame) -> None:
    assert text_features.TERMS_PER_LEVEL == 15
    assert ranked.groupby("group").size().max() <= 15


def test_each_term_has_its_interval(ranked: pd.DataFrame) -> None:
    assert (ranked["lower"] < ranked["log_odds"]).all()
    assert (ranked["log_odds"] < ranked["upper"]).all()
    for group, planted in PLANTED.items():
        rows = ranked[(ranked["group"] == group) & ranked["term"].isin(planted)]
        assert (rows["lower"] > 0).all()


def test_the_top_terms_are_read_on_training_rows_with_no_confirmation_check(
        ranked: pd.DataFrame) -> None:
    # Both of its callers keep Confirmation for later, so the terms carry no Confirmation
    # measure and the function takes no Confirmation positions.
    assert list(ranked.columns) == ["group", "term", "share_ratio", "log_odds", "lower",
                                    "upper"]
    assert "confirmation" not in inspect.signature(text_features.top_terms_of).parameters


def worded(counts: dict[str, dict[str, int]]) -> pd.DataFrame:
    """The top terms of one-word rows: each level's words, each with the rows that hold it."""
    rows = [(level, word) for level, words in counts.items() for word, count in words.items()
            for _ in range(count)]
    groups, text = (pd.Series(values, dtype=object) for values in zip(*rows, strict=True))
    return text_features.top_terms_of(text, groups, np.arange(len(rows)), np.arange(len(rows)))


def test_the_plain_ratio_of_the_shares_is_beside_the_pulled_log_odds() -> None:
    """The guide's example: "frostbite" is 800 of north's 10,000 words and 200 of the others'
    10,000, so it is 4 times as large a share of north's words. The pulled ratio, which orders
    the list, stays as it was."""
    ranked = worded({"north": {"frostbite": 800, "parcel": 9_200},
                     "other": {"frostbite": 200, "parcel": 9_800}})
    (found,) = ranked[ranked["term"] == "frostbite"].to_dict("records")
    assert found["group"] == "north"
    assert found["share_ratio"] == pytest.approx(4.0)
    assert found["log_odds"] == pytest.approx(0.43, abs=0.005)
    assert (found["lower"], found["upper"]) == pytest.approx((0.35, 0.50), abs=0.006)


def test_a_word_only_one_level_holds_has_an_endless_ratio() -> None:
    ranked = worded({"north": {"glacier": 400, "parcel": 1_600}, "other": {"parcel": 2_000}})
    (found,) = ranked[ranked["term"] == "glacier"].to_dict("records")
    assert found["share_ratio"] == np.inf


def test_a_yes_no_target_is_ranked_as_a_group(table: pd.DataFrame) -> None:
    ranked = top_terms(table, table["group"] == "north")
    terms = ranked.loc[ranked["group"] == True, "term"].tolist()  # noqa: E712
    assert set(terms[:2]) == set(PLANTED["north"])


# --- The privacy floor ---------------------------------------------------------------------


def test_a_term_under_20_rows_or_5_units_is_never_shown(ranked: pd.DataFrame,
                                                        table: pd.DataFrame) -> None:
    assert (text_features.PRIVACY_ROWS, text_features.PRIVACY_UNITS) == (20, 5)
    fit = text_features.fit_tfidf(table["comment"], table["unit"].to_numpy(),
                                  training_of(table))
    shown = (set(ranked["term"]) | set(fit.loadings["level"])
             | set(bag_of(table, terms=200).terms))
    assert FEW_ROWS_TERM not in shown
    assert FEW_UNITS_TERM not in shown
    assert not shown & set(MASKED_PARTS)


def test_no_raw_text_value_is_returned(ranked: pd.DataFrame, table: pd.DataFrame) -> None:
    fit = text_features.fit_tfidf(table["comment"], table["unit"].to_numpy(),
                                  training_of(table))
    bag = bag_of(table, terms=200, pairs=True)
    shown = shown_strings(ranked, fit.loadings, pd.DataFrame(columns=list(bag.terms)))
    assert not shown & set(table["comment"])


# --- Scaling -------------------------------------------------------------------------------


def scaling_table(rows: int) -> pd.DataFrame:
    """`rows` comments of 120 made-up words, six a row, with the planted group terms, by
    one Unit in 20 rows, all of them Training but every tenth Unit."""
    rng = np.random.default_rng(SEED)
    vocabulary = np.asarray(made_up_words(120))
    picks = vocabulary[rng.integers(0, len(vocabulary), (rows, BASE_WORDS_PER_ROW))]
    text = pd.Series([" ".join(row) for row in picks], name="comment")
    group = np.asarray(GROUPS)[rng.integers(0, len(GROUPS), rows)]
    north = (group == "north") & (rng.random(rows) < 0.4)
    text[north] = text[north] + " frostbite glacier"
    unit = np.arange(rows) // 20
    return pd.DataFrame({"comment": text, "group": group, "unit": unit,
                         "training": unit % 10 != 0})


def bag_job(rows: int, terms: int = text_features.TERMS, *,
            replay: bool = True) -> Callable[[], object]:
    """The bag of words fitted on `rows` rows' Training sample with `terms` terms, and with
    `replay`, replayed on every row; the table made before the job is measured."""
    table = scaling_table(rows)

    def job() -> object:
        fit = bag_of(table, terms=terms)
        return fit.transform(table["comment"]) if replay else fit
    return job


def top_terms_job(rows: int) -> Callable[[], object]:
    """The top terms by group on `rows` rows, the table made before the job is measured."""
    table = scaling_table(rows)
    return lambda: top_terms(table)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_bag_of_words_scales_along_rows_and_its_fit_s_peak_stays_flat() -> None:
    scaling.check_time_scales(bag_job, scaling.ROWS)
    scaling.check_peak_flat(lambda rows: bag_job(rows, replay=False), scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_top_terms_scale_along_rows() -> None:
    scaling.check_time_scales(top_terms_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_bag_of_words_scales_along_its_terms_and_its_fit_s_peak_stays_flat() -> None:
    def job_at(terms: int) -> Callable[[], object]:
        return bag_job(100_000, terms)
    scaling.check_time_scales(job_at, (50, 100))
    scaling.check_peak_flat(lambda terms: bag_job(100_000, terms, replay=False), (50, 100))


def test_top_terms_cost_names_no_confirmation_sample() -> None:
    # Ticket 11: top_terms_of reads Training alone, so its cost and source name no
    # Confirmation rows and no `m_tc`.
    import json

    rules = json.loads((Path(text_features.__file__).parent / "rules.json").read_text(
        encoding="utf-8"))
    costs = rules["costs"]
    entry = costs["methods"]["top_terms"]
    assert "Confirmation" not in entry["source"], entry["source"]
    assert "m_tc" not in json.dumps(entry), entry
    assert "m_tc" not in costs["sizes"]
