Beginner reader on ticket 43 (worktree `.claude/worktrees/b343`, diff from e7b22b8)

## Scope

I read the changed text in four files: `copilot/05-reading-a-report.md`, `copilot/06-the-causal-graph.md`, and the new tasks in `tools/copilot_tasks/05-reading-a-report.toml` and `tools/copilot_tasks/06-the-causal-graph.toml`. No docstring, refusal, Report sentence or Statistics guide entry changed. I compared the Artifact ids and quoted labels in the files against `eda_helper/` (`steps_explore*.py`, `steps_effects.py`, `report_effects.py`, `artifacts.py:155`).

## Stops

### copilot/05-reading-a-report.md

1. **L12–13**: "Artifact: a file in `packet/`, with an id such as `table:types-form`; explore's end in the Target's name."
   - Confusing: "explore's" has no noun. I had to work out that it means explore's ids.
   - It is also not true for every id the next section lists. The unusual-rows, PSI and adversarial ids end in the dataset's name, not the Target's (`artifact_id_of(UNUSUAL_ROWS_ID, dataset)`, `steps_explore.py:373/388/392`). The leaderboard and interaction-segments ids add a label after the Target (`steps_explore_models.py:584`, `steps_explore_segments.py:186`).
   - The task set agrees with the code, not with this line: `table:psi-between-parts-orders` and `table:adversarial-validation-orders` end in the dataset.
   - Cost: a reread, then stuck when I checked the ids.
2. **L36–50**, the section "explore's model and data parts": every id here is written as a bare prefix (`table:leaderboard`, `table:markov-blanket`). Next to R2 ("its exact Artifact id"), I expected the exact ids. I had to guess that the real ids have suffixes. Cost: a reread.
3. **L38**: "The search's path (`table:search-path`): scores by stage and fits spent."
   - Nothing says what "the search" is. I worked out that it means a search over model settings ("hyperparameters") from L40's "settings unsearched".
   - "Stage" and "fits spent" are never explained.
   - Cost: a reread.
4. **L43–44**: "Permutation importance ... A model curve: the prediction as one Predictor moves."
   - "On a model card" does not say whether model curves and learning curves are on the card too.
   - There is no example id for these parts, although the task set uses `model-card:late-gradient_boosting`.
   - Cost: a moment.
5. **L45**: "Coverage (`table:confirmation-coverage`): how often the intervals held the outcome."
   - "The intervals" has no referent: which intervals? I guessed prediction intervals.
   - R14 then asks for "its aimed-for share", which is a new term. I guessed it means the nominal level, such as 90%.
   - Cost: a reread.
6. **L46**: "the yes/no threshold of lowest expected cost". I had to guess where the costs come from (the Run file?). R14's "a threshold with its costs" does not say which costs. Cost: a moment.
7. **L47–48**: "drift, as PSI ... and adversarial validation". Neither method is explained, even in a few words, and both are past Green Belt level. I had to look them up. Cost: stuck. The task T0511 shows a good reply has to explain "0.5 is no better than chance", but the file gives Copilot nothing to say this from.
8. **L49–50**: "The Markov blanket (`table:markov-blanket`); describe's Gaussian graphical model". Neither term is explained. The file also lists describe's part under a heading about explore's parts. Cost: stuck. I only learned what a blanket is from 06 R14 and the Report code.
9. **L54–58**, the Words paragraph: "Never write (split by a hyphen): signif-icant (give the estimate, interval and n); ... nor-mal, of data (its words on skew)".
   - Packed into one paragraph, it is hard to see which bracket belongs to which banned word.
   - "nor-mal, of data" reads as two items, "normal" and "of data". The old wording was "said of data".
   - The old table also banned "signif-icance" and "pro-ven". Both are gone, so a reader cannot tell whether they are now allowed.
   - Cost: a reread, twice.
10. **L104 against L121–122 and C4 (L156)**:
    - R13 says to write the p-value "last". C4 says "any p-value comes last".
    - W1's reply puts the p-values after the interval and n, then adds a further sentence ("It is a Primary claim...").
    - I could not tell whether "last" means last in the claim or last in the reply.
    - Cost: a reread.
11. **L105–107**, R14: "Importance, curves and the blanket say what a model or the data lean on". "Lean on" is clear. But the rule groups the data's blanket with a model's importance without saying that the blanket is about the data, not about a model. Cost: a moment.
12. **L96**, R9: "(claims opening 'If the drawn graph is right')". 06 always says "right and complete". The shorter phrase made me wonder whether a different sentence was meant. 06's Words section (L83) does the same. Cost: a moment.
13. **L1**: "Reading a Report (EDA Helper 0.1.0)". The file now teaches parts added in 0.3, but the heading says 0.1.0. `version.txt` agrees (0.1.0), so this follows from the version not being raised, which is the user's decision. A reader still notices it. Cost: a moment.

### copilot/06-the-causal-graph.md

14. **L73–75**, R14: "The data's Markov blanket beside the drawn graph's (`record:markov-blankets`): the drawn one is the Target Node's parents, children and their other parents."
    - "The data's Markov blanket" is used without saying what it is.
    - "Their other parents" could mean the parents' other parents. The Report says "the children's other parents" (`report_effects.py` in `_blanket_comparison_html`).
    - Cost: stuck until I read the Report code.
15. **L49 of 05 and L73 of 06**: two near-identical ids, `table:markov-blanket` (explore) and `record:markov-blankets` (effects). Nothing tells them apart, so I had to check that both are real. They are: `run_plan.py:165` and `steps_effects.py:124`. Cost: a reread.
16. **L75–76**: "Drawing a column only in the data is the person's choice (W2)". You draw Nodes and attach columns, not draw columns. Cost: a moment.
17. **L77–79**, R15: "A 'What if' row (`table:what-if`), asked in the Run file's `effects.what_if`, sets a Node for every Unit. Quote it whole, inside 'If the drawn graph is right and complete', with its interval, or quote its warning."
    - "Sets a Node" has no "to a value".
    - "Inside" made me think the reply must add the wrapper. The Report's sentence already opens with it (`graph_conditional_sentence`).
    - "Its warning" appears from nowhere. A warning row reads "What if X were set to v? <warning>" and is not wrapped in the graph sentence, which the rule does not say.
    - Nothing says the interval only resamples simulated Units with the graph and regressions held fixed. The Report says so, and task T0607 depends on it.
    - The real id is `table:what-if-<version>-<target>` (`steps_effects.py:654`), not the bare `table:what-if`.
    - Cost: stuck.
18. **L20–25**, Terms: the Artifact term in 06 does not say that ids carry the graph version and Target. R15's bare id therefore looks exact. Cost: a moment.

### Task sets (dev-only, read as examples)

19. **T0607**: `report` and `must_cite` use `[table:what-if]`. A real Report cites `table:what-if-<version>-<target>`. T0606's `record:markov-blankets` is right.
20. **T0510**: cites `table:search-gain-delivery_days`, but 05 never mentions that Artifact. P8 and R11 cover it only as "the search". Cost: a moment.

## Sentences that claim more than their numbers show

- **T0606 good_answer**: "so weather is linked to the Target in the data but has no place near it in your drawing". "Only in the graph's blanket" does not mean "no place near it". Weather could also be in the data's blanket as another parent of a child (it need not be linked to the Target directly).
- **05 L86–87 (R6)**: "the data are consistent with any value in it". This turns an interval into a certainty over its whole range. It reads as stronger than a 95% interval supports.
- **05 L20 (Lead)**: "something there may not be measured". It is hedged, but it still offers a reason, while R7 says the reason stays open.
- No Report or Statistics guide sentence changed in this diff.

## The three costliest stops

1. **06 R15 (L77–79)**: the What-if rule. It is unclear who adds "If the drawn graph is right", "its warning" is undefined, the interval's narrow meaning is missing, and the id is a bare prefix that does not match the Toolbox (`table:what-if-<version>-<target>`).
2. **05 L47–50 with 06 L73–75**: PSI, adversarial validation, the Markov blanket (data's and drawn) and the Gaussian graphical model are named but never explained. 06's "their other parents" is ambiguous, and the ids `table:markov-blanket` and `record:markov-blankets` look nearly the same.
3. **05 L12–13**: "explore's end in the Target's name" lacks a noun and is wrong for the unusual-rows, PSI and adversarial ids, which end in the dataset's name, and for the leaderboard and interaction-segments ids, which add a label. Combined with the bare-prefix ids at L36–50, the exact ids R2 asks for cannot be read from the file.
