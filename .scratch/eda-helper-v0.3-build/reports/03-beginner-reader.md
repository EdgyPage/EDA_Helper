## Beginner reader report

I read the changed Dashboard labels and validation messages, the Python Run-file reference, the notebook text, and the Explore README walkthrough. I followed the Dashboard source and the existing generated-page equality check. I did not open the generated page or run a Workflow.

### Where I stopped

| Where I stopped | What held me up | Time |
|---|---|---|
| `eda_helper/dashboard.py:373–375`, “Enter minutes, such as ‘90 minutes’. Leave empty for the default.” `eda_helper/rules.json:452`, “enter a positive number of minutes in quotes … or use null for the default.” | After a validation error I would follow the refusal and type literal quotes or `null` into the Dashboard. The editor preserves those characters and uses the default only for an empty field. The advice works when editing JSON. The Dashboard needs an example of exactly what to type and must say to clear the field. | Stuck |
| `eda_helper/dashboard.py:367–375` and `eda_helper/notebooks.py:143–145`, “guided search,” “plain fit,” and `"90 minutes" (1.5 hours)` | I could copy the setting but had to infer what I would give up by turning search off and whether 90 minutes was a stop time. The Python reference calls it an allowance of work. I needed that meaning where I choose the setting. | Reread |
| `eda_helper/dashboard.py:369–372`, “Fixed choices by model” and “the plain fit’s options for anything omitted.” `eda_helper/run_file.py:75`, “choices by stage.” | I could copy the `logit` example but could not tell which other stages I could fix, where to find each stage’s choices, or whether the search still tries other choices for `logit`. The phrase “by stage” did not get me from the example to my own model. | Stuck |
| `eda_helper/dashboard.py:376–384`, “Stratum weights come from the Split,” “Interactions to keep,” and “Prediction interval coverage.” `eda_helper/rules.json:471–472`, “is outside” and “the range it runs best in.” | I could enter the examples. I still had to work out what changes when I select `stratum` instead of `None`, or whether going over 50 interactions makes the run use my number, use 50, or stop. For coverage, `run_file.py:78–79` supplies the missing definition of what the 90% refers to. | Reread |
| `eda_helper/dashboard.py:253–255`, “Feature requests.” `eda_helper/run_file.py:35`, “date pairs, a holiday CSV or lag columns.” | The shape is copyable. I needed to know whether `["ordered", "shipped"]` means time from order to shipment, what dates the CSV should contain, and what the lag request will make for `order_value`. | Reread |
| `eda_helper/dashboard.py:404–408`, “‘ratio’ and ‘difference’ take two columns, in order … ‘product’ and ‘sum’ take two or more.” The section introduction at `:489–491` lists the same four operations. | The operation menu offers three more choices. I could not use the help to choose an operation or order its columns. The warning at `eda_helper/rules.json:475` does explain why Prepare skips it, but “an Analysis run” made me return to `run_file.py:80–83` to find the workflow name, Explore. | Stuck |
| `eda_helper/dashboard.py:208–212`, “Each row gives the actual class, then the cost of each decision.” `eda_helper/notebooks.py:146–148`, “by actual class and then by decided class.” | The example eventually told me that `yes` then `no` charges for deciding “no” when the actual class is “yes.” If a decision earns money, I still had to guess whether to enter a negative number. The missing-cell warning told me what happens and where to edit. | Reread |
| `eda_helper/dashboard.py:388–392`, “Enter one name per line, such as … `without_years:2019,2020` or `learning_curve:logit`.” `eda_helper/rules.json:458`, “needs to be a model … a run rule … a technique … or a request of the form …” | The examples tell me what to type. I still had to infer what `without_years` applies to and whether a bare run-rule name applies to every chart or to a particular column. The long refusal provides a vocabulary list, with limited help choosing or repairing one request. | Reread |
| `eda_helper/dashboard.py:421–423` and `eda_helper/notebooks.py:164–165`, “set … for every Unit.” | I knew how to enter the value. I paused over whether this asks for a scenario in the Effects result or writes a new staffing value into my dataset. Naming the result would let me proceed confidently. | A moment |
| `eda_helper/rules.json:476`, “a model from the Model library.” `eda_helper/dashboard.py:4044–4048,4072`, “Fitted model.” | I first read “Model library” as any available model. The picker uses models fitted for the chosen Target. I needed that distinction when the curve option was absent. | Reread |

The Explore walkthrough’s new console numbers line up with the definitions. `docs/main-readme.md:645–662` calls out the two stops and tells me which notebook cells to run. The notebook introduction distinguishes the Workflow’s numbered steps from the notebook’s own numbered instructions.

### Claims that depend on unfinished behavior

- `docs/workflows.md:116,257` and the notebook step lists say “Find unusual rows and measure drift.” The two step bodies currently return empty results (`eda_helper/steps_explore.py:333–335` and `eda_helper/steps_describe.py:286–288`). I would expect an output to inspect and would spend time looking for it. The ticket explicitly stages these as stubs, so this is a difference between what the instructions advertise and what this build can produce.
- `eda_helper/run_file.py:97–101` describes a model curve among the graphs a Report draws, but the ticket assigns the Graph menu entry and fitted-model input to ticket 32. The current request shape is a step toward that user-visible feature.
- `eda_helper/rules.json:472` says coverage outside the recommended range is used “as written.” That also covers values outside the possible range for a share, such as `1.2`. Wording alone cannot tell me what interval such a request should produce. I did not see a changed Report or Statistics guide claim to assess.

### Three costliest stops

1. The Dashboard budget refusal directs me to enter text the field will reject again.
2. The new combination operations appear in the menu without enough help to choose one and supply its columns.
3. Fixed model choices are easy to copy for `logit` but hard to configure for another model or another stage.
