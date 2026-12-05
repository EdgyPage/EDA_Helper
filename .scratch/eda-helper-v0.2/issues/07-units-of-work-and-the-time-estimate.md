# Units of work and the time estimate

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 05, 06

## Question

How does a stated cost become a number of units of work for the Run summary, and how does the Run plan turn units into "about 25 minutes"? Settle what one unit is, how this Study keeps earlier runs' seconds per unit (and per method, if they differ), how a first run shows each step's share instead, and how far off an estimate may be before the Run plan says it can't estimate.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q5 - What one unit is

(a). One unit is one counted operation of the stated cost's leading terms, with the
constants dropped. The Run summary shows each piece's units in millions or billions, next to
its seconds. The units come from a cost function written beside each method in the Model
library and in the tests' tables, so the cost a page states and the cost the estimate uses
can't drift apart.

### Q6 - Seconds per unit: kept per what, and where

(b), per step name (`models`, `predictors_against_targets`, and so on). A step runs the same
mix of methods from run to run, and timing each method inside a step would add a timer to every
call. Nothing new is stored: the Run plan reads `table:run-summary` from the Study's last 3
finished runs of the same Workflow and takes the median seconds per unit for each step. A step
with no earlier run uses the median over all its Workflow's steps.

### Q7 - A first run, and when to say "can't estimate"

With no finished run of the Workflow in the Study, the Run plan shows each step's share of
the units ("models: 61% of the work") and no minutes. Otherwise it shows a range, "about 25
minutes (15 to 40)", from the lowest and highest seconds per unit in those runs. If the high
end is more than 3 times the low end, it says "can't estimate yet" and shows the shares. After
each run, the Run summary shows the estimate beside the measured time, so you can see how good
the estimate was.
