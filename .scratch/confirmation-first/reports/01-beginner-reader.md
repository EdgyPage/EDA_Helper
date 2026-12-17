<!-- This report read the first rewording, quoted below. The ticket
(`../issues/01-overturn-sentence.md`) says which stops the committed wording answers. -->

# Beginner reader: the overturn warning and its guide bullet

Advisory only. Nothing in the repo was edited.

Read as the brief's beginner: the new sentence from `_overturn_of`
(eda_helper/winner_checks.py:278-291), pictured in place of the old one in the frozen practice
run (`report-sf5fdvnq/model_selection.html`, after the "Each family's best" table, and
`overview.html` line 7 of its text); the order_value leaderboard on that page; the
Confirmation page's table `confirmation-scores-order_value`; the two packet CSVs; and the whole
entry `docs/guide/checking-the-winner.md`. CONTEXT.md was opened twice (counted as stops).

The new sentence, number Target:

> Among the models marked "Checked on Confirmation" on the leaderboard, with the baseline,
> gradient_boosting (with interactions) comes first on the Validation part and
> gradient_boosting (full) on the Confirmation part, by the smallest median error, then the
> smallest 90th-percentile error. A Segment's best model, scored on the Confirmation part too,
> is not ranked here. The winner stays the one chosen on the Validation part.

Verdict in one line: much better than the old sentence. "First" no longer reads as "chosen",
and the rule is now stated. But the set it ranks over is still hard to rebuild from the page,
because the "Checked on Confirmation" label is used for all 16 Confirmation models. And
"comes first on the Confirmation part" puts a 0.07 gap and a 45%/55% resample split in a
warning box.

---

## Answers to the three questions

### 1. Which model the run chose, which models "first" ranks, and by what

- **Chosen model: yes, clear.** "The winner stays the one chosen on the Validation part", with
  the leaderboard's slot 1 marked "winner", tells me gradient_boosting (with interactions).
  The old "first" = "chosen" confusion is gone.
- **By what: yes, mostly clear.** "by the smallest median error, then the smallest
  90th-percentile error" matches the leaderboard caption word for word. The leftover snag is
  S6 below: the graph caption says "never by one mean score", read "by both together".
- **Which models: only with work, and twice I could not do it from the page.**
  On the leaderboard the column "Confirmation" marks five models: (with interactions),
  (full), quantile_median (with interactions), random_forest (full), quantile_median (full).
  The baseline is added by "with the baseline". That gives six models, and the order checks
  out against the Confirmation CSV: (full) 49.78 < (with interactions) 49.86. Three things
  still stopped me:
  - "Among the models marked "Checked on Confirmation"": on the Confirmation page **every one
    of the 16 models** carries the badge "Checked on Confirmation". That includes
    gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57, both
    below (full)'s 49.78. The overview also counts "22 checked on the Confirmation part"
    (16 + 6). So the quoted label doesn't single out the set. Only the three words "on the
    leaderboard" do. A reader who comes from the Confirmation page (or the overview, where
    no table stands beside it) sees (pruned) marked "Checked on Confirmation", beating
    (full), and not ranked. Stuck until I went back to the leaderboard.
  - Why gradient_boosting (full) and quantile_median (full) carry the mark at all. The visible
    caption's rule is "The winner and the best of each other family in the top 10 ... and
    the best plain fit is checked on the Confirmation part too". (full) is not boosted trees'
    best, quantile_median (full) is not quantile regression's best, and the best plain fit
    is slot 1 itself. So by the stated rule neither should be marked. The reason is in
    `steps_explore_interactions._check_plain_alongside`: each kept interaction model is
    checked beside its "(full)" companion. Its sentence ("The Confirmation part also scores
    each kept model with interactions beside its corresponding plain fit.") goes only into
    the artifact caption (in the HTML only inside the `<template id="preview-table:
    leaderboard-order_value">`), not into the visible leaderboard paragraph that
    `_leaderboards_html` builds. So the model the warning names as Confirmation-first is in
    the ranked set for a reason the page doesn't show. This was there before, but it now
    matters more, because the new sentence asks the reader to identify the marked set.
  - The Confirmation table doesn't say which of its 16 rows are leaderboard-marked and which
    are Segment bests. Its caption lists all 16 in one parenthesis as "each leaderboard's
    winner and the best of each other family in its top slots, and the best model of each
    Segment". By that caption's own rule, (full) and quantile_median (full) would have to be
    Segment bests. The first six rows happen to be the ranked six, but nothing says so.

### 2. Claims beyond the numbers

Yes, in one place (Claims section below, C1): "gradient_boosting (full) [comes first] on the
Confirmation part". The gap is 49.78 against 49.86, with intervals 48.37 to 51.40 and 48.34 to
51.36. The packet's `winner-stability-order_value.csv` puts the winner first in **55.25%** of
Confirmation resamples and (full) in 44.75%, so by the resamples the winner still comes first
more often. The sentence is in a `<p class="warning">` and gives no size. A beginner reads it
as "the winner was overturned on fresh data". The numbers show a coin-flip. The guide bullet
("A change in the model that comes first ... fires a warning") also has no size.

### 3. The four terms where they stand

| Term | Clear where it stands? | Cost |
|---|---|---|
| "Checked on Confirmation" | Easy to find on the leaderboard ("Confirmation" column). But the same badge is on all 16 Confirmation claims and in the overview's count of 22, so it doesn't pick out the set alone. | stuck (from Confirmation page / overview), reread (from leaderboard) |
| "the baseline" | Which one? The leaderboard has baseline (full) and baseline (pruned) (slots 25, 26, identical) and marks neither. The Confirmation table has only baseline (full). The guide calls it "the plain fit", but the leaderboard uses "plain fit" for something else. "with the baseline" can also read as "compared with the baseline" (skill against the baseline). | reread |
| "a Segment's best model" | The meaning is guessable. But in `best-models-order_value.csv` gradient_boosting (full), gradient_boosting (with interactions) and baseline (full) are themselves Segment bests (e.g. "site = east" -> gradient_boosting (full)). So "A Segment's best model ... is not ranked here" reads as if the two groups don't overlap, yet the sentence ranks one. Meant: a Segment's best that the leaderboard didn't mark. | moment on the page, stuck if one opens best-models |
| "Validation/Confirmation part" | Clear. The overview's opening ("The last step opened the Confirmation part to score the models chosen on the Validation part") and the leaderboard's "n = 9,726 Validation rows" carry it. | none |

---

## Every stop

**S1.** model_selection.html, leaderboard caption: "The top 4 are within each other's
intervals; the Validation part can't rank them." Two lines later the new sentence says
"gradient_boosting (with interactions) comes first on the Validation part".
Expected: one story. Confused: can Validation rank them or not? It resolves once you see that
"first" means the point order among six models, not among the top 4, but nothing says so.
**Reread.**

**S2.** New sentence: 'Among the models marked "Checked on Confirmation" on the leaderboard'.
Confirmation page claims list: "Checked on Confirmation On the Confirmation part,
gradient_boosting (pruned) predicts order_value with median error 49.17 ...". Overview:
"22 checked on the Confirmation part, the chosen models' scores".
Expected: the quoted label names a small set. Confused: on the Confirmation page and in the
overview it names all 16 (22). (pruned) carries it, misses less than (full), and isn't
ranked. **Stuck**, until I went back to the leaderboard's column and read "on the
leaderboard" as the whole qualifier.

**S3.** Leaderboard row "4 gradient_boosting (full) ... tied with the winner Checked on
Confirmation plain fit", against the caption "The winner and the best of each other family
in the top 10 ... the best plain fit is checked on the Confirmation part too".
Expected: the caption's rule explains every mark. Confused: it explains neither
gradient_boosting (full) nor quantile_median (full). The real rule
(steps_explore_interactions.py:365-372, "Check every surviving augmented fit beside its plain
full fit") reaches only the artifact caption in the preview template, not the visible
paragraph (report_explore_leaderboards.py:159-163). **Stuck** (could not answer from the
Report; found it in source).

**S4.** New sentence: "with the baseline,". Leaderboard: "25 baseline (full) baseline ...
plain fit" (no Confirmation mark), and slot 26 baseline (pruned).
Expected: the baseline is one of the marked models. Confused: it isn't marked, there are two,
and "with" could mean "compared with". Settled by the Confirmation graph caption "the dashed
line is the baseline's (baseline (full))". **Reread.**

**S5.** docs/guide/checking-the-winner.md:19-20: "It maps the models picked from the Validation
leaderboards and includes the plain fit, a baseline with no Predictors." Then line 67: "The
plain fit deliberately uses one prediction for a number Target". Leaderboard "fit" column:
"plain fit" on gradient_boosting (with interactions), and "the best plain fit is checked on
the Confirmation part too". Companion rule: "beside its corresponding plain fit" = (full).
Expected: one meaning. Confused: "plain fit" is the baseline in the guide, not-searched in
the leaderboard column, and the "(full)" companion in the hidden caption. I opened CONTEXT.md
for "Leaderboard" ("In the guided search, the plain fit is checked too"), which confirmed the
leaderboard's meaning, not the guide's. **Stuck** (CONTEXT stop #1). This was there before
the change, but it's in the entry the new bullet sits in, and it feeds the "with the
baseline" question.

**S6.** New sentence: "by the smallest median error, then the smallest 90th-percentile
error", against the graph caption on the same page: "Each model is read by both together,
never by one mean score."
Expected: one rule. Confused: "then" sounds like a tie-break order (median decides). "Both
together" sounds like neither decides alone. The guide (line 42-43, "with smaller
90th-percentile error breaking ties") settles it as a tie-break. **Reread.**

**S7.** New sentence: "the smallest median error". Guide line 42: "smaller median absolute
error ranks first". Graph and table headings: "Median miss".
Expected: one name. Confused, briefly: at Green Belt level, "median error" could be signed
(the table also has a "bias" column). **Moment.**

**S8.** New sentence: "A Segment's best model, scored on the Confirmation part too, is not
ranked here."
Expected: a group apart from the marked models. Confused: best-models-order_value.csv lists
gradient_boosting (full) ("site = east", "site = harbour and 4 ≤ items ≤ 11", ...), (with
interactions) and baseline (full) ("site = harbour and order_date in 2024-07") as Segment
bests. So the sentence ranks Segment bests while saying it doesn't. Meant: "a model scored
there only as a Segment's best". (That is the caller's own wording in the brief, and it is
the clearer one.) Opened CONTEXT.md for "Segment" (CONTEXT stop #2). **Moment** on the page,
**stuck** for anyone who checks the packet.

**S9.** Overview (overview.html, the warning paragraph right after "Of its 641 claims ...").
The sentence stands there without its Target's name and with no table beside it. "on the
leaderboard": which one? There are two Targets, and late's Confirmation set also has a
"gradient_boosting (full)". I could only infer order_value from "(with interactions)".
`_winner_warnings_html` adds no Target. This was there before, but "on the leaderboard" now
asks the reader to look at one. **Reread.**

**S10.** Confirmation table caption: "The models checked from the Validation part
(gradient_boosting (with interactions), ... quantile_median (pruned)): each leaderboard's
winner and the best of each other family in its top slots, and the best model of each
Segment".
Expected: a way to tell the two kinds apart. Confused: one list, no column, no order stated.
I had to diff the list against the leaderboard's marks myself. **Reread** (several minutes).

**S11.** Guide bullet (new), line 60: "It ranks by the leaderboard's rule, or the smallest log
loss across all classes,". The "or" doesn't say when. You have to carry "For a Target with
several classes" over from line 46-47. **Moment.**

**S12.** Guide bullet (new), line 61: "among the mapped models alone."
Expected: the Report's words. Confused: the Report says 'marked "Checked on Confirmation" on
the leaderboard, with the baseline', and the guide says "mapped". "Maps" (line 18) reads to me
as "draws on the graphs". I had to work out that mapped = picked from the leaderboards + the
baseline = the Report's set. Same set, two names, on the two pages a reader moves between.
**Reread.**

**S13.** Guide bullet (new), line 61-62: "A Segment's best model is scored on the Confirmation
part too, and may miss by less, but is not ranked here." Clear and honest. The only snag is
the same overlap as S8. **Moment.**

**S14.** (Not shown in this run; read from the code and test.) For several classes the
sentence says 'on a class's leaderboard'. That reads as one particular class, but it means
"on any class's leaderboard". **Moment.**

---

## Claims beyond the numbers (quoted)

**C1.** Report, new sentence: "gradient_boosting (with interactions) comes first on the
Validation part and gradient_boosting (full) on the Confirmation part". In a warning, with no
size. Confirmation medians: 49.78 (48.37 to 51.40) against 49.86 (48.34 to 51.36), a 0.07
gap inside both intervals. The 90th-percentile figures are 185.5 against 186.2, also
overlapping. Resamples on Confirmation: winner first 55.25%, (full) 44.75%
(packet/table/winner-stability-order_value.csv). So by the resamples the winner is still
first more often, and the warning reports an overturn the numbers don't establish. The
sentence could carry the size: the two medians, or the resample shares that the same guide
entry already computes.

**C2.** Report, same sentence, Validation half: "comes first on the Validation part". This
stands two lines below the leaderboard's "The top 4 are within each other's intervals; the
Validation part can't rank them." A "first" with no interval, next to a sentence saying
there is no first. (Among the six it ranks, the resamples do give the winner 86.2% on
Validation, so this half is better supported than C1, but the page doesn't say so.)

**C3.** Guide, line 59: "A change in the model that comes first between Validation and
Confirmation fires a warning." It doesn't say that the change can sit wholly inside the
intervals, as it does here. The bullet before it has a threshold (`winner_min_first_share`).
This one has none, so any point-order swap fires.

**C4.** Report, Confirmation page, every Segment-best claim (pre-existing): e.g. "Checked on
Confirmation On the Confirmation part, gradient_boosting (pruned) predicts order_value with
median error 49.17 ...". The badge reads as "verified". CONTEXT.md and the leaderboard tie it
to the leaderboard's picks, but here it is on models the leaderboard never picked. The
page's own exploratory line ("Each chosen model's score on the Confirmation part is
exploratory...") partly covers this.

Nothing in the new guide text claims a cause or certainty. "may miss by less" is properly
hedged. "The winner stays the one chosen on Validation" is a rule, not a claim of
superiority.

---

## The three costliest stops

1. **S2 + S3 together: which models carry the mark "Checked on Confirmation".** The new
   sentence defines its set by that label. The label is on all 16 Confirmation models. And
   the visible leaderboard caption doesn't explain why gradient_boosting (full), the
   Confirmation-first model, carries it. Stuck twice; the second needed the source.
2. **S5: "plain fit" means three things.** In the guide it is the baseline. In the leaderboard
   column it means not searched. In the hidden companion caption it means the "(full)"
   companion. This feeds straight into "with the baseline" and into why (full) is checked.
   Stuck; needed CONTEXT.md.
3. **C1 / S1: "comes first" with no size, in a warning.** The gap is 0.07 on 49.8, with
   55/45 resample shares in the winner's favour. Next to "the Validation part can't rank
   them", the reader can't tell whether anything happened at all.

## Suggestions (the user decides)

- Name the set by what's on the leaderboard and drop the borrowed badge: e.g. "Among the
  leaderboard's models scored on the Confirmation part (the five marked there, plus baseline
  (full))". Or list the names, since there are at most a handful.
- Say "a model scored there only as a Segment's best" (the brief's own phrasing). That removes
  the overlap in S8 and names gradient_boosting (pruned) as the kind of model meant.
- Give the size: the two medians with intervals, or "first in 45% of resamples against the
  winner's 55%". Then a reader can judge whether the swap matters.
- Move the companion sentence ("The Confirmation part also scores each kept model with
  interactions beside its corresponding plain fit") into the visible leaderboard paragraph.
  Otherwise the reader can't account for the (full) marks.
- In the overview, prefix the warning with its Target ("order_value: ...").
- Guide: replace "mapped models" with the Report's wording. Say "for several classes" at the
  "or". Fix line 19-20's "the plain fit, a baseline with no Predictors" so it doesn't clash
  with the leaderboard's "plain fit".
