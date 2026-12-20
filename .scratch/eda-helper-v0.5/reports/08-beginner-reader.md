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
