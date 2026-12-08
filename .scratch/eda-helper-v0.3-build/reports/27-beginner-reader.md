I read the Effects implementation, the frozen Report and Run-plan fixtures, and the Markov blanket Guide entry. This was a read-only review of source and fixture assertions. I did not rerun the Workflow or inspect newly generated HTML.

### Reading stops

- **Stuck.** “Only in the graph” and “Only in the data” left me looking for a direct arrow to the Target. The drawn blanket also includes columns from the children's other parents. The built Guide lacks the entry until the release rebuild, so “Markov blanket” currently appears as plain text. The fixture builds a fresh Guide and can exercise the link. `eda_helper/report_effects.py:605–616`, `docs/guide/markov-blanket.md:19–21`, `tests/toolbox/test_report_effects.py:98–108`.
- **Reread.** “Validation measurements” under each graph made me expect graph-specific measurements. Each drawn graph has three membership lists. Every link for a Target jumps to the same table above the graph headings, which includes Training-selected Predictors shared with the graph. `eda_helper/report_effects.py:571–583`, `tests/toolbox/test_report_effects.py:276–296`.
- **Reread.** “Strength,” “Interval low,” “Interval high,” and “Rows measured.” The caption supplies the confidence level and explains adjustment for other Training selections. The Guide explains that strength is unsigned and unitless. The row count can represent days or Units. `eda_helper/report_effects.py:658–664`, `docs/guide/markov-blanket.md:39–42`, `eda_helper/graph_data.py:674–687`.
- **A moment.** “The Training search selected this link” clarifies that Training selects and Validation measures. A possible child from the search prompts a timeline check. A drawn child used as a Predictor still blocks Run-plan acceptance before the search. `eda_helper/graphical_models.py:183–186`, `docs/guide/markov-blanket.md:31–35`, `tests/toolbox/test_steps_effects.py:925–945`.

### Overclaims

“The data finds a link the graph lacks” sounds like a missing causal arrow, including when Validation cannot measure the association. The following sentences clarify the evidence. I found no comparable overclaim in the Guide. `eda_helper/graphical_models.py:176–187`.

The three longest stops were graph membership versus a direct arrow, the shared Validation table, and interpreting strength and row counts.
