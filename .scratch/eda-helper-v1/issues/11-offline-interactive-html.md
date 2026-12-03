# Interactive HTML that works offline and stays small

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/11-offline-interactive-html` (fc98fa9), file `.scratch/eda-helper-v1/research/11-offline-interactive-html.md`

## Question

AFK. Compare ways to make a Report one self-contained HTML file, loading nothing from outside: hand-written SVG plus plain JavaScript (as SQL-Composer's `html_page.py` does, at `../SQL-Composer/sqlglot_composer/html_page.py`); plotly's offline output with its library inlined (size, if ticket 01 finds plotly); matplotlib SVG with a light script; Vega-Lite inlined. For each: file size for a Report of about 200 graphs, how many points a graph can hold before the browser slows, accessibility, and how hard a new graph kind is to add. Recommend binning and summary strategies for millions of rows (histograms, hexbins, quantile bands, sampled scatter with n stated). Cite the libraries' docs and browser limits.

## Answer

Resolved by research, 2026-12-03. No numpy or pandas where it ran: timings come from synthetic
pages written with the standard library and timed in Chromium 156. The work computer's browser
is unknown, so read them as relative.

- **Recommended, own SVG plus plain JS:** no dependency, fits SQL-Composer's "HTML pages"
  rules, and gives full accessibility control (`role="img"`, `aria-labelledby`, a data table
  in `<details>` per graph). A 200-graph Report measured 1.2 MB with JS drawing from embedded
  JSON, and ~3.4 MB with Python-drawn compact SVG.
- **plotly inlined:** 4.8 MB of plotly.js (not the documented ~3 MB), ~6–7.5 MB per Report
  (estimated), WebGL above 1,000 rows with a limit of ~4–8 WebGL figures per page, and no
  accessible name or keyboard support (plotly.js #6920, #562).
- **matplotlib SVG:** one `<use>` with an inline `style=` per marker, so hover means editing
  the SVG afterwards. **Vega-Lite:** 840 KB of library, best built-in ARIA, but a dataflow
  runs in the browser and it has no hexbin.
- **Browser costs:** SVG ~10 ms per 1,000 elements to lay out; a hexbin drawn as one `<path>`
  per colour took 2.7 ms against 116–211 ms with one element per cell; `content-visibility:
  auto` halved a 133,000-element load.
- **Millions of rows:** fixed-edge histograms summed across chunks (FD or `auto`, capped bin
  count); hexbins or `histogram2d` in place of raw scatters; p5–p95 quantile bands with n;
  ~2,000 reservoir-sampled points labelled "n of N" over the all-rows hexbin; top-k categories
  plus "Other".
- **A page opened from `file://` can't fetch the Data packet's files:** each graph's data is
  embedded in the Report as JSON. A page *can* read a file the user picks with
  `<input type="file">`, offline.
- **For tickets 13 and 18:** the work computer's browser and version, a Report size budget,
  whether it must work with scripts off, the mark budget and sample size, the bin rule, exact
  or approximate quantiles (ticket 07), raw and transformed views for every Predictor,
  standalone `.svg` files in the Data packet, and porting `html_page.py`.
