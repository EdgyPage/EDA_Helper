# Inferring graph structure from the data

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/27-inferring-graph-structure-from-data` (df34804), file `.scratch/eda-helper-v1/research/27-inferring-graph-structure-from-data.md`

## Question

AFK. The user would like the Toolbox to infer Causal graph structure from the data, across
disparate datasets that share a Unit key or only time (ticket 21), to set beside the graphs
they draw (Q79). With numpy, pandas, scipy, statsmodels and scikit-learn only, in about 1 GB
in use (2 GB at peak), at up to millions of rows and tens of columns of mixed types: which
structure-learning methods are feasible (constraint-based PC and FCI, score-based GES,
LiNGAM, using time order as background knowledge, or a skeleton of conditional-independence
tests only); what each costs in tests, time and memory at that scale; which conditional
independence tests suit mixed types and huge n (where every p-value is tiny, so effect-size
thresholds); how datasets joined by Unit key or by time feed one search; what such a search
can and cannot claim (Markov equivalence, hidden causes, selection), and how its result is
shown honestly: as a proposed graph version the user may accept, edges with their strength,
and relationships the data doesn't support. Also how the Shipley-style check of a drawn
graph's implied independences (research 22) is done at this scale. Recommend what v1 ships,
and what to say where a search is too expensive to run.

## Answer

Resolved by research, 2026-12-03. Measured on synthetic data (Python 3.11, one thread, 1M
rows, Windows); each figure in the findings is marked measured or arithmetic.

- **One search fits:** PC-stable's skeleton search with the Nodes' time order as tiers, every
  test read off one small cross-product table built in a single pass over the column cache.
  30 mixed columns: 14 s for the table, under 0.5 s for the search; 60 columns: 38 s and
  1–7 s, peak 536–746 MiB (Kalisch & Bühlmann 2007; Colombo & Maathuis 2014; Andrews,
  Spirtes & Cooper 2020).
- **Refit-per-test tests are out:** 3–11 s per logistic or multinomial test at 600,000 rows,
  10–37 hours for a full search; kernel tests ~8 TB (Tsagris et al. 2018; Shah & Peters 2020).
- **Effect-size threshold, not p-values:** at a million rows a partial correlation of 0.003
  gives p < 0.01. Each kept edge shows its weakest partial correlation over the sets tried. A
  real but weak relationship can be missed by design (Uhler et al. 2013).
- **Curves matter more than p-values:** linear adjustment kept false edges and failed the
  true graph; adjusting each control column by 10 bins removed them at a 0.02 threshold.
- **Joining:** Unit-keyed datasets join through ticket 21's one row per Unit; any test with a
  keyless Node runs on day-level rows, adjusted for trend, season and weekday, else 365 days
  count as a million rows. Tests on later Nodes use only Units that reached them, and say so.
- **What a found edge claims:** "the earlier Node may affect the later one, or something
  unmeasured affects both" (Zhang 2008); edges inside one Node stay undirected (Verma & Pearl
  1990); no sample size guarantees the result (Robins et al. 2003).
- **Selection honesty:** search on the Training part, re-check edge strengths on the
  Validation part; effects under an accepted searched graph read the Confirmation part
  (Gradu, Zrnic, Wang & Jordan 2025).
- **Checking a drawn graph is cheap:** one test per unjoined pair given both Nodes' parents
  (Shipley 2000), 5–6 ms for six Nodes, each shown as an effect size against a noise floor; a
  passing graph is "not contradicted".
- **Recommendation for v1:** the graph check for every drawn graph, and the tiered PC-stable
  search proposed as a new Causal graph version the user may accept; ~380 lines, no new
  import. Out: FCI, GES, LiNGAM, NOTEARS, kernel tests, refit-per-test.
- **Too expensive:** the search estimates its cost per depth and stops at a time budget; the
  Report says how deep it got, and lists each drawn edge the data doesn't support as "not
  supported by the data: strength r (CI) given [set], below threshold t".
- **To check before citing:** several sources were read only second-hand, and the noise-floor
  formula is the researcher's own approximation (findings §11). 9 open questions, for the
  ticket-16 round.
