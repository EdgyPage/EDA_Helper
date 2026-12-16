# report_publish split along its jobs

Type: task
Status: open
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
