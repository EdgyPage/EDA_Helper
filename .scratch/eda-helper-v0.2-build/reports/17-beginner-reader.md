# Beginner reader report: prepare's type profiling now checks some columns on their first rows only (uncommitted change on top of 6cbe49e)

**Reader:** a Python-literate analyst at Green Belt level, new to EDA Helper.
**What I read:** `git diff 6cbe49e -- eda_helper/` in the ticket's worktree, plus the new tests to see the wording a user gets.
**How I checked the wording:** I ran `column_profiles`, `type_proposals` and `role_proposals` read-only on three synthetic columns, with the thresholds turned down to 500 and 2,000 as the tests do. The columns were a numeric "weight" with "N/A" markers, empty rows and "12kg" values that come only after the sample; a free-text "note"; and an "order_id". The quotes below marked "(ran)" come from that run. No file was edited.

---

## Stops

### 1. "values" means two different things in one sentence, and the numbers don't add up
`eda_helper/column_types.py:351-355` (`sample_sentence`):
> "{column} has more than 20,000 different values, so its values were checked on a sample rather than every row: its first N of M rows, which hold its first 200,000 values."

What I got (ran):
> "weight has more than 500 different values, so its values were checked on a sample rather than every row: its first 2,222 of 6,050 rows, which hold its first 2,000 values. Every count here is of those rows. 100% of its 1,777 values (222 of 2,222 rows NULL or empty aside) read as numbers (numeric), once "N/A" read as missing"

- **What I expected:** "values" to mean one thing all the way through.
- **What confused me:** "20,000 different values" means distinct values. "Its first 200,000 values" means non-blank cells. Then the next sentence says "its 1,777 values", because the profile's `values` leaves out the missing markers. So the sample is said to hold 2,000 values, and two sentences later the same rows hold 1,777. I had to add 1,777 + 223 "N/A" to get back to 2,000. Nothing on the page says that's the sum.
- **Cost:** stuck. I worked it out only by reading the `ColumnProfile` docstring and the code.
- **Plainer wording:** "weight has more than 20,000 different values, too many to check one by one, so only its first 212,345 of 1,000,000 rows were checked: the rows up to its 200,000th non-blank cell. Every count in this paragraph is of those rows."

### 2. "sample" means a random sample everywhere else in the Toolbox
`eda_helper/column_types.py:353`, "checked on a sample". The same phrase is in `sampled_columns_sentence` (`:363`, `:367`) and in both captions in `steps_prepare.py` (`:215`, `:253`).

- **What I expected:** a random sample. As a Green Belt, "sample" tells me the subset stands for the whole column. Elsewhere the Toolbox uses "sample" for exactly that: `cache.stated_sample` says "simple random sample of rows, without replacement" with a seed, and the hexbin captions state their sample.
- **What confused me:** here it means the first rows of the file. If the data is sorted by date, site or supplier, those first rows are one period or one site.
- **Cost:** a reread. I only caught it because the sentence goes on to say "its first rows".
- **Plainer wording:** drop "sample". Say "only its first 212,345 rows were checked (the top of the file, not a random sample)".

### 3. "its row reads from those" on the Types form
`eda_helper/column_types.py:363-368` (`sampled_columns_sentence`), shown on the Report's Types form (`report_prepare.py:574-575`):
> "order_id and revenue each have more than 20,000 different values, so each one's values were checked on a sample, its first rows holding 200,000 values, rather than every row, and its row reads from those."

- **What I expected:** "row" to mean a data row.
- **What confused me:**
  - The sentence just before it says the form "holds no whole row of the data". So "row" means a data row in one sentence and the column's line in the Types form in the next. I had to check `CONTEXT.md` ("one row per column") to work out that "its row" means the form's line for that column. That counts as a glossary stop.
  - "Reads from those" doesn't say what is read.
  - "Each one's ... its first rows" changes subject partway through.
- **Cost:** stuck, plus one glossary lookup.
- **Plainer wording:** "order_id and revenue each have more than 20,000 different values, so for each of them only the first rows (up to 200,000 non-blank cells) were checked, and its line in this form describes those rows, not every row."

### 4. Two counts of distinct values in one card paragraph: "more than 20,000" and "1,000 or more"
The column card (`report_prepare.py:392-399`) puts the sample sentence, "has more than 20,000 different values", in front of the old sentence, "It has 1,000 or more distinct values (counted up to 1,000)". The Types form's `distinct` column also says "1000 or more" for a column the sentence above it says has more than 20,000.

- **What I expected:** one count of distinct values per column.
- **What confused me:** it says "different" in one sentence and "distinct" in the next, with two different floors (20,000 and 1,000). I wondered whether these were two different counts.
- **Cost:** a reread.
- **Plainer wording:** for a sampled column, write "It has more than 20,000 distinct values" in the card and the Types form, and use one word, "distinct" or "different", everywhere.

### 5. "Every count here is of those rows", directly above a histogram of every row
`eda_helper/column_types.py:355`, and the card at `report_prepare.py:397`. Below that paragraph, `_histogram_figure` (`report_prepare.py:508`) draws the histogram from the transform step's bins over every row, with that n in its Source line.

- **What I expected:** "here" to cover the whole card.
- **What confused me:** the card says n = 212,345, and the chart right under it shows nearly a million rows.
- **Cost:** a moment, but I trusted the card less after it.
- **Plainer wording:** "Every count in this paragraph is of those rows; the histogram below counts every row."

### 6. The same long sentence three times on one card
On a sampled column's card the sample sentence opens the counts paragraph, then the `type:` Proposal's evidence, then the `was_missing:` Proposal's evidence (`steps_prepare.py:745-748`).

- **What confused me:** I reread each copy looking for what was different, and none of them differs.
- **Cost:** a moment, three times over.
- **Suggestion:** say it once, in the counts paragraph. In each Proposal write only "Of the 212,345 rows checked, ...".

### 7. The Types form caption: "the rows its values were checked on"
`eda_helper/steps_prepare.py:215-218`:
> "the rows its values were checked on (every row, or a sample of its first rows where it has more than 20,000 different values)"

The same phrase is in the column summary's caption at `:253-255`.

- **What I expected:** the column holds a number, so the caption should describe a count.
- **What confused me:** "the rows its values were checked on" reads like a list of rows.
- **Cost:** a moment.
- **Plainer wording:** "how many rows were checked (all of them, or only the first rows where the column has more than 20,000 different values)".

### 8. You can't see from the Types form alone which columns were cut short
`steps_prepare.py:551-556`: the form gained `rows_checked` but has no `rows` column. The sentence that names the sampled columns is in the Report's paragraph, not in the table.

- **What confused me:** the form exists to be pasted into Copilot. Once pasted, Copilot or the reader only sees one column with 212,345 and others with 1,000,000. You have to guess that a smaller number means a cut-short check rather than a shorter column.
- **Cost:** a reread.
- **Suggestion (the user's decision):** add `rows`, or a yes/no `first_rows_only` column, to the form.

### 9. The column summary's `rows` and `missing` cover different rows
`steps_prepare.py:253-258` and `_column_summary` (`:772-785`):
> "its rows; the rows its values were checked on (...); of those, the rows missing once read ... and their share (a fraction)"

- **What confused me:** `missing` sits next to `rows`, so I first worked out missing ÷ rows, and it didn't match `missing_share`. Then I found "of those".
- **Cost:** a reread.
- **Plainer wording:** "...; `missing`, of the rows checked, not of every row; ...". Or rename the column `missing_of_checked`.

### 10. The module docstring: what a "check" is, and "counting them saves nothing"
`eda_helper/column_types.py:11-16`:
> "Each different value is checked once ... so a million rows of 3,000 different values take 3,000 checks. A column with more than 20,000 different values, such as an identifier, has nearly as many values as rows, so counting them saves nothing"

- **What confused me:**
  - "Checked" is never defined. I guessed it means "tested for whether it reads as a number, a date, and so on".
  - "Has nearly as many values as rows" is not true at the threshold. A million-row column with 25,000 distinct values is sampled, and it is far from unique.
  - The example given is "an identifier". I expected the usual case to be identifiers, but continuous measurements recorded to two decimals (weight, revenue, duration) pass 20,000 distinct values in any big file. So a sampled column is the normal case for numeric columns, not a rare one.
- **Cost:** a reread.
- **Plainer wording:** "Each different value is tested once (does it read as a number, a date, ...?) ... A column with more than 20,000 different values, such as an identifier or a measurement written to two decimals, saves little this way, so only its first rows are tested: the rows up to its 200,000th non-blank cell. Its profile says so."

### 11. The `ColumnProfile` docstring: "the rows every other count is of"
`eda_helper/column_types.py:139-141`:
> "`rows_checked` the rows every other count is of"

- **What confused me:** the phrase is hard to parse. It's also not said whether `distinct`, `top_levels`, `examples`, `mean_length` and `formats` come from the checked rows too. The code shows they do.
- **Cost:** a reread.
- **Plainer wording:** "`rows_checked` is how many rows every other field was read from: all rows, or ... Every other field, including the distinct counts, top levels, examples and formats, is of those rows only."

### 12. Free-text, identifier and missing-marker evidence don't say the rows were cut short
`eda_helper/column_types.py:884-889`: the sample sentence is added only when `proposed_type in TYPE_WORDS or closest_change`. What I got (ran):
> type:note :: "Its values are written text, with a mean of 57 characters, most of them holding a space."
> type:order_id :: "Nearly every value is different: more than 1,000 distinct values, and at least 95% different within each batch of rows read at once."
> missing:weight :: '"N/A" (223) is the only value that keeps weight from reading as numbers (numeric) ...'

- **What I expected:** the comment in the code says the sample sentence goes wherever the evidence "cites counts".
- **What confused me:** these three all cite counts from the first rows (a mean length, "95% different", "(223)"), but none of them says so. Free-text columns are almost always over 20,000 distinct values, so this hits them every time.
- **Cost:** a moment while reading the code. A user wouldn't notice at all, which is worse (see the claims list).
- **Suggestion:** add the sentence, or a short "(of its first 212,345 rows)", to every evidence that quotes a count, including `_marker_evidence` (`:1043`).

---

## Sentences that claim more than their numbers show

1. **`_marker_evidence` (`column_types.py:1046`), not changed, but now wrong for sampled columns (ran):**
   > '"N/A" (223) is the only value that keeps weight from reading as numbers (numeric)'

   It is "the only value" in the first 2,222 rows only. In my run, 50 "12kg" values came later, and they also keep weight from reading as numbers. The sentence says something about every row with no hint that the rows were cut short.

2. **`_type_evidence` on a sampled column (ran):**
   > "100% of its 1,777 values ... read as numbers (numeric)"

   Read with "a sample", a Green Belt takes this as "the column is clean". The values after the sample were never tested, so 100% describes those rows only. Accepting the Proposal turns any later failures into missing. The usual "Accepting turns them into missing values, and the Lineage records how many" line shows only when the first rows had failures, so in this case nothing warns about it.

3. **`sample_sentence` / `sampled_columns_sentence`:**
   > "checked on a sample rather than every row"

   "Sample" tells the reader the subset stands for the column. It is the top of the file, chosen by position, so it may be one period or one site.

4. **`_was_missing_proposals` (`steps_prepare.py:745-756`):**
   > "223 of the 2,223 rows checked (10.03%, 1% or more) are missing once its type is read ... Accepting makes a yes/no column beside it ... true where weight is missing"

   The 10.03% is of the first rows. The proposal acts on the whole column, and nothing says the share in the rest may differ. The wording is correct, but it reads as the column's missing rate.

5. **Module docstring (`column_types.py:13-14`):**
   > "A column with more than 20,000 different values, such as an identifier, has nearly as many values as rows, so counting them saves nothing"

   This is stated as a fact. It is false at the threshold: 20,001 distinct values in a million rows is 2% unique, and counting them would save a great deal.

---

## The three costliest stops

1. **Stop 1: "values" in two senses, and 2,000 against 1,777** (`column_types.py:351-355`). I was stuck. I couldn't reconcile the sentence's own numbers without reading the code, and this sentence opens every Proposal, card and summary about a sampled column.
2. **Stop 3: "its row reads from those"** (`column_types.py:363-368`, on the Types form). I was stuck and needed a glossary lookup to see that "row" meant the form's line and not a data row, right after a sentence that uses "row" for data rows.
3. **Stop 2, with claims 1 and 2: "sample" for the first rows, and evidence that doesn't say so** (`column_types.py:353`, `:884-889`, `:1046`). "Sample" points me to the Toolbox's random sample. Then the missing-marker, free-text and identifier evidence state first-row counts as if they covered every row. "Is the only value that keeps weight from reading as numbers" was false in my run.
