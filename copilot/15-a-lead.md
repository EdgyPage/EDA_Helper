# Copilot file 15: A Lead in a Report (EDA Helper 0.6.0)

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
- **Segment**: a group of rows analysed on its own, such as one site's orders.
- **Lead**: a place for qualitative research (visit the site, ask the team), never a
  finding and never a broken model. One kind is a shared gap where all models with
  Segment tables miss by measurably more than overall (for yes/no, more than their chances give). Something there may not be measured.
- **Leaderboard**: models ranked on Validation, the rows used to compare them. Explore
  makes Segment tables for the first five models on each Leaderboard, or all if fewer.
  Each class has its own ranking. A Lead from a shared gap needs at least two models.
  Its errors come from the Validation Leaderboard winner. A periods run checks all
  the models it fits for the Target. The Report names each Segment's best model from
  those with Segment tables only.
- **Interaction Lead**: a separate check in explore, possible without a shared gap.
  Adding interactions reduces one model's median miss in the Segment and closes at
  least half its gap with the overall median miss.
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
| P1 | a Lead from a shared gap | W1, R1 to R3 |
| P2 | "why is X worse", "is X the reason" | Add R4 to the matching pattern |
| P3 | a "Partial Lead", a check it didn't pass | W2, R1 to R3 and R5 |
| P4 | a Segment, "few rows" | W3, R6 |
| P5 | an interaction Lead, "with and without interactions" | W4, R1 to R3 |

## Rules

- **R1** Quote "for qualitative research, not a finding", word for word.
- **R2** Quote only numbers shown, with the Artifact id beside them. Never compute one.
  - For a shared gap, quote the Segment's 90th-percentile error and the overall one,
    its n and Units.
  - For an interaction Lead, quote the median miss without interactions and then with
    interactions on the same Validation rows.
- **R3** Say which models the Lead covers, as the Report says it. For a shared gap,
  quote the checks it passed.
- **R4** If asked why, finish this part with "The Report shows where the models miss and
  leaves the reason open." Leave out the question's causal wording, even in a denial.
- **R5** A Partial Lead: quote the checks it didn't pass, as named after "but". With under
  3 years of history, whether the gap persisted is "not testable": say so, as written.
- **R6** A Segment that is no Lead: quote its errors and n; a "few rows" mark says what it
  could detect, quoted as written.
- **R7** Ask for the Report's sentences and Artifact ids; never rows of data.

## Worked patterns

### W1: a Lead from a shared gap, asked why

Report: "Lead for qualitative research, not a finding: at depot = east, the 5 models with
Segment tables each miss by more. The errors shown are for the Validation Leaderboard winner
(90th-percentile error 5.1 days here, against 2.2 days overall). No column checked explains
the gap, it persisted into later data, and the data checks are clean.
Something here may not be measured. n = 240 Validation rows, from 72 Units.
[table:leads-delivery_days]"

Reply: The Report calls depot east a Lead for qualitative research, not a finding. All 5
models with Segment tables miss by more there (table:leads-delivery_days). On 240 Validation
rows from 72 Units, the Validation Leaderboard winner's 90th-percentile error is 5.1 days
there, against 2.2 days overall (table:leads-delivery_days). No column checked explains the
gap, it persisted into later data, and the data checks are clean. The Report shows where the
models miss and leaves the reason open.

### W2: a Partial Lead

Report: "Lead that didn't pass every check, for qualitative research, not a finding: at
shift = night, the 2 models with Segment tables each miss by more. The errors shown are for the
Validation Leaderboard winner (90th-percentile error 41 minutes here, against 27 minutes
overall). No column checked explains the gap and the data checks are clean, but the gap
did not persist into later data. Something here may not be measured. n = 180 Validation
rows, from 60 Units. [table:leads-fill_minutes]"

Reply: The Report calls the night shift a Partial Lead for qualitative research, not a
finding. Both models with Segment tables miss by more (table:leads-fill_minutes). On 180
Validation rows from 60 Units, the Validation Leaderboard winner's 90th-percentile error
is 41 minutes there, against 27 minutes overall (table:leads-fill_minutes). No column
checked explains the gap and the data checks are clean, but the gap did not persist into
later data.

### W3: a Segment that is no Lead

Report: "Segment of delivery_days: depot = west, 90th-percentile error 3.4 days here, against
2.2 days overall (n = 140 rows, 38 Units; few rows: a gap under 1.5 days could go unseen).
[table:segments-delivery_days]"

Reply: The Report lists depot west as a Segment, not a Lead: a 90th-percentile error of 3.4
days there, against 2.2 days overall, from 140 rows and 38 Units
(table:segments-delivery_days). It marks few rows: a gap under 1.5 days could go unseen.

### W4: an interaction Lead

Report excerpts: "A Lead is a place for qualitative research, not a finding."
"Interaction Leads use a separate check. The same Validation rows scored by ols (full)
and ols (with interactions)."
"Lead for site = north. This Segment's misses were smaller when the model
included the interaction features for staff and site. The median miss went from
12 minutes to 5 minutes on the same Validation rows, a decrease of 7 minutes
(95% paired Unit interval 4 to 9 minutes). It was picked from 31 Segments, so expect
less of a decrease on new rows. Check how those Predictors vary together
in this Segment. [table:interaction-segments-fill_minutes]"

Reply: The Report calls site north a Lead for qualitative research, not a finding.
On the same Validation rows, the median miss went from 12 minutes for ols (full) to
5 minutes for ols (with interactions) (table:interaction-segments-fill_minutes).
It was picked from 31 Segments, so expect less of a decrease on new rows.
It suggests checking how staff and site vary together there.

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
