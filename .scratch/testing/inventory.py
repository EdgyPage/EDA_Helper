"""The test inventory (testing map, ticket 04): what each test file costs and holds, and the
tests that may check the same thing. Deterministic: the same tree and the same
`tests/file_seconds.json` give the same bytes.

    .venv/Scripts/python .scratch/testing/inventory.py

writes `.scratch/testing/inventory.md`. It runs no test: it collects them (`pytest
--collect-only --full`), reads CI's measured seconds and the walks each file reads from
`tools/run_tests.py`, and parses every test file with `ast`.

For each file: its own seconds and the walk it waits on, the walks it reads, its collected test
count (parametrized cases counted), the Toolbox modules it imports, and the first sentence of
its docstring, the promise it states. Then three lists of candidates, never removals:

- **Same body**: tests whose bodies are identical once the name and docstring are left out,
  by `tests/repo/test_no_copied_tests.py`'s `same_body_groups`, the check that fails the suite
  on a group T08 didn't allow.
- **Same calls**: tests that call the same Toolbox functions with the same argument expressions,
  and assert the same things.
- **Same claim**: tests that assert exactly the same statements, in files reading the same walk.
"""

from __future__ import annotations

import ast
import dataclasses
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests" / "repo")]
import run_tests  # noqa: E402
import test_registry  # noqa: E402
from eda_helper import workflows  # noqa: E402
from test_no_copied_tests import collected_tests, same_body_groups  # noqa: E402

OUT = Path(__file__).resolve().parent / "inventory.md"


def collected_counts() -> dict[str, int]:
    """Each test file's collected test count, parametrized cases included."""
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "--full", "-n", "0",
         "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True, check=False)
    counts: dict[str, int] = defaultdict(int)
    for line in done.stdout.splitlines():
        found = re.fullmatch(r"(tests/\S+\.py): (\d+)", line.strip().replace("\\", "/"))
        if found:
            counts[found[1]] += int(found[2])
    return dict(counts)


def _toolbox_aliases(tree: ast.Module) -> dict[str, str]:
    """Local name -> the Toolbox name it is bound to (`eda_helper` or `eda_helper.<mod>`)."""
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                if name.name.split(".")[0] == "eda_helper":
                    aliases[name.asname or name.name.split(".")[0]] = name.name
        elif isinstance(node, ast.ImportFrom) and node.module and \
                node.module.split(".")[0] == "eda_helper":
            for name in node.names:
                aliases[name.asname or name.name] = f"{node.module}.{name.name}"
    return aliases


def _modules_of(aliases: dict[str, str]) -> list[str]:
    modules = set()
    for target in aliases.values():
        parts = target.split(".")
        if len(parts) >= 2 and (ROOT / "eda_helper" / f"{parts[1]}.py").exists():
            modules.add(parts[1])
        elif target == "eda_helper":
            modules.add("eda_helper")
    return sorted(modules)


def _dotted(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        inner = _dotted(node.value)
        return f"{inner}.{node.attr}" if inner else None
    return None


def _promise(tree: ast.Module) -> str:
    """The docstring's first paragraph, cut at a word near 200 characters."""
    first = " ".join((ast.get_docstring(tree) or "").split("\n\n", 1)[0].split())
    if len(first) > 200:
        first = first[:200].rsplit(" ", 1)[0] + " ..."
    return first.replace("|", "/")


def _dump(nodes: list[ast.AST]) -> str:
    return "\n".join(ast.dump(n, annotate_fields=False) for n in nodes)


def _calls(test: ast.FunctionDef, aliases: dict[str, str]) -> tuple[str, ...]:
    calls = set()
    for node in ast.walk(test):
        if isinstance(node, ast.Call):
            name = _dotted(node.func)
            if name and name.split(".")[0] in aliases:
                resolved = aliases[name.split(".")[0]] + name[len(name.split(".")[0]):]
                calls.add(resolved + "(" + _dump([*node.args, *node.keywords]) + ")")
    return tuple(sorted(calls))


def _asserts(test: ast.FunctionDef) -> tuple[str, ...]:
    return tuple(sorted(ast.dump(n, annotate_fields=False)
                        for n in ast.walk(test) if isinstance(n, ast.Assert)))


def _groups(keyed: dict[object, list[str]]) -> list[list[str]]:
    return sorted(sorted(ids) for ids in keyed.values() if len(set(ids)) > 1)


@dataclasses.dataclass
class Scan:
    """Every file's row, the groups of tests with the same body, and the tests keyed by calls
    and by claim."""
    rows: list[tuple] = dataclasses.field(default_factory=list)
    same_body: list[list[str]] = dataclasses.field(default_factory=list)
    by_calls: dict = dataclasses.field(default_factory=lambda: defaultdict(list))
    by_claim: dict = dataclasses.field(default_factory=lambda: defaultdict(list))

    def add_tests(self, name: str, tree: ast.Module, aliases: dict[str, str],
                  walks: frozenset[str]) -> None:
        short = name.rsplit("/", 1)[-1]
        for test in collected_tests(tree):
            label = f"{short}::{test.name}"
            calls, asserts = _calls(test, aliases), _asserts(test)
            if calls and asserts:
                self.by_calls[(calls, asserts)].append(label)
            for walk in walks if asserts else ():
                self.by_claim[(walk, asserts)].append(label)


def scan() -> Scan:
    files = run_tests.test_files()
    times = run_tests.read_measured()
    walks = run_tests.walks_read(files)
    counts = collected_counts()
    found = Scan(same_body=same_body_groups(ROOT / name for name in files))
    for name in files:
        tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
        aliases = _toolbox_aliases(tree)
        found.rows.append((name, times.own.get(name), times.walk.get(name),
                           sorted(walks.get(name, ())), counts.get(name, 0),
                           _modules_of(aliases), _promise(tree)))
        found.add_tests(name, tree, aliases, walks.get(name, frozenset()))
    found.rows.sort(key=lambda r: (-((r[1] or 0) + (r[2] or 0)), r[0]))
    return found


def _file_lines(rows: list[tuple]) -> list[str]:
    own = sum(r[1] or 0 for r in rows)
    lines = [
        "# The test inventory",
        "",
        "Written by `.scratch/testing/inventory.py` (testing map, ticket 04); do not edit by "
        "hand.",
        f"{len(rows)} test files, {sum(r[4] for r in rows)} collected tests (`--full`), "
        f"{own:,.0f} s of their own tests on CI's slowest job plus the walks they wait on. "
        "Sorted by own seconds plus walk wait. Seconds are `tests/file_seconds.json`'s; a dash "
        "is a file no log measured.",
        "",
        "| File | Own s | Walk wait s | Walks read | Tests | Toolbox modules | Promise |",
        "|---|---:|---:|---|---:|---|---|",
    ]
    for name, own_s, walk_s, read, count, modules, promise in rows:
        lines.append(
            f"| {name.removeprefix('tests/')} | {'-' if own_s is None else f'{own_s:,.1f}'} | "
            f"{'' if walk_s is None else f'{walk_s:,.1f}'} | {', '.join(read)} | {count} | "
            f"{', '.join(modules)} | {promise} |")
    return lines


def _walk_lines(rows: list[tuple]) -> list[str]:
    readers: dict[str, list[tuple[str, int, float]]] = defaultdict(list)
    for name, _, walk_s, read, count, _, _ in rows:
        for walk in read:
            readers[walk].append((name.rsplit("/", 1)[-1], count, walk_s or 0.0))
    walks = test_registry.WALKS
    kinds = defaultdict(list)
    for name, walk in walks.items():
        kinds[(walk.size, walk.kind)].append(walk.workflow if walk.kind == "walk" else name)
    reasoned = sum(1 for walk in walks.values() if walk.kind != "walk" and walk.reason.strip())
    lines = [
        "", "## Walks", "",
        f"The registry's {len(walks)} walks (`tools/test_registry.py`'s `WALKS`), by Workflow, "
        "size and kind, with the files that read each and their tests: "
        f"{len(kinds[('full', 'walk')])} full walks ({', '.join(kinds[('full', 'walk')])}), "
        f"{len(kinds[('small', 'walk')])} small walks ({', '.join(kinds[('small', 'walk')])}), "
        f"{len(kinds[('small', 'variant')])} variants and {len(kinds[('small', 'planted')])} "
        f"planted Studies, {reasoned} of them with a reason; "
        f"`walk_rule_breaks` finds {len(test_registry.walk_rule_breaks(walks))} breaks. "
        "The longest wait is the most any reader waited, which includes the walks this one is "
        "built on.", "",
        "| Walk | Workflow | Size | Kind | Longest wait s | Files | Tests | Read by | Reason |",
        "|---|---|---|---|---:|---:|---:|---|---|"]
    order = {workflow: i for i, workflow in enumerate(workflows.WORKFLOWS)}
    for name, walk in sorted(walks.items(), key=lambda kv: (
            order[kv[1].workflow], kv[1].size != "full", test_registry.KINDS.index(kv[1].kind),
            kv[0])):
        by = readers.get(name, [])
        wait = max((w for _, _, w in by), default=0.0)
        lines.append(f"| {name} | {walk.workflow} | {walk.size} | {walk.kind} | {wait:,.1f} | "
                     f"{len(by)} | {sum(c for _, c, _ in by)} | "
                     f"{', '.join(sorted(n for n, _, _ in by))} | {walk.reason} |")
    return lines


def _candidate_lines(found: Scan) -> list[str]:
    lines: list[str] = []
    for title, why, groups in (
        ("Same body", "identical bodies, the name and docstring left out",
         found.same_body),
        ("Same calls", "the same Toolbox calls with the same argument expressions, and the "
         "same asserts", _groups(found.by_calls)),
        ("Same claim", "exactly the same asserts, in files reading the same walk",
         _groups(found.by_claim)),
    ):
        lines += ["", f"## {title}", "",
                  f"Candidates, not removals: {why}. {len(groups)} groups.", ""]
        lines += [f"- {', '.join(group)}" for group in groups] or ["- none"]
    return lines


def main() -> int:
    found = scan()
    lines = _file_lines(found.rows) + _walk_lines(found.rows) + _candidate_lines(found)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {len(found.rows)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
