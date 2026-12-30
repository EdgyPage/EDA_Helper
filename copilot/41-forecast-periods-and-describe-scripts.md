# Copilot file 41: The scripts of a forecast, periods or describe run (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: say what the Replay script of a forecast, a periods or a describe run makes again and what it leaves out, and forecast on from newer weeks with a forecast run's script. Load this file in a new chat with `34-a-replay-script.md`, which says how to run any script and what its last line means. For the runs themselves, load `13-a-forecast-run.md`, `22-a-periods-run-file.md` or `11-describe-and-comparing-runs.md`.

## Terms

- **Replay script**: a Python file that makes a run's published numbers again without EDA Helper, and compares them. EDA Helper writes it and never runs it.
- **Data packet**: the folder `packet` inside the Report's folder. In it, the script is `replay/forecast.py`, `replay/periods.py` or `replay/describe.py`.
- **Study**: one business problem's folder, with its data and every run.
- **Raw data**: the data as it left the database. **Cleaning script**: a short Python file that mends it before prepare reads its types.
- **Unit key**: the column that names each thing followed, such as an order.
- **Series**: a measure's value week by week, Monday to Sunday, one for each level of the Grouping column (such as a site).
- **Newer weeks**: weeks after the last one the run read.
- **Validation weeks**: the weeks held out to choose the method. How far the method missed there sets how wide a forecast's intervals are.
- **Period**: a stretch of time in which the Predictors keep much the same values. **Lead**: a group every model misses by more than overall.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "forecast on from newer weeks", "the latest weeks", `newer.csv` | W1, R1 to R3 |
| P2 | "were my newer weeks used", the last line of such a run | W2, R4, R5 |
| P3 | "why is a week left out", "the first week forecast" | W3, R6, R7 |
| P4 | "how sure are these", the intervals on newer weeks | R8, R9 |
| P5 | "what does the script check", "does it make every number" | W4, R10 to R13 |
| P6 | "matches, but not everything could be checked" | R14 |

## Rules for newer weeks

- **R1** In a terminal in the `packet` folder, run `python replay/forecast.py newer.csv`. Give the file's path from that folder, or its full path.
- **R2** `newer.csv` needs each column that `types` lists in the script, the Unit key among them, named and written as the Raw data has them. One file holds every newer row. A Cleaning script the run used is run on it too.
- **R3** The file can repeat the Study's own rows: a row of the run's last week that is in both, the same in every column read, counts once, and rows of earlier weeks aren't read. If the run ended midweek, put the rest of that week in the file: the script makes that week again from both.
- **R4** Read the last line to its end. "matches" and "doesn't match" are about the run's own numbers alone. Say which published table they were compared with, by its id where it was pasted. What follows says whether the newer weeks were used, and if not, why. **"matches" never shows that they were used.**
- **R5** If they were used, the weeks ahead are in `replay/forecast-from-newer-weeks.csv`. If they weren't, there is no such file: mend what the line names, such as a column the file lacks or a path, and run it again.
- **R6** A week whose rows don't make it whole is left out, such as the file's newest one before it is over. The script names it first, with its days without a row and the rows left out. Where the newer weeks are used, it adds the first week forecast, and the last line names the week. Else the last line only says they weren't used. To count it, give its other days' rows. Where the run's own weeks often have no row on those days either, such as weekends, the week is read as whole.
- **R7** A week left out before a later whole one is filled in from the weeks on each side, so the forecast rests partly on that guess. A week with no row counts as 0 for a sum or a count: if there were rows and the file lacks them, add them. A level the run never saw, such as a new site, is in no series.
- **R8** The intervals on newer weeks reach as many standard errors as in the run, and that rests on its Validation weeks. Give their number, as the script prints it. With few, they can be far off: say so.
- **R9** The newer weeks don't choose the method again and don't check it: each series keeps the method and the shape the run chose. Once much has come in, make a new run.

## Rules for what a script makes

- **R10** A script makes the numbers and tables its opening lists, never every number of the Report. The opening, and the packet's `README.md`, also list what it leaves out. A match says nothing of those. Name the table it was compared with by its pasted Artifact id, as W4 does.
- **R11** forecast: it makes each week's value, the kept method's scores, the test for a pattern, and the weeks ahead with their intervals. It leaves out the scores of the methods not kept, and how each method's shape was chosen.
- **R12** periods: it takes where each Period begins as given, and makes how clear the Periods are, each change between two, the tests of Periods that recur and of days of the week, and each Lead. It leaves out the search along the timeline with its p-value, each week's values and control charts, how the models missed the groups that aren't a Lead, and each Target in each Period of an accepted column.
- **R13** describe: it makes the distributions, levels, missing values, pairs, overlap, groups of rows, drift, weekly charts and capability the run has. It leaves out the unusual rows, the adjusted graph of the number columns, the model asked to tell the parts apart, and the top terms of a text.
- **R14** "matches, but not everything could be checked or is as it was in the run" is no fault by itself: every number compared agrees, and the line goes on to say what couldn't be checked or differs. Quote that part, and say what it means for the person.
- **R15** The script's tables are in `replay/forecast-tables`, or the folder of the run's own Workflow. Each has the name of the packet's table it was compared with, cell by cell.
- **R16** Quote only pasted values; never compute one. Give each Artifact id pasted with them, beside what it is about. Ask for the script's last line and what it printed; never rows of data.

## Worked patterns

### W1: forecast on

Save the newer orders as `newer.csv` in the `packet` folder, with the columns `types` lists in `replay/forecast.py`. The run ended on a Wednesday, so give that week's Thursday to Sunday too. Then, in a terminal there:

```text
python replay/forecast.py newer.csv
```

### W2: the newer weeks weren't used

Printed for table:forecast-ahead-orders-north, last line: "matches. The newer weeks in newer.csv weren't used. The file newer.csv has no column named "site", which this script needs."

Reply: The run's own numbers came out the same (table:forecast-ahead-orders-north), but your newer weeks weren't used: newer.csv has no column named site. So there is no forecast from them yet. Add site as the Raw data has it, and run the script again.

### W3: a week left out

Printed: "Warning: The week of 2025-06-02 isn't whole. No row is known for 2025-06-07, 2025-06-08 [...]. So it is left out, with its 210 rows (0 of the Study and 210 newer). So the first week forecast is that of 2025-06-02."

Reply: Your file stops before the week of 2025-06-02 is over: it has no row for 2025-06-07 or 2025-06-08. The script leaves that week's 210 rows out, and forecasts the week itself first. Run it again once the week is over.

### W4: what a match covers

Asked whether "matches", for table:forecast-ahead-orders-north, checks why ARIMA wasn't kept.

Reply: No. The script compares its numbers with the run's (table:forecast-ahead-orders-north). It makes the kept method's scores again, and leaves out those of the methods not kept. For those, go by the Report.

## Steps

1. **Read** what was pasted, or ask (R16). Done when you have it; go to 2.
2. **Find** its Patterns row. Done when it has one; go to 3.
3. **Write** the answer by its row. Done when written; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, one with the pasted Artifact id in brackets, and for P1 one ```text block with the command.
2. **Next**: the one thing to do, if any.

## Self-check

- **C1** "matches" is said of the run's numbers, never of the newer weeks or of a part the script leaves out.
- **C2** Each week and number is as the script printed it, and each pasted Artifact id is named.
- **C3** An interval on newer weeks comes with the number of Validation weeks behind it, where it was pasted.
