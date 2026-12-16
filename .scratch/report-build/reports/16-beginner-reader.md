## 16 · Prepare

Read the shared public API, notebook instructions, Prepare renderer and relevant guide text. The generated synthetic Report was unavailable, so I could not check the finished pages.

**Stops, most costly first**

1. **Stuck** — `eda_helper/notebooks.py:537` says “open `report.html`, in this run's folder, in a browser.” I expected that file. The publisher writes `overview.html` instead (`eda_helper/report_publish.py:455`, `eda_helper/paths.py:26`). I would have to guess which file starts the Report.
2. **A reread** — `eda_helper/report_prepare.py:156` says “Follow each column's Lineage in the library.” I expected to see what changed and why. I checked `CONTEXT.md:119` to learn that the links include the evidence and my Decisions.
3. **A moment** — `eda_helper/report_prepare.py:120` says “This run makes no claim.” I wondered whether that included the failed checks. I took it to mean Prepare records what happened to these rows without drawing conclusions about a larger population.

**Claims beyond the evidence** — None found in the changed Report wording.
