Beginner-reader report, build ticket 35 (worktree .claude/worktrees/b435, diff against d20c446)

Scope. The only shipped text this diff changes is CHANGES.md: the new bullets at lines 11-32 and 204-223. The other changes are dev-only: docs/agents/standards.md (table rows), tests/toolbox/test_end_to_end.py and the ticket. guide.html and version.txt are unchanged. No docstring, printout, refusal, Report sentence, guide entry or Copilot file changed, so the read below covers CHANGES.md only. I checked its claims against eda_helper/rules.json, forecasting.py, steps_describe.py, steps_explore.py, CONTEXT.md and guide.html, using Bash only to read.

STOPS (all in CHANGES.md)

1. Line 222: "- **Predicting with 0.4's features.**" The section heading (line 6) is "## Unreleased" and the last version listed is 0.1.0, so "0.4" turns up with nothing to anchor it. I expected a feature name, not a version number. I couldn't tell whether 0.4 is this release, a later one, or whether I had missed 0.2 and 0.3, and nothing in the file says. If the heading stays "Unreleased", the bullet points at a version nobody can see. Stuck (resolved only by reading the ticket, which a user doesn't have).

2. Line 215: "Effects compares a category exposure's levels with the best level". "exposure" isn't in CONTEXT.md at all, and no other new bullet uses it. I expected "Predictor" or "Factor". I guessed it means the column Effects estimates the effect of. Reread plus a glossary lookup that found nothing (a stop).

3. Lines 216-217: "by Hsu's comparison with the best at the run's confidence level. Each level is tied for best or not, with its spread and a reading of shift and spread together." I know Tukey from ANOVA, not Hsu's MCB. I couldn't tell what "tied for best" means in numbers (an interval that includes zero difference from the best?), or what "a reading of shift and spread together" gives me: a sentence, a number, a chart? The guide entry guide-comparison-with-the-best exists, but the bullet doesn't name it. Stuck until the guide.

4. Line 218: "`spread_by` to read a rate's spread across periods". I didn't know whether "periods" here is the glossary's Period (spans found in the data, guide-periods) or a plain word for weeks or months, nor what kind of value `spread_by` takes. run_file.py only checks that it is a column name. Reread, then guess: a column whose levels split the rate.

5. Line 219: "`columns.keep_levels` to choose the levels compared". Does it keep only those levels in the comparison, or in the whole run? The run-file warning "keep_levels_most" suggests it limits levels more widely than this sentence says. A moment.

6. Lines 11-13: "Name its Factors in `experiment.factors`, with the planned shares, the columns to check for balance, the unit of randomization and compliance if you have them." This is a list of five things joined by commas and "and". I couldn't tell which are required and which are optional ("if you have them" binds to which?), and "compliance" is unexplained: compliance with what, given as what? "unit of randomization" is lower case while the glossary capitalizes Unit. Reread.

7. Lines 14-15: "its kind and aliases". I know confounding loosely, but "aliases" of a design is past Green Belt. guide-aliasing exists but isn't pointed to. A moment.

8. Lines 20-21: "the half-normal plot with Lenth's pseudo standard error for an unreplicated design". I didn't know whether "for an unreplicated design" qualifies only the half-normal plot and Lenth, or every graph in the list. I had to look Lenth up (guide-lenth-pse). Reread.

9. Lines 24 and 26: "(`forecast.horizon`, 13 by default, 4 to 52)" and "seasonal naive, ETS, SARIMAX and STL". In rules.json, "4 to 52" is a warning range ("ranges"), while the hard minimum ("least") is 1. So 3 is accepted with a warning, and the bullet reads as a hard limit. ETS, SARIMAX and STL are unexplained acronyms to me, though the guide has entries for each. A moment for the acronyms; the range I only found by reading the code.

10. Lines 25-26: "the last weeks are Confirmation, the weeks before them Validation". How many weeks? Does it equal the horizon? (steps_forecast.py's week_split(series_weeks, horizon) suggests yes.) Where is Training? The glossary's Split has three parts, and this names two. Reread.

11. Lines 27-28: "keeps a method only where it beats seasonal naive". "Beats" on what? forecasting.py line 502 shows it is Validation MAE only, not MASE, although the sentence before names "MAE and MASE". A moment.

12. Lines 204-206: "Add `capability:<column>:<LSL>:<USL>` (with an optional target after the USL, and either limit left empty for a one-sided spec) to `suite.add`." The syntax is clear, but "suite.add" is a models list elsewhere ("which models to fit"), so putting a capability request there surprised me. Is it a model? A moment.

13. Lines 207-208: "the share outside spec in percent and parts per million with its interval leading, Pp and Ppk, Cp and Cpk from the spread within weeks, Z.bench". "with its interval leading": leading what, the section or the share's figure? I read it as "shown first". "from the spread within weeks" stopped me because Green Belt Cp uses within-subgroup sigma, and here the subgroup is the week, which is fine but not said. Reread.

14. Lines 208-209: "A measure the normal curve doesn't fit gets the percentile method." How is "doesn't fit" decided (Anderson-Darling? Q-Q?), and what does the percentile method replace: all the indices or just the ppm? The guide's percentile entries are about clipping and contrast, not capability. Reread and a lookup.

15. Line 220-221: "the terms that set each Grouping column's levels apart, found on Training and checked once on Confirmation". Describe is the Workflow that profiles "without setting a Target" (line 8). I hadn't expected Describe to use a Training/Confirmation Split, and it isn't clear whether Describe now cuts one. A moment.

CLAIMS READ AS STRONGER THAN THE NUMBERS

- CHANGES.md lines 18-19: "Since a Factor was assigned at random, the Report may say it changed the Target." This is a causal claim. CONTEXT.md's Factor entry says only that the change in the Target "goes with" the Factor, with the opener "Since <factor> was assigned at random". "changed the Target" claims more than "goes with", and it skips the design check it depends on: line 14 says a failed balance or share check is reported, but not that it withdraws the causal wording. A reader would take randomization as enough.
- Line 27: "keeps a method only where it beats seasonal naive". "Beats" has no size: any lower Validation MAE counts (forecasting.py line 502, strict "<"), with no interval or margin, so a tie-level win reads as a real improvement.
- Line 216-217: "Each level is tied for best or not". This is a two-way verdict with no size attached. It reads as a certainty about which level is best, not as an interval from Hsu's comparison at a chosen confidence level.
- Line 210: "the section warns that the indices read a process that may have moved". This one is appropriately hedged. Not a finding, noted for contrast.

THREE COSTLIEST STOPS
1. Line 222, "Predicting with 0.4's features" under "## Unreleased": a version number nobody can anchor. Stuck.
2. Lines 216-217, Hsu's comparison: "tied for best" and "a reading of shift and spread together", with no guide pointer. Stuck until the guide.
3. Line 215, "a category exposure's levels": a word that isn't in CONTEXT.md and isn't used elsewhere in the bullets. Reread plus a failed lookup.
