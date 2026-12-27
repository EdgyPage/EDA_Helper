"""What the parts of explore's Report share: the step names they read, the type words, the
view of a Target (the Target, or each class against the rest), and the helpers that fold a
calculation's tables, say how many times the Confirmation part was opened, and read what a
claim can state.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from . import clean_dataset, page, report
from .report_figures import artifact_table_html
from .report_results import OPENINGS_ID
from .artifacts import packet_path_of
from .paths import PACKET_FOLDER
from .records import ArtifactData, StepInputs
from .report_claims import Pointer, is_stateable
from .segments import ranking_measures_of
from .text import number_text
from .wording import count_of


# explore's steps, by their functions' names, whose results several parts read.
DISTRIBUTIONS = "distributions"
TESTED = "predictors_against_targets"
MODELS = "models"
# The step that checks on the Confirmation part, named for the part it reads.
CONFIRMATION = clean_dataset.CONFIRMATION
RUN_PLAN_STEP = "run_plan_proposal"
# The Target types (as prepare names them) whose models are chosen for each class against
# the rest, and those read as a yes/no.
CLASS_TYPES = ("categorical", "ordinal")
YES_NO_TYPES = ("boolean",)
# Each column type as a sentence names it.
TYPE_WORDS = {"numeric": "a number", "integer": "a whole number", "boolean": "a yes/no",
              "categorical": "a category", "ordinal": "an ordered category",
              "date": "a date", "timestamp": "a date and time"}
# The Report warns of narrow intervals where, on average, at least this many Target rows share
# one row of a linked dataset.
MANY_SHARING = 2
# The model no view compares: the 90th-percentile quantile regression aims above the middle
# on purpose (`steps_explore`).
NOT_COMPARED_ROWS = ("quantile_p90",)
# The parts of the Split a graph's rows were scored on, as `charts_findings`' graphs name them.
VALIDATION_PART, CONFIRMATION_PART = "Validation", "Confirmation"
# A ranking measure's words, where a sentence doesn't write it as its column's name.
MEASURE_WORDS = {"auc": "AUC"}


@dataclass(frozen=True, kw_only=True)
class _View:
    """What one best model is chosen for: the whole Target (`label` empty) or one class of it
    against the rest (`label` the class); `whose` names it in a sentence ("priority = High");
    `yes_no` says its models give chances of a yes."""

    label: str
    whose: str
    yes_no: bool

    @property
    def leading_measure(self) -> str:
        """The measure the view's leaderboard ranks by first."""
        return ranking_measures_of(self.yes_no)[0]


def _measure_words(measure: str) -> str:
    """A ranking measure as a sentence names it: "median error", "AUC"."""
    return MEASURE_WORDS.get(measure, measure.replace("_", " "))


def _openings_count_of(links: report.ReportLinks, target: str) -> int | None:
    """How many times the run opened the Confirmation part for `target`, from the runner's
    record; None where the record isn't given."""
    openings = links.artifacts.get(OPENINGS_ID)
    if openings is None:
        return None
    return int((openings.data["piece"].astype(str) == target).sum())


def _openings_sentence(count: int, target: str) -> str:
    """How many times the Confirmation part was opened for `target`, and, past once, why a
    later opening's score may not be a fair check."""
    if count == 0:
        return f"The Confirmation part wasn't opened for {target}."
    if count == 1:
        return (f"The Confirmation part was opened once for {target}, after every choice was "
                "made on the Validation part.")
    return (f"The Confirmation part was opened {count_of(count, 'time')} for {target}, not "
            "the once it is meant for: a later opening's score may follow choices made after "
            "seeing the first, so it may not be a fair check.")


def _artifacts_from(inputs: StepInputs, step: str, prefix: str) -> list[ArtifactData]:
    """The Artifacts of `step` whose id is `prefix`, or `prefix` then "-" and more, in the
    order the step made them."""
    return [artifact for artifact in inputs.earlier[step].artifacts
            if artifact.id == prefix or artifact.id.startswith(f"{prefix}-")]


def _partners_of(profile: dict[str, object]) -> list[str]:
    """The column each offered column's transform pairs it with, the one before or after."""
    offered = [profile["target"], *profile["predictors"]]
    return [profile["transforms"][name] for name in offered if name in profile["transforms"]]


# --- Shared parts -----------------------------------------------------------------------------


HOW_COMPUTED = "How this was computed"


def how_computed(tables: list[ArtifactData]) -> str:
    """The calculation's tables in order under a collapsed "How this was computed"."""
    body = "".join(artifact_table_html(table) for table in tables)
    return page.collapsed(HOW_COMPUTED, body)


def _is_shared_by_many(link: dict[str, object]) -> bool:
    """Whether many Target rows read each row of a linked dataset, given what the run's record
    says of the `link`."""
    return link["rows_that_read"] >= MANY_SHARING * link["distinct_rows_read"] > 0


def _escaped_with_code(text: str) -> str:
    """`text` escaped, each name it holds in backticks set as code."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", page.escaped_text(text))


def _with_columns_as_code(text: str, columns: list[str]) -> str:
    """`text` escaped, each of `columns` named in it set as code, the longest name first."""
    shown = page.escaped_text(text)
    for column in sorted(columns, key=len, reverse=True):
        name = page.escaped_text(column)
        # A name can hold a backslash, which a replacement holding the name would read as code.
        shown = re.sub(rf"(?<![\w>]){re.escape(name)}(?![\w<])", r"<code>\g<0></code>", shown)
    return shown


def _number_of(value: object) -> str:
    """A number from a table as the page writes it (`text.number_text`)."""
    return number_text(float(value))


# --- What a claim states ----------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _StatedEstimate:
    """An estimate a claim can state: its `number` with its `interval` (low, high)."""

    number: float
    interval: tuple[float, float]


def _stated_estimate_of(number: object, low: object, high: object) -> _StatedEstimate | None:
    """`number` with its interval (`low`, `high`) as a claim states it; None where one is
    missing, or `report_claims.is_stateable` refuses them, so no claim can state it."""
    if any(value is None for value in (number, low, high)):
        return None
    stated = _StatedEstimate(number=float(number), interval=(float(low), float(high)))
    return stated if is_stateable(stated.number, stated.interval) else None


def _row_estimate_of(row: Mapping[str, object], measure: str) -> _StatedEstimate | None:
    """A table row's `measure` with its interval, from its `<measure>_low` and
    `<measure>_high` columns (`_stated_estimate_of`); None where the row has no such
    columns."""
    names = (measure, f"{measure}_low", f"{measure}_high")
    if not all(name in row for name in names):
        return None
    return _stated_estimate_of(*(row[name] for name in names))


def _packet_pointer(artifact: ArtifactData, row: str) -> Pointer:
    """Where a claim's detail is: the row `row` of `artifact`'s data file in the Data
    packet."""
    return Pointer(file=packet_path_of(artifact, PACKET_FOLDER)[-1], row=row)
