# Ticket 15 beginner reader

I read the Explore workflow, public help, Report, Model card and plot wording, and relevant Guide entries and frozen tests. The ticket records a 5,094,369-byte synthetic Report. I could inspect its source and assertions, but the saved HTML path was unavailable.

### Biggest stops, in order

1. **Stuck — `docs/workflows.md:121`, “Fit the models on every Predictor offered.”** I expected the Workflow to explain which features appear automatically, which I request under `columns.features`, and which require an approved Proposal. The Report links fitted names to Lineage and exact settings, but I had to piece together how each feature got there.
2. **Reread — `eda_helper/steps_explore.py:2260`, “score is close to the best.”** I had to look up what *close* meant and which direction was better. The table headings leave the metric and interval definitions implicit. Training sets the edges and checks Unit support. Validation compares fits on identical rows. I also initially read “unbinned” as replacing the original Predictor, although the comparison adds bins alongside it.
3. **Reread — `eda_helper/predictions.py:90`, “read the way the run read its own.”** I expected the same feature rules on any Raw file. The missing-reference refusal appears only at prediction time. Saved refits use the original Clean data. New-file group ranks and lags need reference rows, and saved target-encoding means assume new Units.

### Other stops

- **Reread — `eda_helper/steps_explore.py:2459`, “outside Unit support.”** The Guide explains that support counts other Training Units at the same level, whereas each eligible row contributes to the mean. The Proposal left me guessing what population the min and max summarize.
- **Moment — `eda_helper/report_explore.py:1684`, “An empty interval means it was unavailable for that coefficient.”** The separate fit warning explains which generated terms repeat information or never vary. Beside the formula, I still wondered whether a displayed zero was estimated.

### Overclaims

`docs/guide/target-encoding.md:18` says “The guided search can also try a Proposal you have yet to answer.” That reads as available today. The guided feature search wiring remains open in ticket 38.
