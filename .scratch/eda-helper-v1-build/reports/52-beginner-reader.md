# Beginner reader: build ticket 52, the README tutorial

2026-12-04, `.claude/agents/beginner-reader.md` (Opus), run on `docs/main-readme.md` as it
stood before the fixes below, with the Reports of a walk of the tutorial on the example Study
(`<scratchpad>/walk/seeded/practice/`), the prepare notebook, `requirements.txt` and the
Dashboard's labels. The stops are ranked worst first, each with what was done. Stops in other
tickets' text are at the end, as hand-ons.

## Stops in this ticket's text

1. **Stuck: step 15's "write these values in its fields".** The JSON's nested Targets and
   hypotheses mapped to no field the reader could find. *Done:* step 15 lists the Dashboard's
   panels and fields by their labels ("Objective": "The question", "Targets" with
   "Add a Target", "Target", "Predictors offered"; "Declared hypotheses" with
   "Add a hypothesis", "Target", "Predictors it names", "Claim"; "Inputs": "Clean datasets";
   "Columns": "Grouping columns"), then "Save run.edit.json".
2. **Stuck: step 21 answered the model Proposals, which ran steps 6 to 8 again and opened the
   Confirmation part a second time;** the Report then said "opened 2 times" beside claims
   reading "opened once", and the README warned of none of it. *Done:* step 21 is now "Read
   the Proposals still open": it says why they stay open (the Workflow's step 6 waits for no
   Decision), what answering one would do to the Confirmation part, and to name a model in a
   later run's `suite.add` before its first `run.go()`. The test holds that the walk leaves
   exactly those three open and opens the Confirmation part once. The Toolbox gap is a
   hand-on to 41.
3. **Reread on every step: three numberings** (this page's steps, the notebook's, the printed
   `Step 3 of 7`). *Done:* a paragraph in the intro tells them apart; the page writes "the
   notebook's step 3" and "the notebook's step 3 cell" throughout.
4. **Wrong for a literal reader: `run.decide`'s placeholders.** Writing the dict inside
   `"<answer>"`'s quotes makes it a string; writing the Clean dataset's name in place of
   `to_csv`'s placeholders could drop the `../`. *Done:* steps 10 and 12 say to replace the
   quotes along with the placeholder for a value, and to keep the `../`.
5. **Wrong: "each Lead is at the site `harbour`".** *Done:* "Several Leads here name the site
   `harbour`"; the test holds that `leads-order_value.csv` names it. "Never a sign of a broken
   model" and "one site where something ... is at work" now say what the Report says: a
   pointer to something the data may not measure, and a site where order values vary more.
6. **Moment: `open_run("orders")` after two runs named orders.** *Done:* step 5's if-line
   opens the run by its folder's name, `"run-prepare-orders-1"`.
7. **Reread: "the other lines of `requirements.txt`".** *Done:* reworded to say they name what
   the five libraries need, which pip installs with them.
8. **Moments, answered in the text:** which Predictor the pruning keeps (now named:
   `travel_minutes`, held by a test); `site` as both a Predictor and the Grouping column (said
   to be allowed, and why); the shape the warning gives (its two changes quoted); "◆" (said to
   be in the notebook's text); "each step done before kept from its Checkpoint" (rewritten);
   the reasons the README writes for the person (the model Decisions that needed one are gone
   with step 21; step 10's is kept, beside the cell's "in your own words"); "Period" defined in a run with none (kept: the Run plan's text uses the word).
9. **Not changed: the notebook's comment "The Study is then opened by its name, from that
   folder."** The README quotes the notebook's cell exactly (a test holds it), so the comment
   is 48's; step 7 explains that the path is from the run's folder (hand-on to 48).
10. **Not changed: step 7's no-module fallback can't happen with `example_study`.** Kept for a
    person whose own Study sits elsewhere.

## Stops in other tickets' text (hand-ons)

- **41 (explore steps):** the model Proposals of step 6 stay open after the run is done, and
  answering one opens the Confirmation part again (stop 2).
- **45 (explore's Report):** after a second opening, each Primary claim still reads "On the
  Confirmation part, opened once"; the Summary's "13 answer the Objective (the declared
  hypotheses ...)" with one hypothesis, calling Confirmation scores answers; "(harbour less
  central) 50.5 ... p = 7.3e-22" leans on Welch's ANOVA where Kruskal-Wallis gives p = 0.17.
- **48 (Workflow notebooks):** the step 2 cell's comment "opened by its name, from that
  folder" reads as if `sys.path.insert` changes the folder (stop 9).
