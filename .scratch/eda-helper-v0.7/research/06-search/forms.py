"""How a column counts: as a line, past a place, short of one, the root of either, or above a place.

A place is a value of the column. `PLACES` are the shares of Training's rows a scan tries first; `settled` then moves
the place to where the rows put it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

KINDS = ("past", "root past", "short", "root short", "above")
PLACES = tuple(range(10, 100, 10))


@dataclass(frozen=True)
class Form:
    kind: str = "line"
    place: float = 0.0

    def drawn(self, values: np.ndarray) -> np.ndarray:
        if self.kind == "line":
            return values
        if self.kind == "above":
            return (values > self.place).astype(float)
        far = (
            np.maximum(values - self.place, 0)
            if "past" in self.kind
            else np.maximum(self.place - values, 0)
        )
        return np.sqrt(far) if self.kind.startswith("root") else far

    def says(self, of: str, share: float | None = None) -> str:
        at = f"{self.place:.4g}" + ("" if share is None else f" (its {share:.0f}th percentile)")
        words = {
            "line": "{of}",
            "past": "what {of} is past {at}",
            "root past": "the root of what {of} is past {at}",
            "short": "what {of} is short of {at}",
            "root short": "the root of what {of} is short of {at}",
            "above": "whether {of} is above {at}",
        }
        return words[self.kind].format(of=of, at=at)


def offered(
    values: np.ndarray, shares=None, line: bool = True
) -> tuple[list[Form], np.ndarray]:
    """Every form of a column at each of `shares` of its rows, and each one drawn: a column a form."""
    shares = PLACES if shares is None else shares
    places = np.unique(np.percentile(values, shares))
    places = places[(places > values.min()) & (places < values.max())]
    found = ([Form()] if line else []) + [
        Form(kind, float(place)) for kind in KINDS for place in places
    ]
    far = values[:, None] - places[None, :]
    past, short = np.maximum(far, 0), np.maximum(-far, 0)
    drawn = [values[:, None]] if line else []
    return found, np.concatenate(
        [*drawn, past, np.sqrt(past), short, np.sqrt(short), (far > 0).astype(float)], axis=1
    )
