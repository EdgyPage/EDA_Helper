Before the findings, a mismatch. The relayed user request asks for an explanation of "the slowdown fix", where interaction effects kept running past the first interaction model fit. The workflow gave me something else: a beginner-reader pass over build ticket 08 (text features). This report covers only ticket 08. I read nothing about interaction effects or that slowdown, so the user's question still needs answering somewhere else.

Scope: `git diff 8eee406` in its worktree. The diff changes these files a user sees: `eda_helper/text_features.py` (its docstrings, one refusal and one warning) and the two new guide entries `docs/guide/bag-of-words.md` and `docs/guide/top-terms.md`. No Workflow or Report wording changed, and nothing in a run calls `text_features` yet. `steps_explore._propose_text_features` still proposes only length and prefix, so I had no Report to read. Paths are relative to the worktree.

## Stops

1. **docs/guide/top-terms.md:132-133.** "The odds of a term are the share of rows holding it over the share that don't". Then line 159-160: "n all the level's word counts ... log((y + a) / (n + a0 - y - a))".
   - I expected the formula to be the odds the plain sentence describes: rows holding the word over rows not holding it.
   - Instead the denominator is the level's count of *all other words held*, and the code matches that: `level_total = found.sum(axis=1)` is summed over terms, not rows.
   - So the plain-language odds and the formula measure different things, and "frostbite ... a north row's odds of holding it are about 8 times" (line 138) rests on the plain reading.
   - Cost: stuck. I had to read `_term_log_odds_of` to settle it, and I still can't say which reading the user is meant to take.

2. **top-terms.md:111.** "checked once on Confirmation, the way describe's pairs are."
   - What are "describe's pairs"? Is it a step, a function or a Report section? Nothing nearby says.
   - Cost: stuck. I couldn't place it.

3. **top-terms.md:127-128 and 139, 149-151.** These lines say a few words "reach a list by chance. That is why each one is checked on Confirmation". Confirmation gives one number with no interval ("On Confirmation its log-odds ratio is 2.0, which repeats the Training finding"), and only "near 0, or with the opposite sign" counts as failing.
   - I expected a rule: how near is "near", and is the Confirmation figure compared with the Training interval?
   - Cost: a reread, then guessing.

4. **bag-of-words.md:41-43, top-terms.md:120-124, text_features.py docstrings.** There are two floors. The bag keeps "at least 50 Training rows of at least 20 Units"; TF-IDF and top terms use "20 rows of 5 Units". Top-terms line 121 says "shown only when at least 5 Units hold it", and line 123 then adds the 20 rows.
   - I first took 50/20 and 20/5 for the same rule stated twice.
   - Cost: a reread. Why the bag of words needs the stricter floor is never said.

5. **"Unit" in top-terms.md:120 ("Many rows from one Unit can push a word up a list").**
   - Looking it up was a CONTEXT.md stop. It defines Unit as "One thing followed through the Nodes of a Causal graph", which is far from complaint text.
   - I wondered whether a run without a Causal graph has Units at all, and what is used if it doesn't.
   - Cost: a reread plus the lookup.

6. **bag-of-words.md:18-19.** "Those weights are then summed into 20 components".
   - I expected "combined" or "weighted". "Summed" made me think of plain totals.
   - The code also caps the components at `min(20, terms - 1)`, and the guide doesn't mention this.
   - Cost: a moment.

7. **bag-of-words.md:82-83.** "works like principal components on a table too wide and sparse to centre".
   - I know PCA by name only. What "centre" means here, and why it matters, is past Green Belt.
   - Cost: a moment. I skipped it.

8. **top-terms.md:156-160 (Going further).** It names "a prior count" and "a0 the prior's total" but never gives their values. Only the code shows a0 = all the counts.
   - Cost: a moment, but only because I let it go.

9. **text_features.py `fit_bag_of_words` docstring.** "a stated sample ... lower-cased Unicode words". The same goes for `_known_sample_of`.
   - "Stated sample" isn't explained anywhere in the public docstrings. I guessed it means a seeded random sample, which the guide says at line 28.
   - Cost: a moment.

10. **text_features.py `bag_of_words_memory_warning`.** "about {..} MB ... over the 600 MB allowed".
    - The code divides by 2**20, so the figure is really MiB.
    - Cost: a moment. It's a small difference, but the number won't match a byte count I work out myself.

11. **top-terms.md:95 "Level: Beyond", bag-of-words.md:3 "Level: Black Belt".**
    - "Level" clashes with "each level of a Grouping column" (line 103) in the same entry. Twice I read "level" as the guide's difficulty tier.
    - Cost: a moment.

12. **bag-of-words.md:23-26 and 51-56.** Three claims describe what runs:
    - "Every free-text Predictor gets three columns by default"
    - "The leakage audit ... names the terms behind it"
    - "The Run plan warns when they would pass their memory allowance"

    I looked for where these happen. Nothing in `eda_helper/` calls `text_features` yet, so today all three describe behaviour that doesn't exist (the ticket defers the wiring).
    - Cost: stuck. I was searching for something that isn't there.

## Sentences that claim more than their numbers show

- **text_features.py module docstring:** "so nothing returned here names a person or repeats a raw text value." The floor only stops rare words. A person's name held by 20 rows across 5 Units (an agent's or a site manager's name) passes and is returned as a term.
- **top-terms.md:123:** "It assumes a word shown names no one." The same problem: the floor makes it less likely but doesn't check it.
- **bag-of-words.md:35-36:** "so an order number or a customer's email is never a term". Masking replaces digits only. An order code made of letters, or the letters around digits (an "AB" left from "AB123"), can still be a term.
- **top-terms.md:139:** "On Confirmation its log-odds ratio is 2.0, which repeats the Training finding." This is one point estimate with no interval, so "repeats" says more than the number can.
- **top-terms.md:127-128:** "That is why each one is checked on Confirmation, which played no part in finding it." It implies the check removes the chance findings, but no rule for passing is given.
- **top-terms.md:150-151:** "read that term as chance." This is too certain the other way: a small Confirmation sample for a level can miss a real term.
- **bag-of-words.md:30:** "so a model never learns a word from the rows it is checked on." The vocabulary is fitted on Training only, so this holds for the list of terms. Read as "never", though, it is broader than what the code guarantees.
- **bag-of-words.md:71-72, top-terms.md:145-147:** These are worded well. They say the result is an association or a description, not a cause, and I saw no overreach in them.

## The three costliest stops

1. **Top-terms odds** (top-terms.md:132-138 against 159-160 and `_term_log_odds_of`). The plain definition, the formula and the code don't agree on what "odds of a term" is, so I can't read a log_odds value with confidence.
2. **Guide sentences that describe behaviour no code runs yet** (bag-of-words.md:23-26, 51-56). These are the default three columns, the leakage audit naming terms, and the Run plan's memory warning.
3. **"the way describe's pairs are"** (top-terms.md:111) together with the Confirmation check that has no rule (127-128, 139, 150-151). I couldn't work out what a passing Confirmation looks like.
