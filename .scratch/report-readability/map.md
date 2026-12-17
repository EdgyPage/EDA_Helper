# Report readability: the Report's content made easy to find

Label: wayfinder:map
Status: resolved

Charted 2026-12-16 from the user's demo of the 2026-12-16 Review copy
(`Prototype/Report-Review-2026-12-16/`, git-ignored: eight runs of the example Study, 37 Topic
pages, made by `tools/review_output.py mark`). The user, at the demo: the content is there,
but they could not find it, could not tell what the Toolbox wrote from what anyone else wrote,
and saw none of the distributions, engineered features or Raw and Clean comparisons they
expected. Every decision is in [the decision log](decisions.md).

Starts after [report-consolidation](../report-consolidation/map.md) merges. Not a version
change.

## Destination

The user picks how a Report should read, from page prototypes three personas have tested, and
the build map's tickets are written for it. On the way: one review overlay for people and
agents, a repeatable persona sweep, a scorecard of today's Reports, and the three Report views
(Brief, Decide, Evidence) on one page, each honed by its own persona. No Toolbox code changes
in this map ([D15](decisions.md#d15---the-map-ends-at-the-users-pick)).

## What the Review copy showed

As of `05b43d4`; the build map re-reads it.

- **Leads.** Only describe, explore, forecast and periods have Principal findings; effects,
  experiment and both prepare runs open on Prior exposure and the question index. Three of
  explore's five lead entries are row counts ("EDA for order_value used 20,787 eligible
  Training rows") or a rank with no score ("gradient_boosting ranked first").
- **Graphs.** 18 of 37 Topic pages draw no `<figure>`: Preparation impact in both prepare runs,
  Feature engineering, Data stability, Diagnostics, all four forecast Topics, and others. The
  graphs exist, as Citation-chip previews and in `packet/graph/`.
- **Headings.** A Topic's question is its page's `<h1>` and its index entry
  (`report_pages.py`, `report_overview.py`; the questions in `report_topics.TOPICS`, six
  overridden in `workflows.py`). Section headings are already plain labels.
- **Voices.** No model writes any of the Report; every sentence is a Toolbox template. The
  provenance block under each figure ("Source: ...; data: ...; columns: ...") and the method
  paragraphs are printed in full; an empty Analyst note placeholder appears up to ten times on
  a page.
- **Overlays.** Two: the committed `tools/review_output.py` + `review_overlay.html`, which made
  the copy, and the git-ignored `Prototype/feedback/markup.py` + `overlay.html`, with comment
  kinds, code pointers and save-to-file.

## Notes

**Read first, every ticket.** `AGENTS.md`; `CONTEXT.md`'s Principal finding, Headline, How
we know and Report view; ADR 0002's "Portability and size"; [the decision log](decisions.md).

**The decision log.** A ticket that decides something appends a `D..` entry to
`decisions.md` when it resolves, and cites it in its Answer. Append only: a changed decision
is a new entry that says what it supersedes.

**Prototype pages.** Saved under `Prototype/report-readability/` (git-ignored) as they are
made, honed and rejected, never overwritten: `baseline/`, then `views/r<N>/` for each round.
Each saved page gets a row in the log's Prototype pages table, with its status and why.
Agents' raw answers go to `.eval-local/report-readability/<round>/` (git-ignored). Each
round's scorecard is committed at `.scratch/report-readability/reports/<round>.md`.

**Dev only.** Nothing here ships to `main`: `tools/`, `.claude/agents/` and `.scratch/` are
outside the export. The overlay and every prototype page still load nothing from outside
their own files (the offline policy reads `tools/` too). Synthetic data only: the example
Study.

**The agents.** `report-reader` runs on Haiku and, like `copilot-proxy`, reads only its
message file and writes only its answers file. Spawn one agent per line `brief` prints.

**Explore cost.** Only the maintainer's run of 03's `study` makes Reports (one explore run,
the longest step, D25). Every later ticket reads the frozen copies.

**Who owns which file.** Every ticket runs alone, in order, so none share a stage.
- `tools/review_output.py`, `tools/review_overlay.html`, `tests/repo/test_review_output.py`:
  01, 02, 03, 07, 08, 09, 11; `tools/report_tasks/`: 07, 10.
- `.claude/agents/report-reader.md`: 02, 08. `tools/report_tasks/`: 02, 07.

## Stages

- **Stage 1**: 01 one overlay.
- **Stage 2**: 02 the persona sweep.
- **Stage 3**: 03 the baseline's study command; then the maintainer runs it.
- **Stage 4**: 07 the baseline's tasks.
- **Stage 5**: 08 a persona opens pages one at a time; then 04 round 0.
- **Stage 6**: 09 the sweep reads a page's three views, beside 05's first pages; then 05's rounds.
- **Stage 7**: 11 the sweep compares variants and switches; then 10 tasks that need judgement; 12's
  pages are built beside them.
- **Stage 8**: 12's rounds.
- **Stage 9**: 06 the user's pick.

## Tickets

| Ticket | Type | Blocked by |
|---|---|---|
| [01 One overlay, for people and agents](issues/01-one-overlay.md) | task | report-consolidation |
| [02 The persona sweep](issues/02-persona-sweep.md) | task | 01 |
| [03 The baseline's study command](issues/03-baseline.md) | task | 02 |
| [07 The baseline's tasks](issues/07-baseline-tasks.md) | task | 03, the maintainer's run of `study` |
| [08 A persona opens pages one at a time](issues/08-page-by-page.md) | task | 07 |
| [04 Round 0: the personas on today's Reports](issues/04-round-0.md) | research | 08 |
| [09 The sweep reads a page's three views](issues/09-sweep-views.md) | task | 04 |
| [05 The Report views prototype](issues/05-views-prototype.md) | prototype | 04; round 1 waits on 09 |
| [11 The sweep compares design variants, read by every persona](issues/11-sweep-variants.md) | task | 05 |
| [10 Tasks that need judgement](issues/10-judgement-tasks.md) | task | 11 |
| [12 Design variants for each view, and their trade-offs](issues/12-design-variants.md) | prototype | 10, 11 |
| [06 The user's pick](issues/06-pick.md) | grilling | 12 |

## Expected outputs

- `tools/review_output.py`: one overlay that marks up any Study's Reports, and the sweep's
  `render`, `brief`, `collect` and `score`.
- `.claude/agents/report-reader.md` and `tools/report_tasks/`: the persona brief and the
  graded tasks.
- `.scratch/report-readability/reports/r0.md` and one scorecard per later round.
- `Prototype/report-readability/`: the frozen baseline, and every views prototype, honed or
  rejected.
- `decisions.md`: every decision, with the pages it rests on.
- The build map: its tickets, and an ADR if the views are chosen.

## Decisions so far

Every decision is in [the decision log](decisions.md); D01 to D24 were made in the grilling
of 2026-12-16, D25 to D35 during the build, D36 to D43 in 06. Commits are as rebased onto dev's `7f66886`.

- [01 One overlay](issues/01-one-overlay.md): one overlay and one comment schema, `mark --comments` (`a1f9724`).
- [02 The persona sweep](issues/02-persona-sweep.md): the reader brief, the task format, `render`, `brief`, `collect-answers`, `score` (`10ca6e6`).
- 03 split in two, the baseline made between them ([D25](decisions.md#d25---the-baseline-is-made-between-two-tickets)).
- [03 The baseline's study command](issues/03-baseline.md): `review_output.py study` (`a9388d2`); then `tools/review_study.py` folded into it and the baseline's Split fixed ([D26](decisions.md#d26---one-way-to-make-a-review-study-the-baselines-split-is-the-tutorials), `3a3babc`).
- The baseline was made on 2026-12-17 into the main checkout's git-ignored
  `Prototype/report-readability/baseline/`, at `d3762c5`: the same commit as `3a3babc` before the
  rebase, with dev's Toolbox of `899b1cb`, before report-consolidation's 09 and 11. Its Reports
  carry that Toolbox's wording; the build map makes its baseline again at its own commit.
- [07 The baseline's tasks](issues/07-baseline-tasks.md): 30 persona tasks, each graded right against the frozen runs (`943a50d`); the grader then reads the Report's minus sign (`86efe3d`).
- [12 Design variants](issues/12-design-variants.md): three designs over two rounds of 81 readers. Round 2's stress set (D35) found the breaks: follow-ups only the Data packet answers, missed by ops and the director in every variant. The trade-offs are in [v-tradeoffs.md](reports/v-tradeoffs.md); the pick is 06's.
- [06 The user's pick](issues/06-pick.md): the three views, `a`'s Brief and `c`'s Decide and Evidence, every finding pointing to its detail, no version change (D36 to D43); [ADR 0003](../../docs/adr/0003-report-views.md); the [build map](../report-readability-build/map.md).

## Left for later

- report-consolidation passed on its beginner reader's leftover points for this map:
  `.scratch/report-consolidation/reports/11-beginner-reader.md`. Several of its sentences are
  pinned word for word by tests. Read it in 06, beside round 0's scorecard.
- `eda_helper/report.py` (1,086 lines) and `report_describe.py` (674) are not split yet; 0.5
  holds them, so the build map can settle their shape first.
- Round 0's personas found faults in the Reports that no view fixes: a caption and its flag
  that disagree, a cut table that doesn't say so, an empty table with no reason, a Target
  named both unknown and possible. They are listed in
  [r0.md](reports/r0.md#faults-in-the-reports-for-later).
