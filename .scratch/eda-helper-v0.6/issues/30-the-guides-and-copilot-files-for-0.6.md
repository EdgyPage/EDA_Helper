# 30: The guide, the Copilot files and the readers for 0.6

Type: task
Status: open
Blocked by: 14, 15, 17, 18, 19, 25, 26, 27, 28, 29, 31 to 37, 39, 40, 42, 43, 45

## What to build

- The Copilot files teach what 0.6 adds: links between datasets, the time rules, marking fixed values, and running a
  Replay script. Split or add files; never cut teaching for the 9,000-character limit.
- Copilot is tested as 0.5's 88 describes, and the personas read 0.6's Reports as 0.5's 89 does.
- One file lists every sentence that changed, before and after, for the user.
- `CHANGES.md` names every published number that moved: 14, 15 and 22.

## Done when

- The Copilot check passes at no lower a rate than the last export's.
- The user has the changed sentences and the personas' findings.

## Comments

- 2026-12-24, from 0.5's closing handoff. 0.5's Copilot sweep left two rules that may reach too far (T0115 and
  T1911, in its ticket 88) and a scorer that reads no number's sign: start there. Its persona sweep asked no reader
  why something was left out of explore: ask that. Any edit to a Copilot file, a Copilot task, a public name or the
  Run file's shape makes the sweep stale, so the sweep comes last. 0.5's D41 keeps its sentences and Reports as they
  are, so its 10 open choices aren't raised again here.

- 2026-12-27, maintainer. **Every guide entry's source is now read:** the 35 that said "no" say "yes", with their sources and what each
  supports. Several claims were corrected. The faults this found in the code are [46](46-faults-the-source-check-found.md)'s, which changes seven of those
  entries again.
