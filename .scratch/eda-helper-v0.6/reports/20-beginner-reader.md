# Beginner reader: ticket 20, a run saves its versions

**What I read:** the diff, the text around it, and the Copilot and README text that mentions versions. I ran `software_versions()`, `requirements_text()` and the Model card's HTML function on this computer, with and without `threadpoolctl`. I did not run a whole Workflow or open a full Report. The ticket changes no refusal, notebook, Statistics guide or Copilot text. Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-20/`.

## Stops

1. **Model card in the Report**, `eda_helper/report_explore_cards.py:346-347` (unchanged code, new output). **Stuck.**
   > "Fitted with The Toolbox EDA Helper 0.5.0, Python 3.13.16, numpy 2.1.3, pandas 2.2.3, scipy 1.14.1, statsmodels 0.14.6, scikit-learn 1.5.2, Matrix library openblas 0.3.27, openblas 0.3.27.dev, Processor code Haswell, Threads 24, System Windows 11 AMD64."
   - I expected a short list of packages and versions.
   - The new entries are labels with values, run into the same comma list. "Matrix library openblas 0.3.27, openblas 0.3.27.dev" looks like a duplicate or a mistake. Nothing says numpy and scipy each load their own.
   - "Haswell" and "Threads 24" have no explanation, and I couldn't tell whether they matter to my results.
   - The sentence now also appears on cards that show a formula or rules, including the compact form.
   - A list with `name: value`, as the Software list has, would read at once.

2. **The same sentence without `threadpoolctl`. A reread.**
   > "Matrix library not known, Processor code not known, Threads not known"
   - "Fitted with ... Matrix library not known" reads as if something went wrong with the fit.
   - Only `CHANGES.md` gives the reason (threadpoolctl isn't installed). The Report, `versions.json` and the card don't.

3. **Software list in the Report's Run summary**, `eda_helper/report_library.py:427-429` (unchanged code, new lines). **A reread.**
   > "Matrix library: openblas 0.3.27, openblas 0.3.27.dev" / "Processor code: Haswell" / "Threads: 24"
   - The layout is clear, but the three names are new to me and `CONTEXT.md` doesn't define them.
   - I guessed "Processor code" was a serial or model number of my processor. It is the version of the library's code written for a processor type.
   - One sentence above the list would do: these can change the last digits of a result.

4. **`CHANGES.md:29-37`. A reread.**
   > "the matrix library that does the arithmetic, the processor code it chose, its threads and the system"
   - The first phrase helps. "The processor code it chose" doesn't: I didn't know a library chooses code.
   - The entry never says why I'd want any of this. I had to infer that it is for repeating a run and getting the same numbers.

5. **`CHANGES.md:33-34`. A reread.**
   > "If a run took several sittings, `versions.json` holds the versions of the last sitting that ran a step."
   - I had to work out the consequence: after an upgrade between sittings, `requirements.txt` may not match an earlier model, and that model's card is the one to trust.
   - The entry gives both facts but doesn't join them. It also doesn't say that `requirements.txt` follows the same rule.

6. **Header of the packet's `requirements.txt`**, written by `requirements_text` at the end of `eda_helper/run_summary.py`. **A moment.**
   > "# To install them where packages can be downloaded, start from that Python and run:"
   - "Start from that Python" made me pause. I took it to mean an environment with Python 3.13.16.
   - It doesn't say to use a new environment, so I might overwrite the libraries I have.
   - The file pins five libraries and not what they need in turn. "The library versions this run used" sounds complete.

7. **Refusals when a saved model can't be opened**, `eda_helper/predictions.py:284-286` and `583-585` (unchanged). **A reread.**
   > "Use the library versions in the original Run summary, or start a new Explore run."
   - The run now holds a ready `requirements.txt` for this, and neither message names it. I'd copy versions by hand from the Report.
   - The model's own card is the better source if the run took several sittings.

8. **`FittedModel.card` docstring**, `eda_helper/predictions.py:178-180` (unchanged, now out of date). **A moment.**
   > "for any other model, its settings, seed, sample, the libraries' versions and how much each Predictor matters to it"
   - It reads as if a formula card has no versions. Every card now has them, as `CHANGES.md` says.

9. **`copilot/19-a-model-card.md:53`** (unchanged, now incomplete). **A moment.**
   > "`versions` names the libraries used."
   - A pasted card now also has "Matrix library", "Processor code", "Threads" and "System". If I asked Copilot what "Haswell" means, this file wouldn't help it.
   - The sentence also sits in R3, the rule for rules and importances, though formula cards now have `versions` too.

10. **`docs/main-readme.md:473-475`** (unchanged). **A moment.**
    > "It holds the Artifacts the Report cites and the data behind graphs."
    - It mentions neither new file. Without reading `CHANGES.md` I wouldn't know what `packet/versions.json` and `packet/requirements.txt` are for.

The changed docstrings in `run_summary.py`, `report_publish.py` and `model_cards.py` read without a stop. They are internal, so a user wouldn't normally see them.

## Sentences that claim more than they show

- **`requirements.txt` header:** "The library versions this run used". It lists five libraries, not all the run used. After an upgrade between sittings, it lists only the last sitting's.
- **`CHANGES.md:32`:** "so you can install the same ones". This holds for the five pinned libraries only. The matrix library, processor code and system aren't restored by it.
- **`CHANGES.md:29`:** "Every run saves the versions it ran on." For several sittings, the packet holds only the last one's. The entry corrects this itself five lines later.

No changed sentence claims a cause or a statistical result.

## The three costliest stops

1. The Model card's "Fitted with ..." sentence (stop 1): two openblas versions, "Haswell" and "Threads" in one comma list with no explanation.
2. "Matrix library", "Processor code" and "Threads" with no meaning or purpose given where the user meets them (stops 3 and 4), and "not known" with no reason (stop 2).
3. The refusals that send the user to the Run summary and don't mention the new `requirements.txt` (stop 7).
