# Beginner reader: ticket 63, no internal references in what ships

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read the user-facing wording
ticket 63 changed, in its working tree before commit: the README template's opening and set-up
steps, a Copilot file (`copilot/00-start-here.md`: no Copilot file needed a change), explore's
Report's two Segments sentences, and the memory wording of the kernel SVM's out reason and three
Statistics guide entries. Advisory only. Its report, as it gave it; what was done with each
stop is at the end.

## README template, lines 1-110 (`docs/main-readme.md`)
- **Line 22 (moment):** "the one folder of Python you paste onto your computer". Paste it from
  where? I downloaded it on my computer. The opening (line 5) says the Toolbox is meant for "a
  computer with no network", so the old wording hinted at a second machine. A possible
  rewording: "paste onto the computer where you will analyse data". **Taste.**
- **Lines 5 and 42-104:** these now read cleanly. "Ask whoever looks after your computer"
  (line 98) is fine.

## `copilot/00-start-here.md`
Nothing in it reads as a planning reference. The ids P1-P7, R1-R9, A1-A2 and C1-C4 are all
defined in the same file.
- **Line 1 (moment):** "EDA Helper 0.1.0" is hard-coded. The README fills its version from a
  marker. This is not a planning word, but it will go stale. **Taste / worth checking.**
- **Line 5 (reread):** "Copilot, given this file, follows the Output when asked which files to
  load." This is the old wording, not part of this change.

## explore Report, Segments (`eda_helper/report_explore.py`)
- **Lines 1120-1123 (reread):** "Segments are groups of Validation rows: ... and Segments of rows
  with similar Predictor values, which only describe."
  - The definition uses the word it defines.
  - "which only describe" leaves me asking: describe what? I had to guess it means they are
    never ranked and get no model of their own.
  - The link right after it opens the guide entry "Clusters of rows alike in their Predictors",
    and the Segment names say "group 2 of rows alike". So the word "clusters" came back the
    moment I clicked.
  - A possible rewording: "...and groups of rows with similar Predictor values, found without
    the Target, which describe the data but are never ranked." **Plainly better.**
- **Lines 1168-1169 (reread):** "The other N, under the floors or of rows with similar Predictor
  values, use the overall model". The "or of" didn't parse at first. A possible rewording: "The
  other N, either too small to rank or grouped only by similar Predictor values, use the overall
  model". **Plainly better.**

## Memory wording (`eda_helper/suite_models.py:217-219`; `docs/guide/kernel-svm.md`, `uncapped-random-forest.md`, `hierarchical-clustering-on-rows.md`)
- **"the 1 GB (2 GB at peak) the Toolbox plans for" (moment, all four).** "Plans for" made me
  ask whether it is a hard limit. I have 16 GB; can I run the kernel SVM? The answer is no: it
  is refused whatever my memory. A possible rewording: "far more memory than the Toolbox is
  built to use (about 1 GB, 2 GB at peak)". Stating once that the refusal holds on any machine
  would answer the question. **Plainly better** in the refusal; taste in the guide.
- **Refusal as it prints:** "...the 1 GB (2 GB at peak) the Toolbox plans for (its Statistics
  guide entry says more)." Two brackets in a row. **Taste.**
- **`uncapped-random-forest.md:17`:** "past 2 GB, the peak the Toolbox plans for". Reads fine.
- **`kernel-svm.md:19-20` (reread, old wording):** "so the fit could only work through it a
  piece at a time". This sounds like a workaround, and then it is not used. A possible
  rewording: "and working through it a piece at a time would take far too long". **Plainly
  better**, though outside this ticket.

## Claims beyond the numbers
None in this wording.

## Most costly stops
1. The Segments definition that uses its own word, with the unexplained "which only describe"
   and the guide entry still headed "Clusters" (`report_explore.py:1120-1123`).
2. "under the floors or of rows with similar Predictor values" (`report_explore.py:1168-1169`).
3. "the Toolbox plans for": does more memory unlock the model? (`suite_models.py:219` and the
   three guide entries)

## What was done

- Fixed, as it suggested: both Segments sentences ("groups of rows with similar Predictor
  values, found without the Target, which describe the data but are never ranked"; "either too
  small to rank or grouped only by similar Predictor values"), and the kernel SVM's out reason,
  now "far more memory than the Toolbox is built to use, about 1 GB and 2 GB at peak, on any
  computer", which also removes the two brackets in a row.
- Left for the user: the README's "your computer" against a phrase naming the second machine;
  the guide entries' "the Toolbox plans for"; the guide entry still headed "Clusters of rows
  alike in their Predictors" and the Segment names "group 2 of rows alike" (a guide title and a
  name the Toolbox writes, beyond this ticket); `copilot/00-start-here.md`'s hard-coded
  version; the kernel SVM entry's "a piece at a time" (old wording).
