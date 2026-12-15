# Define the shared Topic registry

Type: task
Status: claimed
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

## Comments
