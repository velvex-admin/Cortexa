"""Machines to begin from. Each is joined from the blocks alone; what it does is calculated, never entered (D-126)."""

from __future__ import annotations

from typing import Any

LB, KG_LB = 4.4482216, 0.45359237
NERVA = "Westinghouse Astronuclear Laboratory, Status of the development of NERVA (1970), NTRS 19700004945: 1,575 MW, 91 lb/s, above 4,000 °R, 75,000 lb of thrust, 825 s"
JPF = "Fleurial, Thermoelectrics for space and terrestrial power (JPL, 2012), slides 5, 13 and 15"
SHUTTLE = "Shuttle Flight Operations Manual, volume 2, Electrical power systems (JSC-12770, 1984), section 2.4 and figure 2-14"
NEXT = "Herman, NASA's Evolutionary Xenon Thruster: prototype model 1 thruster (2008), NTRS 20080012739"
IKAROS = "JAXA, Confirmation of photon acceleration of IKAROS, 9 July 2010"
DARPA = "DARPA, May 2025: 800 W over 8.6 km for 30 seconds"


def store(id: str, kind: str, name: str, substance: str = "", carries: list[str] | None = None, **values: float) -> dict[str, Any]:
    return {"id": id, "kind": kind, "name": name, "values": values, **({"substance": substance} if substance else {}), **({"carries": carries} if carries else {})}


def does(id: str, kind: str, name: str = "", equation: str = "", ports: dict[str, str] | None = None, new: bool = False, **values: float) -> dict[str, Any]:
    return {"id": id, "kind": kind, "new": new, "name": name, "ports": ports or {}, "values": values, **({"texts": {"equation": equation}} if equation else {})}


def goal(id: str, value: float, always: bool = False, most: bool = False) -> dict[str, Any]:
    return {"store": id, "is": "at_most" if most else "at_least", "value": value, "always": always}


def nerva() -> dict[str, Any]:
    hot = 4075 / 1.8  # K; the source says above 4,000 °R
    return {"place": "space", "hours": 0.25, "stores": [
        store("core", "body", "Reactor core", kg=5000, cp=1900, t0=hot, bears=2900), store("h2", "tank", "Hydrogen", "H2", kg=40000, room=40000, t=20), store("ship", "mover", "Rocket", carries=["h2"], kg=30000)],
        "processes": [does("fission", "nuclear", "Fission", ports={"body": "core"}, watt=1575e6, half=0),
                      does("nozzle", "nozzle", "Nozzle", ports={"tank": "h2", "body": "core", "mover": "ship"}, flow=91 * KG_LB, takes_up=100, ratio=5000, share=98)],
        "goals": [goal("ship", 5000)]}


def generator(watt: float, wk: float, zt: float, m2: float, wants: float) -> dict[str, Any]:
    return {"place": "space", "hours": 72, "stores": [
        store("heat", "body", "Plutonium oxide", kg=20, cp=600, t0=1270, bears=1700), store("shell", "body", "Housing with fins", kg=25, cp=900, t0=560, bears=650), store("bus", "bus", "Battery and lines", wh=200, start=50)],
        "processes": [does("decay", "nuclear", "Decay of plutonium-238", ports={"body": "heat"}, watt=watt, half=87.7), does("couples", "thermo", "Couples of silicon and germanium", ports={"hot": "heat", "cold": "shell", "bus": "bus"}, wk=wk, zt=zt),
                      does("leak", "conduct", "Insulation", ports={"from": "heat", "to": "shell"}, wk=0.55), does("fins", "radiate", "Fins", ports={"body": "shell"}, m2=m2, emits=0.88, takes=0.2, seen=0), does("craft", "load", "Spacecraft", ports={"bus": "bus"}, watt=wants)],
        "goals": [goal("bus", 100), goal("heat", 1373, True, True)]}


def shuttle(volts: float = 29.8, watt: float = 7000.0) -> dict[str, Any]:
    """32 cells in a row; hydrogen that burns gives 1.481 V for each."""
    share = volts / 32 / 1.481 * 100
    return {"place": "space", "hours": 24, "stores": [
        store("h2", "tank", "Hydrogen", "H2", kg=41.7, room=41.7, t=20), store("o2", "tank", "Oxygen", "O2", kg=354, room=354, t=90), store("water", "tank", "Water", "H2O", kg=0, room=400), store("bus", "bus", "Lines of the ship", wh=2000, start=50),
        store("stack", "body", "Stack of cells", kg=115, cp=900, t0=360, bears=383)],
        "processes": [does("cells", "turn", "Fuel cell", "2 H2 + O2 -> 2 H2O", {"energy": "bus", "warms": "stack"}, rate=watt * 3600 / (share / 100 * 15866100), share=share), does("ship", "load", "Users", ports={"bus": "bus"}, watt=watt),
                      does("cool", "radiate", "Cooling", ports={"body": "stack"}, m2=5.0, emits=0.85, takes=0.1, seen=0)],
        "goals": [goal("bus", 900, True), goal("water", 60)]}


def ion() -> dict[str, Any]:
    return {"place": "space", "hours": 720, "stores": [store("bus", "bus", "Lines", wh=5000, start=50), store("xe", "tank", "Xenon", "Xe", kg=200, room=200), store("craft", "mover", "Spacecraft", carries=["xe"], kg=1000), store("hull", "body", "Hull", kg=300, cp=900, t0=290, bears=340)],
            "processes": [does("sun", "cells", "Solar cells", ports={"bus": "bus"}, m2=17, share=30), does("engine", "ion", "Ion engine", ports={"bus": "bus", "tank": "xe", "mover": "craft", "waste": "hull"}, watt=6860, speed=4190 * 9.80665, share=71),
                          does("skin", "radiate", "Skin", ports={"body": "hull"}, m2=9, emits=0.85, takes=0.2, seen=20)], "goals": [goal("craft", 400)]}


def sail() -> dict[str, Any]:
    return {"place": "space", "hours": 720, "stores": [store("craft", "mover", "Spacecraft", kg=310)], "processes": [does("sail", "sail", "Sail", ports={"mover": "craft"}, m2=196, mirrors=26)], "goals": [goal("craft", 5)]}


def kilopower() -> dict[str, Any]:
    return {"place": "moon-ridge", "hours": 1000, "stores": [
        store("core", "body", "Reactor core", kg=230, cp=150, t0=1075, bears=1200), store("cold", "body", "Cold end and radiator", kg=200, cp=900, t0=400, bears=450), store("bus", "bus", "Battery and lines", wh=10000, start=50)],
        "processes": [does("fission", "nuclear", "Fission", ports={"body": "core"}, watt=43300, half=0, holds=1075), does("engines", "engine", "Stirling engines", ports={"hot": "core", "cold": "cold", "bus": "bus"}, wk=55, share=50),
                      does("wall", "conduct", "Insulation", ports={"from": "core", "to": "cold"}, wk=8.7), does("fins", "radiate", "Radiator", ports={"body": "cold"}, m2=40, emits=0.85, takes=0.3, seen=20), does("base", "load", "Base", ports={"bus": "bus"}, watt=9500)],
        "goals": [goal("bus", 4000, True), goal("core", 1150, True, True)]}


def rock() -> dict[str, Any]:
    return {"place": "moon-middle", "hours": 1417, "stores": [
        store("rock", "body", "Block of melted soil", kg=60000, cp=1100, t0=700, bears=1400), store("cold", "body", "Radiator", kg=300, cp=900, t0=300, bears=450), store("bus", "bus", "Battery and lines", wh=5000, start=50)],
        "processes": [does("mirror", "mirror", "Mirrors", ports={"body": "rock"}, m2=30, share=75), does("engine", "engine", "Stirling engine", ports={"hot": "rock", "cold": "cold", "bus": "bus"}, new=True, wk=12, share=45),
                      does("wall", "conduct", "Loose soil around it", ports={"from": "rock", "to": "ground"}, wk=3), does("fins", "radiate", "Radiator", ports={"body": "cold"}, m2=12, emits=0.88, takes=0.15, seen=10), does("house", "load", "House", ports={"bus": "bus"}, watt=1000)],
        "goals": [goal("bus", 500, True), goal("rock", 1400, True, True)]}


def beam() -> dict[str, Any]:
    return {"place": "moon-dark", "hours": 720, "stores": [
        store("ridge", "bus", "Station on the ridge", wh=20000, start=80), store("rover", "bus", "Rover in the crater", wh=3000, start=60), store("box", "body", "Box of the rover", kg=60, cp=900, t0=280, bears=320)],
        "around": {"sun": 1361, "lit": 100}, "processes": [
            does("cells", "cells", "Solar cells on the ridge", ports={"bus": "ridge"}, m2=12, share=30), does("beam", "beam", "Beam of light", ports={"from": "ridge", "to": "rover"}, watt=3500, laser=45, cells=50, km=10, wave=1070, sends=0.3, gets=0.6, blur=1.5),
            does("drive", "load", "Drive and drill", ports={"bus": "rover"}, watt=450, day=50), does("warm", "heater", "Heater", ports={"bus": "rover", "body": "box"}, watt=150, until=273), does("skin", "radiate", "Skin", ports={"body": "box"}, m2=2.5, emits=0.05, takes=0.1, seen=0)],
        "goals": [goal("rover", 500, True), goal("box", 263, True)]}


def rail() -> dict[str, Any]:
    return {"place": "moon-middle", "hours": 0.0035, "stores": [store("bank", "bus", "Capacitors", wh=25000, start=100), store("load", "mover", "Bucket with soil", kg=20), store("coils", "body", "Coils", kg=2000, cp=385, t0=250, bears=400)],
            "processes": [does("coils2", "motor", "Coils along the track", ports={"bus": "bank", "mover": "load", "waste": "coils"}, new=True, newton=20000, watt=7e7, share=80, track=2900)], "goals": [goal("load", 2380), goal("coils", 400, True, True)]}


def suit() -> dict[str, Any]:
    return {"place": "mars", "hours": 8, "stores": [
        store("wearer", "body", "Wearer and air in the suit", kg=90, cp=3500, t0=305, bears=311), store("ice", "body", "Block of ice in the pack", kg=20, cp=2100, t0=255, bears=300, melts=273, latent=334), store("cell", "bus", "Battery", wh=1200, start=100),
        store("o2", "tank", "Oxygen", "O2", kg=1.0, room=1.0), store("co2", "tank", "Breath, kept", "CO2", kg=0, room=2.0)],
        "processes": [does("life", "people", "One wearer at work", ports={"body": "wearer", "oxygen": "o2", "breath": "co2"}, people=2.2), does("pump", "pump", "Heat pump", ports={"cold": "wearer", "hot": "ice", "bus": "cell"}, new=True, watt=60, share=30, until=303),
                      does("wall", "conduct", "Layers of the suit", ports={"from": "wearer", "to": "air"}, wk=1.0), does("fan", "load", "Fans, radio, computer", ports={"bus": "cell"}, watt=60)],
        "goals": [goal("wearer", 311, True, True), goal("wearer", 300, True), goal("cell", 100, True), goal("o2", 0.05, True)]}


def empty() -> dict[str, Any]:
    return {"place": "moon-ridge", "hours": 24, "stores": [], "processes": [], "goals": []}


BEGIN: dict[str, dict[str, Any]] = {
    "empty": {"name": "An empty bench", "group": "New", "about": "Nothing on it. Add what holds something, then what carries it.", "make": empty},
    "nerva": {"name": "NERVA, a nuclear rocket", "group": "Historic", "about": "Tested in the United States until 1972, never flown. Hydrogen streams through a hot reactor and out of a nozzle.", "source": NERVA, "make": nerva},
    "rtg": {"name": "Generator of Galileo, Cassini and New Horizons", "group": "Historic", "about": "Heat of plutonium, couples of silicon and germanium, no moving parts.", "source": JPF, "make": lambda: generator(4410, 5.4, 0.53, 0.85, 270)},
    "shuttle": {"name": "Fuel cell of the Space Shuttle", "group": "Historic", "about": "Hydrogen and oxygen give electricity, warmth and drinking water.", "source": SHUTTLE, "make": shuttle},
    "ikaros": {"name": "IKAROS, the first sail on sunlight", "group": "Historic", "about": "Japan, 2010. Light pushed a film of 196 square metres. Measured: 1.12 mN. A perfect mirror would give 1.78, a black film 0.89; how much this film threw back is not published.", "source": IKAROS, "make": sail},
    "next": {"name": "Ion engine NEXT", "group": "Of today", "about": "Electricity throws xenon out at 41 kilometres a second.", "source": NEXT, "make": ion},
    "kilopower": {"name": "Kilopower, a small reactor", "group": "Of today", "about": "43 kW of heat, Stirling engines, about 10 kW of electricity.", "source": "Mason, A Comparison of Energy Conversion Technologies for Space Nuclear Power Systems (NASA, 2018)", "make": kilopower},
    "rock": {"name": "A night on stored heat", "group": "Forecast", "about": "Mirrors heat a block of melted lunar soil by day; an engine lives on it through the 14 days of night. Nobody has built it.", "make": rock},
    "beam": {"name": "Light into a dark crater", "group": "Forecast", "about": f"A laser on a sunny ridge feeds a rover ten kilometres away, where the Sun never shines. Shown so far: {DARPA}.", "make": beam},
    "rail": {"name": "A rail that throws soil from the Moon", "group": "Forecast", "about": "Coils speed a bucket up to the speed at which the Moon lets go. Only short models have run.", "make": rail},
    "suit": {"name": "A suit that loses no water", "group": "Forecast", "about": "A heat pump carries the wearer's warmth into a block of ice instead of boiling water away. All its figures are assumptions.", "make": suit},
}
