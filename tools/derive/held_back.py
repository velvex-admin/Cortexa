"""What the makers of rockets hold back: the difference between the calculated payload and the published one, under the makers' own conditions.

    PYTHONPATH=backend python tools/derive/held_back.py            # writes backend/cortexa/flight/held_back.json

For every rocket the heaviest payload is calculated for the orbit, from the place and with the landing for which its makers state theirs
(`UNDER` for low orbits and `FAR` for high ones, after the notes in the register). Where the calculation carries more, the difference is
written down as mass that rides on the last stage: reserves of propellant, adapters, and what is not known of the stages. It is a
correction to a published figure, no physics.

Which figure counts: the one for the transfer orbit or the way to the Moon, because there the propellant decides; for low orbits many makers
state what the structure or the adapter bears. Where only a low orbit is published, half of its difference is taken: that is the middle of
what the rockets with both figures show. Tested against a third published figure (Vulcan, Ariane 62 and 64, LVM3; Sun-synchronous orbit
and the way to the Moon): without the correction the calculation lay 3 to 64 % too high, 27 % on average; with it between 27 % too low
and 21 % too high, 16 % on average.
"""

from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

from cortexa.flight import recover
from cortexa.flight.ascent import Goal, Pad, most
from cortexa.flight.vehicle import from_register
from cortexa.industry.register import register

OUT = Path(__file__).parents[2] / "backend/cortexa/flight/held_back.json"
KSC, BAIKONUR, PLESETSK, KOUROU, WENCHANG, JIUQUAN = (28.6, -80.6), (45.92, 63.34), (62.93, 40.45), (5.24, -52.77), (19.61, 110.95), (40.96, 100.29)
# rocket: place, height km, inclination, figure, first stage that lands ("sea") or None, how the condition is known
UNDER: dict[str, tuple[tuple[float, float], float, float, str, str | None, str]] = {
    "falcon-9": (KSC, 200, 28.6, "payload_leo_kg", None, "no orbit stated: 200 km due east"),
    "falcon-heavy": (KSC, 200, 28.6, "payload_leo_kg", None, "no orbit stated: 200 km due east"),
    "new-glenn": (KSC, 200, 28.6, "payload_leo_reused_kg", "sea", "first stage lands; no orbit stated: 200 km due east"),
    "vulcan-vc6": (KSC, 200, 28.7, "payload_leo_kg", None, "200 km at 28.7 degrees"),
    "atlas-v-n22": (KSC, 407, 51.6, "payload_leo_kg", None, "407 km at 51.6 degrees"),
    "electron": ((-39.26, 177.86), 200, 39.3, "payload_leo_kg", None, "no orbit stated: 200 km due east"),
    "firefly-alpha": (KSC, 300, 28.6, "payload_leo_kg", None, "300 km"),
    "long-march-2f": (JIUQUAN, 300, 42.0, "payload_leo_kg", None, "the first orbit of a Shenzhou; its height is rounded"),
    "long-march-5b": (WENCHANG, 300, 42.0, "payload_leo_kg", None, "200 by 400 km, taken as 300 km"),
    "long-march-7": (WENCHANG, 300, 42.0, "payload_leo_kg", None, "no orbit stated: that of a Tianzhou"),
    "long-march-10a": (WENCHANG, 300, 42.0, "payload_leo_kg", None, "no orbit stated: that of the station's ships"),
    "ariane-62": (KOUROU, 300, 6.0, "payload_leo_kg", None, "no orbit stated: 300 km due east"),
    "ariane-64": (KOUROU, 300, 6.0, "payload_leo_kg", None, "no orbit stated: 300 km due east"),
    "vega-c": (KOUROU, 300, 6.0, "payload_leo_kg", None, "no orbit stated: 300 km due east"),
    "h3-24l": ((30.4, 130.97), 400, 51.6, "payload_leo_kg", None, "the orbit of the space station"),
    "lvm3": ((13.72, 80.23), 600, 13.8, "payload_leo_kg", None, "600 km"),
    "soyuz-2-1b": (BAIKONUR, 240, 51.6, "payload_leo_kg", None, "240 km from Baikonur"),
    "soyuz-2-1a": (BAIKONUR, 240, 51.6, "payload_leo_kg", None, "240 km from Baikonur"),
    "angara-a5": (PLESETSK, 200, 63.1, "payload_leo_kg", None, "200 km at 63.1 degrees"),
    "zhuque-3": (JIUQUAN, 450, 41.0, "payload_leo_kg", None, "450 km, first stage used up"),
    "soyuz-5": (BAIKONUR, 200, 51.6, "payload_leo_kg", None, "no orbit stated: 200 km"),
    "proton-m": (BAIKONUR, 180, 51.6, "payload_leo_kg", None, "180 km"),
}


TRANSFER = 35786e3  # the far point above the ground, m
FAR: dict[str, tuple[tuple[float, float], str, float, str | None]] = {
    "falcon-9": (KSC, "payload_gto_kg", TRANSFER, None), "falcon-heavy": (KSC, "payload_gto_kg", TRANSFER, None), "vulcan-vc6": (KSC, "payload_gto_kg", TRANSFER, None),
    "ariane-62": (KOUROU, "payload_gto_kg", TRANSFER, None), "ariane-64": (KOUROU, "payload_gto_kg", TRANSFER, None),
    "h3-24l": ((30.4, 130.97), "payload_gto_kg", TRANSFER, None), "lvm3": ((13.72, 80.23), "payload_gto_kg", TRANSFER, None), "proton-m": (BAIKONUR, "payload_gto_kg", TRANSFER, None),
    "soyuz-5": (BAIKONUR, "payload_gto_kg", TRANSFER, None), "long-march-5": (WENCHANG, "payload_gto_kg", TRANSFER, None)}
# Left out: New Glenn, because its published figures contradict each other: 13.6 t to the transfer orbit, and a lander of 21 t that it is to send to the
# Moon; for it the low orbit counts; Saturn V, whose masses were measured; SLS and Long March 10, whose upper stages are too weak for the direct climb used here (their flights to the
# Moon agree with the published payload within a few per cent); Starship, whose payload nobody has shown yet.


def heaviest(id: str, at: tuple[float, float], goal: Goal, key: str, lands: str | None) -> tuple[float, float]:
    """The calculated payload and the published one."""
    r = register()
    e = r.get(id)
    engines = {b["id"]: b for b in r.entries.values() if b["kind"] == "engine"}
    said = float(e["figures"][key]["value"])
    v, pad = from_register(e, engines, said), Pad("earth", *at, 5.0)
    if not lands:
        return most(v, pad, goal, first=said)[0], said
    plans = [recover.Plan(0, float(e["figures"]["diameter_m"]["value"]), "sea", recover.usual(v.stages[0]))]
    load, last = said, None
    for _ in range(8):
        c = recover.climb(v.carrying(load), pad, goal, plans)[0]
        if abs(c.margin_kg) < 0.004 * load:
            break
        step = 0.75 if last is None else (load - last[0]) / max(last[1] - c.margin_kg, 1.0)
        last, load = (load, c.margin_kg), load + min(max(step, 0.3), 1.2) * c.margin_kg
    return load, said


def one(id: str) -> tuple[str, dict[str, object]]:
    if id in FAR:
        at, key, far, lands = FAR[id]
        best, said = heaviest(id, at, Goal(200e3, None, apoapsis=far), key, lands)
        return id, {"calculated_kg": round(best), "published_kg": said, "held_kg": round(max(best - said, 0.0)), "figure": key, "under": "the transfer orbit"}
    at, height, tilt, key, lands, how = UNDER[id]
    best, said = heaviest(id, at, Goal(height * 1e3, tilt if tilt > at[0] + 0.2 else None), key, lands)
    return id, {"calculated_kg": round(best), "published_kg": said, "held_kg": round(max(best - said, 0.0) / 2), "figure": key, "under": how + "; half of the difference"}


if __name__ == "__main__":
    names = sys.argv[1:] or list({**UNDER, **FAR})
    with Pool(4) as pool:
        out = {}
        for id, x in pool.imap_unordered(one, names):
            out[id] = x
            print(f"{id:16s} {x['calculated_kg']:>7} against {x['published_kg']:>8.0f}  {100 * float(x['calculated_kg']) / float(x['published_kg']) - 100:+5.0f} %   held back {x['held_kg']:>6}", flush=True)  # type: ignore[arg-type]
    if len(sys.argv) == 1:
        OUT.write_text(json.dumps({k: out[k] for k in sorted(out)}, indent=1) + "\n")
