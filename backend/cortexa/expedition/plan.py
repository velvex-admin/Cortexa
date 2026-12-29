"""The plan of an expedition: every value with where it comes from (D-128)."""

from __future__ import annotations

from cortexa.proving.form import Field, Kind, Option

NASA = "NASA's landing study EDLAS (2018, NTRS 20200002905 and 20180006608)"
MAV = "Polsgrove and others, Human Mars Ascent Vehicle (NASA, 2017 and 2019, NTRS 20170003391, 20190001229)"
MTAS = "NASA, Mars Transportation Assessment Study (2023)"
HYBRID, MADE = ("drive", ("hybrid",)), ("makes", ("oxygen",))

KIND = Kind(
    "expedition", "Expedition to Mars", "People go to Mars, live there and come home.",
    (("aim", "What it is", "Who goes, where they land, and how long they stay."),
     ("way", "The way", "The planets stand where they really stand on and after 31 December 2026. A short stay asks for far more speed on the way home."),
     ("ship", "The ship", "The house that carries them through space, its stores and its drive."),
     ("landing", "The landing", "The air of Mars is too thin for parachutes at this size. A shield slows the craft, engines do the rest."),
     ("ground", "On the ground", "What must stand there before anybody lands."),
     ("climb", "Up again", "The craft that brings them back into orbit. Its oxygen may be made from the air of Mars."),
     ("care", "Reserves", "What is carried beyond what the calculation asks for.")),
    (
        Field("body", "aim", "World", options=(Option("mars", "Mars"),), start="mars"),
        Field("place", "aim", "Place", unit="text", start="Jezero"),
        Field("lat", "aim", "Latitude", "°", -60, 60, start=18.4446, basis="published", source="Landing place of Perseverance"),
        Field("lon", "aim", "Longitude", "°", -180, 180, start=77.4508, basis="published", source="Landing place of Perseverance"),
        Field("crew", "aim", "People", "", 1, 12, start=4.0, basis="estimate", source="Your choice"),
        Field("down", "aim", "Of them, land on Mars", "", 1, 12, start=4.0, basis="estimate", source="Your choice"),
        Field("stay", "aim", "Days at Mars", "days", 5, 1200, start=500.0, basis="estimate", source="Your choice", about="About 500 wait for the cheap way home; about 30 to 60 ask for a hard and dear one."),

        Field("wait", "way", "The crew sets out on day", "", 0, 5800, start=720.0, basis="estimate", source="Cortexa: the next cheap window", about="Day 0 is 31 December 2026. Cheap ways open every 780 days, near day 720 and day 1,500, and so on; day 4,499 is 26 April 2039. Until then the cargo goes ahead."),
        Field("go", "way", "Days on the way there", "days", 90, 400, start=240.0, basis="estimate", source="Your choice"),
        Field("back", "way", "Days on the way home", "days", 90, 450, start=280.0, basis="estimate", source="Your choice"),
        Field("past", "way", "Past Venus", options=(Option("no", "No"), Option("home", "On the way home", "Venus bends the way for nothing. With a short stay it often makes the way home possible at all."), Option("out", "On the way there")), start="no"),
        Field("begins", "way", "Begins from", options=(Option("high", "High orbit near the distance of the Moon", "400 by 400,000 km, as in NASA's study."), Option("low", "Low orbit, 400 km")), start="high"),
        Field("orbit", "way", "Orbit round Mars", options=(Option("1 sol", "One Martian day"), Option("5 sol", "Five Martian days", "Easier to reach and to leave from afar, harder to reach from the ground.")), start="1 sol"),
        Field("ends", "way", "At the Earth", options=(Option("orbit", "It brakes into the high orbit"), Option("direct", "A capsule falls straight into the air")), start="direct"),

        Field("house", "ship", "Empty ship for the crew", "t", 5, 300, start=28.0, basis="estimate", source="Order of size of NASA's transit habitat without its stores"),
        Field("capsule", "ship", "Capsule for the last way", "t", 0, 40, start=10.0, basis="estimate", source="Order of size of a capsule for four people"),
        Field("water_back", "ship", "Water won back", "%", 0, 100, start=98.0, basis="measured", source="Space station, 2023: 98 %"),
        Field("oxygen_back", "ship", "Oxygen won back from breath", "%", 0, 100, start=47.0, basis="estimate", source="Half is the limit of the station's method"),
        Field("sure", "ship", "Certainty that no spare part runs out", "%", 50, 99.99, start=99.0, basis="estimate", source="Your choice", about="By the 50 units of the space station's life support."),
        Field("drive", "ship", "Drive", options=(Option("chemical", "Oxygen and methane"), Option("nuclear", "Hydrogen through a reactor", "Tested on the ground until 1972, never flown.", "nuclear-thermal-propulsion"), Option("hybrid", "Electric with a reactor, and oxygen with methane near the planets", "", "nuclear-electric-propulsion")), start="chemical"),
        Field("isp", "ship", "Specific impulse of the main engines", "s", 200, 1500, start=360.0, basis="published", source=MTAS + ": oxygen and methane 360 s, nuclear 900 s", about="Set 900 for the nuclear drive."),
        Field("tanks", "ship", "Tanks and engines, of the propellant", "%", 3, 120, start=12.0, basis="estimate", source="Order of size; hydrogen needs large tanks: about 35 %"),
        Field("megawatt", "ship", "Power for the electric engines", "MW", 0.05, 200, start=1.8, basis="published", source=MTAS, only=HYBRID),
        Field("electric_isp", "ship", "Their specific impulse", "s", 800, 20000, start=2600.0, basis="published", source=MTAS, only=HYBRID),
        Field("electric_share", "ship", "Their efficiency", "%", 5, 95, start=60.0, basis="estimate", source="Order of size of large Hall engines", only=HYBRID),
        Field("kg_kw", "ship", "Reactor and radiators for each kilowatt", "kg/kW", 0.5, 200, start=12.0, basis="published", source=MTAS + ": about 12 for the power system alone", only=HYBRID),
        Field("lift", "ship", "One launch brings into the first orbit", "t", 5, 500, start=45.0, basis="estimate", source="Order of size of the largest rockets for the high orbit"),
        Field("launches", "ship", "Launches that you allow for the ship", "", 1, 200, start=12.0, basis="estimate", source="Your choice"),

        Field("shape", "landing", "Craft", options=(Option("inflatable", "Shield that is blown up, 16 m wide", "Launched folded. A model of 6 m has flown at the Earth.", "inflatable-heat-shield"), Option("wings", "Long body that glides", "Steers itself far, but falls faster."), Option("capsule", "Rigid capsule, 10 m wide")), start="inflatable"),
        Field("payload", "landing", "Payload of each lander", "t", 0.5, 150, start=25.0, basis="published", source="NASA asks for 25 t and more in its architecture of December 2026"),
        Field("landers", "landing", "Landers", "", 1, 40, start=4.0, basis="estimate", source="Your choice"),
        Field("wide", "landing", "Width of the shield, against NASA's", "times", 0.5, 3, start=1.1, basis="estimate", source="Your choice"),
        Field("thrust", "landing", "Thrust that may be used", "kN", 10, 20000, start=800.0, basis="estimate", source=NASA + ": 640 for 20 t"),
        Field("landing_isp", "landing", "Specific impulse", "s", 200, 480, start=360.0, basis="published", source=MTAS),
        Field("most_g", "landing", "Greatest load for people who were weightless for months", "g", 1, 15, start=5.0, basis="estimate", source="Order of size; NASA's studies stay below about five"),

        Field("home", "ground", "House, rover and tools", "t", 1, 500, start=30.0, basis="estimate", source="Your choice"),
        Field("kw", "ground", "Electricity on the ground", "kW", 1, 5000, start=40.0, basis="estimate", source="Your choice; NASA's reactors for the ground give 10 to 40"),
        Field("kw_kg", "ground", "Its mass for each kilowatt", "kg", 5, 1000, start=170.0, basis="estimate", source="Order of size of small reactors with their radiators"),
        Field("live_kw", "ground", "Of it, the crew's house needs", "kW", 0, 1000, start=15.0, basis="estimate", source="Order of size"),
        Field("cover", "ground", "Soil over the crew's house", "g/cm²", 0, 1000, start=0.0, basis="estimate", source="Your choice; 75 g/cm² is about half a metre", about="It keeps off a part of the cosmic rays. The air of Mars above it already does the most."),
        Field("outside", "ground", "Hours a day outside the house", "h", 0, 16, start=3.0, basis="estimate", source="Order of size"),
        Field("makes", "ground", "Propellant for the way up", options=(Option("oxygen", "The oxygen is made there", "", "moxie"), Option("none", "All of it is brought along")), start="oxygen"),
        Field("kwh_kg", "ground", "Electricity for each kilogram of oxygen", "kWh/kg", 5, 200, start=12.0, basis="estimate", source="Nature asks 4.9; MOXIE needed about 50 at a hundredth of the size", only=MADE),
        Field("ahead", "ground", "Days that the plant works before the crew sets out", "days", 10, 2000, start=480.0, basis="estimate", source="From one window to the next, less the way", only=MADE),
        Field("runs", "ground", "Of these, it works", "%", 1, 100, start=80.0, basis="estimate", source="Order of size", only=MADE),

        Field("cabin", "climb", "Cabin without people", "t", 0.5, 50, start=4.2, basis="published", source=MAV),
        Field("cargo", "climb", "Samples", "kg", 0, 20000, start=250.0, basis="published", source=MAV),
        Field("up_thrust", "climb", "Thrust at lift-off", "kN", 20, 20000, start=300.0, basis="published", source=MAV),
        Field("up_isp", "climb", "Specific impulse", "s", 200, 480, start=360.0, basis="published", source=MTAS),
        Field("up_dry", "climb", "Empty stages, of the propellant", "%", 5, 60, start=15.7, basis="published", source=MAV + ", from its table of masses"),
        Field("up_spare", "climb", "Speed kept for the meeting and for bad days", "m/s", 0, 3000, start=900.0, basis="measured", source="What NASA's own vehicle has left over in this calculation"),

        Field("dose", "care", "Radiation that you allow for each", "mSv", 50, 5000, start=1500.0, basis="estimate", source="Two and a half times NASA's limit of 600. Which ways keep that one stands under “What is possible”"),
        Field("ship_more", "care", "More propellant for the ship", "%", 0, 100, start=5.0, basis="estimate", source="Your choice"),
        Field("land_more", "care", "More propellant for each landing", "%", 0, 200, start=20.0, basis="estimate", source="Your choice"),
        Field("food_more", "care", "More stores", "%", 0, 200, start=10.0, basis="estimate", source="Your choice"),
    ),
    aim=("body", "place", "lat", "lon", "crew", "down", "stay"),
)

OUTLINES = {
    "long": {"name": "Four people, 500 days on Mars", "about": "The cheap way: there with one window, home with the next. Oxygen for the way up is made there before anybody leaves the Earth.", "values": {}},
    "short": {"name": "Thirty days on Mars, home by the hard way", "about": "As NASA studied for 2039, with a nuclear drive. Little time on Mars, a dear way home.", "values": {"stay": 30.0, "down": 2.0, "wait": 860.0, "go": 380.0, "back": 380.0, "dose": 1500.0, "drive": "nuclear", "isp": 900.0, "tanks": 35.0, "launches": 30.0, "landers": 3.0, "home": 15.0, "ends": "orbit", "orbit": "5 sol"}},
    "electric": {"name": "With a reactor and electric engines", "about": "Small push for months between the planets, oxygen and methane only near them.", "values": {"drive": "hybrid", "go": 300.0, "back": 300.0, "stay": 400.0, "dose": 1500.0, "kw": 45.0, "launches": 12.0, "orbit": "5 sol"}},
    "large": {"name": "Seventy-five tonnes in one landing", "about": "Twelve people and a town to begin with. The limit is the landing.", "values": {"crew": 12.0, "down": 12.0, "payload": 75.0, "landers": 5.0, "wide": 1.9, "thrust": 2600.0, "home": 120.0, "kw": 120.0, "live_kw": 40.0, "cabin": 9.0, "up_thrust": 600.0, "house": 80.0, "capsule": 25.0, "launches": 45.0, "lift": 100.0}},
    "swing": {"name": "Home past Venus in 2039, as NASA plans it", "about": "NASA's own days: out on 26 April 2039, 39 days at Mars, home past Venus after 690 days in all, with a nuclear drive.", "values": {"stay": 39.0, "down": 2.0, "wait": 4499.0, "go": 296.0, "back": 354.0, "past": "home", "dose": 1500.0, "drive": "nuclear", "isp": 900.0, "tanks": 35.0, "launches": 30.0, "landers": 3.0, "home": 15.0, "ends": "orbit", "orbit": "5 sol"}},
    "career": {"name": "Within NASA's limit of radiation, 2035", "about": "Found by Cortexa: out in the summer of 2035, when the Sun should be active and holds off cosmic rays; short ways with a nuclear drive; a house under half a metre of soil.", "values": {"wait": 3140.0, "go": 120.0, "stay": 620.0, "back": 140.0, "dose": 600.0, "cover": 75.0, "outside": 3.0, "drive": "nuclear", "isp": 900.0, "tanks": 35.0, "ahead": 600.0, "landers": 5.0}},
}


def begin(which: str) -> dict:
    return KIND.clean(KIND.begin() | OUTLINES[which]["values"])
