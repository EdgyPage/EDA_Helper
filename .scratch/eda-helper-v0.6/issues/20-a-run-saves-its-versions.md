# 20: Every run saves the versions it ran on

Type: task
Status: open
Blocked by: -

## What to build

[D11](../decisions.md#d11---a-run-saves-the-versions-it-ran-on-and-a-replay-uses-them) and
[D12](../decisions.md#d12---threadpoolctl-is-approved).

- Record Python, each library, the matrix library and its processor code, the threads and the system, once a run, from
  one function (`run_summary.py` reads library versions today).
- The packet gets them as data and as a `requirements` file of exact pins.
- `threadpoolctl` enters `OPTIONAL_LIBRARIES` in `tools/toolbox_registry.py`, for this use alone. Without it the run says
  that the matrix library isn't known and carries on.

## Files

`run_summary.py`, `report_publish.py`, `model_cards.py`, `tools/toolbox_registry.py`, `requirements-dev.txt` if a pin is
needed, tests, `CHANGES.md`.

## Done when

- Tests: with and without `threadpoolctl`; the file's pins equal the versions imported; no user name, path or computer
  name is recorded.

## Comments
