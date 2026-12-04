# The Statistics guide's build

Type: task
Status: resolved
Blocked by: 08, v1-05

Gap G5 (Methods entries with no suite-table row) must be answered before the coverage test is
written.

## What to build

- `tools/build_guide.py`: builds `eda_helper/guide.html`, one offline page, from the Markdown
  entries in `docs/guide/` (one file per entry, `_template.md`'s seven parts and level badge:
  Green Belt, Black Belt or Beyond), through `page.py`, each entry under an anchor such as
  `#guide-ols`. Only the Markdown the template uses is supported, written here with the
  standard library.
- `eda_helper/guide.py`: `eh.guide()` prints the guide's path; a function returns the entries a
  Report uses, for its collapsed Methods appendix, copied in when the Report is written so they
  match the version that ran.
- The Ideas entries: the Split, Leads, Periods, adjustment sets, why no "significant", why no
  stepwise, why no mean for skewed data, "if the drawn graph is right".
- The coverage test: every suite row has an entry; every entry names its row or sits in Ideas
  (or as G5 answers); glossary words and the banned list hold in every entry; each entry records
  "source checked: yes or no".
- In `tools/export_main.py`: refuse a `main` whose guide holds a "source checked: no", and
  refuse a `guide.html` older than its Markdown sources (R2).

## Files

- `tools/build_guide.py`, `tools/export_main.py` (the two refusals only)
- `eda_helper/guide.py`, `eda_helper/guide.html` (generated)
- `docs/guide/` the eight Ideas entries
- `tests/toolbox/test_guide.py`, `tests/repo/test_build_guide.py`

## Implements

v1-29 Q117 (Methods appendix copied in; one offline HTML page in `eda_helper/`; `eh.guide()`
prints its path; one Markdown file per entry on dev), Q118 (the seven parts and the level
badge), Q119 (Methods and Ideas; the coverage test), Q120 (the source-checked line; the export
refuses a "no"); the standards' "Every method has a Statistics guide entry"; the v1 map's
standing preference on the guide.

## Done when

- Tests hold: the built page passes `page.py`'s offline, token and escape checks; every anchor
  resolves; the coverage test fails on a planted row with no entry and on an entry naming no
  row; the export refuses a planted "no" and a stale page.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Ideas entries and
  `eh.guide()`'s docstring are what a user sees: the beginner reader reads every new entry
  (v1-29 Q120).

## Comments

- **From build 12 (the Split, `2b9f09c`):** SMD, the KS statistic, energy distance and stratum weights each need a Statistics guide entry naming `split.split_of`.

- **From build 18 (the distributions table, `4df7e31`):** AIC and the Q–Q plot have no guide entry of their own; both are explained inside `docs/guide/anderson-darling.md`. If the coverage test wants one entry per measure, add entries for them here (naming `suite_distributions.fits_of`).

- **The banned list in every entry, and its one allowance** (this ticket): the coverage test
  holds `wording.banned_phrases_in` on every entry's whole Markdown as text outside an effects
  run (the strictest reading), so an entry copied into a Report's Methods appendix passes any
  Report's scan. The 17 committed entries ticket 21 found were reworded for wording only
  ("causes" to "makes the other change" or "affects", "averaged" to "then their mean",
  "special cause" to "something out of the ordinary happened", "the drawn causes of both" to
  "the Nodes drawn as pointing into either", and the like); five entries' source addresses lost
  their `https://`, which the offline policy reads as a page reaching off itself. The one
  allowance is `QUOTED_MENTIONS` in `tests/repo/test_build_guide.py`: three Ideas that explain a
  banned word (why-no-significant, why-no-mean-for-skewed-data, if-the-drawn-graph-is-right)
  may name it in double quotes, as the word itself, and only the listed quoted forms; unquoted,
  or in any other entry, the word is found as usual. `wording.py` is unchanged.
- **Glossary words** (this ticket): the test reads every `_Avoid_` word from `CONTEXT.md` and
  holds it in every entry, whole word and in its case, except `ORDINARY_WORDS`, about 30 words
  statistics or plain English use in another sense the entries need (a log transform, a
  distribution's parameters, a control chart's process and subgroups, a Cleaning script). A word
  the glossary adds is held at once.
- **For ticket 54:** `page.py`, `guide.py` and `tools/build_guide.py` are in the guide's
  fingerprint beside the entries, so a later change to any of them leaves the export refusing
  until `tools/build_guide.py` is run again; 54's rebuild covers it.
- **For every ticket adding an entry:** write a source's address without `https://` (the build
  refuses it), and name the row or function in `Runs as` in backticks; the coverage test runs on
  every entry in `docs/guide/`, committed or not.

**Code review** (2026-12-04, fixed point `ff9507d`, the change uncommitted; `review-standards`
and `review-spec` on Sonnet).

Standards axis, fixed: `or` joining a list and a string in `runs_as_of` (now named bools);
`fingerprint_of` shared a name with `checkpoints.fingerprint_of` (now
`sources_fingerprint_of`, `sources_fingerprint_in`); "holds 1 entries" (no count now); `IDEAS`
used before it was defined; a section banner's extra blank lines; `row.guide_entry` read off an
`object` (now `getattr` with the name written out). Answered: `ORDINARY_WORDS` is one list, not
per entry: per entry it would list most of the 30 words in many entries, and the words are
excluded because their ordinary sense is what the entries mean; "season" was taken out of this
ticket's own entries. The check stays case-sensitive, since "Segment" is a glossary word whose
lower case is avoided. The `ids=` lambda: `test_standard.py` passes it.

Spec axis, fixed: the-split's weight now "all kept rows"; leads adds the yes-or-no Target's AUC
and calibration and the too-small Segment scored by the overall model; periods adds the
"outside" rows and explore's warning; the build now also refuses `*` and `+` lists, rules and
`[link](...)`. Answered: "the skew and Q-Q correlation entry" exists (`skew-and-qq-correlation`;
now named by its title); `page.py` in the fingerprint is kept knowingly (see "For ticket 54");
`ORDINARY_WORDS` as above.

**Beginner reader** (2026-12-04): [report](../reports/25-beginner-reader.md). Done: stop 1 (a
Unit is what the Unit key names, the long-lived Unit the one exception, a customer who orders
all year in place of a site); stop 2 (error sizes with the sign dropped, skill defined); stop 3
(persisting means later in time, which only a forward Split's latest year shows); stop 4 (the
E-value's and robustness value's scales); stop 5 (the cost, and the modified BIC in a clause);
stops 6 to 14 reworded each; stop 15 (the introduction names the five tables). The five
overclaims reworded ("likely no more than", "adds no selection bias", "for a linear model",
"can describe few", "as long as those choices never looked at the held-out rows"). Left: the
page's "Source checked: no" on every entry is R7's, until ticket 53.

## Answer

Done, 2026-12-04, with `tdd` (the builder's, the coverage's and the export's tests seen red
first, then green).

- **`tools/build_guide.py`** reads each `docs/guide/*.md` (not `_template.md`) into its title,
  four facts and parts, refusing, with the file and what to write, an entry out of the
  template's shape: a missing or unknown Level, Kind or Source checked; a Method whose `Runs as`
  names no `suite_x: row` or `module.function` in backticks (G5), an Idea not "an Idea"; parts
  out of order or empty, Going further missing past Green Belt; Markdown it doesn't read; an
  address with its `https://`. It converts paragraphs, `-` lists, `code` and **bold** with the
  standard library, every text through `page.escaped_text`, and builds the page through
  `page.page` and `page.article`: an introduction, the Ideas, then the Methods, each at
  `#guide-<name>` with its level badge, kind, what it runs as and its source check. The page
  records, in an HTML comment, the sha256 fingerprint of its entries, `page.py`, `guide.py`
  and itself, read with LF line ends. It imports the Toolbox only when it builds, so the
  export can read a page without importing the checkout's Toolbox.
- **`eda_helper/guide.py`**: `guide()` prints the page's path; `anchor_of(name)` is the one
  maker of `guide-<name>`; `entries_of(names)` copies each entry's `<section>` whole from the
  shipped page, in the order asked, for a Report's Methods appendix (a ValueError for a name the
  page lacks).
- **`tools/export_main.py`**, two refusals in `check_guide`, after the tree's other checks: a
  `guide.html` whose recorded fingerprint isn't its dev sources' (R2's "older than its
  sources", held by content, since git archive gives no useful file times), and a page holding
  an entry marked "Source checked: no", naming each. The export now extracts `docs/guide/` and
  `tools/build_guide.py` from the dev commit to read them; neither ships.
- **Fourteen entries**: the eight Ideas (the-split, leads, periods, adjustment-sets,
  why-no-significant, why-no-stepwise, why-no-mean-for-skewed-data,
  if-the-drawn-graph-is-right) and, from the Comments, standardized-mean-difference,
  ks-statistic, energy-distance and stratum-weights (`split.split_of`), aic and qq-plot
  (`suite_distributions.fits_of`). Every source is freely readable or a book, cited with a
  plain-text address, and every entry says "Source checked: no" (none was read first-hand
  here; ticket 53's).
- **The coverage test** (`tests/repo/test_build_guide.py`): every row of every table in the
  five `suite_*.py` files (found as any list of dataclass rows with a `name`, so 26, 27 and 35's
  tables are read as they land) has an entry naming it, and a row's own `guide_entry` or
  `guide` names that entry; every Method names a row or a function a Toolbox file defines;
  the eight Ideas exist; the banned list and the glossary's words hold in every entry (see the
  Comments above). Each fails on its planted case.

Shown by 217 tests (`tests/repo/test_build_guide.py`, `tests/toolbox/test_guide.py`): the built
page passes `page.problems_in_page` and `offline_policy.external_references`, a hostile string
in an entry shows as text and leaves every `<section>` closed, every `#` link resolves, on a
synthetic page and on the shipped one; the export refuses a planted "no" and a page older than
any one of its sources, through `build` too. All of `tests/repo/` passes (571). `guide.html`
(71 entries, 268 KB) was built from the committed entries and this ticket's only, and opened
in the Browser pane: the header, the contents rail, the introduction and each entry's badge
and facts line show as intended.

- **From build 24 (findings graphs, `391f3ff`):**
  the calibration curve (equal-count bins, Wilson score
  interval) and the Wilson interval itself are methods with no entry; this ticket's Files list
  none.

- **From build 26 (the test grid, `6f7b1d7`):**
  19 new entries; rebuild `guide.html`.

- **From build 30 (Node effects, `d59d315`):**
  guide.html is not rebuilt, since rebuilding would take in other
  tickets' unfinished entries; rebuild it with the three new entries. `adjustment-sets.md`
  states the O-set's narrowest interval without its conditions, and
  `if-the-drawn-graph-is-right.md` says an E-value of 1 means anything unmeasured could explain
  the estimate.

- **From build 44 (prepare Report, `6dc2183`):**
  the Split entry's figures come from one synthetic business with
  no count of trials, and "much worse" and "almost every" carry no size.

- **Done in cleanup sweep 2 (`a2d6dd3`):** the Split entry sizes "worse" and says its figures come from one synthetic business.
