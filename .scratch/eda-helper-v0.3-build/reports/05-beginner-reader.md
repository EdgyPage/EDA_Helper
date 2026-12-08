# Ticket 05 beginner reader

I read the public entry points, the synthetic Explore notebook, the available synthetic Explore, Periods, and Effects Reports, and the changed Report templates and guide entries. The rendered samples predate ticket 05. The observations about the new output come from the current templates and focused test assertions.

## Wording stops

- `eda_helper/report.py:551–566` and both guide examples, “p = 0.004, 0.012 after Holm’s adjustment” and “p = 0.003, 0.040 after Benjamini-Hochberg.” **A moment.** The effect, interval and row count give me the right reading order. I inferred the second number was also a p-value from the guide’s lead-in. In the Report alone, “adjusted p = 0.012” would make the numbers unambiguous.
- `eda_helper/report_explore.py:870–897` and `eda_helper/suite_tests.py:1625–1631`, “disagree at the 5% level.” **A reread.** I thought the tests might give effects in opposite directions. The code compares their original p-values with the run’s cutoff. The caption could explain what disagreed in those terms. “The Test ledger gives both p-values” also took a search because the Claim link goes to the main test only.
- `eda_helper/report_explore.py:1792–1809` and `eda_helper/segments.py:59`, “the same model’s overall share” and “The interval treats the observed overall share as fixed.” **A reread.** I expected a comparison with the other rows. I did not know whether “overall” meant every row on this split, including the Segment, or a benchmark from Training. I also had to read `docs/guide/segment-error-measures.md:77–78` to learn that the p-value asks whether the Segment’s share is *higher*. The interval shows the range for the Segment’s share minus that fixed observed baseline.
- `eda_helper/report_explore.py:395–403` and `eda_helper/report_explore.py:1796`, “Find … tested Segment comparisons under” and “Tests of found Segments.” **A moment.** The Summary link takes me to the appropriate Target and split. I still have to locate and open the comparisons within that section. Inside the group, the model heading, shared evidence and per-comparison ledger link give me the context I expected.
- `docs/guide/holm.md:17–19` and `docs/guide/benjamini-hochberg.md:18–23`, “Each Target has its own family” and “one family per Segment table.” **A reread.** I needed an example of what counts as one family. Naming the Target and, for the Segment case, the model and split would help me decode the count after the adjusted p-value.
- `eda_helper/report_periods.py:330–338` and `eda_helper/period_tests.py:316–321`, “did as well.” **A moment.** I had to go back to find what the shuffles matched. “Had a period pattern at least as strong as the observed one” would keep the comparison beside the count.

## Claims and behavior stops

- `eda_helper/segments.py:86–89`, the Validation p-value “is smaller than a fresh one would be.” **Stuck.** Reusing the same rows to find and test a Segment can make the p-value look too small. The numbers cannot tell me the direction of the difference for an individual test on fresh rows. The Confirmation copy correctly identifies the rows the search never saw. The observed-baseline interval still conditions on the reported overall share.
- `eda_helper/report.py:1259–1263`, “Every interval here is a 95% interval; a claim is judged at 5%.” **A reread.** This made me look for a missing p-value on Confirmation model scores and the Effects graph check. Those are interval-only results. Tested Claims report a p-value and a ledger link. Naming the cutoff as the test cutoff would make both readings fit.
- `eda_helper/charts_distributions.py:225–237`, `eda_helper/page.py:392–399`, and `eda_helper/report.py:1538–1547`, “Test ledger row …” and “Other tests drawn here.” **Stuck.** The opening Causal graph, fixed Effects figure and requested Effects plot name the tests and rows in the caption and SVG description, with the p-values in their evidence. The caption prints logical row IDs as plain text. I could neither follow an ID nor find the same ID in the visible ledger. The Claim’s “Test ledger row” link does take me directly to its row.
- `docs/guide/holm.md:10–13`, “ten tests have about a 40% chance of at least one.” **A reread.** That calculation assumes independent tests under their null hypotheses, whereas the next section correctly says Holm’s procedure does not require independence. `docs/guide/benjamini-hochberg.md:12–14`, “of 20 findings kept, about one may be a false alarm,” also risks sounding like a guarantee for this Report. The expected share is a long-run property under the listed assumptions.

## Three costliest stops

1. Working out which Segment rows define the baseline, what the one-sided p-value asks, and what the Validation search does to its interpretation.
2. Trying to get from an Effects figure’s displayed row ID to the Test ledger.
3. Determining whether a rank-test disagreement meant an opposite effect or original p-values on opposite sides of the cutoff.
