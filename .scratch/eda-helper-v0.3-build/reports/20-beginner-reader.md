### Beginner reader

I read the public drift methods, both Guide entries and the planted examples. Workflow and Report wiring are outside this ticket.

1. **Stuck** — `eda_helper/drift.py:54`, “separate pair and importance samples.” I couldn’t tell that both dictionaries use `validation` or `confirmation` as keys. Pair sample positions refer to eligible rows from both parts. Importance positions refer to the score rows for that pair.
2. **Reread** — `docs/guide/population-stability-index.md:25`, “makes the index unbounded.” Explain that one bin share is zero, so the logarithm has no finite result. Show that the numeric cell is blank with `large` for this case and `unavailable` when a group has no rows. The 60/40 example works. Say that 0.10 and 0.25 are unitless index values.
3. **Reread** — `docs/guide/adversarial-validation.md:37`, “measures the resulting drop in AUC.” Say that the ranking measures how much the diagnostic model relies on each Predictor. Some listed drops can be zero or negative.
4. **Reread** — `eda_helper/drift.py:275`, “Each group needs complete Predictor rows from both parts.” I read “group” as a Split part. Name the diagnostic fit and score sets explicitly. Clarify that one comparison can be unavailable while the other still returns an AUC.
5. **Moment** — `docs/guide/adversarial-validation.md:32`, “The AUC describes.” Expand the acronym at first use. The 82% pair-ranking example and the distinction from scoring the real Target on Confirmation were clear.
6. **Reread** — `docs/guide/adversarial-validation.md:52`, “bear that in mind.” Give a concrete example, such as rows from the same shipment entering both diagnostic sets and making AUC look better.

### Overclaims

- `docs/guide/population-stability-index.md:17`, “To find when a shift happened within a year.” The periods Workflow looks for candidate boundaries. This wording implies it can locate the time of the shift.

**Three biggest stops** — Sample metadata, blank PSI with `large`, and what a ranked Predictor means.
