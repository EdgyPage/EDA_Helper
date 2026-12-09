# Text features

Type: task
Status: open
Blocked by: 02

## What to build

D40 Q20 to Q22's methods, in `text_features.py`:

- characters, words and empty-or-missing (on by default);
- digits, emails and web addresses replaced by placeholder tokens before counting;
- the bag of words: `CountVectorizer` fitted on a 200,000-row Training sample (lower-cased,
  Unicode words, English stop words plus an optional `stop-words.txt` in the Study, pairs when
  named); terms kept in 50 rows and 20 Units, the top `terms` by Training row count, each a
  0/1 column, replayed on new rows; the memory warning past its allowance;
- TF-IDF reduced to 20 components (`TruncatedSVD`) when named, in the shape 0.3's
  reductions take;
- the top terms by group: the log-odds ratio with an informative Dirichlet prior, with its
  interval, 15 per level, found on Training and checked on Confirmation;
- the privacy floor: a term in fewer than 20 rows or 5 Units is never shown or carried, and no
  raw text value is returned for a Report.

## Files

- eda_helper/text_features.py
- tests/toolbox/test_text_features.py (new)
- docs/guide/: bag-of-words, top-terms (new)

## Implements

D40 Q20 to Q22.

## Done when

- On synthetic text with planted group terms, the planted terms rank first and the rare ones never appear.
- The bag of words is fitted on the sample only; memory is flat as rows double.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

