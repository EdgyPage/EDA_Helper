Beginner-reader report: ticket 08 (report-consolidation, tidy), worktree .claude/worktrees/rc08, diff against bed42c0

**What a user sees change.** Only one thing changes on screen: the Confirmation Topic's question in `eda_helper/report_topics.py:41`. It is the h1 of the Topic page (`report_pages.py:159`) and appears in the overview's question index (`report_overview.py:108-112`). It now reads "Which findings held up on rows set aside for checking?", where it used to read "What held up when checked on independent data?".

Nothing else a user sees changes:
- The 17 public names are unchanged; `test_public_names.py` renames only tests.
- The removed names (`analytical_inputs`, `topic_registry`, `run_plan.PROPOSAL_ID`, `runtime_growth.compare_components`, the `dimensions_only=` keyword) are internal. Nothing in `docs/`, `copilot/` or the notebooks names them.
- The new constants and `dataset_dimensions_of` are internal.

I did not run a full Workflow to regenerate a Report, because only that one string changed. I read where it renders instead.

## Stops

1. **`docs/main-readme.md:733`: "- Open the question about independent data for "The Confirmation part"."**
   - Expected: following the README's Explore walkthrough, I scan the Topic index for a question about independent data.
   - Confusion: Explore's index now says "Which findings held up on rows set aside for checking?". Nothing in it says "independent", so the README points at a question that no longer exists in those words. I had to work out that "rows set aside for checking" is the "Confirmation part" by going to CONTEXT.md:183 ("**Confirmation part**, reserved for independent checks"). That counts as a glossary stop.
   - Cost: stuck. I could only match the README to the index by elimination (it is the one unclaimed question).
   - The ticket's Files leave out main-readme, so this is drift the ticket creates.

2. **`eda_helper/report_topics.py:41`: "Which findings held up on rows set aside for checking?" against `eda_helper/workflows.py:346`: question="Which estimates held up on independent data?"**
   - Expected: the same Topic key, `confirmation`, asks the same kind of question in every Workflow.
   - Confusion: Explore now says "rows set aside for checking", while Effects still says "independent data". Reading both Reports, I wondered whether these are two different kinds of check, for example whether Effects uses outside data. They are the same Confirmation part of the Split.
   - Cost: a reread, plus a glossary lookup.
   - Also not updated: `docs/adr/0002-report-topics.md:97` and `:134` still quote both old questions. The Answer already lists this for the maintainer.

3. **`report_topics.py:41`, the word "findings", read against the page it heads.**
   - Expected: "findings" means effects or relationships, as in CONTEXT.md:377 ("The findings of one run, organized into Topics").
   - Confusion: Explore's Confirmation page holds the chosen models' scores. `report_explore_confirmation.py:63` says "Each chosen model's score on the Confirmation part is exploratory …", and `report_explore.py:90` says "Confirmation checks selected results and cannot make them primary." So the question asks about "findings" but the page answers with model scores, and I had to work out that a model's score counts as a finding.
   - Cost: a moment.

4. **"rows set aside for checking": set aside by whom, and when?**
   - Expected: something tying it to the Split, which the README introduces at `main-readme.md:213`.
   - Confusion: the phrase is plain English, but it names neither "Confirmation" nor "Split". Without the glossary I could not tell it was the Split's third part and not, say, the rows the unusual-row check flags.
   - Cost: a moment. It is folded into stop 1 when reached from the README.

5. **`eda_helper/run_summary.py:688`: reason = "Missing baseline or workload."**, shown through `run_summary.py:783` as "no Workflow total. Missing baseline or workload".
   - Expected: a reason I could act on.
   - Confusion: "workload" is not a word I know here. It turns out to be the "explore, N rows and M columns" label built a few lines above. In practice this branch looks unreachable: `name` is a run folder's name and `workload` is a non-empty f-string. So a user probably never sees it; if they did, it would stop them.
   - Cost: a moment.

6. **`eda_helper/report_library.py:29-30`, comment: "The keys of the library's sections that share their pieces one at a time: the Test ledger's pages (each key this prefix and its first row's number), the lineage and Methods."**
   - Confusion: "share their pieces one at a time" needed a reread before I saw it means selective sharing per row or fragment. "each key this prefix and its first row's number" is missing a verb.
   - Cost: a reread. This is a maintainer comment, not something a user sees.

## Sentences claiming more than the numbers show

- `report_topics.py:41`: "Which findings held up on rows set aside for checking?" "Held up" suggests a pass/fail verdict. The page answers with scores it calls "exploratory" (`report_explore_confirmation.py:63`), and with "no difference was shown between the two on the Confirmation part" (`:108`), which is a failure to reject, not a confirmation. The old wording ("What held up …") had the same verb, so this is not new to the ticket. Something like "How did the selected results score on rows set aside for checking?" would claim less.
- `workflows.py:346` (unchanged): "Which estimates held up on independent data?" Same point as above.

The ticket changes no Statistics guide text and no other Report sentence.

## The three costliest stops

1. `docs/main-readme.md:733`: the README still sends the reader to "the question about independent data", which Explore's index no longer has (stuck).
2. Explore's "rows set aside for checking" against Effects' "independent data" for the same `confirmation` Topic (`report_topics.py:41` vs `workflows.py:346`): the inconsistent wording looks like two different checks (reread plus glossary lookup).
3. "findings" in the new question, when Explore's Confirmation page shows model scores marked exploratory (`report_explore_confirmation.py:63`) (a moment).
