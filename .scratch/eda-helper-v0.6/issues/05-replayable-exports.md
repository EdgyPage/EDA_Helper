# 05: How others make a model reproducible outside the tool that made it

Type: research
Label: wayfinder:research
Status: claimed
Blocked by: -
Findings: branch `research/v06-05-replayable-exports`, file `research/05-replayable-exports.md` beside this map.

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
