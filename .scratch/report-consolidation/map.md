# Report consolidation: the Report build brought to the codebase's patterns

Label: wayfinder:map
Status: resolved

Charted 2026-12-16 from four read-only reviews of the [Report architecture build](../report-build/map.md)
(`b5f732f..827dfa4`: core modules, Workflow Reports, run and steps plumbing, tests and docs). The
build works and CI is green; these tickets make it follow the codebase's one way to do each thing
before 0.5 builds on it.

## Destination

The same Reports, built through one renderer per shared Topic (the
[ADR](../../docs/adr/0002-report-topics.md)'s "Define each Topic once"), shared helpers in one
place each, refusals where a person can act, scope decided once, the Describe memory
regression gone, nothing dead, and no module past the size its siblings keep. No version
change, no export, no new Toolbox behaviour.

## Notes

**Read first, every ticket.** `AGENTS.md`, `docs/agents/standards.md` (its "one place" table
first), the ADR, and the Answers of the Report-build tickets a ticket cites. Line numbers below
are as of `827dfa4`; find the code by name if they moved.

**Behaviour stays.** A refactor ticket moves, merges and renames; the Reports' content, the Run
file and the public names stay, except where a ticket says otherwise (01's shared wording, 04's
refusal wording). No test is lost: a test that held a principle moves with the code it holds.
`tests/toolbox/report_checks.py` holds every Report's honesty rules and must keep passing.

**The user's decision, 2026-12-16:** wire one renderer per shared Topic (01), rather than
delete the unused `report_shared_topics`.

**Who owns which file.** Each ticket's `## Files` lists what it changes. Two tickets of one
stage never share a file; a later ticket changes an earlier one's file only when blocked by it.
- `eda_helper/report.py`: 01, 02, 03, 06, in that order.
- `eda_helper/report_publish.py`, `report_share.py`: 03, 04, 05, in that order.
- `eda_helper/steps_describe.py`: 06, 07, 08, in that order.
- `eda_helper/run_summary.py`: 05, 06, 08, in that order.
- `tools/toolbox_registry.py`: 01, 05, 09.

## Stages

- **Stage 1**: 01 one renderer per shared Topic.
- **Stage 2**: 02 `report.py`'s shared helpers, the library HTML in `report_library`.
- **Stage 3**: 03 one link, one page name, one settings read, one home for constants.
- **Stage 4**: 04 refusals where a person can act; 06 scope decided once.
- **Stage 5**: 05 `report_publish` split along its jobs; 07 the Describe memory regression.
- **Stage 6**: 08 dead code and small tidying.
- **Stage 7**: 10 08's remainder.
- **Stage 8**: 09 the oversized modules split; 11 ticket 10's reader stops.

## Tickets

| Ticket | Blocked by |
|---|---|
| [01 One renderer per shared Topic](issues/01-shared-topics.md) | none |
| [02 report.py's shared helpers](issues/02-report-helpers.md) | 01 |
| [03 One link, one page name, one settings read](issues/03-one-place.md) | 02 |
| [04 Refusals where a person can act](issues/04-refusals.md) | 03 |
| [05 report_publish split along its jobs](issues/05-publish-split.md) | 04 |
| [06 Scope decided once](issues/06-scope.md) | 03 |
| [07 The Describe memory regression](issues/07-describe-memory.md) | 06 |
| [08 Dead code and small tidying](issues/08-tidy.md) | 05, 07 |
| [10 08's remainder](issues/10-tidy-remainder.md) | 08 |
| [09 The oversized modules split](issues/09-splits.md) | 10 |
| [11 Ticket 10's reader stops](issues/11-reader-stops.md) | 10 |

## Decisions so far

- [01 One renderer per shared Topic](issues/01-shared-topics.md): each shared Topic has one
  renderer in `report_shared_topics`, which every Workflow calls with its evidence.
- [02 report.py's shared helpers](issues/02-report-helpers.md): the library HTML lives in
  `report_library`; `plan_of` and one helper each for sections, Lineage and reasons.
- [03 One place each](issues/03-one-place.md): one link builder, page name, settings read and
  import route; fixed names in `paths`.
- [04 Refusals](issues/04-refusals.md): what a person can fix refuses from `rules.json`;
  invariants stay `ValueError`.
- [05 report_publish split](issues/05-publish-split.md): the record, manifest, verifiers and
  metrics in `report_history`; the publisher switches folders.
- [06 Scope decided once](issues/06-scope.md): rows in parts and the population in
  `clean_dataset` and `run_file`.
- [07 Describe memory](issues/07-describe-memory.md): levels counted over the rows in scope,
  streamed.
- [08 Tidying](issues/08-tidy.md) and [10 its remainder](issues/10-tidy-remainder.md): dead code
  gone, the builders' follow-ups and the user's wording decisions made.
- [11 Ticket 10's reader stops](issues/11-reader-stops.md): each Workflow's own Confirmation
  question; old runs say to start a new run.
- [09 Splits](issues/09-splits.md): four modules split along their dividers; `report.py` and
  `report_describe.py` stay larger, noted for 0.5.
