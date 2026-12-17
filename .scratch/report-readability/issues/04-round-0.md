# Round 0: the personas on today's Reports

Type: research
Status: open
Blocked by: 03

## Question

Where does today's Report lose each persona, and what would each persona's view have to show,
fold or reorder to keep them?

## How

- `brief r0` on the frozen baseline; spawn the nine `report-reader` agents it prints (three
  personas on three Reports), on Haiku; `collect r0`; `score r0`.
- `mark --comments` the baseline with the round's comments into
  `Prototype/report-readability/r0/`, so the user can read them beside their own.
- From the scorecard and the comments, write each persona's recommendations: what its view
  shows open, folds, moves first, and which shared Headlines need plainer words
  ([D17](../decisions.md#d17---one-page-three-report-views)). Recommendations follow the
  comments: count, quote, and name the page and element.

## Outputs

- `.scratch/report-readability/reports/r0.md`: the scorecard, the comments by kind and page,
  and the three personas' recommendations.
- The marked-up copy, with a row in the log's Prototype pages table.
- A `D..` entry in the log for any decision the round forces (a task found unfair, a persona's
  brief changed). A brief or task changed after round 0 means round 0 runs again.

## Answer

## Comments
