# 07: Why steps read whole columns

Type: research
Status: open
Blocked by: 02

## The question

[D15](../decisions.md#d15---memory-at-size-research-first). The 0.5 notes' first item:
testing-build 17's scaling tests found most steps' peak memory doubling with their rows, past
`docs/agents/standards.md`'s "Memory at size" bound of 256 bytes a row more:

- explore's `distributions` (~460), `models` (~325), `confirmation` (~315-370) and
  `segments_and_leads` (~315-350);
- describe's `weekly_charts` (~470);
- effects' `graphs_and_units`, `graph_checks`, `graph_search`, `node_effects` and
  `confirmation` (~500 a Unit, holding the Unit table whole), and `run_plan_proposal` (~230).

For each: what it holds whole (a whole-column statistic, a sort, a model's design matrix, the
Unit table), and whether it can stream through `read.raw_chunks` or a stated sample within
the standard, with every output the same (the byte check) or only as a result change. Also:
the memory test (`tests/toolbox/test_memory_budget.py`), whose Study shrank to about 7,500
orders on the premise that chunking keeps memory flat, and whether it can bound these steps.
Measured at the scaling tests' sizes (`tools/run_tests.py scaling`), never a million rows
([D05](../decisions.md#d05---optimize-at-low-row-counts)). Findings on a
`research/07-memory-at-size` branch, in `.scratch/eda-helper-v0.5/research/07-memory-at-size.md`.

## Files

Research: no Toolbox file changes. The findings, measurements and any probe scripts go on a
`research/07-memory-at-size` branch; the finding file
`.scratch/eda-helper-v0.5/research/07-memory-at-size.md` and this ticket's Answer come to
dev. Measure with `tools/run_tests.py scaling` and single-step probes at the scaling tests'
sizes, never a million rows.

## Done when

Each step over the bound has its cause and its fix sorted as pure or a result change. The
ticket writes one task ticket for each Workflow with pure fixes, and brings the result changes
to the user. Watch the seed rule (01): a chunked rewrite that draws by chunk moves results.

## Comments
