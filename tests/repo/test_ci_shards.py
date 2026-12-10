"""CI's shards (`tools/ci_shards.py`): every test file is measured, and the shards are found the
same way every time, each file whole in one shard, and balanced by the measured times.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import ci_shards

WORKFLOW = ci_shards.ROOT / ".github" / "workflows" / "dev.yml"


def test_every_test_file_has_a_measured_time_and_no_measured_file_is_gone() -> None:
    measured = ci_shards.measured_seconds()
    files = ci_shards.test_files()
    unmeasured = sorted(set(files) - set(measured))
    gone = sorted(set(measured) - set(files))
    assert (unmeasured, gone) == ([], []), (
        "measure the times again: tools/ci_shards.py measure <junit.xml of a --full run>")


def test_each_file_goes_to_exactly_one_shard_and_every_shard_gets_one() -> None:
    files = ci_shards.test_files()
    shards = ci_shards.shards_of(ci_shards.measured_seconds(), files, ci_shards.SHARDS)
    assert sorted(shards) == files
    assert set(shards.values()) == set(range(1, ci_shards.SHARDS + 1))


def test_the_shards_do_not_depend_on_the_order_the_files_come_in() -> None:
    seconds = {"a.py": 5.0, "b.py": 5.0, "c.py": 3.0, "d.py": 1.0}
    files = list(seconds)
    assert (ci_shards.shards_of(seconds, files, 2)
            == ci_shards.shards_of(seconds, list(reversed(files)), 2))


def test_the_slowest_files_go_first_each_to_the_shard_with_least_time() -> None:
    seconds = {"a.py": 10.0, "b.py": 7.0, "c.py": 4.0, "d.py": 3.0}
    assert ci_shards.shards_of(seconds, list(seconds), 2) == {
        "a.py": 1, "b.py": 2, "c.py": 2, "d.py": 1}


def test_a_file_with_no_measured_time_counts_as_the_median_file() -> None:
    seconds = {"a.py": 9.0, "b.py": 1.0, "c.py": 2.0}
    # The new file counts 2 seconds: after a (9) to 1 and c (2) to 2, it goes to 2 (2 < 9).
    assert ci_shards.shards_of(seconds, ["a.py", "b.py", "c.py", "new.py"], 2)["new.py"] == 2


def test_no_shard_runs_longer_than_the_least_one_and_its_slowest_file() -> None:
    seconds = ci_shards.measured_seconds()
    files = ci_shards.test_files()
    shards = ci_shards.shards_of(seconds, files, ci_shards.SHARDS)
    loads = [sum(seconds[name] for name in files if shards[name] == shard)
             for shard in range(1, ci_shards.SHARDS + 1)]
    assert max(loads) <= min(loads) + max(seconds[name] for name in files)


def test_a_junit_file_s_times_are_summed_by_test_file(tmp_path: Path) -> None:
    junit = tmp_path / "junit.xml"
    suite = ET.Element("testsuite")
    for classname, time in (("tests.repo.test_a", "1.5"), ("tests.repo.test_a", "2.0"),
                            ("tests.toolbox.test_b.TestThing", "4.0")):
        ET.SubElement(suite, "testcase", classname=classname, name="t", time=time)
    ET.ElementTree(suite).write(junit)
    assert ci_shards.seconds_in(junit) == {"tests/repo/test_a.py": 3.5,
                                           "tests/toolbox/test_b.py": 4.0}


def test_ci_runs_each_shard_as_a_job_of_its_own() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    (shards,) = re.findall(r"^\s*shard: \[([^\]]*)\]", text, re.MULTILINE)
    assert [int(shard) for shard in shards.split(",")] == list(range(1, ci_shards.SHARDS + 1))
    assert f"--shard ${{{{ matrix.shard }}}}/{ci_shards.SHARDS}" in text
