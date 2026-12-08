# Interactions in explore

Type: task
Status: resolved
Blocked by: 13, 19, 21, 22, G5, G19

Blocked by 19 for `segments.py` and 22 for `steps_explore.py`.

## What to build

13's screen and 21's features at work in explore, and where a Segment's story is an
interaction's.

- **In the models step** (D26 Q4, Q6, G19): the screen runs per `suite.interactions` (0 turns
  it off); the top candidates are made and tested; every candidate screened is in a Data packet
  table.
- **Kept features** (D26 Q6): each a Proposal, accepted by `accept_all`, that writes the
  feature into the Run file's `combinations` with its operation; how the search treats it is
  G5's. Lineage gets the step, the screen's rank, the Validation gain with its interval, the
  candidates table as its Artifact, and the Decision.
- **Claims**: each gain's claim carries its `ledger_id` (D47 Q10).
- **The Report's wording** (D26 Q7): business units first, inside the claim's interval and n:
  "At the north site, each extra item adds $14 to order_value, against $9 elsewhere (a
  difference of $5, 95% interval $3 to $7, on 200,000 Validation rows)"; never "drives" or
  "causes".
- **Segments meet interactions** (D26 Q8): the Segments step reads the best model with its kept
  interactions; each Segment's table gains its median miss without them beside its median miss
  with them; where the gap is larger than its interval, the Report says "this Segment's larger
  misses mostly go away once the interaction between site and items is in the model", and the
  Segment's Lead points to the interaction.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/segments.py`
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_segments.py`

## Implements

D26 Q4, Q6, Q7, Q8; D47 Q10 (interaction gains).

## Done when

- On a planted interaction, the Proposal writes the combination, a rerun makes the same
  column, and Lineage holds every entry above.
- A planted Segment whose misses come from the interaction gets the sentence and its Lead
  points to it.
- Scaling along candidates; memory flat as candidates double.
- `--full` (run time and Report size). The sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- The [beginner reader](../reports/28-beginner-reader.md) read the planted and standard
  synthetic outputs. The Report now names each operation, states when a comparison could
  not be fitted, explains what accepting a recipe saves and rebuilds, and describes the
  paired Validation Lead beside the all-model Leads. The common action instructions appear
  before the recipes. Changing the order of fields in the shared Proposal card was a
  nonblocking reader recommendation. Guide generation is handled by ticket 48.

- Tests phase covers Run-file serialization and Prepare warnings for fitted operations, plus
  the Explore models step's planted interaction, its Claim and ledger, and the runner's
  acceptance and replay of the saved combination. Four checks fail on the base at the missing
  schema or the absent interaction results.
- The saved interaction keeps its Training centers or tree branches in `parameters`. A
  categorical branch keeps the prepared category labels, so changes to their code order do
  not change the rule. The ordinary arithmetic product still multiplies the raw values.
  Prepare warns about combinations that need Training, and Explore makes them after the Split.
- The Models section shows the held-out slope difference in the Target's units for two
  levels selected on Training, with its own Unit-clustered interval and Validation row count.
  The paired prediction-gain interval and its Test ledger entry describe the separate
  change in prediction error. The best kept model with interactions supplies the paired Segment
  comparison, while the Validation ranking still determines the overall winner. For a
  yes/no Target a median miss compares the chance of yes with the observed 0 or 1.
- The breadth check also reproduced two Dashboard model-catalog fixture failures on the
  untouched `dbcd1e0` base. The four graph-model rows were already absent from the static
  fixtures for new-key refusals and model costs. The optional saved-parameters Dashboard
  contract passes.
- The Models step fits the comparison suite once, after preparing the shared model rows.
  When those rows change the plain tree inputs, it refits only the plain trees needed for
  the screen. The original evidence for an accepted recipe is kept in a separate packet
  table if it is unavailable from a later screen, including when screening is off.
- Serial `--full` interaction growth checks passed. The comparison took 1.81 times as long
  at 500,000 as at 250,000 total rows, with 16 Validation Units and two rules. At 250,000
  rows and 16 Validation Units, 20 rules took 2.00 times as long as 10, within the 2.5
  bound. The candidate-count peak guard passed, tracing 35.566 MiB at 10 rules and
  35.574 MiB at 20 (1.0002 times). The method holds row-wise scratch for the active
  candidate, plus small result records for the tested family.
- On the standard synthetic study after accepting ten interactions, a checkpoint-only
  Report rebuild reduced the original 5,883,192-byte page to 5,218,313 bytes (5 MiB cap:
  5,242,880 bytes). Every chart still draws its data, the 224 SVG and CSV graph files kept
  their hashes, and the Report honesty and chart contract checks passed.
- A separate run of the standard synthetic study completed through Confirmation. It accepted
  ten recipes and kept seven models that outranked their plain fits on Validation. Its
  accepted Models step took 441 seconds and peaked at 78 MiB of traced Python allocations.
  The finished Report was 5,167,015 bytes, then 5,167,375 bytes after the final wording and
  links were rebuilt from its Checkpoints.
- A regression holds the shared-row Models step to one suite fit. A second regression
  gives the plain and augmented models distinct identities and chooses the plain model
  overall. Confirmation still re-forms Segments using the augmented model recorded in the
  Validation Segment profile.
- Recomputing the interaction evidence from the standard study's saved model inputs and
  tree fits reproduced all 20 measured prediction gains and the accepted Proposal IDs.
  It added five Validation slope contrasts with their own Unit-clustered intervals and
  row counts. The rebuilt Report was 5,159,842 bytes with 224 verified packet graph hashes
  and clean Report honesty and chart checks.
