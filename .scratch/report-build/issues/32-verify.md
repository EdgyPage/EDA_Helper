# Verify the integrated Report architecture

Type: task
Status: open
Blocked by: 31

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–70, 75

Audit all seven synthetic walks against 01. Verify local links, independent reading, publication rollback, cross-run exposure, notes, selection, deduplication and obsolete code removal. Check growth per the ADR, including graph count with ledger size and Targets with models. Reuse earlier measurements where inputs match.

## Files

- tests/toolbox/ Report and Workflow integration and scaling tests
- tests/repo/ contract checks
- this map

## Done when

Document parity or an approved reason for each difference. Record reproducible workloads, growth ratios and peak bounds. Confirm the current Copilot sweep still stands after any fixes. All prerequisites, required reviews and checks pass. No version, release, push or main export.

## Comments
