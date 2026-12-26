"""Cleaning scripts, `eda_helper/cleaning.py` and the template `eda_helper/cleaning_template.py`
(build ticket 33; gap G2; v1-15 Q35, v1-14 Q100, v1-23 Q44).

A Cleaning script defines `clean(chunk)`, which takes one chunk of one Raw data source as
strings and returns it cleaned, as strings. These tests read the shared synthetic Raw data
(`tests/toolbox/synthetic.py`), written into a Study's `raw/` folder as CSV files.

Most tests here give each script's `clean` as a function of this file, through
`functions_as_scripts`, and the script's file holds only text to hash; the tests at the end
read real scripts from their files, through `cleaning.clean_function_of`.
"""

from __future__ import annotations

import ast
import inspect
import re
import sys
import tracemalloc
import zipfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import checkpoints, cleaning, cleaning_template, read
from eda_helper.run_log.lineage import script_hash_of
from eda_helper.records import StepResult
from eda_helper.refusals import Refused
from synthetic import raw_strings, seasonal_daily_table, write_csv_chunks

TEMPLATE = Path(cleaning_template.__file__)
# The synthetic Raw data's 2,193 rows, written 500 rows to a file: five chunks.
ROWS = 2193
ROWS_PER_FILE = 500


# --- Helpers ----------------------------------------------------------------------------------

def study_with_orders(folder: Path) -> tuple[list[Path], Path]:
    """A Study's `raw/` folder holding the synthetic Raw data as a folder of CSV files,
    `orders`, and an empty `cleaning/` folder; return the sources and the cleaning folder."""
    orders = folder / "raw" / "orders"
    orders.mkdir(parents=True)
    write_csv_chunks(raw_strings(seasonal_daily_table()), orders, ROWS_PER_FILE)
    cleaning_folder = folder / "cleaning"
    cleaning_folder.mkdir()
    return [orders], cleaning_folder


def functions_as_scripts(monkeypatch: pytest.MonkeyPatch, cleaning_folder: Path,
                         functions: dict[str, Callable[[pd.DataFrame], pd.DataFrame]]) -> None:
    """Write each script in `functions`, by file name, into `cleaning_folder` as the text of
    its function, and have `cleaning.clean_function_of` give that function for its file."""
    for file_name, function in functions.items():
        (cleaning_folder / file_name).write_text(inspect.getsource(function), encoding="utf-8")

    def clean_function_given(script_file: Path) -> Callable[[pd.DataFrame], pd.DataFrame]:
        return functions[script_file.name]

    monkeypatch.setattr(cleaning, "clean_function_of", clean_function_given)


def one_chunk() -> pd.DataFrame:
    """A small chunk of Raw data as the reader gives it, a source's second: strings, missing
    values as NaN, its index numbering its rows within its source."""
    return pd.DataFrame({"customer": ["C1", "TEST-9", "C2", np.nan],
                         "weight_kg": ["12.5", "-999", np.nan, "3"]}, dtype=object,
                        index=pd.RangeIndex(500, 504))


# The scripts' `clean` functions, each the kind of change G2 allows.

def mark_unknown_revenue_and_drop_north(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk["revenue"] = chunk["revenue"].mask(chunk["revenue"] == "N/A")
    chunk = chunk[chunk["site"] != "north"]
    chunk["unit_number"] = chunk["unit_id"].str.removeprefix("U")
    return chunk.drop(columns=["late"])


def leave_it_as_it_was(chunk: pd.DataFrame) -> pd.DataFrame:
    return chunk


def change_in_place_then_fail(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk["weight_kg"] = "changed"
    raise KeyError("price")


def return_nothing(chunk: pd.DataFrame) -> pd.DataFrame:
    # Leaves out `return chunk`, on purpose.
    chunk["weight_kg"] = chunk["weight_kg"].str.strip()


def return_a_list(chunk: pd.DataFrame) -> pd.DataFrame:
    # Hinted as every clean is; it breaks the contract on purpose.
    return list(chunk.columns)


def return_numbers(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk["weight_kg"] = pd.to_numeric(chunk["weight_kg"])
    return chunk


def renumber_the_rows(chunk: pd.DataFrame) -> pd.DataFrame:
    return chunk[chunk["customer"] != "TEST-9"].reset_index(drop=True)


def repeat_a_column(chunk: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([chunk, chunk[["customer"]]], axis=1)


def fill_missing_staff_with_the_chunk_s_mean(chunk: pd.DataFrame) -> pd.DataFrame:
    """An answer that depends on which rows share a chunk."""
    staff = pd.to_numeric(chunk["staff"], errors="coerce")
    chunk["staff"] = staff.fillna(staff.mean()).map(repr).astype(object)
    return chunk


def add_a_column_when_a_value_shows(chunk: pd.DataFrame) -> pd.DataFrame:
    if (chunk["site"] == "south").all():
        chunk["note"] = "all south"
    return chunk[chunk["site"] == "south"]


# --- A script's change is applied and recorded --------------------------------------------

def test_a_script_s_change_is_applied_to_every_chunk_of_its_source(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": mark_unknown_revenue_and_drop_north})
    chunks = list(cleaning.cleaned_raw_chunks(sources, cleaning_folder, ["orders-1.py"]))
    assert len(chunks) == 5
    assert {source for source, _ in chunks} == {"orders"}
    cleaned = pd.concat([chunk for _, chunk in chunks])
    assert list(cleaned.columns) == ["order_date", "site", "unit_id", "staff", "revenue",
                                     "unit_number"]
    assert "north" not in set(cleaned["site"])
    assert "N/A" not in set(cleaned["revenue"].dropna())
    assert len(cleaned) == ROWS * 2 // 3
    assert cleaned["unit_number"].iloc[0] == cleaned["unit_id"].iloc[0].removeprefix("U")


def test_a_script_gives_the_same_bytes_whatever_memory_is_free(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = pd.concat([raw_strings(seasonal_daily_table(seed)) for seed in range(3)])
    source = tmp_path / "orders.csv"
    raw.to_csv(source, index=False)
    functions_as_scripts(monkeypatch, tmp_path,
                         {"orders-1.py": fill_missing_staff_with_the_chunk_s_mean})
    cleaned = []
    chunks_read = []
    for free_bytes in (2**20, 2**34):
        monkeypatch.setattr(read, "free_memory_bytes", lambda free=free_bytes: free)
        chunks_read.append(sum(1 for _ in read.raw_chunks([source])))
        chunks = cleaning.cleaned_raw_chunks([source], tmp_path, ["orders-1.py"])
        cleaned.append(pd.concat([chunk for _, chunk in chunks]).to_csv().encode("utf-8"))
    # The two amounts do cut the file differently where no script reads it.
    assert chunks_read[0] > chunks_read[1]
    assert cleaned[0] == cleaned[1]


def test_a_script_is_recorded_with_its_hash_rows_and_columns(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": mark_unknown_revenue_and_drop_north})
    [record] = cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])
    assert record.file_name == "orders-1.py"
    assert record.script_hash == script_hash_of(cleaning_folder / "orders-1.py")
    assert record.raw_source == "orders"
    assert (record.rows_in, record.rows_out) == (ROWS, ROWS * 2 // 3)
    assert record.columns_added == ["unit_number"]
    assert record.columns_removed == ["late"]
    assert record.columns_changed == ["revenue"]


def test_a_script_that_changes_nothing_records_no_column(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder, {"orders-1.py": leave_it_as_it_was})
    [record] = cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])
    assert (record.rows_in, record.rows_out) == (ROWS, ROWS)
    assert (record.columns_added, record.columns_removed, record.columns_changed) == (
        [], [], [])


def test_a_source_with_no_script_is_read_as_it_is(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    staffing = tmp_path / "raw" / "staffing.csv"
    staffing.write_text("site,staff\nnorth,NULL\nsouth,4\n", encoding="utf-8")
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": mark_unknown_revenue_and_drop_north})
    chunks = list(cleaning.cleaned_raw_chunks([*sources, staffing], cleaning_folder,
                                              ["orders-1.py"]))
    [(source, chunk)] = [(source, chunk) for source, chunk in chunks if source != "orders"]
    assert source == "staffing.csv"
    assert chunk["site"].tolist() == ["north", "south"]
    assert chunk["staff"].isna().tolist() == [True, False]
    records = cleaning.cleaning_script_records([*sources, staffing], cleaning_folder,
                                               ["orders-1.py"])
    assert [record.raw_source for record in records] == ["orders"]


def test_records_come_in_the_order_the_run_file_lists_the_scripts(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    staffing = tmp_path / "raw" / "staffing.zip"
    with zipfile.ZipFile(staffing, "w") as archive:
        archive.writestr("staffing.csv", "site,staff\nnorth,4\n")
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-2.py": leave_it_as_it_was,
                          "staffing-1.py": leave_it_as_it_was})
    records = cleaning.cleaning_script_records([*sources, staffing], cleaning_folder,
                                               ["staffing-1.py", "orders-2.py"])
    assert [(record.file_name, record.raw_source) for record in records] == [
        ("staffing-1.py", "staffing.zip"), ("orders-2.py", "orders")]


# --- Changing the script changes its hash and redoes the step -----------------------------

def test_changing_a_script_changes_its_hash_and_the_step_runs_again(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder, {"orders-1.py": leave_it_as_it_was})
    [before] = cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])
    run_folder = tmp_path / "run-prepare-first-look-1"
    run_folder.mkdir()

    def fingerprint(script_hash: str) -> str:
        return checkpoints.fingerprint_of("cleaning_scripts", [f"orders-1.py:{script_hash}"],
                                          {"cleaning_scripts": ["orders-1.py"]}, "0.1.0",
                                          earlier_fingerprint="")

    checkpoints.write_checkpoint(run_folder, "cleaning_scripts",
                                 fingerprint(before.script_hash),
                                 StepResult(cleaning_scripts=[before]))
    same = {"cleaning_scripts": fingerprint(before.script_hash)}
    assert checkpoints.steps_to_run(run_folder, ["cleaning_scripts"], same) == []
    with (cleaning_folder / "orders-1.py").open("a", encoding="utf-8") as script:
        script.write("# also keep the north site\n")
    [after] = cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])
    assert after.script_hash != before.script_hash
    assert after.script_hash == script_hash_of(cleaning_folder / "orders-1.py")
    changed = {"cleaning_scripts": fingerprint(after.script_hash)}
    assert checkpoints.steps_to_run(run_folder, ["cleaning_scripts"], changed) == [
        "cleaning_scripts"]


def test_loading_a_script_writes_no_bytecode_beside_it(tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    # 0.2 ticket 19 Q21: no __pycache__ folder litters the Study's cleaning/ folder, even
    # where Python writes bytecode (the test suite turns it off), and Python's own setting is
    # left as it was.
    monkeypatch.setattr(sys, "dont_write_bytecode", False)
    script = tmp_path / "cleaning" / "orders-1.py"
    script.parent.mkdir()
    script.write_text("def clean(chunk):\n    return chunk\n", encoding="utf-8")
    clean = cleaning.clean_function_of(script)
    assert callable(clean)
    assert sorted(path.name for path in script.parent.iterdir()) == ["orders-1.py"]
    assert sys.dont_write_bytecode is False


# --- A failing script is refused, and nothing it touched is kept --------------------------

def test_a_failing_script_is_refused_with_its_name_its_line_and_its_error() -> None:
    this_file = Path(__file__)
    failing_line = inspect.getsourcelines(change_in_place_then_fail)[1] + 2
    with pytest.raises(Refused) as refused:
        cleaning.cleaned_chunk(change_in_place_then_fail, this_file, "orders.csv", one_chunk())
    message = str(refused.value)
    assert message.startswith(f"The Cleaning script {this_file.name} failed at line "
                              f'{failing_line} ("raise KeyError("price")") on the chunk of '
                              f"orders.csv whose index runs from 500 to 503: "
                              f"KeyError: 'price'.")
    assert "Nothing it changed was kept" in message
    assert "cleaning/" in message


def test_a_failing_script_run_on_its_source_is_refused_by_its_file_name(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)

    def fail_on_the_third_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
        if chunk.index[0] == 2 * ROWS_PER_FILE:
            raise ValueError("an odd row")
        return chunk

    functions_as_scripts(monkeypatch, cleaning_folder, {"orders-1.py": fail_on_the_third_chunk})
    with pytest.raises(Refused, match=r"^The Cleaning script orders-1\.py failed on the chunk "
                                      r"of orders whose index runs from 1000 to 1499: "
                                      r"ValueError: an odd row\."):
        cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])


def test_nothing_a_failing_script_changed_is_kept() -> None:
    chunk = one_chunk()
    as_read = chunk.copy()
    with pytest.raises(Refused):
        cleaning.cleaned_chunk(change_in_place_then_fail, Path(__file__), "orders.csv", chunk)
    pd.testing.assert_frame_equal(chunk, as_read)


@pytest.mark.parametrize(("clean", "says"), [
    (return_a_list, r"returned a list, not a DataFrame\. End clean with return chunk"),
    (return_nothing, r"returned nothing \(None\), not a DataFrame"),
    (return_numbers, r'returned "weight_kg" holding values that aren\'t text, such as 12\.5 '
                     r"\(a float\)\. Keep every value a string"),
    (renumber_the_rows, r"changed the index of the rows it kept \(such as with reset_index"),
    (repeat_a_column, r'returned the column "customer" twice'),
])
def test_a_script_that_breaks_the_contract_is_refused(
        clean: Callable[[pd.DataFrame], pd.DataFrame], says: str) -> None:
    with pytest.raises(Refused, match=r"^The Cleaning script test_cleaning\.py " + says):
        cleaning.cleaned_chunk(clean, Path(__file__), "orders.csv", one_chunk())


def test_a_script_that_returns_other_columns_for_a_later_chunk_is_refused(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": add_a_column_when_a_value_shows})
    one_site_rows = tmp_path / "raw" / "orders" / "orders-6.csv"
    one_site_rows.write_text("order_date,site,unit_id,staff,revenue,late\n"
                             "2026-01-01,south,U0001,3,10.00,no\n", encoding="utf-8")
    with pytest.raises(Refused, match=r'^The Cleaning script orders-1\.py added "note" for the '
                                      r"chunk of orders whose index runs from 2193 to 2193, "
                                      r"against the chunks before it\."):
        cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])


# --- Naming scripts and their sources -----------------------------------------------------

@pytest.mark.parametrize(("script_names", "says"), [
    (["orders-1.py", "orders-2.py"], r'two Cleaning scripts for the Raw data source "orders"'),
    (["orders.py"], r'"orders\.py" isn\'t a Cleaning script\'s name'),
    (["sales-1.py"], r'"sales-1\.py" is for the Raw data source "sales", which this run '
                     r"doesn't read\. It reads orders"),
    (["orders-3.py"], r'There is no Cleaning script "orders-3\.py" in the Study\'s cleaning/ '
                      r"folder"),
])
def test_a_script_named_wrongly_is_refused_before_any_runs(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, script_names: list[str],
        says: str) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": leave_it_as_it_was, "orders-2.py": leave_it_as_it_was,
                          "sales-1.py": leave_it_as_it_was, "orders.py": leave_it_as_it_was})
    with pytest.raises(Refused, match=says):
        cleaning.cleaning_script_records(sources, cleaning_folder, script_names)
    with pytest.raises(Refused, match=says):
        next(cleaning.cleaned_raw_chunks(sources, cleaning_folder, script_names))


def test_a_script_for_a_run_that_reads_no_raw_data_is_refused(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, cleaning_folder = study_with_orders(tmp_path)
    functions_as_scripts(monkeypatch, cleaning_folder, {"orders-1.py": leave_it_as_it_was})
    with pytest.raises(Refused, match=r"but this run reads no Raw data\. Add the source's file "
                                      r"in raw/, such as orders\.csv"):
        cleaning.cleaning_script_records([], cleaning_folder, ["orders-1.py"])


def test_a_script_whose_source_has_two_matching_files_is_refused(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    as_one_file = tmp_path / "raw" / "orders.csv"
    as_one_file.write_text("site\nnorth\n", encoding="utf-8")
    functions_as_scripts(monkeypatch, cleaning_folder, {"orders-1.py": leave_it_as_it_was})
    with pytest.raises(Refused, match=r'"orders-1\.py" could be for orders or orders\.csv'):
        cleaning.cleaning_script_records([*sources, as_one_file], cleaning_folder,
                                         ["orders-1.py"])


# --- Memory ----------------------------------------------------------------------------------

def test_cleaning_many_chunks_holds_no_more_than_a_few_at_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A script's pandas `.str` calls leave reference cycles that keep each chunk until a full
    garbage collection (build ticket 04), so a long source could pile its chunks up."""
    sources, cleaning_folder = study_with_orders(tmp_path)
    write_csv_chunks(raw_strings(seasonal_daily_table(seed=1)), sources[0], ROWS_PER_FILE,
                     stem="more")
    functions_as_scripts(monkeypatch, cleaning_folder,
                         {"orders-1.py": mark_unknown_revenue_and_drop_north})

    def peak_bytes(source_folders: list[Path]) -> int:
        tracemalloc.start()
        for _ in cleaning.cleaned_raw_chunks(source_folders, cleaning_folder, ["orders-1.py"]):
            pass
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        return peak

    peak_bytes(sources)
    ten_files = peak_bytes(sources)
    for copy in range(3):
        write_csv_chunks(raw_strings(seasonal_daily_table(seed=2 + copy)), sources[0],
                         ROWS_PER_FILE, stem=f"copy{copy}")
    twenty_five_files = peak_bytes(sources)
    assert twenty_five_files < 1.25 * ten_files


# --- The template --------------------------------------------------------------------------

def template_docstring() -> str:
    """The template's doc: its module docstring."""
    doc = ast.get_docstring(ast.parse(TEMPLATE.read_text(encoding="utf-8")))
    assert doc is not None
    return doc


def template_examples() -> list[str]:
    """Each example `clean` in the template's doc, as code."""
    return re.findall(r"```python\n(.*?)```", template_docstring(), re.DOTALL)


def test_the_template_as_it_is_returns_its_chunk_unchanged() -> None:
    chunk = one_chunk()
    pd.testing.assert_frame_equal(cleaning_template.clean(chunk.copy()), chunk)


def test_the_template_is_written_to_the_instruction_rules() -> None:
    doc = template_docstring()
    assert doc.startswith("# The Cleaning script template\n\nFollow these steps in order, as "
                          "written, and add nothing to them.")
    headings = re.findall(r"^## (.+)$", doc, re.MULTILINE)
    assert headings == ["The words it uses", "What a Cleaning script must do", "Steps",
                        "If/then rules", "What `clean` returns", "Examples", "Self-check"]
    steps = re.findall(r"^\d\. \*\*(.+?)\*\*\s+Goal:\s.+?\sAction:\s.+?\sDone\s+when\s", doc,
                       re.MULTILINE | re.DOTALL)
    assert len(steps) == 4
    assert len(template_examples()) >= 3


def test_each_example_in_the_template_is_a_clean_function() -> None:
    for example in template_examples():
        tree = ast.parse(example)
        [function] = tree.body
        assert isinstance(function, ast.FunctionDef)
        assert function.name == "clean"
        assert ast.unparse(function.returns) == "pd.DataFrame"
        assert isinstance(function.body[-1], ast.Return)


def write_template_filled_with(example: str, script_file: Path) -> None:
    """Write the template into `script_file` with its `clean` replaced by `example`."""
    template = TEMPLATE.read_text(encoding="utf-8")
    before_clean = template[:template.rindex("def clean(")]
    script_file.write_text(before_clean + example, encoding="utf-8")


def test_the_template_filled_with_each_example_runs(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    shipments = raw / "shipments.csv"
    shipments.write_text("customer,weight,weight_kg,status\n"
                         "C1,12 kg,12.5,ok\nTEST-1,3 lb,-999,ok\nC2,,NULL,cancelled\n",
                         encoding="utf-8")
    cleaning_folder = tmp_path / "cleaning"
    cleaning_folder.mkdir()
    for number, example in enumerate(template_examples(), start=1):
        write_template_filled_with(example, cleaning_folder / f"shipments-{number}.py")
        [record] = cleaning.cleaning_script_records([shipments], cleaning_folder,
                                                    [f"shipments-{number}.py"])
        assert record.rows_in == 3
        changed_something = (len(record.columns_added) > 0 or len(record.columns_removed) > 0
                             or len(record.columns_changed) > 0
                             or record.rows_out < record.rows_in)
        assert changed_something


def test_a_script_that_doesn_t_parse_is_refused_with_its_line(tmp_path: Path) -> None:
    script_file = tmp_path / "orders-1.py"
    script_file.write_text("import pandas as pd\n\ndef clean(chunk)\n    return chunk\n",
                           encoding="utf-8")
    with pytest.raises(Refused, match=r"^The Cleaning script orders-1\.py can't be read as "
                                      r"Python at line 3"):
        cleaning.clean_function_of(script_file)


def test_a_script_with_no_clean_function_is_refused(tmp_path: Path) -> None:
    script_file = tmp_path / "orders-1.py"
    script_file.write_text("import pandas as pd\n\ndef tidy(chunk):\n    return chunk\n",
                           encoding="utf-8")
    with pytest.raises(Refused, match=r"^The Cleaning script orders-1\.py defines no function "
                                      r"`clean`"):
        cleaning.clean_function_of(script_file)


def test_a_script_that_fails_as_it_is_read_is_refused_with_its_line(tmp_path: Path) -> None:
    script_file = tmp_path / "orders-1.py"
    script_file.write_text("import pandas as pd\n\nLIMIT = int('ten')\n", encoding="utf-8")
    with pytest.raises(Refused, match=r"^The Cleaning script orders-1\.py failed at line 3 "
                                      r"\(\"LIMIT = int\('ten'\)\"\) as it was read"):
        cleaning.clean_function_of(script_file)


def test_a_script_read_from_its_file_that_fails_names_its_line(tmp_path: Path) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    (cleaning_folder / "orders-1.py").write_text(
        "import pandas as pd\n\n\ndef clean(chunk: pd.DataFrame) -> pd.DataFrame:\n"
        '    chunk["price"] = chunk["cost"]\n    return chunk\n', encoding="utf-8")
    with pytest.raises(Refused, match=r'^The Cleaning script orders-1\.py failed at line 5 '
                                      r'\("chunk\["price"\] = chunk\["cost"\]"\) on the chunk '
                                      r"of orders whose index runs from 0 to 499: KeyError"):
        cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])


@pytest.mark.parametrize("script", [
    "# Caf\u00e9 orders.\ndef clean(chunk):\n    return chunk\n",
    "def clean(chunk):\n    chunk['site'] = 'Caf\u00e9'\n    return chunk\n"])
def test_a_script_not_saved_as_utf_8_is_refused_with_how_to_save_it(
        tmp_path: Path, script: str) -> None:
    sources, cleaning_folder = study_with_orders(tmp_path)
    (cleaning_folder / "orders-1.py").write_bytes(script.encode("latin-1"))
    with pytest.raises(Refused, match=r"^The Cleaning script orders-1\.py isn't UTF-8 text.*"
                                      r"in Notepad, File, Save As, then UTF-8 under Encoding"):
        cleaning.cleaning_script_records(sources, cleaning_folder, ["orders-1.py"])
