# Which tests can differ across CI's configurations

Type: research
Status: open
Blocked by: -

## Question

Which tests can pass on one Python and library configuration and fail on another? From dev's
CI history (each job's log, `gh run view --log`), list every test that ever failed on fewer
than all four configurations, and why. From the code, sort the test files into those that reach
library behaviour (fits, statistics, pandas and numpy paths, plotting) and those that can't
(wording, Report HTML, repo checks). Answer with the set the non-primary configurations must
run, and its share of the suite's seconds.
