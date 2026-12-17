# The sweep compares design variants, read by every persona

Type: task
Status: resolved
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

- Tests phase: six tests at the end of `tests/repo/test_review_output.py` (from
  `test_brief_takes_variant_folders_from_the_command_line_with_every_view` to
  `test_score_lists_what_breaks_a_switch_between_views_and_a_smooth_page`) pin the seam
  `brief(root, round, *folders, every_view=False)`, the CLI's `brief [--every-view] ROUND
  FOLDER...`, `read_tasks` (optional `switch_to`, a view), round.json's per-agent `variant`,
  `collect_answers`' `round` as `<round><variant>`, and `score`'s parts "Variants side by side",
  a switch-task part and a transitions part, all on synthetic Studies. Keep `Task(...)`
  constructible without `switch_to`: `test_a_number_answer_reads_the_pages_minus_sign_as_a_minus`
  builds one by keywords.
- Implement phase: built it all in `tools/review_output.py`. `brief(root, round, *folders,
  every_view=False)` names each variant by its folder's resolved name, or none with one folder,
  so a round of one folder is as before: pages at `pages/<page>`, comments' `round` the bare
  number. Variants' pages sit in `pages/<variant>/`, and their message stems start
  `<variant>.`. `Agent` gains `variant` and `Task` gains `switch_to` and `task_set`, each with a
  default, so older rounds' round.json still loads. Choices the ticket left open: "Variants
  side by side" shows only in a round of two or more variants. The switch-task part shows only
  when a task switches to a view other than the agent's own. A task whose `switch_to` is the
  agent's own view gets no second index. A comment goes to the first of the agent's views whose
  text shows its id, its own view first. A link counts as a break only when its target shows in
  the link's own view and the other view leaves it out. Same-page links and links to the
  Report's other pages are both checked. A Report without views reads as Evidence in every
  view, so it is smooth. A Headline is a section's first shown element when that element is a
  heading. `_is_unseen` and `_lists` moved out of `_PageText` so the transitions walk can share
  them. Two edits to the tests phase's tests, made only so the tests can run: the
  judge test now strips `tmp_path` before checking for "judge". Without that the check could
  not pass, because pytest names that test's folder `test_a_judge_tasks_file_beside0` and the
  message gives the round's folder. And two lines of that test code were over ruff's 96
  columns, so I wrapped them.
- Review fixes: fixed `_lists` (an `if` for a missing attribute), `_add_shown`'s id the same
  way, and the link check now compares href against None. Split `_add_part` into `_add_reach`
  (links, lists) and `_add_words` (findings, warnings, Headlines), sharing a new
  `_seen_children(element, view)`. Renamed `_on` to `_agent_label`, `_labelled` to
  `_label_of`, `_index` to `_index_of`, and `_views_of_personas` to `_persona_views`, so the
  last no longer reads like `_views_of`.
- Declined: `_PageText.read`'s sort as a third copy. It orders text pieces with elements and
  reads with `everything`, so `_seen_children` doesn't fit it.
- Declined: `_is_unseen`'s `everything` flag. It is `_PageText`'s existing reading mode,
  passed through unchanged.
- Declined: a NamedTuple for `(page, view)` and for the per-agent row columns. Those tuples
  are dict keys across the scorecard, which predates this ticket, so that change belongs in a
  refactor of its own.
- Declined: splitting `_side_by_side_lines`. Its loops are the part's one order, Report and
  view then variant then persona.
- Declined: merging `_round_of` and `_label_of`. They return different things, a round
  (an int or `3b`) and a scorecard label.
- Declined: moving `_request`, `_index_of` and `_message` onto `Agent`. The module's style is
  free functions over NamedTuples.
- Declined: rewriting `_set_counts`, `_tables` and the `split('"')` id reads in the tests.
  The tests phase wrote them, and this phase changes no test it didn't need to.
