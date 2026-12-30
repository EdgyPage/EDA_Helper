# 38 · Unify the offline Report and its shared copy

Type: task
Status: open
Blocked by: 20, 33, 36

**Moved to 0.8** ([D50](../decisions.md#d50---round-1-of-2026-12-29-and-what-moves-to-08)). 0.7 is the search, routing, Replay and an honest Report.

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2), [D38](../decisions.md#d38---q3), [D41](../decisions.md#d41---q6), [D42](../decisions.md#d42---q7), [D43](../decisions.md#d43---q8), [D44](../decisions.md#d44---q9)

## What to build

Connect the executive summary, set comparison, search tree, segmentation and transformations, prediction inspector, statistical verification and reproduction in one offline Report. Use the same IDs and frozen record. Show summaries first with links to candidate evidence and limitations. Generate scripts from the local packet. Keep real row inspection local and on demand. Offer only aggregate evidence and invented examples in a shared copy. Review rules, category names and linked evidence. Apply configurable small-group suppression, including protection against recovering a hidden cell from totals.

## Scope

Extend the existing Report navigation, Explore pages, packet links and share exporter. Ticket 33 owns local input changes. Keep the work computer’s memory limit and offline restrictions.

## Done when

Navigate from a set to a skipped sibling, a decision, a disputed term and Replay. Test routing off, older packets, 300 levels and an undefined metric. Inspect the exported payload as well as its visible page for planted identifiers, private traces, linked raw evidence, suppressed cells, executable prediction scripts and local file paths. Verify that an invented example remains usable, offline links resolve and original scores stay fixed. Measure size and memory. Attach the beginner reader’s report.

## Comments
