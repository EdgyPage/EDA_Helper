"""A claim travels with the evidence a reader needs to verify it."""

from html.parser import HTMLParser
from pathlib import Path
from statistics import median

import pandas as pd
import pytest
from scaling import allowed_growth, report_cost

from eda_helper.artifacts import write_artifact
from eda_helper.records import ArtifactData


def test_selected_claims_share_a_graph_its_data_and_indirect_evidence(tmp_path: Path) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex, artifact_evidence

    graph = ArtifactData(id="graph:distance", kind="graph", title="Distance",
                         caption="Counts by distance.", n=3, svg="<svg></svg>",
                         data=pd.DataFrame({"distance": [1], "count": [3]}))
    write_artifact(graph, tmp_path / "packet")
    index = EvidenceIndex([
        Evidence(key="eda.distributions", destination="eda.html#distributions",
                 requires=("peak", "spread")),
        Evidence(key="peak", destination="eda.html#peak", requires=("graph:distance",)),
        Evidence(key="spread", destination="eda.html#spread", requires=("graph:distance",)),
        artifact_evidence(graph, "packet", requires=("method",)),
        Evidence(key="method", destination="library.html#bins", requires=("lineage",)),
        Evidence(key="lineage", destination="library.html#units"),
        Evidence(key="other", destination="other.html"),
    ])
    roots = ["eda.distributions", "peak"]
    assert sorted(index.files(roots)) == [
        "eda.html", "library.html", "packet/graph/distance.csv", "packet/graph/distance.svg",
    ]
    assert index.href("eda.html", "graph:distance") == "packet/graph/distance.svg"
    (tmp_path / "eda.html").write_text(
        '<h2 id="distributions"></h2><p id="peak"></p><p id="spread"></p>', encoding="utf-8")
    (tmp_path / "library.html").write_text(
        '<p id="bins"></p><p id="units"></p>', encoding="utf-8")
    index.verify(tmp_path, roots)
    (tmp_path / "packet/graph/distance.csv").unlink()
    with pytest.raises(ValueError, match="distance"):
        index.verify(tmp_path, roots)


def test_duplicate_headings_and_moved_sections_resolve_by_identity_in_each_run() -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    def run(page: str) -> EvidenceIndex:
        return EvidenceIndex([
            Evidence(key="eda.distributions", label="Distribution",
                     destination=f"{page}#distributions"),
            Evidence(key="eda.relationships", label="Distribution",
                     destination="eda.html#relationships"),
        ])

    original = run("eda.html")
    revised = run("topics/part-2.html")
    assert revised.href("overview.html", "eda.distributions") == (
        "topics/part-2.html#distributions"
    )
    assert revised.href("topics/part-2.html", "eda.relationships") == (
        "../eda.html#relationships"
    )
    assert original.href("overview.html", "eda.distributions") == "eda.html#distributions"


@pytest.mark.parametrize("copies", [0, 2])
def test_moved_citation_requires_one_matching_section(tmp_path: Path, copies: int) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    index = EvidenceIndex([Evidence(key="claim", destination="topics/part-2.html#peak")])
    section = '<p id="peak"></p>'
    (tmp_path / "eda.html").write_text(section, encoding="utf-8")
    moved = tmp_path / "topics/part-2.html"
    moved.parent.mkdir()
    moved.write_text('<p id="spread"></p>' + section * copies, encoding="utf-8")
    with pytest.raises(ValueError, match="part-2.html#peak"):
        index.verify(tmp_path, ["claim"])


@pytest.mark.parametrize("destination", [
    "https://example.invalid/chart.svg", "//elsewhere/chart.svg", "/chart.svg",
    "../chart.svg", "topic/../../chart.svg", r"..\chart.svg", "%2e%2e/chart.svg",
])
def test_evidence_cannot_leave_the_report(destination: str) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    with pytest.raises(ValueError):
        index = EvidenceIndex([Evidence(key="chart", destination=destination)])
        index.href("overview.html", "chart")


@pytest.mark.parametrize("dependency", ["missing", "claim"])
def test_unresolved_or_cyclic_support_cannot_back_a_claim(dependency: str) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    with pytest.raises(ValueError, match=dependency):
        index = EvidenceIndex([
            Evidence(key="claim", destination="eda.html#peak", requires=("chart",)),
            Evidence(key="chart", destination="graph.svg", requires=(dependency,)),
        ])
        index.files(["claim"])


def test_shared_page_is_parsed_once_per_verification(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    page = '<p id="peak"></p><p id="spread"></p>'
    (tmp_path / "eda.html").write_text(page, encoding="utf-8")
    index = EvidenceIndex([Evidence(key=name, destination=f"eda.html#{name}")
                           for name in ("peak", "spread")])
    parsed = []
    feed = HTMLParser.feed

    def count(parser: HTMLParser, data: str) -> None:
        parsed.append(data)
        feed(parser, data)

    monkeypatch.setattr(HTMLParser, "feed", count)
    index.verify(tmp_path, ["peak", "spread"])
    assert parsed == [page]


@pytest.mark.scaling
@pytest.mark.parametrize("dimension", ["dependencies", "pages"])
def test_verification_growth(tmp_path: Path, dimension: str) -> None:
    from eda_helper.report_evidence import Evidence, EvidenceIndex

    jobs = []
    for multiplier in (1, 2):
        dependencies = 4096 * multiplier if dimension == "dependencies" else 1024
        pages = 64 * multiplier if dimension == "pages" else 1
        for page in range(pages):
            (tmp_path / f"{page}.html").write_text('<p id="peak"></p>', encoding="utf-8")
        claims = [Evidence(key=str(i), destination=f"{i % pages}.html#peak")
                  for i in range(dependencies)]
        root = Evidence(key="root", destination="0.html",
                        requires=tuple(claim.key for claim in claims))
        index = EvidenceIndex([root, *claims])
        assert len(index.files(["root"])) == pages
        size = dependencies if dimension == "dependencies" else pages
        jobs.append((size, dependencies + pages,
                     lambda index=index: index.verify(tmp_path, ["root"])))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(dimension, cost.observed_range, small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    # Sets grow in jumps. Allow half a KiB per additional graph node or page.
    assert large.peak_bytes - small.peak_bytes <= 512 * (large.requests - small.requests)
