# Graph requests

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 13, 14

## Question

How is a graph asked for and drawn? Settle the Run file's `graphs` section (its shape, and that no step's fingerprint reads it), a request's stable Artifact id, what it may read (Data packet tables; Clean dataset and Derived set columns at the run's versions, Training and Validation rows only, never the Confirmation part), how the Report is rebuilt without running a step, the "Graphs you asked for" section, and the 5 MB fallback to links.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q12 - The `graphs` section's shape

A list of objects, one per graph:
`{"kind": "box", "y": "delivery_days", "x": "site", "group": null, "parts": ["training", "validation"]}`.
- A graph drawn from a Data packet table names it with `"table": "table:model-scores"` in place
  of the columns.
- `parts` may be Training and Validation (the default), or either one alone. Confirmation is
  refused.
- Columns come from the Clean dataset and Derived sets at the versions the run read.
- At most 50 requests a run. Past 50, the run refuses, so the Report stays readable.

### Q13 - A request's Artifact id

Made from what the request asks for, never its place in the list:
`graph:<kind>-<y>-by-<x>[-by-<group>]` through `artifacts.artifact_id_of`, with `-training` or
`-validation` added when only one part is drawn. Moving a request in the list keeps its id and
its Analyst note. Two requests with the same id are refused as a duplicate.

### Q14 - Rebuilding the Report

(a). `go()` already skips every step whose Checkpoint matches, then writes the Report. The
Report function draws each request from the Clean dataset's columns, reading only the columns
the requests name, through `clean_dataset.open_clean_dataset`, and Data packet tables. It
prints "Report rebuilt; no step ran." Ticket 18 then needs no new name for this.

### Q15 - The 5 MB fallback

The fixed graphs are always drawn into the Report. Requested graphs are drawn into it in the
order you wrote them until the page would pass 5 MB. Each graph after that shows its title, its
Source line and a link to its SVG in the Data packet, plus one line at the section's top: "8 of
20 graphs are shown as links, to keep this page under 5 MB."
