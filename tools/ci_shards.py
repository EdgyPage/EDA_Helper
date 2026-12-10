"""CI's shards: each test file goes whole to one of SHARDS jobs, balanced by its measured time.

A file goes whole to one shard, as `--dist loadscope` sends it whole to one worker, so a run
its tests share is built once. The shards are found the same way every time: the files, slowest
first (by name where two take as long), each to the shard with the least time so far (the
lowest number where two tie). A file with no measured time counts as the median measured file.

`tests/file_seconds.json` holds each test file's measured seconds, read from a JUnit XML file
of a `--full` run, the slow tests too:

    .venv/Scripts/python tools/ci_shards.py measure <junit.xml>...   # rewrite the times
    .venv/Scripts/python tools/ci_shards.py plan                      # each shard's files

`tests/repo/test_ci_shards.py` fails while a test file has no measured time or a measured file
is gone, so the times are measured again when the files change. `tests/conftest.py`'s
`--shard I/K` keeps the tests of shard I of K; `.github/workflows/dev.yml` runs each shard as a
job of its own.
"""

from __future__ import annotations

import json
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECONDS_FILE = ROOT / "tests" / "file_seconds.json"
# How many jobs each Python and library version's tests are split across (0.4 ticket 37, Q36).
SHARDS = 4


def measured_seconds() -> dict[str, float]:
    """Each test file's measured seconds, by its path from the repo's top, as `tests/...`."""
    return json.loads(SECONDS_FILE.read_text(encoding="utf-8"))


def test_files() -> list[str]:
    """Every test file in the repo, by its path from the repo's top."""
    return sorted(path.relative_to(ROOT).as_posix()
                  for path in (ROOT / "tests").rglob("test_*.py"))


def shards_of(seconds: dict[str, float], files: list[str], count: int) -> dict[str, int]:
    """Each of `files` with its shard, 1 to `count`: the slowest file first, each to the shard
    with the least time so far, a file `seconds` doesn't hold counted as its median."""
    known = [seconds[name] for name in files if name in seconds]
    unmeasured = statistics.median(known) if known else 1.0
    weights = {name: seconds.get(name, unmeasured) for name in files}
    loads = [0.0] * count
    shards = {}
    for name in sorted(files, key=lambda name: (-weights[name], name)):
        least = min(range(count), key=lambda shard: (loads[shard], shard))
        shards[name] = least + 1
        loads[least] += weights[name]
    return shards


def seconds_in(junit: Path) -> dict[str, float]:
    """Each test file's seconds in a JUnit XML file pytest wrote: the summed time of its
    tests, set-up and tear-down included."""
    seconds: dict[str, float] = defaultdict(float)
    for case in ET.parse(junit).iter("testcase"):
        parts = case.get("classname", "").split(".")
        modules = [part for part in parts if not part[:1].isupper()]
        seconds["/".join(modules) + ".py"] += float(case.get("time", 0))
    return dict(seconds)


def write_measured(junits: list[Path]) -> None:
    """Rewrite SECONDS_FILE from `junits`, a later file's time for a test file replacing an
    earlier one's: every test file the repo holds, one no run reached keeping its time from
    before (the memory test where peak memory can't be read), or 0 if it had none."""
    seconds = measured_seconds() if SECONDS_FILE.exists() else {}
    for junit in junits:
        seconds.update(seconds_in(junit))
    every = {name: round(seconds.get(name, 0.0), 1) for name in test_files()}
    SECONDS_FILE.write_text(json.dumps(every, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")


def plan_lines() -> list[str]:
    """Each shard's measured time and files, as the `plan` command prints them."""
    seconds = measured_seconds()
    shards = shards_of(seconds, test_files(), SHARDS)
    lines = []
    for shard in range(1, SHARDS + 1):
        names = [name for name, at in shards.items() if at == shard]
        total = sum(seconds.get(name, 0.0) for name in names)
        lines.append(f"shard {shard}: {total / 60:.1f} min, {len(names)} files")
        lines += [f"  {seconds.get(name, 0.0):8.1f} s  {name}" for name in names]
    return lines


def main(arguments: list[str]) -> int:
    """`measure <junit.xml>...` or `plan`."""
    if arguments[:1] == ["measure"] and len(arguments) >= 2:
        write_measured([Path(argument) for argument in arguments[1:]])
        return 0
    if arguments == ["plan"]:
        print("\n".join(plan_lines()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
