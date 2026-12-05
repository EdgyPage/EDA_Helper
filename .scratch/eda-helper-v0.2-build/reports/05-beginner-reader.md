# Beginner reader: build ticket 05

Run on the uncommitted change against `8c3b198` (`git diff 8c3b198 -- eda_helper`), on the
newest Opus, over a sample of the sentences whose numbers the ticket moves to
`text.number_text`: explore's test sentences, disagreements, assumption evidence and
Brown-Forsythe notes, the model checks' reasons, the shallow tree's node shares, prepare's
power-transform reasons, and the control charts' notes, each given before and after from the
example's Reports. It read `number_text`'s docstring and ran no Workflow. Its report, then
what was done in answer.

## Stops

1. **`suite_transforms.py`, "your Decision may use λ ... itself"**. **Stuck:** the sentence
   invites copying the number into code, and a negative estimate is now written with a true
   minus ("λ −0.6921"), which Python refuses ("invalid character '−'") and a reader can't tell
   from a hyphen.
2. **`suite_transforms._power_text`, `(x^λ - 1) / λ`**. **A reread:** for a negative standard
   λ (−0.5, −2) one formula mixes two minus signs, "(x^−0.5 - 1) / −0.5"; it looks like code
   but won't paste as code.
3. **The model check, "skill against the baseline is 0.3 (95% interval 0.2918 to 0.3078)"**.
   **A reread:** `number_text` drops trailing zeros, so "0.3" and "0.277" look less precise
   than the numbers beside them; the bend check's "0.0993 (... 0.08603 to 0.1126)" too.
4. **p-values, "p = 0.0005156", "p = 2.951e−190"**. **A moment** each: four figures on a
   p-value is false precision; "0.00052" read faster. E-notation isn't new, its digits are.
   Worst in the disagreement sentence, two side by side.
5. **The shallow tree, "no (78.94%)"**. **A moment:** two decimals on a node's share is noise.
6. **Skews, "skew 0.8413", "skew is 1.955 ... −0.1021"**. **A moment:** skew is read against
   ±1, so four figures add reading with no meaning.
7. **Q–Q correlations, "0.9245 ... to 0.9996"**. Fine here, but `.4g` writes 0.99996 as "1",
   which reads as a perfectly straight line, where `.3f` wrote "1.000". A risk, not seen.
8. **Robust regression, "2.347 of OLS's standard errors apart"** (was one decimal). A moment.

## Easier than before

"the smallest expected count is 1,528" (was "1.5e+03"); "λ 0 straightens" (was "λ 0.00");
"Yeo–Johnson λ −0.6921" in prose; "The mean count per subgroup is 2.333, under 5"; counts and
constants in refusals and notes now look the same everywhere.

## Claims beyond the numbers

None: the ticket changes no wording, and more figures add no claim.

## The three costliest stops

1. The true minus in "your Decision may use λ −..." (stop 1).
2. The mixed minus signs in the Box–Cox formula text (stop 2).
3. Four-figure p-values, two side by side in the disagreement sentence (stop 4); close behind,
   "0.3" beside "0.2918" (stop 3).

## What changed in answer

Nothing in this ticket: the reader only advises, and every stop is how `text.number_text`
writes a number, which is ticket 01's and every one-way ticket's alike, so a change belongs
there, once, rather than in five suite modules. Left for the user, in the ticket's Answer:
whether a number a sentence invites the reader to type (the λ of "your Decision may use λ") or
a formula should be written with a hyphen-minus, and whether p-values, skews and shares want
fewer figures than `number_text`'s four.
