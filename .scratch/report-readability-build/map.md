# Report readability build: the views and findings in the Toolbox

Label: wayfinder:map

Charted 2026-12-17 from [report-readability](../report-readability/map.md)'s ticket 06, the
user's pick (D36 to D43 in [its decision log](../report-readability/decisions.md)) and
[ADR 0003](../../docs/adr/0003-report-views.md).

## Destination

Every Report the Toolbox writes is read in three Report views: `a`'s Brief, `c`'s Decide and
`c`'s Evidence (D40). Every Workflow's overview leads with 3 to 5 Principal findings, each with
its number, its interval, how sure it is and where its detail is (D37, D43); every section
opens with a Headline and its essential graph, How we know folded (D41). A sweep of 81 readers
on the built Reports checks the build kept what the prototypes won. No version change (D39):
the build ships within 0.4.0. The export to `main` is the user's.

## Notes

**Read first, every ticket.** `AGENTS.md`; `CONTEXT.md`'s Principal finding, Headline, How we
know and Report view; ADRs 0002 and 0003; report-readability's decision log, D01 to D43; 12's
[trade-offs](../report-readability/reports/v-tradeoffs.md) and
[round 2](../report-readability/reports/v2.md).

**The prototypes are the spec.** 12's round 2 pages are in the main checkout's git-ignored
`Prototype/report-readability/variants/r2/`: `a/` for Brief, `c/` for Decide, Evidence and the
switching script. `build_variants.py` beside them is how each design was made from a
baseline page, and `sentences.py` holds every hand-written sentence with what it claims
(D34's inventory, `written.json` in each round). A worktree has no copy: read them from the
main checkout, by path relative to the repo.

**Starts after** the side session fixing the Toolbox faults 12's readers found lands on dev:
it changes `effect_sizes.py`, describe's and explore's numbers, and effects' Report, which 07
to 10 rewrite.

**Who owns which file.** Each ticket's `## Files` lists what it changes. Two tickets of one
stage never share a file; a later ticket changes an earlier one's file only when blocked by it.
- `tests/toolbox/report_checks.py`: 01, 02, 04, in that order. Each Workflow's own Report
  tests run its check once it passes: 07 to 10 each add it to theirs.
- `eda_helper/report_pages.py`: 02, 13, 03, 04, 06, in that order.
- `eda_helper/report_overview.py`: 01, 07 (the none line only), 03, 05, in that order.
- The charts files: 07 adds its new graphs' functions; 09 and 10 add theirs after it.
- `eda_helper/page.py`: 02, 13, 04.
- `tools/toolbox_registry.py`: 01 only. A ticket that needs a new file stops and asks.
- `CHANGES.md`: 12 only.

**Checks.** Every ticket changes what a user sees, so the beginner reader runs on each. Each
changes whole Workflows' Reports: run the end-to-end tests near the change with `--full`.

**Run sizes** (the user, 2026-12-17: "mechanically sufficient eg 10k rows over 1m"). A check
shows the mechanism, not size: the tests' small fixtures and the example Study (about 50,000
orders), never a larger one. 12's sweep remakes the same example Study, so round 2's task keys
still hold. A ticket that changes a step's cost runs only that step's scaling test, at its
250,000 to 500,000 rows; no ticket runs the whole `scaling` level or a million-row run.

## Stages

- **Stage 1**: 01 the finding and its templates.
- **Stage 2**: 02 the section's shape.
- **Stage 3**: 13 02's leftovers, beside 07 and 08 (at most three tickets that walk the
  example at once).
- **Stage 3b**: 03 Topic short names (after 13: both change `report_pages.py`), beside 09
  and 10.
- **Stage 4**: 04 the views, beside 14 07 and 08's leftovers (after 09 and 10: it changes
  `report_claims`' precision, whose strings their tests hold).
- **Stage 5**: 05 the overview and 06 Topic pages, beside each other and 15 03, 09 and 10's
  leftovers (after 14).
- **Stage 5b**: 16 05 and 06's leftovers, after 15 (both change `report_overview.py`), beside
  17 15's leftovers outside the Report files (no file in common).
- **Stage 6**: 12 the build's sweep.

## Tickets

| Ticket | Type | Blocked by |
|---|---|---|
| [01 The Principal finding, its templates and its check](issues/01-the-finding-and-its-templates.md) | task | - |
| [02 A section's shape: Headline, How we know, one note, one graph](issues/02-the-section-s-shape.md) | task | 01 |
| [03 Topic short names, the question as subtitle](issues/03-topic-short-names.md) | task | 02 |
| [04 The three Report views on every page](issues/04-the-views.md) | task | 03 |
| [05 The overview in three views](issues/05-the-overview-in-views.md) | task | 04 |
| [06 Topic pages in three views](issues/06-topic-pages-in-views.md) | task | 04 |
| [07 Describe and prepare: findings, Headlines and graphs](issues/07-describe-and-prepare.md) | task | 02 |
| [08 Explore: findings, Headlines and graphs](issues/08-explore.md) | task | 02 |
| [09 Effects and experiment: findings, Headlines and graphs](issues/09-effects-and-experiment.md) | task | 02 |
| [10 Forecast and periods: findings, Headlines and graphs](issues/10-forecast-and-periods.md) | task | 02 |
| [11 Copilot file 05 teaches the views](issues/11-copilot-reading-a-report.md) | task | 05, 06 |
| [12 The build's sweep and the change notes](issues/12-the-build-s-sweep.md) | task | 05, 06, 07, 08, 09, 10, 14, 15, 16, 17 |
| [13 02's leftovers: the note control and How we know's words](issues/13-the-note-control-and-how-we-know-words.md) | task | 02 |
| [14 07 and 08's leftovers: which findings lead, how sure a Lead is, the reader's words](issues/14-describe-and-explore-leftovers.md) | task | 07, 08, 09, 10 |
| [15 03, 09 and 10's leftovers: names, which findings lead, each Workflow's words](issues/15-effects-forecast-and-names-leftovers.md) | task | 14 |
| [16 05 and 06's leftovers: the views' polish](issues/16-the-views-polish.md) | task | 05, 06, 15 |
| [17 15's leftovers outside the Report files](issues/17-charts-and-guide-leftovers.md) | task | 15 |
| [18 The sweep's four faults](issues/18-the-sweep-s-four-faults.md) | task | 12 |

## Decisions so far

The user's, in report-readability's 06: D36 the three views; D37 every finding says where its
detail is; D38 templates behind the claims library's seam; D39 no version change; D40 `a`'s
Brief and `c`'s Decide and Evidence; D41 the essential graph shows the Headline's number; D42
Copilot file 05 teaches the views; D43 each Workflow picks its findings through one type.

[12 The build's sweep](issues/12-the-build-s-sweep.md): 81 readers on the build; Evidence holds
its prototype, Brief and Decide score below theirs in explore's Brief and describe's Decide,
findings for the user.
