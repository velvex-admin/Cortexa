"""Stress in a pressurised tank, by finite elements (CalculiX), refined until the answer stops moving.

The tank is a cylinder with half-ball ends. It is the same all the way round and mirrored about its middle,
so a thin slice from the axis outwards describes all of it. The mesh is a plain grid laid along the wall.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.workers.harness import Job, Refused, main

ENOUGH = 0.02  # the highest stress may still move by this share between the last two meshes


def wall(i: dict[str, Any], through: int, stretch: int) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Nodes (r, z) of 8-node squares: `through` across the wall, `stretch` along it. Middle nodes are left as NaN."""
    a, t = i["radius_m"], i["wall_m"]
    nt, ns = 2 * through + 1, 2 * stretch + 1
    if i["shape"] == "lame":
        u, v = np.meshgrid(np.linspace(0, 1, nt), np.linspace(0, 1, ns))
        return np.stack([a + u * t, v * i["length_m"]], -1), np.ones((ns, nt), bool), nt, ns
    straight = max(0.0, i["length_m"] / 2 - a)
    arc = math.pi / 2 * (a + t / 2)
    # finer where cylinder and ball meet, because the wall bends there
    band = 2.5 * math.sqrt((a + t / 2) * t)
    s = np.linspace(0, 1, 4001) * (straight + arc)
    density = 1 + 5 * np.exp(-(((s - straight) / band) ** 2))
    walk = np.concatenate([[0], np.cumsum((density[1:] + density[:-1]) / 2)])
    along = np.interp(np.linspace(0, walk[-1], stretch + 1), walk, s)
    if straight > 0:  # one line of nodes exactly on the joint
        along[1 + np.argmin(abs(along[1:-1] - straight))] = straight
    fine = np.empty(ns)
    fine[::2], fine[1::2] = along, (along[1:] + along[:-1]) / 2
    grid = np.empty((ns, nt, 2))
    for k, x in enumerate(fine):
        for j in range(nt):
            r = a + t * j / (nt - 1)
            if x <= straight:
                grid[k, j] = r, x
            else:
                angle = (x - straight) / arc * math.pi / 2
                grid[k, j] = r * math.cos(angle), straight + r * math.sin(angle)
    grid[-1, :, 0] = 0.0
    return grid, np.ones((ns, nt), bool), nt, ns


def deck(i: dict[str, Any], through: int, stretch: int) -> tuple[str, np.ndarray, int, int]:
    grid, _, nt, ns = wall(i, through, stretch)

    def number(k: int, j: int) -> int:
        return k * nt + j + 1

    used, elements = set(), []
    for e in range(stretch):
        for j in range(through):
            k, m = 2 * e, 2 * j
            corners = [(k, m), (k, m + 2), (k + 2, m + 2), (k + 2, m), (k, m + 1), (k + 1, m + 2), (k + 2, m + 1), (k + 1, m)]
            elements.append([number(*c) for c in corners])
            used.update(elements[-1])
    lines = ["*NODE, NSET=ALL"]
    lines += [f"{number(k, j)}, {grid[k, j, 0]:.9e}, {grid[k, j, 1]:.9e}, 0" for k in range(ns) for j in range(nt) if number(k, j) in used]
    lines.append("*ELEMENT, TYPE=CAX8R, ELSET=WALL")
    lines += [f"{n + 1}, " + ", ".join(map(str, e)) for n, e in enumerate(elements)]
    middle = [number(0, j) for j in range(nt)]
    tip = [number(ns - 1, j) for j in range(nt)]
    lines += ["*NSET, NSET=MIDDLE", *[f"{n}," for n in middle], "*NSET, NSET=TIP", *[f"{n}," for n in tip]]
    lines += ["*MATERIAL, NAME=METAL", "*ELASTIC", f"{i['youngs']:.6e}, {i['poisson']}", "*SOLID SECTION, ELSET=WALL, MATERIAL=METAL",
              "*BOUNDARY", "MIDDLE, 2, 2", "TIP, 2, 2" if i["shape"] == "lame" else "TIP, 1, 1", "*STEP", "*STATIC", "*DLOAD"]
    # side 4 of the innermost elements faces the inside
    lines += [f"{e * through + 1}, P4, {i['pressure_pa']:.6e}" for e in range(stretch)]
    lines += ["*NODE FILE, OUTPUT=2D", "U", "*EL FILE, OUTPUT=2D", "S", "*END STEP", ""]
    return "\n".join(lines), grid, nt, ns


def read(frd: Path) -> dict[str, dict[int, list[float]]]:
    out: dict[str, dict[int, list[float]]] = {}
    block: dict[int, list[float]] | None = None
    for line in frd.read_text().splitlines():
        if line.startswith(" -4"):
            block = out.setdefault(line[5:13].strip(), {})
        elif line.startswith(" -3"):
            block = None
        elif line.startswith(" -1") and block is not None:
            block[int(line[3:13])] = [float(line[c:c + 12]) for c in range(13, len(line.rstrip()), 12)]
    return out


def solve(job: Job, i: dict[str, Any], level: int, through: int, stretch: int) -> dict[str, Any]:
    text, grid, nt, ns = deck(i, through, stretch)
    folder = job.folder / f"mesh{level}"
    folder.mkdir()
    (folder / "tank.inp").write_text(text)
    p = subprocess.run([os.environ["CCX"], "-i", "tank"], cwd=folder, capture_output=True, text=True, timeout=600)
    (folder / "solver.log").write_text(p.stdout[-20000:] + p.stderr[-5000:])
    frd = folder / "tank.frd"
    if "Job finished" not in p.stdout or not frd.exists():
        raise Refused("numerical_instability", "The solver stopped before it had an answer.")
    got = read(frd)
    if "STRESS" not in got or "DISP" not in got:
        raise Refused("unclassified_failure", "The solver gave no stresses.")
    vm = np.full((ns, nt), np.nan)
    hoop, move = vm.copy(), np.full((ns, nt, 2), np.nan)
    for n, (sr, sz, sh, rz, zh, hr) in ((n, v[:6]) for n, v in got["STRESS"].items()):
        k, j = divmod(n - 1, nt)
        vm[k, j] = math.sqrt(((sr - sz) ** 2 + (sz - sh) ** 2 + (sh - sr) ** 2) / 2 + 3 * (rz**2 + zh**2 + hr**2))
        hoop[k, j] = sh
    for n, v in got["DISP"].items():
        k, j = divmod(n - 1, nt)
        move[k, j] = v[:2]
    if not np.isfinite(vm[::2, ::2]).all() or np.nanmax(vm) > 1e15:
        raise Refused("numerical_instability", "The numbers ran away.")
    if level == 0:
        (job.outputs / "tank.inp").write_text(text)
    return {"vm": vm, "hoop": hoop, "move": move, "grid": grid, "elements": through * stretch, "nodes": int(np.isfinite(vm).sum()),
            "peak": float(np.nanmax(vm))}


def ball(i: dict[str, Any]) -> bool:
    return i["shape"] == "tank" and i["length_m"] <= 2.0001 * i["radius_m"]


def by_hand(i: dict[str, Any]) -> dict[str, float] | None:
    """Lamé's exact stresses at the inside: of a hollow ball, or of a long thick cylinder. A short cylinder has no such formula."""
    a, b, p = i["radius_m"], i["radius_m"] + i["wall_m"], i["pressure_pa"]
    if ball(i):
        k = p * a**3 / (b**3 - a**3)
        return {"hoop": k * (1 + b**3 / a**3 / 2), "mises": k * 1.5 * b**3 / a**3}
    if i["shape"] == "tank" and i["length_m"] <= 2 * a + 8 * math.sqrt(b * i["wall_m"]):
        return None
    k = p * a * a / (b * b - a * a)
    hoop, radial = k * (1 + b * b / a / a), k * (1 - b * b / a / a)
    axial = 2 * i["poisson"] * k if i["shape"] == "lame" else k
    return {"hoop": hoop, "mises": math.sqrt(((hoop - radial) ** 2 + (radial - axial) ** 2 + (axial - hoop) ** 2) / 2)}


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    t, a = i["wall_m"], i["radius_m"]
    length = i["length_m"] if i["shape"] == "lame" else max(0.0, i["length_m"] / 2 - a) + math.pi / 2 * a
    levels = []
    last = None
    for level, through in enumerate((2, 3, 5, 8)):
        stretch = int(min(900, max(10 * through, length / t * through / 3)))
        job.progress(0.1 + 0.2 * level, f"Dividing the wall into {through * stretch:,} pieces")
        now = solve(job, i, level, through, stretch)
        change = abs(now["peak"] / last["peak"] - 1) if last else None
        levels.append({"elements": now["elements"], "nodes": now["nodes"], "peak": now["peak"], "change": change})
        last = now
        if change is not None and change < ENOUGH / 4:
            break
    assert last
    settled = levels[-1]["change"] is not None and levels[-1]["change"] < ENOUGH
    hand = by_hand(i)
    middle = {"hoop": float(last["hoop"][0, 0]), "mises": float(last["vm"][0, 0])}
    off = middle["hoop"] / hand["hoop"] - 1 if hand else 0.0
    version = subprocess.run([os.environ["CCX"], "-v"], capture_output=True, text=True).stdout.strip().removeprefix("This is ").strip()
    common = {"solver": f"CalculiX ({version})", "mesh": {"levels": len(levels), **levels[-1]}, "levels": levels}
    if i["shape"] == "lame":
        assert hand
        return {**common, "converged": settled, "check": {
            "name": "Thick cylinder under pressure", "source": "Lamé, exact", "got": middle["hoop"], "expected": hand["hoop"], "error": abs(off),
            "tolerance": 0.01, "ok": settled and abs(off) < 0.01}}
    if not settled:
        raise Refused("not_converged", "Finer and finer divisions kept giving different answers, so there is no result.", **common)
    if abs(off) > 0.03:
        raise Refused("unvalidated_approximation", f"The middle of the wall disagrees with the hand calculation by {abs(off) * 100:.0f}%.", **common)
    allowed = i["yield"] / i["safety_factor"]
    holds = last["peak"] <= allowed
    reached = i["yield"] / last["peak"]
    grow = float(last["move"][0, 0, 0]) * 2
    skin = slice(None, None, 2)
    (job.outputs / "stress.json").write_text(json.dumps({
        "r": np.round(last["grid"][skin, :, 0][:, skin], 5).tolist(), "z": np.round(last["grid"][skin, :, 1][:, skin], 5).tolist(),
        "mises": np.round(last["vm"][skin, :][:, skin] / 1e6, 3).tolist(), "allowed": allowed / 1e6, "yield": i["yield"] / 1e6,
    }))
    job.progress(0.97, "Writing it down")
    where = int(np.nanargmax(np.nanmax(last["vm"], axis=1)))
    straight = max(0.0, i["length_m"] / 2 - a)
    z = float(last["grid"][where, 0, 1])
    spot = "at the inside of the ball" if straight <= 0 else "in the round ends" if z > straight + 0.3 * a else "where the round ends begin" if z > straight - 2.5 * math.sqrt(a * t) and straight > 0 else "along the straight wall"
    return {
        **common, "converged": True, "outcome": "within_limits" if holds else "exceeds_limit",
        "summary": (f"Holds, with {reached:.1f} times the strength it needs" if holds else
                    f"Would burst or bend for good: it reaches {last['peak'] / 1e6:,.0f} MPa, {spot}, and only {allowed / 1e6:,.0f} MPa is allowed"
                    if last["peak"] > i["yield"] else f"Too close to the limit: only {reached:.2f} times the strength it needs, and you asked for {i['safety_factor']:g}"),
        "headline": {"peak_stress": last["peak"], "allowed": allowed, "safety": reached, "stress": middle["mises"], **({"expected": hand["mises"]} if hand else {}), "growth": grow},
    }


if __name__ == "__main__":
    main(work)
