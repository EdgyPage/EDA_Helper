# Refusals where a person can act

Type: task
Status: resolved
Blocked by: 03

## What to build

`standards.md:333`: `refuse` for anything a person can fix, `ValueError` only for bugs. The Report
modules raise about 56 `ValueError`s against 10 refusals, several telling the person what to do:
`report_publish.py:~389` ("Missing evidence for Topic … call run.go() again"), `:~517` ("Analyst
notes changed during publication. Call run.go() again."), `:60` ("Keep your Analyst notes…"),
and 11 in `report_share.py` on `export_topics`, which a person calls.

Sort each: a person-fixable one uses `refusals.refuse` with its sentence in `rules.json`, worded
as the other refusals are; an invariant (`report_evidence._check_path`, the duplicate-key checks
in `report_build` and `report_topics`) stays `ValueError`. Check that `run.py:1257`'s `except
ValueError` neither swallows nor rewords a refusal.

## Files

- `eda_helper/report_publish.py`, `report_share.py`, `report_exposure.py`, `report_history.py`,
  `report_pages.py`, `report_library.py`, `rules.json`, `run.py`
- their tests

## Done when

- Every raise in the Report modules is one or the other, and a test holds each refusal's wording
  comes from `rules.json`.
- The beginner reader has read the changed refusals; report linked here.

## Answer

## Comments

- Tests phase: `tests/toolbox/test_refusals.py` holds, by reading the source of `report_publish`, `report_share`, `report_exposure`, `report_history`, `report_pages` and `report_library`, that each `refuse(...)` takes a `sentence_of(...)` and no `ValueError` there names "run.go()", "Choose " or "Include ". Its `worded_in_rules(message)` (any rules.json sentence, placeholders filled) is used by `test_report_publish.py`'s `test_missing_evidence_is_refused_in_rules_words` and `test_notes_changed_while_publishing_are_refused_in_rules_words` (through `publish`), `test_report_share.py`'s `test_export_refusals_arrive_in_rules_words` and `test_refuse_incomplete_or_unrelated_evidence` (through `export_topics`, unreworded by its `except ValueError`), and `test_report_history.py`'s snapshot and rebuild refusals (through `Run`). Outside Files: `report_effects.py:177` raises a person-fixable `ValueError` ("call run.go() again") and `report.py:935` refuses in its own words; neither module is this ticket's, so the tests leave them out and `test_report_effects.py::test_requested_scenarios_need_saved_evidence` still expects `ValueError`.
- Implement phase: `rules.json` gains three sections, `report_publish`, `report_share` and `report_history`, one per reading module as `test_rules.py`'s `READERS` pairs them (its tuple and comment extended; dashboard.html regenerated, as it embeds the rule data). Refused now, through `sentence_of`: publish's missing evidence and notes changed mid-publication; export_topics' selection that isn't a list, an unknown or uncompleted Topic (now naming the completed ones), and shared evidence that needs other Topics; plus every refusal already there, reworded into rules.json (snapshot name and trailing-space refusals now quote the name). Choice: the published Report's integrity faults inside the export (changed pages, missing or ambiguous evidence, report_library's isolation checks) stay `ValueError`s, which export_topics' one catch turns into the `cannot_verify` refusal with the fault filled in; Refused passes that catch untouched. `report_pages`, `report_library`, `report_exposure` and "Missing Citation" (a Toolbox bug) keep their `ValueError`s. `run.py:1257`'s `except ValueError` only skips an unreadable Causal graph JSON, so no refusal crosses it.
- Review fixes: report_publish's `.rules` import moved to its sorted place; `not_completed` now quotes `"{topic}"` in rules.json and takes the bare key (no `repr`); `cannot_verify` writes `{error}.` and is passed the error with its trailing full stop stripped, so an `OSError`/`KeyError` text no longer runs on. dashboard.html regenerated.
- Declined (Spec, notes missing): `report_share._write_notes`'s and `verify_snapshot`'s "Missing Analyst notes" stay `ValueError`s, like the export's other integrity faults: each reaches the person only through one refusal that names the fix (`cannot_verify`, "Restore the complete published Report", with the fault filled in; `incomplete_copy` for snapshots), so one rules sentence covers every fault of a damaged Report.
- Declined (Spec, `report_effects.py:177`): outside this ticket's Files; left for the maintainer to place in a ticket (noted by the tests phase too).
- Declined (Spec, Citation bug at `report_publish.py:55`): a Toolbox bug, so `ValueError` is right; its "Keep your Analyst notes" only reassures before asking for a bug report.
- Answered (Standards, rules.json weight): intent is that every Report refusal sentence lives in rules.json, read through `sentence_of`, as the graph sentences already do.
- Beginner reader: [report](../reports/04-beginner-reader.md). Wording fixed: `not_a_list` asks for at least one Topic in report.export_topics of run.json, or null (not None); `other_topics` puts the evidence key in parentheses, drops "them" and says where to add the Topic; `cannot_verify` blames the published Report's files, not the selection, and says to restore the run folder from a complete copy; `missing_evidence` reads "needs results these steps didn't leave"; Topic, step and Topic-list names are quoted throughout (the joins in report_publish.py and report_share.py quote each name); `snapshot_name` says to give the name as text; `notes_changed` names the run folder's notes and "this Report"; `no_published_report` says "the Report folder it links to (its name starts with report-)"; `Run.snapshot_report`'s docstring says run.go(). dashboard.html regenerated. Left for the user: what `[]` should mean for export_topics (run_file.py says it selects none; the export refuses it), the raw fault text filled into `cannot_verify`, "Choose from: ." when no Topic was completed, when a run has only report.html, and what "sharing records" are and why a new run is needed.
- Fixer: eda_helper/guide.html regenerated with tools/build_guide.py (its sources hash changed with rules.json).
