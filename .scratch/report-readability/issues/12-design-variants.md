# Design variants for each view, and their trade-offs

Type: prototype
Status: open
Blocked by: 10, 11

## Question

For each view, which design is the best balance for its persona, and what does it cost the other
two personas?

## What to make

Throwaway pages, as 05's: `Prototype/report-readability/variants/r<N>/<a|b|c>/practice/`, built
from the frozen baseline by a script in `variants/`, each declaring its views as D29 says.
No Toolbox code (D09).

- **Three designs of each view.** Variant `a` is round 2's pages, unchanged, so every round has a
  known point to measure from. `b` and `c` differ in structure, not wording; their sentences
  come from the same Report (D17), and each keeps D30's rule. Starting points, which the builder
  may change with a reason in the notes:
  - **Brief:** `b`, a card per finding, its number large and one line on what it means; `c`, a
    short paragraph of what the data showed, then a list of where to look.
  - **Decide:** `b`, one table of findings, with the estimate, interval, rows, whether it held,
    and its warning; `c`, findings grouped by how sure they are (held, tentative, didn't hold).
  - **Evidence:** `b`, each section opening with its claim, Citation chips beside it, then the
    figure and the method; `c`, each Topic as question, answer, then the evidence trail.
  - A variant holds all three views; `b` and `c` change only the view they are about and keep
    `a`'s other two.
- **Rounds** (D21, D32): `brief --every-view` on `a`, `b` and `c` with both task sets; fresh
  agents on Haiku; `collect-answers`, `score`; mark each variant's comments. At most two rounds.
  Round 2 changes `b` and `c` from their round's comments; `a` stays fixed.
- **Switching views** ([D33](../decisions.md#d33---switching-views-is-measured)): every
  variant keeps the reader's place across a switch. The section at the top of the screen stays
  at the top, nothing a reader was reading disappears, and a finding keeps its number. The
  builder checks each variant in the browser: switch views from the middle of each overview and
  one Topic page, and note where the page jumps or loses the reader. Switch tasks (10) and the
  scorecard's transitions part (11) measure the rest; each `v<N>.md` reports both.
- **Trade-offs** (`reports/v<N>.md`): for each view and variant, what it gains its own persona
  (tasks, questions, pages, words) and what it costs the other two, and
  where switching to or from it breaks, with counts and quotes.
  Name the balance each variant strikes and leave the pick to 06.

## Saved as it goes

Each round's pages stay in their folder, never overwritten, with a row each in the log's
Prototype pages table (`honed`, `rejected` with why, or `chosen for 06`). Each design decision
a round makes gets a `D..` entry.

## Outputs

- The pages, each round's comments marked on them.
- `reports/v<N>.md` per round, and `v-tradeoffs.md`: per view, the variants' trade-offs side
  by side.
- 06's start page, `Prototype/report-readability/index.html`, updated to link the variants
  beside round 2's views.

## Answer

## Comments

- **Round 2's pages, probed in the browser before this ticket (2026-12-17).** The views nest:
  Brief's parts are all in Decide, Decide's all in Evidence; no sentence is worded twice, and no
  link points to a part its view hides. Switching kept the reading line in place, to the pixel,
  on a long Topic page (explore's Model selection) and wherever the line sat in a part both
  views show. It broke in three places, all on the overviews:
  - **the line's part is hidden in the new view:** on effects, from Prior exposure (Decide and
    Evidence only) to Brief, the page jumped about 800 px with nothing saying where the part went;
  - **parts appear or fold above the line:** from Decide to Evidence or Brief, the line moved
    500 to 760 px, once off the screen;
  - **a finding moves:** effects' Decide lists "did not hold up" first (`data-first`), so from
    Brief the findings change order under the reader (a 612 px move).
  The place is kept by the browser's own scroll anchoring, not by the page. Some browsers
  don't anchor, and anchoring gives up when the line's own part changes. Each variant should
  keep the place itself: on a switch, scroll back to the line's part, or to the nearest part
  still shown. Where a view hides a whole section, it should leave a one-line stub naming the
  view that shows it. Two more breaks: the bar's link replaces a section's `#id` in the
  address, so a copied link loses its place; and the Back button steps through view switches.
  Brief also keeps about two thirds of a long Topic page's height (10,415 px against 15,819),
  which makes its switches smooth but leaves it barely shorter.
