# The loop: Proposals, Decisions and the Run file

Type: grilling
Status: open
Blocked by: 07, 19, 23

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
