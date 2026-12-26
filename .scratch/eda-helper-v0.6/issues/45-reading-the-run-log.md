# 45: A page and a Copilot file that read the run log

Type: task
Status: open
Blocked by: 44

## What to build

Added 2026-12-25 by [D31](../decisions.md#d31---one-log-of-every-decision-in-a-submodule-of-its-own).

- **A page in every Report,** "How this run decided": the log as a table to filter by action, Target, model, column and
  who decided; and one model's life from first fit to its place on the Leaderboard, each step with its reason and a link to
  its evidence. A Leaderboard row and a Model card link to their model's life. It loads nothing from outside its file.
- **It reads the log and adds nothing:** every sentence is the log's own reason or its action's meaning.
- **A Copilot file** that teaches how to read the log: follow a run, follow one model by its identifier, say why a model
  was dropped or a column left out, and say when the log doesn't hold the answer. With its tasks, dev and held out.

## Files

A new Report page's module, `page.py`, the Report's index and model pages, `copilot/`, `tools/copilot_tasks/`, tests, the
guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: each filter; a model's life holds every row of its identifier, in order; the offline policy passes.
- The beginner reader can say why one named model was dropped, and who left one column out, from the page alone.
- The Copilot tasks are measured with 30's sweep.

## Comments
