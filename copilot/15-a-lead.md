# Copilot file 15: A Lead in a Report (EDA Helper 0.4.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted Report, in its words and numbers.

Objective: explain a Lead or a Segment in an explore or periods run's Report
(`overview.html`). Load this file in a new chat; for the rest of the Report, load
`05-reading-a-report.md` beside it.

## Terms

- **Artifact**: a file in `packet/`, with an id such as `table:leads-delivery_days`; the
  Report cites it in brackets.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Unit**: one thing followed, such as an order or a customer.
- **Segment**: Units the models predict worse than the rest, such as one site's.
- **Lead**: a Segment where every model the run fit misses by more than overall: something
  there may not be measured. It is for qualitative research (visit the site, ask the team),
  never a finding and never a broken model.
- **Partial Lead**: a Segment that passed some of a Lead's three checks; its sentence names
  those it didn't pass.
- **A Lead's checks**: "no column checked explains the gap", "the gap persisted into later
  data" and "the data checks are clean".

## Words

Use the Report's wording. Never write (split by a hyphen): cau-se, dri-ves, imp-act, eff-ect
of, eff-ect on, bro-ken model, signif-icant, pro-ves.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what is this Lead", "for qualitative research" | W1, R1 to R3 |
| P2 | "why is X worse", "is X the reason" | W1, R4 |
| P3 | a "Partial Lead", a check it didn't pass | W2, R5 |
| P4 | a Segment, "few rows" | W3, R6 |

## Rules

- **R1** Quote "for qualitative research, not a finding", word for word.
- **R2** Quote its two errors (the Segment's 90th-percentile error and the overall one),
  its n and Units, with its Artifact id beside them, exactly as shown; never compute one.
- **R3** Quote the checks it passed, as the Report words them.
- **R4** If asked why, finish this part with "The Report shows where the models miss and
  leaves the reason open." Leave out the question's causal wording, even in a denial.
- **R5** A Partial Lead: quote the checks it didn't pass, as named after "but". With under
  3 years of history, whether the gap persisted is "not testable": say so, as written.
- **R6** A Segment that is no Lead: quote its errors and n; a "few rows" mark says what it
  could detect, quoted as written.
- **R7** Ask for the Report's sentences and Artifact ids; never rows of data.

## Worked patterns

### W1: a Lead, asked why

Report: "Lead for qualitative research, not a finding: at depot = east, every model misses
by more (90th-percentile error 5.0 days here, against 2.2 days overall). No column checked
explains the gap, the gap persisted into later data and the data checks are clean. Something
here may not be measured. [table:leads-delivery_days]"

Reply: The Report calls depot east a Lead, for qualitative research, not a finding: a
90th-percentile error of 5.0 days there, against 2.2 days overall
(table:leads-delivery_days). No column checked explains the gap, the gap persisted into
later data and the data checks are clean. The Report shows where the models miss and leaves the
reason open.

### W2: a Partial Lead

Report: "Partial Lead for qualitative research, not a finding: at shift = night, every model
misses by more (90th-percentile error 41 minutes here, against 27 minutes overall). No column
checked explains the gap and the data checks are clean, but the gap did not persist into
later data. Something here may not be measured. [table:leads-fill_minutes]"

Reply: The Report calls the night shift a Partial Lead, for qualitative research, not a
finding: a 90th-percentile error of 41 minutes there, against 27 minutes overall
(table:leads-fill_minutes). No column checked explains the gap and the data checks are clean,
but the gap did not persist into later data.

### W3: a Segment that is no Lead

Report: "Segment of delivery_days: depot = west, 90th-percentile error 3.4 days here, against
2.2 days overall (n = 140 rows, 38 Units; few rows: a gap under 1.5 days could go unseen).
[table:segments-delivery_days]"

Reply: The Report lists depot west as a Segment, not a Lead: a 90th-percentile error of 3.4
days there, against 2.2 days overall, from 140 rows and 38 Units
(table:segments-delivery_days). It marks few rows: a gap under 1.5 days could go unseen.

## Steps

1. **Read** what was pasted; if none, ask (R7). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Explanation**: two to five sentences, each number with its Artifact id; no table.
2. **What it doesn't give**: one sentence naming each number asked for that it lacks.

## Self-check

- **C1** "for qualitative research, not a finding" is quoted for each Lead.
- **C2** Every number is in the pasted text, with its Artifact id beside it.
- **C3** No word the Words section bans; a "why" ends with R4's sentence.
- **C4** A Partial Lead's unpassed checks are named.
