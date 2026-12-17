# One link, one page name, one settings read, one home for constants

Type: task
Status: resolved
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
- Tests phase (2026-12-16): `test_page.py` (`page.link_html`; no `<a href="{` in report,
  report_overview/gallery/pages/share), `test_report_pages.py` (`report_pages.page_filename`,
  `page_pattern`, `REPORT_DEFAULTS`; one page-name builder, one `["report"]` settings read),
  `test_paths.py` (`paths.REPORT_FILE`, the three names defined only in paths),
  `test_report_exposure.py` (`report_exposure.has_historical_report`, one `REPORT_FILE).is_file()`,
  no `_Evidence`), `test_run_file.py` (`run_file.hash_of_file`; `runs_of`/`RunFolder`/hash/`CITED`
  imported only from their homes, no `_sha256_of_file`, standards row), `test_report_shared_topics.py`
  (`Part.of`; effects and explore use it), `test_report_overview.py` (`render_overview` has no `failed`).
  Seams: each module's public names plus source scans of `eda_helper/`.
- Implement phase (2026-12-16): `page.link_html` builds every scanned link; `page.packet_href` (new)
  checks a Data packet path for it, `packet_link` now escapes `packet_href`'s result. `report_pages`
  holds `page_filename(key, number)`, `page_pattern(key)` and `REPORT_DEFAULTS` (read by report_build,
  report_library, report_share); `paths.REPORT_FILE`; `report_exposure.has_historical_report` (used by
  `has_report` and `run._go`), `_Evidence` renamed `_HeldOutRows`; `run_file.hash_of_file` replaces
  `checkpoints._sha256_of_file`; `Part.of` per 02's comment (report_effects.py, report_explore.py and
  report_shared_topics.py edited, outside Files, at that comment's request); dashboard reads
  `run_file.RUN_FOLDER_PATTERN`. Callers updated outside Files: tests test_report_describe/effects/
  explore_control_charts (`report.CITED` to `report_pages.CITED`), test_run (`RunFolder` from run_file),
  tests/repo/test_copilot_files (`REPORT_FILE` from paths); test_report_overview's excluded-detail test
  loses its `failed` argument and assertions, now gone. Left open: `RUN_FOLDER_PATTERN` re-exports in
  workflows/run (predictions imports it from workflows), not named by the ticket.
- Fixer: regenerated eda_helper/guide.html with tools/build_guide.py (outside Files); merged a nested if in test_run_file for ruff SIM102; test_rendering_twice_as_many_sections (2.53x vs 2.5x) passed on rerun, no cost change in report_pages.
- Review fixes (2026-12-16): standards.md gains rows for `page.link_html`, `run_file.hash_of_file`, `report_pages.page_filename`/`page_pattern`, `REPORT_DEFAULTS` and `report_exposure.has_historical_report`; report.py's ledger, Target-index and two `library.html#inputs` links now go through `link_html` (the library one names its page with `page_filename`), byte-identical since their anchors and labels hold nothing to escape; `hash_of_file` imports sorted in report_publish/report_share; `report_exposure._evidence_of` renamed `_held_out_rows_of` and its continuation lines realigned. test_exposure_scales[rows] went 2.71x once, passed on rerun (timing, no cost change).
- Declined: `predictions.py:212`'s own `file_digest` is outside Files, left for the maintainer (it could call `run_file.hash_of_file`). `hash_of_file`'s None return stays, since checkpoints, report_publish and report_share compare it against a missing file's hash; the one `.encode()` caller (report_publish:190) is guarded by `is_file()`. `hash_of_file` stays in run_file, where the ticket placed it ("beside `run_file.hash_of`"). `page.packet_link` is not dead (page.cite, report_describe, report_explore_cards call it). report.py's `predictor_link` (needs a class) and guide link (its label is a Guide title already in HTML) stay hand-built, since `link_html` takes no class and would escape the title twice. The links in report_describe, report_effects, report_experiment, report_explore_cards and page's table of contents are outside Files, left for the maintainer. No byte comparison of the small walks' Reports was run in this phase.
- Maintainer, 2026-12-17, the byte check the Done-when asked for: 8 small runs across all seven
  Workflows, built before (8d2a860^1) and after (8d2a860^2) this ticket. All 902 Report files
  are the same: 867 byte-identical, 35 identical once per-run noise is normalized (the Report
  folder's random name, timings and memory, the hashes and fingerprints that include them).
