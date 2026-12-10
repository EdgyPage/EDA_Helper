Beginner-reader report, ticket 25 (the 0.4 Graph menu kinds). Worktree: its worktree, diff against fa24d60. What I read: docs/guide/pareto-chart.md (new), the five new kinds in eda_helper/rules.json, the `needs_group` refusal, and the changed docstrings in eda_helper/graph_menu.py. I also checked charts_quality.pareto_chart, charts_experiment.effects_pareto_chart and half_normal_chart, and docs/guide/lenth-pse.md and factorial-designs.md, and I ran kinds_that_fit and _takes_text to see the menu's wording. I did not run a whole Workflow, because the dashboard is blocked (KeyError 'pareto').

## Stops

1. **rules.json, pareto kind: `"y": "category", "x": "number", "x_optional": true`** (with the guide's "any category column you name as `y` ... where you also name a number column as `x`, by that column's sum").
   - Expected: the measure on y and the category on x, which is how the bar is drawn (category across, sum up). Here it is the other way round: the category is `y` and the summed number is `x`, while every other kind uses y for the measure.
   - I had to reread before I believed it. The refusal text "a category column, alone or by a number column" reads as if the category is split *by* a number.
   - Cost: a reread, close to stuck when writing my first request.

2. **rules.json, effects_pareto and half_normal: `"guide": "lenth-pse"`**, while effects_pareto_chart's docstring says "Any other design's effects are divided by their interval's half-width".
   - Expected: the guide entry to explain what I see. docs/guide/lenth-pse.md:18 says it runs "On every unreplicated factorial design whose Factors all have two levels". So with a replicated design, the effects Pareto sends me to an entry that says it doesn't apply, and nothing tells me how the bar or line was scaled (standardized by half-width, line at 1).
   - lenth-pse is also "Level: Beyond", so it is past what I know.
   - Cost: stuck.

3. **rules.json, the purposes of main_effects, effects_pareto and half_normal: "..., the group naming a second Factor."**
   - Expected: "group" to mean splitting by a category, as graph_menu.py:9-12 describes it ("splits its graph by a category's levels ... top 7 of 8 ... Other").
   - Here the group is a second Factor, drawn whole and never capped. The module docstring still says only the capped meaning, so the two meanings conflict and I had to look up "Factor" in CONTEXT.md.
   - Cost: a reread, plus one CONTEXT.md stop.

4. **rules.json needs_group: "name the second Factor, whose levels it draws as lines, as the request's group."**
   - The wording is awkward ("name X as the request's group"). It is clear after a reread, but I had to work out that this means the Run file's `group` key.
   - Cost: a moment.

5. **graph_menu.py:178-188, request_problems docstring: "... a kind that doesn't take its columns' types, or a group its kind doesn't take or that isn't a category column."**
   - It doesn't list the new refusal for a missing group that a kind needs (interaction), although _check_columns_fit's docstring was updated.
   - I had to check the code to learn whether an interaction without a group is caught before any step runs.
   - Cost: a reread.

6. **kinds_that_fit("number","category") now returns ['box', 'main_effects', 'interaction', 'effects_pareto', 'half_normal']** (seen when I ran it; the misfit refusal's "fitting" sentence names these kinds).
   - Expected: experiment kinds offered only when the data is an experiment. A box-plot misfit on ordinary observational data will now suggest a half-normal or an effects Pareto. Nothing on the menu says these kinds are for designed experiments only; only the half-normal's own refusal tells me.
   - Cost: a reread; I had to guess whether the Toolbox checks that `x` is a Factor of an Objective (it doesn't).

7. **graph_menu.py MenuKind docstring: "whether its `x` may be left out (`x_optional`, as a Pareto counts a category's rows or sums a number by it)".**
   - "sums a number by it": I had to work out that "it" is the category.
   - Cost: a moment.

8. **pareto-chart.md, the Kish source line: "The effective rows a share of a sum is as sure as."**
   - I couldn't parse this, and "effective rows" isn't explained in the entry. The interval for a sum's share is quietly different from the by-rows one; only pareto_chart's code docstring mentions `_effective_rows_of`.
   - Cost: stuck. I still don't know how the interval of a share of a sum is computed.

9. **pareto-chart.md "What it assumes": "A sum needs a measure that adds up: each row's number must be at least 0".**
   - Clear. I confirmed the refusal exists in charts_quality._tally_of. No real stop.

10. **pareto-chart.md "When...": "The Graph menu's Pareto chart draws one for any category column you name as `y`".**
    - Same as stop 1. It also doesn't say that `bar` takes the same column. Both kinds are offered for a category column alone, and nothing says how a bar chart and a by-rows Pareto differ.
    - Cost: a moment.

11. **rules.json main_effects/interaction `"guide": "factorial-designs"`.**
    - factorial-designs.md:21 says it runs "When an experiment's Factors and Target are named" and describes blocks, but says nothing about how to read a main effects or interaction plot (parallel lines meaning no interaction).
    - The ticket's Comments call a separate entry per plot an open choice, and as a reader I needed one.
    - Cost: a reread, unresolved.

## Sentences that claim more than their numbers show

- rules.json effects_pareto purpose: "Which Factors, and their interaction, move a number Target most". "Move" is causal. The menu offers this kind for any number-by-category pair, not only for randomized Factors, so on observational data it reads as cause. (CONTEXT.md: "Only a claim about a Factor may say it caused a change".)
- rules.json main_effects purpose: "How a number Target's mean moves across the levels of each Factor". The same causal reading applies when the "Factor" is any category column.
- rules.json half_normal purpose: "Which effects ... stand out from the noise". It gives no size and no margin. The chart does show both, so this is mild.
- pareto-chart.md: "the 'vital few' a Green Belt looks for before choosing what to work on". This is fine on its own, but it sits next to an example ranking by share. The entry's "What it can't tell you" section qualifies it well. No overclaim found in the example sentence, which gives an interval.

## The three costliest stops

1. Stop 2: effects_pareto and half_normal point to lenth-pse, which doesn't cover a replicated design's effects Pareto (stuck).
2. Stop 8: "effective rows" and the Kish line in pareto-chart.md; how a share of a sum gets its interval is unexplained (stuck).
3. Stop 1: Pareto's category is `y` and its summed number is `x`, the reverse of every other kind (near stuck when writing a request).
