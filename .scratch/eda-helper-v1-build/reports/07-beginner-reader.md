# Beginner reader: ticket 07, how far a run got

2026-12-03, Opus, `.claude/agents/beginner-reader.md`, on `checkpoints.progress_text`'s four
texts (nothing run, stopped inside a step, a section changed, all done), the module and
`progress_text` docstrings, and the unreadable-Checkpoint refusal. Advisory only.

## Stops

1. "run.go() carries on at models." Where does `run` come from, and is this an instruction
   or a description? A moment.
2. "each saved as a Checkpoint": CONTEXT.md says a run "resumes after the last step it
   finished", but text C shows it resumes before a finished step whose inputs changed. A
   reread.
3. "already done for revenue / ols; revenue / gamma": `/` reads as a ratio; had to guess it
   means Target and model, `;` between pieces. A reread.
4. "runs again, as what it reads, or the Toolbox's version, has changed since it ran": "as"
   reads as "while"; doesn't say what changed, or whether the pieces saved before are thrown
   away. A reread, close to stuck.
5. "runs again, after the step before it": reads as order, not a reason. Stuck.
6. The all-done text gives no next action. A moment.
7. The module docstring's "(v1-14 Q97)" and "the runner, the one writer": internal
   references. A moment.
8. The refusal's "Delete it, and the run does the step ... again": when, and only that step?
   A moment.

## Claims more than shown

- "A saved result loads back exactly", then exceptions (tuples, dict keys).
- The refusal's "does the step ... again" understates it: every step after it runs again too.
- "has changed since it ran" is certain something changed but can't say what.
- CONTEXT.md's Checkpoint: "resumes after the last step it finished"; resuming follows the
  fingerprints, not the order steps finished in.

## Three costliest

1. Stop 5, "after the step before it", no reason a reader can see.
2. Stop 4, the "as ... has changed" line.
3. Stop 2 with the refusal: both say less reruns than does.
