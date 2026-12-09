# Experiment designs and checks

Type: task
Status: resolved
Blocked by: 02, 10

## What to build

D37 Q10 and Q11's analysis, in `designs.py`:

- reading the design: A/B and A/B/n, full factorials (2-level and general), 2-level fractional
  factorials with the aliased terms found from the model matrix's rank and named, randomized
  blocks as a fixed term; the out designs named with their reasons;
- a number response: OLS on factors coded -1/+1, a Type II ANOVA through statsmodels'
  `anova_lm`, two-way interactions by default and three-way when named; a yes/no response: a
  Logit with differences in percentage points; each effect in the response's units with its
  95% interval; Lenth's PSE for an unreplicated design;
- the checks, each a warning: sample ratio mismatch (chi-square against the planned shares,
  p under 0.001), balance by the standardized mean difference past 0.1 (`split.py`'s, made
  public and taking any group coding), cell counts with empty cells named, standard errors
  clustered by `randomized_by` where it isn't the row, and the residuals' inputs;
- intent to treat where `compliance` shows rows didn't get their assignment.

## Files

- eda_helper/designs.py
- eda_helper/split.py
- tests/toolbox/test_designs.py (new), tests/toolbox/test_split.py
- docs/guide/: factorial-designs, aliasing, sample-ratio-mismatch, lenth-pse (new)

## Implements

D37 Q10, Q11.

## Done when

- On a synthetic 2^(4-1) design the aliased pairs are named and the planted effects found; a planted assignment skew trips the SRM warning.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_designs.py` (new) pins `designs.py`'s public seam as the tests define it: `design_of(columns, factors, *, block=None)` (a record with `kind`, `aliases`, `alias_lines`, `replicated`, `cells`, `empty_cells`, `block`, `warnings`), `effects_of(columns, design, response, *, three_way=(), randomized_by=None, compliance=None)` (`effects` indexed by term with `effect`/`lower`/`upper`, `anova`, `lenth` with `pse`/`margin`, `clustered_by`, `fitted`, `residuals`, `intent_to_treat`), `lenth_pse`, `sample_ratio_of(groups, planned_shares=None)` (`p_value`, `warning`), `balance_of(columns, groups, balance_columns)` (`warnings`), `OUT_DESIGNS`, the four guide entries, and scaling along rows (the whole read, fit and checks, 250,000 to 500,000) and along the balance column count (4 to 8, time and flat peak); `tests/toolbox/test_split.py` adds `split.standardized_mean_difference(numbers, codes, first, second, *, kept=None)`.
- Implement phase: `designs.py` built as the tests pin it. Records are `Design`, `DesignEffects` (field `target`, the glossary's word for the response), `Lenth`, `SampleRatio` (with `counts`) and `Balance` (with a `table`). `split._standardized_mean_difference` is now the public `standardized_mean_difference(numbers, codes, first, second, *, kept=None)`, and split's three callers use it. The four guide entries are written, with "Source checked: no". `aliasing` is a Method that runs as `designs.design_of`, since `test_the_seven_ideas_have_their_entries` fixes the list of Ideas. Choices the ticket left open: a design reads as a 2-level fraction when the combinations run are a power-of-two share whose main-effect columns are balanced and orthogonal; otherwise it is a full factorial with its empty cells named. Aliasing is found by rank over the distinct runs, and of each aliased pair the first term is kept. Each effect is a contrast between a high and a low row of the model matrix: a 2-level term +1 against -1, and a level of a Factor with more levels against its first level. An interaction that involves a Factor with more levels appears in the ANOVA only. A yes/no effect is the change in chance at the design's centre, with a delta-method interval, and that Target has no ANOVA. A numeric 0/1 Target is read as yes/no. Clustered intervals use t with (clusters - 1) df. Balance compares each group against the first in sorted order. Lenth's PSE is used only for an unreplicated design with a number Target, and its margin uses t with m/3 df.
- Review fixes, applied: `design_of` and `effects_of` now build their lists of named columns with `if ... is not None` appends rather than nested conditionals. `CONFIDENCE` is gone: `effects_of` takes `level` (0.95 by default, as `bayesian_network` and `conformal` do), and its intervals use `intervals.interval_ends_of` and `intervals.normal_reach_of`. The clustered t's degrees of freedom are an `if/else`. A `randomized_by` that holds one value is refused (its t would have had 0 df). Lenth's PSE is given only when every Factor has 2 levels, because a level-against-first contrast isn't one of Lenth's orthogonal effects. Docstrings now say the ANOVA comes from the unclustered fit. `_categories` takes a size, and the block's categories use it too.
- Rows for the one-function table: | A standardized mean difference between two groups | `split.standardized_mean_difference` (15) |; | Lenth's pseudo standard error of unreplicated effects | `designs.lenth_pse` (15) |; | Reading an experiment's design (kind, aliases, cells) | `designs.design_of` (15) |; | A designed experiment's effects on a Target | `designs.effects_of` (15) |.
- Review answers, declined: (Standards 5) `balance_of` and `sample_ratio_of` loop over groups and columns, never over rows: each pass is vectorised over rows, groups are few, and the tests time rows and the column count. (Standards 6) "unit of randomization" stays lower case: the glossary's Unit is a thing followed through a Causal graph, a different idea. (Repeated Switches, Primitive Obsession, Data Clumps, Mysterious Name) these are private to `designs.py`. The `f<i>`/`y` names follow statsmodels' formula strings, and `_model_rows` documents them. A per-Factor kind record would add a type to save a `len == 2`. (Duplicated aliases) `_fitted_terms` recomputes aliases on purpose: it runs over the fitted rows (after missing values are dropped) and over the named three-way terms, neither of which `design.aliases` covers. (Block `_levels_of` twice) `design_of` refuses early, and the block's levels aren't part of the Design record. (Speculative "the terms before it") a 2-level fraction whose term is aliased with a sum of kept columns (an alias of three or more) reaches it, so it stays. (Spec scaling) the column-count test times the count as well as checking a flat peak, which meets "each at most 2.5 times as long; memory flat as the count doubles". (Spec empty cells of a fraction) a fraction's unrun combinations are its design, not gaps, so they aren't warned about.
- Wording: the [beginner reader report](../reports/15-beginner-reader.md) (its worktree path left out, since no tracked file holds a user path). Fixed: "Factor" capitalised and "A/B design" for "A/B test" (stop 7); the 2-level coding says sorted order with a "hi"/"lo" example (stop 2); the block is "fitted as one more term" (stop 8); Type II glossed (stop 9); clustering glossed (stop 10); a number Target of only 0 and 1 is said to be read as yes/no; `effects_of`'s docstring split into short sentences and says what `effects` holds (stop 4); each public function has a `>>>` line, and `design_of` says `columns` can be a DataFrame and its result goes to `effects_of` (stop 3); `balance_of` says "first in sorted order"; the guide's "halved" has a worked number (stop 14), the delta method is glossed (stop 11), Lenth's entry says two levels each (stop 6), and aliasing names which term is first (stop 13). Left for the user: stop 1 (a mixed design's 2-level effect read at the other Factor's first level, not its centre: code and docstring), stop 5 (t-intervals against Lenth's margin), stop 12 (the template's Level and Source checked lines), stop 15, the row name not showing which level is subtracted, main effects aliased with three-way terms not named, and the claims: the SRM and balance warnings' verdicts, "What `design`'s Factors do" with no check of random assignment, "widens the intervals to match", and Lenth's "pass" with no multiple-comparison note.
