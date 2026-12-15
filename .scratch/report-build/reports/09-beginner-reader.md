### Beginner reader — research scope

I reviewed the changed workflow guide and Report text in source. I did not run a notebook or inspect a rendered Report.

**Stops, most costly first**

1. **Stuck** — `docs/workflows.md:97`, “Fit the models on every Predictor offered and on those kept after pruning”. I wanted to explore associations without fitting models. The diagram gives me one route. I would need to find `analysis.explore` elsewhere to learn that `"full"` is the default and `"eda"` stops after measuring overlap, with no pruning, modeling or Confirmation.
2. **Reread** — `docs/workflows.md:238`, “Find unusual rows and measure drift”. I would look for drift in a default Describe Report. The guide never tells me that drift requires `analysis.describe = "whole_population"` or that this includes eligible Validation and Confirmation rows. I’d want that warning before choosing it.
3. **Reread** — `eda_helper/report_explore_read.py:34`, “({number_text(parts['training'])} rows). EDA uses eligible Training rows.” I took the count to be the number analyzed. It includes rows marked to leave out. Showing the eligible count alongside the Training total would let me reconcile the Report with the tables.

**Claims beyond the numbers**

`eda_helper/steps_explore_distributions.py:81` says “Each measure's median and quantiles, exact, from every Training row”. Rows marked to leave out do not contribute. “From eligible Training rows with a value for that measure” would tell me which observations the quantiles represent.
