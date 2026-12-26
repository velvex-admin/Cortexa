"""The real Falcon year 2026, held against the rules for boosters, pads and ships (D-111)."""

from __future__ import annotations

import heapq
import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from cortexa.core.cases import Case
from cortexa.fleet import flows

SOURCE = "https://en.wikipedia.org/wiki/List_of_Falcon_9_and_Falcon_Heavy_launches"
BOOSTERS = "https://en.wikipedia.org/wiki/List_of_Falcon_9_first-stage_boosters"
SHIP = {"OCISLY": "real:ocisly", "ASOG": "real:asog"}
PAD = {"SLC-40": "slc-40", "SLC-4E": "slc-4e", "LC-39A": "lc-39a"}
TIGHT = 0.01  # days; the times of the list are to the minute


@lru_cache(maxsize=1)
def launches() -> list[dict[str, Any]]:
    d = json.loads((Path(__file__).parent / "falcon-2026.json").read_text())
    return [{"t": datetime.fromisoformat(at).timestamp() / 86400, "at": at, "pad": pad, "boosters": [tuple(b) for b in bs]} for at, pad, bs in d["launches"]]


def turn(place: str) -> float:
    """The least days from a lift-off to the next one of the same booster, by where it came down. The way down takes minutes."""
    return flows.whole(flows.booster("falcon-9", "land" if place.startswith("LZ") else "sea", 1))


def served(ships: dict[str, str] | None = None) -> dict[str, Any]:
    """Goes through the year in its real order. `ships`: which ship stands in for which, to see what fewer ships would have meant."""
    free: dict[str, float] = {}
    pads: dict[str, float] = {}
    at_sea: dict[str, float] = {}
    broken: dict[str, list[str]] = {"booster": [], "pad": [], "ship": []}
    good = 0
    for x in launches():
        wrong = False
        if x["t"] < pads.get(x["pad"], -1e9) - TIGHT:
            broken["pad"].append(x["at"])
            wrong = True
        for b, place in x["boosters"]:
            if x["t"] < free.get(b, -1e9) - TIGHT:
                broken["booster"].append(f"{x['at']} {b}")
                wrong = True
            s = (ships or {}).get(place, place)
            if s in SHIP:
                if x["t"] < at_sea.get(s, -1e9) - TIGHT:
                    broken["ship"].append(x["at"])
                    wrong = True
                    continue
                at_sea[s] = x["t"] + flows.SHIPS[SHIP[s]][0]
            free[b] = x["t"] + turn(place)
        pads[x["pad"]] = x["t"] + flows.PADS[PAD[x["pad"]]][0]
        good += not wrong
    return {"served": good, "of": len(launches()), "broken": broken}


def fewest(pads: tuple[str, ...]) -> tuple[int, int]:
    """How many boosters the launches from these pads would need at the least if each came back as fast as has ever been shown, and how many flew."""
    pool: list[float] = []
    most, real = 0, set()
    for x in launches():
        if x["pad"] not in pads:
            continue
        for b, place in x["boosters"]:
            real.add(b)
            if pool and pool[0] <= x["t"] + TIGHT:
                heapq.heappop(pool)
            else:
                most += 1
            if place == "expended":
                most += 0
                continue
            heapq.heappush(pool, x["t"] + turn(place))
    return most, len(real)


def cases() -> list[Case]:
    year = served()
    alone = served({"JRTI": "ASOG"})
    west, east = fewest(("SLC-4E",)), fewest(("SLC-40", "LC-39A"))
    land, sea = turn("LZ-4"), turn("ASOG")
    return [
        Case("year-served", "Falcon, 1 January to 19 December 2026", "Launches that the rules allow, each on its real day, from its real pad, with its real booster and ship", year["of"], year["served"], "", 0, SOURCE,
             "Set for pads and ships: their least days are the shortest gaps of this very year, so for these it only shows that nothing was read wrongly. For boosters the sum of the steps was sized on the shortest turn."),
        Case("year-west", "Falcon, 1 January to 19 December 2026", "Boosters for the 79 launches from California: how many flew, and the fewest that could have", west[1], west[0], "", 5, SOURCE,
             "The rules must not ask for more boosters than there were. Fewer would do, because half of the usual 42 days between two flights is waiting."),
        Case("year-east", "Falcon, 1 January to 19 December 2026", "Boosters for the 56 launches from Florida: how many flew, and the fewest that could have", east[1], east[0], "", 14, SOURCE, "In Florida boosters waited longer: 57 days between two flights instead of 38."),
        Case("turn-land", "Falcon 9, booster B1088, March 2025", "Days between two flights after a landing on land, the record", 9.15, land, "days", 0.5, BOOSTERS, "The steps were sized on this record."),
        Case("turn-sea", "Falcon 9, booster B1078, March 2026", "Days between two flights after a landing at sea, the shortest of 2026", 20.49, sea, "days", 0.5, BOOSTERS, "The steps were sized on this turn."),
        Case("one-ship", "Falcon, January to April 2026", "Launches that one landing ship in the Atlantic could not have served, where two were in use", 1, min(1, alone["of"] - alone["served"]), "", 0, SOURCE,
             f"Real: two ships were in use until 21 April. With one alone {alone['of'] - alone['served']} of the launches would have found no ship in time. 1 stands for “too few”."),
    ]
