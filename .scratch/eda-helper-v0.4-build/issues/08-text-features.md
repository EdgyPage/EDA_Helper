# Text features

Type: task
Status: resolved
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


- Tests phase: `tests/toolbox/test_text_features.py` pins `text_features`' public seam on synthetic comments: `basic_features_of` (characters, words, empty_or_missing), `masked_text_of`, `fit_bag_of_words(text, units, training, *, terms, pairs, stop_words, sample_rows)` returning `BagOfWords` (`.terms`, `.sample_rows`, `.transform(text)` of 0/1 columns named by term), `stop_words_of(study_folder)`, `bag_of_words_memory_warning(rows, terms)`, `fit_tfidf(text, units, training)` in `ReductionFit`'s shape (`method`, `components`, `loadings`, `transform(columns, rows)`), `top_terms_of(text, groups, units, training, confirmation)` (columns group, term, log_odds, lower, upper, confirmation_log_odds), the privacy floor and no raw value, the two guide entries, and slow scaling: bag fit+replay and top terms along rows 250,000 to 500,000, bag along `terms` 50 to 100, fit peak flat as each doubles.
- Implement phase: wrote `eda_helper/text_features.py` (basic features, masking to `_email_`/`_web_address_`/`_number_` tokens, `BagOfWords`, `TfidfFit` in `ReductionFit`'s public shape, top terms, memory warning) and the guide entries `bag-of-words` and `top-terms`. Choices the ticket left open: one `_vectorizer` reads text for all three methods; samples come from `cache.stated_sample` with seed 0; top terms and their Confirmation check also read a 200,000-row sample, so memory stays flat; top terms count rows holding a term, not how often it appears; the prior is each term's Training share of every count (α0 = n); a term is listed only where its interval lies above 0, ranked by the ratio over its standard error (Monroe's z), so a level may show fewer than 15 terms; `confirmation_log_odds` is missing for a level with no Confirmation rows; TF-IDF refuses a column with fewer than 2 terms past the privacy floor; the memory warning fires past 600 MB at one byte a cell. Both guide entries say `Source checked: no` because I didn't read the sources first-hand, and the export refuses until someone does. Scaling, `--full -m scaling -n 0`: bag fit plus replay grew 1.25x and top terms 1.12x as rows went from 250,000 to 500,000; the bag grew 1.10x as `terms` went from 50 to 100; both peak checks passed.
- Review fixes: split `top_terms_of` into the Training fit, `_confirmation_log_odds_of` and `_level_top_terms_of` (centre and half-width computed once); `_counts_of` takes `least_rows`/`least_units` keywords instead of a `floor` pair; renamed `_with_group` to `_known_sample_of` and `_log_odds_of` to `_term_log_odds_of` (no clash with `augmentation._log_odds_of`), dropped the `in_level` alias; the `ValueError` catch now re-raises anything but scikit-learn's "empty vocabulary". Declined: Standards 3's `stop_words`/`pairs` clump (two plain settings that a dataclass would only wrap); Standards 7, `TfidfFit.transform` building its vectorizer each call (cheap, fixed vocabulary, keeps the fit frozen and picklable); Standards 8 (`sample_rows` and `pairs` are what the later records state); Standards 5's `effect_sizes.odds_ratio` (a different, unsmoothed task). Spec: the beginner-reader report, the `code-review` record and the `Source checked: no` reading are the finish phase's and the maintainer's, still open; `stop_words_of` is wired by the ticket that adds text columns to a run, since this ticket's Files hold only the module; `TfidfFit` keeps `ReductionFit`'s public shape, which the tests pin; fewer than 15 terms a level, the 2-term refusal and the component cap, the floor split, the 600 MB allowance and kept placeholder tokens are choices the implement note states, kept.
- Wording: the [beginner reader report](../reports/08-beginner-reader.md) (its worktree path left out, since no tracked file holds a user path). Fixed: stop 2 (dropped "the way describe's pairs are"); 4 (the bag of words entry says the two floors differ, top terms states its one floor of 20 rows of 5 Units, the same as TF-IDF's); 5 (Unit glossed as the customer, order or site a row belongs to); 6 ("combined into" 20 components, fewer when there are 20 terms or fewer); 7 ("centre" said as subtracting each column's mean, and why it is skipped); 8 (the prior count a and its total a0 given); 9 ("stated sample" now "seeded random sample" in the docstrings). Declined: 10 (the Toolbox writes MB for 2**20 bytes throughout, as the 600 MB allowance does); 11 (`Level:` is every guide entry's header). Left for the user: stop 1 (the plain odds against the formula), 3 and the Confirmation-check sentences (no pass rule), 12 (guide sentences describing wiring this ticket defers) and the claims the report lists (names, masking, "never").
