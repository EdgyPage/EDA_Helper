# 16: Links between datasets, and what each one's evidence shows

Type: task
Status: resolved
Blocked by: -

## What to build

[D13](../decisions.md#d13---the-toolbox-marks-suspicious-data-and-never-repairs-it) and
[D17](../decisions.md#d17---a-table-with-no-dates-stays-out-until-its-values-are-said-to-be-fixed). The design is
[03's](../research/03-joining-nodes.md); this builds its reader and checks, and joins nothing yet.

- A **link** is one or more key columns shared by two datasets, matched exactly as written. The Run file names it, and
  the default is the Unit key.
- One reader gives, for each Target row, the matching rows known strictly before its cutoff: its outcome time, or an
  earlier time the Run file names. A date with no hour is known at the end of its day.
- A dataset may name its **known-at** column; the default is its end time, else its time. One with no times is left
  out unless the Run file says that its values are fixed.
- **Evidence for each link:** how many Target rows match, how many rows each key has, whether times run the right way,
  and what shuffled keys would give. Coverage doesn't prove a key, and the Report says so.
- **Marks, never repairs:** keys that look written two ways (`units.py` finds these today: share it, don't copy it),
  keys that look reused, and a dataset that looks like two processes. Each mark says what was seen and that the
  repair belongs in a cleaning script.

## Files

A new module for the reader and its checks, registered in `tools/toolbox_registry.py`; `run_file.py`, `rules.json`, `dashboard.py`, `dashboard.html`; `units.py`
where its spelling check is shared; tests; `CONTEXT.md` for link and known-at.

## Done when

- Tests: a value at the cutoff, after it, or with no time is never read; a date-only value on the outcome's day is
  not read; the answers equal `pandas.merge_asof`'s on a planted table; each mark fires on its fault and not on
  clean data.
- A scaling test bounds its time and its peak memory for each row.

## Comments

- Tests phase: `tests/toolbox/test_links.py`, through a new module `links.py` (`Link`, `link_of`, `cutoffs_of`, `matches_of`, `evidence_of`), and `tests/toolbox/test_run_file.py`'s links tests, through the Run file's check, reader and writer, for a new `links` section after `inputs`: `cutoff_column`, `datasets` (each `dataset`, `keys`, `known_at`, `fixed`, `notes`) and `notes`. Choices the tests make: a key column has the same name in both datasets; a named cutoff later than the outcome gives way to the outcome, and a row missing either time reads nothing; "the right way" is the share of pairs of a Target row and a row with its key that were known before the cutoff, beside the same share with keys shuffled. The two scaling tests double 250,000 Target rows with two rows each, `-m scaling --full -n 0 -rP`. In a throwaway trial they gave 2.2 to 2.5 times the time against the 2.5 bound, since sorting keys in random order slows as it leaves the processor's cache, and 147 and 375 bytes a Target row against 256 and 512. Shuffling the cutoffs costs less than shuffling the keys.
- Implement phase, built: `links.py`, sharing `units.py`'s key numbering and spelling check, now public there; its row in `tools/toolbox_registry.py`; link and known-at in `CONTEXT.md`. **Not finished:** the `links` section of the Run file. Its keys, defaults, readers and sentences live in `rules.json`, outside Files, and `run_file.py` can't be imported naming a section that file lacks, so `run_file.py` is unchanged. The two edits were tried together in a copy of the tree, where every test of `test_links.py` and `test_run_file.py` passed; there the Dashboard's tests failed until `dashboard.py` gets the section's panel, its check and its order, and the Run file hashes in `test_dashboard.py` are remade. Here `test_links.py`'s two Run file tests and `test_run_file.py`'s links tests still fail.
- Choices made. Dates with no hour are judged by column, as `cache.holds_only_dates` does, so in a column that also holds hours a midnight is a time. `fixed` matters only for a dataset with no times. A gap is reuse at 20 times the median and 5 times the next gap down, given 30 gaps, so a key reused where nearly every key has one row isn't seen. Two processes: a column of 2 to 20 text, category or true/false levels, of 30 rows or more, where another column is filled in at most 1% of one level and at least half of another, or where time order differs by half more than with keys shuffled. The spelling check is the one effects uses, so a dataset that writes one key both ways, one of them the Target's, isn't marked.
- Scaling, `-m scaling --full -n 0 -rP`, 250,000 to 500,000 Target rows: 2.13 to 2.31 times the time, and 150 and 168 bytes a Target row. NumPy's fast sort, its ties put right after, replaced the stable sort, which had given up to 2.69 on a busy machine. The fill check costs columns with gaps by columns of kinds, one pass each, and no test grows the columns yet.
- Routine edit outside Files: `test_links.py`'s time in `tests/file_seconds.json`, measured in that copy.
- 2026-12-25, maintainer. The Run file's `links` section is allowed in `rules.json` and is in the tree. The Dashboard edits
  it too, so its panel, its own check and its recorded Run files are part of this ticket.
- Implement phase, second pass: the Dashboard's part, which with `rules.json` and `run_file.py` now in the tree ends what the first pass left as not finished. `dashboard.py` has the "Links between datasets" panel, its check and its key order. `test_links.py`, `test_run_file.py` and `test_dashboard.py` pass. Node 22 ran the page's script on 27 Run files and gave the problems, warnings and hashes Python gives; the recorded hashes in `test_dashboard.py` and the snippet's Run file in `test_dashboard_graph_and_plan.py` are Node's, and a new test in the first holds links, set and broken. The panel shows in no Workflow yet, since a panel shows only where a step reads its section and nothing joins yet; the ticket whose step reads `links` makes it appear.
- Routine edit outside Files: `eda_helper/guide.html` remade with `tools/build_guide.py`, since it records a hash of `CONTEXT.md`.
- **Left failing:** `test_copilot_files.py::test_writing_a_run_file_names_every_section_and_workflow`, since `copilot/02-writing-a-run-file.md` doesn't name `links`. That file is outside Files, ticket 30 writes the Copilot files, and it is 8,993 bytes against the 9,000-character limit.
- Routine edit outside Files: `test_build_guide.py`'s `ORDINARY_WORDS` gains "relationship" and "join", which Link's _Avoid_ line now lists. The 11 guide entries that use them mean two columns' relationship, or curves, rows and rules that join, never a link between datasets.

- Review fixes. A dataset that writes one key both ways, one of them a key both datasets hold, is now marked, on either side (`units.second_spellings_of`), which replaces what the implement phase's note says of it. Reading the keys in a way that would make two of the keys both datasets hold into one tells nothing, so pieces numbered 1-23 and 12-3 aren't marked. Datasets where one has keys the other lacks now have their keys respelled: 2.3 seconds for the whole evidence of 125,000 orders and 500,000 bakes, 1.0 at half of each. The evidence of a dataset said to be fixed no longer says its rows were known before the cutoff.
- Review fixes, columns: one column's kinds and one key column are read and let go before the next. `test_a_link_s_evidence_scales_with_its_columns` doubles the key columns, columns of kinds and columns with gaps, one at a time, over 50,000 orders and 100,000 bakes: 1.57, 1.39 and 1.10 times the time, with a flat peak. Both together still cost their product. The rows' tests give 2.34 and 2.36 times the time; the reader's once gave 2.60 in a run beside other tests.
- Review fixes, smells: `events` is `linked` in `links.py`, and whether a Target row has a key and a cutoff is asked in one place. Declined: `NodeEvents` for a link's key, since it is what the shared key numbering takes and a second type would only be turned into it; a type for the table and its two time columns, or for the rows, codes and cutoffs, since each trio goes through two or three calls; one `_written_two_ways_text`, since `units.py` speaks of Units and Nodes and gives other advice, and the parts that are the same are already shared.
- Still failing, for ticket 30 or the maintainer: `test_writing_a_run_file_names_every_section_and_workflow`. The fix is in `copilot/`, outside Files, and needs the file split, not cut.
- **Wording phase.** The beginner reader's report is [reports/16-beginner-reader.md](../reports/16-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds none). Fixed: stops 2, 3, 9, 10, 11 and 12, "can read" in
  the evidence, the help half of 4, the column-or-row half of 6, and 7 in `run_file.py`. Left for the user, since each
  would add to or change what a sentence claims: stops 1, 5 and 8, the panel intro in 4, the end-of-day rule in 6, what
  `fixed` does for a dataset with times in 7, and that no step reads `links` yet. `dashboard.html` is remade.
- 2026-12-25, maintainer's finish. **Stop 1:** a key whose share of pairs known before the cutoff isn't above shuffled
  keys' is marked, `NO_BETTER_THAN_SHUFFLED`, with both figures. The figures 50.2% and 51.2% are that share, not the
  share of Target rows matched, which no shuffle can change, so the mark compares that share. One shuffle was drawn
  before and one can't give a p, so 19 are: the fewest whose plus-one p can reach `shuffle_test.ALPHA`, 0.05. A wrong key
  so passes with no mark about 1 time in 20. The shuffled figure is now the 19's average.
- 2026-12-25, when the shares can't tell: where the best pairing of the same keys and cutoffs beats the shuffles by less
  than 25 points (`LEAST_ROOM`), a right key could hardly do better either, so the text says so and nothing is marked.
  That covers datasets whose rows nearly all come before every outcome, and keys whose rows run all through the dates,
  such as a site's daily staffing. That every key exists on both sides can't be the test: it holds for the planted
  wrong key too. The 25 points only choose between a mark and "can't tell", never whether a share is above the shuffles.
  A wrong key with several rows scattered over the year is so called "can't tell", as it looks like a customer's.
- 2026-12-25, two cases that aren't chance: a share significantly below the shuffles' is marked with words of its own,
  since its rows come after the cutoff, and kinds of row that run opposite ways keep the two-processes mark alone.
- 2026-12-25, stops 4 to 8 settled, as in the table. `run_file.py` already spoke of `links`, so it now says that no step
  reads it yet: **ticket 17 takes that sentence out**, and "(not read yet)" in Copilot file 02. The panel stays hidden.
- 2026-12-25, outside Files: `copilot/02-writing-a-run-file.md` names `links` where it lists the sections, 8,983
  characters. R9 and R14 lost "beside this one", which no other rule that names a file says.
- 2026-12-25, scaling, `-m scaling --full -n 0 -rP`: the reader 2.41 times the time and 150 bytes a Target row, the
  evidence 2.08 times and 180 bytes; the evidence's columns 1.26, 1.19 and 1.02 times, peak flat. The reader's gave 2.51
  against 2.5 in one run beside other tests, and its work is unchanged.
- 2026-12-25, `tools/run_tests.py standard -n 6`: one failure, `test_ruff_passes_with_the_standard_s_rules`, on two lines
  of `links.py` two characters too long. They were wrapped, with no word changed, and that test, `test_links.py` and
  the repo's Copilot and ticket tests were run again and pass. The sentences changed for a reader:

| Where | Before | After |
|---|---|---|
| Evidence, after the two shares | "... in 51.2% with the keys shuffled." | "... in 50.4% with the keys shuffled, which is what chance gives." and one of the five sentences below |
| A right key | nothing | "That is more than shuffled keys give, as a right key would." |
| A key like chance | nothing | "That is no more than shuffled keys give, so the match could be chance." |
| Rows after the cutoff | nothing | "That is less than shuffled keys give: more of its rows come after the cutoff than shuffled keys would put there." |
| Kinds that run opposite ways | nothing | "Some kinds of its rows were known in time far more often than others, so the two shares can't tell whether the key is right." |
| No room to tell | nothing | "With these times, even a right key might do little better than shuffled keys, so the two shares can't tell whether the key is right." |
| Mark, a key like chance | no mark | "Linked by `order_id`, the matching rows of clean-bakes-1 were known before the cutoff in 50.2% of the pairs, and in 50.4% with the keys shuffled. That is no more than shuffled keys give, so the match could be chance. Check `order_id` at its source: does it name the same thing in both datasets? If not, put the right key in with a Cleaning script." |
| Mark, rows after the cutoff | no mark | The same two shares, then "That is less than shuffled keys give: more of its rows come after the cutoff than shuffled keys would put there. Check `order_id` at its source, and that the column read as when each row was known is the right one. If either is wrong, put it right in a Cleaning script." |
| Panel intro (4) | "A dataset not listed here is linked by the Unit key." | "A dataset not listed here is linked by the Unit key and read by its own times; one with no times is left out." |
| Linked datasets, help (4) | "..., or it has no times." | "..., or it has no times and its values never change." |
| Cutoff column, help (5) | ended at "Leave it empty for the outcome's own time." | adds "A Target row with no time here, or no outcome time, reads nothing. Where the time here is later than the outcome, the outcome's time is used instead." |
| Known at, help (6) | ended at "where it has no end time column." | adds "If the column holds dates with no hour, each row is known at the end of its day, so a row dated the day of the outcome isn't read." |
| `fixed`, help (7) | ended at "is left out." | adds "For a dataset that has times, this changes nothing: only rows known in time are read." |
| Refusal with no link (8) | "Name the Unit key in the Run file's split.unit_key, or this dataset's key columns in links.datasets." | "In the Run file's links.datasets, name the key columns the two share: this works in explore and effects runs alike. If one Unit key links every dataset, you can name it once instead, in split.unit_key." |
| `run_file.py`, `links` (3, 5, 6, 7) | "`links`, for explore and effects runs, how other Clean datasets are read for each Target row" | "`links`, how other Clean datasets are read for each Target row. No step reads it yet, so leave it as it is: explore will read it first.", and the rules of 5, 6 and 7 |
| `CONTEXT.md`, Known-at (6) | "else the row's end time, else its time" | "else the dataset's end time column, else its time column" |

### For ticket 30

Copilot file 02 only names `links`. Its full teaching, in a file of its own or one with room, should cover:

- when to list a dataset: another key than the Unit key, a known-at column of its own, or no times and values that never
  change; any other is linked by the Unit key;
- the section's keys, each with an example: `cutoff_column`, `datasets` (`dataset`, `keys`, `known_at`, `fixed`, `notes`)
  and `notes`, a worked JSON pattern, and a Patterns row such as "link the staffing by site and day";
- keys: the same column names in both datasets, matched exactly as written, all of them needed;
- the cutoff: strictly before; a row missing either time reads nothing; one later than the outcome gives way to it;
- known-at: a date with no hour is known at the end of its day; `fixed` changes nothing for a dataset that has times;
- reading the evidence: a match proves no key; the share known before the cutoff beside shuffled keys', and its five
  readings; the four marks, each checked at its source and put right in a Cleaning script, never in the Run file.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The key columns, known-at column and fixed values that link a dataset to the Target's | `links.link_of` (0.6's 16) |
| Each Target row's cutoff | `links.cutoffs_of` (0.6's 16) |
| The rows of a linked dataset known before each Target row's cutoff | `links.matches_of` (0.6's 16) |
| What a link's evidence shows, and its marks | `links.evidence_of` (0.6's 16) |
| Keys numbered alike across datasets | `units.event_codes_and_keys_of` (0.6's 16) |
| Keys two datasets write two ways | `units.keys_written_two_ways_of` (0.6's 16) |
| Keys one dataset writes a second way, beside one that matches | `units.second_spellings_of` (0.6's 16) |

- 2026-12-25, maintainer. The [byte check](../../byte-check/4f0b1122-0182e3ce.md) finds 18 of 3,018 files different: each
  run's Run file and its Dashboard, by the new `links` section. No Report or packet file moved.
