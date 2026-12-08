## Beginner-reader review for ticket 34

I read the Explore notebook, both saved Reports, their linked Data packet tables, and the relevant Statistics guide entries.

### Stops, most costly first

1. **Stuck on the row numbers.** The example Report at line 241 and the planted Report at line 182 say, “The row numbers count from 1 in the Clean dataset.” The Isolation forest guide at lines 33–34 says, “The Toolbox shows zero-based row positions in the table you pass.” I had to identify which instruction applied to the CSV. The Guide could name the public Python helper for zero-based positions and the Workflow packet for one-based row numbers.
2. **Reread the unusual-row count.** Both Reports put “marked the highest-scoring 1% of eligible Training rows” near the total marked across all three parts. The packet resolves it. The example’s 387 marks split into 199 Training, 96 Validation and 92 Confirmation. The planted run’s 487 split into 5, 241 and 241. Separate counts would make clear why later parts can have many more marks. “A later row at the cutoff is marked if that score is above the lowest Training score” also took a reread to understand what happens on ties.
3. **Looked up what counts as a large miss.** The planted Report at line 268 says, “The share of large misses was higher in the unusual rows than in Validation overall for 2 of 2 compared models.” The Segment guide at lines 19–22 defines the cutoff. The packet gives the size, 11.2% versus 10.0% for both models across 241 unusual Validation rows from 62 Units. Reporting the shares alongside the model count would let a reader gauge the difference.

### Other stops

- **A moment at PSI’s blank cells.** The planted Report at line 185 labels several blank year PSI values “large” and says “a bin occurs in only one group.” The PSI guide at lines 22–28 explains the blank. The saved Reports have a Segment guide link, but neither links the Isolation forest, PSI or adversarial validation entries from the drift section.
- **A moment at “Leading Predictors.”** The planted Report at line 186 lists `reading_0, amount` in both comparisons, while the PSI table gives `amount` a stable reading of 0. The adversarial validation guide at lines 37–42 explains that the ranking measures the diagnostic model’s reliance and can include zero or negative drops. The table displays names alone, so I could verify which Predictor ranked first, not how much either contributed.
- **Stuck on the Workflow reference.** `docs/workflows.md:82` and `:229` say the step “is a placeholder and produces no results yet.” The newly generated planted notebook describes the working step correctly. The saved example notebook retains the placeholder text.

### Claims and Confirmation

The unusual-row and drift results read as exploratory observations. The planted Report shows PSI 2.318 and diagnostic AUC 0.9938 for both comparisons, with `reading_0` ranked first. Its Run summary explicitly distinguishes the Predictor-only read from the single Target opening. I found no causal or significance claim in those results. The periods prompt “see when they happened” does sound more definite than the nearby guidance to “look for possible shift boundaries.”
