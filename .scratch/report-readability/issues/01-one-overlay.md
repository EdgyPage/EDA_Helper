# One overlay, for people and agents

Type: task
Status: open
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
