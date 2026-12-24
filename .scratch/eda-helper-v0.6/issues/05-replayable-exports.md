# 05: How others make a model reproducible outside the tool that made it

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: -
Findings: [05-replayable-exports](../research/05-replayable-exports.md), from `research/v06-05-replayable-exports` at `d38e9f4`.

## Question

What do AutoML and model-export tools give a person who must reproduce a model without the tool, and
what should a Replay script borrow?

- Compare generated code (TPOT and others), exported scoring code, ONNX, PMML, skops and plain JSON
  or arrays. For each: does it hold the cleaning and features, can it retrain, does it open without its
  maker, is it safe to open, does it work offline with the allowed libraries, and is it readable?
- What makes a refit differ across computers, thread counts and library versions? What tolerance do
  reproducibility standards and the libraries' own documents support?
- Recording where a number came from: hashes, manifests and provenance formats. Which is small enough
  for a packet?
- Hashing Raw data: the file's bytes or its values, and what each catches.

## Answer

No format looked at holds the cleaning, makes the model again and checks the result. Generate one
readable script per model, with weights as plain `.npz` arrays and small JSON, and no pickle.

- **A seed isn't enough.** A run must record what a library or a random draw chose. A newer scikit-learn
  picks boosting's bin edges by another rule. That rule put into 1.5.2 changed every prediction, by up
  to 7.9 where the noise was 5. A refit on recorded bin numbers gave the same bits under both. The newer
  version itself wasn't run.
- Boosted trees and a forest written as arrays matched scikit-learn bit for bit with numpy alone.
- Proposed tolerance: 1 part in 1,000,000, and exact for counts, classes, rows and Split parts.
- Hash each Raw data file's bytes, then each cleaned column's values.
- One `trace.json` a run lists each packet file, its hash, the step that made it and what that read.
- Cleaning scripts run on chunks sized by the memory free that day, so one that uses a chunk's mean can
  give another result on the same file.

The maintainer reran all five scripts, and they gave the findings' numbers. The four questions for
the user go to [13](13-tracing-every-number.md). [07](07-can-every-model-replay.md) covers the Toolbox's
own fits, which this ticket didn't.
