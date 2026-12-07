# Beginner reader for report number formatting

The reader opened all five Workflows' Reports on the same synthetic Study. The orders have
6,327 Raw rows and 40 Raw columns. Resampling steps used 20 draws for this reading check.
All six Reports, including both Prepare Reports, passed the Report checks and fit under
5 MB.

- **Prepare.** The Box–Cox Proposal gave one precision to its prose and copyable power.
  The surrounding sentence makes the copyable spelling clear. Date parsing showed the
  one-decimal percent and an exact count together.
- **Describe.** Four significant figures can make a near-perfect association and both
  interval ends look like 1. The Data packet keeps the separate values. The reader also
  found a Confirmation sentence asserting an association where the table showed that a
  constant column prevented estimation. The release check carries this wording fix.
- **Explore.** `p < 0.001` was easy to scan. The reader stopped at an equals sign before
  the words for a tiny association. The formatter now leaves those words without an
  equals sign or a prefixed plus sign.
- **Periods.** A claim with 13.8%, 12.6% and `p = 0.380` was easy to read. The guide
  explained why 75 of 199 shuffles produces that p-value when the observed result is
  included in the count.
- **Effects.** Compact intervals rounded a small positive bound and a small negative
  bound to zero, while the detailed lines showed each on its original side of zero.
  The compact line now keeps the extra digits it needs to preserve the sign. The
  Effects chart uses the same visible p-value format as its Report.

The three longest stops were the compact Effects intervals, near-perfect association
rounding, and the Describe sentence for the unmeasured association.
