# 20: The guides and Copilot files for 0.7

Type: task
Status: open
Blocked by: 11, 16, 17, 19, 43, 44, 45

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2), [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5), [D41](../decisions.md#d41---q6), [D42](../decisions.md#d42---q7), [D43](../decisions.md#d43---q8), [D44](../decisions.md#d44---q9)

## What to build

**Keep integrated guidance and release checks.** Update the guide, notebooks, README, Copilot tasks, glossary and changes together. Make a novice explain a row, a fallback and an undefined score from the packet, then run a losing fit by number. Keep the file limits, reader report, Copilot evaluation and export gates.

- The Statistics guide, `docs/`, the README's template, the notebooks and `copilot/` read as one for 0.7: transforms, ratios, flags,
  breaks, routing, model numbers and the scripts.
- Copilot files are split where they don't fit, and never cut. New files join 00's routing and the evaluation's counts.
- How to read a break and a route, with what each can't show, for a reader who has never met either.

## Done when

- Document the selected objective versus threshold policy, role of the all-row comparator and limits of input changes. Ask the reader to explain a disputed term and reconstruct paired errors.
- The beginner reader has read the new parts. The Copilot evaluation's check passes.
- `CHANGES.md` says what a person with a Study from 0.6 will see differently.

## Comments

- 2026-12-30, from 39: the last misses of 0.6's Copilot sweep are in [the handoff notes](../handoff-notes.md#what-06s-last-copilot-sweep-left). Mend them here, with new dev tasks, since any edit of a Copilot file asks for the held-out sweep again.
- 2026-12-30, from 50: `copilot/15-a-lead.md` teaches the "few rows" mark, which the Report now words "wide interval".
- 2026-12-30, from 42: `copilot/02-writing-a-run-file.md`, and the text of `inputs.causal_graphs` in `run_file.py` and `run.py`, don't say yet that a named graph limits an explore run's columns (stop 10 of its reader).
- 2026-12-30, from 05: `copilot/28-the-run-log.md` doesn't know the Model number or the register.
- 2026-12-30, from 30: `copilot/28-the-run-log.md` doesn't know the search's steps or `run_log.search_of`, and says the page shows the same rows as the log, which now leaves those steps out.
- 2026-12-30, from the drift review before the push: files 34 and 35 now name an explore script by its model's number. The Copilot tasks still show 0.6's file names (`tools/copilot_tasks/17-what-a-word-means.toml`, T1705 and T1706, and others): a 0.6 run still has them, so they aren't wrong, but new tasks should show 0.7's.
- 2026-12-30, from the same review: files 34 and 35, and the README, could say in half a sentence that a run from before 0.7 keeps its older script names.
