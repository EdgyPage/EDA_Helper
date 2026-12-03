# Pin requirements to the work computer, the import registry, and CI

Type: task
Status: open
Blocked by: 01, 03

## Question

AFK, execution. Ticket 01 resolved by assumption (the standard stack, versions unknown): choose a floor for each library from the research tickets' version notes (06, 07, 09, 10), and from ticket 01's versions write `requirements.txt` (what work has, pinned) and `requirements-dev.txt` (the same pins plus pytest, xdist, ruff, coverage), held together by a test; write `tools/toolbox_registry.py`, the one registry of which files `eda_helper/` holds and which of the work computer's libraries each may import; and `.github/workflows/dev.yml` running pytest on Python 3.12 and 3.13 at those pins, actions pinned by commit, read-only permissions. Done when CI passes on dev.
