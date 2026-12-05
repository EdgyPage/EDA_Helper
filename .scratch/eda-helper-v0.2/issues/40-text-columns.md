# Text columns

Type: grilling
Status: resolved
Release: 0.4
Blocked by: 27

## Question

What does the Toolbox do with a free-text column? Settle the Types form's text type, the basic features (length, word counts, the top terms by group, a bag of words capped in width), what stays out (no language models; nothing beyond the five libraries), and how text features join the rote feature catalog (27).

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q20 to Q22): the user answered "all as you said", so every recommendation is the decision.

### Q20 - The type and its role

Keep "free text" as the Types form's type. It is never a Target. As a Predictor it is read only
through its rote features (Q21), so explore stops refusing it and the "will get" column lists
them. Text written after the outcome ("refund issued") is caught by 29's leakage audit, like any
too-good Predictor, and the audit names the terms.

### Q21 - The features, and what stays out

**On by default** (cheap and safe): characters, words, and empty-or-missing.

**Proposed** (leak-prone, costly): a bag of words.
- `CountVectorizer` fitted on a 200,000-row Training sample: lower-cased, Unicode words,
  scikit-learn's English stop words plus an optional `stop-words.txt` in the Study, and single
  words (pairs when named).
- Kept: terms in at least 50 rows and 20 Units; the top 50 by Training row count.
- Each term is a 0/1 column. The setting `terms` defaults to 50 (10 to 200), with 11's memory
  warning.

**Only when named:** TF-IDF reduced to 20 components (TruncatedSVD), joining 24's reductions.

**Out:**
- language models, embeddings and sentiment word lists (none in the five, and nothing comes from
  a network);
- stemming and spelling (no library for them);
- the hashing vectorizer (its columns can't be read back as words).

### Q22 - Top terms by group, and keeping text private

**The ranking:** for each level of a Grouping column, or a yes/no Target, the terms that set it
apart, ranked by the log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and
Quinn 2008), each with its interval, 15 per level. They are found on Training and checked once on
Confirmation, like describe's pairs.

**Privacy:** before counting, digits, emails and web addresses become placeholder tokens. A term
in fewer than 20 rows or 5 Units is never shown, nor carried in the Data packet or the Dashboard.
No raw text value appears anywhere in a Report.
