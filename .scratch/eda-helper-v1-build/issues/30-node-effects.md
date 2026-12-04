# Each Node's effect

Type: task
Status: resolved
Blocked by: 10, 11, 14

## What to build

`eda_helper/effects_models.py`: one total-effect model per Node and exposure, never one big
regression read as every effect.

- Several exposures per Node, each estimated separately, with the adjustment set ticket 14
  reads from the graph; a standardized OLS (numeric Target) or Logit (yes/no) estimate with
  robust standard errors, clustered by day where a keyless Node joined by time, with a warning
  below 30 clusters.
- A continuous exposure's effect from its 25th to its 75th percentile, in business units first.
- Sensitivity: the E-value for a yes/no Target and the robustness value for a numeric one, both
  starting "source checked: no" until ticket 53 checks their formulas.
- Effects per named Segment, Benjamini–Hochberg across them; effects under each graph of the
  run's list side by side, one multiplicity family.
- Every effect worded inside "If the drawn graph is right and complete, …" (ticket 21), with the
  share of Units that dropped out; "Units passing on days with…" for keyless Nodes. No
  direct/indirect split.

## Files

- `eda_helper/effects_models.py`
- `tests/toolbox/test_effects_models.py`
- `docs/guide/` entries for the total-effect model, the E-value and the robustness value

## Implements

v1-22 (one total-effect model per Node; O-set adjustment; standardized OLS or Logit with robust
SEs; no direct/indirect split; cluster SEs on the bucket; E-value and robustness value; the
wording); v1-21 Accept B (25th to 75th percentile; warning below 30 clusters; no
direct/indirect; E-values once checked), Q39 comment (several exposures per Node), Q68 (side by
side, one family), Q71 (clustered by day), Q72 (drop-out share); v1-25 Q78 (per named Segment,
BH across).

## Done when

- Tests hold, on synthetic data drawn from known graphs with known effects: the estimate's
  interval covers the true effect with the O-set and misses it when a collider is adjusted; the
  cluster warning fires under 30; every sentence passes the banned-wording check as effects'.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The wording and guide entries
  are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd` (the tests were red on the stub, then green). There are 44 tests in
`tests/toolbox/test_effects_models.py`, on synthetic deliveries drawn from a known graph
(4,000 Units; pick hours 0.5 days an hour and rushed 0.8 days planted; distance and site
confound; complaints a collider; on time a Logit) and on keyless staffing data, 40 Units a day.

- **`node_effects_of(table, graphs, *, targets, day_columns, dropped_out_share, segments)`**
  returns one `NodeEffect` per Target, graph, Node, exposure and Segment (every Unit first).
  Each exposure gets its own model with ticket 14's `adjustment_set`: the O-set, or its
  stand-in. The model is OLS with HC3 for a numeric Target and a Logit with HC0 for a yes/no
  one, both streamed by ticket 10's fits. Standard errors are clustered by day, with t on days
  less one, when the exposure's Node or a held-fixed Node has no Unit key; a sentence warns
  below 30 days.
- **Standardized, 25th to 75th percentile.** OLS gives the slope times the span (ticket 11's
  `percentile_contrast`). The Logit gives the mean predicted share at the high end less at the
  low end, in percentage points, with a delta-method interval. A yes/no exposure moves from no
  to yes. Segments reuse the every-Unit contrast. The smallest valid set is fitted again on
  the same Units, and a sentence says when the two lie further apart than the interval is wide.
- **Sensitivity.** The E-value (with the ratio of shares and its CI) for a yes/no Target and the
  robustness value for a numeric one, each for the estimate and its interval, as
  `e_value_of`, `interval_e_value_of`, `robustness_value_of` and
  `interval_robustness_value_of`. `SENSITIVITY_FORMULAS_CHECKED = False` adds "not yet checked"
  until ticket 53.
- **One family per Target**, across graphs, Nodes, exposures and Segments, adjusted by
  Benjamini-Hochberg; effects not estimated (an unmeasured blocking Node, a category exposure,
  equal quartiles) carry `why_not_estimated` and count in no family.
- **Wording.** Every claim opens "If the drawn graph is right and complete, …"; later sentences
  pass the banned check with `inside_conditional=True`. The drop-out share is stated.
  `effects_table_of` feeds ticket 24's `effects_chart`.
- **Shown by:** coverage of the planted effect under the O-set, misses under the collider and
  the missing-confounder graphs; agreement with statsmodels (OLS HC3, Logit HC0, cluster
  t(59)); the published E-value and robustness-value examples.
- **Guide:** `total-effect-model.md`, `e-value.md`, `robustness-value.md`, each "Source
  checked: no". guide.html is not rebuilt (see Comments).
- **Beginner reader:** [report](../reports/30-beginner-reader.md).

## Comments

- **From build 21 (wording, `6eb6189`):** an effect claim that runs past one sentence needs `inside_conditional=True` for its later sentences. Research 22's E-value sentence "For the CI to include no effect" is banned: write "to include zero".

- **From build 24 (findings graphs, `391f3ff`):**
  `effects_chart` takes one table with a row per graph, Node and
  exposure: `graph`, `node`, `exposure`, `contrast` (such as "from 8 to 14 staff, its 25th to
  75th percentile"), `estimate`, `low`, `high` (the Target's change across the contrast, in its
  units), `n`, and optionally `note` (why one wasn't estimated, the estimate NaN).

**Readings this ticket took (confirm or correct).**
- **A yes/no Target** is one whose whole column is true/false or 0/1, decided once per Target.
  A category Target or exposure is refused into `why_not_estimated`, asking for a yes/no
  column per level.
- **`day_columns`** maps each keyless Node's name to the Unit table's column holding the day
  each Unit passed (such as "staffing: day read for delivery"); a keyless Node with none is
  refused.
- **The robustness value reads the plain (classical) t**, as Cinelli and Hazlett define it, not
  the HC3 or clustered one; when clustered, a sentence says it may look sturdier.
- **The E-value's interval form** is for the ratio's CI to reach 1 ("to include zero" on the
  difference); it is 1 when the CI already holds 1.
- **StreamedFit exposes no covariance**, so `effects_models.py` imports `streamed_fits`'s private
  helpers (`_final_sums_of`, `_sandwich_of`, `_cluster_middle_of`, `_chunks_of`,
  `_chunk_rows_of`), with a comment. It also imports `wording._joined_as_list`.

**For other tickets.**
- **10 (streamed fits):** expose a public `covariance` (and the cluster count) on `StreamedFit`,
  so `effects_models.py` can drop its imports of the private helpers.
- **14 (graph rules):** the same-Node note says "could hide part of the how pick hours affects
  the Target" (a word missing), and its gloss "(put in the effect model beside …)" follows
  "not held fixed", so it reads as the opposite. Both surface in effects' sentences.
- **25 (Statistics guide):** guide.html is not rebuilt, since rebuilding would take in other
  tickets' unfinished entries; rebuild it with the three new entries. `adjustment-sets.md`
  states the O-set's narrowest interval without its conditions, and
  `if-the-drawn-graph-is-right.md` says an E-value of 1 means anything unmeasured could explain
  the estimate.
- **43 (effects' steps):** name the Unit table's columns as the graph's are; pass `day_columns`,
  `dropped_out_share` (the share of Units not reaching the end) and `segments` (boolean masks,
  one per Unit row); build the ledger's entries from `NodeEffect`.
- **47 (effects' Report):** give `effects_chart` `effects_table_of(effects)` filtered to
  `segment == effects_models.EVERY_UNIT`; link the entries total-effect-model, e-value,
  robustness-value, adjustment-sets, if-the-drawn-graph-is-right, percentile-contrast and
  benjamini-hochberg.
- **53 (formulas checked):** check the E-value and robustness-value formulas against their
  sources, then set `SENSITIVITY_FORMULAS_CHECKED = True` and "Source checked" in the three
  entries.
- **New file outside Files:** `.scratch/eda-helper-v1-build/reports/30-beginner-reader.md`, the
  report the Definition of done links.

**For the user.**
- "cluster", in its statistical sense, isn't in the glossary; the Toolbox says "clustered by
  day". Add it to `CONTEXT.md` if you want it defined.
- A category exposure is refused rather than split into its levels; confirm this, or ask for
  one estimate per level.

**Code review** (2026-12-04, the change uncommitted; `review-standards` and `review-spec` on
Sonnet).

Standards axis, fixed:
- the comma added by string slicing to the claim: the claim is now built in clauses;
- string flags as bare literals: now constants (`OLS`, `LOGIT`, `E_VALUE`, `ROBUSTNESS_VALUE`,
  `EVERY_UNIT`);
- the contrast dict mutated in place: now copied;
- bare `None` and `1.0` stand-ins: named (`LOGIT_DISPERSION`, `INTERVAL_LEVEL`);
- a share of zero could divide by zero in the ratio: refused;
- `clusters` named what are days: now `days`;
- stray blank lines.

Standards axis, answered and left:
- **"New public names":** the eleven are `eda_helper`'s, unchanged; module functions are the
  Toolbox's insides, as tickets 14 and 21 answered.
- **Private imports from `streamed_fits` and `wording`:** kept, with a comment, until ticket 10
  exposes the covariance (above); neither file is this ticket's to edit.

Spec axis, fixed:
- clustering only on the exposure's Node: now also when a held-fixed Node is keyless (test);
- the yes/no Target decided per model: now once per Target from its whole column (test);
- the minimal-set model on different rows: now on the O-set model's rows (test);
- the private imports' comment now points to these Comments.

Spec axis, kept:
- the Levels chosen (Beyond, Black Belt, Beyond) for the three entries;
- the p-value sentence, the ratio of shares, the rounding and the extra refusals, which the
  beginner reader asked for.

- **From build 43 (effects steps, `94a0a35`):**
  - Let `node_effects_of` take an earlier contrast, so the Confirmation compares like with like
    (the beginner reader's #1).
  - Word an estimate under a graph with no path as a check of the graph (#2).
  - Use the per-Unit wording when the exposure's own Node is keyed (#5).
  - Add units to the claim, and simplify the sensitivity sentences (#6, #9).
  - `_held_within` (43) has no test in `test_effects_models.py`; add one there.

- **From build 47 (effects Report, `84de1ae`):**
  a day-clustered model of a keyed exposure is worded "Units passing
  on days" (`is_keyless=day_column is not None`); "−0.0 percentage points"; flip
  `SENSITIVITY_FORMULAS_CHECKED` with its test, since 53 checked both formulas.

- **Done in cleanup sweep 2 (`d922640`):** `node_effects_of(earlier_contrasts=)` used by the Confirmation; no-path claims worded as a check of the graph; per-Unit wording unless the exposure's own Node is keyless; units on claims, `estimate_text`, simpler sensitivity sentences; `_held_within` tested; `SENSITIVITY_FORMULAS_CHECKED` True.
