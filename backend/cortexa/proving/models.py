"""Real hardware written in the terms of an invention, with the figures of the register. What is not published is left out, never guessed."""

from __future__ import annotations

from typing import Any

from cortexa.industry.register import register
from cortexa.proving.form import Kind
from cortexa.proving.judges import judge


def _figures(model: str) -> dict[str, Any]:
    return {k: f for k, f in register().get(model).get("figures", {}).items() if f.get("value") is not None}


def begin(kind: Kind, model: str = "") -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Values, where each comes from, and the fields for which nothing is published."""
    values = kind.begin()
    origins: dict[str, Any] = {f.id: {"basis": f.basis, "source": f.source} for f in kind.fields if f.start is not None and f.basis}
    unknown: list[str] = []
    if not model:
        return values, origins, unknown
    name, figures, words = register().get(model)["name"], _figures(model), judge(kind.id).WORDS[model]
    for f in kind.fields:
        if f.id in words:
            values[f.id] = words[f.id]
            origins[f.id] = {"basis": "published", "source": name, "entry": model}
        elif f.register and f.register in figures:
            values[f.id] = round(figures[f.register]["value"] * f.scale, 4)
            origins[f.id] = {"basis": figures[f.register]["basis"], "source": name, "entry": model}
        elif f.register:
            values.pop(f.id, None)
            origins.pop(f.id, None)
            unknown.append(f.id)
        elif f.id not in kind.aim:
            unknown.append(f.id)
            if f.id in origins:  # the usual value stays, and says that it is not that of the real thing
                origins[f.id] = {"basis": "estimate", "source": f"Not published for {name}. Usual value: {f.source}"}
    return values, origins, unknown


def beside(kind: Kind, model: str, own: dict[str, Any]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    """A real thing that does the task of the owner's invention: its values, the checks that cannot be made, and why."""
    values, _, unknown = begin(kind, model)
    values |= {k: own[k] for k in kind.aim if k in own}
    values, leave, said = judge(kind.id).beside(values, unknown, own, {k: f["value"] for k, f in _figures(model).items()})
    lacks = [f for f in kind.missing(values)]
    if lacks:
        said = [*said, "not published: " + ", ".join(f.name.lower() for f in lacks)]
    return values, leave, said
