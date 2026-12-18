# 05 and 06's leftovers: the views' polish

Type: task
Status: open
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
- tests for each

## Done when

- A Headline's `h2` holds the claim and no pointer; a test reads every Workflow's Report.
- Decide's group headings and the how-sure lines share their words; a test holds it.
- Brief and Decide differ on every Workflow's example pages; the shared check holds it.

## Comments
