# Beginner reader: ticket 14, the Run summary

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit, over the Report's
Run summary section (a sample rendered from synthetic lines), `report.py`'s
`_run_summary_html` and `_run_summary_table`, `run_summary.py` whole and `run.py`'s module
docstring. Advisory only. Line numbers are the uncommitted tree's.

## Real confusion

1. **The Stated cost column** (`report.py:964`, from `run_summary.py:93-102`): "targets ×
   (O(2·n_tv·q²) + O(2·q³)) + … n_tv = 157,100, p = 9, not known: q". The Report, the caption
   and CONTEXT.md never say what n_tv, q or p mean; only `rules.json` does, and a user never
   opens it. Which method each "targets × (…)" term belongs to isn't said either. Guessed
   right only from rules.json.
2. **"196,400 × 0"** on the collinearity row of the sample: rows read, 0 columns. The caption
   says 0 means "read none"; the table says "no Clean dataset read" only when rows are 0.
   Taken as an artifact of the synthetic sample; if a real run can show it, it needs a word.
3. **The caption names columns the table doesn't show** (`run_summary.py:216-226`): it explains
   `sitting`, `memory_peak_mib`, `big_o`, "0 where it read none" and "empty where a size is not
   known", while the page shows "Sitting", "Memory peak (MiB)", "Stated cost", "no Clean
   dataset read" and "not counted". Had to map them by hand; the caption describes the CSV.
4. **"not counting columns read from their files"** (`run_summary.py:221`): which memory is
   left out, and why? Guessed that cached columns are mapped from disk. Without that, 41 MiB
   can't be judged against a 1 GB machine.
5. **What to do with "2.75 million" operations** (`report.py:939-943`): the intro never says
   why to read it beside Seconds.

## Smaller wording stops

- `report.py:939` "beside its stated cost": stated by whom? "Stated cost" has no glossary
  entry; it appears inside Operation's. "Piece" isn't in the glossary either.
- `run_summary.py:217` "sitting counts the calls of run.go()": "counts" reads as a total;
  each row holds which sitting ran it.
- The caption's sentences start with raw lower-case names ("sitting counts", "big_o is").
- The sample's order and its three rows all starting at 14:03:22Z (synthetic).
- Memory "41" beside "120.5": the decimals differ.
- `run_summary.py:71-72` "took `seconds` and `memory_peak_mib` at its peak": garbled.
- `run_summary.py:147` "What the runner reads once a step of the Clean datasets…": the word
  order hides the meaning.
- `run_summary.py:158-161` "their columns but the Split's" ("but" as "except"); "it counts
  the Split's column whole" unclear; "None where no dataset is written yet" is wrong, as it
  returns empty sizes.
- `run_summary.py:180-181` `sizes_of` "narrowed to the piece": only the Targets are narrowed.
- `run.py` docstring "A sitting is one call of `go` that runs a piece"; CONTEXT.md:24 says
  "that runs steps".

## Sentences that claim more than the numbers show

- `report.py:939-940` "the memory it used and the work it did": the memory is Python's
  allocation peak with cached columns left out, and the work is a formula's rough count
  (CONTEXT.md:312), not measured.
- `report.py:941` "A count of work is in operations" reads as measured; it is the stated
  cost's estimate.

## The three costliest stops

1. The sizes in Stated cost (n_tv, q, p) explained nowhere a user reads.
2. The caption explains the CSV's names and markers, not the table on the page.
3. "196,400 × 0".
