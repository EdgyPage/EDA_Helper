# A persona opens pages one at a time

Type: task
Status: open
Blocked by: 07

## What to build

Round 0's briefs were too big to read ([D27](../decisions.md#d27---a-persona-opens-pages-one-at-a-time)):
each message held every page of its Report as text, 160 KB for effects, 400 KB for describe and
1.7 MB for explore, about 430,000 tokens, past what a Haiku agent holds. The explore Evidence
library alone is 1 MB of text. A person doesn't read a Report whole either: they open the
overview, then the pages they need.

- **The message file** holds the persona, its tasks, and the Report's page index: for each
  page, its text file, its title (the Topic's question, or "Report overview", "Evidence
  library"), its section headings each with its `#id`, and its length in words. The Report
  overview's page comes first, as a person opens it first. Nothing else of the pages.
- **The pages**: `render` writes each page of a Report once per view as its own text file
  (D12's rendering, unchanged), in the round's folder, shared by every agent of that Report
  and view. A long page stays one file.
- **The brief** (`.claude/agents/report-reader.md`): read the message file first; open only
  the pages the tasks need, from the index, with Read, a long page in parts (offset and
  limit) as a reader scrolls; read nothing outside the round's folder; run nothing. The
  answers file gains `## Pages opened`: each page file the agent opened, in order, once.
- **`score`** counts the pages each agent opened and the words of those pages, by persona,
  Report and view, beside its tasks; an agent with no `## Pages opened` is listed as such.
  The scorecard also lists each page's length in words, the longest first.
- `brief`'s spawn lines name the message file and the answers file, as before.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py`
- `.claude/agents/report-reader.md`

## Done when

- A test briefs a small marked-up Report: the message holds the tasks and the page index with
  each page's headings, ids and words, and none of the pages' text; each page is its own file.
- A test scores a hand-written answers file with `## Pages opened`: the scorecard counts its
  pages and words, and lists the pages longest first.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments
