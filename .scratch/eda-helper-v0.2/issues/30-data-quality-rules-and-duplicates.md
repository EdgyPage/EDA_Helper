# Data quality rules and duplicates

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

How are data quality rules stated and checked? Settle duplicate rows and duplicate keys (exact, and on a Unit key), impossible values, range and relation rules the person states in the Run file (such as `end_date >= start_date`, `0 <= discount <= 1`), what each failure does (a Proposal to fix in the Cleaning script, a row left out with a count, or a refusal), and how prepare's Report shows them.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **Duplicates (Q17):** exact duplicate rows get a Proposal to remove them, with a count. A
  repeated Unit key where one row per Unit is expected gets a warning and a Proposal.
- **Rules** go in the Run file, such as `"end_date >= start_date"` and `"0 <= discount <= 1"`,
  read by a small fixed grammar, never `eval`.
- **Failures:** by default a rule's failing rows are left out with a count, or the run refuses
  per rule if the person marks it so.
- **The Report:** prepare's Report gains a "Data quality" section.
