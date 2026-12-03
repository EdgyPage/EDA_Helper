# The Statistics guide

Type: grilling
Status: resolved
Blocked by: -

## Question

HITL. Graduated from the fog now that the suite (ticket 17), the honesty standard (ticket 13)
and the Report's layout (ticket 18) are settled. The guide's format on main (one HTML page
shipped beside the Toolbox, Markdown, or both); how an entry is written for a Green Belt
reader, explaining more the further an idea lies past that level (a template: what it is,
when it is proposed, its assumptions, its effect size, how to read it, its sources); how the
Report links to entries and the guide back to the suite's table rows; and the test that every
method in the suite's tables has an entry.

## Comments

2026-12-03, the user (Q117-Q120): as proposed.

## Answer

Settled with the user, 2026-12-03 (Q117-Q120).

- **Format** (Q117): each Report carries the entries it uses in a collapsed **Methods**
  appendix, copied in when it is written so they match the version that ran; claims link to
  them (`#guide-ols`). The full guide is one offline HTML page in `eda_helper/`, whose path
  `eh.guide()` prints; its source is one Markdown file per entry on dev.
- **An entry** (Q118): what it is (one paragraph, Green Belt words); when the Toolbox runs or
  proposes it; what it assumes and how the Toolbox checks; its effect size and how to read it,
  with a worked example in business units; what it can't tell you; going further (only past
  Green Belt, growing with the distance); sources. A level badge: Green Belt, Black Belt or
  Beyond.
- **Coverage** (Q119): Methods, one entry per suite-table row; Ideas (the Split, Leads,
  Periods, adjustment sets, why no "significant", why no stepwise, why no mean for skewed
  data, "if the drawn graph is right"). A test: every suite row has an entry, every entry
  names its row or sits in Ideas, every guide link in a Report resolves. Glossary words and the
  banned-wording list apply.
- **Sources** (Q120): each entry records "source checked: yes or no"; the export refuses a
  `main` whose guide holds a "no". The research's second-hand sources (Bergsma's Cramér's V
  correction, the E-value and robustness-value formulas, Tufte's lie-factor threshold,
  Shipley's test, the noise-floor approximation) start at "no". The beginner reader reads each
  new entry.
- **Note on ticket 16:** `eh.guide()` is a tenth public name, decided here.
