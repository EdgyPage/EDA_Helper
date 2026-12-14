# Sharing walks across CI jobs

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/02-sharing-walks`, file `.scratch/testing/research/02-sharing-walks-across-ci-jobs.md`

## Question

Can a walk (a Study's run built once per process tree by `tests/toolbox/walked_runs.py`'s
`copied_build`) be built once per CI run and shared across its jobs, through `actions/cache`,
uploaded artifacts or a setup job the shards wait on? For each: the time to save and restore
against the time to build (`tests/file_seconds.json`'s walks), the size, the cache key (a hash
of `eda_helper/` and the walk builders), what a stale or missing cache does, how it is pinned
to a commit, and whether a walk's outputs hold anything machine-specific that would make a
restored walk differ from a built one.

## Answer

Share walks across runs, not within one: `actions/cache/restore` and `/save` (v6.1.0, pinned to
55cc8345863c7cc4c66a329aec7e433d2d1c52a9) on the folder `EDA_HELPER_WALKED_RUNS` names, keyed
per job with a run-unique key and a prefix restore key, so `walked_runs.py`'s own fingerprint
decides reuse. Within a run there is nothing to share: each walk is already built once per
configuration, and Python and library versions change its outputs. A setup job would lengthen
wall time. A configuration's walks are about 75 MB compressed and restore in seconds; the saving
(about 4,200 s of walks per configuration) lands only on pushes that leave the Toolbox and the
walk builders unchanged, 11 of the last 42. Risks: hand-kept walk `sources` lists can go stale
under a cache (derive them from the import closure), and unused builds need pruning before
saving.
