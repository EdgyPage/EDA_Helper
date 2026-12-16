# Align analyst instructions with the new Report

Type: task
Status: claimed
Blocked by: 28

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–70 as applicable

Update terminology and instructions for the new entry point, scope choices, citations, notes, warnings and sharing. Reconcile the glossary with actual behavior. Regenerate affected outputs from their sources. Keep release and version files unchanged.

## Files

- `docs/agents/instruction-rules.md` (read)
- `CONTEXT.md`
- `docs/workflows.md`
- guide sources
- README template
- relevant generated pages and tutorial tests

## Done when

A beginner can follow each changed path on synthetic examples. Verify generated parity, anchors, take-away instructions and named Report versus Data packet. No directions to obsolete Report destinations.

## Comments

- The Experiment reader flagged the sample ratio wording in the guide.
  Unequal group counts warrant investigation and do not establish an error.

- The [Describe reader](../reports/17-beginner-reader.md) found that
  `docs/guide/the-split.md` promises Confirmation is opened only at the last step.
  Explain whole-population Describe and its effect on later confirmation.
  Replace transitional notebook guidance with the final overview entry point.
