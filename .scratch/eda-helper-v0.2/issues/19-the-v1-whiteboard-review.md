# The v1 whiteboard review

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

HITL. Once v1 is built, the user reviews `.scratch/eda-helper-v1-build/whiteboard.md`: the questions waiting on them, the open issues, the design decisions to confirm and the questions for the next version. Each answer becomes a ticket on this map, a patch of its fog, out of scope, or a v1 fix made before v1 is exported.

## Answer

Resolved 2026-12-05 in one round: the user took every recommendation ("Go with all of it").
Thirty decisions, from `.scratch/eda-helper-v1-build/whiteboard.md`; items already settled
(the push, no release yet, the guide's sources, the approved `ALLOWED` entries) were left out.

**v1 fixes, made on dev before any export (the v1 fix wave 3):**
- Q1 The explore Report's "no transform was offered" for transformed columns: fix the Lineage
  step name `report.py` reads.
- Q2 Every printed hint works: the `billing_date` accept hint, the apply-edit-twice hint, and
  the notebook self-check that contradicts README step 21.
- Q3 `accept_all` skips a Proposal that fails its own check (the Split's balance rule); it
  stays open for the person's Decision with a reason.
- Q4 The strong-chain fix in `graph_data.py`: each control column's normal score joins its
  10-bin adjustment.
- Q5 For v1 the Run plan stops offering Period sections to explore; per-Period Segments are 0.2
  fog (below).
- Q6 The example Study's staffing is keyed by site. Its Periods are left as they are: the
  README's periods paragraph says a periods run writes a Period set only when it keeps a
  Period, which the example may not (trimmed by the user, 2026-12-05: Periods are optional,
  "Don't invest too much in to it").
- Q7 The README says, where it shows Leads, that every Lead in two years is partial.
- Q8 Explore's models step waits for its Decisions before Segments and the Confirmation part.
- Q9 Weekly means on an I-MR chart in place of weekly X-bar charts.
- Q11 Effects' Confirmation part says whether each estimate held up, on the same contrast.
- Q12 An estimate for a Node with no drawn path to the Target is worded as a check of the graph.
- Q14 No Gamma or log-OLS Proposal when the transform's λ interval lies within 0.9 to 1.1.
- Q16 An optional `units` per Target in the Run file, used wherever a Report writes the
  Target's units.
- Q17 The runner keeps a copy of the Run file beside each Derived set and Causal graph it writes.
- Q20 The Run file's `split_folders` becomes `batch_folders`.
- Q21 Superseded `typed-columns-*` folders are deleted after export; no `.pyc` is written when
  a Cleaning script loads.
- Q23 The memory test runs each Workflow in a fresh Python: two `ALLOWED` entries for
  `subprocess`, in the test only (the user's OK, this answer).
- Q25 `.eval-local/` goes in the top `.gitignore`.
- Q30 Guide entries for Freedman-Diaconis bins, Tukey whiskers, the hexbin and the Wilson
  interval.

**Kept as built (confirmed):** Q10 periods raises no Leads; Q13 a category exposure is refused
and errors cluster by day for a keyless Node; Q15 every build reading marked "Confirm" on the
whiteboard (bootstrap at 30 and percentile, transforms at skew 1, the fitting choices, Leads'
checks, the Split's numbers, collinear groups and VIF 5 and 10, the fit thresholds, the Run
plan's and the Causal graph's readings, omega squared clipped at 0, the Periods gate's stated
false-alarm rate, the banned list's broad reading); Q18 the notebooks' `sys.path` line; Q19
Units' tolerance and warning share stay constants; Q22 `open_study` refreshes the Dashboard;
Q24 no audit-hook entry.

**Rules and glossary:** Q26 `docs/agents/instruction-rules.md` allows bold ids and tables in
Copilot files. Q27 only declared hypotheses, and the Confirmation part's checks of them, are
primary. Q28 glossary entries for Article, Citation chip, chunk, Period set, Split folder,
stratum and buffer; lines for "cluster" in its statistical sense and "subgroup" in control
charts; `raw/` in the Study; the Checkpoint reworded; a Unit's example widened; the Segment's
wording.

**For 0.2:** one estimate per level for a category
exposure (Q13); `Claim` gains the test that ran and its p-value (Q29), each in the map's Not
yet specified. Per-Period Segments in explore (Q5) are out of scope: Periods are optional.
