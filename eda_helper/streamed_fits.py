"""Fits that read every row in chunks and hold only a small state: OLS by incremental QR
with classical, HC3 and clustered standard errors, and GLMs by IRLS with one pass per
iteration; a fit that can't stream is given a stated sample.

Written by build ticket 10 (streamed fits); until then a stub.
"""
