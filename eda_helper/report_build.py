"""Rebuild affected Report pages in order from saved findings."""

import hashlib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import PurePosixPath

from .rules import RULES


_DEFAULTS = RULES["run_file"]["later_keys"]["section_keys"]["report"]


@dataclass(frozen=True, kw_only=True)
class PageJob:
    """Inputs cover evidence, notes, template and presentation. Links are resolved hrefs."""

    filename: str
    inputs: tuple[str, ...]
    links: tuple[str, ...]
    estimated_bytes: int
    render: Callable[[], str]


@dataclass(frozen=True, kw_only=True)
class BuiltPage:
    """The publisher reuses the previous file when html is None."""

    filename: str
    fingerprint: str
    html: str | None


def _fingerprint_of(job: PageJob) -> str:
    # Frame each string separately so large inputs need no joined copy.
    digest = hashlib.sha256()
    for fields in (job.inputs, job.links):
        digest.update(len(fields).to_bytes(8))
        for field in fields:
            data = field.encode("utf-8")
            digest.update(len(data).to_bytes(8))
            digest.update(data)
    return digest.hexdigest()


def _destination_of(filename: str, href: str) -> str:
    path = href.partition("#")[0]
    if not path:
        return filename
    folder = PurePosixPath(filename).parent
    for part in PurePosixPath(path).parts:
        folder = folder.parent if part == ".." else folder / part
    return folder.as_posix()


def _affected_pages(jobs: list[PageJob], fingerprints: dict[str, str],
                    previous: dict[str, str]) -> set[str]:
    referrers: dict[str, set[str]] = {}
    for job in jobs:
        for href in job.links:
            target = _destination_of(job.filename, href)
            referrers.setdefault(target, set()).add(job.filename)

    affected = {name for name, value in fingerprints.items() if previous.get(name) != value}
    pending = list(affected)
    while pending:
        for name in referrers.get(pending.pop(), ()):
            if name not in affected:
                affected.add(name)
                pending.append(name)
    return affected


def build_batches(jobs: list[PageJob], *, previous: dict[str, str], available_bytes: int,
                  memory_share: float = _DEFAULTS["memory_share"]) -> Iterator[list[BuiltPage]]:
    """Supply fingerprints for available files only. Release each batch before the next."""
    if not 0 < memory_share <= 1 or available_bytes < 0:
        raise ValueError("Invalid Report memory budget")
    budget = int(available_bytes * memory_share)
    fingerprints = {job.filename: _fingerprint_of(job) for job in jobs}
    if len(fingerprints) != len(jobs):
        raise ValueError("Duplicate Report filename")
    affected = _affected_pages(jobs, fingerprints, previous)
    batch = []
    used = 0
    for job in jobs:
        if job.estimated_bytes <= 0:
            raise ValueError("Expected a positive page size")
        if batch and used + job.estimated_bytes > budget:
            yield batch
            batch = []
            used = 0
        name = job.filename
        batch.append(BuiltPage(filename=name, fingerprint=fingerprints[name],
                               html=job.render() if name in affected else None))
        used += job.estimated_bytes
    if batch:
        yield batch
