# 03: Tracing a Unit between datasets, and joining Nodes for prediction

Read against the code at `8b59d26`. How each claim is known: **[code]** read in the code;
**[measured]** run here on synthetic data, scripts in [`03/`](03/); **[source]** from a source opened
for this ticket, listed at the end; **[inferred]** my reasoning, not tested.

## In short

**Recommended.** Keep the Target's own Clean dataset as the table, one row for each of its rows. For
each other dataset, add columns made only from rows that match on a stated **link** (one or more key
columns) and were known before that row's **cutoff** (by default, its outcome time). Offer the last
value, count, lowest, highest, mean and time since the last, not the last value alone. Write the
columns as a Derived set, which explore already reads. The graph names and orders what is tried. It
never decides which rows match or which pairs are allowed.

**Before any join, test each link and show the result.** Coverage can't prove a key. The Report shows
coverage, repeats, time order and agreement on shared columns, each beside what shuffled links give.
A row that finds no match stays, and the Report says why it found none.

**What it costs.** The join itself is small: 22 bytes a row at its peak in a trial, against 71 for
`pandas.merge_asof` [measured]. By arithmetic, about 200 MB for 1,000,000 rows and 5,000,000 events.
The real cost is more columns to search: up to four for each
number column, and two for each dataset.

**What it risks.**

- A wrong key that looks right. An off-by-one key passed every check but agreement on a shared
  column [measured].
- A value stamped before the outcome but typed in or corrected after it. Timestamps can be true and
  still not say when a value was known.
- Too narrow intervals where many rows share one upstream row, such as one supplier batch.

**Three faults in effects today, whatever is chosen** [measured]:

1. Keys written differently give no warning. Every Unit reads as "never visited", with a count of 0.
2. A Node with no Unit key can give a Unit a value recorded after its outcome.
3. An event with no time, or a Unit with no outcome time, skips the time check without a warning.

## What the code does today

**Explore never joins.** `_profile_of_target` takes the first Clean dataset that holds the Target and
every Predictor, with its Derived sets, and refuses if none does [code]. Only effects joins, in
`units.unit_table_of`.

### When keys or times disagree

Each row was read in `units.py`, then run in [`03/today.py`](03/today.py).

| Case | What happens | Is the user told? |
|---|---|---|
| Key written another way (`A-01`, `a-1`), or `1` against `"1"` | Matched by exact value, so one Unit becomes two. Measured columns are missing, `count` is 0 and `happened` is no. In the trial half the Units had "never reached the end" | No warning. The edge table notes that no Unit has a time at both Nodes, but only when *none* match |
| Key missing | The event is left out | Yes, with a count |
| Key repeats (three bakes of one order) | The last value is kept: 201, where the highest was 290 | No. The Lineage says "last" |
| Key used again a year later | The two orders become one Unit, with the later outcome and a count of 2 | Only as "came back to bake after reaching ship" |
| Event after the outcome | Left out | Yes, in the Lineage and the Nodes' table |
| Times against a drawn edge | Kept. Warned when over 1% of Units, by more than 1 hour | Yes over 1%; below it, in the table only |
| Event at the same second as the outcome | Counted | No |
| Event with no time | Counted, as a comparison with a missing time is false | No |
| Unit whose outcome time is missing | All its events count | No |
| Node with no Unit key | Joined by calendar day alone, the day's last row. The outcome time isn't checked: a crew row stamped 23:00 was used for a 12:00 outcome | Only when a day has several rows, and then about sites, not time |

- effects' Report says such Units "hadn't reached" the last Node. With mismatched keys that sentence
  is false [code, from `report_effects._units_html`].
- One Unit key column per attached dataset. There is no list of keys and no crosswalk [code].
- A Node's several datasets must have the same columns and key. A dataset may be attached to two Nodes
  through different columns, but not by which rows belong to which [code].
- With two date columns, the start is whichever comes first on more rows [code]. That is a guess.
- The Unit's Split part comes from the Target's row, taking priority over other Nodes [code]. This is
  right and should stay.
- A Derived set's column silently replaces a Clean dataset's column of the same name in
  `steps_explore._column_types_of` [code]. Joined columns therefore need their dataset in their names.

### What D03 overturns in v1's ticket 21

| Ticket 21 assumed | After D03 |
|---|---|
| Datasets share the Unit key and the user aligns ids first, so no crosswalk | **Overturned.** Tracing is tested and shown. Several keys and crosswalks are supported |
| A Node's dataset holds that Node's events | **Overturned.** A dataset may mix processes, or hold part of one |
| Edges are drawn in time order, and contradicting times are a warning about the data | **Reversed.** Times are true, so a contradiction questions the edge, the key or the attachment |
| A Node with no Unit key joins on the day at the Node its edge points into | **Overturned for prediction.** Shared columns and time decide, not an edge |
| No event means it didn't happen; no Target row means it never reached the end | **Weakened.** True only where the link is shown to trace |
| Events after the outcome are dropped | **Stands, and tightens.** It must also cover Nodes with no key and rows with no time |
| Collapse each dataset first, then join on whole-number codes, a column at a time | **Stands** |
| Graphs are kept apart, and a graph says what an effect adjusts for | **Stands** (D03's last point) |

Keeping the last value isn't overturned by D03. The evidence below is what argues against it.

## Does this key trace a Unit?

### Coverage is needed and proves little

- A study that learned to spot foreign keys in real databases found about 60% of true ones covered
  every referenced value and none covered under 10%. Its remaining errors were largely small whole
  numbers used as ids, which overlap by accident [source: Rostin 2009].
- Two unrelated tables numbered 1 to n cover each other fully. So each check needs a **chance
  comparison**: the same measure with the links shuffled.

[`03/keys.py`](03/keys.py), 10,000 orders [measured]. "In order" is the share of links where the ship
time follows the bake time. "Spread" is the middle half of the lags. "Agreement" is on `site`, held by
both, where 0 is chance and 1 is perfect.

| Planted key | Coverage | In order | In order, shuffled | Spread, hours | Spread, shuffled | Agreement |
|---|---|---|---|---|---|---|
| True | 1.00 | 1.00 | 0.50 | 16 | 5,104 | 1.00 |
| True, some unmatched | 0.61 | 1.00 | 0.51 | 16 | 5,056 | 1.00 |
| 10% wrong | 1.00 | 0.95 | 0.50 | 17 | 5,090 | 0.90 |
| Unrelated, both numbered in time order | 1.00 | **0.35** | 0.50 | **46** | 5,118 | **0.00** |
| Unrelated, numbered at random | 1.00 | 0.50 | 0.50 | 5,068 | 5,113 | -0.01 |
| Off by one order | 1.00 | **1.00** | 0.50 | **15** | 5,164 | **0.00** |

- Time order catches a random key. It doesn't catch an off-by-one key. It caught the key numbered in
  time order only because these two tables happened to drift apart.
- A short, steady lag isn't proof either: two unrelated tables numbered in time order had one.
- Agreement on a shared column caught every wrong key. **With no shared column, the Report must say
  that times can't tell this key from a neighbour's.**
- Time contradicts a key more surely than it confirms one. So the best verdict is "consistent with
  tracing", like the graph check's "not contradicted".

### The checks

Each costs one pass over the keys. Give each for all rows, then by month, by Split part and by
Grouping column, since a link often fails in one place or from one date.

| Check | What it finds | Shown as |
|---|---|---|
| **Coverage, both ways** | Missing or untracked Units | Share of Target rows with a match, and of the other dataset's keys used |
| **Matched against unmatched rows** | Losses that aren't random | Standardized differences, the Target's among them (Training only) |
| **Rows per key, each side** | One-to-one, one-to-many, many-to-many | Median, highest, share of keys with more than one |
| **Same key, another spelling** | Case, spaces, leading zeros, punctuation, prefixes | Coverage before and after, and how many different keys would become one |
| **Reuse** | Ids used again | Keys with a gap far beyond the usual, and keys whose fixed attribute changes |
| **Time order** | Wrong keys, wrong edges, mixed processes | Share in order and the lags, beside shuffled links |
| **Agreement on shared columns** | Wrong keys that look right | Agreement above chance |
| **Rival keys** | A link that several columns fit equally well | The other column pairs with similar coverage |

Notes on the method:

- Comparing matched with unmatched records, by standardized differences, is an established linkage
  check. It fits only where every record is expected to match [source: Harron 2017]. A Node that Units
  may skip isn't such a place, so there the Report describes rather than warns.
- False matches usually dilute a relation between datasets. Missed matches can bias it when they aren't
  random [source: Harron 2017]. So a weak finding across a poor link isn't evidence of no relation.
- "This key fixes that attribute" is an approximate functional dependency. The common measure is the
  share of rows to remove for it to hold. A comparison of such measures found the common one misleads
  when keys are nearly unique, and prefers chance-corrected ones [source: AFD study]. Keys here are
  nearly unique, so correct for chance.
- Linkage theory has three answers: link, not a link, and possible link, which goes to a person
  [source: Fellegi and Sunter 1969]. **Do the same: propose a respelling, never apply one unasked.** I
  don't recommend fuzzy matching of names: it adds unmeasured false matches.

### Several keys, and crosswalks

- **Several keys** are one link: make one whole-number code per combination. Each key can also be
  dropped in turn to see whether it matters. `(site, day)` is really `site` plus a time, below.
- **A crosswalk** is a dataset with both ids, so it is two links in a row. Test each link and the whole
  path. Coverage multiplies: two links at 90% may leave 81% [inferred, if misses are independent].
  Where one id maps to several, summarize over all of them. Where the crosswalk has dates, use the row
  in force at the cutoff.
- **Finding candidate links.** With a handful of datasets, compare every pair of identifier columns by
  value overlap and offer the best as Proposals. Rank them by name but don't exclude by name.

### What a Report shows for each link

One sentence, one small table and one lag chart. For example:

> **Orders to Baking, by `order_id`.** 94% of 10,000 orders have a bake. 99.6% of the links are in time
> order, where shuffled links give 50%. `site` agrees on 99.8% of links, where chance gives 25%.
> Consistent with tracing. The 600 orders with no bake are mostly from Leeds before March.

Every joined column's Lineage cites that link. Rows with no value are counted by reason: **no key**,
**no match**, **matched only after the cutoff**, or **the value itself is missing**. Today these four
look alike.

## Joining as of a point in time

The practice is consistent across the tools read:

- The latest value at or before each row's own time, with a limit on how old it may be [source: Feast,
  Azure ML]. `pandas.merge_asof` does this, with exact keys in `by`, and counts an equal time unless
  told not to [source: pandas].
- Relational feature tools apply a cutoff per row [source: Featuretools; OneBM]. RelBench gives each row
  its own seed time, and reports that some hand-made features leaked at first [source].

**When was the value known?** This is the gap "timestamps are true" leaves open:

- Feast by default checks only when the event happened, so a value corrected later can still come
  through. A separate option also checks when the row was created [source].
- Featuretools has a second time column for values known later than the row, such as a flight's delay
  [source].
- Azure ML has a stated delay between an event and its data arriving [source].

**Rules proposed:**

1. Each Target row has a cutoff: its outcome time, or an earlier time the user names.
2. Only rows strictly before the cutoff count. A tie can't be ordered, so it doesn't count.
3. Each dataset names its **known-at** column. The default is its event's end time, else its time. One
   column may have its own.
4. A date with no hour counts as known at the end of that day, unless the user says it is known at the
   start, as a planned roster is.
5. A row with no known-at time can't be used, and is counted. A dataset with no times at all is offered
   only if the user states its values are fixed beforehand, such as a product's weight.
6. The same rules apply with or without a key.
7. Never summarize the Target over other rows in the join. A past outcome needs its own known-at time.
8. Nothing in the join is learned from rows, so no Split part informs another.

Columns in the Target's own dataset have no time of their own, so rule 2 can't check them. Explore has
that gap today, and only the leakage audit looks at it. The Report should say so.

## Several events per Unit

**What the last value loses.** The Target was made to follow the hottest of four oven readings. On held
out orders the last reading explained 0.08 of its variance (R squared). Adding the mean, lowest and
highest gave 0.74 [measured, [`03/asof.py`](03/asof.py)]. The case is built to show the loss, so it says
the loss can be large, not how often.

| Practice | What it offers | Fit here |
|---|---|---|
| **Generated summaries.** Deep feature synthesis carries a parent's columns down and summarizes children, stacked over several tables, with the number of columns growing quickly with depth [source]. OneBM does the same along join paths, by data type [source] | Ordinary columns any model reads | **Yes**, one or two links deep |
| **Summarize, then join.** ARDA summarizes one-to-many tables first so the Target's rows aren't repeated or reweighted, then selects columns against injected noise [source] | The same, with a guard on false keeps | **Yes.** The noise guard belongs to tickets 01 and 09 |
| **Event logs.** XES gives an event the time it occurred [source]. One log follows one kind of case | Order and gaps | Summaries of them: time since, time between |
| **Object-centric logs.** OCEL 2.0 ties an event to any number of objects, objects to each other, and dates each attribute value [source] | The right picture of orders, batches and machines | **As the idea**: links between datasets, not one Unit key for all |
| **Sequence and graph models** | Can use what summaries drop | No: they need libraries the registry doesn't allow |

- Forcing everything onto one kind of case loses events, repeats events and invents an order between
  them [source: Adams 2022; van der Aalst, abstract only]. A single Unit key for a whole graph does this.
- How much does structure add? In Adams' one example, test error was 0.509 for a regression on a table,
  0.457 for sequences and 0.450 for graphs, against a baseline of 0.760 [source]. Most of the gain came
  from the table.
- In RelBench, a graph network beat or matched a data scientist's hand-made tables in 11 of 15 tasks
  [source]. So summaries leave something behind, and explore shouldn't claim otherwise.

**Offered from each number column:** last, mean, lowest and highest. For a category: last, and the
number of different values. For each dataset: the count, and the time since its last event. For a dataset with one row per key, only the
value itself. Each is a search option scored on Validation, as the working rules ask.

**No screen on the join.** One paper gives a rule to skip a joined table when there are at least about
20 Training rows for each of its rows [source: Kumar 2016]. ARDA found that rule cost small to moderate
accuracy as a filter, and did poorly alone [source]. Using it would break D03 and the working rules.

## When the data doesn't fit its Node

These raise questions. None proves an answer, and none was tested here [inferred]. Ticket 06 should
plant them.

**One dataset, several processes:**

- Time order or lags split by a column's level: all in order on line A, few on line B.
- Blocks of columns filled only for some levels, such as `rework_reason`.
- Lags with two separate humps, or coverage near 1 for one level and near 0 for another.
- Rows per Unit that differ sharply by level.

**One process, several datasets:**

- Two datasets whose keys barely overlap but together cover the Target's rows.
- Like columns under other names, or date ranges that meet, as when a system was replaced.

**What to do.** Say it as a question: "Baking holds rows of two kinds, by `line`. Read them apart?"
If accepted, `line` becomes part of the link's row filter, so each kind gets its own columns. The graph
isn't edited. Until then, use the dataset whole and offer the splitting column as a Predictor.

## The ways to join, compared

Memory is arithmetic for 1,000,000 Target rows, 5,000,000 events and 40 number columns of 8 bytes, on
top of what explore already holds. It isn't measured at that size.

| Option | Finds a pair across Nodes? | Events used | Extra memory | Main weakness |
|---|---|---|---|---|
| **A. Target's rows, plus as-of summaries** (recommended) | Yes | Summaries | About 200 MB for one link; 8 MB a column written one at a time; 320 MB if 40 are held at once | More columns to search |
| B. effects' Unit table as it is | Yes | Last value, count | About 400 MB, from its test's note of 400 bytes a Unit (five events, eleven columns) | One key for all, the last Target row per Unit, the faults above |
| C. A model per dataset, then blend | **No**, if the blend adds | All, separately | As explore today, one at a time | Misses what 0.6 is for |
| D. One row per event | Yes | All | 1.6 GB: **doesn't fit** | Reweights Units by their events |
| E. Sequence or graph model | Yes | All | Not known | Not allowed libraries |

- **Joining first or learning on each?** Join first. A sum of one model of Receiving and one of Baking
  can't hold "this grade matters only when the oven is hot" [inferred, by algebra]. Learning on each
  dataset is still useful beside it, to show what a Node adds alone.
- **Why not reuse B?** It keeps one row per Unit and the last Target row. Explore's rows are the
  Target's rows, with their own Split. Changing them would change today's results. One as-of reader
  should serve both, with effects moving to it in its own ticket.
- **How A stays small.** Put key code and time into one whole number, sort once, then look up each
  row's cutoff. This gave the same answers as `pandas.merge_asof` on the trial [measured].
- **Rows that share an upstream row.** 10,000 orders may draw on 320 batches. Orders of one batch can sit
  in both Training and Confirmation. Related rows across the parts count as leakage unless the claim is
  about data with that same dependence [source: Kapoor and Narayanan 2023]. Show the number of distinct
  upstream rows, resample by batch for that column's intervals, and say that the score is for known
  batches.
- **Preparation.** Each dataset was cleaned under its own Split, so an upstream choice could have read
  rows whose Units are in Confirmation [inferred]. It is likely small, but the Report should say it.

## One Node, one dataset stays simple

- The trigger is today's refusal: a join is considered only when no single Clean dataset holds the
  Target and every Predictor. Otherwise nothing is linked, asked, written or shown.
- That path runs the same code as now, so its output should pass the byte check.
- One dataset attached to several Nodes needs no join either.
- With a second dataset, the user sees one Proposal per link, already filled in with its evidence.
- No graph is needed for a join. Links are named by dataset and column.

## Worked examples

### 1. Staffing by site and day

| order | site | placed | | site | day | crew |
|---|---|---|---|---|---|---|
| A-01 | Leeds | 2 Jan 09:00 | | Leeds | 2 Jan | 12 |
| A-02 | York | 2 Jan 10:00 | | York | 2 Jan | 31 |

- **Today:** staffing has no Unit key, so both orders take the day's last row, 31. The user is warned.
- **Proposed:** link on `site`, as of the cutoff. If the roster is known at the start of the day, A-01
  gets 12 and A-02 gets 31. If it is the day's actual count, both get 1 January's.
- In the trial with ten sites, the joined crew's correlation with the Target was 0.93 on site and time,
  and 0.03 by day alone [measured].

### 2. Several bakes of one order, one after the outcome

| order | baked | temp | | order | shipped (cutoff) |
|---|---|---|---|---|---|
| A-01 | 1 Jan 08:00 | 200 | | A-01 | 2 Jan 12:00 |
| A-01 | 1 Jan 09:00 | 290 | | | |
| A-01 | 1 Jan 10:00 | 201 | | | |
| A-01 | 5 Jan 08:00 | 180 | | | |

- **Today:** `temp` is 201. The 5 January bake is left out and counted.
- **Proposed:** last 201, highest 290, lowest 200, mean 230.3, count 3, 26 hours since the last. The
  5 January bake is still left out. If many orders have one, the key may be reused, or Baking may also
  hold rework, and the Report asks.

### 3. The same ids, written two ways

| Orders | Baking |
|---|---|
| `A-01` | `a-1` |
| `A-02` | `a-2` |

- **Today:** no match. `bake: happened` is no for both orders, and nothing warns.
- **Proposed:** coverage is 0%, or 100% after ignoring case and leading zeros, with no two ids becoming
  one. Links would be 100% in order. The respelling is a Proposal. If refused, the columns are missing
  because of **no match**, and `happened` is missing, never "no".

## What I could not determine

- How often real keys fail, and which way. That needs the user's data.
- What counts as enough coverage or agreement. I found no source for a general cutoff and propose none:
  show the measure beside chance and let Validation score the columns.
- Whether the signs of mixed processes work, and how often they mislead. Ticket 06.
- How many false finds the extra columns bring, and what they cost explore's run time. Tickets 01, 06
  and 09.
- Memory and time at full size. The trial held 10,000 orders.
- Where in a run the Derived set is written, since a run's join must exist before its models. Ticket 08.

## Sources

Opened and read, in the parts used:

- pandas, `merge_asof`, 3.1.2: https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html
- Featuretools, Handling Time: https://featuretools.alteryx.com/en/stable/getting_started/handling_time.html
- Feast, Point-in-time joins: https://docs.feast.dev/getting-started/concepts/point-in-time-joins
- Azure ML, point-in-time join: https://learn.microsoft.com/en-us/azure/machine-learning/offline-retrieval-point-in-time-join-concepts
- Kanter and Veeramachaneni 2015, Deep Feature Synthesis: https://groups.csail.mit.edu/EVO-DesignOpt/groupWebSite/uploads/Site/DSAA_DSM_2015.pdf
- Lam and others 2017, OneBM: https://arxiv.org/pdf/1706.00327
- Chepurko and others 2020, ARDA: https://arxiv.org/pdf/2003.09758
- Kumar and others 2016, To Join or Not to Join: https://adalabucsd.github.io/papers/2016_Hamlet_SIGMOD.pdf
- Robinson and others 2024, RelBench: https://arxiv.org/pdf/2407.20060
- Rostin and others 2009, foreign key discovery: https://hpi.de/oldsite/fileadmin/user_upload/fachgebiete/naumann/publications/2009/WebDB09_crc.pdf
- Measuring Approximate Functional Dependencies (the AFD study): https://arxiv.org/pdf/2312.06296
- Fellegi and Sunter 1969, a scan: https://www.cs.cornell.edu/~shmat/courses/cs6434/fellegi-sunter.pdf
- Harron and others 2017, evaluating linkage quality, PMC5837697 through Europe PMC: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5837697/fullTextXML
- Kapoor and Narayanan 2023, leakage: https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856/
- OCEL 2.0 specification: https://arxiv.org/pdf/2403.01975
- Adams and others 2022, features from object-centric data: https://arxiv.org/pdf/2209.01219
- XES time extension: http://www.xes-standard.org/time.xesext

Abstract only: van der Aalst 2019, divergence and convergence:
https://easychair.org/publications/preprint/L9zW

Could not open, so not relied on: the IEEE 1849 text of XES; Huhtala and others 1999 (TANE); and
Suriadi and others 2017 on faults in event logs, which ticket 06 may want for its planted faults.
