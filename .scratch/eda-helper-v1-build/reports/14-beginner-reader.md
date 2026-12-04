# Beginner reader: build ticket 14, Causal graph rules

2026-12-03, `.claude/agents/beginner-reader.md`, run on the refusals, the "can't be estimated"
sentence, the adjustment-set notes, the "can't be tested" sentence and the Calendar Node
Proposal's evidence in `eda_helper/graph.py`, plus its docstrings. The stops below are ranked
worst first, each with what was done about it.

1. **Stuck: the "can't be estimated" sentence.** "draws X ... as linked ... by a route that no
   measured Node cuts" took three reads, and "cuts", "that route" and the Target's Node were
   left unnamed. *Done:* it now names the Target's Node and says "no measured Node sits between
   them to hold fixed". The fix it gives is "measure X, or a Node between it and A or B".
2. **Stuck: the Calendar evidence.** "each Unit takes its value on the day it passes" (passes
   what?); "read their effect as "Staffing"'s"; and "keep them apart" (who is "them"?).
   *Done:* reworded as "each Unit takes its value for the day the Unit went through", followed
   by "the effects run would count that shared movement as an effect of "Staffing"" and "to
   separate the two".
3. **Reread: "held fixed" and "exposure" are never explained.** *Done:* each note now glosses
   "held fixed" as "put in the effect model beside <column>". The refusals say "the column to
   estimate the effect of" in place of "an exposure".
4. **Reread: the stand-in note.** The reader couldn't tell what the "most precise choice" was,
   what "which" referred to, or what "enough" meant. *Done:* adopted its wording: "Holding X
   fixed ... would give the most precise estimate, but it can't be measured, so Y is held fixed
   instead. If the graph is right, the comparison is still fair, only less precise."
5. **Reread: the same-Node note.** It used "them" for one column, and "left out of what?" was
   unclear. *Done:* the pronouns now agree in number. The note says the column "is not held
   fixed", and "would hide" became "could hide".
6. **Moment: the no-path note.** "an estimate checks that" didn't say whether the run still
   estimates it. *Done:* "The run still estimates it, as a check: an estimate clearly away from
   zero suggests the graph is missing a path."
7. **Moments: refusals.** "names the column" didn't say which list; some file-shape refusals
   gave no fix. *Done:* the refusal now names the list ("as a column to estimate the effect of"
   or "as recorded before those columns"), and every file-shape refusal ends "Save the graph
   again from the Dashboard, as the next version". *Left:* the raw key name `can_be_measured`
   stays in its refusal, because it names the key the file breaks.
8. **Moment: "this can't be tested".** *Done:* it now names the pair: "the graph's claim that A
   and B are unrelated, once their causes are known, can't be tested against the data".
9. **Docstrings, for `help()` readers.** "d-separated", "moral graph", "O-set" and "basis set"
   are opaque without the Statistics guide, and the v1 ticket numbers mean nothing to a user.
   *Left:* `graph.py` is a Toolbox inside, not a public name. The plain explanation of the
   adjustment set is ticket 25's Idea entry. The "Decided in v1 tickets" line follows the other
   modules (`run_file.py`). "then" became "followed by" in `AdjustmentSet`.

**Claims stronger than their numbers.** The reader flagged "would hide" (now "could hide") and
"an estimate checks that" (reworded, see 6). The conditions behind "the most precise set the
graph allows" (linear models, every Node measured) belong in ticket 25's entry, and are noted
there in ticket 14's Comments.
