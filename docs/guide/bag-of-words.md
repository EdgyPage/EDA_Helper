# Bag of words

Level: Black Belt
Kind: Method
Runs as: `text_features.fit_bag_of_words`, `text_features.fit_tfidf`
Source checked: yes

## What it is

A bag of words turns a free-text column into columns a model can read. It lists the words
(the terms) the column's rows use, and gives each row a 1 for each term its text holds and a 0
for each it doesn't. Word order and grammar are lost: "late, not damaged" and "damaged, not
late" hold the same terms. A column of complaints might become a `late` column, a
`damaged` column and a `refund` column, each 0 or 1.

TF-IDF (term frequency, inverse document frequency) is a second way to read the same terms. It
weights each term by how often a row's text uses it, and down-weights terms that most rows
hold. Those weights are then combined into 20 components, each a weighted mix of terms, the way
the other Predictor reductions combine many columns into a few. There are fewer components when
there are 20 terms or fewer, or when the rows hold only a few different texts, since a few texts
can only differ in a few ways.

## When the Toolbox runs or proposes it

Every free-text Predictor gets up to three columns by default: its characters, its words,
and whether it is empty or missing. A column that never varies on the Training rows is left
out, since it tells a model nothing, and so is one the accepted bag of words predicts nearly
exactly; the Report warns of each one left out. The bag of words is proposed, since it is costly and can leak
the outcome, and runs once its Decision accepts it. TF-IDF runs only when named in the Run
file.

Both are fitted on Training only, on a seeded random sample of at most 200,000 Training rows.
Validation and Confirmation rows, and new rows at prediction time, are then read with the
terms Training found, so a model never learns a word from the rows it is checked on.

Before any term is counted:

- the words are lower-cased, so "Late" and "late" are one term;
- digits, emails and web addresses are replaced by the tokens `_number_`, `_email_` and
  `_web_address_`, so an order number or a customer's email is never a term;
- English stop words such as "the" and "and" are left out, and so is each word in a
  `stop-words.txt` file in the Study folder, one word to a line;
- pairs of words, such as "not delivered", are terms too only when named in the Run file.

The two keep terms by different floors. The bag of words keeps only terms held by at least 50
Training rows of at least 20 Units (the customers, orders or sites the rows belong to), then
the `terms` held by the most rows: 50 by default, set from 10 to 200. Of those, it drops each
term that the terms held by more rows predict nearly exactly (a variance inflation factor of
10 or more), since a model can't tell it apart from them. TF-IDF keeps each word held by at
least 20 rows of 5 Units.

## What it assumes, and how the Toolbox checks

It assumes the words that matter are spelled the same way each time. The Toolbox doesn't
correct spelling or reduce words to their stems, so "deliver" and "delivered" are two terms.
List a word you want left out in `stop-words.txt`.

It assumes the text was written before the outcome. Text written after it, such as
"refund issued", can make a model look better than it will be. The leakage audit flags a
Predictor that predicts too well, reading a free-text one through its bag of words, and names
the 5 terms most correlated with the Target on the Training rows, either way.

The columns take one byte per row for each term. The Run plan warns when they would pass
their memory allowance, and names `terms` as the setting to lower.

## Its effect size, and how to read it

A bag of words gives no effect size of its own. Each term's column is a Predictor, read like
any other in the model's importance and curves. A 1 in `damaged` means the row's text held the
word "damaged" at least once.

A TF-IDF component is a mix of terms. Its loadings say how much each term weighs in it. A
component whose largest loadings are "late", "delay" and "waiting" reads as a mix about
delivery time.

## What it can't tell you

A term's column says the word appeared, not what the writer meant. "Not damaged" holds
"damaged". A term that predicts the Target is an association in these rows, not a reason for
it.

A term held by few rows or few Units is never kept, so a rare complaint that matters is left
out. Read the text itself for those.

## Going further

The bag of words is scikit-learn's `CountVectorizer`, set to count each term once a row.
TF-IDF weights a term's count in a row's text by one plus the log of how rare the term is across
rows, then scales each row's weights to length 1. The components come from a
truncated singular value decomposition of those weights, which works like principal
components without first subtracting each column's mean: on a table this wide and mostly
zeros, subtracting the means would fill every cell and take far more memory.

## Sources

- scikit-learn's user guide, its part on extracting terms from text, at the oldest and the newest version the
  Toolbox supports, scikit-learn.org/1.5/modules/feature_extraction.html and
  scikit-learn.org/1.9/modules/feature_extraction.html. The bag of words, that it loses word
  order, stop words, pairs of words, and the TF-IDF weights with their log, plus one, and scaling
  to length 1.
- scikit-learn's user guide, "Truncated singular value decomposition and latent semantic
  analysis", scikit-learn.org/1.5/modules/decomposition.html. Reducing TF-IDF weights to
  components, and that it matches principal components once the means are subtracted.
- scikit-learn's documentation of `TruncatedSVD`,
  scikit-learn.org/1.5/modules/generated/sklearn.decomposition.TruncatedSVD.html and
  scikit-learn.org/1.9/modules/generated/sklearn.decomposition.TruncatedSVD.html. That it doesn't
  subtract the means, so it works on a mostly zero table without filling it.
