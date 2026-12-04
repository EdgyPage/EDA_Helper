# Checking the guide's second-hand sources

Type: task
Status: resolved
Blocked by: 11, 13, 15, 16, 18, 19, 20, 25, 26, 27, 28, 29, 30, 35

## What to build

Every Statistics guide entry that records "source checked: no" is checked against its primary
source, so the export, which refuses a guide holding a "no" (v1-29 Q120), can run. v1-29 names the
ones that start at "no": Bergsma's (2013) bias correction for Cramér's V (ticket 13); the E-value
and robustness-value formulas, including the conversions for continuous Targets and common
outcomes (ticket 30); Tufte's lie-factor threshold of 0.95-1.05 (used by ticket 38's checks);
Shipley's test and the noise-floor approximation (ticket 15). Also any other entry a method ticket
left at "no" (every ticket that adds entries is resolved first, so no entry is edited by two
sessions at once). For each: read the primary source, correct the entry and the code it documents where
they disagree (raising it with the user first, since a formula change changes results), and set
"source checked: yes" with the source's full reference. A source this session can't reach (behind
a paywall) is listed for the user, and its entry stays "no".

## Files

- `docs/guide/` the entries checked (only their text)
- where a formula is wrong, the one Toolbox file holding it, after the user's OK, and its test

## Implements

v1-29 Q120 (each entry records whether its source was checked; the export refuses a "no"; the
second-hand sources listed); v1-08, v1-10, v1-22 and v1-27's own "to check before citing" notes.

## Done when

- No guide entry says "source checked: no", or each that does is listed in this ticket for the
  user with the reason.
- The Definition of done in `CLAUDE.md`. Entries changed are what a user sees: the beginner reader
  reads them.

2026-12-03, the user: "Use Wikipedia as a primary source where it makes sense or some other
large trusted site. I don't want the job of vetting naughty urls in documentation." So no source
goes to the user. Where a cited source is paywalled or unreachable, re-cite the entry to a
freely readable page on Wikipedia or another large, trusted site (a standards body, a
university, NIST, a library's documentation) that supports the claim, or trim the claim to what
such a page supports. Then mark it checked. This replaces "listed for the user" above.

## Comments

- **From build 36 (Leads, `636ab67`):** `docs/guide/leads.md` should now run as `leads.leads_of` (Kind: Method, not Idea) and state the rules: measurably worse = adjusted p-value under 0.05 and a gap above 0 (not the interval its "Read the gap's interval" implies); the column check (boosted trees out of fold by Unit, half the gap after the Segment's median miss); the two data checks and the 5-point margin (not "a run of missing values"); it counts "four checks" where the sentence names three; "clusters of Units" should be "rows". Rebuild `guide.html` after.

- **From build 27 (always-run models, `fbe8a6a`):**
  12 new entries start at "Source checked: no".

- **From build 24 (findings graphs, `391f3ff`):**
  the calibration curve (equal-count bins, Wilson score
  interval) and the Wilson interval itself are methods with no entry; this ticket's Files list
  none.

- **From build 26 (the test grid, `6f7b1d7`):**
  19 entries start at "Source checked: no".

- **From build 30 (Node effects, `d59d315`):**
  check the E-value and robustness-value formulas against their
  sources, then set `SENSITIVITY_FORMULAS_CHECKED = True` and "Source checked" in the three
  entries.

- **From build 29 (testing Periods, `e943d37`):**
  both entries say "Source checked: no". Read through a fetch this session: Wikipedia "Permutation test" ("Method", "Limitations"), "Cross-validation (statistics)" ("Holdout method"), "Multiple comparisons problem", and "Bootstrapping (statistics)" (only its "Block bootstrap" heading; the body was cut off); arXiv 1306.4933 section 2.4 and 1603.05766 sections 5 and 6.2. Jewell, Fearnhead and Witten (2022) isn't cited: its arXiv number couldn't be confirmed.

- **From build 35 (proposed and named models, `0281743`):**
  16 new entries start at "Source checked: no".

## Answer

Done, 2026-12-04. All 126 entries in `docs/guide/` now say "Source checked: yes", each against
sources read first-hand this session, on the user's policy: a book, paywalled paper or dead
address was replaced by a free page on a large trusted site that supports the claim, or the
claim was trimmed. `eda_helper/guide.html` is rebuilt (126 yes, 0 no). The per-entry record
(source read, what was checked, what changed) is
[reports/53-sources.md](../reports/53-sources.md).

- **Formulas.** None in the Toolbox disagrees with its source. The E-value matches Mathur et
  al. (2018); the robustness value and its interval and extreme forms match the sensemakr
  package's code line for line (Darfur: 13.9%, 7.6%); Games-Howell matches SciPy's; the count
  A² is the definition's integral over a count distribution, its sum stopped at the largest
  value seen (at most about 1.5% of A² on 50 values; the entry says so).
- **Examples corrected in entries** (the code was right): Mann-Whitney's, one-proportion's,
  Welch's t, Wilcoxon's and Games-Howell's p-values, omega squared's 0.11 -> 0.12, the odds
  ratio's digits.
- **Hand-ons.** Build 36's Leads rules are written in (measurably worse, the column check, the
  two data checks and 5-point margin, one condition plus three checks, rows not Units). Build
  30's two overclaims are fixed. Build 29's and 35's entries are checked. Build 24's Wilson
  interval is explained in calibration-curve and risk-difference, not given its own entry.
- **Not done, needing a test changed outside this ticket's reach:**
  `effects_models.SENSITIVITY_FORMULAS_CHECKED` stays False, since
  `tests/toolbox/test_effects_models.py` asserts False; set it True and turn that test round
  together. `leads.md` stays Kind: Idea, since `tests/repo/test_build_guide.py`'s IDEAS list
  holds it; build 36's Method / `leads.leads_of` needs that list changed.

Review: Standards and Spec axes (`review-standards`, `review-spec`, Sonnet). Spec's two
mediums are the two items above. Standards asked for `https://` on addresses: answered, ticket
25's test refuses a scheme, so plain addresses are the rule. Its citation-style variance
across batches (`:` or `.` after an address, "&" or "and") is left: the template doesn't fix
one, and a script pass over 126 files is its own small task. Its note on long Sources lines
and on the smearing preprint are answered in the beginner reader's report. Beginner reader
(Opus): [reports/53-beginner-reader.md](../reports/53-beginner-reader.md); its three costliest
stops and two overclaims are fixed, the rest noted there.

For the user: the two fixed Report sentences that overclaim (the Lead's "No column we have
explains the gap", Brown-Forsythe's "spreads likely differ"), and the code notes in the
report's "For the user".

- **Done in cleanup sweep 2 (`d922640`):** `SENSITIVITY_FORMULAS_CHECKED` True; the Lead's and Brown-Forsythe's sentences say only what their checks cover (`21b737f`); `leads.md` a Method (`a2d6dd3`).
