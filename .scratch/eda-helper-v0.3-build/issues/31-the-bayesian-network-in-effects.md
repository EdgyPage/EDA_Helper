# The Bayesian network in effects, and "what if"

Type: task
Status: resolved
Blocked by: 18, 27, G9

Blocked by 27 for `steps_effects.py` and `report_effects.py`.

## What to build

D21 Q6 and Q7 in effects: the Bayesian network fitted on each drawn graph, and the one kind of
"what if" it answers.

- **In effects once a graph exists** (Q6): 18's row fitted on each drawn graph, shown as G9
  settles.
- **"What if"** (Q7), asked as `effects.what_if: [{"node": "staffing", "value": 12}]`:
  - "if Node X were set to x for every Unit, the Target's mean (or rate) would be y", worded
    inside "If the drawn graph is right";
  - answered by passing a 10,000-Unit sample down the graph, Node by Node, each Unit drawing
    from its fitted regression, with a Unit-resampled interval;
  - a value of x outside the range Training saw gets a warning, and the answer is greyed;
  - questions about a single Unit are out.

## Files

- `eda_helper/bayesian_network.py` (the draw down the graph), `eda_helper/steps_effects.py`,
  `eda_helper/report_effects.py`
- `tests/toolbox/test_bayesian_network.py`, `test_steps_effects.py`, `test_report_effects.py`
- `docs/guide/what-if.md` (new)

## Implements

D21 Q6, Q7; G9.

## Done when

- On a planted linear graph, the "what if" mean matches the worked value inside its interval.
- A value outside Training's range is greyed with its warning.
- Scaling along Nodes; memory flat as Nodes double.
- `--full` (a whole Workflow's run and Report size). The sentences and the guide entry: the
  beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests first. The new network, Effects and Report checks failed for missing
  behavior. A planted chain has a worked mean of 8, and a value seen only on
  Validation must leave the answer unavailable. A separate yes/no scenario checks
  the 10,000-Unit cap on 11,996 eligible Training Units.
- Serial growth verification. With 2,000 Training Units and the regressions fitted
  before measuring, doubling a chain from 8 to 16 Nodes took 1.02 times as long.
  Python-traced peak allocation went from 0.255 to 0.253 MiB (0.99 times).
  The existing network fit took 1.88 times as long from 250,000 to 500,000 rows
  with four Nodes, and 2.15 times as long from four to eight Nodes at 75,000
  rows. The existing fit peak check passed at the same Node counts.
- Independent Spec and Standards reviews. The simulator follows arrow order even
  when the Nodes are listed out of order and checks observed Training support
  before excluding rows with missing parents. Added regression tests for both.
  Stated memory includes prediction and draw arrays and takes the largest graph
  fit. The step releases each graph's fit and columns before starting the next
  graph and retains only scalar scenario provenance. The existing Effects tests
  now select Node Effects tables explicitly for assertions about their claims.
- [Beginner reader](../reports/31-beginner-reader.md). Clarified how to read the
  Validation score, what varies in the interval, and how Training determines
  the number of simulated Units. The new Guide source is ready for generation
  with the other entries.
- Verification. The focused Effects, Bayesian network, Report and repository checks
  passed all 774 cases. The three separate scaling checks passed. The six Example
  Effects checks passed, including Report honesty, size, evidence links, per-step
  memory and checkpoint rebuilding. The Example Effects Report was 241,307 bytes.
  The larger of the two planted Effects Reports with what-if questions was 598,313
  bytes, about 11% of the 5 MiB budget. The wide-study process peak check needs
  the Linux CI job.
- For CHANGES.md: Effects gives each drawn graph a Bayesian network Validation
  score and Model card, plus conditional Target estimates and intervals for
  supported what-if settings.
