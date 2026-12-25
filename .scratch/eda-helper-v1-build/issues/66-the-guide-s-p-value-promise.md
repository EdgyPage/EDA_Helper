# The guide's p-value promise

Type: task
Status: resolved
Blocked by: 65

## What to build

From the user's answer to round 8's Q13 (`.scratch/eda-helper-v0.2/round-8.md`), 2026-12-05,
"all as you said". The Statistics guide entries `docs/guide/holm.md` and
`docs/guide/benjamini-hochberg.md` each promise a claim sentence that no Report writes today,
with the raw and adjusted p-value inside the claim ("(95% interval $9.50 to $26.50, n = 1,200;
p = 0.004, 0.012 after Holm's adjustment over 3 declared hypotheses)"). Today a claim carries no
p-value (`records.Claim`); the Report's Test ledger shows each test's p-value and adjusted one
(`records.LedgerEntry`, `report.py`).

- Change each entry's sentence to say what the Report does now: the Test ledger lists each
  test's p-value and its adjusted one, and the claim beside it gives the effect, its interval
  and n. Check the Report's own wording of the ledger's columns and use it.
- Grep the rest of `docs/guide/` and `copilot/` for any other promise of a p-value inside a
  claim sentence, and fix each the same way.
- Regenerate `eda_helper/guide.html` with its builder in `tools/`.

0.2 ticket 47 (0.3) gives the claim sentence back to these entries when it is built.

## Files

- `docs/guide/holm.md`, `docs/guide/benjamini-hochberg.md`, any other entry the grep finds;
  `eda_helper/guide.html` (regenerated)
- `copilot/` files only if the grep finds one (each still under 9,000 characters)

## Implements

The user's answer to round 8's Q13, 2026-12-05.

## Done when

- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the changed sentences, its report linked here.
- Nothing that ships names a ticket or "the work computer".

## Comments

- 2026-12-24, maintainer. Overtaken: 0.3 made the promise true. Since `9278e99` a tested claim carries its original and
  adjusted p-value from its Test ledger row, and both guide entries describe that. Nothing was built here.
