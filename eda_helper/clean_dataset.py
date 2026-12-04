"""The folder a Clean dataset or a Derived set is kept in, never changed once written, and
`to_csv`, which writes a Clean dataset out for use elsewhere.

Written by build ticket 04 (the column cache, the Clean dataset and Derived sets); until then
a stub.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def to_csv(clean_folder: str | Path, csv_path: str | Path) -> None:
    """Write a Clean dataset out as one CSV file, to use outside the Toolbox.

    `clean_folder` is the Clean dataset's folder in the Study, such as
    `my-study/clean-orders-3`; `csv_path` is the CSV file to write. The Clean dataset itself
    is left as it was.
    """
    raise NotImplementedError("build ticket 04 (the Clean dataset) writes to_csv")


def open_clean_dataset(folder: Path) -> dict[str, pd.Series]:
    """Each column of the Clean dataset or Derived set in `folder`, by name, mapped from its
    file without being read into memory. The one function that opens one."""
    raise NotImplementedError("build ticket 04 writes open_clean_dataset")
