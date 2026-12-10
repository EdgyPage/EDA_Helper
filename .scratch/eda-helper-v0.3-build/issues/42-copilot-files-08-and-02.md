# Copilot files 08 and 02

Type: task
Status: resolved
Blocked by: 31, 39, G16

## What to build

The Run file's 0.3 keys taught, as G16 lays them out, tasks written before each file is tuned
(D43's way).

- **08, choosing models**: `suite.search`, `suite.pin`, `suite.budget`, `suite.interactions`,
  `suite.fit_weights`, `suite.coverage`, the names for what runs only when named (G2), and
  reading the leaderboard and the search's path.
- **02, writing a Run file**: `objective.costs`, `effects.what_if` and the feature requests
  (G2).
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/08-choosing-models.md`, `copilot/02-writing-a-run-file.md`
- `tools/copilot_tasks/08-choosing-models.toml`, `tools/copilot_tasks/02-writing-a-run-file.toml`

## Implements

D23 Q21, Q22; D25 Q1, Q5, Q8; D26 Q4; D33 Q17; D34 Q19; D21 Q7; G2, G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).

- 2026-12-10, tests phase: `tests/repo/test_copilot_files_08_and_02.py` (new, outside Files: the two files' own tests, kept apart from `test_copilot_files.py` so 43 in the same stage doesn't share it) pins both files through their text, their JSON blocks (`problems_in_run_file`) and `copilot_eval.tasks_from_text`: 08 names each `suite.search`/`pin`/`budget`/`interactions`/`fit_weights`/`coverage`, each pin stage in `rules.json`, a budget as `"<n> minutes"` with no "overnight" or hours value, each `NAMED_TECHNIQUES` entry and `without_years:`/`learning_curve:`, the Artifacts `table:leaderboard`, `table:search-stages`, `table:search-path` and "The search's path", only real keys, and JSON blocks showing `search`, `pin` and `budget`; 02 names `objective.costs`, `effects.what_if`, `columns.features` with `date_pairs`, `holidays`, `lags` and `holidays/`, each in a JSON block; neither names a planning record; each task set grows by 2 to 4 (08 from 6, 02 from 8), with Run file edits of the new keys in dev and held-out and an 08 Report explanation citing the search's path. 21 fail for the missing text and tasks; 3 guards pass. The builder will also need `docs/copilot-eval.md`'s task counts (rows 02 and 08 and the total) for `test_the_guide_gives_the_task_counts_the_repo_holds`, outside Files.

- 2026-12-10, implement phase: 08 gains a Search term, R7 to R9 (`suite.search`, `suite.budget` in minutes as an allowance of work by stated cost that never stops a run, `suite.pin` with each stage's choices, the techniques that run only when `suite.add` names them), R11 (`interactions`, `fit_weights`, `coverage`), R13 on reading `table:leaderboard-<Target>` and "The search's path", and W3 (a 60-minute budget, logit pinned); 02 gains P9/P10, R16 (`objective.costs`), R17 (`columns.features`), `effects.what_if` in R12, costs and features in W1 and an effects W5. To stay under 9,000 characters (both counts), 08 folds its warning rules into R12, drops W2 ("best", now R6 only) and the old refusal rules for `"best"` and fills, and lets A1 keep "every key in `run.json`" instead of listing suite's keys; 02 drops its table's Section column, W3's `objective` (it points to W1), and shortens Steps. Tasks: 08 T0807 (budget, dev), T0808 (pin, held-out), T0809 (search's path, dev, report explanation); 02 T0209 (costs, dev), T0210 (features, dev), T0211 (what-if, held-out). Outside Files: `tests/repo/test_copilot_files.py`'s JSON block check now reads a block holding `effects` as an effects run's (02's what-if block can't pass as explore's, and writing `workflow` would break R2). Left undone: `docs/copilot-eval.md`'s counts (02: 11, 08: 9, total 108) for `test_the_guide_gives_the_task_counts_the_repo_holds`.

- 2026-12-10, review fixes: fixed: 08's R12 is one branch per line and again covers the fills refusal and both `"best"` refusals (P8 now "a warning or refusal", Terms define **Refusal** and **Training part**, R6 leaves the refusal to R12); R7 says what the budget does (the search plans its tries to fit it by stated cost; past it the run warns and finishes); R8 lists each pin stage on its own line; both files' Steps give each step a goal, one action and a "go to" transition; 02's W3 heading says its `objective` is W1's without `costs`. To pay for these under 9,000 characters: 08's R8 example points to W3, R3 drops the line C3 checks, R11's memory note is shorter, the page's row drops "use"; 02's R7 drops its second example, R11 is shorter. Both files are 8,996 characters with CRLF line breaks.
- Answers to findings declined: the past-budget warning is real (`search.past_budget_warning`, "past its budget of ... Give a larger suite.budget"), so R12 keeps it. 02's W3 gives no full `objective`: the 190 characters aren't there, and its heading now says which keys to copy. The tasks' "Ticket 42 wrote the tasks below" comment follows the other task files' convention (03's "ticket 50 wrote the rest ... before tuning") for D43's before-tuning record. The new test file's duplicated JSON-block loop and `edits_expecting` name are the tests phase's, so I left them alone. G3's relative costs are the Toolbox's display, not something Copilot writes; R7 points to the stated costs. The C2/page row format is unchanged from 0.2's page. No 0.2 task needs a dropped rule: T0802 (`"best"`) and T0803 (fills) are held by R6, R10 and R12.
- Still undone, outside Files: `docs/copilot-eval.md`'s task counts (02: 11, 08: 9, total 108), so `test_the_guide_gives_the_task_counts_the_repo_holds` still fails.
- 2026-12-10, wording phase: the [beginner reader report](../reports/42-beginner-reader.md) (its absolute paths written as `<user folder>`). Fixed within 9,000 characters: 08's Search term points to R8's stages and defines the **Validation part**; R8's pin clause has its verb ("taking the plain fit's choice for each it omits"); R11's `"stratum"` gives each stratum the Split drew "its original share of the fit"; R12's range branch says "write"; R13 glosses "(frozen)" as the one kept for later stages; Output cites "each `table:` id" instead of "Artifact id". 02's R12 says "each graph `node`" and "the `value` to set for every Unit"; Step 1 says "asking by R15 if not". Paid for by 08's R1 pointing its list example to W1, R7's budget example to W3, and shorter Model library, Leaderboard and Fill terms; 02's Output says "whole" for "each whole". Both files are 8,995 and 8,996 characters (CRLF). Left for the user, as they change a claim or need room the limit doesn't leave: stops 2, 3, 5, 6, 7 (interactions), 8 (memory, `names it`), 9 (halving, stand-ins), 10, 12, 13, 14, 15, 17 and the "fair one" and "read well" claims.
- 2026-12-10, the maintainer's finish: `docs/copilot-eval.md` counts 108 tasks (02: 11, 08: 9), the one failing test's fix; `tests/repo/test_copilot_files_08_and_02.py` is measured for CI's shards. tests/repo passes.
