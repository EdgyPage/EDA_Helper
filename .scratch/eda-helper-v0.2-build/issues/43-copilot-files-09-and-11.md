# Copilot files 09 and 11

Type: task
Status: resolved
Blocked by: 27, 33, 34, 36, 39

## What to build

D43 Q1 and Q3, two new files, each under 9,000 characters, written to
`docs/agents/instruction-rules.md`:

- **`copilot/09-graphs-and-notes.md`**: the `graphs` section, the Graph menu's kinds, `notes.md`
  and `report.html#notes`.
- **`copilot/11-describe-and-comparing-runs.md`**: the `describe` Workflow's Run file and Report,
  "Questions worth asking", `compare_with`.
- **Their tasks first** (D43 Q3): 6 per file (3 `held_out`, 3 `dev`), kind `run_file_edit`,
  written before each file is tuned.

## Files

- `copilot/09-graphs-and-notes.md`, `copilot/11-describe-and-comparing-runs.md` (new)
- `tools/copilot_tasks/09-graphs-and-notes.toml`,
  `tools/copilot_tasks/11-describe-and-comparing-runs.toml` (new)

## Implements

D43 Q1 (files 09 and 11), Q3 (their twelve tasks); D15, D17, D18 Q11, D44, D46 as taught.

## Done when

- The Copilot files' checks pass; a proxy round scores each file's tasks with and without it,
  the scores in the Comments.
- The files: the beginner reader reads them.
- The Definition of done.

## Comments
- Tests phase: the twelve tasks, `tools/copilot_tasks/09-graphs-and-notes.toml` (T0901-T0906) and `11-describe-and-comparing-runs.toml` (T1101-T1106), 3 dev and 3 held-out each, all `run_file_edit`, test the files through `tools/copilot_eval.py`'s seam (`run_file_edit_problems` and the Run file check; arm C refuses each while its Copilot file isn't written); `test_copilot_eval.py` holds each to its good answer, and `test_copilot_files.py`'s parametrized checks (size, version, instruction-rules shape, ids, banned wording, notebook cells, tasks) cover 09 and 11 once written.
- Outside Files (routine, an expectation the new files make wrong): `tests/repo/test_copilot_files.py` gains `ADDED`, the four files 0.2 adds, so the folder check takes 08 to 11; 00's naming check stays at the eight for ticket 45.
- Implement phase: wrote `copilot/09-graphs-and-notes.md` (8,511 characters with Windows line breaks: the Graph menu as a table of each kind's `y`/`x`/`group`/`table`, rules R1-R12 for a Graph request, its refusals, `notes.md` headings, `report.html#notes` and how a graph's id is built, worked patterns W1-W3) and `copilot/11-describe-and-comparing-runs.md` (7,841: a describe run's `objective` and one Clean dataset, copying "Questions worth asking" blocks into an explore run, `compare_with` and its four refusals, W1-W3); each loads alone, and every JSON block passes the Run file check. Choices left open: both files tell Copilot to put the ```json block last (the evaluation reads the last block), with a note's `notes.md` heading in a ```markdown block before it; neither has a Python block. The proxy round and its scores are still to do (Done when).
- Review fixes: T0901's good answer now ends on its ```json block, as file 09's Output and C6 say (the evaluation reads the last JSON block either way); 09's R8 refusals split one per line (R8-R11, notes now R12-R15), and 11's compare_with refusals (R10-R13); 11's P2 names the refusal it matches; 11's R7 split into R7 (question) and R8 (Clean dataset), the Report commentary dropped; 11's old R10 folded into A1, and both A1s now say what to tell the person; both Run file definitions say "what the run reads and does", as 00-07 do, not "settings"; 11 defines Workflow and Study and says what `proposals`/`decisions` hold; 09 defines Causal graph and Node; 09's R15 shows a table graph's id (`graph:calibration-calibration-late-ols-validation`, checked against `graph_menu.request_of`). 09 is 8,737 characters with Windows line breaks, 11 is 8,086.
- Outside Files (routine, refining the tests phase's edit): `test_copilot_files.py`'s `ADDED` renamed `ADDED_IN_0_2`.
- Declined: "cluster" in 11 stays: the describe Report's own heading is "Columns that overlap (collinear clusters)", and the glossary avoids "cluster" only for a Segment.
- Declined: the six repeated `start_sections` in each task toml stay: each task must stand alone, as the evaluation runs it alone.
- Declined: 11's R2 ("keep the one the person names first") has no Toolbox source because it is the file's own instruction for a refusal the Toolbox writes ("Name one"), now worded as an instruction; T1104 holds it.
- Not this phase: the proxy round's scores, the beginner reader's report and the Definition of done are for the phases after review.
- **Beginner reader** (opus): [43-beginner-reader.md](../reports/43-beginner-reader.md), saved verbatim but for its worktree path, written `<user folder>/...` since no tracked file holds a user path. Changed from it in 09: Workflow defined; Part defined as one of the parts a run splits its rows into; `late` named as the Target; Source line glossed; the effects row says "estimated change in the Target" ("effect on" is banned wording outside the effects file); R8 quotes the misfit template ("The <kind> graph draws ..., but ...") for every kind, not only box; R10 says "the refusal's list"; R15/W3's table is now `table:calibration-late-logit` (a calibration curve exists only for a yes/no model; OLS fits number Targets); A1 and Output 4 say no step runs "on a finished run", as `Run.go`'s docstring does, and A1 says the Report reads `graphs` and `notes.md`; W1's note is now the person's own words, given in their request, so the example no longer invents a finding (A2); C5 shows both headings as `## <section id>` and `## graph:<graph id>`. In 11: `<n>` is the run's version; "strongest pairs by effect size" and "columns that overlap (collinear clusters)", as the describe Report's headings say; Questions worth asking's pairs are, as the Report says, the strongest pairs whose interval leaves out 0 on the same side on both parts, not "strong" ones; R1 and R3 name `objective.notes` and `inputs.notes`; R12 quotes the refusal's fixed part ("a run is compared only with a run of its own Workflow"); A1 says "on a finished run"; A2 says which section each party writes; Output 3 names the second describe run R2 names. 09 is 8,947 characters with Windows line breaks, 11 is 8,335.
- Beginner reader, declined: 11's "Copy" column header stays, as file 02's Patterns table names it; the `bar`/`heatmap` `y` = category (stop 5) is the Graph menu's own contract; W2's "Spearman rho 0.41 ..." and "a collinear cluster" notes are the describe Report's text, copied as R5 says.
- Beginner reader, for the user: (a) why a cluster of columns that overlap becomes a suggested Target whose Predictors are the columns it overlaps (11's Terms, W2; the describe Report gives no reason either); (b) whether 11's R8 should say why a later Clean dataset (the describe run opened this one's Confirmation part, report_describe's own reason), and what to write when the person names none; (c) whether 09 should give rules for the `unknown_kind`, `table_misfit`, `group_not_category` and `too_few_values` refusals, and say where a person finds a Data packet table's id; (d) the files' "(EDA Helper 0.1.0)" heading follows `version.txt`, the user's to raise; (e) `eda_helper/graph_menu.py`'s docstrings (lines 97 and 146) use `table:calibration-late-ols` as their example, a table the Toolbox never writes, outside this ticket's Files.
- Finish phase: the suite passed; resolved. The proxy round (Done when: each file's tasks scored with and without it) has not run in the build phases, so no scores are recorded here: it needs the Copilot proxy agent, which `tools/copilot_eval.py` spawns, and is left for the maintainer.
- **Maintainer, proxy round (2026-12-06, haiku, split all):** file 09: arm C 6 of 6, arm A0 3 of 6 (without the file the proxy wrote `line` for `weekly_line`, left a scatter's `y` empty, and drew a `bar` for a `heatmap`). File 11: arm C 6 of 6, arm A0 6 of 6, so file 11's tasks don't yet tell the file's help apart from a guess: a later dev task should ask what only file 11 says (R8's later Clean dataset, the overlapping columns' suggested Target, compare_with's refusals).
