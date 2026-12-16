## Beginner reader report for ticket 28

I reviewed the changed wording and notebook source. I didn’t run a synthetic Workflow or inspect a rendered Report or Statistics guide.

### Stops

- **Stuck** — `copilot/01-studies-and-runs.md:146` — “P10/P11/P12 replace both lines after `open_run`.” I’d just saved a Dashboard edit selecting the Topics to share. This removes `run.apply_edit` too. If the saved Run file still says `null`, I’d export every published Topic.
- **Reread** — `eda_helper/run.py:249` — “Set report.export_topics in run.json to the Topic names to share, or null”. I expected to copy the question displayed in the Report. I had to look elsewhere to learn that the value is a list of keys such as `["eda"]`. The glossary explains a Topic but doesn’t give its key.
- **Reread** — `eda_helper/notebooks.py:453–455` — “Then run this step again.” When `run.go()` refuses a historical `report.html`, I expected to resume after `run.rebuild_report()`. The rebuild creates a separate copy, so returning to step 3 would repeat the refusal.

### Claims beyond the evidence

None in the changed Report wording I read.

### Most costly stops

1. Applying a pending selection before sharing.
2. Identifying the exact Topic keys and list format.
3. Knowing when to leave the notebook’s retry loop for an older Report.
