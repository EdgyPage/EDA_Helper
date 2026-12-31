# When and how the search fails, against the answer key

Every table we make has an answer key: the pattern planted in it. [failure-log.csv](failure-log.csv) has a row for each table a measurement scored, right or wrong, so that a rate can be read and not only a count. Started 2026-12-30 at the user's word ([D64](../decisions.md#d64---every-failure-is-logged-against-the-answer-key)).

| Column | What it holds |
|---|---|
| `ticket`, `plan`, `seed` | Which measurement, which kind of table, and what makes it again |
| `target`, `training_rows` | **When:** a number or how rare a yes is, and how many rows it learned from |
| `answer` | The correct answer, in words |
| `found` | What the search said, a Segment at a time |
| `outcome` | `right`, `failed`, `false find`, or `too hard`, where even the true form fitted to the rows falls short |
| `place` | **How:** where it went wrong, below |
| `lost` | Each planted pattern that was lost, and how far it came |
| `possible`, `caught`, `points_short` | Percent of the signal the true form caught, the search caught, and the gap |
| `codex_caught` | Codex's loop on the same table |
| `search` | Which search it was: 41's, or in 53 the one "before" (51's) and the one "with the moves" |

**Failed** means over 10 points short of the fitted true form.

| Place | What it means | What mends it |
|---|---|---|
| never proposed | No move offered the pattern | A new move |
| proposed, not picked | It was offered, and something else scored better | The ranking |
| picked and pruned | It was built, and turned down at the end | The rule at the end |
| kept, drawn roughly | The right columns, in a rough shape | A better shape |
| right at first, failed later | It held on the rows it was chosen on, and not on new ones | Often nothing: the Report says so |
| found what isn't there | Nothing of the kind was planted | A stricter proof |

**With 53's moves** (516 fair tables, new seeds): 295 failed before and 215 with them; 92 were mended and 12 broken. 80 were never proposed, 56 picked and pruned, 37 not picked, 34 drawn roughly and 8 failed later. Several effects at once, and rates three steps deep, are hardly mended.

**In 46** (46: 585 planted tables, 674 with nothing or a line alone): 319 of 576 fair tables failed. 158 were never proposed, 72 drawn roughly, 33 not picked, 32 pruned and 24 failed later. 14 were false finds. Most failures are flags that count only together, products, second ratios and a meter that dies.

`python failure_log.py <ticket> <raw results> <scripts>` adds a measurement. Real data has no answer key, so it isn't here: there the search is set beside a plain model.
