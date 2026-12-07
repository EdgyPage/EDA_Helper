# Workflow runtime verification profile

Measured 2026-12-07 on the wide synthetic orders and staffing Study at product revision
`0d1d6a5cbc4d73d9790f66f0662fa6c9d585b615` with local benchmark changes and Python 3.13.16.
The portable profile is `eda-runtime-profile-54-verified.json` (SHA-256
`de0be3f5593b43d591cf4a28ed810a090e826139d0b8932fff5753a6fec1af7d`). It uses 40 Raw columns,
20 resamples, fixed seeds and serial Workflow execution. The verifier accepted optional
Explore model and fill proposals that appeared in the run.
Prepare includes both orders and staffing. Each point is one measured sweep.

| Workflow | 6,327 → 12,548 rows | 12,548 → 25,068 rows |
| --- | ---: | ---: |
| Prepare | 0.57× | 3.52× |
| Describe | 0.93× | 1.22× |
| Explore | 0.99× | 1.36× |
| Periods | 0.65× | 1.61× |
| Effects | 1.13× | 1.21× |
| Serial sweep | 0.85× | 1.47× |

The preview interpolates **1.29×** at 20,000 rows relative to the 12,548-row baseline.
Its Model card evidence flags changes in the fit routes between measurements. These are
observations at the verification settings. The full default-resample sweep needs its own
measurements. The Run summary uses the stated default resample count for some operation
estimates, while this verification executed 20 resamples. The Raw profiling count below
uses only rows and columns.

The upper local diagnostic bound of 2.5× caught just one comparison in this profile.
Prepare grew 3.52× from 12,548 to 25,068 orders, while the Raw orders profile's stated
work rose from 501,920 to 1,002,720 cells (2.00×). The first pair also had a drop in
observed Prepare runtime. In paired reruns at the same two larger sizes, Prepare grew
1.36? when the smaller case ran first and 1.40? when the larger case ran first. Both
included orders and staffing. Those repeats support the growth bound for the paired
Prepare workload. The original 3.52? stays in the measured sweep profile.
