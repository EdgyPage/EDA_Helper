Beginner-reader report: build ticket 08, "A first run's estimate" (worktree `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08, diff against fb93904)

What I read: the user-facing parts of the diff. That covers the `run_plan` module docstring, the `_estimate_artifact` docstring and its table caption, `_estimate_sentence`, the `run_summary.estimate_text`, `is_from_shipped_rates`, `shipped_rates` and `_time_text` docstrings, the `runtime_growth` module docstring and its `--rates` help and refusal text, and `eda_helper/rates.json`. I also ran a first explore Run plan on the `test_run_plan.py` fixture (1,000 rows, using `estimate_plan`) to see the Proposal and table it prints. I edited nothing. The diff does not touch the Statistics guide, the Copilot files or any Workflow notebook.

The first-run Proposal it printed, as written:
> "For explore, 1,000 rows and 5 columns, analysis, graphs, assembly and verification need a baseline and another measured run with matching settings before a time comparison. The Run plan estimates about 0 seconds on the reference machine (0 to 0) for the work counted in the Run plan. The middle uses each step's operations at the median of its seconds per operation in the Runtime profile the Toolbox ships, measured on the reference machine, and the range runs from its fastest to its slowest. The Study holds no finished run of this Workflow yet; once it does, their rates replace these. The other 6 steps need sizes known only during the run."

## Stops

1. **Proposal (from `run_plan._estimate_sentence` and `run_summary.estimate_text`):** "The Run plan estimates about 0 seconds on the reference machine (0 to 0) for the work counted in the Run plan."
   - **Expected:** a time I could plan around, or nothing.
   - **What confused me:** "about 0 seconds (0 to 0)" reads like a bug or like "instant". Only 2 of 9 steps are counted, and the 6 uncounted ones are the slow ones (models, etc.). I couldn't tell whether 0 seconds was the run or a tiny slice of it. The cause is `duration_text` rounding 0.02 s to 0, and the shipped rates now always produce a number. Before this change the Proposal showed shares instead.
   - **Held me:** stuck.

2. **Same Proposal, the sentence before it:** "...need a baseline and another measured run with matching settings before a time comparison."
   - **Expected:** one story about whether a time can be given.
   - **What confused me:** the next sentence gives a time. I couldn't tell whether the two sentences contradict each other or talk about different things.
   - **Held me:** a reread.

3. **"on the reference machine"** (`run_summary.REFERENCE_MACHINE`, used in the Proposal, the table caption and the Run summary caption).
   - **Expected:** "reference machine" to be a defined word, or a sentence telling me how to scale the estimate to my own computer.
   - **What confused me:** it is not in `CONTEXT.md`. I looked it up, which counts as a stop, and found only "Runtime profile ... a named baseline for estimating runtime as a multiple of that reference". Nothing says whether my 1 GB work computer would be faster or slower, so "about 3 hours on the reference machine" doesn't tell me how long my run takes.
   - **Held me:** stuck.

4. **Run summary caption:** "Nothing here names the computer that ran it." It is followed in the same caption by "The Run plan estimated about … on the reference machine (…) for counted work only."
   - **Expected:** no machine named anywhere.
   - **What confused me:** a machine is named in the next sentence. I had to work out that this is a different machine from mine. `runtime_growth`'s docstring says the same thing: "The file names no computer, only that the rates were measured on the reference machine at the profile's commit."
   - **Held me:** a reread.

5. **`run_plan` module docstring:** "...and where the time at the highest rates is more than 3 times the time at the lowest, that it can't estimate yet, with the shares. With no finished run, it reads the rates the Toolbox ships instead ... and says so: "about 3 hours on the reference machine (1 to 6)", however wide."
   - **Expected:** the 3x rule to apply everywhere.
   - **What confused me:** it does not apply to shipped rates, and "however wide" is the only signal. The example "(1 to 6)" is a 6x spread, which the rule just above would refuse.
   - **Held me:** a reread.

6. **`(1 to 6)` / `(2 to 5)` in hours** (`estimate_text`, the new hours unit).
   - **Expected:** a unit inside the brackets.
   - **What confused me:** the range has no unit, so I had to infer it from "hours" in front. With hours now used from one hour up, I'd also expect something like "about 1.2 hours (0.6 to 3)", which is harder to read than minutes.
   - **Held me:** a moment.

7. **Table column `rates_from`**, values "the reference machine" or "this Study's finished runs".
   - **Expected:** the column to be blank on rows that have no seconds.
   - **What confused me:** every row carries the value, including the NaN rows for uncounted steps. That made me wonder whether rates exist for those steps.
   - **Held me:** a moment.

8. **`_estimate_sentence`'s unchanged fallbacks:** "Some counted steps lack earlier rates." and "The Study holds no finished run of this Workflow yet that counted its steps' operations, so the Run plan has no seconds per operation…"
   - **Expected:** wording that fits a first run.
   - **What confused me:** on a first run where a step is missing from `rates.json`, these now fire. "Earlier rates" and "no seconds per operation" are untrue when shipped rates exist but don't cover that step.
   - **Held me:** a reread. I found this by reading the code, not in a printout.

9. **`eda_helper/rates.json`:** `"cleaning_scripts": {"low": 0.0, "median": 0.0, "high": 0.0}` and `"measured": "on the reference machine at commit a5599562…"`.
   - **What confused me:** a rate of zero looks like "free", and a person on the work computer has no git to look a commit up in.
   - **Held me:** a moment.

10. **`runtime_growth` docstring and help:** "`--rates eda_helper/rates.json` writes the rates the Toolbox ships".
    - **What confused me:** I couldn't tell whether I, the user, am meant to run this.
    - **Held me:** a moment.

## Sentences that claim more than their numbers show

- **"about 3 hours on the reference machine (1 to 6)"** together with **"the range runs from its fastest to its slowest"** (`_estimate_sentence`).
  - The range reads like an uncertainty interval for this run.
  - It is actually the lowest and highest of the Runtime profile's few runs, at different sizes (2.5k, 5k and 10k orders, scale 0.05), on another machine.
  - The ticket's own check shows how loose "about" is: for 9,941 orders the measured 4,357 s sits at the very bottom of the range (low 4,356), while the median "about" figure is 7,894, roughly 1.8x off. That check is also in-sample, since the rates were built from those same runs.
- **"The Run plan estimates about 0 seconds … (0 to 0)"**. A definite-sounding time for a run whose costly steps are not counted.
- **"once it does, their rates replace these"**. This implies the estimate gets better. After a single finished run, the Study's rates give low = median = high, a zero-width range that claims more certainty than one run supports. That last part is my reading of `earlier_rates`, not something I saw printed.
- **Run summary: "The Run plan estimated about … on the reference machine (…) for counted work only."** Set beside the measured time on a different computer, it invites a judgement of "faster/slower than expected" that nothing in the text supports.

## The three costliest stops

1. **"about 0 seconds on the reference machine (0 to 0)"** on a first explore run of a small Study. It looks broken, and the uncounted steps are where the time actually goes.
2. **"reference machine"**: undefined in `CONTEXT.md`, with no way to relate it to my own computer, so the estimate can't be acted on.
3. **"need a baseline and another measured run … before a time comparison"**, followed straight away by a stated time.

## Relevant files

- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/run_plan.py
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/run_summary.py
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/runtime_growth.py
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/rates.json
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/CONTEXT.md

The script I ran to print the Proposal is `<scratchpad>`/show08.py (scratchpad, not in the repo).

---

Beginner-reader report, second round: build ticket 08, "A first run's estimate". Worktree: `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08, diff against 4c8b0c7, including uncommitted working-tree changes.

What I read:
- The changed docstrings, captions and sentences in `eda_helper/run_plan.py`, `eda_helper/run_summary.py` and `eda_helper/runtime_growth.py` (module docstring and the `--rates` help).
- `eda_helper/rates.json`, the new `CONTEXT.md` "Reference machine" entry, and `docs/runtime-growth.md`'s new paragraph.
- The ticket's Comments, and the first-round report at .scratch/eda-helper-v0.5/reports/08-beginner-reader.md.

How I got the printouts:
- I printed the first explore Run plan's Proposal and estimate table on `test_run_plan.py`'s fixture (`estimate_plan`, 1,000 rows).
- I called `run_summary.estimate_text`, `run_plan._estimate_sentence` and `run_summary.run_summary_artifact` from `python -c` on hand-built estimate tables.
- I wrote and edited no files.
- The diff touches no Statistics guide entry, Copilot file or Workflow notebook.

Most of round 1 is fixed:
- "0 seconds (0 to 0)" now reads "under a minute".
- "Reference machine" is defined in CONTEXT.md.
- The range names its unit.
- The baseline sentence is reconciled with the estimate.
- `rates_from` is blank where a step has no seconds.
- The fallbacks name the steps with no rate.

The stops below are what is left, or new.

## Stops

1. **`run_plan.py:1290`, `whose = "the work counted in the Run plan"`.** On the fixture the Proposal printed: "The Run plan estimates under a minute on the reference machine for the work counted in the Run plan. … The other 6 steps need sizes known only during the run."
   - **Expected:** a first explore run's time, which is what the ticket promises ("about 3 hours").
   - **What confused me:**
     - Only `run_plan_proposal`, `clean_dataset_and_objective` and `unusual_rows_and_drift` are counted.
     - `distributions`, `predictors_against_targets`, `models`, `segments_and_leads` and `confirmation` are left out. Their stated costs read `p_m` and the `*_fits` counts, which are known only during the run.
     - When an explore plan has projected work, line 1290 overwrites the scope "the 3 of this run's 9 steps it can count" with the vaguer "the work counted in the Run plan".
     - So the reader sees "under a minute on the reference machine" for a run whose models step can take hours. Nothing in that sentence warns that the slow steps are missing.
     - I couldn't tell whether a real first explore will ever state the ticket's "about 3 hours", or always some seconds for the 3 cheap steps. That decides whether Done when's first bullet ("states a time with its range") means anything for explore.
   - **Held me:** stuck.

2. **`run_summary.py:654`** writes " for the 2 of 9 steps it has rates for", and `run_plan.py:1334` writes "for {whose}" after it. What it printed:
   - With all steps counted: "about 1.5 hours on the reference machine (0.5 to 6 hours) for the 1 of 2 steps it has rates for for this run."
   - With some steps uncounted: "… for the 1 of 2 steps it has rates for for the 2 of this run's 3 steps it can count."
   - **Expected:** one scope.
   - **What confused me:**
     - "for for" reads as a typo.
     - It gives two different counts of steps, and I had to work out which one the time covers.
     - "it" is unclear: the Run plan, or the shipped rates?
     - In the same printout: "The other 1 step need sizes…" ("need" should agree with "1 step"; this line is older than the ticket).
   - **Held me:** a reread.

3. **`run_plan.py:1332-1333`:** "the range is the spread from its fastest to its slowest measured run there, not an interval for this computer".
   - **Expected:** to be told plainly what the range is.
   - **What confused me:**
     - "its" and "there" point back two clauses, to the Runtime profile and the reference machine.
     - "not an interval for this computer" can read as "an interval, but for another computer". As a Green Belt I read "interval" as confidence interval, so I wondered whether it is one for the reference machine. It isn't: it is the min and max of the profile's runs.
   - **Held me:** a reread.

4. **`run_plan.py:1336`:** "A slower or busier computer takes longer."
   - **Expected:** something I can act on: whether my work computer is slower or faster than the reference machine.
   - **What confused me:** it is true but gives me no direction. The `CONTEXT.md:640-645` entry says the same. I still can't turn "about 3 hours on the reference machine" into my own run's time.
   - **Held me:** a moment.

5. **`CONTEXT.md:641`:** "The computer the Runtime profile the Toolbox ships was measured on, named only so."
   - **Expected:** a definition.
   - **What confused me:** "named only so" needed a reread. I think it means the Toolbox calls it only "the reference machine" and never names the hardware.
   - **Held me:** a reread. (I came to CONTEXT.md from stop 4, which counts as a stop.)

6. **Study-runs estimate, `run_summary.py` `estimate_text`**, now in hours from an hour up. It printed "about 1.1 hours (1 to 1.2)" and "about 1.7 minutes (1.5 to 2.2)".
   - **Expected:** the same form as the shipped estimate, "(1 to 6 hours)".
   - **What confused me:**
     - The range has a unit on a first run but not on later runs.
     - "1.1 hours (1 to 1.2)" is harder to read than "about 66 minutes (60 to 72)".
     - The ticket keeps this form on purpose (`test_an_estimate_of_hours_reads_in_hours`), but as a reader the inconsistency stopped me.
   - **Held me:** a moment.

7. **`run_summary.py:865`:** "comparing analysis, graphs, assembly and verification with earlier runs would need a baseline and another measured run with matching settings; the Run plan's time estimate doesn't depend on them."
   - **What confused me:** "them" could be the two runs or the four components. "a baseline" here means a baseline run, which nothing defines.
   - **Held me:** a reread. It is much better than round 1's contradiction.

8. **The `estimate_text` docstring, `run_summary.py:621-623`:** "'under a minute' where even the highest is" and "From the shipped rates, as `_shipped_estimate_text` writes it."
   - **What confused me:**
     - The first phrase is elliptical: "where even the highest is" what? I take it as "under a minute".
     - The second sends a public docstring's reader to a private function for the shipped form, which is the case a first run hits.
   - **Held me:** a moment.

9. **`shipped_rates` docstring, `run_summary.py:691`:** "each step's seconds per Operation".
   - **What confused me:** `rates.json` and the `runtime_growth` docstring both say "seconds per million Operations". I had to check that the function divides by `MILLION`.
   - **Held me:** a moment.

10. **The Proposal phrase "The middle uses each step's operations at the median of its seconds per operation"** (`run_plan.py:1334-1335`; the wording is older, and the shipped sentence repeats it).
    - **What confused me:** "uses operations at the median of seconds per operation" made me rebuild the arithmetic: operations × median rate.
    - **Held me:** a moment.

11. **`eda_helper/rates.json`:** `"cleaning_scripts": {"low": 0.0, "median": 0.0, "high": 0.0}` and the commit hash in "measured".
    - **What confused me:** a rate of 0 reads as "free", and someone on the work computer has no git to look the hash up in.
    - **Held me:** a moment. Both are kept by the maintainer's choice.

## Sentences that claim more than their numbers show

- **"The Run plan estimates under a minute on the reference machine for the work counted in the Run plan."** This is the first explore Proposal on the fixture (from `run_plan.py:1334`).
  - It states a definite, reassuring time.
  - The steps that carry the run's cost (models, segments, confirmation) are not in the count.
  - The only warning is a separate sentence, three sentences later, about "the other 6 steps".
- **"about 3 hours on the reference machine (1 to 6 hours)"**, together with "The middle uses … the median".
  - "about" presents the median as the expected time.
  - The ticket's own in-sample check puts the median well off: for 9,941 orders the counted pieces measured 4,357 s, the median estimate was 7,894 s (about 1.8 times), and the measured time sat at the range's floor (4,356).
  - The range comes from only 3 profile runs, and the check uses those same runs, so it is not an independent test.
- **"The Study holds no finished run of this Workflow yet; once it does, its runs' rates replace these."** (`run_plan.py:1337-1338`)
  - This implies the estimate gets better after the Study's first run.
  - After one finished run, low = median = high: a zero-width range that claims more certainty than one run supports. This is my reading of `earlier_rates`; I didn't print it.
- **Run summary caption: "The steps took 2 hours in all. The Run plan estimated about 1.5 hours on the reference machine (0.5 to 6 hours)."** (printed from `run_summary_artifact`)
  - Putting the two side by side invites a judgement of faster or slower than expected.
  - Two different computers and the spread of 3 runs can't support that judgement.

## The three costliest stops

1. **"under a minute on the reference machine for the work counted in the Run plan"** on a first explore. The slow steps are uncounted, and line 1290 hides the "3 of 9 steps" scope (stuck).
2. **"for the 1 of 2 steps it has rates for for this run"** / "… for for the 2 of this run's 3 steps it can count". A doubled "for" and two scopes (a reread).
3. **"the range is the spread from its fastest to its slowest measured run there, not an interval for this computer"**, followed by "A slower or busier computer takes longer". I still can't relate the estimate to my own computer (a reread).

## Relevant files

- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/run_plan.py (lines 1283-1290, 1326-1338)
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/run_summary.py (lines 563-565, 616-660, 691, 863-865)
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/runtime_growth.py
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/eda_helper/rates.json
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/CONTEXT.md (lines 640-645)
- `<user folder>`/Code and Repos/EDA_Helper/.claude/worktrees/v05-08/docs/runtime-growth.md
