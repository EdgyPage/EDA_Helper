# Beginner reader: ticket 83, Unit keys written two ways

**What I read:** the ticket's diff, and the warnings and Report it produces.
- I printed the warnings from small tables.
- I ran the two new Report tests. Both passed. I read the Report of the one where every second delivery is respelled (`O00001` / `o-1`).
- That test reruns only the first step, "Read the Causal graphs and their datasets". I didn't judge the estimates' numbers in its Report, because they come from the earlier fixture.
- I didn't read the whole Toolbox's docstrings or a whole notebook. No public signature, Statistics guide entry or Copilot file changed.

The problem comes across on first reading: `"A-01" at order and "a-1" at ship`, and `the number 71` against `the text "71"`, needed no study. The stops are about size, what to do next, and one old sentence that contradicts the new one.

## Stops

**1. `eda_helper/report_effects.py:470-475` (Units section). Stuck.**
> "The run followed 8,851 Units across the Nodes. 35.6% of the 8,851 Units have no Target value. Not all of them are known to have stopped before deliveries, the last Node: some weren't matched..."

- I expected to learn how many are really unfinished and how many are a spelling problem. "Some" doesn't say.
- I did the sums from three places. The rows-dropped table gives 3,149 without a Target value, and the warning gives 2,851 respelled. So about 2,851 of 3,149 (roughly 9 in 10) are spelling, and about 298 of 6,000 orders (5%) had no delivery under either spelling.
- 8,851 confused me too, since there are only 6,000 orders. The reason ("each such Unit counts as two") comes later, in the warning, and nothing links it to 8,851 or 35.6%.
- Suggestion: put the count in place of "some", and say here that the total counts such Units twice.

**2. `eda_helper/report_effects.py:473` and `eda_helper/units.py:986`. Stuck.**
> "make the keys alike in a Cleaning script and run again"

- Run what again? I would have re-run this effects run.
- `CONTEXT.md:215` says that Preparation runs a Cleaning script. `CONTEXT.md:779-781` says that a Clean dataset is never changed, only given a next version, and that a Run file names exact versions. So re-running effects alone would read the same keys and give the same warning.
- The missing steps seem to be: run prepare again with the script, then point the Causal graph or Run file at the new version.
- It also doesn't say which of the two datasets to fix. Either would do, and saying so would help.
- This counts as a `CONTEXT.md` lookup.

**3. `eda_helper/effects_models.py:1269`, unchanged by this ticket. Stuck, because it contradicts the new text.**
> "...% of the run's Units hadn't reached the end, so they aren't in this estimate, which holds for the Units that did."

- This sentence follows each estimate on a Target and has no branch for unmatched keys. From the code, a real run would say here that 35.6% "hadn't reached the end", while the Units section says that not all of them are known to have stopped.
- It is the false claim the ticket sets out to remove, on the page a reader is likeliest to open. A reader who sees only Effect estimation never learns of the key problem.
- The ticket's Comments name `steps_effects._with_reached_note` as left over, but not this sentence. The file is outside the ticket's Files, so it is the maintainer's call.

**4. `eda_helper/units.py:985-986` (warning). Reread, twice.**
> "Within each of the two datasets, no different keys would become one that way."

- "No different keys would become one" is hard to parse, and "that way" points back two sentences.
- It doesn't say why I should care. It is reassurance that the spellings probably are the same Units, but only the other branch explains the sign.
- Suggestion: "Neither dataset has two keys of its own that differ only this way, which fits their being the same Units."

**5. `eda_helper/units.py:981-983` (warning, other branch). Reread.**
> "But 3 different keys at order would then be the same as another key there, a sign that these spellings can be different Units."

- I read "3 keys, plus another", so 4. It means that A-01, A01 and A_1 are the three.
- No example is given, though one is given for the two Nodes. I would need one to "Check them".

**6. `eda_helper/units.py:62-63` (Nodes' table). Reread.**
> "Units shared with the Target's Node" | "Units written another way at the Target's Node"

- In the Target's own row these read 5,702 and 0. The 5,702 is the Node sharing with itself, and the 0 looks as if deliveries has no problem, when it is one of the two sides.
- The caption explains neither. A blank, or a few words in the caption, would do.

**7. `eda_helper/units.py:924-931` (Nodes' table caption). Reread.**
> "...the Units with an event counted, and the Units whose key, as written, is also at the Target's Node, whether or not their events count."

- This is one sentence covering five columns, with a bracket in the middle. I had to count along the headers to place each part.
- "Whether or not their events count" took a guess: it means that the shared count can be larger than the column before it.

**8. `eda_helper/units.py:989` (warning). A moment.**
> "they would have 2,851 more Units in common"

- More than what? The number already in common (also 2,851 here) is only in the table below. "2,851 more, beside the 2,851 that match as written" would settle it.

**9. `eda_helper/report_effects.py:474-475`. A moment.**
> "and reached the end, estimated as a Target of its own, counts them as Units that didn't."

- "Reached the end" has no quotes, so the sentence seems to break in the middle. The guide writes it in quotes.

**10. `CHANGES.md:167-169`. A moment.**
> "Before, it said that the Unit never reached the Node."

- "The Node" is any Node here. The Report says "the last Node".

**No stop:** the rows-dropped reason in `report_effects.py:356`, the heading "Warnings about the data's Unit keys and times", and the module docstring at `units.py:24-25`.

## Sentences that claim more than their numbers show

- **"5.0% of the run's Units hadn't reached the end"** (`effects_models.py:1269`): false for unmatched Units, as in stop 3. The 5.0% is the fixture's earlier number.
- **"some weren't matched, because their keys seem to be written another way there"** (`report_effects.py:471`): "weren't matched" is stated as fact, with no size. The warning below it says only "may be written two ways".
- **"The run followed 8,851 Units across the Nodes."** (`report_effects.py:481`): if the spellings are the same Units, it followed about 6,000. The sentence has no hedge.
- **"so each such Unit counts as two"** (`units.py:991`): certain, though the same warning says that they may be different Units. "If they are the same" belongs here.
- **"the Report states the share that didn't"** (`docs/guide/total-effect-model.md:79`, unchanged): where keys are written two ways, the share now stated mixes unfinished and unmatched Units.

Smaller, also unchanged: the caption at `eda_helper/steps_effects.py:259-260` still says "the share that hadn't reached the last Node and each warning about the data's times". Both parts are now out of step with the Units section.

## The three costliest stops

1. **Stop 3:** the sentence after each estimate still says the unmatched Units "hadn't reached the end", contradicting the new text.
2. **Stop 2:** "make the keys alike in a Cleaning script and run again" would send me to re-run the wrong thing.
3. **Stop 1:** "some" hides that about 9 in 10 of the Units without a Target value are a spelling problem, and 8,851 isn't explained where it appears.
