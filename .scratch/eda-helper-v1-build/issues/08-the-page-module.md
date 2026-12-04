# The page module

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/page.py`, the one module every page the Toolbox writes is built from (the Report,
the Dashboard, the Statistics guide, the Study overview), ported from SQL-Composer's
`html_page.py` (`../SQL-Composer/sqlglot_composer/html_page.py`) and its "HTML pages" rules:

- the colour table, the only place a colour is written (Okabe–Ito for categories, viridis or
  cividis for scales, never jet or rainbow), named as `var(--name)` in CSS;
- base CSS; a page shell taking each page's own CSS and script as pieces after the module's,
  and each graph kind's CSS piece from the chart files (tickets 23, 24);
- the Article's parts every page reuses: a sticky contents rail, one column below about 900 px,
  collapsed `<details>` sections, `content-visibility: auto` on long sections;
- the Causal graph's CSS, since the Report and the Dashboard both draw it;
- figure captions carrying the figure's id, n, bin or interval method and its Data packet files;
- the Citation chip: a plain link without scripts, a hover or keyboard-focus preview of its
  Artifact (title, graph, caption) with scripts, in plain JavaScript;
- the one function that escapes text a page shows, and the one that escapes JSON inside a
  `<script>`.

Nothing a page loads comes from outside its own file.

## Files

- `eda_helper/page.py`
- `tests/toolbox/test_page.py`

## Implements

v1-11 (own SVG plus a few KB of plain JS, no dependency; `role="img"`, `aria-labelledby`, a
data table in `<details>`; `content-visibility: auto`); v1-18 (the Article: contents rail,
claims with badges and Citation chips previewing on hover or focus, plain links without
scripts, collapsed "How this was computed" and Lineage) and its Accept B (port `html_page.py`
and its rules); v1-08 (Okabe–Ito, viridis or cividis, colour never the only cue); the
standards' "HTML pages".

## Done when

- Tests hold, on pages the module builds: no `style=` attribute; every colour in CSS is a
  `var(--...)` of the table; nothing loads from outside the file (the offline policy finds no
  site); text from the user's data is escaped, `</script>` inside data included; a Citation
  chip is a working link with scripts off.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`.
