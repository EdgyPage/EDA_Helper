# Beginner reader: ticket 14, a pair needs no main effect

**What I read:** the changed text (`CHANGES.md`, `CONTEXT.md`, two guide entries, docstrings, refusals, Report sentences), plus the Report text and tables of the ticket's own small synthetic Studies (a pair of numbers, a pair of categories).

**What I did not do:** I did not run a whole Workflow notebook or read the whole cheat sheet. To see the new "can't be fitted" note, I forced the failure with a reason I made up ("The denominator is zero on a Training row."). The words around that reason are the Toolbox's.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-14`.

## Stops

**1. The note for a pair that can't be fitted. Stuck.**
`eda_helper/model_cards.py`, `with_interaction_columns`; shown by `eda_helper/report_explore_settings.py`, `_interactions_html`. The Report reads:

> "Validation kept the centered product interaction between load and staff, but no model could be fitted with it. The interaction 'load_staff_product_1dd75d4f0897' was skipped. [reason]"

- I expected one sentence saying which pair, what went wrong and what to do.
- The next lines say the model's miss "was 9.279 lower on Validation with the interaction between load and staff". So a model was fitted with it. The note seems to mean the guided search's models, but it never says so.
- The Proposal just below still says "Accept or reject each fitted recipe". I couldn't tell whether accepting is pointless, would fail again, or would fix it.
- The pair is named twice, the second time by a code. I had to check that both names meant one thing.
- The note comes before the finding it is about, so "Validation kept" refers to something I hadn't read yet.

**2. The guide's example of why a pair can't be fitted. Stuck.**
`docs/guide/interaction-features.md:46-47` (file line numbers):

> "When no model can be fitted with an interaction that passed, such as a ratio that would divide by zero, the Report names it and says why."

- Earlier the same entry says a ratio is tried only when both numbers are "above zero on every eligible Training row", and that a zero denominator on Validation "gives a missing ratio". So I couldn't see how a ratio that passed would divide by zero.
- From the code, the Report would say "It has no value on 3 of the 640 rows the models read." The guide never uses those words, so I could not match the two.

**3. Filled values: which rows was the pair proven on? Reread.**
`docs/guide/interaction-features.md:45-46`:

> "If a missing value was filled for the models, the interaction reads the filled value too."

- The next section says the test uses "the same complete Training rows" and "complete Validation rows".
- I worked out that the pair is tested on rows with nothing missing, then used on filled rows as well. That means the measured gain doesn't cover the filled rows. Neither place says so.

**4. The search and pairs I haven't answered. Reread.**
`docs/guide/interaction-features.md:44-45`:

> "The guided search can use any interaction that passes its Validation test, unless you rejected it."

- The paragraph just above says Explore fits "the interactions you accepted", for 3 models by default. So a pair I haven't answered can still be in the winning model.
- I had to compare the two paragraphs to learn that there are two routes. Nothing says plainly that no answer counts as allowed here.

**5. "Every pair can go forward", then a limit. Reread.**
`docs/guide/fast-interaction-screen.md:19` and `:40-42`:

> "Every pair can go forward, even if neither Predictor relates to the Target on its own."

> "Only the highest-ranked candidates within the limit go forward."

- The first sentence sounds as if every pair is tested. I expected "can be ranked".
- The entry never gives the limit (10 by default) or its setting, `suite.interactions`.

**6. The screen's caption against the tests table. Reread.**
`eda_helper/steps_explore_interactions.py`, `_interaction_evidence_of`:

> "The rank comes from the Training screen, and Validation tests up to 10 candidates, in rank order."

- With two categories, 6 candidates were ranked but the tests table has 11 rows, with ranks repeated. One candidate can be tried as several recipes, and the caption doesn't say so.
- Five of the six pairs had a `fast_score` of 0 and were still ranked 2 to 6. With the empty rank gone, nothing says that a rank with a score of 0 means no pattern was found.

**7. The refusal when a Model card is fitted again. Reread (from the code, not seen running).**
`eda_helper/model_cards.py`, `design_of`. Put together, it reads:

> "1 of the 1 interactions the search fitted could not be fitted again. Validation kept the ... interaction between ..., but no model could be fitted with it. The interaction '...' was skipped. ..."

- The first sentence says the search fitted it. The second says no model could be. I expected only the reason it fails now.
- `eda_helper/steps_explore_model_replay.py`, `_searched_again`, joins the same sentences after "The search's interactions could not be rebuilt."

**8. The change note is one long paragraph. Reread.**
`CHANGES.md:8-16`. It holds about six changes under one bullet.

- "at most 10 candidates are tested by default" doesn't name the setting.
- "a pair with filled missing values, which 0.5 left out even after they passed" took a second read to see that "they" means both kinds of pair.
- "weak heredity" is explained only as "the rule that was removed". The link to "In 0.5 at least one had to" is left for me to make.

**9. A sentence dropped between a topic and its example. A moment.**
`docs/guide/interaction-features.md:18`:

> "Neither Predictor needs to relate to the Target on its own."

It sits between "tests candidates" and "For two numbers, a centered product might be". It doesn't say why that can happen. The deleted entry did: "A pair can matter together even when both main effects are close to zero". One small example would help, such as staff helping under high load and hurting under low load.

**10. "FAST ... first estimates how each Predictor relates to the Target on its own." A moment.**
`docs/guide/fast-interaction-screen.md:12-13`, unchanged text. Next to the new sentence, I wondered whether that estimate still filters pairs. It doesn't. It is only subtracted first.

**No stop:** the new `CONTEXT.md` line under Interaction feature, and the `screen_of` sentence "Every pair is ranked, whether or not either Predictor relates to the Target on its own." I found no text still saying that a pair needs a main effect.

## Sentences that claim more than their numbers show

- **Report note:** "but no model could be fitted with it." The Validation test had fitted one. Only the guided search's models are meant.
- **`docs/guide/fast-interaction-screen.md:19`:** "Every pair can go forward". Only the top-ranked ones do, up to the limit.

I found no cause or bare "significant" in the changed text. The interaction finding gives its size, interval, row count and adjusted p-value.

## The three costliest stops

1. **Stop 1:** the note says no model could be fitted, beside a measured gain and an open Proposal, with no next step.
2. **Stop 2:** the guide's divide-by-zero example conflicts with its own rule for ratios and doesn't match the Report's likely words.
3. **Stop 3:** the guide doesn't say that a pair is proven on complete rows and then used on filled ones.
