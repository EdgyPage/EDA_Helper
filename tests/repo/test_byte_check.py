"""The byte check: two builds' Report folders and Data packets, compared once per-run noise
is out.

Each folder compared holds one folder per Workflow, as the tool lays its builds out; these tests
write small fixtures in that layout rather than build runs.
"""

import json
from pathlib import Path

import pytest

from eda_helper import report_publish
from tools import byte_check

HASH_A = "a" * 64
HASH_B = "0123456789abcdef" * 4


def _write(root: Path, files: dict[str, str | bytes]) -> Path:
    for name, content in files.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            file.write_bytes(content)
        else:
            file.write_text(content, encoding="utf-8")
    return root


def _summary_line(*, start: str, end: str, seconds: float, memory: float) -> str:
    return json.dumps({"step": "models", "piece": "all", "sitting": 1, "start": start,
                       "end": end, "seconds": seconds, "memory_peak_mib": memory,
                       "rows": 400, "columns": 9, "big_o": "O(n·p²), n = 400, p = 9",
                       "operations": 32400.0})


def _pair(tmp_path: Path, before: dict[str, str | bytes], after: dict[str, str | bytes]
          ) -> byte_check.Comparison:
    return byte_check.compare(_write(tmp_path / "before", before),
                              _write(tmp_path / "after", after))


def test_every_kind_of_noise_is_named_once_with_its_reason():
    names = [noise.name for noise in byte_check.NOISE]
    assert len(names) == len(set(names))
    assert all(noise.reason.strip() for noise in byte_check.NOISE)
    words = " ".join(f"{noise.name} {noise.reason}" for noise in byte_check.NOISE).lower()
    for kind in ("folder", "time", "seconds", "memory", "hash", "fingerprint"):
        assert kind in words, kind


def test_the_same_files_pass(tmp_path):
    files = {"explore/run-explore-1/report-abcd1234/index.html": "<p>R² 0.412</p>\n",
             "explore/run-explore-1/packet/coefficients.csv": "term,estimate\nitems,1.25\n",
             "explore/run-explore-1/packet/model.parquet": b"\x00PAR1\x01\x02"}
    comparison = _pair(tmp_path, files, files)
    assert comparison.passed
    assert comparison.differences == []
    assert byte_check.result_text(comparison).lower().startswith("pass")


def test_the_report_folders_random_name_is_noise(tmp_path):
    page = '<a href="../report-abcd1234/library.html">Library</a>\n'
    comparison = _pair(
        tmp_path, {"describe/run-describe-1/report-abcd1234/index.html": page},
        {"describe/run-describe-1/report-k9x2m7q1/index.html":
         page.replace("report-abcd1234", "report-k9x2m7q1")})
    assert comparison.passed, byte_check.result_text(comparison)


def test_times_seconds_and_memory_are_noise(tmp_path):
    name = "compare/run-compare-1/packet/run_summary.jsonl"
    before = _summary_line(start="2026-12-05T14:03:22Z", end="2026-12-05T14:03:25Z",
                           seconds=3.104, memory=101.5)
    after = _summary_line(start="2026-12-19T09:41:07Z", end="2026-12-19T09:41:11Z",
                          seconds=4.87, memory=97.2)
    comparison = _pair(tmp_path, {name: before + "\n"}, {name: after + "\n"})
    assert comparison.passed, byte_check.result_text(comparison)


def test_the_seconds_earlier_sittings_spent_are_noise(tmp_path):
    name = "compare/run-compare-1/report-abcd1234/library.html"
    sentence = ("<p>The steps took {0} seconds in all. Earlier sittings also spent {1} "
                "seconds, not in that total, on pieces a later sitting ran again.</p>\n")
    comparison = _pair(tmp_path, {name: sentence.format("3.1", "0.9")},
                       {name: sentence.format("4.2", "0.8")})
    assert comparison.passed, byte_check.result_text(comparison)
    one = sentence.replace("{0} seconds", "{0} second")
    comparison = _pair(tmp_path, {name: one.format("1", "0.9")},
                       {name: sentence.format("2", "0.8")})
    assert comparison.passed, byte_check.result_text(comparison)


def test_the_dashboard_s_seconds_per_operation_is_noise(tmp_path):
    name = "compare/run-compare-1/dashboard-run-compare-1.html"
    line = '<script>const plan = {{"seconds_per_operation": {0}, "rows": 5010}};</script>\n'
    comparison = _pair(tmp_path, {name: line.format("8.764358650679093e-10")},
                       {name: line.format("8.744434326386293e-10")})
    assert comparison.passed, byte_check.result_text(comparison)


def test_the_time_the_estimate_s_counted_steps_took_is_noise():
    line = "under a minute for the steps it could count, which took 0.1 seconds. n = 20"
    assert byte_check.without_noise(line) == byte_check.without_noise(
        line.replace("0.1 seconds", "2 minutes"))


def test_the_overview_s_html_total_is_noise():
    line = '<p class="notice">HTML pages total 0.4597 MiB. Check the file size limit.</p>'
    assert byte_check.without_noise(line) == byte_check.without_noise(
        line.replace("0.4597", "0.4596"))
    assert "HTML pages total <bytes> MiB" in byte_check.without_noise(line)


def _overview(total: str, spaces: int) -> str:
    padding = " " * spaces
    return (f'<h1>Forecast</h1><p class="notice">HTML pages total {total} MiB. '
            'Check the file size limit before sharing the Report.</p>'
            f'{padding}<p>Rows 400</p>')


def test_the_overview_s_html_total_and_padding_share_32_characters(tmp_path: Path) -> None:
    name = "forecast/run-forecast-1/overview.html"
    before = _overview("0.125", 27)
    after = _overview("0.1251", 26)
    # Check both examples against the publisher with different sizes of the other page.
    for size, expected in ((130_900, before), (131_000, after)):
        (tmp_path / "other.html").write_bytes(b"x" * size)
        html = "<h1>Forecast</h1><p>Rows 400</p>"
        assert report_publish.finish_overview(tmp_path, html, warning_page_mib=1) == expected
    comparison = _pair(tmp_path, {name: before}, {name: after})
    assert comparison.passed, byte_check.result_text(comparison)


@pytest.mark.parametrize(("original", "changed"), [
    ("0.125", "0.1251"),  # One more digit without giving up a space.
    ("</p> ", "</p>  "),
    ("</p> ", "</p>\n"),
    ("notice", "warning"),
    ("sharing", "sending"),
    ("Check the", "Check  the"),
    ("400", "401"),
])
def test_changes_beside_the_overview_s_html_total_are_reported(
    tmp_path: Path, original: str, changed: str,
) -> None:
    name = "forecast/run-forecast-1/overview.html"
    before = _overview("0.125", 27)
    after = before.replace(original, changed)
    comparison = _pair(tmp_path, {name: before}, {name: after})
    assert [difference.path for difference in comparison.differences] == [name]


def test_only_the_complete_overview_notice_explains_the_padding() -> None:
    before = _overview("0.125", 27).replace(" before sharing the Report", "")
    after = _overview("0.1251", 26).replace(" before sharing the Report", "")
    assert byte_check.without_noise(before) != byte_check.without_noise(after)


def test_a_run_s_own_record_of_its_time_is_left_out(tmp_path):
    before = {"compare/run-compare-1/report-abcd1234/how_this_run_ran.html": "<p>3.1 s</p>\n",
              "compare/run-compare-1/packet/graph/run-step-times.csv": "step,seconds\na,3.1\n"}
    after = {"compare/run-compare-1/report-abcd1234/how_this_run_ran.html": "<p>4.2 s</p>\n",
             "compare/run-compare-1/packet/graph/run-step-times.csv": "step,seconds\na,4.2\n"}
    comparison = _pair(tmp_path, before, after)
    assert comparison.passed, byte_check.result_text(comparison)


def test_hashes_and_fingerprints_are_noise(tmp_path):
    name = "forecast/run-forecast-1/report-abcd1234/publication.json"

    def held(digest: str) -> str:
        return json.dumps({"fingerprint": digest, "hashes": {"index.html": digest}}) + "\n"

    comparison = _pair(tmp_path, {name: held(HASH_A)}, {name: held(HASH_B)})
    assert comparison.passed, byte_check.result_text(comparison)


def test_a_changed_number_is_reported_with_its_first_differing_line(tmp_path):
    name = "explore/run-explore-1/packet/coefficients.csv"
    comparison = _pair(tmp_path, {name: "term,estimate\nitems,1.25\nsite,0.5\n"},
                       {name: "term,estimate\nitems,1.26\nsite,0.6\n"})
    assert not comparison.passed
    [difference] = comparison.differences
    assert difference.workflow == "explore"
    assert difference.path == name
    assert difference.line == 2
    assert difference.before == "items,1.25"
    assert difference.after == "items,1.26"
    text = byte_check.result_text(comparison)
    assert name in text and "items,1.25" in text and "items,1.26" in text
    assert not text.lower().startswith("pass")


def test_a_number_beside_noise_is_still_compared(tmp_path):
    name = "compare/run-compare-1/packet/run_summary.jsonl"
    line = _summary_line(start="2026-12-05T14:03:22Z", end="2026-12-05T14:03:25Z",
                         seconds=3.1, memory=101.5)
    comparison = _pair(tmp_path, {name: line + "\n"},
                       {name: line.replace('"rows": 400', '"rows": 401') + "\n"})
    assert [difference.path for difference in comparison.differences] == [name]


def test_rounding_is_not_noise(tmp_path):
    name = "experiment/run-experiment-1/report-abcd1234/effects.html"
    comparison = _pair(tmp_path, {name: "<td>0.30000000000000004</td>\n"},
                       {name: "<td>0.3</td>\n"})
    assert not comparison.passed


def test_a_file_on_one_side_only_is_a_difference(tmp_path):
    common = {"survival/run-survival-1/report-abcd1234/index.html": "<p>same</p>\n"}
    extra = "survival/run-survival-1/packet/curve.csv"
    comparison = _pair(tmp_path, common, {**common, extra: "time,survival\n1,0.9\n"})
    assert [difference.path for difference in comparison.differences] == [extra]
    assert extra in byte_check.result_text(comparison)


def test_a_changed_binary_file_is_reported(tmp_path):
    name = "segment/run-segment-1/packet/segments.parquet"
    comparison = _pair(tmp_path, {name: b"PAR1\x00\x01\x02PAR1"},
                       {name: b"PAR1\x00\x01\x03PAR1"})
    assert [difference.path for difference in comparison.differences] == [name]


def test_the_report_lists_differences_sorted_by_workflow(tmp_path):
    before = {"survival/run-survival-1/packet/a.csv": "x\n1\n",
              "compare/run-compare-1/packet/b.csv": "x\n1\n",
              "explore/run-explore-1/packet/c.csv": "x\n1\n"}
    after = dict.fromkeys(before, "x\n2\n")
    comparison = _pair(tmp_path, before, after)
    assert [difference.workflow for difference in comparison.differences] == [
        "compare", "explore", "survival"]
    text = byte_check.result_text(comparison)
    places = [text.index(name) for name in ("compare/run-compare-1/packet/b.csv",
                                            "explore/run-explore-1/packet/c.csv",
                                            "survival/run-survival-1/packet/a.csv")]
    assert places == sorted(places)
