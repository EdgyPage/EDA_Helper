"""The moves explore's guided search tries (`moves.Move`), each with what it offers a branch and
why, what a model reads with it, and how a later step makes it again: missing values, rote
features, flags beside the columns, interactions, Predictor lists, class balance and
straightening. `steps_explore_search.MOVES` gives their order.
"""

from __future__ import annotations

from collections.abc import Container, Sequence
from dataclasses import asdict, replace
from itertools import chain

import numpy as np
import pandas as pd

from . import features, screens, search
from .artifacts import artifact_id_of, artifact_of
from .augmentation import OVERSAMPLING
from .branch import Branch
from .clean_dataset import TRAINING
from .fit_numbers import LIST_SCREEN
from .interactions import missed_by_each_alone_of, saved_interaction_of
from .links import NUMBER_SUMMARIES, SUMMARY_LISTS
from .model_cards import RoteFeature, with_flags, with_interaction_columns
from .moves import (
    CLASS_BALANCE_STAGE, FEWEST_FLAGGED, FLAGS_TOGETHER_STAGE, MEDIAN_FLAGS_STAGE,
    PREDICTORS_STAGE, PREPARATION_STAGE, ZERO_FLAGS_STAGE, Move, Offer, Reads, Start,
    can_straighten, has_both_sides,
)
from .records import ArtifactData, Proposal, StageComparison, StepInputs
from .refusals import Refused, refuse
from .run_log.lineage import decision_in, stands
from .run_plan import SCREEN_METHODS, has_rare_class, interaction_options_of
from .search_comparisons import (
    AS_IS, EVERY_PREDICTOR, NO_FLAGS, REDUCED_LIST, STRAIGHTENED, WITH_FLAGS, PairedGain,
    flags_comparison_of, kept_as_is_reason, kept_no_flags_reason, list_comparison_of,
    preparation_comparison_of,
)
from .steps_explore import _opened_columns, _profile_of
from .steps_explore_model_rows import _part_positions_of
from .steps_explore_search_fits import _with_duplicates_grouped
from .suite_models import (
    CHANCE_TYPES, NUMBER_TYPES, ModelRows, fit_with_warnings, model_row, with_numbers_beside,
)
from .suite_transforms import is_yes_no_column, numbers_of, straightening_power_of
from .text import number_text, percent_text
from .wording import count_of, joined_as_list


ROTE_FEATURES_WORDS = (
    "rote features (Predictors made from a column, such as the month of a date)")
GRID_STEP = "predictors_against_targets"
# What the screens' lists changed, as the stage's table and the Model cards say it.
SCREENS_CHANGE = (
    "New in version 0.5, the search also tries the Predictors kept by four screens, each list "
    "after VIF pruning: grid (the one-Predictor tests), mutual_information (each Predictor's "
    "mutual information with the Target), relief (ReliefF) and stability (stability "
    "selection).")
# The four screens' lists, by the name each is given at the predictors stage.
SCREEN_LISTS = tuple(SCREEN_METHODS)
# What the lists of `links.SUMMARY_LISTS` changed, said as the screens' lists are.
SUMMARIES_CHANGE = (
    "New in version 0.6, where a linked dataset has several rows to read for one row of the "
    "Target's, the search also tries lists that hold every Predictor and a summary of those "
    "rows, each kind of summary a list of its own.")


def list_changes_text(lists: Container[str]) -> str:
    """What a version changed in which Predictor lists are tried, of those among `lists`, each
    sentence with a space before it."""
    changes = ""
    for names, change in ((SCREEN_LISTS, SCREENS_CHANGE), (SUMMARY_LISTS, SUMMARIES_CHANGE)):
        if any(name in lists for name in names):
            changes = f"{changes} {change}"
    return changes


# --- What is read of each column -------------------------------------------------------------


class MissingValues(Move):
    """How missing values are filled. The fills are a Proposal of the models step's, so the
    search offers no other: it only names the plain fit's, which a pin may name too."""

    name = "missing_values"
    words = "how to fill missing values"
    plain = "none"

    def plain_of(self, setup: dict[str, object]) -> str:
        fills = sorted(set(setup["fills"].values())) or [self.plain]
        return fills[0] if len(fills) == 1 else "per column"

    def offer(self, _start: Start) -> Offer | None:
        return None

    def leave(self, reads: Reads, _option: str) -> Reads:
        return reads


class RoteFeatures(Move):
    """Whether to read the rote features the plain fit made. The models step makes them before
    the search, so a later step has them already."""

    name = "rote_features"
    words = f"whether to read the {ROTE_FEATURES_WORDS}"
    plain = "on"

    def plain_of(self, setup: dict[str, object]) -> str:
        return "on" if setup["features"] else "off"

    def offer(self, start: Start) -> Offer | None:
        options = self.options_left(start, ())
        if not options:
            return None
        return Offer(options=options, reason=(
            f"{number_text(len(start.features))} of the Predictors offered are rote features, "
            "and a model can do better without them"))

    def options_left(self, start: Start, _options: Sequence[str]) -> list[str]:
        """Both where a Predictor is left without the features, else none."""
        offered = set(start.lists.get(EVERY_PREDICTOR, start.rows.predictor_sets["full"]))
        has_both = bool(offered & start.features) and bool(offered - start.features)
        return ["off", "on"] if has_both else []

    def leave(self, reads: Reads, option: str) -> Reads:
        """Rote features "off" leaves them out of the list; a list that held only rote features,
        as elastic net's may, is then every Predictor offered but them, as no model is fitted
        on none."""
        if option != "off":
            return reads
        features = reads.start.features
        return replace(reads, predictors=(
            [name for name in reads.predictors if name not in features]
            or [name for name in reads.start.lists[EVERY_PREDICTOR] if name not in features]))


class _Flags(Move):
    """Whether to read flags made from the columns, beside them: a kind says which in `added`
    and `alone`, finds them (`_flags_of`), and says why they are worth trying (`_why`). A model
    reads a flag wherever it reads every column the flag is made from."""

    plain = NO_FLAGS
    kept_option = NO_FLAGS
    reads_every_row = True
    is_silent_when_idle = True
    added: str
    alone: str

    def _flags_of(self, start: Start) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
        """The flags to offer, and an option and why for each that could not be made."""
        raise ValueError(f"The move {self.name} doesn't say what its flags are.")

    def _why(self, flags: list[RoteFeature]) -> str:
        """Why these `flags` are worth trying."""
        raise ValueError(f"The move {self.name} doesn't say why its flags are tried.")

    def offer(self, start: Start) -> Offer | None:
        flags, refused = self._flags_of(start)
        if not flags:
            return Offer(refused=refused)
        saved = [flag.saved() for flag in flags]
        made = {flag.names[0]: list(flag.sources) for flag in flags}
        sources = start.interaction_sources | made
        return Offer(
            options=[NO_FLAGS, WITH_FLAGS], refused=refused, reason=self._why(flags),
            rows=with_flags(start.rows, start.columns, saved),
            saved={self.name: saved, "interaction_sources": sources},
            made={"flags": start.flags | {self.name: made}, "interaction_sources": sources})

    def options_left(self, start: Start, options: Sequence[str]) -> list[str]:
        """Both where every column of a flag is left, else none."""
        left = set(start.lists[EVERY_PREDICTOR])
        is_left = any(left.issuperset(sources)
                      for sources in start.flags.get(self.name, {}).values())
        return list(options) if is_left else []

    def leave(self, reads: Reads, option: str) -> Reads:
        if option != WITH_FLAGS:
            return reads
        read = set(reads.predictors)
        place = reads.predictors.index
        flags_after = {}
        for flag, sources in reads.start.flags[self.name].items():
            if read.issuperset(sources):
                flags_after.setdefault(max(sources, key=place), []).append(flag)
        predictors = []
        for name in reads.predictors:
            predictors += [name, *flags_after.get(name, [])]
        return replace(reads, predictors=predictors)

    def replay(self, rows: ModelRows, columns: dict[str, pd.Series], saved: dict[str, object]
               ) -> ModelRows:
        return with_flags(rows, columns, saved.get(self.name, []))

    def reason_of(self, model: str, _option: str, _losses: dict[str, float]) -> str:
        return kept_no_flags_reason(model, flags=self.added, alone=self.alone)

    def comparison_of(self, model: str, alternative: str, gain: PairedGain,
                      losses: dict[str, float], measure: str) -> StageComparison:
        return flags_comparison_of(model, alternative, gain, losses, measure, flags=self.added,
                                   alone=self.alone)


class ZeroFlags(_Flags):
    """Whether to read a flag beside each number column that says where it is zero."""

    name = ZERO_FLAGS_STAGE
    words = ("whether to read a flag beside each number column with enough zeros, 1 where the "
             "column is zero")
    added = "a flag beside each number column that says where it is zero"
    alone = "the numbers alone"

    def _flags_of(self, start: Start) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
        return _number_flags_of(start, features.ZERO_FLAG, "is_zero", "says where it is zero")

    def _why(self, flags: list[RoteFeature]) -> str:
        return (f"{count_of(len(flags), 'number column')} of the dataset "
                f"{'has' if len(flags) == 1 else 'have'} at least {FEWEST_FLAGGED} zeros on "
                "the Training rows, which can be a case of their own")


class MedianFlags(_Flags):
    """Whether to read a flag beside each number column that says where it is above its median
    on the Training rows."""

    name = MEDIAN_FLAGS_STAGE
    words = ("whether to read a flag beside each number column, 1 where the column is above "
             "its median on the Training rows")
    added = "a flag beside each number column that says where it is above its Training median"
    alone = "the numbers alone"

    def _flags_of(self, start: Start) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
        return _number_flags_of(start, features.MEDIAN_FLAG, "above_median",
                                "says where it is above its median")

    def _why(self, flags: list[RoteFeature]) -> str:
        return (f"{count_of(len(flags), 'number column')} of the dataset may have a level of "
                "its own above its median. Nothing has tested that yet")


class FlagsTogether(_Flags):
    """Whether to read the set of two or three flags that count only together, found in what
    each Predictor alone leaves unsaid of the Target (`features.flags_together_of`), as one more
    category of every way they meet. A model reads each level as it is: a split that groups
    levels would take them from this category."""

    name = FLAGS_TOGETHER_STAGE
    words = ("whether to read two or three flags that count only together as one category, "
             "with a level for each way they meet")
    added = "one category of the flags that count only together"
    alone = "the columns alone"

    def _flags_of(self, start: Start) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
        return _flags_together_of(start)

    def _why(self, flags: list[RoteFeature]) -> str:
        sources = list(flags[0].sources)
        none = "neither" if len(sources) == 2 else "none"
        return (f"On the Training rows, {joined_as_list(sources)} seem to say something "
                f"together about the Target that {none} of them says alone. The search "
                f"compared {number_text(flags[0].parameters['looks'])} combinations of "
                "columns, and where no columns count only together it offers one in at most "
                f"{percent_text(features.LARGEST_CHANCE, whole_bare=True)} of datasets")


class Interactions(Move):
    """How many of the interactions the screen kept to read, the best first."""

    name = "interactions"
    words = "how many interactions to read"
    plain = "0"
    checks_runner_up = True

    def offer(self, start: Start) -> Offer:
        """Every interaction that no Decision rejected, each added to the rows as a Predictor
        unless accepted and there already. `saved` keeps why any can't be added, for the
        Report."""
        items = _interactions_to_search(start.inputs.run_file, start.setup, start.proposals)
        added = with_interaction_columns(start.rows, start.columns, items)
        sources = dict(start.interaction_sources)
        for names, item in zip(added.made, added.items, strict=True):
            sources.update(dict.fromkeys(names, list(item["columns"])))
        saved = {"interactions": added.items}
        if added.refusals:
            saved["interactions_left_out"] = added.refusals
        if sources:
            saved["interaction_sources"] = sources
        return Offer(
            options=interaction_options_of(len(added.made)), rows=added.rows, saved=saved,
            reason=(f"The interaction screen kept {count_of(len(added.made), 'interaction')} "
                    "that no model reads yet"),
            made={"interactions": added.made, "interaction_sources": sources})

    def options_left(self, start: Start, _options: Sequence[str]) -> list[str]:
        return interaction_options_of(len(start.interactions))

    def leave(self, reads: Reads, option: str) -> Reads:
        added = chain.from_iterable(reads.start.interactions[:int(option)])
        return replace(reads, predictors=list(dict.fromkeys([*reads.predictors, *added])))

    def replay(self, rows: ModelRows, columns: dict[str, pd.Series], saved: dict[str, object]
               ) -> ModelRows:
        added = with_interaction_columns(rows, columns, saved["interactions"])
        if added.refusals:
            refuse(" ".join(["The search's interactions could not be rebuilt.",
                             *added.refusals]))
        return added.rows


# --- Which list of Predictors ----------------------------------------------------------------


class PredictorLists(Move):
    """Which list of Predictors to read: every one, those the pruning Decisions or a screen
    keep, or every one with a summary of the linked rows."""

    name = PREDICTORS_STAGE
    words = "a list of Predictors"
    plain = EVERY_PREDICTOR
    kept_option = EVERY_PREDICTOR
    merges_same_reads = True
    replaces_list = True

    def offer(self, start: Start) -> Offer:
        """Every Predictor screen runs, or, where every model is pinned and so no stand-in tries
        their lists, only those the pins name (`Start.listed_by_pins`)."""
        lists = _predictor_lists_of(start.rows)
        screens_to_run = set(SCREEN_LISTS)
        if start.listed_by_pins is not None:
            screens_to_run.intersection_update(start.listed_by_pins)
        screened, screen_notes = {}, []
        if screens_to_run:
            screened, screen_notes = _screen_lists_of(start.inputs, start.rows, screens_to_run)
            lists |= {name: list(screen.pruned) for name, screen in screened.items()
                      if screen.pruned}
        rows, summary_lists, summaries = _summary_lists_of(start.inputs, start.branch,
                                                           start.rows)
        lists |= summary_lists
        options = list(_with_duplicates_grouped(lists))
        missing_lists = _missing_lists_of(start.inputs, rows, lists, screens_to_run)
        if any(choices.get("predictors") == search.PINNED_LIST
               for choices in start.inputs.run_file["suite"]["pin"].values()):
            listed, why = _blanket_list_of(start.blanket_source, rows)
            if listed:
                lists[search.PINNED_LIST] = listed
            else:
                missing_lists[search.PINNED_LIST] = why
        return Offer(
            options=options, rows=rows, saved=summaries,
            reason="A list of fewer, or other, Predictors can predict better than every one",
            made={"lists": lists, "missing_lists": missing_lists, "screened": screened,
                  "screen_notes": screen_notes})

    def options_left(self, start: Start, _options: Sequence[str]) -> list[str]:
        return list(_with_duplicates_grouped({
            name: listed for name, listed in start.lists.items()
            if name != search.PINNED_LIST}))

    def leave(self, reads: Reads, option: str) -> Reads:
        """The reduced list is every Predictor, read through its principal components."""
        is_reduced = option == REDUCED_LIST
        listed = reads.start.lists[EVERY_PREDICTOR if is_reduced else option]
        return replace(reads, predictors=listed, reduced=is_reduced)

    def replay(self, rows: ModelRows, columns: dict[str, pd.Series], saved: dict[str, object]
               ) -> ModelRows:
        """The rows with the linked rows' summaries: the lists themselves are saved by name."""
        return with_numbers_beside(rows, columns, saved.get("summaries", []))[0]

    def comparison_of(self, model: str, alternative: str, gain: PairedGain,
                      losses: dict[str, float], measure: str) -> StageComparison:
        return list_comparison_of(model, alternative, gain, losses, measure)


# --- How the rows and columns are prepared for a fit -----------------------------------------


class ClassBalance(Move):
    """How to balance the classes of a Target of classes, by the oversampling methods
    `suite.add` names: balanced weights and the rare-class sample need a fit that reads row
    weights."""

    name = CLASS_BALANCE_STAGE
    words = "how to balance the classes for the fit"
    plain = "none"

    def applies_to(self, target_type: str) -> bool:
        return target_type in CHANCE_TYPES

    def offer(self, start: Start) -> Offer | None:
        if not self.applies_to(start.rows.target_type) or not _has_rare_class(start.rows):
            return None
        added = start.inputs.run_file["suite"]["add"]
        return Offer(options=[self.plain, *(name for name in OVERSAMPLING if name in added)],
                     reason="The Target has a class few Training rows are in")

    def leave(self, reads: Reads, option: str) -> Reads:
        return replace(reads, balance=option)


class Preparation(Move):
    """Whether each skewed number column is straightened first, which each model that can gain
    from it tries for itself."""

    name = PREPARATION_STAGE
    words = ("whether to straighten each skewed number column first, by a power such as a log "
             "(straightened), or read every one as it is (as_is)")
    plain = AS_IS
    kept_option = AS_IS
    by_model = True

    def for_model(self, model: str) -> bool:
        return can_straighten(model)

    def offer(self, start: Start) -> Offer | None:
        powers, refused = _powers_of(start)
        if not powers:
            return Offer(refused=refused)
        return Offer(options=[AS_IS, STRAIGHTENED], made={"powers": powers}, refused=refused,
                     reason=(
            f"A power would straighten {number_text(len(powers))} of the dataset's number "
            "columns"))

    def leave(self, reads: Reads, option: str) -> Reads:
        if option != STRAIGHTENED:
            return reads
        powers = reads.start.powers
        return replace(reads, straightened={
            name: powers[name] for name in reads.predictors if name in powers})

    def reason_of(self, model: str, _option: str, losses: dict[str, float]) -> str:
        return kept_as_is_reason(model, losses)

    def comparison_of(self, model: str, alternative: str, gain: PairedGain,
                      losses: dict[str, float], measure: str) -> StageComparison:
        return preparation_comparison_of(model, alternative, gain, losses, measure)


# --- What the moves offer, worked out --------------------------------------------------------


def _number_columns_of(start: Start) -> list[str]:
    """The number columns of the dataset among the Predictors offered, in order: never one
    explore made."""
    made = start.features | set(start.setup.get("interaction_names", []))
    return [name for name in start.rows.predictor_sets[EVERY_PREDICTOR]
            if name not in made and name not in start.rows.levels]


def _number_flags_of(start: Start, kind: str, suffix: str, says: str
                     ) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
    """The flag of a `kind` beside each number column, at zero or above its Training median, for
    each with FEWEST_FLAGGED Training rows on both sides. One that parts the Training rows as a
    column the models read does, or another flag, tells them nothing new, so it isn't made; one
    whose name another column has is refused, with what it `says`."""
    rows = start.rows
    training = _part_positions_of(rows, TRAINING)
    partings_read = {_parting_key_of(values[training]) for values in rows.predictors.values()}
    taken = {rows.target, *rows.predictors, *start.columns}
    flags, refused = [], []
    for name in _number_columns_of(start):
        if name not in start.columns:
            # The mark of a fill, which is only 0 and 1.
            continue
        values = numbers_of(start.columns[name])[training]
        parameters = {}
        if kind == features.MEDIAN_FLAG:
            cut = features.median_cut_of(values)
            if cut is None:
                continue
            parameters = {"threshold": cut}
        flag = features.flag_read_of(values, parameters.get("threshold"))
        parting = _parting_key_of(flag)
        if not has_both_sides(flag) or parting in partings_read:
            continue
        partings_read.add(parting)
        flag_name = f"{name}_{suffix}"
        if flag_name in taken:
            refused.append((WITH_FLAGS, f"{name} gets no flag that {says}: another column is "
                                        f"named {flag_name}."))
            continue
        flags.append(RoteFeature(kind=kind, sources=(name,), names=(flag_name,),
                                 parameters=parameters))
    return flags, refused


def _flags_together_of(start: Start) -> tuple[list[RoteFeature], list[tuple[str, str]]]:
    """The set of flags that count only together, for a Target that is a number or yes/no, from
    every Training row. The columns are the dataset's own: a rote feature repeats one."""
    rows = start.rows
    is_yes_no_target = len(rows.classes) == 2
    if rows.target_type not in NUMBER_TYPES and not is_yes_no_target:
        return [], []
    training = _part_positions_of(rows, TRAINING)
    listed = [name for name in rows.predictor_sets[EVERY_PREDICTOR]
              if name not in start.features]
    yes_no = {name: numbers_of(start.columns[name])[training] for name in listed
              if name in start.columns and is_yes_no_column(start.columns[name])}
    numbers = {name: numbers_of(start.columns[name])[training]
               for name in _number_columns_of(start) if name in start.columns}
    if len(yes_no) + len(numbers) < 2:
        return [], []
    missed = missed_by_each_alone_of(
        rows.values[training], {name: rows.predictors[name][training] for name in listed},
        rows.levels, is_binary=is_yes_no_target)
    found = features.flags_together_of(
        missed, numbers, yes_no, None if rows.units is None else rows.units[training])
    if found is None:
        return [], []
    name = f"{'_'.join(found.columns)}_together"
    if name in {rows.target, *rows.predictors, *start.columns}:
        return [], [(WITH_FLAGS, f"{joined_as_list(list(found.columns))} count only together "
                                 f"but get no category: another column is named {name}.")]
    return [RoteFeature(kind=features.FLAGS_TOGETHER, sources=found.columns, names=(name,),
                        parameters={"cuts": found.cuts, "looks": found.looks,
                                    "chance": found.chance})], []


def _parting_key_of(values: np.ndarray) -> bytes | None:
    """A key for how a column of two different `values` parts the rows, the same for any two
    columns that part them alike, whatever their values; None for a column of one value or of
    more."""
    is_first = values == values[0]
    others = values[~is_first]
    if not len(others) or (others != others[0]).any():
        return None
    return np.packbits(is_first).tobytes()


def _powers_of(start: Start) -> tuple[dict[str, dict[str, object]], list[tuple[str, str]]]:
    """The power that straightens each skewed number column of the dataset, learned on every
    Training row, and why each other skewed one has none. A column offered beside its own
    transform, which prepare made, has none: the models read both already."""
    rows = start.rows
    training = _part_positions_of(rows, TRAINING)
    transforms = _profile_of(start.inputs.earlier, rows.target)["transforms"]
    offered = set(rows.predictor_sets[EVERY_PREDICTOR])
    powers, refused = {}, []
    for name in _number_columns_of(start):
        # A column whose transform a Decision rejected is its own partner.
        partner = transforms.get(name, name)
        if partner != name and partner in offered:
            continue
        try:
            power = straightening_power_of(
                np.asarray(rows.predictors[name][training], dtype=np.float64))
        except Refused as failure:
            refused.append((STRAIGHTENED, f"{name} is skewed, and it can't be straightened. "
                                          f"{failure}"))
            continue
        if power is not None:
            powers[name] = power
    return powers, refused


def _summary_lists_of(inputs: StepInputs, branch: Branch, rows: ModelRows
                      ) -> tuple[ModelRows, dict[str, list[str]], dict[str, object]]:
    """`rows` with each summary of a linked dataset's rows that the read step made for the
    Target and `branch` may read, the lists of `links.SUMMARY_LISTS` that read them, each
    beside every Predictor, and what the search saves of them: the columns added, for the later
    steps. One with fewer than two values on the Training rows the models read tells a model
    nothing, so it isn't added. A Target row that reads no row has the Training median in place
    of a missing summary."""
    profile = _profile_of(inputs.earlier, rows.target)
    summary_lists = {listed: branch.readable_of(named)
                     for listed, named in profile.get("summary_lists", {}).items()}
    names = list(chain.from_iterable(summary_lists.values()))
    if not names:
        return rows, {}, {}
    columns = _opened_columns(inputs.study_folder, profile, names)
    training = _part_positions_of(rows, TRAINING)
    varying = [name for name in names if columns[name].iloc[training].nunique() > 1]
    rows, added = with_numbers_beside(rows, columns, varying)
    lists = {}
    for listed, named in summary_lists.items():
        beside = []
        for name in named:
            beside += added.get(name, [])
        if beside:
            lists[listed] = [*rows.predictor_sets["full"], *beside]
    return rows, lists, {"summaries": varying}


def _interactions_to_search(run_file: dict[str, object], setup: dict[str, object],
                            proposals: list[Proposal]) -> list[dict[str, object]]:
    """The interactions among `proposals` that no Decision rejected, as Run file
    combinations, less those the models with interactions read already (`setup`'s)."""
    read_already = {item["name"] for item in setup.get("interactions", [])}
    items = []
    for proposal in proposals:
        if (not proposal.id.startswith("interaction:")
                or proposal.change["name"] in read_already):
            continue
        decision = decision_in(run_file["decisions"], proposal.id)
        if decision is None or stands(decision):
            items.append(saved_interaction_of(asdict(proposal)))
    return items


def _predictor_lists_of(rows: ModelRows) -> dict[str, list[str]]:
    """The Predictor lists the search has without a screen, by name: every Predictor offered,
    those the pruning Decisions keep, where they drop any, and those elastic net keeps, where
    it keeps any."""
    lists = {EVERY_PREDICTOR: rows.predictor_sets["full"],
             "pruned": rows.predictor_sets.get("pruned", []),
             "elastic_net": _elastic_net_list_of(rows)}
    return {name: listed for name, listed in lists.items() if listed}


def _missing_lists_of(inputs: StepInputs, rows: ModelRows, lists: dict[str, list[str]],
                      screens_run: set[str]) -> dict[str, str]:
    """Why each Predictor list that isn't among `lists` isn't, by its name, as a sentence: of
    the screens, only those among `screens_run`, and of the summaries, only those pinned."""
    missing = {
        "pruned": "pruned isn't tried: no accepted pruning Decision drops a Predictor.",
        "elastic_net": "elastic_net has no list: the elastic net kept no Predictors or "
                       "couldn't be fitted."}
    if rows.target_type not in NUMBER_TYPES:
        missing["elastic_net"] = ("elastic_net didn't run: an elastic net fits only a number "
                                  "Target here.")
    missing |= {name: f"{name} kept no Predictors." for name in SCREEN_LISTS
                if name in screens_run}
    # Few Targets have a summary to add, so only a pin to one asks why there is none.
    pinned = {choices.get("predictors") for choices in inputs.run_file["suite"]["pin"].values()}
    missing |= {name: _no_summary_text(name) for name in SUMMARY_LISTS if name in pinned}
    if "grid" in missing and _grid_ranking_of(inputs, rows.target) is None:
        missing["grid"] = ("grid didn't run: this run holds no one-Predictor tests of the "
                           "Target from the test grid.")
    return {name: why for name, why in missing.items() if name not in lists}


def _no_summary_text(listed: str) -> str:
    """Why the Target has no list `listed`, one of `links.SUMMARY_LISTS`, as a sentence."""
    column = f"a {listed} column"
    if listed in NUMBER_SUMMARIES:
        column = f"the {listed} of a number column"
    return (f"{listed} has no list: no linked dataset gives this Target {column} whose "
            "values differ between rows. One is made only where a Training row has several "
            "linked rows to read. Take the pin out, or name another list.")


def _blanket_list_of(source: ArtifactData | None, rows: ModelRows) -> tuple[list[str], str]:
    """The Predictors offered that are in the Markov blanket the Run plan found on Training
    for the Target of `rows` (`source`, None where the plan holds none), and, where there are
    none, why, as a sentence."""
    if source is None:
        return [], "This run's Run plan holds no Markov blanket for the Target."
    if source.data["why_not_searched"]:
        return [], source.data["why_not_searched"]
    found = set(source.data["selected_predictors"])
    return ([name for name in rows.predictor_sets["full"] if name in found],
            "The Target's Markov blanket holds none of the Predictors offered.")


def _screen_lists_of(inputs: StepInputs, rows: ModelRows, screens_to_run: set[str]
                     ) -> tuple[dict[str, screens.Screen], list[str]]:
    """What each Predictor screen among `screens_to_run` found, by its name (its `pruned` is
    the search's list), and what to know of how stability selection ran: the sample it read,
    and its fits that didn't converge."""
    found = {}
    ranking = _grid_ranking_of(inputs, rows.target)
    if "grid" in screens_to_run and ranking is not None:
        found["grid"] = screens.grid(rows, ranking)
    if "mutual_information" in screens_to_run:
        found["mutual_information"] = screens.mutual_information(rows)
    if "relief" in screens_to_run:
        found["relief"] = screens.relief(rows)
    notes = []
    if "stability" in screens_to_run:
        found["stability"] = screens.stability(rows)
        notes = _stability_notes_of(rows, found["stability"])
    return found, notes


def _stability_notes_of(rows: ModelRows, stability: screens.Screen) -> list[str]:
    """What to know of how stability selection ran: the sample it read, where it read one,
    and its fits that didn't converge, where any didn't."""
    notes = []
    training_rows = len(_part_positions_of(rows, TRAINING))
    if training_rows > screens.STABILITY_ROWS:
        notes.append(f"Stability selection read a random sample of "
                     f"{number_text(screens.STABILITY_ROWS)} of the "
                     f"{number_text(training_rows)} Training rows (seed {rows.seed}).")
    if stability.unconverged_fits:
        outcomes = len(rows.classes) if len(rows.classes) > 2 else 1
        fits = 2 * screens.HALF_PAIRS * screens.PENALTIES * outcomes
        found = "what it kept" if stability.pruned else "that it kept nothing"
        notes.append(f"Of stability selection's {number_text(fits)} fits, "
                     f"{number_text(stability.unconverged_fits)} reached their limit of "
                     f"{number_text(screens.MOST_ITERATIONS)} iterations before they "
                     "converged. Their choices of Predictors count as they stood, so "
                     f"{found} is less certain.")
    return notes


def _grid_ranking_of(inputs: StepInputs, target: str) -> pd.DataFrame | None:
    """The test grid's adjusted p-value for each Predictor of `target`, those a declared
    hypothesis names from their own table; None where the grid's result isn't there."""
    tested = inputs.earlier.get(GRID_STEP)
    if tested is None:
        return None
    ranked_id = artifact_id_of("table:tests-ranked", target)
    tables = [artifact_of(tested, table_id, missing_ok=True)
              for table_id in (ranked_id, artifact_id_of(ranked_id, "declared"))]
    rankings = [table.data[["predictor", "adjusted p-value"]] for table in tables
                if table is not None]
    if not rankings:
        return None
    return pd.concat(rankings, ignore_index=True)


def _elastic_net_list_of(rows: ModelRows) -> list[str]:
    """The Predictors elastic net keeps from every one offered, those with a term it doesn't
    set to 0; none where it doesn't fit this Target or keeps none."""
    if rows.target_type not in NUMBER_TYPES:
        return []
    fit, _ = fit_with_warnings(model_row("elastic_net"), rows, "full", purpose=LIST_SCREEN)
    if fit is None:
        return []
    table = fit.coefficients
    kept = set(table.loc[(table["term"] != "constant") & (table["coefficient"] != 0), "term"])
    # A category's terms are named "<column>=<level>".
    kept |= {term.partition("=")[0] for term in kept}
    return [name for name in rows.predictor_sets["full"] if name in kept]


def _has_rare_class(rows: ModelRows) -> bool:
    """Whether the Training part's smallest class is under `augmentation.RARE_CLASS_SHARE` of
    its rows."""
    training = rows.values[_part_positions_of(rows, TRAINING)]
    counts = np.bincount(training.astype(int), minlength=len(rows.classes))
    return has_rare_class(counts)
