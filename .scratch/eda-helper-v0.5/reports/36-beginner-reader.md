# Beginner reader: ticket 36, kernel SVM within the memory limit

**What I read.** I read the diff from `18ebc06` in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-36`:
- the `CHANGES.md` entry
- the new Report sentences
- the changed docstrings
- the guide entries the search path links to or that cover this model: `guided-search.md`, `successive-halving.md` and `approximate-kernel-svm.md`

I did not run a whole Workflow. I printed the new sentences by calling the sentence function with made-up sizes. The diff changes no guide or Copilot file.

**The sentence as printed for a yes/no Target:**
> The search tried only settings of approximate_kernel_svm whose fit is estimated to need at most 1 GB of memory. That is at most 26,843,545 rows times components (the kernel columns the fit makes). The rows are all the Training rows the fit may read, with any that class balancing adds. The search left out larger pairs of the rows and components settings.

It gives 33,554,432 for a number Target and 12,201,611 for eight classes.

## Stops

**1. `eda_helper/steps_explore_models.py:2112`. Stuck.**
> "That is at most 26,843,545 rows times components (the kernel columns the fit makes)."
- I expected something I could compare with my settings, such as "at 50,000 rows, up to 536 columns".
- I got a product of two settings in the tens of millions. I first read it as "26,843,545 rows". I had to divide by hand to learn which pairs were tried.
- The limit changes with the number of classes, and nothing says so. Two Targets in one Report would show different numbers for the same 1 GB.

**2. `eda_helper/steps_explore_models.py:2113-2115`. Stuck.**
> "The rows are all the Training rows the fit may read, with any that class balancing adds. The search left out larger pairs of the rows and components settings."
- "Rows" means two things here: the rows a fit reads, and the `rows` setting. With 500,000 Training rows and `rows` at 50,000, I could not tell which one to multiply.
- The code uses the smaller of the two, but the sentence never says so. "May read" is the only hint.
- `approximate-kernel-svm.md:49` ("limits the number of Training rows the model reads") settled it, but the new sentence does not point there.

**3. The guide does not mention the memory limit. Stuck.**
- `docs/guide/approximate-kernel-svm.md:31`: "The search draws only up to the limit." I took this to be the Report's limit. It is the older column limit, for Targets of classes only. The entry's only memory threshold is the Run plan's warning at line 60.
- `docs/guide/approximate-kernel-svm.md:48-49` still gives 100 to 1,000 and 10,000 to 200,000 as the ranges, with no word that the search may not reach the top of both together.
- `docs/guide/successive-halving.md:18-19`: "Every eligible model starts with its default settings." This is no longer always true. By the stated formula, the default of 50,000 rows and 300 columns passes 1 GB from six classes up, so the search starts from fewer columns.
- The search path links to `guided-search` and `successive-halving`. Neither mentions a memory limit.

**4. `eda_helper/steps_explore_models.py:2107-2108`. A reread.**
> "The search tried no settings of approximate_kernel_svm, because even its smallest fit would need more than 1 GB of memory. Its plain fit is not affected."
- If the smallest fit is too big, how can the plain fit, at larger default settings, still run? I read it twice as a contradiction.
- It means that the limit applies only to the search and the plain fit still runs, at whatever memory it needs.
- It also conflicts with the paragraph at the top of the same section (`report_explore_leaderboards.py`, `_search_description`): "Successive halving then tried settings for each model".

**5. The longer sentence never mentions the plain fit. A reread.**
- After "tried only settings ... at most 1 GB", I assumed no fit of this model in the Report passes 1 GB. The plain fit can, from six classes up at the default settings with 50,000 rows. Only the "no settings" version mentions the plain fit.

**6. `CHANGES.md:28-29`. A reread.**
> "Picks and scores can differ from 0.4's only where a Study is large enough to meet the limit."
- I wanted to know whether my Study is large enough. The only size given is "200,000 rows with 1,000 kernel columns", so I assumed it was not.
- By the formula, a yes/no Target meets the limit at about 27,000 Training rows with 1,000 columns, and an eight-class Target at about 12,000. The number of classes matters as well as the size.

**7. `CHANGES.md:29`. A reread.**
> "Settings you give in the Run file are used as before."
- I did not know what "as before" was. I could not tell whether settings in `suite.settings` escape the limit for the plain fit, for a pinned model, or in the search too.

**8. `CHANGES.md:14` and `CHANGES.md:22`. A moment.**
- Two bullets in a row start "**The approximate kernel SVM.**" and each describes a "limit". I checked whether the second repeated the first. One limits columns and the other limits memory.

**9. `eda_helper/steps_explore_models.py:2107` and `2111`. A moment.**
- The sentence uses the code name `approximate_kernel_svm`, where the guide and `CHANGES.md` say "the approximate kernel SVM". The name does match the Run file, so I could still find it.

**10. `eda_helper/halving.py`, the `candidates_of` docstring. A reread. An analyst is unlikely to open it.**
> "`setting_ranges` gives a setting the limits this draw keeps within: those the data sets, or narrower ones than the vetted range."
- "Those the data sets" first read as "the datasets".
> "`fit_memory` gives the stated bytes of one fit on every Training row it may read"
- "Stated" means estimated from a formula. I learned that only from `costs.py`.

These parts read cleanly: "at most 1 GB of memory by the Toolbox's estimate", "gives its share of the budget to the other models", and the gloss "(the kernel columns the fit makes)".

## Sentences that claim more than their numbers show

- `steps_explore_models.py:2107-2108`: "even its smallest fit **would need** more than 1 GB of memory". This is a formula's estimate stated as fact. The other version says "is estimated to need".
- `steps_explore_models.py:2108`: "Its plain fit **is not affected**." This reads as "the plain fit is fine". It shows only that the limit was not applied. That fit may itself need more than 1 GB.
- `CHANGES.md:28-29`: "can differ from 0.4's **only where** a Study is large enough". This leaves out the number of classes, which also decides it.

I found no causal claim and no "significant" without a size in the changed text.

## The three costliest stops

1. **Stop 1:** "at most 26,843,545 rows times components". The number is exact but unusable without hand division, and its dependence on the number of classes is not stated.
2. **Stop 3:** the guide says nothing of the memory limit, uses "the limit" for a different one, and says every model starts at its defaults.
3. **Stop 2:** "rows" means both the setting and the rows read, and the rule (the smaller of the two) is missing.

One wording that would have saved me stops 1, 2 and 5, with the user to decide: "The search tried approximate_kernel_svm only at settings estimated to need at most 1 GB of memory. For this Target, a fit that reads 50,000 rows could have up to 536 kernel columns, and one that reads 200,000 up to 134. A fit reads the `rows` setting or all its Training rows, whichever is fewer, counting rows class balancing adds. The plain fit has no such limit." Those figures are for a yes/no Target.
