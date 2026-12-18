BEGINNER READER: build ticket 06 (Topic pages in three views), worktree rrb06, diff against bada024

What I read: the changed text in `eda_helper/report_pages.py`, which covers the Headline line, the how-sure line, the pointer link, the table fold, the Evidence trail and the print notice. To see these in the Reports, I ran prepare, describe and experiment on the small example Study (a tenth of the orders, 50 resamples). Each page was read in Brief, Decide and Evidence with `report_checks.in_view`. The Reports and my read-only scripts are under <scratchpad>\rrb06\ (study\run-*\report-*\*.html, views.py, sizes.py). I did not run explore, effects, periods or forecast, so this is one page or more for three of the seven Workflows. Only 2 of the 13 Topic pages have a Headline: describe's eda.html and experiment's effect_estimation.html.

== STOPS ==

1. A stray "." is left wherever Brief and Decide hide a method. This is new with 06. It happens 58 times over 7 pages in Brief, and the same in Decide.
   - Where I saw it: effect_estimation.html in Brief, `Primary result for order_value. ... (95% CI 43.26 to 112.9).` followed by the line `. Evidence: table:experiment-effects-order_value Test ledger row.`
   - More of it on eda.html (33 times, once under each pair, e.g. `None of this is a test. .`), process_performance.html (15, e.g. `10 rows with no value were left out. .`), data_preparation.html (e.g. `Decided type: numeric. . How it was made`) and population_structure.html (`it is never tested. .`).
   - What causes it: `report_pages.py:68` `SHOWN_FROM` hides `<span class="method">` outside Evidence. The sentence's closing "." and the text after it sit outside that span:
     - `report.py:537`: `<span class="method">Method: {methods}</span>. `
     - `report_explore_shared.py:117`: `<span class="method">The Statistics guide explains: {named}</span>.`
     - `report_effects.py:528`, `report_effects_checks.py:64,103`: the same shape.
   - What I expected: clean sentences in the short views. I got a sentence that starts with ". Evidence:", repeated about 30 times on one page. I reread to see whether something was missing.
   - How long: a reread at first. After that, noise on every finding.

2. The Evidence trail promises "the answer" but mostly repeats Contents.
   - Where: `report_pages.py:241`, `<b>The answer, and where each part's evidence is:</b>`.
   - What I saw: on 11 of the 13 Topic pages, no section has a Headline. On those pages the trail is just the section labels as links, and the Contents box right under it shows the same labels. Examples:
     - hypothesis_testing.html: trail `The declared hypotheses`, then `Contents / The declared hypotheses`.
     - data_preparation.html: five labels, then the same five.
   - Even on eda.html, 3 of the 4 trail lines are bare labels.
   - What I expected: one-line answers to the page's question. I looked for the answer, found none, and then wondered why there are two tables of contents.
   - How long: stuck (I compared it with Contents line by line).

3. The view names promise more than the views deliver.
   - Where: the view bar text `page.py:216`, "Decide: how sure each finding is", and the hint "Each view goes deeper."
   - What 06 does: it puts the how-sure line ("Not checked: ...") under the Headline in every view, Brief included. Every claim sentence in Brief already carries its interval ("(95% CI 43.26 to 112.9)"). Decide only adds the p-value line ("Effect: 78.07 (95% interval ..., n = 4,956; p < 0.001 ...)").
   - Pages where Brief and Decide show identical text: process_performance, research_opportunities, diagnostics and interactions. On those pages Decide adds nothing at all. Visible text in Brief, Decide and Evidence, in characters: process_performance 33,828 / 33,828 / 36,609; diagnostics 2,571 / 2,571 / 2,658.
   - Brief is also not brief: eda.html is 31.7k of 39.8k characters in Brief, with all 30 pairs, 12 fits and 10 Paretos shown.
   - What I expected: switching views changes something. I clicked Decide and could not see what changed.
   - How long: stuck.

4. The Headline itself is hard to parse. It is now alone in an h2 and repeated in the trail.
   - Where: effect_estimation.html, `## Order_value, priority High less Low minus priority Low: higher by 78.07 (95% interval 43.26 to 112.87).`
   - What confused me: "High less Low minus priority Low" reads like a double subtraction. "Order_value" is capitalized, so it is no longer the column name. The graph caption repeats it as "order_value, priority High less Low minus priority Low: 78.07".
   - The rounding also differs from the text right under it: the Headline says 112.87, while the claim sentence and the table say 112.9.
   - This comes from `headline_text`, not from new code. 06 makes it the heading and the first trail line.
   - How long: a reread, then a check against the table row "priority: High less Low | 78.07".

5. The how-sure line, "Not checked: ...", sits directly under the Headline. Its text is from `report_claims.py:327`.
   - Where: effect_estimation.html, `Not checked: an experiment reads every eligible row and sets none aside to check a result on.` and eda.html, `Not checked: a Describe run reads only the Training part, not the Validation and Confirmation parts it would be checked on.`
   - What confused me: "Not checked", right under a number with a 95% interval, reads at first as "this wasn't verified / may be wrong". I had to work out that it means "not re-tested on held-out rows".
   - How long: a reread.

6. The pointer is a link that leaves the page.
   - Where: eda.html, `See the table "table:associations".`, which links to packet/table/associations.csv.
   - What I expected: "See the table" to scroll to the table on the page (it is right there, folded in Brief). Instead it opens a raw CSV.
   - The experiment pointer's text does name the file: "...row of packet/table/experiment-effects-order_value.csv, in the Data packet."
   - How long: a moment.

7. Each table now gets a fold labelled "The table".
   - Where: `report_pages.py:75`, `<summary>The table</summary>`.
   - What I saw: in Brief, each table's caption, "table:quantiles The quantiles of each measure ... n = 2,095. Data packet: quantiles.csv", stays outside the fold. Under it comes the closed "The table". In Decide and Evidence, an open "The table" label sits above every table.
   - Two things held me: Brief shows the caption of a table it hides, and a generic summary repeats the caption.
   - How long: a moment.

8. The printed-page notice can be untrue.
   - Where: `report_pages.py:39`, `It leaves parts out: the Evidence view shows the whole page.`
   - What I saw: this CSS is on every page `PageAssets.render` writes, the overview and the library included. overview.html has no `data-show` or `data-open` at all, yet printed in Brief or Decide it would say it leaves parts out. The library in Decide shows the same text as in Evidence (21,345 characters in both), yet it would print the same notice.
   - Also, "It" just after "Printed in the Brief view: ..." makes me ask whether "it" means the page or the view.
   - How long: a moment to read. It is noticeable only if you compare.

9. A decision number in the docstring.
   - Where: `report_pages.py:10`, "Every page is read in the three Report views (D40), which `page` names ...".
   - What confused me: "D40" is defined nowhere in the shipped folder or in CONTEXT.md. It points to the decision log under .scratch, which does not ship to main. (The module is not public, but its text is in the pasted folder.)
   - How long: a moment, then a search that found nothing.

10. "95% CI" and "95% interval" sit side by side.
   - Where: effect_estimation.html in Decide, `...changed order_value by 31.29 (95% CI 6.616 to 55.96).`, then on the next line `Effect: 31.29 (95% interval 6.616 to 55.96, ...)`.
   - What confused me: I wondered for a moment whether these were two different intervals. Decide puts them on adjacent lines.
   - How long: a moment.

== SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS ==

- `The answer, and where each part's evidence is:` (`report_pages.py:241`, on every Topic page in Evidence). On most pages no answer follows, only section names.
- `It leaves parts out: the Evidence view shows the whole page.` printed on the overview and in the library's Decide view, where nothing is left out. A certainty with nothing under it.
- effect_estimation.html and hypothesis_testing.html, now in Brief with the methods hidden:
  - `Since priority was assigned at random, moving priority from Low to High changed order_value by 78.07 (95% CI 43.26 to 112.9).`
  - `Since channel was assigned at random, moving channel from phone to store changed order_value by 31.29 ...`
  - This is causal wording ("changed") on the same page that says `Random assignment is taken as stated in the Run file. The rows cannot establish it.` and warns `Sample ratio mismatch (p < 0.001) ... check how rows were assigned before reading any effect`. The wording existed before 06, but 06's Brief shows it as the finding, without the method.
- effect_estimation.html, Exploratory best levels: `Each Factor's levels compared with its best level by Hsu's multiple comparisons with the best.` The table captions under it say `...no level is called best.` (This existed before 06; Brief now shows it.)
- eda.html's Headline, now the first trail line: `Pearson r of order_date_days_since_first and billing_date_days_since_first: 0.9989 ...`. It is offered as "the answer" to "What patterns and relationships appear in the observed data?" Two columns that come from the same order date are an artefact, not a pattern. The wording is not 06's, but 06 makes it the page's answer.

== THE THREE COSTLIEST STOPS ==

1. Stop 2: the trail called "The answer" that on most pages is only a second copy of Contents. Stuck.
2. Stop 3: Brief, Decide and Evidence barely differ, and on 4 pages Brief and Decide are identical, while the bar says "Each view goes deeper" and "Decide: how sure each finding is". Stuck.
3. Stop 1: the stray ". Evidence:" and ". ." left in Brief and Decide wherever a method span is hidden, 58 times over 7 pages. The fix is in `SHOWN_FROM` (`report_pages.py:68`) or in the span builders (`report.py:537`, `report_explore_shared.py:117`, `report_effects.py:528`, `report_effects_checks.py:64,103`). A reread, repeated on every finding.
