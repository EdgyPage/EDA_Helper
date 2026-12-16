# One renderer per shared Topic

Type: task
Status: resolved
Blocked by: none

## What to build

The ADR: "Define each Topic once. Workflows share its structure and supply the evidence relevant
to the current run." `eda_helper/report_shared_topics.py` (Report build ticket 10) is called by
no Workflow; each renders the shared Topics its own way:

| Topic | Rendered in |
|---|---|
| `data_quality` | `report_prepare.py:129`, `report_describe.py:135`, `report_explore.py:168` |
| `eda`, `data_stability`, `process_performance` | `report_describe.py:142/155/159`, `report_explore.py:186/231/236` |
| `confirmation` | `report_explore.py`, `report_effects.py:190`, `report_forecast.py:170` |
| `effect_estimation` | `report_effects.py:157`, `report_experiment.py:145` |
| `temporal_structure` | `report_periods.py:119`, `report_forecast.py:122` |
| `model_selection` | `report_explore.py:259`, `report_forecast.py:144` |
| `segments_and_leads` | `report_explore.py:291`, `report_periods.py:199` |

Give each shared Topic one renderer, in `report_shared_topics`, that every Workflow calls with
its own evidence and `links`. Where Workflows differ legitimately (Effects' scenarios against
Experiment's design read), the renderer takes the difference as evidence, not as a second
renderer. Describe and Explore render EDA, Data stability and Process performance from the same
steps, so one renderer serves both.

- Prepare's `data_quality` takes `links` like the rest, so `Contribution.uses_links` and
  `PlannedTopic.uses_links` (`report_topics.py:132`) go.
- `report_shared_topics._links` gives way to `report.citation_chips`; its reach into
  `report._claim_numbers` and `report._assumptions_html` becomes public names.
- Three classes are named `Finding` (`leakage.py:82`, `report_overview.py:16`,
  `report_shared_topics.py:17`). Keep `report_overview.Finding` as the Report's; rename or
  merge the shared-topics one.

## Files

- `eda_helper/report_shared_topics.py`, `report_topics.py`, `report.py` (the two helpers made public)
- the seven Workflows' `report_*.py` where they render a shared Topic, and `report_explore_*.py`
- `tests/toolbox/test_report_shared_topics.py` and the Workflows' Report tests
- `tools/toolbox_registry.py` if a layer changes; `tests/toolbox/test_public_names.py`

## Done when

- Each shared Topic has one renderer, which every Workflow that publishes it calls; a test holds
  that no Workflow module renders a shared Topic's sections itself.
- `uses_links` is gone; one `Finding` among the Report modules.
- The Reports pass `report_checks.py`; the full walks of the touched Workflows pass.
- The beginner reader has read the shared Topics' wording where it changed; report linked here.

## Answer

## Comments

- Tests phase: `tests/toolbox/test_report_shared_topics.py` pins the seam `report_shared_topics`: one renderer per shared Topic named by its key (`data_quality`, `eda`, `data_stability`, `process_performance`, `confirmation`, `effect_estimation`, `temporal_structure`, `model_selection`, `segments_and_leads`), which each Workflow's Contribution renderer must call, with no Workflow Report function it reaches building a `Section` itself (`test_a_workflow_renders_a_shared_topic_only_through_its_renderer`, a code-object walk of each renderer); `shared_sections(topic, claims, population=, links=)` citing through `report.citation_chips` (a lost Citation now shows as `cite-missing`, not a ValueError) and the shared-topics `Finding` renamed `SavedClaim`; `uses_links` gone from `Contribution`/`PlannedTopic` and every Topic renderer taking `(inputs, links)`; one `Finding` class among `eda_helper/report*.py`; `report.claim_numbers`/`report.assumptions_html` public and no `report._*` reach from the shared module. If the builder folds `shared_sections` into the per-Topic renderers, its principle tests move with it.
- Tests phase, outside edit: one-argument test renderers made `(inputs, links)` and `uses_links=True` dropped, in `tests/toolbox/test_report.py`, `test_report_estimates.py`, `test_report_publish.py` and `test_run.py` (`graph_sections`, `publication_run`'s `distributions`/`checks`), since every renderer now gets the links.
- Tests phase, for the builder: `diagnostics` and `hypothesis_testing` are published by both Explore and Experiment but are not in this ticket's table, so the tests leave them out of the shared set; say in the build whether they should be shared too.
- Implement phase: `report_shared_topics` holds one renderer per shared Topic, named by its key, each taking the Workflow's evidence as `Part`s (key, heading, HTML) and building the Topic's Sections; every Workflow's renderer for a shared Topic (Prepare, Describe, Explore, Effects, Experiment, Forecast, Periods) now gathers its Parts and calls it, with section keys, headings and wording unchanged. Choice left open: the Workflows read different steps, so what each section says stays with them; the shared renderer owns the Sections, not the text (a later ticket can lift shared pieces such as Describe's and Explore's preparation comparison, which lives in `report_prepare`, a layer above). `shared_sections` cites through `report.citation_chips`/`report.guide_link` and the Test ledger anchor at `links.level`, its `Finding` is `SavedClaim`; `report.claim_numbers`/`assumptions_html` are public; `uses_links` is gone and every renderer takes `(inputs, links)` (Prepare's `data_quality`/`population_and_sampling` now use the plan's links; `data_preparation`/`preparation_impact` lost their `links=None` fallback). `diagnostics` and `hypothesis_testing` stay unshared: not in the ticket's table, and Explore's model checks and Experiment's fit checks read unrelated steps.
- Implement phase, outside edits: callers updated to `uses_links`' removal in `eda_helper/workflows.py` (the Contributions) and `eda_helper/report_publish.py` (`render` always passes the links).
- Fix phase: `Part` now uses the one record spelling, `@dataclass(frozen=True, kw_only=True)` (`test_one_way` refused `frozen=True` alone), and every `Part(...)` call in the Workflows' Report files passes `key=`, `heading=`, `body=`; Describe gains `_part(section, body)` beside `_section` for its `(key, heading)` constants.
- Review fixes: `Part.section()` is now the one Part-to-Section conversion (the shared `_sections`, Explore's `_section`, Forecast's `_series_section`, Effects' `_target_sections`); Describe and Effects share one shape, `_part(section, body)` unpacking a `(key, heading)` constant with `_section` built on it (no more `ESTIMATES[0]`); Explore's `about` is `name`; the shared module's loop variable is `saved`, matching `SavedClaim`; the Test ledger link is `report.ledger_link`, used by `report._claim_test_of` and the shared `_evidence`; two lines over the length limit rewrapped.
- Review, declined (Standards 1, Spec a): the nine renderers stay one-line passes to `_sections`. The tests pin one renderer per Topic as the seam every Workflow calls, and lifting each Topic's text into it means first sharing the steps the Workflows read (Describe's and Explore's sections draw on different step outputs and on `report_prepare`, a layer above); that is a later ticket's work, as the Implement comment says. A `sections_of(topic, parts)` dispatcher would not move any text either.
- Review, declined (Standards 3, rest): the `(key, heading)` constants stay tuples; turning ~20 constants into a record type touches every section of Describe and Effects for no reader gain beyond the unpacking `_part` now does.
- Review, declined (Standards 7): a new shared Topic needing a renderer here and a call in each Workflow is the ticket's design.
- Review, declined (Spec a, reader): wording is unchanged (section keys, headings and text the same), so the beginner reader has nothing new to read; Spec's `report_checks.py` and full walks are the workflow's run after this phase.
- Review, declined (Standards 6, part): Experiment's interaction-test link stays hand-written: it walks `links.ledger_row_ids` by row, not a Claim's ledger ID, so `report.ledger_link` does not fit it.
- Wording phase: beginner reader's report at [`../reports/01-beginner-reader.md`](../reports/01-beginner-reader.md) (no user-visible change; its absolute scratchpad path is written `<scratchpad>`). Fixed: the module docstring says the renderers turn Parts into Sections, not pages; the nine renderers' first lines name their Topic's Sections instead of repeating its question (the `eda` one no longer says "read from the same steps", `confirmation` says what the Confirmation part is); `shared_sections` says "numbers at the run's confidence level (`links.level`)"; its refusal says "A saved Claim needs a population."; `Contribution`'s docstring puts the `question` sentence first. Left for the user: the status labels "Exploratory finding"/"Primary finding for a declared hypothesis" (stop 5) and TOPICS' "What held up when checked on independent data?".
- Fix phase: `tests/toolbox/test_report_prepare.py`'s `topic_sections` helper (outside Files) now builds the Report's links as `report_prepare`'s page does and passes them, since every Contribution renderer now takes `(inputs, links)`.
