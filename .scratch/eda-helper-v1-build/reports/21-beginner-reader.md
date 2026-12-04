# Beginner reader: ticket 21, wording

2026-12-03, `.claude/agents/beginner-reader.md` on Opus, reading `eda_helper/wording.py` and
every filled sentence pinned in `tests/toolbox/test_wording.py`. It advises only; what changed
is in the ticket's Comments.

## Stops, most costly first

1. **Stuck.** The unsupported edge, "partial correlation r = 0.011 (95% CI 0.004 to 0.018)
   … is below the threshold of 0.02". The interval leaves out zero, so a Green Belt would call
   the link detected, yet the heading says "Not supported by the data". Nothing says what the
   threshold is a minimum of, or who set it.
2. **Stuck.** The passing graph, "no link between them beyond the noise floor, once each
   Node's parents are held fixed". "Noise floor" is in neither the glossary nor the sentence,
   with no number; "parents" isn't defined.
3. **Reread.** The found edge, "weakest partial correlation r = 0.05": first read as weak
   evidence. Only the docstring says it is the weakest over the sets tried.
4. **Reread** (the Lead's decided wording). "Lead for" first read as the verb; "misses by
   more" (than where?) worked out from the two numbers; "the gap" never named as the
   difference between the two errors.
5. **A moment.** "not testable with this much history": how much is enough?
6. **A moment.** "the data checks found a problem here": which check, what problem?
7. **A moment.** "seen in both years": by eye, or by a test?
8. **A moment.** "n = 1,500 rows, every row" reads clipped.

Clear on first read: not detected, the unusual point, and the graph conditional.

## Sentences that claim more than their numbers show

- "the data show no link between them beyond the noise floor": a certainty with no size or
  interval, close to the banned "no difference".
- "No column we have explains the gap" and "the data checks are clean": absolutes, in the
  decided Lead wording.
- "Not supported by the data" on an interval that leaves out zero overclaims absence.
- "the data are consistent with any value in that interval" is a little strong: values just
  outside are consistent at a lower confidence. Minor.
