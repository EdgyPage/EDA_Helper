"""Resolve a Report's Citations and collect the evidence for selected findings."""

import re
from dataclasses import dataclass
from graphlib import TopologicalSorter
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath

from .artifacts import packet_path_of
from .records import ArtifactData


@dataclass(frozen=True, kw_only=True)
class Evidence:
    """One stable identity and its destination relative to this Report's folder."""

    key: str
    destination: str
    label: str = ""
    requires: tuple[str, ...] = ()
    companions: tuple[str, ...] = ()


def artifact_evidence(artifact: ArtifactData, packet_folder: str, *,
                      requires: tuple[str, ...] = ()) -> Evidence:
    """A Citation opens the graph and carries its data along with it."""
    destination, *companions = packet_path_of(artifact, packet_folder)
    return Evidence(key=artifact.id, label=artifact.title, destination=destination,
                    requires=requires, companions=tuple(companions))


def _check_path(path: str) -> None:
    # Use the same literal components on disk and in a browser, before joining paths.
    for part in path.split("/"):
        if not re.fullmatch(r"[A-Za-z0-9_.~-]+", part) or part.endswith("."):
            raise ValueError(f"Invalid Report path {path!r}")
        if part.split(".")[0].upper() in WINDOWS_DEVICES:
            raise ValueError(f"Reserved Report path {path!r}")


WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                   *(f"LPT{i}" for i in range(1, 10))}


class _SectionIds(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.duplicates: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name == "id" and value is not None and value != "":
                if value in self.ids:
                    self.duplicates.add(value)
                self.ids.add(value)


class EvidenceIndex:
    """A single run's destinations, keyed independently of headings and page names."""

    def __init__(self, entries: list[Evidence]) -> None:
        self._entries: dict[str, Evidence] = {}
        for entry in entries:
            if not entry.key or entry.key in self._entries:
                raise ValueError(f"Missing or duplicate evidence key {entry.key!r}")
            path, marker, section = entry.destination.partition("#")
            _check_path(path)
            if marker == "#" and not re.fullmatch(r"[A-Za-z0-9_.:~-]+", section):
                raise ValueError(f"Invalid Report section {section!r}")
            for companion in entry.companions:
                _check_path(companion)
            self._entries[entry.key] = entry

    def _entry(self, key: str) -> Evidence:
        if key not in self._entries:
            raise ValueError(f"Missing required evidence {key!r}")
        return self._entries[key]

    def label(self, key: str) -> str:
        """The saved Evidence label, falling back to its key for unnamed entries."""
        label = self._entry(key).label
        if not label:
            return key
        return label

    def href(self, page: str, key: str) -> str:
        """The link from a page to this Citation's current destination."""
        _check_path(page)
        path, marker, section = self._entry(key).destination.partition("#")
        relative = PurePosixPath(path).relative_to(PurePosixPath(page).parent, walk_up=True)
        return f"{relative.as_posix()}{marker}{section}"

    def required(self, roots: list[str]) -> dict[str, Evidence]:
        """Collect direct and indirect evidence, rejecting cycles before any copy."""
        dependencies = TopologicalSorter()
        pending = roots.copy()
        seen = {}
        while pending:
            key = pending.pop()
            if key in seen:
                continue
            entry = self._entry(key)
            seen[key] = entry
            dependencies.add(key, *entry.requires)
            pending.extend(entry.requires)
        dependencies.prepare()
        return seen

    def _sections_by_file(self, roots: list[str]) -> dict[str, set[str]]:
        sections: dict[str, set[str]] = {}
        for entry in self.required(roots).values():
            path, _, section = entry.destination.partition("#")
            sections.setdefault(path, set())
            if section:
                sections[path].add(section)
            for companion in entry.companions:
                sections.setdefault(companion, set())
        return sections

    def files(self, roots: list[str]) -> list[str]:
        """Each file needed for the selected claims, once."""
        return list(self._sections_by_file(roots))

    def verify(self, folder: Path, roots: list[str]) -> None:
        """Check every selected file and section before publishing the Report."""
        folder = folder.resolve()
        for path, sections in self._sections_by_file(roots).items():
            file = (folder / path).resolve()
            if file != folder / path or not file.is_file():
                raise ValueError(f"Missing or escaping Report evidence {path!r}")
            if sections:
                parser = _SectionIds()
                parser.feed(file.read_text(encoding="utf-8"))
                parser.close()
                for section in sections:
                    if section not in parser.ids or section in parser.duplicates:
                        raise ValueError(f"Missing or duplicate section {path}#{section}")
