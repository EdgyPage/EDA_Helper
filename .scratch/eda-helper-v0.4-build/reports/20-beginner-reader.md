Beginner reader report, ticket 20 (experiment charts), worktree: the ticket's worktree

Scope. The diff changes one shipped file, eda_helper/charts_experiment.py: the module docstring, six public chart functions, their captions, method lines, axis titles, legends and refusals. No Workflow notebook calls these charts yet; outside tests, the only file that mentions the module is tools/toolbox_registry.py. So there was no Report to read. Instead I drew all six charts, plus the three refusals, on the test file's synthetic 2^3 data and A/B/n data (DrawnFor units {"yield": "percent"}, level 0.95) and read the text they print. Like every other charts_*.py module, none of the six docstrings has a `>>>` example. The guide entries I read are docs/guide/lenth-pse.md and factorial-designs.md. No entry covers the half-normal plot or the Pareto of standardized effects.

## Stops

1. charts_experiment.py:1, "Draw the graphs of an experiment: each Factor's effect and the groups' balance."
   I expected a balance chart in the cheat sheet. None of the six functions draws the groups' balance, and the bullet list below the line never mentions it. I reread the list looking for it. Held me: a reread.

2. charts_experiment.py:250-252, "...with the line an effect must pass: by Lenth's PSE for an unreplicated 2-level design, else by each effect's interval's half-width, so the line is 1."
   "By" means two things in one sentence: what each effect is divided by, and where the line sits. I couldn't tell what "so the line is 1" follows from until I read the code (effect / half-width; past 1 means the interval leaves out 0). The module docstring at lines 8-12 says it more clearly. Held me: a reread, then the code.

3. Unreplicated Pareto, data table compared with its line. Method: "Each effect divided by Lenth's pseudo standard error (PSE 0.128 percent); an effect past 4.30 stands out from the noise at 95.0% confidence". Data table row: `pressure  -2.569  lower -8.42  upper 3.29  standardized -20.08`.
   The bar says pressure stands out (20 is past 4.30), but the interval printed beside it runs from -8.4 to 3.3, across zero. The caption sends me to that interval: "The data table keeps each effect in percent, with its interval." Two verdicts on one effect disagree, and nothing says which one to trust or why (the interval rests on 1 residual degree of freedom; Lenth's PSE doesn't). Held me: stuck. This is also my first guess at a reason, not something the chart tells me.

4. Main effects plot and Pareto, the sign of an effect. Data table: `temperature hi 59.67` / `temperature lo 51.52`. Pareto: `temperature  effect -8.150`.
   Hot runs yield more, yet the effect is negative. Levels are sorted alphabetically ("hi" before "lo", designs._levels_of), so the effect is lo less hi, and the main effects panel slopes down from hi to lo. I had to dig the order out of factorial-designs.md ("second level's mean less the first's") and then the code. The charts never say which level is first. Held me: stuck for a while.

5. Pareto x-axis, "size of standardized effect", against a data table whose `standardized` column is signed (-63.69).
   The bars show only size, so the sign lives in the tooltip and the table. That is fine once seen, but I first thought the bars and the table disagreed. Held me: a moment.

6. Effects in "percent". Tooltip and method text: "effect -8.15 percent", "PSE 0.128 percent", "margin 0.5506 percent".
   With a Target measured in percent, a difference of two means is in percentage points. "-8.15 percent" reads as a relative change. The yes/no branch does say "percentage points", but a Target whose units are percent doesn't. Held me: a moment.

7. Half-normal method, "Lenth's pseudo standard error (PSE) 0.128 percent; margin 0.5506 percent at 95.0% confidence".
   The two numbers have different counts of decimals in one sentence. Then "margin" isn't defined in the docstring (line 320, "Lenth's margin"); I had to open lenth-pse.md. Held me: a reread plus a lookup.

8. Half-normal caption, charts_experiment.py:357-359, "...the named effects, above the margin, stand out from it."
   "It" could be the dashed line or the noise. Held me: a moment.

9. Half-normal plot, legend "Where noise effects lie", and the docstring at line 319, "the line noise effects lie along (slope Lenth's PSE)".
   I didn't know a half-normal plot or why its noise line has slope PSE, and no guide entry explains the plot. Held me: stuck, with nowhere to look.

10. Interaction plot legend: `LEGEND ['hi', 'lo']` under title "Mean yield by temperature, by pressure".
    The legend names levels but not their Factor. With both Factors coded hi/lo, I had to use the title's word order to work out that the lines are pressure. Held me: a reread.

11. charts_experiment.py:129-131, the refusal "pressure has 9 levels, more than the 8 lines an interaction plot can tell apart. Name pressure first, so its levels go across, and the Factor with fewer levels second."
    This is clear for one wide Factor. If both Factors have more than 8 levels, it offers no way out. Held me: a moment.

12. charts_experiment.py:322-325, the half-normal refusal "...This design was replicated, or its Target is yes/no, so read its effects' intervals in the Pareto..."
    The refusal knows which of the two applies but doesn't say. It also leaves out the third case the docstring names: a design whose Factors don't all have two levels (an unreplicated 3-level design is refused with this same text). Held me: a reread.

13. Main effects data table, `pressure hi 56.88  lower 49.27  upper 64.49`, against the Pareto's pressure interval.
    The main effects intervals are plain t intervals within each level, so they also hold the other Factors' spread. They differ from the effects' intervals. The method line "each with a t interval at 95.0% confidence" doesn't say this, and I wondered which interval is the "real" one. Held me: a reread.

14. Captions and methods everywhere, "95.0% interval", "95.0% confidence".
    The ".0" makes me wonder whether the level is a computed number rather than the one I set. Held me: a moment. intervals.level_text does this throughout the Toolbox, so it isn't new to this ticket.

15. Residuals against fitted, unreplicated design: all 8 residuals are ±0.2304, and the method says "Every one of the fit's 8 residuals".
    Eight residuals of identical size make a strange picture. Nothing says the fit left 1 degree of freedom, so the residual graphs say almost nothing here. Held me: a reread.

16. Residuals against fitted caption, line 437, "a funnel means the spread grows with the level."
    "The level" of what: a Factor's level, or the fitted value? Held me: a moment.

17. Q-Q caption, lines 410-411, "...than a normal one, and the effects' intervals rest less firmly on it."
    I couldn't tell what "it" is: the normal shape, or the assumption. Held me: a reread.

## Sentences that claim more than their numbers show

- Line 436, residuals against fitted caption: "Residuals scattered evenly about the zero line, as wide at every fitted value, mean the fit is right". An even scatter is consistent with the fit; it doesn't show the fit is right.
- Line 436-437: "a curve means a term is missing". A curve suggests it; it doesn't establish it.
- Line 409, Q-Q caption: "Dots along the dashed line mean they are [normal]". They look consistent with normal.
- Line 259-260, unreplicated Pareto method: "an effect past 4.30 stands out from the noise at 95.0% confidence". This is stated as a certainty, but it rests on effect sparsity, which lenth-pse.md says is "Not checked".
- Lines 288-290, Pareto caption: "the vertical line is the size an effect must pass to stand out from the noise". For a replicated or yes/no design the line is only "interval leaves out 0", a significance cut with no size attached.
- Lines 358-359, half-normal caption: "the named effects, above the margin, stand out from it". As above, this rests on the unchecked sparsity assumption.
- Lines 152-153, interaction caption: "lines that diverge or cross mean temperature's effect depends on pressure". Any two noisy lines diverge somewhat. The caption doesn't send the reader to the intervals or to the interaction term's test.
- Line 102, main effects caption: "A steep panel is a Factor whose levels move the mean; a flat one barely does". This is read from slope alone, with no reference to the intervals drawn on the same panel.
- Lines 6-7 and 118-119, docstrings: "Lines that aren't parallel show `first`'s effect depending on `second`'s level." Same point as the interaction caption.

## The three costliest stops

1. Stop 3: on an unreplicated design, the Pareto's Lenth line and the data table's interval for the same effect give opposite verdicts (pressure standardized -20, past 4.30, while its interval runs -8.42 to 3.29), and nothing says which to read.
2. Stop 4: alphabetical level order makes "temperature" -8.15 while hot runs yield more, and no chart says which level is first.
3. Stop 9: no Statistics guide entry covers the half-normal plot or the Pareto of standardized effects. Their noise line, "line to pass" and standardizing can't be looked up.
