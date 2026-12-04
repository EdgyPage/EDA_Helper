"""Importing the Toolbox sets numpy's thread variables to 1 before numpy loads, and warns in
plain words when numpy came first (v1-07, v1-14 Accept B).

Each test runs in a fresh Python, since this one imported numpy long ago, with the thread
variables taken out of its environment, since this one's import of the Toolbox set them.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                    "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS")

# Notes each thread variable as it stands the moment numpy is first imported, then prints
# them; with -W error, a warning on the Toolbox's import would stop it.
SEEN_WHEN_NUMPY_LOADS = f"""
import json, os, sys

seen = {{}}

class NoteTheThreadVariables:
    def find_spec(self, module: str, path: object = None, target: object = None) -> None:
        if module == "numpy" and not seen:
            seen.update({{variable: os.environ.get(variable)
                         for variable in {THREAD_VARIABLES!r}}})
        return None

sys.meta_path.insert(0, NoteTheThreadVariables())
import eda_helper
import numpy
print(json.dumps(seen))
"""

# Imports numpy first, then the Toolbox, and prints each warning the Toolbox's import gave.
WARNED_WHEN_NUMPY_CAME_FIRST = """
import json, warnings
import numpy
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    import eda_helper
print(json.dumps([str(warning.message) for warning in caught]))
"""


def output_of_a_fresh_python(script: str) -> str:
    """What this same Python prints running `script`, started with no thread variable set and
    every warning an error, after checking it ran without one."""
    environment = {name: value for name, value in os.environ.items()
                   if name not in THREAD_VARIABLES}
    done = subprocess.run([sys.executable, "-W", "error", "-c", script], capture_output=True,
                          text=True, timeout=120, env=environment)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_each_thread_variable_is_1_before_numpy_loads() -> None:
    seen = json.loads(output_of_a_fresh_python(SEEN_WHEN_NUMPY_LOADS))
    assert seen == dict.fromkeys(THREAD_VARIABLES, "1")


def test_numpy_imported_first_gets_one_plain_warning_that_says_what_to_do() -> None:
    warnings = json.loads(output_of_a_fresh_python(WARNED_WHEN_NUMPY_CAME_FIRST))
    assert len(warnings) == 1
    assert warnings[0].startswith("numpy was imported before eda_helper")
    assert "Restart the kernel and import eda_helper first" in warnings[0]
