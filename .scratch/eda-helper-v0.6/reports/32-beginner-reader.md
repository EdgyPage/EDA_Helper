# Beginner reader: ticket 32

**What I read**
- The diff of `CHANGES.md`, `CONTEXT.md`, the two guide entries, `docs/workflows.md`, and the docstrings and messages in `run_file.py`, `links.py`, `units.py`, `steps_effects.py` and `effects_models.py`.
- For context, the unchanged Dashboard help and `copilot/27-an-effects-report-s-events-and-units.md`.
- The real warnings, Lineage and claims, printed by running `tests/toolbox/test_steps_effects_links.py` (all tests passed).

I did not render a full Report or walk a notebook. Quotes marked "printed" come from that run; the others are from the source. All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-32/`.

## Stops

**1. Daily staffing by site: does it give me a value or not?** Stuck.
- `CHANGES.md:81-83`: "A dataset kept by site and day, such as staffing, can now measure a Node: name its keys in the Run file's `links`, and each Unit reads its own site's row."
- `CHANGES.md:88`: "Daily staffing isn't read on the outcome's own day. Set `effects.keyless_lag_days` to 1".
- `docs/guide/total-effect-model.md:87-89` gives the same site-and-day example.
- I expected that linking by site and day gives me that day's crew. But a date with no hour is known at the end of its day. So if my order's `day` is its outcome's day, the matching row isn't known in time and I read nothing.
- `keyless_lag_days` is described only for a Node with no Unit key and no keys in `links`, so it seems not to help here. Nothing says so, or says what to do instead. My guess is a column holding the day before, or a real `known_at` time.

**2. The warning when a linked Node has no row.** Stuck.
- `eda_helper/units.py:1289`, printed: "staffing had no row last known (by its day) before its shipped_at with the site and day of 1 of the 60 Units at shipping, so they have no value from staffing".
- "Had no row last known (by its day) before its shipped_at with the site and day of" took three reads. The first "its" is staffing's, the second the Unit's.
- It doesn't say whether the site and day had no row at all or had one known too late. Those need different fixes, and it offers none. The read-by-day warning does explain dates with no hour.
- Suggested shape: "1 of the 60 Units at shipping has no value from staffing: no staffing row with its site and day was known before its shipped_at."

**3. Which date says when an event was known.** Stuck.
- `docs/guide/total-effect-model.md:66-68`: "Where it names none, that is the end time where the Node names its duration, else the later of the date that prepare split the dataset on and the first date the Node attaches."
- `CONTEXT.md:348-352` gives a different chain, which also has "else its first date column". `eda_helper/run_file.py:44-47` gives that chain without the later-date rule for effects.
- I had to lay the three side by side. I still don't know what happens in effects when prepare split on no date and the Node attaches none. A short numbered list in one place would settle it.

**4. The Copilot file and the Dashboard still tell the old rule.** Stuck, because they contradict the guide.
- `copilot/27-an-effects-report-s-events-and-units.md:72`: "With only dates, the row may have come after the outcome." The new rule doesn't read that row at all.
- Same file, lines 67-68: "takes that day's last row up to its outcome". It is now strictly before.
- Same file, lines 26-27, defines the outcome time only as `effects.outcome_time_column`. It now falls back to prepare's date.
- Same file, line 66 (R7), doesn't mention that `links` can name keys for staffing.
- `eda_helper/dashboard.html:5768`: "Where the Run file names an outcome time, only events before the Unit's outcome count." This now holds when none is named too.
- The ticket already leaves the Dashboard texts to the maintainer. It doesn't mention the Copilot file.

**5. "Had no earlier row that day."** A reread.
- `eda_helper/units.py:1667`, printed: "A staffing row not known before a Unit's outcome isn't read for that Unit, since the outcome was already settled by then: 30 of the 60 Units had no earlier row that day, so no value from staffing: an estimate that uses it leaves them out of its model."
- There are two colons in one sentence and the count is in the middle. The day does have a row; it just wasn't known in time. The reason (only dates) comes a sentence later. I wanted the count and the reason first.
- "Attach times of day" doesn't say where: in the graph, the Run file or the data.

**6. Three limits joined by "or".** A reread.
- `eda_helper/units.py:1585`, printed: "60 picking events that came at their Unit's promised_at or its outcome or after it are left out."
- I couldn't tell what "it" was, or which of the two times counts. "Whichever is earlier" is missing. With follow-up days it becomes "promised_at or its outcome or the end of its 30 follow-up days or after it".

**7. "Clustered by shared row".** A reread.
- `eda_helper/effects_models.py:1199` would give "n = 600 Units on 12 shared rows, standard errors clustered by shared row". Line 1337 would give "Only 12 shared rows stand behind this estimate".
- "Shared row" has no meaning in the claim: a row of what? "12 rows of sites, each shared by many Units" would tell me.
- The guide (`docs/guide/total-effect-model.md:104-106`) adds the case in brackets, then explains only days: "each day's Units count together ... on the days less one".
- `eda_helper/report_effects.py:398-400` still says only "clustered by day". The ticket lists that one.

**8. "The date that prepare split the Target's dataset on".** A reread.
- `CHANGES.md:90`, `docs/guide/total-effect-model.md:62`, `eda_helper/run_file.py:131-132`.
- I expected the outcome time to be something I name. I had to recall that prepare can split by date, then wonder whether that date is my outcome's time. It could be the order date, and then nearly everything would be left out.
- The guide's entry on linked datasets says the Report asks you to check this for explore. The effects entry doesn't say to check it.

**9. The two sentences on a Node's own date.** A reread.
- `CHANGES.md:95-96`: "A Node that attaches no date is read by its dataset's own, where 0.5 counted every event. One that attaches a date earlier than the one prepare split its dataset on is read by the later one."
- "Its dataset's own" what? "One" and "the later one" each needed tracing. An example with two column names would fix it.

**10. The Nodes' table and its caption use different words.** A moment.
- The column (`eda_helper/units.py:77`) is "events left out for coming too late". The caption (line 1430) says "left out for coming or ending at their Unit's outcome time or cutoff, or after it".
- "Cutoff" isn't explained there. The caption's last words, "has them all", made me look back for "them" (all its Units).

**11. The `links` paragraph in the Run file docstring.** A reread.
- `eda_helper/run_file.py:32-42` switches from effects to explore and back inside one paragraph. "A Target row missing either time reads nothing (effects leaves its Unit out), and a time later than the outcome gives way to the outcome's."
- "Gives way to" took a second read. The Dashboard's wording is plainer: "the outcome's time is used instead".

**12. "Read as one that can't be measured".** A moment.
- `docs/guide/total-effect-model.md:85-86`. I had to guess the result: no estimate for that Node, and perhaps none for others that need it held fixed. The printed warning says only "The run goes on without grade."

**13. The refusal for a count on a linked Node.** A moment.
- `eda_helper/steps_effects.py:1455-1459`: "made from each Unit's events, and the Run file links ... by ..., which doesn't say whose events its rows are." It is clear on a second read, and the two ways out are good.

**Read without stopping:** the refusal for different keys (`steps_effects.py:1444`), the refusal for a missing key column (`links.py`, `check_key_held`), the later-date warning, the no-times warning, and the new last sentence on several rows a day (`units.py:1160-1162`).

## Sentences that claim more than their numbers show

- "60 inspection events that came at their Unit's outcome or after it are left out." (printed, `units.py:1585`) These events have only dates. They may have come earlier that day; they just can't be shown to.
- "60 picking events that came at their Unit's outcome or after it are left out." (printed, where the Run file names `posted_at` as `known_at`) The picks came before the outcome and were posted after it. "Weren't known before" would be true in both cases.
- "since the outcome was already settled by then" (printed, `units.py:1659`) With dates only, "by then" is an assumed end of day, not a recorded time.
- "Effects never reads what wasn't known before the outcome" (`CHANGES.md:84`) This holds only if the known-at column is right. The run itself warns that a value "could be read before it was known". A dataset marked `fixed` is also taken on trust, and a Unit with no outcome has all its events counted.

The effect claims I printed give a size, an interval and n, and open with "If the drawn graph is right and complete". I didn't read them as overclaiming.

## The three costliest stops

1. **Stop 1:** daily staffing linked by site and day may read nothing on the outcome's own day, and no text says so or gives a way out.
2. **Stop 2:** the "had no row last known (by its day)..." warning, which is where I would land after stop 1, and which doesn't explain it.
3. **Stop 3:** the known-at rule, told three ways in three places.
