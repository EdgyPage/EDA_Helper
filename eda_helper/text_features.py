"""Features from a text column: its terms, each term's rows by level, and TF-IDF
(term frequency-inverse document frequency) components, read from a sample of its rows.

Before any term is counted, digits, emails and web addresses become placeholder tokens, and a
term is shown or carried only where enough rows and Units hold it (the privacy floor), so
nothing returned here names a person or repeats a raw text value."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfTransformer,
)

from .cache import stated_sample
from .intervals import normal_reach_of, unit_codes_of
from .refusals import refuse
from .text import number_text

# The rows of a text column read, at most.
TEXT_SAMPLE_ROWS = 200_000
# The terms kept, by default, and the range an analyst may set.
TERMS = 50
TERMS_RANGE = (10, 200)
# A term is kept only where it appears in at least this many rows and Units.
TERM_FLOOR_ROWS = 50
TERM_FLOOR_UNITS = 20
# A term is shown only where at least this many rows and Units hold it, so no one is named.
PRIVACY_ROWS = 20
PRIVACY_UNITS = 5
# The terms shown for each level of a category.
TERMS_PER_LEVEL = 15
# The TF-IDF components a model reads.
TFIDF_COMPONENTS = 20
# A component under this share of the first's size is rounding noise, so it is left out.
_NOISE_SHARE = 1e-9

# The seed of the random sample a text column is read from.
_SAMPLE_SEED = 0
# The Study's own stop words, one a line, read beside scikit-learn's English ones.
_STOP_WORDS_FILE = "stop-words.txt"
# A term: a run of two or more Unicode letters, digits or underscores (scikit-learn's default).
_TOKEN_PATTERN = r"(?u)\b\w\w+\b"
# What is masked before counting, in this order (an email can hold digits), with its token.
_MASKS = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), " _email_ "),
    (re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE), " _web_address_ "),
    (re.compile(r"\d+"), " _number_ "),
)
# The rows masked and counted at once when terms are replayed, so the working text stays small.
_BATCH_ROWS = 50_000
# The bag of words' memory, one byte for each row's 0 or 1 of each term, past which it is
# warned of: the run plan's lower memory warning, 600 MB of the 1 GB the Toolbox is built
# to stay within.
_MEMORY_ALLOWANCE_BYTES = 600 * 2**20
_MEBIBYTE = 2**20
_TOP_TERMS_COLUMNS = ["group", "term", "share_ratio", "log_odds", "lower", "upper"]
# What the two ratios of a top term are, as a caption says it.
TOP_TERM_RATIOS = (
    "share_ratio is how many times as large a share of the level's words the word is as of "
    "the other levels' words, from the plain counts: endless where they don't hold it. "
    "log_odds, the log-odds ratio, is pulled toward 0, no difference, so that a chance "
    "difference counts for less; for how many times, read share_ratio. The words run in the "
    "order of log_odds over its standard error, which isn't shown, so log_odds itself can "
    "look out of order.")


def basic_features_of(values: pd.Series) -> pd.DataFrame:
    """Each row's characters, words (runs of non-space characters) and whether it is empty or
    missing (1 or 0); a missing value has no characters and no words."""
    missing = values.isna().to_numpy()
    text = values.fillna("").astype(str)
    characters = text.str.len().to_numpy()
    words = text.str.count(r"\S+").to_numpy()
    empty = missing | (words == 0)
    return pd.DataFrame({"characters": characters.astype(np.int64),
                         "words": words.astype(np.int64),
                         "empty_or_missing": empty.astype(np.int64)}, index=values.index)


def masked_text_of(values: pd.Series) -> pd.Series:
    """Each value with its emails, web addresses and digits replaced by the placeholder tokens
    `_email_`, `_web_address_` and `_number_`; a missing value is empty text. Masked value
    by value rather than through `Series.str`, whose accessor, cached on each Series it reads,
    holds that Series in a reference cycle, so a batch's text would stay in memory until the
    garbage collector ran."""
    masked = []
    for value in values.fillna("").astype(str):
        for pattern, token in _MASKS:
            value = pattern.sub(token, value)
        masked.append(value)
    return pd.Series(masked, index=values.index, dtype=object)


def stop_words_of(study_folder: Path) -> tuple[str, ...]:
    """The Study's own stop words, lower-cased, from its `stop-words.txt`, one a line; none
    where the file isn't there."""
    path = study_folder / _STOP_WORDS_FILE
    if not path.is_file():
        return ()
    words = {line.strip().lower() for line in path.read_text(encoding="utf-8").splitlines()}
    return tuple(sorted(words - {""}))


@dataclass(frozen=True, kw_only=True)
class BagOfWords:
    """The terms a bag of words keeps, found on a Training sample of `sample_rows` rows, and
    how it reads text, so new rows are replayed without refitting."""

    terms: tuple[str, ...]
    pairs: bool
    stop_words: tuple[str, ...]
    sample_rows: int

    def transform(self, text: pd.Series) -> pd.DataFrame:
        """A 0 or 1 column for each term, named by it: 1 where the row holds the term."""
        replayed = np.zeros((len(text), len(self.terms)), dtype=np.uint8)
        if self.terms:
            vectorizer = _vectorizer(self.stop_words, self.pairs, vocabulary=self.terms,
                                     binary=True)
            for start in range(0, len(text), _BATCH_ROWS):
                batch = masked_text_of(text.iloc[start:start + _BATCH_ROWS])
                replayed[start:start + len(batch)] = vectorizer.transform(batch).toarray()
        return pd.DataFrame(replayed, columns=list(self.terms), index=text.index)


def fit_bag_of_words(text: pd.Series, units: np.ndarray, training: np.ndarray, *,
                     terms: int = TERMS, pairs: bool = False, stop_words: tuple[str, ...] = (),
                     sample_rows: int = TEXT_SAMPLE_ROWS) -> BagOfWords:
    """The bag of words of `text`, fitted on a seeded random sample of at most `sample_rows`
    of its Training positions `training`: lower-cased Unicode words, leaving out English and
    the Study's `stop_words`, and pairs of words where `pairs` is named. It keeps the terms in
    at least 50 rows and 20 Units (each row's Unit in `units`), the `terms` in most rows."""
    sample = _sample_of(training, sample_rows)
    counts = _counts_of(text, units, sample, stop_words=stop_words, pairs=pairs,
                        least_rows=TERM_FLOOR_ROWS, least_units=TERM_FLOOR_UNITS)
    order = np.lexsort((counts.terms, -counts.rows))[:terms]
    return BagOfWords(terms=tuple(counts.terms[order]), pairs=pairs,
                      stop_words=tuple(stop_words), sample_rows=len(sample))


def bag_of_words_memory_warning(rows: int, terms: int) -> str | None:
    """The warning that a bag of words of `terms` terms on `rows` rows would pass its memory
    allowance, naming `terms` as the setting to lower; None where it stays within."""
    memory = rows * terms
    if memory <= _MEMORY_ALLOWANCE_BYTES:
        return None
    return (f"The bag of words would hold about {number_text(memory / _MEBIBYTE)} MB for "
            f"{number_text(rows)} rows and {number_text(terms)} terms, over the "
            f"{number_text(_MEMORY_ALLOWANCE_BYTES / _MEBIBYTE)} MB allowed for it. Set "
            "`terms` lower, or leave the bag of words out.")


@dataclass(frozen=True, kw_only=True)
class TfidfFit:
    """TF-IDF components fitted on a Training sample, in the shape a Predictor reduction
    takes, scoring later rows without refitting."""

    method: str
    components: tuple[str, ...]
    loadings: pd.DataFrame
    _name: str
    _terms: tuple[str, ...]
    _stop_words: tuple[str, ...]
    _weighting: TfidfTransformer
    _svd: TruncatedSVD

    def transform(self, columns: Mapping[str, pd.Series], rows: np.ndarray) -> pd.DataFrame:
        """Each component's score of the text column's `rows`, in the order given."""
        vectorizer = _vectorizer(self._stop_words, False, vocabulary=self._terms)
        values = columns[self._name]
        scores = np.empty((len(rows), len(self.components)))
        for start in range(0, len(rows), _BATCH_ROWS):
            batch = masked_text_of(values.iloc[rows[start:start + _BATCH_ROWS]])
            weighted = self._weighting.transform(vectorizer.transform(batch))
            components = self._svd.transform(weighted)[:, :len(self.components)]
            scores[start:start + len(batch)] = components
        return pd.DataFrame(scores, columns=list(self.components))


def fit_tfidf(text: pd.Series, units: np.ndarray, training: np.ndarray, *,
              stop_words: tuple[str, ...] = (), sample_rows: int = TEXT_SAMPLE_ROWS
              ) -> TfidfFit:
    """`text`'s TF-IDF weights of the single words past the privacy floor, reduced to 20
    components by truncated SVD, or fewer where the text varies in fewer ways, all
    fitted on a seeded random sample of at most `sample_rows` of its Training positions
    `training`; each row's Unit is in `units`."""
    sample = _sample_of(training, sample_rows)
    counts = _counts_of(text, units, sample, stop_words=stop_words, pairs=False,
                        least_rows=PRIVACY_ROWS, least_units=PRIVACY_UNITS)
    if len(counts.terms) < 2:
        refuse(f"The text column {text.name} has fewer than 2 words held by at least "
               f"{PRIVACY_ROWS} Training rows of {PRIVACY_UNITS} Units, so TF-IDF has nothing "
               "to reduce. Leave TF-IDF out for this column.")
    weighting = TfidfTransformer().fit(counts.matrix)
    svd = TruncatedSVD(n_components=min(TFIDF_COMPONENTS, len(counts.terms) - 1),
                       random_state=_SAMPLE_SEED)
    svd.fit(weighting.transform(counts.matrix))
    sizes = svd.singular_values_
    components = int(np.count_nonzero(sizes >= _NOISE_SHARE * sizes[0]))
    names = tuple(f"tfidf_{number}" for number in range(1, components + 1))
    loadings = pd.DataFrame({
        "component": np.repeat(names, len(counts.terms)),
        "predictor": str(text.name),
        "level": np.tile(counts.terms, components),
        "loading": svd.components_[:components].ravel(),
    })
    return TfidfFit(method="tfidf", components=names, loadings=loadings, _name=str(text.name),
                    _terms=tuple(counts.terms), _stop_words=tuple(stop_words),
                    _weighting=weighting, _svd=svd)


def top_terms_of(text: pd.Series, groups: pd.Series, units: np.ndarray, training: np.ndarray,
                 *, level: float = 0.95, stop_words: tuple[str, ...] = ()) -> pd.DataFrame:
    """For each level of `groups` (a Grouping column or a yes/no Target), the words past the
    privacy floor that set its rows apart from the rest: `share_ratio`, the word's share of the
    level's words over its share of the other levels' (endless where they don't hold it), and
    `log_odds`, the log-odds ratio of the rows holding each word, with an informative Dirichlet
    prior from every Training row, and its normal interval at `level`. They are found on a
    seeded random sample of the Training positions `training`, kept where the interval lies
    above 0, ranked by the log-odds ratio over its standard error, at most 15 a level."""
    in_training = _known_sample_of(groups, training)
    counts = _counts_of(text, units, in_training, stop_words=stop_words, pairs=False,
                        least_rows=PRIVACY_ROWS, least_units=PRIVACY_UNITS)
    if len(counts.terms) == 0:
        return pd.DataFrame(columns=_TOP_TERMS_COLUMNS)
    codes, levels = pd.factorize(groups.iloc[in_training], sort=True)
    found = _level_counts_of(counts.matrix > 0, codes, len(levels))
    shares = found.sum(axis=0) / found.sum()
    log_odds, error = _term_log_odds_of(found, shares)
    share_ratio = _share_ratios_of(found)
    reach = normal_reach_of(level)
    return pd.concat([_level_top_terms_of(group, counts.terms, share_ratio[position],
                                          log_odds[position], reach * error[position],
                                          error[position])
                      for position, group in enumerate(levels)], ignore_index=True)


def _level_top_terms_of(group: object, terms: np.ndarray, share_ratio: np.ndarray,
                        log_odds: np.ndarray, half: np.ndarray, error: np.ndarray
                        ) -> pd.DataFrame:
    """One level's top terms: those whose interval (`log_odds` plus or minus `half`) lies
    above 0, ranked by `log_odds` over its standard `error`, at most 15, each with its
    `share_ratio`."""
    kept = np.flatnonzero(log_odds - half > 0)
    ranked = kept[np.argsort(-(log_odds[kept] / error[kept]), kind="stable")][:TERMS_PER_LEVEL]
    centre, reach = log_odds[ranked], half[ranked]
    return pd.DataFrame({"group": [group] * len(ranked), "term": terms[ranked],
                         "share_ratio": share_ratio[ranked], "log_odds": centre,
                         "lower": centre - reach, "upper": centre + reach})


@dataclass(frozen=True, kw_only=True)
class _Counts:
    """The terms of a sample past a floor, each sample row's count of each (rows by terms),
    and how many sample rows hold each."""

    terms: np.ndarray
    matrix: sparse.csr_matrix
    rows: np.ndarray


def _vectorizer(stop_words: tuple[str, ...], pairs: bool, *,
                vocabulary: tuple[str, ...] | None = None,
                binary: bool = False) -> CountVectorizer:
    """The one way text is read into terms: lower-cased Unicode words, without English or the
    Study's `stop_words`, single words and, with `pairs`, pairs of words. A fixed
    `vocabulary` counts only its terms; `binary` counts each as 0 or 1."""
    return CountVectorizer(lowercase=True, token_pattern=_TOKEN_PATTERN,
                           stop_words=sorted(ENGLISH_STOP_WORDS | set(stop_words)),
                           ngram_range=(1, 2 if pairs else 1), vocabulary=vocabulary,
                           binary=binary,
                           dtype=np.int32)


def _sample_of(positions: np.ndarray, sample_rows: int) -> np.ndarray:
    """A seeded random sample of at most `sample_rows` of `positions`, in their order."""
    return positions[stated_sample(len(positions), sample_rows, _SAMPLE_SEED).rows]


def _known_sample_of(groups: pd.Series, positions: np.ndarray) -> np.ndarray:
    """A seeded random sample of at most 200,000 of the `positions` whose group is known."""
    known = positions[groups.iloc[positions].notna().to_numpy()]
    return _sample_of(known, TEXT_SAMPLE_ROWS)


def _counts_of(text: pd.Series, units: np.ndarray, rows: np.ndarray, *,
               stop_words: tuple[str, ...], pairs: bool, least_rows: int,
               least_units: int) -> _Counts:
    """The masked terms of `text`'s `rows` held by at least `least_rows` rows and
    `least_units` Units (each row's Unit in `units`), alphabetically."""
    vectorizer = _vectorizer(stop_words, pairs)
    try:
        matrix = vectorizer.fit_transform(masked_text_of(text.iloc[rows]))
    except ValueError as error:
        if "empty vocabulary" not in str(error):  # rows holding no term but stop words
            raise
        return _Counts(terms=np.array([], dtype=str), matrix=sparse.csr_matrix((len(rows), 0)),
                       rows=np.array([], dtype=np.int64))
    present = (matrix > 0).astype(np.int32)
    row_counts = np.asarray(present.sum(axis=0)).ravel()
    candidates = np.flatnonzero(row_counts >= least_rows)
    unit_codes = unit_codes_of(np.asarray(units)[rows])
    by_unit = sparse.csr_matrix((np.ones(len(rows), dtype=np.int32),
                                 (np.arange(len(rows)), unit_codes)))
    unit_counts = (present[:, candidates].T @ by_unit).getnnz(axis=1)
    kept = candidates[unit_counts >= least_units]
    terms = vectorizer.get_feature_names_out().astype(str)
    return _Counts(terms=terms[kept], matrix=matrix[:, kept].tocsr(), rows=row_counts[kept])


def _level_counts_of(present: sparse.spmatrix, codes: np.ndarray, levels: int) -> np.ndarray:
    """How many rows of each level (rows by levels, each row's level in `codes`) hold each
    term (levels by terms)."""
    by_level = sparse.csr_matrix((np.ones(len(codes)), (np.arange(len(codes)), codes)),
                                 shape=(len(codes), levels))
    return np.asarray((by_level.T @ present).todense(), dtype=float)


def _share_ratios_of(found: np.ndarray) -> np.ndarray:
    """Each term's share of each level's counts over its share of the other levels', from the
    rows of each level holding each term (`found`, levels by terms); endless where no other
    level holds it."""
    level_total = found.sum(axis=1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        in_rest = (found.sum(axis=0) - found) / (found.sum() - level_total)
        return found / level_total / in_rest


def _term_log_odds_of(found: np.ndarray, shares: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each level's log-odds ratio of each term against the other levels, with its standard
    error, from the rows of each level holding each term (`found`, levels by terms), under a
    Dirichlet prior of each term's Training share `shares` of every count (Monroe, Colaresi
    and Quinn 2008, equations 16, 19 and 20)."""
    total = found.sum()
    prior = shares * total
    in_rest = found.sum(axis=0) - found
    level_total = found.sum(axis=1, keepdims=True)
    rest_total = total - level_total
    log_odds = (np.log((found + prior) / (level_total + total - found - prior))
                - np.log((in_rest + prior) / (rest_total + total - in_rest - prior)))
    error = np.sqrt(1 / (found + prior) + 1 / (in_rest + prior))
    return log_odds, error
