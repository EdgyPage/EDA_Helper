# 07: Why steps read whole columns

Type: research
Status: resolved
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

## Answer

[The findings](../research/07-memory-at-size.md), measured on `research/07-memory-at-size`
from `c4b3c71` with the scaling tests and single-step tracemalloc probes at their sizes
(`research/07/`). Every step over the bound has a pure fix; no result change is needed.

- **Text weeks.** describe's `weekly_charts` (470 bytes a row more) and explore's
  `distributions` (246-257) group every row by its Monday as a 28-character text.
  Grouping by day number gives the same chart table at 79 bytes a row more (471 today, at
  250,000 to 500,000 rows). Pure: [19](19-weekly-charts-by-day-number.md).
- **Unit keys as text.** explore's `models` (309-346), `segments_and_leads` and
  `confirmation` for the number Target (204-226) and both Run plans read the Unit key's levels
  file, one text per Unit, and hold it for the step: about 75 bytes a row in explore. Reading
  the codes alone gives the same Unit numbers at 37 bytes a row more where today's path grows
  129. explore numbers Units two ways (by code, and by sorted text in the interaction tests
  and time-to-event scores), so the pure fix keeps both; numbering by code everywhere is a
  simpler result change offered to the user, not built. Pure: [20](20-explore-unit-keys-as-codes.md).
- **effects' Unit table** (`graphs_and_units`, `graph_checks`, `graph_search`,
  `confirmation` 507 bytes a Unit more, `node_effects` 562-579, the Run plan 230) holds the
  keys as text and Python objects, joins the Nodes by text, and copies the table three times
  as it builds it. The table is whole by nature (each estimate reads every Node's columns by
  Unit); built from shared Unit numbers, once, it keeps today's Unit order. Pure:
  [21](21-effects-unit-table-by-codes.md).
- **Test artifacts.** explore's yes/no `segments_and_leads` (351) and `confirmation` (367) grow
  past the bound only because the test's 20 resamples never fill a resample batch to its
  `WEIGHT_CELLS` cap; at the Toolbox's 2,000 they are flat (-12 and 9). effects' test never
  shrinks the streamed fits' chunks. 20 and 21 fix the tests; the draws don't change.
- **Streaming or sampling.** None is needed. A weekly chart could be summed chunk by chunk, but
  chunked sums can move a mean's last bit (a result change); the Unit table can't stream (it
  joins Nodes by Unit) and a sample of Units would move every estimate.
- **The memory test.** It can't bound these steps: at about 7,500 orders a step growing 500
  bytes a row holds about 3.6 MiB of row-grown memory against a 1 GiB limit. It holds what
  grows with width, terms, models and Proposals; the scaling tests hold what grows with rows.
  Together they bound a million rows by projection (the memory test's peak plus bytes a row
  more times a million). Once 19 to 21 empty the three exemption lists, every step of
  describe, explore and effects is held under 256 bytes a row more. Not grown, per D05.

The seed rule holds: no fix draws by chunk. No decision of the user's is needed for the pure
fixes; the one option (numbering explore's Units by code everywhere) is the user's to take or
leave.
