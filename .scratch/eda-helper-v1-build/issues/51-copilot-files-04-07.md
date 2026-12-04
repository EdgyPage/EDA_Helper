# Copilot files 04 to 07

Type: task
Status: resolved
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
- **From build 51 (code review, Standards and Spec axes on Sonnet):** fixed: explore's
  pruning ids are `prune:<Target>:<columns>` (`steps_explore._pruning_id`), in 04's R1 and R3
  and task T0404; each printed stop's step count is the Workflow's own (prepare 7, explore 8);
  04 says where a stale Decision shows ("Asked again"), gives a transform's value as λ or an
  object, and defines the Split's parts; 06 says the Dashboard checks R1 to R5 and the effects
  run R6, defines "Columns recorded before those", the Calendar Node and "Found in the data",
  its Words paragraph no longer contradicts R7, W2 is written out and W1's step 8 quotes the
  Dashboard's "Nothing to fix" line; 05 sends an effects Report to 06 at step 1 and W2 says
  what Primary means; 07's R7 no longer contradicts itself on a run's name, R11 covers
  `NameError`, `ModuleNotFoundError` (the Workflow notebook's `"../.."` in `sys.path`) and
  `TypeError` with each signature, R2 puts a Python error before every other row, Step 3 and
  Output cover P5 to P7 (steps, not a fenced block), W2 says its other keys are copied from
  `run.json`. Answered, left as they are: cross-file references are routing pointers, as 00's
  are; tasks' Artifact ids are made up, as the scorer reads only the pasted text; 07's W3 is
  prose, since the test refuses a non-notebook python block outside 03; 06's W2 points at
  W1's steps in the same file.
- **From build 51 (beginner reader, on the four files):** its three costliest stops were 07's
  R7 (a run's name against its folder's name), 06's undefined "Columns recorded before
  those", and 04's values for a transform and a pruning Proposal: all three fixed as above.
  Smaller stops left as they are: λ is named, not taught (the Statistics guide's entry is);
  the Segment and Lead lines in 05 are the glossary's; the browser's downloads folder is the
  person's.
- **From build 51 (evaluation):** held-out T0506 failed in arm C at h1 (the reply wrote a
  "95" the Report text didn't hold); the file was tuned on a new dev task, T0508, never on
  T0506. Dev T0701 failed once at d2 (the proxy accepted a free-text Proposal the person
  wanted read as a date); 07's W1 and R3 now teach changing the Proposal to the type its
  warning says to read "anyway", and d3 and h3 pass.

### For other tickets

- **50 (Copilot files 00 to 03) / file 00:** held-out T0505 ("how much bigger is the median
  ... as a percentage") is routed to 02 by 00 in arm R at h1 and h2, so 05 scores 3/4 there.
  00's Index row for 05 lacks phrasings such as "median", "how much bigger" and "as a
  percentage": a line there would route it. Not changed here: 00 is not this ticket's file.
- **55 (the v1 release):** every file 00 names now exists in `copilot/`; the user's two
  decisions from build 50 (bold ids and tables in Copilot files; the CRLF count) apply to
  04 to 07 too: each sits at 8,973 to 8,986 characters with CRLF.

## Answer

Built `copilot/04-answering-proposals.md`, `05-reading-a-report.md`, `06-the-causal-graph.md`
and `07-fixing-a-refusal.md` (8,809 to 8,830 characters with LF, 8,973 to 8,986 with CRLF),
and their tasks in `tools/copilot_tasks/04-..07-*.toml` (04: 3 dev, 4 held-out; 05: 4 dev, 4
held-out, with ticket 49's sample; 06: 2 dev, 3 held-out; 07: 4 dev, 4 held-out), the
held-out tasks written before the files were tuned and unlike their worked patterns.
`tests/repo/test_copilot_files.py` (ticket 50's) covers the four files; it needed no new
check. Each file quotes the committed code: `run.go()`'s printed stop, `decide`, `accept_all`,
`apply_edit` and the Dashboard's labels (04); a Report's sections, badges and labels (05); the
Dashboard's graph panel and checks, and the effects Report's claims (06); the refusals'
wording and what fixes each (07).

Evaluation, held-out, proxy `copilot-proxy` on Haiku (ledger and answers local, in
`.eval-local/copilot/`; arm R reads file 00):

| Round | Arm C | Arm R | A0 (no file) |
|---|---|---|---|
| h1 (first draft) | 04 4/4, 05 3/4, 06 3/3, 07 4/4 | 04 4/4, 05 3/4, 06 3/3, 07 4/4 | 04 0/4, 05 0/4, 06 0/3, 07 4/4 |
| h2 (after review) | 04 4/4, 05 4/4, 06 3/3, 07 4/4 | 04 4/4, 05 3/4, 06 3/3, 07 4/4 | not rerun |
| h3 (07's W1 and R3) | 07 4/4 | 07 4/4 (from the memo) | not rerun |

Dev, arm C: d1 12/12; d2 12/13 (T0701); d3 07 4/4. Arm R's one miss is T0505, routed to 02
by file 00 (see For other tickets). A0's 4/4 on 07 is the refusals' own last sentences, which
say the fix.

`tests/repo`: 795 passed, 1 failed in another ticket's file (`test_readme.py`, ticket 52's,
untracked).
