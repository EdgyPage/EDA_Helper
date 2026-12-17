# Beginner reader, round 2: item 2, and the final wording of items 1, 3, 4 and 5

Read `git diff 84db265` with the review's fixes, the five Statistics guide entries, the
CHANGES.md bullets and the code behind each sentence, as a Green Belt analyst. Ran
`effect_sizes` and `associations.correlation_ratio` on 60 groups of 12 rows drawn from one
normal (true share 0). Advisory.

## Verdict

The new name and key line say what the number is, and the guide explains the centring plainly
enough to trust. Two things needed work: CHANGES.md misstated what moved in Explore, and the
guide's worked example stopped before the number a reader needs. Items 1, 3 and 5 cost a
moment each; item 4 a reread.

## Stops, and what changed for each

Item 2:

1. CHANGES.md, "so Explore's effect sizes for many small groups move too": only the
   intervals moved, not the estimates; the bullet never said where an old value lands; and
   code filtering on the old measure name matches nothing now. Changed: split into two
   bullets. One gives supplier's 0.087 falling to about 0.02 and says the name changed. The
   other says the share measures' estimates are unchanged and only their bootstrap intervals
   move.
2. CHANGES.md, "its interval above its own estimate" dangled. Changed to "and its interval
   sat above its own estimate".
3. `bootstrap-interval.md`, "the centred one holds 0.062" gave no ends, and eta squared's
   centred interval (0.026 to 0.104 on the example) still leaves out the true 0 (the costliest
   stop). Changed: the ends are given, and a line says centring takes out only the bias the
   resampling adds, not eta squared's own, with omega squared's 0 and its interval of 0 to
   0.046 beside it.
4. `correlation_ratio`'s docstring, "as Cramér's V takes out Bergsma's correction", read as
   removing it. Changed to "as Bergsma's correction corrects Cramér's V".
5. `correlation-ratio.md`, an eta of 0 can look like a failure. Changed: "an eta of 0 means
   the levels' means differ no more than chance alone would make them".
6. The key line read as a share. Changed to "the square root of the share of a number's
   spread that goes with ...".

Items 1, 3, 4 and 5:

- Item 1, "the model that used the most" lacked its noun, and "a value it reads" is in-house.
  Changed to "(by the model that used the most rows: missing late or another of its
  columns)".
- Item 3, "The flag reads the VIF column" can read as "the flag says", and "serious" didn't
  say what it sets off. Changed to 'The flag column comes from the VIF column: "over 5" is
  worth a look, and "10 or more" is serious, where pruning starts.' (Describe and Explore
  both prune at 10.)
- Item 4, the note's 0.194 had to be matched to the overview's 19.4% by hand. Changed: for a
  yes/no column the note gives each mean with its share, "0.1743 (17.4% yes)". Kept "points"
  and "subgroup", not "weeks": the same note serves periods' charts, whose subgroups are not
  always weeks.
- Item 5 reads cleanly. "On the selected rows" is outside this ticket.

## Claims more than its numbers

- `bootstrap-interval.md`'s source line said the percentile interval "works well when the
  resamples are centred on the sample's estimate", which the source does not say. Checked
  against Wikipedia's "Bias, asymmetry, and confidence intervals" section: it says a bias in
  the resamples carries into the interval, and that the percentile interval suits a symmetric
  bootstrap distribution, especially for a median-unbiased estimate. Changed to say that.
- Nothing claims a cause, or a "significant" with no size.
