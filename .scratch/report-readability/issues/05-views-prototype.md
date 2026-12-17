# The Report views prototype

Type: prototype
Status: resolved
Blocked by: 04

## Question

Does one page with three Report views, Brief, Decide and Evidence, let each persona find its
answers without losing anything the Report must show?

## What to make

Throwaway pages in `Prototype/report-readability/views/r<N>/`, rebuilt from the three frozen
runs' `publication.json` and `packet/` by a script that also lives there (git-ignored). No
Toolbox code ([D09](../decisions.md#d09---prototypes-are-throwaway-pages)).

- **The page** follows D02 to D06: Topic names in the rail and index, the question as a
  subtitle, a Headline per section, three to five Principal findings leading the overview,
  the three voices marked, How we know folded, one essential graph per section drawn from
  `packet/graph/`. The Headlines and Principal findings are written for the prototype from
  the run's own numbers; 06 decides how the Toolbox would write them.
- **The toggle** ([D17](../decisions.md#d17---one-page-three-report-views) to
  [D20](../decisions.md#d20---the-opening-view-and-sharing)): Brief, Decide, Evidence, from
  the same sentences; the page opens in Evidence; `#view=brief` opens Brief; printing prints
  the view on screen. Each view's choices start from its persona's round-0 recommendations.
- **The loop** ([D21](../decisions.md#d21---the-design-loop),
  [D22](../decisions.md#d22---the-criteria-an-agent-scores)): each round, `render` the views,
  `brief` each persona on its own view only, with fresh agents; `collect`; `score`, with the
  cross-check. Change a view from its persona's comments; stop a view when it meets D22, its
  score stops improving, or after three rounds. The analyst also reads Brief and Decide once,
  for anything lost.
- **A second design** of the toggle (at most a third) only if the first fails the cross-check
  or the user rejects it at a checkpoint.

## Saved as it goes

Every round's pages stay in their `r<N>/` folder, never overwritten. Each saved page gets a
row in the log's Prototype pages table: `honed` when a later round changes it, `rejected`
(with why) when dropped, and the last round's marked for 06. A design decision a round makes
gets a `D..` entry.

## Outputs

- The pages, marked up with every round's comments (`mark --comments`).
- `.scratch/report-readability/reports/r<N>.md` per round.
- For 06: one page the user opens first, linking the views' latest pages, the baseline, the
  scorecards and the rejected designs.

## Answer

Yes. One page with three views let each persona find every answer, and no view lost anything
the Report must show. Over two rounds, all 45 task answers a round were right, including the
analyst's checks of Brief and Decide. The cross-check passed in every Report view, and every
page held D14's six criteria.

- **Decide** met D22 in both rounds (3 questions, bar 3).
- **Evidence** met it in round 2 (2, bar 4).
- **Brief** went from 5 to 4 to 5 questions against a bar of 2, so it ended by D21 when its
  score stopped improving (D31). Two of its five questions ask what "late" means, which the data
  doesn't say.

Finding got cheap: the ops manager opens 1 to 3 pages a Report, where round 0 cost it 5,550 to
47,855 words. Round 1's only wrong comments were overclaiming Headlines the prototype wrote
itself (D30).

The start page for 06 is `Prototype/report-readability/index.html` (git-ignored). It links the
latest views, the baseline, each round's marked comments, the scorecards and the log. No design
was rejected. The rounds: [r1.md](../reports/r1.md), [r2.md](../reports/r2.md).

## Comments

- 09 split off the sweep's view reading (D29) so it could be built and tested apart from the
  throwaway pages. The pages were built by `views/build_views.py` from the baseline's HTML,
  keeping every sentence, id, chip and warning, rather than from `publication.json` alone:
  that keeps D17's "same sentences" checkable against today's Report.
- Rounds 1 and 2 ran as general agents on Haiku given the report-reader brief as `brief.md` in
  the round's folder, as round 0 did (D28).

- From 04: start from [r0.md](../reports/r0.md)'s three views. Before round 1, the sweep's text
  rendering puts a space after a badge and writes a link's target after its words (D28), so
  round 1's personas don't stop on the renderer's faults. 09 does that.
- The pages declare their views as D29 says; 09 teaches the sweep to read them. Round 1 waits
  on 09.
