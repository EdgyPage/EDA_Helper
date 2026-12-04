# Beginner reader: build ticket 43, effects' steps

2026-12-04, `.claude/agents/beginner-reader.md` (Opus), run on every title, caption, Proposal
evidence, claim, table sentence and refusal that one synthetic effects run writes, and on
`eda_helper/steps_effects.py`'s step docstrings and refusals. The stops are ranked worst first.
Each says what was done about it. "Hand-on" means the text comes from another ticket's module
and is listed in ticket 43's Comments.

1. **Stuck: the Confirmation compares different steps of the exposure.** On the Confirmation
   part, staff's 25th to 75th percentile was 8 to 12, and on Training and Validation it was
   8 to 13. Yet the title read "confirmed". *Done:* the title is now "Each estimate on X, made
   again on the Confirmation part". Each sentence names both contrasts, and where they differ
   it says that "the two estimates measure different steps of the exposure". *Hand-on (30):*
   let `node_effects_of` take the earlier contrast, so that the two estimates are like for
   like.
2. **Stuck: an estimate under a graph that draws no path.** "If the drawn graph is right ...
   changes by −1.22", followed by "the graph says staff does not affect the Target", reads as a
   contradiction. *Hand-on (30):* for an exposure with no path to the Target, word the
   estimate as a check of the graph, not as an effect.
3. **Estimates under a contradicted graph carry no flag.** *Done:* when the graph check finds
   that the data contradict a graph, `node_effects`' caption says so for each such graph.
4. **Titles state causes.** *Done:* "How much each Node affects X" became "Each Node's estimate
   on X, by drawn graph", and "The graph the data suggest" became "The graph the search found".
5. **Keyless "Units passing on days with items" for a keyed column.** This wording is set by
   `effects_models` whenever a held-fixed Node is keyless. *Hand-on (30).*
6. **Numbers without units and over-precise figures** ("changes by 1.00", "−0.002025",
   "−0.0 percentage points"). The claim's own wording is *hand-on (30)*; the Confirmation
   sentence reuses `number_text`.
7. **A 0 that looks like a result** in earlier_n for a searched graph. Left as is: only `n`
   is 0, and the estimates are blank (NaN). The caption says so.
8. **"reached the end" appears unannounced.** *Hand-on (31 / glossary):* name it in the Run
   plan's evidence and in `CONTEXT.md`.
9. **Sensitivity jargon** (the E-value's "that ratio's CI", the robustness value's "variation
   left unexplained"). *Hand-on (30).*
10. **A garbled sentence in `graph.py`**: "part of the how items affects", and "site also
    measures 'orders'". *Hand-on (14).*
11. **"partial correlation r" beside "strength"** for the same quantity in the search's
    sentences (`graph_data`/`wording`). *Hand-on (15/21).*
12. **"A fair check" over-claims for a keyless Node.** The Confirmation's Units are new, but
    staffing's days are shared. Left for the user: see ticket 43's questions.
13. **Bare labels** ("HC0", "HC3", "OLS", "Logit", "clustered"). *Hand-on (47):* the Report
    glosses them, or links each to its guide entry.
14. **Refusals with no next step.** *Done:* "end at different Nodes" now says "redraw them to
    end at one Node, or read them in separate runs". "Attached to two Nodes" now says to
    attach it to one only, in the Dashboard, in each graph's next version.
15. **Docstring jargon** ("the O-set", "fixed sentence", "(a Decision)"). These are internal
    docstrings that a Toolbox user never calls. Left.
16. **The Run plan caption mentions test_grid_cells** for an effects run. *Hand-on (31).*
