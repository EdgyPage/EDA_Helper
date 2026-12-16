# Place requested graphs in context and in the gallery

Type: task
Status: resolved
Blocked by: 06, 07, 08

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q21, 30, 47, 53

Route requested graphs to related Topics and one searchable or navigable gallery. Share graph and source data identities. Keep captions, notes, methods and essential previews when a chart is linked from multiple pages.

## Files

- `eda_helper/graph_menu.py`
- `eda_helper/report_gallery.py` (new)
- `tests/toolbox/test_report_gallery.py` (new)

## Done when

Test a distribution, model curve and graph reused across Topics. Verify one underlying graph and source, accurate links after pagination, independent notes and no model refits after changing a request.

## Answer

The Graph gallery links each request to its actual Topic pages after pagination.
Repeated placements share one drawing and its source data. Each request keeps
its own note, caption, method and preview. Changing another request reuses the
saved model curve without fitting a model. Ticket 15 covers the publisher and
runner integration.

The near run passed 4,414 tests. Both failures passed on rerun after fixes.
The standard suite and focused gallery scaling check passed. Review responses,
the reader report and growth measurements follow.

## Comments

- Tests use `report_gallery.graph_gallery` on Graph requests paired with drawn Charts.
  The publisher gets Topic sections and shared Evidence, then asks for the gallery
  index after `render_topic` assigns the sections to pages.
- Tests handoff at c338111. Call `graph_gallery(pairs, packet_folder="packet", notes=notes,
  extra_topics=...)` with (GraphRequest, Chart) pairs, notes by Artifact id and optional
  extra Topic keys by id. Use `.sections` by Topic key, `.evidence` for EvidenceIndex and
  `.index(topic_pages)` for a navigable Section after pagination. The examples place
  histograms in EDA and model curves in Model evaluation. Shared placements carry
  the same graph note. Different requests retain independent notes.
- Both synthetic charts drew successfully from columns and saved predictions. Ruff
  passed. Focused pytest stopped at collection because report_gallery is absent.
  Ticket 15 should also verify no fit runs through the runner when requests change.
  These tests start with the saved curve and require no fitted estimator.
- Implementation uses already drawn Charts. Each distinct request supplies one
  Evidence entry and one figure body including the data table and Analyst note.
  Topic keys prefix the anchors so the gallery can find every placement after
  pagination. Distribution graphs default to EDA, calibration and saved curves
  to Model evaluation, and time, effect and experiment graphs to related Topics.
  The publisher supplies extra placements and retains the Charts for packet writing.
- Registered report_gallery in tools/toolbox_registry.py and updated the explicit
  import in tests/toolbox/test_public_names.py.
- Ruff passed without its cache. Focused gallery and public name tests had 157
  passes and one failure. The curve assertion compares a raw apostrophe in
  “row's other Predictors” with escaped HTML. Keep page.figure escaping and
  compare the escaped caption as in the distribution check.

- Fix. The saved curve check now compares escaped caption and method text and
  checks SVG markup separately. Ruff passed. The following run passed all 159
  tests including the gallery scaling check.
  `.venv/Scripts/python -m pytest tests/toolbox/test_report_gallery.py tests/toolbox/test_public_names.py --full -q -rP -p no:cacheprovider`
- For 128 then 256 distinct histograms of 20 rows, gallery construction and
  indexing produced one Evidence entry and one link per request (256 then 512
  combined). Drawing and pagination were outside the measurement. Across seven
  pairs, elapsed time grew 1.62–2.17 times (median 2.01). Traced peak allocation
  rose from 977,970 to 1,972,394 bytes. This measures one EDA placement per graph
  at fixed chart size.

- Spec review. A model curve names Validation even when both parts were
  requested. A table graph identifies the saved table without claiming a
  filter. Both regression cases failed with the original captions.
- Standards review. Extracted register_drawing and figure_preview in report.py
  for the gallery and existing Report figures. They share drawing conflict,
  Source line and legend checks and keep the full drawing in the packet when
  a preview is shown. Column graphs use wording.joined_as_list. The optional
  extra_topics mapping now defaults only when it is None.
- Each placement links the Statistics guide entry named by guide_entry_of
  where present. Ticket 15 must include these sections in the Evidence
  library's linked_html and resolve each local guide anchor to its indexed
  page after pagination, including dependencies for selective sharing.
- Ruff passed. Focused --full runs on test_report_gallery.py, test_report.py
  and test_public_names.py passed all 259 tests. Windows denied a temporary
  dataset rename during one repeat. The final run outside the sandbox passed.

- [Beginner reader](../reports/14-beginner-reader.md). Gallery links and Topic
  headings identify the rows or saved table. Errors explain when the drawing
  belongs to another request or the Topic pages omit the graph.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Placing drawn Graph requests in Topics with shared evidence | `report_gallery.graph_gallery` (14) |
| Linking the Graph gallery to paginated Topic sections | `report_gallery.GraphGallery.index` (14) |
