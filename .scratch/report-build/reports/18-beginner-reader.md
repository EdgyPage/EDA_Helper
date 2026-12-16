## 18 · Explore

Read the shared public API, notebook instructions, Explore renderer and relevant guide text. The generated synthetic Report was unavailable, so I could not check the finished pages.

**Stops, most costly first**

1. **Stuck** — `eda_helper/notebooks.py:537` says “open `report.html`, in this run's folder, in a browser.” The publisher writes `overview.html` (`eda_helper/report_publish.py:455`, `eda_helper/paths.py:26`). I would have to guess which file to open.
2. **A reread** — `eda_helper/report_explore.py:183` says “No declared test yielded a claim.” I couldn't tell whether I had declared no hypotheses, a test couldn't run, or a completed test gave an inconclusive result.
3. **A reread** — `eda_helper/report_explore.py:179` says “Declared hypotheses use eligible Training rows and Holm adjustment.” I checked `docs/guide/holm.md` to understand that it limits false alarms across the declared tests for each Target separately.

**Claims beyond the evidence** — None found in the changed Report wording.
