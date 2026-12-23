"""The data catalogue (D-18): every image, map, kernel and name list Cortexa may show.

Nothing without an entry here is fetched or displayed.
"""

from __future__ import annotations

import json
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

from cortexa.core.errors import NotFound
from cortexa.core.settings import PROGRAM_ROOT

FOLDER = PROGRAM_ROOT / "catalogue"
REQUIRED = ("id", "kind", "title", "publisher", "landing", "licence", "attribution", "product_type", "retrieved")
PRODUCT_TYPES = {
    "measured mosaic": "measured",
    "processed composite": "measured",
    "measured data": "measured",
    "model data": "calculated",
    "synthetic or false colour": "approximated",
    "interpolated or modelled": "interpolated",
    "artistic": "approximated",
    "scanned material": "approximated",  # real somewhere, but not a record of this place
}


_noting = threading.Lock()


@lru_cache
def entries() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for file in sorted(FOLDER.glob("*.json")):
        for e in json.loads(file.read_text())["entries"]:
            missing = [k for k in REQUIRED if not e.get(k)]
            if missing:
                raise ValueError(f"{file.name}: {e.get('id')} lacks {', '.join(missing)}")
            if e["product_type"] not in PRODUCT_TYPES:
                raise ValueError(f"{e['id']}: unknown product type {e['product_type']}")
            if e["id"] in out:
                raise ValueError(f"{e['id']} appears twice")
            out[e["id"]] = e
    return out


def entry(id: str) -> dict[str, Any]:
    try:
        return entries()[id]
    except KeyError:
        raise NotFound(f"“{id}” is not in the data catalogue.") from None


def of_kind(kind: str) -> list[dict[str, Any]]:
    return [e for e in entries().values() if e["kind"] == kind]


def provenance(id: str) -> str:
    return PRODUCT_TYPES[entry(id)["product_type"]]


def manifest_path(datasets: Path) -> Path:
    return datasets / "installed.json"


def installed(datasets: Path) -> dict[str, Any]:
    try:
        return json.loads(manifest_path(datasets).read_text())
    except (OSError, ValueError):
        return {}


def note_installed(datasets: Path, id: str, **data: Any) -> None:
    with _noting:  # several downloads end side by side
        current = installed(datasets)
        current[id] = data
        tmp = manifest_path(datasets).with_suffix(".part")
        tmp.write_text(json.dumps(current, indent=1, sort_keys=True))
        tmp.replace(manifest_path(datasets))
