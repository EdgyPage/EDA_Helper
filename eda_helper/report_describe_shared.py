"""Describe's shared section format and the saved results its Topics read."""

from __future__ import annotations

from . import report, report_claims
from .records import ArtifactData, StepInputs
from .report_shared_topics import Part
from .steps_describe import PROFILE

MISSING_IDS = ("table:missing-by-column", "table:missing-patterns")
ROW_GROUPS_ID = "table:row-groups"
# The page's bounds. Full results remain in the Data packet.
CHARTS_DRAWN = 20


def part_of(section: tuple[str, str], body: str, *, graph: str = "",
            headline: report_claims.NumberClaim | None = None) -> Part:
    """A part under `section`'s key and heading, its `body`, its essential `graph` and its
    `headline`: with no `headline`, its plain label leads it."""
    key, heading = section
    return Part(key=key, heading=heading, body=body, graph=graph, headline=headline)


# --- What the results hold --------------------------------------------------------------------


def clean_dataset_of(links: report.ReportLinks) -> str:
    """The name of the Clean dataset describe read, as `distributions` wrote it."""
    return str(links.artifacts[PROFILE].data["clean_dataset"])


def artifacts_with_prefix(inputs: StepInputs, step: str, prefix: str) -> list[ArtifactData]:
    """The Artifacts the step `step` made whose ids start with `prefix`, in the order it made
    them."""
    return [artifact for artifact in inputs.earlier[step].artifacts
            if artifact.id.startswith(prefix)]
