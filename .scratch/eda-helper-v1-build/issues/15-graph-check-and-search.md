# Checking and searching a graph against the data

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/graph_data.py`, everything that tests a graph against data, read off one small
cross-product table built in a single pass over the column cache:

- **The table and its test:** a partial correlation of two columns given a set, each control
  column adjusted in 10 bins (fewer when it has fewer values), as an effect size with its
  interval, never a p-value verdict.
- **The check of a drawn graph** (it takes the implied independences as pairs and sets, from
  ticket 14's function, but is tested on lists it makes itself): one test per implied
  independence, each shown as an effect size against a noise floor; a graph that passes is
  "not contradicted".
- **The search:** PC-stable's skeleton search with the Nodes' time order as tiers, a link kept
  at a weakest partial correlation of at least 0.02, proposed at Node level only (links inside a
  Node shown undirected, as information); run on the Training part with each link's strength
  re-checked on the Validation part; it estimates its cost per depth and stops at the Run file's
  time limit (10 minutes by default), saying how deep it got. Each drawn edge the data doesn't
  support is listed as "not supported by the data: strength r (CI) given [set], below threshold
  t". The result is proposed as a new Causal graph version.
- Tests with a keyless Node run on day-level rows adjusted for trend, season and weekday;
  tests on later Nodes use only Units that reached them, and say so.

## Files

- `eda_helper/graph_data.py`
- `tests/toolbox/test_graph_data.py`
- `docs/guide/` entries for the partial-correlation test with binned adjustment, the graph
  check (Shipley) and the search (PC-stable); Shipley's test and the noise-floor approximation
  start "source checked: no"

## Implements

v1-27 (all of it: one table, PC-stable with tiers, effect-size thresholds, 10-bin adjustment,
Training search and Validation re-check, the check of a drawn graph, the time budget, the
"not supported" wording; ~380 lines, no new import); v1-21 Q79, Q108-Q110 (the check always
runs; the search on every effects run within a time limit; 0.02; Node level only; 10 bins;
keyless Nodes at day level; later Nodes only Units that reached them; proposed as a new
version).

## Done when

- Tests hold, on synthetic data drawn from known graphs: the search recovers the true skeleton
  at 30 columns within the time v1-27 measured (14 s table, under 0.5 s search) and under 750 MiB;
  a false graph's check fails the right independence; the time limit stops it and reports the
  depth reached; links inside one Node stay undirected.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The wording and entries are
  what a user sees: the beginner reader reads them.

## Comments

**For the user to decide: the 10-bin adjustment leaves part of a strong chain behind.** With
each control column adjusted in its 10 bins only (as Q110 decided), a column still varies
inside a bin, most in the open-ended top and bottom bins. In a chain x → m → y of linear links,
x and y given m measured 0.0065 (links of correlation about 0.37), 0.0164 (about 0.5) and 0.055
(0.7 and 0.8) at 400,000 rows, so a true graph with strong links fails its own check and the
search keeps a false link between the chain's ends. Adding the control column's own normal
score to its adjustment (a straight line plus the 10 bins: no new basis column, the score is
already in the table) measured 0.0006 to 0.0013 for the same chains, even with a curved link.
Not done, since it changes a decided method: say if you want it (a one-line change in
`_layout_of`, plus its guide entry). The tests use links of 0.3 to 0.6, inside what bins alone
handle; the guide entry states the limitation.

**Readings this ticket took (confirm or correct).**
- *The day-level calendar*: the trend is adjusted as a straight line and in 10 bins (bins alone
  left a shared trend's rise inside each 73-day bin: a 0.17 strength between unrelated series
  at 730 days); the season is the day of the year in 10 bins; the weekday its 7 values.
- *Unit columns per day* are averaged on their values (a category as its share of each level
  but the most common). Averaging normal scores left a 0.13 strength between unrelated series.
- *Reached*: a Unit reached a Node when it has every column of that Node and of each Node
  before it. One table per Node is summed in the same pass, so a test reads exactly the Units
  that reached the latest Node it involves. At day level, a day counts when every Node up to
  that one has a value that day; each day's mean is over the Units that have the column.
- *A category of more than 10 levels* keeps its 9 most common and one for the rest, tested and
  adjusted alike.
- *Inputs*: columns as the column cache holds them, with `nominal` naming the unordered
  categories (other coded columns read in their codes' order); the part's row numbers; keyless
  columns with their days. The independences come as (first Node, second Node, given Nodes)
  tuples, so this file doesn't import ticket 14's `graph.py`; ticket 43 converts
  `graph.implied_independences`.
- *The time limit* is checked before each round, from the round's test count times one timed
  test, as research v1-27 recommends ("stops when the next depth would pass the time budget");
  a round it starts runs to its end, which keeps PC-stable's order-independence. The limit is a
  parameter; ticket 43 reads it from the Run file.
- *The Proposal* holds `nodes`, `edges` (each `cause`, `effect`, the words of ticket 14's graph
  file) and `notes`; ticket 43 writes it as the next `causal-graph-<n>` version with each Node's
  datasets from the drawn graph.
- *All three guide entries start "Source checked: no"*: none of their sources was read
  first-hand this session. Ticket 53 checks them.

**Code review** (`code-review`, fixed point `910974d`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Spec axis, fixed:
- "not supported" wording: the rows now follow the threshold, as the ticket words it ("strength
  r (CI) given [set], below threshold t"), and a test pins the form;
- a kept link that was never testable (too few rows) now gets a sentence; a check where no
  independence could be tested no longer reads "not contradicted";
- the day-level rows sentence no longer claims a restriction to Units it didn't make.
Spec axis, answered: the stop between rounds and the limit as a parameter (see Readings); the
search-not-run fallback is research v1-27's "Not run" recommendation, not scope creep; the
times and memory are measured at 160,000 and 200,000 rows (the table at 1.1 s, the search at
0.29 s, 2,606 tests), with the memory test held to 8 bytes a row a column plus 48 MiB, which
at research's million rows is about 290 MB, under 750 MiB; `deepest_set` and `threshold` are
parameters with the decided defaults.

Standards axis, fixed: `_products_for`'s hint (now refuses where no day table exists);
`_measure` renamed `_measure_of`; a basis block's members no longer called "parts" beside the
Split's parts; the conditional expression in `_round_work` and the test generator made `if`s;
`_test_pair` uses `_is_below`; refusals say "columns with no Unit key", not "keyless"; the
guide entries no longer cite "research v1-27" to a user; a search over fewer than two columns
no longer crashes.
Standards axis, answered: the dataclasses, `strength_text` and the constants are module names
inside the Toolbox, not public names (`eda_helper.__all__` and the six methods are unchanged);
the small list-joining helpers stay separate where each names its own job; `rows_are` stays a
plain string ("Units" or "days"), as "No abstraction to study first" asks; "edges" in the
Proposal matches ticket 14's graph file.

**Beginner reader** (Opus, on the three entries and every sentence and refusal): fourteen
stops; done:
- stop 1, costliest (a Node link's sentence named a set but not the column pair, and promised a
  Validation figure it didn't show): the sentence now names the pair, says "the weakest was",
  and gives the Validation strength;
- stop 4 (the too-few-rows message): now says how many rows it needs and has;
- stops 3, 5, 6, 7: "times one of them, to estimate", the strength's missing sign explained,
  why 0.02, and the Proposal's notes give the threshold's full rule;
- stops 8, 9: an untestable drawn link now says "couldn't be tested", in both paths;
- overclaims: "removes most of any curve", "almost any graph", "unmeasured causes are common".
Left: stop 2 (a Node read as a step a Unit passes, and "keyless" not a glossary word) is
`CONTEXT.md`'s, which this ticket doesn't own: the refusals now avoid "keyless", and widening
"Node" is the user's call; stop 10 ("Source checked" explained in the template only) is 25's
guide build; "is not supported by the data" is the ticket's own wording.

**Other tickets' failures seen:** `tests/repo/test_standard.py`'s ruff check fails on
`eda_helper/units.py` (17) and `eda_helper/suite_distributions.py` (18), not on this ticket's
files.

## Answer

Done, 2026-12-03, with `tdd` (the tests first, red on the missing functions, then green).

- **The table:** `graph_data.cross_product_table` reads each column once over a part's rows:
  normal scores (float32) and bins (int8) per column, then one chunked pass summing the basis's
  cross-products into one table per Node reached. Categories enter as their levels; control
  columns as 10 bins, fewer when they have fewer values. Keyless Nodes get a second table of
  day rows with the calendar always adjusted for.
- **The test:** `partial_correlation` gives the strength (the largest canonical correlation;
  for two columns, the partial correlation of their normal scores) with its Fisher z interval,
  noise floor (sqrt(a) + sqrt(b)) / sqrt(n - k), and threshold max(0.02, twice the floor); no
  p-value. Held to the textbook formula and to binned adjustment done by hand, to 1e-6.
- **The check:** `graph_check` takes (first, second, given) Node tuples; a true chain is "not
  contradicted", and a graph missing a true link fails that independence and no other.
- **The search:** `graph_search` runs tiered PC-stable to sets of 4 on the Training part,
  re-measures each kept link on the Validation part, stops between rounds at the time limit
  (600 s default) saying how deep it got, lists each unsupported drawn link in the ticket's
  words, keeps links inside a Node undirected and out of the Proposal, and proposes the Node
  links as a new Causal graph version. It recovered the true 30-column skeleton exactly
  (47 column links, every Node link) on four seeds.
- **Shown by** `tests/toolbox/test_graph_data.py`, 22 tests: recovery within research v1-27's
  times (table under 14 s, search under 0.5 s), memory under 8 bytes a row a column plus 48 MiB,
  the time limit stopping after the first round on dense data, no search under a zero limit,
  later Nodes on the Units that reached them, keyless Nodes on 730 day rows. Three guide entries
  in `docs/guide/`, each naming its function (G5).

- **From build 43 (effects steps, `94a0a35`):**
  the search sentence says "partial correlation r" while
  `graph_checks` says "strength". Use one name.

- **From build 47 (effects Report, `84de1ae`):**
  the not-supported sentence calls the strength "correlation r"
  and gives no part; "as the drawn graph says" after a strength below threshold overclaims;
  the search's and Calendar Proposals' `artifact_ids` are empty and their change keys are
  "cause"/"effect" (47 shows them as "a → b" citing the step's evidence).

- **Done in cleanup sweep 2 (`d922640`):** the found-edge sentence says "strength", as `graph_checks` does. Build 47's items (the not-supported sentence's part, "as the drawn graph says", empty `artifact_ids`) are not done.

- **Done in the fix wave (`170bc68`):** the not-supported sentence says "strength" with its 95% interval and the part measured on; "as the drawn graph says" gone; the search's and Calendar Proposals cite their evidence. The graph file's "cause"/"effect" keys are kept (a file-format change, listed).
