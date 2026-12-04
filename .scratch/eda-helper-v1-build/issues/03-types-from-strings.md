# Types inferred from strings

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/column_types.py`: the Toolbox's own string pass that proposes each column's type,
taking chunks of strings (as ticket 02 yields them, but tested on chunks it makes itself) and
holding only counts, a capped set of distinct values and examples, never the column.

- Nine types: numeric (float64), integer, boolean, date, timestamp, categorical, ordinal,
  identifier, free text; a constant column flagged whatever its type.
- Currency and percentages: stripping `$`, `,` and `%` proposed when every value fits.
- A value such as `N/A` or `-` that alone keeps a column from parsing is proposed as that
  column's missing marker.
- A type proposed when at least 99% of non-missing values parse; every failure listed with its
  count and up to 10 examples. Nothing dropped silently.
- Dates: each format found with its count; a day-or-month ambiguity always left to the user's
  Decision; timestamps kept as written unless time zones are mixed, which is asked.
- Ordinals: order proposed from the values where they show it (a numeric prefix,
  Low/Medium/High, S/M/L, Likert words), otherwise left for the user to write; never
  alphabetical.
- High-cardinality categoricals (over 50 levels): proposed as Grouping column candidates, and
  top levels plus "other" proposed for models.
- Identifiers (nearly unique per row, or named `...id`): kept out of the Predictors and
  offered as a Unit key.

Each proposal is a `records.Proposal` with a stable id (`type:<column>`, `missing:<column>`)
and an evidence summary, and the profile it read (counts, failures, formats, distinct counts,
top levels) is returned as data for prepare's column cards and the Types form.

## Files

- `eda_helper/column_types.py`
- `tests/toolbox/test_column_types.py`

## Implements

v1-15 Q53-Q56 (all of it); v1-07 (types inferred in the Toolbox's own string pass, since
pandas' per-chunk inference mixes types and changes across versions); v1-28 Q112 (the profile
feeds the Types form); v1-31 Q129 (identifier detection reused by the Run plan's checks).

## Done when

- Tests on synthetic string chunks hold every rule above, one test per rule, including a
  column whose type changes across chunks, a 98.9% column that gets no proposal, a
  day-or-month-ambiguous date column, and a mixed time-zone timestamp column.
- Memory: a test holds that the profile's size doesn't grow with the row count past the caps.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Proposal evidence wording
  is what a user sees: the beginner reader reads it.

## Answer

Done, 2026-12-03, with `tdd` (the tests written first and red on the missing module, then
green; the review and reader findings each added a test where they changed behaviour).

- **`eda_helper/column_types.py`.** `column_profiles(chunks)` reads chunks of Raw data
  strings one at a time and returns one `ColumnProfile` per column, every field a JSON value
  (for prepare's column cards, the Types form and `profile.json`). It holds only counts, at most
  1,000 distinct values counted one by one, 10 failure examples per reading, 20 top levels and
  5 examples: never a column. `type_proposals` writes `type:<column>` and, where a marker is
  proposed, `missing:<column>`; `role_proposals` writes `unit_key:<column>` for an identifier
  and `grouping:<column>` and `top_levels:<column>` for a categorical column over 50 levels.
  `is_identifier(column, distinct_share, values)` is the identifier test the Run plan's checks
  can reuse (v1-31 Q129).
- **The rules.** Nine types, a constant flag; `$ , %` stripped only when every value fits; a
  value that alone keeps a column from parsing, and looks like a mark for missing (a missing
  word such as N/A, or no letter or digit), proposed as its marker; a type at 99% with every
  failure counted and up to 10 listed, and a share shown rounded down (98.95% reads 98.9%);
  dates in eight shapes, alone or with a time, plus ISO 8601 timestamps, each format counted; a
  day-or-month ambiguity and mixed time zones each carry a warning; ordinal orders from a rank
  prefix or a scale (Low/Medium/High, sizes, Likert, frequency, quality), never alphabetical;
  identifiers by name (`id`, `order_id`, `orderId`, never `paid`) or near-uniqueness.
- **Shown by** `tests/toolbox/test_column_types.py`, 41 tests, one per rule: the nine types,
  constant, strip, markers, the 99% rule and its 10 examples, a 98.9% column, a type changing
  across chunks (integers then decimals; dates ambiguous in the first chunk, day first in the
  second), date formats, ambiguity, time zones, four ordinal kinds and the unordered case, over
  50 levels, four identifiers and four non-identifier names, leading-zero codes, nothing
  dropped (rows = missing + markers + parsed + failed), an all-missing column, stable ids, the
  profile as JSON, and memory: the serialized profile of 200,000 rows is within 5% of 20,000's.
  About 1 s per 100,000 rows of four columns.

### Readings this ticket took (confirm or correct)

- **"A 98.9% column gets no proposal"** is read as no Proposal *of that type*: every column
  still has a `type:<column>` Proposal (a column with none couldn't be decided or cached),
  proposing the text type every string fits, with a warning that names the near type, its
  share, its failures, and the change that reads it that way. The warning makes its Decision
  need a reason, and the column is offered in no other role until it is decided.
- **The extra Proposal ids** `unit_key:`, `grouping:`, `top_levels:`: the ticket proposes each
  ("offered as a Unit key", "proposed as Grouping column candidates", "top levels plus other
  proposed"), and each is a Decision of its own. Their step is `column_proposals`.
  `grouping:`'s change is `{"grouping_column_candidate": true}`: a prepare run can't write an
  explore run's `columns.grouping_columns`, so the candidate is recorded for the Run plan.
- **`missing:<column>` is made in the `type_proposals` step**, beside the type it unblocks,
  though ticket 40 lists missing markers in step 4: the type's evidence depends on it.
- **An ambiguous date** proposes `{"type": "date", "format_choices": [day first, month
  first]}`, with no `format`, so nothing guesses; its warning shows both changes to choose.
- **Warnings use `Proposal.warn`**, which `records.py` and `Run.decide` define for any
  Proposal: a Decision with a reason, never taken by `accept_all`.
- **Beyond the ticket's words, each small:** `0`/`1` columns and an all-`1` column read as
  boolean (the column cache's words, which this file now imports); a number with a leading
  zero (`02134`) is a code, not a number; near-uniqueness needs over 50 values; past the
  distinct cap the distinct share is counted within each chunk, so it is an upper bound and
  depends on the chunk size (the evidence says "within each batch of rows read at once").

### For other tickets

- **04 (column cache):** a type change with `format_choices` and no `format` would be read as
  ISO 8601 and every value would fail; `_check_column_types` should refuse it, naming the two
  formats. Also: v1-15 keeps timestamps "as written" unless zones are mixed, but the cache
  converts any zoned timestamp to UTC; and at pandas 2.2, `to_datetime(format="ISO8601",
  utc=True)` read a no-zone value after a `+05:00` one with that offset, so mixed zones need
  the cache's care too.
- **40 (prepare's steps):** merge an accepted `missing:<column>` into that column's type dict
  as the cache's `"missing"`, and don't propose the markers again in step 4; call
  `role_proposals` in step 4; the Types form reads `proposed_type`, `parsed` / `values`,
  `missing_markers`, `distinct` and `examples`.
- **31 (Run plan), and the recurring-task table (R5):** a new row, "Is a column an
  identifier: `column_types.is_identifier` (03)", for the next ticket blocked by 03 to add
  (40); 31 should call it rather than write its own.

## Comments

**Code review** (2026-12-03, fixed point `bae904b`, the change uncommitted; `review-standards`
and `review-spec` on Sonnet).

Spec axis: every rule and Done-when item has a test. Fixed: none needed in this file beyond the
wording. Answered: the ambiguous date's cache contract and the `missing:` merge (see "For other
tickets"); mixed zones are asked by a warning, with a Cleaning script as the way out, since no
second change is honest without knowing the zone; the readings above, which it judged
defensible; the memory test reads the profile, and the in-flight tally is held by the same
caps (`_Counts.most`); an all-missing column now has a test (constant, no marker, "Every value
is missing").

Standards axis, fixed:
- `BOOLEAN_WORDS` repeated the column cache's `BOOLEAN_CODES`: now built from it, since ticket
  04 landed during this ticket;
- the text identifier rule repeated `is_identifier`'s: both call `_is_nearly_unique`;
- `MANY_LEVELS` served three jobs: `MOST_ORDINAL_LEVELS` and `FEWEST_VALUES_TO_BE_UNIQUE`;
- names: `_failed_and_markers_of` (returns both), `DEFAULT_TEXT_TYPE`, `STRIPPED_CHARACTERS`,
  `EXAMPLE_COUNT`, `TOP_LEVEL_COUNT`, `NEARLY_UNIQUE_SHARE`, `MOST_MISSING_MARKERS`;
- `_closest_warning` takes the checked int, not `int | None`;
- the `(v1-15)` comment; "chunk" in a user's sentence; the dense Lineage sentence.

Standards axis, answered and left:
- `ISO_FORMAT` and the cache's `DEFAULT_DATE_FORMAT` hold the same text but mean different
  things (a format this pass found; the cache's fallback), so neither imports the other;
- `is_identifier` the function and `ColumnProfile.is_identifier` the field: the field is the
  function's answer for that column, as proposed (a float or date column is never one);
- public names: none of the eleven changes; the module's functions are the Toolbox's insides,
  as every stub's are;
- `change: dict[str, object]` is `Proposal.change`'s own hint, JSON values;
- docstrings give the numbers (10, 20, 99%) for the reader, beside the named constants.

**Beginner reader** (2026-12-03, Opus, on the Proposal wording and the docstrings):
[report](../reports/03-beginner-reader.md). Twelve stops and five overclaims, all acted on: the
near-miss column's evidence no longer contradicts its warning and lists its failures; grouping
and top levels each say they are separate Decisions; the type names its dependence on its
marker; the NULL or empty count is shown; identifiers give their counts; the ambiguous example
reads two ways; "Z means UTC"; which boolean words read as true; "other" holding most of the
values is said, with what to do.
