# Beginner reader: build ticket 01's public docstrings

Run 2026-12-03 by `.claude/agents/beginner-reader.md` (Opus) on the stubs as first written:
the package docstring and numpy warning in `eda_helper/__init__.py`, and the docstrings of the
eleven public names (`study.py`, `run.py`, `clean_dataset.py`, `guide.py`, `example.py`).
Steps 3 and 4 of its reading order (a Workflow notebook, a Report, guide entries) didn't apply:
none exists yet. What was done with each stop is in the ticket's Answer.

## Stops

1. `__init__.py:1`, "every claim cites the Artifact behind it": "Artifact" unknown; looked up.
   A moment.
2. `__init__.py:6`, "Everything a Workflow notebook calls is one of these eleven names": but
   `new_run` makes the Workflow notebook, so where is `eh.new_study` typed first? Stuck.
3. `__init__.py:11` and `study.py:43`, "an edit saved from the Dashboard", "the Dashboard
   page": what it is, where its file is, how to open it, never said. Reread, looked up.
4. `__init__.py:18`, "Everything else is an edit to a run's Run file": what a Run file holds,
   its format, and where the question and Target go are never said. Stuck.
5. `study.py:19`, "Causal graphs": who makes one, and when? A moment.
6. `study.py:25`, the four Workflow names: nothing says what each does or their order. Reread.
7. `study.py:26-27` against `study.py:33`: does `open_run` take "first-look" or the folder
   name; which opens when two runs share a name; is `-1` a version? Reread, still unsure.
8. `study.py:42`, "Cleaning scripts with a template to copy": Python? When does it run?
   Reread.
9. `run.py:17`, "Data packet": looked up. A moment.
10. `run.py:36`, "and each Target": first use, with no setup; looked up. A moment.
11. `run.py:42`, the Proposal id "type:order_date": where are ids shown, and what would "the
    value to use instead" look like for a type? Reread.
12. `run.py:54`, "It never accepts a Run plan the Toolbox refused": "Run plan" used nowhere
    else; looked up; not what a Proposal seemed to be. Stuck.
13. `run.py:50` against `run.py:55`: "accept all" leaves Proposals with a warning, so the name
    promises more than it does. Reread.
14. `clean_dataset.py:17`, `my-study/clean-orders-3`: which run makes a Clean dataset, and
    how to find the latest number? A moment.

The numpy warning read clearly.

## Sentences that claim more than they show

- `__init__.py:1`, "get an honest Report out": citing an Artifact shows where a claim came
  from, not that it is honest.
- `example.py:19`, "It holds the problems real Raw data has": reads as all of them.

## What to do first, and the four words

What to do first: mostly clear (`example_study` or `new_study`, Raw data into `raw/`,
`new_run("prepare", ...)`, then `go`, `decide`, `go`), but not where the first call is typed,
nor where the Target is named. Study, run and Decision: clear. Proposal: half clear.

## The three costliest stops

1. Stop 4: the Run file, and where the Target or question goes.
2. Stop 2: which notebook `new_study` and `new_run` are called from.
3. Stop 12: "Run plan", undefined, in the method a beginner reaches for first.
