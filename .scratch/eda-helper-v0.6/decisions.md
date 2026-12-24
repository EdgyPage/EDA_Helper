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
