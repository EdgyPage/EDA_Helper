# Beginner reader — 63

I read the public docstrings and Explore notebook, then used the existing synthetic Report and its saved data to render the changed Lead and evidence text in memory. I did not rerun the full Workflow. The example had 33 ranked fits. I could identify the five checked and tell whose errors were shown.

## Stops

- **Stuck** — `copilot/15-a-lead.md:40,48–50`, “Quote its two errors (the Segment's 90th-percentile error and the overall one)”. I asked about an interaction Lead. Its Report paragraph gives two median misses, with and without interactions. I couldn't follow this rule using the numbers shown.
- **Stuck** — `docs/guide/leads.md:21–23`, “every model the run fit”, and `docs/guide/segment-error-measures.md:47`, “for every model and every Segment”. I expected five tables and wondered where the other 28 went. Both entries are queued for 66. Two more linked entries say “The Report scores each model” (`docs/guide/tree-on-errors-and-scan.md:30–31`) and “shows how far each model misses” (`docs/guide/segment-clusters.md:20–21`).
- **A reread** — `eda_helper/notebooks.py:93–95`, “a Segment where every model with a Segment table misses by more than overall”. I expected every Lead to require a shared gap. `CONTEXT.md:145–148` gave me the same definition. Only `copilot/15-a-lead.md:23–24` and the Report explained how an interaction Lead can appear on its own.
- **A reread** — `docs/guide/tree-on-errors-and-scan.md:28–29`, “both searches use the Validation misses of the model chosen best overall”. I expected the graph's winner to find the Segments. `eda_helper/report_explore_segments.py:70–71` says the tree and scan use “the best kept model with interactions”, which can be a different fit.
- **A moment** — `eda_helper/wording.py:284–286`, “among the 5 models fit and compared here”. I first read five as the total fitted. The names above the Lead and the definition of `models_fit` in `eda_helper/leads.py:188–189` cleared it up.

## Claims stronger than the evidence

- `eda_helper/report_explore_segments.py:39–40`, “A Lead is a place to look, found as the worst of many Segments, so its miss on the Validation rows looks worse partly by chance.” The first listed Lead needn't be the worst Segment for the displayed model. Chance can inflate the miss, but the numbers don't establish that it did.
- `docs/guide/segment-error-measures.md:95–97`, “A large gap may mean the model is wrong for this Segment, or that something acts here that no column measures; the Leads step checks which before it calls a Segment a Lead.” The checks leave the reason open.

## Three costliest stops

1. Applying the Copilot rule to an interaction Lead.
2. Reconciling five tables with the guide’s promise of every model.
3. Understanding how a Lead can exist without a shared gap.
