# What the work computer has installed

Type: task
Status: resolved
Blocked by: -

## Question

HITL. On the work computer, run `python -V` and `pip list` (or `conda list`), and paste both outputs into this ticket. Record: the Python version, the exact versions of numpy, pandas, scipy, statsmodels and scikit-learn, and whether pyarrow, polars, plotly, bokeh, matplotlib, jupyter and ipywidgets are there. Note too whether the workspace limits memory per process or per session, if it is shown anywhere (`ulimit -a`, or `cat /sys/fs/cgroup/memory.max`). The answer is the list of libraries the Toolbox may import, at those versions.

## Answer

Resolved by assumption, 2026-12-03. The user: "assume standard data science/analyst
libraries". The Toolbox may import the standard library, numpy, pandas, scipy, statsmodels
and scikit-learn; pyarrow and matplotlib may be present but are optional (ticket 11 draws its
own SVG, ticket 07 treats pyarrow as a speed-up). Versions aren't known, so the Toolbox
supports a stated floor and the newest releases, CI runs both, and the import self-check
prints the versions it found. The floor is set in ticket 04. When the user can paste
`pip list` from work, check it against the floor; nothing else waits on that.
