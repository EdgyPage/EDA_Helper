# report_publish split along its jobs

Type: task
Status: resolved
Blocked by: 04

## What to build

`report_publish.py` (663 lines) does four jobs: Topic rendering (`_Topics`), the manifest and
verification (`_verify`, `verify_snapshot`, `_check_pages`, `published_generation`), metrics
(`_measure`, `_generation_comparison`, `_show_metrics`), and the folder switch (`publish`,
`_refresh_packet`).

- The manifest and verification join `report_history`, which today imports the publisher only for
  two verifiers; the seam then runs the other way.
- The publication record has one reader: `run_summary`'s `publication_of`, `published_folder`
  and `GENERATION` and `report_publish._read_previous` read it two ways. Put the one reader and
  the metrics where the record is written.
- `_Topics` is frozen but its dict and set fields are filled later: make it a real frozen record
  or an ordinary class. `_selection` returns a 5-tuple and mutates `GraphGallery.placements` and
  `.evidence`: return a filtered copy.
- The manifest's string-keyed dicts (`metadata["pages"]`, `["hashes"]`, `["drawing_hashes"]`,
  `["references"]`, `["fingerprint"]`, `TopicPage(**saved)`, `Evidence(**item)`) get one
  `TopicRecord` dataclass and one reader and writer.
- `report_build.build_batches` validates `estimated_bytes` before yielding a batch.

## Files

- `eda_helper/report_publish.py`, `report_history.py`, `run_summary.py`, `report_build.py`,
  `report_gallery.py`, `run.py` where it calls them
- their tests; `tools/toolbox_registry.py` if a layer changes

## Done when

- `report_publish` does the folder switch and calls the rest; `report_history` doesn't import it.
- A failed publication still keeps the prior generation (Report build ticket 15's tests pass).
- The publication record is read in one place.

## Answer

## Comments
- Tests phase: `tests/toolbox/test_report_history.py` gains, by reading the Toolbox's source, `test_report_history_holds_the_manifest_and_never_imports_the_publisher` (`published_generation`, `verify_snapshot`, `check_pages`, `verify_pages`, `TopicRecord` in `report_history`), `test_the_publisher_keeps_the_folder_switch_and_calls_the_rest` (`report_publish` keeps `publish`/`_refresh_packet` and none of `NOT_PUBLISHING`: `_Topics`, `_read_previous`, the verifiers, the metrics, `_save_index`), `test_the_publication_record_is_read_in_one_place` (`publication_of`, `published_folder`, `report_metrics`, `PUBLICATION`, `GENERATION` defined only in `report_history`, the only module that reads `publication.json`), `test_a_frozen_record_is_never_filled_after_it_is_made` (no frozen dataclass in the ticket's modules has a dict/list/set `default_factory`), `test_no_module_but_the_gallery_s_own_changes_a_built_gallery`, and `test_a_topic_record_reads_and_writes_the_saved_manifest_s_form` (`TopicRecord.read(dict)` / `record.written()`, which round-trips the existing saved form, with `TopicPage`s and `Evidence` with tuple fields) with `test_the_manifest_s_topic_fields_are_read_only_by_the_topic_record` (no `["pages"]`-style key or `TopicPage(**`/`Evidence(**` outside `TopicRecord` in report_publish, report_history, report_share). `test_report_gallery.py::test_choosing_topics_gives_a_filtered_copy_and_leaves_the_gallery_as_built` (`GraphGallery.for_topics(keys)` returns a copy) and `test_report_build.py::test_a_bad_page_size_is_refused_before_any_batch_is_built` (first `next` raises, nothing rendered). Ticket 15's publication tests are the existing ones. Layer note for the implementer: `run_summary.component_estimate` (L2, called by `run_plan`, L4) reads `report_metrics` today; with the reader in `report_history`, either the metrics are handed in by its caller or `report_history` moves down a layer (`tools/toolbox_registry.py`).
- Tests phase, outside edits (callers of the moved reader and verifiers): `run_summary.`/`report_publish.` `published_generation`, `report_metrics`, `publication_of`, `PUBLICATION`, `published_folder` now read from `report_history` in `tests/toolbox/report_checks.py`, `test_report_estimates.py`, `test_report_publish.py`, `test_report_share.py` and `tests/repo/test_readme.py`. `tools/review_output.py`'s `run_summary.published_folder` import is left for the implement phase.
- Implement phase: `report_history` now holds the publication record (`PUBLICATION`, `GENERATION`, `publication_of`, `published_folder`, `report_metrics`, `saved_topics`, `saved_evidence`, the one writer `write_publication`), `TopicRecord`, the verifiers, the Topic build (`_Topics` became the ordinary class `TopicPages`, whose `records()` replaces `_save_index`'s string-keyed filling) and the metrics (`measure`, `show_metrics`); `report_publish` keeps selection (a `_Selection` record over `GraphGallery.for_topics`), packet, library, overview and the folder switch, and `_build_overview` returns the overview record instead of filling the builder. Choices: `report_history` moved down to L3 in `tools/toolbox_registry.py` (it imports nothing above L3) so `run_plan` can read the metrics and hand them to `run_summary.component_estimate`, which now takes `(run, metrics)` pairs; the manifest's top-level evidence hashes are read through the named key `EVIDENCE_HASHES`; a share now writes its record through `write_publication` too (indented, with empty `metrics`); `build_batches` checks every page size before the first batch.
- Implement phase, outside edits (callers of changed names): `eda_helper/report_share.py` (moved reader, verifiers and writer; `check_pages` and `_copy_topics` take `TopicRecord`s), `eda_helper/run_plan.py` (`component_estimate`'s new argument), `tools/review_output.py` (`published_folder` from `report_history`).
- Fix phase, blocked: `test_rules.py::test_every_sentence_is_one_its_python_reader_uses` fails because `published_generation` moved to `report_history` but its refusal is still `rules.json`'s `report_publish.no_published_report`. The fix is to move that sentence into `rules.json`'s `report_history` section and have `report_history.py` ask `sentence_of("report_history", "no_published_report")`. `eda_helper/rules.json` is not in this ticket's Files, so the move is left for the maintainer. Resolved since: the sentence now sits in `rules.json`'s `report_history` section and `report_history.py` asks `sentence_of("report_history", "no_published_report")` (outside edit, with `dashboard.html` and `guide.html` regenerated).
- Review fixes: `measure` is now `generation_metrics` and reads the links from `TopicPages` (no `links` argument); `_prepare`'s overview record is `overview_record`; `_build_overview` takes the `frozenset` (no `set(...)`); `report_metrics` and the baseline search call `_published`; `_generation_comparison`'s hidden filling of `metrics` became `comparable_baseline`, which returns the baseline fields that `_prepare` adds visibly before `show_metrics` writes the sentence from them.
- Review, declined: `TopicRecord.written` keeps its name because the tests phase's round-trip test names it. `Evidence(**...)` over a manifest entry is left only in `saved_evidence`/`_evidence_of`, which `test_the_manifest_s_topic_fields_are_read_only_by_the_topic_record` holds. `drawing_files` keeps `list(...)` because `EvidenceIndex` (`report_evidence.py`, outside Files) takes a list and records hand it tuples. The overview, `artifact_topics`, `notes` and `EVIDENCE_HASHES` top-level keys stay string-keyed because the ticket asked for a record of the per-Topic fields only. `finish_overview` stays in the publisher because `report_overview.py` is outside Files. Splitting the metrics out of `report_history` would add a new module, so it is left for a later ticket (08).
- Review, closed: the Spec finding on `rules.json`'s `no_published_report` (the Fix-phase blocker above) is done; that blocker is no longer open.
- Second review fixes: `publication_of` sets the run's default with an `if` instead of `run or folder.parent.name`; `report_metrics` unpacks `_published`'s pair instead of indexing `[1]`; the stale blocked notes above are closed.
- Second review, declined: `GraphGallery.for_topics` keeps its name because the tests phase's `test_choosing_topics_gives_a_filtered_copy_and_leaves_the_gallery_as_built` calls it, and `GraphGallery` is not among `eda_helper/__init__.py`'s public names. `TopicRecord.read` builds `TopicPage` field by field because the saved lists must become tuples, and it is the only place a `TopicPage` is read from a manifest (`report_pages.py`, where a `TopicPage` constructor would go, is outside Files); `_evidence_of` is likewise the one reader of a saved `Evidence`. `report_share`'s unpacking of `TopicRecord` (a `with_copied_pages` method) and the top-level manifest keys stay as they are, as declined above: `report_share.py` is outside Files and the ticket asked for a record of the per-Topic fields only. `run_plan._measured` stays: it is the one function for pairing earlier runs with their metrics, used twice. `METRICS_SLOT` is shared by the library writer (`report_publish`) and the metrics filler (`report_history`), and `METRICS_SPACE` sizes both the slot and its padding, so neither is single-use. `_prepare`'s `plan, plans = selection.plan, selection.plans` names the two fields it uses most.
- For the maintainer (`docs/agents/standards.md` is outside Files), rows for the "One function per recurring task" table: | Reading a generation's publication record, refusing an unsafe folder | `report_history.publication_of` (report-consolidation 05) |; | The generation a run's overview publishes | `report_history.published_folder` (05) |; | A published Report's generation metrics | `report_history.report_metrics` (05) |; | Writing a generation's `publication.json` | `report_history.write_publication` (05) |; | A published Topic's manifest record, read and written | `report_history.TopicRecord.read`, `TopicRecord.written` (05) |; | The saved Topics and Evidence of a manifest | `report_history.saved_topics`, `report_history.saved_evidence` (05) |.
