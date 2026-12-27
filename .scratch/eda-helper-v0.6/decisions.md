# EDA Helper 0.6: decision log

Append only: a changed decision is a new entry that says what it supersedes. D01 to D08 are the
user's answers of 2026-12-23. "As recommended" means the user took the recommendation put to them.

## D01 - Where the map ends

A settled design for both ideas, then build tickets ready to start. Nothing is built from this map.
(As recommended.)

## D02 - Three kinds of finding across Nodes

(As recommended.) With supplier grade recorded at Receiving and oven temperature at Baking:

- **Prediction:** the two together predict the Target better than each adds alone. Explore's.
- **Effect:** one Node's effect on the Target depends on a column at another Node. Effects'.
- **Missing link:** the data shows a relation the graph has no edge for. Reported as a question.

## D03 - The graph is a guideline, and timestamps are true

The user: "The graph is a guidline not a rule. I do not want to assume however the data is colated
necessarily cleanly maps to the prescribed processes. Timestamps are true. This was the case I was
anticipating when I wanted column key id tractability between datasets."

- The graph may set what is tried first. It never silently rules out a pair or a relation.
- A dataset attached to a Node isn't proof that its rows came from that process alone. The data is
  checked.
- Timestamps decide order. A value recorded after the outcome is never a Predictor of it.
- A Unit is traced between datasets by its keys, and the tracing is evidence a Report shows. This
  reopens v1's ticket 21, which assumed that datasets share the Unit key and that the user aligns
  identifiers beforehand.
- The Toolbox never edits the user's graph.
- For an effect, the graph still says what to adjust for. (As recommended; the user's words above
  apply to it too, so the design says what happens where data and graph disagree.)

## D04 - What a replay shows

Predictions and scores match within a stated tolerance. One script retrains and checks, another
loads the weights and predicts new rows. The weights open without the Toolbox. (As recommended.)

## D05 - The data stays in the Study, and is hashed

The user: "hash the data". The script reads Raw data from the Study and first checks its hash. The
packet gains the hash, the cleaning scripts and each row's Split part, and holds no business data.

## D06 - Which models

Every model on the shown Leaderboard or scored on Confirmation, and any other by name. A model with
the Toolbox's own fitting carries a short copy of that code. Weights that hold Training values, such
as kNN's, stay in the Study. (As recommended.)

## D07 - The name

**Replay script**: a standalone file that makes one model and its scores again without the Toolbox.
(As recommended.) It enters `CONTEXT.md` with the first build ticket, so the glossary doesn't name
what the Toolbox can't do yet.

## D08 - Reproduction has no failure option

The user: "there is no failure option fr reproduction. integrity in reporting and where and how
numbers are created is essential."

- Every model D06 names must replay. A script that says it couldn't isn't an answer, which
  supersedes the recommendation put in Q8. A feature or model that can't be replayed is fixed.
- A mismatch still stops the script, loudly. It is a fault to fix, never a caveat to print.
- A published number can be traced to where and how it was made.
- A script holds only its own model's steps and reads from top to bottom. (As recommended.)

## D09 - A replay matches on any computer

The user, 2026-12-23: "any computer. need to fix seeds."

- Every random draw has a fixed, recorded seed.
- [05](research/05-replayable-exports.md) and [07](research/07-can-every-model-replay.md) show that a
  seed alone doesn't reach this: a library can draw or fit another way from the same seed, and a loose
  solver stops elsewhere on another processor. So a run also records what was drawn, or draws by a rule
  of the Toolbox's own, and the four fits and features 07 names are mended.
- What is still to be shown: the newest libraries, Linux and a real other processor.

## D10 - Published numbers may change once for it

The user, 2026-12-23: "sure", to changing them once, all in 0.6, each named in `CHANGES.md`: exact
quantile fits, no TF-IDF component that is only rounding noise, a tighter linear SVM solver, made
features rounded, and interval draws that a new numpy can't change.

## D11 - A run saves the versions it ran on, and a replay uses them

The user, 2026-12-23: "save the runtime versions somehow to preserve and replicate the numbers".

- Every run saves, for every model, the versions it ran on: Python, each library, the matrix library and
  the processor code it chose, the threads, and the system. Today only some Model cards name versions.
- The packet holds them twice: in the trace, for the script to check, and as a `requirements` file of
  exact pins, for a person to build the same environment where packages can be had.
- A Replay script compares its versions with the run's before it fits, and names each difference.
- Saved versions don't replace D09's recorded choices. The work computer is offline and managed, so an
  old version may not be there to go back to. The saved weights and recorded choices are what hold then.
- How much a refit must match under other versions is [13](issues/13-tracing-every-number.md)'s.

## D12 - `threadpoolctl` is approved

The user, 2026-12-23: "yes, add threadpoolctl". The Toolbox may import it for one purpose: to record the
matrix library, the processor code it chose and the threads (D11). scikit-learn already installs it. It
is optional: where it is missing, the run says so and carries on. The build ticket for D11 adds it to
`tools/toolbox_registry.py` and settles its pins in the requirements files.

## D13 - The Toolbox marks suspicious data and never repairs it

The user, 2026-12-24: "I would prefer that level of data cleaning to be out of the toolbox because there are so
many rules eg when it's safe to lowercase. Don't let assumptions make their way in to data integrity, but you're
free to Mark suspicious activity for the user."

- Keys match exactly as written. The Toolbox marks keys that look written two ways, datasets that look like two
  processes mixed, and keys that look reused, with the evidence. It proposes no repair and no split.
- The repair is the user's, in a cleaning script. This replaces 03's advice to propose one.

## D14 - The baseline is the Target's own shares

The user, 2026-12-24: "Two options for a target that's split 70/30 means the baseline for the first option is 70
because that's a random guess."

- `fit_baseline` does this today: each class's share of Training. For a number Target it is Training's median.
- A model beats it by its average miss, or log loss for classes, in place of the median miss (06). The build
  ticket first measures false finds on small data, and corrects for how many models are compared.

## D15 - What the search may refuse

The user, 2026-12-24: "All else as you said", to these three.

- **Interactions.** The main-effect rule goes. A pair still needs proof on Validation, and a pair that has it
  always reaches the models.
- **The Target gate** is a warning, and the search runs anyway.
- **Predictor lists** keep today's rule: a switch only where the new list is shown to be better.

## D16 - Models read every Node's raw columns

The user, 2026-12-24, "all else as you said" to: join each Node's raw columns onto the Target's rows, and show in the
Report how much each Node adds in turn. The relay the user pictured, a Node's prediction as the next Node's
Predictor, is what the Report's view keeps; as a model input it lost the pairs raw columns kept (06).

## D17 - A table with no dates stays out until its values are said to be fixed

As recommended, 2026-12-24. Its values could have changed after the outcome.

## D18 - Effects tests every pair the timing allows, and leads with the user's graph

As recommended, 2026-12-24. Every pair tried is counted in the correction. Where data and graph disagree, the graph's
estimate comes first, the data's beside it, with a question. The Toolbox never edits the graph.

## D19 - Another environment is a warning, and close enough is good enough there

The user, 2026-12-24: "provide a warning and move on. I don't want to break a verification script because a version is
inaccessibe because of safety issues. If the code is correct, it should be close enough. don't plan for everything, the
code is to et an anayst verify and communicate findings in a confirmed environment without reading the entire toolbox
code. Close enough in that case is good enough."

This supersedes parts of D08, D09 and D10:

- **In the run's own environment** a Replay script must match within the tolerance, and a mismatch stops it (D08).
- **In any other**, it names the versions that differ, carries on to the end, and prints published and reproduced
  numbers side by side with the largest difference. A difference is a warning, never an error. The same goes for the
  script that predicts from saved weights.
- A changed Raw data file isn't a version difference: the script still stops on its hash.
- D09's "any computer" is met by close enough. A run records seeds and versions, not what a library chose inside
  itself: no bin numbers, no SMOTE draws. No tests on other processors.
- D10 shrinks to the two that are faults on any computer: quantile fits that stop short of the answer, and a
  TF-IDF component that is only rounding noise. The solver's tighter stop, rounding of made features and new
  interval draws are dropped, so intervals keep their published numbers.

## D20 - Every run proves its scripts before it publishes

**Replaced by D26, 2026-12-25.**

As recommended, 2026-12-24. The run executes each Replay script in its own environment. Where one doesn't match,
that model's numbers aren't published. The cost is measured by its build ticket.

## D21 - A Replay script reports and never refuses

The user, 2026-12-24: "warn on different data too. be honest but don't demand compliance in the replication script".

This supersedes what D05, D08 and D19 say about a script stopping. A changed Raw data file, other versions and a
number outside the tolerance are each a warning. The script runs to the end and says plainly what differed.

- **Honest:** it opens with what differs from the run (data, versions) and closes with every published number beside the
  reproduced one, the largest difference, and one verdict: matches, or doesn't match, with what differed. It never says
  "matches" of other data without saying that the data differ, and never guesses which difference caused a gap.
- It ends early only where it can't go on, such as a column that isn't there, and says which.
- (Replaced by D26.) **The Toolbox's own check stays strict** (D20): the run reads the script's result, and a mismatch there keeps that
  model's numbers out of the Report. That holds the Toolbox to its numbers, not the analyst.

## D22 - A lost Raw data file

The user, 2026-12-24: "I may lose a csv file, after all". By the maintainer, under D21:

- The script starts from the Study's Clean dataset instead, whose `.npy` columns numpy opens without the Toolbox. It
  still makes the features, fits and scores, and says that the file is gone and that the cleaning wasn't checked.
- With the Clean dataset gone too, it can't rebuild the model. It names what is missing and what it couldn't check,
  shows the published numbers as published and not reproduced, and gives no verdict of a match.

## D23 - The topics left open join 0.6

The user, 2026-12-24, shown what had no ticket: "Write a ticket and add the other topics to .6". How each is met is the
maintainer's choice, in its ticket:

- the Search plan and the search read one budget (31); effects reads its Nodes through 16's links (32); the order of a
  Unit's events is measured, then built only if it helps (33); Replay scripts for the other Workflows (34, 35);
- the Run plan asks when a Predictor became known (36). This is the separate decision that 0.5's D32 was kept for;
- leftover test-time trials (37), the speeds on an idle computer (38), and v1's open findings (39).
- **A Study made before 0.6** gets no Replay script until explore is run again (24).

Two checked and found already done: explore's Segments by Period, and p-values in the Report's claims.

## D24 - The overlay ships, and prototypes are made one way

The user, 2026-12-24: "Add a ticket that standardizes my prototype asks. I think the overlay option should be a standard
option for the report. For development, you'll read the feedback and design. For business users, the overlay gives them
the means to make notes."

By the maintainer: it is on unless the Run file turns it off, a reader's notes never change the Report's files, and
development uses the same overlay (40). When the rest is built, the user gets an explore and a describe Report on the
same data (41).

## D25 - Yes/no Targets are judged by a stricter AUC

The user, 2026-12-25: "yes", to ticket 15's measurement on 1,110 yes/no Studies. This changes D14 for yes/no Targets.

- A model for a yes/no Target beats the baseline by AUC, with the interval corrected for every fit compared. Against
  log loss it missed 80 of 300 real relations in place of 163, and picked a model on 29 of 810 noise Studies in place
  of 13.
- Where the picked model's chances look no better than the baseline's, the Report warns: rank rows by them, and don't
  read them as probabilities.
- Number Targets keep the average miss, and Targets of several classes keep log loss, with no correction.

## D26 - A script is built from a recipe, and checked here

The user, 2026-12-25: "I don't want the toolbox to check its own python because it won't be able to fix it if there's a
probem. I want to make sure the steps to buid the python are deterministic here while it can be checked and then just run
it to build scripts. The idea I thought of is that functions and parameters can be rebuilt from some sort of json config
file that the toolbox can parse."

This replaces D20, and what D21 says of the Toolbox's own check.

- **The recipe.** A run writes one JSON file for each model: its steps in order, each naming a function and giving its
  parameters, and the published numbers. It holds no row of the data.
- **The builder** reads a recipe and writes the script, from a fixed set of functions that ship with the Toolbox. It
  reads nothing else, so the same recipe always gives the same script, byte for byte, on any computer. A script can be
  built again later from its recipe, without the run.
- **Checked here, not there.** Our tests build and run the scripts of every kind of step and model, in a Python of their
  own without the Toolbox. A step with no function fails our tests. The Toolbox itself starts no process.
- **What a run says.** It never claims that a script matched. The Report says that the script is how to check the
  number, and the script gives its own verdict when the analyst runs it (D21).
- The approval for a separate Python process is for the repo's tests alone.

## D27 - Models pick their scaling, and features are made from scaled columns

The user, 2026-12-25: "Add the ticket to .6 to let the models pick their scaling and normalization based on needs. I also
want feature engineering to use scaled and normalized features in the engineered features sweep."

By the maintainer (42): the choices are today's scaling, one that resists extreme values, and normalizing skewed columns
first. Each is judged on Validation, and a model that scale can't change spends no fit on it.

## D28 - Ratios, and the test data behind 0.6

The user, 2026-12-25: "We may be missing something by creating ratios between raw numbers sampled from different
distributions. This may be l have been missed in the testing so far because of naive choices of models to sample from."

Checked the same day, and so: 06, 14 and 15 drew every number Predictor from one bell curve around 0, which offers no
ratio at all. 43 builds data with real shapes, measures the forms a ratio can take, and measures 0.6's rules again. A rule
that doesn't hold comes back to the user.

On a zero below the line, the user, the same day: "Ratios can have a wrapped if clause about dividing by 0. Use a number
very close to 0 instead." So the ratio is made with a tiny number in the zero's place, and no pair is dropped for one.

## D29 - The transform funnel waits for 0.7

The user, 2026-12-25: "I think tightening up our transform funnel may be better served by another version so address the
scaling issues we mentioned and let's not get too carried away. Finish your tests and another other ticket made on this. If
your tests show an easy ticket, add it, but, if not, add it to the .7 handoff notes".

- 42 stays, for scaling alone: how each model scales, and features the sweep already makes, from scaled columns. No new
  kind of feature.
- 43 finishes its measuring. Of what it finds, only a small, safe change is built in 0.6. The rest goes to
  [0.7's notes](../eda-helper-v0.7/handoff-notes.md), with its figures.

## D30 - A Replay script is two files

The user, 2026-12-25, on reading the first one: "make it two separate files so the script is legible".

- **The script,** about 150 lines: what it is, the imports, `make_again` with its numbered steps, and one call that runs it.
  Nothing else.
- **The functions file** beside it, one for each script and named for it: the functions that script calls, the published
  numbers, the versions, and the comparison with its verdict. Its first lines say to keep it beside the script and that
  a reader can skip it.
- The recipe still builds both, byte for byte. If the functions file is missing, Python's own message names it, and the
  packet's README says why. The scripts that predict new rows (26) and those of the other Workflows take the same shape.

## D31 - One log of every decision, in a submodule of its own

The user, 2026-12-25: "I think it would help the operation to produce the replay script to have a csv log of model
decisions and workflow decisions to reference and interpret and parse in to a replay script builder. this also helps
honesty down the line to have a log of decisions made during the run. You'll need to create a logging dictionary of action
types, identifiers, etc. an html that parses the file could also add value to the report and the copilot helper can
interpret the lifecycle of a run or a particullar model identifer." And: "I like the idea of bulking up the Decisions and
trace files in to their own submodule".

- 44 writes the log and its dictionary, moves the Lineage and the trace beside it, and has the script's builder read it.
  45 is the page and the Copilot file.
- **One record, not two.** The recipe (D26) is made from the log, so the two can't disagree. `Decision` keeps its meaning,
  the person's answer to a Proposal; the log holds those and the Toolbox's own choices, and says who made each.
- 25's first part finishes as it is. Its second part, and 26, 27, 34 and 35, are built on the log.

## D32 - The ratio's guard moves to 0.7 too

The user, 2026-12-25, asked whether its rule had to be settled now: "does this rule need to be settled now or can we shift
it to .7?", and to moving it, "sure". 43 closes with its measurements and its generator. 42 leaves ratios as they are.

## D33 - A same-day row is read, with a warning

Where a linked row and the outcome hold the same date and one has no hour, the order isn't known. The user, 2026-12-25: "go
with the warn. Creating datasets is so combinatorialy and business logic dependent that the toolbox can assume the dataset I
gave it has what I'm looking for".

- Effects and explore read the row and warn, with how many rows rest on it. 32 builds it, in place of 17's strict rule.
- A row that a date or an hour shows to be later than the outcome is still never read.
- The wider rule: where the data can't settle a doubt, the Toolbox takes the dataset as meant, and says so.

## D34 - What 42 builds of scaling

Measured on 453 made Studies under rules written first. The user asked for models to pick their scaling and for features made
from scaled columns (D27), and not to "get too carried away" (D29), so only what gains is built.

- **Built:** a model may straighten its skewed columns before it scales them, where that is shown better (+0.20 points on the
  best model, 0.06 to 0.36); and pairs of columns are offered from raw and from straightened columns (+1.24, 0.77 to 1.72).
- **Left to 0.7:** scaling that resists extreme values, splines and group means from scaled columns, and each model's own
  choice of the simple made features. None made the best model better.

## D35 - The faults the source check found are mended in 0.6

By the maintainer, 2026-12-27. Reading the sources behind 35 guide entries found six published numbers that are wrong against them,
Cox's predicted shares the worst. 0.6 writes scripts that make those numbers again, so a wrong number would be copied into every
one: [46](issues/46-faults-the-source-check-found.md) mends them before the guides, the Reports for the user and the timing.
