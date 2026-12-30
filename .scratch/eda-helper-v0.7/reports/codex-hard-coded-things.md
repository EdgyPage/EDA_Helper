# What is hard-coded in Codex's searches, and what it changes

**A running document,** started 2026-12-30 at the user's word: "Call out any weird hard coded things you see in the Codex versions that affects the run logic in a running document you can give me after the refactor." It is added to as the refactor (40, 52) and the builds after it read more of the code. It goes to the user when 52 is merged.

Read on `research/v07-transfer` at `85c054f7`. Short names below:

- **the loop:** `.scratch/eda-helper-v0.7/research/joint-search/loop/`, the one that caught 94.1 on its own tables
- **the first search:** `.scratch/eda-helper-v0.7/research/joint-search/`
- **the guided search:** `.scratch/guided-search-research/research/`
- **the delivery graph:** `freight_graph.py` and `freight_nodes.py`, in the guided search's folder

A fixed number isn't wrong by itself: ours has some too (last section). What matters is a number that was right only because the test tables were made with it, or one that a user would never see.

## 1. The answer is built into the search

These make a search look better on its own tables than it would be on others.

| What | Where | What it does |
|---|---|---|
| **Break places at the 30th, 50th, 70th, 85th and 95th percentiles only** | `terms.py:10` | No other place is ever tried. The tables plant their breaks at the 70th (bend, jump, the bend in a ratio) and the 96th (late bend) |
| **A bend in a ratio is tried at the 70th alone** | `terms.py:68` | The tables with a ratio that bends plant it at the 70th |
| **Slopes are pulled towards exactly +1 or -1** | guided search, `scale_search.py:182` | Each column is first divided by its typical size (`scale_units.py`). In its own tables that makes every true slope exactly 1 or -1, so the pull is towards the answer. The pull is worth 12 rows, so it matters most in small groups |
| **The planted bends are offered as ready-made columns** | first search, `study.py:63-80` | `rate - 1.6` and `load - 0.7` are among the 12 columns on offer, and are the very ones the Target is made from |
| **Cuts on load include 0.5 and 0.85** | first search, `study.py:13` and `:123` | The tables switch their driver at 0.5 and at 0.85. The list is otherwise in tenths, so 0.85 was put in |
| **The menu of shapes is the list of test cases** | guided search, `scale_search.py` (main, power, pair, gate, nested), `manifest.json` ("atoms") | One template for each kind of table it was tested on, two of them with a sign that flips |
| **The delivery graph is given the right columns** | `freight_nodes.py:16` | Its small models use the log of slack and of volume, which are what the generator makes delays from |

**How much the break places matter, measured on 2026-12-30.** The loop as written, and with its places moved to 20, 40, 60, 80 and 90, and 55 for a ratio. 12 new tables of each kind, 5,000 rows, percent of the signal caught:

| Table | As written | Moved | Change |
|---|---|---|---|
| Late bend, planted at 96 | 91.1 | 82.9 | **-8.2** |
| Jump, at 70 | 96.6 | 89.3 | **-7.3** |
| Layered, two bends and a flag | 90.8 | 87.7 | **-3.1** |
| Bend, at 70 | 97.4 | 95.4 | **-2.0** |
| A ratio that bends in half the stores, at 70 | 92.8 | 92.1 | -0.6 |
| Log, no break | 97.5 | 97.7 | +0.2 |
| Two kinds of store, no break | 97.3 | 97.3 | 0.0 |

So its published score is several points higher on tables with breaks than it would be on breaks planted elsewhere. Codex did try 19 places (`guard.py`, "dense") and found it as good or better, but the 94.1 uses the five.

## 2. A silent limit that changes the answer

| What | Where | What it does |
|---|---|---|
| **Only the first eight number columns can form ratios** | `terms.py:64` | By their position in the table. Moving the two that matter to the end dropped it from 96.4 to 82.6. Codex found this itself |
| **At most four changes** (the path is built to six) | `funnel.py:139`, `measure_loop.py:56` | With six real effects it caught 64, and 98 with eight allowed |
| Two terms and two splits fitted a turn | `funnel.py:90`, `:101` | The rest are ranked and never tried that turn |
| A split is ranked by the slopes of the columns and of the top two terms only | `proposals.py:117` | A split that matters to a third term isn't seen |
| **A hidden split needs a yes/no column beside a category of three or more** | `proposals.py:74`, `:78` | Two yes/no columns that matter only together are never found: about 0 caught |
| 80 rows, 80 Units, and 10 of the rarer outcome in each part | `funnel.py:37` | A group of 1.5% isn't given a model, and nothing says so |
| A zero gets a flag of its own only from 2% of rows | `terms.py:59` | |

## 3. Rules a user wouldn't expect

- **A column that is always above zero is offered as its log alone,** never as it is (guided search, `scale_search.py:81`). Most warehouse columns are always above zero.
- **Missing numbers become the median,** with a flag beside them (`terms.py`). A break or a ratio then reads the median as a real value.
- **A model that fails its last check is replaced by the plain average,** and its published score is that (`measure_loop.py`, `confirm`). One unlucky check turns 95 into 0.
- **That check needs every Unit to have the same number of rows** (`measure_loop.py:33`). It can't run on real data with uneven Units.
- **Yes/no Targets are chosen by squared error,** and in the first search they are fitted by a straight line cut off at 0 and 1 (`search.py:55`).
- **Penalties are fixed numbers:** a ridge of 0.05 for a number and 1 for yes/no (`funnel.py:14`), 5 and 250 in the first search, 8 in the delivery graph, and prices of 2, 5, 6, 9 and 14 by kind of template in the guided search. None follows the rows, the noise or the units of the Target.
- **"Both sides differ" is decided by a ratio of 0.6** between two scores (`proposals.py:89`), with no test.

## 4. Tied to one example

- **The delivery graph is written in the code:** dispatch and transit lead to delivery (`freight_graph.py:15`), exactly 20 columns (`:109`), the carrier in columns 14 and 15 (`:51`), and three carriers by name, Aspen, Birch and Cedar (`freight_nodes.py:13`). It can't take another graph.
- Dispatch and transit are taken as independent, which costs up to 8 points where they aren't ([the review](../research/04-review-of-codex-s-work.md#tried-on-seeds-of-ours)).

## 5. The method that was reported isn't one you can call

The guarded loop that its later tables use exists only as a patch over the first one while a test runs (`unittest.mock.patch` in `guard.py:62` and `stress.py:136`). Imported normally, the loop runs without the guard.

## What we do instead

| Theirs | Ours |
|---|---|
| Five fixed break places | 24 places spread over the rows, then moved to where they fit best, with an interval (03) |
| Pairs from the first eight columns | Every pair, scored cheaply, and a few fitted (28). Moving the columns changed nothing in 16 of 16 tables (41) |
| Four changes | It goes on while something is proven missing (03, 41) |
| Slopes pulled to 1 | No pull towards any value but 0 |
| Failing the check publishes the average | The winner is fixed before, and the check is reported beside it |
| A graph in the code | The user's own graph, from its file (42) |

**Not solved by ours either:** two or three flags that only matter together. 46's tables plant them.

## Fixed numbers of our own, to look at the same way

Ours were tuned on our tables too, so they get the same suspicion: 24 places, at least 30 Units in a stretch and 60 in a part, 04's trigger at 20%, a charge of 2 for each constant, six columns tried for a split, seven powers in the ladder, and 40 yeses. Before 19, each is moved on 46's open tables, as Codex's were above, and what it costs is written here.

## Log

- 2026-12-30: started. Read whole: the loop, the first search's `search.py` and `study.py`, `scale_search.py`, `scale_units.py`, `matched_search.py`, `health_fit.py`, `freight_graph.py`, `freight_nodes.py`. In part: `discovery.py`, `wave_*.py`, `tools/model_paths/`. The break places were moved and measured.
- 2026-12-30: **where Codex's loop was right and ours wrong.** It starts from a model on every column and only adds to it. On real data whose columns repeat each other that held up, where our search kept nothing. 51 takes the idea in another form. On seven real tables ours is now level or ahead on four. The loop is ahead on `anes96` (-6.1% against -4.6%), Wisconsin (0.0 against +0.7) and `randhie` (0.0 against +0.4).
- 2026-12-30, from 46: **our own numbers were moved, each alone, halved and doubled,** on 63 of 46's open tables. The dearest is the charge at 4 (-2.3 points, -6.2 to +0.4), then 80 yeses in place of 40 (-1.7, -5.2 to 0.0) and 4 powers in place of 7 (-0.4). Places, Units, the trigger and the columns tried cost nothing either way. On the same tables Codex's break places cost it nothing when moved
  (+0.4, -0.1 to +1.0), since these breaks weren't planted where it looks.
