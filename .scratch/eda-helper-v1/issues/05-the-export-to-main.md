# The export to main

Type: task
Status: open
Blocked by: 02, 03, 04

## Question

AFK, execution. Adapt `tools/export_clean.py` (called here `tools/export_main.py`, since "clean" means the Clean dataset): build main's tree from dev's commit in a temporary folder; ship `eda_helper/`, the Statistics guide, the Copilot files, `.github/README.md` from a template, `CHANGES.md`, `LICENSE` and `requirements.txt`, and nothing outside that allowlist; stamp `eda_helper/version.txt`; check that each file imports only what the registry allows, imports in a fresh Python, passes the offline policy and holds no local path; refuse while `.scratch/drift.md` has an open item; commit to main locally and never push. Add `--preview <folder>`. Ask the user which license (SQL-Composer's is MIT No Attribution). Done when an export of today's near-empty Toolbox lands on main and `--preview` builds the same tree.

## Comments

2026-12-03, the user (round of Q32–Q42): (Q41) the license is MIT No Attribution, as SQL-Composer's.
