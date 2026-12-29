"""The test registry: the one place the facts about how the Toolbox is tested live.

`tools/toolbox_registry.py` says what the Toolbox's folder ships; this file says how it is
tested:

- `WALKS`: each walked run `walked_runs.copied_build` builds, by name, with its Workflow, its
  size (`small` or `full`), its kind (`walk`, `variant` or `planted`), the test module that
  builds it, for a variant or planted Study why it is walked at all, and the other files its
  build follows: the full walks follow the README's tutorial. `copied_build` refuses a name
  not here.
- The walk rule (`walk_rule_breaks`), the growth rule a builder adding a walk follows: a walk
  exists once per Workflow, never per feature, so each Workflow has at most one small and one
  full walk of its own. A new model, statistic or chart is tested against a small shared fixture
  running the same code paths, and a new walk needs a new Workflow. A `variant` or `planted`
  walk states its reason, and a new one is the user's to approve: ask for the user's OK before
  adding one.
- `sources_of`: a walk's sources, the test modules its builder imports, directly or through
  others, and the files it follows, which a build's fingerprint reads, so no list of them is
  kept by hand. Imports are read with the Toolbox registry's parser.
- `NON_PYTHON_TESTS`: the tests of each of the Toolbox's non-Python files, which no import
  reaches.
- The levels (`LEVELS`): `near` runs no walk, `standard` the small walks and everything but
  `LEFT_OUT_OF_STANDARD_FILES` and the tests marked `LEFT_OUT_OF_STANDARD_MARKS`, `full`
  everything a push's CI runs (`walks_in`).
- The contract lists the parametrized contract tests read: `CHART_MODULES`,
  `WORKFLOW_REPORTS`, `WORKFLOW_STEPS`, `GUIDE_ENTRIES`, `COPILOT_FILES` and
  `COPILOT_INDEXES`.

tests/repo/test_test_registry.py holds each list to what it names in the repo.
"""

from __future__ import annotations

import ast
import dataclasses
from functools import cache
from pathlib import Path

import toolbox_registry
from eda_helper import workflows
from export_main import README_TEMPLATE

ROOT = Path(__file__).resolve().parents[1]
# The folder on pytest's pythonpath that holds the test modules, which a test module's imports
# are found in after its own folder.
TESTS = ROOT / "tests"


# A walk's sizes, and its kinds: the Workflow's own walk, a walk changed in one way, and a Study
# made to hold something.
SIZES = ("small", "full")
KINDS = ("walk", "variant", "planted")


@dataclasses.dataclass(frozen=True)
class Walk:
    """A walked run: its Workflow, its size (`small` or `full`), its kind (`walk`, the
    Workflow's own; `variant`, a walk changed in one way; `planted`, a Study made to hold
    something), the test module that builds it, by its path from the repo's top, why a
    variant or planted one is walked, empty for a walk, and the files other than modules its
    build follows, by their paths from the repo's top."""

    workflow: str
    size: str
    kind: str
    builder: str
    reason: str = ""
    follows: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.size not in SIZES or self.kind not in KINDS:
            raise ValueError(f"A walk's size is one of {SIZES} and its kind one of {KINDS}, "
                             f"not {self.size!r} and {self.kind!r}.")


EXPLORE_WALKS = "tests/toolbox/explore_walks.py"
# Every walk, by the name `copied_build` builds it under: first the full walks, each Workflow
# run on the example Study as its test_end_to_end_<workflow>.py runs it, one per Workflow,
# each on the Study the README's tutorial prepares, prepare's and explore's the tutorial's own
# runs.
WALKS: dict[str, Walk] = {
    **{f"example-{workflow}": Walk(workflow, "full", "walk", EXPLORE_WALKS,
                                   follows=(README_TEMPLATE,))
       for workflow in workflows.WORKFLOWS},
    "prepared-small-example": Walk("prepare", "small", "walk", EXPLORE_WALKS),
    "explored-small-example": Walk("explore", "small", "walk", EXPLORE_WALKS),
    "estimated-small-example": Walk("effects", "small", "walk", EXPLORE_WALKS),
    "narrowed-example": Walk(
        "explore", "small", "variant", EXPLORE_WALKS,
        "The small example's explore run narrowed by suite.only, rerun from its models step, "
        "for the Report of a run that fits fewer models."),
    "explored-example-99": Walk(
        "explore", "small", "variant", EXPLORE_WALKS,
        "The small example's explore run at the confidence level 0.99, rerun from its models "
        "step, for the intervals and wording that follow the level."),
    "planted-models": Walk(
        "explore", "small", "variant", EXPLORE_WALKS,
        "The small example's models step run again with more of its values missing, for the "
        "fill the models step proposes."),
    "filled-models": Walk(
        "explore", "small", "variant", EXPLORE_WALKS,
        "The planted models step with its proposed fill accepted, for the models fitted on "
        "the filled column."),
    "report-fills-models": Walk(
        "explore", "small", "variant", EXPLORE_WALKS,
        "The planted models step with the Run file's columns.fills filling a column, for the "
        "Report's account of the fill."),
    "planted-blanket": Walk(
        "explore", "small", "planted", EXPLORE_WALKS,
        "A Study planted with known Markov blankets, for the pruning step finding them."),
    "compared-small-example": Walk(
        "explore", "small", "planted", "tests/toolbox/test_comparing_runs_paired.py",
        "The small example's explore run and a second run comparing with it, for the paired "
        "difference between two runs."),
}


def walk_rule_breaks(walks: dict[str, Walk]) -> tuple[str, ...]:
    """Each way `walks` breaks the walk rule, as a sentence a person reads: a Workflow with a
    second own walk of one size, and a variant or planted walk with no reason. The reason breaks
    come first, in `walks` order, then the second-walk breaks."""
    breaks = []
    own: dict[tuple[str, str], list[str]] = {}
    for name, walk in walks.items():
        if walk.kind == "walk":
            own.setdefault((walk.workflow, walk.size), []).append(name)
        elif not walk.reason.strip():
            breaks.append(f"The {walk.kind} walk {name!r} states no reason: give it one, and "
                          f"since a new {walk.kind} walk is the user's to approve, ask the "
                          "user before adding it.")
    for (workflow, size), names in own.items():
        if len(names) > 1:
            breaks.append(f"The {workflow} Workflow has {len(names)} {size} walks of its own "
                          f"({', '.join(map(repr, names))}): a walk exists once per Workflow, "
                          "so test a new feature against a small shared fixture instead.")
    return tuple(breaks)


def unregistered_message(name: str) -> str:
    """Why `copied_build` refuses to build a walk named `name`, and where to register it."""
    return (f"No walk is registered as {name!r}: add it to WALKS in tools/test_registry.py, "
            "with its Workflow, size, kind, builder and, for a variant or planted Study, its "
            "reason.")


@cache
def sources_of(name: str) -> tuple[Path, ...]:
    """The test modules the walk `name`'s builder imports, directly or through others, the
    builder among them, each found in the importing module's folder, else in TESTS, and the
    files the walk follows, sorted."""
    found = {(ROOT / path).resolve() for path in WALKS[name].follows}
    to_read = [(ROOT / WALKS[name].builder).resolve()]
    while to_read:
        module = to_read.pop()
        if module in found:
            continue
        found.add(module)
        tree = ast.parse(module.read_text(encoding="utf-8"))
        for imported, _statement in toolbox_registry.imported(tree):
            for folder in (module.parent, TESTS):
                path = folder / f"{imported.split('.')[0]}.py"
                if path.is_file():
                    to_read.append(path.resolve())
                    break
    return tuple(sorted(found))


# The tests of each file of the Toolbox that isn't Python: the ones that read it.
NON_PYTHON_TESTS: dict[str, tuple[str, ...]] = {
    "version.txt": ("tests/toolbox/test_paths.py", "tests/repo/test_copilot_files.py"),
    "reader_notes.html": ("tests/toolbox/test_reader_notes.py",
                          "tests/repo/test_review_output.py"),
    "guide.html": ("tests/toolbox/test_guide.py", "tests/repo/test_build_guide.py"),
    "dashboard.html": ("tests/toolbox/test_dashboard.py",
                       "tests/toolbox/test_dashboard_graph_and_plan.py"),
    "rules.json": ("tests/toolbox/test_rules.py", "tests/toolbox/test_costs.py",
                   "tests/repo/test_build_guide.py"),
    "rates.json": ("tests/toolbox/test_run_plan.py", "tests/toolbox/test_runtime_growth.py"),
}

# The levels tests run at, each holding the one before it, with the walk sizes each reads.
SIZES_AT: dict[str, tuple[str, ...]] = {"near": (), "standard": ("small",),
                                        "full": ("small", "full")}
LEVELS = tuple(SIZES_AT)
# What `standard` leaves out besides the full-size walks: these files, and the tests these
# marks mark.
LEFT_OUT_OF_STANDARD_FILES = (*(f"tests/toolbox/test_end_to_end_{workflow}.py"
                                for workflow in workflows.WORKFLOWS),
                              "tests/repo/test_readme.py", "tests/toolbox/test_scaling.py",
                              "tests/toolbox/test_memory_budget.py",
                              "tests/toolbox/test_replay_made_studies.py",
                              "tests/toolbox/test_replay_made_estimates.py",
                              "tests/toolbox/test_replay_made_workflows.py",
                              "tests/toolbox/test_replay_small_example_workflows.py")
LEFT_OUT_OF_STANDARD_MARKS = ("scaling", "memory")


def walks_in(level: str) -> frozenset[str]:
    """The walks a level reads: none at `near`, the small ones at `standard`, every one at
    `full`."""
    if level not in SIZES_AT:
        raise ValueError(f"No level is named {level!r}: the levels are {LEVELS}.")
    return frozenset(name for name, walk in WALKS.items() if walk.size in SIZES_AT[level])


# --- The contract lists --------------------------------------------------------------------

# The chart modules, each held to the chart contract, its palette and figure and its "y by x"
# titles.
CHART_MODULES = ("charts_distributions", "charts_experiment", "charts_findings",
                 "charts_models", "charts_place", "charts_quality", "charts_time",
                 "charts_winner")
# Each Workflow's Report and steps module, held to the honesty and chart-contract checks and
# to the stated cost.
WORKFLOW_REPORTS = tuple(f"report_{workflow}" for workflow in workflows.WORKFLOWS)
WORKFLOW_STEPS = tuple(f"steps_{workflow}" for workflow in workflows.WORKFLOWS)
# The methods with a Statistics guide entry, each by its entry's name in docs/guide/.
GUIDE_ENTRIES = ("factorial-designs", "aliasing", "sample-ratio-mismatch", "lenth-pse",
                 "seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin",
                 "kaplan-meier", "log-rank", "cox", "rmst", "concordance",
                 "bag-of-words", "top-terms")
# The Copilot files, each held to naming no planning record.
COPILOT_FILES = (
    "00-start-here.md", "01-studies-and-runs.md", "02-writing-a-run-file.md",
    "03-a-cleaning-script.md", "04-answering-proposals.md", "05-reading-a-report.md",
    "06-the-causal-graph.md", "07-fixing-a-refusal.md", "08-choosing-models.md",
    "09-graphs-and-notes.md", "10-a-run-s-models-afterwards.md",
    "11-describe-and-comparing-runs.md", "12-an-experiment-run.md", "13-a-forecast-run.md",
    "14-a-split-and-combinations.md", "15-a-lead.md", "16-a-model-warning.md",
    "17-what-a-word-means.md", "18-a-report-s-model-and-data-parts.md", "19-a-model-card.md",
    "20-the-guided-search.md", "21-a-clean-dataset-as-a-csv-file.md",
    "22-a-periods-run-file.md", "23-questions-worth-asking.md",
    "24-when-two-index-lines-fit.md", "25-a-report-s-views.md",
    "26-what-explore-left-out.md", "27-an-effects-report-s-events-and-units.md",
    "28-the-run-log.md", "29-what-a-log-holds.md", "30-more-on-what-a-log-holds.md",
    "31-linking-datasets.md", "32-when-a-value-was-known.md", "33-reading-links-and-nodes.md",
    "34-a-replay-script.md", "35-a-predicting-script.md", "36-the-files-behind-a-report.md",
    "37-straightened-columns.md", "38-what-an-effect-depends-on.md", "39-fewer-predictors.md",
    "40-the-files-and-more-rules.md", "41-forecast-periods-and-describe-scripts.md")
# Each release's Copilot index: the files it added or changed, which 00-start-here.md points
# to.
COPILOT_INDEXES: dict[str, tuple[str, ...]] = {
    "0.3": ("02-writing-a-run-file.md", "05-reading-a-report.md", "06-the-causal-graph.md",
            "08-choosing-models.md", "10-a-run-s-models-afterwards.md",
            "11-describe-and-comparing-runs.md"),
    "0.4": ("02-writing-a-run-file.md", "05-reading-a-report.md", "08-choosing-models.md",
            "12-an-experiment-run.md", "13-a-forecast-run.md"),
    "0.5": ("19-a-model-card.md", "20-the-guided-search.md", "26-what-explore-left-out.md",
            "27-an-effects-report-s-events-and-units.md"),
    "0.6": ("31-linking-datasets.md", "32-when-a-value-was-known.md",
            "33-reading-links-and-nodes.md", "34-a-replay-script.md",
            "35-a-predicting-script.md", "36-the-files-behind-a-report.md",
            "37-straightened-columns.md", "38-what-an-effect-depends-on.md",
            "39-fewer-predictors.md", "41-forecast-periods-and-describe-scripts.md"),
}
