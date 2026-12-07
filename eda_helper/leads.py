"""Leads: a Segment where every model does measurably worse than elsewhere, raised only when
every check holds, in the fixed Lead wording, as a pointer to something the data doesn't
measure.

A Lead is for qualitative research, not a finding: it says where to look (visit the site, ask
the team), never that a model is broken or that a site does badly. `leads_of` reads every
model's Segment table on the Validation part (`segments.segment_table_of`, over the same
Segments) and makes a Segment a Lead only when every model shares its gap. Then it runs the
three checks the Lead's sentence names (`wording.LEAD_CHECKS`):

1. **No column checked explains the gap.** The misses here are those of the model chosen
   best overall (actual less predicted). Boosted trees try to predict them from the
   Predictors, each group of the Segment's Units predicted by trees fitted on the other groups.
   The gap is the Segment's 90th-percentile miss less the overall one, once the Segment's own
   median miss is taken off (a shift of the whole Segment is what being in it says, not what a
   column says). Where the trees' predictions close at least half that gap
   (`GAP_SHARE_A_COLUMN_EXPLAINS`), a column checked may explain it: a better model might
   close it, so it may not be something unmeasured. The check covers only the Predictors
   given, never a column the run doesn't read. The share can fall below 0, where the trees'
   predictions miss by more than the median alone; it is read as no share closed.
2. **The gap persisted into later data.** With at least 3 years of history, a forward Split
   puts the latest year in the Confirmation part, and the gap must show again there, in every
   model, by the same rule as on the Validation part. With fewer years the parts share the
   same months, so this is "not testable with this much history" and every Lead is partial.
3. **The data checks are clean.** A Predictor's missing values, and rows that repeat an
   earlier row exactly, must not be at least 5 percentage points more common in the Segment
   than in the other Validation rows (`DATA_CHECK_MARGIN`): either can make a gap that is
   really how the data were recorded.

A Segment that fails a check is a partial Lead, and its sentence names each check it didn't
pass. For a yes/no Target a miss is how far each row's chance of a yes lies from its
0 or 1, as in `segments.large_misses_of`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

from . import wording
from .cache import exact_quantiles
from .intervals import significance_level_of
from .refusals import refuse
from .segments import Segment, p90_miss_of
from .text import number_text

# The share of a Segment's gap that, closed by predicting its misses from the Predictors, means
# a column checked may explain it: half.
GAP_SHARE_A_COLUMN_EXPLAINS = 0.5
# What a Leads table's gap_closed_by_columns column holds, in words, for its caption.
GAP_CLOSED_WORDS = (
    "gap_closed_by_columns is the share of a group's gap that its Predictors close when "
    "boosted trees predict its misses from them: at "
    f"{GAP_SHARE_A_COLUMN_EXPLAINS} or more, a column checked may explain the gap; above 1, "
    "they close it and more; below 0, their predictions miss by more than the group's median "
    "miss alone, which is read as none of the gap closed.")
# The years of history needed to test whether a gap persisted; with fewer, it isn't testable.
YEARS_TO_TEST_PERSISTENCE = 3
# How many groups the Segment's Units are cut into: each group's misses are predicted by trees
# fitted on the other groups.
FOLDS = 5
# A data check finds a problem when its share of the Segment's Validation rows is at least
# this much above its share of the other Validation rows: 5 percentage points.
DATA_CHECK_MARGIN = 0.05
# The most values of a category column the misses' model tells apart; the rarer values share
# one more code (scikit-learn's boosted trees take at most 255).
CATEGORY_VALUES = 254


@dataclass(frozen=True, kw_only=True)
class Lead:
    """A Segment where every model does measurably worse than elsewhere. `segment` is its name;
    `error_here` and `error_overall` the 90th-percentile miss of the model chosen best overall
    in the Segment and over every Validation row (one model's numbers, though the sentence
    says every model misses by more, as each does); `gap_closed_by_columns` the share of the
    gap the Predictors close when they predict the misses there (see the module's check 1):
    under `GAP_SHARE_A_COLUMN_EXPLAINS`, no column checked explains it; above 1 where they
    close it and more, and below 0 where their predictions miss by more than the median did
    (no share closed; `GAP_CLOSED_WORDS` says it for a caption); `not_passed` each check it
    didn't pass, by its key in `wording.LEAD_CHECKS_NOT_PASSED` in that order, empty for a Lead
    that passed every check; and `data_problems` each problem the data checks found here, as a
    sentence to show beside the Lead's."""

    segment: str
    error_here: float
    error_overall: float
    gap_closed_by_columns: float
    not_passed: list[str]
    data_problems: list[str]


def leads_of(segments_found: list[Segment], tables: dict[str, pd.DataFrame],
             validation: pd.DataFrame, actual: np.ndarray, predicted: np.ndarray,
             units: np.ndarray, predictors: list[str], *, years_of_history: float,
             later_tables: dict[str, pd.DataFrame] | None, seed: int,
             level: float) -> list[Lead]:
    """The Leads among `segments_found`, in the order of the first model's Segment table.

    `tables` holds each model's `segments.segment_table_of` over `segments_found`, by model
    name, at least two. A Segment is a Lead only when every model's table shows it ranked,
    missing more than overall (`gap` above 0), with a Benjamini-Hochberg adjusted p-value under
    1 minus the run's confidence `level` (the false discovery rate, the share of such gaps
    expected to be chance: 0.05 at 0.95). A Segment of the same rows as an earlier Lead's (the
    tree's "site in {harbour}" and the naive "site = harbour") gives no second one: the name
    first in the table is kept.

    `validation` holds the Validation rows, with `predictors` among its columns; `actual` is
    each row's Target, `predicted` the prediction of the model chosen best overall
    (`segments.best_models_of`'s "overall" row), and `units` each row's Unit, as given to
    `segment_table_of`. With `years_of_history` of at least `YEARS_TO_TEST_PERSISTENCE`,
    `later_tables` holds each model's `segment_table_of` on the Confirmation part, the latest
    year, over the same Segments re-formed on its rows; with fewer years, the gap's
    persistence isn't testable and `later_tables` isn't read.
    `seed` seeds the model of the misses."""
    _check_inputs(tables, validation, actual, predicted, units, predictors,
                  years_of_history, later_tables)
    by_name = {}
    for segment in segments_found:
        by_name.setdefault(segment.name, segment)
    ranked = _shared_gaps_of(tables, level)
    for name in ranked:
        if name not in by_name:
            refuse(f"{name} is in the Segment tables but not among the Segments given: pass "
                   f"the same Segments the tables were made from.")
    ranks = {name: rank for rank, name in enumerate(ranked)}
    candidates = [segment for name, segment in by_name.items() if name in ranks]
    distinct = _first_of_each_membership(candidates, ranks)
    overall_p90 = p90_miss_of(actual - predicted)
    missing = {column: validation[column].isna().to_numpy() for column in predictors}
    repeated = _repeated_rows_of(validation, predictors, actual)
    found = {}
    # Candidate construction groups the levels of each Period column. Measure in that
    # order so the column's shared positions stay open through every level visited.
    for segment in candidates:
        name = segment.name
        if name not in distinct:
            continue
        rows = segment.positions
        misses = actual[rows] - predicted[rows]
        closed = _gap_closed_by_columns(validation.iloc[rows][predictors], misses,
                                        units[rows], overall_p90, seed)
        problems = _data_problems_of(rows, missing, repeated)
        not_passed = []
        if closed >= GAP_SHARE_A_COLUMN_EXPLAINS:
            not_passed.append("columns")
        if years_of_history < YEARS_TO_TEST_PERSISTENCE:
            not_passed.append("persistence_not_testable")
        elif not _has_persisted(name, later_tables, level):
            not_passed.append("not_persisted")
        if problems:
            not_passed.append("data_checks")
        found[name] = Lead(segment=name, error_here=p90_miss_of(misses),
                           error_overall=overall_p90, gap_closed_by_columns=closed,
                           not_passed=not_passed, data_problems=problems)
    return [found[name] for name in ranked if name in found]


def _first_of_each_membership(candidates: list[Segment], ranks: dict[str, int]) -> set[str]:
    """The best-ranked name for each exact group of rows, found in column order."""
    by_fingerprint: dict[bytes, list[Segment]] = {}
    for segment in candidates:
        rows = segment.positions
        fingerprint = hashlib.sha256(np.ascontiguousarray(rows, dtype=np.intp)).digest()
        same_fingerprint = by_fingerprint.setdefault(fingerprint, [])
        for index, earlier in enumerate(same_fingerprint):
            if earlier.has_positions(rows):
                if ranks[segment.name] < ranks[earlier.name]:
                    same_fingerprint[index] = segment
                break
        else:
            same_fingerprint.append(segment)
    names = set()
    for matches in by_fingerprint.values():
        names.update(segment.name for segment in matches)
    return names


def lead_sentence_of(lead: Lead, error_here: str, error_overall: str, *,
                     models_fit: int | None = None) -> str:
    """The Lead's sentence, in its fixed wording: `wording.lead_sentence` for a Lead
    that passed every check, else `wording.partial_lead_sentence` naming each check it didn't.
    `error_here` and `error_overall` are `lead.error_here` and `lead.error_overall` written in
    the Target's units, such as "41 minutes", which only the caller knows. In a run the Run
    file's `suite.only` narrowed, `models_fit` counts the models it fit, and the sentence says
    its "every model" is every one of those: "among the 3 models fit"."""
    segment = lead.segment
    if models_fit is not None:
        segment = f"{segment}, among the {wording.count_of(models_fit, 'model')} fit"
    if lead.not_passed:
        return wording.partial_lead_sentence(segment, error_here, error_overall,
                                             lead.not_passed)
    return wording.lead_sentence(segment, error_here, error_overall)


def _check_inputs(tables: dict[str, pd.DataFrame], validation: pd.DataFrame,
                  actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                  predictors: list[str], years_of_history: float,
                  later_tables: dict[str, pd.DataFrame] | None) -> None:
    """Refuse what `leads_of` can't read: fewer than two models' tables, Validation rows of
    different lengths, a Predictor the rows lack, or, with enough history to test
    persistence, no later tables, or later tables of other models."""
    if len(tables) < 2:
        refuse(f"Whether every model shares a Segment's gap needs at least two models' Segment "
               f"tables, and {number_text(len(tables))} was given.")
    if not len(validation) == len(actual) == len(predicted) == len(units):
        refuse(f"Leads need one row of the Validation rows' table, one actual value, one "
               f"prediction and one Unit for each Validation row, and these hold "
               f"{number_text(len(validation))} rows, {number_text(len(actual))} actual "
               f"values, {number_text(len(predicted))} predictions and "
               f"{number_text(len(units))} Units.")
    absent = [column for column in predictors if column not in validation.columns]
    if absent:
        refuse(f"Each Predictor must be a column of the Validation rows given, and these "
               f"aren't: {', '.join(absent)}.")
    if years_of_history < YEARS_TO_TEST_PERSISTENCE:
        return
    if later_tables is None:
        refuse(f"With {number_text(years_of_history)} years of history, whether a gap "
               "persisted is tested on the Confirmation part, the latest year: pass each "
               "model's segment_table_of on its rows, over the same Segments, as "
               "later_tables.")
    if set(later_tables) != set(tables):
        refuse(f"The later rows' Segment tables are of {', '.join(later_tables)}, and the "
               f"Validation part's of {', '.join(tables)}: pass the same models' tables.")


def _shared_gaps_of(tables: dict[str, pd.DataFrame], level: float) -> list[str]:
    """The Segments whose gap every model in `tables` shares at confidence `level`, in the
    first table's order."""
    by_segment = [table.set_index("segment") for table in tables.values()]
    shared = []
    for name in by_segment[0].index:
        in_every_model = True
        for table in by_segment:
            if name not in table.index or not _is_measurably_worse(table.loc[name], level):
                in_every_model = False
        if in_every_model:
            shared.append(name)
    return shared


def _is_measurably_worse(row: pd.Series, level: float) -> bool:
    """Whether one model's row of a Segment table shows a measurable gap: ranked, missing more
    than overall, and an adjusted p-value under 1 minus the confidence `level` (a missing one
    is never under it)."""
    return (bool(row["ranked"]) and row["gap"] > 0
            and row["bh_adjusted_p_value"] < significance_level_of(level))


def _gap_closed_by_columns(design: pd.DataFrame, misses: np.ndarray, units: np.ndarray,
                           overall_p90: float, seed: int) -> float:
    """The share of a Segment's gap its Predictors close when they predict its misses (actual
    less predicted, `misses`) on Units they weren't fitted on.

    The Segment's Units are cut into `FOLDS` groups (scikit-learn's GroupKFold), and each
    group's misses are predicted from the others' twice: by their median alone, which is what
    being in the Segment says, and by boosted trees on the Predictors in `design`
    (HistGradientBoostingRegressor, fitted to the absolute miss). The gap left after the median
    is its 90th-percentile miss less `overall_p90`; the share closed is how much of that the
    trees take off. 0 where the median leaves no gap: a gap that is only a shift of the whole
    Segment is no column's."""
    features, is_category = _features_of(design)
    by_median = np.empty(len(misses))
    by_columns = np.empty(len(misses))
    folds = GroupKFold(n_splits=min(FOLDS, len(np.unique(units))))
    for fitted_on, scored_on in folds.split(features, misses, groups=units):
        trees = HistGradientBoostingRegressor(loss="absolute_error",
                                              categorical_features=is_category,
                                              random_state=seed)
        trees.fit(features[fitted_on], misses[fitted_on])
        by_columns[scored_on] = trees.predict(features[scored_on])
        by_median[scored_on] = exact_quantiles(misses[fitted_on], [0.5])[0]
    p90_after_median = p90_miss_of(misses - by_median)
    p90_after_columns = p90_miss_of(misses - by_columns)
    gap_left = p90_after_median - overall_p90
    if gap_left <= 0:
        return 0.0
    return float((p90_after_median - p90_after_columns) / gap_left)


def _features_of(design: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
    """The Predictors in `design` as the boosted trees take them, one float column each, and
    which are categories (None for none): a number or true-or-false column as it is; a date as
    days since 1970; any other column as a code for each value, the `CATEGORY_VALUES` most
    common each their own and the rest one more. Missing values stay missing."""
    columns = []
    is_category = []
    for column in design.columns:
        values = design[column]
        if pd.api.types.is_datetime64_any_dtype(values):
            days = values.to_numpy(dtype="datetime64[s]")
            seconds = days.astype(np.int64).astype(float)
            columns.append(np.where(np.isnat(days), np.nan, seconds / 86_400))
            is_category.append(False)
        elif pd.api.types.is_numeric_dtype(values):
            columns.append(values.to_numpy(dtype=float, na_value=np.nan))
            is_category.append(False)
        else:
            columns.append(_category_codes_of(values))
            is_category.append(True)
    if not any(is_category):
        return np.column_stack(columns), None
    return np.column_stack(columns), np.array(is_category)


def _category_codes_of(values: pd.Series) -> np.ndarray:
    """Each value's code as a float, the `CATEGORY_VALUES` most common values from 0 and the
    rest sharing the code after them; NaN for a missing value."""
    codes, found = pd.factorize(values.to_numpy())
    if len(found) > CATEGORY_VALUES:
        counts = np.bincount(codes[codes >= 0], minlength=len(found))
        rank = np.empty(len(found), dtype=np.int64)
        rank[np.argsort(-counts, kind="stable")] = np.arange(len(found))
        codes = np.where(codes >= 0, np.minimum(rank[codes], CATEGORY_VALUES), -1)
    return np.where(codes >= 0, codes, np.nan)


def _repeated_rows_of(validation: pd.DataFrame, predictors: list[str],
                      actual: np.ndarray) -> np.ndarray:
    """Whether each Validation row repeats an earlier row's Predictors and Target exactly (the
    first of each kept as the original), found by a hash of each row's values (pandas'
    `hash_array`, one column at a time), so no copy of the columns is made."""
    combined = pd.util.hash_array(np.asarray(actual))
    for column in predictors:
        # Each column's hash folded in by a large odd multiplier, wrapping round as uint64.
        combined = (combined * np.uint64(1_000_003)) ^ pd.util.hash_array(
            validation[column].to_numpy())
    return pd.Series(combined).duplicated(keep="first").to_numpy()


def _data_problems_of(rows: np.ndarray, missing: dict[str, np.ndarray],
                      repeated: np.ndarray) -> list[str]:
    """Each problem the data checks find in the Segment of `rows`, as a sentence: a
    Predictor's missing values, or rows that repeat another row, at least `DATA_CHECK_MARGIN`
    more of its Validation rows than of the other Validation rows."""
    problems = []
    for column, is_missing in missing.items():
        here, elsewhere = _shares_of(is_missing, rows)
        if here - elsewhere >= DATA_CHECK_MARGIN:
            problems.append(f"{column} is missing in {number_text(round(100 * here))}% of "
                            "the Validation rows here, against "
                            f"{number_text(round(100 * elsewhere))}% elsewhere.")
    here, elsewhere = _shares_of(repeated, rows)
    if here - elsewhere >= DATA_CHECK_MARGIN:
        problems.append(f"{number_text(round(100 * here))}% of the Validation rows here "
                        "repeat an earlier row's Predictors and Target exactly, against "
                        f"{number_text(round(100 * elsewhere))}% elsewhere.")
    return problems


def _shares_of(is_marked: np.ndarray, rows: np.ndarray) -> tuple[float, float]:
    """The share of `rows` marked in `is_marked`, and the share of the other rows."""
    marked_here = int(is_marked[rows].sum())
    other_rows = len(is_marked) - len(rows)
    if other_rows == 0:
        return marked_here / len(rows), 0.0
    return marked_here / len(rows), (int(is_marked.sum()) - marked_here) / other_rows


def _has_persisted(name: str, later_tables: dict[str, pd.DataFrame], level: float) -> bool:
    """Whether the gap of the Segment `name` shows again in every model's Segment table on the
    Confirmation part, by the same rule, at confidence `level`, as on the Validation part
    (`_is_measurably_worse`). Its Benjamini-Hochberg adjustment is across the Segments ranked
    there."""
    for model, table in later_tables.items():
        later = table.set_index("segment")
        if name not in later.index:
            refuse(f"{name} could be a Lead, and {model}'s Segment table on the Confirmation "
                   f"part doesn't hold it: score each Segment there, re-formed on its rows.")
        if not _is_measurably_worse(later.loc[name], level):
            return False
    return True
