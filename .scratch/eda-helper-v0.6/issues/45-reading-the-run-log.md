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

- 2026-12-26, maintainer. 44 is merged. Its Comments hold a list "For ticket 30" of what the Copilot files should say: this
  ticket's file takes the log's part of it. `run_log.follow_model`, `follow_column` and `follow_file` are the ways in.
- The example's searched explore run logs 377 rows, so the page needs its filters from the start, and opens on what a person
  would ask first: the model picked for each Target and why, and what was left out. The whole log comes after.
- Only explore's log holds its own choices so far; prepare's come with 25, effects' and experiment's with 34, and the rest with
  35. For those the page says what the log doesn't hold, in the words of the packet's `README.md`.
- 40 (the reader's notes) is finishing beside this one and changes the page shell in `page.py` and `report_pages.py`: keep the
  change there small. The new page takes the overlay as any other page does.
- The Copilot files' 9,000-character limit is for editing: split or add a file, never cut teaching to fit. The tasks are written
  here and measured with 30's sweep.
