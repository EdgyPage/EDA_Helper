Beginner-reader report: ticket 03, Topic short names (worktree rrb03, diff against 1cfaa41)

**What I read**
- The diff: the new `name=` on each of the 29 Topics in `report_topics.py`, plus the `Topic` and `Contribution` docstrings, `title_and_heading`, `page_warning`'s new refusal and the overview's index line.
- Five Reports on the example data, built with the worktree's code: prepare, describe, explore, effects and forecast.
  - I started from the cached walked-run Studies (`<temp folder>/eda-helper-walked-runs/example-*-9493e3cb0a53841f`), copied into `<scratchpad>/{fc,ds,ef,ex}`, and ran `run.go()`. No step ran; only the Report was rebuilt.
  - To make the pages rebuild, I raised `toolbox_version` inside my own Python process only (see Maintainer note A). No repo file was touched.
- Where a name sent me looking, I also read the README's Report-reading steps and `CONTEXT.md`.

What the pages show now:
- Browser tab: `Effect estimation: If the graph is right, how much might changing a business quantity in the graph affect the Target?`
- Page top: `<h1>Effect estimation</h1>`, then the grey question underneath.
- Index line: `Effect estimation (If the graph is right, …?) — Completed`.
- The four overrides I saw all show under the Topic's name: forecast's three and effects' Confirmation. I did not run periods, so I did not see its override (the one under Segments and leads).

**Stops**

1. `docs/main-readme.md:720`: "You get: a "Topic index" by question. Follow each question for both `order_value` and `late`." Also lines 455, 724, 730 and 733, e.g. `Open "Were the statistical assumptions reasonable?" for "Model checks".`
   - I expected the link to read the quoted question. It now reads "Model checks", and the question sits grey in brackets beside it.
   - At :730 I was unsure whether "Model checks" in the README meant the Topic or the section. The explore page has both: h1 "Model checks" and the h2 "order_value · Model checks".
   - The vague versions ("Open the question about how Predictors were created", "the patterns and relationships question", "the question about which observations are represented" for The Split) send me hunting along the grey text for a match.
   - Cost: a reread at every bullet. The tutorial and the Report now name Topics two different ways. (The ticket's notes leave this to the maintainer.)

2. `eda_helper/report_topics.py:93` `name="Robustness"`, :114 `name="Recurrence"`, :126 `name="Hypothesis tests"`, :134 `name="Model checks"`, :138 `name="Forecasts"`.
   - I looked these words up in `CONTEXT.md` and found differently worded entries:
     - `**Robustness and sensitivity**:` (:290)
     - `**Recurrence and validation**:` (:273)
     - `**Hypothesis testing**:` (:443)
     - `**Diagnostics**:` (:447)
     - `**Forecast results**:` (:451)
   - "Model checks" and "Graph checks" have no entry at all. I had to work out that Diagnostics = Model checks from the definition's wording.
   - Cost: a reread for each, and stuck for a moment on Model checks. Counts as a stop (a lookup).

3. `report_topics.py:46` `name="Segments and leads"`.
   - Lower-case "leads" reads like sales leads or "leading". Elsewhere "Lead" is a capitalised term: a Segment where every model does worse, pointing at something the data doesn't measure.
   - I only understood it after reading the subtitle "…what might the data fail to measure?" and looking up Lead in `CONTEXT.md:145`.
   - In periods, the override at `workflows.py:394`, "Where do prediction errors differ across Periods?", puts a subtitle about Periods under a name about Segments. (I read this from the code, not a Report page.)
   - Cost: a lookup.

4. `report_topics.py:85` `name="Graph checks"` with "Does the observed evidence contradict those assumptions?". Also :93 `Robustness` with "How do estimates depend on the assumptions examined?"
   - On its own page, "those assumptions" points back to nothing: the previous Topic's question isn't on the page. The name "Graph checks" doesn't say which assumptions either.
   - The wording isn't new, but now the question is a standalone subtitle under a name.
   - Cost: a moment.

5. `report_overview.py:187` / :195: `<li>{title} <span class="muted">({question})</span> — {state}</li>`.
   - A full question in brackets, ending in "?)", then " — Completed".
   - With the long ones it is hard to see where the name ends and the status begins. Examples: Effect estimation's 18-word override, and "Population and sampling (Which observations are represented and how were they split between Training, Validation and Confirmation?)".
   - The worst is inapplicable entries: "Data stability (How do distributions change…?) — Inapplicable — Describe did not compare Split parts for drift." There are three parts and the name is not a link, so it looks like the others but doesn't behave like them.
   - Cost: a reread.

6. `report_topics.py:38` `name="Model selection"` with forecast's override "How did the methods compare on Validation weeks?" (`workflows.py:533`).
   - The forecast pages say "method" throughout (seasonal naive, STL). The name says "model".
   - Cost: a moment.

7. `report_topics.py:59` / :68: "Data preparation" and "Preparation impact" sit next to each other in the prepare index. :63 "Population and sampling" has a subtitle about the Split, not sampling.
   - At Green Belt level I expected "sampling" to mean how a sample was drawn.
   - Cost: a moment for each.

8. `report_topics.py:10`: """One reader question, found by its short `name`…""".
   - Two Topics now have `question=""`: the library (`report_library.py:226`) and the gallery (`report_publish.py:137`). "One reader question" isn't true for them.
   - Developer-facing; cost: a moment.

9. `report_pages.py:210`: `raise ValueError("A Report page has no <h1> heading")`.
   - If a user ever sees this, it doesn't say what to do (rebuild, or report a bug).
   - Cost: a moment; it only appears on an internal fault.

**Sentences that claim more than they show**

No changed sentence states a cause, a certainty or a "significant" with no size; the subtitles are questions. Two names can claim more than their page does when read alone (in the tab, the index or a future rail):

- `report_topics.py:81` "Causal structure": read alone, it sounds like the Toolbox found causes. The subtitle says the opposite: "Which causal relationships does the proposed graph **assume**?" The page itself notes "Passing the checks leaves open whether the graph is right."
- `report_topics.py:93` "Robustness": reads as a verdict that the result is robust. The page asks how the estimates *depend on* the assumptions.

**Maintainer notes (not reader stops)**

A. At an unchanged version, a rebuilt Report mixes old and new.
- A plain `run.go()` with this code at the current `version.txt` (copy in `<scratchpad>/fc2`):
  - The overview links "Patterns over time".
  - The page it opens is still titled `<h1>Which historical patterns inform the forecast?</h1>`.
- The cause: `report_history.py:366`'s fingerprint keeps `topic.question` and the version, not `name`.
- A release raises the version, so users are safe. Any dev or review build (persona sweeps, the `review_output study` baseline) rebuilt at the same version shows mixed headings.

B. I saw no gallery page in these runs. `report_gallery.py:118` still labels each placement with the Topic's question, so the gallery would be the one page naming Topics by question.

**The three costliest stops**
1. The README's Report steps (`docs/main-readme.md:455, 720–733`) still send the reader to Topics by their question, but every link now reads a short name.
2. The short names don't match `CONTEXT.md`'s Topic entries: Robustness, Recurrence, Hypothesis tests, Model checks and Forecasts have differently worded entries, and Model checks and Graph checks have none.
3. "Segments and leads": lower-case "leads" hides the defined term Lead, and in periods it sits over a subtitle about Periods.
