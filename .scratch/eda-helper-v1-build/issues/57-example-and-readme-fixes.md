# Example Study and README fixes (fix wave 3)

Type: task
Status: resolved
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q2: every printed hint works: the `billing_date` accept hint, the hint that leads to
  applying an edit twice, and the notebook self-check that contradicts README step 21. If a
  hint's text lives in a file ticket 56 owns, write the exact change in this ticket's Comments
  for ticket 56 instead of editing it.
- Q6 (trimmed by the user, Periods are optional): the example Study's staffing is keyed by
  site, so an effects run on it gives each order its own site's staff and the keyless warning
  no longer fires there. Its Periods stay as they are.
- Q6 and Q7 in the README (`docs/main-readme.md`): the periods paragraph says a periods run
  writes a Period set only when it keeps a Period, which the example may not; where it shows
  Leads, one sentence says every Lead in two years of data is partial, since persistence needs
  three. The README's effects walk follows the re-keyed staffing.

## Files

- `eda_helper/example.py`, `eda_helper/notebooks.py`, `docs/main-readme.md`
- their tests in `tests/toolbox/` (`test_example.py`, the README walk test, the notebooks
  test, `test_end_to_end.py` where it reads the example's staffing)

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Answer

Resolved. Each decision of 0.2 ticket 19 this ticket carries:

- **Q2, every printed hint works.** Applying the same edit twice is refused with "run.json has
  changed since the Dashboard opened it", so the notebook's step 2 and the README's step 16
  now say: open `run.json`; if it already holds the edit, the edit is applied already; if not,
  redo it. "changes nothing" now means an edit saved with none of your changes. The notebook's
  self-check lets a Proposal stay open when the Report's Summary lists it as still open, from
  a step not marked ◆. That agrees with README step 21, and stays true after 59's Q8. The
  `billing_date` accept hint is in 56's `run.py` and `report.py`: the exact change is a
  hand-on in the Comments.
- **Q6, staffing keyed by site.** effects joins Nodes only on the Unit key. So the example's
  staffing is now one row per order, keyed by `order_id`, with that order's own site and day
  and that site's staff. An effects run gives each order its own site's staff, with no keyless
  warning and no Calendar Node; `test_end_to_end.py` holds it. The orders and the Periods are
  unchanged.
- **Q6 and Q7 in the README.** A periods run writes a **Period set** only when it keeps a
  Period, which the example may not. Every Lead in two years of data is marked Partial, since
  persistence needs three. Step 4 and the effects walk follow the re-keyed staffing.

The suite at `-n 2` in the shared tree: every failure is in another build's uncommitted files.
In this ticket's files, only the README walk fails, on 56's Q3 and 59's Q8; the Comments hold
the hand-on. The code review and the beginner reader
([report](../reports/57-beginner-reader.md)) are answered in the Comments.

## Comments

**Seams tested** (the `tdd` skill; the lead's brief stood in for the user's confirmation), each
seen to fail first: the example's Raw data (`test_example.py`); an effects run on the example
(`test_end_to_end.py`); a run's `apply_edit` twice and on an edit that changes nothing, against
the notebook's step 2 rules (`test_workflow_notebooks.py`) and the README's step 16 rules
(`test_readme.py`); the explore notebook walk's open Proposals against the self-check; the
README walk's Leads against step 20's sentence, and the periods paragraph.

**Build notes**

- **Q6, staffing keyed by site.** effects joins Nodes only on the Unit key; a Node with no Unit
  key is joined by day alone, and a join by day and site is a new feature in `units.py` (build
  54's note), outside this ticket's files. So the example's staffing now carries the Unit key:
  one row per order, `order_id`, `date`, `site`, `staff_scheduled`, `staff_absent`, each the
  staff the order's own site had that day (a site-day's NULL absence on each of its orders).
  An effects run attaches `clean-staffing-1` with Unit key `order_id`, so each order takes its
  own site's staff: no keyless warning, no Calendar Node Proposal. The orders' bytes are
  unchanged (staffing is drawn after them), so every number the README quotes holds. The
  staffing is cut into two files whatever its rows (`STAFFING_FILES`), so the memory test's
  twenty-fold Study still names all of it in `staffing-1.csv` and `staffing-2.csv`. Raw data
  is 2.5 MB, within the test's 3 MB. The Periods are as they were.
- **Q2, the hints.** The apply-twice hint: a second `apply_edit` of the same edit is refused
  ("run.json has changed since the Dashboard opened it"), never "changes nothing". The
  notebook's step 2 and the README's step 16 now say: if it says `run.json` has changed, open
  `run.json`; if it already holds the edit's values, the edit is applied already; if not, redo
  the edit; "changes nothing" means the edit was saved with none of your changes. (The effects
  notebook's step 1 also says to attach a Node's Unit key where its dataset has one.) The self-check: each Proposal has a Decision "or is one the Report's Summary lists
  as still open: a step not marked ◆ doesn't wait for its Proposals" (true before and after
  59's Q8, and of effects' unmarked steps). The `billing_date` hint lives in ticket 56's
  `run.py` and `report.py`: the hand-on below.
- **Q6 and Q7 in the README.** The periods paragraph says a periods run writes a **Period
  set** only when it keeps a Period, which the example may not; step 20 says every Lead in two
  years of data is marked Partial, since persistence is tested only from three; Step 4 and the
  effects paragraph follow the re-keyed staffing (attach each Node's Unit key, `order_id`).

**Hand-on for ticket 56 (`eda_helper/run.py`, `eda_helper/report.py`): the `billing_date`
hint.** Each hint below writes `"accept"` for a Proposal that warns; for a day-or-month date,
accepting is recorded and the next `run.go()` refuses it. Write the answer as a placeholder
the warning fills:

1. `run.py`, `_accepted_in_bulk_text`: in place of
   `f'Decide each with run.decide, such as run.decide("{warned[0].id}", "accept", reason="...").'`
   write
   `f'Decide each with run.decide, such as run.decide("{warned[0].id}", <answer>, reason="..."): the answer is "accept", "reject", or the value to use instead, such as a change its warning gives.'`
2. `run.py`, `_check_decision`, the bulk refusal: in place of
   `f'Decide it with run.decide("{proposal.id}", "accept", reason="...").'` write
   `f'Decide it with run.decide("{proposal.id}", <answer>, reason="..."): the answer is "accept", "reject", or the value to use instead, such as a change its warning gives.'`
3. `run.py`, `_check_decision`, the no-reason refusal: in place of
   `run.decide("{proposal.id}", "accept", reason="why it is right anyway").` write
   `run.decide("{proposal.id}", <answer>, reason="..."): the answer is "accept", "reject", or the value to use instead, such as a change the warning gives.`
4. `report.py`, `_how_to_answer`, the warning branch: `call = f'run.decide("{proposal.id}", <answer>, reason="...")'`
   and `answers = 'Its warning needs your reason. The answer is "accept", "reject", or the value to use instead, such as a change its warning gives.'`

A test for 56's `test_run.py`: on the example's `type:billing_date`, what `accept_all` prints and
both refusals hold no `"accept", reason=`.

**Hand-on for whichever of 56, 59 lands last, or the lead: the README walk.** Ticket 59's Q8
(in the working tree, uncommitted) marks explore's models step ◆, so the README walk's
`run.accept_all()` takes the model Proposals and none is left open:
`test_readme.py::test_the_proposals_left_open_are_the_models_the_readme_names` fails, the one
failure of this ticket's files in the shared tree. Once Q8 lands, the README's Step 19 (two
stops, Step 5 and Step 6), Step 20's "here three" open Proposals, Step 21 (which models were
proposed and taken; Q14 may drop Gamma and log-OLS), the self-check's explore line, and
`MODELS_LEFT_OPEN` (and the openings check beside it) need rewriting to what the walk then
prints. Ticket 56's Q3 does the same to Step 11: `accept_all` will leave the Split Proposal
for a Decision with a reason, and the walk's `go_until_done` asserts nothing is left. Neither
is written here, since both depend on code not yet committed.

**Code review** (the `code-review` skill, this ticket as its spec, fixed point `c197872`; Sonnet
`review-standards` and `review-spec`):

- Standards: no hard violations. `site_day` names a row position: renamed `site_day_row`.
  The double-indexed NULL mask: its intermediate named (`order_absent_missing`). `rules_quoting`
  repeated in two test files: the standards let tests repeat; kept. The two "has changed"
  rules don't say how to tell the edit was applied: fixed with the beginner reader's stop 1.
- Spec: the `billing_date` hint is a hand-on to 56, as the ticket allows. The periods paragraph
  said more than asked: its "On the example it may take the data as one Period" sentence cut;
  "a Period it keeps is proposed as a Period column, and the Period set is written once you
  accept it" stays, since the old sentence said the accept and dropping it would read as an
  unasked Period set. The docstring's dropped "for the periods Workflow to find as Periods":
  restored. The test's `unchanged.json` renamed to `run.edit.json` in the printed line: kept,
  so the rule's quoted file name is the one a person sees. The self-check is held by the
  explore walk only (and trivially once 59's Q8 lands); an effects walk to the end costs four
  minutes for one line of text, answered by the text test over every notebook.

**Beginner reader** ([report](../reports/57-beginner-reader.md), Opus): the applied-already
rule leaned on an output a re-run erases (fixed: look in `run.json`); "keeps", "any site's",
"named by", "gap" and the effects notebook's missing Unit key reworded; plain error 1 is the
hand-on above.
