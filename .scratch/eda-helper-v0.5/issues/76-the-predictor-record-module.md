# 76: The record of every Predictor, one module

Type: task
Status: open
Blocked by: 50, 69

## What to build

The part of [53](53-the-rounds-and-the-record.md) that stands alone, split out by the maintainer on
2026-12-23: `eda_helper/predictor_record.py`. It takes a Target's Training rows, every Predictor
offered, the pick's list, the grid's and mutual information's results, and what the fitted models'
importance showed, and returns one row for each Predictor, kept or not, in a frozen record.

- **Each row answers [D36](../decisions.md#d36---three-questions-in-one-table-in-model-selection)'s three questions apart:** how the Predictor
  related to the Target on its own; whether adding it to the others improved prediction, or that its
  own part was not isolated because whole lists differed; and which fitted models relied on it, with
  a fit that didn't use it, a measurement left out and an interval that left the answer open told
  apart, each naming its class or the whole Target.
- **Each Predictor left out of the pick's list gets one class** by 53's definitions, with its
  evidence: *noise*, *redundant* (with which, and r), *interaction-only* (with which, the
  interaction information and p) or *uncertain*. A missing measurement never makes a class of noise:
  the row says what was unavailable and the class is uncertain.
- **The interaction test** is 53's: the largest interaction information over every partner, on
  quartile bins of the Training rows, by `shuffle_test` with the Predictor alone shuffled, and
  Benjamini-Hochberg over the Target's family with `copies_for_family`. With a Unit key it follows
  the shuffle test's rules for Units, and says which kind of shuffle it used.
- Categories and one-hot blocks count as one Predictor; correlation between two Predictors that
  aren't both numbers uses the Toolbox's own association measure, named in the evidence.
- The module writes the short sentences the Report will show, so they are said one way.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no Workflow
imports it yet, so every Workflow is byte-equal by construction. No fit is made to fill a cell.
Every pair of many Predictors is a large table: bound its memory by blocks, state its cost, and give
it a scaling test in rows and in Predictors.

The research code is `research/27/discovery.py` and `interaction_probe.py` on
`research/27-noise-funnel` (read it with `git show`; port what holds, not its harness).

## Files

- A new `eda_helper/predictor_record.py`, registered in `tools/toolbox_registry.py`.
- `tests/toolbox/test_predictor_record.py`: 53's tests of the record (a near-copy pair is redundant
  with its partner named, an interaction-only pair interaction-only with its partner on more than
  five Predictors, noise is noise, every Predictor offered has a row, missing evidence is never
  noise, a seeded run repeats exactly), and its scaling test.
- The Statistics guide entries "interaction information" and "redundant Predictor", and the rebuilt
  guide.
- `CONTEXT.md` if a word is new, 53's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.
- The beginner reader has read the sentences and the guide entries, and its report is linked here.

## Comments
