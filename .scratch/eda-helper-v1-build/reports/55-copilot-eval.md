# Copilot evaluation: build ticket 55, before the first export

Ticket 49's evaluation (`tools/copilot_eval.py`, `docs/copilot-eval.md`), run as v1-28 Q116
requires before an export that changes `copilot/`: a held-out round of every Copilot file in
arm C (the task's file loaded) and arm R (file 00 loaded, asked which files to load), each
task answered by a `copilot-proxy` agent on Haiku, with the one-line prompts `batch` printed.
Replies, scores and ledger rows stay local, in `.eval-local/copilot/`; this file keeps only the
counts. The old `main` holds no Copilot file, so every measured part changed since it.

| Round | Arm | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | All |
|---|---|---|---|---|---|---|---|---|---|---|
| 55-h1-c | C | 5/5 | 4/4 | 4/4 | 3/3 | 4/4 | 4/4 | 3/3 | 4/4 | 31/31 (23 from the memo) |
| 55-h1-r | R | 5/5 | 4/4 | 4/4 | 3/3 | 3/4 | 4/4 | 3/3 | 4/4 | 30/31 |
| 55-h2-c | C | 5/5 | 4/4 | 4/4 | 3/3 | 4/4 | 4/4 | 3/3 | 4/4 | 31/31 (27 from the memo) |
| 55-h2-r | R | 5/5 | 4/4 | 4/4 | 3/3 | 3/4 | 4/4 | 3/3 | 4/4 | 30/31 (all from the memo) |

h2 followed the beginner reader's one plain-error fix in file 04 (its transform example,
`{"transform": "log"}`, which the Toolbox refuses, is now `{"transform": "yeo_johnson"}`):
arm C asked file 04's four held-out tasks again; arm R loads only file 00, unchanged, so every
reply came from the memo.

Arm R's one miss, held-out T0404, names files 01 and 04 where the task expects 04 alone: the
request asks to answer a pruning Proposal and carry the run on, and file 00's R8 routes the
second half to 01. Left as the round found it: a held-out task is never tuned against.

**The first export's baseline:** arm C 31 of 31 held-out tasks pass (100%), arm R 30 of 31
(97%), on dev as h2 measured it (`copilot_eval.stamp_of`). `tools/export_main.py` now keeps
these rates, through `copilot_eval.record_export`, once it has committed; the next export's
held-out rates must not fall below them. `copilot_eval.py export-check`, given an empty folder
as the old `main`'s tree, prints "The Copilot evaluation lets the export go."
