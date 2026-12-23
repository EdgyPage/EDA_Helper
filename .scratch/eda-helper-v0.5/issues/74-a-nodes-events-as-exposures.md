# 74: A Node's events can be read in an effects run

Type: task
Status: resolved
Blocked by: none

## What to build

[D37](../decisions.md#d37---effects-keeps-the-event-counts-and-a-run-can-read-them), from v1-21's
Q69. `units.unit_table_of` builds, for each Node with a Unit key, `count` (how many events the Unit
had there) and `happened` (whether it had any), and can work out a duration from start and end
times. No effects step reads the first two, and nothing passes the start and end columns. Connect
them, so a person can ask "does passing this step more often, or for longer, change the Target?".

- **Where they are offered.** In an effects run the drawn graph is the Decision, naming each Node's
  columns. So the offer is made there: a Node with a Unit key can name its event count, whether an
  event happened, and, where its dataset has a start and an end time, the hours between them, the
  same way it names a measured column. The Dashboard's graph page offers them, and a graph written
  by hand can name them.
- **What stays the same.** A run whose graphs name none of them gives the same output, byte for
  byte. Nothing is read that no graph names: don't build a column nobody asked for.
- **What they mean.** Only events before the Unit's outcome count, as for every other column. A Unit
  with no event at the Node has a count of 0 and "no" for happened. It has no duration, which is
  missing and not 0. Several events: say which one the duration reads, or how they are combined, in
  the Lineage, following how the Node's other columns are reduced to one row a Unit.
- **What the Report says.** The claims name them in plain words ("each further visit to Inspection",
  "having been to Rework"), with their Lineage, and warn where happened is the same for nearly every
  Unit, so there is little to compare. A count and whether it happened are one exposure told two
  ways: naming both on one Node is refused or explained, never estimated as if independent.

If the graph file's format can't name a made column without a new version of it, say so in the
Comments with the smallest change that can, and build that.

## Files

- `eda_helper/units.py`, `graph.py`, `steps_effects.py`, `effects_models.py` and the effects Report
  writers, as needed.
- The Dashboard's graph page (`dashboard.py`) and its generated file.
- `tests/toolbox/test_units.py`, `test_graph.py`, `test_steps_effects.py`, the effects Report's
  tests and the Dashboard's graph tests.
- The Statistics guide's or docs' page on drawing a graph, the Copilot file that explains graphs,
  `CONTEXT.md` if a word is new, `CHANGES.md`, and this ticket.

## Done when

- On a small planted Study, a graph that names a Node's count recovers the planted effect of one
  more event, one naming happened its effect, and one naming the duration the effect of an hour.
- Events after the outcome never count. The Unit table's memory stays within its scaling test.
- The byte check is the same for every Workflow.
- No code that makes these columns is left unread.
- The beginner reader has read the offer and a claim, and its report is linked here.

## Comments

- 2026-12-23, maintainer. Built beside 73, which edits `run_file.py`, `rules.json` and the
  Dashboard's Run file pages: change only the Dashboard's graph page.
- 2026-12-23, tests phase. Tests in `test_units.py`, `test_graph.py`, `test_effects_models.py`,
  `test_steps_effects.py`, `test_report_effects.py` (both over one planted Study,
  `make_events_study`) and `test_dashboard_graph_and_plan.py`, at the seam of the names a Node
  lists: `columns` and `exposures` name "<Node>: count", "<Node>: happened" or "<Node>: duration
  in hours" as they name a measured column, so the graph's file needs no new version, and
  `NodeEvents.columns` takes the same names. The tests also fix these:
  - naming both count and happened on one Node, naming either or a duration on a Node with no
    Unit key, and naming one on the last Node are refused by `check_causal_graph`;
  - a duration needs a start and an end time attached, and is refused with only one;
  - a count's or a duration's contrast is one more visit or hour, so a count most Units share is
    still estimated;
  - the names come from `rules.json`'s `graph.event_columns`, which the page's script reads.
  Left to the build: which attached date columns are the start and the end (the order the
  dataset lists them can put the end first), renaming a Node on the page (its made names hold
  the old name), and the page's new refusals in `graph_file_cases`, from the Node.js harness.
  `rules.json`'s `graph` section, outside Files, has to hold the names and the new refusals'
  sentences; 73 edits other sections of that file.
- 2026-12-23, implement phase. Built at the tests' seam, with no new graph file version:
  `graph.py` names and checks the made columns, `units.py` makes only those named, and the
  claims, notes and finding words name them plainly. Choices left open: a duration needs exactly
  two date columns attached, and the start is the one that comes first on more of the events;
  a duration spans first start to last end, gaps between events included, and says so in the
  Lineage; naming it also leaves out events that end after the outcome; a count or duration moves
  by one from the median (kept within the data where its range allows), which a yes/no Target's
  claim states; "nearly every Unit" is under 5% on one side; the Bayesian network reads the made
  columns too; renaming a Node on the page renames them. Three refusals added to
  `graph_file_cases`, their sentences read from the page in Node.js 22.
- 2026-12-23, routine edits outside Files: `rules.json`'s `graph` section (names and refusals);
  `dashboard.html` and `guide.html` regenerated. The Copilot file on graphs was at its 9,000
  characters, so its wording was tightened to fit the offer, with no rule or step taken out.
- 2026-12-23, review-fix phase, Rows for the one-function table:

  | Task | The one function |
  |---|---|
  | The names of the columns a Node's events can make, by what each holds | `graph.event_columns_of` (0.5's 74) |
  | Which of some columns are made from a Node's events | `graph.event_columns_among` (0.5's 74) |
  | What a graph's column holds where it is made from a Node's events | `graph.event_column_named` (0.5's 74) |
  | How a claim says a column made from events moves | `graph.event_step_text` (0.5's 74) |
  | A graph's column as a sentence names it, measured or made from events | `graph.column_text` (0.5's 74) |
- Review-fix phase, fixed: `made` now has one name per meaning (`event_column`, `from_events`),
  and the filter written five times is `graph.event_columns_among`. `FEWEST_SHARE_UNLIKE` is
  `LEAST_SHARE_ON_EACH_SIDE` and `_one_more_of` is `_one_step_contrast_of`. A column made from
  events that is the same for every Unit, the exposure or held fixed, is refused in plain words,
  hours included (before, happened reached the fit and was refused by its column's name). The
  guide, `CHANGES.md`, the Copilot file and the Dashboard say that naming a duration leaves an
  event that hadn't ended by the outcome out of all the Node's columns, so its other estimates
  can move. `CONTEXT.md` gains **Visit**. The Copilot file's W1 steps 5 and 9 state their
  conditions and the rename; wording elsewhere in it was shortened to stay within 9,000.
- Review-fix phase, recorded: a dataset's own column named as the Node's events would be, such
  as "Picking: count", is refused, where before it was read as measured, since the graph can't
  say which is meant. It has a test now.
- Review-fix phase, declined: one record per kind in place of the tables keyed by what a column
  holds. The kinds are three, D37 names them all, and each table sits with the module that uses
  it (words in `graph`, types in `steps_effects`), so a record would carry fields across them.
- Review-fix phase, declined: leaving out unended events only for the duration. `units`
  already counted an event by its end wherever an end is named, and one Node's columns read from
  different events would be harder to explain, so the effect is told instead.
- Review-fix phase, left to the finish phase: the byte check's result and the beginner reader's
  report.
- 2026-12-23, wording phase: the beginner reader's report is
  [reports/74-beginner-reader.md](../reports/74-beginner-reader.md), saved verbatim but for its
  worktree path, written `<user folder>`. Fixed: the guide, `CHANGES.md` and the Dashboard say
  the time between events is included (stop 2, not the claim's own words); the refusals say
  first start to last end, and "untick or remove that name" (4); the caption says what each kind
  moves by, and no longer parts "But" from its contrast (6); the guide's paragraph is one bullet
  a column (7), and says where the step starts (8) and which name tables use (13); the
  Dashboard's help is two paragraphs (10); the Copilot file says what each name means (11;
  C1 still points to R7, two sections up, since the file is at its 9,000 characters); "or no Unit has one" (12); "the same change" (15); `CHANGES.md`'s
  sentence (16). Left, since they change a claim or what the Toolbox does: 1, the claim in 2,
  3, 5, 9 and 14.
- Wording phase, routine edits outside Files: `rules.json`'s two event refusals, their
  expectations in `test_dashboard_graph_and_plan.py`, `dashboard.html` and `guide.html`.
- 2026-12-23, finish phase, the byte check:
  [30b285a against 675d4b6](../../byte-check/30b285a-675d4b6.md), 10 of 3,002 files differ, so
  "Done when"'s "the same for every Workflow" isn't met to the letter. Nine are the run folders'
  copies of the Dashboard, whose page now holds the offer. The tenth is effects' `library.html`,
  whose first difference is the guide's new bullet, which that page shows. Every other Report
  page and every Data packet is byte-equal. The result file shows each file's first difference
  only, so anything further down those ten files wasn't seen.
- 2026-12-23, finish phase: the Unit table's two scaling tests in `test_units.py` (time as
  datasets are joined, memory per Unit) pass. No other test was run here; the workflow's suite
  passed before this phase. The reader's stops 1, 2 (the claim's words), 3, 5, 9 and 14 stay open
  for the user.
