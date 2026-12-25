# Beginner reader: ticket 21 (raw data hashed, packet files traced)

**What I read**
- The diff's text in `CHANGES.md`, `docs/main-readme.md` and `CONTEXT.md`, the new refusal, and the changed docstrings. None of the changed docstrings belongs to a function a user calls.
- The packets of one small prepare run and one small explore run on synthetic data. I made them in the scratchpad with `test_trace.py`'s own fixture, which stubs the Report's pages. So I read `trace.json`, `rows.csv` and `cleaning/`, but no full Report.
- The diff changes no Report sentence, Statistics guide entry, notebook or Copilot file.

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-21/`.

## Stops

**1. `rows.csv`, columns `models_read:order_value` and `models_read:weight_kg`. Stuck.**
- Quote, `CHANGES.md:45`: "in explore whether each Target's models read it".
- I expected False to mean a missing value. In my run 389 of 1,528 `training` rows were False for `order_value`, and only 86 of the 389 had a missing `order_value` or `distance_km`.
- The other 303 are `True` in the Clean dataset's `split_left_out` column. `rows.csv` still calls them `training` and gives no reason. I found this only by opening the Clean dataset.
- "Read" is also unclear: Validation and Confirmation rows are True, so it can't mean "fitted on".
- One sentence would have helped: False means the Split left the row out, or a value the models need is missing; True covers fitting and scoring.

**2. `docs/main-readme.md:481`. Stuck, then a guess.**
- Quote: "`packet/rows.csv` gives each row's Raw data source, its number there (counted from 0)".
- I expected to be able to open the raw file and find the row. My source was a folder of two CSV files. `rows.csv` says `raw/orders,1700` and never says which file.
- `raw_chunks`' docstring says the count runs on through the files in name order, but a user won't read that.
- Nothing says that the header isn't counted. In a single file, row 0 is line 2 in Excel.

**3. `CHANGES.md:48`. Stuck.**
- Quote: "Export a Clean dataset again with this version to get all of this for its runs."
- I couldn't tell what to do: a new prepare run, `run.go()` on the old one, or `eh.to_csv`, which the README uses to write the Clean dataset to a file.
- "Its runs" could mean my old explore runs or only new ones. It doesn't say what a run on an older Clean dataset gets. The code leaves out its rows and hashes.

**4. `trace.json`, `steps`, beside `docs/main-readme.md:479-480`. Reread.**
- Quote: "the step that made it and what that step was given to read".
- The key in the file is `reads`, not "given". `raw_data_profile` lists `cleaning/orders-1.py`, though it runs before the scripts do. Each step repeats every earlier step, so the lists don't narrow anything down.
- I took `reads` as what the step used. The words "was given" carry the whole caveat and are easy to miss.
- The README gives no example of following one file back. Three lines would do: the file, its step, its raw files.

**5. `trace.json`, `"step": "report"`. A moment.**
- Six files in each run have it, among them `cleaning/orders-1.py`, `rows.csv` and `versions.json`.
- `report` isn't a step I ran, and no text explains it. For the script it reads as if the Report wrote my script.

**6. `CHANGES.md:42-46`. Reread twice.**
- Quote: "(not for a time to event, and a Bayesian network may read other rows than the ones marked)".
- One sentence holds the source, number, Split part, models' mark and two exceptions. "Not for a time to event" could mean the column is absent or that it is False. The code leaves the column out.

**7. `docs/main-readme.md:479-483`. A moment.**
- The passage is in the prepare step. The README never mentions the `models_read:` columns, so an explore user meets them unexplained.
- Neither the README nor `CHANGES.md` says that a run on several Clean datasets adds a `clean_dataset` column to `rows.csv` and a subfolder for each under `cleaning/`.

**8. "hash", `docs/main-readme.md:479`. A moment.**
- `CHANGES.md:42` explains it ("a fingerprint that changes if one byte does"). The README uses it with no explanation, and doesn't say what I would do with one, such as check that a file is the one the run read.

**9. The new refusal, `eda_helper/cleaning.py:187`. A moment.**
- Quote: "isn't UTF-8 text, so the run can't keep a copy of it. Save it as UTF-8 in the Study's cleaning/ folder, then run run.go() again."
- The cause and next step are clear. It doesn't say how to save as UTF-8, or that an accented letter is the usual cause.
- `cleaning_template.py` lists what a script must do and doesn't mention UTF-8, so the refusal is the first I hear of it.
- `copilot/07-fixing-a-refusal.md` would answer it badly. The message matches both P3 ("The Cleaning script") and P6 ("isn't UTF-8"), and R2 takes the first. P3's rule R6 says to change "only the line the message names", but this message names no line.

**10. `CHANGES.md:49-52`. Reread.**
- Quote: "A source with a Cleaning script is now always cut the same."
- I wondered whether my 0.5 results could change. If a script uses its chunk's mean and 0.5 cut the chunks differently, they could, and the entry doesn't say so.
- It could also be read as approving a chunk's mean. That is still the mean of some rows, not of the source.

**11. Docstrings, `eda_helper/read.py:81-82`. A moment.**
- Quote: "as if `ASSUMED_FREE_BYTES` were."
- The sentence seems to stop early. "As if that much memory were free" reads at once.

`CONTEXT.md`'s **Trace** entry (lines 570-574) was clear. Its contrast with Lineage helped. I had no other reason to open the file.

## Sentences that claim more than they show

- `CHANGES.md:41`: "Every Data packet file can be traced back to the Raw data." The links are what each step was given, not what it used. `versions.json` and `requirements.txt` also "lead" to the Raw data, though nothing in them comes from it.
- `docs/main-readme.md:479`: "The packet also shows where its files came from." Same reason. It shows which step made each file and what that step could have read.
- `trace.json`'s key `reads`: it states as fact something the run didn't record.
- `CHANGES.md:49`: "A Cleaning script gives the same result whatever memory is free." True of the chunks' size. A script that uses random numbers can still differ between runs.

No sentence claims a cause or a "significant" with no size.

## The three costliest stops

1. **Stop 1:** `models_read:` is False for a quarter of the `training` rows, with no reason given.
2. **Stop 2:** a row's number in a folder source doesn't say which file, or how to find the line.
3. **Stop 3:** "Export a Clean dataset again" doesn't say what to run, or which runs gain.
