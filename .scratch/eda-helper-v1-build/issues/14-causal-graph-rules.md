# Causal graph rules

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/graph.py`, in pure Python: a Causal graph as Nodes (each a named business quantity
with its attached datasets, the columns that measure it and its Unit key if any, the last Node
holding the Target) and edges; reading and writing `causal-graph-<n>.json`; refusing a cycle;
d-separation; Pearl's backdoor check; Henckel et al.'s O-set as the adjustment set, cross-
checked by a minimal set; the independences a graph implies (one per unjoined pair, given both
Nodes' parents) for ticket 15 to test; matching a Node across graphs by name. Columns from the
same Node are left out of adjustment unless marked as recorded before the exposure. A Node for
a cause that can't be measured is drawable; when it blocks every valid adjustment set, the
result says the effect can't be estimated and why. A Calendar Node is proposed, never added.

## Files

- `eda_helper/graph.py`
- `tests/toolbox/test_graph.py`
- `docs/guide/` the adjustment-set Idea is ticket 25's; none here

## Implements

v1-22 (backdoor, O-set, minimal set, d-separation in ~70 lines of pure Python; collider and
M-bias cases); v1-19 Q60 (a Node; a cycle refused as drawn); v1-21 Q39 comment (unmeasurable
Nodes and when an effect can't be estimated), Accept B (same-Node columns, a Calendar Node
proposed), Q68 (graphs matched by name, never composed), Q79 (implied independences); v1-23
Q46 (versioned graph files).

## Done when

- Tests hold on the textbook graphs (confounder, mediator, collider, M-bias, a chain of five
  Nodes): the adjustment sets, d-separation answers, a refused cycle, the implied independences,
  and an effect blocked by an unmeasured Node.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Its refusal and "can't be
  estimated" messages are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (the tests were red on the stub, which failed to import, then
green). There are 66 tests in `tests/toolbox/test_graph.py`, all on graphs the test makes.

- **`eda_helper/graph.py`, in pure Python.** It holds `Node`, `AttachedDataset`, `CausalGraph`,
  `AdjustmentSet` and `ImpliedIndependence` as keyword dataclasses, as `records.py` does, plus:
  - `check_causal_graph`, which refuses a loop and names it (Kahn's sort, then a walk back
    through causes: "A → B → C → A"). It also refuses a Node or an edge drawn twice, an edge to
    a Node not drawn, an edge out of the last Node (the Target's), a last Node that can't be
    measured, a measured Node with no columns, an unmeasured Node with datasets, and an
    exposure or "recorded before" column the Node doesn't hold;
  - `read_causal_graph(study_folder, version)` and `write_causal_graph(graph, study_folder)`
    for `causal-graph-<n>.json`: JSON in a fixed key order with two-space indents, as
    `JSON.stringify(values, null, 2)` writes it. The file is checked on read and on write and
    is never overwritten (it is opened with "x");
  - `is_d_separated`, through the moral graph of the ancestors (Lauritzen et al. 1990);
  - `is_valid_adjustment`, Pearl's backdoor check;
  - `adjustment_set`, which returns the O-set (Henckel et al. 2022) cross-checked by a minimal
    set pruned to no change (Tian, Paz and Pearl 1998). It returns their columns, and leaves
    out the exposure's own Node's columns unless they are in `recorded_before_exposure`;
  - `implied_independences`, one for each unjoined pair given both Nodes' parents (Shipley's
    basis set);
  - `calendar_node_proposals`, a `Proposal` that never changes the graph;
  - `nodes_matched_by_name`.
- **Unmeasurable Nodes.** When the O-set needs a Node that can't be measured, the measured
  stand-in set (the measured ancestors of the exposure's Node and the Target's Node, with the
  exposure's descendants taken out) is used whenever any valid set of measured Nodes exists
  (van der Zander, Liśkiewicz and Textor 2019), and a note says so. When none exists,
  `why_not_estimable` says the effect can't be estimated. It names only the unmeasured Nodes
  that block, and says what to measure.
- **Shown by:** the textbook graphs. These are the confounder, the mediator, the collider (and
  its descendant), M-bias (O-set {B}, minimal set empty, {M} invalid) and a chain of five
  (six implied independences, each set of parents named). They also include research v1-22's
  graph, with O(A,T) = {C,R}, O(B,T) = {A,C,R} and minimal {A,C}. Every adjustment set found
  passes the backdoor check, and every implied independence is d-separated in its own graph.
  Further tests cover an effect blocked by an unmeasured confounder, a measured Node standing
  in for an unmeasured one, refused loops, the file's round trip, and the refusals. The
  spec reviewer separately checked 1,500 random graphs against a brute-force search over all
  subsets and found no failure.
- **Beginner reader:** [report](../reports/14-beginner-reader.md). Every message it stopped
  on is reworded; what was left is in the report.

## Comments

**Readings this ticket took (confirm or correct).**
- **`exposures` is a Node field in the graph's file.** Q39 has several exposures per Node, and
  ticket 05's Run file has no place for them. The Node lists the columns whose effect is
  estimated. `adjustment_set` accepts any column of the Node, and steps 43 and 30 run the
  listed ones.
- **No edge leaves the last Node.** It holds the Target, and nothing drawn comes after the
  outcome (Q70). This also rules out the one graph with no valid set at all, where the Target
  causes the exposure. Other edges are not held to the Nodes' list order: per the glossary, a
  dataset's times that run against an edge get a warning, not a refusal (ticket 17).
- **The marked same-Node columns are in both the O-set's columns and the minimal set's.**
- **A Calendar Node is recognised by its name**, "Calendar" in any case. Its proposed edges go
  to each keyless Node and to the Target's Node. A Node with one dataset carrying the Unit key
  isn't keyless. Its measures are written "trend, time of year, weekday", because "season" is
  a word the glossary says to avoid.
- **Research v1-22's test graph has an edge A → T.** The prose leaves it out, but the table
  (O(B,T) = {A,C,R}, minimal {A,C}) holds only with it, and the test draws it.

**For later tickets.**
- **Ticket 25:** the adjustment-set Idea entry should state when the O-set is "most precise"
  (linear models, every Node measured), and explain d-separation and the backdoor check in
  plain words. The beginner reader found those terms opaque in `graph.py`'s docstrings.
- **Ticket 15:** an implied independence whose set of parents holds an unmeasured Node is
  marked untestable. It could instead be tested given the measured ancestors of the pair, when
  those separate them; this ticket didn't do that, to stay with "given both Nodes' parents".
- **Ticket 39:** the page's reader must write the keys in `graph.py`'s order (`unit_key: null`
  for none) and refuse what `check_causal_graph` refuses, including duplicate edges and edges
  out of the last Node.
- **New file outside Files:** `.scratch/eda-helper-v1-build/reports/14-beginner-reader.md`, the
  report the Definition of done links (as tickets 01, 03 and 07 did).

**Code review** (2026-12-03, fixed point `14691ea`, the change uncommitted; `review-standards`
and `review-spec` on Sonnet).

Standards axis, fixed:
- `reaches_target` was computed twice: now computed once;
- `_exposure_node_of`'s return value was thrown away in `is_valid_adjustment`: split into
  `_check_exposure_node`;
- "season", a word the glossary says to avoid: now "time of year";
- the Node-names list was rebuilt in five places: now `node_names_of`;
- `_separated` is now `_is_separated`, and `_agreeing` is now `_agreeing_word`;
- the Calendar evidence's awkward line wrap is fixed, and the unreachable guard in
  `_first_in_order` now has a comment.

Standards axis, answered and left:
- **No guide entry:** the ticket's Files say the adjustment-set Idea is ticket 25's, and none
  is written here. The point is noted above for 25.
- **"New public names":** the eleven are `eda_helper`'s, and they are unchanged. Module-level
  functions are the Toolbox's insides, which consuming tickets call as ticket 01's stubs do.
  `node_named`, `columns_of` and `causal_graph_text` stay public, since tickets 15, 30, 39 and
  43 need them (43 keeps a copy of the graph it read).

Spec axis, fixed:
- the exists-then-write race: the file is now opened with "x" and `FileExistsError` refused;
- "edges run forward in time" overclaimed: the docstring says only the last Node's edges are
  held to the order, and the loop message says "follow time". Duplicate edges are now refused
  (with a test);
- `_is_keyless` on a mixed Node: now documented;
- `calendar_node_proposals` didn't check its graph: it now calls `check_causal_graph`, and its
  docstring says why the Target's Node is always an effect;
- the no-path fallback now has a comment.

Spec axis, beyond the ticket, kept:
- the stand-in set and the blocking-Node search: this is how "blocks every valid adjustment
  set" is decided (Q39);
- `exposures`, the extra refusals, `reaches_target`, `notes` and `why_not_testable`: see
  Readings, and tickets 15 and 30 use them;
- the strict file-shape reader, with a plain refusal for each kind of problem.

- **From build 30 (Node effects, `d59d315`):**
  the same-Node note says "could hide part of the how pick hours affects
  the Target" (a word missing), and its gloss "(put in the effect model beside …)" follows
  "not held fixed", so it reads as the opposite. Both surface in effects' sentences.

- **From build 43 (effects steps, `94a0a35`):**
  fix "part of the how items affects" and "site also measures 'orders'".

- **From build 47 (effects Report, `84de1ae`):**
  `graph.py`'s note "could hide part of the how items affects the
  Target" drops "the"; the Calendar Node Proposal's "would count" should be "could count";
  graph-1's precision set (items, site for staff) has no note saying why, as graph-3's has.

- **Done in cleanup sweep 2 (`d922640`):** the same-Node note reads "left out of the effect model rather than held fixed in it" and "part of how"; "could count" in the Calendar Proposal (`2536f5a`). graph-1's precision-set note is not done.
