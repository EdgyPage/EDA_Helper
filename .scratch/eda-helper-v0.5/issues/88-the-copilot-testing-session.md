# 88: A Copilot testing session on 0.5's files

Type: task
Status: open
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
