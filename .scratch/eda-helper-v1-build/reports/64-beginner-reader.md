# Beginner reader: build ticket 64

Run on the uncommitted change against `3d1580b` (`git diff 3d1580b -- eda_helper`), on the
newest Opus. It read the periods Report's module docstring, `_search_html`, `_bands_html`, the
bands Artifact (`steps_periods._bands_artifact`) and `CONTEXT.md`; it ran no Workflow. Its
report, then what changed in answer.

## Stops

1. **`report_periods.py`, the Segment's bands paragraph**, "Each Predictor's bands at site =
   west, 104 weeks, are in their Data packet file". **Stuck.** The every-row table, labelled
   "with the Period of each", led it to expect the Segment's file to hold each week's Period
   too; it doesn't (the Report adds that column only to the table it lays out). Either say so
   ("the file lists the weeks; each Period's first week is in the table above"), or write the
   Period column into the Artifact.
2. **Same line, "104 weeks,"**. **A reread:** between commas it can read as "104 bands".
3. **Same line, "a table for every group"**. **A moment:** the heading and `CONTEXT.md` say
   Segment, not "group".
4. **"bands"** (unchanged word). **A moment:** neither the paragraph nor the label says these
   are the 5th to 95th percentiles; only the chip's caption, on hover, does.
5. **`suite_tests.py`, `Pair`'s docstring**, "a category key's codes, a number key's values".
   **A reread:** "codes" is pandas' word, and "on the same rows" left it asking "as what?".
6. **`suite_tests.py`, `_unit_key_numbers_of`**, "read without a copy" and "opens every key".
   **A reread:** "opens" means "reads in"; and `units[present]` copies the pair's rows anyway.
7. **`suite_models.py`, `_quantile_model`'s comment**, "hold its whole design". **A moment:**
   "design" (the design matrix) is past Green Belt.

## Overclaims

None. "would make the page too large to open" is fair, though stated without a size.

## Costliest three

Stop 1, stop 5, stop 2.

## What changed in answer

- Stops 1 to 3: the paragraph now reads "Each Predictor's bands at site = west, week by week
  over 104 weeks, are in their Data packet file rather than on this page, as a table for every
  Segment would make the page too large to open. The file has no Period column: each Period's
  first week is in the table of every count tried, above."
- Stop 5: `units` is "each of the pair's rows' Unit ... as a number that tells one Unit from
  another (the key's category code, or a number key's value)".
- Stop 6: "taken as pandas holds it, so no Pair makes its own copy of the key's text", and
  "reads every key that isn't a measure in as a category".
- Stop 7: "its sample's rows of every Predictor".
- Stop 4 left as it was: the word and its caption are unchanged by this ticket; for the user
  to decide.
