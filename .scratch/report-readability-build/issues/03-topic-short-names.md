# Topic short names, the question as subtitle

Type: task
Status: resolved
Blocked by: 02, 13

## What to build

A Topic is found by its answer (D03). Each Topic in `report_topics.TOPICS` gets a short name
(Causal structure) for the rail, the index and the page title; its question becomes a one-line
subtitle. The six questions `workflows.py` overrides keep their overrides as subtitles.

## Files

- eda_helper/report_topics.py
- eda_helper/workflows.py (the six overrides)
- eda_helper/report_pages.py (the page's heading)
- eda_helper/report_overview.py (the Topic index)
- tests for each

## Implements

D03 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- Every Topic has a short name; the index and each page's title use it.
- The beginner reader reads the names; its report is linked here.
- The Definition of done.

## Comments
- Tests phase: `test_report_topics.py`'s `test_every_topic_is_found_by_a_short_name_its_question_says_what_it_is_for`, `test_the_six_overridden_questions_stay_as_subtitles_under_the_topic_s_name` and `test_a_topic_asked_in_its_own_words_is_named_and_subtitled_by_the_topic` (seam: `Topic.name` in `TOPICS`, `PlannedTopic.name`/`.question` from `planned_topics`; names pinned to the prototype's `SHORT` where it has one); `test_report_pages.py`'s `test_every_page_of_a_topic_is_titled_by_its_short_name_with_its_question_beneath` and `test_a_workflow_s_own_question_is_the_subtitle_under_the_topic_s_name` (seam: `render_topic`, `<title>` opens with the name, `<h1>` is the name, the next element a `p.subtitle` holding the question); `test_report_overview.py`'s `test_the_topic_index_names_each_topic_by_its_short_name_beside_its_question` and `test_the_topic_index_keeps_a_workflow_s_own_question_beside_the_topic_s_name` (seam: `render_overview`'s `#topics` entries open with the name, the link reads the name, the question stays beside it). Outside Files for the builder to weigh: `docs/main-readme.md` says `Open "<Confirmation question>"` (held by `test_each_confirmation_question_is_quoted_in_its_workflow_s_own_words`) and ADR 0002's tables name Topics differently from the prototype (e.g. Exploratory data analysis, Diagnostics); `Topic(...)` in `report_library.py` and `report_publish.py` will need a name (a caller update).
- Implement phase: `Topic` and `PlannedTopic` carry `name`; every Topic in `TOPICS` has one (the prototype's `SHORT` where it gives one; the other twelve chosen here: Data preparation, Population and sampling, Preparation impact, What-if analysis, Patterns over time, Change detection, Period comparisons, Recurrence, Experimental design, Design integrity, Factor interactions, Forecasts). `report_pages.heading_html` gives the page `<title>` `Name: question` and `<h1>Name</h1><p class="subtitle muted">question</p>` (the existing `.muted` style, so no CSS change in `page.py`); a Topic with no question (the library, the gallery) gets the `<h1>` alone. `page_warning` now puts the size notice after the subtitle (`HEADING_END`), not between it and the `<h1>`. The index reads `<a>Name</a> <span class="muted">(question)</span> — status`. `workflows.py` needed no change: the six overrides already flow to `PlannedTopic.question`. Caller updates outside Files: `Topic(...)` in `eda_helper/report_library.py` (name "Evidence library", question "") and `eda_helper/report_publish.py` (the gallery, name its label). Left for the maintainer: `report_gallery.py`'s placement labels still read the Topic's question, and `docs/main-readme.md`/ADR 0002 still name Topics by question or older names.
- Review fixes, Standards: fixed `planned_topics`'s `item.question or topic.question` (back to a plain `if`); removed the D03 citations from `Topic`, the page heading's docstring and the overview's comment (plain words instead); `page_warning` now raises `ValueError` for a page with no `<h1>` instead of claiming a warning it never inserted; the subtitle's opening tag is one constant, `report_pages.SUBTITLE`, which both the heading and `HEADING_END` use; `heading_html` is renamed `title_and_heading` and the overview's `asked` is `question_html`; the overview builds one `<li>` shape for a status entry and a completed one.
- Review fixes, declined (Standards): `Topic.question == ""` for a page with no question stays: a `str | None` question would ripple through every `Topic`/`PlannedTopic` reader for two pages (the library and the gallery), and `if not topic.question` is the plain `if` the rules ask for. `(name, question)` in `render_overview` stays a local tuple: it lives in one function. `title_and_heading` stays in `report_pages`: `Topic` sits in the lower module, as the reviewer allowed.
- Review fixes, Spec: the beginner reader's report is the Definition of done's step, run by the workflow after the build phases, not by a builder phase. No rail exists in `eda_helper/` yet; the name is on `Topic` for the ticket that builds it. `report_gallery.py`'s placement labels (still the question) are outside Files and left for the maintainer, as the Implement note says. `report_history.py`'s fingerprint keeps `topic.question` and not `name`: names live in the Toolbox's code, and the fingerprint already holds `toolbox_version()`, so a rename ships with a version that invalidates the cached pages.
- 2026-12-17, wording phase: the beginner reader's report is [reports/03-beginner-reader.md](../reports/03-beginner-reader.md) (saved verbatim but for its paths, written from `<scratchpad>` and `<temp folder>`, since no tracked file may hold an absolute one). Fixed its wording stops: 4 (Graph checks asks "Does the observed evidence contradict the proposed graph's assumptions?", so its subtitle no longer points back to a question not on the page), 8 (`Topic`'s docstring says the question is the subtitle where there is one, and the library and the gallery have none) and 9 (the missing-`<h1>` refusal says the Toolbox built the page wrong and to report it as a bug). Left for the user, as each changes a name or what the page shows, or needs an edit outside Files: 1 (`docs/main-readme.md`'s Report steps name Topics by question), 2 (names against `CONTEXT.md`'s entries; Model checks and Graph checks have none), 3 ("Segments and leads" and the defined term Lead, and periods' subtitle under it; the name is pinned by the tests phase), 5 (the index line's shape), 6 ("Model selection" over forecast's methods), 7 (Data preparation beside Preparation impact; "sampling"), the "claim more than they show" list (Causal structure, Robustness), and maintainer notes A (`report_history.py`'s fingerprint) and B (`report_gallery.py`'s labels). `docs/adr/0002-report-topics.md:130` still quotes the old Graph evaluation question.

- 2026-12-17, fix phase: "Preparation impact" held a banned causal word ("impact", `wording.BANNED_OUTSIDE_THE_CONDITIONAL`), so every Prepare Report failed its honesty check; the Topic is now named "Before and after preparation" (no test pins this name). The Describe EDA part heading "Preparation impact" (`report_describe.py:168`, outside Files) and ADR 0002 still use the old wording, left for the maintainer.
