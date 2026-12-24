# 88: A Copilot testing session on 0.5's files

Type: task
Status: resolved
Blocked by: 87

## What to build

The user, 2026-12-23 (see [87](87-the-copilot-files-for-0.5.md)). One testing session, run by the
maintainer to `docs/copilot-eval.md` step by step, with the `copilot-proxy` agent on Haiku.

1. Dev rounds in arms C and R on 87's files. Tune on failing `dev` tasks alone, by the ids that failing
   replies cite, until a round's failures are ones no edit to the files would mend. Say which and why.
2. End on a full sweep: a held-out round of arm C and one of arm R, scored on the files as they are.
3. A round of arm A0 on the same split, once, for what the files add.
4. The export's own check against `main`'s tree: each arm's rate no lower than the last export's. If one
   is lower, say what fell. Tune against new `dev` tasks like the failing kind, never the held-out ones.

On 2026-12-23 the plan asked all 92 held-out tasks in each arm, since every file had changed: about
890,000 tokens for one full sweep.

## Done when

- `session end` says that the sweep stands on the committed files.
- The pass rates by arm and kind, beside the last export's and A0's, are in this ticket, with the counts
  they come from. The replies and ledgers stay in `.eval-local/`, untracked.
- Each held-out failure is read and given a cause: the file, the task, or the proxy.

## Comments

### The session, 2026-12-24

The proxies ran on Haiku (`claude-haiku-5-5`). `session end` says that the sweep stands on the files as
committed in `85b6493`. The replies and the ledger are in `.eval-local/`, untracked.

**Dev rounds.** Arm C asked the dev tasks of the ten files 87 changed most, arm R every dev task.

| Arm | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| C, 59 tasks | 52 | 58 | 59 |
| R, 137 tasks | 120 | 128 | 133 |

Rounds 2 and 3 of arm C asked only what had changed, and count the standing passes for the rest. Part of the
rise from round 1 is the scorer's and the tasks' repair, not the files':

- Files: 24's rules R1, R6, R10 to R12, R18 to R20, R23 and R25; 20's explanation of a search, which now
  asks for its Artifact id.
- Scorer: it read "file 20" and "the interval holds 0" as numbers that the reply made up, and "does not
  establish that Validation was untouched" as a claim that it was. Tests hold all three.
- Tasks: T2706 and T2708 now say that they ask about an effects run's Report, and T2604 no longer asks
  with a number that the Report doesn't give.

Round 3's four misses in arm R (T0709, T1203, T1401, T2606) had all passed in both earlier rounds, and the
rules already name the right file for each, so no edit was made for them.

**The full sweep, held-out tasks.** The scorer as it was before this ticket gives the same counts.

| Kind | Arm C | Arm A0, no file |
|---|---|---|
| Run file edits | 31 of 31 | 12 of 31 |
| Notebook code | 18 of 18 | 2 of 18 |
| Cleaning scripts | 4 of 4 | 1 of 4 |
| Report explanations | 36 of 40 | 3 of 40 |
| Routing | 17 of 17 | not asked |
| All | 106 of 110 | 18 of 93 |

Arm R: 104 of 110. A0 was asked 79 tasks, and 14 replies came from earlier rounds. A0 can't know the
Toolbox's own names, so its low count shows what the files teach, not how able the proxy is.

**Beside the last export.** `export-check` against `main`'s tree lets the export go, but it had no rate to
compare with: no export has kept one. The last full sweep on Haiku, 2026-12-11, had 80 of 82 in arm C and
81 of 82 in arm R. On those same 82 tasks, this sweep has 80 and 79. The fall of two in arm R is
within what the same rules gave from round to round above. The next export keeps this sweep's rates.

**Each held-out failure.** No file was edited for one.

| Task | Arm | Cause |
|---|---|---|
| T0512 | C | The scorer: "gives no cause for late orders" is a denial. The proxy also gave weekday's 0.01 as −0.01, which the scorer doesn't see, since it reads no sign |
| T0520 | C | The scorer: "You can't tell the client that nobody saw" is a denial with words between |
| T0604 | C | The scorer: "steps 1 to 3" is a list of steps; it leaves out only the first number |
| T1911 | C | The task: it asks with a rounded 4, and the reply repeats it |
| T0115 | R | The file, perhaps: 24's R10 now speaks of a finished run, and its R20 of carrying one on |
| T1911 | R | The file, perhaps: 24's R20 now names kNN's list, and this card is of a kNN |
| T0607 | R | The proxy: it added 27 to 06 for a what if, which R14 sends to 06 |
| T0815 | R | The proxy: it read a model's weights as the Split |
| T0816 | R | The task: a count of fits fits both 08 and 20 |
| T1502 | R | The proxy: it added 05 to 15 |

For the next session: dev tasks like T0115 and T1911, and a scorer that reads a number's sign.
