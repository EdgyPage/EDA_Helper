"""The Toolbox's folder, `eda_helper/`, defined once for every tool and test on `dev`.

The Toolbox is this one folder, pasted onto the work computer, never installed. `FILES` lists
every file it holds, one in a folder inside it by its path, such as `run_log/log.py`, and
`files_unregistered` and `files_missing` say where the folder and the list part. What a file
may import besides the standard library and the Toolbox's own files is `may_import`'s answer:
the libraries the work computer is assumed to have (`LIBRARIES`), and the optional ones
(`OPTIONAL_LIBRARIES`) inside a `try` that catches their absence. `imports_outside` lists every
import that breaks it. `PYTHONS` are the Pythons the work computer may run.

requirements.txt pins each of `LIBRARIES` at its floor, and CI runs the tests on each of
`PYTHONS` at the floor and at the newest; tests/repo/test_requirements.py holds both to this
file.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

FOLDER = "eda_helper"
# The Pythons the work computer may run (AGENTS.md), each tested by CI.
PYTHONS = ("3.12", "3.13")
# Every file the folder holds, each with the build ticket that writes it
# (`.scratch/eda-helper-v1-build/`). Build ticket 01 wrote every row: no later ticket adds one.
FILES: tuple[str, ...] = (
    # Written in full by ticket 01: the public names' entry, the shared records, refusing.
    "__init__.py", "records.py", "refusals.py",
    # The one place the Toolbox's version is written (AGENTS.md), set by the user.
    "version.txt",
    "read.py",                                          # 02 reading Raw data
    "column_types.py",                                  # 03 types from strings
    "cache.py", "clean_dataset.py",                     # 04 column cache, Clean dataset
    "run_file.py",                                      # 05 the Run file
    "artifacts.py",                                     # 06 Artifacts
    "checkpoints.py",                                   # 07 checkpoints
    "page.py",                                          # 08 the page module
    "workflows.py",                                     # 09 the Workflows
    "streamed_fits.py",                                 # 10 streamed fits
    "effect_sizes.py", "intervals.py",                  # 11 effect sizes and intervals
    "split.py",                                         # 12 the Split
    "associations.py", "collinearity.py",               # 13 associations, collinearity
    "graph.py",                                         # 14 Causal graph rules
    "graph_data.py",                                    # 15 graph check and search
    "period_search.py",                                 # 16 finding Periods
    "units.py",                                         # 17 Units across Nodes
    "suite_distributions.py",                           # 18 the distributions table
    "suite_control_charts.py",                          # 19 the control charts table
    "suite_transforms.py",                              # 20 the transforms table
    "wording.py",                                       # 21 wording
    "example.py",                                       # 22 the example Study's data
    "charts_distributions.py",                          # 23 graphs of distributions
    "charts_findings.py",                               # 24 graphs of findings
    "guide.py", "guide.html",                           # 25 the Statistics guide (generated)
    "suite_tests.py",                                   # 26 the test grid
    "suite_models.py",                                  # 27 always-run, 35 proposed models
    "segments.py",                                      # 28 Segments
    "period_tests.py",                                  # 29 testing Periods
    "effects_models.py",                                # 30 each Node's effect
    "run_plan.py",                                      # 31 the Run plan
    "study.py",                                         # 32 the Study
    # 33 Cleaning scripts: the template is a Toolbox file `new_study` copies (gap G2).
    "cleaning.py", "cleaning_template.py",
    "dashboard.py", "dashboard.html",                   # 34, 39 the Dashboard (generated)
    "leads.py",                                         # 36 Leads
    "run.py",                                           # 37 the runner
    "report_topics.py", "report_evidence.py", "report_pages.py", "report_shared_topics.py",
    "report_build.py", "report_gallery.py", "report_library.py", "report_overview.py",
    "report.py",                                        # 38 the Report's shell
    "report_claims.py",                                 # the words a Report states results in
    "report_exposure.py", "report_publish.py", "report_history.py", "report_share.py",
    "steps_prepare.py", "steps_explore.py",             # 40, 41 the Workflows' steps
    "steps_periods.py", "steps_effects.py",             # 42, 43
    "report_prepare.py", "report_explore.py",           # 44, 45 the Workflows' Reports
    "report_periods.py", "report_effects.py",           # 46, 47
    # 48 the Workflow notebooks, written from code by `new_run`; no .ipynb ships (gap G1).
    "notebooks.py",
    # 0.2's rows, each with the 0.2 build ticket that writes it
    # (`.scratch/eda-helper-v0.2-build/`). 0.2 build ticket 01 wrote every row and a stub of
    # each file, `text.py` and `paths.py` in full. Later rows are named by their ticket.
    "text.py", "paths.py",                              # 01 numbers in text, paths
    "rules.py",                                         # 04 the shared rule data's reader
    "rules.json",                                       # 04, 11, 12, 26, 29, 33 its data
    "costs.py",                                         # 12, 32 stated costs
    "run_summary.py",                                   # 14, 18 the Run summary
    "data_quality.py",                                  # 21 data quality rules
    "leakage.py",                                       # 25 the leakage audit
    "comparing.py",                                     # 27 comparing runs
    "missing_data.py",                                  # 28, 35 missing data and fills
    "steps_describe.py",                                # 11, 31 the describe steps
    "graph_menu.py",                                    # 33, 36 the Graph menu
    "report_describe.py",                               # 34 the describe Report
    "model_cards.py",                                   # 38 Model cards
    "notes.py",                                         # 39 Analyst notes
    "predictions.py",                                   # 03, 42, 44 a run's models
    "winner_checks.py", "charts_winner.py",              # 53 the winner's checks and graphs
    "runtime_growth.py",                                # 54 baseline-relative runtime
    # 0.3's rows, each with the ticket that writes it (`.scratch/eda-helper-v0.3-build/`).
    "features.py",                                      # 07 date and number features
    "encodings.py",                                     # 08 category encodings
    "group_features.py",                                # 09 group features
    "augmentation.py",                                  # 11 class balance and calibration
    "reduction.py",                                     # 24 dimensionality reduction
    "graphical_models.py",                              # 12 blankets and undirected graphs
    "bayesian_network.py",                              # 18, 31 the Bayesian network
    "interactions.py",                                  # 13, 21 interaction features
    "search.py",                                        # 17, 36 stages and their budget
    "halving.py",                                       # 23 successive halving
    "outliers.py",                                      # 19 finding unusual rows
    "drift.py",                                         # 20 measuring drift
    "understanding.py",                                 # 14 model importance and curves
    "conformal.py",                                     # 25 prediction intervals and sets
    "error_costs.py",                                   # 26 decisions from costs
    "charts_models.py",                                 # 06, 10 graphs of models
    # 0.4's rows, each with the ticket that writes it (`.scratch/eda-helper-v0.4-build/`).
    # 0.4 build ticket 02 wrote every row and a stub of each file.
    "capability.py", "charts_quality.py",               # 04, 12 capability and its graphs
    "segments_detectable.py",                           # 13 the detectable difference
    "best_level.py", "segments_best_level.py",          # 06, 17 the best level
    "survival.py", "segments_survival.py",              # 07, 21 time to event
    "text_features.py",                                 # 08 text features
    "locations.py", "forecasting.py",                   # 09, 10 locations, forecasts
    "charts_time.py", "charts_place.py",                # 18 graphs of time and place
    "designs.py", "charts_experiment.py",               # 15, 20 experiment designs, graphs
    "steps_forecast.py", "report_forecast.py",          # 23 the forecast Workflow
    "steps_experiment.py", "report_experiment.py",      # 27 the experiment Workflow
    "report_experiment_checks.py",                      # experiment's checks and design
    # 0.5's rows (`.scratch/eda-helper-v0.5/`), each with the ticket that writes it.
    "report_run.py",                                    # 11 the Topic "How this run ran"
    # 0.4's rows (`.scratch/eda-helper-v0.4-build/`): 01 split explore's steps and Report,
    # one module per step and per Report section group.
    "steps_explore_confirmation.py", "steps_explore_control_charts.py",
    "steps_explore_dataset.py", "steps_explore_distributions.py", "steps_explore_drift.py",
    "steps_explore_features.py", "steps_explore_grid.py", "steps_explore_interactions.py",
    "steps_explore_model_rows.py", "steps_explore_models.py", "steps_explore_pruning.py",
    "steps_explore_run_plan.py", "steps_explore_segments.py", "report_explore_cards.py",
    "report_explore_confirmation.py", "report_explore_control_charts.py",
    "report_explore_distributions.py", "report_explore_drift.py", "report_explore_features.py",
    "report_explore_grid.py", "report_explore_models.py", "report_explore_opening.py",
    "report_explore_pruning.py", "report_explore_read.py", "report_explore_segments.py",
    "report_explore_shared.py",
    # report-consolidation 09 split the Workflows' largest Report modules along their sections.
    "report_prepare_shared.py", "report_prepare_cards.py", "report_prepare_distributions.py",
    "report_prepare_types_and_split.py", "report_effects_read.py", "report_effects_checks.py",
    "report_effects_targets.py", "report_effects_dependences.py", "report_effects_findings.py",
    "report_periods_shared.py", "report_periods_searches.py",
    "report_periods_weeks.py", "report_explore_curves.py", "report_explore_leaderboards.py",
    "report_explore_settings.py",
    # 0.5's rows (`.scratch/eda-helper-v0.5/`).
    # 12 the Report shell and Describe split along their sections.
    "report_results.py", "report_statements.py", "report_figures.py",
    "report_describe_shared.py", "report_describe_distributions.py",
    "report_describe_relationships.py", "report_describe_process.py",
    "rates.json",                                       # 08 the shipped rates
    "shuffle_test.py",                                  # 50 the shuffle test
    "target_gate.py",                                   # 70 the Target gate
    "screens.py",                                       # 69 the Predictor screens
    "predictor_record.py",                              # 76 the record of every Predictor
    # 80 the models step split along its parts, and its guided search.
    "steps_explore_model_cards.py", "steps_explore_model_costs.py",
    "steps_explore_model_details.py", "steps_explore_model_fills.py",
    "steps_explore_model_intervals.py", "steps_explore_model_leaderboards.py",
    "steps_explore_model_replay.py", "steps_explore_model_sizes.py",
    "steps_explore_model_time_to_event.py", "steps_explore_search.py",
    "steps_explore_search_candidates.py", "steps_explore_search_families.py",
    "steps_explore_search_fits.py", "steps_explore_search_gate.py",
    "steps_explore_search_halving.py", "steps_explore_search_lists.py",
    "steps_explore_search_neighbours.py", "steps_explore_search_path.py",
    "steps_explore_search_rounds.py",
    # 0.6's rows (`.scratch/eda-helper-v0.6/`), each with the ticket that writes it.
    "links.py",                                         # 16 links between datasets
    "model_weights.py",                                 # 23 weights without the Toolbox
    "steps_explore_node_gains.py", "report_explore_node_gains.py",  # 19 what each Node adds
    # 24 a model made again without the Toolbox: its recipe, its script, the code it copies
    "replay_recipe.py", "replay_script.py", "replay_functions.py",
    # 26 new rows predicted without it: the scripts of a run, a recipe, what its steps learned,
    # the two files built from it, and the code they copy
    "predict_script.py", "predict_recipe.py", "predict_learned.py", "predict_script_text.py",
    "predict_functions.py", "predict_linked.py", "predict_notes.py",
    "reader_notes.py", "reader_notes.html",             # 40 a reader's notes on a Report
    # 44 the run log, in a folder of its own: the log, the actions it can hold, each column's
    # Lineage (first 0.1's) and the trace; and explore's rows of it.
    "run_log/__init__.py", "run_log/actions.py", "run_log/lineage.py", "run_log/log.py",
    "run_log/trace.py", "steps_explore_run_log.py", "steps_explore_run_log_search.py",
    # 34 effects' rows of the run log, and the Replay scripts of effects and experiment
    "steps_effects_run_log.py", "replay_estimates.py", "replay_effects.py",
    "replay_experiment.py",
    # 35 the Replay scripts of forecast, periods and describe
    "replay_workflows.py", "replay_forecast.py", "replay_periods.py", "replay_describe.py",
    "replay_tables.py",
    "steps_periods_run_log.py", "steps_describe_run_log.py",  # 35 periods' and describe's
    "report_decided.py",                                # 45 the Topic "How this run decided"
    "search_comparisons.py",                            # 42 why the search took an option
    # 0.7's rows (`.scratch/eda-helper-v0.7/`), each with the ticket that writes it.
    "branch.py",                                        # 40 what one search may read and fit
    "moves.py", "steps_explore_search_moves.py",        # 52 what the search may try, one shape
    "fit_numbers.py", "run_log/register.py",            # 05 each fit's number, and the register
    "run_log/search_record.py",                         # 30 the search, from the log alone
    # 31 the counts and sums behind each score, as explore logs them and as the log gives them
    "raw_statistics.py", "steps_explore_model_statistics.py", "run_log/statistics.py",
    # 45 every model's measures side by side, and the Report's page of them
    "performance_log.py", "report_explore_performance.py",
)

# The layers of the Toolbox's modules, lowest first, each with its modules: a module imports
# modules of its own layer or a lower one, never a higher one (`upward_imports`), and no
# module imports itself through others (`import_cycles`). Every Python file of `FILES` is in
# exactly one layer, a folder inside the Toolbox as one module, by its name. Read from research
# 02's role table; `guide` is L1, as it finds its page through `paths`.
LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("L0 foundation", ("records", "refusals", "wording", "text", "cleaning_template",
                       "report_topics")),
    ("L1 storage and reading", (
        "paths", "read", "cache", "clean_dataset", "run_file", "run_log", "artifacts",
        "checkpoints", "column_types", "cleaning", "guide", "rules", "costs")),
    ("L2 statistics", (
        "intervals", "effect_sizes", "associations", "collinearity", "units", "links", "graph",
        "graph_data", "streamed_fits", "suite_distributions", "suite_control_charts",
        "suite_transforms", "suite_tests", "suite_models", "split", "segments",
        "period_search", "period_tests", "effects_models", "leads", "run_summary",
        "missing_data", "data_quality", "leakage", "model_cards", "winner_checks",
        "features", "encodings", "group_features", "augmentation", "reduction",
        "graphical_models", "bayesian_network", "interactions", "search",
        "search_comparisons", "branch", "fit_numbers", "moves", "halving", "outliers", "drift",
        "understanding", "conformal", "error_costs", "raw_statistics", "performance_log",
        "capability",
        "best_level", "survival", "text_features", "locations", "forecasting", "designs",
        "segments_detectable", "segments_best_level", "segments_survival",
        "shuffle_test", "target_gate", "screens", "predictor_record",
        "model_weights", "replay_functions")),
    ("L3 pages and graphs", (
        "page", "notes", "reader_notes", "charts_distributions", "charts_findings", "report",
        "report_results", "report_statements", "report_figures",
        "report_evidence", "report_pages", "report_build", "report_gallery",
        "report_overview", "report_claims", "report_shared_topics", "report_history",
        "graph_menu", "comparing", "charts_winner", "charts_models", "charts_quality",
        "charts_time", "charts_place", "charts_experiment")),
    ("L4 steps", (
        "run_plan", "steps_prepare", "steps_explore", "steps_periods", "steps_effects",
        "steps_effects_run_log", "steps_periods_run_log", "steps_describe_run_log",
        "steps_describe", "steps_explore_confirmation",
        "steps_explore_control_charts",
        "steps_explore_dataset", "steps_explore_distributions", "steps_explore_drift",
        "steps_explore_features", "steps_explore_grid", "steps_explore_interactions",
        "steps_explore_model_cards", "steps_explore_model_costs",
        "steps_explore_model_details", "steps_explore_model_fills",
        "steps_explore_model_intervals", "steps_explore_model_leaderboards",
        "steps_explore_model_replay", "steps_explore_model_rows",
        "steps_explore_model_sizes", "steps_explore_model_statistics",
        "steps_explore_model_time_to_event",
        "steps_explore_models", "steps_explore_node_gains", "steps_explore_pruning",
        "steps_explore_run_log", "steps_explore_run_log_search", "steps_explore_run_plan",
        "steps_explore_search", "steps_explore_search_candidates",
        "steps_explore_search_families", "steps_explore_search_fits",
        "steps_explore_search_gate", "steps_explore_search_halving",
        "steps_explore_search_lists", "steps_explore_search_moves",
        "steps_explore_search_neighbours", "steps_explore_search_path",
        "steps_explore_search_rounds", "steps_explore_segments", "steps_experiment",
        "steps_forecast")),
    ("L5 Workflow Reports", (
        "replay_recipe", "replay_script", "replay_estimates", "replay_effects",
        "replay_experiment", "replay_workflows", "replay_forecast", "replay_periods",
        "replay_describe", "replay_tables", "predict_functions", "predict_linked",
        "predict_notes", "predict_script", "predict_recipe", "predict_learned",
        "predict_script_text", "report_prepare", "report_explore", "report_periods",
        "report_effects",
        "report_describe", "report_describe_shared", "report_describe_distributions",
        "report_describe_relationships", "report_describe_process",
        "report_explore_cards", "report_explore_confirmation",
        "report_explore_control_charts", "report_explore_distributions",
        "report_explore_drift", "report_explore_features", "report_explore_grid",
        "report_explore_models", "report_explore_node_gains", "report_explore_opening",
        "report_explore_performance", "report_explore_pruning",
        "report_explore_read", "report_explore_segments", "report_explore_shared",
        "report_experiment", "report_experiment_checks", "report_forecast", "report_library",
        "report_prepare_shared",
        "report_prepare_cards", "report_prepare_distributions",
        "report_prepare_types_and_split",
        "report_effects_read", "report_effects_checks", "report_effects_targets",
        "report_effects_dependences", "report_effects_findings",
        "report_periods_shared", "report_periods_searches", "report_periods_weeks",
        "report_explore_curves", "report_explore_leaderboards", "report_explore_settings",
        "report_run", "report_decided")),
    ("L6 running and the Study", (
        "report_exposure", "report_publish", "report_share",
        "workflows", "run", "notebooks", "study", "dashboard", "example", "predictions",
        "runtime_growth", "__init__")),
)

# The libraries every Toolbox file may import besides the standard library and its own folder,
# each by the name it is imported as, with the name pip installs it by (ticket 01: the
# standard stack the work computer is assumed to have).
LIBRARIES = {"numpy": "numpy", "pandas": "pandas", "scipy": "scipy",
             "statsmodels": "statsmodels", "sklearn": "scikit-learn"}


# The libraries the work computer may not have (ticket 01): a Toolbox file may import one only
# inside a `try` that catches ImportError, so the Toolbox runs without it. pyarrow and
# matplotlib aren't installed on dev or in CI, nor in requirements.txt, so the tests run as a
# work computer without them. threadpoolctl comes with scikit-learn, so the requirements files
# pin it; the user approved it for one use, recording the matrix library a run computed with
# (`run_summary.py`).
OPTIONAL_LIBRARIES = {"pyarrow": "pyarrow", "matplotlib": "matplotlib",
                      "threadpoolctl": "threadpoolctl"}
# The exceptions that catch a missing library: ImportError, or the ModuleNotFoundError under it.
CATCHES_A_MISSING_LIBRARY = frozenset({"ImportError", "ModuleNotFoundError"})


def may_import(file_name: str) -> frozenset[str]:
    """What a Toolbox file may import besides the standard library and its own folder, each by
    the name it is imported as. Every file may import the same, for now."""
    return frozenset(LIBRARIES) | frozenset(OPTIONAL_LIBRARIES)


def imports_outside(folder: Path) -> list[str]:
    """Each import in the Toolbox's `folder` that `may_import` refuses, as
    "<file> imports <name>", and each import of an optional library outside a `try` that
    catches ImportError, as "<file> imports <name> outside a try that catches ImportError"."""
    found = []
    for path in sorted(folder.rglob("*.py")):
        name_there = path.relative_to(folder).as_posix()
        allowed = sys.stdlib_module_names | may_import(name_there) | {"__future__"}
        tree = ast.parse(path.read_text(encoding="utf-8"))
        caught = _imports_caught(tree)
        for name, node in imported(tree):
            library = name.split(".")[0]
            if library not in allowed:
                found.append(f"{name_there} imports {name}")
            elif library in OPTIONAL_LIBRARIES and node not in caught:
                found.append(f"{name_there} imports {name} outside a try that catches "
                             "ImportError")
    return sorted(found)


def imported(tree: ast.Module) -> list[tuple[str, ast.Import | ast.ImportFrom]]:
    """Every module a file imports by name, with the statement that imports it; those of its
    own folder, imported relatively, aren't listed."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(alias.name, node) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.append((node.module, node))
    return found


def _imports_caught(tree: ast.Module) -> set[ast.AST]:
    """Every import statement inside the body of a `try` with a handler that catches a missing
    library (`CATCHES_A_MISSING_LIBRARY`), by itself or in a tuple."""
    caught = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(_is_a_handler_for_a_missing_library(handler)
                                             for handler in node.handlers):
            for statement in node.body:
                caught |= set(ast.walk(statement))
    return caught


def _is_a_handler_for_a_missing_library(handler: ast.ExceptHandler) -> bool:
    """Whether an `except` names ImportError or ModuleNotFoundError, by itself or in a tuple."""
    if isinstance(handler.type, ast.Tuple):
        caught = handler.type.elts
    else:
        caught = [handler.type]
    return any(isinstance(name, ast.Name) and name.id in CATCHES_A_MISSING_LIBRARY
               for name in caught)


def upward_imports(folder: Path) -> list[str]:
    """Each import in the Toolbox's `folder` of a module of a higher layer than the importing
    one's (`LAYERS`), as "<file> (<its layer>) imports <module> (<that layer>)". An import
    inside a function is read too. A module in no layer is left to the test that every
    Python file has one."""
    layer_names: dict[str, str] = {}
    layer_numbers: dict[str, int] = {}
    for number, (name, modules) in enumerate(LAYERS):
        layer_names |= dict.fromkeys(modules, name)
        layer_numbers |= dict.fromkeys(modules, number)
    found = []
    for module, imported in sorted(sibling_imports(folder).items()):
        for other in sorted(imported):
            if module not in layer_numbers or other not in layer_numbers:
                continue
            if layer_numbers[other] > layer_numbers[module]:
                found.append(f"{module}.py ({layer_names[module]}) imports {other} "
                             f"({layer_names[other]})")
    return found


def import_cycles(folder: Path) -> list[str]:
    """Each cycle of imports in the Toolbox's `folder`, one for each group of modules that
    import one another round, as "a -> b -> c -> a": from the group's first module by name,
    by the shortest way back to it."""
    imports = sibling_imports(folder)
    reachable = {module: _reachable_from(imports, module) for module in imports}
    found = []
    in_a_cycle_found: set[str] = set()
    for module in sorted(imports):
        if module in reachable[module] and module not in in_a_cycle_found:
            in_a_cycle_found |= {other for other in reachable[module]
                                 if module in reachable[other]}
            found.append(" -> ".join([module, *_shortest_way(imports, module, module)]))
    return found


def _reachable_from(imports: dict[str, set[str]], start: str) -> set[str]:
    """Every module reached from `start` by a chain of one or more imports; `start` itself
    only where a chain leads back to it."""
    reached: set[str] = set()
    to_follow = list(imports[start])
    while to_follow:
        module = to_follow.pop()
        if module not in reached:
            reached.add(module)
            to_follow += imports[module]
    return reached


def _shortest_way(imports: dict[str, set[str]], start: str, end: str) -> list[str]:
    """The modules on the shortest chain of imports from `start` to `end`, `start` left out
    and `end` last; empty where there is none. Ties go to the module first by name."""
    ways = [[other] for other in sorted(imports[start])]
    reached = set()
    while ways:
        longer_ways = []
        for way in ways:
            if way[-1] == end:
                return way
            if way[-1] not in reached:
                reached.add(way[-1])
                longer_ways += [[*way, other] for other in sorted(imports[way[-1]])]
        ways = longer_ways
    return []


def sibling_imports(folder: Path) -> dict[str, set[str]]:
    """Each module of the Toolbox's `folder`, by name, with the modules beside it that it
    imports relatively (`from . import x`, `from .x import y`), at the top of the file or inside
    a function. A folder inside the Toolbox is one module: what its files import from outside it
    (`from ..x import y`) is what it imports."""
    imports: dict[str, set[str]] = {}
    for path in folder.rglob("*.py"):
        parts = path.relative_to(folder).with_suffix("").parts
        imported = imports.setdefault(parts[0], set())
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom) or node.level != len(parts):
                continue
            if node.module is None:
                imported |= {alias.name for alias in node.names}
            else:
                imported.add(node.module.split(".")[0])
    return {module: imported & imports.keys() for module, imported in imports.items()}


def files_unregistered(folder: Path) -> list[str]:
    """Each file in the Toolbox's `folder` that `FILES` doesn't list, by its path there; none
    where the folder doesn't exist yet."""
    return sorted(set(_names_in(folder)) - set(FILES))


def files_missing(folder: Path) -> list[str]:
    """Each file `FILES` lists that the Toolbox's `folder` doesn't hold, by its path there."""
    return sorted(set(FILES) - set(_names_in(folder)))


def _names_in(folder: Path) -> list[str]:
    """The path of each file in `folder` and the folders inside it, such as `run_log/log.py`,
    Python's own `__pycache__` left out; none where the folder doesn't exist."""
    return [path.relative_to(folder).as_posix() for path in folder.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts]
