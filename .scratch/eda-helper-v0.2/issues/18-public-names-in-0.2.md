# Public names in 0.2

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 10, 15, 17

## Question

What must a notebook call in 0.2, and does any of it need a new public name? Settle the calls for choosing models, asking for graphs, writing notes, rebuilding the Report without running a step and listing the Model library and Graph menu, against the eleven public names; a new name only where no existing one can carry it.

## Answer

Resolved 2026-12-05 by grilling. Round 4 (`.scratch/eda-helper-v0.2/round-4.md`), 2026-12-05: the user took every recommendation ("all else as you said").

### Q8 - What counts as new

Three new public names, fourteen in all:
- `run.model(...)`;
- the object's `predict(path)`;
- its `card`, the Model card as a dict, the same as its JSON copy.

Printing the object shows the card in plain words. Nothing else gets a name:
- choosing models, settings, the search, graphs, fills and data quality rules are Run file
  edits;
- rebuilding the Report and writing the packet are part of `go()`;
- notes are `notes.md`.

The test's list grows to fourteen.

### Q9 - `predict`'s input: a path only, or a DataFrame too

A path only: a Raw data file or Batch folder, read as strings through the Study's Cleaning
scripts (20). A DataFrame skips the Cleaning scripts and the type reading, so it would be a
second way in that can't replay what made the Predictors. The docstring says to write a
DataFrame out to CSV first.

### Q10 - Listing the Model library and the Graph menu from a notebook

No new name. `eh.guide()` already prints where the Statistics guide is, and the guide gains
two generated pages, "Model library" (Q4) and "Graph menu". A refusal of `suite.only`,
`suite.settings` or a Graph request names the kinds or models that fit, so an error in the
notebook still teaches.

### Q11 - The notes editing view without scripts (17 assumed a view to open)

Two parts, both without scripts:
- the Report's editing view is plain CSS: opening `report.html#notes` shows each section's id
  and an empty "Your note" slot, using the CSS `:target` rule, and plain `report.html` hides
  them.
- `go()` writes `notes.md` the first time, with one `## <section id>` heading per Report section
  and an empty line under each. Later it adds headings for new sections and never changes your
  text.

No call is needed.

### Q12 - When the packet is written

`new_run` and `apply_edit` also write `dashboard-<run>.html`, beside `go()` (42 named only
`go()`). So a fresh run has a packet to carry away before its first `go()`, and the packet
always matches the Run file. No call is needed.
