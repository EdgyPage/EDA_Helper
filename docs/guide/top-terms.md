# Top terms by group

Level: Beyond
Kind: Method
Runs as: `text_features.top_terms_of`
Source checked: yes

## What it is

The top terms by group are the words in a free-text column that set one group's rows apart
from the others. For each level of a Grouping column, or for the yes and no rows of a yes/no
Target, it lists up to 15 words, each a larger share of the words in that level's rows than of the
words in the rest. "Frostbite" and "glacier" might top the north site's list, and "sunburn" the
south's.

## When the Toolbox runs or proposes it

It runs for a free-text column beside a Grouping column or a yes/no Target. explore finds the
terms on Training alone. describe finds them on the rows its run reads, which are every part of the
Split where the run reads the whole dataset.

The words are read as in the bag of words: lower-cased, with digits, emails and web addresses
replaced by the tokens `_number_`, `_email_` and `_web_address_`, and without English stop
words or those in the Study's `stop-words.txt`. Each term counts once a row, however often the
text repeats it. The rows are read from a seeded random sample of at most 200,000.

## What it assumes, and how the Toolbox checks

It assumes each row's text is its own. Many rows from one Unit (the customer, order or site a
row belongs to) can push a word up a list, so a word is shown only when at least 20 rows of at
least 5 Units hold it, the same floor as TF-IDF's.

It assumes a word shown names no one. A word below that floor is never shown, nor kept in
the Data packet or the Dashboard, and no text value itself appears in a Report.

Many words are compared at once, so a few reach a list by chance. The run found them by
looking through the data, so each list is Exploratory: a lead to check, not a settled answer.

## Its effect size, and how to read it

Each term has two ratios. `share_ratio` says how large the difference is: how many times as large a
share of the level's words the term is as of the other levels' words, from the plain counts. 1 means
the same share, and "endless" that no other level's rows hold it. `log_odds` is there to choose and
order the list: its interval says how sure the data are that there is a difference, and the order
is by `log_odds` over its standard error.

`log_odds` is a log-odds ratio. The odds of a term are its count over the count
of all the other words that pass the floor, each word counted once a row. The ratio compares that
level's odds with the other levels'. A log-odds ratio of 0 means the word is as large a share of
the level's words as of the rest's; each step of 0.7 doubles the odds.

**The log-odds ratio is much smaller than the one in the rows themselves**, since the method pulls
every ratio toward 0 (see Going further). For example, "frostbite" is 800 of the 10,000 words
counted at the north site and 200 of the 10,000 counted at the others: 8% against 2%, so its
`share_ratio` is 4. Its plain odds are 4.3 times as high at the north site, a little more than 4
since odds set a word against the other words only: 800 to 9,200, against 200 to 9,800. The Toolbox
shows a `log_odds` of 0.43 (95% interval 0.35 to 0.50), which is odds 1.5 times as high. The interval
is for the pulled ratio, so it needn't hold the plain one. Unless a word is very common, its
`log_odds` can't pass about 1.4, odds about 4 times as high, even where only one level uses it.

So read the list's order for which words lead, and `share_ratio` for how many times as large a
share. It has no interval, and for a word that few rows hold it can be large by chance. A term is
listed only when its whole interval lies above 0, and the list is ranked by the log-odds ratio over
its standard error.

## What it can't tell you

A word that sets a group apart describes what those rows' text says, not why the group differs.
"Frostbite" at the north site is a description of its complaints, not a finding about its
processes.

A word left off a list may still matter: it may be rare, held by few Units, or used as often
in every group. A list can't tell a real difference from chance either: before acting on a
term, check that it repeats on rows the run didn't see, such as a later batch of the same
text, in a new run.

## Going further

A plain log-odds ratio swings wildly for a rare word: one row more or less can double it. Monroe,
Colaresi and Quinn's method adds, to each word's counts, a prior count in proportion to how often
the word appears across all of Training, which pulls its ratio toward 0. How far depends on the
prior's size, which whoever uses the method chooses. The Toolbox's prior is as large as all of
Training's word counts, so it outweighs any one level's own counts and pulls every word's ratio
strongly, a common word's as much as a rare one's, and most of all in a small level. With y the
rows of the level holding the word, n all the level's word counts, a the prior count of the word
(its share of all Training's word counts, times those counts, which is the word's own count over
Training) and a0 the prior's total (all Training's word counts), the level's log-odds is log((y +
a) / (n + a0 - y - a)); the ratio subtracts the same for the other levels. Its variance is close to
1 / (y + a) for the level plus the same for the rest, which gives the normal interval. Ranking by
the ratio over its standard error favours words the data are surest of, over large ratios from few
rows.

## Sources

- Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' Words: Lexical Feature Selection
  and Evaluation for Identifying the Content of Political Conflict. Political Analysis, 16(4),
  372-403, doi:10.1093/pan/mpn018. Freely readable at languagelog.ldc.upenn.edu/myl/Monroe.pdf.
  Section 3.3 gives the log-odds ratio with a prior and its variance, section 3.4 the ranking by
  the ratio over its standard error, and section 3.5.1 the prior in proportion to how often each
  word appears, whose size sets how far a ratio is pulled toward 0. Taking all of Training's word
  counts as that size, and counting a word once a row, are the Toolbox's choices.
