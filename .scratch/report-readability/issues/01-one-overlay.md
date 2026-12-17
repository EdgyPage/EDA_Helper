# One overlay, for people and agents

Type: task
Status: resolved
Blocked by: report-consolidation (every ticket of its map resolved and merged)

## What to build

Two review overlays do one job ([D07](../decisions.md#d07---one-overlay-for-people-and-agents)).
Merge the git-ignored prototype, `Prototype/feedback/markup.py` + `overlay.html`, into the
committed, dev-only `tools/review_output.py` + `review_overlay.html`, then delete
`Prototype/feedback/`.

- **From the prototype:** a comment's kind (wording, wrong, missing, question, praise); where
  the commented text came from, as `eda_helper/<file>.py:<line>`, each marked confident,
  likely or not found (`review_output._locations` and `_source` already index literals: one
  index, not two); the Artifact's file in `packet/`; Comment beside every section heading,
  graph, table and Model card, quoting selected text; the side panel listing comments by
  section, each found, edited or deleted; Save to file (File System Access API) beside
  Download.
- **One comment schema**, written in the module's docstring: `id`, `page`, `anchor` (the
  element id), `quote`, `kind`, `text`, `author` (`user`, or a persona: `ops-manager`,
  `logistics-director`, `analyst`), `view` (empty until Report views exist), `round`, `source`
  and `artifact`. `collect` reads it; 02's `collect` writes it.
- **Comments a page did not make.** A page opened from `file://` cannot read a neighbouring
  JSON file, so `mark --comments <file.json> ...` writes given comments into each page, as
  `_annotate` already writes `mk-data`. The panel shows them beside the browser's own, with a
  filter by author; they are read-only on the page.
- `mark` works on any folder of Reports: a Study, and a folder of prototype pages (05).

## Files

- `tools/review_output.py`, `tools/review_overlay.html`
- `tests/repo/test_review_output.py`
- delete `Prototype/feedback/` (git-ignored: no commit holds it)

## Done when

- One overlay: nothing outside `tools/review_output.py` and its template marks up a Report.
- A test marks a Study, writes given comments by two authors into a page, and `collect` turns
  the browser's export and the given comments into one feedback file, by section, with the
  code pointers.
- The offline policy and `tools/code_audit.py` pass on the overlay.
- The `code-review` skill has run with this ticket as its spec. No beginner-reader: nothing a
  Toolbox user sees changes.

## Answer

## Comments
- Maintainer, at the build's start (2026-12-17): started at the 3:00 AM deadline the user set,
  before report-consolidation's last ticket (09) closed; this worktree is cut from
  `plan/report-readability`, not dev, and merges into dev only after report-consolidation is
  done. `Prototype/feedback/` (git-ignored) was copied into this worktree so its code can be
  read and merged: `markup.py`, `overlay.html`, `sample-comments.json`. Deleting it here deletes
  the copy; the maintainer deletes the main checkout's at the merge.
- Tests phase (2026-12-17): `tests/repo/test_review_output.py` pins the seam `mark(study,
  destination, comments=<file>)` / `mark --comments <file>` and `collect([exports and given
  files], output)`: `test_the_docstring_writes_the_one_comment_schema`,
  `test_mark_writes_given_comments_code_pointers_and_packet_files_into_pages` (given comments
  only in their page's `mk-data`, pointers marked confident/likely, the packet file, Save to
  file), `test_mark_takes_given_comments_from_the_command_line`,
  `test_collect_joins_the_browsers_export_and_given_comments_by_section_with_pointers` (one
  heading per page, one per anchor, both authors beneath it; collect fills a pointer from the
  anchor when `source` is empty: exact literal confident, prefix likely, else not found), and
  `test_one_overlay_marks_up_reports_and_passes_the_offline_and_code_audits` (no
  `Prototype/feedback/`, no other file writes `id="mk-data"`). The collect test that keeps
  each page's latest save now uses the schema. The given file is `{"comments": [...]}`, each
  comment carrying its `page`. The overlay's JS (author filter, read-only given comments) has
  no browser harness here: the review checks it.
- Implement phase (2026-12-17): `tools/review_output.py` now holds the schema (`FIELDS`,
  `KINDS`, `AUTHORS`) in its docstring and constants, passed to the overlay in `mk-data` so the
  JS keeps no second copy; `_source` marks the one literal index's hits `(confident)` (exact) or
  `(likely)` (prefix ending `-`/`:`), else `not found`; `mark(..., comments=)` / `--comments`
  refuses a given comment off the schema or on a page not marked; each page's `mk-data` holds
  its packet files by Artifact id. `collect` reads page saves and given files (`{"comments"}`,
  no `report`), groups by page then anchor (the save's `sections` order), and fills an empty
  `source` from the anchor. The overlay gained Save to file, an author filter and read-only
  given comments; the browser's export keeps the schema's fields only. Choices left open:
  a folder with no `run-*/overview.html` is marked as a folder of pages (grouped by folder,
  refused if it holds its own `index.html`); a user comment's `round` is the latest given
  round, else 0; the selected-row `row` field went (not in the schema). Wrapped two long lines
  in the tests phase's test file for ruff (no expectation changed). `Prototype/feedback/`
  deleted from this worktree.
- Review fixes (2026-12-17): fixed: `mark`'s `study` is now `folder` (function and CLI, and
  its refusal says "outside the folder it reviews"), `collect`'s CLI `exports` is `files` like
  the function, the parsers are `marking`/`collecting`, the copy target is `place`, `shared`
  is `every_page`; one `_load` refuses a file with no `comments` list (save or given) instead
  of a KeyError; `_check` refuses a `round` that is not a whole number. Declined: the JS
  `sourceOf` is no second index, it reads `_source`'s results from `mk-data` and only adds
  the section's source from the DOM, which `collect` has no DOM to do; `mark()` as one
  orchestrator stays (each step is a named helper); a comment stays a JSON dict, checked by
  `_check`, since it round-trips through the page unchanged; `_annotate` keeps its name, which
  the ticket uses, and its docstring says it returns the label; `view` and `round` are the
  schema the ticket sets; the docstring is held to the schema's words by
  `test_the_docstring_writes_the_one_comment_schema`; the JS `own` flag is a local of two
  functions; the folder-of-pages and `round` choices and the strict `_check` stay as the
  implement phase noted them, for the maintainer; Answer and Status are the finish phase's.
