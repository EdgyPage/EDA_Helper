**Beginner reader on 0.6's ticket 18: summaries of a linked dataset**

**What I read**
- The whole diff.
- The two changed Statistics guide entries and `CHANGES.md`.
- The Report of the ticket's own synthetic explore run: 960 orders, 2 to 6 bakes each, where the Target follows the mean oven temperature. I built it in the scratchpad and changed no repo file.

I didn't redo the cheat sheet, the other docstrings or a Workflow notebook. The diff changes no public `eh.*` docstring. I didn't see two texts rendered: the refusal of a pinned list, and the text for a dataset with no times. I read those in the code.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-18`.

## Stops

**1. The Predictor record leaves out the summary the winner leans on. Stuck.**
- Where: Report, Model selection, "What explore left out". `eda_helper/report_explore_pruning.py` writes this part, and the ticket added one sentence to it.
- Quote: "Of the 4 Predictors offered, the chosen model for value reads 4." Then "The record of every Predictor of value."
- Expected: the chosen model's Predictors, with the mean among them.
- Confused by:
  - The leaderboard and the list table on the same page say the model reads 5.
  - The record's table has no row for `bakes_oven_temp_mean_by_order_id`. The Model card gives it an importance of 13.95 (13 to 15.15), and `amount` has 1.046.
  - I thought the winner wasn't using the mean. Only the Model card settled it.
- Would help: one sentence saying the model also reads a summary, which wasn't "offered", with its name.

**2. The caption sentence on what the summary lists hold. Stuck, read three times.**
- Where: `eda_helper/report_explore_leaderboards.py:171`, shown above the predictors stage table.
- Quote: "The search also added to full, which holds the last value of each linked column, a summary of the linked rows known before the cutoff, or of all with the key where no time is read, each kind a list of its own: mean, lowest and highest, of each number column; ..."
- Expected: "`mean` is `full` plus the mean of each number column."
- Confused by:
  - The object of "added" comes after a long aside, so I first read "a summary" as something `full` holds.
  - "or of all with the key where no time is read" didn't parse until I had read the guide.
  - `full` was "every Predictor" a few lines up. Here it "holds the last value of each linked column".
  - It sounds as if `full` itself was changed.
- Would help: two or three short sentences, with the no-times case only where it applies.

**3. "One summary" is sometimes several columns. Stuck.**
- Where:
  - `docs/guide/guided-search.md:120`: "`full`, and one summary of the rows of each linked dataset"
  - `docs/guide/columns-from-linked-datasets.md:28`: "Each summary is a Predictor list of its own"
  - `eda_helper/run_plan.py:1946`: "each add one summary of a linked dataset's rows to the last values"
- Expected: one added column for each list.
- Confused by: line 30 of the second file says "of each number column". So with `oven_temp` and `trays`, does `mean` add one column or two, or are there two lists? The code adds both to one list. Only "each kind of summary" (Report, EDA page) and "one kind of summary" (line 88) say it right.
- Would help: "kind of summary" everywhere, and one example with two number columns.

**4. What a row with nothing to sum up gets. A reread, then a guess.**
- Where: `docs/guide/columns-from-linked-datasets.md:37`
- Quote: "Where there is no row to sum up, the models read the Training median, with a column that marks those rows."
- Confused by:
  - Line 31 says `count` is "0 where there are none". So is it 0 or the median? The code keeps 0 for `count` and fills only the other four.
  - The Report's Lineage says "Missing where there are none", a third wording.
  - For new rows, I can't tell whether to leave the cell empty or fill it myself.
- Would help: "`count` is 0; the other four are filled with the Training median."

**5. The time column isn't named after its list. A reread.**
- Where: `docs/guide/columns-from-linked-datasets.md:39`
- Quote: "The summary's column is named the same way, such as `bakes_oven_temp_mean_by_order_id`."
- Expected: `bakes_time_since_last_by_order_id`.
- Confused by: the Report shows `bakes_hours_since_last_by_order_id`, and it can also be `bakes_days_since_last_...`. The guide tells me to give new data "that column too", so the exact name and unit matter. It names neither these nor `bakes_count_by_order_id`.

**6. The fits don't add up against the budget. A reread.**
- Where: Report, the Search plan's caption. The new sentence is at `eda_helper/run_plan.py:1946`.
- Quote: "The search reads it as 6 fits ... 10 of the fits are on them. In all, the plan makes 33 model fits."
- Confused by: how 10 fits come out of 6. Also why 10 for 5 lists: two stand-ins each, which is said several sentences earlier. The budget wording is older, but the new number makes the clash plain.
- Would help: "10 of the plan's 33 fits, two for each list."

**7. The sentence introducing the summary columns. A reread.**
- Where: `eda_helper/report_explore_opening.py:231`, shown on the EDA page.
- Quote: "Some rows have several rows here known before its cutoff, so explore also summed those up."
- Confused by:
  - "Rows" means orders, then bakes. "Its" has no singular to point to.
  - "Summed up" next to a mean made me think of a total.
  - It doesn't say how many orders have several bakes, though the line above counts everything else.
  - The list of names follows "The tests, the screens and the interactions don't:", so the names read as what those don't do.
- Would help: "N of 960 orders have more than one bake before the cutoff", with the names right after "these columns".

**8. "Several rows a key". A moment.**
- Where: `eda_helper/steps_explore_search_lists.py:51`, shown on every searched Model card and in the stages caption.
- Quote: "where a linked dataset has several rows a key, the search also tries adding a summary of them to every Predictor"
- Confused by: "adding a summary to every Predictor" sounds like changing each Predictor. It means beside the full list. It also leaves out "before the cutoff", which decides whether the lists exist.

**9. The refusal of a pinned summary list. A reread.**
- Where: `eda_helper/steps_explore_search_lists.py:225`
- Quote: "mean has no list: no linked dataset that this Target reads gives a mean of a number column that varies, which takes several rows a key before the cutoff."
- Confused by: "that varies" could belong to the column or the mean, and "which takes" has no clear subject. For a dataset with no times, no cutoff applies. It doesn't say what to do next, such as remove the pin or name another list.

**10. When `time_since_last` is missing. A moment.**
- Where: `docs/guide/columns-from-linked-datasets.md:33`
- Quote: "A dataset whose values never change has none."
- Confused by: "none" of what, and how the Toolbox knows. Line 64 explains `fixed`, 31 lines later.
- Would help: "A dataset set to `fixed` in `links` has no `time_since_last`."

**11. The count's origin. A moment.**
- Where: Report, Lineage of `bakes_count_by_order_id`. The reason is written at `eda_helper/steps_explore_dataset.py:489`.
- Quote: "The count of the rows of clean-bakes-1 ... Made from baked_at."
- Confused by: a count of rows made from a date column. The date only decides which rows count.

**12. What the pins mean, in the Copilot files. A lookup that failed.**
- Where: `copilot/20-the-guided-search.md:50`
- `CHANGES.md:259` says "`suite.pin` can name them", but this file's list of choices has none of the five. The ticket already records this as left to do.

## Sentences that claim more than their numbers show

- `docs/guide/columns-from-linked-datasets.md:36`: "A summary reads the same rows as the last value, so none after the cutoff." Lines 58 to 63 of the same entry say a row dated the cutoff's own day is read although its order isn't known, and may have been written after the outcome.
- `CHANGES.md:256`: "No summary reads a row from after the cutoff." The same exception applies and isn't mentioned.
- `CHANGES.md:255`: "A Family takes one only where it is shown better on the Validation rows." Also `docs/guide/columns-from-linked-datasets.md:35`: "a Family takes one only where it is shown better than every Predictor alone". The Report's own rule has an exception: "Where no such interval can be made, the search takes the list with the smallest loss."
- `docs/guide/columns-from-linked-datasets.md:35`, "better than every Predictor alone", can also be read as better than each single Predictor. It means better than the `full` list.

No new sentence claims a cause, and I found no "significant" without a size. These read well: "A list that no Family takes isn't shown to be useless", and the Model card's sentence giving the 6.964 drop with its interval.

## The three costliest stops

1. **Stop 1:** the record says 4 of 4 Predictors and leaves out the one the winner leans on most. It led me to a wrong conclusion.
2. **Stop 2:** the caption sentence on the lists, the main place a Report reader learns what they are.
3. **Stop 3:** "one summary" where a list adds one column for each number column.
