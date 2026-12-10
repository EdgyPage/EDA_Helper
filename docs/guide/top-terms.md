# Top terms by group

Level: Beyond
Kind: Method
Runs as: `text_features.top_terms_of`
Source checked: no

## What it is

The top terms by group are the words in a free-text column that set one group's rows apart
from the others. For each level of a Grouping column, or for the yes and no rows of a yes/no
Target, it lists up to 15 words, each held by a larger share of that level's rows than of the
rest. "Frostbite" and "glacier" might top the north site's list, and "sunburn" the
south's.

## When the Toolbox runs or proposes it

It runs for a free-text column beside a Grouping column or a yes/no Target. The terms are
found on Training and checked once on Confirmation.

The words are read as in the bag of words: lower-cased, with digits, emails and web addresses
replaced by the tokens `_number_`, `_email_` and `_web_address_`, and without English stop
words or those in the Study's `stop-words.txt`. Each term counts once a row, however often the
text repeats it. Both parts are read from a seeded random sample of at most 200,000 rows.

## What it assumes, and how the Toolbox checks

It assumes each row's text is its own. Many rows from one Unit (the customer, order or site a
row belongs to) can push a word up a list, so a word is shown only when at least 20 rows of at
least 5 Units hold it, the same floor as TF-IDF's.

It assumes a word shown names no one. A word below that floor is never shown, nor kept in
the Data packet or the Dashboard, and no text value itself appears in a Report.

Many words are compared at once, so a few reach a list by chance. That is why each one is
checked on Confirmation, which played no part in finding it.

## Its effect size, and how to read it

Each term has a log-odds ratio with its interval. The odds of a term are the share of
rows holding it over the share that don't; the ratio compares that level's odds with the
other levels'. A log-odds ratio of 0 means the level's rows hold the word as often as the
rest; each step of 0.7 doubles the odds.

For example: "frostbite" has a log-odds ratio of 2.1 for the north site (95% interval 1.9 to
2.3), so a north row's odds of holding it are about 8 times the other sites'. On
Confirmation its log-odds ratio is 2.0, which repeats the Training finding. On Confirmation, a
term passes where its log-odds ratio there is above 0, as on Training. A term is listed
only when its whole interval lies above 0, and the list is ranked by the ratio over its
standard error.

## What it can't tell you

A word that sets a group apart describes what those rows' text says, not why the group differs.
"Frostbite" at the north site is a description of its complaints, not a finding about its
processes.

A word left off a list may still matter: it may be rare, held by few Units, or used as often
in every group. A Confirmation ratio near 0, or with the opposite sign, means the Training
finding didn't repeat; read that term as chance.

## Going further

A plain log-odds ratio swings wildly for a rare word: one row more or less can double it.
Monroe, Colaresi and Quinn's method adds, to each word's counts, a prior count in proportion
to how often the word appears across all of Training, which pulls a rarely seen word's ratio
toward 0 and leaves a common word's nearly where it was. With y the rows of the level holding
the word, n all the level's word counts, a the prior count of the word (its share of all
Training's word counts, times those counts) and a0 the prior's total (all Training's word
counts), the level's log-odds is log((y + a) / (n + a0 - y - a)); the ratio subtracts the same
for the other levels. Its variance is close to 1 / (y + a) for the level plus the same for the
rest, which gives the normal interval. Ranking by the ratio over its standard error favours
words the data are surest of, over large ratios from few rows.

## Sources

- Monroe, Colaresi and Quinn (2008), "Fightin' Words: Lexical Feature Selection and
  Evaluation for Identifying the Content of Political Conflict", Political Analysis 16(4),
  pages 372 to 403, section 3.5, gives the log-odds ratio with an informative Dirichlet prior,
  its variance and the ranking by its z-score.
