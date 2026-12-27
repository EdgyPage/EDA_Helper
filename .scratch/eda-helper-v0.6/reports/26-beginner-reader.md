# Beginner reader: ticket 26, the joined-columns part

**What I read.** The user-facing text in the diff against 74f6b4fc: `CHANGES.md`, `docs/guide/replay-script.md`, the README text, script text, printouts and refusals, and the `predict` docstring. I also read the earlier reader report and don't repeat its stops.

**What I ran.** I built the ticket's synthetic linked Study (900 orders; bakes, staffing and sites linked) in the scratchpad. I ran three of its predicting scripts on small new files. I edited nothing in the repo.

**What I did not see.** I read no Workflow notebook start to finish and did not open the Report. I also saw no printout for a class Target, a time until an event, or a Cleaning script on the new rows.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-26`.

## What worked without a stop

- The README command with `clean-bakes-1=newer.csv` worked first time. The new order's bake was used and its note went away.
- These messages were clear at once:
  - "4 rows of newer.csv counted once with the Study's of clean-bakes-1, being the same in every column the model reads."
  - "1 row of clean-sites-1 in the Study gave way to those of sites.csv with the same site."
  - "The file nofile.csv, given for clean-bakes-1, was not found, so the rows of clean-bakes-1 in the Study are read."
  - The refusal of `--no-study`, which lists what the script does take.
- Later dates are now counted once on the screen and no longer mark every row.

## Stops

### Stuck

**1. An order that hasn't shipped yet reads nothing, and the reason given is false.**
- `eda_helper/predict_linked.py:355`: "{dataset} has no row of the same {keys}". Two rows had a blank `shipped`, at sites York and Hull. Their cells said "clean-sites-1 has no row of the same site". Both sites are in `sites.csv`.
- One of the two had `promised` filled in. I expected that to serve as the cutoff, since the message says "known before the earlier of its shipped and promised". It didn't: the row read nothing from any dataset.
- With no `shipped` column at all, all 4 rows got the same prediction, 649.424, with the normal interval and `outside_training` = no. The first line still says "4 of 4 got a prediction".
- `shipped` is the outcome time. A person predicting new orders often won't have it yet. The README says "The Target isn't needed" but never says this time is needed, or what to put there (a planned date?).
- Suggestion: say "shipped is missing, so no row of clean-sites-1 could be matched". In the README and the script's opening, name the time columns each new row must have.

**2. `outside_training` says no for a site the run never saw.**
- `docs/guide/replay-script.md:76-77`: "`outside_training` is then yes, as it is for a new level". README: "`yes` where a number or a level the model reads is outside what the Training rows held".
- I gave site "Leeds", in no Training row. The cell said two datasets had no row for it, and `outside_training` was "no". Here site is only a key for matching, not something "the model reads". I worked that out from the script, not the text.
- The README tells me to "Filter on `outside_training` first". Doing that keeps this row, though its staffing and site values are all fills.
- Suggestion: say in the README that a new key, or a row with no linked rows, isn't marked there, so filter on `check_this_row` too.

**3. A mistyped dataset name is taken as the Study's folder.**
- I typed `bakes=newer.csv` instead of `clean-bakes-1=newer.csv`. I expected the clear refusal that `--no-study` gets.
- I got: "The Clean dataset clean-bakes-1 was not found in bakes=C:\...\newer.csv either. If the Study is somewhere else, give its folder after the two files' names." It then read no linked rows and still predicted 5 of 6.
- Cause: `eda_helper/predict_linked.py:64` treats a name as a dataset only if it is known or starts with `clean-`.
- Suggestion: where an argument has `=` and isn't an existing folder, refuse it with the same message.

### A reread

**4. "The cutoff" is never explained where I need it.**
- README (`eda_helper/predict_script.py:243-244`): "matched to each new row by its keys, and known before its cutoff, as the run did". Neither "keys" nor "cutoff" is explained there, or in the script's opening.
- I found it at `docs/guide/replay-script.md:14-15`, in the part about the other script, and in `CONTEXT.md` under **Known-at**. That counts as a lookup.
- Suggestion: "known before the row's cutoff, here the earlier of its shipped and promised".

**5. The reason in the cell is very long, and names one fill of several.**
- "clean-bakes-1 has no row of the same order_id known before the earlier of its shipped and promised (used for bakes_oven_temp_last_by_order_id, bakes_volume_log_last_by_order_id, bakes_trays_last_by_order_id and 4 more), so bakes_oven_temp_last_by_order_id is filled with 200.353, the Training median".
- I read it three times. It names one filled column, so I took the others as not filled. The script's step 13 shows volume and trays are filled too.
- One row in my test had four of these joined by " | ".
- Suggestion: "clean-bakes-1 has no row for this order_id before its cutoff, so all 7 values from it are filled or marked missing".

**6. "To read your files alone" still reads the Study.**
- README (`predict_script.py:255`) and `docs/guide/replay-script.md:99`: "`--without-study-rows` reads your files alone."
- I used it with a file for bakes only. The printout then said "A file of newer rows of clean-staffing-1 wasn't given, so its rows in the Study are read."
- The script's opening does say "A dataset you give no file for is read from the Study". The README and guide don't say it beside the option.
- Nothing on the screen confirmed that the bakes were read from my file alone.

**7. "The last row of clean-staffing-1 that 3 rows read is dated the cutoff's own day, where either has no hour, so nothing shows it came first."** (`predict_linked.py:305`)
- "The last row that 3 rows read" sounds like one row. "Either" of what? "It came first" before what?
- Suggestion: "For 3 rows, the newest clean-staffing-1 row they read has the same date as their cutoff. With no hour on it, it may have come after the cutoff."

**8. Script steps 3 to 9** (`eda_helper/predict_script_text.py:54-75`)
- The long "Read the rows of another dataset" comment repeats almost word for word three times. I compared the copies to find what differed.
- "`only_dates` says which of these had none in the run", beside `only_dates=["known_at"]`: "none" means "no hour". I had to go back a sentence.
- Step 9 passes `outcome_time` and `earlier_cutoff` with `known_at=None`, and its comment doesn't say they still matter. They do: see stop 1.

**9. `predict` and the predicting script want different files.**
- `eda_helper/predictions.py:114-116`: "A Predictor that explore read from another dataset must be a column of the new data, under the name the Report gives it". The predicting script finds those values itself.
- The two tools now share column names and `CHANGES.md:329-331` compares them, but neither text mentions this difference or points to the easier one.

**10. A time until an event: has `outside_training` or not?**
- `CHANGES.md:329`: "Its table has `outside_training`, but for a time until an event". I read "but for" as "but it is for".
- The README's table gives the script's file that column for every Target, while `predict` leaves it out for this one. No reason is given in either place.
- Suggestion: "except for a time until an event".

**11. "a row that is in both counts once: one that is the same in every column the model reads."** (`docs/guide/replay-script.md:97-98`)
- The part after the colon took a second read. It also doesn't warn that two real events differing only in another column count as one. The code's own docstring says so (`predict_linked.py:249`), but I wouldn't see that.

### A moment

**12.** Two near-identical lines, for `shipped` and for `promised`: "The shipped of 6 of 6 rows is later than Training's last". "The shipped of" reads oddly; "`shipped` is later than ... on 6 of 6 rows" is easier.

**13.** `docs/guide/replay-script.md:80`: "another dataset that has no row for the new row". Three meanings of "row" in one sentence, and again at 93-94, "finds each new row's rows of them".

**14.** README's linked example uses `value-elastic_net-full`, but the model the run picked, shown above it, is `value-elastic_net-searched-2`. I wasn't sure which one to run.

**15.** `value-linear_svr-full` gave 441 for every row, and even for amount 900. The other two models gave about 640 to 690 for ordinary rows. The printout said "The predictions run from 441 to 441, and half are at or below 441." The packet's own scores show this model misses by about 222, so it is a poor model, not a script fault. "Every row got the same prediction" would have told me sooner.

**16.** `copilot/10-a-run-s-models-afterwards.md` (R8 and R12) lists the columns of `predict`'s table without the new `outside_training` and `prediction_interval_level`. Someone asking Copilot about them would get no help.

## Sentences that claim more than their numbers show

- **A.** `predict_linked.py:355`: "clean-sites-1 has no row of the same site". False when the real cause is a missing `shipped` (stop 1). This one matters most.
- **B.** README (`predict_script.py:217`): "Filter on `outside_training` first", with "`yes` where a number or a level the model reads is outside". A "no" reads as "safe". In my runs it covered a never-seen site, rows with every linked value filled, and an order 163 days after Training's last date.
- **C.** "Each interval is at the 90% level: it was made wide enough to hold 90% of the Validation rows' actual values." True of the Validation rows. But rows whose linked values are all fills get the same width (18.3 either side) as complete rows, and no text says so.
- **D.** "4 of 4 got a prediction", when all four were the same number because nothing could be matched. The count is right, but it reads as success.

"The later a row is, the less the run's scores may say of it" is fairly hedged. I found no causal claim and no bare "significant" in the new text.

## The three stops that cost the most

1. **Stop 1:** a new order with no `shipped` reads no linked data, is told a dataset has no row for its site when it does, and still gets a confident-looking prediction.
2. **Stop 2:** `outside_training` is "no" for a site the run never saw, and the README says to filter on that column first.
3. **Stop 3:** a mistyped dataset name is taken as the Study's folder, and the script predicts without the linked data.
