# Copilot content complete: split files, never cut

Type: task
Status: open
Blocked by: 34

## What to build

The user, 2026-12-10: "Make sure all the content is there. Split or make more files. 9k
character limit is for editing and grokking purposes."

The 9,000-character limit on each Copilot file (Q113, Q116; `docs/agents/instruction-rules.md`)
keeps a file small enough to edit and take in at once. It was never a budget to cut teaching
against. Through 0.2 to 0.4, builders cut content, or left out what a reader asked for, to fit
the limit: every file in `copilot/` now sits within 60 characters of it. This ticket puts that
content back, and splits a file in two, or adds a new numbered file, wherever the content
won't fit.

1. **Find every cut.** Read each Copilot ticket's Comments and reader reports for content cut
   or left out "for room", "under 9,000", "no room" or "to make room". Those tickets are 0.3's
   03, 19, 42, 43, 46 and 47, and 0.4's 03, 30, 31, 32 and 34. Also read `git log -p -- copilot/`
   for removed teaching: an example, a rule or a Terms entry. List each item in Comments with
   where it came from. 0.4's 32 and 34 name these:
   - 02's split and combination examples;
   - 05's Lead example;
   - 08's Model library row description;
   - the units `smallest_difference` uses for a yes/no Target;
   - what `spread_by` names;
   - which pairs AUC counts;
   - capability's percentile and one-sided cases;
   - which default models fit a time-to-event Target;
   - 00's Terms for time-to-event and detectable difference;
   - 00's opening purpose sentence;
   - 00's R9 under Always.
2. **Put each item back**, written to `docs/agents/instruction-rules.md`.
3. **Split by topic where a file overflows.** A file over 9,000 characters splits along a seam a
   person would look for: one task or reading per file, each standing alone. Use new numbers
   after 13, or lettered parts (`05a`, `05b`) if the numbering scheme the tests and 00's Index
   use allows it; choose one scheme and keep it. Each new file gets its own task set in
   `tools/copilot_tasks/`, its own Index line and routing rule in 00, and its own entry in
   `docs/copilot-eval.md`'s counts.
4. **00 routes to every file.** File 00 may itself split, for example into a router and an
   index. Every routing and Terms rule the reader asked for goes in.
5. **Tests:** the existing per-file checks (`tests/repo/test_copilot_files*.py`) follow the
   new files. The tests that count files ("fourteen files") count from the folder or from one
   list, not from a number written in several places. Record each new test file's time in
   `tests/file_seconds.json`.

The simulated Copilot rounds run once, in 35, over the finished set.

## Comments

- Blocks 35.
