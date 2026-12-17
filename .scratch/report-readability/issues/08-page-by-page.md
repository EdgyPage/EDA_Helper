# A persona opens pages one at a time

Type: task
Status: resolved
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

- Tests phase: `tests/repo/test_review_output.py` gains `test_brief_indexes_the_pages_and_writes_each_page_once_as_its_own_file` (through `review_output.brief`: one text file per page and view in the round's folder, holding `render`'s text, shared by the three personas; the message's index names each page's file, then its path, title — "Report overview", "Evidence library" or the page's `<title>` question — each heading with its `#id`, and its words as `len(text.split())`, the overview's entry first; no page text in the message), `test_score_counts_the_pages_each_agent_opened_and_lists_pages_longest_first` (through `review_output.score` on hand-written answers with `## Pages opened`, listing each file as the index names it: a row per persona, Report and view with the page count and words; the analyst, with none, listed on a line saying "pages opened"; each page's words, longest first, naming its path or text file) and `test_the_report_reader_brief_opens_pages_from_the_index_one_at_a_time` (the brief's wording). The sweep's Topic page now has a question as its title, and the old sweep test no longer looks for page text in the message.
- Implement phase: `brief` writes each page once per view beside its HTML copy as `pages/<page>.<view>.txt` (render's text) and the message holds the tasks and the page index (absolute text-file path, then title from the page's `<title>`, path, words with thousands commas, each `{#id}` heading line as render writes it), overview first; the notation key (`[graph: ...]`, `[folded: ...]`, `[cite: ...]`) moved from the message into the brief's new "Reading a page's text" section, since the message holds no page text. `Answers` gains `opened` (None without `## Pages opened`); `score` adds a `## Pages` part after Tasks: pages opened and their words by persona, Report and view (a list entry matches a page when it ends with that page's text file, so absolute or relative paths count; entries naming no page file are listed apart, out of the counts), then each page's words in each view, longest first.
- Review fixes: one `_page_text` reads a page's text file and one `_words` counts its words, for both the index and the scorecard (Standards 1, 2, 7); `_heading_entry` makes an index heading line, and the "none" fallback is its own statement (6); `_page_named` is `_page_of_entry`, `strays` is `unnamed`/`no_page`, and the overview-first order is two plain lists, `overview_first` (5); the brief's `Found at:` line is wrapped again (Standards, Spec c).
- Declined, Standards 3: `(place, page, view)` travels through two private helpers only; a NamedTuple for it would add a type without taking any logic.
- Declined, Standards 4: `Answers.opened` None means "no `## Pages opened` part", which the scorecard reports apart from an empty list ("none listed"); its one reader is `_page_lines`, and the docstring says it.
- Declined, Standards 8: the test finds page files by content and slices the index by file name on purpose, so it holds the behaviour and not `_page_file`'s naming.
- Spec (b): the extras (stray entries listed apart, absolute or backslashed paths matched, the notation key moved into the brief) are kept: each follows from agents listing files as the index gives them, and from the message no longer holding page text.
