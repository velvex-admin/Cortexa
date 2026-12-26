"""What meets at a docking: the mechanisms with the limits of their first contact, the small thrusters, and how each kind of ship comes in.

Every figure was read on 26 December 2026 on the page named with it (docs/research/world-2026-12/10-docking.md). Where a mechanism or a
thruster is not published for a craft, a stand-in is used and said to be one.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from cortexa.flight.dock import Approach, Jets, Piece


@dataclass(frozen=True, slots=True)
class Mechanism:
    name: str
    closing: tuple[float, float]  # m/s
    aside: float  # m
    sideways: float  # m/s
    tilt: float  # degrees
    turning: float  # degrees per second
    url: str
    note: str = ""
    arm: bool = False  # caught by the arm of the station instead


NTRS = "https://ntrs.nasa.gov/api/citations/"
IDSS = Mechanism("International docking standard", (0.05, 0.10), 0.10, 0.04, 4.0, 0.20, NTRS + "20220011643/downloads/IDSS%20IDD%20Rev%20F%20Final_07262022.pdf", "Standard for docking systems, revision F of July 2022.")
NDS = Mechanism("NASA docking system, block 1", (0.03, 0.06), 0.11, 0.04, 5.0, 0.15, NTRS + "20150014481/downloads/20150014481.pdf", "Designed for these conditions.")
PROBE = Mechanism("Probe and drogue of Soyuz", (0.10, 0.35), 0.34, 0.10, 7.0, 0.60, "https://www.planet4589.org/space/articles/pao/CrewManual1999.pdf", "From a manual for crews of 1999.")
APOLLO = Mechanism("Probe and drogue of Apollo", (0.03, 0.305), 0.305, 0.152, 10.0, 1.0, NTRS + "19720018207/downloads/19720018207.pdf", "0.1 to 1 foot per second.")
CHINA = Mechanism("Chinese docking mechanism", (0.05, 0.10), 0.18, 0.04, 4.0, 0.20, "https://www.chinanews.com.cn/gn/2011/11-24/3483509_3.shtml", "Published is only that it may meet 18 cm beside the middle. The other limits are those of the international standard, on which its norm is said to rest.")
ARM = Mechanism("Arm of the station", (0.0, 0.008), 0.50, 0.008, 5.0, 0.04, "https://www.internationaldeepspacestandards.com/wp-content/uploads/2024/02/rendezvous_baseline_final_3-2019.pdf", "The ship stops ten metres below the station and drifts freely while the arm takes it. The limits are from a draft standard of 2019; the size of the box in which it must stand is an assumption.", True)

BY = {"crew-dragon": IDSS, "cargo-dragon": IDSS, "starliner": NDS, "orion": IDSS, "soyuz-ms": PROBE, "progress-ms": PROBE, "shenzhou": CHINA, "tianzhou": CHINA, "mengzhou": CHINA, "lanyue": CHINA, "qingzhou": CHINA,
      "cygnus-xl": ARM, "htv-x": ARM, "apollo-csm": APOLLO, "apollo-lm": APOLLO, "starship-hls": IDSS, "blue-moon-mk2": IDSS}
NAMED = {"crew-dragon", "cargo-dragon", "starliner", "soyuz-ms", "shenzhou", "tianzhou", "cygnus-xl", "htv-x", "apollo-csm", "apollo-lm", "starship-hls"}  # the mechanism is published for these

DRACO = "https://en.wikipedia.org/wiki/SpaceX_Dragon_2"
JETS: dict[str, Jets] = {
    # Two engines work along each direction where the maker does not say how many.
    "crew-dragon": Jets(800.0, 300.0, 0.05, f"Draco: 400 N each, 300 s ({DRACO}). That two work together and the shortest pulse of 0.05 s are assumptions."),
    "cargo-dragon": Jets(800.0, 300.0, 0.05, f"Draco: 400 N each, 300 s ({DRACO}). That two work together and the shortest pulse of 0.05 s are assumptions."),
    "orion": Jets(432.0, 275.0, 0.028, "Service module: 24 thrusters of 216 N, more than 275 s, at least 0.028 s (NASA, engine performance of Artemis I). That two work together is an assumption."),
    "soyuz-ms": Jets(270.6, 270.0, 0.05, "14 thrusters of 13.8 kgf (manual for crews, 1999). That two work together, 270 s and the shortest pulse are assumptions."),
    "progress-ms": Jets(270.6, 270.0, 0.05, "As on Soyuz: 13.8 kgf each. That two work together, 270 s and the shortest pulse are assumptions."),
    "apollo-csm": Jets(889.6, 280.0, 0.012, "Service module: 100 lbf each, pulses from 0.012 s (Apollo operations handbook). Two work together; 280 s is an assumption."),
    "apollo-lm": Jets(889.6, 280.0, 0.012, "100 lbf each, as on the service module. Two work together; 280 s is an assumption."),
    "starliner": Jets(756.0, 270.0, 0.05, "About 85 to 100 lbf each. That two work together, 270 s and the shortest pulse are assumptions."),
}


@dataclass(frozen=True, slots=True)
class Way:
    """How a ship comes in: where it first stops, and the pieces from there. Metres: up, ahead, aside, from the port."""

    begin: tuple[float, float, float]
    pieces: tuple[Piece, ...]
    said: str
    until_closed: float  # seconds from the first touch until the hooks are closed
    until_open: float = 0.0  # and until the hatch is opened, where people pass
    blind: tuple[float, float] = (0.03, 0.002)  # how wrong the sensors are: m, and m per m of distance


WAYS: dict[str, Way] = {
    "dragon": Way((-400.0, 0.0, 0.0), (
        Piece("Standing 400 m below the station", (-400.0, 0.0, 0.0), 0.3, hold=120),
        Piece("Round to the axis of the port", (0.0, 220.0, 0.0), 0.37, arc=True),
        Piece("Along the axis to 20 m", (0.0, 20.0, 0.0), 0.33, hold=60),
        Piece("The last 20 metres", (0.0, 0.0, 0.0), 0.075, 0.07)),
        "The way of Crew Dragon, as NASA published it for Crew-13: 400 m below, 220 m on the axis, 20 m, contact.", 780, 8040),
    "soyuz": Way((-400.0, 0.0, 0.0), (
        Piece("Round to the axis of the port", (0.0, 200.0, 0.0), 1.6, arc=True, hold=60),
        Piece("Along the axis", (0.0, 20.0, 0.0), 0.5, 0.15, share=0.005),
        Piece("The last 20 metres", (0.0, 0.0, 0.0), 0.15, 0.13)),
        "The way of Soyuz: flight round the station at 400 to 200 m, a minute of standing, then in without another stop (Soyuz MS-26, 2024). That the hooks are closed 34 minutes after the first touch is taken from the European cargo ship at the same kind of port.", 2040, 8760),
    "shenzhou": Way((0.0, 400.0, 0.0), (
        Piece("Standing at 400 m", (0.0, 400.0, 0.0), 0.3, hold=180),
        Piece("To 140 m", (0.0, 140.0, 0.0), 0.8, hold=240),
        Piece("To 30 m", (0.0, 30.0, 0.0), 0.7, 0.2),
        Piece("The last 30 metres", (0.0, 0.0, 0.0), 0.2, 0.09, share=0.006)),
        "The way of Shenzhou-8 of November 2011: stops at 400 and 140 m; at 30 m it slows to 0.2 m/s.", 480),
    "arm": Way((-250.0, 0.0, 0.0), (
        Piece("Standing 250 m below the station", (-250.0, 0.0, 0.0), 0.2, hold=900),
        Piece("Up to 30 m", (-30.0, 0.0, 0.0), 0.2, share=0.003, hold=900),
        Piece("Up to ten metres", (-10.0, 0.0, 0.0), 0.05, 0.0, hold=300)),
        "From below, with stops at 250 and 30 m, to ten metres under the station; there the arm takes the ship (as Dragon C2 in 2012). That it takes 2.7 hours until the ship is bolted on is an estimate.", 9780),
    "moon": Way((0.0, -50.0, 0.0), (
        Piece("Standing 50 m away", (0.0, -50.0, 0.0), 0.2, hold=300),
        Piece("The last 50 metres", (0.0, 0.0, 0.0), 0.3, 0.06, share=0.01)),
        "As Apollo in lunar orbit: a stop some tens of metres away, then in at less than 0.3 m/s. The first touch was at 0.03 to 0.1 m/s.", 480),
    "free": Way((0.0, -200.0, 0.0), (
        Piece("Standing 200 m away", (0.0, -200.0, 0.0), 0.3, hold=300),
        Piece("To 20 m", (0.0, -20.0, 0.0), 0.33, hold=120),
        Piece("The last 20 metres", (0.0, 0.0, 0.0), 0.08, 0.07)),
        "A usual way for two craft without crew: stops at 200 and 20 m.", 780),
}
OF = {"crew-dragon": "dragon", "cargo-dragon": "dragon", "starliner": "dragon", "soyuz-ms": "soyuz", "progress-ms": "soyuz", "shenzhou": "shenzhou", "tianzhou": "shenzhou", "cygnus-xl": "arm", "htv-x": "arm"}


def entry_of(model: str) -> str:
    """The part of the register whose shape a part of a craft has ("crew-dragon.1" is a piece of "crew-dragon")."""
    return model.split(".")[0] if model else ""


def choose(own: list[Any], other: list[Any], *, station: bool, world: str, below: bool = False) -> tuple[Mechanism, bool, Way, str, Jets | None]:
    """`below`: the other craft pushes both later, so this one comes from ahead instead of from behind. What comes back: the mechanism, whether it is published for the ship, the way in, the ship's place in the register, and its thrusters."""
    mine = next((e for p in reversed(own) if (e := entry_of(p.model)) in BY), "")
    theirs = next((e for p in reversed(other) if (e := entry_of(p.model)) in BY), "")
    m = BY.get(mine) or BY.get(theirs) or IDSS
    if m is ARM and not station:
        m = IDSS
    kind = OF.get(mine, "") if station else ""
    kind = kind or ("dragon" if station else "moon" if world == "moon" else "free")
    way = WAYS[kind]
    if below and way.begin[1] < 0:
        way = replace(way, begin=_mirrored(way.begin), pieces=tuple(replace(p, to=_mirrored(p.to)) for p in way.pieces))
    return m, mine in NAMED, way, mine, JETS.get(mine)


def _mirrored(at: tuple[float, float, float]) -> tuple[float, float, float]:
    return at[0], -at[1], at[2]


def judge(m: Mechanism, a: Approach) -> str:
    """What is wrong with the first touch; nothing, if all of it lies within the limits of the mechanism."""
    low, high = m.closing
    if m.arm:
        return "" if abs(a.closing) <= high * 1.5 and a.aside <= m.aside else f"below the station the ship still moves at {abs(a.closing) * 1000:.0f} mm/s and stands {a.aside:.2f} m beside the middle; the arm needs it at rest."
    if a.closing > high * 1.02:
        return f"the first touch comes at {a.closing:.2f} m/s; {m.name} bears at most {high:.2f} m/s."
    if a.closing < low * 0.98:
        return f"the first touch comes at {a.closing:.3f} m/s, too slowly: {m.name} needs at least {low:.2f} m/s for the latches to catch."
    if a.aside > m.aside:
        return f"the ship arrives {a.aside * 100:.0f} cm beside the middle of the port; {m.name} catches it within {m.aside * 100:.0f} cm."
    if a.sideways > m.sideways:
        return f"the ship slides sideways at {a.sideways * 100:.1f} cm/s; {m.name} bears {m.sideways * 100:.0f} cm/s."
    return ""
