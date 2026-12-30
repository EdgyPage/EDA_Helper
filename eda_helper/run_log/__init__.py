"""What a run decided and what everything in it came from: the log of every decision (`log`),
the dictionary of the actions it can hold (`actions`), the register of every fit (`register`),
the search as a tree of branches (`search_record`), each column's Lineage (`lineage`) and the
trace of each file of the Data packet (`trace`).

The interface for reading and recording is the names here: record an action, read the log,
follow a model, a column or a file, make the register of a run's fits, and read its search. What
only the runner and the Report do, adding a step's rows and writing the files, they take from
`log`, `register` and `trace` themselves."""

from ..records import LogRow
from .actions import ACTIONS
from .log import follow_column, follow_model, read_log, record_action
from .register import register_of
from .search_record import search_of
from .trace import follow_file

__all__ = ["ACTIONS", "LogRow", "follow_column", "follow_file", "follow_model", "read_log",
           "record_action", "register_of", "search_of"]
