# The Run file's 0.3 keys

Type: task
Status: resolved
Blocked by: v02b-47, G2, G3, G4, G13, G14, G18, G19

## What to build

Every key 0.3 adds to the Run file, with its shape and check, written once so the tickets that
use them read the Run file and never change it (reading R6).

- **The keys**, each in `run_file.py`'s fixed order, in `rules.json`'s field lists, in
  `starting_run_file` with its default, and with a field in the Dashboard's panel:
  - `suite.search`: "off", "default" (the default) or "overnight" (D23 Q21, D25 Q1, G4);
  - `suite.pin`: models, each with the stage choices G3 settles; an unknown model or choice is
    refused, naming what is allowed (D23 Q21, D25 Q1);
  - `suite.budget`: G3's form, null for the default (D25 Q5);
  - `suite.fit_weights`: null or "stratum" (D23 Q22);
  - `suite.interactions`: 10, from 0 (off) to 50, past 25 a memory warning (D26 Q4);
  - `suite.coverage`: 0.9, any number from 0.8 to 0.99 running, outside it a warning (D33
    Q17);
  - what runs only when named, in G2's form (`suite.add` names and the feature requests);
  - `objective.costs`: per Target, D34 Q19's matrix in business units, actual class by decided
    class, correct decisions 0 by default and a gain negative, with `units` and a cost column
    as G14 settles; a missing cell is 0 with a warning; a wrong type stops the check;
  - `effects.what_if`: a list of `{"node": ..., "value": ...}` (D21 Q7);
  - `combinations`: the operations "slope by level", "deviation from group" and "combined"
    (D26 Q6), with the warning G19 gives a prepare Run file;
  - `graphs`: the model curve's request form (G18).
- **An out row named** in `suite.only` or `suite.add`: a warning with its reason, read from the
  row's tier in `rules.json`, never a refusal (D21 Q8, reading R8).
- **Which step reads which key** (`workflows.py`): the `suite` keys above and
  `objective.costs` by explore's models step and after; `effects.what_if` by effects' Node
  effects step; a change reruns from the first step that reads it (D25 Q6).
- **The steps G13 adds**, named in `workflows.py`, each a stub in `steps_explore.py` and
  `steps_describe.py` that 34 and 33 fill without renaming; the notebooks' step lists follow.
- A 0.2 Run file still reads, every new key at its default.

## Files

- `eda_helper/run_file.py`, `eda_helper/rules.json` (its Run file section),
  `eda_helper/workflows.py`, `eda_helper/notebooks.py`
- `eda_helper/steps_explore.py`, `eda_helper/steps_describe.py` (the new steps' stubs only)
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_run_file.py`, `test_workflows.py`, `test_workflow_notebooks.py`,
  `test_dashboard.py`, `test_steps_explore.py`, `test_steps_describe.py`

## Implements

D23 Q21, Q22; D25 Q1, Q5, Q6; D26 Q4, Q6; D33 Q17; D34 Q19; D21 Q7, Q8; D31 and D46 Q2 with
G13; G2, G3, G4, G14, G18, G19.

## Done when

- Each key's check refuses an unknown name or a wrong type and warns where reading R8 says,
  each message naming what is allowed.
- A 0.2 Run file reads, every new key at its default.
- The Dashboard edits every new key, its committed page is what `dashboard.py` builds, and the
  parity tests pass.
- The new steps start and stop as stubs; their notebooks are written from their Workflows'
  definitions.
- The refusals, warnings and the Dashboard's new fields are what a user sees: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- Tests phase: the Run file's reader, writer, hash and checks pin old defaults, accepted inputs, refusals and warnings. Workflow tests pin the first affected Step and the unusual rows and drift stubs; the Dashboard and notebooks exercise the published fields and Step lists. The focused run had 50 expected failures and 5 passes on the 0.2 base.
- Implementation phase: the shared Run-file rules supply the new defaults, validation and warnings. The Dashboard matches the Python check and writes the same ordered file. Node 22.3.0 reran the legacy hash examples and compared 0.3 examples containing refusals and warnings with Python. The legacy fixture and hash updates leave the tests-phase cases in place.
- Updated the Prepare transform caller to pass only combinations it makes before the Split. New operations get the Run-file warning and are left for Analysis. Updated explore's existing suite-name caller to accept the new techniques. The Run-file check validates the new argument forms. Other suite names still follow explore's existing checks.
- The Dashboard model picker takes fitted names by Target from the take-away input's `fitted_models` object. Ticket 32 supplies that object, adds the Graph menu row and gives a model curve its own identity.
- The maintainer regenerated `docs/workflows.md` from the Workflow definitions and updated Explore's console step numbers in `docs/main-readme.md` and its existing README check.
- Updated the existing explore stop and Checkpoint expectations for the added Step. The step modules' lists now match the order of their Workflow definitions.
- Updated the runner's piece selector to split by Target when a Step explicitly reads `objective.targets`, preserving the per-Target Checkpoints after narrowing the Objective reads. The maintainer approved a zero-work cost entry for both empty Steps so the stated-work checks remain in force. Ticket 04 replaces those two entries with the analysis costs and removes the empty method.
- Focused verification passed 52 Run-file, Workflow, notebook and Dashboard tests and 115 repo checks. A Prepare caller check passed with a legacy ratio and a Training-only combination in the same Run file: Prepare warned about the latter and proposed only the ratio.
- The follow-up passed 558 cost, standards and generated-artifact checks. A run with two synthetic Targets kept the first Target's Checkpoint and resumed at the second after a stop. The runner split by Target with both whole-Objective and explicit Target-list reads.
- Review fixes: the Toolbox and Dashboard now refuse unknown `suite.add` names, including mistyped techniques, and check the legacy argument forms. Explore's step guard now calls the Run file's name check. The existing control chart run rules and tests against a standard value now read their selector names from the shared Run-file vocabulary in `rules.json`.
- The coverage, what-if and cost checks now reject integral decimal numbers that the Dashboard would write as unsafe JSON integers. Exponent form still works where it survives the return through JSON. A whole-number interaction count such as `10.0` reads as an integer, preserving range and memory warnings. The existing Proposal serializer keeps its number formatting.
- Describe keeps the named-request box with a Describe example. The Explore model controls show on Explore, with interaction and coverage help from the shared rules. The duplicate Graph warning now includes the model in its comparison. Ticket 32 still supplies the model curve's Artifact identity.
- Cost matrices now count missing cells from the named classes and supplied cells. A Target with up to three omissions keeps the existing per-cell wording. A Target with more gets the exact count and three examples. The check collects the examples by skipping full rows and stopping as soon as it has enough. Each missing cell still defaults to zero.
- Node 22.3.0 and Python agreed on checks, warnings and valid hashes for 40 cases, including all five startup files, legacy and G2 suite names, numeric round trips, model curve duplicates and cost matrices. Diagonal matrices of 400, 1,000 and 2,000 classes each produced one warning for 159,600, 999,000 and 3,998,000 missing cells, respectively. The Python warning check took about 1.3, 2.9 and 7.3 ms in one local run, including validation. The Dashboard warning check and hash together took about 3.5, 7.5 and 20.4 ms.
- The [beginner reader report](../reports/03-beginner-reader.md) found that the budget refusal gave JSON instructions for the Dashboard text field, and that the pin and combination help left out available choices and column order. The shared refusal now gives a copyable value and default action for each editor. The Dashboard shows the pin choices from the shared rules and explains the combination operations, and the Prepare warning names Explore.
- Added examples that show what a decision cost, feature request, fit weight, coverage, named method and what-if scenario mean. The notebook and Run-file reference explain the plain fit and the work allowance. The fitted-model label and check name the chosen Target.
- The Workflow overview and notebooks mark the unusual rows and drift step as a placeholder. 33 and 34 remove that note when their respective Workflows produce the results. The Run-file reference describes the model curve request as accepted input awaiting the picker and Report wiring in 32.
- The coverage warning now gives the recommended range only. 25 and 35 need to settle and verify how interval computation handles infeasible coverage, such as 1.2. The Run-file check continues to warn on numeric values outside the range.
- Suite fixes restored the canonical JSON formatting of `eda_helper/rules.json`, with every value and key order preserved. The generated Dashboard still equals its on-disk page byte for byte.
- Outside Files, refreshed the Run file sample in `tests/toolbox/test_dashboard_graph_and_plan.py` by running the shipped Dashboard script with Node.js 22.3.0, the same CSV snippet, and the role and kind controls. The original Python byte comparison still runs. The legacy Explore test now checks that writing an invalid suite name fails and names the allowed rule.
- Outside Files, `tools/copilot_eval.py` now shows a deliberately invalid starting Run file in a repair prompt and uses the Toolbox's own edit check with a valid temporary baseline carrying its original Workflow and Proposals. `tests/repo/test_copilot_eval.py` checks the rendered typo and verifies the grader still refuses an invalid repair, a wrong expected value, a Workflow change, and a Proposal change. The task source and reference reply stay as written.
- Focused verification passed 406 tests across the rules, Dashboard graph and plan, the Explore suite-name refusal, and the Copilot evaluation, with the pytest cache provider disabled.
- The final ordinary pytest suite passed with the default workers. Across the 13 nearby test files, `pytest --full` passed 1,055 tests with one skip in the non-scaling partition and passed all 14 scaling tests serially. Both runs disabled the pytest cache in the worktree. The drift log has no open items.
