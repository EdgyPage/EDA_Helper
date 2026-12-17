# Design variants for each view, and their trade-offs

Type: prototype
Status: resolved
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

- **Hand-written sentences are marked** ([D34](../decisions.md#d34---the-prototypes-hand-written-sentences-are-an-inventory)).
  Any sentence the Toolbox doesn't write today (a Headline, a Principal finding, an aside, a
  card's one line) carries `data-written="<key>"`. The build script also writes
  `variants/r<N>/written.json`, with one entry per key:
  - `text`: the sentence as shown;
  - `states`: what it claims, in one of these words: estimate, comparison, direction, held,
    did not hold, tie, count, rank, caution, pointer (where to look);
  - `rests_on`: the Citation ids or packet files its numbers come from, and each number with
    its interval, if it has one;
  - `strength`: the verb or qualifier the interval allows, such as "lower", "may be lower" or
    "no clear difference" (D30);
  - `views` and `variants`: where it shows.
  A sentence used in several variants keeps one key. A test in the script refuses a marked
  sentence with no entry, and a number in the text that its `rests_on` doesn't hold. Each
  `v<N>.md` counts the marked sentences per variant and view, so 06 sees how much text each
  design needs that the Toolbox can't write yet.

## Saved as it goes

Each round's pages stay in their folder, never overwritten, with a row each in the log's
Prototype pages table (`honed`, `rejected` with why, or `chosen for 06`). Each design decision
a round makes gets a `D..` entry.

## Outputs

- The pages, each round's comments marked on them.
- `reports/v<N>.md` per round, and `v-tradeoffs.md`: per view, the variants' trade-offs side
  by side.
- `variants/r<N>/written.json`, the inventory of hand-written sentences (D34).
- 06's start page, `Prototype/report-readability/index.html`, updated to link the variants
  beside round 2's views.

## Answer

Two rounds, 81 readers each, every persona on every view of every variant. The trade-offs per
view are in [v-tradeoffs.md](../reports/v-tradeoffs.md); each round's are in
[v1.md](../reports/v1.md) and [v2.md](../reports/v2.md). The pick is 06's.

- **Round 1 found no break.** 554 of 558 find and judge tasks were right, and switch tasks 54
  of 54. The variants differ in questions, pages and words read, and in how often a switch
  lost the reader's place: `b` 54, `c` 36 and `a` 16 times of 108.
- **Round 2 reworked `b` and `c` and broke them on purpose** with a stress set (D35). Stand-in
  landings fell to `b` 7 and `c` 5, against `a`'s 16. Stress tasks right: `a` 74, `b` 78, `c`
  79 of 99.
- **The persona gap is bigger than the variant gap.** The analyst got 97 of 99 stress tasks
  right and opened the Data packet 23 times of 27. Ops got 60 and the director 74. They
  break on follow-ups: a number a summary names but doesn't give, held only in the packet,
  which they seldom open (7 of 54). Ops fails safe, with "not found". The director fails by
  working it out, wrongly, on the unusual count.
- **The largest variant gap:** in its own Decide view, `c`'s director missed 1 stress task of
  11, against 4 for `a` and `b`. `c` also leads on follow-ups (16 of 27). Its "Where to look"
  points readers to the detail. `b` needs the most hand-written text (229 keys, against
  `c`'s 212).
- **For 06:** whichever variant is picked needs a route from the summary to the packet. A
  rule's result should be stated with its count and base. Don't rebuild a view around the
  hardest question. `c`'s Effects pointer labels the earlier +55.2 "on rows set aside". The
  fault is effects f3's `where` label in `variants/sentences.py`. `r2` keeps it, since a round
  is never overwritten. Any page 06 builds from `c` needs the label fixed first.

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

- **Code review (2026-12-17), over `e4ee673..08377de`: Standards and Spec, each answered.**
  - Standards:
    - `_pages_of_any`'s `next(...)` with a walrus in a comprehension broke "Simple over
      short". It is now a loop.
    - `_opened_of`'s three-tuple is now an `Opened` record.
    - `_brief_report`'s `groups` dict is renamed `by_name`.
    - The packet match is anchored on the path's `/<variant>/<packet>/` segments.
    - The round-name shape is one pattern, `VARIANT_ROUND`, used by both the check and the
      comments file name.
    - The comments file follows the JSON rule: `indent=1`, `newline="\n"`.
    - `report-reader.md` now says a task the packet doesn't answer either is `not found`.
  - Spec, the write-up's numbers, each checked against the final scorecards and corrected:
    - Round 1 was 554 of 558 find and judge tasks right, not "643 of 648". That number came
      from round 1's write-up; it is corrected in v1, v2, D35, the log and this Answer.
    - Follow-ups were 39 of 81, and the analyst got 25 of 27. The table came from before the
      tolerance fix, and "23" was the count of analysts who opened the packet.
    - On the unusual count, 5 directors said "yes, 208" and 2 gave both bases, not "seven
      said yes".
    - "One shared miss" and "`a`'s one miss" now say which view they mean.
  - Spec, open place-keeping items: the address keeping a section's `#id`, and Back stepping
    through switches. Both were fixed in round 1 for every variant: the view lives in the
    query and is written with `history.replaceState` (`r1/NOTES.md`, "The address").
  - Spec, the git-ignored figures (keys 138/229/212, stand-ins 16/7/5) come from
    `r2/NOTES.md`'s build and browser checks. The scorecard can't hold them, and v2 says
    where each comes from.
