"""A Replay script's own reading of the Raw data gives what prepare's does: the same rows and
values from a CSV file, a folder and a zip, for each type of column it can clean. It names each
file that isn't as the run read it, and says in one sentence why it can't go on."""

from __future__ import annotations

import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import cache, read, replay_functions, replay_recipe, steps_explore_run_log
from report_checks import links

COLUMNS = {
    "key": {"type": "identifier"},
    "price": {"type": "numeric", "strip": ["$", ","], "missing": ["N/A"]},
    "count": {"type": "integer"},
    "rush": {"type": "boolean"},
    "site": {"type": "categorical", "missing": ["?"]},
    "size": {"type": "ordinal", "order": ["Small", "Large"]},
    "made": {"type": "date", "format": "%d/%m/%Y"},
    "seen": {"type": "timestamp", "format": "ISO8601"},
    "sent": {"type": "timestamp"},
}
# Values each type reads, reads another way, or can't read.
VALUES = {
    "price": ["$1,200.50", "12", " 7 ", "N/A", "1_000", "inf", "nan", "1e3", "0.1", "x", ""],
    "count": ["3", "2.5", "-4", "9007199254740993", "NULL", "4.0"],
    "rush": ["Yes", "no", " T ", "0", "maybe", ""],
    "site": ["Łódź", "a, \"b\"", "north ", "north", "?", "\t", "two\nlines"],
    "size": ["Large", "Small", "small", ""],
    "made": ["03/02/2025", "31/02/2025", "2025-02-03", ""],
    "seen": ["2025-01-02 03:04:05", "2025-01-02T03:04", "x"],
    "sent": ["2025-01-02T03:04:05+02:00", "2025-01-02T03:04:05Z", ""],
}


def raw_table(rows: int, seed: int) -> pd.DataFrame:
    """A Raw data table holding `VALUES` at random, and a column no script asks for."""
    rng = np.random.default_rng(seed)
    table = {name: rng.choice(np.array(values, dtype=object), rows)
             for name, values in VALUES.items()}
    keys = [f"K{number}" for number in rng.integers(0, rows, rows)]
    return pd.DataFrame({"unused": "u", "key": keys} | table, dtype=object)


def written(folder: Path, kind: str) -> Path:
    """Two tables as one Raw data source of `kind` in `folder`: ten's file comes after nine's,
    and the one CSV file opens with a byte order mark and holds a blank line."""
    texts = {f"part-{number}.csv": raw_table(300, number).to_csv(index=False)
             for number in (10, 9)}
    if kind == "folder":
        source = folder / "parts"
        source.mkdir()
        for name, text in texts.items():
            (source / name).write_text(text, encoding="utf-8", newline="")
        return source
    if kind == "zip":
        source = folder / "parts.zip"
        with zipfile.ZipFile(source, "w") as archive:
            for name, text in texts.items():
                archive.writestr(name, text)
            archive.writestr("__MACOSX/part-9.csv", "no data")
        return source
    source = folder / "parts.csv"
    header, rest = texts["part-9.csv"].split("\n", 1)
    source.write_text(f"{header}\n\n{rest}", encoding="utf-8-sig", newline="")
    return source


@pytest.mark.parametrize("kind", ["csv", "folder", "zip"])
def test_it_reads_and_cleans_the_raw_data_as_prepare_does(tmp_path: Path, kind: str) -> None:
    source = written(tmp_path, kind)
    chunks = pd.concat([chunk for _, chunk in read.raw_chunks([source])])
    # Prepare left every third row out, so a level first seen there comes later or never.
    kept = chunks.iloc[np.flatnonzero(np.arange(len(chunks)) % 3 != 1)]
    cache.write_column_cache([kept[list(COLUMNS)]], COLUMNS, tmp_path / "cache")
    split = {"source": np.zeros(len(kept), dtype=int), "row": kept.index.to_numpy()}
    files = [source.name]
    if kind == "folder":
        files = [f"{source.name}/part-9.csv", f"{source.name}/part-10.csv"]
    found = replay_functions.cleaned_raw_columns(
        tmp_path, split, {source.name: dict.fromkeys(files, "")}, COLUMNS)
    for name, column in COLUMNS.items():
        expected = cache.cached_column(tmp_path / "cache", name)
        if column["type"] not in cache.CODED_TYPES:
            np.testing.assert_array_equal(found[name].to_numpy(), expected, err_msg=name)
            continue
        np.testing.assert_array_equal(found[name].cat.codes, expected, err_msg=name)
        if column["type"] != "boolean":
            levels = cache.read_levels(tmp_path / "cache", name)
            assert list(found[name].cat.categories) == levels


def test_a_row_the_raw_data_no_longer_holds_is_missing(tmp_path: Path) -> None:
    source = written(tmp_path, "csv")
    split = {"source": np.zeros(2, dtype=int), "row": np.array([0, 5_000])}
    found = replay_functions.cleaned_raw_columns(
        tmp_path, split, {source.name: {source.name: ""}}, COLUMNS)
    assert found["key"].notna().tolist() == [True, False]


def folder_of_orders(study: Path) -> dict[str, dict[str, str]]:
    """Two Raw data files in the folder `orders` of `study`, and their hashes, as a recipe has
    them."""
    (study / "orders").mkdir()
    hashes = {}
    for name in ("orders/1.csv", "orders/2.csv"):
        (study / name).write_bytes(b"km\n1\n")
        hashes[name] = sha256(b"km\n1\n").hexdigest()
    return {"orders": hashes}


def test_a_changed_file_is_named_even_where_another_is_gone(tmp_path: Path) -> None:
    sources = folder_of_orders(tmp_path)
    assert replay_functions.raw_differences_of(tmp_path, sources) == []
    (tmp_path / "orders/1.csv").unlink()
    (tmp_path / "orders/2.csv").write_bytes(b"km\n2\n")
    (sentence,) = replay_functions.raw_differences_of(tmp_path, sources)
    assert "orders/2.csv has changed" in sentence


def test_a_file_added_to_a_folder_since_the_run_is_named(tmp_path: Path) -> None:
    sources = folder_of_orders(tmp_path)
    (tmp_path / "orders/3.csv").write_bytes(b"km\n1\n")
    (sentence,) = replay_functions.raw_differences_of(tmp_path, sources)
    assert "orders/3.csv" in sentence


@pytest.mark.parametrize("lost", ["columns.json", "km.npy", "a row"])
def test_a_clean_dataset_with_a_part_gone_is_one_plain_sentence(tmp_path: Path,
                                                                lost: str) -> None:
    columns = {"km": {"type": "numeric"}}
    folder = tmp_path / "clean-1"
    cache.write_column_cache([pd.DataFrame({"km": ["1", "2"]}, dtype=object)], columns, folder)
    rows = 2
    found = replay_functions.clean_dataset_columns(folder, columns, rows)
    assert found["km"].tolist() == [1, 2]
    if lost == "a row":
        rows = 3
    elif lost == "km.npy":
        for path in folder.glob("*.npy"):
            path.unlink()
    else:
        (folder / lost).unlink()
    with pytest.raises(ValueError, match=r"^The Clean dataset clean-1 isn't as the run"):
        replay_functions.clean_dataset_columns(folder, columns, rows)


def test_a_published_score_with_no_finite_value_stays_out_of_the_recipe() -> None:
    table = pd.DataFrame({"row": ["shallow_tree"], "predictor_set": ["full"], "units": [9],
                          "median_error": [2.5], "r_squared": [-np.inf], "skill": [np.nan]})
    published = steps_explore_run_log.published_scores_of(
        {"validation": table}, {"model": "shallow_tree", "predictor_set": "full"})
    assert published == [{"part": "validation", "measure": "median_error", "value": 2.5}]


def test_the_report_never_says_there_is_no_script_beside_one_there_is() -> None:
    """One Clean dataset's model has a script, and another was prepared before 0.6."""
    html = replay_recipe._replay_html({"cost-shallow_tree-full": None}, {}, ["clean-old-1"],
                                      links())
    assert "The Data packet has one for cost-shallow_tree-full" in html
    assert "There is no Replay script" not in html
    assert "No model fitted on clean-old-1 has a Replay script" in html
