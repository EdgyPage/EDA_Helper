# 13: How a published number is traced, and when a replay is proved

Type: grilling
Label: wayfinder:grilling
Status: open
Blocked by: 05, 07

## Question

D08 asks where and how numbers are created. Which published numbers carry a trace, and what is in it?
When is a Replay script proved: by the Toolbox's tests, or by every run before it publishes? What
does a run do on a mismatch, given that it can't be waved through? What does proving cost?

## Comments

- 2026-12-23, maintainer. D09 and D10 settle two of 05's and 07's questions. On marking in the packet
  which rows the models read, the user said: "if the seed is fixed, this should solve itself". It does
  for sampled rows. It doesn't for rows left out over a missing value in any model's Predictor list,
  which no seed decides. A script can work those out from the data, by making the other lists' features
  too, or read a mark. Put that choice to the user.
