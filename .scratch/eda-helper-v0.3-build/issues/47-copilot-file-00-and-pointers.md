# Copilot file 00, the pointers and the evaluation's counts

Type: task
Status: resolved
Blocked by: 42, 43, 46, G16

## What to build

The Copilot files' index for 0.3.0, as G16 lays it out.

- **00 rewritten for 0.3.0**: its index and rules for what 0.3 teaches; the Terms gain 0.3's
  glossary words (02); ids already given never change meaning.
- **The old files' pointers**: a one-line pointer wherever an untouched file's reader now needs
  one of the changed files, each file trimmed to stay under 9,000 characters.
- **The evaluation's counts**: `docs/copilot-eval.md` gives the new task counts; any routing
  task 00's new rules need joins 00's set.

## Files

- `copilot/00-start-here.md`, and `copilot/01-studies-and-runs.md`, `03-a-cleaning-script.md`,
  `04-answering-proposals.md`, `07-fixing-a-refusal.md`, `09-graphs-and-notes.md` (pointers
  only)
- `tools/copilot_tasks/00-start-here.toml`
- `docs/copilot-eval.md`

## Implements

G16 (with D43's layout as the form).

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).
- Tests phase: `tests/repo/test_copilot_file_00.py` pins, through the Copilot files' text and `copilot_eval.tasks_from_text`, 00's Terms defining the 17 words 0.3 added to `CONTEXT.md`, its Index sending each 0.3 topic (search, budget, `fit_weights`, costs, `what_if`, learning curve, Markov blanket, what if, prediction interval and set, paired difference, drift) to the file teaching it, new rules (R14 on) for the what if (02/06), interval (05/10) and drift (05/11) ties, P1-P11 and R1-R13 keeping their files, 2 to 4 new routing tasks (some held out) to 0.3's changed files, and no planning record in 00 or the pointer-only files; 34 fail for the missing text and tasks. The guide's counts stay held by `test_copilot_eval.py`; routing to 12 and 13 is 0.4 ticket 34's.
- Implement phase: rewrote `copilot/00-start-here.md` for 0.3 inside 9,000 characters: Terms grouped to define the 17 new words (and trimmed the old ones), The files and Index name the search, costs, `effects.what_if`, learning curve, Markov blanket, intervals and sets, paired difference and drift; new rules R14 (what if: 02 writes it, 06 reads it), R15 (interval coverage in a Report: 05; a prediction file's interval or set: 10), R16 (drift or unusual rows: explore's Report 05, describe's 11); old ids keep their files. Tasks T0014 (dev, 02), T0015 and T0016 (held out, 10 and 11), one per new rule; `docs/copilot-eval.md` counts 16 and 122. Pointers chosen: 01 R5 to 08 (models and search), 03 R11 to 02 (`columns.features`), 04 R3 to 08 for a Run plan's search, 07 R13 to 08 for the search, 09's Graph request to 05 for reading a model curve; each paid for by trimming "below" from its opening or a few words.
- Fix phase: measured tests/repo/test_copilot_file_00.py for CI shards (`--durations-min=0 -n 0` log, `tools/ci_shards.py measure-log`), adding its entry to `tests/file_seconds.json`.
- Review fixes: 00's Step 1 and 5 now say "Done when you have read it" and "Done when you have picked one", its Output says "it names the closest file in The files", and Rote feature reads "a Predictor made from a column by its type, such as a date's month" (CONTEXT.md's definition); paid for by shorter R14, Toolbox and opening lines (00 is 8,987 characters with Windows line breaks).
- Declined (Standards 1, header wording): kept "Follow the steps in order" in 00, 01, 04 and 07. It is `instruction-rules.md`'s Literal wording, and 10 and the README already use it; "below" would put 01, 04 and 07 over 9,000 characters with Windows line breaks. Files 02, 03, 05, 06, 08, 09, 11, 12 and 13 still say "below". They are outside this ticket's pointer-only edits, so they are left for the maintainer.
- Declined (Standards 2, R2): R2 keeps "Answering a Proposal: 04." Every rule uses the form "request: file" under the heading "when two lines seem to fit", and a verb here alone would break that.
- Declined (Standards smells on `tests/repo/test_copilot_file_00.py`): the tests phase wrote it, and this phase leaves that file's constants alone. The `\b` id match reads only rule text, where no version number appears. `docs/copilot-eval.md`'s counts are held by `test_copilot_eval.py`.
- Spec gap (beginner-reader report): the finish phase runs the reader and links its report, as the Definition of done says; it is not a fix-phase edit.
- 2026-12-10, wording phase: the beginner reader's report is [reports/47-beginner-reader.md](../reports/47-beginner-reader.md). Saved verbatim except its paths, written relative to the repo. Fixed its wording stops 2 ("Copilot, asked which files to load, follows the Output"), 3 ("CSV files or zips", as files 01 and 03 say), 4's parse ("given its parent Nodes"; the blanket's "columns that, once known, leave the rest nothing to add"), 5 ("its options scored by a Stand-in model"), 7 ("combines"), 12 ("a describe run's Report") and 17 (09: "explains the curve"); to stay under 9,000 characters, trimmed "end goal", "each teaches one task", "a fitted model's record" and "meant to hold". Left for the user: the version label (stop 1), Step 5 against the Output when no row fits (stop 13), the Markov blanket's missing hedge that the data search only estimates it, and stops 6, 8-11, 14-16 (01 and 07 sit 4 characters under the limit, so "the search" there cannot grow without a trim elsewhere).
