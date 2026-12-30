# Copilot file 30: More on what a run's log holds (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted rows, in their words and numbers.

Objective: explain the rows of a forecast, a periods or a describe run's log, and say what each of
these logs leaves out. Load this file with `28-the-run-log.md`, which gives the log's columns, who
decided a row and the rows a later one replaces. For the other kinds of run, load
`29-what-a-log-holds.md`. To write one of these runs, or read its Report, load
`13-a-forecast-run.md`, `22-a-periods-run-file.md` or `11-describe-and-comparing-runs.md`.

## Terms

- **Series**: a measure's value week by week, one for each level of the Grouping column.
- **Seasonal naive**: the forecast that repeats the same week a year before.
- **Validation part**, **Confirmation part**: in a forecast, weeks held out: the first to choose the
  method, the last to check it once.
- **Period**: a stretch of time in which the Predictors keep much the same values. **Segment**: a
  group whose rows are searched apart.
- **Lead**: a group every model misses by more than overall: something to ask people about, never a
  finding.
- **AIC**: a score of how well a distribution fits. Lower is better, only against the others tried.
- **Headline pair**: one of the strongest pairs of columns found, which a describe Report leads with as
  its Principal findings. It is strong only where all of its interval is 0.5 or more from 0.
- **Interval**: the range the data allow for a number, at a stated confidence level.

Any other word is defined in `17-what-a-word-means.md`.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | forecast: "why this method", "why not STL" | W1, R3 |
| P2 | forecast: "which weeks were held out", "how good is it" | R2, R4 |
| P3 | forecast: "what does it expect", "how wide is it" | R5 |
| P4 | periods: "how many Periods", "are they real" | W2, R7, R8 |
| P5 | periods: "why was nothing searched" | R6 |
| P6 | periods: "what changed", "why isn't this site a Lead" | R9, R10 |
| P7 | describe: "which distribution fits" | W3, R12 |
| P8 | describe: "why isn't this pair a Headline pair" | W4, R13, R14 |
| P9 | an answer no row holds | R1, R11, R15 |

## Rules

- **R1** forecast: the log doesn't hold each week's value, the weeks ahead after the first or the
  numbers fitted inside a method. The Report has the weeks.
- **R2** `series_built`: `parts` gives the first and last week of each part, so which weeks were held
  out; `read_as_other` names the levels read together as one series. `unit_key`
  is the data's Unit key, which no forecast reads: the Replay script tells by it which newer rows the
  run already has.
- **R3** `forecast_method_kept`: `kept` is the method and `scores` the error of each one tried, `mae` in
  the measure's own units. Another method is kept only where it beats seasonal naive and the weeks
  show a pattern, a `pattern_p_value` below 0.05 (the row lacks
  that line, so give the p-value and the `reason` alone). So a kept seasonal naive can have a higher error than
  another method: quote the `reason`. `left_out` says why a method wasn't tried.
- **R4** `forecast_scored`: the kept method's error on the Confirmation weeks, and how many of those
  `weeks` fell `inside_80` and `inside_95`, its two intervals. Under 20 weeks, those counts can't show
  whether an interval holds its share.
- **R5** `forecast_made`: `first_week_ahead` has the forecast with its intervals. `interval_multiples`
  says how many standard errors each reaches, from how far the method missed before. With few
  Validation weeks the two can be nearly equal, and far off: say how many weeks the `reason` gives.
- **R6** `periods_not_searched`: too few weeks, so the rows are taken as one Period. It doesn't show
  that nothing changed.
- **R7** `period_count_chosen`: `count` Periods were found, and `first_steps` says where each begins. Those
  in `uncertain_first_steps` could begin at another time. Finding them doesn't make them real: R8
  does.
- **R8** `periods_tested`: `kept` says whether they were kept, and `p_value` how often shuffled weeks look as
  clear, the data's own order counted as one: 0 of 199 shuffles gives 0.005. Where `kind` is timeline
  and `kept` is false, the rows are taken as one Period. For another `kind`, `kept` false says nothing
  of the timeline's Periods. Where `tested` is false there was no test, even if `kept` is true:
  `exploratory_only` true means they were seen in only two years and never tested.
- **R9** `period_change_measured`: give `estimate`, `low` to `high`, and the two Periods. Where `label` says
  in-sample, say that the same weeks found the Periods, so the change looks larger than it would
  on new data.
- **R10** `lead_offered` and `lead_left_out`: quote the `reason`. For "measurably more", give
  `large_miss_share` with `low` to `high`, beside `large_miss_share_overall`. A Partial Lead is one with a check in
  `not_passed`: it didn't pass, or couldn't be made. `leads_not_sought` says why no group could be
  one.
- **R11** periods: the log doesn't hold how far apart the weeks are, each week's values, or the models
  fitted to find the Leads. The Report has the first two.
- **R12** `distribution_chosen`: `kept` had the lowest AIC of those tried, which can still fit badly. Send
  the person to the Report's graph of it. `not_fitted` says why others weren't tried.
- **R13** `pairs_ranked`: pairs are ranked by strength, never by p-value. `left_out` says why a column is in
  no pair.
- **R14** `headline_chosen` is a pair the Report leads with. Give its `estimate` and `low` to `high`: it
  can be weak, and its interval can reach 0: use the `reason`'s own word for how strong it is. A
  perfect pair often means one column is made from the other or says the same thing. `headline_left_out` is a stronger pair that
  isn't: most often its columns were made one from the other, so its strength says little new.
- **R15** describe: the log doesn't hold missing values, quantiles, a category's levels, every pair's
  strength, the adjusted graph's links or any word of a text. Look in the Report.

## Worked patterns

### W1: forecast, the method

Row: "6, forecast_method_kept, revenue, series north, kept seasonal naive, scores seasonal naive mae
2.1, ETS mae 1.2, pattern_p_value 0.36, table:forecast-methods-revenue-north".

Reply: ETS missed by less over the Validation weeks, 1.2 against 2.1, but the test didn't show a
pattern in the weeks (p-value 0.36), which doesn't show that there is none. So seasonal naive, the reference, is kept (row 6,
table:forecast-methods-revenue-north).

### W2: periods, not kept

Rows: "9, period_count_chosen, staffing, count 4", "12, periods_tested, staffing, kind timeline, kept
false, p_value 0.41, test:timeline-staffing".

Reply: The search found 4 Periods, but the test didn't keep them: shuffled weeks often look as clear
(p-value 0.41). So these rows are taken as one Period (row 12, test:timeline-staffing).

### W3: describe, a distribution

Row: "4, distribution_chosen, weight, kept lognormal, compared_with normal and gamma,
table:fits-weight".

Reply: Of the three tried, lognormal fits weight best, by AIC (row 4, table:fits-weight). That doesn't
show that it fits well: look at its graph in the Report.

### W4: describe, a pair left out

Row: "15, headline_left_out, first weight, second weight_squared, Its columns go together by how they
were made, table:associations".

Reply: The two are strong together since one was made from the other, so the Report doesn't lead
with them (row 15, table:associations).

## Steps

1. **Place.** Goal: the kind of run. Read it from the actions: `series_built` is a forecast's,
   `periods_searched` a periods run's and `columns_described` describe's. Done when known; go to 2.
2. **Match.** Goal: the rows. Match the question to a Patterns row, and leave out each row a later
   one replaces. Done when you have them, or know the log lacks them; go to 3.
3. **Check.** Goal: an honest answer. Check each Self-check line. Done when all hold; go to 4.
4. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, each with its row's number and Artifact id.
2. **Next**: only where a row is missing, its action, or the Report where the log never holds it.

## Self-check

- **C1** Every number, name and reason is in a pasted row.
- **C2** No Period is called real where `kept` is false, and no Lead a finding.
- **C3** No pair is said to show that one column sets the other.
