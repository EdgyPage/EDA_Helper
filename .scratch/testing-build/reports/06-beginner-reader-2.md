Beginner reader's second report on ticket 06's user-facing change: `docs/main-readme.md` after
the finish phase, and the Report's line beside a Proposal its step no longer made. The reader
could not write files, so the coordinator passed its stops on in brief and the builder saved
them here as given. The brief listed stops A to E and G; F and H were not in it.

File: docs/main-readme.md

## Stops

- **A. Lines 522-524.** "as step 19 shows" points forward to a step the reader hasn't reached.
  "one of them" and "its step 6" leave it unclear that `distance_km_log` is the log of
  `distance_km`, made by prepare's step 6. Nothing says why `late` is offered one distance
  column by hand; if it is to show something, say so plainly.
- **B. Lines 528-529.** Say what Welch's ANOVA tests: whether the levels' means differ at
  all. The Report shows the direction by its largest gap, here High's mean above Low's, by how
  much. One pair's gap reads as if the ordered three-level claim were upheld; say Medium's
  place isn't tested by it.
- **C. Lines 668-670.** Logit is a straight line on the log-odds of being late, as the
  Statistics guide's Logit entry says; a few words would do.
- **D. Line 673.** "at least 20 terms": say what a term is, each category level its own term.
- **E. Lines 752-756.** Say why the random forest's reason went on the later run (which
  check, and its numbers), where to read the later run's numbers, and what the analyst may do:
  keep it, or revisit the Decision, naming the real call. "it" is ambiguous. Don't vouch for
  the model.
- **G. Lines 730-731.** "no Segment is missed by more than overall by every model": word it as
  line 718 does, "no Segment where every model misses by more than it does overall".

## The Report's sentence

The line beside a kept Proposal used "pass", not a glossary word, and an ownerless "its". It
should say what happened and what the reader can do, without vouching for the model.

## Added by the maintainer: stops F and H of the same reading

- **F. `eda_helper/report.py`, `NO_LONGER_MADE`** (a reread): "pass" is no glossary word, "its
  step" is ambiguous, and "its Decision stands" reads as vouching for the model. Answered in
  22abe74: the line now says the step that made the Proposal ran again and no longer made it,
  and how to change the Decision (`run.decide(...)`).
- **H. `CHANGES.md`, "Decided Proposals stay"** (no stop): it left open what happens to a
  Proposal whose Decision is stale. Answered in 22abe74: still dropped, since no step would ask it
  again.
