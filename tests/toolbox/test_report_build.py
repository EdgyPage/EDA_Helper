"""Reuse saved findings and rebuild only affected Report pages."""

from collections.abc import Callable
from threading import Thread, get_ident

import pytest
import scaling

from eda_helper.notes import note_html
from eda_helper.report_build import PageJob, build_batches
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_topics import TOPICS


ERRORS = "model_evaluation.html"
OVERVIEW = "overview.html"
OTHER = "model_selection.html"


def test_saved_evidence_supports_edits_without_another_analysis() -> None:
    analyses = []
    renders = []

    def analyse(errors: list[int]) -> str:
        analyses.append(errors)
        return str(max(errors))

    def plan(result: str, note: str, *, template: str = "Errors",
             units: str = "min") -> list[PageJob]:
        attached = note_html("errors", note)

        def errors() -> str:
            renders.append(ERRORS)
            section = Section(key="errors", heading=template,
                              body=f"{result} {units}{attached}")
            page, = render_topic(TOPICS["model_evaluation"], context="", sections=[section])
            return page.html

        def overview() -> str:
            renders.append(OVERVIEW)
            return f'<a href="{ERRORS}#errors">Errors</a>'

        def other() -> str:
            renders.append(OTHER)
            return "Comparison"

        jobs = [
            PageJob(filename=OVERVIEW, inputs=(), links=(f"{ERRORS}#errors",),
                    estimated_bytes=100, render=overview),
            PageJob(filename=ERRORS, inputs=(result, attached, template, units),
                    links=(), estimated_bytes=32000, render=errors),
        ]
        jobs.append(PageJob(filename=OTHER, inputs=("Comparison",), links=(),
                            estimated_bytes=100, render=other))
        return jobs

    previous = {}
    outputs = {}

    def check(jobs: list[PageJob], expected: list[str]) -> None:
        nonlocal previous, outputs
        renders.clear()
        pages = [page for batch in build_batches(jobs, previous=previous,
                                                 available_bytes=200000) for page in batch]
        assert renders == expected
        previous = {page.filename: page.fingerprint for page in pages}
        outputs = {page.filename: outputs[page.filename] if page.html is None else page.html
                   for page in pages}
        assert outputs == {job.filename: job.render() for job in jobs}

    saved = analyse([3, 5])
    check(plan(saved, ""), [OVERVIEW, ERRORS, OTHER])
    check(plan(saved, ""), [])
    check(plan(saved, "Check clock."), [OVERVIEW, ERRORS])
    assert "Check clock." in outputs[ERRORS]
    check(plan(saved, "Check clock.", units="minutes"), [OVERVIEW, ERRORS])
    check(plan(saved, "Check clock.", units="minutes", template="Worst"), [OVERVIEW, ERRORS])
    assert len(analyses) == 1
    changed = analyse([3, 7])
    jobs = plan(changed, "Check clock.", units="minutes", template="Worst")
    check(jobs, [OVERVIEW, ERRORS])
    check(jobs[:-1], [])
    assert OTHER not in outputs
    previous.clear()
    check(jobs[:-1], [OVERVIEW, ERRORS])
    assert len(analyses) == 2


def test_moving_a_citation_invalidates_the_link_even_when_both_pages_still_exist() -> None:
    previous = {}
    for limit, owner in [(2, ERRORS), (1, "model_evaluation-2.html")]:
        sections = [Section(key=str(i), heading="Error", body="x" * 530000) for i in range(4)]
        pages = render_topic(TOPICS["model_evaluation"], context="", sections=sections,
                             preferred_page_mib=limit)
        index = EvidenceIndex([Evidence(key=key, destination=f"{page.filename}#{key}")
                               for page in pages for key in page.section_keys])
        link = index.href(OVERVIEW, "1")
        job = PageJob(filename=OVERVIEW, inputs=(), links=(link,), estimated_bytes=100,
                      render=lambda link=link: f'<a href="{link}">Error</a>')
        [[built]] = build_batches([job], previous=previous, available_bytes=1000)
        assert built.html == f'<a href="{owner}#1">Error</a>'
        previous = {OVERVIEW: built.fingerprint}


def test_render_order_and_memory_share(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        pytest.fail("Sequential rendering needs no workers")

    monkeypatch.setattr(Thread, "start", refuse)
    calls = []

    def job(width: int) -> PageJob:
        def render() -> str:
            calls.append((width, get_ident()))
            return "x" * width

        return PageJob(filename=f"{width}.html", inputs=(), links=(),
                       estimated_bytes=width, render=render)

    widths = [120, 80, 130, 60]
    jobs = [job(width) for width in widths]
    for available, settings, sizes in [(800, {}, [2, 2]), (800, {"memory_share": 0.5}, [4]),
                                       (2**32, {}, [4])]:
        calls.clear()
        batches = build_batches(jobs, previous={}, available_bytes=available, **settings)
        seen = []
        outputs = []
        for batch in batches:
            seen.append(len(batch))
            outputs.extend((page.filename, page.html) for page in batch)
            del batch
            assert calls == [(width, get_ident()) for width in widths[:sum(seen)]]
        assert seen == sizes
        assert outputs == [(f"{width}.html", "x" * width) for width in widths]


@pytest.mark.scaling
def test_doubling_pages_keeps_rendered_text_in_bounded_batches() -> None:
    def job_at(count: int) -> Callable[[], None]:
        jobs = [PageJob(filename=f"{i}.html", inputs=(), links=(), estimated_bytes=262144,
                        render=lambda: "x" * 262144) for i in range(count)]

        def consume() -> None:
            batches = build_batches(jobs, previous={}, available_bytes=2**21)
            rendered = 0
            for batch in batches:
                assert len(batch) == 2
                assert all(page.html is not None and len(page.html) == 262144 for page in batch)
                rendered += len(batch)
                del batch
            assert rendered == count

        return consume

    scaling.check_peak_flat(job_at, (32, 64))


@pytest.mark.parametrize("size", [0, -1])
def test_a_bad_page_size_is_refused_before_any_batch_is_built(size: int) -> None:
    renders = []

    def render(name: str) -> Callable[[], str]:
        return lambda: renders.append(name) or name

    jobs = [PageJob(filename=f"{i}.html", inputs=(str(i),), links=(), estimated_bytes=100,
                    render=render(f"{i}.html")) for i in range(3)]
    jobs.append(PageJob(filename="late.html", inputs=(), links=(), estimated_bytes=size,
                        render=render("late.html")))
    # A budget of one page a batch: the first batch would be due before the bad job is reached.
    batches = build_batches(jobs, previous={}, available_bytes=100, memory_share=1)
    with pytest.raises(ValueError, match="page size"):
        next(batches)
    assert renders == []
