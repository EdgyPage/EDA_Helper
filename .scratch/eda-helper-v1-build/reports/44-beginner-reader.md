# Beginner reader: build ticket 44, prepare's Report

2026-12-04, `.claude/agents/beginner-reader.md`, run on the example Study's prepare Report
(`<scratchpad>/r44/out/study/run-prepare-first-look-1/report.html`), its packet tables and
`eda_helper/report_prepare.py`. The stops below are ranked worst first, each with what was done
about it. Stops in other tickets' text are at the end, as hand-ons.

## Stops in this ticket's text

1. **Stuck: the supplier chart's caption contradicted itself.** "Other (10 levels)" held only
   levels 11 to 20, "No row was left out" sat beside "the other 130 levels ... aren't drawn",
   and n = 32,219 against 50,183 rows. *Done:* the Other bar is the whole tail, its rows the
   values present less the levels drawn (from the profile): "Other (140 levels)", 23,999 rows,
   n = 50,183, and "No row was left out" is true. The caption says "Counts from
   profile:columns, the file linked here."
2. **Stuck: the bold Confirmation sentence.** prepare fits no model, so "the score" had nothing
   to refer to; it is said again in the Split Proposal. *Done:* a lead-in, "What a score on the
   Confirmation part will mean, once an Analysis run fits models:". *Not done here:* the size
   ("about 12%") and the repeat are the Split Proposal's text (hand-on to 40).
3. **Reread, with arithmetic: distance_km's missing counts.** *Done:* one line, "Of its rows
   (n = 50,183): 779 NULL or empty; 192 present that didn't read as numeric, so made missing.
   So 971 are missing in all, and 49,212 read as its type." A column with none missing says
   "none is missing, and all 50,183 read as its type".
4. **Reread: the Split paragraph** explained the Confirmation part with itself and didn't say
   why left-out rows are left out. *Done:* "opened once at the end of an Analysis run to check
   what the other two found", and a buffer row "sits right beside a held-out span, so a model
   isn't scored on days next to the ones it learned from".
5. **Reread: "as the Cleaning scripts left them" when none ran, and "its Split's parts".**
   *Done:* "once any Cleaning script had run" and "among them part, which names each row's part
   of the Split".
6. **Reread: billing_date's flag and its decided type.** *Done:* "This column needed your own
   Decision: a Proposal on it carried a warning, which run.accept_all() doesn't answer", and
   "Decided type: date, as its Decision changed it to {"type": "date", "format": "%d/%m/%Y"}".
7. **Reread: the Types form intro.** *Done:* as suggested: one row per column, "no whole row
   of the data".
8. **Reread: the transforms intro.** *Done:* as suggested.
9. **Reread: the skew line** gave no verdict and four figures. *Done:* skew to 2 decimals, the
   Q–Q correlation to 3, then the power-transforms table's own reason.
10. **"more than 1,000 distinct values".** *Done:* "1,000 or more distinct values (counted up
    to 1,000)".
11. **"Its first values as read".** *Done:* "The first different values it holds, as read:".
12. **"Its Lineage so far".** *Done:* "How it was made: its Lineage, billing_date."
13. **"Of its 50,183 rows (n = 50,183)".** *Done:* "Of its rows (n = 50,183)".
14. **"The most common" when every value is shown.** *Done:* "They are, with their counts:"
    where the counts shown sum to the values that didn't read.
15. **"450 rows, open to read".** *Done:* "450 table rows".
16. **"Strata merged into "other": none."** *Done:* "No stratum was merged into the Split's
    "other" stratum, which is apart from any "other" level a top_levels Proposal makes".
17. **"See Currency and percentages."** *Done:* "It reads as numbers once characters such as
    "$" are removed: see Currency and percentages."
18. **The level charts' long caption.** *Done:* "Counts from profile:columns, the file linked
    here."
19. **The cards' intro** left out the first values, the chart and the skew or date line.
    *Done:* it lists them.
20. **"Read, every value as text".** *Done:* "Each source was read with every value as a
    string".
21. **"as strings" against "as text" in rows dropped.** *Done:* "as strings" in both.

## Stops in other tickets' text (hand-ons, in the ticket's Comments)

- **38 (shell):** the Summary's claims paragraph and a second "This run makes no claim." in a
  prepare Report; a double period after a reason that ends in "."; "for each Target" in the
  run-times caption; the Methods appendix's "Source checked: no." and "Black Belt An Idea".
- **40 (prepare steps):** the Split Proposal repeats the Confirmation sentence and gives no
  size; "blocked_season" is a code word; "the balance rule" doesn't say which check failed
  (split-checks doesn't mark the row); "with 1 distinct values"; the Box–Cox Proposal's "it";
  the power-transforms caption; the seed printed with separators; "standard_inside";
  billing_date's "can't say which" when the dates span bears on it.
- **Statistics guide:** the Split entry's figures from one synthetic business with no count of
  trials; "much worse" and "almost every" with no size.
