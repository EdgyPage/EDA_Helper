"""The Replay script of one plain model, the shallow tree (0.6 build ticket 24).

An explore run leaves three files in its Data packet's `replay` folder,
`order_value-shallow_tree-full.json`, the `.py` of that name and its functions file, and
`README.md`, which says how to run the second.

- The **recipe** (`.json`) holds `version`; `steps`, each with its `function` and `parameters`;
  `published`, each score as its `part`, `measure` and `value`; and `versions`, the software by
  name, as `packet/versions.json` has it.
- `replay_script.write_script(recipe)` writes the script beside the recipe at the path `recipe`,
  under its name, and the script's functions file, from that file alone, and returns the two
  paths. An unknown step or version is refused by name.
- The **functions file**, named by `replay_script.functions_module_of(model)`, holds what the
  script calls and the published scores. The script holds `make_again` and the call that runs
  it.
- The **script** (`.py`) finds the Study its packet is in. It writes `<model>-result.json`
  beside itself: `verdict`, one text, which is just "matches" only where nothing differs, and
  starts "Not reproduced: " where the script had nothing to work from;
  `differences`, a sentence each; `largest_difference`, relative to the published number; and
  `scores`, each a `part`, `measure`, `published` and `reproduced`, None where it wasn't made
  again.

Every script here runs in a Python of its own that refuses to import the Toolbox. Its Study is
small, and has a site whose name a Windows code page can't hold.
"""

from __future__ import annotations

import ast
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import replay_script
from eda_helper.guide import entries_of
from eda_helper.refusals import Refused
from eda_helper.report_history import published_generation
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, prepared_study,
                           printed_by, save_as_before_0_6)
from report_checks import file_names_in

ROWS = 3_000
RAW_FILE = "orders.csv"
MODEL = "order_value-shallow_tree-full"
PREDICTORS = ["site", "priority", "distance_km", "order_date_day_of_week"]
TOOLBOX = Path(replay_script.__file__).resolve().parent
# How far a reproduced number may be from the published one, relative to it.
TOLERANCE = 1e-6
# The packet's table of each part's scores.
SCORE_TABLES = {"validation": "model-scores-order_value.csv",
                "confirmation": "confirmation-scores-order_value.csv"}

# Runs the script it is given as `python <script>` does, in a Python with no Toolbox.
WITHOUT_THE_TOOLBOX = '''
import runpy
import sys
from pathlib import Path


class NoToolbox:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "eda_helper":
            raise ImportError("The Toolbox is not on this computer")
        return None


sys.meta_path.insert(0, NoToolbox())
sys.argv = sys.argv[1:]
# As `python <script>` does, so the script finds the file beside it.
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
'''

# Builds the script of the recipe it is given under another locale, clock and set of versions,
# and prints each file the builder opened outside Python's folders and the Toolbox's.
BUILD_ELSEWHERE = '''
import json
import locale
import sys
import time
from pathlib import Path

toolbox, recipe, seconds, *locales = sys.argv[1:]
sys.path.insert(0, str(Path(toolbox).parent))
from eda_helper import replay_script
import numpy
import pandas

for name in locales:
    try:
        locale.setlocale(locale.LC_ALL, name)
        break
    except locale.Error:
        pass
time.time = lambda: float(seconds)
numpy.__version__ = pandas.__version__ = f"{seconds}.0"
known = [Path(folder).resolve() for folder in (toolbox, sys.prefix, sys.base_prefix)]
opened = []


def keep_opened(event, arguments):
    if event == "open" and isinstance(arguments[0], (str, bytes)):
        opened.append(arguments[0])


sys.addaudithook(keep_opened)
replay_script.write_script(Path(recipe))
paths = {Path(name if isinstance(name, str) else name.decode()).resolve() for name in opened}
print(json.dumps(sorted(str(path) for path in paths
                        if not any(path.is_relative_to(folder) for folder in known))))
'''


def orders() -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string. The value depends on the distance,
    the site and the priority; it and the distance miss some values."""
    rng = np.random.default_rng(24)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, ROWS), "D")
    site = rng.choice(["Łódź", "north", "east"], ROWS, p=[0.5, 0.3, 0.2])
    priority = rng.choice(["Low", "Medium", "High"], ROWS)
    distance = rng.normal(50, 9, ROWS)
    value = (200 + 2 * distance + 30 * (site == "north") + 25 * (priority == "High")
             + rng.normal(0, 12, ROWS))
    raw = pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "site": site,
        "priority": priority,
        "distance_km": np.round(distance, 3).astype(str),
        "order_value": [f"${amount:,.2f}" for amount in value],
    }, dtype=object)
    raw.loc[::43, "distance_km"] = ""
    raw.loc[::31, "order_value"] = ""
    return raw


@dataclass(frozen=True)
class Replayed:
    """What a script left: its result file, if it wrote one, and all it printed."""

    result: dict[str, object] | None
    printed: str


def functions_file_of(script: Path) -> Path:
    """The functions file of the Replay script, or the recipe, at `script`."""
    return script.with_name(f"{replay_script.functions_module_of(script.stem)}.py")


@dataclass(frozen=True)
class Explored:
    """A Study's folder and the folder of its explore run."""

    study_folder: Path
    run_folder: Path

    @property
    def recipe(self) -> Path:
        """The shallow tree's recipe in the run's Data packet."""
        packet = self.run_folder / "packet"
        return packet / "replay" / f"{file_names_in(packet)[MODEL]}.json"

    @property
    def functions_file(self) -> Path:
        """The functions file of the shallow tree's script."""
        return functions_file_of(self.recipe)

    @property
    def raw_file(self) -> Path:
        """The one Raw data file."""
        return self.study_folder / "raw" / RAW_FILE

    @property
    def clean_folder(self) -> Path:
        """The Clean dataset's folder."""
        (folder,) = self.study_folder.glob("clean-*")
        return folder


@pytest.fixture(scope="module")
def small_walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, prepared, then explored with its real Report. No test changes it."""
    folder = prepared_study(tmp_path_factory.mktemp("replay") / "study", {RAW_FILE: orders()})
    run = new_explore_run(folder, {"order_value": PREDICTORS}, slug="models")
    edit_run_file(run._folder, lambda content: narrowed_run_file(content, ["shallow_tree"]))
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


@pytest.fixture
def explored(small_walk: Explored, tmp_path: Path) -> Explored:
    """A copy of `small_walk` for one test to change."""
    folder = tmp_path / "study"
    shutil.copytree(small_walk.study_folder, folder)
    return Explored(study_folder=folder, run_folder=folder / small_walk.run_folder.name)


def fresh_python(code: str, arguments: list[str], folder: Path,
                 variables: Mapping[str, str] | None = None
                 ) -> subprocess.CompletedProcess[str]:
    """`code` run on `arguments` in a Python of its own that starts in `folder`: isolated, or
    with the environment `variables` set."""
    script = folder / "started.py"
    script.write_text(code, encoding="utf-8")
    isolated = ["-I"] if variables is None else ["-s"]
    return subprocess.run([sys.executable, *isolated, str(script), *arguments], cwd=folder,
                          env=os.environ | dict(variables or {}), capture_output=True,
                          encoding="utf-8", errors="replace", check=False)


def replayed(script: Path, folder: Path, *arguments: str) -> Replayed:
    """Run the Replay script at `script` on `arguments` from the new folder `folder`, with no
    Toolbox."""
    assert script.is_file(), "The packet has no such Replay script."
    folder.mkdir()
    ran = fresh_python(WITHOUT_THE_TOOLBOX, [str(script), *arguments], folder)
    printed = ran.stdout + ran.stderr
    assert "Traceback" not in printed, printed
    path = script.with_name(f"{script.stem}-result.json")
    result = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    return Replayed(result=result, printed=printed)


def finished(script: Path, folder: Path, *arguments: str) -> Replayed:
    """`replayed`, for a script that must run to its end and say its verdict last."""
    ran = replayed(script, folder, *arguments)
    assert ran.result is not None, ran.printed
    assert ran.result["verdict"] in " ".join(ran.printed.split()), ran.printed
    return ran


def read_recipe(path: Path) -> dict[str, object]:
    """The recipe at `path`; a missing one fails the test."""
    assert path.is_file(), "The packet has no such recipe."
    return json.loads(path.read_text(encoding="utf-8"))


def rebuilt_with(recipe: Path, change: Callable[[dict[str, object]], None]) -> Path:
    """Change the recipe at `recipe` and build its two files again; return the script's
    path."""
    content = read_recipe(recipe)
    change(content)
    recipe.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    script, _ = replay_script.write_script(recipe)
    return script


def assert_every_score_is_made_again(result: dict[str, object],
                                     parts: Iterable[str] = tuple(SCORE_TABLES)) -> None:
    """Each published score has a reproduced one within the tolerance, in each of `parts`."""
    assert {score["part"] for score in result["scores"]} == set(parts)
    for score in result["scores"]:
        assert score["reproduced"] == pytest.approx(score["published"], rel=TOLERANCE,
                                                    abs=1e-9), score
    assert result["largest_difference"] <= TOLERANCE


def published_scores_of(packet: Path) -> dict[tuple[str, str], float]:
    """The shallow tree's scores and their intervals in the packet's tables, by part and
    measure."""
    scores = {}
    for part, name in SCORE_TABLES.items():
        with (packet / "table" / name).open(encoding="utf-8", newline="") as opened:
            (row,) = [row for row in csv.DictReader(opened) if row["row"] == "shallow_tree"]
        measures = list(row)[list(row).index("units") + 1:]
        scores.update({(part, measure): float(row[measure])
                       for measure in measures if row[measure]})
    return scores


# --- The recipe -------------------------------------------------------------------------------


def test_the_recipe_holds_the_steps_and_the_published_numbers(small_walk: Explored) -> None:
    recipe = read_recipe(small_walk.recipe)
    assert recipe["steps"]
    assert all(set(step) == {"function", "parameters"} for step in recipe["steps"])
    published = {(score["part"], score["measure"]): score["value"]
                 for score in recipe["published"]}
    expected = published_scores_of(small_walk.run_folder / "packet")
    assert ("confirmation", "median_error_low") in expected
    assert published == pytest.approx(expected, rel=1e-12)
    assert recipe["versions"] == json.loads(
        (small_walk.run_folder / "packet" / "versions.json").read_text(encoding="utf-8"))


def lists_in(value: object) -> list[list[object]]:
    """Every list inside `value`, however deep, `value` itself included."""
    if isinstance(value, dict):
        return [found for held in value.values() for found in lists_in(held)]
    if isinstance(value, list):
        return [value, *(found for held in value for found in lists_in(held))]
    return []


def test_the_recipe_holds_no_row_of_the_data(small_walk: Explored) -> None:
    recipe = read_recipe(small_walk.recipe)
    text = json.dumps(recipe, ensure_ascii=False)
    raw = orders()
    for name in ("order_id", "order_value"):
        assert not [value for value in raw[name] if value and f'"{value}"' in text], name
    # A column of numbers or codes would be as long as a part, and each part has over 500 rows.
    assert max(len(held) for held in lists_in(recipe)) < 500


# --- The builder ------------------------------------------------------------------------------


def built_elsewhere(recipe: bytes, folder: Path, *, seconds: int, locales: list[str],
                    variables: dict[str, str]) -> tuple[bytes, bytes]:
    """The bytes of the script and its functions file, built from `recipe` in a process of its
    own, where the builder may open nothing but that recipe and what it writes beside it."""
    alone = folder / "alone"
    alone.mkdir(parents=True)
    path = alone / f"{json.loads(recipe)['model']}.json"
    path.write_bytes(recipe)
    built = fresh_python(BUILD_ELSEWHERE, [str(TOOLBOX), str(path), str(seconds), *locales],
                         folder, variables)
    assert built.returncode == 0, built.stderr
    opened = [Path(name) for name in json.loads(built.stdout.splitlines()[-1])]
    assert path.resolve() in opened
    assert [name for name in opened if name.parent != alone.resolve()] == []
    return bytes_built_from(path)


def bytes_built_from(recipe: Path) -> tuple[bytes, bytes]:
    """The bytes of the script and the functions file beside the recipe at `recipe`."""
    return recipe.with_suffix(".py").read_bytes(), functions_file_of(recipe).read_bytes()


def test_one_recipe_gives_the_same_bytes_anywhere(small_walk: Explored, tmp_path: Path) -> None:
    recipe = small_walk.recipe
    content = read_recipe(recipe)
    windows_lines = json.dumps(content, ensure_ascii=True, indent=4).replace("\n", "\r\n")
    first = built_elsewhere(
        recipe.read_bytes(), tmp_path / "first", seconds=1_000_000_000,
        locales=["de_DE.UTF-8", "German_Germany.1252"],
        variables={"PYTHONHASHSEED": "1", "PYTHONUTF8": "0", "TZ": "UTC", "LC_ALL": "C"})
    second = built_elsewhere(
        windows_lines.encode("ascii"), tmp_path / "second", seconds=2_000_000_000,
        locales=["tr_TR.UTF-8", "Turkish_Turkey.1254"],
        variables={"PYTHONHASHSEED": "2", "PYTHONUTF8": "1", "TZ": "Asia/Tokyo",
                   "LC_ALL": "C.UTF-8", "OMP_NUM_THREADS": "3"})
    assert first == second == bytes_built_from(recipe)
    assert not any(b"\r" in file for file in first)


@pytest.mark.parametrize(("change", "named"), [
    (lambda recipe: recipe["steps"][-1].update(function="fit_a_crystal_ball"),
     "fit_a_crystal_ball"),
    (lambda recipe: recipe.update(version=987), "987"),
], ids=["step", "version"])
def test_an_unknown_step_or_version_is_refused_by_name(
        explored: Explored, change: Callable[[dict[str, object]], None], named: str) -> None:
    read_recipe(explored.recipe)
    explored.recipe.with_suffix(".py").unlink()
    explored.functions_file.unlink()
    with pytest.raises(Refused, match=named):
        rebuilt_with(explored.recipe, change)
    assert not explored.recipe.with_suffix(".py").exists()
    assert not explored.functions_file.exists()


def one_step_script(folder: Path, function: str, **more: object) -> tuple[str, str]:
    """The texts of the script and the functions file of a recipe with one step, a call of
    `function`, which `more` adds to."""
    recipe = folder / "value-ols-full.json"
    recipe.write_text(json.dumps({
        "version": replay_script.RECIPE_VERSION, "model": "value-ols-full", "published": [],
        "versions": {}, "steps": [{"function": function, "parameters": {}} | more]}),
        encoding="utf-8")
    script, functions = replay_script.write_script(recipe)
    return script.read_text(encoding="utf-8"), functions.read_text(encoding="utf-8")


@pytest.mark.parametrize(("function", "named"), [
    ("score_number_target", ["number_scores_of"]),
    ("score_classes", ["class_scores_of", "every_class_scores_of"]),
    ("score_follow_up", ["follow_up_scores_of"])])
def test_the_functions_file_names_the_functions_that_say_what_its_scores_are(
        tmp_path: Path, function: str, named: list[str]) -> None:
    _, text = one_step_script(tmp_path, function)
    comment = text.partition("# What the run published")[2].partition("PUBLISHED =")[0]
    assert re.findall(r"`(\w+_scores_of)`", comment) == named
    for name in named:
        assert f"\ndef {name}(" in text


def test_a_step_s_note_opens_its_comment(tmp_path: Path) -> None:
    text, _ = one_step_script(tmp_path, "score_number_target", note="Only for this model.")
    assert "# 1. Only for this model. Score the predictions." in text


def test_no_two_models_share_a_functions_file() -> None:
    """Names that differ in little, that Python can't import, or that are long."""
    long = "a" * 200
    names = ["x-ordered_logit-full", "x_ordered-logit-full", "x-ordered-logit-full",
             "x_ordered_logit_full", "x_-ordered-full", "x-_ordered-full", "x.y-ols-full",
             "x_y-ols-full", "x-y-ols-full", "2025-ols-full", "_2025-ols-full", "x__y-ols-full",
             "model_2025-ols-full", f"{long}-ols-full", f"{long}b-ols-full"]
    modules = [replay_script.functions_module_of(name) for name in names]
    assert len(set(modules)) == len(names)
    for module in modules:
        assert re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*_functions", module), module
        assert len(f"from {module} import (") <= replay_script.LINE_WIDTH
    assert replay_script.functions_module_of(MODEL) == (
        "order_value__shallow_tree__full_functions")


def test_a_long_name_in_a_recipe_stays_within_the_width_and_reads_the_same(
        explored: Explored) -> None:
    """A Raw data file deep in folders, its name holding a quote and a line break."""
    name = "raw/" + "deep folder/" * 12 + 'the "last"\none.csv'

    def rename(recipe: dict[str, object]) -> None:
        step = next(step for step in recipe["steps"] if step["function"] == "read_columns")
        step["parameters"]["sources"] = {name: {name: "0" * 64}}

    text = rebuilt_with(explored.recipe, rename).read_text(encoding="utf-8")
    assert max(map(len, text.splitlines())) <= replay_script.LINE_WIDTH
    (call,) = [node for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Call)
               and isinstance(node.func, ast.Name) and node.func.id == "read_columns"]
    (sources,) = [word.value for word in call.keywords if word.arg == "sources"]
    assert ast.literal_eval(sources) == {name: {name: "0" * 64}}


# --- The script, on the run's own data and versions -------------------------------------------


@pytest.mark.parametrize("packet_of", [lambda run_folder: run_folder / "packet",
                                       lambda run_folder: published_generation(run_folder)
                                       / "packet"], ids=["run", "published"])
def test_the_script_matches_without_the_toolbox(explored: Explored, tmp_path: Path,
                                                packet_of: Callable[[Path], Path]) -> None:
    packet = packet_of(explored.run_folder)
    ran = finished(packet / "replay" / f"{explored.recipe.stem}.py", tmp_path / "away")
    assert ran.result["verdict"] == "matches"
    assert ran.result["differences"] == []
    assert_every_score_is_made_again(ran.result)
    published = {(score["part"], score["measure"]): score["published"]
                 for score in ran.result["scores"]}
    assert published == pytest.approx(published_scores_of(packet), rel=1e-12)
    assert all(measure in ran.printed for _, measure in published)
    assert "matches" in ran.printed.strip().splitlines()[-1]
    assert "Each Raw data file of clean-orders-1 is the one the run read." in ran.printed


def test_the_script_compares_every_library_it_imports_and_names_them(
        explored: Explored, tmp_path: Path) -> None:
    script = explored.recipe.with_suffix(".py")
    imported = set()
    constants = {}
    lines = [line for file in (script, explored.functions_file)
             for line in ast.parse(file.read_text(encoding="utf-8")).body]
    for line in lines:
        if isinstance(line, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in line.names)
        elif isinstance(line, ast.ImportFrom):
            imported.add(line.module.split(".")[0])
        elif isinstance(line, ast.Assign) and line.targets[0].id in ("PACKAGES", "VERSIONS"):
            constants[line.targets[0].id] = ast.literal_eval(line.value)
    installed = metadata.packages_distributions()
    assert explored.functions_file.stem in imported
    imported -= {explored.functions_file.stem, *sys.stdlib_module_names}
    packages = {installed[name][0] for name in imported}
    assert set(constants["PACKAGES"]) == packages
    assert packages <= set(constants["VERSIONS"])
    ran = finished(script, tmp_path / "away")
    assert ("The versions of Python, numpy, pandas and scikit-learn are the run's own."
            in ran.printed)


def test_the_script_sets_one_thread_before_numpy_is_imported(explored: Explored,
                                                             tmp_path: Path) -> None:
    """The environment asks for three; numpy reads it once, when it is first imported."""
    names = ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"]
    watched = WITHOUT_THE_TOOLBOX.replace("        return None\n", f"""\
        if name == "numpy":
            import os
            print("numpy finds", *(os.environ[each] for each in {names}))
        return None
""")
    assert watched != WITHOUT_THE_TOOLBOX
    folder = tmp_path / "away"
    folder.mkdir()
    ran = fresh_python(watched, [str(explored.recipe.with_suffix(".py"))], folder,
                       dict.fromkeys(names, "3"))
    said = [line for line in ran.stdout.splitlines() if line.startswith("numpy finds")]
    assert said == ["numpy finds 1 1 1"], ran.stdout + ran.stderr
    assert ran.stdout.strip().splitlines()[-1] == "matches"


# --- The script, where something differs ------------------------------------------------------


def with_changed_cell(path: Path, column: str, new: str) -> None:
    """Give one Raw data row, whose own cells are all there, the value `new` in `column`."""
    raw = orders()
    raw.loc[1, column] = new
    raw.to_csv(path, index=False)


@pytest.mark.parametrize(("column", "new"), [("distance_km", "61.5"), ("order_id", "B00001")],
                         ids=["a column the model reads", "a column it does not"])
def test_a_changed_cell_of_raw_data_is_named_and_the_script_finishes(
        explored: Explored, tmp_path: Path, column: str, new: str) -> None:
    with_changed_cell(explored.raw_file, column, new)
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    assert ran.result["verdict"] != "matches"
    assert RAW_FILE in ran.result["verdict"]
    assert any(RAW_FILE in sentence for sentence in ran.result["differences"])
    # It opens with what differs, before the table of scores.
    assert ran.printed.index(RAW_FILE) < ran.printed.index("median_error")
    assert all(score["reproduced"] is not None for score in ran.result["scores"])
    if column == "order_id":
        assert_every_score_is_made_again(ran.result)


def test_a_changed_version_is_named_and_the_script_finishes(explored: Explored,
                                                            tmp_path: Path) -> None:
    script = rebuilt_with(explored.recipe,
                          lambda recipe: recipe["versions"].update(numpy="1.0.0"))
    ran = finished(script, tmp_path / "away")
    assert ran.result["verdict"] != "matches"
    assert "numpy" in ran.result["verdict"]
    (sentence,) = ran.result["differences"]
    assert "numpy" in sentence
    assert "1.0.0" in sentence
    assert np.__version__ in sentence
    assert ran.printed.index("1.0.0") < ran.printed.index("median_error")
    assert_every_score_is_made_again(ran.result)


@pytest.mark.parametrize("part", list(SCORE_TABLES))
def test_a_tampered_published_score_is_named_and_the_script_finishes(
        explored: Explored, tmp_path: Path, part: str) -> None:
    def tamper(recipe: dict[str, object]) -> None:
        (score,) = [score for score in recipe["published"]
                    if (score["part"], score["measure"]) == (part, "r_squared")]
        score["value"] *= 1.01

    ran = finished(rebuilt_with(explored.recipe, tamper), tmp_path / "away")
    assert not ran.result["verdict"].startswith("matches")
    assert "r_squared" in ran.result["verdict"]
    (sentence,) = ran.result["differences"]
    assert part in sentence.lower()
    assert "r_squared" in sentence
    assert ran.result["largest_difference"] == pytest.approx(0.01 / 1.01, rel=0.05)


def without_its_distances(path: Path) -> None:
    orders().drop(columns="distance_km").to_csv(path, index=False)


def as_no_csv_file(path: Path) -> None:
    path.write_bytes(b"\xff\xfe\x00\x81\x8d" * 40)


UNUSABLE = {without_its_distances: "distance_km", as_no_csv_file: RAW_FILE}


@pytest.mark.parametrize("spoil", UNUSABLE, ids=lambda spoil: spoil.__name__)
def test_raw_data_the_script_can_t_use_is_named_and_the_clean_dataset_is_read(
        explored: Explored, tmp_path: Path, spoil: Callable[[Path], None]) -> None:
    """The file is there, but lacks a column the model needs or can't be read as CSV."""
    spoil(explored.raw_file)
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    assert_every_score_is_made_again(ran.result)
    assert ran.result["verdict"].startswith("matches, but not everything")
    (sentence,) = [said for said in ran.result["differences"] if "Clean dataset" in said]
    for said in (RAW_FILE, UNUSABLE[spoil], explored.clean_folder.name,
                 "the cleaning wasn't checked"):
        assert said in sentence and said in ran.result["verdict"], said


@pytest.mark.parametrize("spoil", UNUSABLE, ids=lambda spoil: spoil.__name__)
def test_the_script_ends_early_only_where_the_clean_dataset_can_t_be_read_either(
        explored: Explored, tmp_path: Path, spoil: Callable[[Path], None]) -> None:
    clean_folder = explored.clean_folder
    spoil(explored.raw_file)
    shutil.rmtree(clean_folder)
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    for said in ("Not reproduced: ", RAW_FILE, UNUSABLE[spoil], clean_folder.name):
        assert said in ran.result["verdict"], said
    assert "matches" not in ran.printed
    assert all(score["reproduced"] is None for score in ran.result["scores"])


def test_without_the_packet_s_rows_file_it_says_so_and_ends(explored: Explored,
                                                            tmp_path: Path) -> None:
    (explored.run_folder / "packet" / "rows.csv").unlink()
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    assert ran.result["verdict"].startswith("Not reproduced: rows.csv ")
    assert all(score["reproduced"] is None for score in ran.result["scores"])


def test_without_its_functions_file_the_script_stops_and_names_it(explored: Explored,
                                                                  tmp_path: Path) -> None:
    script = explored.recipe.with_suffix(".py")
    explored.functions_file.unlink()
    folder = tmp_path / "away"
    folder.mkdir()
    ran = fresh_python(WITHOUT_THE_TOOLBOX, [str(script)], folder)
    assert ran.returncode != 0
    assert ran.stderr.strip().splitlines()[-1] == (
        f"ModuleNotFoundError: No module named '{explored.functions_file.stem}'")
    opening = " ".join(ast.get_docstring(ast.parse(script.read_text("utf-8"))).split())
    assert f"Keep it beside {explored.functions_file.name}" in opening
    readme = (explored.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    assert '"No module named"' in readme


# --- The script, where the data are gone ------------------------------------------------------


def test_without_the_raw_data_it_starts_from_the_clean_dataset(explored: Explored,
                                                               tmp_path: Path) -> None:
    explored.raw_file.unlink()
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    assert_every_score_is_made_again(ran.result)
    assert ran.result["verdict"] != "matches"
    (sentence,) = ran.result["differences"]
    for text in (sentence, ran.result["verdict"]):
        assert RAW_FILE in text
        assert "cleaning wasn't checked" in text
        assert "not found" in text
    assert "gone" not in ran.printed


def test_without_the_clean_dataset_too_it_claims_no_match(explored: Explored,
                                                          tmp_path: Path) -> None:
    clean_folder = explored.clean_folder
    explored.raw_file.unlink()
    shutil.rmtree(clean_folder)
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away")
    said = " ".join(ran.result["differences"])
    assert RAW_FILE in said
    assert clean_folder.name in said
    assert "matches" not in ran.printed
    assert ran.result["largest_difference"] is None
    assert {(score["part"], score["measure"]): score["published"]
            for score in ran.result["scores"]} == pytest.approx(
                published_scores_of(explored.run_folder / "packet"), rel=1e-12)
    assert all(score["reproduced"] is None for score in ran.result["scores"])
    assert_it_names_the_folder_it_looked_in(ran, explored.study_folder)


def assert_it_names_the_folder_it_looked_in(ran: Replayed, folder: Path) -> None:
    """The script found no data in `folder`: it says so, and how to name another, and never
    that the data are gone."""
    assert ran.result["verdict"].startswith("Not reproduced: ")
    assert str(folder.resolve()) in ran.result["verdict"]
    assert "not found there" in ran.result["verdict"]
    assert "run the script again with the Study's folder" in ran.result["verdict"]
    assert "gone" not in ran.printed


def test_a_wrong_study_folder_is_named_and_not_called_lost_data(explored: Explored,
                                                                tmp_path: Path) -> None:
    wrong = tmp_path / "elsewhere"
    ran = finished(explored.recipe.with_suffix(".py"), tmp_path / "away", str(wrong))
    assert_it_names_the_folder_it_looked_in(ran, wrong)


# --- Around the script ------------------------------------------------------------------------


def test_the_packet_s_readme_says_how_to_run_the_script(small_walk: Explored) -> None:
    path = small_walk.run_folder / "packet" / "README.md"
    assert path.is_file(), "The packet has no README."
    assert re.search(r"python \S*model-\d+\.py", path.read_text(encoding="utf-8"))


def test_the_packet_s_trace_lists_the_script_s_two_files(small_walk: Explored) -> None:
    trace = json.loads((small_walk.run_folder / "packet" / "trace.json").read_text("utf-8"))
    for path in (small_walk.recipe.with_suffix(".py"), small_walk.functions_file):
        assert trace["files"][f"replay/{path.name}"] == {
            "sha256": sha256(path.read_bytes()).hexdigest(), "step": "report"}


def test_a_study_made_before_0_6_gets_no_script_and_the_report_says_so(
        explored: Explored, tmp_path: Path) -> None:
    """Its Clean dataset has no Raw data hash or row numbers, and its run no log or versions.
    The script the run left before goes too, with all it left when it was run: it would be
    read as this Report's."""
    for packet in (explored.run_folder, published_generation(explored.run_folder)):
        script = packet / "packet" / "replay" / f"{explored.recipe.stem}.py"
        finished(script, tmp_path / f"away-{packet.name}")
        assert (script.parent / "__pycache__").is_dir()
    profile_file = explored.clean_folder / "profile.json"
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    for source in profile["preparation"]["sources"]:
        del source["files"]
    profile_file.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    (explored.clean_folder / ".source-rows.npy").unlink()
    save_as_before_0_6(explored.run_folder)
    with fewer_resamples():
        printed = printed_by(opened_run(explored.study_folder, "models").go)
    assert "no step ran" in printed
    assert not list((explored.run_folder / "packet").rglob("model-*.py"))
    assert list((explored.run_folder / "packet" / "replay").iterdir()) == []
    pages = published_generation(explored.run_folder).glob("*.html")
    text = " ".join(re.sub(r"<[^>]+>", " ", page.read_text(encoding="utf-8"))
                    for page in [explored.run_folder / "overview.html", *pages])
    said = [sentence for sentence in re.split(r"\.\s", text)
            if "Replay script" in sentence and "explore again" in " ".join(sentence.split())]
    assert said


def test_the_statistics_guide_has_an_entry_for_the_replay_script() -> None:
    (entry,) = entries_of(["replay-script"])
    assert "Replay script" in entry
