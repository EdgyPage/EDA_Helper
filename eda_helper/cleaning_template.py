"""The Cleaning script template, which `new_study` copies into a Study's `cleaning/`
folder: a Cleaning script defines `clean(chunk)`, which takes one chunk of one Raw data
source as strings and returns it cleaned, as strings (gap G2).

Written by build ticket 33 (Cleaning scripts), to docs/agents/instruction-rules.md; until
then a stub.
"""

import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    """One chunk of one Raw data source, cleaned: strings in, strings out."""
    raise NotImplementedError("build ticket 33 writes the Cleaning script template")
