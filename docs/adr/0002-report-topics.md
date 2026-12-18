# Organize a Report by the questions readers ask

A run keeps one Report and one Data packet. Its overview links to Topics that each
answer a question a reader can investigate independently, so adding a model to a search
does not create another report. A Topic presents shared findings once and lets readers
follow individual Targets.

Describe and Explore share the EDA Topic so a researcher can establish a baseline
without a Target and later examine relationships with a Target in a familiar layout.
Explore normally continues into feature engineering and predictive modeling. Choosing
EDA alone ends the analysis before that work, saving the cost of fitting predictive
models when the research question ends with the observed data.

## What belongs in EDA

In both full and EDA-only Explore runs, EDA uses Training rows. What a researcher sees
can guide feature selection, so Validation stays available for model selection and
Confirmation for independent evaluation. EDA shows how Predictors overlap. The
recommendation to prune them belongs to feature engineering. Researchers can include
previously derived columns by selecting them explicitly. The Report names their origin.

Where Preparation history permits, the optional Raw and Clean comparison covers row
counts, exclusions, missingness, types and preparation decisions. It also shows shifts
in distributions and group shares that could indicate selection bias. These aggregate
comparisons do not establish bias or require matching individual rows.

## Protecting independent checks

Describe defaults to Training because its findings may guide the choice of a future
Target. A researcher can explicitly choose the entire population for a descriptive
study. Later runs warn about possible prior exposure, identify the affected data and
qualify claims when earlier findings influenced the analysis. The warning does not
block the run.

Generating a Report containing held-out findings counts as potential exposure.
The warning describes what the Report made available. It makes no claim about
who opened it or which findings influenced a decision.

Check earlier runs across Clean dataset versions within the same Study. Use
available row identities and Lineage to assess overlap by Target and related
variables. Warn more broadly when the affected variables cannot be isolated.
Report unknown history or uncertain overlap explicitly, including for older runs
without exposure records. Missing records cannot establish independence.

Data stability has its own Topic because drift compares populations that can extend
beyond Training. The Raw and Clean comparison can show overall preparation counts
and decisions. Detailed statistical comparisons use comparable Training populations.
Where those populations cannot be reconstructed, the Report explains the gap.

## Reading and sharing a Topic

Each Topic has its own HTML page so a reader can open or share it independently.
The page explains the question, population, methods and limitations and includes the
evidence needed to interpret the findings. The shared Evidence library presents the
complete Test ledger, Lineage, methods and Run summary across the run. The Data packet
holds the underlying Artifacts.

When a Topic grows, summarize its main findings and link to the detailed evidence
first. If the remaining material still needs more space, continue the same Topic
across linked pages. Preserve access to every result. A search with a hundred
candidates remains one model comparison.

## Portability and size

The overview opens with the principal findings, limitations and warnings, followed
by a Topic index. Distinguish completed, intentionally excluded, inapplicable
and failed Topics. Explain why a Topic does not apply and omit its page.
Keep material warnings and limitations in the overview and beside affected findings
even when the researcher excludes the Topic where the warning originated.

Each Topic embeds its essential graphs, methods and Citation previews so a reader
can understand it offline even when given only the HTML. Detailed evidence stays
in the Data packet. A selective export includes all evidence needed to verify
the included claims, following both direct citations and indirect dependencies.

Default to a preferred size of 5 MiB per HTML page and warn above 10 MiB per page.
Both settings are configurable. Paginate at logical section boundaries, keeping
each finding with its essential evidence. If a single indivisible section exceeds
the preferred size, retain it and identify the exception. Warn about total Report
size separately so adding a Topic does not reduce the space available to every other one.

Control analytical scope and reporting scope separately. Researchers can explicitly
choose a smaller analysis, such as EDA alone. Generate all applicable Topics by
default. Selecting fewer Topics changes presentation only and preserves the results.

## Explore Topics

| Topic | Reader's question |
|---|---|
| Patterns and relationships | What patterns and relationships appear in the observed data? |
| Data stability | How do distributions change across populations or over time? |
| Process performance | Is the process stable and capable of meeting its specifications? |
| Feature engineering | How were Predictors created, transformed or pruned? |
| Model selection | Which models were compared and why was one chosen? |
| Model evaluation | How well does the chosen model perform and where does it make errors? |
| Segments where models miss | Where does every model perform worse than in other groups, and what might the data fail to measure? |
| Confirmation | How did the selected results score on rows set aside for checking? |

Confirmation distinguishes declared hypotheses from exploratory findings checked
on held-out rows. Checking a model chosen by the run does not make its score a
primary finding. Model selection and Model evaluation link to Model cards in the
Evidence library. Requested graphs appear in context and in a Graph gallery that
references the same Artifacts.

## Shared Topics, Prepare and Describe

Define each Topic once. Workflows share its structure and supply the evidence
relevant to the current run. Prepare establishes the Data quality findings. Later
Workflows refer to them and add relevant updates without repeating the original
checks. Those references must respect the current run's limits on held-out data.

| Prepare Topic | Reader's question |
|---|---|
| Data quality | Can I trust the source data? |
| Data preparation | What changed, what was excluded and why? |
| Population and sampling | Which observations are represented and how were they split between Training, Validation and Confirmation? |
| Before and after preparation | How did cleaning, exclusions and the Split affect the population and its distributions? |

Before and after preparation supplies evidence for the optional comparison in EDA. Describe
uses Population structure for groups of similar rows and unusual observations.
Explore's Segments where models miss asks a different question about prediction errors.
Describe also gives Research opportunities its own Topic so readers can trace
candidate Targets and hypotheses to the exploratory evidence that suggested them.

## Effects Topics

| Topic | Reader's question |
|---|---|
| Proposed causal graph | Which causal relationships does the proposed graph assume? |
| Graph checks | Does the observed evidence contradict the proposed graph's assumptions? |
| Effect estimation | If the graph is right, how much might changing a business quantity in the graph affect the Target? |
| Sensitivity to assumptions | How do estimates depend on the assumptions examined? |
| What-if analysis | What outcomes and uncertainty accompany each requested scenario? |
| Confirmation | How did the estimates compare on rows set aside for checking? |

A graph can pass the checks without establishing causation. Keep the assumptions
visible alongside scenario estimates. Reuse Sensitivity to assumptions wherever
a Workflow produces evidence about how its findings depend on assumptions.

## Periods Topics

| Topic | Reader's question |
|---|---|
| Patterns over time | What patterns and cycles appear over time? |
| Change detection | Did the pattern change, and if so, when? |
| Period comparisons | How do outcomes compare across Periods distinguished by changes in Predictor distributions? |
| Recurrence | Did the patterns recur in later observations? |
| Segments where models miss | Where do prediction errors differ across Periods? |

Change detection locates shifts in time. Data stability compares distributions.
Periods tests recurrence without opening the Confirmation part, so its temporal
checks belong in Recurrence. Keep the limits on Leads visible.

## Experiment Topics

| Topic | Reader's question |
|---|---|
| Experimental design | What was the experiment designed to establish? |
| Design integrity | How closely did assignment, balance and compliance follow the plan? |
| Hypothesis tests | What did the tests of the declared hypotheses show? |
| Effect estimation | How large were the effects and how precise were the estimates? |
| Factor interactions | How did each Factor's effects vary across other Factors? |
| Model checks | Were the statistical assumptions reasonable? |

Use Hypothesis tests wherever a Workflow tests declared hypotheses. Experiment
uses all eligible rows and has no Confirmation part. Keep exploratory comparisons
distinct from declared tests. Reuse Model checks where checks are available and
repeat relevant warnings beside the findings they affect.

## Forecast Topics

| Topic | Reader's question |
|---|---|
| Patterns over time | Which historical patterns inform the forecast? |
| Model selection | How did the methods compare on Validation weeks? |
| Forecasts | What values and ranges should we plan for in each future week? |
| Confirmation | How accurately did the selected method predict unseen weeks? |

Keep prediction intervals beside each forecast so a reader sees the uncertainty
when using the estimate. When series are grouped, let readers start with either
a measure or a group and reach the same results without duplicating pages.

## Building and replacing a Report

Use one Topic registry across Workflows. Each entry describes the question, applicable
Workflows, required and optional evidence, and how to render the Topic. Track which
inputs each page uses so an edit rebuilds only affected pages and their dependents.
A change to presentation alone must not rerun the analysis.

Keep one editable notes file per run. Attach each note to a stable section identifier
so renaming a heading, moving a section or changing page breaks preserves the note.

Keep the last complete Report and its evidence available while building a replacement.
Publish the new set together only after verifying every required page and evidence
link. If generation fails, readers can still use the previous complete set.
By default retain only the latest successful generation. Researchers can preserve
named Report snapshots with the evidence needed to read them after later revisions.

## Entry point and historical runs

Give the overview a new entry point and retire the old single-page layout.
New Reports need no `report.html` alias, redirects for legacy section links or
second renderer. Update the Toolbox and its instructions to use the new entry point.

Leave historical Reports untouched unless a researcher explicitly requests a
rebuild. Preserve the original even when that rebuild succeeds. Reuse compatible
saved Artifacts and identify unavailable evidence. This does not require support
for every historical format.

## Report performance

Give Report generation a configurable share of available working memory, initially
one quarter. Size batches from their estimated memory cost. Render sequentially
by default even when multiple cores are visible. Any concurrency requires explicit
opt-in, a combined working set within budget and a measured benefit. Development
and test parallelism is independent of this choice. Store each Artifact once within a Report. Pages may
repeat essential previews and context for independent reading.

Measure growth against input rows, columns, Targets, models, Topics, graphs,
Citations, statistical tests and pages. Vary applicable dimensions individually
and test interactions that multiply work. Compare observed growth with the cost of
the operation being tested. Exhaustive column pairs, for example, grow quadratically
with column count. Record the workload, observed range and baseline for each ratio.

Estimate analytical computation, graph generation, Report assembly and evidence
verification separately. Show each relative to its measured baseline, including
uncertainty where available. Weight the complete Workflow estimate by measured
baseline contributions, accounting for overlapping work so it is counted once.
Show estimates for components with comparable measurements and explain missing
evidence. Withhold unsupported totals. Present theoretical complexity separately
from measured growth.

Include generation metrics in the Run summary. Count applicable and generated
Topics, HTML pages, unique Artifacts and reused Artifacts. Show total HTML size,
largest page size, Data packet size and generation cost relative to a comparable
baseline when available.
