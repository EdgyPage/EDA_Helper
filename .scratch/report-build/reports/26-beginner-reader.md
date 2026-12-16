## Ticket 26 beginner reading

I reviewed the changed Dashboard controls and help text from source. I did not run a Workflow or inspect a generated Report.

### Stops, most costly first

1. **Stuck** — `eda_helper/dashboard.py:596–597` — “Topics to generate” and “Topics to export”. I expected to export a subset of the Report I generated. If I generate no Topics and select `eda` for export, what will the recipient get? I looked up “Export scope” in `CONTEXT.md:390–392` and still couldn’t tell.
2. **Reread** — `eda_helper/dashboard.py:593–595` — “Select all applicable Topics” and “An empty list selects no Topics.” With the box checked, I couldn’t see a list. I had to untick it to discover where to enter keys and how to select none.
3. **A moment** — `eda_helper/dashboard.py:598–601` — “Preferred page size in MiB” and “Page size warning in MiB”. I understood the allowable values. I wondered whether exceeding the preferred size splits a page or leaves it intact until the warning threshold.

The Describe warning made clear why using held-out findings could compromise a later independent check.

### Overclaims

None in the changed Dashboard wording.
