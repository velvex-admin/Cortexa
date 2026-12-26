"""How each open step of the real programmes is carried out in Cortexa (D-87).

A step is either flown, in one or several calculated flights that must prove what the real step is to prove, or it is work that Cortexa
does not calculate. Such work the owner may take as done; the record says so, and so does everything that rests on it.

A flight here is a proposal. Where a figure that it needs has not been published, an assumed one is put in, named and explained. Assumed
figures never enter the register (D-80).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cortexa.missions.proof import Need

Spec = dict[str, Any]


@dataclass(frozen=True, slots=True)
class Leg:
    """One flight of a step."""

    id: str
    name: str
    proves: tuple[Need, ...]
    plan: Spec | None = None  # None: too little is published for a proposal; the owner can hand in a flight of their own
    assumed: tuple[str, ...] = ()
    crew: int = 0


@dataclass(frozen=True, slots=True)
class Task:
    legs: tuple[Leg, ...] = ()
    why: str = ""  # why Cortexa cannot calculate it


HARDWARE = "Work on real hardware on Earth. Cortexa does not calculate it."
UNKNOWN = "The masses that a calculation would need have not been published."
BUILT = "Building and testing of ground equipment. Cortexa does not calculate it."


# -- the craft, and what had to be assumed about them -----------------------------------------------------------------------------------

def of(entry: str, *, only: str = "", load: float = 0.0, **change: Any) -> Spec:
    """The parts of a craft of the register. `change`: figures for its parts by number, `p0`, `p1`…; `load`: added to the empty mass of the first."""
    return {"of": entry, "only": only, "load": load, "change": {int(k[1:]): v for k, v in change.items()}}


def own(name: str, dry: float, propellant: float = 0.0, thrust: float = 0.0, isp: float = 0.0, look: str = "probe", **more: Any) -> Spec:
    return {"name": name, "dry_kg": dry, "propellant_kg": propellant, "thrust_n": thrust, "isp_s": isp, "look": look, "basis": "assumed", **more}


MK1 = of("blue-moon-mk1", p0={"dry_kg": 4000, "propellant_kg": 14350}, load=3000)
MK1_SAID = ("Blue Moon Mark 1: only the full mass of 21,350 kg and the load of 3,000 kg are published. An empty mass of 4,000 kg is assumed; the rest is propellant.",)
NOVA = of("nova-c", p0={"isp_s": 320})
NOVA_SAID = ("Nova-C: the specific impulse of its methane engine is not published. 320 s is assumed.",)
GHOST = of("blue-ghost")
GRIFFIN = of("griffin", p0={"dry_kg": 1265, "propellant_kg": 3400, "isp_s": 310}, load=500)
GRIFFIN_SAID = ("Griffin: the 1,265 kg given by an encyclopedia are taken as its empty mass. 3,400 kg of propellant and 310 s are assumed, enough to brake into orbit and to land with the rover of about 500 kg.",)
LANYUE = of("lanyue", p0={"dry_kg": 1850, "propellant_kg": 13950, "isp_s": 315}, p1={"dry_kg": 4200})
LANYUE_SAID = ("Lanyue: published are the full mass of 26 t, 6 t of propellant in the lunar module, 313 s, and 5,100 m/s for both modules together. An empty lunar module of 4,200 kg and a propulsion module of 1,850 kg empty "
               "with 13,950 kg of propellant at 315 s are worked out from these.",)
MENGZHOU = of("mengzhou", p0={"dry_kg": 5700, "propellant_kg": 9900, "thrust_n": 30000, "isp_s": 315})
MENGZHOU_SAID = ("Mengzhou, lunar version: published are the full mass of 21,600 kg and the capsule of about 6,000 kg. For the service module 9,900 kg of propellant are assumed, enough to enter lunar orbit and to leave it again, with engines of 30 kN and 315 s.",)
MENGZHOU_LOW = of("mengzhou", p0={"dry_kg": 6000, "propellant_kg": 2000, "thrust_n": 30000, "isp_s": 315}) | {"apart": True}  # another version of the ship: what the owner completed is the one for the Moon
MENGZHOU_LOW_SAID = ("Mengzhou, version for low orbit: published is the full mass of 14,000 kg. 2,000 kg of propellant in the service module, 30 kN and 315 s are assumed.",)
GAGANYAAN = of("gaganyaan", p0={"dry_kg": 1900, "propellant_kg": 1000, "isp_s": 310})
GAGANYAAN_SAID = ("Gaganyaan: the service module weighs 2,900 kg as published; 1,000 kg of it are taken as propellant, at 310 s.",)
STARLINER = of("starliner", p0={"dry_kg": 3600, "propellant_kg": 1400, "thrust_n": 26800, "isp_s": 300})
STARLINER_SAID = ("Starliner: the whole ship weighs 13 t and its crew module 8 t as published. Of the service module 1,400 kg are taken as propellant; four of its engines of 6,700 N push, at 300 s.",)
BLUE_TEST = of("blue-moon-mk2", p0={"name": "Blue Moon test craft", "dry_kg": 16000, "propellant_kg": 1000})
BLUE_TEST_SAID = ("The test craft is taken to weigh as much as the published empty mass of Blue Moon Mark 2, 16,000 kg, with 1,000 kg of propellant to keep its place.",)
CHANG_E = [own("Service craft", 1800, 3200, 7500, 310, "service"), own("Chang’e-7 lander", 1000, 2200, 7500, 300, "lander")]
CHANG_E_SAID = ("Chang’e-7: only the whole mass of 8,200 kg is published. The lander is taken to be as heavy as that of Chang’e-6 (3,200 kg); the rest is the service craft with orbiter, assumed with 3,200 kg of propellant.",)

# Starship: what its stages keep for their return is published and cannot be used on the way up
KEEP = {"0": 250000, "1": 20000}
SHIP_SAID = ("Super Heavy keeps 250 t and the ship 20 t of propellant for their return, as the makers' figures say. The return itself is not calculated: no measured drag and lift of these shapes are published.",)
HLS = {"name": "Starship lander", "look": "lander", "least": 0.02, "basis": "assumed", "model": "starship-hls.0"}
HLS_SAID = ("Starship lander: its masses are not published. It is taken to be as heavy empty (126 t) and to hold as much propellant (1,600 t) as the ship of Starship version 3.",
            "For the last part of the landing it uses smaller engines whose thrust is not published. They stand here as the main engines throttled far down.")
TANKERS = 14
TANKER_SAID = (f"One tanker flight is calculated; {TANKERS} equal ones are counted. Published estimates run from six to 22.", "How much propellant boils away while the depot fills is not calculated.")


def starship(name: str, ship: Spec | None = None, *, pad: str = "ksc/lc-39a-starship", steps: list[Spec] | None = None, orbit: Spec | None = None, load: float = 0.0, waiting: list[str] | None = None,
             craft: list[Spec] | None = None) -> Spec:
    """A Starship whose upper stage goes on as a craft of its own."""
    return {"name": name, "rocket": {"register": "starship-v3", "keep": KEEP, "ship": ship or {"name": "Ship", "look": "service"}}, "pad": where(pad), "fairing": False, "orbit": orbit or {"height_km": 300}, "steps": steps or [],
            "waiting": waiting or [], **({"craft": craft} if craft else {"payload_kg": load})}


def where(pad: str) -> Spec:
    place, _, number = pad.partition("/")
    return {"place": place, "pad": number}


def launch(name: str, rocket: str, pad: str | Spec, craft: list[Spec], steps: list[Spec], *, orbit: Spec | None = None, waiting: list[str] | None = None, **more: Any) -> Spec:
    return {"name": name, "rocket": {"register": rocket, **more}, "pad": where(pad) if isinstance(pad, str) else pad, "craft": craft, "orbit": orbit or {"height_km": 200}, "steps": steps, "waiting": waiting or []}


def goes_on(name: str, part: str, steps: list[Spec], waiting: list[str] | None = None) -> Spec:
    """A craft that an earlier flight left, found again by the name of one of its parts."""
    return {"name": name, "resume": part, "steps": steps, "waiting": waiting or []}


def at(world: str, lat: float, lon: float, name: str) -> Spec:
    return {"world": world, "latitude": lat, "longitude": lon, "name": name}


def to_the_moon(site: Spec, *, days: float = 4.0, height: float = 100, drop: str = "", stay: float = 4) -> list[Spec]:
    return [{"do": "leave", "world": "moon", "days": days, "height_km": height, "site": site}, {"do": "stop", "height_km": height}, {"do": "rest", "hours": stay},
            *([{"do": "cast", "parts": [drop]}] if drop else []), {"do": "land", "site": site}]


WENCHANG_301 = at("earth", 19.6145, 110.9512, "Wenchang, launch complex 301")
PAD_301_SAID = ("The exact position of launch complex 301 at Wenchang is not in the register. The flight starts beside launch complex 101.",)
DONGFENG = at("earth", 41.6, 100.1, "Dongfeng landing area")
PACIFIC = at("earth", 31.5, -118.5, "Pacific Ocean off California")
ARABIAN = at("earth", 21.5, 68.0, "Arabian Sea off Gujarat")
WHITE_SANDS = at("earth", 32.94, -106.42, "White Sands")
RIM = {"place": "de-gerlache-rim-2"}
SHACKLETON = {"place": "change-7-target"}
RIM_SAID = ("The landing place has not been chosen in reality. One of NASA's nine candidate regions is taken: the rim of de Gerlache.",)
MARE_SAID = ("The landing place has not been chosen in reality. Rimae Bode is taken, which Chinese scientists proposed in March 2026.",)
SKIP_SAID = ("Orion comes home as Artemis I did, with a skip on the upper air. NASA has not said how later flights will enter; Artemis II flew a shorter way without the skip.",)
SOUTH = Need("landed", world="moon", below=-80.0)


def to_orbit(rocket: str, pad: str, load: float, name: str, height: float = 400) -> Leg:
    return Leg("flight", name, (Need("rocket", id=rocket), Need("pad", id=pad), Need("orbit", world="earth", low_km=150)), {"name": name, "rocket": {"register": rocket}, "pad": where(pad), "payload_kg": load, "orbit": {"height_km": height}, "steps": []},
               (f"The load of this flight is not known. A test weight of {load / 1000:g} t is taken.",))


def lander(rocket: str, pad: str, craft: Spec, site: Spec, name: str, need: Need, said: tuple[str, ...], entry: str, stage: str, **k: Any) -> Leg:
    return Leg("landing", name, (Need("rocket", id=rocket), Need("carries", id=entry), need), launch(name, rocket, pad, [craft], to_the_moon(site, **k)), said)


# -- Starship and the way to the Moon ---------------------------------------------------------------------------------------------------

DEPOT = Leg("depot", "Launch of the depot", (Need("rocket", id="starship-v3"), Need("orbit", world="earth", low_km=250), Need("remains", part="Depot")), starship("Starship depot", {"name": "Depot", "look": "service"}), SHIP_SAID)


def tanker(into: str, name: str) -> Leg:
    return Leg("tankers", name, (Need("rocket", id="starship-v3"), Need("docked", part=into), Need("filled", part=into, kg=1.2e6)),
               starship(name, {"name": "Tanker", "look": "service"}, orbit={"height_km": 220}, waiting=[into],
                        steps=[{"do": "meet", "name": into}, {"do": "fill", "parts": ["Tanker"], "into": into, "keep_kg": 3000, "times": TANKERS}, {"do": "split", "parts": ["Tanker"], "keep": into}]),
               (*SHIP_SAID, *TANKER_SAID))


def hls(name: str) -> Leg:
    return Leg("lander", name, (Need("rocket", id="starship-v3"), Need("carries", id="starship-hls"), Need("filled", part="Starship lander", kg=1.0e6)),
               starship(name, HLS, orbit={"height_km": 220}, waiting=["Depot"],
                        steps=[{"do": "meet", "name": "Depot"}, {"do": "fill", "parts": ["Depot"], "into": "Starship lander", "keep_kg": 3000}, {"do": "split", "parts": ["Starship lander"], "keep": "Depot"}]),
               (*SHIP_SAID, *HLS_SAID))


STAGE = own("Transfer stage", 5000, 40000, 133447, 460, "service")
STAGE_SAID = ("Blue Origin has said that three transfer stages push the lander, but no figures. Each is assumed as heavy as one New Glenn carries: 5 t empty with 40 t of propellant and three BE-7 engines.",)
MK2 = of("blue-moon-mk2")


def transfer(n: int) -> Leg:
    """The transfer stages and the lander are put together in Earth orbit, each launched by its own New Glenn."""
    name = f"Transfer stage {n}"
    return Leg(f"stage-{n}", f"Launch of transfer stage {n}", (Need("rocket", id="new-glenn"), Need("remains", part=name), *((Need("docked", part=f"Transfer stage {n - 1}"),) if n > 1 else ())),
               launch(name, "new-glenn", "ccsfs/lc-36", [{**STAGE, "name": name}], [{"do": "cast", "parts": ["Second stage (GS2)"]}, *([{"do": "meet", "name": f"Transfer stage {n - 1}"}] if n > 1 else [])],
                      orbit={"height_km": 300 if n == 1 else 220}, waiting=[f"Transfer stage {n - 1}"] if n > 1 else []), STAGE_SAID)


BLUE_JOIN = Leg("lander", "Launch of the lander, docking with the stages", (Need("rocket", id="new-glenn"), Need("carries", id="blue-moon-mk2"), Need("docked", part="Transfer stage 3")),
                launch("Blue Moon Mark 2", "new-glenn", "ccsfs/lc-36", [MK2], [{"do": "cast", "parts": ["Second stage (GS2)"]}, {"do": "meet", "name": "Transfer stage 3"}], orbit={"height_km": 220}, waiting=["Transfer stage 3"]), STAGE_SAID)

ORION = of("orion")
A3_ORBIT = "The orbit is inclined by 33 degrees, as reported for Artemis III. Only an orbit inclined by more than about 32 degrees passes over the sea off California, where the crew come down."
CORE_ONLY = {"without": ["Interim Cryogenic Propulsion Stage"]}

CHINA_LANDER = Leg("lander", "Launch of the lander Lanyue", (Need("rocket", id="long-march-10"), Need("carries", id="lanyue"), Need("orbit", world="moon", low_km=60, high_km=400)),
                   launch("Lanyue", "long-march-10", WENCHANG_301, [LANYUE], [{"do": "leave", "world": "moon", "days": 4.5, "height_km": 100, "site": {"place": "rimae-bode"}}, {"do": "stop", "height_km": 100}]),
                   (*LANYUE_SAID, *PAD_301_SAID, *MARE_SAID))


def china_ship(crew: int) -> Leg:
    ship, site = "Mengzhou in lunar orbit", {"place": "rimae-bode"}
    return Leg("ship", "Launch of Mengzhou, landing and return", (Need("rocket", id="long-march-10"), Need("carries", id="mengzhou"), Need("docked", part="Lanyue lunar module"), Need("landed", world="moon"), Need("stayed", world="moon", hours=24 if not crew else 60),
               Need("rose", world="moon"), Need("home"), *((Need("crew", n=crew),) if crew else (Need("uncrewed"),))),
               launch("Mengzhou", "long-march-10", WENCHANG_301, [MENGZHOU],
                      [{"do": "leave", "world": "moon", "days": 4.5, "height_km": 200, "site": site}, {"do": "stop", "height_km": 200}, {"do": "meet", "name": "Lanyue lunar module", "patience_h": 72},
                       {"do": "split", "parts": ["Lanyue propulsion module", "Lanyue lunar module"], "keep": ship}, {"do": "land", "site": site}, {"do": "rest", "hours": 72 if crew else 24}, {"do": "up", "to": ship},
                       {"do": "cast", "parts": ["Lanyue lunar module"]}, {"do": "home", "days": 4, "land": True}], waiting=["Lanyue lunar module"]),
               (*MENGZHOU_SAID, *PAD_301_SAID, *MARE_SAID, "Mengzhou returns to Earth over the sea here; in reality it comes down on land in northern China."), crew)


def station_visit(rocket: str, pad: str | Spec, craft: Spec, entry: str, station: str, name: str, stage: str, hours: float, site: Spec, said: tuple[str, ...], tilt: float, crew: int = 0) -> Leg:
    names = {"iss": "International Space Station", "tiangong": "Tiangong"}
    return Leg("flight", name, (Need("rocket", id=rocket), Need("carries", id=entry), Need("docked", station=station), Need("home"), *((Need("crew", n=crew),) if crew else (Need("uncrewed"),))),
               launch(name, rocket, pad, [craft], [{"do": "cast", "parts": [stage]}, {"do": "meet", "name": names[station]}, {"do": "rest", "hours": hours}, {"do": "split", "parts": ["*"], "keep": names[station]}, {"do": "land", "site": site}],
                      orbit={"height_km": 220, "inclination": tilt}, waiting=[f"station:{station}"]), said, crew)


def gaganyaan(name: str, days: float, crew: int = 0) -> Task:
    return Task((Leg("flight", name, (Need("rocket", id="lvm3"), Need("carries", id="gaganyaan"), Need("orbit_once", world="earth", low_km=250), Need("home"), *((Need("crew", n=crew),) if crew else (Need("uncrewed"),))),
                     launch(name, "lvm3", "sriharikota/slp", [GAGANYAAN], [{"do": "cast", "parts": ["Upper stage (C25)"]}, {"do": "raise", "height_km": 400}, {"do": "rest", "hours": round(days * 24)}, {"do": "land", "site": ARABIAN}], orbit={"height_km": 170, "high_km": 400, "inclination": 51.5}), GAGANYAAN_SAID, crew),))


TASKS: dict[str, Task] = {
    # Artemis
    "artemis/a3-short-stack-rollout": Task(why=BUILT),
    "artemis/a3-tanking-test": Task(why="Leaks at the filling connections cannot be calculated from public figures."),
    "artemis/new-glenn-return": Task((to_orbit("new-glenn", "ccsfs/lc-36", 10000, "Return of New Glenn"),)),
    "artemis/a3-orion-integration": Task(why=HARDWARE),
    "artemis/a3-blue-moon-article": Task(why=HARDWARE),
    "artemis/a3-starship-article": Task(why=HARDWARE),
    "artemis/starship-florida": Task((Leg("flight", "First Starship from Florida", (Need("rocket", id="starship-v3"), Need("pad", id="ksc"), Need("orbit", world="earth", low_km=150)),
                                          starship("First Starship from Florida", load=44000), (*SHIP_SAID, "It carries 44 t, the heaviest load that Starship has carried so far.")),)),
    "artemis/a3-blue-moon-launch": Task((Leg("flight", "The Blue Moon test craft goes up", (Need("rocket", id="new-glenn"), Need("carries", id="blue-moon-mk2"), Need("orbit", world="earth", low_km=400, high_km=480)),
                                             launch("Blue Moon test craft", "new-glenn", "ccsfs/lc-36", [BLUE_TEST], [{"do": "cast", "parts": ["Second stage (GS2)"]}], orbit={"height_km": 439, "inclination": 33}), (*BLUE_TEST_SAID, A3_ORBIT)),)),
    "artemis/a3-launch": Task((Leg("flight", "Launch of Artemis III", (Need("rocket", id="sls-block-1"), Need("without", stage="Interim Cryogenic Propulsion Stage"), Need("carries", id="orion"), Need("orbit", world="earth", low_km=350, high_km=700), Need("crew", n=4)),
                                   launch("Artemis III", "sls-block-1", "ksc/lc-39b", [ORION], [{"do": "under", "name": "Blue Moon test craft"}, {"do": "cast", "parts": ["Core stage"]}, {"do": "raise", "height_km": 556}],
                                          orbit={"height_km": 150, "high_km": 1806, "inclination": 33}, waiting=["Blue Moon test craft"], **CORE_ONLY),
                                   ("In reality the core stage lets go in an orbit whose lowest point, about 30 km, lies inside the air, so that it falls back. Cortexa calculates no first orbit below 150 km; the way up is otherwise the same.", A3_ORBIT), 4),)),
    "artemis/a3-blue-moon-docking": Task((Leg("flight", "Orion meets the Blue Moon test craft", (Need("carries", id="orion"), Need("docked", part="Blue Moon test craft"), Need("rested", hours=48), Need("remains", part="Orion crew module"), Need("crew", n=4)),
                                              goes_on("Artemis III: two days with Blue Moon", "Orion crew module", [{"do": "meet", "name": "Blue Moon test craft", "patience_h": 48}, {"do": "rest", "hours": 48}, {"do": "split", "parts": ["European Service Module", "Orion crew module"], "keep": "Blue Moon test craft"}],
                                                      ["Blue Moon test craft"]), (), 4),)),
    "artemis/a3-starship-launch": Task((Leg("flight", "A Starship goes up to meet Orion", (Need("rocket", id="starship-v3"), Need("orbit", world="earth", low_km=350, high_km=460), Need("remains", part="Starship test craft")),
                                            starship("Starship test craft", {"name": "Starship test craft", "look": "service"}, orbit={"height_km": 382, "inclination": 33}, load=1000, waiting=["Orion crew module"], steps=[{"do": "under", "name": "Orion crew module"}, {"do": "cast", "parts": ["Cargo"]}]), (*SHIP_SAID, A3_ORBIT)),)),
    "artemis/a3-starship-docking": Task((Leg("flight", "Orion meets Starship", (Need("carries", id="orion"), Need("docked", part="Starship test craft"), Need("rested", hours=1), Need("remains", part="Orion crew module"), Need("crew", n=4)),
                                             goes_on("Artemis III: two hours with Starship", "Orion crew module", [{"do": "meet", "name": "Starship test craft"}, {"do": "rest", "hours": 2}, {"do": "split", "parts": ["European Service Module", "Orion crew module"], "keep": "Starship test craft"}],
                                                     ["Starship test craft"]), (), 4),)),
    "artemis/a3-return": Task((Leg("flight", "Artemis III comes home", (Need("carries", id="orion"), Need("home"), Need("crew", n=4)),
                                   goes_on("Artemis III: return", "Orion crew module", [{"do": "rest", "hours": 96}, {"do": "land", "site": PACIFIC}]), ("The place of the splashdown is not known more closely than “off California”. A point in the open sea is taken.",), 4),)),
    "artemis/mk1-landing": Task((lander("new-glenn", "ccsfs/lc-36", MK1, SHACKLETON, "Endurance lands beside Shackleton", SOUTH, (*MK1_SAID, "The ridge is taken where China has marked its own landing place beside the crater, because the co-ordinates chosen by Blue Origin are not in the register."), "blue-moon-mk1", "Second stage (GS2)"),)),
    "artemis/propellant-transfer": Task((
        Leg("target", "Launch of the target ship", (Need("rocket", id="starship-v3"), Need("orbit", world="earth", low_km=250), Need("remains", part="Target ship")), starship("Starship target ship", {"name": "Target ship", "look": "service"}), SHIP_SAID),
        Leg("second", "Launch of the second ship, docking and transfer", (Need("rocket", id="starship-v3"), Need("docked", part="Target ship"), Need("filled", part="Target ship", kg=1e4)),
            starship("Starship transfer of propellant", {"name": "Second ship", "look": "service"}, orbit={"height_km": 220}, waiting=["Target ship"],
                     steps=[{"do": "meet", "name": "Target ship"}, {"do": "fill", "parts": ["Second ship"], "into": "Target ship", "keep_kg": 3000}, {"do": "split", "parts": ["Second ship"], "keep": "Target ship"}]), SHIP_SAID))),
    "artemis/hls-tanking": Task((DEPOT, tanker("Depot", "The tankers fill the depot"))),
    "artemis/hls-uncrewed": Task((
        hls("The Starship lander fills its tanks"),
        Leg("landing", "Uncrewed landing and lift-off", (Need("carries", id="starship-hls"), SOUTH, Need("rose", world="moon"), Need("uncrewed")),
            goes_on("Uncrewed Starship landing", "Starship lander", [*to_the_moon(RIM), {"do": "rest", "hours": 24}, {"do": "up", "height_km": 100}]), (*HLS_SAID, *RIM_SAID)))),
    "artemis/blue-moon-uncrewed": Task((
        transfer(1), transfer(2), transfer(3), BLUE_JOIN,
        Leg("landing", "Uncrewed landing and lift-off", (Need("carries", id="blue-moon-mk2"), SOUTH, Need("rose", world="moon"), Need("uncrewed")),
            goes_on("Uncrewed Blue Moon landing", "Blue Moon Mark 2", [*to_the_moon(RIM), {"do": "rest", "hours": 24}, {"do": "up", "height_km": 100}]), (*STAGE_SAID, *RIM_SAID)))),
    "artemis/suit-orbit-test": Task(why="A suit worn by a person in open space. Cortexa calculates the suit's working day under Proving, but not this test."),
    "artemis/lander-certification": Task(why="A decision of NASA on the evidence of the steps before it."),
    "artemis/artemis-iv": Task((
        Leg("depot", "Launch of the depot", DEPOT.proves, DEPOT.plan, DEPOT.assumed), tanker("Depot", "The tankers fill the depot"), hls("The Starship lander fills its tanks"),
        Leg("crew", "Artemis IV: to the Moon, landing and return", (Need("rocket", id="sls-block-1"), Need("carries", id="orion"), Need("docked", part="Starship lander"), SOUTH, Need("stayed", world="moon", hours=24), Need("rose", world="moon"), Need("home"), Need("crew", n=4)),
            launch("Artemis IV", "sls-block-1", "ksc/lc-39b", [ORION],
                   [{"do": "cast", "parts": ["Interim Cryogenic Propulsion Stage"]}, {"do": "meet", "name": "Starship lander"}, {"do": "leave", "world": "moon", "days": 4, "height_km": 100, "site": RIM}, {"do": "stop", "height_km": 100}, {"do": "rest", "hours": 4},
                    {"do": "split", "parts": ["Starship lander"], "keep": "Orion in lunar orbit"}, {"do": "land", "site": RIM}, {"do": "rest", "hours": 48}, {"do": "up", "to": "Orion in lunar orbit"}, {"do": "cast", "parts": ["Starship lander"]}, {"do": "home", "days": 4, "land": True}],
                   orbit={"height_km": 200}, waiting=["Starship lander"]), (*HLS_SAID, *RIM_SAID, *SKIP_SAID, "Starship lander and Orion meet in Earth orbit and fly to the Moon together, as published for the case that NASA chooses Starship. How long the crew stays on the ground is assumed: two days."), 4))),
    "artemis/artemis-v": Task((
        transfer(1), transfer(2), transfer(3), BLUE_JOIN,
        Leg("wait", "Blue Moon flies ahead to the Moon", (Need("carries", id="blue-moon-mk2"), Need("orbit", world="moon", low_km=60, high_km=15000)),
            goes_on("Blue Moon flies ahead", "Blue Moon Mark 2", [{"do": "leave", "world": "moon", "days": 4, "height_km": 100, "high_km": 8500, "site": RIM}, {"do": "stop", "height_km": 100, "high_km": 8500}]),
            (*STAGE_SAID, "NASA said on 23 October 2026 that Blue Moon and Orion meet in a stretched orbit over the poles of the Moon, no longer in the nearly rectilinear one. Its size is not published in figures; a chart of NASA, as Ars Technica reports it, shows the docking about 8,500 km above the ground. Here the orbit reaches from 100 to 8,500 km.")),
        Leg("crew", "Artemis V: landing with Blue Moon and return to Orion", (Need("carries", id="orion"), Need("docked", part="Blue Moon Mark 2"), SOUTH, Need("stayed", world="moon", hours=24), Need("rose", world="moon"), Need("docked", part="Orion in lunar orbit"), Need("home"), Need("crew", n=4)),
            launch("Artemis V", "sls-block-1", "ksc/lc-39b", [ORION],
                   [{"do": "leave", "world": "moon", "days": 4.6, "height_km": 100, "high_km": 8500, "to": "Blue Moon Mark 2"}, {"do": "stop", "height_km": 100, "high_km": 8500}, {"do": "meet", "name": "Blue Moon Mark 2", "patience_h": 72},
                    {"do": "split", "parts": ["Transfer stage 3", "Blue Moon Mark 2"], "keep": "Orion in lunar orbit"}, {"do": "raise", "height_km": 100}, {"do": "land", "site": RIM}, {"do": "rest", "hours": 34},
                    {"do": "up", "to": "Orion in lunar orbit"}, {"do": "cast", "parts": ["Blue Moon Mark 2"]}, {"do": "home", "days": 3, "land": True}],
                   orbit={"height_km": 160, "high_km": 1806}, waiting=["Blue Moon Mark 2"]),
            ("The changed SLS with an upper stage from the Centaur V has no published figures. The present SLS stands in for it.", *RIM_SAID, "How long the crew stays on the ground is assumed: 34 hours. Orion keeps hardly any propellant beyond the way home from this orbit.",
             *SKIP_SAID), 4))),
    # the Moon Base and the commercial landers
    "moon-base/griffin-1": Task((lander("falcon-heavy", "ksc/lc-39a", GRIFFIN, {"place": "mons-mouton-plateau"}, "Griffin lands with the rover FLIP", SOUTH, GRIFFIN_SAID, "griffin", "Second stage"),)),
    "moon-base/trinity": Task((lander("falcon-9", "ksc/lc-39a", NOVA, at("moon", 7.4, -59.0, "Reiner Gamma"), "Nova-C lands at Reiner Gamma", Need("landed", world="moon", near=(7.4, -59.0), km=60), NOVA_SAID, "nova-c", "Second stage"),)),
    "moon-base/blue-ghost-2": Task((lander("falcon-9", "ccsfs/slc-40", GHOST, at("moon", -23.8, -177.7, "Far side, for LuSEE-Night"), "Blue Ghost lands on the far side", Need("landed", world="moon", far=True), ("The place on the far side is a choice of this calculation.",), "blue-ghost", "Second stage", height=100),)),
    "moon-base/capstone-02": Task(why="Two craft that practise flying beside each other. Cortexa calculates the way to a meeting, not the close flight."),
    "moon-base/viper-landing": Task((lander("new-glenn", "ccsfs/lc-36", MK1, {"place": "mons-mouton-plateau"}, "Blue Moon brings VIPER to the south pole", SOUTH, MK1_SAID, "blue-moon-mk1", "Second stage (GS2)"),)),
    "moon-base/moonfall": Task(why="Hopping drones. No figures are published, and Cortexa does not calculate such hops."),
    "moon-base/rover-delivery": Task(tuple(Leg(f"delivery-{n}", f"Blue Moon lands with {what}", (Need("rocket", id="new-glenn"), Need("carries", id="blue-moon-mk1"), SOUTH), launch(f"Delivery of {what}", "new-glenn", "ccsfs/lc-36", [MK1], to_the_moon({"place": "mons-mouton-plateau"})), MK1_SAID)
                                           for n, what in ((1, "the rover CLV-1"), (2, "the rover Pegasus")))),
    "moon-base/promise": Task(why="A nuclear-powered rover. Its masses are not published, and driving is not calculated yet."),
    "moon-base/ipex": Task((lander("falcon-9", "ccsfs/slc-40", GHOST, {"place": "haworth-region"}, "Blue Ghost lands beside Haworth", SOUTH, ("The rocket for this flight is not named in the register. Falcon 9 is taken, which carried the first Blue Ghost.",), "blue-ghost", "Second stage"),)),
    "moon-base/lunar-reactor-ready": Task(why=HARDWARE),
    "moon-base/pressurised-rover": Task(why="The masses of the rover and of the cargo version of Starship are not published."),
    "moon-base/surface-habitat": Task(why=UNKNOWN),
    "clps/im-4": Task((lander("falcon-9", "ksc/lc-39a", NOVA, {"place": "mons-mouton-region"}, "Nova-C lands near the south pole with PROSPECT", SOUTH, NOVA_SAID, "nova-c", "Second stage"),)),
    "clps/blue-ghost-3": Task((lander("falcon-9", "ccsfs/slc-40", GHOST, at("moon", 36.6, -40.7, "Gruithuisen domes"), "Blue Ghost lands at the Gruithuisen domes", Need("landed", world="moon", near=(36.6, -40.7), km=60),
                                      ("The rocket for this flight is not named in the register. Falcon 9 is taken, which carried the first Blue Ghost.",), "blue-ghost", "Second stage"),)),
    # China
    "china-crewed-moon/launch-rehearsal": Task(why=BUILT),
    "china-crewed-moon/lm10a-verification": Task((Leg("flight", "First flight of the Long March 10A", (Need("rocket", id="long-march-10a"), Need("orbit", world="earth", low_km=150)),
                                                      {"name": "First flight of the Long March 10A", "rocket": {"register": "long-march-10a"}, "pad": WENCHANG_301, "payload_kg": 10000, "orbit": {"height_km": 400}, "steps": []}, ("The satellite is not known. A test weight of 10 t is taken.", *PAD_301_SAID)),)),
    "china-crewed-moon/mengzhou-1": Task((station_visit("long-march-10a", WENCHANG_301, MENGZHOU_LOW, "mengzhou", "tiangong", "First flight of Mengzhou", "Second stage", 72, DONGFENG, (*MENGZHOU_LOW_SAID, *PAD_301_SAID), 41.5),)),
    "china-crewed-moon/lanyue-uncrewed": Task((Leg("flight", "Lanyue lands without crew", (Need("rocket", id="long-march-10"), Need("carries", id="lanyue"), Need("landed", world="moon"), Need("rose", world="moon"), Need("uncrewed")),
                                                   launch("Lanyue without crew", "long-march-10", WENCHANG_301, [LANYUE], [*to_the_moon({"place": "rimae-bode"}, days=4.5), {"do": "rest", "hours": 24}, {"do": "up", "height_km": 100}]), (*LANYUE_SAID, *PAD_301_SAID, *MARE_SAID)),)),
    "china-crewed-moon/full-rehearsal": Task((CHINA_LANDER, china_ship(0))),
    "china-crewed-moon/mengzhou-crewed": Task((station_visit("long-march-10a", WENCHANG_301, MENGZHOU_LOW, "mengzhou", "tiangong", "Mengzhou with crew", "Second stage", 120, DONGFENG, (*MENGZHOU_LOW_SAID, *PAD_301_SAID), 41.5, 3),)),
    "china-crewed-moon/wangyu-ready": Task(why="Tests of a real suit. Neither its mass nor its pressure is published."),
    "china-crewed-moon/crewed-landing": Task((CHINA_LANDER, china_ship(3))),
    "change-programme/change-7": Task((Leg("landing", "Chang’e-7 lands beside Shackleton", (Need("rocket", id="long-march-5"), SOUTH), launch("Chang’e-7", "long-march-5", "wenchang/lc-101", CHANG_E, to_the_moon(SHACKLETON, days=4.5, drop="Service craft")), CHANG_E_SAID),)),
    "change-programme/change-8": Task((Leg("landing", "Chang’e-8 lands near the south pole", (Need("rocket", id="long-march-5"), SOUTH), launch("Chang’e-8", "long-march-5", "wenchang/lc-101", [CHANG_E[0], {**CHANG_E[1], "name": "Chang’e-8 lander"}], to_the_moon({"place": "change-8-target"}, days=4.5, drop="Service craft")),
                                           ("Chang’e-8: no masses are published. The craft is taken to be as heavy as Chang’e-7.", *CHANG_E_SAID)),)),
    "ilrs/luna-26": Task(why=UNKNOWN),
    **{f"ilrs/ilrs-{n}": Task(why="The parts of the station are not designed in public. " + UNKNOWN) for n in range(1, 6)},
    # Starship
    "starship-development/booster-reuse": Task(why="Whether an engine and a tank bear a second flight cannot be calculated from public figures. The flight itself would be the same as any other."),
    "starship-development/long-duration": Task(why="How fast the propellant warms and boils away in a real ship is not published, and Cortexa does not calculate it yet."),
    "starship-development/pad-lc37": Task(why=BUILT),
    "starship-development/cabin-one": Task(why=HARDWARE),
    "starship-development/landing-legs": Task(why=HARDWARE),
    "mars-2028/starship-mars": Task(why="No measured drag and lift of Starship at the speed of a Mars entry are published. A landing calculated without them would be an invention."),
    # Blue Moon
    "blue-moon-development/be7-qualification": Task(why="Test firings of a real engine."),
    "blue-moon-development/mission-review-2028": Task(why="A review by people who know the unpublished design."),
    "blue-moon-development/ng-9x4": Task(why="No masses of the larger New Glenn are published."),
    # the suit
    **{f"axemu-development/{s}": Task(why="Work on the real suit. Mass and pressure of the AxEMU are not published.") for s in ("first-suit-assembled", "vibration-test", "vacuum-test", "life-test", "lander-interfaces", "certification")},
    # the reactor
    **{f"lunar-reactor/{s}": Task(why="Work on a nuclear reactor. Cortexa does not calculate it.") for s in ("component-radiation", "engineering-unit", "zero-power-test", "operation")},
    "lunar-reactor/selection": Task(why="A decision of NASA."),
    # stations in Earth orbit
    "commercial-stations/haven-1-launch": Task((Leg("flight", "Launch of Haven-1", (Need("rocket", id="falcon-9"), Need("carries", id="haven-1"), Need("orbit", world="earth", low_km=350, high_km=520), Need("remains", part="Haven-1")),
                                                    launch("Haven-1", "falcon-9", "ccsfs/slc-40", [own("Haven-1", 14600, look="station", model="haven-1.0", basis="published", diameter_m=4.4)], [{"do": "cast", "parts": ["Second stage"]}], orbit={"height_km": 425, "inclination": 51.6}),
                                                    ("The orbit is taken as 425 km high and inclined 51.6 degrees.",)),)),
    "commercial-stations/haven-1-crew": Task((Leg("flight", "The first crew of Haven-1", (Need("rocket", id="falcon-9"), Need("carries", id="crew-dragon"), Need("docked", part="Haven-1"), Need("rested", hours=240), Need("home"), Need("crew", n=4)),
                                                  launch("First crew of Haven-1", "falcon-9", "ksc/lc-39a", [of("crew-dragon")], [{"do": "cast", "parts": ["Second stage"]}, {"do": "meet", "name": "Haven-1"}, {"do": "rest", "hours": 720}, {"do": "split", "parts": ["*"], "keep": "Haven-1"},
                                                         {"do": "land", "site": PACIFIC}], orbit={"height_km": 220, "inclination": 51.6}, waiting=["Haven-1"]), ("The stay is taken as 30 days, the longest that is planned.",), 4),)),
    "commercial-stations/axiom-pptm": Task(why=UNKNOWN), "commercial-stations/axiom-hab": Task(why=UNKNOWN), "commercial-stations/starlab-launch": Task(why="The mass of Starlab is not published."),
    "commercial-stations/iss-end": Task(why="The break-up of the station in the air is not calculated."),
    # India
    "gaganyaan-programme/tv-d2": Task(why="An escape in the middle of a climb. Cortexa does not calculate escapes yet."),
    "gaganyaan-programme/g1": gaganyaan("Gaganyaan G1", 1), "gaganyaan-programme/g2": gaganyaan("Gaganyaan G2", 2), "gaganyaan-programme/h1": gaganyaan("Gaganyaan H1", 3, 3),
    # Mars
    "mars-2028/rosalind-environment": Task(why=HARDWARE), "mars-2028/sr1-build": Task(why=HARDWARE), "mars-2028/tianwen-3-build": Task(why=HARDWARE), "mars-2028/mto-build": Task(why=HARDWARE),
    "mars-2028/mto-delivery": Task((Leg("flight", "The relay orbiter leaves for Mars", (Need("rocket", id="new-glenn"), Need("toward", world="mars"))),)),
    "mars-2028/rosalind-launch": Task((Leg("flight", "Rosalind Franklin leaves for Mars", (Need("rocket", id="falcon-heavy"), Need("pad", id="ksc"), Need("carries", id="rosalind-franklin-lander"), Need("toward", world="mars")),
                                           launch("Rosalind Franklin", "falcon-heavy", "ksc/lc-39a", [of("rosalind-franklin-lander", p0={"dry_kg": 1700, "propellant_kg": 300, "thrust_n": 12000, "isp_s": 215, "shell": "cone", "diameter_m": 3.8})],
                                                  [{"do": "leave", "world": "mars", "days": 300, "site": {"place": "oxia-planum"}, "straight": True}]), ROSALIND_SAID := ("Rosalind Franklin: the mass of the new landing platform is not published. 2,000 kg at the entry are assumed, with 300 kg of propellant and engines of 12 kN and 215 s.",)),)),
    "mars-2028/rosalind-landing": Task((Leg("flight", "Rosalind Franklin lands", (Need("carries", id="rosalind-franklin-lander"), Need("landed", world="mars", near=(18.275, -24.632), km=60)),
                                            launch("Landing of Rosalind Franklin", "falcon-heavy", "ksc/lc-39a", [of("rosalind-franklin-lander", p0={"dry_kg": 1700, "propellant_kg": 300, "thrust_n": 12000, "isp_s": 215, "shell": "cone", "diameter_m": 3.8})],
                                                   [{"do": "leave", "world": "mars", "days": 300, "site": {"place": "oxia-planum"}, "straight": True}, {"do": "land", "site": {"place": "oxia-planum"}}]),
                                            (*ROSALIND_SAID, "Its heat shield is taken to behave like the American cone of 70 degrees, whose drag was measured, and one parachute stands for its two. The way from the Earth is calculated once more, because a landing begins with it.")),)),
    "mars-2028/sr1-launch": Task(why="A craft pushed for months by a weak electric engine. Cortexa does not calculate such ways yet, and its masses are not published."),
    "mars-2028/tianwen-3-launch": Task(tuple(Leg(k, f"The {what} leaves for Mars", (Need("rocket", id="long-march-5"), Need("toward", world="mars")), launch(f"Tianwen-3: {what}", "long-march-5", "wenchang/lc-101", [own(f"Tianwen-3 {what}", 5000)], [{"do": "leave", "world": "mars", "days": 300}]),
                                                 ("Tianwen-3: no masses are published. 5,000 kg are assumed for each of the two craft; the Long March 5 can send 6,000 kg to Mars as published.",)) for k, what in (("lander", "lander with ascent rocket"), ("orbiter", "orbiter with return craft")))),
    "mars-2028/relay-operating": Task(why="The traffic of a relay satellite is not calculated yet."),
    "mars-2028/skyfall-landing": Task(why="Helicopters released from a falling capsule. No figures are published."),
    "mars-2028/tianwen-3-return": Task(why=UNKNOWN), "china-mars/tianwen-3-landing": Task(why=UNKNOWN), "china-mars/tianwen-3-ascent": Task(why=UNKNOWN),
    "china-mars/tianwen-2-return": Task(why="The craft comes from an asteroid. Cortexa calculates ways between the Earth, the Moon and Mars only."),
    "commercial-crew/starliner-1": Task((station_visit("atlas-v-n22", "ccsfs/slc-41", STARLINER, "starliner", "iss", "Starliner-1", "Centaur III with two engines", 72, WHITE_SANDS, STARLINER_SAID, 51.6),)),
}
