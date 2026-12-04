# Leads

Type: task
Status: resolved
Blocked by: 11, 28

## What to build

`eda_helper/leads.py`: when a Segment becomes a Lead for qualitative research. A Segment is a
Lead only when every model type shares its gap, no column predicts the residual there, the gap
persists into later data, and the data checks are clean; with under 3 years of history the
"persisted" check is marked "not testable with this much history" and the Lead shows as
partial. A partial Lead names the checks it failed. Its sentence is ticket 21's fixed Lead
wording, filled with the Segment and its 90th-percentile errors here and overall.

## Files

- `eda_helper/leads.py`
- `tests/toolbox/test_leads.py`

## Implements

v1-24 (a Lead only when every model shares the gap, no column predicts the residual, it
persists, and data checks are clean; "Lead for qualitative research, not a finding"); v1-25
Accept B (a partial Lead with its failed checks named), Q77 (the wording); v1-14 Q95 (under 3
years, "not testable with this much history", partial).

## Done when

- Tests hold, on synthetic data: a site hit by an unmeasured condition becomes a Lead; one where
  a column explains the gap doesn't; with two years the Lead is partial with the persistence
  check named; the sentence passes the banned-wording check.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Lead's sentence is what a
  user sees: the beginner reader reads it.

## Answer

Done, 2026-12-04, with `tdd`: the tests first (red on the stub), then `eda_helper/leads.py`;
each review finding that changed behaviour changed its test first. 17 tests in
`tests/toolbox/test_leads.py`, on Validation rows the file plants: twelve sites of 400 rows
from 20 Units each, two models (`plain`, `other`); `harbour` missed five times wider, which no
column measures; `lakeside` missed by rain, a column the models leave out; `quay` with a third
of its staff values missing; `pier` with a third of its rows copies; `west` missed more by
`plain` only.

- **`leads_of(segments_found, tables, validation, actual, predicted, units, predictors, *,
  years_of_history, later_tables, seed) -> list[Lead]`.** A Segment is a Lead only when every
  model's `segment_table_of` shows it ranked, `gap` above 0 and a Benjamini-Hochberg adjusted
  p-value under `GAP_FALSE_DISCOVERY_RATE` (0.05): "every model shares the gap". `west` is not
  one. A Segment of the same rows as an earlier Lead's gives none (the first name kept).
  Refused: fewer than two models, rows of different lengths, a Predictor the rows lack, 3+
  years without later tables or with other models', a candidate missing from them.
- **The three checks the sentence names**, in `LEAD_CHECKS_NOT_PASSED`'s order:
  - *columns*: in the Segment, boosted trees (`HistGradientBoostingRegressor`, absolute
    error, categories as codes, the 254 most common each their own) predict the best-overall
    model's misses from the Predictors, out of fold by `GroupKFold` over Units. The gap left
    after the Segment's own out-of-fold median miss is measured; trees closing at least half of
    it (`GAP_SHARE_A_COLUMN_EXPLAINS`) fail the check. lakeside 1.55, harbour -0.13.
  - *persisted*: under 3 years, `persistence_not_testable` (every Lead in two years is
    partial, as build 21 said); from 3, the same rule in every model's table on the
    Confirmation part, else `not_persisted`.
  - *data checks*: a Predictor's missing values, or rows repeating an earlier row's
    Predictors and Target (a hash per column, no copy), at least 5 points more common here
    than elsewhere; each found is a sentence in `Lead.data_problems`.
- **`Lead`** holds the name, the best-overall model's 90th-percentile miss here and overall,
  `gap_closed_by_columns`, `not_passed` and `data_problems`; **`lead_sentence_of(lead,
  error_here, error_overall)`** is `wording.lead_sentence` or `partial_lead_sentence`, the
  numbers written in the Target's units by the caller. Every sentence passes
  `banned_phrases_in`.
- The standards row "Which Validation rows are large misses | `segments.large_misses_of`
  (28)" added, as build 28 asked.
- No guide entry written: `docs/guide/leads.md` (25's) already covers Leads; what it should
  now say is under "For other tickets".

### Readings this ticket took (confirm or correct)

- **A Segment failing "columns" is a partial Lead, not dropped.** The ticket says "a Lead only
  when ... no column predicts the residual", and v1-24's research calls that a modelling fix;
  but wording's `LEAD_CHECKS_NOT_PASSED["columns"]` and Accept B ("a partial Lead is shown with
  its failed checks named") give it a partial Lead's sentence. So the test holds that it is
  never a (full) Lead. The beginner reader found the partial sentence's close, "Something here
  may not be measured", odd after "a column we have may explain the gap" (lakeside 155%).
- **"Measurably worse"** is the table's adjusted p-value (on the share of large misses) with
  `gap` above 0, not the p90 interval, and no minimum gap size.
- **The column check measures the gap after the Segment's own median miss**, so a gap that is
  only a shift of the whole Segment passes it (research §8: "an unmeasured level effect").
- **The data checks are two** (missing values, repeated rows) at a 5-point margin; research
  §8 also lists out-of-range values and changes in category coding, which need prepare's
  knowledge of each column. Research open question 11 was never answered.
- **Persistence on the Confirmation part** reuses the rule with BH across the Segments scored
  there; a Segment under the floors there counts as "did not persist".

## Comments

- **From build 21 (wording, `6eb6189`):** `partial_lead_sentence` takes keys from `LEAD_CHECKS_NOT_PASSED`; every Lead in two years of data is partial, with "persistence_not_testable".

- **From build 28 (Segments, `b70409c`):** every model's table over the same Segments gives "every model shares the gap"; persistence can call `segment_table_of` on later rows. Add the recurring-task row "Which Validation rows are large misses | `segments.large_misses_of` (28)" to `docs/agents/standards.md` (this ticket may edit that one row).

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, the change
uncommitted).

Standards, fixed: the 90th-percentile miss written four times (now `_p90_miss_of` here; see
"For other tickets"); `later_tables` hinted `| None` where the body needed it present (now
`_has_persisted` takes a dict, the not-testable branch in `leads_of`); `_persistence_not_passed`
renamed by what it returns (`_has_persisted`); `max(..., 1)` in `_shares_of` now an `if`;
the hash's precedence parenthesised; comments on the test's planted copies and its 0.2.
Answered: the data clumps (`rows, missing, repeated`) stay plain arguments, as no class is
wanted ("No abstraction to study first"); the check keys are `wording`'s.

Spec, fixed: the refusals and docstrings now say the later rows are the Confirmation part and
how its tables are made. Answered: partial for "columns" (Readings); the de-duplication (the
first name kept, now in the docstring); `data_problems` is the "which data check failed" build
21 left to this ticket; the median-centred gap (Readings); GroupKFold with one Unit can't
happen, since a candidate is ranked, so has 5 Units; BH on the Confirmation part (Readings).

**Beginner reader** (2026-12-04, Opus, on leads.py's text, the sentences and the guide
entry). Fixed: check 1 rewritten (which gap, which misses, groups of Units); "gather" now the
5-point margin; the false discovery rate comment (the adjustment is to the p-value); the
garden-path constants; `gap_closed_by_columns` can be above 1 or below 0, and says how to read
each; `error_here` is one model's numbers; the yes/no miss; which name a duplicate keeps; the
later rows named the Confirmation part, in the docstring and both refusals; the absent-
Predictor refusal's grammar; repeated rows now count copies only (33%, not 66%) and say "the
Predictors and Target". Left: no `>>>` example (not a public name); v1 ticket references, as
other Toolbox files keep; the fixed wording's stops ("at site = lakeside", "clean" beside the
Clean dataset, the partial close), the user's (Q77); naming the column that explains a gap
(the trees don't say which); what a Unit is (below).

**For other tickets**

- **41 (explore's steps):** call `leads.leads_of` after `best_models_of`, with every model's
  Validation tables over one Segment list, the best-overall model's predictions, the
  Validation rows' table and Predictors, and the Clean dataset's years of history. With 3+
  years, re-form the candidate Segments on the Confirmation part and pass every model's
  `segment_table_of` there as `later_tables` (the same opening that scores the found
  Segments). Write each Lead with `lead_sentence_of` and show `data_problems` beside it.
- **42 (periods' steps):** the same call for the Grouping column × week grid's Segments.
- **45, 46 (Reports):** show `gap_closed_by_columns` beside a Lead and each data problem; the
  beginner reader wanted the share closed visible, since the sentence states "No column we
  have explains the gap" without it.
- **53 or 54 (the guide):** `docs/guide/leads.md` should now run as
  `leads.leads_of` (Kind: Method, not Idea) and state the rules: measurably worse = adjusted p-value
  under 0.05 and a gap above 0 (not the interval its "Read the gap's interval" implies); the
  column check (boosted trees out of fold by Unit, half the gap after the Segment's median
  miss); the two data checks and the 5-point margin (not "a run of missing values"); it
  counts "four checks" where the sentence names three; "clusters of Units" should be "rows".
  Rebuild `guide.html` after.
- **A recurring task (R5):** "A 90th-percentile miss" is `segments._p90_miss_of` and
  `leads._p90_miss_of` (on signed misses). The next ticket blocked by this one should make one
  function and add the row; neither file was this ticket's to merge.

**For the user**

- The readings above, chiefly: is a Segment a column explains a partial Lead (as now) or no
  Lead at all? and are two data checks at 5 points enough?
- `CONTEXT.md` calls a Unit "such as an order", while Segments, intervals and this ticket's
  folds treat a Unit as holding many rows (build 28 raised the same about Segments). The
  beginner reader was stuck on what to pass as `units`.
- The Lead sentence's numbers are the best-overall model's, while it says "every model
  misses by more"; true for each model, but the other model's gap is smaller. Q77's wording.

- **From build 42 (periods steps, `95910ab`):**
  "Something here may not be measured" leans causal for a gap from one model
  family with persistence untested; `gap_closed_by_columns` can be negative, unexplained.

- **From build 46 (periods Report, `09b0f43`):**
  a Lead's n is both groups' rows, not the group's; its error has no unit or
  interval; a negative `gap_closed_by_columns` is unexplained.

- **From build 45 (explore Report, `fc08295`):**
  `segments.FOUND_NOTE` says "these same Validation rows" in a Confirmation
  table; "items > 3.5 and items > 4.5" is a redundant rule.

- **Done in cleanup sweep 2 (`331eb72`):** `leads.GAP_CLOSED_WORDS` explains a share below 0; a Lead's n is its group's rows; "no column checked" (`d922640`). "Something here may not be measured" (Q77) and build 45's items are left.

- **Done in the fix wave (`30ed683`):** `segments.found_note_of(part)` names the part scored; a tree rule keeps each column's tightest range. "Something here may not be measured" (Q77) is the user's wording, left.
