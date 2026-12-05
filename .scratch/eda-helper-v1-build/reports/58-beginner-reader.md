# Ticket 58: the beginner reader's report

The `beginner-reader` agent (model `opus`), run on 2026-12-04 over ticket 58's changes to
`docs/guide/binned-partial-correlation.md`, `docs/guide/graph-check.md`,
`docs/guide/total-effect-model.md`, `eda_helper/steps_effects.py`,
`eda_helper/report_effects.py` and `eda_helper/effects_models.py`. It advises only; what was
taken is marked after each point.

## Stops

1. **"within what chance gives at these sizes"** (held-up sentence, guide, Report opening):
   "sizes" reads as sample sizes or effect sizes. Suggested "within what chance alone gives
   with this many Units in each part". *Taken.*
2. **"As a check of the graph, it gave the same result on the Confirmation part"**: same as
   what? It reads as "the check passed", though the earlier estimate may have failed it too.
   Suggested saying which result. *Taken: "the same result as on the Training and Validation
   parts", and a second sentence saying whether its interval here holds 0, as the graph says
   it should. The Report's count of checks says "as on the Training and Validation parts".*
3. **The no-path caption, "a check of that graph, which should stay near 0"**: "which" points
   to the graph, and "near 0" gives no test. *Taken for the grammar ("not an effect but a check
   of that graph: if the graph is right, the estimate should stay near 0"), in the caption,
   the Summary and the dot's tooltip. "Near 0" is kept, as the claim's own wording; for the
   user: the Confirmation sentence now says whether a check's interval holds 0.*
4. **The confirmation caption never says which estimate is subtracted from which.** *Taken:
   "the Confirmation estimate less the earlier one", in the caption, the Report and the guide.*
5. **"made again beside an earlier one"**, and a Report whose every graph came from the search
   would read "Of the 0 estimates…". *Taken: "with an earlier estimate to compare"; with no
   verdict at all the Report says none has one.*
6. **binned-partial-correlation: "a straight line in its normal scores is taken out beside the
   bins"**. Unreadable until Going further's "a straight line with a jump at each bin's edge".
   *Taken: that phrase moved up.*
7. **"a chain of strong links reads apart given its middle"**. *Taken: "the two ends show as
   unrelated once the middle is held steady".*
8. **"about 0.001, the size of chance at 400,000 rows"** disagreed with the entry's own noise
   floor (about 0.003) and named no run. *Taken: "in simulated chains … at 400,000 rows", 0.0006
   to 0.0025, below the noise floor at that many rows (about 0.003).*
9. **total-effect-model, Going further: "runs a little narrow" beside "is lenient"**, two
   directions in one paragraph. *Taken: each says which way it errs ("a few too many read
   'didn't hold up'" and "a few too many read 'held up'").*
10. **"its claim gives its number in its text only, … its Test ledger row"**. *Taken: "its claim
    shows no 'Effect:' line", and the Test ledger glossed.*
11. **"k counts the columns held steady (each bin's yes/no column and each straight line)"**:
    fine once read. *Kept.*

## Sentences that may say more than their numbers

- **"It held up" / "M held up"** only means no difference was found; on a small Confirmation
  part with wide intervals almost anything holds up, and a Green Belt may read "held up" as
  "confirmed". *Partly taken: the Report and the guide now say that holding up means the two
  don't differ measurably, not that the Confirmation part shows the estimate on its own, and
  the existing "can't tell it from 0" sentence stays. The word "held up" is the user's (Q11);
  whether to soften it further (such as "showed no measurable change") is left to the user.*
- **"it gave the same result"** for a check is an equivalence read from a test that didn't
  reject. *Left to the user with the point above; the added interval sentence says where the
  check stands on the Confirmation part itself.*
- **"brings that to about 0.001 … even where the middle reaches the end through a curve"** read
  as general from one simulation. *Taken: now stated as measured in simulated chains and the
  Toolbox's test.*
- **"so a true graph would fail its own check"** gave no row count. *Taken: 400,000 rows.*
- **"An estimate clearly away from 0 suggests the graph is missing a path"**: "clearly" has no
  criterion. *Not changed: the sentence predates this ticket; for the user.*

## The three costliest stops

1. "gave the same result" for a check (stop 2). *Taken.*
2. "0.001, the size of chance at 400,000 rows" (stop 8). *Taken.*
3. "a straight line in its normal scores is taken out beside the bins" (stop 6). *Taken.*
