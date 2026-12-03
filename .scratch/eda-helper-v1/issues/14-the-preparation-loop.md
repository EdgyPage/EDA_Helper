# The loop: Proposals, Decisions and the Run file

Type: grilling
Status: resolved
Blocked by: 07, 19, 23, 26

## Question

HITL. The shape of one iteration in Preparation and Analysis: what the Run file (a plain Python dict) holds; how a Proposal is shown in the Report with its evidence; how the user writes a Decision (accept, change, reject) and where it's kept; what a re-run redoes versus reads from cache (ticket 07); the "take every Proposal" shortcut; and what Preparation exports with the Clean dataset (format, and the Decision record that travels with it). Settle the words in `CONTEXT.md` as they come.

## Comments

2026-12-03, the user (Q27): the Run file is no longer a plain Python dict. Each run has one
Run file, edited and run directly by its Workflow's notebook, and read by the offline HTML
control dashboard, which exports an edit the notebook reads and runs. Both ways stay for now.
Settle here how Proposals and Decisions live in that file so both editors keep it valid, and
its format (both Python's standard library and plain JavaScript must read and write it).

2026-12-03, the user: The Decision record is the Predictor's lineage: how each step of it is stored in the Run file, carried into the Clean dataset, and read back by later runs.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Memory:
- Two passes over the CSVs (a string profile, then convert-and-cache).
- The cache lives in the Study folder and is kept between runs.
- Available memory is read at start and sizes the chunks.
- Exact quantiles by default.
- Dates stored at one-second resolution.
- numpy's thread count set before import, with a warning if numpy was already imported.

2026-12-03, the user (round 3): "make sure we introduce checkpoints somewhere to
backup work for longer runs or fractured workflows." Settle here how each step saves its
work and how a run resumes. Also settle research 26's open questions 2-11 on the Split.

2026-12-03, the user (round 4): (Q88) "assume maybe two years at most for now with
seasonality in month to month and week to week periods during busy times". (Q90) "periods
might be day over day eg weekend vs weekday traffic". All else good (Q89, Q91-Q100).

## Answer

Settled with the user, 2026-12-03 (Q88-Q100), on research 26's findings.

**The Split** (method `auto`, Target-blind, seeded, versioned in its name):
- **History** (Q88): assume at most two years, seasonal month to month and week to week in
  busy times. `auto` therefore usually takes the blocked shape: whole weeks held out within
  each month-of-year at 60/20/20, so every part sees every month, busy ones included; the
  Report says its Confirmation score is likely better than a forecast of a new season would
  be. With three or more years it splits forward by whole years; with no date, Units are
  shuffled within Segments.
- **Long-lived Units** (Q89): the Confirmation score answers "known locations next season"
  (or, in the blocked shape, "held-out weeks at known locations"); "new locations" only when
  the Run file sets `hold_out_units`.
- **Block and buffer** (Q90): the week is never cut, so weekdays and weekends stay together
  in one part; 2 days dropped from fit on each side of a held-out week (about 23% of
  Training rows, stated), 7 days before each forward cut; each Target's autocorrelation shown
  as evidence. Day-over-day Periods (weekend against weekday) are recorded on ticket 20.
- **Floors and weights** (Q91): at least 100 rows and 5 Units per Segment in the Validation
  and Confirmation parts where the Segment has them; overall scores weighted to the real
  Segment mix, unweighted kept in the Artifact.
- **Redraws** (Q92) only under the rule written beforehand (every floor met, every
  standardized difference at most 0.1, at most 20 draws), the count reported.
- **Options** (Q93): cluster strata only when named; twinning after v1. The Run file's
  `split` entry takes research 26's option table (§13).
- **A new season** (Q94): a forward split extends (the new year becomes Confirmation, the
  old Confirmation joins Validation); other shapes are redrawn as a new split version.
- **Leads** (Q95): with under 3 years, a Lead's "persisted into later data" check is marked
  "not testable with this much history", and the Lead shows as partial.

**Proposals, Decisions and checkpoints:**
- **In the Run file** (Q96): a `proposals` list the Toolbox writes (stable id such as
  `type:order_date`, step, column, the change, evidence summary, Artifact links) and a
  `decisions` map the user writes, keyed by Proposal id (accept, change or reject; the new
  value; reason; date). A Proposal whose evidence changes enough to change it marks its old
  Decision stale, and it is asked again.
- **Checkpoints** (Q97): each step saves what it made in the run folder with a fingerprint of
  its inputs (data versions, the Run file sections it reads, the Toolbox version). A re-run
  skips each step whose fingerprint matches and redoes the first changed step and all after
  it; long steps checkpoint after each Target and model. A run that crashes or stops at a
  Decision resumes there, and the notebook's first cell prints how far it got. Each Clean
  dataset's column cache is kept in the Study.
- **Bulk accept** (Q98): `accept_all()` writes "accepted in bulk" Decisions; the Lineage
  marks them and the Report says how many.
- **In the Report** (Q99): read-only; each Proposal with its evidence, id and Decision, open
  ones flagged; answered in the Dashboard or the notebook.
- **prepare's export** (Q100): `clean-<dataset>-<n>/` holds one `.npy` per column (cast and
  transformed both), `levels.json` per categorical, a `part` column for the Split,
  `lineage.json` (every column's steps back to its Raw data columns, with reason, Artifact,
  Decision id, and each Cleaning script's hash), `profile.json`, and a copy of the Run file
  that made it. No Parquet; `to_csv()` writes it out for use elsewhere.
