"""Writes docs/LICENCES.md from what is really installed. Run with the default environment's Python."""

from __future__ import annotations

import json
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def named(d: metadata.Distribution) -> str:
    m = d.metadata
    if m.get("License-Expression"):
        return m["License-Expression"]
    kinds = [c.split("::")[-1].strip() for c in m.get_all("Classifier", []) if c.startswith("License ::") and "OSI Approved" != c.split("::")[-1].strip()]
    text = (m.get("License") or "").strip().splitlines()
    return ", ".join(kinds) or (text[0][:80] if text else "see the package")


def main() -> None:
    rows: dict[str, tuple[str, str]] = {}
    for d in metadata.distributions():
        rows[d.metadata["Name"].lower()] = (d.version, named(d))
    for f in (Path(sys.prefix) / "conda-meta").glob("*.json"):
        j = json.loads(f.read_text())
        rows.setdefault(j["name"].lower(), (j["version"], j.get("license") or "see the package"))
    web: dict[str, tuple[str, str]] = {}
    wanted = [d for p in ("apps/web", "packages/engine") for d in json.loads((ROOT / p / "package.json").read_text())["dependencies"] if not d.startswith("@cortexa/")]
    for name in wanted:
        for base in ("apps/web", "packages/engine"):
            f = ROOT / base / "node_modules" / name / "package.json"
            if f.exists():
                j = json.loads(f.read_text())
                web[name] = (j["version"], j.get("license", "see the package"))
    lines = ["# Licences of the software inside Cortexa", "", "Written by `tools/licences.py`. The sources and licences of maps, heights and positions are shown in the program under",
             "Settings, Sources and licences, and are kept in `catalogue/`.", "", "## Interface", "", "| Package | Version | Licence |", "|---|---|---|"]
    lines += [f"| {n} | {v} | {lic} |" for n, (v, lic) in sorted(web.items())]
    lines += ["", "## Server and calculations", "", "| Package | Version | Licence |", "|---|---|---|"]
    lines += [f"| {n} | {v} | {lic.replace('|', '/')} |" for n, (v, lic) in sorted(rows.items())]
    (ROOT / "docs" / "LICENCES.md").write_text("\n".join(lines) + "\n")
    print(len(web) + len(rows), "packages")
    print(sorted({lic for _, lic in rows.values() if "GPL" in lic}))


if __name__ == "__main__":
    main()
