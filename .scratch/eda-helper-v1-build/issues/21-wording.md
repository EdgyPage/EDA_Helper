# Wording

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/wording.py`: the one banned-wording list a test reads, and the fixed sentences every
Report reuses.

- **Banned:** "significant"; "proves"; "accept the null"; "no effect" or "no difference" from
  p > α (write "not detected" with the interval); "normal" from a normality p-value; "average"
  of a skewed measure; causal verbs ("causes", "drives", "impacts", "the effect of") outside
  effects, and there only inside "if the drawn graph is right". A function returns every banned
  phrase in a text, given whether the text is effects' and inside the conditional.
- **Fixed sentences:** "not detected" with its interval; the Lead's wording and the partial
  Lead's named failed checks; "If the drawn graph is right and complete, …"; "unusual against
  this process's own spread"; "not supported by the data: strength r (CI) given [set], below
  threshold t"; "seen in both years, not tested on a held-out year"; "n of N" for samples; a
  passing graph "not contradicted"; a found edge "may affect, or a shared hidden cause".

## Files

- `eda_helper/wording.py`
- `tests/toolbox/test_wording.py`

## Implements

v1-13 Q50 (the banned list, one list a test reads) and Accept B (no "statistically
significant"); v1-25 Q77 (the Lead's wording); v1-22 (template sentences beginning "If the
drawn graph is right and complete…"); v1-17 Q86; v1-27; v1-20 Q111; v1-11 ("n of N"); v1-21
Q79; v1-28 Q114 (Copilot's explanations are held to the same list, ticket 49).

## Done when

- Tests hold: each banned phrase is found in a sentence and not in its allowed form ("not
  detected", a causal verb inside the conditional in effects); each fixed sentence fills its
  slots and passes the banned check.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Every sentence here is what a
  user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (each slice red, then green), in `eda_helper/wording.py`;
`tests/toolbox/test_wording.py` holds it with 70 tests.

- **The banned list** is two lists of patterns, matched whatever the case:
  `BANNED_EVERYWHERE` ("significant" in every form, "proves" and "proof", "accept the null",
  "no effect" and "no difference" with at most one word between, "normal" said of the data,
  "average") and `BANNED_OUTSIDE_THE_CONDITIONAL` (the causal words). `banned_phrases_in`,
  the one reader, returns each phrase as written, in order. Shown by a sentence for each
  phrase that finds it, and allowed forms that find nothing: "not detected", the normal
  distribution by name, "effect size", "Causal graph", "affect", "mean".
- **Causal words** are found outside effects always, and in effects' text outside the
  conditional; inside, allowed. Shown both ways, and wording banned everywhere stays banned
  inside the conditional.
- **The fixed sentences**, each a function: `not_detected_sentence`, `lead_sentence` (Q77
  word for word), `partial_lead_sentence` (its checks keyed in `LEAD_CHECKS_NOT_PASSED`),
  `graph_conditional_sentence`, `unusual_point_sentence`, `unsupported_edge_sentence`,
  `recurring_period_sentence`, `sample_size_text` ("n of N" from a `Sample`),
  `not_contradicted_sentence` and `found_edge_sentence`. Each test pins its whole filled
  text, and one test runs every sentence through the banned check outside effects.

### Readings this ticket took (confirm or correct)

- **"average" is banned in all text.** The spec bans it "of a skewed measure", but the
  signature ticket 01 fixed can't know skew, so a test can only ban the word: write the median
  for a skewed measure, "mean" where the mean is meant.
- **The whole causal family is banned**, not only the listed verb forms: "cause" as a noun
  too ("root cause"), "driver", "impact" as a noun, and "effect on" beside "the effect of". So
  the found edge uses v1-27's Answer's own words, "or something unmeasured affects both", in
  place of the ticket's shorthand "a shared hidden cause".
- **A sentence that opens "If the drawn graph is right" is inside the conditional** in
  effects' text, beyond the caller's `inside_conditional` flag, so a whole Report can be
  checked at once (38, 49). The sentence after it is not: a claim that runs on needs the flag.
- **A measured value in a slot is text** the caller writes in its units ("4.2 days"), since
  only the caller knows the units and the precision; counts are numbers, written with
  thousands separators.
- **Beyond the quoted words**, each sentence says what its reader needs: not detected adds
  that the data fit any value in the interval; the unusual point, "not from specification
  limits"; the recurring Period, "exploratory only, never a primary finding" (Q111); the
  passing graph, that a check can find a graph wrong but not show it right; a graph that
  leaves no pair unjoined can't be "not contradicted" (a ValueError).

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `18e200f`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis, fixed: the Lead's opening built twice (now `_lead_opening`); the
`LEAD_CHECKS_NOT_PASSED` tuples read by index (now unpacked by name); `_causal_words_allowed`
and `_listed` (now `_is_causal_wording_allowed`, `_joined_as_list`); a one-line sort helper
(a `key=` lambda); "v1-25's defaults" (now "v1-25"). Answered: the module's functions and
constants are not new public names (the eleven are `eda_helper`'s; ticket 01's stub named
this module's role); the test name `..._lead_s_order` follows the suite's spelling; the four
functions that unpack an interval keep plain arguments, as "No abstraction to study first"
asks.

Spec axis: nothing missing. Answered under "Readings" above: the found edge's words,
"average" everywhere, the wider causal family, the sentence-level conditional, the added
clauses. Accepted as over-blocking by design: "no other difference" and "no clear effect" are
found (the reviewer judges what a test can't). Fixed: a check named twice in a partial Lead is
now refused, with a test.

**Beginner reader** (2026-12-03, Opus): [report](../reports/21-beginner-reader.md). Done:
- stop 1, costliest (the unsupported edge's threshold against an interval that leaves out
  zero): the sentence now ends "the smallest strength the search keeps as a link";
- stop 2 ("noise floor", "parents"): the passing graph now says no pair shows "a link as
  strong as the check's threshold, holding fixed the Nodes drawn as pointing into either
  one";
- stop 3 ("weakest"): the found edge now says "the weakest it fell to over every set of other
  Nodes held fixed";
- stop 5: "not testable with this much history (under 3 years)";
- stop 8: "n = 1,500 rows (every row, no sample drawn)".
Left: stop 4 and the Lead's absolutes are the user's decided wording (Q77); stop 6, which
data check failed, is ticket 36's to name beside the sentence; stop 7, "seen in both years",
is Q111's wording; "consistent with any value in that interval" kept, as a 95% CI's plain
reading.

**For other tickets** (not edited here: each file is its owner's).

- Banned phrases in committed Toolbox strings a user reads (docstrings left out):
  - `column_types.py` (03), the free-text Proposal's evidence: "characters long on
    average"; write "a median of" or "a mean of".
  - `graph.py` (14), the adjustment-set note: "so if the graph is right, {column} has no
    effect on the Target": "no effect" is banned everywhere, and the clause is mid-sentence,
    not "If the drawn graph is right". Refusals there describe the drawn graph with "cause"
    and "the effect of" ("no Node can cause itself", "a cause that can't be measured", "the
    column to estimate the effect of"); they are effects' messages outside the conditional,
    so 43 and 47 should keep them out of a Report's checked text or reword them.
  - `units.py` (17): "effects on", "the effects of", "read the effect of" in warnings;
    `workflows.py` (09): "effect on the Target", "a hidden cause", "effects on" in the
    effects Workflow's step descriptions; `graph_data.py` (15): "can't be averaged per day", "the other drawn causes of the Node".
  - `graph_data.py` (15) writes its own "not supported by the data" and "not contradicted"
    sentences; 43 or 47 should use this ticket's, or 15's owner align them.
- **38:** the Methods appendix carries guide entries, and 17 of the 49 committed ones use
  banned words to explain a method ("correlation doesn't show one causes the other",
  "averaged", "significance"). `report_checks.py` should leave the appendix out of the banned
  scan, or 25 rewords them. Column, Node and Segment names are the user's data and may hold a
  banned word ("Average wait"); the check should leave slot values out too.
- **30:** an effect claim that runs past one sentence needs `inside_conditional=True` for its
  later sentences. Research 22's E-value sentence, "For the CI to include no effect", is
  banned: write "to include zero".
- **36:** `partial_lead_sentence` takes keys from `LEAD_CHECKS_NOT_PASSED`; every Lead in two
  years of data is partial, with "persistence_not_testable".
- **Recurring task:** joining names as "a, b and c" (`wording._joined_as_list`) will recur in
  Report writers; by R5 the next ticket blocked by this one that meets it adds the row.

**Wording sweep** (2026-12-03): the commit `fix(v1-build): reword committed messages to pass the banned-wording check (from ticket 21)` fixed every banned phrase listed under "For other tickets" in `column_types.py`, `graph.py`, `units.py`, `workflows.py` and `graph_data.py` (and a few more in `graph.py` found by scanning), and `test_wording.py` now runs the banned check over each module's message strings.

- **From build 43 (effects steps, `94a0a35`):**
  the search sentence says "partial correlation r" while
  `graph_checks` says "strength". Use one name.

- **From build 47 (effects Report, `84de1ae`):**
  "It leaves 1 pair of Nodes unjoined, and for none of them" reads oddly.

- **Done in cleanup sweep 2 (`d922640`):** "strength" in the found-edge sentence; a graph checked on one pair says "for that pair" (`2536f5a`); the Lead says "no column checked".
