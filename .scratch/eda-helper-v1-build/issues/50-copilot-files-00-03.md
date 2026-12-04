# Copilot files 00 to 03

Type: task
Status: resolved
Blocked by: 05, 33, 37, 39, 48, 49

## What to build

In `copilot/`, each at most 9,000 characters, standing alone, written to
`docs/agents/instruction-rules.md`, its header naming the Toolbox version as `version.txt` holds
it:

- `00-start-here.md`: an index from what a person would type to the file to load, with rules
  for ties;
- `01-studies-and-runs.md`: making and opening a Study and a run, the public names;
- `02-writing-a-run-file.md`: editing a Run file's sections, checked as ticket 05 checks;
- `03-a-cleaning-script.md`: writing a Cleaning script from the template (ticket 33).

What Copilot is given: column names, Run file sections, Report sentences and refusal messages;
for types, the Types form, not data rows. The honesty guardrail in each: Copilot writes only Run
file edits, Cleaning scripts and notebook cells calling the public names, never Toolbox code, and
never computes or invents a number. Each file's evaluation tasks (dev and held-out) in ticket 49's
format. The test that every Copilot file's header matches `version.txt` and its size is at most
9,000 characters.

## Files

- `copilot/00-start-here.md`, `copilot/01-studies-and-runs.md`,
  `copilot/02-writing-a-run-file.md`, `copilot/03-a-cleaning-script.md`
- the four task files for these Copilot files, one per file, in the layout ticket 49 sets
- `tests/repo/test_copilot_files.py`

## Implements

v1-28 Q112 (what Copilot is given; the Types form), Q113 (the eight files; 00 to 03 here), Q114
(the guardrail), Q116 (the version header held to `version.txt` by a test); the standards'
instruction rules, "For Copilot files alone".

## Done when

- The header and size test passes for every file in `copilot/`; ticket 49's evaluation runs arms
  C and R on these files' held-out tasks and the results are linked from this ticket.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The files are what a user
  sees: the beginner reader reads them.

## Comments

- **From build 49 (Copilot evaluation, `08482ba`):**
  the task files `00-start-here.toml`, `01-studies-and-runs.toml`,
  `02-writing-a-run-file.toml` and `03-a-cleaning-script.toml` exist, each with one dev sample:
  add your tasks to them (held-out ones before tuning), keep or rewrite the samples. A Copilot
  file's numbered ids (`P3`, `R7`, `W1`) are what the proxy names on its `Used:` line. The reply
  formats the harness asks for are in `copilot_eval.REPLY_FORMATS` (a Run file edit as whole
  sections in one JSON object; a Cleaning script in one Python block; notebook cells in Python
  blocks): file 02 and 03 should teach the same shapes. Run arms C and R held-out as the Answer
  says.
- **From build 50 (code review, Standards and Spec axes on Sonnet):** fixed: each Step now
  has a Goal; terms defined at first use (Report, Statistics guide, Study, Run file, Unit,
  Derived set); Lineage defined as `CONTEXT.md` has it; 00 gained the "No row fits" step,
  split the person's Steps from Copilot's Output, and routes "apply my edit" to 01; 01's R2
  (a Study in a subfolder) no longer contradicts R6 (the notebook's `sys.path` line), R4 says
  to open by folder name when two Workflows' runs share a name, R7 lists every way `run.go()`
  stops (Run plan rejected included), R8 says the person moves `run.edit.json` out of the
  browser's downloads; 02 R8 adds `inputs.derived_sets` to explore, W3 (periods) carries its
  `objective`, R9 and R12 say what each key means and what to do when a method is named;
  02 and 03 say "Write no other fenced block"; 03 R1 allows R6's imports, R9 "at most one
  script, only for a source that needs one", R10 covers symbols such as `€`, W5 masks before
  it filters, R12 asks for the Types form only once prepare has written one; held-out tasks
  no longer mirror the worked patterns (01 and 02's patterns renamed); files written LF.
  Answered, left as they are: bold ids (`**R7**`) and tables for Patterns and the Index, which
  the proxy names on its `Used:` line and the test reads, against the instruction rules'
  plain lists (see the user's decision below); 00 names 04 to 07, which ticket 51 writes; a
  control chart with no date column is not taught (minor, explore's own refusal says why).
- **From build 50 (beginner reader, on the four files):** its three costliest stops were
  00 naming files 04 to 07 that don't exist yet (left: ticket 51), 01's subfolder path against
  the Workflow notebook's `sys.path` line (fixed in R2 and R6), and two Workflows' runs sharing
  one name, so `open_run` refused (fixed in R4). Its smaller stops (undefined Report, Statistics
  guide and Lineage; `accept_all`'s warning) are fixed as above.
- **For the user to decide (build 50):** whether the instruction rules should carve out
  bold ids and tables for Copilot files, which the evaluation's `Used:` lines rely on; and
  whether the size test should keep counting each file with CRLF line endings too (the work
  computer may check them out so), which costs about 180 characters a file.

### For other tickets

- **51 (Copilot files 04 to 07):** `tests/repo/test_copilot_files.py` already covers your
  files once they exist: the version header, at most 9,000 characters (LF and CRLF), the
  instruction-rules shape (`## Terms`, `## Steps` with `1. `, `## Self-check` last with
  `- **C1**`), each id given once, banned wording (`is_effects` wording for 06), a task file
  with dev and held-out tasks, and every python block outside 03 passing
  `copilot_eval.notebook_code_problems`. 00 routes P4 to P7 and R1, R2, R5 to R7 to your files
  by their full names: keep those names. Keep "Write no other fenced block" in each Output.
- **55 (the v1 release):** don't export while `copilot/00-start-here.md` names files 04 to 07
  that don't exist; consider a test that every file 00 names is in `copilot/`.
- **52 (README tutorial):** 01 R1 teaches that the person's notebook sits in the folder that
  holds `eda_helper/`, with each Study beside it; teach the same layout.

## Answer

Built the four Copilot files in `copilot/` (6,457 to 8,818 characters, each under 9,000 with LF
and with CRLF), their tasks in `tools/copilot_tasks/00-..03-*.toml` (00: 5 dev, 5 held-out; 01:
3 dev, 4 held-out; 02: 4 dev, 4 held-out; 03: 3 dev, 3 held-out, written before the files were
tuned), and `tests/repo/test_copilot_files.py`, written first (45 tests). The test holds each
file's header to `version.txt`, its size, its shape, its wording, and its code to the Toolbox:
01's signatures are each public name's own, 02's JSON passes the Run file check merged into a
starting Run file, and 03's scripts pass the safety reader and run on Raw data through
`cleaning_script_records`.

Evaluation, held-out, proxy `copilot-proxy` on Haiku (ledger and answers local, in
`.eval-local/copilot/`):

| Round | Arm C | Arm R | A0 (no file) |
|---|---|---|---|
| h1 (first draft) | 00 5/5, 01 4/4, 02 4/4, 03 3/3 | 01 4/4, 02 4/4, 03 3/3 | 01 0/4, 02 3/4, 03 0/3 |
| h2 (after review) | 00 5/5, 01 4/4, 02 4/4, 03 3/3 | 01 4/4, 02 4/4, 03 3/3 | not rerun |

`tests/repo`: 752 passed, 2 failed in other tickets' files (`test_build_guide`'s deep-learning
entry, being edited; `test_code_audit`'s finding in `tests/conftest.py:37`).

- **From build 51 (Copilot files 04-07, `3bf579b`):**
  held-out T0505 ("how much bigger is the median
  ... as a percentage") is routed to 02 by 00 in arm R at h1 and h2, so 05 scores 3/4 there.
  00's Index row for 05 lacks phrasings such as "median", "how much bigger" and "as a
  percentage": a line there would route it. Not changed here: 00 is not this ticket's file.
