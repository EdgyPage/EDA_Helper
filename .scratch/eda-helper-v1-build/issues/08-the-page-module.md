# The page module

Type: task
Status: resolved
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

## Answer

Done, 2026-12-03, with `tdd` (the tests written first and seen red, then each review fix's
test red before its code). `eda_helper/page.py`, ported from SQL-Composer's `html_page.py`:

- **`COLOURS`**, the one place a colour is written, 42 named tokens: `text*` (the only colours
  text takes: none shares a series or scale value), the page's, claim badges and Proposal
  edges, a graph's frame (`grid`, `axis`, `reference`, `limit`, `band`, `flagged`),
  `series-1` to `series-8` (the Okabe–Ito set), `scale-1` to `scale-7` (viridis, dark to
  light) and the Causal graph's. `tokens_css()` writes them as `:root` variables.
- **`page(title, body, css, script)`**: the head, tokens and `BASE_CSS`, then the page's CSS
  pieces in order, the body, then one `<script>` of its script pieces; a piece that would end
  its own block early is a ValueError.
- **The article's parts** in `BASE_CSS`: `article(sections)` (a sticky contents rail beside
  the sections, one column below 900 px, `content-visibility: auto` on each section),
  `collapsed(summary, body)` (a closed `<details>`), `figure(artifact, method, packet_files,
  data_table)` (graph, caption with id, title, caption, n, method and Data packet links, and
  the data table in a closed `<details>`; `caption_id_of` names the caption a graph's
  `aria-labelledby` points at).
- **`CAUSAL_GRAPH_CSS`**, a piece the Report and the Dashboard take: `.node` (with
  `target`, `keyless`), `.edge` (with `found`), `.arrowhead` drawn as its own path (an SVG
  marker needs `url()`, which the offline policy refuses), `lit` and `dim`.
- **The Citation chip**: `citation_chip(artifact, packet_file)` is a plain link to the
  Artifact's packet file, titled with the Artifact's title; `artifact_previews(artifacts)`
  writes each preview (id, title, graph, caption) in a `<template>`; `CITATION_SCRIPT`
  (plain JavaScript, about 50 lines) shows it under the chip on hover or keyboard focus,
  hides it on leave, blur or Escape, sets `aria-describedby`, and writes no markup from text.
  `packet_link` refuses a path that would leave the page's folder.
- **Escapes**: `escaped_text` (`html.escape`, both quotes) and `json_in_script` (`<`, `>`,
  `&`, U+2028 and U+2029 written as codes; NaN is a ValueError).
- **`problems_in_page(text)`**, the checks later pages' tests run: a `style=` attribute; a
  colour written as CSS, as an attribute or by a script; a `var(--...)` the table lacks or a
  token defined outside it; text (`color`, or `fill` under a `text` or `tspan` selector)
  wearing a non-`text` token. Offline is read by `tools/offline_policy.py`'s
  `external_references`, the one reader of that rule.

Shown by `tests/toolbox/test_page.py`, 48 tests: a page using every part, built with a hostile
string (`</script>`, a tag with a handler, `<!--`, quotes) in every text slot, has no problem,
no external reference, no raw markup from the string and only its own two scripts, and its
JSON reads back whole; each break of the rules is caught alone; a chip outside any
`<template>` is an `<a href>` to its packet file. The script was parsed and run in Node
against a stub page outside the repo (preview shown on hover and focus, placed inside the
window, hidden on leave, blur and Escape; no template, no preview); the Browser pane only
snapshots a local file, so no live hover was seen.

## Comments

**Code review** (2026-12-03, fixed point `648803c`, the change uncommitted; `review-standards`
and `review-spec` on Sonnet).

Standards axis, fixed: literal U+2028 and U+2029 characters in `SCRIPT_ESCAPES` and the test
are now escape sequences; `hidePreview` no longer builds the box to hide it; the chip carries
`data-preview` (from `preview_id_of`), so the script no longer rebuilds the template's id;
`SIZE` and `TOKEN` renamed `CSS_SIZE` and `TOKEN_USE`; the tests' `held`, `shown` and `marks`
renamed.

Standards axis, answered: **"the Article" and "Citation chip" aren't glossary words.** Both
are v1-18's names for the layout and the link. The code now writes "the article layout" in
lower case; "Citation chip" is kept as the glossary's Citation plus a plain noun. **For the
user:** add **Article** and **Citation chip** to `CONTEXT.md`, or confirm lower case is
enough (this ticket can't edit the glossary).

Spec axis, fixed: `page` refuses a CSS or script piece that would end its own block;
`citation_chip` and `figure` refuse a packet path that leaves the page's folder (a scheme,
a drive or a leading `/`); the docstrings say the graph and data table are escaped by the
chart file that drew them, and that SVG text's colour is checked only under a `text` or
`tspan` selector; the colour-value test renamed for what it holds.

Spec axis, answered:
- `problems_in_page` is beyond the list but is what tickets 23, 24, 25, 34 call "page.py's
  checks". **For those tickets:** hold a page with `page.problems_in_page(text) == []` and
  `offline_policy.external_references(text) == []`, and plant a hostile string to hold the
  escapes.
- A script may set `element.style.left` and `top` (the preview's place), as the standard
  allows a size a script works out, never a colour; a test holds that a colour is caught.
- A cloned preview's graph keeps `aria-labelledby` pointing at its figure's caption, which is
  on the same page, so its name resolves.
- No shared series classes (`.series-1{fill:...}`): each chart file's CSS piece names the
  tokens; if 23 and 24 both need the same classes, the later moves them here, as the standard
  asks.
- Unused tokens (`flagged`, `band`, `limit`, Proposal edges, badge fills) are for tickets 23,
  24 and 38, which can't edit this file in parallel.

**For ticket 06:** a packet file's path must start with a folder or a name without a colon
(`packet/graph:distance.csv` is fine; `graph:distance.csv` reads as a scheme and is refused).
A standalone SVG needs `xmlns`, a URL the offline policy reads in a Python string.

**Beginner reader:** not run as an agent; the ticket names no part a user sees beyond the
fixed words a page shows: "Contents", "Data packet:", "n =", "The data behind this graph".
Read as the reader would, each is plain and uses the glossary's words; the Report's own
wording (38) gets the reader's full pass.
