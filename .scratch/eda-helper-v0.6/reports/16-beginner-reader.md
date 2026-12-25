# Beginner reader: ticket 16, links between datasets

**What I read**
- The diff of `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-16` against `4f0b1122`.
- No Workflow, Report or Dashboard panel shows any of this yet: outside its own file, nothing in `eda_helper/` calls `links.py`. So I read no notebook or Report.
- To see the wording, I called `evidence_of` on 2,000 synthetic orders with planted faults, and ran the Run file check on a broken `links` section. Texts marked "printed" come from those runs.
- `guide.html` changed only in a recorded hash. No Statistics guide entry covers links or shuffled keys.
- I did not open the Dashboard panel in a browser. I read its text in `dashboard.py`.

## Stops

**1. `eda_helper/links.py:661-664`, printed. Stuck.**
> "50.2% of the matches were known before the cutoff, where shuffled keys give 51.2%."
- Expected: a verdict, or how to read the pair of numbers.
- Confused by: this came from a planted wrong key, and nothing says so. A good key printed "100% ... shuffled keys give 51.3%". I had to work out alone that close numbers mean the key looks no better than chance, and far apart is good. "Shuffled keys" is never explained, no mark is raised, and there is no guide entry to look up.
- Suggest: one sentence, such as "About the same share as shuffled keys means the times give no sign that this key is right."

**2. `eda_helper/links.py:649, 654, 662`, printed. Stuck.**
> "2,000 of 2,000 Target rows have a match. ... 1,335 Target rows can read a row known before the cutoff. 50.2% of the matches were known before the cutoff"
- Expected: 1,335 of 2,000 to be about 67%, the same as the last percentage.
- Confused by: the counts are of Target rows, but the percentage is of pairs (a Target row and a linked row with its key). "Matches" reads like "Target rows that have a match". Only the `LinkEvidence` docstring (`links.py:126`) mentions pairs.
- Also: "cutoff" is never defined in the printed text. I had to look in `CONTEXT.md:349`, inside the Known-at entry.

**3. `eda_helper/run_file.py:33-34` (docstring). Reread three times.**
> "the `cutoff_column`, a time earlier than the outcome that only rows known strictly before it are read for, null for the outcome time"
- Expected: "only rows known strictly before this time are read".
- Confused by: "that only rows ... are read for" doesn't parse. The Dashboard's version (`dashboard.py:260`) is clear.

**4. `eda_helper/dashboard.py:695-696`, against `:264-265`. Reread, and still unsure.**
> "A dataset not listed here is linked by the Unit key."
> "Each Clean dataset that isn't linked by the Unit key, says in a column of its own when a row was known, or has no times."
- Expected: one rule for when to list a dataset.
- Confused by: the first says an unlisted dataset is used. The help at `:284-285` says one with no times is left out. The second sentence is a list of three conditions with no verb, so I first read "says" as its main verb.
- Suggest: "List a dataset here if any of these is true: ...".

**5. `eda_helper/dashboard.py:260-262` (help for the cutoff column). A reread, then a guess.**
> "A time column of the Target's dataset, earlier than the outcome"
- Expected: to be told what happens when some rows break that.
- Confused by: only the `cutoffs_of` docstring (`links.py:245`) says that a row with this time missing reads nothing, and that a time later than the outcome gives way to the outcome. An analyst with gaps in `order_date` would lose those rows' matches with no explanation on the page.

**6. `eda_helper/dashboard.py:277-280` and `run_file.py:38` (known-at). A moment.**
> "Leave it empty for the row's end time, or its time where it has no end."
- Expected: how a date with no hour is treated.
- Confused by: the end-of-day rule is only in `CONTEXT.md:348` and `links.py:11`. A same-day staffing row would go unread and I wouldn't know why. The sentence can also be read as a choice made row by row, but the code picks one column for the whole dataset (`links.py:319-323`), so a row with a blank end time isn't read.

**7. `eda_helper/run_file.py:40-41` and `dashboard.py:281-285` (`fixed`). A moment.**
> "true to say its values never change, such as a product's weight, so a dataset with no times can be read"
- Expected: `fixed: true` to turn time checks off for any dataset.
- Confused by: for a dataset that has times, it changes nothing (`links.py:260`), and nothing says so.

**8. `eda_helper/links.py:235-237` (refusal). A moment.**
> "Nothing links {dataset} to the Target's dataset. Name the Unit key in the Run file's split.unit_key, or this dataset's key columns in links.datasets."
- Expected: clear, and it mostly is, since it gives both fixes.
- Confused by: why the Unit key lives under `split` when the run is about links. An effects run names each dataset's Unit key in the Causal graph (`run_file.py:53`), so I wasn't sure this advice fits effects.

**9. `eda_helper/links.py:614-619`, printed (keys written two ways). A reread.**
> "Ignoring case, spaces, separators, leading zeros and whether a key is a number or text, the Target's dataset and clean-bakes-1 would share 2,000 more keys than as written"
- Expected: the example first.
- Confused by: the long list before the point. The example ("A-00001" and "a00001") made it clear at once. The last line, "Only where they name the same thing, make them alike", is good advice.

**10. `eda_helper/links.py:624-628`, printed (second spelling). A reread.**
> "201 keys there would be the same as one that the Target's dataset and clean-bakes-1 share"
- Confused by: "the same as one" sounds like 201 keys all collapsing into a single key. "Each of 201 keys there would equal a key both datasets share" would fix it.

**11. `eda_helper/links.py:602-604` then `:666`, printed (no times). A moment.**
> "...and it is left out. If they never change ... With no times, whether they run the right way can't be checked."
- Confused by: what "they" refers to, and what "run the right way" means. That phrase is used nowhere else in the printed text.

**12. `eda_helper/links.py:667-669`, printed. A moment.**
> "times can't tell a key from its neighbour's"
- Confused by: "neighbour". I guessed it means order 1001 linked to order 1002's row, which happened at nearly the same time.

**Read without a stop:** the "keys reused" mark, the "two processes" mark, and all five Run file problem sentences I triggered.

## Sentences that claim more than they show

- `run_file.py:32`: "`links`, for explore and effects runs, how other Clean datasets are read for each Target row". No step reads this section yet. Someone who fills it in by hand passes the check, and nothing happens. The Dashboard intro (`dashboard.py:694`, "How the run finds the rows of other Clean datasets...") says the same, but the ticket says that panel is hidden for now.
- `links.py:654`, printed: "2,000 Target rows can read a row known before the cutoff." This was printed for a dataset where 21 keys were marked as reused. It is true of the times, but "can read" sounds like approval of the link.
- `dashboard.py:695`: "A dataset not listed here is linked by the Unit key." Not so for one with no times, which is left out.

I found no claim of cause and no "significant" without a size. The marks hedge well ("may be", "If they name different things"), and the closing "Finding a match doesn't prove that a key is right" is the most useful sentence in the evidence.

## The three costliest stops

1. **Stop 1:** the share beside the shuffled share, with nothing to say what close or far apart means. A wrong key passes with no mark and no plain warning.
2. **Stop 2:** counts of Target rows beside a percentage of pairs, both called matches, with "cutoff" undefined.
3. **Stop 4:** when to list a dataset. The panel's intro disagrees with its own help on datasets with no times.
