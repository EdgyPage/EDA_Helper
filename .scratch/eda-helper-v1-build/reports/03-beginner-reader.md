# Beginner reader: ticket 03, types inferred from strings

Run 2026-12-03 (`.claude/agents/beginner-reader.md`, Opus), on the 19 Proposals
`column_types` writes for the example Raw data (`tests/toolbox/synthetic.py`) with planted
columns added: currency, a 98.6% numeric column, day-or-month dates, mixed time zones, sizes, a
70-level store column and written notes. It also read the docstrings of `column_profiles`,
`type_proposals`, `role_proposals`, `is_identifier` and `ColumnProfile`. Advisory only.

## Stops (12), as reported, and what was done

1. **type:weight** (98.6% numbers): the evidence said "Its values are text" while the warning
   said 98.6% read as numbers, and the warning showed none of the 30 failing values. *Stuck.*
   Done: the evidence now says it is proposed as categorical only because no stricter type
   reads 99%; the warning lists up to 10 of the values that don't read (`closest_failures`).
2. **weight against store**: why does a 197-level column get no Grouping Proposal and a
   70-level one does? *Stuck.* Done: the warning says the column is "offered in no other role"
   until its type is decided.
3. **grouping and top_levels**: alternatives, or both? *Reread.* Done: each says it is a
   Decision of its own and names the other.
4. **type:staff depends on missing:staff**: what does rejecting one do? *Reread.* Done: the
   type's evidence says rejecting the marker leaves it as a value that doesn't read.
5. **Shifting denominators** (2,138, 2,155, 2,149 of 2,193 rows). *Reread.* Done: the
   evidence names the NULL or empty count beside the share.
6. **unit_id named only by its name**, with no count. *Reread and lookup.* Done: the sentence
   gives its distinct count; "kept out of the Predictors" now says "once accepted".
7. **The ambiguous date's example "01/01/2024"** reads the same either way. *Moment.* Done: the
   warning shows an example whose day and month differ.
8. **Mixed zones**: why mention no-zone timestamps when there are none; what "Z" means.
   *Reread.* Done: "where Z means UTC"; the no-zone sentence only when one has no zone.
9. **Boolean**: which value becomes true. *Moment.* Done: "yes, true, y, t and 1 read as true".
10. **`distinct_share` past the cap**: what is summed over what. *Reread.* Done: the docstring
    says it is the distinct values per chunk added up, an upper bound.
11. **`mean_length` "their"**, and a value counted "under both" formats. *Reread.* Done: "of
    every value"; counted once, under the two formats joined by " or ".
12. **`is_identifier` "paid"** and "over more than". *Moment.* Done: reworded.

## Sentences read as claiming more than the numbers show

- grouping: "too many for a model to give each its own effect". Done: replaced by the rows per
  level.
- top_levels: kept the top 20 of near-even levels without saying "other" holds 70.9%. Done: it
  says "other" holds the rest, and where that is most of the values, says so and offers to
  reject or change it.
- type:weight "Its values are text": done (stop 1).
- unit_id "names an identifier", "is kept out of the Predictors": done (stop 6).
- missing marker "is the only value ..., so it is proposed": the real reason, that it looks
  like a mark for missing, was unstated. Done: the evidence says so.

## Costliest three

1. type:weight (stops 1, 2). 2. grouping and top_levels (stop 3, the "other" overclaim).
3. type depending on missing (stops 4, 5). All three addressed as above.
