# Copilot files 00 to 03

Type: task
Status: open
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
