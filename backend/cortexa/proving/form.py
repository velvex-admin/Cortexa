"""The form on which an invention is described: its groups, its fields, and what each may be."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from cortexa.core.errors import CortexaError


@dataclass(frozen=True, slots=True)
class Option:
    id: str
    name: str
    about: str = ""
    part: str = ""  # the entry of the register it stands for: its readiness counts


@dataclass(frozen=True, slots=True)
class Field:
    id: str
    group: str
    name: str
    unit: str = ""
    low: float | None = None
    high: float | None = None
    options: tuple[Option, ...] = ()
    start: Any = None  # what a new invention begins with
    basis: str = ""  # where that comes from: published, measured, estimate
    source: str = ""
    about: str = ""
    only: tuple[str, tuple[str, ...]] | None = None  # shown and needed only when another field has one of these values
    optional: bool = False
    register: str = ""  # the figure of real hardware in the register that this field takes over
    scale: float = 1.0  # register value times this gives the field's unit


@dataclass(frozen=True, slots=True)
class Kind:
    id: str
    name: str
    about: str
    groups: tuple[tuple[str, str, str], ...]  # id, name, what it is
    fields: tuple[Field, ...]
    models: tuple[str, ...] = field(default_factory=tuple)  # real hardware it can start from and is compared with
    article: str = "a"
    aim: tuple[str, ...] = ()  # fields that say what it must do; a real one that is compared takes them over

    def get(self, id: str) -> Field:
        return next(f for f in self.fields if f.id == id)

    def shown(self, values: dict[str, Any]) -> list[Field]:
        return [f for f in self.fields if f.only is None or values.get(f.only[0]) in f.only[1]]

    def begin(self) -> dict[str, Any]:
        return {f.id: f.start for f in self.fields if f.start is not None}

    def missing(self, values: dict[str, Any]) -> list[Field]:
        return [f for f in self.shown(values) if not f.optional and values.get(f.id) in (None, "")]

    def clean(self, values: dict[str, Any]) -> dict[str, Any]:
        """Only known fields, each within what it can be."""
        out: dict[str, Any] = {}
        for f in self.fields:
            v = values.get(f.id)
            if v is None or v == "":
                continue
            if f.options:
                if v not in {o.id for o in f.options}:
                    raise CortexaError(f"“{v}” is not a choice for {f.name.lower()}.")
            elif f.unit != "text":
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    raise CortexaError(f"{f.name}: a number is needed.") from None
                if v != v or (f.low is not None and v < f.low) or (f.high is not None and v > f.high):
                    raise CortexaError(f"{f.name} must lie between {f.low:g} and {f.high:g} {f.unit}.".replace("  ", " "))
            else:
                v = str(v).strip()[:2000]
            out[f.id] = v
        return out

    def as_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "about": self.about, "models": list(self.models), "article": self.article,
                "groups": [{"id": g, "name": n, "about": a} for g, n, a in self.groups],
                "fields": [{k: v for k, v in asdict(f).items() if k not in ("register", "scale")} for f in self.fields]}


PLACE = (
    Field("body", "aim", "World", options=(Option("mars", "Mars"), Option("moon", "Moon")), start="mars"),
    Field("place", "aim", "Place", unit="text", start="Jezero"),
    Field("lat", "aim", "Latitude", "°", -90, 90, start=18.4446, basis="published", source="Landing place of Perseverance"),
    Field("lon", "aim", "Longitude", "°", -180, 180, start=77.4508, basis="published", source="Landing place of Perseverance"),
)
