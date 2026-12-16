# One link, one page name, one settings read, one home for constants

Type: task
Status: open
Blocked by: 02

## What to build

- `page.link_html(href, label)`, escaped as `page.escaped_text` is, replaces the hand-built
  links in `report_overview._link`, `report_gallery.py:~49`, `report_pages.py:~51`,
  `report_share.py:~112`, `report.py:~838`.
- One function names a Topic or library page: `report_pages._filename` builds `topic-N.html`,
  `report_publish._check_pages` rebuilds it inline, and the `library(-\d+)?\.html` literal lives
  in `report_library._indexed_pages` and the `_LIBRARY_LINK`/`_LIBRARY` regexes of
  `report_publish` and `report_share`.
- One Report-settings read replaces `report_pages._DEFAULTS` and `report_build._DEFAULTS`
  (both `RULES[...]["report"]`); `report_share` and `report_library` import it.
- Fixed names live in `paths.py` (standards: "fixed file names live only in paths.py"):
  `REPORT_FILE` (`report_exposure.py:16`, imported by `run.py:98`), `SNAPSHOTS_FOLDER`,
  `REBUILD_STEM`. `has_report` (`report_exposure.py:67`) and `run.py:423` are one named check
  for an older run's `report.html`, in one place.
- `CITED` imported from `report_pages` only (drop the `report.py:42` re-export).
- `runs_of` and `RunFolder` imported from `run_file` only: drop the re-exports at
  `workflows.py:73-76` and `run.py:174-175`; `report_exposure`, `study.py:35`,
  `dashboard.py:85` import from `run_file`; fix the `standards.md:154` row.
- `checkpoints._sha256_of_file` (used by `report_publish` and `report_share`, 7 sites) becomes
  public beside `run_file.hash_of`.
- `report_exposure._Evidence` renamed (it is not `report_evidence.Evidence`).

## Files

- `eda_helper/page.py`, `paths.py`, `report_overview.py`, `report_gallery.py`, `report_pages.py`,
  `report_share.py`, `report_publish.py`, `report_library.py`, `report_build.py`,
  `report_exposure.py`, `report.py`, `run.py`, `workflows.py`, `study.py`, `dashboard.py`,
  `checkpoints.py`, `run_file.py`
- their tests; `docs/agents/standards.md`

## Done when

- `grep` finds one builder of each: a link, a page's file name, the Report settings, each fixed
  name; one import route for `runs_of`, `CITED` and the file hash.
- Reports byte-identical on the small walks (compare before and after).

## Answer

## Comments

- From 02's build (maintainer, 2026-12-16): remove `report_overview.render_overview`'s `failed`
  parameter, dead since 02 removed `ReportPlan.failed`. Add `Part.of(section)` in
  `report_shared_topics.py`, so Describe, Effects and Explore stop copying a `Section` into a `Part`.
