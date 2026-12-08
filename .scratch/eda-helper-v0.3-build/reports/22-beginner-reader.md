The review below comes from the `v03_22_reader` chat
`01a2572b-27bf-7962-bc8d-60e2788faa23`. Links use repository-relative paths.

## Ticket 22 beginner-reader report

I read the Explore notebook, the saved example Report, and the three Statistics guide entries for the new model diagnostics.

| Stop | What held me |
|---|---|
| [Learning curves, lines 17–18](../../../docs/guide/learning-curves.md) says “the explanatory model” and “add `learning_curve:<model>` to `suite.add`.” | **Stuck.** I could follow the example run, but the notebook’s Step 1 gave me no way to work out which model name to type or how to put it in the JSON. Show OLS for `order_value` and Logit for `late`, then give a copyable `suite.add` array and say the named model needs to be fitted. |
| [Model curves, line 20](../../../docs/guide/partial-dependence-and-ice.md) says “Use the Graph menu to ask for another model and Predictor.” | **Stuck.** I could find the default curves but could not follow this instruction in the ticket’s version. Ticket 32 owns the Graph menu support. The saved Report also lacked links to the model-curve and learning-curve Guide entries. Those links depend on the generated Guide refresh in ticket 48. |
| Saved Report, lines 360, 363, 534 and 537 says “At least two sizes must produce Validation scores before the Toolbox can compare them.” | **Reread.** I went looking for a failed fit. The example scored the 12,500-row fit, and the next preset size of 25,000 was unavailable. Say which size scored and why there was no comparison. |
| Saved Report, line 530 says “At each value of `order_date_weekend`, from its 5th to 95th Validation percentile.” | **Reread.** I expected weekday and weekend. The CSV contains intermediate values including 0.05263 for the 0/1 flag. A short caption could explain that the graph evaluates the fitted model at evenly spaced values, which can include values absent from the data. |
| Saved Report, lines 542–543 labels the importance column “AUC fell by” and shows values such as “above −0.001.” | **Reread.** A negative fall took a second pass, and the threshold phrasing looked like p-value notation. A signed score-change heading and a short reading rule would clarify that negative means shuffling improved the score and that an interval spanning zero leaves the direction uncertain. |
| Saved Report, lines 362 and 364 says “The figure’s n counts Training sizes.” | **Moment.** I still had to look elsewhere to learn how many Validation rows were scored. The technical review already identified this caption gap. |

I found no new sentence in the reviewed Report or Guide text that claimed a real-world cause or a gain beyond the evidence shown.

The three costliest stops were requesting a named learning curve, following the Graph menu instruction, and working out why the learning curve had only one point.
