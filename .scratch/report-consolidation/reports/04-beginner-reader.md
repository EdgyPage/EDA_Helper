Beginner reader's report on ticket 04 (refusals), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rc04, diff against b32bc77.

What I read: the new `report_publish`, `report_share` and `report_history` sections of rules.json, the call sites that changed in report_publish.py, report_share.py and report_history.py, and the docstrings a person reaches them through: `Run.export_topics`, `Run.snapshot_report` and `Run.rebuild_report` (run.py:248-280), `report_share.export_topics` (report_share.py:270), and run_file.py:129-131 on `report.export_topics`. To see each refusal as a person would, I ran the ticket's refusal tests with `-n0` and printed every refused message. I changed no file.

## Stops

1. eda_helper/rules.json, report_share `not_a_list`: "Choose the Topics to share as a list, such as [\"eda\"], or None for every published Topic."
   - I ran the tests and the selection `[]` gets this same sentence. But `[]` is already a list, so the sentence tells me to do what I just did. run_file.py:130 says "An empty list selects none", so I expected `[]` to mean "share nothing", or to get a refusal like "the list is empty; name at least one Topic."
   - "None" is also the wrong word for the person. They set this in run.json (`Run.export_topics` docstring: "Use null only to share every published Topic"), where the value is written `null`, not `None`.
   - Held me: stuck. I couldn't tell what to change.

2. rules.json, report_share `other_topics`, as I saw it filled: "table:calibration-source holds evidence for data_quality too, so it can't be shared without them. Include data_quality in the Topics to share."
   - I don't know what "table:calibration-source" is. It looks like an internal evidence key, not anything named in a Report or a docstring.
   - "them" refers to one Topic here.
   - "Include … in the Topics to share" doesn't say where. Through Run, the place is `report.export_topics` in run.json.
   - Held me: a reread, then a guess.

3. rules.json, report_share `cannot_verify`: "The selected Topics can't be checked against the published Report: {error}. Restore the complete published Report before sharing." I saw it filled with:
   - "Missing or escaping Report evidence 'packet/table/calibration-source.csv'"
   - "packet/table/calibration-source.csv also contains unrelated evidence for table:model"
   - "Missing or changed evidence in library.html"

   The `{error}` text is a raw internal fault. "Escaping" evidence and "unrelated evidence for table:model" mean nothing to me. The opening clause blames "the selected Topics", but the fault is in the published Report's files, so I first looked for something wrong with my selection.
   - Code detail: an `OSError` or `KeyError` would put Python's own text here, for example `'hashes'` with its quotes, or a `[WinError …]` line.
   - Held me: a reread. "Restore the complete published Report" then gives a step, though not how to do it.

4. rules.json, report_publish `missing_evidence`: "Topic {topic} needs the results of steps that left none: {steps}."
   - "steps that left none" made me reread: none of what? "results" is the word before it.
   - The old wording said steps missing results "include", which hinted the list might be partial. The new wording reads as the complete list. That is fine if it is complete; report_topics.py:177-185 suggests it is.
   - Held me: a reread.

5. rules.json, report_share `not_completed`: "\"{topic}\" isn't a completed Topic of this Report. Choose from: {completed}." Seen filled as: "\"orders\" isn't a completed Topic of this Report. Choose from: eda, data_quality."
   - The bad key is in quotes but the choices aren't, so I wasn't sure whether to type `eda` or `"eda"` in run.json.
   - If no Topic was completed, `{completed}` is empty and the sentence would end "Choose from: ."
   - Held me: a moment.

6. Quoting is uneven across the three sections:
   - in quotes: snapshot names (`"baseline"`) and `not_completed`'s key;
   - not in quotes: `missing_evidence`'s `{topic}` ("Topic eda needs…"), `other_topics`' `{topics}`, `missing_saved_evidence`'s step ("for step measure"), `destination_exists`' path.

   "for step measure" read as English to me at first, rather than as a step's name.
   - Held me: a moment.

7. rules.json, report_history `snapshot_name`: "\"{name}\" can't name a snapshot. Start the name with a letter or digit, …"
   - The code refuses with this sentence when `name` is not a string at all (the `isinstance` check at report_history.py:21). `run.snapshot_report(2024)` would get "\"2024\" can't name a snapshot. Start the name with a letter or digit", but 2024 does start with a digit. The real fix (give text, such as "2024") isn't said.
   - Held me: stuck, though only in that case.

8. rules.json, report_publish `notes_changed`: "The Analyst notes in {notes} changed while the Report was being published, so it wasn't published."
   - `{notes}` is the bare filename `notes.md` (notes.py:22), with no folder. I had to guess it means the run folder's notes.md.
   - "it" (the Report) comes after two nouns.
   - Held me: a moment.

9. rules.json, report_history `incomplete_copy`: "…or publish again with run.go(), before saving a snapshot."
   - The `snapshot_report` docstring right above says "publish again with go()".
   - I also wondered whether `run.go()` republishes when every step is already done. The `go` docstring (run.py ~286) says it does write the Report, but I had to go and read it.
   - Held me: a moment.

10. Unchanged wording, now in rules.json:
    - `no_published_report`: "Restore overview.html and the report-… folder it links to". I took the "…" for a typo until I saw it stands for a version suffix, and in my console it printed as "report-�".
    - "If this run only has report.html": I don't know when a run has report.html rather than overview.html.
    - `no_sharing_records`: "This Report lacks sharing records". "Sharing records" isn't named anywhere I read, and "Start a new run" sounds costly with no word on why.
    - Held me: a reread.

## Sentences claiming more than their numbers show

None. These refusals carry no statistics. Their certainty claims ("Any previous Report remains available.", "A rebuild leaves the original unchanged.", "No steps ran.") are about files, and from the code they look true.

## Three costliest stops, most costly first

1. `not_a_list` on an empty list `[]`: it tells me to give a list when I gave one, and says "None" where run.json takes `null` (stop 1).
2. `cannot_verify` filled with internal fault text ("escaping Report evidence", "unrelated evidence for table:model") and opening by blaming "the selected Topics" (stop 3).
3. `other_topics` naming an internal evidence key ("table:calibration-source"), with "them" for one Topic and no word on where to add the Topic (stop 2).
