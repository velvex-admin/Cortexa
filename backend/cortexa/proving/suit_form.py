"""What a suit is described by."""

from __future__ import annotations

from cortexa.proving.form import PLACE, Field, Kind, Option

STUDY, BASIS_127, GEMINI, FABRICS = ("NASA Mars suit pack study, ICES-2026-158", "NASA Mars suit mass study, ICES-2026-127", "NASA CR-216, table 2-8 (1965)",
                                     "NASA fabric tests, ICES-2026-164")
FLAT = "Trevino and others, insulation for a Mars suit (NASA 20100042640)"

SUIT = Kind(
    "suit", "Suit for work outside",
    "A garment that holds pressure and a pack that keeps the wearer alive.",
    (("aim", "What it must do", "The place, the length of a working day and the person it is for. Every test asks whether the suit does this."),
     ("garment", "Pressure garment", "The part that holds the pressure and is worn."),
     ("cover", "Insulation and cover", "What lies between the pressure garment and the outside."),
     ("oxygen", "Oxygen", "What is breathed, what leaks and what is kept for an emergency."),
     ("co2", "Carbon dioxide", "How breath is cleaned."),
     ("cooling", "Cooling and heating", "How the heat of the body and the electronics leaves the suit."),
     ("power", "Power", "Battery and electronics."),
     ("load", "Load", "What the wearer carries.")),
    (
        *PLACE,
        Field("begins", "aim", "Work begins at", "o'clock", 0, 23.99, start=8.0, about="Local time on Mars. On the Moon the day lasts four weeks, and the tests use the height of the Sun instead.",
              only=("body", ("mars",))),
        Field("night", "aim", "Must it work at night?", options=(Option("no", "No, by day only"), Option("yes", "Yes, by night as well")), start="no",
              about="A night on Mars lasts half a day, one on the Moon two weeks. If the answer is yes, the tests include it."),
        Field("hours", "aim", "Hours of work outside", "h", 0.5, 24, start=8.0, basis="published", source="Longest day compared by NASA for Mars, ICES-2026-126"),
        Field("wearer", "aim", "Mass of the wearer", "kg", 35, 140, start=82.0, basis="published", source=f"Man of the 50th percentile, {BASIS_127}"),
        Field("uptake", "aim", "Greatest oxygen uptake of the wearer", "ml/min/kg", 15, 80, start=42.0, basis="published", source=f"Within the astronaut range of 23 to 58, {BASIS_127}",
              about="A measure of fitness: how much oxygen the body can use at its limit."),
        Field("work", "aim", "How hard the work is", options=(
            Option("nasa", "NASA's assumption for Mars", "352 W on average, with a quarter of an hour at 530 W in every hour"),
            Option("apollo", "As measured on the Moon", "272 W all the time, the average of all Apollo moonwalks"),
            Option("own", "Own figure")), start="nasa"),
        Field("work_w", "aim", "Work rate", "W", 80, 1200, only=("work", ("own",)), about="Heat the body produces while it works."),
        Field("return_min", "aim", "Time to reach safety in an emergency", "min", 5, 240, start=30.0, basis="published",
              source="Reserve pack of Apollo: 30 minutes", about="The emergency oxygen must last this long with the suit flushed openly."),

        Field("pressure", "garment", "Pressure inside", "kPa", 15, 101.4, start=29.6, basis="published", source=f"4.3 psi, {STUDY}", register="pressure_pa", scale=1e-3,
              about="Pure oxygen at this pressure. A higher one lets the wearer leave the cabin sooner and makes the joints stiffer."),
        Field("trunk", "garment", "Diameter of the trunk", "cm", 20, 90, start=42.0, basis="estimate", source="Chest of a grown person with clearance"),
        Field("limb", "garment", "Diameter of the thickest limb", "cm", 8, 45, start=22.0, basis="estimate", source="Thigh of a grown person with clearance"),
        Field("strength", "garment", "Breaking strength of the pressure fabric", "N/cm", 1, 20000,
              about="Force at which a strip one centimetre wide tears. 168 lbf/in (294 N/cm) was calculated for the polyester fabric of a NASA elbow joint (1981). "
                    "The strength of the fabrics of real suits is not published."),
        Field("strength_trunk", "garment", "Breaking strength at the trunk", "N/cm", 1, 200000, optional=True, about="Only if the trunk is made of something stronger, for example a hard shell."),

        Field("insulation", "cover", "Insulation", options=(
            Option("foil", "Foil layers", "As in every suit so far. Excellent in a vacuum; on Mars the gas between the layers carries the heat.", "a7lb"),
            Option("fibre", "Fine fibre", "The best fibre measured by NASA: 18 mW/(m K) at the pressure of Mars.", "mars-suit-study"),
            Option("aerogel", "Aerogel", "A solid full of tiny pores: 8 mW/(m K) in thin air. No finished garment exists.", "aerogel-suit-insulation"),
            Option("own", "Own material")), start="foil"),
        Field("k_vacuum", "cover", "Its conductivity in a vacuum", "mW/(m K)", 0.1, 1000, only=("insulation", ("own",))),
        Field("k_mars", "cover", "Its conductivity at the pressure of Mars", "mW/(m K)", 0.1, 1000, only=("insulation", ("own",))),
        Field("thickness", "cover", "Thickness of the insulation", "mm", 0.5, 100, start=5.0, basis="estimate", source="Order of size of today's layered covers"),
        Field("area", "cover", "Outer surface, pack included", "m²", 1, 8, start=3.6, basis="estimate", source=f"3.05 m² for a Gemini suit ({GEMINI}) and 1.14 m² for a pack ({STUDY}), less what covers each other"),
        Field("absorbs", "cover", "Sunlight taken up, clean", "share", 0.02, 1, start=0.20, basis="published", source=STUDY),
        Field("absorbs_dusty", "cover", "Sunlight taken up, dusty", "share", 0.02, 1, start=0.36, basis="measured", source=f"{FABRICS}: 0.362 after vacuum cleaning"),
        Field("emits", "cover", "Heat radiated", "share", 0.02, 1, start=0.84, basis="published", source=STUDY),
        Field("joints", "cover", "Further heat path through gloves, boots and window", "W/K", 0, 20, start=0.0, basis="estimate", source="Nothing is published; 0 leaves it out", optional=True),

        Field("oxygen", "oxygen", "Oxygen carried", "kg", 0.01, 20, start=0.77, basis="published", source="xEMU", register="oxygen_kg"),
        Field("leak", "oxygen", "Leak", "g/h", 0, 500, start=9.8, basis="measured", source="Average of six excursions of Apollo 15 and 16", register="leak_kg_h", scale=1000),
        Field("reserve", "oxygen", "Emergency oxygen", "kg", 0, 20, start=1.3, basis="estimate", source=f"Worked out: 30 minutes at the 5.6 lb an hour of {STUDY}"),
        Field("maker", "oxygen", "Oxygen made on the way", options=(
            Option("none", "None"),
            Option("plasma", "Plasma that splits carbon dioxide", "Hefei, November 2026: more than half of the gas split in the laboratory. How much oxygen it gives has not been published.", "plasma-co2-splitting"),
            Option("lithium", "Lithium cell that makes carbon and oxygen", "Nanjing and Fudan, 2025. Its output has not been published.", "lithium-co2-splitting"),
            Option("own", "Own device")), start="none"),
        Field("maker_rate", "oxygen", "Oxygen it makes", "g/h", 0.01, 2000, only=("maker", ("plasma", "lithium", "own"))),
        Field("maker_power", "oxygen", "Power it needs", "W", 0.1, 20000, only=("maker", ("plasma", "lithium", "own"))),

        Field("scrubber", "co2", "Method", options=(
            Option("lioh", "Lithium hydroxide", "Used up once. Gives off heat.", "a7lb"),
            Option("metox", "Metal oxide", "Baked out after each use.", "emu"),
            Option("swing", "Beds that a vacuum clears", "Work without end where the outside is a vacuum. On Mars they need a pump.", "suit-swing-bed"),
            Option("own", "Own method")), start="lioh"),
        Field("co2_capacity", "co2", "Carbon dioxide it can take up", "kg", 0.01, 20, start=1.0, basis="estimate", source="Need of about 100 g an hour",
              only=("scrubber", ("lioh", "metox", "own")), register="co2_capacity_kg"),
        Field("co2_power", "co2", "Power of the pump or fan for it", "W", 0, 2000, start=0.0, basis="estimate", source="Fan counted with the electronics", optional=True),

        Field("cooler", "cooling", "Method", options=(
            Option("sublimator", "Ice that turns to vapour (sublimator)", "As on Apollo and the station. Needs a vacuum; NASA calls it unworkable on Mars.", "emu"),
            Option("membrane", "Water that evaporates through a membrane", "Its force falls with the pressure outside; tried up to 1,333 Pa.", "suit-water-membrane-evaporator"),
            Option("pumped", "Membrane with a vacuum pump", "NASA's assumption for Mars: 75 W for the pump. It works at any pressure.", "mars-suit-study"),
            Option("radiator", "Radiator alone", "Loses no water. Works only when the surroundings are cold enough.", "mars-suit-study")), start="membrane"),
        Field("cooling_w", "cooling", "Greatest cooling in a vacuum", "W", 1, 5000, start=810.0, basis="published", source="xEMU evaporator", only=("cooler", ("sublimator", "membrane", "pumped")), register="cooling_w"),
        Field("water", "cooling", "Cooling water", "kg", 0, 30, start=4.5, basis="published", source="Station suit", only=("cooler", ("sublimator", "membrane", "pumped")), register="cooling_water_kg"),
        Field("radiator", "cooling", "Radiator", "m²", 0, 5, start=0.0, basis="estimate", source="None in today's suits; the back of a pack offers 0.86 to 1.14 m²", optional=True,
              about="It carries off what it can, and the water does the rest."),
        Field("heater", "cooling", "Heater", "W", 0, 1000, start=0.0, basis="estimate", source="None", optional=True),

        Field("battery", "power", "Battery", "Wh", 1, 20000, start=756.0, basis="published", source="xEMU primary battery", register="battery_wh"),
        Field("electronics", "power", "Fan, pump, radio and electronics", "W", 1, 2000, start=48.0, basis="measured", source="Apollo 15 to 17", register="power_w"),

        Field("garment_kg", "load", "Mass of the garment", "kg", 1, 300, start=42.0, basis="published", source=f"Greatest garment mass, {BASIS_127}"),
        Field("pack_kg", "load", "Mass of the pack, filled", "kg", 0, 300, start=62.0, basis="published", source=f"Greatest pack mass, {BASIS_127}"),
        Field("tools_kg", "load", "Tools and samples carried", "kg", 0, 100, start=23.0, basis="published", source=f"50 lb, {BASIS_127}"),
    ),
    ("a7lb", "emu", "xemu"),
    aim=("body", "place", "lat", "lon", "begins", "night", "hours", "wearer", "uptake", "work", "work_w", "return_min", "tools_kg"),
)
