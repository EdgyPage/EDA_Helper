"""Raw data read in chunks of strings: every CSV file and every member of a zip of CSV
files, in a stable order (file, then member, then row), each chunk tagged with its source,
never a whole file held at once. The chunk size is chosen from the memory free, never by
the person.

Written by build ticket 02 (reading Raw data); until then a stub.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pandas as pd


def raw_chunks(sources: list[Path]) -> Iterator[tuple[str, pd.DataFrame]]:
    """Each chunk of every Raw data source in `sources`, as strings, with the name of the
    source it came from; `NULL`, empty and whitespace-only values are missing. The one
    function that streams Raw data."""
    raise NotImplementedError("build ticket 02 writes raw_chunks")
