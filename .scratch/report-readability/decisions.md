# Report readability: the decision log

Every decision this map makes, in the order it was made, so the user can inspect it later.
Each entry has an id (`D01`), its date, what was decided, why, what was turned down, and where
it was made. Tickets cite decisions by id.

**How to keep it.** Append only. A decision that changes is never edited: a new entry says
what it supersedes, and the old entry gets one line, `Superseded by D..`. A ticket that
decides something appends its entry when it resolves. A prototype page that is honed, rejected
or chosen gets a row in the Prototype pages table at the bottom.

## Decisions

### D01 - The map changes the Report's presentation, not its analysis
2026-12-16 · grilling Q6
The Topics, their pages, the Data packet, the Citations and the honesty rules in
`tests/toolbox/report_checks.py` stay. What changes: the overview's lead, the headings, the
voices, what is folded, and the graphs on the page.
**Why:** the user liked the modular structure; regrouping Topics would reopen ADR 0002 and
the shared-Topic renderers report-consolidation builds. **Turned down:** regrouping or
renaming Topics in this map. A Topic split the sweep shows is wrong becomes a finding for a
later map.

### D02 - The Report is layered for its readers
2026-12-16 · grilling Q1, made concrete by D17
A business reader acts on the answers; the analyst's evidence is one click below them.
**Why:** the Report today is written for an auditor: every assumption comes before any
answer. **Turned down:** the analyst's working record alone; a business-reader page alone.

### D03 - A Topic is found by its answer
2026-12-16 · grilling Q2
Each Topic gets a short name (Causal structure) for the rail and the index; its question
becomes a one-line subtitle. Each section opens with a Headline stating its finding; a section
with no single finding keeps its plain label.
**Why:** in the 2026-12-16 Review copy the question is the page's title and its index entry,
and nothing says what was found until deep in the prose. **Turned down:** keeping questions as
titles; dropping the questions.

### D04 - What a Principal finding is
2026-12-16 · grilling Q3
Every Workflow's overview leads with three to five Principal findings: a claim about the data
in plain words, with one number and its interval. Test statistics, row counts and a rank with
no score go under How we know. A run with nothing to claim says so in one line.
**Why:** in the Review copy effects, experiment and both prepare runs had no lead at all, and
three of explore's five lead entries were row counts or a rank with no score. ADR 0002 already
says the overview "opens with the principal findings".

### D05 - Three voices, marked
2026-12-16 · grilling Q4
Every page shows a Finding (Headline, numbers, Citation chips), How we know (method,
provenance, caveats; folded; provenance in small monospace) and the Analyst note, which looks
like the analyst's. An empty note shows once per page as one control, not a dashed box per
section.
**Why:** the user could not tell what the Toolbox wrote from what a person or a model wrote.
No model writes any of the Report: the walls of text are the provenance printed under each
figure and the method paragraphs, beside up to ten empty note placeholders a page.

### D06 - Each section opens with its essential graph
2026-12-16 · grilling Q5
The section's renderer chooses one graph to draw on the page; the rest stay behind Citation
chips and in the Evidence library.
**Why:** 18 of the Review copy's 37 Topic pages draw no figure, among them Preparation impact
(the Raw and Clean comparison), Feature engineering, Data stability and all four forecast
Topics. ADR 0002 already says "each Topic embeds its essential graphs": this enforces the ADR,
not amends it.

### D07 - One overlay, for people and agents
2026-12-16 · grilling Q7
`Prototype/feedback/markup.py` merges into the committed, dev-only `tools/review_output.py`:
its comment kinds and its code pointers come along. One comment schema carries an `author`
(the user, or a persona), so the user's and the agents' comments show in one side panel,
filtered by author. `Prototype/feedback/` is then deleted.
**Why:** two overlays did the same job. **Turned down:** keeping the prototype's.

### D08 - The baseline Reports
2026-12-16 · grilling Q8
describe on orders (no Target), the full explore run on order_value and late, and effects on
staffing, regenerated from the example Study after report-consolidation merges and frozen as
every round's input.
**Why:** the user asked for one purely exploratory Report and one full analysis against a
Target; effects is the one that lost the user in the demo, and it had no lead.

### D09 - Prototypes are throwaway pages
2026-12-16 · grilling Q9
Rebuilt by an agent from a frozen run's `publication.json` and `packet/`, in `Prototype/`
(git-ignored); no Toolbox code changes before the user picks. The user asked for up to three
meaningfully different variants, each from fresh agents' usability recommendations; D17 and
D21 make the variants the Report views.

### D10 - The personas
2026-12-16 · grilling Q10
Ops manager (runs the shift, 5 minutes: what do I change on the floor?), logistics director
(sets policy across sites, 15 minutes: what is reliable enough to fund?), analyst (an hour:
check the evidence, decide what to run next). One brief, `.claude/agents/report-reader.md`,
on Haiku, the persona its parameter. The beginner-reader keeps its Definition-of-done role
and is not a persona.

### D11 - Personas do tasks, not open review
2026-12-16 · grilling Q11
Three or four tasks per persona per Report, written for the role. The agent answers each with
the page and element where it found the answer, then comments on what slowed it. Each task's
answer comes from the run's `publication.json` or packet, so it is graded without a model:
right, wrong, or not found.
**Turned down:** "review this Report and comment", which gives opinions, not a score.

### D12 - What the agent reads
2026-12-16 · grilling Q12
A text rendering of each page, made once per view, keeping every element's id (so each
comment anchors in the overlay) and writing each figure as `[graph: title, caption]`. The
agent sees only its message file, never the repo.
**Turned down:** raw HTML (noise); screenshots (too costly for every cell).

### D13 - The sweep is part of the overlay's tool
2026-12-16 · grilling Q13
`tools/review_output.py` gains the sweep's steps, as `tools/copilot_eval.py` has them: brief
(one message file per persona, Report and view), collect (answers into overlay comments
tagged by author), score (tasks graded, comments counted by kind, one scorecard a round).

### D14 - The structural design criteria
2026-12-16 · grilling Q14
1. Every overview leads with 3 to 5 Principal findings, each with a number and its interval,
   or one line saying there are none.
2. Every section opens with a Headline or a plain label.
3. Every completed Topic page draws at least one figure, unless its Topic is marked as having
   nothing to draw.
4. How we know is folded by default.
5. At most one empty Analyst note control a page.
6. In Brief and Decide, at most about 60 words before the first Headline.
`score` checks them on the prototypes in this map; the build map makes them tests in
`tests/toolbox/report_checks.py`, since today's Reports fail them.

### D15 - The map ends at the user's pick
2026-12-16 · grilling Q15
It delivers the overlay, the sweep, the baseline scorecard, the views with their scorecards,
this log, and the build map's tickets. The Toolbox build is the next map.
**Why:** nothing in the Toolbox changes before the user has seen the views; one explore
ticket keeps within the cap of 2 or 3 explore tickets at a time.

### D16 - Where things live
2026-12-16 · grilling Q16
Committed: the overlay, the sweep, the persona brief and tasks, each round's scorecard and
this log, under `.scratch/report-readability/`, all from synthetic data. Git-ignored: the
generated Reports, the prototype pages and the agents' raw answers, in
`Prototype/report-readability/` and `.eval-local/report-readability/`.

### D17 - One page, three Report views
2026-12-16 · the user, after round 2; grilling Q17
One view per persona, layered on one page as a toggle. A view chooses what is shown, folded
and in what order, from the same sentences.
**Why:** the user: "This tightens the design loop": each persona tests only its own view.
**Turned down:** a view rewording the page (three templates a sentence, three times the
wording to keep honest). Wording that folding can't fix gets a plainer shared Headline.

### D18 - What no view may hide
2026-12-16 · grilling Q18
Every view shows every Principal finding, every warning or limitation beside each finding it
shows, and the Citation chip on every claim. A view may fold but never remove. A check
switches through every view and holds this.

### D19 - The views are named by depth
2026-12-16 · grilling Q19
Brief, Decide, Evidence. **Why:** the personas are our test stand-ins; the people on the work
computer won't have those titles. **Turned down:** naming views by job title.

### D20 - The opening view and sharing
2026-12-16 · grilling Q20
A page opens in Evidence, since the analyst who ran it reads it first. The link keeps the view
(`#view=brief`), so a link sent on opens where the sender chose. An export of Topics may set
its pages' opening view. Printing prints the view on screen, folded parts folded.

### D21 - The design loop
2026-12-16 · grilling Q21
Round 0: all three personas on the baseline (9 agents). Then each persona's comments shape
its own view, and a fresh agent of that persona tests only that view. The Analyst also checks
that Brief and Decide lost nothing, beside D18's check. A second design of the toggle, at most
a third, only if the first fails the cross-check or the user rejects it.

### D22 - The criteria an agent scores
2026-12-16 · grilling Q22
For each view, judged by its persona: every task right from inside the view, without
switching; any wrong answer fails the view (a view that misleads is worse than one where
something is hard to find); question-kind comments (what does this mean, who wrote this) at
most half the baseline's; in Evidence, each answer traced to its Artifact through a Citation
chip. A view is done when it meets these, or its score stops improving, or after three rounds.

### D23 - The tickets
2026-12-16 · grilling Q23
01 the overlay, 02 the sweep, 03 the baseline, 04 round 0, 05 the views, 06 the user's pick;
each blocked by the one before, all after report-consolidation merges.

### D24 - This log
2026-12-16 · the user
Decisions are kept here, append-only, for the user to inspect; prototype pages are saved as
they are honed or rejected, in `Prototype/report-readability/` (git-ignored), each with a row
below.

### D25 - The baseline is made between two tickets
2026-12-17 · the maintainer, during the build
Ticket 03 split in two: 03 builds `review_output.py study`, which makes the baseline runs from
the settings the end-to-end walks use; the maintainer then runs it (about 90 minutes, the
explore run) into the main checkout's `Prototype/report-readability/baseline/`; 07 writes the
persona tasks against those frozen runs. 04 now waits on 07.
**Why:** a build phase can't run a 90-minute command, and the tasks need the frozen runs'
numbers. The prototype sweep script the first plan leaned on no longer runs: the end-to-end
settings it imported moved to `tests/toolbox/explore_walks.py`.
**Turned down:** fixing the git-ignored prototype script by hand, which would leave the
baseline made by code no one reviews.

### D26 - One way to make a review Study; the baseline's Split is the tutorial's
2026-12-17 · the maintainer, after 03
`tools/review_study.py`, which made the 2026-12-16 Review copy, is folded into
`review_output.py study` and deleted: `study --every-workflow` runs periods, experiment and
forecast too. Prepare on the orders takes the README tutorial's Split block (seed 2024), not
`name_the_orders` (seed drawn by the Toolbox).
**Why:** two tools made review Studies; and with a drawn seed, `study` run again at the same
commit gives other numbers, so 07's task answers would stop matching a rebuilt baseline, the
build map's check among them. The fixed seed also matches the copy the user demoed.
**Turned down:** keeping `review_study.py`'s `--resume` (each run is fresh, and the baseline is
made once).

### D27 - A persona opens pages one at a time
2026-12-17 · the maintainer, before round 0
A persona's message holds its tasks and the Report's page index (each page's title, section
headings with their ids, and length); each page is its own text file, which the persona opens
as it needs, a long one in parts. Each answers file lists the pages opened, so the scorecard
shows what finding each answer cost.
**Why:** round 0's first briefs held every page: 1.7 MB for explore, about 430,000 tokens, past
what a Haiku agent holds (the Evidence library alone is 1 MB of text). A person opens the
overview and then the pages they need, so this measures finding, which is what the map is for.
**Turned down:** leaving the Evidence library out of the briefs (it is where the analyst looks,
and its size is itself a finding); a bigger model (the personas are meant to be low effort).

### D28 - Round 0 is the bar, and finding is what it measures
2026-12-17 · the maintainer, after round 0
Round 0 answered all 30 tasks right ([r0.md](reports/r0.md)). The tasks stay as they are, and
D22's rule stays (any wrong answer fails a view). Since they can't fall further, a later
round's views are compared on what finding cost: question comments against D22's half of the
baseline (at most 2 for the ops manager, 3 for the logistics director, 4 for the analyst), then
pages and words opened. Before round 1, the sweep's text rendering puts a space after a
badge and writes a link's target after its words. Round 0's comments on those (5) are about
the measure, not the Report. The faults in the Reports the personas found, which no view
fixes, go to the map's Left for later.
Round 0's personas were given ticket 08's brief as a file in the round's folder, through
general agents on Haiku. This session had loaded the `report-reader` agent before 08 changed
it, and its first nine ran the old brief and opened no page. Their answers were discarded. A
session started after 08 uses the agent as it is.
**Why:** a persona who looks finds the answer in today's Reports, so a view can only show it
is better by making the answer cheaper to find, which is what the user asked for. A
measure that reads glued words as the Report's would credit a view for a renderer fix.
**Turned down:** harder tasks (a task a persona fails on today's Report would test the
Report's content, which this map leaves alone, D01); rerunning round 0 after the renderer fix
(the question count D22 judges has no comment from either fault).

### D29 - How a page declares its views
2026-12-17 · the maintainer, before 05
A page with Report views says so on its `<html>`, `data-views="brief decide evidence"`, and
opens in the view `#view=` names, Evidence by default (D20). Three attributes do the rest, each
a list of views:
- `data-show`: the element shows only in the views listed;
- `data-open`: the `<details>` is open in the views listed and folded in the rest;
- `data-first`: the element comes before its siblings in the views listed.
The page's script and styles apply them; the sweep's `render` reads the same attributes, so
what a persona reads is what that view shows. D18 is held by the cross-check: `data-show` may
leave out anything but a Principal finding, a warning beside one, or a Citation chip.
**Why:** three declarative lists keep one set of sentences (D17) and make a view checkable
without running a browser. **Turned down:** a script that rewrites the page for a view (the
sweep would need a browser to read it); a separate file per view (three copies to keep
honest).

### D30 - A Headline claims no more than its interval
2026-12-17 · the maintainer, after round 1
Round 1's only wrong comments were on two sentences written for the prototype: a Headline saying
late orders rose "within every site" where one site's interval reached below zero, and
"Priority matters most" where the ranked table put another Predictor first. From round 2,
every hand-written Headline and Principal finding is checked against its page's numbers and
intervals before a persona reads it.
**Why:** a short Headline is where a view is most likely to say more than the Report knows, and
only the analyst's check of Brief and Decide caught these. 06 carries this into how the Toolbox
would write Headlines.

### D31 - The views end at round 2
2026-12-17 · the maintainer, after round 2
Decide met D22 in rounds 1 and 2 (3 questions against 3) and Evidence met it in round 2 (2
against 4): both end. Brief's questions went 5, 4, 5 against a bar of 2: its score stopped
improving, so by D21 it ends too, with no third round. Round 2's pages go to 06 as the three
views' latest. No second design of the toggle was made: the first passed the cross-check in
every round, and the user has not rejected it (D21). [r2.md](reports/r2.md) lists Brief's five
questions: two ask what "late" means, which the data doesn't say; three are fixable.
**Why:** D21 set three ways a view ends, and each view has met one. One agent a Report and view
makes a question count move by one or two from round to round. A third round on Brief alone
would spend a round on that noise, where 06 can weigh its three fixable questions directly.

### D32 - Designs compete on harder tasks, read by every persona
2026-12-17 · the user, after round 2
The views passed too easily to tell a good design from an adequate one. Each view gets three
designs: round 2's, and two that differ in structure. Every persona reads every design of every
view, with the 30 tasks kept and a harder set that needs judgement: held or not, how sure,
contradictions, two pages, traps, next steps. 12 reports each design's gain for its own
persona against its cost to the other two, and leaves the pick to 06. At most two rounds.
**Why:** the user: "Since it passed the first round so easily, let's develop a different set
of rounds for each persona to give a balanced approach with relevant trade offs in the final
product." Every persona reading every design is what shows a design's cost to the others.
**Turned down:** harder tasks on one design (no trade-off to weigh); variants read only by
their own persona (cheaper, but blind to what a design costs the others). This revises D28's
turn-down of harder tasks: they now measure reading with care, not the Report's content.

### D33 - Switching views is measured
2026-12-17 · the user, after round 2
How a reader moves between views is part of the design. Each persona gets switch tasks that
start in its own view and end in a deeper one. The scorecard lists, for each page and pair of
views, what breaks a switch: a part with an id that one view leaves out, a link into a part
the other view leaves out, a list reordered so its numbers change, a finding worded
differently. Each variant is also checked in a browser for keeping the reader's place.
**Why:** the user: "I want to understand when the design breaks to smooth transitions between
views." A view tested alone can't show what a reader loses on the way to the next one.

### D34 - The prototypes' hand-written sentences are an inventory
2026-12-17 · the user
12 marks every sentence the Toolbox can't write today. It lists what each claims, the numbers
and Citations it rests on, and the strength its interval allows. The list is kept in
`written.json` beside each round's pages. A design is then measured by the reader's results
and also by how much new text it needs.
**Why:** a small library that compiles logically consistent claims into statistically
justified English is a likely focus of 0.5, and not a reason to stop this map. 06's pick will
probably need sentences only such a library can write. The inventory is that library's first
spec, drawn from sentences that real readers were tested on. Round 1's only wrong comments
came from hand-written Headlines that overclaimed (D30), which is the problem the library
solves.

### D35 - Round 2 adds a stress set, to find where each design breaks
2026-12-17 · the user
12's round 2 reads all three task sets: find, judge, and a new stress set,
`tools/report_tasks/<run>.stress.toml`. Each stress task is of one of seven kinds, named in a
comment above it:
- **decide:** a yes or no that the intervals and held-up results settle, such as whether to
  fund;
- **combine:** a number from two Topic pages put together;
- **beyond:** a claim the Report doesn't make, answered no;
- **conflict:** two places that disagree, where a careful reader trusts one;
- **cold:** a start from a deep link and not from the overview;
- **follow-up:** the next question a persona who wants more numbers would ask, which its own
  view's summary doesn't answer but the Report's Evidence view or its packet does. Missing it
  is a design constraint of the persona's view, not a missing fact;
- **deep:** an answer far into a long page;
- **across:** a comparison with another Report. The task names that Report in `also`, and
  the reader's page index lists its pages too.
Graded as the other sets, without a model.
Every reader's message now lists the Report's Data packet after its pages, the files copied
into the round's folder, to open only when no page answers. Until now, no reader could reach
the packet at all. A follow-up whose answer sits in the packet alone is still answerable, but
only by a reader who digs that far.
The sweep has a limit here. Readers read text, and a folded part's text stays in it under
`[folded: ...]`. So a view hides from a text reader only what its `data-show` leaves out, not
what it folds. Round 2's Brief and Decide leave out few numbers, so most follow-ups reach past
the views into the packet. A person who never opens a fold would miss more than a text reader
does.
A failure here is not a fix for the persona's view. One view can't change the Report's
defaults for one reader. Each failure is a constraint for 06 and later design decisions: what
the median reader's view leaves out, and the workaround that reaches it, such as a switch, a
link, or the packet. A design that suits everyone at once wasn't tested hard enough; a design
that fails some edge readers may still be the right trade for the median one.
**Why:** round 1 put every variant near full marks: 554 of 558 find and judge tasks right, and all 54 switch
tasks. A design that never fails hasn't been tested. The user asked for higher-level
questions that show where each design breaks, and for follow-ups a summary can't carry.
Every answer still sits somewhere in the Report or its packet. Find and judge stay, so round 2 still compares
with round 1.

### D36 - The Toolbox builds the three views
2026-12-17 · 06 Q1, the user
Each Report page holds Brief, Decide and Evidence, as tested: a toggle over the same
sentences (D17), D18's check switching through every view.
**Why:** the views won every round; D18's check held in every round and variant; the ops
manager went from up to 48,000 words of round 0's Reports to 1 to 3 pages. **Turned down:**
two views; only the shared fixes (Principal findings, Headlines, graphs, folds) without views.

### D37 - Every finding says where its detail is
2026-12-17 · 06 Q2, the user
Every Principal finding and Headline names where its detail is: the section, the table, or
the Data packet file and its row. The overview says once that the packet holds every table.
**Why:** round 2's largest break, in every design: ops and the director miss the follow-up
only the packet answers, and opened it 7 times in 54 readings. `c`'s "Where to look" led on
follow-ups (16 of 27). The gap between personas was bigger than the gap between designs.

### D38 - Templates now, behind the claims library's seam
2026-12-17 · 06 Q3, the user
The build writes its Headlines, Principal findings and pointers from fixed templates in each
Workflow's renderer, held by D30, behind one seam the claims library replaces later (D34).
**Why:** the readability ships now; the library stays its own project. **Turned down:** the
library first; the views with today's sentences only.

### D39 - The build is not a version change
2026-12-17 · 06 Q4, the user
The build ships within 0.4.0. **Why:** the user: "no version change, just send it".
**Turned down:** 0.5.0 now; 0.4.1; waiting for the claims library.

### D40 - Each view's design: `a`'s Brief, `c`'s Decide and Evidence
2026-12-17 · 06 Q5, the user
Brief is `a`'s (round 2's views) with D37's pointers; Decide is `c`'s, grouped by how sure,
the verdict in each group's heading and a line under each finding; Evidence is `c`'s,
question, answer, then trail, the headline keeping its interval. One switching script, `c`'s,
keeps the reader's place across all three.
**Why:** `a`'s Brief tied on stress with the fewest questions and the least new text, and
D37's pointers give it what `c`'s Brief had. `c`'s Decide put the director at 10 of 11 stress
tasks against 7. In Evidence `b` and `c` tied; `c` drew fewer questions and keeps the interval
in sight where `b` folds it. `c`'s script landed on a stand-in 5 times in 36 switches, against
16 for `a`. **Turned down:** `c` throughout; `b` throughout.

### D41 - A section's essential graph shows its Headline's number
2026-12-17 · 06 Q6, the user
The graph a section draws on the page (D06) is the one that shows the number its Headline
states, with the interval drawn where it has one. The prototypes' choices are the first draft;
the build lists each section's choice and checks it against this rule, and the build's sweep
checks readers find the number there.
**Turned down:** the prototypes' graphs as they are; a list for the user to approve first.

### D42 - Copilot file 05 teaches the views
2026-12-17 · 06 Q7, the user
`copilot/05-reading-a-report.md` is rewritten in the build, in its own ticket, to teach the
three views and switching between them, D37's pointers and that a link keeps its view. It is
measured with `tools/copilot_eval.py`; if it outgrows the editing limit, it is split, never
cut.

### D43 - Each Workflow picks its findings, through one shared type
2026-12-17 · 06 Q8, the user
Each Workflow's Report code still picks its Principal findings, now including effects,
experiment and both prepare runs, which have none today. Every finding goes through one
shared type that requires its number, its interval and D37's pointer; a shared check holds
D04 for every Workflow: 3 to 5 findings or one line saying there are none, no row counts or
bare ranks. The words come from D38's templates.
**Why:** only the Workflow knows which of its results answer its question. **Turned down:**
one ranker over every Workflow's results, which would have to know every Workflow; that is
the claims library's place later.

### D44 - One or two findings are shown, with a line saying why so few
2026-12-17 · 08's build, the user
An overview with only 1 or 2 results that carry a number and its interval shows them, with a
line under them saying only that many came with an interval and that 3 to 5 is usual. D04
becomes 1 to 5 findings, the line under 1 or 2, or the one line saying there are none.
**Why:** padding to 3 adds a finding with no interval; saying none hides the ones the run
has. **Turned down:** padding, and the none line for 1 or 2.

### D45 - What leads a Report is a seam
2026-12-17 · the user, after D44
The user is wary of required findings and Headlines, since it is hard to say one result
matters more than another. They stay as D04, D41 and D44 have them for now, and the choice of
what leads is one explicit seam, so a later change is one edit at each of three places:
how many findings lead (`report_claims.FEWEST_FINDINGS` and `MOST_FINDINGS`, read by the
overview and the shared check); which findings lead (one `_principal_findings` function in
each Workflow's Report code); and whether a section leads with a number (its `Section`'s
`headline`, where none gives a plain label). **Why:** the ranking is a judgement the Toolbox
makes for the reader, and the user may want it relaxed or moved later. **Turned down:**
changing it now.

### D46 - A randomised Factor's effect says "changed"
2026-12-18 · the user, after 16 landed
An experiment's effect claim says "moving <factor> from <A> to <B> changed <target> by ...",
inside the Factor clause it opens with ("Since <factor> was assigned at random"). 16 had
reworded it as "<target> at B minus <target> at A is ...", from a beginner reader who saw
"changed" in Brief; that undersold the one place the Toolbox may claim a cause. Each "changed"
a page shows sits in a sentence the Factor clause opens, and a test holds it. **Why:** random
assignment is what warrants a causal word, and the clause says so; Copilot file 12 teaches
the same rule. **Turned down:** the neutral "minus" wording everywhere.

### D47 - 0.5 freezes a new baseline
2026-12-24 · ticket [89](../eda-helper-v0.5/issues/89-the-personas-read-0.5-s-reports.md) of 0.5
0.5 changed what the Reports hold, so `study --every-workflow` made the baseline again at
`cb7edef5` and every task's answer was read again from its Artifact. The experiment's Report joins
it, with a judge set alone. The judge sets also ask about what 0.5 added, so each persona has up to
eight judge tasks on a Report, where it had at most four. The frozen Reports now have the three
views themselves, so the tests look for each answer there and not on round 2's prototype pages.

## Prototype pages

Paths are under `Prototype/report-readability/` (git-ignored). Status: `baseline`, `honed`
(kept and changed in a later round), `rejected`, or `chosen`.

| Saved page | Round | View | Status | Why | Decision |
|---|---|---|---|---|---|
| `baseline/practice/run-describe-orders-1/` | 0 | evidence | baseline | The frozen describe Report every round from 10 grades, made by `study` at commit 9021cb07 (`made.json`); round 9 graded the one made at 010e1674, round 8 graded the one made at cb7edef5, and rounds 0 to 4 graded the one made at d3762c5 | D08, D25, D26, D47 |
| `baseline/practice/run-explore-order-value-1/` | 0 | evidence | baseline | The frozen explore Report every round from 10 grades, made by `study` at commit 9021cb07 (`made.json`); round 9 graded the one made at 010e1674, round 8 graded the one made at cb7edef5, and rounds 0 to 4 graded the one made at d3762c5 | D08, D25, D26, D47 |
| `baseline/practice/run-effects-staffing-1/` | 0 | evidence | baseline | The frozen effects Report every round from 10 grades, made by `study` at commit 9021cb07 (`made.json`); round 9 graded the one made at 010e1674, round 8 graded the one made at cb7edef5, and rounds 0 to 4 graded the one made at d3762c5 | D08, D25, D26, D47 |
| `baseline/practice/run-experiment-channel-and-priority-1/` | 8 | evidence | baseline | The frozen experiment Report, made by `study --every-workflow` at commit 9021cb07 (`made.json`); round 9 graded the one made at 010e1674, and round 8, the first to grade one, read the one made at cb7edef5 | D47 |
| `baseline/practice/run-forecast-site-values-1/` | 10 | evidence | baseline | The frozen forecast Report, made by `study --every-workflow` at commit 9021cb07 (`made.json`); round 10 is the first to grade one | D47 |
| `baseline/practice/run-explore-refunds-1/` | 10 | evidence | baseline | The frozen bakery's explore Report, made by `tests/toolbox/bakery_runs.py` in the same Study at commit 9021cb07 (`made.json`); round 10 is the first to grade one | D47 |
| `baseline/practice/run-effects-oven-heat-1/` | 10 | evidence | baseline | The frozen bakery's effects Report, made by `tests/toolbox/bakery_runs.py` in the same Study at commit 9021cb07 (`made.json`); round 10 is the first to grade one | D47 |
| `r0/` | 0 | evidence | baseline | The baseline with round 0's 94 persona comments marked on its pages (`mark --comments`), to read beside the user's own | D21, D28 |
| `views/r1/practice/` (Brief) | 1 | brief | honed | Principal findings in floor words, tables and intervals folded; the ops manager read 1 to 2 pages; 4 questions against a bar of 2 | D17, D29 |
| `views/r1/practice/` (Decide) | 1 | decide | honed | Each finding with its interval, rows and Confirmation result, the failed one first; meets D22 (3 questions, bar 3); changed in r2 only by shared fixes | D17, D22 |
| `views/r1/practice/` (Evidence) | 1 | evidence | honed | Everything shown, How we know folded, a glossary per page; 6 questions against a bar of 4 | D17, D29 |
| `views/r1/review/` | 1 | all | honed | Round 1's pages with its 106 persona comments marked | D21 |
| `views/r2/practice/` (Brief) | 2 | brief | chosen for 06 | Round 1's Brief with the overclaims fixed, a line saying the Report names where to look, and plain words for late, Exploratory and worst; 5 questions (bar 2), so it stopped improving | D21, D31 |
| `views/r2/practice/` (Decide) | 2 | decide | chosen for 06 | Round 1's Decide with the shared fixes; 3 questions (bar 3), still meets D22 | D22, D31 |
| `views/r2/practice/` (Evidence) | 2 | evidence | chosen for 06 | Round 1's Evidence with the row gap, cut table, Unit against row and ranking rules explained; 2 questions (bar 4) | D22, D31 |
| `views/r2/review/` | 2 | all | chosen for 06 | Round 2's pages with its 100 persona comments marked | D21 |
| `variants/r1/b/` | 1 | all | honed | Brief cards, a Decide table, Evidence that opens with the claim; 554 of 558 find and judge tasks right across all variants, but it lost a switching reader's place 54 times of 108 (re-measured), so r2 reworked it | D32, D33, D34 |
| `variants/r1/c/` | 1 | all | honed | A Brief paragraph with Where to look, Decide grouped by how sure, Evidence as question, answer, trail; the fewest questions, 36 stand-in landings, so r2 reworked it | D32, D33, D34 |
| `variants/r1/review-{a,b,c}/` | 1 | all | honed | Round 1 of the designs, each variant's comments marked on its own copy ([v1.md](reports/v1.md)) | D21 |
| `variants/r2/a/` | 2 | all | chosen: Brief (D40) | Round 2's views unchanged, the fixed point; stress 74 of 99, last on follow-ups ([v2.md](reports/v2.md)) | D32, D35 |
| `variants/r2/b/` | 2 | all | rejected (D40) | r1's `b` with place-keeping (7 stand-ins) and claim lines in Evidence; stress 78 of 99, the most hand-written text (229 keys) | D33, D34, D35 |
| `variants/r2/c/` | 2 | all | chosen: Decide, Evidence, the switching script (D40) | r1's `c` with place-keeping (5 stand-ins) and a line under each Decide finding; stress 79 of 99, its director 10 of 11 in Decide; one wrong hand-written Effects headline to fix before 06 shows it | D33, D34, D35 |
| `variants/r2/review-{a,b,c}/` | 2 | all | chosen for 06 | Round 2 of the designs, each variant's comments marked on its own copy ([v2.md](reports/v2.md), [v-tradeoffs.md](reports/v-tradeoffs.md)) | D21, D35 |
