# Define the shared Topic registry

Type: task
Status: resolved
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–4, 26–46

Declare stable Topic and section identities, reader question, applicability, evidence requirements, order and renderer binding in one registry. Bind Workflow contributions without upward imports. Use the ADR tables and the shared Topic rules. Distinguish a Topic from a page, Target and model.

## Files

- `eda_helper/report_topics.py` (new)
- `eda_helper/workflows.py`
- `tests/toolbox/test_report_topics.py` (new)

## Done when

Exercise seven Workflow plans with missing optional and required evidence. Reject duplicate identities, unresolved bindings on enabled Topics and dependency cycles. Adding 100 search candidates changes no Topic count.

## Answer

The shared registry defines stable Topic and section identities and reader questions.
Each of the seven Workflows supplies its reading order, evidence requirements and
renderer bindings. The planner identifies missing evidence and skips inapplicable
Topics. Adding Targets or 100 search candidates leaves the Topic count unchanged.

The near and standard checks passed after rerunning the corrected checks. All 23
Topic cases passed, including duplicate identities, unresolved renderers and cycles.

## Comments

- Tests in `tests/toolbox/test_report_topics.py` exercise the shared registry and Workflow plans for reading order, evidence gaps, candidate and Target growth, duplicate identities, missing renderers and cycles.
- Registered `report_topics.py` at L0 in `tools/toolbox_registry.py` so the Run file can read Topic identities. Workflow declarations supply reading order, step evidence keys and existing section renderers. The focused Topic and Toolbox registry checks passed (66 tests).
- The bindings identify existing rendering functions with Workflow-specific inputs. Forecast still combines selection, results and Confirmation in one series, and Experiment draws interactions and diagnostics together. Tickets 10 and 16–22 own dedicated rendering and the use of saved evidence, including Prepare references. No publication path changed.
- The near check caught three records that allowed positional arguments. Topic, Contribution and PlannedTopic now require keyword arguments. The record check and both registry test files passed (67 tests).
- Review fixes use the Run file to omit Explore Hypothesis testing when the Objective declares no hypotheses. Periods now requires the steps that supply charts, boundaries, test results and leads. Regression tests check exploratory pairs and missing evidence from each step.
- The planner and its callers use `planned_topics` and `missing_evidence`. An explicit condition selects a Workflow's specific question.

- [Beginner reader report](../reports/02-beginner-reader.md). Clarified model comparisons, group performance, the three parts of the Split, preparation decisions, business quantities and Periods. The change question now allows for no change.

- Wrapped the process performance binding and missing renderer test to meet Ruff's line limit. The Ruff check and all 23 Topic cases passed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Checking shared Topic and section identities | `report_topics.topic_registry` (02) |
| Planning applicable Topics and finding missing evidence | `report_topics.planned_topics` (02) |
