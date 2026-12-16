## 17 · Describe

Read the shared public API, generated Describe notebook, renderer and relevant guide text. The generated synthetic Report was unavailable, so I could not check the finished pages.

**Stops, most costly first**

1. **Stuck** — `eda_helper/notebooks.py:537` says “open `report.html`, in this run's folder, in a browser.” The publisher writes `overview.html` (`eda_helper/report_publish.py:455`, `eda_helper/paths.py:26`). I would have to guess which file to open.
2. **A reread** — `eda_helper/report_describe.py:477` says “Check a control chart for each measure before using its result.” With no date, the next paragraph says there is no weekly chart. I was left wondering whether I could still report the observed fraction outside specification, and which conclusions had to wait.
3. **A moment** — `eda_helper/report_describe.py:55` says “Each measure week by week.” I would have looked elsewhere for capability results when I supplied no date.

**Claims beyond the evidence** — `docs/guide/the-split.md:16–17` says “the **Confirmation part**, about 20%, opened only by a run's last step, to confirm what the other two found.” I read that as a guarantee that my Confirmation rows were untouched. Describe's whole-population warning says it has already included held-out rows.
