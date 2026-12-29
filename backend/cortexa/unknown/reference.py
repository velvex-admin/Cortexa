"""Real surprises: what was expected with the knowledge before, and what comes out with the cause that was found afterwards (D-124)."""

from __future__ import annotations

from math import pi, radians, sqrt, tan
from typing import Any

from cortexa.core.cases import Case

MOLE = "Spohn and others, The HP3 mole on Mars: lessons learned (2022), arXiv 2112.03234"
BENNU = "Walsh and others, Near-zero cohesion and loose packing of Bennu's near subsurface, Science Advances 8 (2022)"
SINK = "NASA, Surprise – Again! Asteroid Bennu Reveals its Surface is Like a Plastic Ball Pit (2022)"
OPPORTUNITY = "NASA, weekly report of the rover Opportunity of 30 October 2013"
PATH = "NASA's list of data gaps of 17 December 2026, DN-052: Pathfinder measured 0.28 % a day; 0.018 % is the least that is thought possible"

# the probe of InSight
LONG, ACROSS, RUBS, RECOIL, HELD = 0.40, 0.027, 0.3, 5.4, 0.40  # m, m, friction of steel on soil, N, m that the frame on the ground holds it by springs
SAND, GOAL = 1530.0, 5.0  # kg/m³ (15 mbar on the average over the hull on Earth, as in the paper), m


def grip(tip: float, crust: float, gravity: float, cohesion: float = 5800.0, friction: float = 30.0) -> float:
    """N with which the soil holds the hull when the tip is so deep. In the crust the hole stays open: there the hull touches nothing."""
    k = (1 - tan(radians(friction)) / sqrt(1 + tan(radians(friction)) ** 2)) / (1 + tan(radians(friction)) / sqrt(1 + tan(radians(friction)) ** 2))
    n, out = 200, 0.0
    for i in range(n):
        z = tip - LONG + (i + 0.5) * LONG / n
        if z <= 0:
            continue
        press = 0.5 * SAND * gravity * z if z > crust else max(SAND * gravity * z * k - 2 * cohesion * sqrt(k), 0.0)
        out += RUBS * press * pi * ACROSS * LONG / n
    return out


def reaches(crust: float, gravity: float = 3.71) -> float:
    """How deep the probe comes: beyond its frame only the soil can take up the recoil."""
    tip = HELD
    while tip < GOAL and grip(tip, crust, gravity) >= RECOIL:
        tip += 0.01
    return tip


def sinks(seconds: float, density: float | None, speed: float = 0.10, mass: float = 1391.0, friction: float = 40.0) -> tuple[float, float]:
    """Metres that the sampler of OSIRIS-REx sinks into Bennu, and the greatest force in N. `density`: kg/m³ of loose ground; None: firm ground that pushes the spring of the arm (60 N)."""
    u, x, dt, most = speed, 0.0, 0.001, 0.0
    for _ in range(int(seconds / dt)):
        force = 60.0 if density is None else 0.62 * tan(radians(friction)) * density * max(u, 0.0) ** (4 / 3)
        most = max(most, force)
        u = max(u - force / mass * dt, 0.0)
        x += u * dt
    return x, most


def light(share: float, days: float) -> float:
    return (1 - share / 100) ** days


SOLS = 3473.0  # of Opportunity on 30 October 2013
CASES: tuple[dict[str, Any], ...] = (
    {"id": "mole", "name": "The probe of InSight, 2019 to 2021", "asked": "How deep does it come?", "unit": "m",
     "before": {"what": "Loose sand under a crust of a few centimetres", "value": reaches(0.03)}, "after": {"what": "A crust 20 cm thick that sticks together", "value": reaches(0.20)}, "real": 0.37,
     "why": "The probe hammered itself down and needed the soil to hold its hull. In the crust the hole stayed open. What was left below it held with 4 N; 5.4 N were needed.",
     "shown": "A cone pressed 30 cm into the ground beside the lander", "source": MOLE, "url": "https://arxiv.org/abs/2112.03234"},
    {"id": "bennu", "name": "OSIRIS-REx touches Bennu, 2020", "asked": "How deep does the arm sink in six seconds?", "unit": "m",
     "before": {"what": "Firm ground that pushes back", "value": sinks(6.0, None)[0]}, "after": {"what": "Loose rubble half as dense as the whole asteroid", "value": sinks(6.0, 520.0)[0]}, "real": 0.49,
     "why": "The rubble hardly held together. Without its thrusters the craft would have gone on sinking.", "shown": "Nothing that could be done from orbit; only touching it", "source": SINK,
     "url": "https://www.nasa.gov/missions/surprise-again-asteroid-bennu-reveals-its-surface-is-like-a-plastic-ball-pit"},
    {"id": "rovers", "name": "Spirit and Opportunity, 2004 to 2018", "asked": "How much light still passes the dust on the cells after 3,473 days on Mars?", "unit": "%",
     "before": {"what": "Dust settles evenly, 0.28 % a day, as Pathfinder had measured", "value": 100 * light(0.28, SOLS)}, "after": {"what": "The wind cleans the cells: 0.018 % a day in the end", "value": 100 * light(0.018, SOLS)}, "real": 48.8,
     "why": "The rovers were planned for 90 days. Gusts blew their cells clean again and again, and Opportunity worked for more than 14 years. A surprise can be good.", "shown": "A cell left to the dust for some months at the place",
     "source": OPPORTUNITY, "url": ""},
)


def cases() -> list[Case]:
    note = "With the knowledge before the mission {:.3g} {} would come out: the surprise is there."
    by = {c["id"]: c for c in CASES}
    return [
        Case("mole-earth", "Ground", "Grip of loose sand on the probe of InSight, buried on Earth", 15.0, grip(LONG, 0.0, 9.81), "N", 1.5, MOLE, "The paper's own estimate; it fixes the density of the sand."),
        Case("mole-mars", "Ground", "The same on Mars", 6.0, grip(LONG, 0.0, 3.71), "N", 0.6, MOLE, "Nothing was adjusted for it."),
        Case("mole-deep", "Ground", "How deep the probe of InSight came, with the crust that was found", 0.37, by["mole"]["after"]["value"], "m", 0.05, MOLE, note.format(by["mole"]["before"]["value"], "m")
             + " The crust was 7 to 20 cm thick by different estimates; with 7 cm the probe would have gone on."),
        Case("bennu-force", "Ground", "Greatest force on the sampler of OSIRIS-REx at Bennu", 12.5, sinks(1.0, 520.0)[1], "N", 2.5, BENNU, "Set: the density of the rubble was found from this very force."),
        Case("bennu-sinks", "Ground", "How deep the sampler of OSIRIS-REx sank in six seconds", 0.49, by["bennu"]["after"]["value"], "m", 0.08, SINK, note.format(by["bennu"]["before"]["value"], "m") + " NASA says “almost half a metre”."),
        Case("rover-dust", "Air", "Light that passed the dust on Opportunity's cells on 30 October 2013", 48.8, by["rovers"]["after"]["value"], "%", 10.0, OPPORTUNITY, note.format(by["rovers"]["before"]["value"], "%") + f" {PATH}."),
    ]
