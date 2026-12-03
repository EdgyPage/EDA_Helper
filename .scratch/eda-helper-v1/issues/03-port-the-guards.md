# Port the guards: local paths, offline, code audit, and the test harness

Type: task
Status: open
Blocked by: -

## Question

AFK, execution. Adapt from `../SQL-Composer`: `tools/local_paths.py` with its commit hook and `tests/repo/test_local_paths.py`; `tools/offline_policy.py` with `offline_hook.py`, `tests/repo/test_offline_policy.py` and the test-run network trap (`tests/offline_trap.py`), where the Toolbox reaches **nothing** (it has no query or execute, unlike SQL-Composer); `tools/code_audit.py` with its test; `pyproject.toml` (pytest, ruff with the standard's rules, xdist); `tests/repo/test_standard.py`; and a `.venv` on Python 3.13. Dev pins may be provisional until ticket 04. Done when `.venv/Scripts/python -m pytest` passes on a repo holding only these, and a planted personal path or `urllib` import is refused by its hook and its test.
