# Wording

Type: task
Status: open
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
