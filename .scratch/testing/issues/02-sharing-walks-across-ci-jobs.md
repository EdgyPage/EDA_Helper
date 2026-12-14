# Sharing walks across CI jobs

Type: research
Status: open
Blocked by: -

## Question

Can a walk (a Study's run built once per process tree by `tests/toolbox/walked_runs.py`'s
`copied_build`) be built once per CI run and shared across its jobs, through `actions/cache`,
uploaded artifacts or a setup job the shards wait on? For each: the time to save and restore
against the time to build (`tests/file_seconds.json`'s walks), the size, the cache key (a hash
of `eda_helper/` and the walk builders), what a stale or missing cache does, how it is pinned
to a commit, and whether a walk's outputs hold anything machine-specific that would make a
restored walk differ from a built one.
