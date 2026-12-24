"""Where a value came from (decision D-19).

Five classes are stored; three plain words are shown.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Class = Literal["measured", "calculated", "inferred", "interpolated", "approximated"]
Label = Literal["Real", "Calculated", "Illustrative"]

# weakest last: a derived value takes the weakest class in its chain
ORDER: tuple[Class, ...] = ("measured", "interpolated", "calculated", "inferred", "approximated")

LABELS: dict[str, Label] = {
    "measured": "Real",
    "interpolated": "Calculated",
    "calculated": "Calculated",
    "inferred": "Calculated",
    "approximated": "Illustrative",
}


def weakest(*classes: Class) -> Class:
    return max(classes, key=ORDER.index)


@dataclass(slots=True)
class Quantity:
    """One value with everything needed to trace it."""

    key: str
    name: str
    value: Any
    unit: str
    cls: Class
    source: str
    text: str = ""  # what it means here, in plain words
    uncertainty: str = "not stated by source"
    valid_for: str = ""
    conditions: str = ""
    status: str = "current"
    series: dict[str, Any] | None = None  # its course through a day, or all around

    @property
    def label(self) -> Label:
        return LABELS[self.cls]

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["class"] = d.pop("cls")
        d["label"] = self.label
        return d


@dataclass(slots=True)
class Snapshot:
    body: str
    location: dict[str, float]
    time: str
    quantities: list[Quantity] = field(default_factory=list)

    def get(self, key: str) -> Quantity | None:
        return next((q for q in self.quantities if q.key == key), None)

    def as_dict(self) -> dict[str, Any]:
        return {
            "body": self.body,
            "location": self.location,
            "time": self.time,
            "quantities": [q.as_dict() for q in self.quantities],
        }
