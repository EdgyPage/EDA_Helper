# The sweep compares design variants, read by every persona

Type: task
Status: claimed
Blocked by: 05

## What to build

12 makes two or three designs of each Report view and has every persona read every one
([D32](../decisions.md#d32---designs-compete-on-harder-tasks-read-by-every-persona)). The
sweep must brief that, and set the designs' costs side by side. All of it is in
`tools/review_output.py`.

- **`brief ROUND FOLDER [FOLDER ...]`** takes one or more Study folders, each a design variant,
  named by its folder's name (`a`, `b`, `c`). With one folder it works as now.
- **`brief --every-view`** briefs every persona on every view of every variant, with its tasks.
  Without it, each persona reads its own view, as now (D21).
- **Task sets.** A Report's tasks are those of every `tools/report_tasks/<report>*.toml`; a
  task's set is the file's suffix (`judge` for `<report>.judge.toml`), or `find` for
  `<report>.toml`. A message lists a persona's tasks from every set together, with no
  marking of which set each comes from.
- **Switch tasks** ([D33](../decisions.md#d33---switching-views-is-measured)): a task may give
  `switch_to`, a view. Its persona's message then also lists, for that task, the page index of
  the view it switches to, and says the answer is there. The task's answer is graded as any
  other; the scorecard counts switch tasks apart, with the pages opened in each view.
- **Transitions, read from the pages.** For each page and each pair of views, the scorecard
  lists what breaks a switch:
  - an element with an id shown in one view and left out (not folded) of the other;
  - a link in one view to an id the other leaves out;
  - a list `data-first` reorders, so its items' numbers differ between the views;
  - a Principal finding, Headline or warning whose words differ between the views;
  - a fold open in one view and closed in the other, around a part with an id.
  A page with none of these is listed as smooth.
- **The scorecard** adds the variant to every per-agent row, and adds a part, "Variants side by
  side". For each Report and view, it gives one row per variant and persona: right, wrong and
  not found for each task set, question comments, pages opened and words. Variants are named,
  never ranked, since the trade-offs are for 06 to weigh.
- Each variant's pages are copied, rendered and cross-checked apart: a message's page files,
  the criteria and the cross-check name the variant.
- `round.json`, the answers files and the comments carry the variant. The comment schema's
  `view` stays as it is; the variant goes in `artifact`'s neighbour field `round` as
  `<round><variant>`, such as `3b`, so no tool that reads comments changes.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py`

## Done when

- A test briefs two variant folders with `--every-view`: an agent for every persona, view and
  variant, each message naming its variant's page files, none mixing two variants' pages.
- A test reads a `judge` tasks file beside the `find` one: a message lists both sets' tasks
  with no marking; the scorecard counts each set apart.
- A test scores two variants: "Variants side by side" gives a row per variant and persona,
  in the folders' order, ranking none.
- A test briefs a switch task: the message holds both views' page indexes for it and no other
  task's.
- A test scores a page where an id shows in Brief and is left out of Decide, a link points to
  a part Decide leaves out, and `data-first` reorders a list: the transitions part lists all
  three, and a page with none of them is listed as smooth.
- One folder without `--every-view` briefs and scores as before (the existing tests pass).
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments
