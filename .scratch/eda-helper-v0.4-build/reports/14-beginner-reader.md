Beginner-reader report for build ticket 14 (text in prepare and explore). Worktree: the ticket's worktree, diff against bffb8b9.

What I read: the changed docstrings in features.py, leakage.py, steps_explore*.py and report_explore*.py; the catalog entries; the Proposal, warning, leakage and Artifact sentences; docs/guide/bag-of-words.md and docs/guide/top-terms.md. To see a real Report I ran tests/toolbox/test_report_explore_features.py with --basetemp in my scratchpad and read its explore Report and its prepare Types form. The run made these files:
- `<scratchpad>/b414run/popen-gw0/text0/study/run-explore-text-1/report.html`
- `<scratchpad>/b414run/popen-gw0/text0/report.txt` (the same Report as plain text)

I edited nothing in the repo.

## Stops

1. Report, Models part, the bag-of-words Proposal: "terms = ["box", "arrived"] ... 2 words of comment are each held by at least 50 Training rows of 20 Units, ... less each word that nearly always comes with those before it." (built in eda_helper/steps_explore_features.py, `_propose_bag_of_words`, the `evidence` string)
   - What I expected: the bag to keep the word that matters. The Text part just below ranks "damaged", "parcel" and "wet" top for late = yes. Instead the bag keeps "box" (a not-late word) and "arrived" (in both groups), and drops "damaged".
   - What confused me: "those before it" doesn't say what order the words are in (it is by row count), and I can't tell which words were dropped or which kept word stands for each. I had to work out that "damaged" equals all rows minus "box" in this data. Nothing in the Report or the guide says that dropping a word is harmless because the kept columns rebuild it. The Model card then lists comment_term_box and comment_term_arrived as the text's Predictors, which looks like the Toolbox missed the signal.
   - How long: stuck.

2. Report, Text table, "True damaged 0.8408 0.684 0.9977", read with docs/guide/top-terms.md lines 40-43: "The odds of a term are the share of rows holding it over the share that don't ... each step of 0.7 doubles the odds."
   - What I expected: by the guide's reading, a late row's odds of saying "damaged" are about 2.3 times a not-late row's.
   - What confused me: the synthetic data has "damaged" on 70% of late rows and 5% of the others. The plain row log-odds ratio there is 3.8, odds about 46 times. The guide's "Going further" (lines 66-70) uses n = "all the level's word counts" and a prior, not rows. So the number in the table is not the row odds ratio the guide tells me to read it as, and it understates the effect by far.
   - How long: stuck.

3. docs/guide/top-terms.md lines 18-19, "The terms are found on Training and checked once on Confirmation", and lines 35-36, "That is why each one is checked on Confirmation".
   - What I expected: a Confirmation column in the Report's top-terms table.
   - What confused me: explore drops `confirmation_log_odds` (steps_explore_features.py `_add_top_terms`), and the table and its caption say nothing about Confirmation. The guide's only answer to "a few reach a list by chance" is missing here, so I didn't know whether these terms are confirmed.
   - How long: a reread, then stuck.

4. Report, Text table column "group" with values "False" and "True".
   - What I expected: the Target's own levels, "no" and "yes", as the confusion matrix in the same Report shows them. The guide calls them "levels".
   - How long: a moment.

5. Report, Text caption: "the log-odds ratio with its interval, at most 15 a level."
   - What I expected: the interval's level, since every other table in the Report says "95.0% interval". The columns are only "lower" and "upper".
   - How long: a moment.

6. Report warning: "The empty or missing of comment never vary on the Training part, so they tell a model nothing and were left out." (steps_explore_features.py, `_add_free_text_features`)
   - What confused me: "the empty or missing of comment" doesn't parse. It is plural "they" for one part, and nothing names the column (comment_empty_or_missing).
   - How long: a reread.

7. Report warning: "The characters and words of comment were left out, since its accepted bag of words nearly makes them."
   - What confused me: "nearly makes them" means nothing to me. I had to read `distinct_columns_of` to learn it means a VIF of 10 or more against the kept terms. Why would a count of characters be "made" from two 0/1 word columns? In this data it is, because the texts are templates, but the sentence doesn't say how close "nearly" is or what it costs to drop them.
   - How long: a reread, then a lookup in the code.

8. docs/guide/bag-of-words.md line 24: "Every free-text Predictor gets three columns by default: its characters, its words, and whether it is empty or missing."
   - What confused me: the Report I just read gave comment none of the three (stops 6 and 7). Lines 42-45 describe how terms are kept and never mention the near-duplicate pruning that the Proposal mentions. (The ticket already notes this line as left for the guide's owner.)
   - How long: a reread.

9. prepare's Types form, "will get" column: "TF-IDF (when named)". Also docs/guide/bag-of-words.md lines 26-27: "TF-IDF runs only when named in the Run file."
   - What I expected: which Run file key to set. Neither says. I found `columns.features.tfidf` only by grepping eda_helper/dashboard.py line 276. "pairs of words ... only when named in the Run file" (line 40) has the same gap.
   - How long: a lookup.

10. prepare's Data packet, table/types-form.csv, row comment: the "examples" cell holds "the box arrived fi...". These are raw text values in a Data packet.
    - What confused me: docs/guide/top-terms.md line 33 says "no text value itself appears in a Report", and the ticket promises the same for explore. I couldn't tell whether prepare is meant to be the exception. (The ticket already records this as the user's decision.)
    - How long: a moment.

11. Leakage finding sentence (leakage.py `_too_good_finding_of`): "The words of {column} most tied to {target} on the Training part: ...". Also leakage.py's module docstring: "names the terms most correlated with the Target on Training, each past the bag's floor".
    - What confused me: "most tied" means the largest absolute correlation. A word tied negatively, held mostly by rows without the outcome, is listed the same way. Nothing tells me the direction of each word.
    - How long: a moment.

12. features.py `distinct_columns_of` docstring: "a variance inflation factor under pruning's 10". Also `term_cross_products_of`: "D'D, for D the design".
    - What confused me: "pruning's 10" points to a constant I can't see from there. D'D notation is past Green Belt. These are internal helpers, though, so a user may never meet them.
    - How long: a moment each.

13. Report, Lineage of comment_term_box: "Read from its text as free text; a value that doesn't read as one is missing."
    - What confused me: how can a value fail to read as free text? This comes from the type Proposal's shared wording, not from this ticket.
    - How long: a moment.

## Sentences that claim more than their numbers show

- Artifact title, steps_explore_features.py `_add_top_terms`: "The words of {name} that set the levels of {target} apart". In the Report: "The words of comment that set the levels of late apart". It is found on Training only, is never checked on Confirmation, and has no multiple-comparison control. Its own guide says words reach such lists by chance. Words like "box", "door" and "handed" for late = no at log-odds about 0.2 are asserted to "set apart" the levels.
- docs/guide/top-terms.md lines 18-19, "The terms are found on Training and checked once on Confirmation", and lines 35-36, "That is why each one is checked on Confirmation, which played no part in finding it." In explore no Confirmation check is made, so the guide promises a check the Report doesn't run.
- docs/guide/top-terms.md lines 40-43: "The odds of a term are the share of rows holding it over the share that don't ... each step of 0.7 doubles the odds." Read this way, the table's numbers report effect sizes they don't hold (0.84 read as 2.3 times, against 46 times by row shares). The statistic is a shrunken word-count log-odds, not a row odds ratio.
- docs/guide/bag-of-words.md line 24: "Every free-text Predictor gets three columns by default". This is not true after this ticket.
- docs/guide/bag-of-words.md lines 54-55: "The leakage audit flags a Predictor that predicts too well, and names the terms behind it." The finding names the terms most correlated with the Target. They are not shown to be the terms behind the fit; "behind" reads as a cause.

## The three costliest stops

1. Stop 1: the bag-of-words Proposal keeps "box" and "arrived" and silently drops "damaged". Its "less each word that nearly always comes with those before it" doesn't say the order, which words went, or why dropping them is harmless. The Model card then shows the text read through two words that look meaningless.
2. Stop 2: the top-terms log-odds (0.84 for "damaged") read by the guide's own "share of rows ... 0.7 doubles the odds" rule badly understate the effect. The guide's reading and its formula describe different quantities.
3. Stop 3, with the first over-claim: the top-terms guide promises a Confirmation check that explore's Text part doesn't make, while the Artifact title states that the words "set the levels apart".
