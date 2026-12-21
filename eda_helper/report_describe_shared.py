"""Describe's shared section format and the saved results its Topics read."""

from __future__ import annotations

from . import report, report_claims
from .artifacts import artifact_of
from .records import ArtifactData, StepInputs
from .report_shared_topics import Part
from .steps_describe import PROFILE, VIF_ID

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


def columns_of(inputs: StepInputs) -> list[str]:
    """Every column describe read, in the Clean dataset's order, as `missingness` lists them:
    each is given its Lineage on the page."""
    counts = artifact_of(inputs.earlier["missingness"], MISSING_IDS[0]).data
    return counts["column"].astype(str).tolist()


def clean_dataset_of(links: report.ReportLinks) -> str:
    """The name of the Clean dataset describe read, as `distributions` wrote it."""
    return str(links.artifacts[PROFILE].data["clean_dataset"])


def artifacts_with_prefix(inputs: StepInputs, step: str, prefix: str) -> list[ArtifactData]:
    """The Artifacts the step `step` made whose ids start with `prefix`, in the order it made
    them."""
    return [artifact for artifact in inputs.earlier[step].artifacts
            if artifact.id.startswith(prefix)]


# --- What the shell shows -------------------------------------------------------------------


def rows_dropped(links: report.ReportLinks) -> list[tuple[str, int, int, str]]:
    """The selected rows the overlap and the groups of rows leave out, and why."""
    training = links.artifacts[MISSING_IDS[0]].n
    dropped = [("collinearity", training, links.artifacts[VIF_ID].n,
              "a row missing any of the columns measured isn't read when their overlap is "
              "measured; nothing is filled in")]
    if ROW_GROUPS_ID in links.artifacts:
        dropped.append(("row_groups", training, links.artifacts[ROW_GROUPS_ID].n,
                      "a row missing any measure is in no group of rows; nothing is filled "
                      "in"))
    return dropped
