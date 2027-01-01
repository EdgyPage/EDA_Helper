"""The Run plan: the list of what a run will make, by Target, Grouping column and Period,
with each column role's checks (Refuse and Warn), written as a Proposal that the rest of the
run waits on.

`run_plan_result` is the first step of explore, effects and periods. It returns the Run plan
as one Proposal, `run-plan`, and its Artifacts: `table:run-plan`, one row per section of the
Report, and, once a Clean dataset is named, `table:run-plan-groups`, each group of each
Grouping column with its rows and Units, and `table:run-plan-estimate`, the time estimate.
An explore plan whose leakage audit finds a Predictor adds `table:run-plan-leakage`, each
finding, which its leave-out Proposals cite. One with a search adds the Search plan,
`table:run-plan-search`, and, with a Grouping column, `table:run-plan-category-searches`, what
a search for each of its categories would cost.

**The sections** follow the Report's own contents: each Target, then that Target by each
Grouping column, by each Period column, and by each Grouping column within each Period column.
A Workflow plans the kinds of section `MAKES` names for it. Explore's Segments read each
named Period set column's levels separately, so its plan lists sections for those columns.
Each row says what the section makes, and its counts: the rows and Units it reads, its groups,
how many groups meet the floors, how many Predictor and Target pairs the test grid tests, and
how many times each model is fitted. The Target's rows take one fit, and a Grouping column's
groups add one per group meeting the floors. Explore scores each Period level with the
existing fits, so Period rows count zero new fits. The floors are
100 rows and 5 Units in the Validation part, where models are ranked. With no Clean dataset
named yet, the plan shows its sections from the Run file alone, every count empty: the column
names a person tagged in the Dashboard (the Run file's `columns.kinds`) are all it knows of the
columns.

**The time estimate.** The plan takes each step's rough count of operations at the run's
sizes, as the runner will count them (`run_summary.step_operations_of`), and its share of the
work. Where the Workflow has finished runs in the Study, the plan reads the Run summaries of
the last 3 (`run_summary.earlier_rates`) for each step's seconds per operation in them. It
turns each step's operations into seconds three times: at the median of those rates, at the
lowest and at the highest. A missing rate prevents a total. The Proposal says
"about 25 minutes (15 to 40)" (`run_summary.estimate_text`), and where the time at the
highest rates is more than 3 times the time at the lowest, that it can't estimate yet, with the
shares. With no finished run, it reads the rates the Toolbox ships instead
(`run_summary.shipped_rates`, the Runtime profile's lowest, median and highest on the
reference machine) and says so: "about 3 hours on the reference machine (1 to 6 hours)",
for the steps they cover, naming those they don't. The 3-times rule is not applied to the
shipped rates, so their range, the spread of the profile's runs, is stated however wide. A
step whose count reads a size known only once it runs is left out. An explore
plan's estimate names, as the models step's projected work, the interaction fits for the
`suite.interaction_models` best compared models, which the plan reads; they are outside the
counted shares and seconds.

**The checks.** Refuse, so the plan can't be accepted until the Run file changes: a Grouping
column that is an identifier (a different value on nearly every row, or typed one in prepare)
or the Unit key; a Grouping column that is a Target, or that is made from the same Raw data
column as a Target; a Period column that is neither a date nor a column of a Period set (a
Derived set a periods run wrote); a column the named Clean datasets don't hold. Warn, so the
Decision needs a reason: a number column used as a Grouping column; one with more than 50
levels; groups below the floors; one level holding over 95% of the rows.

**The links.** Where an explore run's Target is in a dataset that lacks some of its Predictors,
the plan says which dataset each is read from, by which key and known before which date
(`links.linked_reads_of`, as the next step reads them). It refuses a link that can't be read,
and warns of a dataset left out for having no times, and of one with a later date than the one
its rows are read as known at.

**The leakage audit** (`leakage.py`), on the Predictors that give their Target away. An effects
plan refuses a date Predictor later than the Run file's `effects.outcome_time_column` on any
Training row of a dataset holding both, and a Predictor measured by a child of the Target's
Node in a Causal graph the Run file names. An explore plan fits each Predictor alone on the
Training part, scored on the Validation part, in the first dataset holding its Target, and
searches each Target's offered Predictors for a Markov blanket on Training and measures its
members on Validation. It proposes leaving out each column too good to be true, each possible
child suggested by the blanket and each identifier that predicts. There is one Proposal per
Target and column (`leave_out:<Target>:<column>`). A column too good to be true or a possible
child gets a warning, so its Decision needs a reason.
The Predictors read from other datasets are measured too, as the next step reads them onto the
Target's rows, on at most 100,000 of those rows.

**When each Predictor was known.** An explore or effects plan lists every Predictor of each
Target by what is known of its time (`table:run-plan-known-times`): read before the cutoff by a
link, fixed, known by what the Run file's `columns.known_times` names, or not known. A named
date later than the outcome's on any Training row is refused. So is a date Predictor whose own
dates are, but for one that an explore run's Run file doesn't name, which is warned of.
`table:run-plan-leakage-checks` says which of the leakage checks ran for each Target, and why
the others didn't.

**`suite.only: "best"`.** An explore run whose Run file's `suite.only` is "best" fits, for
each Target, the best of each family of models in the top `suite.leaderboard` slots (that
run's own) of each of its leaderboards in the latest finished explore run in the Study
(`best_of_latest_run`, which the models step reads too). The plan says which run and which
models. It refuses where the Study has no finished explore run, or
where that run read other Targets, or other Predictors of a Target, naming each difference.

**Each fit's memory.** Where the plan is handed the Run file's `suite`, it works out each
model's stated memory at the run's sizes with `suite.settings` filled in
(`costs.model_cost_of`), for every model the run may fit, and warns of each past 600 MB or 1 GB,
naming the setting to lower (`memory_warnings_of`). It never refuses for it, and the run never
lowers a setting itself.

**Shared by the steps.** `add_result` gathers the `StepResult`s of the steps that follow the
plan, in every Workflow it starts; `artifacts.artifact_of` reads an earlier step's Artifact.

**The Decision.** `check_run_plan_decision` is the rule a Decision on the plan meets: never an
accept while the plan refuses a column's role, `accept_all`'s included; never one made in bulk,
nor one without a reason, while it warns. `warning_ledger_entries` records each warning and the
Decision's reason for the Test ledger. No later step runs before the plan has its Decision: the
runner holds that gate.
"""

from __future__ import annotations

import csv
import dataclasses
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import suppress
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network, features, graph_data, moves, search
from .artifacts import (CHECK_METHOD, artifact_id_of, artifact_of, json_number_of,
                        packet_files_of)
from .augmentation import OVERSAMPLING, RARE_CLASS_SHARE
from .branch import (FEWEST_RARER_OUTCOMES, FEWEST_TRAINING_ROWS,
                     category_rows_and_support_of)
from .cache import DATE_TYPES, MEASURE_TYPES, is_column_folder, read_column_index
from .clean_dataset import (
    LEFT_OUT_COLUMN,
    PART_COLUMN,
    SPLIT_COLUMNS,
    TRAINING,
    VALIDATION,
    eligible_part_rows,
    open_clean_dataset,
    read_clean_origin,
    read_split_units,
)
from .column_types import MANY_LEVELS, NEARLY_UNIQUE_SHARE, UNIT_KEY_PREFIX, is_identifier
from .graph import (AT_THE_TARGET, MAY_BE_CHANGED, OPENS_A_ROUTE, CausalGraph, GraphColumn,
                    UsableColumns, adjustment_set, columns_of, is_searched, read_causal_graph,
                    ruled_out_by, usable_columns_of)
from .graphical_models import BLANKET_RESAMPLE_SEED, MarkovBlanket, markov_blanket_of
from .group_features import ROLLING_WINDOW_DAYS
from .intervals import confidence_of, detectable_difference_of, level_text, normal_reach_of
from .intervals import resamples_of
from .leakage import (POSSIBLE_CHILD, TOO_GOOD, YES_NO_TYPE, Finding, after_outcome_findings,
                      child_of_target_findings, one_column_findings, possible_child_findings,
                      rows_known_before)
from .links import (SUMMARY_LISTS, Home, Link, LinkableDataset, LinkedRead, LinkedReads,
                    Summary, cutoff_bounds_of, has_summaries, home_of, lacking_by_home,
                    linked_reads_of, matches_of, no_predictor_left_text, rows_at,
                    summary_lists_of)
from .run_log.lineage import GOING_AHEAD, raw_columns_of, read_lineage, standing_ids_under
from .paths import PACKET_FOLDER, RUN_FILE, RUN_PREFIX, dataset_name_of
from .records import ArtifactData, Decision, LedgerEntry, LineageEntry, Proposal, StepInputs
from .records import StepResult
from .reduction import NEIGHBOUR_COLUMNS_AS_IS
from .report_history import report_metrics
from .wording import DETECTABLE_POWER, count_of, joined_as_list
from .refusals import Refused, refuse
from .rules import RULES, sentence_of
from .costs import StatedCost, method_cost_of, model_cost_of, settings_to_lower
from .halving import (RUNG_TRAINING_ROWS, round_charges, round_fits_of,
                      search_candidates_of)
from .interactions import DEFAULT_INTERACTIONS, EXPANDED_INTERACTIONS
from .run_file import (LATER_KEYS, OUT, RUN_PLAN_ID, SETTINGS, SHRINK_CYCLES, fits_models,
                       is_time_to_event, models_fitted_by, read_run_file, target_name)
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .run_summary import (CANT_ESTIMATE, ESTIMATE_SECONDS, MODELS_STEP, MOST_RATE_SPREAD,
                          RATES_FROM, REFERENCE_MACHINE, STUDY_RUNS, EarlierRun,
                          component_estimate,
                          dataset_dimensions_of, dataset_sizes_of, earlier_rates,
                          estimate_has_range, estimate_text, gathered_sizes,
                          is_from_shipped_rates, projected_work_of,
                          shipped_rates, sizes_of, step_operations_of)
from .segments import FLOOR_ROWS, FLOOR_UNITS, leaderboard_slots_of
from .split import unit_codes_for
from .steps_prepare import (DUPLICATES_ID, SPLIT_PROPOSAL_ID, WAS_MISSING, WAS_MISSING_SHARE,
                            _changes_made_of, _is_going_ahead)
from .suite_models import (CHANCE_TYPES, EXPLANATORY_ROWS, MODELS, MOST_LEVELS, NUMBER_TYPES,
                           TARGET_TYPES, model_row)
from .suite_transforms import numbers_of
from .text import duration_text, number_text, percent_text
from .units import REACHED_THE_END, SECONDS

# The Run plan's rule data, from the shared rule data (`rules.py`), which the Dashboard's Run
# plan panel reads too: the Workflows that make a Run plan, what each kind of section makes,
# the table's counts, and the sentences of the checks the Run file alone allows.
RUN_PLAN_RULES = RULES["run_plan"]
# The Workflows that start with a Run plan; prepare has none.
WORKFLOWS = tuple(RUN_PLAN_RULES["workflows"])
STEP = "run_plan_proposal"
# The two answers of `suite.routing` that name no column.
ROUTING_AUTO = "auto"
ROUTING_OFF = "off"
PLAN_ARTIFACT_ID = "table:run-plan"
FEATURE_COUNTS_ID = "table:run-plan-features"
GROUPS_ARTIFACT_ID = "table:run-plan-groups"
ESTIMATE_ARTIFACT_ID = "table:run-plan-estimate"
SEARCH_PLAN_ID = "table:run-plan-search"
CATEGORY_SEARCHES_ID = "table:run-plan-category-searches"
# The leakage audit's findings, which each leave-out Proposal cites.
LEAKAGE_ARTIFACT_ID = "table:run-plan-leakage"
KNOWN_TIMES_ID = "table:run-plan-known-times"
LEAKAGE_CHECKS_ID = "table:run-plan-leakage-checks"
# The leakage checks the plan says ran, or didn't, for each Target.
SCORE_CHECK = "one-column score"
CHILD_CHECK = "search for a possible child of the Target"
DATE_CHECK = "search for a named date or date Predictor later than the outcome"
DRAWN_CHECK = "search for a child of the Target in a drawn Causal graph"
# What the plan lists of a Predictor's time.
NOT_KNOWN = "not known"
NOT_SHOWN = "not shown to be before the outcome"
KNOWN_BEFORE = "known before the outcome"
SAID_BEFORE = "said to be known before the outcome"
KNOWN_LATER = "later than the outcome"
READ_BEFORE = "read before the cutoff by a link"
FIXED = "marked as fixed"
NO_TIME_TEXT = ("Nothing says when it was recorded. If you know, say so in "
                "columns.known_times.")
# The most of a Target's rows that the leakage checks read linked Predictors onto.
LINKED_CHECK_ROWS = 100_000
LINKED_CHECK_SEED = 36
SEARCH_OFF = "off"
# How many times the minutes asked for the search's planned work may take, or they it, before
# the Search plan says that the two are far apart.
FAR_FROM_BUDGET = 2
# How the Search plan's caption opens a sentence on a time, and where it sends its reader.
MEASURED_SPEED_TEXT = ("At the speed measured in this Workflow's latest finished run in the "
                       "Study,")
SEARCH_BUDGET_ENTRY_TEXT = ("The Statistics guide's \"The search budget\" entry says how the "
                            "budget is read and what happens past it.")
# The Search plan's row for successive halving over the models, after the stages.
MODELS_STAGE = "models"
# Elastic net's Predictor list, which only a number Target has.
ELASTIC_NET_LIST = "elastic_net"
# The four Predictor screens the search runs once for each Target: the stated cost of each, by
# the name its list has at the predictors stage.
SCREEN_METHODS = {"grid": "grid_screen", "mutual_information": "mutual_information_screen",
                  "relief": "relief_screen", "stability": "stability_screen"}
# The finished runs of the same Workflow the time estimate reads: the last to start.
EARLIER_RUNS = 3
# The part where a group meets the Segment floors (`segments.FLOOR_ROWS` and `FLOOR_UNITS`)
# to get models of its own: the Validation part, where models are ranked.
FLOOR_PART = VALIDATION
# The part the leakage audit fits on, beside FLOOR_PART, where it scores.
TRAINING_PART = TRAINING
# The start of each leakage Proposal's id, `leave_out:revenue:revenue_echo`, and the Workflows
# whose plan proposes leaving a Predictor out, or refuses one, for giving its Target away.
LEAVE_OUT_PREFIX = "leave_out:"
LEAVE_OUT_WORKFLOWS = ("explore",)
BLANKET_TABLE = "table:markov-blanket"
BLANKET_SOURCE = "record:markov-blanket-source"
LEAKAGE_REFUSAL_WORKFLOWS = ("effects",)
# Past this share of the rows, one level leaves every other group small beside it.
LARGEST_LEVEL_SHARE = 0.95
# The kind of Derived set a periods run writes, its name's first word: `periods-weekly-2`.
PERIOD_SET_KIND = "periods"
# The most groups a floors warning names one by one.
GROUPS_NAMED = 5
# The Decisions that would let the run go ahead with the plan as it is.
# The plan table's counts, empty in a plan from the Run file alone.
COUNTS = tuple(RUN_PLAN_RULES["counts"])
# The plan table's detectable differences of a Target's section, in its units: the shift in
# its mean from a fixed value its rows would find 80% of the time, over every Validation row
# and on the fewest any Grouping column's group holds, read from Training's spread with each
# row counted as independent; empty for any other section, or a Target whose mean isn't
# measured.
DETECTABLE_COLUMNS = ("detectable_difference", "smallest_segment_detectable_difference")
# The Target types whose spread the detectable difference is read from: numbers and yes/no.
SPREAD_TYPES = (*MEASURE_TYPES, "boolean")
# The Predictor types that a default feature gives each level's share of the Training rows.
FREQUENCY_TYPES = ("categorical", "ordinal", "boolean")
# What each kind of section makes, by Workflow; a Workflow plans no other kind of section.
MAKES: dict[str, dict[str, str]] = RUN_PLAN_RULES["makes"]
# When each of `graph.ruled_out_by`'s rules keeps an effects run from estimating an exposure
# within a column's Segments, in the words that open the Run plan's sentence on it.
RULED_OUT_WHEN = {
    MAY_BE_CHANGED: "Where an exposure may change a column",
    AT_THE_TARGET: "Where a column is at the Target's own Node, and so may move with the "
                   "Target",
    OPENS_A_ROUTE: "Where comparing only Units with the same value of a column could link an "
                   "exposure and the Target through other Nodes"}
PERIOD_FITS_CAPTION = (" The per-group fit counts apply to Grouping columns. A Period row "
                       "scores the existing fits and counts zero new fits.")
# The Workflows whose test grid tests each Predictor against each Target, and those that fit
# models.
TEST_GRID_WORKFLOWS = ("explore",)
MODEL_WORKFLOWS = ("explore", "effects")
# The Workflows whose Run file's suite.only may be "best", and the word that asks for it.
BEST_WORKFLOWS = ("explore",)
BEST = "best"
# The model every other model's skill is measured against, which every run fits, so "best"
# never names it (the models step and the Report read it from here).
BASELINE_ROW = "baseline"
# A fitted model's name: its row's, then its list of Predictors' in brackets, "ols (full)".
FITTED_MODEL_NAME = re.compile(r"^(?P<row>.*) \((?P<set>[^()]*)\)$")
# The start of each leaderboard's Artifact id, `table:leaderboard-revenue`, or one for each
# class, `table:leaderboard-priority-High`, its file in a Data packet's `table` folder.
LEADERBOARD_PREFIX = "table:leaderboard"
# The Target types a periods run fits the always-run models of, once, only to find Leads among a
# Grouping column's groups: a number, or a yes or no.
LEADS_MODEL_TYPES = (*MEASURE_TYPES, "boolean")
# The memory past which a fit's stated memory is warned of, largest first, each with its words:
# the 1 GB the Toolbox is built to stay within, and 600 MB, past which a fit leaves little of it
# for the rest of the run.
MEMORY_WARNINGS = ((2**30, "1 GB, the memory the Toolbox is built to stay within"),
                   (600 * 2**20, "600 MB, well over half the memory the Toolbox is built to "
                                 "stay within"))
MEBIBYTE = 2**20
# The Workflows that fit the suite's models, whose plan warns of each fit's memory.
SUITE_WORKFLOWS = ("explore",)


@dataclass(frozen=True, kw_only=True)
class _Roles:
    """The column roles and inputs a Run file names, as the plan reads them: each Target with
    the Predictors offered for it, in order, the columns of each time-to-event Target by its
    name (`run_file.target_name`), and the tagged kind of each column."""

    predictors: dict[str, list[str]]
    time_to_event: dict[str, list[str]]
    grouping_columns: list[str]
    period_columns: list[str]
    clean_datasets: list[str]
    derived_sets: list[str]
    kinds: dict[str, str]


@dataclass(frozen=True, kw_only=True)
class _Section:
    """One section of the Report: a Target, alone or by a Grouping column, a Period column, or
    both."""

    target: str
    grouping_column: str | None = None
    period_column: str | None = None


@dataclass(frozen=True, kw_only=True)
class _SegmentExposure:
    """One exposure an effects run can estimate under the Causal graph `graph` (its version),
    and the rule by which that graph rules out estimating it within the Segments of `column`, a
    Grouping or Period column ("" for none), or that the search found the graph
    (`is_searched`), so nothing is estimated within any Segment."""

    graph: str
    exposure: str
    column: str
    ruled_out_by: str
    is_searched: bool


@dataclass(frozen=True, kw_only=True)
class _Dataset:
    """One Clean dataset with mapped columns and any Derived sets named in the Run file.

    Records each column's type and source, which columns come from Period sets, and the
    Lineage and Unit keys from Prepare. Unit codes use -1 for missing values. With no Unit
    key the codes are None. The part masks identify the Training and Validation rows that
    models can be fitted and scored on: those the Split didn't leave out. `sampled`
    holds the row positions its columns, codes and masks were taken at, None for every row.
    """

    name: str
    folder: Path
    prepare: dict[str, object]
    rows: int
    columns: dict[str, pd.Series]
    types: dict[str, str]
    column_sources: dict[str, str]
    period_set_columns: set[str]
    unit_keys: list[str]
    lineage: list[LineageEntry]
    unit_codes: np.ndarray | None
    unit_count: int
    in_training: np.ndarray
    in_validation: np.ndarray
    sampled: np.ndarray | None = None


@dataclass(frozen=True, kw_only=True)
class _CheckRun:
    """Whether one leakage check, `check`, ran for `target`, and why, in words."""

    target: str
    check: str
    ran: bool
    why: str


@dataclass(frozen=True, kw_only=True)
class _KnownTime:
    """What is `known` of the time of one Target's Predictor, `why`, both in words, and the
    `refusal` of the Predictor for it, None for none."""

    known: str
    why: str
    refusal: str | None = None


@dataclass(frozen=True, kw_only=True)
class _KnownTimes:
    """What the plan says of when each Predictor was known, `by_predictor`, by Target and
    Predictor; whether a date was compared for each Target, as `checks`; and what it refuses
    and warns of."""

    by_predictor: dict[tuple[str, str], _KnownTime]
    checks: list[_CheckRun]
    refusals: list[str]
    warnings: list[str]

    @property
    def has_later(self) -> bool:
        """Whether a date shows any Predictor to be later than the outcome."""
        return any(time.known == KNOWN_LATER for time in self.by_predictor.values())


@dataclass(frozen=True, kw_only=True)
class _Leakage:
    """What the leakage audit gives a plan: `times`, when each Predictor was known, None for a
    Workflow that fits no model; which `checks` ran for each Target, and whether any `found` a
    Predictor; the plan's `refusals` and `warnings`; and `proposed`, the leave-out Proposals
    with their Artifacts."""

    times: _KnownTimes | None = None
    checks: list[_CheckRun] = dataclasses.field(default_factory=list)
    found: bool = False
    refusals: list[str] = dataclasses.field(default_factory=list)
    warnings: list[str] = dataclasses.field(default_factory=list)
    proposed: StepResult = dataclasses.field(default_factory=StepResult)


@dataclass(frozen=True, kw_only=True)
class _PlannedLinks:
    """What the plan says of the Predictors read from other datasets by their links.

    - `roles`: the Run file's, less each Predictor whose dataset is left out;
    - `homes`: the dataset that gives each Target its rows, by Target, for those that some
      dataset holds;
    - `sources`: the dataset each Predictor is read from, by its name, where that isn't its
      Target's own;
    - `reads`: how the Predictors each dataset lacks are read onto its rows, by its name;
    - `columns_by_target`: the Predictors read from other datasets for each Target;
    - `sentences`: which Predictors come from where, and which no leakage check measured;
    - `refusals`, `warnings`: why the links can't be read, or what to check first.
    """

    roles: _Roles
    homes: dict[str, str]
    sources: dict[str, str]
    reads: dict[str, LinkedReads]
    columns_by_target: dict[str, list[str]]
    sentences: list[str]
    refusals: list[str]
    warnings: list[str]

    @property
    def change(self) -> dict[str, object]:
        """What the links add to the plan's Decision: a changed one is asked again."""
        return {"linked_predictors": self.sources} if self.sources else {}


@dataclass(frozen=True, kw_only=True)
class GraphLimit:
    """What the Causal graphs a Run file names, `graphs`, let the Target `target` read: which of
    the Predictors `offered` for it, by the names offered, and which columns of its own dataset
    that were `not_offered`, which a feature or a Segment could be made from. `warnings` are of
    what the graphs don't say of the columns the run reads: the Predictors offered, and those
    the Run file or prepare's Split names for another role."""

    graphs: list[CausalGraph]
    target: GraphColumn
    offered: UsableColumns
    not_offered: UsableColumns
    warnings: list[str]

    @property
    def left_out(self) -> dict[str, str]:
        """Why each column the Target may not read is left out, by its name."""
        return self.offered.left_out | self.not_offered.left_out


@dataclass(frozen=True, kw_only=True)
class _UnreadColumns:
    """What the plan says of the columns the Run file names and no model reads: its `sentences`,
    `refusals` and `warnings`; and by Target, the Predictors offered that the Causal graph
    leaves out (`left_out_by_graph`), and every column it bars, offered or not, which no
    feature or Segment is made from (`barred_by_graph`)."""

    sentences: list[str] = dataclasses.field(default_factory=list)
    refusals: list[str] = dataclasses.field(default_factory=list)
    warnings: list[str] = dataclasses.field(default_factory=list)
    left_out_by_graph: dict[str, list[str]] = dataclasses.field(default_factory=dict)
    barred_by_graph: dict[str, set[str]] = dataclasses.field(default_factory=dict)

    @property
    def change(self) -> dict[str, object]:
        """What the graph adds to the plan's Decision: a changed one is asked again."""
        if not self.left_out_by_graph:
            return {}
        return {"left_out_by_graph": self.left_out_by_graph}


@dataclass(frozen=True, kw_only=True)
class _Groups:
    """Each group of a column, or of two crossed: its name, and the rows and Units it holds
    among the rows counted, in all and in the Validation part. The Units are None when the
    dataset has no Unit key."""

    names: list[str]
    rows: np.ndarray
    units: np.ndarray | None
    validation_rows: np.ndarray
    validation_units: np.ndarray | None


def run_plan_result(inputs: StepInputs, workflow: str) -> StepResult:
    """The Run plan of a run of `workflow` ("explore", "effects" or "periods"): its Proposal,
    with its checks and counts, and its Artifacts. The one function the first step of each of
    those Workflows calls.

    It reads the Run file's objective, inputs and columns. Once the Run file names a Clean
    dataset, it opens each one, and each Derived set named, from the Study's folder, mapped
    and never read whole, and counts from them; before then, the plan has no counts."""
    if workflow not in WORKFLOWS:
        refuse(f'The {workflow} Workflow has no Run plan: only "explore", "effects" and '
               '"periods" runs make one, before the rest of the run.')
    roles = _roles_of(inputs.run_file)
    if not roles.clean_datasets:
        return _plan_from_the_run_file(roles, workflow)
    if inputs.study_folder is None:
        refuse("The Run plan counts from the Clean datasets the Run file names, which are in "
               "the Study's folder, and no folder was given. Run the Workflow from its Run, "
               "which knows its Study.")
    if workflow != "explore":
        return _plan_with_estimates(inputs, workflow, roles, _UnreadColumns())
    run_file, limits = without_columns_the_graph_bars(inputs.run_file, inputs.study_folder)
    unread = _unread_by_graph(inputs.run_file, limits)
    run_file, marks = without_repeated_marks(run_file, inputs.study_folder)
    unread.warnings.extend(_repeated_mark_warnings(marks))
    if not fits_models(run_file):
        return _eda_plan(_roles_of(run_file), run_file, inputs.study_folder, unread)
    unread.refusals.extend(_routing_refusals(run_file, inputs.study_folder, limits))
    return _plan_with_estimates(dataclasses.replace(inputs, run_file=run_file), workflow,
                                _roles_of(run_file), unread)


# --- The column whose categories each get a search --------------------------------------------


def routing_column_of(run_file: dict[str, object]) -> str | None:
    """The column whose categories `run_file` asks a search for each of (`suite.routing`); None
    for "auto", which acts as "off" for now, and for "off"."""
    routing = str(run_file.get("suite", {}).get("routing", ROUTING_AUTO))
    return None if routing in (ROUTING_AUTO, ROUTING_OFF) else routing


def routing_refusal_of(column: str, *, target: str, target_columns: list[str], dataset: str,
                       study_folder: Path, unit_key: str | None, left_out: Mapping[str, str]
                       ) -> str | None:
    """Why `target`, read from the `target_columns` of the Clean dataset `dataset`, can't have a
    search for each category of `column`; None where it can. `left_out` gives why the Causal
    graphs leave out each column they do."""
    kind = column_types_of(read_column_index(study_folder / dataset)).get(column)
    if kind is None:
        why = f"which isn't a column of {dataset}, the Clean dataset {target} is read from"
    elif column in target_columns:
        why = f"which {target} itself is read from"
    elif column == unit_key:
        why = "the Unit key, which names rows and not a kind of them"
    elif column in SPLIT_COLUMNS:
        why = "which says how the Split was drawn"
    elif column in left_out:
        why = f"which the Causal graph leaves out for {target}. {left_out[column]}"
    elif kind not in FREQUENCY_TYPES:
        why = f"a column of type {kind}, which has no categories"
    else:
        return None
    return (f"The Run file's suite.routing names {column}, {why.removesuffix('.')}. Name a "
            f'category column of {dataset}, such as a site, or use "off".')


def _routing_refusals(run_file: dict[str, object], study_folder: Path,
                      limits: dict[str, GraphLimit]) -> list[str]:
    """Why each Target of `run_file` can't have the searches that its `suite.routing` asks for,
    where it can't. `limits` are what the Causal graphs let each read."""
    column = routing_column_of(run_file)
    if column is None:
        return []
    types_by_dataset = {name: column_types_of(read_column_index(study_folder / name))
                        for name in run_file["inputs"]["clean_datasets"]}
    refusals = []
    for entry in run_file["objective"]["targets"]:
        target_columns = [entry["target"]]
        if is_time_to_event(entry["target"]):
            target_columns = list(entry["target"].values())
        home = home_of(types_by_dataset, target_columns, entry["predictors"])
        if home is None:
            continue
        target = target_name(entry["target"])
        prepare = read_run_file(study_folder / home.dataset / RUN_FILE)
        refusal = routing_refusal_of(
            column, target=target, target_columns=target_columns, dataset=home.dataset,
            study_folder=study_folder,
            unit_key=unit_key_of(prepare, types_by_dataset[home.dataset]),
            left_out=limits[target].left_out if target in limits else {})
        if refusal is not None:
            refusals.append(refusal)
    return refusals


# --- The columns a Causal graph leaves out ----------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _DatasetColumns:
    """The columns of one Clean dataset and its named Derived sets, by their `types`, and those
    each made one was `made_from`, by its name."""

    types: dict[str, str]
    made_from: dict[str, list[str]]


def without_columns_the_graph_bars(run_file: dict[str, object], study_folder: Path
                                   ) -> tuple[dict[str, object], dict[str, GraphLimit]]:
    """An explore run's `run_file` with each Target offered only the Predictors that the Causal
    graphs it names let it use (`graph.usable_columns_of`), and by Target, what they let it
    read. A Predictor that no dataset, or more than one, could give stays offered: the checks
    that follow refuse it. With no graph named, the Run file as it is, and nothing."""
    graphs = [read_causal_graph(study_folder, version)
              for version in run_file["inputs"]["causal_graphs"]]
    if not graphs:
        return run_file, {}
    columns_by_dataset = {
        name: _dataset_columns_of(study_folder, name, run_file["inputs"]["derived_sets"])
        for name in run_file["inputs"]["clean_datasets"]}
    types_by_dataset = {name: columns.types for name, columns in columns_by_dataset.items()}
    limits = {}
    targets = []
    for entry in run_file["objective"]["targets"]:
        target_columns = [entry["target"]]
        if is_time_to_event(entry["target"]):
            target_columns = list(entry["target"].values())
        home = home_of(types_by_dataset, target_columns, entry["predictors"])
        if home is None:
            targets.append(entry)
            continue
        split = read_run_file(study_folder / home.dataset / RUN_FILE)["split"]
        limit = _graph_limit_of(
            graphs, entry, target_columns, home, columns_by_dataset,
            read_beside={split["date_column"], *_columns_named_beside_predictors(run_file)})
        limits[target_name(entry["target"])] = limit
        targets.append(entry | {"predictors": [name for name in entry["predictors"]
                                               if name not in limit.offered.left_out]})
    limited = run_file | {"objective": run_file["objective"] | {"targets": targets}}
    if "known_times" in run_file.get("columns", {}):
        # When a column was known matters no more once no Target may read it.
        offered_still = set(chain.from_iterable(entry["predictors"] for entry in targets))
        barred = set(chain.from_iterable(limit.offered.left_out for limit in limits.values()))
        limited["columns"] = run_file["columns"] | {"known_times": [
            item for item in run_file["columns"]["known_times"]
            if item["column"] in offered_still or item["column"] not in barred]}
    return limited, limits


def _graph_limit_of(graphs: list[CausalGraph], entry: dict[str, object],
                    target_columns: list[str], home: Home,
                    columns_by_dataset: dict[str, _DatasetColumns], *,
                    read_beside: set[str | None]) -> GraphLimit:
    """What `graphs` let the Target of the Objective's `entry`, held in `target_columns` of the
    dataset `home` names, read. `read_beside` are the columns the run reads for a role other
    than a Predictor's."""
    target = _graph_column_of(target_name(entry["target"]), home.dataset, columns_by_dataset)
    if is_time_to_event(entry["target"]):
        target = dataclasses.replace(target, made_from=tuple(
            _graph_column_of(name, home.dataset, columns_by_dataset)
            for name in target_columns))
    offered = []
    for name in entry["predictors"]:
        holding = [home.dataset]
        if name in home.lacking:
            holding = [dataset for dataset, columns in columns_by_dataset.items()
                       if name in columns.types]
        if len(holding) == 1:
            offered.append(_graph_column_of(name, holding[0], columns_by_dataset))
    not_offered = [_graph_column_of(name, home.dataset, columns_by_dataset)
                   for name in columns_by_dataset[home.dataset].types
                   if name not in (*target_columns, *entry["predictors"])]
    read = [*offered, *(column for column in not_offered if column.name in read_beside)]
    return GraphLimit(
        graphs=graphs, target=target,
        offered=usable_columns_of(graphs, target=target, offered=offered),
        not_offered=usable_columns_of(graphs, target=target, offered=not_offered),
        warnings=usable_columns_of(graphs, target=target, offered=read).warnings)


def _columns_named_beside_predictors(run_file: dict[str, object]) -> list[str]:
    """The columns `run_file` names for a role other than a Predictor's, each once: the Grouping
    and Period columns, which make Segments and features, the lags and the date pairs. None
    for a step that isn't given them."""
    columns = run_file.get("columns", {})
    requests = columns.get("features", {})
    return list(dict.fromkeys([*columns.get("grouping_columns", []),
                               *columns.get("period_columns", []),
                               *requests.get("lags", []),
                               *chain.from_iterable(requests.get("date_pairs", []))]))


def _dataset_columns_of(study_folder: Path, name: str, derived_sets: list[str]
                        ) -> _DatasetColumns:
    """The columns of the Clean dataset `name` and of each of `derived_sets` made from it. A
    column that a Cleaning script added has no `made_from`: its Lineage names every column the
    script was given, not those it read, so it is placed as a column of its own."""
    types = column_types_of(read_column_index(study_folder / name))
    lineage = list(read_clean_origin(study_folder / name).lineage)
    for derived in derived_sets:
        index = read_column_index(study_folder / derived)
        if index.get("clean_dataset") == name:
            types |= column_types_of(index)
            lineage += read_lineage(study_folder / derived, allow_empty=True)[0]
    made_from: dict[str, list[str]] = {}
    for entry in lineage:
        if entry.step != "cleaning_scripts" and set(entry.raw_columns) - {entry.column}:
            made_from.setdefault(entry.column, []).extend(entry.raw_columns)
    return _DatasetColumns(types=types, made_from=made_from)


def _graph_column_of(name: str, dataset: str, columns_by_dataset: dict[str, _DatasetColumns],
                     followed: tuple[str, ...] = ()) -> GraphColumn:
    """The column `name` of `dataset` with those it was made from, each as a graph places it. A
    source that no dataset of the run holds can be on no Node, so the column stands for it.
    `followed` are the columns being followed, so that none is followed round again."""
    own = GraphColumn(name=name, dataset=dataset)
    columns = columns_by_dataset[dataset]
    sources = []
    for source in dict.fromkeys(columns.made_from.get(name, [])):
        # A column read from another dataset into a Derived set is that dataset's.
        homes = [other for other, each in columns_by_dataset.items() if source in each.types]
        if source in columns.types or source in columns.made_from:
            homes = [dataset]
        if source == name or source in followed or len(homes) != 1:
            sources.append(own)
        else:
            sources.append(_graph_column_of(source, homes[0], columns_by_dataset,
                                            (*followed, name)))
    if set(sources) <= {own}:
        return own
    return GraphColumn(name=name, dataset=dataset, made_from=tuple(dict.fromkeys(sources)))


def _unread_by_graph(run_file: dict[str, object], limits: dict[str, GraphLimit]
                     ) -> _UnreadColumns:
    """What the plan says of the columns that the Causal graphs leave out for each Target of
    `limits`, of those `run_file` names: each with why. Refused where a Target is left with no
    Predictor, or a hypothesis names one left out."""
    unread = _UnreadColumns()
    for target, limit in limits.items():
        # A warning the Predictors offered don't give names a column read for another role.
        unread.warnings.extend(
            warning if warning in limit.offered.warnings else
            f"{warning} A column named here that you didn't offer for {target} is prepare's "
            "Split date or one the Run file names under columns: the run makes features or "
            "Segments from it." for warning in limit.warnings)
        unread.barred_by_graph[target] = set(limit.left_out)
        whys = limit.offered.left_out
        if whys:
            unread.left_out_by_graph[target] = list(whys)
            unread.sentences.append(
                f"No model of {target} reads {joined_as_list(list(whys))}, which the Causal "
                f"graph leaves out: a column can predict the Targets of its own Node and of "
                f"the Nodes downstream of it. {' '.join(whys.values())}")
        if whys and not limit.offered.names:
            unread.refusals.append(
                f"The Causal graph leaves {target} with no Predictor. "
                f"{' '.join(whys.values())} Offer {target} a column of its own Node or of one "
                "upstream, or correct the graph in the Dashboard and name its new version in "
                "the Run file's inputs.causal_graphs.")
        named = [name for name in _columns_named_beside_predictors(run_file)
                 if name in limit.left_out]
        if named:
            # Why a Predictor offered is left out is said above.
            reasons = [limit.left_out[name] for name in named if name not in whys]
            unread.sentences.append(" ".join([
                f"No feature or Segment for {target} is made from {joined_as_list(named)}, "
                f"though the Run file names {'it' if len(named) == 1 else 'them'} under "
                "columns: the Causal graph's limit holds there too.", *reasons]))
        for hypothesis in run_file["objective"]["hypotheses"]:
            tested = [name for name in hypothesis["predictors"] if name in whys]
            if hypothesis["target"] == target and tested:
                unread.refusals.append(
                    f"The declared hypothesis \"{hypothesis['claim']}\" names "
                    f"{joined_as_list(tested)}, which the Causal graph leaves out for "
                    f"{target}. {' '.join(whys[name] for name in tested)} Take "
                    f"{'it' if len(tested) == 1 else 'them'} out of the hypothesis, or correct "
                    "the graph in the Dashboard and name its new version in the Run file's "
                    "inputs.causal_graphs.")
    return unread


def without_repeated_marks(run_file: dict[str, object], study_folder: Path
                           ) -> tuple[dict[str, object], dict[str, dict[str, str]]]:
    """An explore run's `run_file` with each Target offered no "was missing" column that prepare
    made of a Predictor offered too, and for each Target, those columns, each with the Predictor
    it marks.

    The two say the same of which rows lack a value, and in the rows that hold every Predictor
    such a mark is always no. Explore marks those rows itself: a number's where it fills it, and
    a category's as a level of its own. It does neither for a date or for a time until an
    event, so a mark offered for one of those stays, and so does one a hypothesis names."""
    datasets = {}
    for name in run_file["inputs"]["clean_datasets"]:
        datasets[name] = column_types_of(read_column_index(study_folder / name))
    hypothesized: set[str] = set()
    for hypothesis in run_file["objective"]["hypotheses"]:
        hypothesized.update(hypothesis["predictors"])
    marks: dict[str, dict[str, str]] = {}
    targets = []
    for entry in run_file["objective"]["targets"]:
        target = target_name(entry["target"])
        homes = [name for name, types in datasets.items() if target in types]
        found = {}
        if homes and not is_time_to_event(entry["target"]):
            left_out = standing_ids_under(run_file.get("decisions", {}),
                                          f"{LEAVE_OUT_PREFIX}{target}:")
            read = [name for name in entry["predictors"] if name not in left_out]
            found = _marks_among(read, study_folder / homes[0], datasets[homes[0]])
            found = {mark: column for mark, column in found.items() if mark not in hypothesized}
        if found:
            marks[target] = found
        kept = [name for name in entry["predictors"] if name not in found]
        targets.append(entry | {"predictors": kept})
    return run_file | {"objective": run_file["objective"] | {"targets": targets}}, marks


def _marks_among(offered: list[str], folder: Path, types: dict[str, str]) -> dict[str, str]:
    """Each "was missing" column of `offered` that prepare made, in the Clean dataset in
    `folder`, of another column of `offered`, with that column: a number or a category by its
    type in `types`."""
    marks = {}
    made = _changes_made_of(read_run_file(folder / RUN_FILE), read_clean_origin(folder).lineage)
    for name in offered:
        if name not in made or made[name].change["transform"] != WAS_MISSING:
            continue
        (column,) = made[name].proposal.columns
        if column in offered and types.get(column) in (*MEASURE_TYPES, *FREQUENCY_TYPES):
            marks[name] = column
    return marks


def _repeated_mark_warnings(marks: dict[str, dict[str, str]]) -> list[str]:
    """A warning for each column of `marks` (`without_repeated_marks`)."""
    warnings = []
    for target, found in marks.items():
        for mark, column in found.items():
            warnings.append(
                f"{mark} isn't read as a Predictor of {target}. Prepare made it to mark the "
                f"rows where {column} is missing, and {column} is offered too, which says the "
                f"same. Explore marks those rows itself where it fills {column}. Take {mark} "
                "out of the Objective's Predictors to go on without this warning.")
    return warnings


def _fit_warnings_of(run_file: dict[str, object], workflow: str, sizes: dict[str, float],
                     roles: _Roles, datasets: list[_Dataset]) -> list[str]:
    """The warnings on the models' fits: their weights, and the memory they need."""
    # The runner hands the plan only the Run file's keys it reads: suite.add and suite.only,
    # which say the models it counts, never suite.settings or suite.pin (a change to either
    # reruns from the models step, not from here). It reads suite.interaction_models, so its
    # estimate and Proposal say how many models are fitted with interactions.
    fit_warnings = _fit_weights_warnings(run_file)
    if workflow in SUITE_WORKFLOWS and "suite" in run_file:
        fit_warnings += memory_warnings_of(
            run_file, sizes | _model_sizes_of(roles, datasets),
            target_types=_target_types_of(roles, datasets))
    return fit_warnings


def _plan_with_estimates(inputs: StepInputs, workflow: str, roles: _Roles,
                         unread: _UnreadColumns) -> StepResult:
    """Count the selected datasets and estimate the work for a full run, which says what is
    `unread` too."""
    datasets = [_opened_dataset(inputs.study_folder, name, roles.derived_sets)
                for name in roles.clean_datasets]
    offered = roles
    links = None
    if workflow == "explore":
        links = _planned_links_of(inputs.run_file, inputs.study_folder, roles,
                                  [_linkable(dataset.name, dataset.columns, dataset.types,
                                             dataset.prepare) for dataset in datasets])
        roles = links.roles
    sizes = sizes_of(inputs.run_file, dataset_sizes_of(inputs.run_file, inputs.study_folder))
    estimate, comparison = _estimate_artifact(sizes, inputs.study_folder, workflow,
                                              inputs.run_file.get("suite", {}),
                                              content=inputs.run_file)
    segment_exposures = []
    if workflow == "effects":
        segment_exposures = _segment_exposures_of(inputs.run_file, inputs.study_folder, roles)
    leakage = _leakage_of(inputs, workflow, offered, roles, datasets, links)
    if links is not None:
        links = _with_what_was_measured(links, leakage.checks)
    result = _counted_plan(roles, datasets, workflow, estimate, comparison,
                           leakage,
                           _fit_warnings_of(inputs.run_file, workflow, sizes, roles, datasets),
                           segment_exposures, links=links, unread=unread,
                           level=confidence_of(inputs.run_file))
    if workflow == "explore":
        _add_feature_plan(result, inputs, roles, datasets, links, unread)
    suite = inputs.run_file.get("suite", {})
    best = None
    if workflow in BEST_WORKFLOWS and suite.get("only") == BEST:
        best = best_of_latest_run(inputs.run_file, inputs.study_folder)
    if workflow in SUITE_WORKFLOWS and len(suite) > 0 and suite.get("search") != SEARCH_OFF:
        _add_search_plan(result, suite, sizes, roles, datasets, inputs.study_folder, workflow,
                         best_models=None if best is None else best.models, links=links,
                         barred_by_graph=unread.barred_by_graph)
    if best is not None:
        plan = result.proposals[0]
        result.proposals[0] = dataclasses.replace(
            plan, evidence=f"{plan.evidence} {_best_sentence(best)}")
    _add_interaction_models_sentence(result, suite, workflow)
    _add_node_gains_sentences(result, roles, datasets, links)
    if leakage.times is not None:
        _add_known_times(result, inputs.run_file, leakage.times, leakage)
    add_result(result, leakage.proposed)
    return result


def _eda_plan(roles: _Roles, run_file: dict[str, object], study: Path,
              unread: _UnreadColumns) -> StepResult:
    """Check the observed columns without predictive budgets or leakage fits, and say what is
    `unread` too."""
    refusals, warnings = _checks_from_the_run_file(roles)
    datasets = []
    in_training = {}
    for name in roles.clean_datasets:
        columns, types, _, _ = _columns_and_types(study, name, roles.derived_sets)
        in_training[name] = eligible_part_rows(columns, TRAINING_PART)
        datasets.append(_linkable(name, columns, types,
                                  read_run_file(study / name / RUN_FILE)))
    links = _with_what_was_measured(_planned_links_of(run_file, study, roles, datasets), [])
    times = _known_times_of(run_file, roles, datasets, in_training, links)
    refusals += [f"No named Clean dataset holds {target}. Check the column names and selected "
                 "Derived sets." for target in roles.predictors if target not in links.homes]
    refusals += [*unread.refusals, *links.refusals, *times.refusals]
    warnings += [*unread.warnings, *links.warnings, *times.warnings]
    rows = []
    for dataset in datasets:
        rows += [_section_row(_Section(target=target), "explore", home) | {
            "makes": "Distributions, associations and Predictor overlap"}
                 for target, home in links.homes.items() if home == dataset.name]
    caption = ("Explore will describe eligible Training rows and measure Predictor overlap. "
               "It stops before pruning, feature engineering and predictive modelling.")
    plan = _plan_artifact(rows, sum(int(training.sum()) for training in in_training.values()),
                          caption)
    checks = _checks_sentence(refusals, warnings)
    proposal = Proposal(id=RUN_PLAN_ID, step=STEP, columns=_role_columns(roles),
                        change=(_change_of(roles) | {"explore": "eda"} | links.change
                                | unread.change),
                        evidence=" ".join([caption, *links.sentences, *unread.sentences,
                                           checks]),
                        artifact_ids=[plan.id], refuse=refusals, warn=warnings)
    result = StepResult(proposals=[proposal], artifacts=[plan])
    not_made = []
    for target in roles.predictors:
        not_made += _explore_checks_not_run(
            target, "This run stops before any model, so it doesn't make this check.")
    _add_known_times(result, run_file, times, _Leakage(
        checks=[*not_made, *times.checks], found=times.has_later))
    return result


# --- The Predictors read from other datasets --------------------------------------------------


def _linkable(name: str, columns: dict[str, pd.Series], types: dict[str, str],
              prepare: dict[str, object]) -> LinkableDataset:
    """The Clean dataset `name`, with its `columns` and their `types`, as its links are
    read."""
    return LinkableDataset(name=name, columns=columns, types=types, prepare=prepare,
                           unit_key=unit_key_of(prepare, types))


def _planned_links_of(run_file: dict[str, object], study_folder: Path, roles: _Roles,
                      datasets: list[LinkableDataset]) -> _PlannedLinks:
    """What the plan says of the Predictors that explore's next step reads from other datasets,
    worked out as that step does (`links.linked_reads_of`): nothing where each Target's own
    dataset holds them all."""
    homes = _homes_of(roles, {dataset.name: dataset.types for dataset in datasets})
    reads, refusals = _linked_reads_by_home(run_file, study_folder, datasets,
                                            lacking_by_home(list(homes.values())))
    warnings = []
    for each in reads.values():
        warnings += [left_out.warning for left_out in each.left_out]
        for read in each.reads:
            warnings += read.later_dates
    predictors_read = dict(roles.predictors)
    sources: dict[str, str] = {}
    targets_by_link: dict[str, list[str]] = {}
    columns_by_target: dict[str, list[str]] = {}
    for target, home in homes.items():
        if not home.lacking or home.dataset not in reads:
            continue
        linked = reads[home.dataset]
        without = linked.columns_left_out
        predictors_read[target] = [name for name in roles.predictors[target]
                                   if name not in without]
        if not predictors_read[target]:
            refusals.append(no_predictor_left_text(target, linked.left_out))
        for read in linked.reads:
            columns = [name for name in read.columns if name in home.lacking]
            if columns:
                sources |= dict.fromkeys(columns, read.link.dataset)
                columns_by_target.setdefault(target, []).extend(columns)
                targets_by_link.setdefault(
                    _link_text(read, columns, linked.cutoff_text), []).append(target)
    return _PlannedLinks(
        roles=dataclasses.replace(roles, predictors=predictors_read),
        homes={target: home.dataset for target, home in homes.items()}, sources=sources,
        reads=reads, columns_by_target=columns_by_target,
        sentences=[f"For {joined_as_list(targets)}, {text}"
                   for text, targets in targets_by_link.items()], refusals=refusals,
        warnings=[_without_backticks(text) for text in warnings])


def _homes_of(roles: _Roles, types_by_dataset: dict[str, dict[str, str]]) -> dict[str, Home]:
    """The dataset that gives each Target its rows and the Predictors it lacks, by Target, for
    those that one of `types_by_dataset` holds."""
    homes = {}
    for target, predictors in roles.predictors.items():
        home = home_of(types_by_dataset, roles.time_to_event.get(target, [target]), predictors)
        if home is not None:
            homes[target] = home
    return homes


def _linked_reads_by_home(run_file: dict[str, object], study_folder: Path,
                          datasets: list[LinkableDataset], lacking: dict[str, list[str]]
                          ) -> tuple[dict[str, LinkedReads], list[str]]:
    """How the Predictors each dataset of `lacking` lacks are read onto its rows, by that
    dataset's name, and why those of the others can't be."""
    by_name = {dataset.name: dataset for dataset in datasets}
    reads = {}
    refusals = []
    for name, offered in lacking.items():
        try:
            graphs = [read_causal_graph(study_folder, version)
                      for version in run_file["inputs"]["causal_graphs"]]
            reads[name] = linked_reads_of(run_file, by_name[name], datasets, offered, graphs)
        except Refused as problem:
            refusals.append(_without_backticks(str(problem)))
    return reads, refusals


def _link_text(read: LinkedRead, columns: list[str], cutoff_text: str) -> str:
    """Where `columns` are read from, by which key and known before which date, for a sentence
    that opens with the Targets they are read for."""
    are = "is" if len(columns) == 1 else "are"
    text = (f"{joined_as_list(columns)} {are} read from {read.link.dataset}, linked by "
            f"{joined_as_list(read.link.keys)}: ")
    if read.known_at is None:
        return (f"{text}no time is checked, since the Run file says that its values never "
                "change.")
    return _without_backticks(f"{text}the last value known (by its {read.known_at_text}) "
                              f"before {cutoff_text}.")


def _with_what_was_measured(links: _PlannedLinks, checks: list[_CheckRun]) -> _PlannedLinks:
    """`links` with its sentences on the Predictors read from other datasets that none of
    `checks` measured, for each Target whose check didn't run."""
    ran = {(check.target, check.check) for check in checks if check.ran}
    unscored = [target for target in links.columns_by_target
                if (target, SCORE_CHECK) not in ran]
    unsearched = [target for target in links.columns_by_target
                  if (target, CHILD_CHECK) not in ran]
    sentences = list(links.sentences)
    if unscored:
        columns = dict.fromkeys(chain.from_iterable(links.columns_by_target[target]
                                                    for target in unscored))
        sentences.append(
            f"For {joined_as_list(unscored)}, the leakage check, which looks for Predictors "
            f"that give the Target away, didn't measure {joined_as_list(list(columns))}, so "
            "check yourself that nothing recorded after the outcome is in what is read.")
    if unsearched:
        sentences.append(f"For {joined_as_list(unsearched)}, the plan didn't look for "
                         "Predictors that the Target itself may change.")
    return dataclasses.replace(links, sentences=sentences)


def linked_column_name_of(link: Link, column: str, *, is_timed: bool) -> str:
    """What a column read from another dataset is called on the Target's rows: its dataset, its
    own name, its rule and its link, such as `bakes_oven_temp_last_by_order_id`."""
    rule = "_last" if is_timed else ""
    dataset = re.sub(r"\W+", "_", dataset_name_of(link.dataset))
    return f"{dataset}_{column}{rule}_by_{'_and_'.join(link.keys)}"


def summary_column_name_of(link: Link, summary: Summary) -> str:
    """What a summary of another dataset's rows is called on the Target's rows, as
    `linked_column_name_of` names their last value: `bakes_oven_temp_mean_by_order_id`,
    `bakes_count_by_order_id` or `bakes_hours_since_last_by_order_id`."""
    if summary.column is not None:
        summary_name = f"{summary.column}_{summary.kind}"
    elif summary.unit:
        summary_name = f"{summary.unit}_since_last"
    else:
        summary_name = summary.kind
    return linked_column_name_of(link, summary_name, is_timed=False)


def _summary_lists_by_target(links: _PlannedLinks, datasets: list[_Dataset]
                             ) -> dict[str, list[str]]:
    """The Predictor lists that add a summary of a linked dataset's rows, for each Target the
    next step reads one for (`links.has_summaries`), read on its Training rows as that step
    reads them. A time-to-event Target, which no search reads, has none."""
    by_name = {dataset.name: dataset for dataset in datasets}
    found: dict[str, set[str]] = {}
    for home_name, reads in links.reads.items():
        home = by_name[home_name]
        searched = [target for target in links.columns_by_target
                    if links.homes[target] == home_name and target in home.types]
        if not searched:
            continue
        training = np.flatnonzero(home.columns[PART_COLUMN] == TRAINING_PART)
        targets, (_, cutoffs) = link_rows_and_cutoffs_of(home, reads, training)
        for read in reads.reads:
            dataset = by_name[read.link.dataset]
            matches = matches_of(read.link, targets, _matching_columns_of(dataset, read),
                                 cutoffs, time_column=read.known_at)
            if not has_summaries(matches, np.ones(len(training), dtype=bool)):
                continue
            for target in searched:
                types = [dataset.types[name] for name in read.columns
                         if name in links.columns_by_target[target]]
                if types:
                    found.setdefault(target, set()).update(
                        summary_lists_of(types, is_timed=read.known_at is not None))
    lists_by_target = {}
    for target, lists in found.items():
        lists_by_target[target] = [name for name in SUMMARY_LISTS if name in lists]
    return lists_by_target


def _matching_columns_of(dataset: _Dataset, read: LinkedRead) -> pd.DataFrame:
    """The columns of `dataset` that `read` matches its rows by: its keys and when each was
    known."""
    matched = [*read.link.keys, *([] if read.known_at is None else [read.known_at])]
    return pd.DataFrame({name: dataset.columns[name] for name in matched}, copy=False)


def link_rows_and_cutoffs_of(home: LinkableDataset, reads: LinkedReads,
                             sampled: np.ndarray | None = None
                             ) -> tuple[pd.DataFrame, tuple[np.ndarray, np.ndarray]]:
    """The columns of `home` that `reads` matches its rows by, and the earliest and the latest
    that each row's cutoff may be (`links.cutoff_bounds_of`), for every row, or for those at
    the positions `sampled`."""
    keys = chain.from_iterable(read.link.keys for read in reads.reads)
    targets = pd.DataFrame({name: rows_at(home.columns[name], sampled)
                            for name in (*keys, reads.outcome, reads.cutoff_column)
                            if name in home.types}, copy=False)
    if reads.outcome is None:
        # Only datasets with no times are read, so every row can read them.
        count = len(home.columns[PART_COLUMN]) if sampled is None else len(sampled)
        always = np.zeros(count, dtype=SECONDS)
        return targets, (always, always)
    return targets, cutoff_bounds_of(targets, reads.outcome, reads.cutoff_column)


def _with_linked_columns(home: _Dataset, datasets: list[_Dataset], links: _PlannedLinks
                         ) -> tuple[_Dataset, dict[str, str]]:
    """`home` with the columns its links read from `datasets`, each the value last known before
    the row's cutoff, as the next step reads it, on at most `LINKED_CHECK_ROWS` of its rows
    drawn at random; and the name each has there, by the name offered."""
    reads = links.reads[home.name]
    sampled = None
    if home.rows > LINKED_CHECK_ROWS:
        rng = np.random.default_rng(LINKED_CHECK_SEED)
        sampled = np.sort(rng.choice(home.rows, LINKED_CHECK_ROWS, replace=False))
    by_name = {dataset.name: dataset for dataset in datasets}
    targets, (_, cutoffs) = link_rows_and_cutoffs_of(home, reads, sampled)
    needed = set()
    for target, predictors in links.roles.predictors.items():
        if links.homes.get(target) == home.name:
            needed.update([target, *predictors])
    columns = {name: rows_at(home.columns[name], sampled)
               for name in home.columns if name in needed}
    types, sources, names = dict(home.types), dict(home.column_sources), {}
    for read in reads.reads:
        dataset = by_name[read.link.dataset]
        rows = matches_of(read.link, targets, _matching_columns_of(dataset, read), cutoffs,
                          time_column=read.known_at).last_rows
        for offered in read.columns:
            name = linked_column_name_of(read.link, offered, is_timed=read.known_at is not None)
            names[offered] = name
            columns[name] = rows_at(dataset.columns[offered], rows)
            types[name], sources[name] = dataset.types[offered], dataset.name
    unit_codes = home.unit_codes
    if sampled is not None and unit_codes is not None:
        unit_codes = unit_codes[sampled]
    masks = {"in_training": home.in_training, "in_validation": home.in_validation}
    if sampled is not None:
        masks = {name: mask[sampled] for name, mask in masks.items()}
    return dataclasses.replace(home, columns=columns, types=types, column_sources=sources,
                               unit_codes=unit_codes, sampled=sampled, **masks), names


def _without_backticks(text: str) -> str:
    """`text` as a Proposal shows it, in plain words, where the Report sets names as code."""
    return text.replace("`", "")


def memory_warnings_of(run_file: dict[str, object], sizes: dict[str, float], *,
                       target_types: set[str] | None = None) -> list[str]:
    """A warning for each model the Run file `run_file` may fit whose stated memory passes
    600 MB or 1 GB. Its memory is read at the run's `sizes`, by their names in the stated
    costs, with its `suite.settings` filled in (`costs.model_cost_of`); the models are those
    `run_file.models_fitted_by` gives, kept to those that read one of `target_types` where
    they are given. Each warning names the settings to lower, those behind the largest part
    of that memory (`costs.settings_to_lower`); the run fits the model with the settings as
    written."""
    suite = run_file["suite"]
    settings = suite.get("settings", {})
    warnings = []
    for name in models_fitted_by(suite.get("add", []), suite.get("only")):
        if target_types is not None and not target_types & set(model_row(name).target_types):
            continue
        memory = model_cost_of(name, sizes, settings).memory_bytes
        passed = [words for limit, words in MEMORY_WARNINGS if memory > limit]
        if passed:
            warnings.append(_memory_warning(name, memory, passed[0],
                                            settings_to_lower(name, sizes, settings)))
    return warnings


def _fit_weights_warnings(run_file: dict[str, object]) -> list[str]:
    """A warning where the Run file `run_file` names weights for the fits, which none reads."""
    weights = run_file.get("suite", {}).get("fit_weights")
    if weights is None:
        return []
    return [f'The Run file\'s suite.fit_weights is "{weights}", but no fit reads it yet. '
            "Set it to null to go on without this warning."]


def _memory_warning(name: str, memory: float, limit: str, to_lower: list[str]) -> str:
    """The warning that the model `name` would hold `memory` bytes, past `limit`, naming the
    settings `to_lower`, or fewer Predictors where no setting lowers it."""
    lower = "offer fewer Predictors"
    if to_lower:
        named = joined_as_list([f"suite.settings.{setting}" for setting in to_lower], "or")
        lower = f"lower {named} in the Run file"
    return (f"{model_row(name).title} would hold about "
            f"{number_text(round(memory / MEBIBYTE))} MB at this run's sizes, past {limit}: "
            f"{lower} to lower it. The run fits it as the Run file sets it.")


def model_library_of(run_file: dict[str, object], study_folder: Path) -> dict[str, object]:
    """What a run's take-away Dashboard reads for its Model library from the Run file
    `run_file` and the Study `study_folder`, and never a data row: for each Target a Clean
    dataset holds, in the Run file's order, the sizes the models' stated costs read at this
    run (`sizes_of`, with the Target's own Predictors `p`, design terms `q` and classes `K`),
    and the work and memory of each model the Library offers that fits the Target's type, at
    its default settings (`costs.model_cost_of`); and the seconds per operation of the models
    step in the Workflow's latest finished run, or None before one. A Clean dataset the Study
    doesn't hold is passed over, as the take-away's own list of them does."""
    rates = earlier_rates(study_folder, run_file["workflow"], 1)
    rate = rates[-1].rates.get("models") if rates else None
    library: dict[str, object] = {"targets": [], "seconds_per_operation":
                                  rate if rate is not None and np.isfinite(rate) else None}
    roles = _roles_of(run_file)
    sizes = sizes_of(run_file, dataset_sizes_of(run_file, study_folder))
    held = [_model_library_dataset(study_folder, name, roles.derived_sets, sizes)
            for name in roles.clean_datasets if is_column_folder(study_folder / name)]
    homes = _homes_of(roles, {dataset.name: dataset.types for dataset in held})
    if any(home.lacking for home in homes.values()):
        # A Predictor whose dataset is left out is fitted by no model.
        roles = _planned_links_of(run_file, study_folder, roles, [
            _linkable(dataset.name, dataset.columns, dataset.types,
                      read_run_file(study_folder / dataset.name / RUN_FILE))
            for dataset in held]).roles
    for target, predictors in roles.predictors.items():
        holding = [dataset for dataset in held if target in dataset.columns]
        if not holding:
            continue
        dataset = holding[0]
        columns, types = _with_linked_predictors(dataset, held, predictors)
        target_sizes = sizes | _target_model_sizes(columns, types, target, predictors)
        if target in dataset.graph_columns:
            target_sizes.update(dataset.network_sizes)
        models = {}
        for row in MODELS:
            if row.tier != OUT and dataset.types[target] in row.target_types:
                cost = model_cost_of(row.name, target_sizes, {})
                models[row.name] = {"operations": cost.operations,
                                    "memory_bytes": cost.memory_bytes}
        library["targets"].append({"target": target, "sizes": target_sizes, "models": models})
    return library


@dataclass(frozen=True, kw_only=True)
class _ModelLibraryDataset:
    """A Clean dataset and the estimates for the latest eligible Causal graph."""

    name: str
    columns: dict[str, pd.Series]
    types: dict[str, str]
    graph_columns: list[str]
    network_sizes: dict[str, float]


def _model_library_dataset(study_folder: Path, name: str, derived: list[str],
                           sizes: dict[str, float]) -> _ModelLibraryDataset:
    """Open the dataset and estimate each graph regression's cost from its own design."""
    columns, types, _, _ = _columns_and_types(study_folder, name, derived)
    clean_types = column_types_of(read_column_index(study_folder / name))
    graph = bayesian_network.latest_graph_of(study_folder, clean_types)
    parents = {}
    if graph is not None:
        with suppress(Refused):
            parents = bayesian_network.parent_columns_of(graph)
    operations = memory = 0.0
    for target, predictors in parents.items():
        model = EXPLANATORY_ROWS.get(clean_types[target])
        if model is None:
            continue
        dimensions = _target_model_sizes(columns, clean_types, target, predictors)
        fit = model_cost_of(model, sizes | dimensions, {})
        operations += fit.operations
        memory += fit.memory_bytes
    return _ModelLibraryDataset(name=name, columns=columns, types=types,
                                graph_columns=list(parents),
                                network_sizes={"node_operations": operations,
                                               "node_memory_bytes": memory})


def _model_sizes_of(roles: _Roles, datasets: list[_Dataset]) -> dict[str, float]:
    """The sizes the models' stated memory reads that only the data says, at their most over
    the Targets (`_target_model_sizes`), and 1 where no dataset holds a Target."""
    terms = [1]
    classes = [1]
    for target, predictors in roles.predictors.items():
        holding = _holding(datasets, target)
        if holding:
            columns, types = _with_linked_predictors(holding[0], datasets, predictors)
            each = _target_model_sizes(columns, types, target, predictors)
            terms.append(each["q"])
            classes.append(each["K"])
    return {"q": max(terms), "K": max(classes)}


def _with_linked_predictors[Opened: (_Dataset, _ModelLibraryDataset)](
        dataset: Opened, datasets: list[Opened], predictors: list[str]
        ) -> tuple[dict[str, pd.Series], dict[str, str]]:
    """The columns of `dataset`, which holds a Target, and their types, with each of its
    `predictors` that it lacks as the first of `datasets` to hold it does: explore reads
    those onto the Target's rows by their links, so the models' costs count them."""
    columns, types = dict(dataset.columns), dict(dataset.types)
    for name in predictors:
        for other in datasets:
            if name not in columns and name in other.columns:
                columns[name], types[name] = other.columns[name], other.types[name]
    return columns, types


def _target_model_sizes(columns: dict[str, pd.Series], types: dict[str, str], target: str,
                        predictors: list[str]) -> dict[str, float]:
    """The sizes the models' stated costs read that only the data says, for the Target
    `target` with its Predictors `predictors`, as a dataset's `columns`, of `types`, hold
    them: how many Predictors
    (`p`); the terms of a model's design (`q`), each category counting its levels but one, at
    most MOST_LEVELS, before rare levels are pooled; and the Target's classes (`K`), 1 for a
    number Target."""
    classes = 1
    if types[target] in CHANCE_TYPES:
        classes = max(1, _levels_of(columns[target]))
    terms = 1 + sum(_terms_of_column(columns[name], types[name]) for name in predictors
                    if name in columns)
    return {"p": len(predictors), "q": terms, "K": classes}


def _target_types_of(roles: _Roles, datasets: list[_Dataset]) -> set[str]:
    """The types of the Targets, each as the first dataset holding it types it."""
    return {_holding(datasets, target)[0].types[target] for target in roles.predictors
            if _holding(datasets, target)}


def _terms_of_column(column: pd.Series, column_type: str) -> int:
    """The design terms of `column`, of `column_type`: a category's levels but one, at most
    MOST_LEVELS; one for any other column."""
    if column_type not in CHANCE_TYPES:
        return 1
    return max(1, min(_levels_of(column), MOST_LEVELS) - 1)


def _levels_of(column: pd.Series) -> int:
    """How many levels a coded column has: its categories, or its distinct values."""
    if isinstance(column.dtype, pd.CategoricalDtype):
        return len(column.cat.categories)
    return int(column.nunique())


def check_run_plan_decision(proposal: Proposal, decision: Decision) -> None:
    """Refuse a Decision on the Run plan `proposal` that its checks don't allow: going ahead
    (accept, or change) while the plan refuses a column's role; or, while it warns, a Decision
    made in bulk by `accept_all`, or one without a reason. `accept_all` takes only a plan whose
    checks all pass.

    A plan is changed by changing the Run file's columns or Objective and running again, which
    proposes a new plan. Rejecting the plan stops the run before anything else is made, until
    the Run file changes; it is allowed even while the plan refuses, with a reason if it also
    warns."""
    if decision.answer in GOING_AHEAD and proposal.refuse:
        refusals = "\n".join(f"- {sentence}" for sentence in proposal.refuse)
        refuse("The Run plan can't be accepted while it refuses a column's role:\n"
               f"{refusals}\nChange the Run file's columns or Objective, in the Dashboard "
               "or the Workflow notebook, then run again for a new Run plan.")
    if proposal.warn and decision.made_in_bulk:
        refuse("accept_all doesn't decide a Run plan with warnings: each needs your reason. "
               f'Decide it with run.decide("{proposal.id}", "accept", reason="...") once '
               "you have read them, or change the Run file.")
    if proposal.warn and not decision.reason.strip():
        warnings = "\n".join(f"- {sentence}" for sentence in proposal.warn)
        refuse(f"The Run plan warns:\n{warnings}\nSo its Decision needs a reason: say, in "
               'reason="...", why the run should go ahead as it is.')


def warning_ledger_entries(proposal: Proposal, decision: Decision) -> list[LedgerEntry]:
    """One Test ledger entry for each warning of the Run plan `proposal`, saying the warning,
    the Decision made on it, and the reason given."""
    return [LedgerEntry(method=CHECK_METHOD, family="exploratory", shown=False,
                        columns=list(proposal.columns),
                        note=f"{warning} Decision: {decision.answer}, because "
                             f"{decision.reason}")
            for warning in proposal.warn]


# What the Run file names


def _roles_of(run_file: dict[str, object]) -> _Roles:
    """The column roles and inputs the Run file names."""
    objective = run_file["objective"]
    inputs = run_file["inputs"]
    columns = run_file["columns"]
    predictors = {}
    time_to_event = {}
    for target in objective["targets"]:
        name = target_name(target["target"])
        predictors[name] = list(target["predictors"])
        if is_time_to_event(target["target"]):
            time_to_event[name] = list(target["target"].values())
    kinds = {}
    for tagged in columns["kinds"]:
        kinds[tagged["column"]] = tagged["kind"]
    return _Roles(predictors=predictors, time_to_event=time_to_event,
                  grouping_columns=list(columns["grouping_columns"]),
                  period_columns=list(columns["period_columns"]),
                  clean_datasets=list(inputs["clean_datasets"]),
                  derived_sets=list(inputs["derived_sets"]), kinds=kinds)


def _sections_of(roles: _Roles, workflow: str, dataset: _Dataset | None = None
                 ) -> list[_Section]:
    """Every section of the Report of a run of `workflow`, in its order: each Target, then by
    each Grouping column, each Period column, and each Grouping column within each Period
    column; only the kinds of section MAKES names for the Workflow."""
    periods = roles.period_columns
    groupings = roles.grouping_columns
    if workflow == "explore":
        if dataset is not None:
            periods = [name for name in periods if name in dataset.period_set_columns]
        elif any(is_period_set(name) for name in roles.derived_sets):
            periods = [name for name in periods if roles.kinds.get(name) != "date"]
        else:
            periods = []
        groupings = [name for name in groupings if name not in periods]
    sections = []
    for target in roles.predictors:
        sections.append(_Section(target=target))
        for grouping in groupings:
            sections.append(_Section(target=target, grouping_column=grouping))
        for period in periods:
            sections.append(_Section(target=target, period_column=period))
        if "grouping and period" in MAKES[workflow]:
            for grouping in groupings:
                for period in periods:
                    sections.append(_Section(target=target, grouping_column=grouping,
                                             period_column=period))
    return [section for section in sections if _section_kind(section) in MAKES[workflow]]


def _section_name(section: _Section) -> str:
    """The section's name, as the Report's contents show it: "revenue", "revenue by site",
    "revenue by site within period"."""
    if section.grouping_column is not None and section.period_column is not None:
        return f"{section.target} by {section.grouping_column} within {section.period_column}"
    if section.grouping_column is not None:
        return f"{section.target} by {section.grouping_column}"
    if section.period_column is not None:
        return f"{section.target} by {section.period_column}"
    return section.target


def _section_kind(section: _Section) -> str:
    """Which kind of section it is, as MAKES names it."""
    if section.grouping_column is not None and section.period_column is not None:
        return "grouping and period"
    if section.grouping_column is not None:
        return "grouping"
    if section.period_column is not None:
        return "period"
    return "target"


def _role_columns(roles: _Roles) -> list[str]:
    """The columns whose roles the plan checks, each once, in the order the Run file names
    them: Targets (a time-to-event Target's columns), Grouping columns, Period columns."""
    targets = []
    for target in roles.predictors:
        targets += roles.time_to_event.get(target, [target])
    named = [*targets, *roles.grouping_columns, *roles.period_columns]
    return list(dict.fromkeys(named))


def _change_of(roles: _Roles) -> dict[str, object]:
    """What the plan's Decision answers: the inputs and column roles the run will use. A
    change to any of them changes the plan, so its Decision is asked again."""
    return {"clean_datasets": roles.clean_datasets, "derived_sets": roles.derived_sets,
            "targets": list(roles.predictors), "grouping_columns": roles.grouping_columns,
            "period_columns": roles.period_columns}


# The plan from the Run file alone


def _plan_from_the_run_file(roles: _Roles, workflow: str) -> StepResult:
    """The plan before any Clean dataset is named: its sections without counts, and the
    checks the Run file alone can make."""
    rows = []
    for section in _sections_of(roles, workflow):
        row = _section_row(section, workflow, None)
        for count in COUNTS:
            row[count] = None
        rows.append(row)
    refusals, warnings = _checks_from_the_run_file(roles)
    evidence = (f"There is no Clean dataset named in the Run file yet, so this Run plan "
                f"shows only its shape: {_sections_words(len(rows), roles, workflow)}, "
                "without counts. The checks "
                "that need the data (identifiers by their values, the Unit key, levels and "
                "floors) run once the Run file names a Clean dataset."
                f"{_added_target_sentence(workflow)} "
                f"{_checks_sentence(refusals, warnings)}")
    caption = ("Each section the Report will have, from the Run file alone: every count is "
               "empty until the Run file names a Clean dataset. A section whose column the "
               "checks refuse doesn't run until the Run file changes.")
    plan = _plan_artifact(rows, 0, caption)
    proposal = Proposal(id=RUN_PLAN_ID, step=STEP, columns=_role_columns(roles),
                        change=_change_of(roles), evidence=evidence,
                        artifact_ids=[plan.id], refuse=refusals, warn=warnings)
    return StepResult(proposals=[proposal], artifacts=[plan])


def _checks_from_the_run_file(roles: _Roles) -> tuple[list[str], list[str]]:
    """The checks the Run file alone can make: a Target used to group, a Period column tagged
    as something other than a date, a number column used to group, and a name that marks an
    identifier. The name only warns: prepare's type Decision settles what the column is, so
    here the name is all `is_identifier` is asked about."""
    refusals = []
    warnings = []
    for column in roles.grouping_columns:
        if column in roles.predictors:
            refusals.append(_target_refusal(column))
        elif roles.kinds.get(column) == "number":
            warnings.append(_number_warning(column, None))
        elif is_identifier(column, 0.0, 0):
            warnings.append(sentence_of("run_plan", "identifier_name", column=column))
    for column in roles.period_columns:
        if roles.kinds.get(column) in ("category", "number"):
            what_it_is = sentence_of("run_plan", "tagged", kind=roles.kinds[column])
            refusals.append(_period_refusal(column, what_it_is))
    return refusals, warnings


# The plan counted from Clean datasets


def _opened_dataset(study_folder: Path, name: str, derived_sets: list[str]) -> _Dataset:
    """The Clean dataset `name` in the Study, opened, with each named Derived set made from
    it."""
    folder = study_folder / name
    index = read_column_index(folder)
    columns, types, period_set_columns, sources = _columns_and_types(
        study_folder, name, derived_sets)
    prepare = read_run_file(folder / RUN_FILE)
    unit_keys = unit_keys_of(prepare)
    held_unit_keys = [key for key in unit_keys if key in columns]
    unit_codes = None
    unit_count = 0
    if held_unit_keys:
        # Counted from the codes the rows use, never the levels' text, so a level no row
        # uses is no Unit.
        unit_codes = _codes_without_names_of(columns[held_unit_keys[0]])
        unit_count = int(np.count_nonzero(np.bincount(unit_codes[unit_codes >= 0])))
    return _Dataset(name=name, folder=folder, prepare=prepare, rows=index["rows"],
                    columns=columns, types=types,
                    column_sources=sources,
                    period_set_columns=period_set_columns, unit_keys=unit_keys,
                    lineage=read_lineage(folder)[0], unit_codes=unit_codes,
                    unit_count=unit_count,
                    in_training=eligible_part_rows(columns, TRAINING_PART),
                    in_validation=eligible_part_rows(columns, FLOOR_PART))


def _columns_and_types(study_folder: Path, name: str, derived_sets: list[str]
                       ) -> tuple[dict[str, pd.Series], dict[str, str], set[str],
                                  dict[str, str]]:
    """The columns of the Clean dataset `name` in the Study, mapped, with those of each
    Derived set in `derived_sets` made from it; each column's type; and the columns of its
    Period sets and the sources of all its columns."""
    folder = study_folder / name
    columns = open_clean_dataset(folder)
    types = column_types_of(read_column_index(folder))
    sources = dict.fromkeys(types, name)
    period_set_columns = set()
    for derived in derived_sets:
        derived_folder = study_folder / derived
        derived_index = read_column_index(derived_folder)
        if derived_index.get("clean_dataset") != name:
            continue
        derived_columns = open_clean_dataset(derived_folder)
        columns.update(derived_columns)
        sources.update(dict.fromkeys(derived_columns, derived))
        types.update(column_types_of(derived_index))
        # A periods run's columns are its Period set's.
        if is_period_set(derived):
            period_set_columns.update(derived_columns)
    return columns, types, period_set_columns, sources


def is_period_set(name: str) -> bool:
    """Whether `name` is a Derived set name of the kind a periods run writes."""
    return name.startswith(f"{PERIOD_SET_KIND}-")


def column_types_of(index: dict[str, object]) -> dict[str, str]:
    """Each column's type by its name, from a column folder's index (`columns.json`, as
    `cache.read_column_index` reads it). The one reader of a folder's column types."""
    return {entry["name"]: entry["type"] for entry in index["columns"]}


def unit_keys_of(prepare_run_file: dict[str, object]) -> list[str]:
    """The Unit keys prepare marked in the Run file it copied into its Clean dataset,
    `prepare_run_file`: each column whose `unit_key:` Proposal was accepted, and the Split's
    Unit key. The one reader of a Clean dataset's Unit keys."""
    unit_keys = []
    for proposal_id, decision in prepare_run_file["decisions"].items():
        if proposal_id.startswith(UNIT_KEY_PREFIX) and decision["answer"] == "accept":
            unit_keys.append(proposal_id.removeprefix(UNIT_KEY_PREFIX))
    split_unit_key = prepare_run_file["split"]["unit_key"]
    if split_unit_key is not None and split_unit_key not in unit_keys:
        unit_keys.append(split_unit_key)
    return unit_keys


def prepared_split_unit(prepare: dict[str, object]) -> tuple[str | None, bool]:
    """Read the Unit key the saved Split used, or recover a single unambiguous key."""
    for proposal in prepare["proposals"]:
        if proposal["id"] == SPLIT_PROPOSAL_ID and "unit_key" in proposal["change"]:
            return proposal["change"]["unit_key"], True
    supplied = prepare["split"]["unit_key"]
    if supplied is not None:
        return supplied, True
    decisions = prepare["decisions"]
    keys = [item["columns"][0] for item in prepare["proposals"]
            if item["id"].startswith(UNIT_KEY_PREFIX)
            and _is_going_ahead(item["id"], decisions)]
    if len(keys) == 1:
        return keys[0], True
    if any(key.startswith(UNIT_KEY_PREFIX) and _is_going_ahead(key, decisions)
           for key in decisions):
        return None, False
    return None, not keys


def unit_key_of(prepare_run_file: dict[str, object], types: dict[str, str]) -> str | None:
    """The Unit key of the Clean dataset, whose columns are of `types`: the one its Split used,
    else the first prepare accepted; None where it holds neither."""
    split_unit, is_known = prepared_split_unit(prepare_run_file)
    if is_known and split_unit in types:
        return split_unit
    unit_keys = [key for key in unit_keys_of(prepare_run_file) if key in types]
    return unit_keys[0] if unit_keys else None


def may_have_kept_copies(prepare: dict[str, object]) -> bool:
    """Whether Prepare offered to drop exact copies and kept them in the Split."""
    offered = any(item["id"] == DUPLICATES_ID for item in prepare["proposals"])
    return offered and not _is_going_ahead(DUPLICATES_ID, prepare["decisions"])


def add_result(result: StepResult, other: StepResult) -> None:
    """Add everything `other` holds (its Artifacts, claims, Proposals and the rest) to
    `result`, for a step that gathers its pieces' results into one. Its sizes are gathered
    as `run_summary.gathered_sizes` gathers a step's sizes over its Targets."""
    for each in dataclasses.fields(StepResult):
        if each.name == "sizes":
            result.sizes.update(gathered_sizes([result.sizes, other.sizes]))
        elif each.name == "log_rows" and other.log_rows is None:
            # A piece saved before the run log, among pieces of a version that has it.
            continue
        else:
            getattr(result, each.name).extend(getattr(other, each.name))


def _counted_plan(roles: _Roles, datasets: list[_Dataset], workflow: str,
                  estimate: ArtifactData, comparison: str, leakage: _Leakage,
                  fit_warnings: list[str],
                  segment_exposures: list[_SegmentExposure], *,
                  links: _PlannedLinks | None, unread: _UnreadColumns, level: float
                  ) -> StepResult:
    """The plan once Clean datasets are named: each section counted in each dataset that holds
    its columns, with each Target's detectable differences at confidence `level`, each
    Grouping column's groups, the time estimate `estimate` and its `comparison` with earlier
    measured runs, and every check, the refusals and warnings of the `leakage` audit and the
    `fit_warnings` of what the models read among them;
    what `links`, given for an explore run, says of the Predictors read from other datasets;
    what is `unread`; and which Segments an effects run won't estimate, from
    `segment_exposures`."""
    never_estimated_within = _columns_never_estimated_within(segment_exposures)
    rows = []
    for dataset in datasets:
        for section in _sections_of(roles, workflow, dataset):
            barred = unread.barred_by_graph.get(section.target, set())
            if not barred.isdisjoint({section.grouping_column, section.period_column}):
                continue
            if _holds_section(dataset, section):
                rows.append(_counted_section_row(section, dataset, roles, workflow,
                                                 never_estimated_within) | (
                    _detectable_of(section, dataset, roles, level)))
    refusals, warnings = _counted_checks(roles, datasets, workflow)
    refusals += [*unread.refusals, *leakage.refusals]
    warnings += [*leakage.warnings, *unread.warnings, *fit_warnings]
    change, read_sentences = _change_of(roles) | unread.change, ""
    if links is not None:
        refusals += links.refusals
        warnings += links.warnings
        change |= links.change
        read_sentences = "".join(f" {sentence}"
                                 for sentence in [*links.sentences, *unread.sentences])
    total_rows = sum(dataset.rows for dataset in datasets)
    caption = counted_caption(workflow)
    if workflow == "explore" and any(row["period_column"] is not None for row in rows):
        caption += PERIOD_FITS_CAPTION
    plan = _plan_artifact(rows, total_rows, caption)
    artifacts = [plan]
    if roles.grouping_columns:
        artifacts.append(_groups_artifact(roles, datasets, total_rows, workflow))
    artifacts.append(estimate)
    names = ", ".join(dataset.name for dataset in datasets)
    evidence = (f"This run's Report will have {_sections_words(len(rows), roles, workflow)} "
                f"from {names} "
                f"({count_of(total_rows, 'row')}): {plan.id} lists each one, the Artifacts it "
                f"makes and its counts.{_added_target_sentence(workflow)}{read_sentences} "
                f"{_units_sentence(datasets)}{_detectable_sentence(rows, level)}"
                f"{_not_estimated_within_sentences(segment_exposures)} "
                f"{comparison}"
                f"{_estimate_sentence(estimate.data)}"
                f"{_checks_sentence(refusals, warnings)}")
    proposal = Proposal(id=RUN_PLAN_ID, step=STEP, columns=_role_columns(roles),
                        change=change, evidence=evidence,
                        artifact_ids=[artifact.id for artifact in artifacts],
                        refuse=refusals, warn=warnings)
    return StepResult(proposals=[proposal], artifacts=artifacts)


def _add_feature_plan(result: StepResult, inputs: StepInputs, roles: _Roles,
                      datasets: list[_Dataset], links: _PlannedLinks, unread: _UnreadColumns
                      ) -> None:
    """Count planned feature columns for each Target in the Clean dataset that gives its rows,
    those of the Predictors that `links` reads from other datasets among them, and none made
    from a column that the Causal graph bars (`unread`)."""
    requests = inputs.run_file["columns"].get("features", {})
    prepare_files = {}
    types_by_dataset = {dataset.name: dataset.types for dataset in datasets}
    untraced = _untraced_feature_sources(inputs.study_folder, roles)
    rows = []
    for target, predictors in roles.predictors.items():
        for dataset in datasets:
            lacking = [name for name in predictors if name not in dataset.columns]
            if (dataset.name == links.homes.get(target) and target in dataset.columns
                    and links.sources.keys() >= set(lacking)):
                if dataset.name not in prepare_files:
                    folder = inputs.study_folder / dataset.name
                    prepare_files[dataset.name] = read_run_file(folder / RUN_FILE)
                count = _planned_feature_count(
                    dataset, prepare_files[dataset.name], roles, requests, target,
                    left_out=(untraced.get(dataset.name, set())
                              | unread.barred_by_graph.get(target, set())),
                    linked_types={name: types_by_dataset[links.sources[name]][name]
                                  for name in lacking},
                )
                rows.append({"target": target, "dataset": dataset.name, "features": count})
                break
    if not rows:
        return
    caption = ("These counts estimate the new model columns from defaults and requests in "
               "columns.features. The counts exclude features awaiting a Decision. Date and "
               "history checks and your Decisions can change what Explore adds.")
    if links.sources:
        caption += (" A number column read from another dataset can also add a flag for the "
                    "rows where it is missing, which isn't counted here.")
    artifact = ArtifactData(id=FEATURE_COUNTS_ID, kind="table", title="Planned features",
                            caption=caption, n=len(rows), data=pd.DataFrame(rows))
    counts = ", ".join(f"{count_of(row['features'], 'planned feature')} for {row['target']}"
                       for row in rows)
    proposal = result.proposals[0]
    result.proposals[0] = dataclasses.replace(
        proposal, evidence=f"{proposal.evidence} {counts}. {caption}",
        artifact_ids=[*proposal.artifact_ids, artifact.id],
    )
    result.artifacts.append(artifact)


def _untraced_feature_sources(study: Path, roles: _Roles) -> dict[str, set[str]]:
    """Read each named Derived set once and find columns lacking Raw Lineage."""
    untraced: dict[str, set[str]] = {}
    for name in roles.derived_sets:
        folder = study / name
        index = read_column_index(folder)
        clean_name = index.get("clean_dataset")
        if clean_name in roles.clean_datasets:
            lineage, _ = read_lineage(folder, allow_empty=True)
            traced = {entry.column for entry in lineage}
            missing = set(column_types_of(index)).difference(traced)
            untraced.setdefault(clean_name, set()).update(missing)
    return untraced


def _planned_feature_count(dataset: _Dataset, prepare: dict[str, object], roles: _Roles,
                           requests: dict[str, object], target: str, *,
                           left_out: set[str] | frozenset[str] = frozenset(),
                           linked_types: dict[str, str]) -> int:
    """Count available default and named outputs without materializing model columns.
    `linked_types` are the types of the Predictors read from other datasets, by name, and none
    is made from a column `left_out`."""
    training = dataset.in_training
    if not training.any():
        return 0
    date = prepare["split"]["date_column"]
    predictors = [name for name in roles.predictors[target]
                  if name not in left_out and name not in linked_types]
    groups = ((f"{name}_count",) for name in roles.grouping_columns
              if name != target and name in dataset.columns
              and name not in left_out
              and _observed_on_training(dataset.columns[name], training))
    outputs = chain(
        _calendar_feature_names(dataset, date, roles.period_columns, requests, training,
                                left_out),
        _predictor_feature_names(dataset, predictors, training),
        _linked_feature_names(linked_types),
        groups,
        _history_feature_names(dataset, _planned_history_unit(prepare), date, target,
                               requests.get("lags", []), training, left_out),
    )
    taken = set(dataset.types)
    planned = 0
    for names in outputs:
        if taken.isdisjoint(names):
            taken.update(names)
            planned += len(names)
    return planned


def _calendar_feature_names(dataset: _Dataset, date: str | None, periods: list[str],
                            requests: dict[str, object], training: np.ndarray,
                            left_out: set[str],
                            ) -> Iterator[tuple[str, ...]]:
    """List date parts, holidays, and paired-date columns with usable Training dates."""
    pairs = []
    for start, end in requests.get("date_pairs", []):
        if all(dataset.types.get(name) in DATE_TYPES and name not in left_out
               for name in (start, end)):
            pairs.append((start, end))
    paired = list(chain.from_iterable(pairs))
    dates = dict.fromkeys([date, *periods, *paired])
    for name in dates:
        kind = dataset.types.get(name)
        if (kind in DATE_TYPES and name not in left_out
                and _observed_on_training(dataset.columns[name], training)):
            for entry in features.FEATURE_CATALOG:
                if kind in entry.column_types and entry.default == "on":
                    yield (f"{name}_{entry.name.replace(' ', '_')}",)
            if requests.get("holidays") is not None:
                yield (f"{name}_holidays",)
    for start, end in pairs:
        usable = dataset.columns[start].notna().to_numpy() & training
        if _observed_on_training(dataset.columns[end], usable):
            yield (f"{start}_to_{end}_days",)


def _predictor_feature_names(dataset: _Dataset, predictors: list[str], training: np.ndarray
                             ) -> Iterator[tuple[str, ...]]:
    """List the per-Predictor defaults, reading one number column at a time."""
    for name in predictors:
        kind = dataset.types[name]
        if kind in MEASURE_TYPES:
            for _ in features.fit_features(
                    {name: dataset.columns[name].to_numpy()}, dataset.types, training,
                    missing_share=WAS_MISSING_SHARE):
                yield (f"{name}_was_missing",)
        if kind in FREQUENCY_TYPES:
            yield (f"{name}_frequency",)
        if kind == "ordinal" and _observed_on_training(dataset.columns[name], training):
            yield (f"{name}_ordered_code",)


def _linked_feature_names(linked_types: dict[str, str]) -> Iterator[tuple[str, ...]]:
    """List the defaults of each Predictor read from another dataset, by its type alone: its
    values aren't on the Target's rows yet, so a flag for missing ones isn't listed."""
    for name, kind in linked_types.items():
        if kind in FREQUENCY_TYPES:
            yield (f"{name}_frequency",)
        if kind == "ordinal":
            yield (f"{name}_ordered_code",)


def _history_feature_names(dataset: _Dataset, unit: str | None, date: str | None,
                           target: str, requested: list[str], training: np.ndarray,
                           left_out: set[str]) -> Iterator[tuple[str, ...]]:
    """List requested lag, rolling mean, and rolling count columns together."""
    if not requested or date not in dataset.columns or unit not in dataset.columns:
        return
    if not _has_earlier_training_row(dataset.columns[unit], dataset.columns[date], training):
        return
    for name in requested:
        if name != target and name not in left_out and dataset.types.get(name) in MEASURE_TYPES:
            rolling = [f"{name}_rolling_{day}d" for day in ROLLING_WINDOW_DAYS]
            yield (f"{name}_lag", *rolling, *(f"{stem}_count" for stem in rolling))


def _has_earlier_training_row(units: pd.Series, dates: pd.Series, training: np.ndarray) -> bool:
    """Recognize history candidates without sorting or replaying their windows."""
    eligible = training & units.notna().to_numpy() & dates.notna().to_numpy()
    by_unit = dates[eligible].groupby(units[eligible], observed=True, sort=False)
    return bool((by_unit.min() < by_unit.max()).any())


def _observed_on_training(column: pd.Series, training: np.ndarray) -> bool:
    """Whether at least one Training row has a value of this column."""
    return bool(np.any(column.notna().to_numpy() & training))


def _planned_history_unit(prepare: dict[str, object]) -> str | None:
    """Use the recorded Split Unit, falling back to an unambiguous saved setting."""
    for proposal in prepare["proposals"]:
        if proposal["id"] == SPLIT_PROPOSAL_ID and "unit_key" in proposal["change"]:
            return proposal["change"]["unit_key"]
    unit = prepare["split"]["unit_key"]
    if unit is None:
        keys = unit_keys_of(prepare)
        if len(keys) == 1:
            return keys[0]
    return unit


def _estimate_artifact(sizes: dict[str, float], study_folder: Path, workflow: str,
                       suite: dict[str, object], *, content: dict[str, object] | None = None
                       ) -> tuple[ArtifactData, str]:
    """Each step's counted operations at the run's `sizes` (`run_summary.sizes_of`),
    its share of the counted work, and its seconds at the median, lowest and highest
    historical rates for `workflow` in `study_folder`, or, before the Study has a finished
    run of it, at the rates the Toolbox ships (`run_summary.shipped_rates`), which its
    `RATES_FROM` column names. Projected work has its own column,
    an explore run's models step's naming the interaction fits of the Run file's `suite`
    (`_interaction_fits_text`). Shares and seconds are NaN when the counted total is zero.
    Returns the table's artifact and, second, the sentence comparing the run with earlier
    measured runs of its settings, which the Proposal says under the table."""
    operations = pd.Series(step_operations_of(workflow, sizes), dtype=float)
    history = earlier_rates(study_folder, workflow, EARLIER_RUNS)
    if history:
        rates = pd.DataFrame([run.rates for run in history],
                             columns=operations.index, dtype=float)
        per_step = pd.DataFrame(dict(zip(ESTIMATE_SECONDS,
                                         [rates.median(), rates.min(), rates.max()])))
    else:
        # Missing rates leave gaps. The Proposal estimates the steps the shipped rates cover.
        per_step = shipped_rates(workflow).reindex(operations.index)
    total = operations.sum()
    table = pd.DataFrame({"step": operations.index, "operations": operations,
                          "share": operations / (total or np.nan)})
    for column in ESTIMATE_SECONDS:
        seconds = (operations * per_step[column]).mask(operations == 0, 0.0)
        table[column] = seconds if total else np.nan
    table[RATES_FROM] = np.where(table["seconds"].notna(),
                                 STUDY_RUNS if history else REFERENCE_MACHINE, "")
    projected = projected_work_of(workflow, sizes)
    interaction_fits = _interaction_fits_text(suite)
    if workflow == "explore" and interaction_fits:
        projected[MODELS_STAGE] = " ".join(
            text for text in (projected.get(MODELS_STAGE, ""), interaction_fits) if text)
    if projected:
        table["projected_work"] = pd.Series(projected).reindex(table.index).fillna("")
    table = table.reset_index(drop=True)
    comparison = ("Analysis, graphs, assembly and verification are compared separately "
                  "when matching measurements are available. ")
    if content and "report" in content:
        comparison = component_estimate(_measured(history), content, workflow, sizes)
    if history:
        comparison += f"The latest run used for rates was {history[-1].folder.name}. "
    return ArtifactData(
        id=ESTIMATE_ARTIFACT_ID, kind="table", title="The Run plan's time estimate",
        caption="Operations is the rough count of work the plan can count for each step. "
                "Share is its share of that counted work. A count is empty when it needs "
                "a size known only during the run. Shares and seconds are empty when the "
                "counted total is zero. The seconds scale the counted operations by the "
                "median, lowest and highest rates from up to "
                f"{number_text(EARLIER_RUNS)} finished runs of this Workflow in the Study. "
                "Before the first run finishes, the Toolbox uses the rates it ships from "
                "the Runtime profile on the reference machine. The rates_from column names "
                "the source and is empty where a step has no seconds. "
                "Each rate is the step's observed elapsed seconds divided by its stated "
                "operations in that run. Missing step rates leave seconds empty."
                + (" The projected_work column describes extra work that may run. "
                   "Operations, shares and seconds cover the counted work only."
                   if projected else ""),
        n=len(table), data=table), comparison


def comparison_at_decision(folder: Path, content: dict[str, object]) -> str:
    """Use the current Report settings without changing any step's Checkpoint inputs."""
    workflow = content["workflow"]
    history = earlier_rates(folder.parent, workflow, EARLIER_RUNS + 1)
    earlier = [run for run in history if run.folder != folder]
    return component_estimate(_measured(earlier[-EARLIER_RUNS:]), content, workflow,
                              dataset_dimensions_of(content, folder.parent))


def _measured(history: list[EarlierRun]) -> list[tuple[EarlierRun, dict[str, object]]]:
    """Each earlier run with its published Report's metrics, empty before publication."""
    return [(run, report_metrics(run.folder)) for run in history]


def _add_search_plan(result: StepResult, suite: dict[str, object], sizes: dict[str, float],
                     roles: _Roles, datasets: list[_Dataset], study_folder: Path,
                     workflow: str, *, best_models: dict[str, list[str]] | None,
                     links: _PlannedLinks | None, barred_by_graph: dict[str, set[str]]) -> None:
    """Add the Search plan (`search_plan_artifact`) to the plan `result`, and what a search
    for each category of each Grouping column would cost (`_category_searches_artifact`), both
    named in its Proposal's evidence. No Target is searched by the categories of a column in
    its `barred_by_graph`."""
    counted = artifact_of(result, FEATURE_COUNTS_ID, missing_ok=True)
    planned_features = {}
    if counted is not None:
        planned_features = dict(zip(counted.data["target"], counted.data["features"],
                                    strict=True))
    rate = _latest_step_rate(study_folder, workflow)
    part_rows = _part_rows_of(roles, datasets)
    summary_lists = None if links is None else _summary_lists_by_target(links, datasets)
    shuffles_units = any(dataset.unit_keys for dataset in datasets)
    artifacts = [search_plan_artifact(
        suite, sizes, roles, datasets, rate, planned_features=planned_features,
        best_models=best_models, part_rows=part_rows, summary_lists=summary_lists,
        shuffles_units=shuffles_units)]
    evidence = (f"{artifacts[0].id} plans the search over the models' choices within its "
                "budget.")
    searches = _target_searches_of(
        suite, sizes, roles, datasets, planned_features=planned_features,
        best_models=best_models, part_rows=part_rows, summary_lists=summary_lists,
        shuffles_units=shuffles_units)
    by_category = _category_searches_artifact([each for each in searches if each.models],
                                              roles, datasets, rate, barred_by_graph)
    if by_category is not None:
        artifacts.append(by_category)
        evidence = (f"{evidence} {by_category.id} says what a search for each category of a "
                    "Grouping column would cost, which the Run file's suite.routing asks "
                    "for.")
    result.artifacts.extend(artifacts)
    plan = result.proposals[0]
    result.proposals[0] = dataclasses.replace(
        plan, artifact_ids=[*plan.artifact_ids, *(each.id for each in artifacts)],
        evidence=f"{plan.evidence} {evidence}")


def _part_rows_of(roles: _Roles, datasets: list[_Dataset]) -> dict[str, dict[str, float]]:
    """The Training and Validation rows that hold each Target of `roles`, by their names in the
    stated costs, in the first dataset holding it: the rows its search reads."""
    part_rows = {}
    for target in roles.predictors:
        holding = _holding(datasets, target)
        if holding:
            dataset = holding[0]
            has_target = dataset.columns[target].notna().to_numpy()
            part_rows[target] = {
                "n_tr": int(np.count_nonzero(has_target & dataset.in_training)),
                "n_v": int(np.count_nonzero(has_target & dataset.in_validation))}
    return part_rows


def _latest_step_rate(study_folder: Path, workflow: str) -> float | None:
    """The median of the steps' seconds per operation in `workflow`'s latest finished run in
    the Study `study_folder` (`earlier_rates`), the speed at which the Search plan says how
    long its fits should take; None with no such run or no step's rate. It changes no count.
    This run's own rate, once it has lines, is `run_summary.seconds_per_operation_of`."""
    rates = earlier_rates(study_folder, workflow, 1)
    if not rates:
        return None
    finite = [rate for rate in rates[-1].rates.values() if np.isfinite(rate)]
    if not finite:
        return None
    return float(np.median(finite))


class _SearchWork:
    """The Search plan's counts by stage, added up over every Target: the `options` tried, the
    model `fits` and the stated `operations`; and `summary_fits`, how many of the fits are on a
    list that adds a summary of a linked dataset's rows."""

    def __init__(self) -> None:
        self.options: dict[str, list[str]] = {}
        self.fits: dict[str, int] = {}
        self.operations: dict[str, float] = {}
        self.summary_fits = 0

    def add(self, stage: str, options: list[str], *, fits: int, operations: float) -> None:
        """Add one Target's work at `stage`, or, for the halving, every Target's."""
        stage_options = self.options.setdefault(stage, [])
        stage_options += [option for option in options if option not in stage_options]
        if options:
            self.summary_fits += (sum(option in SUMMARY_LISTS for option in options) * fits
                                  // len(options))
        self.fits[stage] = self.fits.get(stage, 0) + fits
        self.operations[stage] = self.operations.get(stage, 0.0) + operations

    def table(self) -> pd.DataFrame:
        """A row for each stage, its operations as its share of them all."""
        shares = search.split_allowance(1.0, self.operations)
        return pd.DataFrame({"stage": list(self.options),
                             "options": [", ".join(each) for each in self.options.values()],
                             "fits": list(self.fits.values()),
                             "relative_cost": list(shares.values())})


@dataclass(frozen=True, kw_only=True)
class _TargetSearch:
    """One Target's search as the Search plan counts it: the `models` it chooses among (none
    where every one is pinned, when only the `screens` run), the `stage_options` of its stages,
    and what their costs read: its `sizes`, its Predictors' types (`predictor_types`), its
    `made_features` and whether a shuffle moves whole Units (`shuffles_units`)."""

    target: str
    target_type: str
    models: list[str]
    screens: list[str]
    stage_options: dict[str, list[str]]
    sizes: dict[str, float]
    predictor_types: list[str | None]
    made_features: int
    budget: str | None
    shuffles_units: bool

    def add_to(self, work: _SearchWork) -> _PlannedHalving | None:
        """Add the search's stages and screens to `work`, and return its halving, which isn't
        added; None where it has no models."""
        if self.models:
            _add_target_stages(work, self.target_type, self.sizes, self.stage_options)
        _add_screens(work, self.screens, self.sizes, self.predictor_types,
                     shuffles_units=self.shuffles_units)
        if search.NEIGHBOUR_MODEL in self.models:
            _add_neighbour_stage(work, self.sizes,
                                 self.stage_options[search.PREDICTORS_STAGE],
                                 self.made_features)
        if not self.models:
            return None
        return _planned_halving(self.models, self.target_type, self.sizes, self.budget,
                                sum(len(options) for options in self.stage_options.values()))

    def operations_on(self, training: int, validation: int) -> float:
        """The stated operations of the same search on `training` and `validation` rows."""
        work = _SearchWork()
        smaller = dataclasses.replace(
            self, sizes=self.sizes | {"n_tr": training, "n_v": validation})
        halving = smaller.add_to(work)
        return sum(work.operations.values()) + (0.0 if halving is None else halving.operations)


def _target_searches_of(suite: dict[str, object], sizes: dict[str, float], roles: _Roles,
                        datasets: list[_Dataset], *, planned_features: dict[str, int] | None,
                        best_models: dict[str, list[str]] | None,
                        part_rows: dict[str, dict[str, float]] | None,
                        summary_lists: dict[str, list[str]] | None,
                        shuffles_units: bool) -> list[_TargetSearch]:
    """The search of each Target a dataset holds, from what `search_plan_artifact` reads."""
    pinned = suite.get("pin", {})
    searches = []
    for target, predictors in roles.predictors.items():
        holding = _holding(datasets, target)
        if not holding:
            continue
        target_type = holding[0].types[target]
        columns, column_types = _with_linked_predictors(holding[0], datasets, predictors)
        models = [name for name in _searched_models_of(suite)
                  if target_type in model_row(name).target_types
                  and (best_models is None or name in best_models[target]
                       or name in suite.get("add", []))]
        made_features = (planned_features or {}).get(target, 0)
        stage_options = {}
        if models:
            stage_options = _stage_options_of(
                suite, target_type, holding[0].columns[target], len(predictors), made_features,
                (summary_lists or {}).get(target, []),
                has_median_flag=_has_median_flag(holding[0], predictors))
        searches.append(_TargetSearch(
            target=target, target_type=target_type, models=models,
            screens=(list(SCREEN_METHODS) if models
                     else _pinned_screens_of(pinned, target_type)),
            stage_options=stage_options,
            sizes=(sizes | (part_rows or {}).get(target, {})
                   | _target_model_sizes(columns, column_types, target, predictors)),
            predictor_types=[column_types.get(name) for name in predictors],
            made_features=made_features, budget=suite.get("budget"),
            shuffles_units=shuffles_units))
    return searches


def _searched_models_of(suite: dict[str, object]) -> list[str]:
    """The models `suite` fits and doesn't pin. The search never tries the Bayesian network,
    which reads the graph's columns alone."""
    pinned = suite.get("pin", {})
    return [name for name in models_fitted_by(suite.get("add", []), suite.get("only"))
            if name not in pinned and name != bayesian_network.MODEL]


def search_plan_artifact(suite: dict[str, object], sizes: dict[str, float], roles: _Roles,
                         datasets: list[_Dataset], seconds_per_operation: float | None, *,
                         planned_features: dict[str, int] | None = None,
                         best_models: dict[str, list[str]] | None = None,
                         part_rows: dict[str, dict[str, float]] | None = None,
                         summary_lists: dict[str, list[str]] | None = None,
                         shuffles_units: bool = False) -> ArtifactData:
    """The Search plan, before anything runs: a row for each stage the search can try but the
    preparation's, whose fits turn on the list each model chooses (its options over every
    Target, two stand-in fits each, or kNN's own fit of each of its lists), and
    one for successive halving over the models `suite` fits and doesn't pin, each with its
    fits and its relative cost, its share of the search's stated operations at the run's
    `sizes`, never a clock estimate. Each Target's search has the whole budget, read as fits
    (`search.allowance_of`): the stages' fits are fixed, and halving tries the settings that
    what is left buys, drawn as the search draws them. `seconds_per_operation`, the latest
    finished run's, says only how long the work should take. `part_rows` gives the Training
    and Validation rows that hold each Target, the run's `sizes` where it isn't given.
    `planned_features` counts the
    Predictors each Target's rote features add, none where it isn't given; `best_models`
    names, where `suite.only` is "best", the models it fits for each Target beside those added;
    `summary_lists` names the lists that add a summary of a linked dataset's rows, by Target;
    and `shuffles_units` says whether a shuffle test moves whole Units."""
    work = _SearchWork()
    halvings = []
    searched: set[str] = set()
    for each in _target_searches_of(suite, sizes, roles, datasets,
                                    planned_features=planned_features, best_models=best_models,
                                    part_rows=part_rows, summary_lists=summary_lists,
                                    shuffles_units=shuffles_units):
        halving = each.add_to(work)
        if halving is not None:
            halvings.append(halving)
        searched |= set(each.models)
    work.add(MODELS_STAGE, [name for name in _searched_models_of(suite) if name in searched],
             fits=sum(each.fits for each in halvings),
             operations=sum(each.operations for each in halvings))
    table = work.table()
    return ArtifactData(
        id=SEARCH_PLAN_ID, kind="table", title="The Search plan",
        caption=_search_plan_caption(suite, work, halvings, seconds_per_operation),
        n=len(table), data=table)


def _category_searches_artifact(searches: list[_TargetSearch], roles: _Roles,
                                datasets: list[_Dataset],
                                seconds_per_operation: float | None,
                                barred_by_graph: dict[str, set[str]]) -> ArtifactData | None:
    """What each of `searches` would cost made by category too, for each Grouping column its
    dataset holds: a search for each category that has enough rows for one, and the one on all
    rows, as stated operations against that one's. None with no such column."""
    rows = []
    for each in searches:
        dataset = _holding(datasets, each.target)[0]
        one_search = each.operations_on(int(each.sizes.get("n_tr", 0)),
                                        int(each.sizes.get("n_v", 0)))
        for column in roles.grouping_columns:
            if (column == each.target or column not in dataset.columns
                    or column in barred_by_graph.get(each.target, ())):
                continue
            training, validation = _part_rows_by_category(dataset, column, each.target)
            # Categories of about one size are costed once, and counted.
            categories_by_size = Counter(zip(_to_two_figures(training).tolist(),
                                             _to_two_figures(validation).tolist(), strict=True))
            operations = one_search
            for (n_training, n_validation), categories in categories_by_size.items():
                operations += categories * each.operations_on(n_training, n_validation)
            minutes = np.nan
            if seconds_per_operation is not None:
                minutes = operations * seconds_per_operation / search.SECONDS_IN_A_MINUTE
            rows.append({"target": each.target, "grouping_column": column,
                         "categories": len(training), "searches": len(training) + 1,
                         "times_one_search": operations / one_search,
                         "expected_minutes": minutes})
    if not rows:
        return None
    return ArtifactData(
        id=CATEGORY_SEARCHES_ID, kind="table",
        title="What a search for each category would cost",
        caption=_category_searches_caption(searches[0].budget),
        n=len(rows), data=pd.DataFrame(rows))


def _category_searches_caption(budget: str | None) -> str:
    """What the columns of `CATEGORY_SEARCHES_ID` mean, where each search has the `budget`."""
    minutes = search.budget_text(search.allowance_of(budget).minutes)
    return ("What it takes to search each category of a Grouping column separately, in "
            "addition to the search on all rows. A run makes these searches for the one "
            "column that the Run file's suite.routing names, and otherwise searches all the "
            "rows together. categories counts those a run would search: each has at least "
            f"{FEWEST_TRAINING_ROWS:,} Training rows and one Validation row that hold the "
            "Target. For a yes/no Target, at least "
            f"{FEWEST_RARER_OUTCOMES} of those Training rows and one of those Validation rows "
            "have its rarer outcome. The all-rows model, the one the search on all rows ends "
            "with, serves any other it learned; it reads the column too, so a row whose "
            "category no Training row holds gets no prediction. Rows with no category count as "
            "one of their own. searches is one for each category counted and the one on "
            "all rows. "
            "times_one_search is how many times the work of the one search on all rows they "
            "all take together, so 3 is three times its work. Work is counted by the "
            "Toolbox's own formula for each step. Each stage of a search reads at most "
            f"{search.STAGE_TRAINING_ROWS:,} Training rows, so on a large dataset "
            "one category's search can take as long as the search on all rows, and n "
            "categories can add up to n times that search, on top of it. Each "
            f"search would have the whole budget, {minutes}, which guides how much it tries "
            "and never stops it, so expected_minutes can pass the budgets added up. "
            "expected_minutes is a rough figure, at the speed measured in this Workflow's "
            "latest finished run in the Study, and is empty before one has finished. "
            f"{SEARCH_BUDGET_ENTRY_TEXT}")


def _part_rows_by_category(dataset: _Dataset, column: str, target: str
                           ) -> tuple[np.ndarray, np.ndarray]:
    """The Training and the Validation rows that hold the `target`, in each category of `column`
    that a run would search (`branch.why_unsupported`). A row with no category is in none."""
    codes = _codes_without_names_of(dataset.columns[column])
    training, validation, unsupported = category_rows_and_support_of(
        codes, int(codes.max(initial=-1)) + 1, dataset.columns[target],
        in_training=dataset.in_training, in_validation=dataset.in_validation,
        is_yes_no=dataset.types[target] == YES_NO_TYPE)
    is_searched = unsupported == ""
    return training[is_searched], validation[is_searched]


def _to_two_figures(counts: np.ndarray) -> np.ndarray:
    """Each of `counts` to two significant figures, so that the many categories of about one
    size are costed once."""
    steps = 10 ** np.maximum(np.floor(np.log10(np.maximum(counts, 1))) - 1, 0).astype(np.int64)
    return np.rint(counts / steps).astype(np.int64) * steps


def _search_plan_caption(suite: dict[str, object], work: _SearchWork,
                         halvings: list[_PlannedHalving],
                         seconds_per_operation: float | None) -> str:
    """The Search plan's caption: the budget of `suite` and the fits it reads as, how long the
    planned work should take at `seconds_per_operation`, what the rows of `work` are, and which
    rounds of the Targets' `halvings` make fits. Where every model is pinned, it says only that
    nothing is searched (`_pinned_caption`)."""
    minutes = None
    if seconds_per_operation is not None:
        minutes = (sum(work.operations.values()) * seconds_per_operation
                   / search.SECONDS_IN_A_MINUTE)
    if suite.get("pin") and not halvings:
        return _pinned_caption(suite, work, minutes)
    allowance = search.allowance_of(suite.get("budget"))
    preparation_sentence = ""
    if any(moves.can_straighten(model) for model in work.options[MODELS_STAGE]):
        preparation_sentence = ("Each model that can try its skewed number columns "
                                "straightened can take one or two more fits for each Target, "
                                "which have no row here and aren't counted. ")
    time_sentences = ""
    if minutes:
        time_sentences = _search_time_text(allowance.minutes, minutes, work, halvings)
    fits = number_text(allowance.fits)
    return (f"The search's budget is {search.budget_text(allowance.minutes)} for each Target. "
            f"The search reads it as {fits} fits, in every run and on "
            f"every computer. {time_sentences}"
            "One row for each stage the search can try, whose options two stand-in models "
            "try for each Target (the Target's explanatory model and a gradient "
            "boosting model), then one for successive halving over the models. Each "
            "row gives its options, its fits and its relative cost: its share of the "
            f"planned operations, as the stated costs count them. {_lists_text(work)}In "
            f"all, the plan makes {number_text(sum(work.fits.values()))} model fits. "
            "These are the fits the plan expects, and the search can make more or fewer. "
            "Where Predictor lists come out the same or empty, the stages make fewer fits and "
            "halving can try more settings. The count can also change where class balancing "
            "adds rows, where k-nearest neighbours fails its own check, or where a model can't "
            f"be fitted. {preparation_sentence}"
            "Halving tries as many settings of the models as the budget leaves after the "
            "stages, at least each model's default, so the plan can make more fits than a "
            "small budget's. The plan can make fewer fits than the "
            f"budget's {fits} for a Target, since a setting that makes a fit cost more than "
            "the model's default counts as more than one; a cheaper one counts as less. "
            f"{_halving_rounds_text(halvings)}"
            f"{SEARCH_BUDGET_ENTRY_TEXT}{_later_keys_note(suite)}{_search_rounds_note(suite)}")


def _pinned_caption(suite: dict[str, object], work: _SearchWork, minutes: float | None) -> str:
    """The Search plan's caption where `suite` pins every model: that nothing is searched, and
    how many `minutes` the screens in `work` should take, where that is known."""
    text = ("Every model is pinned, so nothing is searched: each is fitted with the choices "
            "that suite.pin gives it. A different suite.budget wouldn't change it. ")
    if search.PREDICTORS_STAGE in work.options:
        text = (f"{text}The predictors row is the work of the screens whose lists the pins "
                "name. ")
        if minutes:
            text = (f"{text}{MEASURED_SPEED_TEXT} that work should take "
                    f"{_expected_text(minutes)}, a rough figure read from one earlier run. ")
    return f"{text}{SEARCH_BUDGET_ENTRY_TEXT}{_later_keys_note(suite)}"


def _expected_text(minutes: float) -> str:
    """An expected time as a person reads it, to the nearest minute, or to the nearest hour
    from an hour up."""
    if minutes < 1:
        return "less than a minute"
    if round(minutes) < search.MINUTES_IN_AN_HOUR:
        return f"about {duration_text(round(minutes), 'minute')}"
    return f"about {duration_text(round(minutes / search.MINUTES_IN_AN_HOUR), 'hour')}"


def _search_time_text(budget: float, expected: float, work: _SearchWork,
                      halvings: list[_PlannedHalving]) -> str:
    """The Search plan caption's sentences on how many minutes `work` is `expected` to take,
    ending with a space, beside the minutes asked for: the `budget` of each Target searched,
    one for each of `halvings`. Where the two are far apart they name the setting to change."""
    asked = budget * len(halvings)
    asked_text = f"the {search.budget_text(budget)} asked for"
    if len(halvings) > 1:
        asked_text = (f"{search.budget_text(asked)} asked for: {search.budget_text(budget)} "
                      f"for each of the {number_text(len(halvings))} Targets searched")
    text = (f"{MEASURED_SPEED_TEXT} the work planned here should take "
            f"{_expected_text(expected)}, against {asked_text}. The time is a rough figure "
            "read from one earlier run. ")
    if expected > FAR_FROM_BUDGET * asked:
        return (f"{text}That is far more than the minutes asked for, and nothing stops it "
                f"early. {_shorter_search_text(work, halvings)}")
    if expected * FAR_FROM_BUDGET >= asked:
        return text
    text = f"{text}That is far less than the minutes asked for. "
    if any(each.has_settings for each in halvings):
        return (f"{text}Give a larger suite.budget to try more settings of the models that "
                "have any left to try. ")
    return (f"{text}A larger suite.budget wouldn't add to it, since none of the models "
            "searched has a setting to vary: add a model that has settings, such as "
            "gradient_boosting, to suite.add. ")


def _shorter_search_text(work: _SearchWork, halvings: list[_PlannedHalving]) -> str:
    """The Search plan caption's sentences on the setting that shortens the search most, ending
    with a space: one that skips the stages where they hold most of `work`, else one that
    leaves the `halvings` fewer candidates."""
    total = sum(work.operations.values())
    stages = total - work.operations[MODELS_STAGE]
    if stages > total / 2:
        return (f"The stages before halving hold {percent_text(stages / total)} of the work, "
                "and a smaller suite.budget wouldn't shorten them. To skip them, set "
                'suite.search to "off", which makes only the plain fits, or pin every model in '
                "suite.pin. ")
    if all(each.only_defaults for each in halvings):
        return ("A smaller suite.budget wouldn't shorten it, since halving already tries only "
                "each model's default: name fewer models in suite.only. ")
    return ("Give a smaller suite.budget to try fewer settings. That doesn't promise the time: "
            "the stages' fits and each model's default are made whatever the budget. ")


def _later_keys_note(suite: dict[str, object]) -> str:
    """The Search plan's sentence on the keys an explore run gives only its models step, so
    that changing one keeps every step before; "" where `suite` holds them."""
    if "pin" in suite and "interactions" in suite:
        return ""
    return (" The plan doesn't read suite.pin or suite.interactions, so that a change to "
            "either reruns explore from its models step only. It counts a pinned model as "
            f"searched, and plans for the default of {number_text(DEFAULT_INTERACTIONS)} "
            "interactions.")


def _search_rounds_note(suite: dict[str, object]) -> str:
    """The Search plan's sentences on what the search's rounds do at the Run file's
    `suite.rounds`."""
    level = suite.get("rounds", LATER_KEYS["section_keys"]["suite"]["rounds"])
    note = (f' suite.rounds is "{level}". It sets how much the search rules out, and is apart '
            "from successive halving's halving rounds.")
    if level == "off":
        return f"{note} Nothing is ruled out before or after the fits planned here."
    note = (f"{note} Before each Target's search, the Target gate checks whether two simple "
            "models show evidence of predicting it. Where they don't, the Report says that the "
            "evidence was weak, and the search runs anyway.")
    if level != "gate":
        note = (f"{note} After the fits, each model not shown to beat the baseline is dropped: "
                "it keeps its score but has no rank and no importance intervals.")
    if level == "shrink":
        note = (f"{note} The Predictors that no Predictor screen kept, and that no kept model "
                "was shown to need, then leave the "
                f"lists, and the search runs again, up to {SHRINK_CYCLES} cycles in all, "
                f"so it can make up to {SHRINK_CYCLES} times the fits planned here. Each cycle "
                "has the whole suite.budget as its allowance, so 90 minutes can become up to "
                f"{SHRINK_CYCLES} allowances of 90 minutes.")
    return f'{note} Set suite.rounds to "off" to search without these rounds.'


def _lists_text(work: _SearchWork) -> str:
    """The Search plan caption's sentences on the stages of Predictor lists in `work`, ending
    with a space: how they are counted, and what beside fits the predictors stage's cost
    holds; "" where there is none."""
    if search.PREDICTORS_STAGE not in work.options:
        return ""
    neighbour_sentence = ""
    if search.NEIGHBOUR_STAGE in work.options:
        neighbour_sentence = (f" The {search.NEIGHBOUR_STAGE} row is k-nearest neighbours' own "
                              "comparison of the lists, not the stand-ins', one fit each.")
    summary_sentence = ""
    if work.summary_fits:
        added = [name for name in work.options[search.PREDICTORS_STAGE]
                 if name in SUMMARY_LISTS]
        fitted = "for each Target, each stand-in fits each of these lists once"
        if search.NEIGHBOUR_STAGE in work.options:
            fitted = f"{fitted}, and k-nearest neighbours does too where it can be fitted"
        summary_sentence = (f" The lists {joined_as_list(added)} each add one kind of summary "
                            "of a linked dataset's rows to the last values, and "
                            f"{number_text(work.summary_fits)} of the plan's fits are on "
                            f"them: {fitted}.")
    return ("The plan counts as if no two Predictor lists came out the same, each for the "
            "Targets it applies to. The predictors row's cost also holds the work of the four "
            "screens that make "
            f"lists.{neighbour_sentence}{summary_sentence} ")


def interaction_options_of(count: int) -> list[str]:
    """The interactions stage's options where the screen keeps, or may keep, `count`: how many
    of the best to add."""
    options = ["0"]
    if count:
        options.append(str(DEFAULT_INTERACTIONS))
    if count > DEFAULT_INTERACTIONS:
        options.append(str(EXPANDED_INTERACTIONS))
    return options


def has_rare_class(counts: np.ndarray) -> bool:
    """Whether the smallest of the classes' row `counts` is under
    `augmentation.RARE_CLASS_SHARE` of the rows, so the class balance stage has methods to
    try."""
    return bool(counts.min() < RARE_CLASS_SHARE * counts.sum())


def _stage_options_of(suite: dict[str, object], target_type: str, values: pd.Series,
                      predictor_count: int, made_features: int, summary_lists: list[str], *,
                      has_median_flag: bool) -> dict[str, list[str]]:
    """Each stage's options the search can try for a Target of `target_type` with `values` and
    `predictor_count` Predictors, `made_features` rote features beside them, `summary_lists`,
    those of its lists that add a linked dataset's summary, and whether a number among them has
    a flag above its median (`has_median_flag`): two or more, as far as `suite` and the data say
    before the run. The missing values stage has none yet, and the flags at zero and those that
    count only together aren't counted."""
    not_tried = {search.PINNED_LIST}
    not_tried.update(name for name in SUMMARY_LISTS if name not in summary_lists)
    if target_type not in NUMBER_TYPES:
        not_tried.add(ELASTIC_NET_LIST)
    listed = [name for name in moves.stage_options_of(target_type)[search.PREDICTORS_STAGE]
              if name not in not_tried]
    kept = int(suite.get("interactions", DEFAULT_INTERACTIONS))
    options = {}
    if made_features:
        options["rote_features"] = ["off", "on"]
    if has_median_flag:
        options[moves.MEDIAN_FLAGS_STAGE] = ["off", "on"]
    if kept and predictor_count > 1:
        options["interactions"] = interaction_options_of(kept)
    options[search.PREDICTORS_STAGE] = listed
    methods = [method for method in OVERSAMPLING if method in suite.get("add", [])]
    if (methods and target_type in CHANCE_TYPES
            and has_rare_class(values.value_counts().to_numpy())):
        options[moves.CLASS_BALANCE_STAGE] = ["none", *methods]
    return options


def _has_median_flag(dataset: _Dataset, predictors: list[str]) -> bool:
    """Whether the search would offer a flag above the Training median of a number column of
    `dataset` among the `predictors`: one with moves.FEWEST_FLAGGED Training rows on each side,
    and more than two values, since a flag of a column of two says what the column does. The
    search also drops a flag that repeats another column, which is known only once the rows are
    made."""
    for name in predictors:
        if (dataset.types.get(name) not in NUMBER_TYPES
                or len(dataset.columns[name]) < 2 * moves.FEWEST_FLAGGED):
            continue
        values = numbers_of(dataset.columns[name])[dataset.in_training]
        cut = features.median_cut_of(values)
        if cut is None or len(np.unique(values[np.isfinite(values)])) <= 2:
            continue
        if moves.has_both_sides(features.flag_read_of(values, cut)):
            return True
    return False


def _stage_sizes_of(target_sizes: dict[str, float]) -> dict[str, float]:
    """A Target's sizes at the most Training rows a stage's fit reads."""
    return target_sizes | {"n_tr": min(target_sizes.get("n_tr", 0),
                                       search.STAGE_TRAINING_ROWS)}


def _pinned_screens_of(pinned: dict[str, dict[str, object]], target_type: str) -> list[str]:
    """The Predictor screens the search runs for a Target of `target_type` whose every model
    is `pinned`: those whose lists the pins of the models it fits name."""
    named = {pinned[model].get("predictors") for model in pinned
             if model_row(model).tier != OUT and target_type in model_row(model).target_types}
    return [screen for screen in SCREEN_METHODS if screen in named]


def _add_screens(work: _SearchWork, screens: list[str], target_sizes: dict[str, float],
                 types: list[str | None], *, shuffles_units: bool) -> None:
    """Add the stated operations of the Predictor `screens` for one Target, at its
    `target_sizes`, on Predictors of `types`, to the predictors stage in `work`. The
    number Predictors share one null of mutual information and each category has its own,
    unless whole Units are shuffled (`shuffles_units`), when every Predictor does."""
    if not screens:
        return
    nulls = len(types)
    if not shuffles_units:
        nulls = 1 + sum(kind in CHANCE_TYPES for kind in types)
    sizes = dict(target_sizes)
    # A run with no Split yet has no count of Training rows.
    sizes.setdefault("n_tr", 0)
    sizes["information_nulls"] = nulls
    work.add(search.PREDICTORS_STAGE, screens, fits=0, operations=sum(
        method_cost_of(SCREEN_METHODS[screen], sizes).operations for screen in screens))


def _add_neighbour_stage(work: _SearchWork, target_sizes: dict[str, float],
                         lists: list[str], made_features: int) -> None:
    """Add one Target's comparison of kNN's own Predictor lists to the Search plan's `work`: the
    predictors stage's `lists`, and the reduced one where the design, with `made_features`
    more columns, is wide."""
    # The design's terms count its constant, which kNN doesn't read.
    if target_sizes["q"] - 1 + made_features > NEIGHBOUR_COLUMNS_AS_IS:
        lists = [*lists, search.REDUCED_LIST]
    fit_cost = model_cost_of(search.NEIGHBOUR_MODEL, _stage_sizes_of(target_sizes), {})
    work.add(search.NEIGHBOUR_STAGE, lists, fits=len(lists),
             operations=len(lists) * fit_cost.operations)


def _add_target_stages(work: _SearchWork, target_type: str, target_sizes: dict[str, float],
                       target_options: dict[str, list[str]]) -> None:
    """Add one Target's stages, of `target_type`, to the Search plan's `work`: each of
    `target_options` fitted by both stand-ins on the stages' Training sample, at the Target's
    `target_sizes`."""
    stage_sizes = _stage_sizes_of(target_sizes)
    stand_ins = {EXPLANATORY_ROWS[target_type]: {},
                 search.TREE_STAND_IN: search.TREE_STAND_IN_SETTINGS}
    option_cost = sum(model_cost_of(stand_in, stage_sizes, settings).operations
                      for stand_in, settings in stand_ins.items())
    for stage, stage_options in target_options.items():
        work.add(stage, stage_options, fits=len(stage_options) * len(stand_ins),
                 operations=len(stage_options) * option_cost)


@dataclass(frozen=True, kw_only=True)
class _PlannedHalving:
    """One Target's successive halving as the Search plan counts it: its `fits` and stated
    `operations` over the rounds, what each round is charged (`halving.round_charges`),
    whether its candidates are `only_defaults`, one for each model, and whether any of its
    models `has_settings` to vary."""

    fits: int
    operations: float
    charges: tuple[float, ...]
    only_defaults: bool
    has_settings: bool


def _planned_halving(models: list[str], target_type: str, target_sizes: dict[str, float],
                     budget: str | None, stage_options: int) -> _PlannedHalving:
    """The halving of one Target of `target_type` over `models`, at its `target_sizes`: the
    candidates `budget` buys after the stages' `stage_options` options, as the search draws
    them (`halving.search_candidates_of`), and the fits their rounds make. Which candidates go
    on isn't known yet, so a later round's fits cost the candidates' average."""
    # A run with no Split yet has no count of Training rows, and a fit on none has no cost.
    training = max(1, int(target_sizes.get("n_tr", 0)))
    validation = target_sizes.get("n_v", 0)

    def stated_cost(model: str, settings: dict[str, int | float | str],
                    rows: int) -> StatedCost:
        return model_cost_of(model, target_sizes | {"n_tr": rows}, {model: settings})
    charges = round_charges(training, validation)
    round_rows = [min(training, rows) for rows in RUNG_TRAINING_ROWS]
    candidates = search_candidates_of(
        models, {}, stated_cost=stated_cost,
        bought=search.candidates_bought(budget, stage_options, sum(charges), len(models)),
        first_rows=round_rows[0], kernel_rows=training,
        kernel_first_rows=round_rows[0] if target_type in CHANCE_TYPES else None)
    fits = round_fits_of(len(candidates), training, validation)
    operations = 0.0
    for made, rows in zip(fits, round_rows, strict=True):
        if made:
            operations += made * float(np.mean([
                stated_cost(each.model, each.settings, rows).operations
                for each in candidates]))
    return _PlannedHalving(fits=sum(fits), operations=operations, charges=charges,
                           only_defaults=len(candidates) <= len(models),
                           has_settings=any(SETTINGS[model] for model in models))


def _halving_rounds_text(halvings: list[_PlannedHalving]) -> str:
    """The Search plan caption's sentence on how the rounds of the Targets' `halvings` count
    fits (`_rounds_text`), ending with a space; "" where there is none."""
    if not halvings:
        return ""
    if len({_rounds_text(each.charges) for each in halvings}) > 1:
        return ("Halving goes in rounds, each keeping the best candidates of the one before. "
                "For some Targets a later round uses the same rows as round 1, so the plan "
                "counts no fit there. ")
    return f"{_rounds_text(halvings[0].charges)} "


def _rounds_text(charges: tuple[float, ...]) -> str:
    """The Search plan caption's sentence on how halving's rounds count fits, by each round's
    `charges`: a round charged nothing reads an earlier round's rows again."""
    if all(charges):
        return "Halving fits a candidate again at each round it reaches."
    free = [number_text(number) for number, charge in enumerate(charges, start=1) if not charge]
    rounds = f"round {free[0]}" if len(free) == 1 else f"rounds {joined_as_list(free)}"
    return (f"Halving goes in rounds, each keeping the best candidates of the one before. Here "
            f"{rounds} {'uses' if len(free) == 1 else 'use'} the same rows as round 1, so the "
            "plan counts no fit there.")


def _estimate_sentence(estimate: pd.DataFrame) -> str:
    """What the Proposal says of the time estimate `estimate`: the time the run should take,
    or each step's share of the work where it can't say; nothing where no step's operations
    can be counted before the run. Ends with a space, as a sentence among the evidence's."""
    counted = estimate.dropna(subset=["operations"]).sort_values("share", ascending=False)
    if counted.empty:
        return ""
    if counted["share"].isna().all():
        return ("The Run plan counted zero operations in total, so it gives no shares or "
                "time estimate. ")
    left_out = ""
    whose = "this run"
    if len(counted) < len(estimate):
        uncounted = estimate.loc[estimate["operations"].isna(), "step"].tolist()
        needs = "needs" if len(uncounted) == 1 else "need"
        why = (f"the other {count_of(len(uncounted), 'step')} {needs} sizes known only during "
               "the run.")
        if MODELS_STEP in uncounted:
            why = "the model steps aren't estimated yet, and they take most of the time."
        left_out = (f"Of the run's time, this counts {number_text(len(counted))} of "
                    f"{count_of(len(estimate), 'step')}; {why} ")
        whose = (f"the {number_text(len(counted))} of this run's "
                 f"{count_of(len(estimate), 'step')} it can count")
    extra = ""
    if "projected_work" in estimate:
        extra = " Extra work is shown in the projected_work column."
    estimated = estimate_text(estimate)
    shares = ", ".join(f"{step}: {percent_text(share)} of the work counted"
                       for step, share in zip(counted["step"], counted["share"]))
    by_cost = f"The shares use rough operation counts at this run's sizes ({shares})."
    unrated = ", ".join(counted.loc[counted["seconds"].isna(), "step"])
    if estimated is None:
        return f"{left_out}{_no_total_sentence(counted, whose)} {by_cost}{extra} "
    if estimated == CANT_ESTIMATE:
        return (f"{left_out}The Run plan {estimated}. For {whose}, the slowest historical "
                f"rates give more than {number_text(MOST_RATE_SPREAD)} times the estimate at "
                f"the fastest rates. {by_cost}{extra} ")
    return left_out + _rates_sentence(estimated, whose, unrated, extra,
                                      shipped=is_from_shipped_rates(estimate))


def _no_total_sentence(counted: pd.DataFrame, whose: str) -> str:
    """Why the Run plan gives no total time for its `counted` steps, `whose` it counts: the
    steps no seconds per operation is known for, or that none is known for any."""
    unrated = counted["seconds"].isna()
    if not unrated.all():
        steps = ", ".join(counted.loc[unrated, "step"])
        return (f"No seconds per operation is known for {steps}, so the Run plan gives no "
                "total; the table gives seconds for the other steps only.")
    return ("Neither this Workflow's finished runs in the Study nor the rates the Toolbox "
            "ships give a seconds per operation for its counted steps, so the Run plan can't "
            f"estimate the time for {whose}.")


def _rates_sentence(estimated: str, whose: str, unrated: str, extra: str, *,
                    shipped: bool) -> str:
    """How the Proposal explains its time estimate and the rates used, then `extra`, what it
    says of any extra work."""
    has_range = estimate_has_range(estimated)
    middle = "The middle multiplies" if has_range else "It multiplies"
    if not shipped:
        spread = ", and the range runs from its fastest to its slowest" if has_range else ""
        return (f"The Run plan estimates {estimated} for {whose}. {middle} each step's "
                "operations by the median of its seconds per operation in this Workflow's "
                f"last finished runs in the Study (up to {number_text(EARLIER_RUNS)})"
                f"{spread}.{extra} ")
    no_rate = f" The shipped rates have none for {unrated}." if unrated else ""
    spread = ("; the range runs from the fastest to the slowest of that profile's measured "
              "runs, a spread, not a confidence interval and not a range for this computer"
              if has_range else "")
    return (f"For {whose}, the Run plan estimates {estimated}. {middle} each step's "
            "operations by the median of its seconds per operation in the Runtime profile, "
            f"measured on the reference machine{spread}.{no_rate} A slower "
            "or busier computer takes longer. The Study holds no finished run of this "
            f"Workflow yet; once it does, its runs' rates replace these.{extra} ")


def _sections_words(section_count: int, roles: _Roles, workflow: str) -> str:
    """How many sections the plan lists for how many Targets, such as "3 sections for 1
    Target"; an effects run's says it adds one for "reached the end", which the plan doesn't
    list, as only the run knows whether it is estimated."""
    sections = count_of(section_count, "section")
    targets = count_of(len(roles.predictors), "Target")
    if workflow != "effects":
        return f"{sections} for {targets}"
    return (f"{sections} for the Objective's {targets}, and one for \"{REACHED_THE_END}\" "
            "where the run estimates it")


def counted_caption(workflow: str) -> str:
    """The counted plan table's caption: what each count means, in this Workflow."""
    if workflow == "effects":
        return _effects_caption()
    fits = ("model_fits counts the times each model is fitted: once on every row for a "
            "Target alone, and once for each group that meets the floors. A group below "
            "them uses the Target's overall model, so 0 means every group does.")
    if workflow not in MODEL_WORKFLOWS:
        fits = ("model_fits counts the times the always-run models are fitted, only to find "
                "Leads: once in a Target's own section when the Target is a number or a yes "
                "or no and the run names a Grouping column, and 0 otherwise. A group's "
                "section reads that one fit, so it shows 0.")
    grid = ""
    if workflow in TEST_GRID_WORKFLOWS:
        grid = ("test_grid_cells counts the Predictor and Target pairs the test grid tests, "
                "in a Target's own section. ")
    return ("Each section the Report will have, in each Clean dataset holding its columns: "
            "the rows and Units it reads where its Target is present, and its groups. A "
            f"group meets the floors with {_floors_words()}. {grid}{fits} A count is empty "
            "where the run finds the groups itself (a date Period column, whose Periods the "
            "run finds) or, for Units, where there is no Unit key. A section whose column "
            "the checks refuse doesn't run until the Run file changes.")


def _effects_caption() -> str:
    """An effects run's counted plan caption: it tests no grid and sets no floors, and
    estimates within every Segment of a column the drawn Causal graphs allow."""
    return ("Each section the Report will have, in each Clean dataset holding its columns: "
            "the rows and Units it reads where its Target is present, and its groups. "
            "model_fits counts the times each Node's model is fitted, under each Causal graph: "
            "once on every row for a Target's own section, with no Grouping column, and once "
            "for each Segment, however small, of a column that a graph you drew allows for any "
            "exposure. It is 0 for a column that no graph you drew allows, and a graph the "
            "search found has no Segments estimated. test_grid_cells and "
            "groups_meeting_floors are empty: an effects run tests no grid of Predictor and "
            "Target pairs, and sets no floors. "
            f'Its section for "{REACHED_THE_END}" isn\'t listed, as only the run knows whether '
            "it is estimated. A count is empty where the run finds the groups itself (a date "
            "Period column, whose Periods the run finds) or, for Units, where there is no Unit "
            "key. A section whose column the checks refuse doesn't run until the Run file "
            "changes.")


def _added_target_sentence(workflow: str) -> str:
    """The sentence naming a Target the run adds to the Objective's, with a space before it:
    an effects run's "reached the end"; empty for any other run."""
    if workflow != "effects":
        return ""
    return (f' An effects run also adds "{REACHED_THE_END}" as a Target: whether each Unit '
            "reached the Node that holds the Targets, estimated beside the first Target where "
            "some Units did and some didn't.")


def _floors_words() -> str:
    """The floors, in words."""
    return (f"{FLOOR_ROWS} rows and {FLOOR_UNITS} Units in the Validation part, where models "
            "are ranked")


def _holds_section(dataset: _Dataset, section: _Section) -> bool:
    """Whether `dataset` holds every column the section reads."""
    named = [section.target, section.grouping_column, section.period_column]
    return all(column is None or column in dataset.columns for column in named)


def _counted_section_row(section: _Section, dataset: _Dataset, roles: _Roles,
                         workflow: str, never_estimated_within: set[str]) -> dict[str, object]:
    """One section's row in one dataset: what it makes and its counts, among the rows where
    its Target is present. An effects run fits no model by a column of
    `never_estimated_within`."""
    row = _section_row(section, workflow, dataset.name)
    present = dataset.columns[section.target].notna().to_numpy()
    row["rows"] = int(present.sum())
    row["units"] = _unit_count(dataset, present)
    groups = _section_groups(dataset, section, present)
    is_target_section = _section_kind(section) == "target"
    row["groups"] = None
    row["groups_meeting_floors"] = None
    if groups is not None:
        row["groups"] = int((groups.rows > 0).sum())
        row["groups_meeting_floors"] = int(_meets_floors(groups).sum())
    row["test_grid_cells"] = 0
    if is_target_section and workflow in TEST_GRID_WORKFLOWS:
        row["test_grid_cells"] = len(roles.predictors[section.target])
    if workflow == "effects":
        row["test_grid_cells"] = None
        row["groups_meeting_floors"] = None
        row["model_fits"] = _effects_model_fits(is_target_section, row["groups"])
        if never_estimated_within & {section.grouping_column, section.period_column}:
            row["model_fits"] = 0
    elif workflow == "periods" and is_target_section:
        row["model_fits"] = int(_fits_models_for_leads(dataset, roles, section.target))
    elif workflow == "explore" and section.period_column is not None:
        row["model_fits"] = 0
    else:
        row["model_fits"] = _model_fits(workflow, is_target_section,
                                        row["groups_meeting_floors"])
    return row


def _detectable_of(section: _Section, dataset: _Dataset, roles: _Roles,
                   level: float) -> dict[str, float | None]:
    """A Target section's `DETECTABLE_COLUMNS`: the difference in the Target's mean that a
    two-sided test at confidence `level` finds 80% of the time on its Validation rows, where
    models are ranked and Segments read, and on the fewest Validation rows any group of the
    run's Grouping columns holds, its smallest Segment. Each is read from the Target's
    standard deviation in Training, so the plan never looks at the rows it will judge. None
    for any other section, a Target that isn't a number or a yes/no, or no rows to read."""
    empty = dict.fromkeys(DETECTABLE_COLUMNS)
    target = section.target
    if _section_kind(section) != "target" or dataset.types[target] not in SPREAD_TYPES:
        return empty
    values = numbers_of(dataset.columns[target])
    present = ~np.isnan(values)
    training = values[present & dataset.in_training]
    if training.size < 2:
        return empty
    spread = float(np.std(training, ddof=1))
    validation = present & dataset.in_validation
    every_row = int(validation.sum())
    fewest = every_row
    for column in roles.grouping_columns:
        if column in dataset.columns:
            codes = _codes_without_names_of(dataset.columns[column])
            counted = np.bincount(codes[validation & (codes >= 0)])
            if (counted > 0).any():
                fewest = min(fewest, int(counted[counted > 0].min()))

    def detectable(rows: int) -> float | None:
        if rows == 0:
            return None
        return detectable_difference_of(normal_reach_of(level) * spread / np.sqrt(rows),
                                        level=level)

    return dict(zip(DETECTABLE_COLUMNS, (detectable(every_row), detectable(fewest)),
                    strict=True))


def _detectable_sentence(rows: list[dict[str, object]], level: float) -> str:
    """What the plan says of each Target's detectable differences at confidence `level`,
    after a space, or "" where none was read."""
    every, segment = DETECTABLE_COLUMNS
    sentences = [f" {row['target']}'s detectable difference, from Training's spread with "
                 f"each row counted as independent: a two-sided test at "
                 f"{level_text(level)} confidence on its Validation rows would find a shift "
                 f"of {number_text(row[every])} in its mean from a fixed value "
                 f"{percent_text(DETECTABLE_POWER)} of the time, and on the rows of the "
                 f"smallest group of any Grouping column one of {number_text(row[segment])}; "
                 "a smaller one could be missed."
                 for row in rows if row.get(every) is not None]
    return "".join(sentences)


def _model_fits(workflow: str, is_target_section: bool,
                groups_meeting_floors: int | None) -> int | None:
    """How many times each model is fitted for a section other than a periods Target's (which
    `_fits_models_for_leads` counts): none in a Workflow that fits no models for it, as
    periods' other sections; once on every row for a Target
    alone; once for each group that meets the floors by a column, unknown where the run finds
    the groups itself."""
    if workflow not in MODEL_WORKFLOWS:
        return 0
    if is_target_section:
        return 1
    return groups_meeting_floors


def _effects_model_fits(is_target_section: bool, groups: int | None) -> int | None:
    """How many times an effects run fits each Node's model for a section: once on every row
    for a Target alone, and once for each Segment, however small; unknown
    where the run finds the groups itself."""
    if is_target_section:
        return 1
    return groups


def _fits_models_for_leads(dataset: _Dataset, roles: _Roles, target: str) -> bool:
    """Whether a periods run fits the always-run models of `target` in `dataset`, once, to
    find Leads: where the Target is a number or a yes or no, and the dataset holds a Grouping
    column the run names."""
    has_grouping = any(column in dataset.columns for column in roles.grouping_columns)
    return has_grouping and dataset.types[target] in LEADS_MODEL_TYPES


def _section_row(section: _Section, workflow: str, dataset: str | None) -> dict[str, object]:
    """A section's row of the plan table, before its counts."""
    return {"section": _section_name(section), "target": section.target,
            "grouping_column": section.grouping_column,
            "period_column": section.period_column, "clean_dataset": dataset,
            "makes": MAKES[workflow][_section_kind(section)]}


def _section_groups(dataset: _Dataset, section: _Section,
                    present: np.ndarray) -> _Groups | None:
    """The section's groups among the rows `present`: one for a Target alone, each value of
    its Grouping or Period column, or each pair of the two. None where a Period column is a
    date, whose Periods the run itself finds."""
    period = section.period_column
    if period is not None and dataset.types[period] in DATE_TYPES:
        return None
    by = [column for column in (section.grouping_column, period) if column is not None]
    if not by:
        codes = np.zeros(dataset.rows, dtype=np.int64)
        return _groups_of(dataset, codes, ["every row"], present)
    codes, names = _codes_of(dataset.columns[by[0]])
    for column in by[1:]:
        more_codes, more_names = _codes_of(dataset.columns[column])
        codes, names = _crossed(codes, names, more_codes, more_names)
    return _groups_of(dataset, codes, names, present)


def _codes_without_names_of(series: pd.Series) -> np.ndarray:
    """Each row's value as a code, -1 where it is missing, as `_codes_of` gives them, with no
    text made of the values a coded column's codes stand for."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return series.cat.codes.to_numpy().astype(np.int64)
    return _codes_of(series)[0]


def _codes_of(series: pd.Series) -> tuple[np.ndarray, list[str]]:
    """Each row's value as a code, -1 where it is missing, and the values the codes stand
    for. A coded column's codes are read as they are stored."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return _codes_without_names_of(series), [str(level) for level in series.cat.categories]
    codes, values = pd.factorize(series)
    return codes.astype(np.int64), [str(value) for value in values]


def _crossed(codes: np.ndarray, names: list[str], more_codes: np.ndarray,
             more_names: list[str]) -> tuple[np.ndarray, list[str]]:
    """The groups of two codings crossed, one for each pair of a group of each, -1 where
    either is missing."""
    crossed = codes * len(more_names) + more_codes
    crossed[(codes < 0) | (more_codes < 0)] = -1
    crossed_names = []
    for name in names:
        for more in more_names:
            crossed_names.append(f"{name}, {more}")
    return crossed, crossed_names


def _groups_of(dataset: _Dataset, codes: np.ndarray, names: list[str],
               present: np.ndarray) -> _Groups:
    """The rows and Units of each group, among the rows `present` whose group is known, in
    all and in the Validation part."""
    counted = present & (codes >= 0)
    in_validation = counted & dataset.in_validation
    return _Groups(names=names, rows=np.bincount(codes[counted], minlength=len(names)),
                   units=_units_by_group(dataset, codes, len(names), counted),
                   validation_rows=np.bincount(codes[in_validation], minlength=len(names)),
                   validation_units=_units_by_group(dataset, codes, len(names), in_validation))


def _units_by_group(dataset: _Dataset, codes: np.ndarray, group_count: int,
                    counted: np.ndarray) -> np.ndarray | None:
    """How many Units each group holds among the rows `counted`, or None with no Unit key. A
    Unit seen in two groups counts in each."""
    if dataset.unit_codes is None:
        return None
    with_unit = counted & (dataset.unit_codes >= 0)
    pairs = np.unique(codes[with_unit] * dataset.unit_count + dataset.unit_codes[with_unit])
    return np.bincount(pairs // dataset.unit_count, minlength=group_count)


def _unit_count(dataset: _Dataset, present: np.ndarray) -> int | None:
    """How many Units the rows `present` hold, or None with no Unit key."""
    if dataset.unit_codes is None:
        return None
    unit_codes = dataset.unit_codes
    return int(np.unique(unit_codes[present & (unit_codes >= 0)]).size)


def _meets_floors(groups: _Groups) -> np.ndarray:
    """Whether each group meets the floors in the Validation part; with no Unit key, the rows
    alone."""
    meets = groups.validation_rows >= FLOOR_ROWS
    if groups.validation_units is not None:
        meets &= groups.validation_units >= FLOOR_UNITS
    return meets


def _column_groups(dataset: _Dataset, column: str) -> _Groups:
    """Each value of `column` as a group, over every row of the dataset."""
    codes, names = _codes_of(dataset.columns[column])
    return _groups_of(dataset, codes, names, np.ones(dataset.rows, dtype=bool))


def _groups_artifact(roles: _Roles, datasets: list[_Dataset], total_rows: int,
                     workflow: str) -> ArtifactData:
    """The table of each Grouping column's groups, with their rows and Units, in all and in
    the Validation part, and whether each meets the floors."""
    rows = []
    for dataset in datasets:
        for column in roles.grouping_columns:
            if column in dataset.columns:
                rows += _group_rows(dataset, column)
    data = pd.DataFrame(rows, columns=["clean_dataset", "grouping_column", "group", "rows",
                                       "units", "validation_rows", "validation_units",
                                       "meets_floors"])
    counts = ["rows", "units", "validation_rows", "validation_units"]
    data[counts] = data[counts].astype("Int64")
    floors = (f"A group meets the floors with {_floors_words()}; one below them uses the "
              "overall model.")
    if workflow == "effects":
        floors = ("An effects run estimates within a group however small it is, so it sets no "
                  "floors: meets_floors says only whether a group would meet an explore "
                  f"run's, {_floors_words()}.")
    caption = (f"Each group of each Grouping column: its rows and Units, in all and in the "
               f"Validation part. {floors} A Unit seen in two groups counts in each. Units "
               "are empty where there is no Unit key.")
    return ArtifactData(id=GROUPS_ARTIFACT_ID, kind="table", title="The Run plan's groups",
                        caption=caption, n=total_rows, data=data)


def _group_rows(dataset: _Dataset, column: str) -> list[dict[str, object]]:
    """One row of the groups table for each group of `column` that holds a row."""
    groups = _column_groups(dataset, column)
    meets = _meets_floors(groups)
    rows = []
    for number, name in enumerate(groups.names):
        if groups.rows[number] == 0:
            continue
        rows.append({"clean_dataset": dataset.name, "grouping_column": column, "group": name,
                     "rows": int(groups.rows[number]),
                     "units": _count_or_none(groups.units, number),
                     "validation_rows": int(groups.validation_rows[number]),
                     "validation_units": _count_or_none(groups.validation_units, number),
                     "meets_floors": bool(meets[number])})
    return rows


def _count_or_none(counts: np.ndarray | None, number: int) -> int | None:
    """The count at `number`, or None where nothing is counted."""
    if counts is None:
        return None
    return int(counts[number])


def _plan_artifact(rows: list[dict[str, object]], n: int, caption: str) -> ArtifactData:
    """The plan's table: one row per section, with what it makes and its counts, whole
    numbers or empty."""
    columns = ["section", "target", "grouping_column", "period_column", "clean_dataset",
               "makes", *COUNTS, *DETECTABLE_COLUMNS]
    data = pd.DataFrame(rows, columns=columns)
    data[list(COUNTS)] = data[list(COUNTS)].astype("Int64")
    data[list(DETECTABLE_COLUMNS)] = data[list(DETECTABLE_COLUMNS)].astype(float)
    return ArtifactData(id=PLAN_ARTIFACT_ID, kind="table", title="The Run plan",
                        caption=caption, n=n, data=data)


# The counted checks


def _counted_checks(roles: _Roles, datasets: list[_Dataset],
                    workflow: str) -> tuple[list[str], list[str]]:
    """Every check, counted from the datasets: Refuse and Warn sentences, in the order the Run
    file names the columns. A refused Grouping column isn't warned about too; nor, in an
    effects run, which sets no floors, are groups below them."""
    refusals = _missing_column_refusals(roles, datasets)
    missing = set(_missing_columns(roles, datasets))
    warnings = []
    for column in roles.grouping_columns:
        if column in missing:
            continue
        refusal = _grouping_refusal(column, roles, datasets)
        if refusal is not None:
            refusals.append(refusal)
            continue
        for dataset in _holding(datasets, column):
            warnings += _grouping_warnings(column, dataset, workflow)
    for column in roles.period_columns:
        if column in missing:
            continue
        refusal = _period_column_refusal(column, datasets)
        if refusal is not None:
            refusals.append(refusal)
    return refusals, warnings


def _holding(datasets: list[_Dataset], column: str) -> list[_Dataset]:
    """The datasets that hold `column`."""
    return [dataset for dataset in datasets if column in dataset.columns]


def _missing_columns(roles: _Roles, datasets: list[_Dataset]) -> list[str]:
    """The columns the Run file names a role for that no dataset holds."""
    return [column for column in _role_columns(roles) if not _holding(datasets, column)]


def _missing_column_refusals(roles: _Roles, datasets: list[_Dataset]) -> list[str]:
    """A refusal for each column the Run file names a role for that no dataset holds."""
    names = " or ".join(dataset.name for dataset in datasets)
    refusals = []
    for column in _missing_columns(roles, datasets):
        refusals.append(f"{column} is named as a {_role_of(column, roles)}, but it isn't a "
                        f"column of {names}, nor of a Derived set the Run file names. Check "
                        "its spelling against the Clean dataset's columns.")
    return refusals


def _role_of(column: str, roles: _Roles) -> str:
    """The first role the Run file names `column` for."""
    if column in roles.predictors:
        return "Target"
    for target, columns in roles.time_to_event.items():
        if column in columns:
            return f"column of the Target {target}"
    if column in roles.grouping_columns:
        return "Grouping column"
    return "Period column"


def _grouping_refusal(column: str, roles: _Roles, datasets: list[_Dataset]) -> str | None:
    """Why `column` can't be a Grouping column in the first dataset that rules it out, or
    None: a Target, made from a Target's Raw data, the Unit key, or an identifier."""
    if column in roles.predictors:
        return _target_refusal(column)
    for dataset in _holding(datasets, column):
        made_from_target = _made_from_target_refusal(column, roles, dataset)
        if made_from_target is not None:
            return made_from_target
        if column in dataset.unit_keys:
            return (f"{column} can't be a Grouping column: it is the Unit key of "
                    f"{dataset.name}, which names each Unit, so each group would be a single "
                    "Unit. Remove it from the Run file's grouping_columns.")
        identifier = _identifier_refusal(column, dataset)
        if identifier is not None:
            return identifier
    return None


def _target_refusal(column: str) -> str:
    """The refusal of a Target used as a Grouping column."""
    return sentence_of("run_plan", "target_grouping", column=column)


def _made_from_target_refusal(column: str, roles: _Roles, dataset: _Dataset) -> str | None:
    """The refusal of a Grouping column made from the same Raw data column as a Target, by
    the dataset's Lineage, or None."""
    raw_columns = set(raw_columns_of(dataset.lineage, column))
    for target in roles.predictors:
        if target not in dataset.columns:
            continue
        shared = sorted(raw_columns & set(raw_columns_of(dataset.lineage, target)))
        if shared:
            return (f"{column} can't be a Grouping column: it is made from the same Raw data "
                    f"as the Target {target} ({', '.join(shared)}, by the Lineage of "
                    f"{dataset.name}), so grouping by it would let the Target explain itself. "
                    "Remove it from the Run file's grouping_columns.")
    return None


def _identifier_refusal(column: str, dataset: _Dataset) -> str | None:
    """The refusal of an identifier used as a Grouping column, or None. Prepare's type
    Decision settles the column's name, so here only its type and its values count: an
    identifier by type, or a different value on nearly every row."""
    if dataset.types[column] == "identifier":
        return (f"{column} can't be a Grouping column: prepare typed it as an identifier, "
                "which names single rows or Units, so its groups would be single rows or "
                "Units, too small to rank models in. Remove it from the Run file's "
                "grouping_columns; a column of a few dozen categories, such as a site or a "
                "region, groups well.")
    codes = _codes_without_names_of(dataset.columns[column])
    known = codes[codes >= 0]
    values = int(known.size)
    distinct = int(np.unique(known).size)
    # Asked under no name, since only the values count here, as the docstring says.
    if values == 0 or not is_identifier("", distinct / values, values):
        return None
    return (f"{column} can't be a Grouping column: it has a different value on nearly every "
            f"row ({count_of(distinct, 'value')} in {count_of(values, 'row')} of "
            f"{dataset.name}, at least {percent_text(NEARLY_UNIQUE_SHARE)} "
            "different), as an identifier does, so its groups would "
            "be a row or two each. Remove it from the Run file's grouping_columns; a column "
            "of a few dozen categories, such as a site or a region, groups well.")


def _period_column_refusal(column: str, datasets: list[_Dataset]) -> str | None:
    """The refusal of a Period column that is neither a date nor a Period set's column, in
    the first dataset holding it, or None."""
    for dataset in _holding(datasets, column):
        is_date = dataset.types[column] in DATE_TYPES
        if not is_date and column not in dataset.period_set_columns:
            what_it_is = sentence_of("run_plan", "typed", type=dataset.types[column],
                                     dataset=dataset.name)
            return _period_refusal(column, what_it_is)
    return None


def _period_refusal(column: str, what_it_is: str) -> str:
    """The refusal of a Period column that `what_it_is` says isn't a date, such as "is
    tagged number"."""
    return sentence_of("run_plan", "period_refused", column=column, what_it_is=what_it_is)


def _grouping_warnings(column: str, dataset: _Dataset, workflow: str) -> list[str]:
    """The warnings about a Grouping column in one dataset: a number column, more than 50
    levels, groups below the floors (but in an effects run, which sets none), and one level
    holding over 95% of the rows."""
    groups = _column_groups(dataset, column)
    present = groups.rows > 0
    levels = int(present.sum())
    warnings = []
    if dataset.types[column] in MEASURE_TYPES:
        warnings.append(_number_warning(column, levels))
    if levels > MANY_LEVELS:
        warnings.append(f"{column} has {count_of(levels, 'level')} in {dataset.name}, "
                        "more than "
                        f"{MANY_LEVELS}: too many groups to read one by one. To group by its "
                        'largest levels with the rest put together as "other", accept '
                        f"prepare's Proposal top_levels:{column} and export the Clean dataset "
                        "again.")
    below = present & ~_meets_floors(groups)
    if below.any() and workflow != "effects":
        warnings.append(_floors_warning(column, dataset, groups, below))
    all_rows = int(groups.rows.sum())
    largest = int(np.argmax(groups.rows))
    if all_rows > 0 and groups.rows[largest] > LARGEST_LEVEL_SHARE * all_rows:
        share = groups.rows[largest] / all_rows
        share_text = percent_text(share)
        rest_text = percent_text(1 - LARGEST_LEVEL_SHARE)
        warnings.append(f"{column}'s level {groups.names[largest]} holds {share_text} of the "
                        f"rows in {dataset.name}, so the other groups together hold under "
                        f"{rest_text}, and comparisons between groups lean on the one large "
                        "group.")
    return warnings


def _number_warning(column: str, levels: int | None) -> str:
    """The warning about a number column used as a Grouping column, with its count of values
    when it is known."""
    values = sentence_of("run_plan", "each_value")
    if levels is not None:
        values = sentence_of("run_plan", "each_of_its_values", levels=number_text(levels))
    return sentence_of("run_plan", "number_grouping", column=column, values=values)


def _floors_warning(column: str, dataset: _Dataset, groups: _Groups,
                    below: np.ndarray) -> str:
    """The warning about the groups below the floors, naming the first few with their rows
    and Units in the Validation part."""
    numbers = np.flatnonzero(below)
    named = []
    for number in numbers[:GROUPS_NAMED]:
        counts = count_of(int(groups.validation_rows[number]), "row")
        if groups.validation_units is not None:
            counts = f"{counts}, {count_of(int(groups.validation_units[number]), 'Unit')}"
        named.append(f"{groups.names[number]} ({counts})")
    if numbers.size > GROUPS_NAMED:
        named.append(f"and {number_text(numbers.size - GROUPS_NAMED)} more")
    floors = (f"{_floors_words()} (several Units, so that no one Unit makes up a group's "
              "score)")
    if groups.validation_units is None:
        floors = (f"{FLOOR_ROWS} rows in the Validation part, where models are ranked "
                  f"({dataset.name} has no Unit key, so Units aren't counted)")
    uses = "these use the overall model rather than models of their own"
    if numbers.size == 1:
        uses = "it uses the overall model rather than models of its own"
    return (f"{column} has {count_of(int(numbers.size), 'group')} in {dataset.name} below "
            f"the floors of {floors}, so {uses}: {'; '.join(named)}.")


# The Segments an effects run won't estimate


def _segment_exposures_of(run_file: dict[str, object], study_folder: Path,
                          roles: _Roles) -> list[_SegmentExposure]:
    """Each exposure the run can estimate under each Causal graph the Run file names, with each
    Grouping and Period column, and whether the estimate is made within it."""
    found = []
    for version in run_file["inputs"]["causal_graphs"]:
        graph = read_causal_graph(study_folder, version)
        exposures = []
        for node in graph.nodes:
            exposures += [(node.name, exposure) for exposure in node.exposures]
        for node_name, exposure in exposures:
            try:
                adjustment = adjustment_set(graph, node_name, exposure)
            except Refused:
                # The run's adjustment-sets step says why this one has no estimate at all.
                continue
            if adjustment.why_not_estimable is not None:
                continue
            columns = [*roles.grouping_columns, *roles.period_columns]
            for column in columns:
                rule = ""
                ruled_out = ruled_out_by(graph, adjustment, column)
                if ruled_out is not None:
                    rule, _ = ruled_out
                found.append(_SegmentExposure(graph=version, exposure=exposure, column=column,
                                              ruled_out_by=rule,
                                              is_searched=is_searched(graph)))
    return found


def _columns_never_estimated_within(segment_exposures: list[_SegmentExposure]) -> set[str]:
    """The columns within which no exposure is estimated under any graph."""
    columns = {pair.column for pair in segment_exposures}
    return columns - {pair.column for pair in segment_exposures
                      if not (pair.ruled_out_by or pair.is_searched)}


def _not_estimated_within_sentences(segment_exposures: list[_SegmentExposure]) -> str:
    """Which exposures won't be estimated within which columns' Segments, a sentence for each
    rule, which gives that reason once, with every graph it holds under; and which graphs the
    search found, which have no Segment estimated. After a space; "" where every one will be."""
    sentences = []
    for rule, when in RULED_OUT_WHEN.items():
        ruled_out = [pair for pair in segment_exposures
                     if pair.ruled_out_by == rule and not pair.is_searched]
        if ruled_out:
            sentences.append(f"{when}, the run won't estimate within that column's Segments: "
                             f"{'; '.join(_ruled_out_texts(ruled_out))}.")
    if sentences:
        sentences.append("Such an estimate could show a difference the exposure doesn't make, "
                         "or hide one it does.")
    searched = list(dict.fromkeys(pair.graph for pair in segment_exposures
                                  if pair.is_searched))
    if searched:
        sentences.append(f"Under {joined_as_list(searched)}, which the graph search found, the "
                         "run estimates over every Unit only, and within no Segment.")
    if not sentences:
        return ""
    return f" {' '.join(sentences)}"


def _ruled_out_texts(ruled_out: list[_SegmentExposure]) -> list[str]:
    """Each exposure and column of `ruled_out` once, those alike joined, such as "temperature
    within reworked or grade, under causal-graph-1 and causal-graph-5"."""
    graphs = _values_by_key([((pair.column, pair.exposure), pair.graph) for pair in ruled_out])
    # Then the exposures that share a column and its graphs, and the columns that share both.
    exposures = _values_by_key([((column, joined_as_list(named)), exposure)
                                for (column, exposure), named in graphs.items()])
    columns = _values_by_key([((joined_as_list(named), under), column)
                              for (column, under), named in exposures.items()])
    return [f"{exposed} within {joined_as_list(named, 'or')}, under {under}"
            for (exposed, under), named in columns.items()]


def _values_by_key(pairs: list[tuple[tuple[str, str], str]]
                   ) -> dict[tuple[str, str], list[str]]:
    """The different values `pairs` gives each key, both in the order first given."""
    values: dict[tuple[str, str], list[str]] = {}
    for key, value in dict.fromkeys(pairs):
        values.setdefault(key, []).append(value)
    return values


# The leakage audit


def _leakage_of(inputs: StepInputs, workflow: str, offered: _Roles, roles: _Roles,
                datasets: list[_Dataset], links: _PlannedLinks | None) -> _Leakage:
    """The leakage audit of a run of `workflow`: `offered` are the Run file's roles, and `roles`
    those less each Predictor whose dataset `links` leaves out."""
    if workflow not in MODEL_WORKFLOWS:
        return _Leakage()
    times = _known_times_of(inputs.run_file, offered, datasets,
                            {dataset.name: dataset.in_training for dataset in datasets}, links)
    if workflow in LEAKAGE_REFUSAL_WORKFLOWS:
        refusals, checks = _drawn_child_refusals(inputs.run_file, inputs.study_folder, roles)
        return _Leakage(times=times, checks=[*checks, *times.checks],
                        found=bool(refusals) or times.has_later,
                        refusals=[*times.refusals, *refusals], warnings=times.warnings)
    proposed, checks = _explore_leakage(roles, datasets, links, times,
                                        confidence_of(inputs.run_file))
    return _Leakage(times=times, checks=[*checks, *times.checks],
                    found=bool(proposed.proposals) or times.has_later,
                    refusals=times.refusals, warnings=times.warnings, proposed=proposed)


def _explore_checks_not_run(target: str, why: str) -> list[_CheckRun]:
    """That neither check that only an explore run makes ran for `target`, and `why`."""
    return [_CheckRun(target=target, check=check, ran=False, why=why)
            for check in (SCORE_CHECK, CHILD_CHECK)]


def _has_node_measured_by(graph: CausalGraph, column: str) -> bool:
    """Whether a Node of `graph` is measured by `column`."""
    return any(column in columns_of(node) for node in graph.nodes)


def _drawn_child_refusals(run_file: dict[str, object], study_folder: Path, roles: _Roles
                          ) -> tuple[list[str], list[_CheckRun]]:
    """The refusals of Predictors measured by a child of their Target's Node in each Causal
    graph the Run file names, each once, and which leakage checks an effects plan makes."""
    graphs = [read_causal_graph(study_folder, version)
              for version in run_file["inputs"]["causal_graphs"]]
    refusals: dict[str, None] = {}
    checks = []
    for target, predictors in roles.predictors.items():
        checks += _explore_checks_not_run(
            target, "Only an explore run that fits models makes this check.")
        drawing = [drawn.version for drawn in graphs if _has_node_measured_by(drawn, target)]
        why = "No Causal graph that the Run file names has a Node measured by the Target."
        if drawing:
            why = f"The Predictors were looked up in {joined_as_list(drawing)}."
        checks.append(_CheckRun(target=target, check=DRAWN_CHECK, ran=bool(drawing), why=why))
        for drawn in graphs:
            refusals |= dict.fromkeys(finding.sentence for finding in child_of_target_findings(
                drawn, target=target, predictors=predictors))
    return list(refusals), checks


def _known_times_of(run_file: dict[str, object], roles: _Roles,
                    datasets: list[_Dataset] | list[LinkableDataset],
                    in_training: dict[str, np.ndarray], links: _PlannedLinks | None
                    ) -> _KnownTimes:
    """When each Predictor of each Target was known: by its link in `links`, else by what the
    Run file's `columns.known_times` names, compared with `effects.outcome_time_column` on the
    `in_training` rows of the Target's dataset. A date Predictor's own dates are compared too,
    whatever the Run file says of it. One that is later is refused, but for one that an explore
    run's Run file doesn't name, which is warned of. An effects plan has no `links`: it
    compares in every dataset that holds the dates."""
    named = {item["column"]: item["known_at"] for item in run_file["columns"]["known_times"]}
    outcome = run_file["effects"]["outcome_time_column"]
    known: dict[tuple[str, str], _KnownTime] = {}
    checks = []
    refusals: dict[str, None] = {}
    warnings = []
    by_link: set[str] = set()
    for target, predictors in roles.predictors.items():
        read_by_link = {} if links is None else _times_by_link(links, target)
        places = [dataset for dataset in datasets
                  if links is None or dataset.name == links.homes.get(target)]
        compared = []
        for column in predictors:
            if column in read_by_link:
                known[target, column] = read_by_link[column]
                by_link.add(column)
                continue
            holding = [dataset for dataset in places if column in dataset.types]
            time = _OwnTime(target=target, column=column, named=column in named,
                            known_at=named.get(column), outcome=outcome)
            entry = _own_time_of(time, holding, in_training)
            known[target, column] = entry
            if entry.refusal is not None:
                if time.named or links is None:
                    refusals[entry.refusal] = None
                else:
                    warnings.append(_later_warning_of(column, entry.refusal))
            if any(time.compared_in(holding, date) for date in time.dates):
                compared.append(column)
        checks.append(_date_check_of(target, compared, outcome))
    offered = set(chain.from_iterable(roles.predictors.values()))
    warnings += [f"columns.known_times names {column}, which isn't a Predictor of any Target, "
                 "so nothing reads that entry. Check the column's name, or take the entry out."
                 for column in named if column not in offered]
    warnings += [f"columns.known_times names {column}, which is read from another dataset by "
                 "its link, so nothing reads that entry. Name the date it was known as "
                 "known_at in the Run file's links.datasets instead."
                 for column in named if column in by_link]
    return _KnownTimes(by_predictor=known, checks=checks, refusals=list(refusals),
                       warnings=warnings)


def _later_warning_of(column: str, finding: str) -> str:
    """The warning of `column`, a date Predictor whose own dates are later than the outcome's
    and that the Run file doesn't name, from the `finding` that says so."""
    return (f"{finding} Only Training rows were compared. The run isn't refused, and uses "
            f"{column} unless you remove it. Find out when its values became known. If they "
            "were set before the outcome, as a due date is, you can keep it: give that as your "
            "reason. "
            "columns.known_times can't settle this: the plan refuses a date named there while "
            "its own values are later.")


def _times_by_link(links: _PlannedLinks, target: str) -> dict[str, _KnownTime]:
    """What is known of the time of each Predictor read from another dataset onto the rows of
    `target`, by its name."""
    reads = links.reads.get(links.homes.get(target, ""))
    if reads is None:
        return {}
    times = {}
    for read in reads.reads:
        entry = _KnownTime(known=FIXED, why=(
            f"The Run file says that the values of {read.link.dataset} never change, so no "
            "time is checked."))
        if read.known_at is not None:
            entry = _KnownTime(known=READ_BEFORE, why=_without_backticks(
                f"It is read from {read.link.dataset}, only where its {read.known_at_text}, is "
                f"before {reads.cutoff_text}, or on its day where either has no hour. The run "
                "counts the Training rows that rest on such a row."))
        times |= dict.fromkeys(read.columns, entry)
    for left_out in reads.left_out:
        times |= dict.fromkeys(left_out.columns, _KnownTime(
            known=NOT_KNOWN,
            why=f"The run goes on without it. {_without_backticks(left_out.why)}"))
    return times


@dataclass(frozen=True, kw_only=True)
class _OwnTime:
    """What says when `column`, a Predictor of `target` in the Target's own dataset, was known:
    whether `columns.known_times` names it (`named`), `known_at`, the date column named there,
    None for none, and `outcome`, the outcome's."""

    target: str
    column: str
    named: bool
    known_at: str | None
    outcome: str | None

    @property
    def dates(self) -> list[str]:
        """The columns that may date its values: itself, then the date named for it."""
        if self.known_at in (None, self.column):
            return [self.column]
        return [self.column, self.known_at]

    def compared_in(self, holding: list[_Dataset] | list[LinkableDataset], date: str
                    ) -> list[_Dataset] | list[LinkableDataset]:
        """Those of `holding` where `date`, one of `dates`, and the outcome's are both dates,
        which are compared there."""
        return [dataset for dataset in holding if self.outcome not in (None, self.column)
                and dataset.types.get(date) in DATE_TYPES
                and dataset.types.get(self.outcome) in DATE_TYPES]


def _own_time_of(time: _OwnTime, holding: list[_Dataset] | list[LinkableDataset],
                 in_training: dict[str, np.ndarray]) -> _KnownTime:
    """What is known of the time of `time`'s Predictor, from the datasets `holding` it."""
    column, known_at = time.column, time.known_at
    if not holding:
        return _KnownTime(known=NOT_KNOWN, why=(
            f"No dataset that the plan can read for {time.target} holds it."))
    for date in time.dates:
        refusal = _later_refusal_of(time, date, holding, in_training)
        if refusal is not None:
            return _KnownTime(known=KNOWN_LATER, why=refusal, refusal=refusal)
    if not time.named:
        return _KnownTime(known=NOT_KNOWN, why=NO_TIME_TEXT)
    if known_at is None:
        why = ("This rests on your word in the Run file's columns.known_times. No date was "
               "compared to check it.")
        if time.compared_in(holding, column):
            why = ("This rests on your word in the Run file's columns.known_times. "
                   f"{column} is later than {time.outcome} on no Training row, but that "
                   "doesn't show when it was recorded.")
        return _KnownTime(known=SAID_BEFORE, why=why)
    if not any(dataset.types.get(known_at) in DATE_TYPES for dataset in holding):
        names = joined_as_list([dataset.name for dataset in holding])
        return _KnownTime(
            known=NOT_SHOWN, why=f"Its named date, {known_at}, isn't a date column of {names}.",
            refusal=(f"The Run file's columns.known_times says that {column} was known at "
                     f"{known_at}, which isn't a date or a timestamp column of {names}. Name "
                     "one of its date columns, or use null and set before_outcome to true if "
                     f"you know that {column} was known before the outcome."))
    return _named_date_time_of(time, time.compared_in(holding, known_at), in_training)


def _later_refusal_of(time: _OwnTime, date: str,
                      holding: list[_Dataset] | list[LinkableDataset],
                      in_training: dict[str, np.ndarray]) -> str | None:
    """The refusal of `time`'s Predictor where its date column `date` is later than the
    outcome's on a Training row of a dataset in `holding`, None where it never is."""
    for dataset in time.compared_in(holding, date):
        findings = after_outcome_findings(
            dataset.columns, dataset.types, target=time.target, predictors=[time.column],
            outcome_time_column=time.outcome, in_training=in_training[dataset.name],
            named={time.column: date})
        if not findings:
            continue
        refusal = findings[0].sentence
        if time.named and date == time.column:
            refusal += (f" What columns.known_times says of {time.column} doesn't change this, "
                        "since its own dates are later.")
        return refusal
    return None


def _named_date_time_of(time: _OwnTime, places: list[_Dataset] | list[LinkableDataset],
                        in_training: dict[str, np.ndarray]) -> _KnownTime:
    """What `time`'s named date, never later than the outcome's in `places`, shows of when its
    Predictor was known."""
    known_at, outcome = time.known_at, time.outcome
    if not places:
        why = ("effects.outcome_time_column names no date to compare that with. Name the "
               "outcome's date there.")
        if outcome is not None:
            why = f"{outcome} isn't a date column beside it to compare that with."
        return _KnownTime(known=NOT_SHOWN, why=(
            f"The Run file says that it was known at {known_at}, but {why}"))
    before = sum(rows_known_before(dataset.columns[known_at], dataset.columns[outcome],
                                   in_training[dataset.name]) for dataset in places)
    rows = sum(int(np.count_nonzero(in_training[dataset.name])) for dataset in places)
    if before == rows:
        return _KnownTime(known=KNOWN_BEFORE, why=(
            f"The Run file says that it was known at {known_at}, which is before {outcome} on "
            "every Training row."))
    return _KnownTime(known=NOT_SHOWN, why=(
        f"The Run file says that it was known at {known_at}, which is before {outcome} on only "
        f"{number_text(before)} of {count_of(rows, 'Training row')}. On the rest, a date is "
        "missing or both fall on "
        "the same day or time."))


def _date_check_of(target: str, compared: list[str], outcome: str | None) -> _CheckRun:
    """Whether the date of any Predictor of `target` was compared with `outcome`."""
    if compared:
        why = (f"The date of {joined_as_list(compared)} was compared with {outcome} on the "
               "Training rows.")
    elif outcome is None:
        why = ("The Run file's effects.outcome_time_column names no outcome time to compare a "
               "date with. Explore and effects both read that key. Name a column in it where "
               "the data say when the outcome was known.")
    else:
        why = (f"No Predictor of the Target's own dataset has a date there to compare with "
               f"{outcome}.")
    return _CheckRun(target=target, check=DATE_CHECK, ran=bool(compared), why=why)


def _add_known_times(result: StepResult, run_file: dict[str, object], times: _KnownTimes,
                     leakage: _Leakage) -> None:
    """Add to the plan `result` what is known of each Predictor's time and which checks of
    `leakage` ran, named in its Proposal's evidence. What the Run file names is part of what its
    Decision answers, so a change to it is asked again."""
    rows = [{"Target": target, "Predictor": column, "Known": time.known, "Why": time.why}
            for (target, column), time in times.by_predictor.items()]
    listed = ArtifactData(
        id=KNOWN_TIMES_ID, kind="table", title="When each Predictor was known",
        caption=("What is known of when each Predictor's values were recorded. The plan reads "
                 "this from dates and from what the Run file says, never from how well a "
                 "Predictor scores. For each one not known, or not shown to be before the "
                 "outcome, check that you would have its value before the outcome, when you "
                 "need the prediction."),
        n=len(rows), data=pd.DataFrame(rows, columns=["Target", "Predictor", "Known", "Why"]))
    targets = dict.fromkeys(target for target, _ in times.by_predictor)
    targets |= dict.fromkeys(check.target for check in leakage.checks)
    order = {target: place for place, target in enumerate(targets)}
    check_rows = [{"Target": check.target, "Check": check.check,
                   "Ran": "yes" if check.ran else "no", "Why": check.why}
                  for check in sorted(leakage.checks, key=lambda check: order[check.target])]
    ran = ArtifactData(
        id=LEAKAGE_CHECKS_ID, kind="table", title="Which leakage checks ran",
        caption=("Leakage is a Predictor that gives its Target away. A Predictor with no "
                 "warning isn't shown to be safe: a check may not have run for its Target, and "
                 "a value recorded after the outcome can score too low to be noticed."),
        n=len(check_rows), data=pd.DataFrame(check_rows,
                                             columns=["Target", "Check", "Ran", "Why"]))
    result.artifacts.extend([listed, ran])
    named = {}
    for item in run_file["columns"]["known_times"]:
        named[item["column"]] = item["known_at"]
        if item["before_outcome"]:
            named[item["column"]] = SAID_BEFORE
    plan = result.proposals[0]
    result.proposals[0] = dataclasses.replace(
        plan, change=plan.change | ({"known_times": named} if named else {}),
        artifact_ids=[*plan.artifact_ids, listed.id, ran.id],
        evidence=(f"{plan.evidence} {listed.id} lists when each Predictor was known: "
                  f"{_times_counted_text(times)}. {_ran_text(leakage)} {ran.id} says which ran "
                  "for each Target, and why the others didn't. A Predictor with no warning "
                  "isn't shown to be safe."))


def _times_counted_text(times: _KnownTimes) -> str:
    """How many Predictors have a time that isn't known, isn't shown to be early or is late."""
    counts = Counter(time.known for time in times.by_predictor.values())
    counted = [f"{number_text(counts[NOT_KNOWN])} of the "
               f"{number_text(len(times.by_predictor))} listed "
               f"{'is' if counts[NOT_KNOWN] == 1 else 'are'} {NOT_KNOWN}"]
    counted += [f"{number_text(counts[known])} {'is' if counts[known] == 1 else 'are'} {known}"
                for known in (NOT_SHOWN, KNOWN_LATER) if counts[known]]
    return joined_as_list(counted)


def _ran_text(leakage: _Leakage) -> str:
    """Which checks of `leakage` ran for any Target, and whether they found a Predictor."""
    ran = dict.fromkeys(check.check for check in leakage.checks if check.ran)
    if not ran:
        return "No leakage check ran, so nothing here looked for a Predictor that gives its " \
               "Target away."
    names = joined_as_list([f"the {check}" for check in ran])
    found = "nothing"
    if leakage.found:
        found = ("at least one Predictor to look at, named in a refusal, a warning or a "
                 "leave-out Proposal")
    is_partial = any(check.check in ran and not check.ran for check in leakage.checks)
    where = " for at least one Target" if is_partial else ""
    return f"Of the leakage checks, {names} ran{where}, and found {found}."


def _explore_leakage(roles: _Roles, datasets: list[_Dataset], links: _PlannedLinks,
                     times: _KnownTimes, level: float) -> tuple[StepResult, list[_CheckRun]]:
    """Measure blankets and collect one leave-out Proposal per Target and Predictor, those read
    from other datasets among them, with which checks ran for each Target."""
    result = StepResult()
    checks: list[_CheckRun] = []
    found: list[Finding] = []
    by_name = {dataset.name: dataset for dataset in datasets}
    split_units: dict[str, np.ndarray | str | None] = {}
    with_links: dict[str, tuple[_Dataset, dict[str, str]]] = {}
    for target, predictors in roles.predictors.items():
        home = by_name.get(links.homes.get(target, ""))
        if home is None or target not in home.types:
            why = "No Clean dataset that the Run file names holds the Target."
            if target in roles.time_to_event:
                why = "This check doesn't read a time-to-event Target."
            checks += _explore_checks_not_run(target, why)
            continue
        read, names = home, {}
        if target in links.columns_by_target:
            if home.name not in with_links:
                with_links[home.name] = _with_linked_columns(home, datasets, links)
            read, names = with_links[home.name]
        findings, score_check = _one_column_check(home, read, names, target, predictors, level)
        if home.name not in split_units:
            try:
                split_units[home.name] = _blanket_units_of(home)
            except Refused as problem:
                split_units[home.name] = str(problem)
        children, child_check = _possible_child_check(
            result, read, {names.get(name, name): name for name in predictors}, target,
            split_units[home.name], level)
        findings += children
        checks += [score_check, child_check]
        by_column: dict[str, list[Finding]] = {}
        for finding in findings:
            by_column.setdefault(finding.column, []).append(finding)
        result.proposals.extend(_leave_out_proposal(group, times)
                                for group in by_column.values())
        found += findings
    if found:
        result.artifacts.append(_leakage_table(found))
    return result, checks


def _one_column_check(home: _Dataset, read: _Dataset, names: dict[str, str], target: str,
                      predictors: list[str], level: float) -> tuple[list[Finding], _CheckRun]:
    """What each Predictor of `target` alone gives away: its own dataset's on every row of
    `home`, and those in `names`, the name each linked one has by the name offered, on the rows
    of `read`."""
    if home.types[target] not in (YES_NO_TYPE, *MEASURE_TYPES):
        return [], _CheckRun(target=target, check=SCORE_CHECK, ran=False, why=(
            f"This score reads only a yes/no Target or a number, and {target} is a Target of "
            "classes."))
    findings = one_column_findings(
        home.columns, home.types, target=target,
        predictors=_predictors_held(home, target, predictors), in_training=home.in_training,
        in_validation=home.in_validation, unit_codes=home.unit_codes, level=level)
    linked = {name: names[name] for name in predictors if name in names}
    if linked:
        offered = {name: read.columns[column] for name, column in linked.items()}
        types = {name: read.types[column] for name, column in linked.items()}
        findings += one_column_findings(
            offered | {target: read.columns[target]}, types | {target: read.types[target]},
            target=target, predictors=list(linked), in_training=read.in_training,
            in_validation=read.in_validation, unit_codes=read.unit_codes, level=level)
    return findings, _CheckRun(
        target=target, check=SCORE_CHECK, ran=True,
        why=("Each Predictor alone was fitted on Training and scored on Validation."
             f"{_sampled_text(read)}"))


def _possible_child_check(result: StepResult, read: _Dataset, offered: dict[str, str],
                          target: str, units: np.ndarray | str | None, level: float
                          ) -> tuple[list[Finding], _CheckRun]:
    """The possible children of `target` that its Markov blanket suggests, with the blanket's
    evidence added to `result`. `offered` gives the name each Predictor was offered under by
    its name in `read`; `units` are the Units of its Clean dataset's rows, or why they can't
    be read."""
    def not_run(why: str) -> tuple[list[Finding], _CheckRun]:
        return [], _CheckRun(target=target, check=CHILD_CHECK, ran=False, why=why)

    if not all(name in read.types for name in offered):
        return not_run("Not every Predictor can be read onto the Target's rows.")
    if read.types[target] not in TARGET_TYPES:
        return not_run(f"The search doesn't read {target}, a Target of type "
                       f"{read.types[target]}.")
    if isinstance(units, str):
        _add_blanket_evidence(result, {}, read, target, offered, level, unavailable=units)
        return not_run(units)
    blanket = _explore_blanket_of(read, target, list(offered), level, units)
    _add_blanket_evidence(result, blanket.validation, read, target, offered, level)
    findings = possible_child_findings(
        target=target, source=read.name,
        child_evidence={offered[name]: evidence
                        for name, evidence in blanket.child_evidence.items()},
        column_sources={offered[name]: read.column_sources[name] for name in offered})
    unread = [f"{name} (type {read.types[column]})" for column, name in offered.items()
              if read.types[column] not in TARGET_TYPES]
    why = "A search on Training looked for Predictors that the Target may change."
    if unread:
        why += f" It didn't check {joined_as_list(unread)}, since it can't read such a type."
    return findings, _CheckRun(target=target, check=CHILD_CHECK, ran=True,
                               why=why + _sampled_text(read))


def _sampled_text(read: _Dataset) -> str:
    """That what `read` holds from other datasets was measured on a sample, "" where it holds
    every row."""
    if read.sampled is None:
        return ""
    return (" What is read from other datasets was checked on "
            f"{number_text(len(read.sampled))} of the {count_of(read.rows, 'row')}, drawn at "
            "random.")


def _leakage_table(findings: list[Finding]) -> ArtifactData:
    """The leakage audit's findings, one row each, that the leave-out Proposals cite."""
    rows = [{"Target": finding.target, "Column": finding.column, "Problem": finding.problem,
             "Finding": finding.sentence} for finding in findings]
    return ArtifactData(
        id=LEAKAGE_ARTIFACT_ID, kind="table", title="Predictors that may give a Target away",
        caption=("Each Predictor the leakage audit found may give its Target away, and what "
                 "it measured. The Run plan proposes leaving each one out of its Target's "
                 "Predictors."),
        n=len(rows), data=pd.DataFrame(rows, columns=["Target", "Column", "Problem",
                                                      "Finding"]))


def _blanket_units_of(dataset: _Dataset) -> np.ndarray | None:
    """Use the saved Split Units, or recover known Units from a legacy Clean dataset."""
    units = read_split_units(dataset.folder, dataset.rows)
    if units is not None:
        return units
    key, known = prepared_split_unit(dataset.prepare)
    keys = {} if key is None else open_clean_dataset(dataset.folder, [key])
    unresolved = key is None or key not in keys or keys[key].isna().any()
    if not known or (key is not None and key not in keys) or (
            unresolved and may_have_kept_copies(dataset.prepare)):
        refuse("The blanket needs the saved Unit groups for these rows. Export the Clean "
               "dataset again from Prepare to save them.")
    if key is None:
        return None
    return unit_codes_for(keys, key, dataset.rows)


def _explore_blanket_of(dataset: _Dataset, target: str, predictors: list[str],
                        level: float, units: np.ndarray | None) -> MarkovBlanket:
    """Find a Target's Training blanket among its offered measure and category Predictors."""
    candidates = [name for name in predictors if dataset.types[name] in TARGET_TYPES]
    names = [target, *candidates]
    columns = {name: numbers_of(dataset.columns[name]) for name in names}
    split = open_clean_dataset(dataset.folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    parts = {part: eligible_part_rows(split, part) for part in (TRAINING_PART, FLOOR_PART)}
    if dataset.sampled is not None:
        parts = {part: held[dataset.sampled] for part, held in parts.items()}
        units = None if units is None else units[dataset.sampled]
    nominal = [name for name in names if dataset.types[name] == "categorical"]
    training = graph_data.same_part_cross_products(
        columns, nominal=nominal, part="Training", level=level,
        rows=np.flatnonzero(parts[TRAINING_PART]),
        unit_codes=units)
    validation = graph_data.same_part_cross_products(
        columns, nominal=nominal, part="Validation", level=level,
        rows=np.flatnonzero(parts[FLOOR_PART]),
        unit_codes=units)
    return markov_blanket_of(training, validation, target=target, predictors=candidates)


def _add_blanket_evidence(result: StepResult,
                          measurements: dict[str, graph_data.PartialCorrelation],
                          dataset: _Dataset, target: str, offered: dict[str, str],
                          level: float, *, unavailable: str | None = None) -> None:
    """Save the Validation table and the actual pre-Decision sources it used. `offered` gives
    the name each Predictor was offered under by its name in `dataset`."""
    sources = {name: dataset.column_sources[name] for name in [target, *offered]
               if dataset.types[name] in TARGET_TYPES}
    table = _blanket_table(measurements, dataset.name, target, sources, level,
                           unavailable=unavailable)
    table = dataclasses.replace(table, caption=table.caption + _sampled_text(dataset))
    source_id = artifact_id_of(BLANKET_SOURCE, target)
    result.artifacts.extend([table, ArtifactData(
        id=source_id, kind="test result", title=f"Source of the Markov blanket for {target}",
        caption="Columns offered to the Training search before the Run plan Decisions.",
        n=table.n, data={"target": target, "clean_dataset": dataset.name,
                         "column_sources": sources, "selected_predictors": list(measurements),
                         "why_not_searched": unavailable})])
    _add_blanket_lineage(result, dataset, {name: offered[name] for name in measurements},
                         source_id)


def _add_blanket_lineage(result: StepResult, dataset: _Dataset, columns: dict[str, str],
                         source_id: str) -> None:
    """Keep the original column source even when Explore later picks another dataset. `columns`
    gives the name each was offered under, its own but for one read by a link."""
    by_source = {}
    for name, offered in columns.items():
        source = dataset.column_sources[name]
        raw = raw_columns_of(dataset.lineage, name)
        if offered != name:
            raw = [offered]
        elif source != dataset.name:
            if source not in by_source:
                folder = dataset.folder.parent / source
                by_source[source] = read_lineage(folder, allow_empty=True)[0]
            derived = by_source[source]
            raw = []
            if any(entry.column == name for entry in derived):
                raw = raw_columns_of([*dataset.lineage, *derived], name)
        if not raw:
            continue
        result.lineage_entries.append(LineageEntry(
            column=name, step=STEP, raw_columns=raw,
            reason=f"The blanket read this column from {source} before the Run plan Decisions",
            artifact_id=source_id, left_as_it_was=True))


def _blanket_table(measurements: dict[str, graph_data.PartialCorrelation], dataset: str,
                   target: str, sources: dict[str, str], level: float, *,
                   unavailable: str | None = None) -> ArtifactData:
    """Keep the Validation strengths, intervals, observation counts and measurement notes."""
    rows = []
    for name, measured in measurements.items():
        note = measured.why_not_testable or ""
        if measured.falls_below_threshold:
            note = "The Validation strength is below the search threshold."
        rows.append({"Column": name, "Strength": json_number_of(measured.strength),
                     "Interval low": json_number_of(measured.low),
                     "Interval high": json_number_of(measured.high),
                     "Validation rows": measured.rows, "Validation Units": measured.units,
                     "Note": note})
    count = max((measured.rows for measured in measurements.values()), default=0)
    derived = [f"{name} from {source}" for name, source in sources.items() if source != dataset]
    source = f"Source data for the blanket is {dataset}."
    if derived:
        source += f" It read {', '.join(derived)}."
    caption = _blanket_caption(source, level, measurements, unavailable)
    return ArtifactData(
        id=artifact_id_of(BLANKET_TABLE, target), kind="table",
        title=f"Markov blanket for {target}",
        caption=caption,
        n=count, data=pd.DataFrame(rows, columns=["Column", "Strength", "Interval low",
            "Interval high", "Validation rows", "Validation Units", "Note"]))


def _blanket_caption(source: str, level: float,
                     measurements: dict[str, graph_data.PartialCorrelation],
                     unavailable: str | None) -> str:
    """Explain the available blanket evidence and the Unit interval policy."""
    if unavailable is not None:
        return f"{source} {unavailable}"
    if not measurements:
        return f"{source} The Training search selected no Predictors for the blanket."
    caption = (f"{source} Strengths and {level_text(level)} confidence intervals on "
               "Validation. Each strength ranges from 0 to 1 and measures how closely the "
               "column and the Target are related after adjusting for the other selected "
               "columns. Each measurement uses eligible rows with values in every column "
               "it reads.")
    if any(value.units < value.rows for value in measurements.values()):
        caption += (" When a Unit contributes several rows, the interval keeps them together "
                    f"in {count_of(resamples_of(level), 'whole-Unit draw')} with seed "
                    f"{BLANKET_RESAMPLE_SEED}.")
    return caption


def _predictors_held(dataset: _Dataset, target: str, predictors: list[str]) -> list[str]:
    """The `predictors` of `target` the dataset holds, `target` itself never among them."""
    return [column for column in predictors if column in dataset.columns and column != target]


def _leave_out_proposal(findings: list[Finding], times: _KnownTimes) -> Proposal:
    """One Proposal to leave a column out, with every finding on it for this Target, and the
    question that no score answers: when its value was first available."""
    column, target = findings[0].column, findings[0].target
    proposal_id = f"{LEAVE_OUT_PREFIX}{target}:{column}"
    warn = []
    if any(finding.problem == TOO_GOOD for finding in findings):
        warn.append(f"{column} predicts {target} almost alone. That can be a real signal, or a "
                    f"value recorded with {target} or after it, and the score can't tell "
                    f"which. Decide it with your reason: accept to leave {column} "
                    f"out, or keep it by rejecting, saying why {column} is known before "
                    f'{target} is: run.decide("{proposal_id}", "reject", reason="...").')
    for finding in findings:
        if finding.problem != POSSIBLE_CHILD:
            continue
        warn.append(f"The Training search in {finding.source} flagged {column} as a possible "
                    f"child of {target}. It may leak {target}'s value. "
                    f"Accept to leave {column} out, or reject to keep it. Give your reason.")
    evidence = " ".join(finding.sentence for finding in findings)
    known = times.by_predictor[target, column].known
    question = (f"When was the value of {column} first available, before {target} was known or "
                "after? A good score can't answer that: an early reading can score as well as "
                f"one made after the outcome. {KNOWN_TIMES_ID} lists its time as: {known}.")
    if known in (NOT_SHOWN, KNOWN_BEFORE, SAID_BEFORE):
        question += (f" Naming a time for {column} in columns.known_times doesn't withdraw "
                     "this Proposal, since the plan can't check that what you named is right. "
                     "If you are sure of it, reject this and give that as your reason.")
    return Proposal(id=proposal_id, step=STEP, columns=[column],
                    change={"target": target, "leave_out": column},
                    evidence=(f"{evidence} {question} Accepting leaves {column} out of "
                              f"{target}'s Predictors in this run."),
                    artifact_ids=[LEAKAGE_ARTIFACT_ID], warn=warn)


# suite.only "best": the models of the latest finished run


@dataclass(frozen=True, kw_only=True)
class BestOfEarlierRun:
    """What `suite.only: "best"` fits: `models`, by Target, the best of each family in the top
    slots of the Target's leaderboards in the earlier run `run` (its folder's name), each by
    its Run file name, best first."""

    run: str
    models: dict[str, list[str]]


def models_offered_for(target_types: set[str]) -> list[str]:
    """The models the Toolbox has for Targets of `target_types`, by their Run file names, in
    the models table's order: every one that reads any of those types but the out models and
    the baseline, which every run fits."""
    return [row.name for row in MODELS if row.tier != OUT and row.name != BASELINE_ROW
            and target_types & set(row.target_types)]


def best_of_latest_run(run_file: dict[str, object], study_folder: Path) -> BestOfEarlierRun:
    """The models a run of the Run file `run_file` fits when its `suite.only` is "best": for
    each Target, the best of each family (all but the baseline, which every run fits) in the
    top `suite.leaderboard` slots, as that run set them, of each of the Target's leaderboards
    in the latest finished explore run in the Study `study_folder`, as its Data packet holds
    them. A run has finished once its Run summary is in its Data packet; the latest is the one
    that began last, by the start of its first step, not the one that finished last. Refused
    where the Study has no finished explore run, or where that run read other Targets, or
    other Predictors of a Target, than `run_file` names, each difference named, or where its
    Data packet holds no leaderboard of a Target."""
    folder = _latest_finished_run(study_folder, "explore")
    if folder is None:
        refuse(f'suite.only is "{BEST}", the best of each family of models in the latest '
               "finished explore run in the Study, and the Study has no finished explore run "
               "yet. Run once with suite.only null, which fits every model the run fits by "
               'default, or name the models in a list, such as ["ols", "gradient_boosting"].')
    earlier = read_run_file(folder / RUN_FILE)
    differences = _objective_differences(_roles_of(earlier).predictors,
                                         _roles_of(run_file).predictors)
    if differences:
        refuse(f'suite.only is "{BEST}", the best of each family of models in the latest '
               f"finished explore run in the Study, {folder.name}, and that run read other "
               "Targets or Predictors than this Run file names: "
               f"{'; '.join(differences)}. Make the Run file's objective.targets match that "
               "run's, or set suite.only to a list of models, or to null for every model the "
               "run fits by default.")
    targets = list(_roles_of(run_file).predictors)
    size = leaderboard_slots_of(earlier)
    models = {}
    for target in targets:
        boards = _leaderboard_files_of(folder / PACKET_FOLDER, target, targets)
        if not boards:
            refuse(f'suite.only is "{BEST}", and the latest finished explore run in the '
                   f"Study, {folder.name}, holds no leaderboard of {target} in its Data "
                   "packet to take the best of each family from. Run once with suite.only "
                   "null, or name the models in a list.")
        best = []
        for board in boards:
            best += _family_bests_in(board, size)
        models[target] = list(dict.fromkeys(best))
    return BestOfEarlierRun(run=folder.name, models=models)


def _latest_finished_run(study_folder: Path, workflow: str) -> Path | None:
    """The folder of the latest finished run of `workflow` in the Study `study_folder`, as
    `run_summary.earlier_rates` reads them, or None where none has finished."""
    started = []
    for folder in study_folder.glob(f"{RUN_PREFIX}-{workflow}-*"):
        files = packet_files_of(RUN_SUMMARY_ID, folder / PACKET_FOLDER)
        if not files:
            continue
        with files[0].open(encoding="utf-8", newline="") as handle:
            starts = [line["start"] for line in csv.DictReader(handle)]
        if starts:
            started.append((min(starts), folder))
    if not started:
        return None
    return max(started, key=lambda run: run[0])[1]


def _objective_differences(earlier: dict[str, list[str]],
                           now: dict[str, list[str]]) -> list[str]:
    """How the Targets and Predictors `now` names differ from those the earlier run read,
    `earlier`, each by Target, one phrase each; empty where they match."""
    differences = []
    only_earlier = [target for target in earlier if target not in now]
    only_now = [target for target in now if target not in earlier]
    if only_earlier:
        differences.append(f"Targets only that run read: {joined_as_list(only_earlier)}")
    if only_now:
        differences.append(f"Targets only this run names: {joined_as_list(only_now)}")
    for target in [target for target in now if target in earlier]:
        dropped = [name for name in earlier[target] if name not in now[target]]
        added = [name for name in now[target] if name not in earlier[target]]
        if dropped:
            differences.append(f"Predictors of {target} only that run read: "
                               f"{joined_as_list(dropped)}")
        if added:
            differences.append(f"Predictors of {target} only this run names: "
                               f"{joined_as_list(added)}")
    return differences


def _leaderboard_files_of(packet_folder: Path, target: str, targets: list[str]) -> list[Path]:
    """The files of the Target's leaderboards in the Data packet at `packet_folder`: its one
    leaderboard, or one for each of its classes, never another of `targets`' whose name starts
    with its own."""
    def stem_of(name: str) -> str:
        return artifact_id_of(LEADERBOARD_PREFIX, name).partition(":")[2]

    own = stem_of(target)
    longer = [stem_of(other) for other in targets
              if other != target and stem_of(other).startswith(f"{own}-")]
    found = []
    kind_folder = packet_folder / LEADERBOARD_PREFIX.partition(":")[0]
    for path in sorted(kind_folder.glob(f"{own}*.csv")):
        if path.stem != own and not path.stem.startswith(f"{own}-"):
            continue
        if any(path.stem == other or path.stem.startswith(f"{other}-") for other in longer):
            continue
        found.append(path)
    return found


def _family_bests_in(board_file: Path, size: int) -> list[str]:
    """The best of each family in the top `size` slots of the leaderboard written at
    `board_file`, by their Run file names, best first, all but the baseline: the models its
    `family_best` column marks (`segments.leaderboard_of`) in those slots."""
    with board_file.open(encoding="utf-8", newline="") as handle:
        marked = [FITTED_MODEL_NAME.match(line["model"])["row"]
                  for line in csv.DictReader(handle)
                  if line["family_best"] == "True" and int(line["slot"]) <= size]
    return [row for row in marked if row != BASELINE_ROW]


def _best_sentence(best: BestOfEarlierRun) -> str:
    """What a run whose suite.only is "best" fits, and from which run, in a sentence."""
    each = [f"for {target}, {joined_as_list(names)}" for target, names in best.models.items()]
    return (f'suite.only is "{BEST}", so the run fits the best of each family of models in '
            f"the top slots of each leaderboard of the latest finished explore run in the "
            f"Study, {best.run}, with the baseline every model is measured against: "
            f"{'; '.join(each)}.")


def _interaction_fits_text(suite: dict[str, object]) -> str:
    """The interaction fits an explore run's models step adds, read from its `suite`: for
    each Target, one fit of each of the `suite.interaction_models` compared models scoring
    best on Validation without interactions; "" where the plan isn't given that key or
    `suite.interactions` is 0, so no interaction is fitted."""
    if "interaction_models" not in suite or suite.get("interactions") == 0:
        return ""
    models = int(suite["interaction_models"])
    return (f"Up to {count_of(models, 'more fit')} for each Target, where the screen accepts "
            f"interactions: suite.interaction_models is {number_text(models)}, so only the "
            f"{number_text(models)} compared models scoring best on Validation without "
            "interactions are fitted again with them.")


def _add_interaction_models_sentence(result: StepResult, suite: dict[str, object],
                                     workflow: str) -> None:
    """Say in an explore plan's Proposal how many models the run fits with the accepted
    interactions, where the plan is given `suite.interaction_models`."""
    if workflow != "explore" or "interaction_models" not in suite:
        return
    plan = result.proposals[0]
    result.proposals[0] = dataclasses.replace(
        plan, evidence=f"{plan.evidence} suite.interaction_models is "
                       f"{number_text(suite['interaction_models'])}, so the run fits the "
                       "accepted interactions only for that many compared models, those "
                       "scoring best on Validation without them, or for every one where "
                       "fewer are compared.")


def _add_node_gains_sentences(result: StepResult, roles: _Roles, datasets: list[_Dataset],
                              links: _PlannedLinks | None) -> None:
    """Count in an explore plan's Proposal the fits that show what each Node adds, for each
    Target whose Predictors are in several datasets: one fewer than the datasets, since the
    model on them all is fitted already. A time-to-event Target has none, and a plan given
    no `links` is no explore plan."""
    if links is None:
        return
    held = {dataset.name: dataset.columns for dataset in datasets}
    sentences = []
    for target, home in links.homes.items():
        if target in roles.time_to_event:
            continue
        nodes = {home if name in held[home] else links.sources.get(name, home)
                 for name in roles.predictors[target]}
        if len(nodes) > 1:
            sentences.append(
                f"The run makes at most {count_of(len(nodes) - 1, 'more fit')} for {target} "
                "after its model is chosen, to show what each Node adds in turn. Here a Node "
                "is one dataset.")
    plan = result.proposals[0]
    result.proposals[0] = dataclasses.replace(plan, evidence=" ".join([plan.evidence,
                                                                  *sentences]))


# Plain sentences


def _units_sentence(datasets: list[_Dataset]) -> str:
    """Which Unit key the Units are counted by, in each dataset."""
    sentences = []
    for dataset in datasets:
        unit_keys = [key for key in dataset.unit_keys if key in dataset.columns]
        if unit_keys:
            sentences.append(f"Units are counted by {dataset.name}'s Unit key, "
                             f"{unit_keys[0]}.")
        else:
            sentences.append(f"{dataset.name} has no Unit key, so its Units aren't counted.")
    return " ".join(sentences)


def _checks_sentence(refusals: list[str], warnings: list[str]) -> str:
    """What the checks found, in a sentence or two."""
    if not refusals and not warnings:
        return "The checks of each column's role found no problem."
    sentences = []
    if refusals:
        sentences.append(f"It refuses {count_of(len(refusals), 'column role')}, so it can't be "
                         "accepted until the Run file is changed.")
    if warnings:
        sentences.append(f"It has {count_of(len(warnings), 'warning')}, and its Decision needs "
                         "your reason.")
    return " ".join(sentences)
