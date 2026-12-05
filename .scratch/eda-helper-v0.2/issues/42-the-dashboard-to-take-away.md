# The Dashboard to take away

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

The user, 2026-12-05: "If it's worth it, maybe the configuration html dashboard can be
downloaded as an offline packet to let the file reference resources and create inputs and
outputs in a structured environment for the user. Lightweight, meant to be downloaded,
configured, then ship the output config artifacts."

v1's Dashboard is already one offline page, but it opens each input (`run.json`,
`columns.json`, a CSV snippet, the Data packet's tables, saved Causal graphs) with its own file
picker, and saves each output (`run.edit.json`, `causal-graph-<n>.json`) by download, leaving
the person to carry them back to the right folders. Settle whether 0.2 writes a packet, one
step that bundles a run's inputs so the page needs no pickers, and if so:

- **Its form:** one self-contained HTML file with the run's inputs embedded (the lightest: one
  download, nothing to unpack), or a zip of the page plus `inputs/` and an empty `outputs/`.
- **What it may carry:** the Run file, column names and types, the Run plan's counts, each
  Proposal's evidence; never a data row (the CSV snippet stays a pick or paste), since the
  packet may leave the work computer.
- **Coming back:** what the page saves (one `run.edit.json` holding every edit, Causal graphs
  included, or one file per output), and the one call that applies it in the Study, refusing a
  packet made from a Run file that has since changed (the hash v1 already checks).
- **Whether it is worth it at all:** it pays only if the work computer's browser can't open
  `dashboard.html` in place (for example a workspace that shows HTML files sandboxed, with
  scripts off), or if the person configures runs on another computer. A fact to ask the user
  first.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q23 - The packet's form, and when it is written

One self-contained HTML file, `dashboard-<run>.html`, with the run's inputs embedded as JSON.
There is nothing to unpack and nothing to pick, and the pickers stay for anything not embedded.
`go()` writes it into the run folder each time it stops at a Decision or finishes, replacing
the last one, so no new public name is needed. You carry it to a computer whose browser runs
scripts, edit there, and bring back the one file it saves.

### Q24 - What the packet may carry

It carries:
- the Run file;
- column names and confirmed types;
- the Run plan's counts;
- each Proposal's sentence and numbers (counts, shares, λ, VIF);
- the Causal graphs;
- the Data packet tables the Dashboard reads, with any table that holds row values left out.

It never carries a data row, the Types form's example values, or a level name that isn't
already written in the Run file. A test builds a packet from the example Study and refuses one
that holds any Raw value not in its Run file.

### Q25 - Coming back

The page saves one `run.edit.json` holding every edit, the Causal graphs included (no
separate `causal-graph-<n>.json`). `run.apply_edit(path)` applies it as today:
- it prints what will change, section by section;
- it refuses an edit made from a Run file whose hash has since changed, naming the run and
  saying to make a new packet;
- it writes each Causal graph as the Study's next version.

## Comments

- 2026-12-05, the user: "Assume The browser can't run scripts in place." So the work computer
  can't run `dashboard.html` where it sits, and the packet is worth settling: the Dashboard
  needs scripts for everything it does. Reports already read with scripts off (each Citation
  chip falls back to a plain link, `eda_helper/page.py`), so only the Dashboard needs the
  packet.
