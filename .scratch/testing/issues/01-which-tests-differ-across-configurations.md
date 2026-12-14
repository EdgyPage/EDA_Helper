# Which tests can differ across CI's configurations

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/01-configurations`, file `.scratch/testing/research/01-which-tests-differ-across-configurations.md`

## Question

Which tests can pass on one Python and library configuration and fail on another? From dev's
CI history (each job's log, `gh run view --log`), list every test that ever failed on fewer
than all four configurations, and why. From the code, sort the test files into those that reach
library behaviour (fits, statistics, pandas and numpy paths, plotting) and those that can't
(wording, Report HTML, repo checks). Answer with the set the non-primary configurations must
run, and its share of the suite's seconds.

## Answer

Splitting by configuration saves almost nothing. 124 of 163 test files run third-party library
code (measured with a `sys.monitoring` count of numpy, pandas, scipy, sklearn and statsmodels
calls per file on a passing plain run; the four slow files all walk explore), holding about 99%
of the measured seconds (12,543 of 12,665 s). The other 39 files (122 s: most of `tests/repo/`,
and the wording, text, graph, guide, notes, paths, public names, refusals, rules, threads and
workflows tests) are the only ones the three non-primary configurations could skip.

The evidence from 43 dev runs (428 jobs) is that configuration-only failures land across the
library-reaching files, Reports and the README included: pandas 3's deprecations, copy-on-write
and string sorting on the newest libraries (up to about 190 tests a run), sklearn's graph-lasso
warning and two tolerance-sensitive fits at the floor, and `test_run_file` on Python 3.12 alone
(a json error message's line and column). So every configuration keeps running the library
tests; time is saved by the growth rule and shared walks, not by the configuration split. 65
jobs in 31 of the 43 runs were cancelled at the 30-minute limit, 33 of them on Python 3.12 at the
floor.
