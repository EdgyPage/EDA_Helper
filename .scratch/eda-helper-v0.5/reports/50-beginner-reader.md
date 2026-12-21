Beginner reader on ticket 50 (the shuffle test), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-50, diff against 2f00504.

Scope. What a user sees: the new eda_helper/shuffle_test.py (module and public docstrings, and the `ShuffleTest.sentence` Report sentence), docs/guide/shuffle-test.md (rendered into eda_helper/guide.html), and CONTEXT.md's new "Shuffle test" entry. Nothing calls the module yet, so no Workflow Report changes. That left no Workflow or Report to read in steps 3 and 4. Instead I ran `run(...)` and `.sentence(...)` on a small synthetic Target to see the Report sentence. I edited nothing.

## Stops

1. eda_helper/shuffle_test.py:70-73, `.sentence` printed for a relation that is NOT kept: "A shuffle test shuffled Yield 99 times from seed 41 (p = 0.810, not kept at 0.05): in 95 of 100 runs on data with no relation, this test would not keep it."
   - I expected the clause after the colon to be about this result. It is a fixed statement of the error rate, printed the same whether the relation is kept or not. Next to "not kept", "this test would not keep it" reads as if it explains the verdict, or as if "it" were this relation.
   - Cost: stuck. I only worked it out by comparing the kept and not-kept printouts.

2. docs/guide/shuffle-test.md:28, "each Unit taking another Unit's Target together, from a Unit with as many rows" (also shuffle_test.py:19 and :153).
   - I expected every Unit to be shuffled. What happens to a Unit whose size no other Unit shares? From `_order_drawer` (shuffle_test.py:165-170), such a Unit is a group of one and keeps its own Target. So where all Units differ in size, nothing moves, and p is 1 every time.
   - Neither the guide nor the docstrings say this, and nothing tells the user.
   - Cost: stuck. I had to read the code.

3. docs/guide/shuffle-test.md:52-54 against :66.
   - Line 52 uses "m" for the number of Predictors: "over m Predictors ... the smallest p has to sit below alpha / m, so a screen draws at least m / alpha - 1 copies". The Sources line uses "m" for the number of shuffles: "The (b + 1) / (m + 1) form of the p-value".
   - "Below" also disagrees with the docstring at shuffle_test.py:133, "at or below alpha / size". The guide's own example is exactly at the limit: 999 copies give a floor of 1/1000 = 0.05/50.
   - Cost: a reread.

4. docs/guide/shuffle-test.md:53, "decided together with the Benjamini-Hochberg adjustment". Also shuffle_test.py:23 and :139.
   - I know BH by name only. The entry neither explains it nor links docs/guide/benjamini-hochberg.md. I had to look it up.
   - It was also unclear whether a screen's sentence says "kept" by raw p (`ShuffleTest.kept`) or by the BH-adjusted p (`kept_in_family`). The sentence's "in 95 of 100 runs" is a per-test rate, which a BH decision is not.
   - Cost: stuck.

5. docs/guide/shuffle-test.md:57-60, "the fixed work (a fit's pseudo-inverse, a neighbour table) is computed once and re-read for every copy. Where a measure's null depends only on the shape of a Predictor, as mutual information with equal-count bins depends only on the bin counts..."
   - "Pseudo-inverse", "neighbour table", "a measure's null", "shape" and "mutual information" are all past Green Belt. This paragraph is about the implementation, not about reading a result.
   - Cost: a reread, then skipped.

6. docs/guide/shuffle-test.md:20-21 and :37-38. The guide's example sentence does not match what the code prints.
   - The guide has "Yield's Training rows shuffled 99 times from seed 41 (p = 0.01, kept at 0.05)".
   - The code prints "A shuffle test shuffled Yield's Training rows 99 times from seed 41 (p = 0.010, kept at 0.05): ...". The wording differs, and p is "0.010", not "0.01".
   - Cost: a moment.

7. docs/guide/shuffle-test.md:19-20, "the seed" and "seed 41".
   - Nothing says where the seed comes from, or whether I can set it.
   - Cost: a moment.

8. CONTEXT.md new entry: "whole Units and blocks moving together".
   - CONTEXT.md has "Unit" and "Unit key" but no "block". The guide (lines 28-29) explains it as one-hot columns or "a group of Predictors that move together". I still had to guess what "a group of Predictors that move together" means. The ticket calls it a collinear cluster.
   - Cost: a reread. Counted as a CONTEXT stop.

9. docs/guide/shuffle-test.md:26, "Rows of one Unit (one batch, one customer) are alike".
   - "Alike" is vague. I took it to mean correlated or dependent.
   - Cost: a moment.

10. docs/guide/shuffle-test.md:32, the heading "Its effect size, and how to read it", followed by "The test gives p, not an effect".
    - The heading promises an effect size the section then says doesn't exist.
    - Cost: a moment.

11. docs/guide/shuffle-test.md:6, "Source checked: no". It also shows in guide.html as "Source checked: no.".
    - As a reader I couldn't tell whether to trust the entry less.
    - Cost: a moment.

12. eda_helper/shuffle_test.py:9-14 and :16-17, "A statistic is a gain, larger is better. It is called with a stack of shuffled values, one copy per row of its first axis..." and "a stack's size never changes a copy".
    - This is written for someone building on the module, not for an analyst.
    - No public function (`run`, `p_value`, `NullTable`, `copies_for_family`, `kept_in_family`) has a `>>>` example. I had to write a test call myself to see what `run` returns and what its sentence prints.
    - Cost: a reread, then running it.

## Sentences that claim more than their numbers show

- docs/guide/shuffle-test.md:14: "If the real rows beat nearly every copy, the relation is unlikely to be noise." This reads p as the probability that the relation is noise.
- docs/guide/shuffle-test.md:43-44: "A kept relation is beyond noise on these rows". This is stated as a certainty. A kept relation is one that noise would rarely produce, not one proven to be beyond noise.
- eda_helper/shuffle_test.py:72-73, the Report sentence: "in 95 of 100 runs on data with no relation, this test would not keep it." The test is exact or conservative, so it is "at least 95". The number is stated as exact. Under a BH-decided screen it is not the rate that applies.
- docs/guide/shuffle-test.md:20-21 repeats that quote as "what keeping it means". It is the error rate under no relation, not the meaning of a keep.
- The sentence says "kept at 0.05" with no size beside it. The guide's lines 38-39 do say the size is read elsewhere, but the sentence itself doesn't point there.

## Three costliest stops

1. Stop 1: the Report sentence's fixed "in 95 of 100 runs ... this test would not keep it" printed under a "not kept" verdict (shuffle_test.py:70-73).
2. Stop 2: a Unit with no same-size partner is never shuffled, and nothing says so (guide line 28, shuffle_test.py:165-170). Where no two Units share a size, p is always 1.
3. Stop 4: BH named but not explained or linked, and unclear whether "kept" in a screen means raw p or BH-adjusted p (guide line 53, shuffle_test.py:139).
