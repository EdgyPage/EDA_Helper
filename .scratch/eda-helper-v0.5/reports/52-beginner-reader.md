# Beginner reader, ticket 52: the four Predictor screens

**What I read**
- The diff's guide entries, `CHANGES.md` line, code captions and notes, plus the "Guided search" entry and `CONTEXT.md` when stopped.
- The Report of the example Study's searched explore run, on this worktree's uncommitted code: small data, search on, the byte check's suite plus the extra models the walk accepted.
- The ticket changes no public docstring or refusal, so I did not walk the cheat sheet.

The Report below is `report-b_eu0f4v/model_selection.html` or `library.html` of that run (scratch folder `v05/t52/reader-52`). Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-52/`.

## Stops

**1. Report, `model_selection.html`, "The predictors stage" table for order_value. Stuck.**
> `ols | grid | 62.89 | ...`, `ols | mutual_information | 60.29 | ...`, `ols | relief | 59.71 | ...`, `ols | stability | 59.71 | ...`

- I expected the page to say what each option is. The caption is only "Each predictors option's Validation score and interval for each stand-in model; the option each chose is marked (frozen)...".
- `grid`, `relief` and `stability` meant nothing to me. "Grid" read as a grid search.
- The page's guide links here go to Guided search and Successive halving, not to the screens' entries.
- The sentence that explains the names (`SCREENS_CHANGE`, `eda_helper/steps_explore_models.py:1543`) reaches only the Model cards in `library.html`. The table's own caption in the code has it, but the Report writes a different caption. The ticket already lists this as open.

**2. Same table: different names, identical scores. Stuck.**
> `ols | full (frozen) | 60.29 | 56.22 | 64.16` and `ols | mutual_information | 60.29 | 56.22 | 64.16`
> `relief` and `stability`: 59.71 for ols, and 53.18 (48.75 to 58.98) for gradient_boosting

- The CSV scores agree to every digit, yet `same_list_as` is empty on every row. I had read in the code that "Lists that hold the same Predictors are fitted once: same_list_as gives a list's other names" (line 1919), so I took it for a bug.
- My best guess for ols comes from the code. With rote features off, a list holding only rote features is replaced by every other Predictor. The winner's `mutual_information` list on its Model card is all rote features, so it became the full list. Nothing in the Report says so.
- I could not work out why `relief` and `stability` tie for both stand-ins.
- For the builder: lists are compared before the rote-features choice is applied, so two options can be the same fit under two names.

**3. Report, the reason below that table. A reread, then a guess.**
> "For gradient_boosting, the mutual_information list was shown better than the full list (every Predictor), so the predictors stage took it."

- I wanted to know which Predictors are in the list and which were dropped. The table shows no contents and no count. I found the nine names only on the winner's Model card.
- `items` itself is not among them, only `items_quantile_bins` and `items_by_site_deviation`. Nothing says whether the screen or the VIF pruning dropped `items`.

**4. Report, "The predictors stage" table for late. A reread.**
- It lists only `full`, `grid` and `mutual_information`. For order_value there were seven options.
- Nothing says whether `relief`, `stability`, `pruned` and `elastic_net` kept nothing, matched another list or did not run. The code drops an empty list silently.

**5. `docs/guide/guided-search.md:52`. Stuck until I gave up on the entry.**
> "The Predictor list stage asks for more evidence. The search scores every list"

- All three screen entries say "(see "Guided search")", so I went there for the lists. It never names them: not `full`, `elastic_net`, `grid` or the other screens.
- It says "Predictor list stage" where the new text says "predictors stage".
- `grid` has no entry saying it is a screen. Only `CONTEXT.md:358` told me it is "the test grid's own tests".

**6. The same paragraph in three entries (`mutual-information.md:20`, `relieff.md:20`, `stability-selection.md:20`). A reread.**
> "You have nothing to decide: this pruning only shapes the list and changes no pruning Decision."

- "Nothing to decide" helped. "Changes no pruning Decision" made me ask which Decision. I had to work out that explore also has a separate pruning step whose Proposals I do decide.
- "VIF pruning" has no pointer to its entry here and no cutoff.

**7. `docs/guide/relieff.md:44-47`. A reread, twice.**
> "ReliefF missed site beside 4 of them at 1,000 rows, and beside 8 at 10,000 rows. It found site beside 20 at both sizes."

- "Them" is the noise Predictors, one sentence back. The result runs against intuition: more noise columns helped. The reason is in the bullet's first sentence, but I had to join the two myself.
- It gives no rule for my data, such as "with fewer than about 10 Predictors, don't read a miss as no relation".

**8. `docs/guide/relieff.md:55-59`. A reread.**
> "Between look-alike orders, order size then differed by about 2 items more (0.04 times 50) where the Target differed than where it didn't."

- The worked number helped. The next sentence, "a pair counts more toward "differed" the further apart its two times are", lost me until I read "Going further".

**9. `docs/guide/stability-selection.md:48-51`. A reread and a lookup.**
> "The search's record in the Data packet says how many fits hadn't settled, where any hadn't."

- No file is named. I tried `table/` and `test/` before finding `packet/profile/search-order_value.json`.
- "Where many hadn't, read the list with care" gives no number for "many".
- The code's note says "reached their limit of 1,000 iterations before they converged" while the guide says "settled" and "steps". A reader has to match the two.

**10. Model cards, `library.html`, the list-choice paragraph. A reread.**
> "At the predictors stage, the search keeps every Predictor unless... This rule is new in version 0.5: version 0.4 took... New in version 0.5, the search also tries... This model starts from the choice made with ols as the stand-in model..."

- It is one block of six or more sentences, repeated on every searched card. What happened to this model comes last, after two version notes that mean nothing to a first-time reader.
- `mutual_information` is the only one of the four names with no gloss in brackets.

**11. Leaderboard, column "predictors", value `mutual_information`. A moment.**
- Beside `full` and `pruned` it reads as if mutual information were a Predictor.

**12. `copilot/20-the-guided-search.md:41` (unchanged). A moment.**
> "`predictors` (`"full"`, `"pruned"`, `"elastic_net"`, `"blanket"`)"

- Having seen `mutual_information` win, I would ask Copilot to pin it. This list does not offer it. The ticket's Comments say the Run file's check does not accept a screen's name either.

## Sentences that claim more than their numbers show

- `CHANGES.md:84`: "A list is used only where it is shown better on rows the models haven't seen."
  - "Only" is too strong. The guide says that if two lists can't be compared, "the search takes the smallest loss and warns", and a later runner-up check can change a model's list.
  - The stage also chooses the list on those same Validation rows, so they are not fresh evidence afterwards.
- Report: "the mutual_information list was shown better than the full list... lowers the Validation loss by 4.157, with a paired Validation interval from 0.7869 to 5.735, wholly above 0."
  - The size and interval are there, which is good. But this list was picked as the best of six alternatives, and the interval is presented as if only one had been tried. This ticket adds up to four more tries, and nothing beside the sentence says so.
- Report, for late: "The grid list lowers the Validation loss by 0.04189, with a paired Validation interval from below 0.001 to 0.08341, wholly above 0."
  - "Shown better" rests on a lower end that almost touches 0. It reads as firmly as the order_value result.
- `docs/guide/stability-selection.md:49`: "A few among the hundreds of fits matter little."
  - No number or source supports it.
- `docs/guide/relieff.md:46`: "It found site beside 20 at both sizes."
  - It does not say how many made-up datasets were tried. The ticket says 3 seeds. "Other data will differ" helps.
- `CHANGES.md:82-84`: "each with a stated chance of keeping noise."
  - I could not find a "chance" for stability selection. Its entry gives a mean count (at most 1 noise Predictor) and says to read that limit "as a guide".

## The three stops that cost the most

1. **Stop 2:** options with different names and identical scores, with `same_list_as` empty. It made me doubt the table.
2. **Stop 1:** `grid`, `relief` and `stability` appear in the Report's table with no explanation or link beside them.
3. **Stop 5:** the three entries send the reader to "Guided search", which never names the lists.

**What read well:** "A Predictor this screen leaves out stays in that full list", the 2-items worked example, and "Read it as no sign of a relation, not as a relation in the other direction".
