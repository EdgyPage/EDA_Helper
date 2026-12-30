# Copilot file 25: A Report's views (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Report, in its words and numbers.

Objective: explain what a Report view shows, how sure a finding is, where its detail is, and a link that opens in a view. Load this file beside `05-reading-a-report.md`, whose Rules and Words hold here too, in a new chat. For a notebook cell that copies a Report (R6, R7) or builds a model's scripts again (R10), load it beside `01-studies-and-runs.md` instead, and follow that file's Output.

## Terms

- **Report view**: one way a Report page is shown, switched in place from its `View:` bar. A page opens in Evidence; a link can name the view it opens in, as `?view=decide`.
- **Brief**: shows the findings, with their warnings. **Decide**: shows how sure each finding is. **Evidence**: shows the whole page.
- **Principal finding**: a claim with one number and its interval that the overview leads with. Every view holds the same Principal findings, numbered in the run's order.
- **Rows set aside for checking**: the Split's Confirmation part, which none of the run's choices were made on. An experiment sets no rows aside.
- **Consistent**, **Different**: the run's test on the rows set aside agreed with the claim, or went against it. An estimate is consistent where the interval of the two numbers' difference holds 0. A wide interval holds 0 easily, so that doesn't show that the two are the same. A different one is said to be smaller, larger or of the other sign, and by how much. **Measured**: those rows gave a number with no such test. **Not checked**: the run didn't read those rows for the claim, and says why.
- **Reader note**: what a reader writes on a page of the Report with its Notes button. It is kept in their browser and in the file they save, never in the Report. An **Analyst note** is part of the Report: file `09-graphs-and-notes.md`.
- **Data packet**: the folder `packet` inside the Report's folder (`report-` and letters), which sits beside the overview. It holds each table and graph whose caption names a file after "Data packet:".

## What each view shows

Brief states each finding with its warnings, ending where its detail is: "See the" and a section, a table, or a Data packet file's row. Decide groups the findings under headings in the how-sure words above, what came out different first, each keeping its number; under each finding, a line gives its estimate and "Where to look". Where it is consistent or different, the line names that and the number the rows set aside gave. Evidence adds each part's method and the run's opening.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | a view's name, "what does Decide add", "do we see different findings" | R1, R2 |
| P2 | "how sure is it", "did it hold up", "consistent", "different", "measured", "not checked" | R3 |
| P3 | "where is the detail", "See the", "Where to look", the Data packet | R4 |
| P4 | a link with `?view=`, "the link a colleague sent" | R5 |
| P5 | "I rebuilt the Report, now share it" | R6 |
| P6 | "a copy with the Notes button", an older Report without the button | R7 |
| P7 | the Notes button, "where are my notes", "leave the Notes button out" | R8, R9 |
| P8 | "I changed the script", "I deleted it", "build the script again" | R10 |
| P9 | "a Topic is missing" | R11 |

## Rules

- **R1** Name the view the person reads and say what it shows, in the words above.
- **R2** Every view holds the same Principal findings and warnings; never say a view drops one. A finding's number is the same in every view.
- **R3** Quote a how-sure line word for word, with its numbers: "Consistent on the rows set aside for checking: ..." Never turn "Different" into "failed" or "not real": say which way it differs and by how much. In Decide's line, the estimate is the claim's number and "The rows set aside gave" is the check's; never call one the other. A group heading is not a badge. A badge is a claim's own label, such as Exploratory (R3 of file 05): quote any badge the paste gives too.
- **R4** Quote a pointer as where the detail is, never its contents; a Data packet file's row names its file.
- **R5** A link with `?view=` opens the page in that view; without one, in Evidence.
- **R6** `run.export_topics()` always uses the original publication, even after `run.rebuild_report()`.
- **R7** `run.copy_with_notes(destination)` copies the whole published Report to a new folder, each page with a Notes button and no notes yet. It refuses a run whose Report has no `overview.html`: start a new run.
- **R8** Reader notes stay in the browser they were written in. Clearing the browser's data deletes any not saved with "Save to file", one file for each page. On another computer, or in a copy of the Report, choose "Open a file" on the same page.
- **R9** `report.reader_notes` in the Run file: `true`, the default, puts the Notes button on each page, and `false` leaves it out. Then `run.go()` publishes the Report again.
- **R10** `run.build_scripts("late-logit-full")` builds that model's scripts again: the Replay script, which makes the model and its scores again, and the one that predicts new rows.
  - The name is the identifier on its Model card, not `"logit"`. For effects or an experiment, it is the script's name without `.py`.
  - It writes over a script the person edited: tell them to copy that one to another name first.
  - It needs neither the Study's data nor the saved weights, and runs no script: the Data packet's `README.md` says how to run one, and file `34-a-replay-script.md` explains it.
- **R11** For a missing Topic, ask for the original overview, the Run file's `report.topics` (generated) and `report.export_topics` (shared).

## Worked patterns

### W1: a finding read in Decide

Report: "Different on the rows set aside for checking.
2. The returns share: 3.5% (95% interval 2.5% to 4.5%). Different on the rows set aside for checking: 6.5% (95% interval 5.5% to 7.5%), larger by 3.0% (95% interval 1.6% to 4.4%). See the section "Returns". [table:returns] Estimate, different there: 3.5% (95% interval 2.5% to 4.5%) · The rows set aside gave: 6.5% (95% interval 5.5% to 7.5%) · Where to look: Returns"

Reply: In the Decide view, finding 2 is different on the rows set aside for checking. The run gave a returns share of 3.5% (95% interval 2.5% to 4.5%). The rows set aside gave 6.5% (95% interval 5.5% to 7.5%), larger by 3.0% (95% interval 1.6% to 4.4%) (table:returns). The detail is in the section "Returns".

## Steps

1. **Read.** Goal: the pasted text and the view. Read what was pasted and which view it came from; if none, ask for the Report's sentences (R10 of file 05). Done when you have it; go to 2.
2. **Find.** Goal: a pattern per part. Match each part to a Patterns row. Done when each has one; go to 3.
3. **Write.** Goal: the explanation. Write each part by its row and the worked pattern. Done when each is answered; go to 4.
4. **Check.** Goal: an honest explanation. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as file 05's Output says. Done when sent.

## Self-check

- **C1** Every number in the reply is in the pasted text, written as there.
- **C2** Each number has its Artifact id beside it, from the pasted text.
- **C3** A how-sure line is quoted word for word, and no view is said to drop a finding.
- **C4** A pointer is quoted as where the detail is, not as its contents.
