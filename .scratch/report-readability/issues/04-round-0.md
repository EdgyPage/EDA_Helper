# Round 0: the personas on today's Reports

Type: research
Status: resolved
Blocked by: 08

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

[r0.md](../reports/r0.md), with the scorecard [0.md](../reports/0.md) and the marked-up copy in
`Prototype/report-readability/r0/`.

Today's Report doesn't lose any persona: all 30 tasks were answered right, from the Evidence
view. It makes each one pay to find the answer. The ops manager opened 12,583 words for describe
and 47,855 for explore, because no overview holds a Principal finding it can act on. Every
persona stopped on the Analyst note placeholder and on words: Exploratory, Consistent,
Inapplicable, Completed, Split parts. Each view has to:

- **Brief:** show the Principal findings as one sentence each in floor words, a warning beside
  one in a plain line, and fold every table, interval and method.
- **Decide:** show each finding's interval, rows and whether it held on the Confirmation part
  side by side. A finding that failed to hold comes first.
- **Evidence:** keep everything open, put each section's result sentence before its caption,
  fold long captions and repeats, define terms where they first appear.

D28 sets the bar for later rounds: question comments at most 2, 3 and 4, with every task right.

## Comments

- The first nine personas ran ticket 02's `report-reader` brief, which this session had loaded
  before 08 changed it: they read only the message and answered every task "not found". Their
  answers were discarded and the round run again by general agents on Haiku, each given 08's
  brief as `brief.md` in the round's folder (D28). The report-reader agent can only read and
  write; these agents could run anything and were held to the round's folder by the brief alone.
  Each one reported reading only the message and the pages, and running nothing.
- For 05: before round 1, `review_output`'s text rendering puts a space after a badge and writes
  a link's target after its words (D28).
