The verbatim review below comes from the `v03_16_reader` chat
`01a25697-2c6a-7661-8bdc-7827f5f408db`.

## Beginner-reader review

I read the saved Example Explore notebook and Report, checked the blanket’s Data packet citation, and read the Markov blanket, binned partial correlation, and Gaussian graphical model Guide entries. The Example did not exercise the planted-child warning, so I read the warning and Proposal wording in source. I made no edits.

### Claim to correct

- `eda_helper/leakage.py:208` says a Predictor “became related to” the Target after adjustment. The test found that the unadjusted strength was below its cutoff and the adjusted strength reached its cutoff. The current sentence implies the relationship was established to be absent before adjustment. State the two cutoff comparisons and keep “possible child” as the interpretation. The repeated-Unit warning already describes its interval evidence and gives the analyst a concrete next step: check when the Predictor is recorded.

The graph wording describes estimated adjusted associations. The blanket table makes clear that Training selects the Predictors and Validation measures their strengths and intervals.

### Reading stops, most costly first

1. **Stuck** at `docs/guide/markov-blanket.md:50–51`, “interval given by the same-part table.” I expected the name of a method or a reference I could follow. The Guide calls the one-row-per-Unit method Fisher’s z in the binned partial correlation entry.
2. **Reread** at `docs/guide/markov-blanket.md:36–38`, “the interval before adjustment must stay below its threshold.” I had to work out what the search adjusted for and which bounds mattered. Naming the candidate Predictor, the upper bound before adjustment, and the lower bound after adjustment would make the rule readable.
3. **Reread** at `eda_helper/report_explore.py:1077–1080`. The rendered Example says “The draw left 0 eligible Training rows unsampled” and then “every row, no sample drawn,” after saying the Split left out 8,456 Training rows. I expected one clear denominator. The fit considered all 20,459 eligible Training rows, then used the 19,929 with complete values.

Two shorter stops. The shared graph appears under the first Target, so I initially read it as that Target’s graph. A scope sentence could name the numeric Targets and kept numeric Predictors across the Clean dataset. In the blanket table, the row and Unit counts were easy to compare, but I went back to the notebook to learn what a Unit represented. A brief example such as several rows from one order would help there. The provenance record itself answered which Clean dataset and column sources the pre-Decision search used.
