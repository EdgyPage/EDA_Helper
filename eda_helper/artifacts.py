"""The one writer of the Data packet: each Artifact a file under its stable id (CSV for a
table, JSON for a test result, a standalone SVG beside a graph's data), and each Citation
resolved to its file in the packet, or said not to resolve.

Written by build ticket 06 (Lineage and Artifacts); until then a stub.
"""

from __future__ import annotations

from pathlib import Path

from .records import ArtifactData


def write_artifact(artifact: ArtifactData, packet_folder: Path) -> Path:
    """Write `artifact` into the Data packet at `packet_folder`, under its id, and return
    its file. The one function that writes an Artifact."""
    raise NotImplementedError("build ticket 06 writes write_artifact")
