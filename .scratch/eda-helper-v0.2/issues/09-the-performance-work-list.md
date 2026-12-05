# The performance work list

Type: grilling
Status: open
Release: 0.2
Blocked by: 02, 08

## Question

Which hot spots does 0.2 fix, in what order, and which paths get a scaling test? From 08's profile and 02's row loops, settle each fix's approach (vectorize, a numpy array for a list, a chunked or sampled pass), the scaling tests' paths and the 2.5× limit's exact form, and where the tests run (CI time).
