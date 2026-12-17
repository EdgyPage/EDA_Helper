Beginner reader: build ticket 01 (rrb01 worktree, `git diff 9197a66`)

Scope. The diff changes none of the five public names (`eda_helper/__init__.py` `__all__`) or their docstrings. It changes no Statistics guide entry, no Workflow notebook and no Copilot file. Each Workflow's overview entries were renamed from `report.Finding(` to `report.WrittenFinding(` and still render through the same `_finding_html`. So today's Reports should read the same as before. I checked this by reading the diff; I did not run a Workflow. What a user will see is the sentences that `eda_helper/report_claims.py` writes once tickets 07 to 10 call it. I rendered those sentences on planted numbers with the dev venv, including one Finding through `render_overview`. I also read the new and changed docstrings and refusal messages in `report_claims.py` and `report_overview.py`.

## Stops

1. `eda_helper/report_claims.py:220-224`: "Held up on the rows set aside." / "Measured on the rows set aside." / "Did not hold up on the rows set aside."
   - I expected the glossary's Validation part or Confirmation part. `CONTEXT.md` has no "rows set aside", so I had to guess which part is meant. The README (`docs/main-readme.md:733`) and `guide.html:3680` hint it is Confirmation.
   - Nothing says what "held up" means: same direction, the interval still clear of zero, or the interval overlapping. Nothing says how "measured" differs from "held". The `HowSure` docstring (line 52) only repeats the four words.
   - The ticket explains the four kinds only as "the four groups of `c`'s Decide, D40", and D40 doesn't define them.
   - **Stuck.**

2. `report_claims.py:124`: `shown, low, high = texts_at_one_precision(number, *interval)`. The interval is rounded to the number's decimal places, and a whole number collapses it:
   - `estimate_text(12.0, (11.6, 12.4), "")` gives "12 (95% interval 12 to 12)".
   - 1234.56 with (1234.1, 1234.9) gives "1,235 (95% interval 1,234 to 1,235)".
   - 150000.4 with (149999.6, 150001.2) gives "150,000 (95% interval 150,000 to 150,001)".
   - I expected the interval to keep the digits it needs. A zero-width interval reads as certainty. `principal_findings_problems_in` accepts it.
   - **Stuck** (I had to rerun with other numbers to see why).

3. `report_claims.py:202-203`: "{name} matters most: the table puts it first." / "{name} matters less than {first}, which the table puts first."
   - These have no number and no interval. D04 and `CONTEXT.md` ("a model's rank alone are not findings") say a rank alone isn't a finding, and the new check would fail this line for having no interval.
   - I couldn't tell whether `ranked_text` is meant for a Headline, a finding or neither. Ranked by what score, and by how much?
   - **Stuck.**

4. Rendered overview line: "Orders late: 19.4% (95% interval 18.9% to 20.0%). Not checked: a Describe run doesn't open the rows set aside. See the section Weekly rates. See evidence".
   - There are two pointers in one line: the D37 sentence and `_finding_html`'s link (`report_overview.py:79`).
   - "See the section Weekly rates" doesn't name the Topic page, so from the overview I don't know where that section is.
   - **A reread.**

5. `report_claims.py:213`: "See the row {row} of {file}, in the Data packet." renders as "See the row overall of effects.csv, in the Data packet."
   - I read "the row overall" as broken English before I saw that "overall" is a row label. It doesn't say which column holds that label.
   - **A reread.**

6. `report_claims.py:210`: "See the section {section}." The name isn't quoted, so a multi-word name like "Patterns and relationships" runs into the sentence. Also, `headline_text` writes "...See the section X." When a Headline points to its own section, that is circular. **A moment.**

7. `report_claims.py:170`, `difference_text` example: "late share, 6 staff less 4".
   - I had to work out that "less" means "minus" and which group is subtracted from which.
   - The rendered result, "lower by 0.9 percentage points (95% interval 0.3 to 1.6)", turns the signs positive. The Data packet row it points to will show −0.9 (−1.6 to −0.3).
   - **A reread.**

8. `report_claims.py:97`: "A `difference` is a number of one group less another". "A number of one group" doesn't parse at first. **A reread.**

9. `report_claims.py:96`: unit is ("%", "percentage points", or "" for none).
   - The docstring reads as if only these three are allowed, but any string is accepted ("dollars" works).
   - With "" the output is "Mean order value, High less Low: higher by 96.48 (95% interval 85.77 to 107.20)". 96.48 of what?
   - **A moment.**

10. `report_claims.py:124-127`, units differ between templates:
    - "%" is written on each end of the interval: "19.4% (95% interval 18.9% to 20.0%)".
    - "percentage points" is written only after the number: "0.9 percentage points (95% interval 0.3 to 1.6)".
    - I checked whether the interval ends were in a different unit. **A moment.**

11. `report_claims.py:21`: `INTERVAL_WORDS = "95% interval"`.
    - As a Green Belt I expect "95% CI". For a forecast's "median miss" or an AUC, I can't tell whether it is a confidence, bootstrap or prediction interval. Those differ a lot for forecasts.
    - The Report sentence doesn't say, and the method's guide entry is a click away.
    - **A reread.**

12. `report_claims.py:160`: ", an interval that holds zero, so no direction is clear".
    - This is clear, but `comparing.py:619-628` already writes the same case as "about the same at the median (newer less earlier ...)" and uses "less/more" rather than "lower/higher".
    - Once 07 to 10 land, a reader will meet both wordings for one idea.
    - **A moment.**

13. `report_claims.py:23`, NO_FINDINGS: "This run has no Principal finding: no result it can state came with a number and its interval."
    - "no result it can state" first read to me as "the run failed". **A reread.**

14. `report_claims.py:65`, refusal: "A claim that was 'held' on the rows set aside has no reason; only one not checked there says why."
    - It reads as a statement about the claim, not "don't pass a reason". **A reread.**

15. `report_claims.py:87`, refusal: "An estimate and its interval are numbers: nan (0 to 2)."
    - It doesn't say which value is wrong; I had to spot the nan. **A moment.**

16. `check_estimate` (`report_claims.py:80-90`) accepts a number outside its own interval.
    - `Finding(number=5, interval=(0, 2), ...)` renders "X: 5 (95% interval 0 to 2). Held up on the rows set aside."
    - I expected a refusal, as for a reversed interval. **A moment.**

17. `eda_helper/report_overview.py:21`: "the qualifications that travel with it across selections".
    - Selections of what: Reporting scope, Export scope, Report view? **A reread.**

18. `report_overview.py:34`: "A principal result in words its Workflow wrote itself". A lowercase "principal result" sits beside the glossary's "Principal finding", and I wondered whether it is a different thing. **A moment.**

## Sentences that claim more than their numbers show

- `report_claims.py:220`: "Held up on the rows set aside." It states a confirmation with no number and no criterion for what held.
- `report_claims.py:202`: "{name} matters most: the table puts it first." It is an importance claim with no size or interval. The table's first and second places may be within each other's intervals.
- `report_claims.py:203`: "{name} matters less than {first}, which the table puts first." It states an ordering with no size.
- Rendered "12 (95% interval 12 to 12)" (from 12.0 with 11.6 to 12.4; line 124): rounding shows certainty the numbers don't have.
- `report_claims.py:188`: "...higher within every site: ...". This is true only if every group was passed in. Each interval is a separate 95% interval, so "every" reads as more certain than the intervals taken one at a time show.
- `report_claims.py:4`: "Each template claims no more than its interval allows."
  - `ranked_text` has no interval.
  - Rounding can collapse an interval.
  - A number outside its interval is accepted.

## Three costliest stops

1. "Held up on the rows set aside." and the four how-sure kinds (`report_claims.py:220-224`, line 52). Which part is meant, what "held" means, and how "measured" differs from "held" are defined nowhere a reader can reach. **Stuck.**
2. The interval rounded to the number's precision collapses (`report_claims.py:124`): "12 (95% interval 12 to 12)". **Stuck.**
3. `ranked_text`'s "matters most" / "matters less than" (`report_claims.py:202-203`): a bare rank with no number, against D04 and the new check. **Stuck.**

Files: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rrb01/eda_helper/report_claims.py`, `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rrb01/eda_helper/report_overview.py`, `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/rrb01/eda_helper/text.py` (`texts_at_one_precision`, line 112).
