# A Run plan before the suite: check the run's columns against a CSV snippet

Type: grilling
Status: resolved
Blocked by:

## Question

HITL. Before a run spends its time on the full suite, how does the user see what it will
produce, and how are wrong choices of column caught first? Say what the Dashboard reads (a
CSV snippet: its header and a few rows), what it lists (the columns, the role each plays, and
the Report's sections and Segments that follow from them), which checks catch a wrong choice
(an identifier used to group, a continuous column used as a category, groups below the
floors, a Period column that isn't a date), whether the Toolbox computes those checks or the
page does, and whether the suite waits on a Decision about the plan. Settle the words in
`CONTEXT.md`: the outline itself, and a column the user groups by.

Builds on the Dashboard (ticket 19), Types inferred from strings (ticket 15), Segments
(ticket 25), the floors of Informative, Segment-aware splits (ticket 26), the Types form
(ticket 28) and the public names (ticket 16).

## Comments

2026-12-03, the user, raising it: "let's add requirements to preview the data report and/or
data segments using categorical variables inside the html config file to prevent erroneous
full suite analyses against improper axes. expect a csv snippet, pull the headers, and
outline what the outputs will be along defined columns. perhaps I want to group all unqiue
sites and find performance based on periods, for example."

2026-12-03, the user (Q126-Q131): "accept all".

## Answer

Settled with the user, 2026-12-03 (Q126-Q131).

- **The words** (Q126): the **Run plan** is the list of what a run will make, made before it
  runs; a **Grouping column** is a category column each of whose values makes one naive
  Segment, such as `site` (ticket 25's "cluster columns"). Both are in `CONTEXT.md`.
- **What the Dashboard reads** (Q127): a `.csv` file picked or text pasted; the header row
  and up to 20 rows, shown as example values. The page infers no types: it shows the Types
  form's types where prepare has written one, and otherwise the user tags each column
  category, number or date as a provisional hint that prepare's Proposals still decide. The
  snippet's rows stay in the page; the Run file keeps only column names and their roles.
- **What the Run plan shows** (Q128): the Report's own contents rail, by Target, then each
  Grouping column and Period, each section listing the Artifacts it will make (for example:
  Target `revenue`, by `site` × Period, models ranked per Segment, gaps as dots, Leads).
  Before prepare, from the header alone, it shows the shape with no counts; after prepare,
  it shows rows, Units and distinct values per group from the profile, and how many
  test-grid cells and models each section will run.
- **The checks** (Q129). Refuse: a Grouping column that is an identifier (distinct values
  near the row count) or the Unit key; a Grouping column that is the Target or that prepare
  marked as made from it; a Period column that is neither a date nor a Period set. Warn: a
  number column used as a category; more than 50 levels (top-N plus "Other" offered); groups
  below the floors of 100 rows and 5 Units (they use the overall model, ticket 25); one
  level holding over 95% of the rows.
- **Where the checks run** (Q130): in the Toolbox. The first step of explore, periods and
  effects writes the Run plan as a Proposal with its checks and counts; the Dashboard draws
  it, plus the shape-only plan it builds from the snippet's header. The Run plan is an
  Artifact, so there is no new public name.
- **The gate** (Q131): no suite step runs until the Run plan's Proposal has a Decision.
  `accept_all` accepts a plan whose checks all pass, never one with a Refuse; a Warn takes a
  Decision with a reason, recorded in the test ledger.
