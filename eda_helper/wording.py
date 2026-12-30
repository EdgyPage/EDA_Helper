"""The one banned-wording list a test reads, and the fixed sentences every Report reuses.

**Banned wording.** A Report never writes these, and `banned_phrases_in` finds each one in a
text, whatever its case:

- "significant", in any form ("statistically significant", "significantly", "significance"):
  give the estimate with its interval instead;
- "proves", in any form, and "proof";
- "accept the null";
- "no effect" and "no difference", with or without one word between ("no real
  difference"): write "not detected" with the interval, as `not_detected_sentence` does.
  "No difference was shown" is allowed, since it says only what the data showed (the user's
  answer of 2026-12-09);
- "normal" said of the data ("the residuals are normal", "normally distributed", "normality
  holds"), which only a normality test's p-value could claim. The normal distribution, by
  name, is allowed;
- "average", in any form but "on average", since a text can't show whether the measure is
  skewed: write the median for a skewed measure, and "mean" where the mean is meant. "On
  average" says a figure is a mean, such as the restricted mean days without an event (the
  user's answer of 2026-12-09);
- causal words ("cause" and "causes", "drives" and "driver", "impact" and "impacts", "the
  effect of" and "effect on"), outside an effects run's text, and inside it only in a
  sentence that opens "If the drawn graph is right", or a text its caller says sits inside
  that clause. In an experiment run's text, causal words are allowed only in a sentence that
  opens "Since <factor> was assigned at random", where <factor> is one of the run's Factors
  (the columns the experiment set at random); never for any other column. "Effect size" and
  "Causal graph" are allowed everywhere.

A reviewer still judges subtler overclaiming. Copilot's explanations of a Report are held to
the same list.

**Fixed sentences.** Each function below returns one sentence, or a short text, a Report
reuses word for word, with its slots filled: "not detected" with its interval, the difference
its rows would have found and, with a stated smallest difference, the power to find it and
whether TOST found the groups alike; a Lead and a partial Lead; the clause every effect
opens with; the clause every claim about an experiment's Factor opens with, saying where the
claim is of being assigned (intent to treat); a point "unusual against this process's own
spread"; a drawn edge "not supported by the data" and a found edge that "may affect"; a
recurring Period "seen in both years, not tested on a held-out year"; "n of N" for a sample;
a passing graph "not contradicted". Each passes the banned check. A slot that holds a
measured value takes it as text, already written in its units by the caller ("4.2 days",
"$12.40"), since only the caller knows the units and the precision; a count is a number,
written with thousands separators here.

**The confidence level.** `level_words` writes the run's confidence level in a sentence ("99%
interval", "judged at 1%"): the one function every Report and graph uses for it.

**Counts.** `count_of` writes a count with its noun, plural unless the count is one ("1
Proposal", "3 Proposals"): the one function every message and Report uses for it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from .records import Sample
from .refusals import refuse
from .text import number_text, percent_text

# The banned wording everywhere, each a pattern matched whatever its case (see the module's
# docstring for what to write instead).
BANNED_EVERYWHERE = [
    r"\b(?:statistically\s+)?(?:in|non-?)?significan(?:t|tly|ce)\b",
    r"\b(?:prov(?:e|es|ed|en|ing)|proof)\b",
    r"\baccept(?:s|ed|ing)?\s+the\s+null\b",
    # "no effect" or "no difference", one word between at most, but never "no effect size"
    # and never "no difference was shown".
    r"\bno(?:\s+\w+)?\s+(?:effects?(?!\s+sizes?\b)"
    r"|differences?(?!\s+(?:was|were)\s+shown\b))\b",
    r"\b(?:is|are|was|were|be|looks?|appears?|seems?)\s+(?:not\s+)?"
    r"(?:approximately\s+|roughly\s+)?normal\b",
    r"\b(?:not\s+)?normally\s+distributed\b",
    r"\bnon-?normal(?:ity)?\b",
    r"\bnormality\s+(?:holds|held|is\s+met|was\s+met|is\s+confirmed|was\s+confirmed|fails"
    r"|failed)\b",
    r"(?<!\bon )\baverag(?:e|es|ed|ing)\b",
]

# The causal words, banned outside an effects run's text, and inside it outside the clause
# "If the drawn graph is right". "Causal" and "affect" are not among them.
BANNED_OUTSIDE_THE_CONDITIONAL = [
    r"\bcaus(?:e|es|ed|ing)\b",
    r"\b(?:driv(?:e|es|en|ing|ers?)|drove)\b",
    r"\bimpact(?:s|ed|ing|ful)?\b",
    r"\beffects?\s+(?:of|on)\b",
]

# The clause an effects run's causal claims sit inside, and how a sentence opens
# with it.
GRAPH_CONDITIONAL = "If the drawn graph is right and complete"
OPENS_WITH_THE_CONDITIONAL = re.compile(r"\s*if\s+the\s+drawn\s+graph\s+is\s+right\b",
                                        re.IGNORECASE)
# How an experiment run's claim about one of its Factors opens; the Factor fills the slot.
FACTOR_CLAUSE = "Since {factor} was assigned at random"
# How the same claim opens where the groups' sizes don't fit the plan, which is no sign of the
# assignment the Run file gives.
UNPLANNED_CLAUSE = ("The groups' sizes don't look like the planned assignment, so this may not "
                    "be {factor}'s doing")
# What a claim of being assigned adds, where some rows didn't get their assignment.
INTENT_TO_TREAT_WORDS = ("what is read is being assigned (intent to treat), not getting "
                         "the treatment, since some rows didn't get their assignment")
# Where one sentence ends and the next begins: a full stop, question or exclamation mark,
# then a space, so a decimal point such as 4.2 is not an end.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def banned_phrases_in(text: str, *, is_effects: bool, inside_conditional: bool,
                      factors: Sequence[str] = ()) -> list[str]:
    """Every banned phrase in `text`, as it is written there, in the order it appears;
    empty when there is none. `text` is plain text, not HTML. `is_effects` says the text is
    an effects run's, where causal words are allowed inside "If the drawn graph is right";
    `inside_conditional` says the whole text sits inside that clause (a part of a sentence
    that `graph_conditional_sentence` opens). In an effects run's text, a sentence that itself
    opens with the clause is inside it too. `factors` names an experiment run's Factors: a
    sentence that opens with one of their clauses (`factor_clause_sentence`) may use causal
    words. The one reader of the banned list."""
    found = []
    for sentence in SENTENCE_END.split(text):
        patterns = list(BANNED_EVERYWHERE)
        if not (_is_causal_wording_allowed(sentence, is_effects, inside_conditional)
                or _opens_a_factor_clause(sentence, factors)):
            patterns += BANNED_OUTSIDE_THE_CONDITIONAL
        found += _phrases_in_order(sentence, patterns)
    return found


def _is_causal_wording_allowed(sentence: str, is_effects: bool,
                               inside_conditional: bool) -> bool:
    """Whether `sentence` may use causal words: only in an effects run's text, inside the
    clause "If the drawn graph is right"."""
    if not is_effects:
        return False
    return inside_conditional or OPENS_WITH_THE_CONDITIONAL.match(sentence) is not None


def _opens_a_factor_clause(sentence: str, factors: Sequence[str]) -> bool:
    """Whether `sentence` opens with the Factor clause of one of `factors`, the Factor named
    whole, as it is written."""
    opening = sentence.lstrip()
    return any(opening.startswith(f"{FACTOR_CLAUSE.format(factor=factor)},")
               for factor in factors)


def _phrases_in_order(sentence: str, patterns: list[str]) -> list[str]:
    """Each phrase in `sentence` that one of `patterns` matches, whatever its case, as it is
    written there, in the order it appears."""
    found = []
    for pattern in patterns:
        found += list(re.finditer(pattern, sentence, re.IGNORECASE))
    return [match.group() for match in sorted(found, key=lambda match: match.start())]


# The forms `level_words` writes a confidence level in, each a format of the level's
# percentage, and whether it writes the level or 1 minus it (the bar a claim is judged at).
LEVEL_FORMS = {"percent": ("{}", False), "interval": ("{} interval", False),
               "judged": ("judged at {}", True)}


def level_words(level: float, form: str) -> str:
    """The run's confidence `level` as a sentence writes it, in `form`, shown here at 95%:
    "percent" ("95%"), "interval" ("95% interval") or "judged", 1 minus it ("judged at 5%"),
    a whole percent with no stray ".0". The one function that writes a level in words."""
    words, judged = LEVEL_FORMS[form]
    share = 1 - level if judged else level
    return words.format(percent_text(share, whole_bare=True))


# The share of the time a claim's detectable difference would be found: the power the
# detectable difference is figured at.
DETECTABLE_POWER = 0.80
# The bar the two one-sided tests (TOST) that call groups alike are judged at, whatever the
# run's confidence level.
ALIKE_JUDGED_AT = 0.05


def not_detected_sentence(looked_for: str, estimate: str, interval: tuple[str, str],
                          n: int, *, detectable: str, smallest_difference: str | None = None,
                          power: float | None = None, alike: bool = False,
                          level: float = 0.95) -> str:
    """The sentence for a difference or a relationship a test did not detect, in place of "no
    difference" or "no effect": what was looked for (such as "a difference in delivery days
    between north and south"), the estimate and its interval at the run's confidence `level`,
    written in their units, the rows it was measured on, and the `detectable` difference
    those rows would have found 80% of the time. With a `smallest_difference` the person
    stated, it adds the test's `power` to find it (the two come together) and, only where
    TOST found the groups `alike`, that any difference is smaller than it, judged at
    ALIKE_JUDGED_AT whatever `level` is."""
    if (smallest_difference is None) != (power is None) or (alike and power is None):
        refuse("A smallest difference that matters and the power to find it come together, "
               "and groups are called alike only within a stated smallest difference, so "
               "give both or neither.")
    low, high = interval
    sentence = (f"Not detected: {looked_for}. The estimate is {estimate} "
                f"({level_words(level, 'interval')} {low} to {high}, "
                f"n = {number_text(n)}), and the data are consistent with any value in that "
                f"interval. With these rows, a difference of {detectable} or more would have "
                f"been found {percent_text(DETECTABLE_POWER, whole_bare=True)} of the "
                "time; a smaller one could be missed.")
    if smallest_difference is not None:
        sentence += (f" A difference of {smallest_difference}, the smallest you said "
                     f"matters, would have been found {percent_text(power)} of the time.")
    if alike:
        sentence += (f" Any difference is smaller than {smallest_difference}, the smallest "
                     "you said matters (two one-sided tests, "
                     f"{level_words(1 - ALIKE_JUDGED_AT, 'judged')} whatever the run's "
                     "level).")
    return sentence


# The opening of a Lead's sentence, after "Lead" or "Partial Lead".
LEAD_OPENING = ("for qualitative research, not a finding: at {segment}, {comparison} "
                "(90th-percentile error {error_here} here, against {error_overall} "
                "overall).")
LEAD_CLOSING = "Something here may not be measured."
# How a partial Lead's sentence opens, and how a Report shows that opening, saying what
# partial means.
PARTIAL_LEAD = "Partial Lead "
PARTIAL_LEAD_SHOWN = "Lead that didn't pass every check, "
# The checks a Lead needs beyond its gap, in the order its sentence names them, each
# as the sentence words it when the check passed.
LEAD_CHECKS = {
    "columns": "no column checked explains the gap",
    "persisted": "the gap persisted into later data",
    "data_checks": "the data checks are clean",
}
# Each way a partial Lead may fall short, in the same order: the check it belongs to, and how
# the sentence words it. With under 3 years of history, whether the gap persisted can't be
# tested.
LEAD_CHECKS_NOT_PASSED = {
    "columns": ("columns", "a column checked may explain the gap"),
    "not_persisted": ("persisted", "the gap did not persist into later data"),
    "persistence_not_testable": ("persisted", "whether the gap persisted into later data is "
                                              "not testable with this much history (under "
                                              "3 years)"),
    "data_checks": ("data_checks", "the data checks found a problem here"),
}


def lead_sentence(segment: str, error_here: str, error_overall: str, *,
                  models_with_tables: int | None = None) -> str:
    """A Lead's sentence, in its fixed wording, saying "no column checked" rather than "no
    column we have", which would claim more than the check covers: the Segment, and its
    90th-percentile error against the error overall, each written in the Target's units. A
    Lead passed every check; one that didn't is `partial_lead_sentence`'s. Explore gives
    the number of `models_with_tables` for this view."""
    opening = _lead_opening(segment, error_here, error_overall, models_with_tables)
    return (f"Lead {opening} No column checked explains the gap, it persisted into later data, "
            f"and the data checks are clean. {LEAD_CLOSING}")


def partial_lead_sentence(segment: str, error_here: str, error_overall: str,
                          not_passed: list[str], *,
                          models_with_tables: int | None = None) -> str:
    """A partial Lead's sentence: a Lead's, naming the checks it passed and each one it
    didn't. `not_passed` names each of those by its key in
    `LEAD_CHECKS_NOT_PASSED`, such as ["persistence_not_testable"] for a Lead in two years of
    data."""
    _check_not_passed(not_passed)
    failed_checks = set()
    short_of = []
    for key, (check, words) in LEAD_CHECKS_NOT_PASSED.items():
        if key in not_passed:
            failed_checks.add(check)
            short_of.append(words)
    passed = [words for check, words in LEAD_CHECKS.items() if check not in failed_checks]
    if passed:
        checks = f"{joined_as_list(passed)}, but {joined_as_list(short_of)}"
    else:
        checks = joined_as_list(short_of)
    opening = _lead_opening(segment, error_here, error_overall, models_with_tables)
    return f"{PARTIAL_LEAD}{opening} {sentence_start(checks)}. {LEAD_CLOSING}"


def shown_lead_sentence(sentence: str) -> str:
    """A Lead's saved `sentence` as a Report shows it: as written, but a partial Lead's
    opening says what partial means, a Lead that didn't pass every check."""
    if sentence.startswith(PARTIAL_LEAD):
        return f"{PARTIAL_LEAD_SHOWN}{sentence.removeprefix(PARTIAL_LEAD)}"
    return sentence


def _lead_opening(segment: str, error_here: str, error_overall: str,
                  models_with_tables: int | None) -> str:
    """Name the scope of an explore Lead. Periods still checks every model it fits."""
    comparison = "every model misses by more"
    if models_with_tables is not None:
        comparison = (f"the {count_of(models_with_tables, 'model')} with Segment tables "
                      "each miss by more. The errors shown are for the Validation Leaderboard "
                      "winner")
    return LEAD_OPENING.format(segment=segment, comparison=comparison, error_here=error_here,
                               error_overall=error_overall)


def _check_not_passed(not_passed: list[str]) -> None:
    """Raise a ValueError unless `not_passed` names at least one check, each a key of
    `LEAD_CHECKS_NOT_PASSED`, and no check twice."""
    unknown = [key for key in not_passed if key not in LEAD_CHECKS_NOT_PASSED]
    checks = [check for key, (check, _) in LEAD_CHECKS_NOT_PASSED.items() if key in not_passed]
    named_twice = len(not_passed) != len(set(not_passed))
    if not not_passed or unknown or named_twice or len(checks) != len(set(checks)):
        raise ValueError(f"A partial Lead names each check it didn't pass once, from "
                         f"{', '.join(LEAD_CHECKS_NOT_PASSED)}; it was given {not_passed}.")


def graph_conditional_sentence(claim: str) -> str:
    """`claim`, an effect under a drawn Causal graph, given without its closing full stop,
    opened by the clause every such claim sits inside: "If the drawn graph is right and
    complete, …"."""
    return f"{GRAPH_CONDITIONAL}, {claim}."


def factor_clause_sentence(factor: str, claim: str, *, intent_to_treat: bool = False,
                           looks_as_planned: bool = True) -> str:
    """`claim`, about the experiment's Factor `factor`, given without its closing full stop,
    opened by the clause every such claim sits inside: "Since <factor> was assigned at
    random, …". With `intent_to_treat`, where some rows didn't get their assignment, the
    sentence says the claim is of being assigned. Only a Factor, a column the experiment set at
    random, opens this clause. Unless the assignment `looks_as_planned`, the sentence says so in
    the clause's place, and `claim` uses no causal word."""
    sentence = f"{FACTOR_CLAUSE.format(factor=factor)}, {claim}"
    if not looks_as_planned:
        sentence = f"{UNPLANNED_CLAUSE.format(factor=factor)}: {claim}"
    if intent_to_treat:
        sentence += f": {INTENT_TO_TREAT_WORDS}"
    return f"{sentence}."


def as_sentence(text: str) -> str:
    """`text` ending in a full stop."""
    return text if text.endswith(".") else f"{text}."


def level_against_best_text(compared: str, reference: str, *, exposure: str, target: str,
                            difference: str, interval: tuple[str, str], direction: str,
                            level: float = 0.95, is_best: bool = True,
                            tied_for_best: bool = False, is_earlier: bool = False) -> str:
    """The clause for one level of a category exposure against the level it is compared with,
    to sit inside `graph_conditional_sentence`: the Target at `exposure` `compared` would be
    `difference` (in its units, without its sign) `direction` ("higher" or "lower"), with its
    `interval` at the run's confidence `level`, than at `reference`. `reference` is named
    "the best <exposure>"; "one of the levels of <exposure> tied for best" where
    `tied_for_best` (other levels tie with it,
    so the data can't separate them); or, with `is_best` False (no direction is better), "the
    <exposure> with the most rows"; or, with `is_earlier`, "the <exposure> the earlier estimate
    compared with", for an estimate made again on other rows. With `direction` "", for an
    interval that holds 0, it says that neither is clear, `difference` and `interval` then with
    their signs. For example, "delivery days at site north would be 1.2
    days higher (95% interval 0.9 to 1.5) than at site east, the best site"."""
    if direction not in ("higher", "lower", ""):
        raise ValueError(f'A level is "higher" or "lower" than the level it is compared with, '
                         f'or "" where neither is clear; it was given {direction!r}.')
    low, high = interval
    if is_earlier:
        named = f"the {exposure} the earlier estimate compared with"
    elif not is_best:
        named = f"the {exposure} with the most rows"
    elif tied_for_best:
        named = f"one of the levels of {exposure} tied for best"
    else:
        named = f"the best {exposure}"
    if not direction:
        return (f"{target} at {exposure} {compared} isn't clearly higher or lower than at "
                f"{exposure} {reference}, {named}: the estimated difference is {difference} "
                f"({level_words(level, 'interval')} {low} to {high})")
    return (f"{target} at {exposure} {compared} would be {difference} {direction} "
            f"({level_words(level, 'interval')} {low} to {high}) "
            f"than at {exposure} {reference}, {named}")


def unusual_point_sentence(point: str, value: str, chart: str,
                           limits: tuple[str, str]) -> str:
    """The sentence for a point outside its control chart's limits: unusual against the
    process's own spread, never a defect. `point` names it (such as "the week of
    10 March 2025"), `value` is its value, `chart` the chart's name, and `limits` its lower and
    upper limits, each written in its units."""
    low, high = limits
    return (f"Unusual against this process's own spread: {point}, at {value}, is outside the "
            f"{chart}'s limits of {low} to {high}, which come from the data itself, not from "
            f"specification limits.")


def unsupported_edge_sentence(earlier: str, later: str, strength: str,
                              interval: tuple[str, str], given: list[str],
                              threshold: str, *, level: float = 0.95) -> str:
    """The sentence for a drawn edge, from the Node `earlier` to `later`, that the data don't
    support: its strength (a binned partial correlation) with its interval at the run's
    confidence `level` given the Nodes
    in `given`, below the threshold, the smallest strength the search keeps as a link. Its
    interval may leave out zero: a link that weak is real but too weak to keep."""
    low, high = interval
    measure = f"{strength} ({level_words(level, 'interval')} {low} to {high})"
    if given:
        measure += f" given {joined_as_list(given)}"
    return (f"Not supported by the data: the drawn edge from {earlier} to {later}. Its "
            f"strength, {measure}, is below the threshold of {threshold}, the smallest "
            f"strength the search keeps as a link.")


def recurring_period_sentence(period: str) -> str:
    """The sentence for a recurring Period found in two years of data, which can't be tested
    on a held-out year, so it is always exploratory, never primary."""
    return (f"Recurring Period {period}: seen in both years, not tested on a held-out year, so "
            f"it is exploratory only, never a primary finding.")


def sample_size_text(sample: Sample) -> str:
    """"n of N" for a sample, with how it was drawn and its seed, such as
    "n = 2,000 of 1,204,311 rows (simple random sample of rows, without replacement, seed
    7)"; a sample of every row says so."""
    if sample.size >= sample.population:
        return f"n = {number_text(sample.size)} rows (every row, no sample drawn)"
    return (f"n = {number_text(sample.size)} of {number_text(sample.population)} rows "
            f"({sample.method}, seed {sample.seed})")


def not_contradicted_sentence(graph: str, checks: int) -> str:
    """The sentence for a drawn Causal graph that passed its check against the data:
    `graph` is its versioned name, and `checks` the pairs of Nodes it leaves
    unjoined, each tested once against its threshold. A passing graph is "not
    contradicted", never confirmed."""
    if checks < 1:
        raise ValueError(f"{graph} leaves no pair of Nodes unjoined, so the data have nothing "
                         "to check it against; it can't be called not contradicted.")
    pairs = "pairs"
    for_each = "for none of them do the data show"
    if checks == 1:
        pairs = "pair"
        for_each = "for that pair the data don't show"
    return (f"Not contradicted by the data: {graph}. It leaves {number_text(checks)} {pairs} "
            f"of Nodes unjoined, and {for_each} a link as strong as the check's "
            f"threshold, holding fixed the Nodes drawn as pointing into either one. A check "
            f"like this can find a graph wrong but can't show it right.")


def found_edge_sentence(earlier: str, later: str, strength: str,
                        interval: tuple[str, str], *, level: float = 0.95) -> str:
    """The sentence for an edge the graph search found, from the Node `earlier` to `later`,
    with its strength (a partial correlation, as the graph check names it) at its weakest over
    the sets of other Nodes held fixed, and its interval at the run's confidence `level`: the
    earlier Node may affect the later one, or something unmeasured affects both."""
    low, high = interval
    return (f"Found in the data: {earlier} may affect {later}, or something unmeasured affects "
            f"both (strength {strength}, {level_words(level, 'interval')} {low} to {high}, the "
            "weakest it fell to over every set of other Nodes held fixed).")


def sentence_start(words: str) -> str:
    """`words` as a sentence or a heading begins: its first letter a capital, the rest as it
    was."""
    return words[:1].upper() + words[1:]


def inside_sentence(words: str) -> str:
    """`words` as they read inside a sentence: the first letter small, the rest as it was. Not
    for words that open on a name, which keeps its capital."""
    return words[:1].lower() + words[1:]


def count_of(count: int, noun: str) -> str:
    """`count` and `noun`, plural unless the count is one, the count written with thousands
    separators: "1 Proposal", "0 Proposals", "12,345 rows". The one function that writes a
    count with its noun; a noun whose plural isn't its "s" form is reworded to one that is."""
    if count == 1:
        return f"1 {noun}"
    return f"{number_text(count)} {noun}s"


def noun_of_list(noun: str, list_name: str) -> str:
    """`noun`, of the list of Predictors `list_name`, as a sentence says it: "pruned models",
    or "models with interactions"."""
    if list_name.startswith("with "):
        return f"{noun} {list_name}"
    return f"{list_name} {noun}"


def they_are(count: int) -> str:
    """"it is" for one, "they are" for any other count."""
    if count == 1:
        return "it is"
    return "they are"


OTHER_SIGN = "of the other sign"


def size_change_words(earlier: float, again: float) -> str:
    """How an estimate made `again` on other rows compares in size with the `earlier` one:
    "smaller", "larger" or `OTHER_SIGN`."""
    if earlier * again < 0:
        return OTHER_SIGN
    return "smaller" if abs(again) < abs(earlier) else "larger"


def joined_as_list(items: list[str], joining: str = "and") -> str:
    """`items` joined as a sentence lists them, `joining` ("and" or "or") before the last:
    "a", "a and b", "a, b and c". The one function that writes a list in words."""
    if len(items) == 1:
        return items[0]
    return f"{', '.join(items[:-1])} {joining} {items[-1]}"
