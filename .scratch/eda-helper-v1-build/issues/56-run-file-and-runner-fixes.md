# Run file and runner fixes (fix wave 3)

Type: task
Status: resolved
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q1: the explore Report says "no transform was offered" for columns prepare transformed;
  `report.py` reads the wrong Lineage step name. Fix it, with a test on a transformed column.
- Q3: `accept_all` skips any Proposal that fails its own check (the Split's balance rule
  among them); it stays open for the person's Decision, which needs a reason. Say so where
  `accept_all` prints what it took.
- Q5: the Run plan stops offering "period" and "grouping and period" sections to explore (the
  Dashboard's copy of the Run plan rules too); periods' own use of Period columns is unchanged.
- Q16: an optional `units` per Target in the Run file (Python check and the Dashboard's), used
  wherever a Report writes a Target's units ("41.2 in order_value's units" becomes "41.2 dollars"
  when given); unchanged when not given.
- Q17: the runner keeps a copy of the Run file beside each Derived set and Causal graph it
  writes, as a Clean dataset does, so each traces to its run.
- Q20: the Run file's `split_folders` becomes `batch_folders` everywhere (Toolbox, Dashboard,
  Reports' labels, Copilot file 02 and the Copilot evaluation's tasks, tests). The glossary
  already calls it a Batch folder.
- Q21: superseded `typed-columns-*` folders are deleted after a prepare export; no `.pyc` is
  written when a Cleaning script loads (bytecode off around the load).
- Q27 (glossary, `cd4a3a7`): only declared hypotheses, and the Confirmation part's checks of
  them, are primary; `records.py` and `report.py` still word "primary" the old way (the drift
  review's note). Match them to the glossary.

## Files

- `eda_helper/run_file.py`, `run.py`, `run_plan.py`, `report.py`, `report_explore.py`,
  `steps_explore.py` (units only), `suite_tests.py` (units only), `dashboard.py`,
  `dashboard.html` (regenerated), `steps_prepare.py`, `study.py`, `cleaning.py`, `records.py`
- `copilot/02-writing-a-run-file.md`, `copilot/07-fixing-a-refusal.md` if it names the field,
  `tools/copilot_tasks/*.toml` that name the field
- their tests in `tests/toolbox/`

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

## Comments

### Hand-ons for other tickets

- **Ticket 57 (example and README):** after Q3 the example's Split carries a warning (its
  supplier strata miss the floors), so `accept_all` leaves it open: the README walk
  (`tests/repo/test_readme.py`, which asserts "Left for you" isn't in `accept_all`'s output)
  and `docs/main-readme.md` need a step that decides it with a reason,
  `run.decide("split", "accept", reason="...")`; so may `test_example.py` and the notebooks'
  text where they run the example's prepare.
- **Ticket 58 (effects):** `steps_effects.py` and `report_effects.py` still write "in the
  Target's units" / "units of {target}": they could read the Target's `units` (Q16), as
  explore does through `profile["units"]`.
- **Ticket 59 (charts and models):** `steps_periods.py`'s Lead text writes bare numbers, the
  same Q16 gap. Its Q8 change makes explore's models step a Decision, which
  `test_report_explore.py::test_the_model_checks_show_their_reasons_and_open_proposals_inline`
  doesn't yet expect (it fails in the shared checkout; not ticket 56's).
- **Copilot file 05** (no ticket in this wave owns it) still says a Primary claim "answers the
  Objective"; Q27's wording applies there too.

### Code review (`code-review`, fixed point `c197872`, sonnet sub-agents)

Standards:

- R3's `units` has no example (`instruction-rules.md`): **answered**, file 02 is 8,987 of its
  9,000 characters counting CRLF; the Copilot evaluation round due before export will show
  whether Copilot needs one.
- `_delete_superseded_caches`' `digits` is a hex suffix: **fixed**, named `suffix`, "hex
  digits" in its docstring.
- The Run file copy is made two ways (`write_clean_dataset(run_file=...)` and a
  `shutil.copyfile` beside `write_derived_set`): **answered**, `write_derived_set` is in
  `clean_dataset.py`, outside this ticket's Files; one `copyfile` in the runner, beside the
  write, is the smaller change. A later ticket can move it into `write_derived_set`.
- Smells (judgement): a units/yes-no Data Clump through `_in_units`; `_leads_artifact` taking
  the profile; `grid_of`'s `units_of` dict for one Target; the balance-rule wording in both the
  Split's warning and its evidence; the Python/JS mirror edits. **Answered:** `units_of`
  follows `grid_of`'s per-Target `predictors` dict, so another caller can name several; the
  profile is what `_leads_artifact`'s callers hold; the evidence says what was done and the
  warning what to do, each read alone; the mirror is the Dashboard's design, held by its tests.

Spec:

- Q27: `report_explore.py` ("these answer the Objective: ... claims on the chosen models'
  scores") and `steps_explore.py` still treat explore's model-score Confirmation claim as
  primary. **Answered:** that claim is set `primary=True` in `steps_explore.py`, which this
  ticket holds for units only; the Report's wording matches what the code does. Left for the
  user: whether a model score on the Confirmation part is primary.
- Q16: effects and periods don't use `units` yet: **answered**, hand-ons to 58 and 59 above;
  the Dashboard's help and the Run file docstring now say explore's Report.
- Q17: the runner writes no Causal graph (the Dashboard saves them), so only Derived sets get
  the copy: confirmed.
- Q21: the match depends on the cache name's fixed-length hex suffix: confirmed against
  `steps_prepare._typed_columns_name` (`fingerprint[:NAME_DIGITS]`); another dataset's caches, whose
  names add a word, aren't matched (tested).

### Beginner reader

[reports/56-beginner-reader.md](../reports/56-beginner-reader.md): ten stops, the costliest the
Primary legend against explore's model-score claim (left for the user), units promised beyond
explore and the deleted-caches line (both fixed).

### Ticket 57's hand-on, folded in (Q2: every printed hint works)

The four `"accept", reason=` hints for a warned Proposal (`run.py`: `accept_all`'s printout,
the bulk and the no-reason refusals; `report.py`: `_how_to_answer`) now write
`run.decide("<id>", <answer>, reason="...")` and say the answer is "accept", "reject", or the
value to use instead, such as a change its warning gives, as ticket 57's Comments give them.
The same held for a fifth: the stop's `Answer each with run.decide, such as
run.decide("<id>", "accept")`, which for a warned or refused first Proposal now writes
`<answer>, reason="..."`. Test: `test_run.py::
test_each_hint_for_a_warned_proposal_names_every_answer_not_only_accept`, on a stub
`type:billing_date` (the example's prepare takes minutes for the same text).

For the README walk (the lead's follow-up): at Step 11 the Step 6 stop now ends
`Answer each with run.decide, such as run.decide("split", <answer>, reason="...")`, and step 4's
`run.accept_all()` prints `Proposals accepted in bulk: 0`, `Skipped, since each carries a
warning or a refusal, and left open for your Decision: 1 Proposal.`, then `Left for you` with
`- split: None of the Split's 20 draws (each a try at dividing the rows) met the balance rule
...` (nine supplier strata below the floors of 100 rows and 5 Units). The walk then needs
`run.decide("split", "accept", reason="...")` before `run.go()`.

## Answer

Each decision holds, with a test written first:

- **Q1:** the Report matched a transformed column's Lineage by a step name no step writes; it
  now matches the entry whose Decision is a `transform:` Proposal (`report.py`,
  `TRANSFORM_PROPOSAL_PREFIX`), so `distance_km_log` is listed "transformed" with its reason.
- **Q3:** a Split that misses its balance rule now warns (`steps_prepare.py`), so
  `accept_all` leaves it open and its Decision needs a reason; `accept_all` prints "Skipped,
  since each carries a warning or a refusal, and left open for your Decision: N Proposals."
  Ticket 57's hand-on is folded in: every hint for a warned Proposal names `<answer>`.
- **Q5:** `run_plan.MAKES["explore"]` offers no "period" or "grouping and period" section, and
  the Dashboard's `planSectionsOf` reads the same `makes`.
- **Q16:** an optional `units` per Target, checked in `run_file.py` and the Dashboard (field
  "Measured in", left out when empty); explore's claims, Leads and effects figure write "41.2
  dollars". Effects and periods don't yet: hand-ons to 58 and 59.
- **Q17:** the runner copies the Run file beside each Derived set it writes, so the Study's
  overview traces it. The runner writes no Causal graph (the Dashboard saves them), so there
  is none to copy beside.
- **Q20:** `split_folders` is `batch_folders` in the Toolbox, the Dashboard, the Reports'
  labels, Copilot file 02 and the Copilot tasks 02 and 07, and the tests (file 07 names no
  field). An older Run file with `split_folders` is refused as an unknown key.
- **Q21:** after a Clean dataset is written, the Study's column caches of the same data under
  other Decisions are deleted and each printed; a Cleaning script loads with bytecode off.
- **Q27:** `records.py`'s Claim and the Report's legend now say what the glossary says. Left
  for the user: explore still marks each chosen model's Confirmation score primary
  (`steps_explore.py`, held here for units only), which the glossary's rule doesn't cover.

Copilot files 02 (and its evaluation tasks) changed, so **a Copilot evaluation round is due
before any export** (`tools/copilot_eval.py`'s stamp holds them).

`.venv/Scripts/python -m pytest -n 2`: every failure is outside this ticket's own work: the
README walk (`tests/repo/test_readme.py`, nine errors at setup: Q3 leaves the example's Split
open at Step 11, the lead's follow-up, what it now prints is above), and
`test_report_explore.py::test_the_model_checks_show_their_reasons_and_open_proposals_inline`
(ticket 59's Q8). One of mine, a units assertion over the whole page that also caught a
model's "back to order_value's units", was narrowed and passes.
