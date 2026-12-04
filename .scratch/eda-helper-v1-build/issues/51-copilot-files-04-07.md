# Copilot files 04 to 07

Type: task
Status: open
Blocked by: 39, 44, 45, 46, 47, 49

## What to build

In `copilot/`, to the same rules as ticket 50's files (at most 9,000 characters, standing alone,
the instruction rules, the version header, the guardrail):

- `04-answering-proposals.md`: reading a Proposal's evidence and writing a Decision, in the
  notebook or the Dashboard;
- `05-reading-a-report.md`: explaining a Report by quoting its numbers and Artifact ids, under
  the banned-wording list, never a number of its own;
- `06-the-causal-graph.md`: drawing and versioning a Causal graph in the Dashboard, and reading
  effects worded "if the drawn graph is right";
- `07-fixing-a-refusal.md`: from a refusal message to the edit that fixes it.

Each file's evaluation tasks in ticket 49's format. The header and size test is ticket 50's and
covers these files too.

## Files

- `copilot/04-answering-proposals.md`, `copilot/05-reading-a-report.md`,
  `copilot/06-the-causal-graph.md`, `copilot/07-fixing-a-refusal.md`
- the four task files for these Copilot files, one per file, in the layout ticket 49 sets

## Implements

v1-28 Q113 (files 04 to 07), Q114 (the guardrail; quoting the Report's numbers and Artifact ids),
Q115 (Report explanations scored), Q116; the standards' instruction rules.

## Done when

- Ticket 50's header and size test passes on these files (once 50 lands; until then the same
  check run by hand); ticket 49's evaluation runs arms C and R on their held-out tasks and the
  results are linked from this ticket.
- Tests written with `tdd` where a test applies; the Definition of done in `CLAUDE.md`. The files
  are what a user sees: the beginner reader reads them.

## Comments

- **From build 49 (Copilot evaluation, `08482ba`):**
  `05-reading-a-report.toml` exists with one dev sample; create
  `04-`, `06-` and `07-...toml`. File 04's Decisions score as `notebook_code` (`decide(...)`) or
  `run_file_edit` (`decisions`); 06's effects wording as `report_explanation` with
  `is_effects = true`; 07's fixes as whichever kind the fix is. Say "If the drawn graph is
  right" exactly, as `wording` reads it.

- **From build 50 (Copilot files 00-03, `2c7ba9f`):**
  `tests/repo/test_copilot_files.py` already covers your
  files once they exist: the version header, at most 9,000 characters (LF and CRLF), the
  instruction-rules shape (`## Terms`, `## Steps` with `1. `, `## Self-check` last with
  `- **C1**`), each id given once, banned wording (`is_effects` wording for 06), a task file
  with dev and held-out tasks, and every python block outside 03 passing
  `copilot_eval.notebook_code_problems`. 00 routes P4 to P7 and R1, R2, R5 to R7 to your files
  by their full names: keep those names. Keep "Write no other fenced block" in each Output.
