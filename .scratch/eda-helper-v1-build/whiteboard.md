# Whiteboard: the v1 build

For the user's review when the build session ends. It lists what is still outstanding and the
design decisions taken during the build, and it guides fixes in the next version. Each item names
the ticket or commit it came from. Kept current as tickets land; nothing here has been decided
by the user unless it says so.

## Waiting on the user

- **Reviewed 2026-12-05** (0.2 ticket 19, [its Answer](../eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md)):
  the user took every recommendation on thirty decisions drawn from this board. The items
  below and under "Questions for the next version" are decided there; nineteen are the v1 fix
  wave 3 on dev.

- **The fix wave's four decisions** (the user, 2026-12-05, "all as you said"): the example's
  staffing stays one row per order with its site's staff (build 57's reading of "keyed by
  site"), and joining a dataset on several keys, such as day and site, goes to 0.2's fog;
  effects' Confirmation says "consistent with the earlier estimate" and a graph check "no
  measurable change"; "clearly away from 0" means its 95% interval leaves out 0; no `ctypes`
  entry, so the 2 GB whole-run check runs on CI's Linux jobs only, like the work computer.
  Ticket 61 makes the wording changes.

- **periods' c, u, p and np charts** (build 59): with hundreds of rows a week their limits are
  as narrow as the X-bar charts' were, so many weeks fall outside. Left as they are (Periods
  work kept to the minimum); the same weekly-means I-MR answer applies if it ever matters.

- **The user's answers, 2026-12-03:** the usage log's three guard entries approved and added;
  dev is pushed at the end of the build, so CI first runs then; Statistics guide sources use
  Wikipedia or another large trusted, freely readable site where it makes sense, never a
  paywalled source the user would have to vet.

- **Push dev so CI runs.** `.github/workflows/dev.yml` (ticket v1-04) has never run. Its four
  jobs (Python 3.12 and 3.13, at the floor and the newest pins) must pass before any export.
  This computer has no Python 3.12, so the 3.12 jobs have never run anywhere.
- **The first real export to `main`.** `tools/export_main.py` (v1-05, `63c37fc`) is built and
  its `--preview` makes EDA Helper 0.1.0's tree. The real export waits for CI, then for the
  user to say so. Pushing `main` stays the user's step.
- **Work's `pip list`.** The work computer's library versions are still assumed (v1-01). When
  they can be pasted, check them against the floor in `requirements.txt`.

- **`ALLOWED` for pandas reading and writing local files** (build 02). The user approved
  every such site ("Add them all", 2026-12-03) and allowed the build's lead to edit
  `tools/offline_policy.py`. The first entry, `pandas.read_csv` in `eda_helper/read.py`'s
  `_chunks_of_one_csv`, is in the working tree and is committed with ticket 02's code.
  Each later entry is listed here when it lands.

- **Strong chains leak past the 10 bins (build 15, `234aecc`): a fix that changes a decided
  method.** In a chain x → m → y with strong links (r 0.7 and 0.8), x and y given m measure
  0.055, above the 0.02 threshold, so a true graph fails its check and the graph search keeps a
  false link. Adding each control column's own normal score to its 10-bin adjustment brings it
  to 0.0006–0.0013, a one-line change in `graph_data.py`. Not applied, because v1 decided the
  10-bin method. The build's lead recommends applying it.

- **The user's answers, 2026-12-04:** a Cleaning script loads through importlib, not compile
  and exec; its two `ALLOWED` entries (`spec_from_file_location`, `module_from_spec` in
  `cleaning.clean_function_of`) approved and committed with ticket 33's loader. The Dashboard's
  tests keep Node's printed values as fixed values; no entry for running Node.

- **An audit hook for the Copilot evaluation's sandbox** (build 49, `08482ba`): the code audit
  refuses `sys.addaudithook`, so a Cleaning script Copilot writes is checked before it runs and
  run in a temporary folder, with no audit hook. An `AUDITED` entry (its text in ticket 49)
  would add the hook. Optional; the build doesn't need it.
- **Add `.eval-local/` to the top `.gitignore`?** (build 49): the evaluation's folder writes its
  own `.gitignore`, so nothing there is tracked either way.

- **Effects' Confirmation, three questions** (build 43, `94a0a35`): is the Confirmation "a fair
  check" when a keyless Node's days are shared with Training and Validation? Confirmation
  estimates use a different contrast on each part (staff 8–12 against 8–13), so they aren't like
  for like until `node_effects_of` can take an earlier contrast (cleanup sweep 2 adds that); and
  the strong-chain fix from build 15 is still not applied.

- **Periods' two questions** (build 42, `95910ab`): with three years or more of history,
  periods raises no Leads, since a Lead's persistence needs the Confirmation part and periods
  never opens it. Keep that, or open the Confirmation part for Leads? And should the runner keep
  a copy of the Run file beside each Derived set (an edit to `run.py`), so a Derived set says
  which Run made it?

- **Effects' Report, two questions** (build 47, `84de1ae`): should the Confirmation part give a
  verdict on whether each estimate held up there? And should an estimate for a Node with no
  drawn path to the Target be worded as a check of the graph rather than as an effect?

- **The notebooks' first cell** (build 48, `9235781`): each Workflow notebook starts with
  `import sys; sys.path.insert(0, "../..")`, the only code beyond the eleven public names,
  because Jupyter runs a notebook in its run's folder, two below where `eda_helper/` sits beside
  the Study. Keep it, or drop it and have the README put `eda_helper/` where Python finds it
  from any folder? Two readings to confirm with it: the `apply_edit` line is written commented
  out, and a notebook opens its Study by name, so a Study can be moved but not renamed.

- **Copilot files' form** (builds 50 and 51): should `docs/agents/instruction-rules.md`
  allow bold ids and tables in Copilot files? They stay for now, because the Copilot proxy names
  the ids on its `Used:` line and the test reads them. (Kept without asking: the size test counts
  each file with CRLF line endings too, about 180 characters a file, since a file pasted on
  Windows may carry them.)

- **A Target's units** (build 45, `fc08295`): no Artifact knows a Target's units, so a Lead's
  miss reads "41.2 in order_value's units". Should the Run file name each Target's units?

- **Should explore's models step wait for a Decision?** (build 52, `fb9e992`): model Proposals
  stay open after an explore run is done, and answering one later runs step 8 again, which opens
  the Confirmation part a second time. The README tutorial leaves them open for now. Make the
  models step wait for its Decisions before Segments and the Confirmation part, or keep it as is?

- **"Something here may not be measured"** (cleanup sweep 2): the wording Q77 set is left as
  it was. Keep it? Also, Period ids now keep a dot in a name rather than dropping it.

- **Explore ignores Period columns** (build 54, `1430634`): explore's Run plan offers "period"
  and "grouping and period" sections and counts their Segments, but explore never reads
  `period_columns`; its Segments cross each Grouping column with calendar months. Fix explore
  (Segments by each Period column and by Grouping column x Period, in the Segments step and the
  Confirmation's re-forming: not a small change), or stop the Run plan offering Period columns
  to explore?

- **The memory test's whole-process peak** (build 54, `1430634`): the million-row test holds
  each step's own peak under 1 GiB from inside the test's Python, so the 2 GB whole-process
  peak isn't held. Running each Workflow in a fresh Python would hold it, and needs two
  `ALLOWED` entries for `subprocess` (listed in ticket 54). Add them, or keep the in-process
  check?

- **The example Study's staffing and Periods** (build 54, `1430634`): its staffing has a row
  per site per day, so effects gives each order some site's staff (the Report now warns), and
  periods on it keeps no Period, so it writes no Derived set though the README's periods
  paragraph promises one. Change the example data (key staffing by site; Periods long enough
  to keep), or change the README's effects and periods text?

- **No release yet** (your answer, 2026-12-04): v1 stays on dev; nothing is exported to `main`
  until you say so, and `version.txt` stays at 0.1.0. Build 55 (`bed5294`) made everything
  but the export: the change notes, the export's Copilot check, and the first Copilot baseline
  (held-out, Haiku: arm C 31 of 31, arm R 30 of 31).

- **The beginner reader over what `main` would ship** (build 55,
  [report](reports/55-beginner-reader.md)), four points for you to decide on:
  1. The explore Report says "no transform was offered" for columns prepare did transform
     (`report.py` reads the wrong Lineage step name), on every run. A bug: fix it?
  2. Some printed hints lead to refusals (the `billing_date` accept hint; applying an edit
     twice), and the notebook's self-check contradicts README step 21.
  3. The example's 22 Partial Leads read oddly beside the README's harbour story.
  4. The Split Proposal fails its own balance rule, yet `accept_all` takes it with no warning.

## Open issues

- **[Fixed in the fix wave, `8e0054e`] Honesty bugs found by the README walk** (build 52), fixed before v1 ends, in the fix wave
  after cleanup sweep 2: after a second opening, explore's Report still says the Confirmation
  part was "opened once"; its "13 answer the Objective" count is wrong; and one site claim rests
  on Welch's ANOVA where Kruskal–Wallis disagrees, which G8's both-tests rule must show.

- **[Fixed in the fix wave, `8e0054e`] Report-drawn graphs had no Data packet files** (build 47): graphs a Report builder draws
  itself (`graph:<version>`, `graph:effects-<Target>`, `graph:proposed-<version>`) name files
  the runner never writes, since it writes only step Artifacts. To fix once 45 and 46 commit:
  the runner writes every Artifact a Report cites (the end-to-end ticket, 54, checks it).

- **Library floor below some methods** (v1-04). At the floor, scipy lacks Welch's ANOVA and
  Games–Howell (1.16), Fisher's exact test beyond 2×2 (1.15) and Anderson–Darling p-values
  (1.17), and statsmodels lacks Games–Howell (0.15). The Toolbox writes these itself, or a
  later version raises the floor with work's `pip list` in hand.
- **A text hash recurs with no row in the standards' table** (build 01). A Run file's hash
  (05), an input fingerprint (07) and a Cleaning script's hash (33) are each one `hashlib`
  line. By reading R5, the first ticket blocked by two of them adds the row.
- **`may_import(file_name)` ignores its argument** (v1-04). Every Toolbox file may import the
  same libraries today. The seam stays because the rule may come to differ by file (for
  example, setting numpy's thread variables first).
- **Pins kept in three files** (`requirements.txt`, `requirements-newest.txt`,
  `requirements-dev.txt`, v1-04), held in step by tests. A candidate to simplify.

## Design decisions taken during the build

- **The Run plan** (v1 ticket 31, user, Q126-Q131): checked in the Toolbox, drawn by the
  Dashboard, gating the suite. Its warning thresholds (over 50 levels, one level over 95% of
  rows) are first guesses to tune against real data.
- **Gaps G1-G9** (user, Q132-Q140, build map "Gaps answered"): notebooks written by
  `new_run`; the Cleaning script contract; `eh.to_csv(clean_folder, csv_path)`;
  `example_study(folder)`; Methods entries naming functions; "was missing" indicators in
  prepare; ε², rank-biserial, Cramér's V; Welch and the rank test always both; Report size 5
  MB held, 10 MB warned.
- **Readings R1-R7** (build map, confirmed by the user): the Dashboard and guide pages are
  generated and committed; one ticket per suite table; explore proposes no transform; late
  recurring-task rows; file names; who checks the guide's sources.
- **Ticket 48 adds `new_run`'s notebook call** (`648803c`): ticket 32's `new_run` writes no
  notebook, so no ticket calls a stub. Decided by the build's lead, not the user.
- **First Toolbox version 0.1.0** (user, in ticket v1-05's session).
- **`ALLOWED` entries so far, each approved by the user:** nine from ticket v1-03 (the drift
  hook's git, the test network trap, the trap's own test, ruff's test), three from v1-05 (the
  export's git and fresh Python), two from build 01 (the threads test's fresh Python).
- **How the build runs.** Sessions could not be started over Remote Control except from the
  user's own message, so from stage 1 on, each ticket is built by a background agent with a
  fresh context. At most 6 run at once, sharing the dev checkout, each on its own files (the
  build map's ownership rule). The user allowed merging and resolving code (2026-12-03).

- **The usage log** (`633d635`): `tools/claude_usage.py` writes `usage/claude-usage.csv`,
  `usage/output.csv` and `usage/report.html`. Dates are UTC, so late-evening work lands on the
  next day. Ticket labels are matched by pattern, so the orchestrating session shows as `-`, and
  a subagent whose prompt quotes an example ticket can be mislabelled. "Stage" means v1 versus
  build, not the build map's numbered stages. `usage/baseline.json` (your estimate of the human
  effort) is yours to write.

## Questions for the next version

- **"Article" and "Citation chip" aren't in `CONTEXT.md`** (build 08, `8f6bc4a`). Both are v1-18's
  words for the Report's layout and its link to an Artifact. Add them to the glossary, or keep
  writing "the article layout" in lower case?
- **Two traps for ticket 06** (build 08): a Data packet path like `graph:...` reads as a URL
  scheme (the chip refuses it), and a standalone SVG's `xmlns` is a URL the offline policy will
  flag. 06 should name packet files without a colon and decide how SVG files carry `xmlns`.
- **The glossary's Study entry doesn't mention `raw/`** (build 22, `bae904b`): the example
  Study writes its Raw data under `raw/`, explained in docstrings only. Add it to the Study's
  definition, or leave the layout to the README?
- **The example data's shape** (build 22): 50,183 orders over 2024–2025 at six sites, a Lead
  planted at `harbour`, keyless staffing files beside them, about 1 MB. Real data will be far
  messier, so the example proves the plumbing, not the statistics.
- **The glossary's Checkpoint says a run "resumes after the last step it finished"** (build 07,
  `526a023`), but it resumes at the first step whose saved fingerprint no longer matches, and a
  long step resumes after its last saved Target or model. A rewording is in ticket 07's
  Comments. Change the glossary?
- **Checkpoint fingerprints chain** (build 07): `fingerprint_of` takes the step before's
  fingerprint, so a change upstream invalidates everything after it. Noted on ticket 37.
- **pandas 3 untested locally** (build 07): the checkpoint round trip (dtypes, labels) runs on
  the floor's pandas 2.2.3 here; only CI's newest job runs pandas 3.1.2.
- **Rename the Run file's `split_folders`?** (build 05, `3b935bb`): it means a Study's data
  splits processed as batches, and clashes with the Split's three parts. `batch_folders`?
- **Proposal ids may not be digits alone** (build 05): a rule every Proposal-making ticket
  inherits. Keep it?
- **`suite.add` names go unchecked** (build 05) until the suite tables exist (18-20, 27, 35):
  the Run file accepts an unknown method name. Ticket 37 or 41 should check it.
- **The Run file's text matches `JSON.stringify(x, null, 2)` byte for byte** (build 05),
  checked against Node 22, so the Dashboard computes the same hash. A design decision the
  Dashboard (34) must keep.
- **When the bootstrap replaces an analytic interval** (build 11, `05b4a11`): a group under 30
  rows, or no more than 25 times its squared skew in rows (Cochran's rule). The 30 is a
  convention with no primary source. Keep it?
- **Percentile bootstrap, not BCa** (build 11): simpler and memory-light, but less accurate for
  skewed statistics. Revisit if intervals look off on real data.
- **Business units first** (build 11): a difference in means and a difference in medians sit
  beside Hedges' g; ticket 26 shows both.
- **17 guide entries marked "Source checked: no"** (build 11), for ticket 53 to check before the
  first export.
- **Readings in the Workflows** (build 09, `ae2a1bf`): the Report is `Workflow.report`, run
  after the last step; every ◆ step stops the run until all its Proposals have a Decision (not
  only the Run plan's); effects' graph search proposes a graph for a later run, not a Decision.
- **Which Run file sections each step reads is build 09's reading** of the v1 Answers. If
  tickets 40 to 43 need changes, they'd all edit `workflows.py`: route them through one ticket.
- **Standalone SVG files carry the SVG namespace** (build 06, fixed in `0a83d71`): the user
  approved an `ALLOWED` entry for the namespace in `artifacts.standalone_svg_of`, an XML name
  nothing fetches. The page-reference test strips the namespace and checks everything else.
- **Packet ids `prefix:name` are stored as `prefix/name.<ext>`** (build 06), so no packet path
  holds a colon.
- **A change record's `raw_columns` are the columns it was directly made from** (build 06), one
  of three readings in ticket 06's Comments to confirm.
- **"column cache" vs the glossary** (build 04, `14691ea`): the glossary says to avoid "cache";
  no user-facing message uses it now. Add "column cache" to the glossary, or rename the module?
- **Number storage** (build 04): integers stored as float64 so a missing value is NaN; booleans
  as int8 codes; a type Decision's keys are `type`, `missing`, `strip`, `format`, `order`.
  Confirm.
- **pandas 2.2.3 reads some long numbers one digit off** (build 04): the cache uses
  `pd.to_numeric` only to spot numbers and parses each with Python's `float`. A whole number
  beyond 2**53 counts as failed rather than rounded silently.
- **pandas `.str`/`.dt` accessors hold chunks in memory** through reference cycles (build 04), so
  the read pass avoids them; a memory test holds memory flat as rows grow.
- **A column at 98.9% parsing** (build 03, `910974d`): read as "gets no Proposal of that type".
  It gets a categorical (text) type Proposal with a warning that its Decision needs a reason.
  Confirm.
- **Extra Proposals from type inference** (build 03): `unit_key:`, `grouping:` and
  `top_levels:` beside `type:` and `missing:`; `missing:` sits in the type step.
- **An ambiguous date isn't refused yet** (build 03 and 04): its Proposal has no `format`, and
  the cache would read every value as failed. Ticket 40 fixes it.
- **Streamed fits match statsmodels to 1e-8** (build 10, `5ccbf00`) for OLS, Logit, Poisson,
  negative binomial and Gamma, at any chunk size, with memory flat: OLS peaked at 4.4 MB at ten
  times the rows, where statsmodels' own OLS grew from 17 MB to 168 MB.
- **"cluster" in its statistical sense** (build 10): clustered standard errors use the word the
  glossary says to avoid. Add a line for that sense to `CONTEXT.md`?
- **Three fitting choices to confirm** (build 10): Gamma uses the log link, not statsmodels'
  default; GLM p-values use the normal distribution, but clustered ones use t with clusters
  minus 1; the negative binomial's standard errors treat alpha as known.
- **Causal graph readings** (build 14, `54b0abc`): each Node lists its `exposures` in the graph
  file (the Run file has no place for them); no edge may leave the last Node; a Calendar Node
  is recognised by its name. Confirm. Adjustment sets were checked on 1,500 random graphs
  against brute force.
- **Research v1-22's test graph needs an A → T edge** (build 14) for its own table to hold; its
  prose leaves the edge out. The research note is slightly wrong.
- **Where the Clean dataset keeps the Split's left-out rows** (build 12, `2b9f09c`): buffer rows
  and held-out-Unit rows are marked in `Split.left_out`, but the Clean dataset's `part` column
  takes only the three parts, so without a fourth level or a second column a later run would fit
  on buffer rows. Routed to ticket 40, which must choose; the build's lead leans to a second
  column so `part` keeps its three values.
- **Three Split numbers to confirm** (build 12): a Unit is long-lived when its rows span half the
  data's dates; a stratum holds its minimum sizes only with three times them; the forward buffer
  drops the 7 days before both cuts. A million rows split in 1.8 s at a 93 MiB peak.
- **What counts as a collinear group** (build 13, `c7f9ef3`): the spec gives no rule, so the
  pruning Proposal rests on the agent's own reading (in ticket 13's Readings). Confirm it.
- **VIF thresholds 5 and 10 from ISLR** (build 13), a free book, in place of the paywalled
  sources the research named. Cramér's V takes its interval from its own fast bootstrap, not
  `intervals.bootstrap_interval`. Nine more guide entries are "Source checked: no", for ticket 53.
- **A percentile helper in `intervals.py`** (build 13) could become a recurring-task row (R5).
- **Units' edge tolerance and warning share are constants** (build 17, `ee96cba`): 1 hour of
  tolerance on an edge's times and a 1% share that triggers a warning, from research v1-22. The
  Run file has no setting for either; making them settings means changing `run_file.py`. Keep
  them as constants?
- **Finding Periods always finds some** (build 16, `430aa49`): on data with no Periods the elbow
  still picks 3 to 5, so falling back to one Period rests on ticket 29's permutation test (noted
  there). Weeks start on Monday only. v1-12's STL context panel is not built; left to the Report
  (ticket 46). The planted Periods were found on 20 of 20 seeds; two years of 1.4M rows search
  in about 2 seconds.
- **Graph data readings** (build 15): the day-level trend is adjusted as a straight line plus 10
  bins; Unit columns are averaged per day on their raw values. Confirm. The beginner reader
  suggests widening the glossary's Node entry; "keyless" is not a glossary word, so refusals
  avoid it. The true 30-column skeleton was found exactly on four seeds; 160,000 rows took 1.1 s
  for the table and 0.29 s for the search.
- **Distribution fit thresholds** (build 18, `4df7e31`): at least 20 values to fit; counts up to
  1,000,000; Q–Q at 100 probabilities; AIC ranked apart for continuous and count fits. The count
  version of A² is the agent's reading of a paywalled 1994 definition. Nine more guide entries
  are "Source checked: no", for ticket 53.
- **"Subgroup" in control charts vs the glossary** (build 19, `8b97831`): `CONTEXT.md` says to
  avoid "subgroup" (it means Segment), but v1-17 Q86 and the charts use it for a chart's
  subgroups. A proposed glossary line is in ticket 19's Comments. Add it?
- **Weekly X̄ charts with hundreds of rows a week** (build 19): limits from within-week spread
  are narrow, so many weeks would fall outside them. Charting each week's mean on an I-MR chart
  is the usual answer when week-to-week variation is part of the process. Noted on 41 and 42;
  the build's lead recommends it. The table matches NIST's constants and its flow-rate and wafer
  examples; eight more guide entries are "Source checked: no".
- **The banned list reads broadly** (build 21, `6eb6189`): "average" is banned in all text (the
  check can't tell whether a measure is skewed); every form of the causal words is banned,
  including "cause" as a noun ("root cause"); so the found-edge sentence reads "or something
  unmeasured affects both" (v1-27), not the ticket's "a shared hidden cause". Confirm.
- **Banned words in already-committed messages** (build 21): `column_types.py` ("on average"),
  `graph.py` ("has no effect on the Target", "cause" in refusals), `units.py`, `workflows.py` and
  `graph_data.py` ("effect of", "cause", "averaged"). A wording sweep by the build's lead rewords
  them; 17 of 49 guide entries also use banned words, which the Report's check leaves out of the
  Methods appendix (ticket 38).
- **The Study** (build 32, `12adef7`): only a Clean dataset traces back to its run (it keeps a
  copy of its Run file); Derived sets and Causal graphs show "traced to no run" unless their
  writers keep that copy too (noted on 42). `open_study` also refreshes the Study's Dashboard
  from the Toolbox's when they differ, beyond the ticket: keep it? The build's lead added four
  recurring-task rows to `docs/agents/standards.md` (04's histogram and column index, 32's step
  fingerprints).
- **Transform Proposal rules** (build 20, `4b42631`): a transform is proposed when skew is
  beyond ±1 (Bulmer's rule of thumb); standard λ values are tried simplest first (none, log,
  square root, reciprocal); when none lies inside its interval, the nearest standard value is
  proposed without a warning; a left-skewed positive column gets no Proposal. Confirm. Nine more
  guide entries are "Source checked: no".
- **The Run plan's readings** (build 31, `af03a56`): it counts rows and Units per group from the
  Clean dataset itself, not `profile.json`; held-out floors are counted on the Validation part
  (v1-25 Q75); a column's name alone (`site_id`) never refuses it, the type Decision settles it.
  `column_types.is_identifier` mixes a name rule and a values rule; splitting it would remove
  two dummy arguments. Confirm.
- **"chunk" has no glossary entry** (build 33), though the Cleaning script's contract,
  `clean(chunk)`, puts it in front of the person. Add it?
- **The text hash** (build 01's open issue): a Cleaning script's hash is now one function,
  `lineage.script_hash_of`, with two callers; the Run file's hash and the step fingerprint hash
  JSON text, so they keep their own rows.
- **The Cleaning script template's "If/then rules"** (build 33): renamed from "Decision rules",
  which clashed with the glossary's Decision.
- **The runner's open question, decided by the build's lead** (build 37, `34500bd`): steps write
  nothing (Q102), and `StepResult` had no way to hand the runner a column cache, Clean dataset or
  Derived set. Decided option (a): ticket 40 adds a `StepResult` field naming the Study items to
  write and the runner's code that writes them, so the runner stays the one writer. New columns
  live in memory only, so a finished step that made columns runs again when a later step runs.
- **The Dashboard's readings** (build 34, `f7ae09a`): Artifact links need the run's folder typed
  in, and a file's suffix is guessed from its id's prefix; the page alone refuses accepting a
  Proposal with a `refuse` sentence and asks a reason for a `warn` (the Toolbox does so for the
  Run plan); SHA-256 is written out in the page's script, since `crypto.subtle` is missing on a
  `file://` page. Its check matched Python's sentences on 2,307 mutated Run files.
- **Graph-reading entries with no guide entry** (build 23, `2aa8d98`): Freedman–Diaconis bins,
  Tukey whiskers, the hexbin and the Q–Q plot (25 added Q–Q). Which ticket writes them?
- **Every export is refused until ticket 53** (build 25, `ab47a8c`): the export refuses a guide
  with any "Source checked: no", which today is every entry. The guide holds the banned list
  itself: 17 entries were reworded and three Ideas carry a narrow, visible allowance for the
  words they must quote. Source addresses are plain text; clickable links would need an
  `ALLOWED` entry. The `ORDINARY_WORDS` exemptions from the glossary's avoid-words are the
  agent's list: confirm.
- **"cluster" and "a group of Units" in the glossary's Segment** (build 28, `b70409c`): the
  Segment entry avoids "cluster" yet is made "by … a cluster", and calls a Segment "a group of
  Units" though naive Segments and clusters group rows. A line for each would settle both.
- **Loading a Cleaning script writes `__pycache__/`** (build 33, `908ccce`) inside the Study's
  `cleaning/` folder, as any Python import does. Harmless (Python checks the source's time), but
  it litters the Study; turning bytecode writing off around the load would avoid it.
- **Leads' readings** (build 36, `636ab67`): a Segment a column explains (boosted trees on the
  Predictors close half its gap) is a partial Lead with that check named, not dropped; two data
  checks (missing values, repeated rows) at a 5-point margin, where the research also lists
  out-of-range values and changed category codes; under 3 years persistence can't be tested,
  so every Lead in two years is partial. Confirm each.
- **The glossary's Unit "such as an order"** (build 36): Segments and Leads treat a Unit as
  holding many rows (a customer, a site). Widen the example?
- **Always-run models' readings** (build 27, `fbe8a6a`): rare levels pooled below 100 Training
  rows, with a 50-level cap; the baseline for a class Target gives each class's share as a
  constant chance rather than naming the most common class; the tree-pair rule takes a column
  and the one split directly below it only. Ten models; a million-row number Target fits in a
  45 MB peak. Confirm. Twelve more guide entries are "Source checked: no".
- **Effects drawn in the Target's units on one shared axis** (build 24, `391f3ff`): the findings
  graphs answer v1-18's units question that way. Ticket 24 imports ticket 23's private frame
  helpers; a later ticket that may edit `charts_distributions.py` or `page.py` should make them
  public. The Wilson interval has no guide entry.
- **Process slip by the build's lead** (`b249c6a`): staging the whole build folder swept in
  running agents' draft ticket edits (24's Answer). Harmless, since their own commits finished
  them; the lead now stages only the files it edited.
- **The glossary's Primary contradicts itself** (build 38, `fef9fa3`): "Only declared hypotheses
  can be primary" against "Findings that answer the Objective are primary". Which holds?
- **`Claim` lacks two fields** (build 38): the test that ran instead (Q51), and the p-value that
  the Holm and Benjamini–Hochberg guide entries say a claim shows. And are claims computed with
  or without an open Proposal's change? Both need a `records.py` change.
- **"Period set" isn't in the glossary** (build 39, `9539842`), though `run_plan`'s refusal uses it.
- **The Dashboard can't list a folder** (build 39): opening no saved graph while the Study has one
  still offers version 1; the help and save message warn, nothing stops it. Neighbouring Nodes
  join by straight lines, arcs differ from the Report's; box sizes match. The run's own Run plan
  is checked only by driving the page. The page's graph rules matched `graph.py` on 3,000 random
  graphs; driving it found a drag bug and a version-reuse bug, both fixed.
- **The cleanup sweep** (`0280d7a`, `46247e3`) did the shared-helper hand-ons below. Two effects to
  review: Report tables now print six significant figures and a hyphen minus (they had four and
  a true minus), routed to ticket 45 to settle; ω² is clipped at 0 but its interval can still
  read "0 to 0", which looks more certain than it is.
- **What the sweep gathered:** the shared-helper hand-ons from 23, 24, 31, 37,
  38 and 39 (`wording.count_of` everywhere, one table writer and the guide's CSS in `page.py`,
  `content-visibility:auto` breaking links into closed sections, `artifacts.packet_path_of`,
  public `run_plan.counted_caption` and 23's frame helpers).
- **The Report shell** (build 38): the chip's hover works in a real browser; links into closed
  sections land; a phone-width page has no sideways scroll.
- **ω² can be negative with a "95% CI 0 to 0"** (build 26, `6f7b1d7`): `effect_sizes.omega_squared`
  (ticket 11's file). The usual convention clips the estimate at 0; the build's lead does that in
  the cleanup sweep, saying so in the guide entry. Confirm.
- **The test grid's readings** (build 26): the paired t-test replaces Welch's on paired rows;
  two-way ANOVA runs only for Predictor pairs the Run file names; Brown–Forsythe's p is quoted
  beside Welch's (Q82); Fisher's exact beyond 2×2 is a p-value from 10,000 drawn tables, as its
  note says; Games–Howell is written by hand for the floor's SciPy. 19 more guide entries are
  "Source checked: no". About 11 s per Target at 20,000 rows, mostly bootstrap intervals.
- **Prepare's readings** (build 40, `3fc6145`): a "was missing" column is proposed above 1% missing;
  a rejected type is kept as free text; the Split's seed comes from the typed columns' name; the
  Split's checks compare strata only (Target-blind; 41 checks again once Targets are known); Raw
  data sources are stacked into one Clean dataset; the left-out rows and stratum weights are
  their own columns (`split_left_out`, `split_stratum_weight`), so `part` keeps three values.
  Old `typed-columns-*` folders pile up in the Study; nothing deletes them yet. Glossary words
  wanted: "Split folder", "stratum", "buffer".
- **How a step hands the runner Study items** (build 40): `StepResult.study_items` holds
  `ColumnCacheToWrite`, `CleanDatasetToWrite` or `DerivedSetToWrite`; `run.py` writes them. Only
  the export step makes columns, so 37's re-run note is moot.
- **The Copilot evaluation** (build 49): `tools/copilot_eval.py` with arms C, R and A0; one Haiku
  proxy trial scored 0 of 4 on A0, the expected baseline with no Copilot file loaded.
- **A second cleanup sweep is due** after 41: build 30's hand-ons to 10, 14 and 25; build 43's to 14, 15, 17, 21, 30, 31, 39 and 40 (an earlier contrast for Confirmation estimates among them); build 44's to 06, 23, 25, 37, 38 and 40 (graph data for number and date columns among them); fold `_listed` (five files) and `_is_number` into
  one function; one `lineage_json_of`; one public "column folder written" check; public
  identifier-name patterns in `column_types` (builds 27, 39, 40).
- **Node effects' readings** (build 30, `d59d315`): a category exposure is refused rather than
  split into one estimate per level; standard errors cluster by day when a held-fixed Node has
  no Unit key. Keep both? The E-value and robustness-value formulas wait on ticket 53's check
  (`SENSITIVITY_FORMULAS_CHECKED`). Its hand-ons to finished tickets 10, 14 and 25 (a public
  covariance on `StreamedFit`, a typo and a reversed gloss in `graph.py`'s note, two guide
  overclaims, a guide rebuild) go in the second cleanup sweep.
- **The Periods gate's false-alarm rate** (build 29, `e943d37`): on data with no Periods it keeps
  Periods 4.6% of the time, but when neighbouring weeks are strongly alike about 1 in 9 (23 of
  200). The guide says so. Doubling the block length gave 8 of 100 at a loss of power, so it
  wasn't adopted. With two years, a recurring Period reads "seen in both years, not tested on a
  held-out year" and is never primary. A Period's cost is computed in three places (cleanup
  sweep 2).
- **Proposed models' thresholds** (build 35, `0281743`): the skew trigger has no size limit (a
  λ interval of 0.96 to 0.99 still proposes Gamma and log-OLS); the spread limit 1.2 and the
  20-term limit are first guesses with no source; when the random forest and robust regression
  are proposed is the agent's reading. The proposed models peak at 61 MB at a million rows.
- **The effects steps don't use the example Study** (build 43): its keyless staffing file has a row
  per site per day, which the effects steps don't take yet (noted on 54). A held-fixed column
  with one value inside a Segment is now dropped there, or every site Segment failed as singular.
- **Prepare's Report** (build 44, `6dc2183`): the example Study's Report is 228 KB, well under
  G9's 5 MB. Number and date columns show only skew or a date span, because prepare's steps don't
  emit their graph data yet; v1-15 Q56 asks for the whole distribution, so cleanup sweep 2 adds
  it (not a new decision).
- **Explore's steps** (build 41, `c89cb95`): readings to confirm: Holm's family is one Target's
  declared Predictors; the Confirmation part's scores are primary claims; with three years or
  more every compared model is scored on Confirmation (so the Leads' persistence can be tested);
  only Segments that can be re-formed by the same values carry a Lead's persistence test; a
  Lead's miss is written in the Target's units ("41.2 in order_value's units"), since explore
  doesn't know them. Stratum weights aren't applied, since no model takes weights yet. Step 7's
  Segment tables cost about 0.9 s per Segment per model at 2,000 resamples, so a three-class
  Target could take about an hour in production; cleanup sweep 2 vectorizes `segment_table_of`.
- **Periods' steps** (build 42, `95910ab`): periods' last step now re-runs after its Decisions
  (`workflows.py` reads `("decisions",)` there) and writes the Period column's Derived set. The
  example run takes about 4 minutes. Its beginner reader's wording notes for 29, 31 and 36 went
  to cleanup sweep 2.
- **The guide's sources** (build 53, `6451279`): all 126 entries are checked first-hand and read
  "Source checked: yes". About 100 sources were replaced, using your rule of Wikipedia or a large
  trusted site (NIST, PMC, arXiv, library docs, author copies). Others kept as trusted, among
  them Minitab, MathWorld and statspolicy.gov, are listed in
  `.scratch/eda-helper-v1-build/reports/53-sources.md` for you to glance over. No formula in the
  Toolbox was wrong. The count Anderson–Darling A² stops its sum at the largest value seen, which
  costs at most about 1.5% of A² on 50 values, and the entry now says so. Seven worked examples
  in entries were wrong and were fixed. Three leftovers went to cleanup sweep 2: setting
  `SENSITIVITY_FORMULAS_CHECKED` to True, `leads.md` as a Method, and two Report sentences that
  said more than their checks.
- **Effects' Report** (build 47, `84de1ae`): about 500 KB on the example Study; estimates in
  Segments and the Confirmation part sit under one heading per graph, and a graph the data
  contradict says so above its estimates.
- **The Workflow notebooks** (build 48, `9235781`): `new_run` writes
  `<run folder>/<run folder>.ipynb` from `workflows.py`; its cells open the Study and the run,
  then `go`, `accept_all`, `decide`, and `to_csv` for prepare. The offline policy refuses `exec`,
  so the test reads each cell with `ast` and makes the same calls directly. Three step titles the
  beginner reader stopped on went to ticket 09's hand-ons.
- **Periods' Report** (build 46, `09b0f43`): 2.4 MB on the example Study; each control chart
  says how many of its weeks lie beyond its limits. It found a v1 bug, now with cleanup sweep 2:
  a three-year Study with recurring Periods crashed periods' step 5 (a numpy bool written to
  JSON). It also imported steps_periods' private names, which the sweep makes public.
- **Copilot files 00 to 03** (build 50, `2c7ba9f`): on held-out tasks the Copilot proxy (Haiku)
  scored 16 of 16 with the file (arm C), 11 of 11 with the rules (R), and 3 of 11 with no file
  (A0). The held-out tasks first mirrored the worked patterns, so the patterns were renamed and
  measured again. File 01 teaches the layout the notebooks assume: the notebook's folder holds
  `eda_helper/`, each Study beside it.
- **Leaked git daemons** (found by build 45): git's system config turns `core.fsmonitor` on, so
  every temporary repo a test made left a daemon running; 5,092 of them held about 210 GB of
  virtual memory and made tests fail with MemoryError. You approved stopping them; the tests now
  turn the monitor off (`0bc358d`).
- **Explore's Report** (build 45, `fc08295`): 2.4 MB on the example Study, 0 problems from the
  Report checks. It settled the one number format, `page.number_text`, used by `page.data_table`
  too: four significant figures, whole numbers whole with commas, 1,000 and up rounded to whole,
  and a true minus (U+2212); the first cleanup sweep's six figures and hyphen minus are gone.
  Under pytest's `-n auto` each worker builds the whole explore run again, which multiplies its
  memory; ticket 54 is told to group the slow modules.
- **Copilot files 04 to 07** (build 51, `3bf579b`): on held-out tasks the proxy scored 15 of 15
  with the files and 4 of 15 with none. File 07 now teaches changing a Proposal to the type its
  warning offers. One routing miss (a "how much bigger" question sent to 02, not 05) was fixed
  in file 00's routing table, not measured again.
- **The README tutorial** (build 52, `fb9e992`): 23 steps in `docs/main-readme.md`, from pasting
  the folder through prepare and explore on `eh.example_study("practice")` (seed 2024) to the
  Report, the Data packet, periods and effects in brief, the guide and the Copilot files. Its
  test walks every block in order on the example in a temporary folder (about 2.5 minutes).
- **Cleanup sweep 2** (`d922640` to `9faa6c8`, seven commits): Segment intervals vectorized (about
  3.4 s where they took 35 to 61 s at the same resamples, each Segment keeping its rule); one
  function each for ids, JSON numbers, lists, run Lineage, Decisions, column folders and a Period's
  cost; `SENSITIVITY_FORMULAS_CHECKED` True after ticket 53's check; an earlier contrast for
  Confirmation estimates; the three-year periods crash fixed; prepare's Report draws every number
  and date column; `leads.md` a Method; 33 recurring-task rows. Not done: weights are carried
  but no fit or score uses them (a new feature, for 0.2's fog); ticket 37's Run-file copy waits on
  you. The rest went to the fix wave.
- **The fix wave** (`30ed683` to `505474e`, five commits; the full suite passes at `-n 2`): every
  overall score, its interval and the Confirmation part's scores are weighted by the Split's
  stratum weights, and each Report says so once (your Q22); a Segment's score stays unweighted.
  Every graph a Report draws is written into the Data packet, and a test resolves every packet
  link. Explore counts its openings from the runner's record; the Objective count, a Welch against
  Kruskal–Wallis disagreement (G8) and "because The" are fixed; `page.number_text` is the one
  number format everywhere. Listed as new features, not done: a weekly quantile-bands chart (24),
  explore emitting histogram, Q–Q, box and calibration data (41), the graph file's "cause" and
  "effect" keys (15), and fitting with weights (0.2's ticket 23).
- **End to end and the memory budget** (build 54, `1430634`; the full suite passes at `-n 2`,
  2,872 tests in about 24 minutes): all five runs on one example Study pass the Report checks,
  stay under 5 MB (113 KB to 2.42 MB) and resume to the same Report. On a million orders each
  step's peak is under 1 GiB: explore 423 s and 497 MiB, prepare 147 s and 263 MiB, periods 44 s
  and 217 MiB, effects 19 s and 389 MiB. Fixed: periods' Leads read rows the Split left out;
  effects silently took the day's last staffing row (now warned); the calibration guide entry
  described a chart no Report draws; prepare Reports took 100 s to check (now 1.3 s). pytest now
  runs `--dist loadscope`, since `xdist_group` does nothing on pytest 9.2, and each module's
  runs are built once.
- **The v1 release, all but the export** (build 55, `bed5294`; full suite 2,877 passed): the
  0.1.0 change notes say what v1 does; `export_main.py` runs the Copilot check against old
  `main` before it commits and keeps the pass rates after, refusing if the checkout's Copilot
  rounds don't match dev's commit. Every commit is now by your GitHub no-reply address
  (`dc6d1e4`), and dev's earlier commits were rewritten to it before the first push.
- **The chip's hover was checked in Node, not a real browser** (build 08): the Browser pane only
  snapshots local files. A real hover check is worth doing once a Report exists (ticket 38).
