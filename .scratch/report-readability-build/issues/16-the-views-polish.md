# 05 and 06's leftovers: the views' polish

Type: task
Status: claimed
Blocked by: 05, 06, 15

## What to build

05 and 06's beginner readers ([05](../reports/05-beginner-reader.md),
[06](../reports/06-beginner-reader.md)) and reviews left these. Each is the maintainer's call
within D17 to D20, D37, D40 and D41:

- **A Headline is the claim alone**: `report_claims.headline_text` returns the claim without
  its pointer, so `report_pages` stops cutting the pointer off and the docstring is true.
- **One set of how-sure words**: Decide's group headings and `how_sure_text` read the same
  "Held up" / "Did not hold up" words from one module-level name in `report_claims`;
  CONTEXT says what "held up" needs that "measured" doesn't. "Not checked" reads as not
  checked on set-aside rows, not as unverified.
- **Decide's numbering and line**: findings keep their run's numbers when Decide puts "did
  not hold up" first; Decide's line doesn't repeat the finding's sentence, calls a number
  that did not hold up what it is, and gives the checking number beside it.
- **Pointers and folds**: a pointer names what its link opens; a table's caption sits inside
  its fold; the section list in Evidence is left out where no section has a Headline, since
  Contents already lists them; the packet line under the Topic index links the folder and
  claims only what it holds.
- **Print and CSS**: the print notice appears only where a view left something out; Brief and
  Decide differ as the view bar promises (`page.VIEWS_CSS`).
- **Words**: one name for an interval ("95% interval", never "95% CI" beside it); no causal
  "changed" in Brief, no "best" for Hsu's comparison, and eda's artefact Headline names what
  it measures.

## Files

- eda_helper/report_claims.py, report_overview.py, report_pages.py, page.py
- the Workflow Report file that writes each overclaim the readers quote
- CONTEXT.md (the held-up entry)
- copilot/05-reading-a-report.md and the file it splits into, copilot/00-start-here.md,
  tools/test_registry.py (COPILOT_FILES), docs/copilot-eval.md
- eda_helper/report_publish.py, report_share.py and where the Report's plan is held (the
  declared-tests line only)
- tests for each

## Done when

- A Headline's `h2` holds the claim and no pointer; a test reads every Workflow's Report.
- Decide's group headings and the how-sure lines share their words; a test holds it.
- Brief and Decide differ on every Workflow's example pages; the shared check holds it.

## Comments

- 2026-12-18, maintainer, from 11's build and its measured round (13 of 14 dev tasks pass):
  also take 11's leftovers here.
  - Split Copilot file 05 (it is at the 9,000-character limit; split, never cut): the
    index and count in `copilot/00`, and `COPILOT_FILES` in `tools/test_registry.py`.
  - In the room that gives: R6 quotes a detectable difference only where the Report gives
    one (T0502 failed on "it gives no detectable difference"); a worked view answer (11's
    Standards 2); 11's reader stops 3, 6, 7 and 13 and the overclaims it found in T0524 and
    T0526 ([its report](../reports/11-beginner-reader.md)).
  - Done when adds: a dev round of the changed files passes, as `docs/copilot-eval.md` says.

- 2026-12-18, maintainer, from 15's build: also take here the overview's line for the
  declared tests it leaves out (explore leaves them out), through a field of the Report's
  plan that `report_publish` and `report_share` carry; and 15's reader stops its Comments
  leave open ([first](../reports/15-beginner-reader-first.md),
  [second](../reports/15-beginner-reader.md)), within these Files or the file each names.
