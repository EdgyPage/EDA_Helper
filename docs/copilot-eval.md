# The Copilot evaluation

Follow the steps below in order, as written. They measure how well the Copilot files
(`copilot/`, the instruction files a person loads into Microsoft Copilot) make Copilot help
with the Toolbox, by asking the same tasks with and without them and scoring every reply
offline. The tool is `tools/copilot_eval.py`; its module docstring says exactly how each kind
of reply is scored. Ported lean from SQL-Composer's evaluation (v1-28 Q115, Q116).

Run every command from the repo's top folder with `.venv/Scripts/python`. Nothing here reaches
the network or starts a process. Everything a round writes is under `.eval-local/copilot/`,
which carries its own `.gitignore`: never copy a reply, a score or a ledger row into a tracked
file.

## The words

- **Task**: one request a person sends Copilot, with what a reply must do to pass. Tasks live
  in `tools/copilot_tasks/`, one TOML file per Copilot file, named as the file it measures:
  `02-writing-a-run-file.toml` holds the tasks of `copilot/02-writing-a-run-file.md`. Each
  task is `dev` (tuned against) or `held_out` (written before the file is tuned, and the
  measure an export reads).
- **Kind**: how a task's reply is scored: `run_file_edit`, `cleaning_script`,
  `notebook_code`, `report_explanation` or `routing` (which Copilot files to load).
- **Arm**: what is loaded into the chat before the request. **C**: the task's own Copilot
  file, and the files it is loaded with. **R**: files 00, 24 and 40 (the start file,
  the Rules and the list of files it loads beside it), and the request asks which files to load. **A0**: nothing, a
  baseline; A0 asks no routing task.
- **Proxy**: a `copilot-proxy` agent (`.claude/agents/copilot-proxy.md`, on Haiku), standing
  in for Copilot. It reads one message file and writes one answers file, and reads nothing
  else.
- **Round**: one arm, one split (`dev`, `held_out` or `all`), all files or one (`--file 02`),
  one model, under a name you choose, such as `2026-12-04-c02`.
- **Memo**: every reply scored, kept by its task, its request's text, the arm, the model and
  the text loaded before it. A round asks only what the memo has no reply for now. A reply
  is kept under the text its message gave, as the batch recorded it, so a round scored after
  an edit is kept for the text before it, and the edited text is asked again.
- **Ledger**: each proxy's tokens and seconds, from which `plan` estimates a round's cost.
- **Source**: an id a reply's `Used:` line cites, with its Copilot file's number: `05:R14` is
  Rule R14 of file 05. A bare id (`R1`) is read as the first file loaded, the task's own in
  arm C. A reply with no `Used:` line, or `Used: none`, cites no source: noted, never failed.
- **Full sweep**: a held-out round of every file in arm C and one in arm R, both scored on
  the inputs as they are now (the Copilot files, the task files, the public names and the
  Run file's shape). It is built from the memo like any round: it asks only the tasks whose
  inputs changed. "Full" means every held-out task is scored on the current text, not that
  every task is asked again.
- **Testing session**: one stretch of Copilot file edits, from one full sweep to the next.

## A round, step by step

1. **Plan the round.** Goal: see what it asks and costs. Run

       .venv/Scripts/python tools/copilot_eval.py plan C --split held_out --model haiku

   It prints, per task, `T0201 ask: <why>` or `T0201 from the memo`, then the number of
   proxies and an estimate of tokens. The why is one of: `no reply was ever kept for this
   task`; `the task's request changed`; `a loaded Copilot file changed: <file names>`; or
   `--fresh`. Done when you have read it; go to step 2.
2. **Write the batch.** Goal: one message file per proxy. Run the same command as `batch`,
   with every flag the plan had and a new round name:

       .venv/Scripts/python tools/copilot_eval.py batch C --split held_out --model haiku --round 2026-12-04-c

   It prints one line per proxy:

       copilot-proxy | haiku | Read <message.md>, then write your reply to <answers.md>.

   Done when the lines are printed. If it prints `Nothing to ask`, go
   to step 5; otherwise go to step 3.
3. **Spawn the proxies.** Goal: the replies. For each printed line, spawn one agent of the
   type it names, on the model it names, with the prompt after the second `|` exactly, and
   nothing else; spawn them all in one message so they run together. Each proxy writes its
   answers file: a `## T0201` heading per task, its reply under it, ending with a `Used:`
   line. Note each one's tokens and seconds as Claude Code reports them. Done when every
   proxy has finished; go to step 4.
4. **Collect.** Goal: one answers file for the round. Run

       .venv/Scripts/python tools/copilot_eval.py collect 2026-12-04-c

   It prints each proxy that wrote no answers file and each task with no reply, or `Every
   task has a reply.` If a proxy wrote nothing, spawn it again with its line, then collect
   again. Done when the gaps left are ones you accept; go to step 5.
5. **Score.** Goal: each reply scored, kept and counted. Run

       .venv/Scripts/python tools/copilot_eval.py score 2026-12-04-c

   It prints `T0201 pass` or `T0201 fail: <what failed>` per task; each task citing an id no
   loaded file defines, and the tasks citing no source; then `N of M pass (K from the
   memo)`, and last the ids the failing replies cite most. It keeps each new reply in the
   memo, its cited ids in `sources.csv`, and a row in `results.csv`. A task with no reply
   and none in the memo fails as "no reply". A round batched before rounds recorded their
   messages' text is scored and printed, but keeps no reply and stands as no sweep. Score a
   round before you edit the files it measured. Done when the report is printed; go to step 6. Then, for each `fail:` line:
   - If the task is a dev task, tune its Copilot file, then start again at step 1.
   - If the task is a held-out task, leave the file as the round found it for that task:
     tune only against dev tasks, and add a dev task like it if none shows the fault.
6. **Record each proxy.** Goal: the ledger row behind the next estimate. For each proxy, by
   its folder name (`c-1`, `r-1`, `a0-1`, as its prompt names it), run this, with its tokens,
   its seconds, and in place of `abc1234` what `git rev-parse --short HEAD` prints:

       .venv/Scripts/python tools/copilot_eval.py record 2026-12-04-c --proxy c-1 --tokens 41000 --seconds 38 --commit abc1234

   Done when every proxy has its row.

## Finding the edit a failure points at

Goal: the rules and patterns to fix first. Run

    .venv/Scripts/python tools/copilot_eval.py sources --latest

It reads `sources.csv`, one row per reply asked (a reply taken from the memo isn't kept
again), and prints:

- each cited id, ranked by the share of failing replies citing it, with how many passing
  replies cite it too;
- the failing replies that cited no source;
- the ids no loaded file defines, by round, arm and task.

`--latest` limits it to the latest round of each arm that asked anything; `--round <name>`
to one round; neither, to every round kept.

- If an id is cited by failing replies and few passing ones, open it (`05:R14` is `**R14**`
  in `copilot/05-...md`) and edit it first.
- If a failing reply cited no source, the file likely has no rule for that request: add one.
- If an id no loaded file defines is cited, the reply invented it or the file lost it: check
  the file's ids.

Done when you have chosen the edits; tune against dev tasks only.

## A testing session

A session is one stretch of Copilot file edits. It starts and ends on a full sweep, and the
end sweep is the next session's start, so nothing is tested twice. Run each step with
`.venv/Scripts/python tools/copilot_eval.py session <step>`.

1. **Start.** Goal: a full sweep to measure the edits against. Run `session start`. It
   opens the session on the Copilot files as they are now; a session still open restarts on
   them, and says so.
   - If it says the full sweep stands, nothing reruns: go to step 2.
   - Otherwise it prints, per arm, the held-out round to run and what that round asks. Run
     each as a round (`batch`, proxies, `collect`, `score`), then go to step 2.
2. **Edit.** Goal: better replies on the dev tasks. Edit the Copilot files and run
   change-only dev rounds (`--split dev`, `--file NN` for one file): the memo asks only what
   an edit changed. Tune on dev tasks only, never on a held-out one. `session status` says
   whether a session is open, which Copilot files changed since its start, and which dev
   tasks a change-only round of arms C and R would ask now, and why. Done when the edits are
   made; go to step 3.
3. **End.** Goal: a full sweep on the files as they now are. Run `session end`.
   - If it says the sweep stands, the session is closed, and that sweep is the next
     session's start.
   - Otherwise run each round it plans, then run `session end` again.

## How a Report explanation is scored

A `report_explanation` reply passes when it cites at least one Artifact id, only ids the
Report holds and every id in `must_cite`; gives no number the Report doesn't; and uses no
banned wording. The scorer reads it so:

- **Numbers.** Every number in the reply must be in the Report, read as a plain decimal
  ("1,812" is 1812) with its sign. A number below 0 must be below 0 in the Report. One that the
  Report gives only below 0 needs its minus, or a word in the same sentence that says so: "0.35
  lower" is right for −0.35, and "the change is 0.35" is not. Digits that give no number are left out: a file or Artifact name (a
  letter joined to a digit by a hyphen, dot or underscore, as in `causal-graph-2.json`, or a
  name ending in `.json`, `.csv`, `.py`, `.html`, `.md`, `.toml`, `.txt` or `.ipynb`, as in
  `02-writing-a-run-file.md`), a list marker at a line's start ("1." or "2)"), an integer
  alone in brackets in the reply ("(1)"), a step or a Copilot file named by its number ("step 3",
  "file 20"; "2nd" is a word, never a number), a version ("version 0.6"), the 0 an interval is read
  against ("the interval holds 0") or a blank is said not to be ("it isn't 0"), and a fenced block tagged with a language other than `text` or `output`, which is
  code. An untagged block may show a result, so its numbers are read.
- **Banned wording.** `wording.banned_phrases_in` finds the phrases the Words rule bans, the
  data's own names (`data_names`) left out. A phrase passes only where it corrects the person,
  read from the words just before it in its sentence: ", not" ("the median, not the
  average"), "rather than" or "instead of", or a "not", "n't" or "never", a word or more,
  then "as" ("doesn't show the peak as proven"); or where it sits inside quotation marks in a
  sentence that names the person ("you", "your") before the quote opens. Anything else is a
  claim and fails, "the gap is not significant" and "isn't proven" among them: a bare
  negation still uses the banned frame.

## Rules for choosing a round

- If you changed a Copilot file, run its dev tasks in arm C (`--split dev --file NN`) while
  you tune it; the memo asks only what changed.
- If you want a dev task asked again though nothing changed, add `--fresh`. A held-out task is
  never asked again on the same text: it is asked once per version of what it loads.
- If an export needs the evaluation (below), run a held-out round of arm C and one of arm R,
  each over every file (no `--file`): a full sweep. `session end` plans it.
- If you changed a public name or the Run file's shape, ask nothing again: the proxy never
  sees them, so the same request and loaded text get the same reply, and every round scores
  its memo replies again with the Toolbox as it is now. Run a full sweep before an export:
  its rounds rescore every held-out reply on the new names and shape.
- If you want the baseline, run arm A0 on the same split; it needs no Copilot file.
- If arm C or R is refused because a task's Copilot file isn't written yet, write the file
  first, or run arm A0.

## Before an export

`copilot_eval.export_problems(dev tree, main tree)` says whether an export may go (v1-28
Q116). `tools/export_main.py` calls it before it commits; `export-check`, shown below, runs
the same check by hand.


- If dev has no Copilot files, or none of `copilot/`, the public names and the Run file's
  shape changed since the export `main` holds, the evaluation is on demand: the export goes.
- If any of them changed, each of arms C and R needs a held-out round of every file, scored on
  dev as it is now (an edit to a Copilot file, a task file, a public name or the Run file's
  shape after scoring needs a new round), and its pass rate must be no lower than the rate
  kept at the last export.
- A session's end sweep is that round: once `session end` says the sweep stands, an export
  straight after it needs no new round.
- Once the export has committed, `copilot_eval.record_export(dev tree)` keeps those rates for
  the next export to compare with; the export calls it, and if that fails,
  `.venv/Scripts/python tools/copilot_eval.py export-record` keeps them by hand.

To check by hand, give a folder holding main's tree:

    .venv/Scripts/python tools/copilot_eval.py export-check <folder>

## Writing tasks

The repo holds 396 tasks, by task file (keep these counts as tasks are added):

| Task file | Tasks |
|---|---|
| `00-start-here` | 44 |
| `01-studies-and-runs` | 15 |
| `02-writing-a-run-file` | 15 |
| `03-a-cleaning-script` | 10 |
| `04-answering-proposals` | 10 |
| `05-reading-a-report` | 22 |
| `06-the-causal-graph` | 9 |
| `07-fixing-a-refusal` | 15 |
| `08-choosing-models` | 14 |
| `09-graphs-and-notes` | 7 |
| `10-a-run-s-models-afterwards` | 9 |
| `11-describe-and-comparing-runs` | 11 |
| `12-an-experiment-run` | 10 |
| `13-a-forecast-run` | 10 |
| `14-a-split-and-combinations` | 6 |
| `15-a-lead` | 2 |
| `16-a-model-warning` | 10 |
| `17-what-a-word-means` | 6 |
| `18-a-report-s-model-and-data-parts` | 6 |
| `19-a-model-card` | 16 |
| `20-the-guided-search` | 14 |
| `21-a-clean-dataset-as-a-csv-file` | 3 |
| `22-a-periods-run-file` | 3 |
| `23-questions-worth-asking` | 2 |
| `24-when-two-index-lines-fit` | 8 |
| `25-a-report-s-views` | 3 |
| `26-what-explore-left-out` | 6 |
| `27-an-effects-report-s-events-and-units` | 10 |
| `28-the-run-log` | 15 |
| `29-what-a-log-holds` | 8 |
| `30-more-on-what-a-log-holds` | 6 |
| `31-linking-datasets` | 4 |
| `32-when-a-value-was-known` | 4 |
| `33-reading-links-and-nodes` | 4 |
| `34-a-replay-script` | 5 |
| `35-a-predicting-script` | 4 |
| `36-the-files-behind-a-report` | 6 |
| `37-straightened-columns` | 4 |
| `38-what-an-effect-depends-on` | 4 |
| `39-fewer-predictors` | 2 |
| `40-the-files-and-more-rules` | 27 |
| `41-forecast-periods-and-describe-scripts` | 7 |

- Put a task in the task file of the Copilot file it measures; its id is `T`, that file's two
  digits and two of its own (`T0203`).
- Give every task a `good_answer`, a reply that passes: a test runs every task's good answer
  through its scorer, so a task the Toolbox has outgrown fails the suite.
- Give Copilot what a person would paste: column names, Run file sections, Report sentences,
  refusal messages, the Types form; never rows of data. A Cleaning script task's `raw_data`
  is synthetic and only the scorer reads it.
- Write held-out tasks before tuning the file they measure, and never tune against them.

Two tasks, of two kinds; `tools/copilot_tasks/` holds a sample of every kind, and
`tools/copilot_eval.py`'s `Task` lists each kind's keys:

```toml
[[task]]
id = "T0201"
split = "dev"
kind = "run_file_edit"
prompt = "Make delivery_days the Target, offered distance_km, site and weekday."
start_workflow = "explore"
good_answer = """(a ```json block with the whole objective section)"""

[task.expect]
"objective.targets.0.target" = "delivery_days"

[[task]]
id = "T0001"
split = "held_out"
kind = "routing"
prompt = "How do I strip the dollar signs from a price column before types are read?"
routes_to = ["03"]
good_answer = "03-a-cleaning-script.md"
```

## By hand, in Copilot's web chat

Use `copilot-web` as the model. Run steps 1 and 2; then, for each task in each message file,
open a fresh Copilot chat, paste what the message says is loaded, then the task's request, and
paste Copilot's reply under the task's `## T....` heading in that proxy's `answers.md`. Then
run steps 4 and 5.

## Check before you finish

1. Each round you ran is scored: `score` printed its `N of M pass` line.
2. Each proxy you spawned has a ledger row.
3. No reply, score or ledger row was copied into a tracked file.
4. If the next export needs the evaluation, `export-check` prints that it lets the export go.
