# Beginner reader: ticket 39, the Causal graph's panel and the Run plan

2026-12-04, `.claude/agents/beginner-reader.md` on Opus, reading the new parts of
`eda_helper/dashboard.html` as first written (uncommitted): the "Clean datasets' columns" panel,
"The Run plan" panel and "The Causal graph" panel, from BODY and the sentences in the page's
scripts. It advises only; what changed is in the ticket's Comments. (The agent can't write
files; this is its report as it returned it, shortened.)

## Stops, most costly first

1. **Stuck.** "A new Node goes at the right-hand end": the page also says the last Node holds
   the Target, so a Node added after the Target's takes its place, and nothing says so.
2. **Stuck.** The side panel's two lists: "Columns whose influence on the Target to estimate"
   doesn't parse; "held fixed beside them. Its other columns are left out" leaves "beside what"
   and "out of what" open.
3. **Reread, close to stuck.** What ticking Predictor does (offered to every Target but itself;
   held in the page until a Target is ticked); the column headed Type, labelled "kind" and
   showing "No tag"; "only its name and its roles go into the Run file", though a tag does too.
4. **Stuck.** "To start a new graph, choose none": every graph shares one version sequence, so
   choosing none when causal-graph-1 exists saves a second 1.
5. **Reread.** The Period column refusal's "a column of a Period set (a Derived set a periods
   run wrote …)": "Period set" isn't in CONTEXT.md.
6. **Reread.** "the run's own Run plan has this shape, with no counts": whose plan is the table
   on the page? "Every check the Run file allows passed" reads like permission.

## Smaller stops

- "the type prepare gave each column": "prepare" reads as a verb.
- "For each Clean dataset you need": need for what?
- "type it categorical in prepare" against the tag box's "category".
- "Warning, so its Decision needs your reason": "its" has no clear referent.
- The raw id `table:run-plan` shown as a label and in bold.
- Whether the plan the run made is stale after the roles are edited.
- "each also says so under its name": the last Node says "the Target's Node" even when dashed.
- "Write the version to save as as a whole number": the doubled "as".
- "Fix this before saving, which the Toolbox would refuse": "which" is ambiguous.
- `Renamed "A" "B".`: missing "to".
- "leaving it as it is": which file?
- "Move it … keeping its name": no warning that a browser may add "(1)", which the Toolbox
  refuses.
- "attach the Clean dataset that holds the Target": which column is the Target?
- "adjustment set" and "Benjamini-Hochberg" in the effects plan's "What it makes" (run_plan.py)
  are past Green Belt level, with no pointer to the Statistics guide.
