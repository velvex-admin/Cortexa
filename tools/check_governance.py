"""The project's own rules, checked by machine (D-44).

1. Every direct dependency has a decision record, and no entry is left over from one that is gone.
2. docs/DECISIONS.md lists every decision record. `--write` renews it.
3. No scientific data, user data or keys are tracked by Git.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_LARGE = {"pixi.lock", "pnpm-lock.yaml"}
LARGEST = 6_000_000
FORBIDDEN = re.compile(r"\.(bsp|bpc|tpc|tls|sqlite|db|pem|key|env|frd|vtu)$|(^|/)CortexaData")


def dependencies() -> set[str]:
    out: set[str] = set()
    pixi = tomllib.loads((ROOT / "pixi.toml").read_text())
    for feature in pixi["feature"].values():
        out |= set(feature.get("dependencies", {})) | set(feature.get("pypi-dependencies", {}))
    for name in ("package.json", "apps/web/package.json", "packages/engine/package.json"):
        p = json.loads((ROOT / name).read_text())
        out |= {d for k in ("dependencies", "devDependencies") for d in p.get(k, {}) if not d.startswith("@cortexa/")}
    return out


def index() -> str:
    lines = ["# Decisions", "", "Written by `tools/check_governance.py --write`. Newer records supersede older ones where they say so.", "",
             "| No. | Decision | Approved by the owner |", "|---|---|---|"]
    for f in sorted((ROOT / "docs" / "decisions").glob("D-*.md")):
        text = f.read_text()
        title = text.splitlines()[0].split(" ", 2)[2]
        approved = re.search(r"Approved by owner: ([a-z]+)", text)
        lines.append(f"| [{f.stem}](decisions/{f.name}) | {title} | {approved[1] if approved else 'not stated'} |")
    return "\n".join(lines) + "\n"


def problems() -> list[str]:
    out = []
    reasons = {k: v for k, v in json.loads((ROOT / "docs" / "dependencies.json").read_text()).items() if k != "_"}
    have = dependencies()
    out += [f"{d} has no decision record; add one and name it in docs/dependencies.json" for d in sorted(have - set(reasons))]
    out += [f"{d} is in docs/dependencies.json but no longer used" for d in sorted(set(reasons) - have)]
    out += [f"{d} points to {r}, which does not exist" for d, r in reasons.items() if not (ROOT / "docs" / "decisions" / f"{r}.md").exists()]
    if not (ROOT / "docs" / "DECISIONS.md").exists() or (ROOT / "docs" / "DECISIONS.md").read_text() != index():
        out.append("docs/DECISIONS.md is out of date; run tools/check_governance.py --write")
    for name in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines():
        f = ROOT / name
        if FORBIDDEN.search(name):
            out.append(f"{name} must not be in the repository")
        elif f.is_file() and f.stat().st_size > LARGEST and f.name not in ALLOWED_LARGE:
            out.append(f"{name} is {f.stat().st_size / 1e6:.0f} MB; data does not belong in the repository")
    return out


if __name__ == "__main__":
    if "--write" in sys.argv:
        (ROOT / "docs" / "DECISIONS.md").write_text(index())
    found = problems()
    print("\n".join(found) or "The project's rules are kept.")
    sys.exit(1 if found else 0)
