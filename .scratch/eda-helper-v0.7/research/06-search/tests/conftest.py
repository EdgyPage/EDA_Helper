"""The search's modules are read from the folder above, as its own scripts read them."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
