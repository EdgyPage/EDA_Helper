# Beginner reader: 0.6 ticket 29

**What I read.** The whole diff outside the tests; the guide entry `graph-check`, start to finish; `CHANGES.md`; and the Reports of two effects runs, made in the scratchpad. The first is the ticket's planted Study (one graph that fits, six wrong ones); the second is a one-graph Study that fits. I did not run the shipped example data or walk a notebook, and I did not read the cheat sheet or the other public docstrings, since the diff changes none I found. No tracked file changed.

**Can I say which estimate to use while a question is open? Yes, from the question alone.**
- Second estimate inside the first's interval: use the graph's.
- Second estimate outside it: give both, the graph's first, and act on neither alone.
- No second estimate: use the graph's and give the question with it.

The guide says the same. Two things shook that answer: the Effect estimation page (stop 1) and the cases where the Report faults the estimate it tells me to use (stop 2).

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-29/`. Report quotes come from the planted Study.

## Stops

**1. The page with the estimate gives other advice and no pointer. Stuck.**
- `eda_helper/report_effects_targets.py:282` (older text, not in this diff): "so each estimate under it rests on a graph the data disagree with: read it as a check of the graph."
- `eda_helper/steps_effects.py:2041`: "Until you answer, give both, causal-graph-4's first, and act on neither alone."
- I met 1.98 for causal-graph-4 on Effect estimation first. "Read it as a check" says don't use it as an effect. The question on the graph checks page says give both, and for causal-graph-3, 5, 6 and 7 it says "use" the graph's estimate.
- "What the data ask of" appears only on the graph checks page. Nothing on Effect estimation or the overview says that a question, or a second estimate of 1.515, exists.

**2. "Use this estimate" straight after what is wrong with it. Stuck.**
- `steps_effects.py:1922-1928` and `2028`, causal-graph-5: "The graph's estimate does hold wrap fixed, so if temperature changed it, the estimate leaves that part of the change out. Until you answer, use causal-graph-5's estimate, and give this question beside it."
- All 3,976 of 3,976 Units run against the arrow, so I expected a warning or "act on neither". I had to work out that 1.246 is probably too small. The other graphs' 1.515 is on the page, but nothing connects them.
- "That part of the change" took a reread: it means the part that goes through wrap.

**3. "Not contradicted by the data", then a question about a disagreement. Stuck briefly.**
- causal-graph-2: "Not contradicted by the data: causal-graph-2." Lower down: "What the data ask of causal-graph-2 The change in scrap with temperature was found to differ by grade, but causal-graph-2 draws no path from "buyer" to the Target."
- `report_effects_checks.py:49` says questions come "Where the data and a graph disagree", so I read the two as opposites. The link check and the pairs check are separate, but no sentence says that a graph can pass the first and still be asked about by the second.
- The sentence between them stops short: "The number of pairs tried under this graph is 4, and the Effect estimation page gives what they showed" (`report_effects_checks.py:81-83`). I expected how many were found.

**4. The same question in two places, with different facts. Reread twice.**
- Graph checks page (`steps_effects.py:1814-1818`): "draws no path from "buyer" to the Target. Does grade act on scrap, or go with something that does?"
- Effect estimation page (`effects_models.py:2270`, ticket 28's text): "it draws no path from "buyer" to the Target but through "oven". Does grade act on scrap itself, or go with something not drawn? For the first, draw an arrow from "buyer" to "inspection"..."
- causal-graph-2 has no arrow from buyer at all, so "but through "oven"" looks wrong. The older version also says what to draw for each answer; the new one doesn't, so I couldn't tell what to do once I had answered.

**5. "Is the arrow, the key or the attachment wrong?" Stuck, looked it up.**
- `steps_effects.py:176`, also in the guide entry (`docs/guide/graph-check.md:71`).
- "Attachment" made me think of a file. `CONTEXT.md` has no entry for it, only "Clean datasets attached to the Nodes they measure" (line 283). "Key" is the Unit key, but isn't named so. Ticket 28's guide text says "the attached data", which I understood.

**6. A contradicted pair that gets no question and no reason. Reread.**
- causal-graph-6: "for 2 pairs of them the data show a link as strong as the check's threshold", then one question. The other pair, supplier and packing, isn't mentioned again. causal-graph-5's only contradicted pair is also supplier and packing, while its question is about packing and oven.
- `report_effects_checks.py:49` promises "a question is listed under that graph". The guide limits it to a disagreement "that bears on an estimate"; the Report doesn't.

**7. "came before temperature for only 0 of the 3,976 Units with both times, and may have come after it for the rest". Reread.**
- `steps_effects.py:1902`. I expected "wrap came after temperature for all 3,976 Units". "Only 0 of" and "may have" hide a plain fact.

**8. "or two other things both did, holding it fixed can create bias". Reread twice.**
- `report_effects_checks.py:52` and `docs/guide/graph-check.md:80`. I followed "the exposure changed the column". The second case has no example, and I can't see why it would create bias. "Both did" refers back to "changed the column", which I had lost by then. One example would fix it.

**9. "With moisture held fixed too". A moment.**
- `steps_effects.py`, `_question_sentence`. "Too" on top of what? The question never lists what the first estimate holds (grade and speed). I had to find the claim on another page.

**10. 1.515 here, 1.52 in the claim. A moment.**
- I checked whether they were the same estimate. The ticket already leaves this to the maintainer.

**11. Two sample sizes. A moment.**
- The pairs above say "on 1,010 Units of the Validation part"; the question says "n = 3,976 Units" and names no part. I guessed Training and Validation together.

**12. "What the data ask of causal-graph-2". A moment.**
- `report_effects_checks.py:97`. The data don't ask me anything; the Toolbox does. "Questions about causal-graph-2" would read at once. The Report says "the data relate" and the guide "the data relates".

**13. The guide's list of questions. Reread.**
- `docs/guide/graph-check.md:64-68`. "An exposure (...) or another column stays related to the Target... It asks the same where a column settled before the exposure stays related to it with no arrow." I read "it" as the Target, then as the exposure. "Settled before" isn't explained in this entry.

## Sentences that claim more than their numbers show

- **"The second estimate is inside the first's interval, so the answer changes little here."** (`steps_effects.py:2045`) Being inside an interval isn't a size: with few Units the interval is wide, and a large change would still be "little". For causal-graph-2 it misleads more: the effect differs by grade by about 1 unit of scrap (1.58 against 0.58 in the similar finds I saw), and only the average barely moves. Suggest giving the difference, and saying "the average change".
- **"No row means nothing here disagreed."** (`steps_effects.py:1704`, the table's caption) Not so: a contradicted pair with neither the exposure nor the Target gets no row, as supplier and packing show.
- **"but the two stay related in the data"** (`steps_effects.py:1838`) No strength given. The check has it (0.3931, 95% interval 0.3388 to 0.4448, for causal-graph-4), but the question doesn't show it or say where it is.
- **"was found to differ by grade"** (`steps_effects.py:1816`) No size, though the run has one.

I found no cause claimed outside "If the drawn graph is right and complete", and no bare "significant".

## What worked

- Each question gives what was seen, one question, the two estimates and what to do, in that order.
- The causal-graph-4 question (1.978 against 1.515) was clear on first reading, apart from "too".
- "The check looks for straight-line links only... one that rises and then falls, could be there and not show" is plain and honest.
- The graph that fits asks nothing.
- The `CHANGES.md` entry gave me no trouble.

## The three costliest stops

1. Stop 1: Effect estimation says "read it as a check of the graph" and never points to the question or the second estimate.
2. Stop 2: being told to use an estimate the same paragraph says leaves part of the change out, with every Unit's times against the arrow.
3. Stop 3: "Not contradicted by the data" followed by a question about a disagreement, with nothing to say these are two different checks.
