## Beginner reader — Experiment 21

I read the Experiment notebook and Report wording against the synthetic examples in the tests and the Statistics guide. I did not inspect a rendered run.

### Stops

- **Stuck** — `eda_helper/report_experiment.py:343–344` — “What the design found for {target}, read on every row.” I expected the number of rows used for this Target. The opening says “eligible rows” and the exclusions list says missing values can remove rows. Which count should I quote?
- **Reread** — `eda_helper/report_experiment.py:322–324` — “its p-value adjusted with the rest of its Target’s tests”. I couldn’t tell whether the declared tests enter the exploratory adjustment too. I expected “the other exploratory tests for this Target.”
- **Reread** — `eda_helper/report_experiment.py:96` — “Missing values count as compliance.” I wanted to know how many rows had no record of receiving their assignment before judging how reliable the compliance check was.

### Claims stronger than the evidence

- `eda_helper/report_experiment.py:56–57` — “A steep panel is a Factor whose levels move the mean; a flat one barely does.” I read this as a causal conclusion from the plot alone, even when assignment checks raised warnings.
- `eda_helper/report_experiment.py:380–381` — “a level whose interval reaches zero is tied for best.” I took this to mean equal performance. `eda_helper/guide.html:777` explains that the data could still be consistent with worse performance.
- `eda_helper/guide.html:3375` — “something in how rows were assigned or recorded went wrong”. The group counts warrant investigation. They don’t establish an error.

### Three costliest stops

1. Which rows contributed to the estimate?
2. Which tests share the exploratory adjustment?
3. How many compliance records were missing?
