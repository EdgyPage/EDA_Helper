# Beginner reader: the README's note that counts can differ on newer library versions

The beginner reader's report on commit 08ee0bc (branch build/readme-counts), the sentence added
to docs/main-readme.md's Step 7 of 9 bullet. Advisory; the user decides what changes.

## Answers

1. **Seeing 29 instead of 28, would a reader understand nothing is wrong?** Mostly, after a
   reread. Step 3 already said newer libraries are fine, and the sentence ties newer versions to a
   Proposal more or fewer. But it never says "this is expected, not an error", nor whether later
   steps (the Report, the Leads, step 21's random-forest story) can differ too.
2. **Is "a check whose result sits close to its cutoff" clear, and does it say which check?** The
   idea is clear to a Green Belt (a p-value against alpha). Which check is not: the bullet names
   several model checks, one of which (at least 20 terms) cannot move with versions, and the check
   that moved, the screen that proposes Interaction features, is never described in the tutorial.
3. **Where would a reader look in the step 4 output?** Nowhere obvious: step 4 prints only
   `Proposals accepted in bulk: N`, and the README doesn't say which output lists Proposals by kind.

## Stops

1. Lines 689-690, "a check whose result sits close to its cutoff can fall on the other side":
   names no check; the one that moved is undescribed. Stuck.
2. Lines 690-691, "one or two Proposals more or fewer, here and in what the step 4 cell prints":
   no way to find which Proposal is extra; "here" is unclear. A reread, then a guess.
3. Lines 692-693: the caveat sits two lines before the printed `28`, so a reader scanning for the
   printed line finds 28 first. A reread.
4. Lines 688-689, "the library versions `requirements.txt` names": step 3 treats requirements.txt
   as a floor, so "names" needs working out. A moment.
5. Line 690, "fall on the other side": of the cutoff, worked out. A moment.
6. Lines 762-771 and 736 (step 21, the Leads): the same kind of near-cutoff comparison, outside the
   caveat's "here and in what the step 4 cell prints". A reread; a reader whose Report differs has
   nothing to go on.
7. Lines 675-686: the model checks each get a reason; new Predictors and Interaction features get
   none, which is what makes stop 1 stuck. A moment.

## Claims beyond what is shown

- "one or two Proposals more or fewer": one case observed (29); "a Proposal more or fewer" is
  plainer.
- Lines 680-683 and 766: interval comparisons stated as fixed facts, though they are the
  near-cutoff kind the sentence warns about.

## The reader's suggestion

"With newer library versions than `requirements.txt` names, a test that sits near its p-value
cutoff, such as the screen that proposes Interaction features, can come out the other way, so you
may see a ninth Interaction feature for `order_value` and `Proposals accepted in bulk: 29`. That is
expected, not an error. Count each kind in the list the stop prints." Placed next to the printed
`28`, with a word on whether steps 20-21 can differ too.
