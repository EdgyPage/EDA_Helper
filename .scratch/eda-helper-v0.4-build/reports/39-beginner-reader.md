Beginner reader report for ticket 39 (the Copilot content split). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b439. I read every changed user-facing file in full: 00, 05, 08 and 14 to 20, plus the diffs of 02 and 10. There were no docstring, printout or Report-code changes. I did not open CONTEXT.md, so no stops come from it. Paths below are under <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b439/copilot/.

## Stops

**00-start-here.md**
1. L4-5, "Copilot, asked which files to load, follows the Output." I took "the Output" to mean a run's output. Only later did I see it is a section name further down. A reread.
2. L14, "**Time-to-event** Target: how long each thing followed waits for an event." I had to work out what "each thing followed" means; 14 and 18 call it a Unit. A moment.
3. L56 (P10 "a Model card" → 10), L65 (P19 → 19) and L30 (10 is described as "...its Model card"), against R12 "Reading its Model card: 19". The Index sends "Model card" to two files. A reread.
4. L51 (P5 "Kaplan-Meier, Cpk" → 05) against L64 (P18 "Pp, Ppk" → 18) and R18 ("05, with 18 beside it"). Capability goes to 05 by Cpk and to 18 by Ppk. P18's "a share without the event" made no sense to me until I read 18. Stuck for a while.
5. L62, P16 "a `Warning: suite...` line" → 16, against R1 (L70) "A refusal ...: 07, whatever it names". Yet 16 is "a model's warning or refusal" (L36), and its W4 to W7 are a memory warning ("Random forest would hold..."), a budget warning ("The search took..."), and two `Refused:` lines. None of them starts with `Warning: suite`. By the Index and R1, they all go to 07. Stuck.
6. R8/C2 ("send each in a new chat with its file", "One file per task") and Step 3 ("attach or paste the file") against R18 ("05, with 18 beside it") and R20 ("20, with 08 beside it"). One rule says one file per chat, the others say two files in one chat. Stuck.
7. L65, P19 `chosen_by_only`. An unknown key in the Index, explained only in 19's R1. A moment.

**17-what-a-word-means.md**
8. 00 L9-11 says "Every word these files use ... is defined in `17`". But 17's Terms lack Lead, Segment, Unit, Pin, Kaplan-Meier, Benchmark, Cpk, PSI and Partial Lead. R3 (L79) then tells Copilot to say "these files don't define it", which is false for Lead (defined in 15). A reread, and I don't trust it now.
9. L40-42, Markov blanket: "columns that, once known, leave the rest nothing to add on the Target". A reread.

**14-a-split-and-combinations.md**
10. L6-7, "Load this file alone, in a new chat; for any other Run file section, load 02 ... beside it." "Alone" and "beside" in one sentence. The same pattern is in 05 L7, 08 L6, 15 L120, 16 L6, 18 L9, 19 L156 and 20 L164. A reread each time.
11. L61-66, W1's `split` holds keys nothing explains: `cycle`, `min_cycles_forward`, `block`, `held_out_run`, `hold_out_units`, `strata`, `cluster_strata`, `min_stratum_blocks`, `floors`, `rebalance`, `partition_*`. Nothing says which share in `[0.6, 0.2, 0.2]` belongs to which part. Stuck: I couldn't tell which keys are defaults and which I must copy.
12. R3 (L39-40), "`method`, `"auto"` unless one is named: if one is, ask for its name". What other methods exist? A moment.
13. R7 (L46), "`"slope by level"` ... take a number then a category". What the new column holds isn't said. Stuck.
14. P1 (L27), the pattern word "dates are in". A fragment. A moment.

**15-a-lead.md**
15. L130, "every model the run fit misses by more". More than what? Only W1 shows it is the overall 90th-percentile error. A moment.
16. R2 (L155) says to quote "its n and Units", but W1's Report and Reply hold no n. A reread.
17. R5 (L161), "under 3 years of history ... 'not testable'". Why 3 years? A moment.
18. L140, the Words list "split by a hyphen: cau-se, dri-ves". I had to work out why these are hyphenated. In 05 L44, "capable" is not hyphenated. A reread.

**16-a-model-warning.md**
19. W4 (L91-97): the warning names `suite.settings.trees`, but the fix writes `settings.random_forest.trees`, and the value 150 appears from nowhere. A2-style C4 (L148) says "Each number is the person's, `run.json`'s or the message's". Stuck.
20. W5 (L102-107): the search took 41.5 minutes, and the fix writes `"45 minutes"`, another invented number. W5 also adds `search`, `pin` and `budget` keys that W1-W4, W6 and W7 lack, against A1 "Copy each section you change whole". A reread.
21. R9 (L48), "`objective.targets` as that run had them, or a list". Which run? It also changes `objective`, which the Objective (L5: `suite` or `columns.fills`) and C1 ("no other" key) rule out. Stuck.
22. W2 (L72), "fewer rows can hide a family of models behind the winner". A reread.
23. W7 (L125), the fix is `"only": null`. What null fits is only in 08 R1. A moment.

**18-a-report-s-model-and-data-parts.md**
24. L24-26, "Cp and Cpk the same, with the SD within weeks". As a Green Belt I expect within-subgroup sigma. Are weeks always the subgroups? A reread.
25. R1 (L69-73) packs three measures in one sentence: median/90th-percentile miss, AUC, Harrell's C. Which applies to which Target type is left to me. A reread.
26. R2 (L74-75), "Importance and curves say what a model leans on, the blanket what data do ("the model relies on", "is linked to")". Garbled pairing. A reread.
27. L45-48, PSI, adversarial validation and the Gaussian graphical model are named with no meaning and no rule for reading their numbers. Stuck.
28. L40, permutation importance is "the score's fall", while 19 R3 calls it "the increase in loss". Same thing, opposite words. A moment.
29. W3 (L117), "more than the best Segment's". The best Segment's what? A moment.
30. R6 (L84), "Benchmark (tied for best and most consistent)". Is "tied" the same as "not shown to run worse"? A moment.

**19-a-model-card.md**
31. R2 (L189-190), "exponentiate the fitted log prediction, then multiply by the `smearing` correction factor". I don't know smearing. It also tells Copilot to compute, against R4 "never compute one". Stuck.
32. W1 (L207-209): a 0.42 log-odds coefficient is given with no odds reading, and R4 forbids one. A moment.
33. R1 (L181-182), "`pooled` levels combined with others and `fill` ... with its indicator if used". A reread.

**20-the-guided-search.md**
34. The Terms Pin (L178) says "so the search leaves it" (that Stage), but R2 (L195) says "a pinned model skips the search". Then in W1, does "search for an hour" search logit at all? Stuck.
35. R2 (L196-201): `encoding` (`"none"`, 50, 10), `interactions` (0, 10, 25), and `pca`/`famd`/`pls`/`lda`/`smote_nc` are all unexplained. What do 50 and 10 mean? Stuck.
36. R1 (L191), "`null` for the default". The default is never given. A moment.
37. R3 (L202) sends the search's path to 08 R13, while 18's The parts also lists it. Which file reads it? A moment.

**05-reading-a-report.md**
38. R7, R11 and R14-R17 (L79-97) say "file 18, loaded beside this one", but the Steps never say what Copilot replies when 18 isn't loaded. Should it tell the person, or answer anyway? Stuck.
39. L21, "Period: a span of time whose Predictors differ from those beside it". A reread.
40. L16-17, "Checked on Confirmation: an exploratory check of a result the run chose on earlier rows". A reread.
41. W2 Reply (L117), "Both p-values are below 0.001". Holm's adjustment is past my level. A moment.

**08-choosing-models.md**
42. A1 (L107-110) says `suite` holds `search`, `pin` and `budget`, but W1-W3 (L122, 134, 143) omit them. A reread. Should I copy them or not?
43. R12 (L94) sends a refusal about `suite` to 16, but 00 R1 sends every refusal to 07. A reread.
44. R13 (L98), "the halving's rounds". Undefined. A moment.
45. W3 (L146), "Keep `objective.targets` as that run had them (R6)". R6 says nothing about `objective.targets`. A moment.
46. R6 (L71), "the latest finished explore run's top slots". A moment.
47. L34-35, "the Kaplan-Meier baseline and `cox`, on each list of Predictors". Does that mean full and pruned? A moment.

**02-writing-a-run-file.md (diff)**
48. R10, "`spread_by` ... a yes/no Target's spread is read only across them, since its rows' spread is fixed by its rate". A reread. Once worked out, it is clear.

## Sentences that claim more than their numbers show

- 15-a-lead.md L170-173 (W1 Report): "No column checked explains the gap, the gap persisted into later data and the data checks are clean." These are three certainties with no size, test or n. The 5.0 versus 2.2 days has no interval or n either.
- 15-a-lead.md L130-131: "a Segment where every model the run fit misses by more" gives no threshold for "more".
- 18-a-report-s-model-and-data-parts.md L116-117 and L121 (W3): "harbour ran best, and airport wasn't shown to run worse than it". Harbour is ranked first with certainty while tied with airport. "Benchmark ... most consistent" (R6) shows no consistency number.
- 05-reading-a-report.md L111-112 (W2 Report): "order_value by items ... Effect: 18.4 dollars". The Reply (L116) says "order_value changes by 18.4 dollars". On an observational Spearman test this reads as causal.
- 05-reading-a-report.md L103-104 (W1 Report): "median of 4.2 days, against 3.1 days" is a comparison with n but no interval.
- 17-what-a-word-means.md L41-42: the Markov blanket "leave[s] the rest nothing to add on the Target". This is absolute, with no estimate behind it.
- 19-a-model-card.md L219 (W2): "the model relies on weight_kg" rests on one importance (0.84), with no interval and no baseline error.

## Costliest three

1. Warning and refusal routing. 00 R1 sends every refusal to 07, and P16 matches only `Warning: suite...`. But 16's own examples are memory, budget and fill warnings and `Refused:` lines, and 08 R12 sends refusals to 16. A user with 16's W4 to W7 messages never reaches 16. (Stops 5, 43.)
2. One file or two. 00 R8, C2 and Step 3 say one file per chat. R18 and R20, and every split file's "Load this file alone ... beside it", say two. 05's pointer rules leave Copilot no step for when 18 is absent. (Stops 6, 10, 38.)
3. `suite`'s shape and invented numbers. 08 A1 and 16 A1 say copy `suite` whole with `search`, `pin` and `budget`, but most worked JSON omits them. 16 W4 (150 trees) and W5 (45 minutes) invent numbers their own C4 forbids. 20's Pin term contradicts its R2 on whether a pinned model is searched. (Stops 19, 20, 34, 42.)
