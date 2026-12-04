# Pin requirements to the work computer, the import registry, and CI

Type: task
Status: resolved
Blocked by: 01, 03

## Question

AFK, execution. Ticket 01 resolved by assumption (the standard stack, versions unknown): choose a floor for each library from the research tickets' version notes (06, 07, 09, 10), and from ticket 01's versions write `requirements.txt` (what work has, pinned) and `requirements-dev.txt` (the same pins plus pytest, xdist, ruff, coverage), held together by a test; write `tools/toolbox_registry.py`, the one registry of which files `eda_helper/` holds and which of the work computer's libraries each may import; and `.github/workflows/dev.yml` running pytest on Python 3.12 and 3.13 at those pins, actions pinned by commit, read-only permissions. Done when CI passes on dev.

## Answer

Done here, 2026-12-03, but for "CI passes on dev": CI's first run waits for the user's push of
dev, and the export to `main` waits for its four jobs to pass.

- **Floors** (`requirements.txt`): numpy 2.1.3, pandas 2.2.3, scipy 1.14.1, statsmodels
  0.14.6, scikit-learn 1.5.2, with what they need in turn, each pinned. Rule: the oldest minor
  release of each with wheels for both Python 3.12 and 3.13, at its last patch, since the work
  computer's versions are unknown (ticket 01) and a lower floor is likelier to cover it. pyarrow
  and matplotlib are optional, so neither is pinned, installed on dev or in CI.
- **What the floor leaves out** (ticket 06's and 09's version notes): scipy's Welch ANOVA and
  Games–Howell (1.16), Fisher's exact beyond 2×2 (1.15) and Anderson–Darling p-values (1.17),
  and statsmodels' Games–Howell (0.15). Ticket 06 already has several tests written by the
  Toolbox; these join them, or the ticket that needs one raises the floor, with the user's OK
  and work's `pip list` in hand. scikit-learn's HGB `from_dtype` (1.4) and `TargetEncoder`
  (1.3) are above the floor; `LogisticRegression(penalty=)` goes in 1.10, so code avoids it.
- **The newest** (`requirements-newest.txt`, a third file): numpy 2.5.5, pandas 3.1.2, scipy
  1.18.1, statsmodels 0.15.0, scikit-learn 1.9.1 and what they need in turn, from PyPI on
  2026-12-03, so "the newest" CI runs is pinned and a run can be repeated. wrapt is pinned to
  2.5.2, its newest release: pip would take the pre-release 2.6.0.dev1 for formulaic.
- **`requirements-dev.txt`**: the floor's pins, then pytest, pytest-xdist, ruff, coverage and
  what they need in turn (colorama, Windows-only, is left to pip). `.venv` now holds them.
- **`tools/toolbox_registry.py`**: `FOLDER`, `PYTHONS` (3.12, 3.13), `FILES` (empty: the
  folder doesn't exist yet; version.txt joins when the user sets the first version),
  `LIBRARIES` and `OPTIONAL_LIBRARIES` (import name to pip name), `may_import(file_name)`,
  `files_unregistered`, `files_missing` and `imports_outside`, which also finds an optional
  library imported outside a `try` that catches ImportError.
- **`.github/workflows/dev.yml`**: on push and pull request to dev, four jobs: Python 3.12 and
  3.13, each at `requirements.txt` and at `requirements-newest.txt` (installed over
  `requirements-dev.txt`), then `python -m pytest`. `actions/checkout` v7.0.1 and
  `actions/setup-python` v7.1.0 pinned by the commits their tags named on 2026-12-03,
  `permissions: contents: read`, `fail-fast: false`. The offline policy and the code audit
  accept every new file; no `ALLOWED` entry was added.
- **Tests**: `tests/repo/test_toolbox_registry.py` (6) reads `eda_helper/` against the
  registry and plants each kind of finding; `tests/repo/test_requirements.py` (8) holds the
  floor to the registry's libraries and to dev's pins, the newest at or above each floor, the
  installed file to exactly what its packages need on Linux under 3.12 and 3.13, the
  workflow's matrix and steps, and that each library imports.

Shown: 307 tests pass in `.venv`, and the workflow's steps passed in fresh Python 3.13 venvs
at both pin sets (307 each). This computer has no Python 3.12, so the 3.12 jobs first run in
CI. When the user can paste work's `pip list`, check it against the floor (ticket 01).

### Code review

Both axes ran as `review-standards` and `review-spec` on Sonnet, against `05040f2`.

Fixed:
- Names: `_held` became `_names_in`, `_catches_a_missing_library` became
  `_is_a_handler_for_a_missing_library`.
- `requires or []` written as an `if`.
- Tests: `libraries()` and `optional_libraries()` became one `pip_names`; dev.yml is read by
  one `workflow_text()`.

Answered, not changed:
- `may_import(file_name)` ignores its argument: the ticket asks which libraries *each* file may
  import, and SQL-Composer's answer differs by file (ticket 07's thread-variables-first rule may
  make it differ here too), so the seam stays.
- The same pins kept in three files: the tests hold them in step.
- Spec, floors below the research's version notes: answered above (What the floor leaves
  out); it is a choice of coverage over convenience, one edit to reverse.
- Spec, scope: `requirements-newest.txt` and its jobs follow CLAUDE.md's "CI runs both"; the
  `pull_request` trigger is SQL-Composer's and harmless; the closure and import tests are
  what make the newest jobs prove anything.
- Spec, "Done when CI passes on dev": unverifiable before the user's push, as said above.
- Spec, the pins `python-dateutil==4.0.0`, `tzdata==2026.6` and `packaging==26.4`: what pip
  resolved from PyPI on 2026-12-03, installed in both venvs.
