"""The fits explore keeps on disk: the later steps read back each one whose design is
unchanged, and make again only those missing, changed or unreadable.
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pytest
from explore_walks import fewer_resamples
from scaling import check_peak_flat, check_time_scales, new_folder_in
from test_bayesian_network import drawn_graph
from test_run import edit_run_file, read_content, started_run, summary_lines
from test_steps_explore_features import STAFF_BY_SITE
from explore_searches import searching_run
from test_suite_models import (
    SETS, model_rows, planted_columns, quiet_fit, rows_with_settings,
)

from eda_helper import (bayesian_network, checkpoints, graph, model_cards, run_file,
                        steps_explore, steps_explore_interactions, steps_explore_model_replay,
                        steps_explore_model_rows, steps_explore_models,
                        steps_explore_search_fits, suite_models, workflows)
from eda_helper import run as run_module
from eda_helper.artifacts import artifact_id_of, artifact_of
from eda_helper.cache import read_column_entry
from eda_helper.records import StepInputs
from eda_helper.report_history import saved_results
from eda_helper.run import Run


def saved_model_files(folder: Path) -> dict[Path, tuple[int, bytes]]:
    """The model files, index and Checkpoints, including rewrites of identical bytes."""
    paths = list((folder / "checkpoints").glob("models.*"))
    paths.extend((folder / "models").rglob("*"))
    paths.extend((folder / "checkpoints" / "models").rglob("*"))
    return {path: (path.stat().st_mtime_ns, path.read_bytes()) for path in paths
            if path.is_file()}


def refits_on_resuming(run: Run) -> list[str]:
    """Count the plain, kept interaction and searched fits made during a sitting."""
    fit = suite_models.fit_or_rebuild
    with (patch.object(suite_models, "fit_or_rebuild", wraps=fit) as plain,
          patch.object(steps_explore_interactions, "fit_or_rebuild", wraps=fit) as augmented,
          patch.object(steps_explore_search_fits, "fitted_on_list",
                       wraps=model_cards.fitted_on_list) as searched,
          patch.object(steps_explore_model_replay, "fitted_on_list", searched)):
        run.go()
    made = [f"{call.args[0].name}-{call.args[2]}" for call in plain.call_args_list]
    made.extend(f"{call.args[0].name}-{call.args[2]}" for call in augmented.call_args_list)
    made.extend(f"{call.args[1]}-{call.args[2]}" for call in searched.call_args_list)
    return made


@pytest.mark.parametrize(("missing", "changed"), [
    ("", ""), ("ols-full", "ols-searched 1"), ("ols-with interactions", "ols-full"),
    ("ols-searched 1", "ols-with interactions")])
def test_later_steps_read_kept_fits_and_remake_only_unreadable_ones(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        missing: str, changed: str) -> None:
    run, folder = four_fit_run(tmp_path, monkeypatch)
    models = folder / "models" / "value"
    names = ["baseline-full", "ols-full", "ols-with interactions", "ols-searched 1"]
    files = kept_files_in(folder)
    assert set(files) == set(names)
    assert set(models.glob("*.pkl")) == set(files.values())
    if missing:
        files[missing].unlink()
    if changed:
        # The pickle still loads. Only a check of its recorded hash can detect the change.
        with files[changed].open("ab") as file:
            file.write(b"changed")
    expected = [name for name in names if name in (missing, changed)]
    check_later_steps(run, folder, monkeypatch, capsys, expected, len(names) - len(expected))


def kept_files_in(folder: Path) -> dict[str, Path]:
    """The file of each fit of the Target the run in `folder` saved, by its model and list."""
    cards = [json.loads(path.read_text(encoding="utf-8"))
             for path in (folder / "packet" / "model-card").glob("*.json")]
    return {f"{card['model']}-{card['predictor_set']}":
            folder / "models" / "value" / f"model-{card['number']}.pkl" for card in cards}


def four_fit_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Run, Path]:
    """Stop after the baseline, OLS, its kept interaction and its pinned search fit."""
    run, folder = searching_run(tmp_path, monkeypatch)
    content = read_content(folder)
    content["combinations"] = [STAFF_BY_SITE]
    content["suite"]["pin"] = {"ols": {"interactions": 0}}
    run_file.write_run_file(content, folder / "run.json")
    with fewer_resamples():
        run.go()
    return run, folder


def change_first_value(clean: Path, column: str) -> None:
    """Add 1 to the first value of `column` in the Clean dataset at `clean`."""
    path = clean / f"{read_column_entry(clean, column)['file']}.npy"
    values = np.load(path)
    values[0] += 1
    np.save(path, values)


def test_later_steps_refit_interactions_and_search_when_training_changes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
        ) -> None:
    run, folder = four_fit_run(tmp_path, monkeypatch)
    # Same Run file and Split. One Training value now differs from the saved design.
    change_first_value(tmp_path / "clean-orders-1", "staff")
    expected = ["baseline-full", "ols-full", "ols-with interactions", "ols-searched 1"]
    check_later_steps(run, folder, monkeypatch, capsys, expected, 0)


def test_later_steps_keep_the_interaction_fit_warning(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The generated site frequencies and counts repeat information in these Training rows.
    _, folder = four_fit_run(tmp_path, monkeypatch)
    content = read_content(folder)
    earlier = saved_results(folder, run_module.step_fingerprints_of(tmp_path, content))
    table = artifact_of(earlier["models"], artifact_id_of("table:model-warnings", "value"))
    message, = [text for text in table.data["warning"] if "with interactions" in text]
    inputs = StepInputs(study_folder=tmp_path, run_file=content, earlier=earlier)
    files = run_module._FitFiles(study_folder=tmp_path, run_folder=folder)
    # A direct call with the models step's callbacks must still leave its files alone.
    saved = steps_explore_model_rows.FitCheckpoints(
        run_folder=folder, save=files.save, load=files.load)
    kept_files_in(folder)["baseline-full"].unlink()
    before = saved_model_files(folder)
    profile = steps_explore._profile_of(earlier, "value")
    _, fits = steps_explore_model_replay._rows_and_fits_again_of(inputs, profile, saved)
    assert fits.warnings.count(message) == 1
    assert saved_model_files(folder) == before


def test_a_repeated_models_step_reads_the_kept_interaction_fit_back(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, folder = four_fit_run(tmp_path, monkeypatch)
    before = saved_model_files(folder)
    content = read_content(folder)
    earlier = saved_results(folder, run_module.step_fingerprints_of(tmp_path, content))
    table_id = artifact_id_of("table:model-warnings", "value")
    warned = artifact_of(earlier["models"], table_id).data
    inputs = StepInputs(study_folder=tmp_path, run_file=content, earlier=earlier)
    files = run_module._FitFiles(study_folder=tmp_path, run_folder=folder)
    saved = steps_explore_model_rows.FitCheckpoints(
        run_folder=folder, save=files.save, load=files.load)
    with (fewer_resamples(),
          patch.object(steps_explore_interactions, "fit_with_warnings",
                       wraps=suite_models.fit_with_warnings) as fitted):
        [(_, result)] = steps_explore_models._model_results_of(inputs, saved)
    assert fitted.call_count == 0
    # Its warnings come back with it, and its own file is the one kept.
    assert any("with interactions" in text for text in warned["warning"])
    assert list(artifact_of(result, table_id).data["warning"]) == list(warned["warning"])
    interaction = kept_files_in(folder)["ols-with interactions"]
    assert saved_model_files(folder)[interaction] == before[interaction]


@pytest.mark.parametrize("null_interaction_hash", [False, True])
def test_later_steps_quietly_refit_damaged_checkpoints_without_replacing_them(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        recwarn: pytest.WarningsRecorder, null_interaction_hash: bool) -> None:
    run, folder = four_fit_run(tmp_path, monkeypatch)
    held = []
    for path in (folder / "checkpoints" / "models").rglob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "sha256" in data["result"]:
            held.append((path, data))
    assert len(held) == 4
    if null_interaction_hash:
        hashes = run_module.read_model_hashes(folder)
        file = kept_files_in(folder)["ols-with interactions"]
        interaction = hashes[f"value/{file.name}"]
        path, data = next(item for item in held if item[1]["result"]["sha256"] == interaction)
        data["result"]["sha256"] = None
        damaged = [(path, data)]
        expected = ["ols-with interactions"]
    else:
        held[0][1]["result"].pop("sha256")
        held[1][1]["result"].pop("warnings")
        held[2][1]["result"]["warnings"] = "invalid"
        held[3][0].write_text("{", encoding="utf-8", newline="\n")
        damaged = held[:3]
        expected = ["baseline-full", "ols-full", "ols-with interactions", "ols-searched 1"]
    for path, data in damaged:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8",
                        newline="\n")
    recwarn.clear()
    check_later_steps(run, folder, monkeypatch, capsys, expected, len(held) - len(expected))
    assert not [warning for warning in recwarn if "Checkpoint" in str(warning.message)]


@pytest.mark.parametrize("changed_parent", [False, True])
def test_later_steps_reuse_the_graph_target_until_its_parent_changes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        changed_parent: bool) -> None:
    run, folder = searching_run(tmp_path, monkeypatch)
    graph.write_causal_graph(drawn_graph({"Cost": ["amount"], "Sales": ["value"]},
                                         [("Cost", "Sales")]), tmp_path)
    edit_run_file(folder, lambda content: content["suite"].update(
        only=["ols", "bayesian_network"], search="off"))
    with fewer_resamples():
        run.go()
    assert kept_files_in(folder)["bayesian_network-full"].is_file()
    if changed_parent:
        # Only the graph uses this column.
        change_first_value(tmp_path / "clean-orders-1", "amount")
    with patch.object(bayesian_network, "fit_network",
                      wraps=bayesian_network.fit_network) as fit:
        check_later_steps(run, folder, monkeypatch, capsys, [], 2 if changed_parent else 3)
    assert fit.call_count == (2 if changed_parent else 0)


def check_later_steps(run: Run, folder: Path, monkeypatch: pytest.MonkeyPatch,
                      capsys: pytest.CaptureFixture[str], expected: list[str], read: int
                      ) -> None:
    """Resume one step per sitting, so each fit can be attributed to its step."""
    before = saved_model_files(folder)
    workflow = workflows.WORKFLOWS["explore"]
    made = {}
    capsys.readouterr()
    for step in workflows.EXPLORE.steps[-2:]:
        workflow = dataclasses.replace(workflow, steps=(*workflow.steps, step))
        monkeypatch.setitem(workflows.WORKFLOWS, "explore", workflow)
        with fewer_resamples():
            made[step.function.__name__] = refits_on_resuming(run)
        assert saved_model_files(folder) == before
    assert made == {"segments_and_leads": expected, "confirmation": expected}
    printed = capsys.readouterr().out
    for name in made:
        piece, = [line["piece"] for line in summary_lines(folder)
                  if line["step"] == name and "every model fitted again" in line["piece"]]
        assert piece in printed and "read back" in piece
        assert re.search(rf"\b{read}\b", piece.removesuffix(" 1/1")), piece


def fit_writer_and_reader(folder: Path) -> tuple[steps_explore_model_rows.TargetFits,
                                                steps_explore_model_rows.TargetFits]:
    _, run_folder = started_run(folder)
    files = run_module._FitFiles(study_folder=run_folder.parent, run_folder=run_folder)
    saved = steps_explore_model_rows.FitCheckpoints(
        run_folder=run_folder, save=files.save, load=files.load)
    writer = steps_explore_model_rows.TargetFits(saved)
    reader = steps_explore_model_rows.TargetFits(dataclasses.replace(saved, save=None))
    return writer, reader


def test_later_steps_keep_the_warning_of_a_failed_plain_fit(tmp_path: Path) -> None:
    rows = model_rows("numeric")
    model = suite_models.model_row("ols")
    writer, reader = fit_writer_and_reader(tmp_path)
    failed = (None, ["This model could not be fitted."])
    writer.write(model, rows, "full", failed)
    assert reader.read(model, rows, "full") == failed
    assert reader.count == 0


@pytest.mark.parametrize(("kind", "columns"), [("boolean", 120), ("boolean", 100),
                                               ("numeric", 120)])
def test_kernel_fit_checkpoints_reject_only_a_fit_over_the_new_cap(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, columns: int) -> None:
    model = suite_models.model_row("approximate_kernel_svm")
    rows = rows_with_settings(kind, {model.name: {"rows": 600, "components": columns}})
    writer, reader = fit_writer_and_reader(tmp_path)

    def unrestricted(sample_rows: int) -> int:
        return 1_000

    with monkeypatch.context() as earlier:
        earlier.setattr(suite_models, "kernel_column_cap", unrestricted)
        fit = quiet_fit(model.name, rows)
        # An older fit kept the solver counts only on the calibrated estimators.
        vars(fit.estimator).pop("fold_iterations", None)
        writer.write(model, rows, "full", (fit, []))
    saved = reader.read(model, rows, "full")
    if kind == "boolean" and columns > 100:
        assert saved is None
        writer.write(model, rows, "full", (quiet_fit(model.name, rows), []))
        saved = reader.read(model, rows, "full")
        assert saved[0].estimator.kernel_columns == 100
    card = model_cards.model_card_of(saved[0], rows)
    if kind == "boolean":
        assert len(card.data["fold_iterations"]) == 3
    else:
        assert saved[0].estimator.fold_iterations == ()
        assert "fold_iterations" not in card.data


@pytest.mark.parametrize(("name", "kind", "limit_name"), [
    ("approximate_kernel_svm", "boolean", "LIBLINEAR_ITERATIONS"),
    ("quantile_median", "numeric", "QUANTILE_ITERATIONS")])
def test_a_fit_read_back_still_says_it_stopped_at_its_limit_on_its_card(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, kind: str,
        limit_name: str) -> None:
    model = suite_models.model_row(name)
    rows = model_rows(kind)
    writer, reader = fit_writer_and_reader(tmp_path)
    monkeypatch.setattr(suite_models, limit_name, 2)
    made = suite_models.fit_with_warnings(model, rows, "full")
    writer.write(model, rows, "full", made)
    fit, warned = reader.read(model, rows, "full")

    assert reader.count == 1
    assert warned == made[1]
    stops = model_cards.model_card_of(fit, rows).data["convergence"]
    assert {(each["stop"], each["limit"]) for each in stops} == {("limit", 2)}
    assert stops == model_cards.model_card_of(made[0], rows).data["convergence"]


def test_later_steps_share_the_training_and_quantile_samples_but_keep_knns_own(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Exercise a separate quantile sample without needing more than 50,000 Training rows.
    monkeypatch.setattr(suite_models, "QUANTILE_SAMPLE_ROWS", 400)
    rows = rows_with_settings("numeric", {"knn": {"rows": 500}})
    writer, reader = fit_writer_and_reader(tmp_path)
    samples = {}
    for name in ("shallow_tree", "quantile_median", "knn"):
        model = suite_models.model_row(name)
        fit = model.fit(rows, "full")
        writer.write(model, rows, "full", (fit, []))
        recovered, _ = reader.read(model, rows, "full")
        np.testing.assert_array_equal(recovered.sample.rows, fit.sample.rows)
        samples[name] = recovered.sample
    assert reader.count == 3
    assert samples["shallow_tree"] is rows.sample
    assert samples["quantile_median"] is rows.quantile_sample
    assert samples["knn"].size == 500


def test_later_steps_keep_a_samples_own_seed_and_order_even_at_the_same_size(
        tmp_path: Path) -> None:
    rows = model_rows("numeric")
    model = suite_models.model_row("shallow_tree")
    writer, reader = fit_writer_and_reader(tmp_path)
    sample = rows.sample
    for own in (dataclasses.replace(sample, seed=sample.seed + 1),
                dataclasses.replace(sample, rows=sample.rows[::-1])):
        fit = model.fit(dataclasses.replace(rows, sample=own), "full")
        writer.write(model, rows, "full", (fit, []))
        recovered, _ = reader.read(model, rows, "full")
        assert recovered.sample.seed == own.seed
        np.testing.assert_array_equal(recovered.sample.rows, own.rows)


def saved_fits_on_lists(
        folder: Path, model: str, count: int, size: int
        ) -> tuple[suite_models.ModelRows, steps_explore_model_rows.FitCheckpoints]:
    """Fit `model` on each of `count` named lists of the same three Predictors."""
    writer, reader = fit_writer_and_reader(folder)
    sets = {f"list {n}": SETS["full"] for n in range(count)}
    rows = suite_models.model_rows_of(planted_columns("numeric", size), "target", "numeric",
                                       sets, unit_key="unit", seed=7, level=0.95)
    kept = suite_models.KeptFits(read=writer.read, write=writer.write)
    fitted = suite_models.fitted_models_of(rows, kept={model}, kept_fits=kept)
    assert len(fitted.fits) == count
    return rows, reader.saved


def test_a_model_line_times_its_verified_read(tmp_path: Path) -> None:
    rows, saved = saved_fits_on_lists(tmp_path, "ols", 1, 2_000)
    reader = steps_explore_model_rows.TargetFits(saved)

    def timed_read(row: suite_models.ModelRow, data: suite_models.ModelRows, name: str
                   ) -> tuple[suite_models.FittedModel | None, list[str]] | None:
        clock.perf_counter.return_value += 7
        return reader.read(row, data, name)

    kept = suite_models.KeptFits(read=timed_read, write=reader.write)
    line = Mock()
    with patch.object(checkpoints, "time") as clock, checkpoints.lines_inside(line):
        clock.perf_counter.return_value = 0
        suite_models.fitted_models_of(rows, kept={"ols"}, kept_fits=kept)
    assert reader.count == 1
    assert line.call_count == 1
    assert "read back" in line.call_args.args[0]
    assert line.call_args.args[2] == 7


def read_fits_job(folder: Path, model: str, count: int, size: int) -> Callable[[], None]:
    """Prepare the rows and files before measuring reads of all the fits together."""
    rows, saved = saved_fits_on_lists(folder, model, count, size)

    def read() -> None:
        reader = steps_explore_model_rows.TargetFits(saved)
        kept = suite_models.KeptFits(read=reader.read, write=reader.write)
        fitted = suite_models.fitted_models_of(rows, kept={model}, kept_fits=kept)
        assert len(fitted.fits) == reader.count == count

    return read


@pytest.mark.scaling
def test_later_steps_read_twice_the_fits_in_at_most_two_and_a_half_times_the_time(
        tmp_path: Path) -> None:
    def job_at(count: int) -> Callable[[], None]:
        return read_fits_job(tmp_path / f"{count}-models", "ols", count, 2_000)

    check_time_scales(job_at, (8, 16))


@pytest.mark.scaling
def test_later_steps_keep_peak_memory_flat_as_sampled_fits_double(tmp_path: Path) -> None:
    def job_at(count: int) -> Callable[[], None]:
        return read_fits_job(new_folder_in(tmp_path) / f"{count}-models", "shallow_tree", count,
                             20_000)

    check_peak_flat(job_at, (8, 16))


@pytest.mark.scaling
def test_later_steps_read_sampled_fits_in_linear_time_as_rows_double(tmp_path: Path) -> None:
    def job_at(size: int) -> Callable[[], None]:
        return read_fits_job(tmp_path / f"{size}-rows", "shallow_tree", 8, size)

    check_time_scales(job_at, (10_000, 20_000))
