"""What a run decided and what everything in it came from: the log of every decision (`log`),
the dictionary of the actions it can hold (`actions`), each column's Lineage (`lineage`) and
the trace of each file of the Data packet (`trace`).

The interface for reading and recording is the names here: record an action, read the log, and
follow a model, a column or a file. What only the runner and the Report do, adding a step's rows
and writing the files, they take from `log` and `trace` themselves."""

from ..records import LogRow
from .actions import ACTIONS
from .log import follow_column, follow_model, read_log, record_action
from .trace import follow_file

__all__ = ["ACTIONS", "LogRow", "follow_column", "follow_file", "follow_model", "read_log",
           "record_action"]
