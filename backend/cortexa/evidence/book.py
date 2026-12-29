"""All comparisons with reality in one place, and what has none (D-90)."""

from __future__ import annotations

from typing import Any

from cortexa.campaign import reference as campaign_reference
from cortexa.evidence import credibility
from cortexa.faults import reference as fault_reference
from cortexa.fleet import year
from cortexa.flight import fit_reference, sound
from cortexa.ground import reference as ground_reference
from cortexa.orbit import reference as orbit_reference
from cortexa.proving.judges import JUDGES, trust
from cortexa.rocketry import walls
from cortexa.safety import reference as safety_reference
from cortexa.laboratory import reference as laboratory_reference
from cortexa.unknown import reference as unknown_reference

AREAS: tuple[tuple[str, str], ...] = (("places", "The three worlds"), ("flight", "Flights"), ("suit", "Suits"), ("rover", "Rovers"), ("habitat", "Houses"), ("power", "Power"), ("plant", "Local material"),
                                      ("relay", "Radio and relays"), ("operation", "Operating through months"), ("laboratory", "Machines from basic blocks"), ("expedition", "Mars with people"), ("search", "Searching for designs"), ("gaps", "Things with open parts"), ("fit", "Does it fit?"), ("fleet", "Boosters, pads and ships"), ("ground", "Satellites and their ground part"), ("faults", "Faults and their causes"), ("campaign", "Starship, flight by flight"), ("safety", "Flights that may not be made"), ("orbit", "Fragments in orbit"), ("sound", "Sound"), ("walls", "Walls of tanks"), ("unknown", "Surprises on other worlds"))
GAPS = (
    ("suit", "The stiffness of joints and gloves, comfort, wear and tear. No published measurement could be turned into a calculation."),
    ("suit", "A whole suit in the air of Mars. Nobody has worn one there."),
    ("rover", "Stones, steps and holes, digging in, tipping over in curves, the wear of wheels."),
    ("habitat", "A house on another world. None has stood there. Windows, doors and joints of the wall are not calculated at all."),
    ("power", "A reactor or a large solar power station on another world. The largest solar panels on Mars gave a few hundred watts."),
    ("plant", "Oxygen from soil or ice on another world. None has been made; the yield is a value that you enter."),
    ("relay", "A relay at the Moon."),
    ("operation", "A base through a year. Only machines have run for years on Mars."),
    ("operation", "How much dust each walk, drive and landing leaves on a radiator, and how soon sources, batteries and plants wear out on the Moon. Both are estimates. That the lander SLIM lived through three nights cannot be calculated: its insulation and what its cells withstand are not published."),
    ("flight", "The landing of a large crewed craft on Mars. The heaviest that has landed weighed about one tonne."),
    ("flight", "The wind on a rocket that stands on its pad, gusts, how a rocket bends in the wind, and the shaking of a launch. What the wind aloft does to its angle and its way is compared with two flights of the Saturn V."),
    ("search", "A design that a search has found and that somebody has then built. None is known to Cortexa."),
    ("gaps", "A completed rocket, lander, ship or suit whose true parts were published afterwards. None is known to Cortexa. For the empty masses of rockets the published facts notice hardly any false figure."),
    ("ground", "The three relay satellites of China: published are 70 percent of an orbit, the geometry gives 99. What makes the difference, the swing of the antennas or the time that is shared, is not published. Cortexa's share of contact through relays is therefore an upper limit."),
    ("faults", "How much engines and stages differ from their drawings, how often each cause occurs, and how often a test shows it. No maker has published it. The widths and shares are assumptions of Cortexa; only the share of first flights that fail is taken from reality, and that was seen in a search result only."),
    ("faults", "What instruments write when something breaks. The courses of the readings are drawn after the descriptions of real failures; the search for a cause has been tried only on Cortexa's own faults."),
    ("faults", "The third flight of New Glenn, flight 8 of H3 and the longer burn of the second Vulcan. What is published does not suffice to calculate them."),
    ("walls", "The walls of real rockets. No maker publishes how thick they are, so only the owner's own rockets can give way."),
    ("walls", "Joints, domes, the skirts between the stages, the fairing, shaking and heat. Only the cylinder of each tank is calculated. That its ribs have the proportions of one test tank is an assumption."),
    ("sound", "Why SLS could hardly be heard 32 km due west of its pad, why a pad is quieter close beside it than the rule says, and the pitch of the Saturn V. There the calculation misses the measurements."),
    ("sound", "Any rocket outside the United States. No measurement of one is published."),
    ("orbit", "How often the station ISS moves aside today. Published is only the mean since 1999, 1.6 times a year; for the many objects of today the calculation gives about four, and NASA withdraws many a warning after measuring again."),
    ("orbit", "Hits by fragments of millimetres. The two reference models differ a hundredfold, so nothing is calculated."),
    ("orbit", "The day on which a craft is hit. It is a rule of Cortexa: the danger is added up, and at one whole hit it happens."),
    ("safety", "The expected casualties of a real flight. Agencies do not publish them, so only the answer, allowed or refused, can be compared. The sum can be wrong by a factor of three and more."),
    ("safety", "The strength of a real explosion on a pad, and the pieces of a real rocket. Neither is published in a form that could be compared."),
    ("campaign", "How fast propellant boils away in a Starship, how much a tanker brings, how long the transfer takes. Nothing is published; the first flight that measures it has not been flown."),
    ("ground", "How long a licence takes. One case with both dates was found."),
    ("fleet", "The days of the single steps between a landing and the next lift-off, the hours and people they take, and the parts that are replaced. None of it is published."),
    ("fit", "The true outline of a satellite. Published is at best the smallest box around it; where its corners stick out, the answer stays open."),
    ("fit", "The present Starship, most rockets of China and other young ones: nothing is published about the space for their payload."),
    ("expedition", "The landing of people on Mars. The heaviest thing that ever landed there weighed one tonne; NASA's figures for 20 t are studies as well."),
    ("expedition", "Three years of people so far away: bones under a third of the Earth's weight, minds, illness without a way home. Nobody has lived it."),
    ("expedition", "How active the Sun will be in the 2030s. It keeps a round of about eleven years; how strong the next one will be nobody can say."),
    ("expedition", "The masses of ships, drives and power stations for Mars. None exists; they are estimates or taken from studies."),
    ("laboratory", "The sail IKAROS was pushed with 1.12 mN. A black film would give 0.89, a perfect mirror 1.78. How much light its film threw back is not published, so this decides nothing."),
    ("laboratory", "The helicopter Ingenuity took 210 W to hover. Nature asks 89 W; what the blades and motors add is not calculated."),
    ("laboratory", "Lunokhod and Skylab could not be rebuilt from blocks: the heat of its source and the colours of its skin were not found published in a page that could be read."),
    ("laboratory", "What the second mind invents from an empty sheet. That it arrives by itself at machines like those NASA develops speaks for the way it thinks; a proposal is compared with nothing before somebody builds it."),
    ("laboratory", "Every machine marked Forecast. Nobody has built one like it."),
    ("unknown", "The first core of Perseverance, which fell to powder. The strength of that rock could not be found published."),
    ("unknown", "How soils differ from one place to the next. Over which distances Cortexa lets them change is an assumption; NASA counts it among the open questions."),
    ("unknown", "How much an invention differs from its drawing. The widths are those of the ranges, up to 1.8 times as wide for young technology; both are assumptions."),
    ("places", "Soil below the first half metre on Mars and beyond the landing places of Apollo on the Moon."),
)


def comparisons(verification: dict[str, Any], operations: list[dict[str, Any]], searching: list[dict[str, Any]], gaps: list[dict[str, Any]] | None = None, mars: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Every published case with what is calculated on this computer. `verification`: the comparison with flights and places, which runs in a process of its own."""
    out = [c | {"area": "places"} for c in verification.get("place_cases") or []] + [c | {"area": "flight"} for c in verification.get("flight_cases") or []]
    for id in JUDGES:
        out += [{k: v for k, v in c.items() if k != "kind"} | {"area": id} for c in trust(id)]
    out += [c | {"area": "operation"} for c in operations] + [c | {"area": "search"} for c in searching] + [c | {"area": "gaps"} for c in gaps or []] + [c | {"area": "expedition"} for c in mars or []] + [c.as_dict() | {"area": "fit"} for c in fit_reference.cases()] + [c.as_dict() | {"area": "unknown"} for c in unknown_reference.cases()] + [c.as_dict() | {"area": "laboratory"} for c in laboratory_reference.cases()] + [c.as_dict() | {"area": "fleet"} for c in year.cases()] + [c.as_dict() | {"area": "ground"} for c in ground_reference.cases()] + [c.as_dict() | {"area": "faults"} for c in fault_reference.cases()] + [c.as_dict() | {"area": "campaign"} for c in campaign_reference.cases()] + [c.as_dict() | {"area": "safety"} for c in safety_reference.cases()] + [c.as_dict() | {"area": "orbit"} for c in orbit_reference.cases()] + [c.as_dict() | {"area": "sound"} for c in sound.cases()] + [c.as_dict() | {"area": "walls"} for c in walls.cases()]
    plain = ("%", "°C", "K", "°")  # a difference in these units is said in the unit itself
    return [c | {"key": f"{c['area']}:{c['id']}", "off": None if not c["real"] or c["unit"] in plain else round((c["calculated"] - c["real"]) / abs(c["real"]) * 100, 1)} for c in out]


def agreeing(cases: list[dict[str, Any]], area: str) -> tuple[int, int]:
    own = [c for c in cases if c["area"] == area]
    return sum(1 for c in own if c["agrees"]), len(own)


def methods(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The five factors that belong to a calculation itself, for each calculation and world."""
    names, out = dict(AREAS), []
    for (what, world), _ in credibility.VALIDATION.items():
        rows = credibility.of(what, world, agree=agreeing(cases, what))
        out.append({"id": f"{what}:{world}", "name": names[what] + (f", {'the Moon' if world == 'moon' else 'Mars'}" if world else ""), "factors": [r for r in rows if r["group"] == "method"]})
    return out


def whole(verification: dict[str, Any], operations: list[dict[str, Any]], searching: list[dict[str, Any]], gaps: list[dict[str, Any]] | None = None, mars: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    cases = comparisons(verification, operations, searching, gaps, mars)
    return {"cases": cases, "agreeing": sum(1 for c in cases if c["agrees"]), "areas": [{"id": id, "name": n, "agreeing": agreeing(cases, id)[0], "count": agreeing(cases, id)[1]} for id, n in AREAS],
            "gaps": [{"area": a, "text": t} for a, t in GAPS], "methods": methods(cases), "standard": credibility.SOURCE, "words": credibility.WORDS, "flights_checked": bool(verification.get("flight_cases") and verification.get("place_cases") and verification.get("mars_cases")), "at": verification.get("at")}
