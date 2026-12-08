## Ticket 18 beginner-reader report

I read the public API cheat sheet and docstrings, the generated Explore notebook, and the four new Statistics guide entries. I ran the Explore notebook on the built-in synthetic orders data with OLS, the Bayesian network, and the three unavailable models in `suite.only`. The Report recorded all three skip reasons and showed the Bayesian network’s coefficients, Model card, and Confirmation result. I reviewed the new guide entries as Markdown sources. The generated guide used by the Report still awaits ticket 48.

### Stops

| Where I stopped | What held me up | Time |
|---|---|---|
| `eda_helper/run.py:326` and `eda_helper/workflows.py:184`, “full, fitted on every Predictor offered” and “Fit the models on every Predictor offered” | I expected `bayesian_network (full)` to use the Objective’s Predictor list. Its Predictors come from the Target’s incoming graph arrows. Explain this special meaning of `full` in `run.model()` and qualify the notebook’s description of fitted Predictors. | Stuck |
| `docs/guide/bayesian-network-on-the-drawn-graph.md:17–19`, “the most recent drawn graph in the Study whose columns are all in this Clean dataset” | I reread the passage to tell whether Explore tries an older graph when the newest compatible one lacks the Target. State the sequence explicitly. The missing-Target warning at `eda_helper/steps_explore.py:3004` could also put “Causal graph” before the version ID. | Reread |
| `eda_helper/notebooks.py:143`, “`suite.search`”, and the Bayesian guide’s “Name `bayesian_network` in `suite.add` or `suite.only`” | The notebook’s Run file instructions gave me no route to the Model library or example of naming a model. A short JSON example in the guide would show whether I enter a string or a list and help me leave the normal models in place. | Reread |
| `docs/guide/bayesian-network-on-the-drawn-graph.md:21–30`, “OLS”, “stated sample”, and “assumptions in its own guide entry” | I could follow the regression example. To find the applicable assumptions for my Target I had to identify the method by its abbreviated name and find the entry myself. Spell out ordinary least squares and point to the matching regression entries when the guide is built. | Reread |
| `eda_helper/report_explore.py:1586`, “Fitted on Causal graph causal-graph-1.” | I expected to learn what the graph supplied. Say it chose this Target’s Predictors from the incoming arrows in `causal-graph-1.json`. | Moment |
| `docs/guide/energy-based-models.md:5`, `docs/guide/hidden-markov-models.md:5`, `docs/guide/markov-random-fields.md:5`, “Runs as” | The metadata led me to expect a fit. The body says that “Naming” the model skips it, without saying where. The generated Report warnings worked well because each showed the Run file key, model name and reason. When rendering these rows, explain that the name can appear in `suite.add` or `suite.only` and produces a warning. | Reread |
| `docs/guide/markov-random-fields.md:15–17`, “mixed data” and “specialized inference”, and `eda_helper/suite_models.py:3214`, “the Bayesian network on a drawn Causal graph” | I looked up Causal graph to work out whether the suggested fallback answered the same question. Give an example of mixed data and say the fallback suits a prediction question when the analyst can draw directional relationships. | Reread |

### Claims that went beyond what I could verify

- `eda_helper/report_explore.py:459`, “the Run file’s suite.only named these.” The rendered summary listed OLS, Gamma, log-OLS, robust regression and the Bayesian network. I named only OLS, the Bayesian network and the three skipped rows. Report what `suite.only` actually named or describe it as a setting separately from the list of completed fits.
- `docs/guide/energy-based-models.md:35–37`, “Turning energies into probabilities requires dividing by the total over possible combinations.” This sounds like dividing raw energies. Explain that the model first converts energies to positive weights, commonly \(e^{-E}\), and divides each weight by the sum of those weights.

### Three costliest stops

1. `full` reads as every Objective Predictor, though the Bayesian fit uses graph parents.
2. The Report attributes all the fitted models to names I entered in `suite.only`.
3. The energy guide leaves out the step that turns energies into probability weights.
