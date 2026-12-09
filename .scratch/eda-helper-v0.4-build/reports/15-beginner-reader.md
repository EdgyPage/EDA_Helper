Beginner-reader report: build ticket 15, experiment designs and checks
Worktree: its worktree, diff against 8eee406.

The user's request in this run ("Explain the slowdown fix... the interaction effects was running past the first interaction effect model fit") is not what this task covers, and nothing below answers it. Ticket 15's diff does not touch the interaction-screen slowdown. That is in commit 4b16524 / c75d7f7 on dev and needs its own explanation.

What I read: the module docstring and the 5 public functions and 5 records in eda_helper/designs.py, `split.standardized_mean_difference`, `OUT_DESIGNS`, and the 4 new guide entries in docs/guide/ (aliasing.md, factorial-designs.md, lenth-pse.md, sample-ratio-mismatch.md). No Workflow notebook or Report calls `designs` yet (a grep found no caller outside designs.py), so steps 3 and 4 had nothing new to read. Instead I ran the functions on small synthetic data to see what they return.

## Stops

1. **eda_helper/designs.py:404** (private `_contrasts`, but the module docstring at :13-15 makes the same claim): "a 2-level term +1 against -1 at the centre of the others". I expected a 2-level Factor's effect, in a design that mixes it with a Factor of 3 levels, to be averaged over the other Factor's levels. To check, I ran a:{hi,lo} x b:{x,y,z}. The true lo-less-hi effect was 0 at b=x, 4 at y and 8 at z. `effects` reported `a` = -0.24 (interval -0.50 to 0.03), while the ANOVA gave `a` F=2540, p~1e-216. The setting is "0 elsewhere", which with treatment coding means b at its first level, not the centre. So the effects table says "a does nothing" and the ANOVA beside it says "a is huge". I could not reconcile the two from the docs. **Stuck.**

2. **designs.py:13**: "Each 2-level factor is coded -1 for its first level and +1 for its second". "First" here means sorted order, so a Factor with levels "hi" and "lo" is coded hi=-1, lo=+1, and the effect named `a` is "lo less hi". The effects table's row name (`a`) never says which level is subtracted from which. Multi-level rows do say it ("b: y less x"). I had to work out the sign from `design.levels`. **Reread, close to stuck.**

3. **All 5 public functions** (`design_of`, `effects_of`, `lenth_pse`, `sample_ratio_of`, `balance_of`, designs.py:148, 278, 515, 546, 572) have no `>>>` example. I expected one per my reading order. Without one I couldn't tell:
   - whether `columns: Mapping[str, pd.Series]` accepts a DataFrame (it does, but nothing says so);
   - that `design_of`'s result is what `effects_of` takes;
   - what `effects` looks like.

   **Reread across functions, then ran code.**

4. **designs.py:281**: "What `design`'s Factors do to `target`: each two-way interaction, and each three-way one of `three_way`'s lists of three Factors; the standard errors clustered by `randomized_by` where it isn't the row; and, where `compliance` (yes where a row got its assignment) says some rows didn't, what being assigned did (intent to treat); each interval at confidence `level`." This first line is one 60-word sentence carrying four arguments, which makes a poor cheat-sheet line. I also wasn't told that a numeric 0/1 Target is silently read as yes/no and switched to a Logit in percentage points. That is in the ticket's Comments, not the docstring. **Reread.**

5. **Unreplicated 2^3 run** (factorial-designs.md "Its effect size" and lenth-pse.md:18). The same result gives both t-intervals and Lenth's margin, and they disagreed. `t x s` = -0.53 with interval -0.99 to -0.07, which excludes 0, while Lenth's margin was 1.28, which says it doesn't stand out. Neither guide says which to read when they conflict, or that the intervals rest on very few residual degrees of freedom (here 1). **Stuck on which verdict to report.**

6. **lenth-pse.md:18**: "On every unreplicated factorial design with a number Target". The code (and the ticket's review fix) gives Lenth only when every Factor has 2 levels. My unreplicated general factorial got none, and I went looking for why. **Moment.**

7. **designs.py:4**: "One factor of two groups is an A/B test". CONTEXT.md lists "A/B test (one design of many)" under _Avoid_, and "factor" is lower case here and at :13 but "Factor" elsewhere. I looked up the glossary to see whether "factor" and "Factor" were different things. **Counted as a stop. Moment.**

8. **designs.py:10**: "A block (such as the day a run was made) is a fixed term." I didn't know "fixed term", and nothing says what it is fixed as opposed to. factorial-designs.md:22-23 helps: "so the day-to-day spread is taken out of the comparison". **Moment.**

9. **designs.py:17**: "tested by a Type II ANOVA". At Green Belt level I know ANOVA but not its "Types". factorial-designs.md:61-64 explains it, but only at the end, under "Going further". **Reread.**

10. **designs.py:21**: "standard errors are clustered by the unit of randomization ... (the ANOVA's tests are not)". "Clustered" standard errors are past Green Belt. factorial-designs.md:34-36 ("widens the intervals to match") was enough for intervals. The aside then leaves me with intervals that are clustered beside ANOVA p-values that aren't, and I didn't know which to believe. **Reread.**

11. **factorial-designs.md:67** and designs.py:18: "with its interval by the delta method", "read in percentage points at the design's centre". The delta method isn't explained anywhere. "The design's centre" for a yes/no Target hits the same first-level problem as stop 1 in a mixed design. **Moment.**

12. **lenth-pse.md:3**: "Level: Beyond", and on all 4 entries "Source checked: no". I had to find docs/guide/_template.md to learn that Level is a reader tier and that "no" means the sources weren't read first-hand. I first took "no" to mean the method itself is unverified. **Moment.**

13. **aliasing.md:21-23**: "Of each aliased pair only the first is fitted." Which term counts as "first" depends on the order terms are listed (main effects, then pairs in Factor order). My half fraction gave "t x c is aliased with p x s", and I had to work out why `t x c` was kept. Main effects aliased with three-way interactions are never named in `alias_lines`; only "Going further" (aliasing.md:46-47) says so. **Reread.**

14. **factorial-designs.md:49**: "An interaction's effect is how much one Factor's effect changes between the other's two levels, halved." "Halved" stopped me. It is correct for -1/+1 coding, but I had to derive it. **Reread.**

15. **split.py `standardized_mean_difference`** docstring: "`codes` are whole numbers from 0, one per row, such as each row's part or group." It didn't say which of `first` and `second` is subtracted from which until I reread "mean of the rows coded `first` less...". **Moment.**

## Sentences that claim more than their numbers show

- designs.py:565, the `sample_ratio_of` warning: "the groups' sizes differ from the plan more than chance allows". This is a certainty with no size. The warning prints only "p < 0.001", never the counts or the gap. sample-ratio-mismatch.md:23-24 quotes it the same way, and the entry's own "effect size" section (:29-31) shows that a size belongs beside it.
- designs.py:595, the `balance_of` warning: "the groups weren't alike to begin with". One column past an SMD of 0.1 becomes a verdict on the whole groups.
- designs.py:281: "What `design`'s Factors do to `target`". Causal wording. The glossary allows it only for randomly assigned Factors, but nothing here checks that assignment was random: a failed sample-ratio or balance check doesn't change the wording.
- designs.py:404 / :13-15: "at the centre of the others". This is false for a design mixing 2-level and multi-level Factors (stop 1). It shows an effect at one level of the other Factor as if it were the overall effect.
- factorial-designs.md:34-36: "the standard errors are clustered by it, which widens the intervals to match". "To match" promises a correct width. With few clusters (t on clusters-1 df) that is not assured.
- lenth-pse.md:28: "temperature's effect (10.2) and speed's (6.1) pass it; the other effects don't." "Pass" is a verdict with no error rate. Lenth's margin is per effect, so with many effects some noise effects will pass. The entry doesn't say so (no multiple-comparison note).

## The three costliest stops

1. Stop 1 (designs.py:404, :13-15): in a mixed design the reported 2-level effect is at the other Factor's first level, not its centre. The effects table and the ANOVA contradict each other.
2. Stop 5 (factorial-designs.md / lenth-pse.md): the t-intervals and Lenth's margin give different verdicts on an unreplicated design, with no guidance on which to read.
3. Stop 2 (designs.py:13): a 2-level effect's sign follows sorted level order, and its row name never shows which level is subtracted.
