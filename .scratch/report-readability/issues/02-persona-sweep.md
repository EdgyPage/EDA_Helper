# The persona sweep

Type: task
Status: open
Blocked by: 01

## What to build

Low-effort agents read Reports as three personas, do tasks, and mark the pages up in 01's
overlay ([D10](../decisions.md#d10---the-personas) to
[D13](../decisions.md#d13---the-sweep-is-part-of-the-overlays-tool)). It follows
`tools/copilot_eval.py`'s steps; reuse its pieces where they fit rather than copying them.

- **The brief**, `.claude/agents/report-reader.md`, `model: haiku`, tools Read and Write.
  Its prompt names a persona, a message file and an answers file; it reads the message file
  once, reads nothing else and runs nothing. The three personas, each with its job, time
  budget and the question it brings, are sections of the one brief:
  - ops manager: runs the shift, 5 minutes, "what do I change on the floor?";
  - logistics director: sets policy across sites, 15 minutes, "what is reliable enough to
    fund?";
  - analyst: an hour, "what is the evidence, and what do I run next?".
- **Tasks**, `tools/report_tasks/<report>.toml`, one file per baseline Report: an id, the
  persona, the request, and the answer with how to grade it (a number within a tolerance, a
  level or column name, a yes or no) and where it comes from (a `publication.json` key or an
  Artifact id), so grading needs no model. 03 writes the tasks; this ticket writes the format
  and a test task.
- **`render`**: a text rendering of each page, once per view (round 0's pages have one,
  `evidence`), keeping each element's id; a figure is `[graph: <title>. <caption>]`, a
  folded part is marked folded ([D12](../decisions.md#d12---what-the-agent-reads)).
- **`brief <round>`**: one message file per persona, Report and view under
  `.eval-local/report-readability/<round>/`: the persona's tasks and the rendered pages;
  prints one line per agent to spawn, as `copilot_eval.py batch` does.
- **The answers file**: `## <task id>`, then `Answer:`, `Found at: <page>#<element id>` (or
  `not found`), and comment lines `- [<kind>] #<element id>: <text>`; then `## Comments` for
  what the persona has to say outside a task.
- **`collect <round>`**: answers into 01's comment schema, `author` the persona, `round` the
  round, ready for `mark --comments`.
- **`score <round>`**: each task right, wrong or not found, by persona, Report and view; the
  comments counted by kind and by page; [D14](../decisions.md#d14---the-structural-design-criteria)'s
  six structural criteria read from the pages; written to
  `.scratch/report-readability/reports/<round>.md`, beside the last round's figures.
- **The cross-check** in `score`: no view hides a Principal finding, a warning beside a
  finding it shows, or a claim's Citation chip
  ([D18](../decisions.md#d18---what-no-view-may-hide)). Round 0 has one view; 05 is its
  first real use.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py`
- `.claude/agents/report-reader.md`
- `tools/report_tasks/` (the format, one test task)
- `.gitignore`, only if `.eval-local/` stops covering the round folders

## Done when

- A test renders a small marked-up Report, briefs one persona, takes a hand-written answers
  file, collects it into comments `mark` shows, and scores right, wrong and not found.
- A test feeds `score` a page with a folded warning and one with a missing one: the first
  passes the cross-check, the second fails it.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments
