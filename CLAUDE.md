# CLAUDE.md - dev branch

All work happens on `dev`. EDA Helper v1 is charted through the wayfinder map at
`.scratch/eda-helper-v1/map.md`; read its Notes before working any ticket. The map's tickets
02 to 05 port SQL-Composer's rules (the sibling repo `../SQL-Composer`) and replace this file
with the full version.

## Agent skills

### Issue tracker

Local markdown under `.scratch/<effort>/`, not GitHub Issues. See `docs/agents/issue-tracker.md`.

### Triage labels

A `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single context: `CONTEXT.md` (the glossary) and `docs/adr/` at the repo root. The skills call
the glossary GLOSSARY.md: in this repo, read and write `CONTEXT.md` wherever they say so.
