# Profiling at size

Type: task
Status: open
Release: 0.2
Blocked by: -

## Question

AFK. On a synthetic Study of 1,000,000 rows by 40 columns, made by the repo's own generator, run each Workflow end to end with a profiler and the memory tracer, and record: the slowest functions per step, every row loop on a hot path, each step's memory peak against the 1 GB working and 2 GB peak limits, and anything that fails at that size. Write the numbers to the ticket; no fixes.
