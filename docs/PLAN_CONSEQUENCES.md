# Cortexa: consequences. Plan for the next build (releases 2.15 to 2.22)

Accepted by the owner on 27 December 2026. What is built stands in `PROJECT_STATE.md`.

## Context

Cortexa 2.14.0 calculates flights, stays, drives and inventions, but an action has few consequences. A satellite too large still flies. A booster that lands has no history. A satellite in orbit is taken as working. A flight fails only for too little propellant, or when the owner sets one engine failure. Nothing that fails harms anything else.

On 26 December 2026 the owner asked for purpose and consequences in everything (five stages, agreed), and then for more: failures that were not foreseen, a search for their cause, a tab of known faults, flights that cannot be made for safety reasons, and harm that spreads: an explosion in orbit whose fragments endanger other satellites and the owner's whole operations. The owner asked for the research and the details first, so that nothing has to be found out during the build.

Three decisions of the owner of that day shape the plan:

1. **As built.** Unforeseen faults come from differences between each built part and its drawing, fixed by a rule when the part is built and hidden until a test, an inspection or a flight shows them.
2. **Add up the risk.** Rare harm is decided without dice: the calculated risk is added day by day; when the sum reaches one whole hit, the most exposed object is hit.
3. **Grounded as in reality.** After a failure the type does not fly until the cause is named, something is changed, and the change is shown in a test.

Nothing was built or changed while planning.

## 1. The plan on one page

| Stage | Release | After it you can | Finished only when |
|---|---|---|---|
| **0 Foundations** | 2.15 | See a day count beside the fixed date. Every booster, ship, capsule, pad, recovery ship and satellite is a thing with a serial number, a place, a state and a history | The real fleet of 31 December 2026 stands in Cortexa with its real flight counts |
| **1 Does it fit?** | 2.15 | Be refused when a payload is too wide, too tall, too heavy for its adapter or sits too high. The refusal names the reason and the rockets that could carry it | Real pairs of payload and rocket are judged as in reality, and the known misfits are refused |
| **2 The life of a booster** | 2.16 | Fly the same booster again after its real path: landing, ship, port, inspection, hangar, pad. The same for fairing halves, capsules, recovery ships and pads | The real Falcon 9 launches of 2026 can be served by the rules with the real fleet, with about the real days between flights |
| **3 Satellites that work, or do not** | 2.17 | Launch a satellite and see that it serves nothing until it is commissioned, controlled, heard, licensed and has users. Build or rent what is missing | The known shares of contact come out, and the real cases of useless satellites are reproduced |
| **4 Faults with causes** | 2.18 | Lose a flight for a physical reason nobody set. Write down beforehand what could go wrong. Afterwards search the readings, close a fault tree, name the cause or give up and read it under "Known faults". The type stays grounded until the change is shown | Real failures with known causes, entered as they were, give the real time of failure and the real end; hidden causes are found from the readings |
| **5 Starship goes on** | 2.19 | Set objectives and a prediction, fly, compare, change, fly again: reflight, long stay, propellant transfer flight by flight, depot, Moon | The sixteen real flights, entered with their real faults, lead to the published findings |
| **6 Flights that may not be made** | 2.20 | Be refused a flight over people, beside a crewed station, with a grounded type or without an abort for the crew. See what a destroyed rocket and an explosion on the pad do: where the pieces fall, what is damaged, how long the pad is out of use | Blast and fall agree with real events; real approved and refused directions are judged as in reality |
| **7 Orbit: fragments and what they do** | 2.21 | See an explosion or collision in orbit make fragments that spread, force warnings and avoidance manoeuvres on your satellites and the stations, and in time destroy others. Rules for leaving orbit clean are checked | The fragments of real break-ups are reproduced in number and spread, and the real numbers of avoidance manoeuvres come out |
| **8 Sound** | 2.22 | Hear each engine as calculated from thrust, exhaust speed, nozzle and distance; also the booms of a returning stage and an explosion | Falcon 9, SLS and Starship agree with their measured levels and pitch |

Sound is independent of the rest and can be moved forward at any time. Stage 4 stands before Starship because the real Starship flights can only be entered "with their real faults" once faults exist.

Each stage is one release that can be installed and tried. I give no dates. Stages 4, 6 and 7 are each as large as a whole earlier stage of Cortexa 2.

## 2. Rules of this plan

1. **The date stays 31 December 2026 (D-79).** The sky does not move. Beside it stands a count of days: day 0 is the freeze. A day passes only when the owner lets it pass. Everything that takes time in reality takes days here: a booster on its way back, an inspection, a repair, a licence, an investigation, fragments spreading.
2. **Nothing by chance (D-81), made precise.** Three sources of a failure, none of them dice:
   - *Physics:* the design or the plan breaks a limit under the conditions of that day.
   - *As built:* a built thing differs from its drawing by amounts that a fixed rule sets from its serial number. The owner cannot see them; a test, an inspection or a flight can. The same world and the same serial number always give the same amounts, and a file for others repeats them. This stands in for the scatter of real production. It is a rule of Cortexa, and every result that rests on it says so.
   - *Chosen:* the owner sets a fault, or flies a real failure as it happened.
3. **Rare harm is added up.** Where reality has a small probability each day, Cortexa adds the calculated risk; at one whole event it happens to the most exposed object. The page always shows the sum and says that the day is a rule of Cortexa.
4. **A failed type is grounded** until cause, change and proof are there. Giving up reveals the cause and is recorded as "revealed, not found".
5. **What is not published stays empty (D-80).** Where a limit of a real rocket is unknown, Cortexa does not judge it and says "not judged".
6. **A calculation can only produce the failures whose physics it contains.** Each flight lists what was watched and what was not. Faults of workmanship, dirt and material cannot arise from a formula; they exist in Cortexa only as "as built" differences, and their sizes are assumptions unless a source gives them.
7. **People.** A crewed flight that is lost is recorded soberly as "crew lost". It grounds the type and ends the programme step. Nothing is dramatised.
8. **No new program from outside.** Everything is calculated with what is installed. Two small tables are added (people per square of the Earth; objects in orbit by height), each from a public source that allows it.

## 3. Stage 0: foundations (in release 2.15)

**Days.** A number, "Day 0" at first, shown beside the date everywhere. Three ways it moves: "Go on to the next event", "Go on to day N", and never by itself. A flight happens on the day it is started and shows its own clock as today (D-79); what it used is busy for the flight's true length.

**Things.** A booster, a ship, a capsule, a fairing half, a recovery ship, a pad, a tower, a satellite, a station: each is a thing with a serial number, a type (a register entry or a version of the owner's design), a place, a state, a count of flights, the day it is free again, and a history that cannot be rewritten. The real ones of 31 December 2026 are there from the start, each with its source (R9, R7): the 26 active Falcon boosters with their flight counts, from B1067 with 37 flights to the newest; the recovery ships, two for Falcon and one now carrying Starship stages; the landing places on land; the Dragon capsules with their flights; the fairing ships; the Starship vehicles of flight 16 at Starbase and Booster 24 in Florida; the pads with their real state (the wrecked New Glenn pad, the grounded Vulcan).

**Work.** Whatever takes time is a piece of work with a first and a last day and the things it keeps busy. A thing that is busy cannot be used; Cortexa says until which day and offers to go on to it.

**Readings.** Every flight keeps what its instruments would have measured, for later comparison and for the search for a cause (Stage 4).

New page **Fleet**: the things, where they are, what they wait for, a time line of the work.

## 4. Stage 1: does it fit?

**What you see.** In the form of a flight, under "It carries": height and width of the payload, and for several satellites how many stand in a layer and how many layers. A small drawing shows the payload inside the usable space of the chosen fairing. A flight that does not fit is refused before it is calculated.

**What is judged**

| Check | Rule | Where the limits come from |
|---|---|---|
| Width and height | The payload must lie inside the usable space at every height, not inside the outer shell | Profiles from the makers' guides (appendix R) |
| Adapter | Mass at most that of the chosen adapter | Guides (appendix R) |
| Height of the centre of mass | Below the published line for that mass | Ariane 6 gives formulas; Falcon a graph (appendix R) |
| Stiffness | Lowest own frequency above the rocket's demand, where the payload states one | Guides (appendix R) |
| Loads | Shown: light payloads are shaken harder (Falcon: up to 8.5 g below 1.8 t) | Guides (appendix R) |
| Reach | As today: propellant missing | Calculated |

A refusal names every reason with its amount ("0.4 m too wide at 9.2 m height") and lists the rockets and fairings in which it would fit and which can reach the orbit.

**Payloads with a size.** Real craft of the register get their stowed size where it is published. The owner's inventions (relay satellite, habitat, rover, plant, power station) get a stowed height and width in their form, with a proposal from their parts marked as an estimate. For the owner's own rockets the usable space follows from the nose the owner chose, less the share that real fairings lose to wall and clearance (appendix R).

**Finished only when** the real pairs of appendix R5 (about 25 payloads with a published stowed size, from Sentinel-2 on Vega to Wentian on Long March 5B) are all judged to fit in the fairing they flew in, with the Mars 2020 aeroshell fitting by its real 36 mm, and the documented misfits (full-size Starlink V2 and V3 on Falcon 9, the 8 m Starlab module on anything but Starship, Skylab's width, an unfolded Dream Chaser in 5 m) are refused for the documented reason.

**Limits stated.** Twelve profiles could be read from the makers' drawings (R5). For sixteen rockets only the outer size is known; there the check takes 0.85 of the outer width, the lowest share among the profiles read, and says so. For fifteen rockets nothing is published, among them the present Starship; there the size is not judged and the page says so. The stowed sizes of many real satellites are not published and stay empty. Acoustic and shock loads on the payload are shown, not judged.

## 5. Stage 2: the life of a booster

**What you see.** After a landing the booster is a thing on a ship or a pad. It goes through its real path, each step taking its days: ship to port, lifted off, legs folded, road, hangar, inspection of class A (every flight), B (every sixth or seventh) or C (fleet leaders and before a crew), back to the pad. Only then can it fly again. The flight form offers the boosters that are free on that day, each with its flights and its last inspection. The same holds for fairing halves, capsules, recovery ships (a ship still at sea cannot catch the next booster) and pads (a pad needs its time between two launches).

**What does not come back.** The second stage of a Falcon 9 is new for every flight. A booster that is not recovered is gone and must be replaced by a new one, which takes its building time where one is published.

**Wear.** Each flight is added to the life of the booster and of each engine: flights, starts, seconds of burning. Beyond what the fleet has shown (37 flights at the freeze) the owner flies "beyond what was shown", and the hidden limit of that booster (as built) can end its life.

**The owner's own reusable rockets** follow the same path. Its durations are the owner's to state, with the Falcon values as a proposal and New Glenn and Starship beside them for comparison.

**Finished only when** the 135 real Falcon launches of 2026, each on its real day, pad and landing place, can be served by these rules with the 27 real boosters and the real ships (R9); the rules forbid what never happened (a booster from a ship flying again in under 20 days, a pad used twice within 32 hours, a ship catching twice within 67 hours); the fastest path after a landing on land comes out at the record of 9 days; and the same year is shown to be impossible with one ship fewer in the Pacific. The usual 42 days between flights are not a rule: about half of them are waiting for a mission, and Cortexa shows them as waiting.

**Limits stated.** Hours, people and replaced parts are not published. No source gives the days of the single steps: three days at sea, a lift within hours and one case of nine days of work are read; the rest is inferred so that the totals agree with the measured ones, and is marked as estimate. No limit of waves or wind for a landing at sea is published, so the sea never forbids a landing in Cortexa; the page says so. Life limits of Merlin, Raptor and BE-4 are not published.

## 6. Stage 3: satellites that work, or do not

**What you see.** A satellite left in orbit starts as "launched, not in service". The page **Orbit** shows for each one what it needs and what is there:

| Need | How it is met | If missing |
|---|---|---|
| Commissioning | Steps with their days: first contact, turning to the Sun, unfolding, raising the orbit, testing the payload. Each needs contact | No service yet. A satellite that is not heard before its battery is empty is lost |
| Control | A control centre and command stations in view often enough | No commands: no service, and no avoidance manoeuvres (Stage 7) |
| Data path | Receiving stations or gateways, or a relay in view | Service only for the share of the day with a path |
| Users | User equipment exists (terminals, receivers, phones) | Capacity unused, as with MUOS |
| Licence | Frequency filing and national licence, steps with their days and deadlines | May not transmit; rights lapse if the deadlines are missed |

The service of a satellite is the product of these shares, shown with each factor. Ground stations can be rented from the real networks (appendix R) or built by the owner on a site; a relay can be one of the real ones or the owner's own relay satellite from Proving.

**How contact is calculated.** For any orbit around the Earth: the share of the day, the passes and the longest gap for a chosen set of stations and relays, from geometry and the turning Earth. Today this exists only for the Moon and Mars.

**Finished only when** these come out within stated limits: a craft in low orbit about 15 percent of the time with ground stations alone, 85 with the relay satellites, over 99 with the terminal on Guam; a polar satellite heard on all 14 daily passes at Svalbard and for about 14 minutes a pass at a station in middle latitudes; the Chinese station 70 percent with three relay satellites (R3); and when the cases MUOS (terminals late), GPS (control system late) and a satellite lost before first contact are reproduced by removing the same element.

**The state of the freeze is entered:** the 70 m dish at Goldstone out of service until October 2028; two of NASA's Mars orbiters gone in 2026, so that the Trace Gas Orbiter carries about 70 percent and MRO about 27 percent of the rovers' data; the relay satellites TDRS closed to new missions; the real networks that can be rented, with their sites (R3).

**Limits stated.** Interference between systems and negotiations between countries are not calculated; a licence is a list of steps with real durations (appendix R). The number of user terminals is taken from the owner.

## 7. Stage 4: faults with causes

This is the core of the owner's new request.

### 7.1 What can go wrong by itself

During every flight Cortexa watches a list of limits. Each is a physical quantity with a criterion and a source (appendix R). When one is broken, what follows is calculated, not declared: an engine stops and the rest burn longer; a tank bursts and the vehicle is lost; control is lost, the nose swings out and the air breaks the rocket.

| Watched | Breaks when | For which vehicles |
|---|---|---|
| Tank wall | Pressure and weight of the propellant under the acceleration exceed what the wall holds | Owner's rockets; real ones where published |
| Buckling of the body | Thrust, weight and side load of the air exceed the buckling load (NASA SP-8007) | Owner's; real ones: "what other rockets withstand", as today |
| Side load of the air | Pressure of the air times angle of attack beyond the limit | All (exists as a note; becomes an outcome) |
| Pressure at the pump | Tank pressure and column of propellant fall below what the pump needs | Owner's; real where published |
| Start without weight | An engine is started in orbit without settled propellant | All |
| Pressurising gas | More is needed than is carried | Owner's |
| Propellant | One of the two runs out early because the mixture is off | All (as built) |
| Steering | The engines must swing further than they can | All with published swing |
| Heat of entry | Heat beyond what the shield or skin has been shown to bear | Owner's; real: beyond what was flown |
| Landing | Too little propellant for the last burn; legs or ground tip the stage | All that land |
| Electricity | Battery empty before the end | Owner's craft |
| Cold propellant | Boiled away before it is needed | All with cold propellant |
| Shaking along the axis (pogo), sloshing | Frequencies of structure, pipes and liquid meet | Owner's, coarse: warning only |

Vehicles of the register are not judged on a limit that nobody has published. The page of a flight lists what was watched, how close each came, and what was not watched.

### 7.2 As built

When a thing is built, each of its figures gets its hidden difference from the drawing, inside the width that the evidence book already uses for that figure: thrust, exhaust speed, empty mass, loaded propellant, mixture, strength of walls and welds, alignment of engines, leak, capacity of the battery, how long a part lives. The research found no published tolerances of thrust, exhaust speed or mass of real engines and stages; until one is read (section 14.6) every width is Cortexa's assumption and is marked so.

A guard is a real step that shows a difference before it can do harm: weighing, a proof test of a tank (a tank weaker than the proof load bursts on the stand, not in flight), an acceptance firing of an engine, a static fire of the stage, an inspection, a rehearsal with propellant. A guard takes days. What was guarded is known within the error of the instrument; what was not, flies as it was built. The guards are those of real programmes (R1): screening of a lot and a proof load on every part against flaws of material; inspection and an acceptance firing against workmanship and dirt; a re-test after every deviation; a closed-loop test of the software with the data of the flight; a polarity test from end to end against parts installed the wrong way round.

### 7.3 Before the flight: what I expect, what could go wrong

- **Prediction.** The plan states what the readings should be. It is calculated from the drawing, in the usual weather.
- **What could go wrong.** For a type that has not flown, Cortexa lays out the sheet that real programmes fill in (failure modes and effects, MIL-STD-1629A and the hazard list of MIL-STD-882E): one line per part and way of failing, what would be lost, and the guard. The owner marks each line as guarded by a test, guarded by margin, or accepted. An open line does not forbid the flight of an uncrewed test; it is recorded. After a failure the investigation says whether the cause stood on the sheet.

### 7.4 Readings

Each flight records, beside path and speed: pressure in each tank, propellant left in each, thrust and chamber pressure of each engine group, pressure at the pumps, temperature of skin and shield, the load on the body, the swing of the engines, the charge of the battery, the error of the attitude. Two sets of instruments: the set for service and the larger set for development (a Saturn V carried more than 3,500 measurements, Starship more than 500 sensors and about 50 cameras). What the larger set weighs is not published and is the owner's to state. Readings carry the error of their instrument and stop where the signal is lost.

### 7.5 After a failure: the search

A failure opens an investigation and grounds the type. Its tools are those of real boards (appendix R):

1. **Time line** of what the instruments saw.
2. **Measured against predicted,** with the first moment at which a reading leaves its prediction by more than its instrument's error.
3. **Fault tree.** Cortexa lays out the branches that this vehicle can have. For each branch the owner can ask whether it agrees with the readings; the answer uses the words of NASA's own review of Falcon 9 CRS-7: "non-credible", "credible", "probable" or "most probable", with the readings that speak against it.
4. **Recovered parts,** only if the thing came back or fell on land or in shallow water: examining them shows their built values. What sank is gone.
5. **A test on the ground** with a part of the same kind.
6. **Naming the cause.** Cortexa answers: confirmed; not in agreement with a named reading; or cannot be told apart from a named other cause with these instruments. The last is a true end: real boards also close with "cause not found".

Every act takes days; real inquiries took 45 days (Ariane 501) and 56 days (Vega VV15) to their report, and each Starship mishap cost one to three months (R1). Some failures leave almost nothing in the readings: CRS-7 showed no trend before its last 0.9 seconds. The owner may give up: the cause is shown, with the readings that would have led to it, and the record says "revealed". To fly again the owner changes something (the design, a guard, a rule of flight) and shows the change in a test.

### 7.6 Known faults

New page **Faults** with four tabs:

- **Investigations:** open and closed, each with its tree and its days.
- **Known faults:** every way of failing that Cortexa calculates, with its physics, the readings that betray it, the guards against it, and the real flights it ended (about forty, with sources; those whose rocket can fly can be flown as they happened).
- **Your cases:** every failure of the owner's own, with its cause, whether it was found or revealed, whether it had been anticipated, and what was changed. A cause that appears for the first time is marked so.
- **Not calculated:** the kinds of failure that lie outside Cortexa, with a real example of each.

### 7.7 What a flight teaches, success or failure

Each flight widens what is **shown** for its type: the hardest air, the greatest heat, the longest burn, the number of starts, the number of flights of one booster. A later flight inside this region rests on evidence; one beyond it says "beyond what was shown". Built values that a flight or an examination has measured replace the drawing in the next prediction, so predictions come closer to the readings flight by flight.

**Finished only when**
- the real failures of the table in appendix R4, entered as built, end as in reality: Falcon 9 CRS-7 lost at 139 s; Vulcan Cert-2 in orbit after its core burned about 20 s longer; Apollo 13 in orbit without its centre engine; New Glenn's third flight at 265 × 465 km; H3 flight 8 without an orbit; the Proton of 2010 short of orbital speed with 1.5 t too much oxygen; Hakuto-R hovering at 5 km until its propellant is gone; Schiaparelli falling from 3.7 km;
- the buckling formulas are those of NASA SP-8007 as printed (R4) and agree with a published buckling test, which must still be found and read; if none can be read, the page says that the formula is taken from the monograph and not compared;
- hidden causes are found from the readings in drills of every kind, and the page says how often two causes cannot be told apart. This last check compares Cortexa with itself and is labelled so.

## 8. Stage 5: Starship goes on

**What you see.** Every flight of the programme has **objectives**, each tied to something that can be measured, scored afterwards as met, partly met or missed, as NASA scored Artemis I. Before the flight stands the prediction; afterwards measured against predicted, the objectives, and what the owner changes for the next flight.

**The sixteen real flights** are cases: each with its stated objectives, its real fault where the cause is published, and the published finding. Three causes were never published (flights 13, 14, 15); there the case says "cause not found" as reality does.

**The next steps, flight by flight,** with the things of Stage 0: the first flight from Florida; the second flight of a version 3 booster and of a ship, after their real path on the ground (appendix R); a long stay in orbit with the propellant boiling away; the meeting and docking of two ships and the transfer; the depot filled by tankers one at a time, each needing its pad, booster and days, while the depot loses propellant; then the lunar flights. This replaces today's tanker campaign that is calculated once and counted.

**Handling on the ground** (R7), each step with its real time: the barge from Texas to Florida (4 to 5 days), the road to the pad (ten hours), the order of tests in Florida, the loading of more than 5,000 t in 34 minutes by the real countdown, the catch, making safe (about 8 hours), the way back to the hall (12 hours), the pad's days between launches.

**Objectives of the real flights 12 to 16:** 24 stated objectives, 15 met, 5 partly, 4 missed (R7). Cortexa must score them the same way.

**Finished only when** the real flights, entered with their real faults, lead to the published findings and the published scores of their objectives; the speed changes of the lunar flight agree with NASA's budget (about 9,060 m/s in all, R7); and the depot comes out with a number of tankers inside the published range of 4 to 22, for every loss by boiling between 0.05 and 0.5 percent a day.

**Limits stated.** The door and hold of version 3, its empty mass, the amount to be transferred and the loss by boiling are not published. They stay open parts that the owner fills, as today.

## 9. Stage 6: flights that may not be made

**Refused before lift-off, each with its rule and its number**

| Refusal | Rule (appendix R) |
|---|---|
| People under the path | The expected number of casualties, from the path of the falling point, the people living under it and the published rates of failure (2.1 percent per liquid stage, 45 percent for a first flight; R4), at most 1 in 10,000 a flight (US, Japan; France 1 in 50,000). Where a country publishes no number (China, India) Cortexa says so and applies none |
| Aircraft and ships | Areas where a hit is more likely than 1 in a million (air) or 1 in 100,000 (sea) are closed for the time of the flight and drawn |
| Direction | The published corridors of the site, as today, now binding |
| Crewed station or own craft too near | From 150 km up and for three hours the path must stay 200 km from a crewed station and 25 km from an active craft; otherwise that second of lift-off is closed and the next open one is named |
| Grounded type | Stage 4 |
| Crew without a way out | A crewed flight needs an abort "from the launch pad until Earth-orbit insertion", weather within limits where an abort would come down, and a type that has flown what NASA demands (R1) |
| Orbit left dirty | A plan that leaves a stage or satellite longer in orbit than the rules allow, or with propellant and pressure aboard, is refused or marked, by the rules of Stage 7 |

**When a rocket is lost on the way up.** If it leaves its corridor it is destroyed, as real rockets are. Cortexa calculates the fragments by classes of weight and drag, lets each class fall through the air and the wind of the day, and draws where they come down. Inside the cleared area nothing follows. Outside it the page states what lay there.

**An explosion on or near the pad.** From the propellant aboard: the strength of the blast by NASA's siting standard (a fifth of the mass as TNT for oxygen and kerosene; the whole mass for oxygen and methane since July 2026; R2), the pressure by distance, the fireball, and what stands inside each ring: tower, tanks, the next pad, another vehicle. Damaged things are out of use for their days of repair.

**Finished only when** the blast agrees with the standard's own table of pressure by distance and with the one real event that has distances (the N1 of 1969: windows out at 6 km); the falling time of light fragments agrees with the 71 to 86 minutes for which the air was closed after Starship flight 7; the closed areas of a Starship flight come out near the published 1,600 nautical miles; and real directions are judged as in reality: the polar path from Florida past Cuba allowed, a launch eastward from Vandenberg or over land from Israel refused (R2).

**Limits stated.** No yield of a real pad explosion is published, so the blast can be compared only through distances. The days of a repair are known from three cases (New Glenn 2026 about 8 months, AMOS-6 about 14 months, N1 at least a year) and are estimates elsewhere. No list of the fragments of a real rocket is public; their number and size follow the FAA's general formula. Poisonous clouds are not calculated.

## 10. Stage 7: orbit, fragments and what they do

**What is in orbit.** The owner's things one by one; the stations; the large real constellations as shells (how many, how high, how inclined); and the fragments already there, as a number per height from the published reports (appendix R).

**A break-up.** A thing explodes in orbit when a watched limit is broken there, or when a stage or satellite was left with propellant, pressure or a charged battery and its added-up risk reaches one. A collision happens by the added-up risk. The fragments are calculated with NASA's standard break-up model (R6): how many of each size, how heavy for their surface, how fast they are thrown. Each fragment larger than 10 cm gets its orbit. There is no blast in empty space: the gas of even a large explosion presses with about a thousandth of a pascal at 10 km. Harm travels only with the fragments.

**What follows, day by day**

1. **The first hours.** Things close by, in the same orbit (a station just left, satellites just released, a depot) can be hit directly; this is geometry and is calculated.
2. **Spreading.** The cloud becomes a ring along the orbit within hours to days and a band around the Earth within one to six years (R6); its fragments come down as the air takes them, quickly from low orbits, over decades or centuries from high ones.
3. **Warnings and manoeuvres.** Every controlled satellite in those heights receives more warnings and must move aside more often; each manoeuvre costs propellant and service. A satellite without control (Stage 3) cannot move aside. Stations shelter their crews. Launch windows close more often.
4. **Hits.** The risk of each thing and each shell is added up from the number of fragments at its height, its size and the days. At one whole hit the most exposed is hit: a small fragment degrades it, one of a centimetre disables it, a large one shatters it and makes the next cloud.

**Rules for leaving orbit clean** (appendix R): emptying stages and satellites at the end; bringing them down within the legal time; the graveyard above the high orbit; the limit for the risk of a re-entry. The page **Orbit** keeps the owner's record: what was left, what it made, which rule was kept.

**Finished only when**
- the model gives the numbers the research calculated by hand (878 fragments above 10 cm for Fengyun-1C, 843 for Cosmos 2251, 587 for Iridium 33) and the page shows beside them the catalogued numbers (3,532, 1,714, 657): NASA's model is known to be low by a factor of 2 to 4 for large modern craft, and Cortexa says so instead of correcting it;
- the spread of the real clouds comes out: periods up to 33 minutes and inclinations up to 5 degrees apart for Fengyun-1C;
- a cloud at 480 km is mostly gone within three years, as that of Cosmos 1408 was, and one at 860 km stays;
- from the fragments there today, the manoeuvres of a Starlink satellite come out at the published 36 to 46 a year (this case sets the one free number, the distance at which an operator acts), and with that number the station comes out near its real one to two manoeuvres a year and an ESA satellite above one a year;
- the added-up risk of today's population gives about one shattering collision in twenty years, as NASA's long-term model does.

**Limits stated.** Hits by fragments of millimetres, the greatest danger to robotic craft in reality, are not calculated: the two reference models differ there a hundredfold. Above 500 km the thinning air has no source yet that could be opened; it must be found before this release. Single fragments are not tracked against single satellites over years; that needs the daily data of the tracking networks. The day of a hit is a rule of Cortexa. Fragments smaller than a millimetre are left out.

## 11. Stage 8: sound

As researched on 26 December (note 16): the acoustic power from thrust and exhaust speed, the pitch from the width of the cluster of nozzles, the loudest direction, the delay and dulling by distance, the three shocks of a returning stage, the blast of an explosion from Stage 6. Synthesised in the browser from the calculated figures; nothing is stored. In empty space nothing is heard outside; aboard, only an illustrative rumble marked as such. The page shows the true level as a number; a laptop cannot play it, nor the deepest tones.

**Finished only when** the calculated levels agree within 3 dB, and the pitch within a third of an octave, with the measurements of Falcon 9 (launch and landing), SLS at four distances from 1.5 to 50 km, Saturn V close to the pad, Antares and Starship (R8); and the loss of one of four engines shifts level and pitch as measured on Firefly Alpha.

**Limits stated.** Only about a dozen engines have a published nozzle size. For those with a published area ratio the size is calculated; the others stay silent with the reason shown. No launch outside the United States has a published measurement, so those rockets sound by calculation alone. Crackle, reflections from the pad and the weather of the day are not calculated. Whether the Chromebook can synthesise it smoothly is not known.

## 12. What this plan cannot do

- It cannot produce a failure whose physics is not in Cortexa. "As built" stands in for the scatter of production by a rule; its widths are mostly assumptions.
- It cannot judge a real rocket on limits its maker has not published.
- The day on which added-up harm happens is not nature's day.
- The speed on the Chromebook is unknown for the fragments in the picture and for sound.
- The search for a cause is tested against Cortexa's own faults, not against a real machine.

## 13. What you need to do

1. Read this plan. Accept it, or tell me what to change.
2. After each release, install it with the steps I give and tell me what you see.
3. Nothing else. No program to install, no storage to buy.

## 14. For the builder

### 14.1 First actions after approval

1. Save this plan as `docs/PLAN_CONSEQUENCES.md`; mark `docs/PLAN_OPERATIONS.md` as replaced by it.
2. Write the nine research reports of this session, unchanged, into `docs/research/world-2026-12/17-…` to `25-…`. Done on 27 December 2026.
3. Write the decision records below, then `tools/check_governance.py --write`. Update `docs/PROJECT_STATE.md` and `CLAUDE.md` ("Finding things", and the rule on chance).

| Record | Content | Amends |
|---|---|---|
| D-107 | Days beside the fixed date; things with serial numbers; work that takes days | D-79, D-89 |
| D-108 | As built: hidden differences by a fixed rule; guards; what a flight shows | D-81, D-90 |
| D-109 | Rare harm is added up | D-81 |
| D-110 | Does it fit: usable space, adapter, centre of mass, stiffness | D-80, D-83 |
| D-111 | The life of reusable things; the real fleet of the freeze | D-97 |
| D-112 | A satellite serves only with its ground part; contact around the Earth; licences as steps | D-88, D-105 |
| D-113 | Limits watched in flight, readings, the sheet before a flight, the investigation, grounding, known faults | D-81, D-89 |
| D-114 | Objectives, prediction and comparison; Starship flight by flight | D-87, D-103 |
| D-115 | Flights that may not be made; destruction, fall and blast | D-87, D-104 |
| D-116 | Orbit: break-up model, clouds, warnings, hits, rules | D-109 |
| D-117 | Sound, synthesised from calculated figures | D-96 |

### 14.2 Where things go

| New | Holds |
|---|---|
| `backend/cortexa/fleet/` | `days.py` (the count; `setting` key), `things.py`, `work.py`, `flows.py` (paths on the ground with their days), `built.py` (the rule of 7.2), `seed.py` (the things of the freeze, from the register) |
| `backend/cortexa/flight/fit.py` | The check of Stage 1; pure, used by the API before a job and by the worker |
| `backend/cortexa/flight/watch.py`, `readings.py` | Limits of 7.1 and the channels of 7.4. `watch` returns the first limit broken and its effect; `voyage.Pilot` applies it |
| `backend/cortexa/faults/` | `catalogue.py` and `cases.json` (ways of failing, real failures), `sheet.py` (7.3), `inquiry.py` (7.5; reuses the method of `operating/diagnosis.py:57 find`), `shown.py` (7.7) |
| `backend/cortexa/ground/` | `coverage.py` (contact around the Earth), `needs.py`, `commission.py`, `licence.py` |
| `backend/cortexa/safety/` | `people.py` (table of inhabitants, expected casualties), `near.py` (stations and own craft), `fall.py`, `blast.py`, `refuse.py` |
| `backend/cortexa/orbit/` | `population.py`, `breakup.py`, `cloud.py`, `risk.py`, `warnings.py`, `rules.py` |
| `backend/cortexa/flight/sound.py`, `packages/engine/src/sound.ts` | Figures of the source in the back end; synthesis, distance and delay in the engine. No React in the engine |
| `apps/web/src/{Fleet,Orbit,Faults}.tsx` | Three new modes in `App.tsx:28 MODES` and `store.ts` |
| `register/` | New structures: `fairings` on a rocket (profile, adapters, limits), `things` (the fleet of the freeze), size figures for craft, bands and networks for ground stations, `exit_diameter_m` for the engines still without it. `tools/check_register.py` and `industry/register.py` learn each of them |

Heavy sums (a year of fleet for the check, a break-up, contact over many days) run as jobs through `simulation/jobs.py`. Workers stay without the database. `.importlinter` gets the new packages in the order: `orbit`, `safety`, `ground`, `faults` above `flight`; `fleet` beside `missions`.

Database, after `0005_completions`: `0006_days_things` (`thing`, `thing_event`, `work`), `0007_faults` (`inquiry`, `sheet`), `0008_orbit` (`cloud`, `risk`). JSON columns go into `registry/db.py:101 JSON_COLUMNS`, new kinds of the chronicle into `registry/events.py:42`. History stays unchangeable; the hidden built values are stored in `thing` and never sent to the browser until shown.

### 14.3 Existing code that must change

- `flight/plan.py:120-156` (`_fail`, `_stops`) and `:290, :298`: today one engine of a stage with a single engine, refused with wind, with a returning stage and for boosters. Becomes: any engine of any stage, thrust and steering of the rest calculated, also in wind and with a return. The climb also exists in C (`flight/swift.c`, 9 variables, called at `ascent.py:355`): the C path must learn the fault or be bypassed while one acts.
- `simulation/flights.py:376`: what a flight leaves is stored only if it succeeded. A failed flight must leave its wreck, its fragments or its satellite in a wrong orbit.
- `experiments/records.py:14 OUTCOMES`: add the classes "destroyed" and "crew lost"; flight kinds gain `fit`, `safety`, `broke`, `burst`, `burnt`, `control`.
- `flight/gates.py:105`: gates are worked out after the flight and only warn. The binding ones move before the job (`safety/refuse.py`), with the same four states.
- Notes that become outcomes through `watch.py`: `voyage.py:351, 354` (pressure of the air, load), `voyage.py:1266` (heat of entry), `plan.py:733` (wind load), `standing.py:50, 85` (tipping), `voyage.py:327, 342` (returning stage lost).
- `simulation/fleet.py:42` derives craft from flights. It becomes a view on `thing`; craft of earlier flights are turned into things by the migration.
- `flight/decay.py`: holds only to 500 km. Fragments need the air up to 2,000 km (source in R4).
- `rocketry/rockets.py`: margin, metal and tank pressure are saved but ignored in flight. Wall thickness and buckling load are worked out and saved with the facts.
- `evidence/ranges.py`: its widths become the widths of the built differences.
- `proving/relay.py:28 WORLDS` knows only Mars and the Moon; `flight/signal.py:23` has three fixed relay longitudes; `operating/links.py:17` nine fixed stations. `ground/coverage.py` replaces these for the Earth and is offered to them.
- `apps/web/src/Fly.tsx`: `:425` "It carries" (size, drawing of the fit), `:452` "Failure to test" (any fault of the catalogue; a real failure), `:503 FlightResult` (limits watched, readings against prediction, objectives, fall and blast).
- `packages/engine/src/flights.ts:430`: a lost vehicle is drawn as one falling piece. New: break-up into pieces, fireball and smoke from the puff shaders (`:261`), fragments around the Earth beside `fleet.ts:89`.

### 14.4 Verification

1. Before every commit `CORTEXA_TEST_DATA=<folder holding datasets/> tools/check.sh`; every new `test_*.py` is named on a `run` line. New: `test_fit.py`, `test_fleet_year.py`, `test_coverage.py`, `test_watch.py`, `test_inquiry.py`, `test_starship_cases.py`, `test_safety.py`, `test_breakup.py`, `test_sound.py`.
2. Every "finished only when" is a list of `core/cases.py Case` entries with their source, registered in `flight/reference.py:563 PARTS` or the part of its area, and shown under Evidence (`evidence/book.py:10 AREAS`, `GAPS`, `credibility.VALIDATION:28`). A stage is not released while one of its cases fails; a case that cannot be met is reported to the owner with its numbers.
3. `node tests/e2e/play.cjs <address with key>` with new parts `fit`, `fleet`, `service`, `faults`, `starship`, `safety`, `orbit`, `sound`; all earlier parts still pass.
4. The 59 prepared flights of the programmes still succeed.
5. A clean installation and an update from 2.14.0 on the installed test copy, with the self-test; the migration turns an existing world into things without loss.
6. On the owner's Chromebook: the owner's impression. The only check I cannot do.
7. Comparisons of Cortexa with itself (drills of the investigation) are labelled and do not count as evidence.

### 14.5 Order inside each release

Data into the register (each figure opened again at its source) → calculation → cases against reality → API → screens → browser test → documents and decision → release file → installation test → report to the owner in plain words, with what failed.

### 14.6 Still to be read before the release that needs it

The research left these open. Each is looked up and opened before its stage is built; if it cannot be read, the stage says so on its page and the owner is told.

| For | Still to be read |
|---|---|
| 2.15 | The table of inhabitants per square of the Earth and its terms of use (candidate: NASA's Gridded Population of the World); the stowed sizes marked "to be opened again" in R5; cone profiles of Atlas V, Vega-C and Proton |
| 2.16 | Nothing further; the steps without a source stay marked as estimates |
| 2.17 | Minutes of contact a day at a station in middle latitudes; decision times of licences outside the US |
| 2.18 | A published buckling test and a published burst test of a tank; real tolerances of thrust, exhaust speed and mass; the formulas of R4 marked "from memory" (pump inlet, sloshing, settling, heating, tipping) at their sources; test levels of GSFC-STD-7000; the times of Apollo 13's burns |
| 2.19 | Nothing further; what SpaceX has not published stays an open part |
| 2.20 | The French rule in its text of 2024; the drift and fall formulas against one more documented case than Starship flight 7 |
| 2.21 | The density of the air from 500 to 2,000 km; the drift formula of the orbital plane and the graveyard formula at a primary source; the bridge of the break-up model between 8 and 11 cm in the original paper |
| 2.22 | Exit sizes of more engines, if their makers publish them |

### 14.7 Risks of the build, stated plainly

- **Size.** Eight stages, three of them as large as a whole earlier stage. Each is released by itself so that a stop after any of them leaves a working Cortexa.
- **The climb exists twice** (Python and C). Faults during the climb touch both; this is the most delicate change.
- **As built can make every first flight fail** if the widths are chosen too wide, or none if too narrow. The widths are set so that the published share of failed first flights (about 45 percent, then 27, then 6) comes out for a rocket built without guards and falls with every guard carried out; this is a set case and is labelled so.
- **Added-up harm must not be gamed.** The sums are kept per thing and per shell and survive a restart; they are part of the history that cannot be rewritten.
- **An old world must survive.** The migration turns existing flights and craft into things; it is tested on a copy of a world made with 2.14.0 before any release.


## Appendix R: digest of the research of 26 December 2026

Marks as in the reports: R = read on the page, S = search result only, CALC = arithmetic. Only R enters the register, after the page is opened again (D-80). The full reports are `docs/research/world-2026-12/17-…` to `25-…`.

### R1 Methods: anticipation, investigation, readiness (report "methods")

- **Sheet of failure modes (MIL-STD-1629A, R; ECSS-Q-ST-30-02C, R).** Columns: number, item, function, failure mode and cause, phase, effect (local, next level, end), how detected, compensating provision, severity, remarks. Severity I catastrophic (death or loss of the system), II critical (loss of mission), III marginal, IV minor. Each failure is treated as the only one; software is excluded by the standard itself.
- **Risk matrix (MIL-STD-882E, R through a reproduction):** severity 1 to 4 against probability A frequent to E improbable, F eliminated; cells High, Serious, Medium, Low. 1A-1C, 2A-2B High; 1D, 2C, 3A-3B Serious; and so on as in the report.
- **Fault tree (NASA Fault Tree Handbook 2002, R):** eight steps; gates AND, OR, n-of, exclusive OR, priority AND, inhibit; a minimal cut set of one event is a single point of failure.
- **Wording for branches,** as NASA used it for Falcon 9 CRS-7 (R): non-credible, credible, probable, most probable. Of 115 indications in the last 0.8 to 0.9 s, nine stayed unexplained; NASA held four causes equally credible where SpaceX named one. Antares Orb-3 closed with three credible root causes (S). So "cannot be told apart" is a true end.
- **CRS-7 (R):** no precursor in the readings; anomaly at 139.1 s, 44.7 km, 1,559 m/s; the rod end was used against the maker's 4:1 factor and without load test.
- **FAA mishap process (14 CFR 450.173, 401.7; R):** notice within 24 hours, written preliminary report within 5 days, evidence preserved, root cause, preventive measures before the next flight. Nine triggers, among them "failure to complete as planned" and "debris outside the planned area".
- **NASA NPR 8621.1D (R):** classes A to D by damage and injury; board within 7 working days; proximate, intermediate and root cause; report with time line and causal tree.
- **Real durations of inquiries (R, CALC):** Ariane 501: 45 days to the report; Vega VV15: 56 days. NASA OIG: each Starship mishap costs 1 to 3 months (note 14).
- **Shares of causes, 795 US launches 1980-2015, 52 errors (NASA/TM-2017-219497, R):** process 48 %, design 35 %, unknown 11 %, weather 6 %. First flights fail about one time in three, second about one in four (S).
- **Classes outside any calculation, each with its real guard:** material flaw (lot screening, proof load on every part); workmanship and dirt (inspection, acceptance firing); wrong procedure on real hardware (review of deviations, re-test); software reused or mistyped (closed-loop test with flight data); wrongly installed (keyed plugs, end-to-end polarity test).
- **Ready for valuable payloads (NPD 8610.7D, R):** category 1: one instrumented success or none; category 2: 6 consecutive successes, or 3 with design review; category 3: 14 consecutive, or 6 with at least 3 consecutive. After n successes without failure the rule of succession gives (n+1)/(n+2) (CALC). Counter-examples: CRS-7 failed after 13 successes of its version, Vega after 14 (R).
- **Test levels (S, memory; to be opened before use):** qualification at 1.25 times limit load and 3 dB above flight level (GSFC-STD-7000).
- Not opened: STPA handbook, NASA/SP-2011-3421, NPR 8705.2, GSFC-STD-7000, SMC-S-016.

### R2 Flight safety (report "launch flight safety rules")

**Limits that refuse a flight (US, 14 CFR Part 450, all R; RCC 321-23, R)**

| What | Limit |
|---|---|
| Expected casualties, public, per launch and per re-entry | 1×10⁻⁴ (France: probability of one victim 2×10⁻⁵, R in a 2022 copy) |
| Risk to one person | 1×10⁻⁶ |
| Aircraft | hit by harmful debris 1×10⁻⁶; airspace above that is closed |
| Ships | area where the probability of a hit exceeds 1×10⁻⁵ is closed |
| Without a destruct system | expected casualties of every foreseeable failure at most 1×10⁻³; above 1×10⁻² a system of reliability 0.999 is required |
| Crewed object | probability 1×10⁻⁶, or 200 km along the path and 50 km across, or a sphere of 200 km |
| Active satellite | 1×10⁻⁵ or 25 km |
| Tracked debris | 1×10⁻⁵ or 2.5 km |
| Screening | from 150 km to insertion and at least 3 hours from lift-off; violating launch seconds are closed |
| Uncontrolled re-entry | casualty risk at most 1 in 10,000, fragments above 15 J counted (NASA-STD-8719.14, R) |
| Crew | abort "from the launch pad until Earth-orbit insertion" (NASA-STD-8719.29, R); pad wind above 30 mph at 162 ft, or weather beyond limits in the abort zones, stops a crewed Falcon 9 (R) |

Other countries: Japan refers to 1×10⁻⁴ and 2×10⁻⁵ (R). China, India, New Zealand: no number found; China's practice is evacuation notices to villages under the path (R: 2019 case), so Cortexa marks Chinese inland sites "rule not published".

**Harm thresholds (FAA AC 450.115-1B, R):** fragment harmful to a person in the open above 15 J (11 ft·lbf); to an aircraft above 0.4 g, casualty assumed above 300 g. Blast: person in the open 2 psi; walls and roofs 1 psi; windows 0.25 psi.

**Destruct (R):** delay under 1 s for hardware, 3 to 5 s with a human, milliseconds autonomous. Starship flight 1 tumbled about 40 s after the command. Fragments of an exploding liquid stage of dry weight W (lb, 1,000 to 50,000): number above 300 g = 2.5·W^0.52 to 7.5·W^0.52; casualty area (ft²) = 48·W^0.52 to 72·W^0.52; with little propellant a third fewer. Casualty area of one fragment = π(r + 1 ft)². Classes by β = W/(C_D·A); within a class β spans less than 1.7; below 1.3 psf negligible on the ground. No public debris list of a real vehicle was found.

**Fall of a fragment (CALC, own formulation, to be compared with flight 7):** β_SI = 4.882·β[psf]; terminal speed v_t(z) = √(2·β_SI·g/ρ(z)), ρ = 1.225·e^(−z/7200); impact = vacuum impact point of the break-up state + wind × time of fall. Check: 0.1 psf gives about 86 min from great height; the airspace after Starship flight 7 was closed 71 to 86 min (R).

**Blast on the pad (NASA-STD-8719.12B, R)**

| Propellants | TNT equivalence on a pad |
|---|---|
| Oxygen and kerosene | 20 % up to 500,000 lb plus 10 % of the excess (test stand 10 %) |
| Oxygen and hydrogen | the larger of 8·W^(2/3) lb or 14 % |
| Storable | 10 % (test stand 5 %) |
| Oxygen and methane | at least 100 % "until further notice" (approved 13 July 2026) |

Yield Y = share × mass; scaled distance K = d/Y^(1/3) in ft/lb^(1/3). Pressure at K: 24 → 2.3 psi; 30 → 1.7; 40 → 1.2; 50 → 0.9; 60 → 0.7; 80 → 0.5; 100 → 0.3; 150 → 0.2; 328 → 0.0655 (R). Own fit P ≈ 1.2·(40/K)^1.3 psi within about 20 % (CALC). Fireball radius (ft, W lb): 5.02·W^0.316 kerosene, 5.52·W^0.306 hydrogen and others; duration 0.196·W^0.349 s. Damage: 2.3 psi about 20 % of an ordinary building, 1.2 psi 5 % and injuries from glass; windows broken at 0.5 psi: 16 % small, 94 % medium, all large; at 0.2 psi: 1, 8, 49 %.

**Real events for comparison:** N1 5L 1969: windows out at 6 km, debris to 10 km, repair at least a year; yields in the sources contradict (R). New Glenn 28 May 2026: both stages destroyed in a static fire, erector to be replaced, tower repairable, return January 2027, about 8 months (R). AMOS-6: pad back after about 14 months (S). No yield is published for AMOS-6, Starship S36 or New Glenn, so only distances and repair times can be compared.

**Closures in practice (R: FAA assessment of February 2026):** Starship path over Florida: hazard area about 1,600 nmi, active 40 min to 2 h; ship return about 3,700 nmi, 40 to 60 min. Flight 7: at least 11 aircraft inside the debris area; flight 8: 171 departures delayed, 28 diverted.

### R3 Satellites and their ground part (report "satellites needing ground segments")

- **Contact, for the check (R):** low orbit before relay satellites about 15 % of each orbit; 85 % with two relay satellites; over 99 % after Guam (1998). Chinese station: 70 % with three first-generation Tianlian against 15 % without. Svalbard hears all 14 daily passes of a polar satellite; a Landsat pass lasts 14 minutes; Troll with Svalbard gives two contacts per orbit. Webb: 2 to 3 contacts a day of 2 to 6 h. Hubble: 18 GB a week.
- **Mars relay, megabits a day, February to May 2026 (R):** Trace Gas Orbiter 2,228 (70 %), MRO 851 (27 %), Odyssey 107 (ended 7 December 2026), MAVEN 0 (lost 3 June 2026). No sight of the Earth about 12 hours a day.
- **Deep space (R):** Goldstone's 70 m dish DSS-14 offline since 16 September 2025, back by October 2028; 12 dishes of 34 m and two of 70 m in service.
- **Networks to rent (R):** KSAT, more than 270 antennas at 26 to 28 sites, Svalbard 78°13′47″N 15°24′28″E, Troll 72°S; SSC, 11 own stations with coordinates (Esrange 67.88, 21.07; Inuvik 68.32, −133.54; Punta Arenas −52.93, −70.85; Santiago −33.15, −70.66; South Point 19.01, −155.66; Western Australia −29.05, 115.35; North Pole Alaska 64.80, −147.50; Clewiston 26.75, −81.05; Irbene 56.56, 21.86; Siracha 13.10, 100.93; Stockholm 59.21, 18.08); AWS, 11 sites (S and X band); Azure ended 2024; NASA's Near Space Network with commercial providers, TDRS closed to new missions since 8 November 2024; ESA Estrack; ISTRAC; JAXA; China's deep-space dishes and four tracking ships.
- **What each kind needs:** table A of the report (Galileo: 2 control centres, 6 command stations, 5 uplink sites, R; Landsat: 5 stations, R; GOES: two sites and a backup, R; Iridium: 66 satellites, cross-links, 5 gateways, R).
- **Commissioning, real days (R, CALC):** Sentinel-2C first signal 14 minutes after separation, early phase 3 days, commissioning about 3 months; Landsat 9: day 30 manoeuvres done, 60 first images, 120 review, 280 handed over; Galileo pair in service after 130 days; Eutelsat 172B electric raising 4 months; GOES-19 chemical 12 days; Starlink raising 3 to 4 weeks (S); Chandrayaan-3 landing on day 40. Webb's array opened about 30 minutes after launch (R). A general battery time after separation was not found: it is taken from the craft's own battery and consumption.
- **Reached orbit, could not serve (R):** Galileo 5 and 6 in a wrong orbit, partly recovered by 11 manoeuvres; ViaSat-3 F1 reflector, under 10 % of throughput; Inmarsat-6 F2 power, never in service; Sentinel-1B radar power, ended; Swarm launched after a refusal, penalty 900,000 dollars; Boeing gave up a licence for 147 satellites; Namibia refused Starlink on 23 March 2026.
- **Licence clocks (R):** ITU: use within 7 years of the first filing, one satellite 90 continuous days in the notified orbit; constellations 10 % two years later, 50 % after five, all after seven, otherwise the number is cut. FCC: geostationary within 5 years; constellation half within 6 years, all within 9. US small-satellite route: at most 10 satellites, 180 kg, 6 years in orbit, 600 km or propulsion. Swarm's refusal took 8 months.
- **Not found:** minutes a day at a mid-latitude station, decision times of NOAA, the United Kingdom, France, any Chinese licence steps.

### R4 Real failures and what can be calculated (report "real flight failures")

**Cases with a number that Cortexa can be compared with**

| Case | Entered as built | Real outcome to reproduce | Mark |
|---|---|---|---|
| Falcon 9 CRS-7, 2015 | Strut of the helium bottle in the oxygen tank of stage 2 breaks far below its rating | Loss at 139.1 s, 44.7 km, 1,559 m/s; nothing trending before; whole event 0.8 to 0.9 s | R |
| Vulcan Cert-2, 2024 | A solid booster loses its nozzle at 37 s | Core burns about 20 s longer; orbit reached | R |
| Apollo 13, 1970 | Centre engine of stage 2 stops about 2 min early (pogo) | Orbit reached with longer burns | R, times to be opened |
| New Glenn NG-3, 19 April 2026 | One BE-3U gives low thrust in the second burn (frozen hydraulic line) | 265 × 465 km instead of 460 km circular | R |
| H3 F8, 22 December 2025 | Hydrogen tank of stage 2 damaged at fairing separation; pressure falls from about 200 s | First burn 27 s longer; second burn stops after 1 s; no orbit | R |
| Proton-M, 5 December 2010 | About 1.5 t too much oxygen loaded in the upper stage | Short of orbital speed | R |
| Falcon 1 flight 2, 2007 | Oxygen sloshing that the steering cannot damp | Growing oscillation, stage 2 lost | R |
| Falcon 1 flight 3, 2008 | Thrust of the new engine lingers after cut-off | Stages touch at separation | R |
| Firefly Alpha FLTA006, 2025 | Plume heats the lee side at a higher angle of attack; weakened booster ruptures at separation | About 3 s short of orbital speed | R |
| Hakuto-R 1, 2023 | Height reading rejected after a step of about 3 km in the ground | Hovers near 5 km until the propellant is gone | R |
| Schiaparelli, 2016 | Sensor saturated about 1 s, height computed negative | Thrusters fire 3 s of 30; falls from 3.7 km | R |
| IM-1, 2024 | No laser rangefinder; lands fast on a 12° slope | Leg breaks; rests at 30° | R |
| Mars Climate Orbiter, 1999 | Impulse 4.45 times too small in the path calculation | 57 km instead of 226 km at Mars | R |
| Starlink, 11 July 2024 | Stage 2 fails its second burn (oxygen leak, hard start) | 20 satellites left at about 135 km and lost | R, S |

About thirty more are in the report for the catalogue (Vulcan of 15 November 2026: fuel supply to the BE-4 engines inadequate, open; New Glenn pad explosion: main oxygen valve of one BE-4; PSLV-C61 and C62: third stage, causes unpublished; Electron 2023: arc at interstage pressure; Vega VV15, VV17, VV22; Ariane 501; Titan IV; Delta II 1997; Proton 2013; Antares Orb-3: cause "could not be determined"; AMOS-6; Soyuz MS-10; Challenger; Columbia; Genesis; Beresheet; IM-2; Peregrine; Terran 1; H-II F8 cavitation).

**Formulas read at the source (NASA SP-8007, R; SP-8055, R)**

- Buckling of a thin cylinder under axial load: σ_cr = 0.605·γ·E·t/r, γ = 1 − 0.901(1 − e^−φ), φ = (1/16)·√(r/t), for r/t below 1,500.
- Under bending: γ_b = 1 − 0.731(1 − e^−φ); M_cr = π·r²·N_x.
- With inner pressure: P_press = 2πEt²(0.605γ + Δγ) + pπr²; M_press = πrEt²(0.605γ + Δγ) + 0.8pπr³; combined P/P_cr + M/M_cr ≤ 1. Δγ from figure 4-5 of the monograph (to be typed in).
- Outer pressure: p_cr = 0.926·E·√γ / ((r/t)^2.5·(L/r)), √γ = 0.75.
- Pogo: first frequency of the feed line ω₁ = [ρ·L_s·(C_a + C_b)]^−½ against the lengthwise mode of the structure; the monograph itself says there is "no available theory for predicting cavitation compliance", so Cortexa warns and does not predict the strength.

**From memory, each to be opened before use:** hoop stress p·r/t with p = gas pressure + ρ·a·h; pressure at the pump (gas + ρ·a·h − line loss − vapour pressure)/(ρ·g₀) against what the pump requires; sloshing ω² = (a·1.841/R)·tanh(1.841·h/R); settling by the Bond number ρ·a·R²/σ; heating q̇ = 1.74×10⁻⁴·√(ρ/R_n)·V³ (SI); boil-off = heat leak / heat of vaporisation; steering: thrust·sin δ·arm against the moments of air, offset and misalignment; tipping angle arctan(footprint radius / height of centre of mass); fairing released when ½ρV³ ≤ 1,135 W/m².

**Not predictable from a design (warning or as built only):** onset of combustion instability, base heating, strength of pogo, fatigue, loosened threads, defects.

**Statistics (NASA/TM-2017-219497, R):** 795 US flights 1980 to 2015, 52 with errors of the launch vehicle (6.5 %); propulsion shows in 46 % of them; loss of control 42 %; per stage 2.1×10⁻² (liquid), 1.2×10⁻² (solid), per staging 5.0×10⁻³. 2026 worldwide: 305 orbital launches, 8 failures (R). First flights of new rockets fail about 45 % of the time; second 27 %, third 6 % (S). These rates serve the calculation of expected casualties (Stage 6) as published numbers; they never make a flight fail.

### R5 Fit: usable space, limits, real payloads (report "fairing envelopes and satellite sizes")

**Profiles read from the makers' drawings** (height above the reference plane, allowed diameter; mm; straight lines between). R = read in the drawing.

| Rocket and fairing | Profile |
|---|---|
| Falcon 9 / Heavy standard | (155, 4646) (6674, 4538) (7112, 4503) (7620, 4363) (8128, 4136) (8509, 3895) (8890, 3697) (9271, 3406) (9779, 2980) (10160, 2547) (10414, 2220) (11348, 373); from the maker's CAD file, heights ±65 mm |
| Falcon extended | "available upon request": outer 5.2 × 18.7 m only |
| Vulcan standard | (0, 4877) (6604, 4648) (9398, 3632) (12802, 838) |
| Vulcan long | (0, 4877) (6350, 4826) (11938, 4661) (14986, 3632) (18796, 609) |
| Ariane 62 short | (0, 4600) (5000, 4600) (6125, 4330) (8142, 3450) (9042, 2890) (10142, 2330) (11815, 575) |
| Ariane 6 long | (0, 4600) (5943, 4600) (6113, 4700) (10150, 4700) (11185, 4600) (14327, 3450) (15227, 2890) (16327, 2330) (18000, 575) |
| New Glenn 7 m, standard (guide of 2018) | (203, 6350) (6586, 6350) (10724, 6228) (13264, 5451) (15804, 3907) (17836, 2134) |
| New Glenn 7 m, high capacity | (0, 6350) (7290, 6350) (11430, 6228) (13970, 5451) (16510, 3907) (18542, 2134) |
| Electron standard | (0, 1070) (566, 1070) (717, 1042) (868, 992) (1019, 930) (1170, 855) (1321, 768) (1472, 667) (1623, 552) (1774, 423) (1925, 278); fairing 44 kg |
| Firefly Alpha | (557, 2007) (2870, 2007) (4004, 1301) (4533, 0) |
| Soyuz-2 ST | Ø3800 for 4390, then a cone to 6550 (top not dimensioned) |
| Epsilon (2018) | (0, 2120) (2660, 2120) (3164, 2092) (3164, 1822) (3541, 1822) (5899, 204) |
| Atlas V 4 m / 5 m | cylinder Ø3750 / Ø4572; cones not read; 5 m heights 10.18, 12.93, 16.48 m |

Usable against outer width where both are read: Falcon 4.646/5.2 = 0.89; Vulcan 4.877/5.4 = 0.90; Ariane 6 4.6/5.4 = 0.85; New Glenn 6.35/7 = 0.91; Electron 1.07/1.2 = 0.89; Alpha 2.007/2.2 = 0.91; Soyuz 3.8/4.11 = 0.92; Atlas 4 m 3.75/4.2 = 0.89 (CALC). The lowest, 0.85, is used with the mark Estimate where only the outer size is known (H3, LVM3, PSLV, GSLV, Long March 2C, 2D, 3B, 5, 5B, 8A, 12, Gravity-1, Antares 330, Minotaur IV, Proton). Nothing at all was found for Long March 2F, 4, 6A, 7, 7A, 8, Zhuque-2E and 3, Jielong-3, Ceres-1, Nuri, Angara A5, Neutron, Spectrum, RFA One and the present Starship: there the check says "size not judged".

**Adapters (R):** Falcon: 1575 mm up to 10,885 kg; 2624 up to 19,050 kg; 3117 with struts up to 26,500 kg (extended fairing only). Vulcan, Ariane 6, Soyuz, Vega-C, New Glenn and Proton print heights and masses (report table A4; for example Vulcan 1194: 254 mm, 38.1 kg; Ariane 6 1666: 450 mm, 80 kg).

**Greatest height of the centre of mass by mass (R)**

| Interface | Points (kg → mm) |
|---|---|
| Falcon 1575, 1.5 g | up to 5,650 → 5,700; 6,700 → 4,750; 7,900 → 4,050; 9,100 → 3,500; 10,885 → 2,950 |
| Falcon 2624, 1.5 g | up to 10,000 → 6,100; 12,000 → 4,850; 14,000 → 4,000; 16,000 → 3,300; 19,050 → 2,450 |
| Falcon 3117 struts | up to 17,500 → 7,150; 19,000 → 6,400; 20,500 → 5,650; 21,500 → 4,900; 23,000 → 3,000 |
| Vulcan 1575 / 4991 | up to 6,580 → 4,570, to 9,070 → 3,300 / up to 25,000 → 7,900, to 27,200 → 6,400 |
| Ariane 6 (t, m) | 0.2 + 0.14M < H < 1 + 0.6625M below 4 t; < 2.85 + 0.2M to 9 t; < 5.5 above |
| New Glenn standard / high | up to 5,400 → 5.7 m, to 10,100 → 3.05 m / up to 19,500 → 7.6 m, to 37,300 → 3.95 m |
| Alpha | 1,000 kg to 1.0 m, falling to 400 kg at 2.0 m |

**Stiffness, lateral / axial (R):** Falcon 10 / 25 Hz; Vulcan 8 / 15; Atlas V 8 / 15; Ariane 6 6 / 20; Soyuz 15 / 35; Vega-C 12 / 20; New Glenn 6 / 15; Alpha 8 / 25; Epsilon 30 / 45; Proton 8.5 / 25. Sideways offset of the centre of mass: Vulcan and New Glenn 203 mm; Soyuz 15 mm; Ariane 6 60 mm to 4.5 t. Load factors by mass class: report table B2.

**Real payloads for the check** (each from its encyclopedia page through a reading tool; to be opened again): Envisat 10.5 × Ø4.57 m, 8,140 kg, Ariane 5; Hubble 13.2 × 4.2 m in a bay of 18.3 × 4.6 m; Destiny 8.5 × 4.3 m; Zarya 12.56 × 4.11 m on Proton; Tianhe 16.6 × 4.2 m and Wentian 17.9 × 4.2 m on Long March 5B (20.5 m fairing); Skylab 25.1 × 6.61 m; Sentinel-1 3.9 × 2.6 × 2.5 m on Soyuz; Sentinel-2 3.4 × 1.8 × 2.35 m on Vega; Sentinel-6 5.13 × 4.17 × 2.34 m on Falcon 9; Landsat 9 4.6 × 3 × 3 m on Atlas V 401; Galileo 2.7 × 1.2 × 1.1 m; Starlink V2 Mini bus 4.1 × 2.7 m; ESCAPADE 1.20 × 1.65 × 1.09 m each; Hera 1.6 × 1.6 × 1.7 m; Nova-C 4.3 × 1.57 m; Blue Moon Mark 1 8.05 × 3.08 m; Mars 2020 aeroshell 4.5 m in Ø4.572 m (36 mm to spare, CALC); Roman 12.8 m high in the standard Falcon fairing; BEAM packed 2.16 × Ø2.36 m in the Dragon trunk; Cygnus 6.39 × 3.07 m; ESPA port payload 610 × 710 × 970 mm, 180 kg. Counts per rocket: Amazon Leo 27 to 29 per Atlas V, 24 per Falcon 9, 32 per Ariane 64, 48 per New Glenn; OneWeb 34 to 36 per Soyuz, 40 per Falcon 9; BlueBird Block 2 three per Falcon 9; Qianfan 18 per Long March 6A; Guowang 10 per Long March 5B.

**Misfits with a stated reason (to be refused):** the full Starlink V2 (about 7 m long) and V3 "too large" for the Falcon 9 fairing; Starlab's 8 m module fits only Starship; a single-piece Webb mirror; Skylab (6.61 m) in any fairing of today but Starship or New Glenn; Dream Chaser only with folded wings in 5 m.

**Leave empty:** stowed sizes of Webb, Europa Clipper (width), Psyche, Jupiter-3, ViaSat-3, GPS III, Iridium NEXT, OneWeb, Amazon Leo, Qianfan, Guowang, BlueBird, JUICE, Lucy; fairing masses except Electron and PSLV (1,182 kg).

### R6 Orbit: fragments and what they do (report "orbital debris and consequences")

**NASA's standard break-up model** (R in Krisko 2011, NASA's conjunction handbook of 2026 and a 2024 paper that reprints the constants; the original of 2001 is behind a paywall). L in m, M in kg, v in km/s.

- Explosion: N(≥L) = 6·S·L^−1.6. S: rocket body 1; Soviet battery event 0.5; Titan Transtage 2; Proton ullage motor 0.1 (table in the report).
- Collision: N(≥L) = 0.1·M^0.75·L^−1.71. Catastrophic when ½·(m_small/m_large)·v² exceeds 40 J/g; then M = both masses; otherwise M = m_projectile·v² (NASA's form).
- Area A = 0.556945·L^2.0047077 m² (0.540424·L² below 1.67 mm); mass = A/(A/m).
- Throw speed: log10(Δv in m/s) is normal with spread 0.4 and mean 0.2χ + 1.85 (explosion) or 0.9χ + 2.9 (collision), χ = log10(A/m). Direction taken as equal in all directions (assumption of users; not verified).
- Area to mass, χ, with λ = log10(L): two bell curves above 11 cm, one below 8 cm; constants for upper stages and spacecraft as in the report's table (α, μ1, σ1, μ2, σ2 as functions of λ; below 8 cm μ = −0.3 for λ ≤ −1.75, falling 1.4 per unit to −1.0 at λ ≥ −1.25; σ = 0.2 + 0.1333(λ + 3.5)). The bridge between 8 and 11 cm could not be verified.
- Without dice: the distributions are sampled at fixed, evenly spaced shares (R6-I of the report).
- **Honest limit, measured:** against catalogued fragments above 10 cm the model gives Fengyun-1C 878 against 3,532; Cosmos 2251 843 against 1,714; Iridium 33 587 against 657; Cosmos 1408 1,388 against 1,760; the Long March 6A stage of 2022 239 against 793 (CALC). It is low by a factor of 2 to 4 for large modern events. A ground test (DebriSat) gave over 294,000 fragments above 2 mm against about 85,000 predicted (R).

**Real break-ups for the check (NASA history, 16th edition, R; quarterly news, R):** Fengyun-1C 2007 (950 kg, 860 km, 98.6°): 3,532 catalogued, 2,837 left, periods spread up to 33.4 min, inclinations up to 5.0°. Cosmos 2251 (900 kg) and Iridium 33 (556 kg), 789 km, 2009: 1,714 and 657; spreads 9.4 min / 24.7° and 8.0 min / 0.8°. Briz-M 2007: 107 catalogued, over 1,000 estimated. Cosmos 1408 2021 (1,750 kg, 480 km): 1,760; 990 left by May 2022; most gone by 2024. Long March 6A stages: November 2022 (about 6 t, 830 km) 793; August 2024 (5.8 t, 800 to 860 km) 283 within six weeks. Resurs-P1 2024 (355 to 390 km): 18, 17 down within two months. Intelsat 33e 2024: 18. 2026: Starlink-34343 on 29 March (about 560 km, "internal energetic source", tens); a Zhuque-2E stage on 9 June (7); Meteor 2-7 on 5 October (855 km, tens); a Chinese satellite on 9 December (about 20). Shenzhou-20, 5 November 2025: a fragment under 1 mm cracked a window; the crew came home in another ship.

**Why things explode (R):** NASA to 2022, 268 break-ups: accidental explosion 48 %, deliberate explosion 20 %, unknown 27 %, collisions 6 %. ESA, last ten years: propulsion 43 %, unknown 22 %, anomalous 13 %, electrical 8 %, small impact 6 %. About 10 unplanned events a year; after 18 years in orbit ESA takes the probability of an explosion as zero.

**What is in orbit, 25 December 2026 (R):** 35,789 catalogued objects, of them 17,744 active satellites and 14,984 fragments and rocket bodies. ESA's model: 68,450 above 10 cm, 1.5 million of 1 to 10 cm, 230 million of 1 mm to 1 cm. Starlink: 11,164 in orbit, 9,800 in their working orbits, new ones at 462 to 484 km (43°, 53.16°, 97.29°), the older shells being lowered from 525-535 to 475-485 km. Guowang 306 launched (about 1,135 km, 50°); Qianfan 276 (1,070 km, 89°); Kuiper 498 (590 to 630 km, 51.9°); OneWeb 692 (1,200 km, 87.9°). ISS 413 × 423 km, 51.6°; Tiangong 389 × 391 km, 41.47°.

**Objects per km³ by height (ESA report 2026, figure 2.9, read from the figure's own coordinates; state of August 2024)**

| km | > 10 cm | > 1 cm | km | > 10 cm | > 1 cm |
|---|---|---|---|---|---|
| 300 | 3.2e-9 | 2.3e-8 | 850 | 3.3e-8 | 6.2e-7 |
| 400 | 1.3e-8 | 5.7e-8 | 900 | 2.4e-8 | 4.7e-7 |
| 450 | 3.3e-8 | 9.8e-8 | 1000 | 1.6e-8 | 3.2e-7 |
| 500 | 3.6e-8 | 1.4e-7 | 1200 | 2.4e-8 | 1.7e-7 |
| 550 | 2.7e-7 | 3.9e-7 | 1400 | 1.9e-8 | 9.2e-8 |
| 600 | 2.0e-8 | 1.9e-7 | 1500 | 1.2e-8 | 2.1e-7 |
| 700 | 2.1e-8 | 4.4e-7 | 2000 | 1.6e-9 | 5.2e-8 |
| 800 | 3.9e-8 | 8.2e-7 | | | |

Hits per m² and year = density × closing speed (mean 10 km/s, at most 15; R) × seconds of a year. The peak above 10 cm at 550 km was Starlink and has since moved to 460 to 485 km. No curve was found for fragments above 1 mm; the two reference models differ there up to a hundredfold, so Cortexa states millimetre hits only as "not calculated".

**How a cloud spreads (R: ESA conference paper; numbers CALC):** a ring along the orbit within hours (20 h for throws of ±100 m/s, 8 days for ±10 m/s); the pinch at the place of the break-up dissolves in days; a band around the Earth when the fastest drift of the orbital plane has lapped the slowest: about 1.1 years at 400 km and 51.6°, about 5 years at 800 km and 98.6°. Drift of the plane: dΩ/dt = −1.5·J2·(R/p)²·n·cos i (textbook form, to be opened).

**Coming down:** below 500 km the formula already in Cortexa (same source). Days from 400 km at the Sun's activity of today-like values: 235 for a compact fragment (0.005 m²/kg), 12 for a light one (0.1). Above 500 km only words were found: below 600 km several years, at 800 km often centuries, above 1,000 km a thousand years or more (NASA, R). A density of the air above 500 km with a source that can be opened is still needed before release 2.21.

**Warnings and manoeuvres (R)**

| Practice | Value |
|---|---|
| NASA: act / watch | probability above 1 in 10,000 / above 1 in 10 million; first screening 7 days ahead, decision 12 to 24 h ahead |
| ISS | manoeuvre above 1 in 10,000; 41 manoeuvres in all up to 30 April 2025, the last raising the orbit 0.53 km (about 0.30 m/s, CALC) |
| ESA satellites | more than one manoeuvre per satellite and year; about two alerts per satellite and week need a person |
| Starlink | acts at 3 in 10 million; 207,152 manoeuvres from 1 December 2025 to 31 May 2026: about 36 per satellite and year for the first generation, about 46 for the second; 148,696 in the half-year before (S) |
| Size of a manoeuvre | 0.01 to 0.05 m/s at least 20 h ahead (S) |

Probability of one meeting, closed upper bound as printed on US warning messages (R): Pc < [erf(X+) − erf(X−)]·[erf(Y+) − erf(Y−)]/4, X± = (miss ± R)/(√2·σ).

**What a hit does (R):** millimetres: holes, the greatest danger to robotic craft; above 1 cm: mission-critical, the station's shields stop up to 1 cm; about 10 cm: most likely shatters. 40 J/g means a 1,000 kg satellite is shattered by 0.8 kg at 10 km/s, a 6 t stage by 4.8 kg (CALC). A shattering collision makes 90 to 100 fragments able to shatter a like object (Kessler 2010, R).

**No blast in empty space:** no agency page states it in words; it follows from physics, and the gas of an explosion of 10 t gives about 1 Pa at 1 km and 0.001 Pa at 10 km (CALC). Cortexa shows this calculation instead of a quotation.

**Rules (R):** US practices of 2019: probability of explosion below 0.001; of collision with objects of 10 cm and more below 0.001; disposal with reliability 0.9 or better; at most 25 years; casualty risk of a re-entry below 1 in 10,000; stored energy emptied. FCC: disposal within 5 years for satellites launched after 29 September 2024 that end below 2,000 km; Dish fined 150,000 dollars in 2023 for a graveyard orbit 122 km instead of 300 km above the high orbit. ESA 2023: lifetime under 5 years, disposal above 90 %. Graveyard height above the high orbit: 235 km + 1,000·C_R·A/m (encyclopedia only; to be opened at the IADC source).

**One break-up makes the next more likely (R):** NASA's model without any new launch: 18.2 collisions in 200 years, 10.8 of them shattering, most between 900 and 1,000 km. Without disposal the population grows 330 % in 200 years; with the 25-year rule at 90 % compliance 110 %. These are the published numbers against which Cortexa's added-up risk of today's population is compared: about one shattering collision in twenty years.

### R7 Starship: handling, catch, propellant in orbit, the lander, Florida (report "Starship handling and next steps")

**On the ground (R unless marked)**

| Step | Fact |
|---|---|
| Sea transport Texas to Florida | Barge without engines, towed, one stage per trip, "less than a week"; the first, Booster 24, took 4 to 5 days and arrived 12 December 2026 |
| Road to the pad in Florida | Vertical, more than six miles, about ten hours (17 December) |
| Order of tests in Florida | Loading test without engines, back to the hall, 33 engines fitted, static fire of all 33 on the pad, back, full stack, rehearsal with propellant, launch |
| Loading | More than 5,000 t in about 33 to 34 minutes: at least 147 t a minute (CALC). Booster 3,650 t, ship 1,600 t (S and encyclopedia) |
| Countdown of flight 16 | −50:00 poll for loading; −36:05 ship oxygen; −35:53 booster oxygen; −34:54 ship methane; −33:55 booster methane; −21:40 engine chill; −2:50 booster full; −2:10 ship full; −0:30 go; −0:17 flame diverter; −0:03 engine start |
| Water | Florida: 400,000 gal a launch, 300,000 a static fire, 68,000 a landing at the tower |
| Static fire | Up to 15 s, by day, one per stage per launch (basis of the FAA) |
| After the catch, flight 16 | Booster made safe in nearly 8 h, left for its hall 12 h 35 min after the catch; ship about 8 h, in its hall after 11 h (relayed, R2) |
| Pad | Needs 12 to 24 days between launches, not yet shown; best gap 38 days; on flight 16 one tower caught the booster and 22 h later the ship |

**The catch (R):** booster: boostback 2:25 to 3:02, landing burn 6:04 to 6:29 with 13, then 5, then 3 engines. Ship: entry 22:10:01, subsonic 22:29:47, burn and flip 22:31:51, three to two engines 22:32:01, two to one 22:32:08, catch 22:32:09. Commit: a manual command of the flight director before the boostback ends, otherwise offshore; flight 15 diverted by itself for low fuel and was destroyed over the Gulf. Ship: go or no-go before the orbit burn; early endings near Hawaii and off Chile; after the deorbit burn only a deliberate tumble or a late turn into the Gulf. Not published: accuracy, loads at the catch points, thresholds.

**Cold propellant in orbit**

- Loss = heat leak / heat of vaporisation. Oxygen 213.1 kJ/kg at 90.19 K; methane 510.8 kJ/kg at 111.67 K; densities 1,141.2 and 422.4 kg/m³; surface tensions 0.01315 and 0.01292 N/m (NIST, R). One kilowatt of leak boils 405 kg of oxygen or 169 kg of methane a day (CALC).
- Heat in low orbit (NASA/TM-2001-211221, R): Sun 1,367 W/m² (1,322 to 1,414); Earth's own radiation 235 to 260 W/m²; reflected share 0.16 to 0.22.
- Published rates: a shielded passive depot "well under 0.05 % per day" (R); zero with 35 layers and a cooler (R). For Starship none: the transfer test itself is to measure it (NASA, October 2026, R). So the owner's open part stays open; the range offered is 0.05 to 0.5 % a day, marked as assumption.
- Settling: Bond number ρ·a·R²/σ above about 10 (R). Flown: Centaur 10⁻³ g, later 8×10⁻⁵ g; Saturn 2×10⁻⁵ g. Two docked ships of 3,000 t need about 2.9 kN for 10⁻⁴ g (CALC). Starship flight 3 moved about 5 t of oxygen at "milli-g" (the amount is stated as 5 t, "thousands of pounds" and "multiple tons" by different sources).
- Transfer between ships: flow, duration, chill-down loss and the amount of the demonstration are not published. Tankers to fill a lander: 4 to 8 (Musk), "10-ish", more than 10 (NASA OIG), 14 (bid), 16 (GAO 2021), "high teens", up to 22 (safety panel, October 2026). One tanker every 6 days as the target; filling begins more than 200 days before the crew; the filled lander may wait 100 days at the Moon (R). Campaign: 10 tankers 54 days, 16 tankers 90 days, 22 tankers 126 days (CALC).

**NASA's steps for the lander, December 2026 (R):** transfer inside one ship (done 2024); long flight (not flown); transfer between ships (2027); Artemis III in low Earth orbit with a standard version 3 ship carrying a docking unit on its nose, Orion the active side, no refuelling, 2027; uncrewed landing within 100 m, two hours of telemetry, relight of a main engine and lift-off; Artemis IV early 2028, Artemis V late 2028, provider not yet assigned.

**Lander (R):** about 52 m; six Raptor 3; cabin more than 600 m³; two airlocks; a basket on a pulley about 35 m above the ground; cargo version 15 t for NASA. Dry mass, propellant load and legs: not published. NASA's budget of speed changes: 3,200 m/s to leave low orbit; 450 into the halo orbit; about 750 to low lunar orbit; about 2,050 down; about 2,610 up to the halo orbit; about 9,060 in all (CALC).

**Florida (R):** review signed 29 to 30 January 2026 for up to 44 launches and 88 landings a year at LC-39A; directions 40° to 115°, none polar; booster back to the tower from the east, or to a platform, or expended; ship from the west over Florida, final airspace rules not yet set; whether a licence is issued was not found. First flight "late January" 2027 with Starlink V3.

**Objectives of flights 12 to 16 against outcome:** table F of the report, 24 lines: 15 met, 5 partly, 4 missed (flight 12 boostback and relight; flight 13 landing burn; flight 14 six orbits; flight 15 booster catch). What the company compares with prediction, in its own words: forces on the fuel transfer tube "higher than predicted"; heating "much larger than anticipated"; landing thrust "lower than expected"; "low fuel mass alarm". No numbers are published for tiles, flaps, residuals or catch loads.

### R8 Sound: engine figures and measured cases (report "engine nozzle sizes and sound"; formulas in note 16)

**Nozzle exit read as such (R):** Merlin 1D 0.92 m (exhaust 2,984 m/s, 845 kN); Raptor 2 1.306 m (FAA plume appendix; ratio 34.34); F-1 3.76 m; RS-25 2.304 m; RL10A-4-2 1.17 m, RL10C-1 1.45 m, RL10B-2 2.15 m; GEM 63 1.37 m, GEM 63XL 1.42 m; Shuttle booster 3.801 m; SLS booster 3.800 m; Castor 30XL 1.999 m; Vikas about 1.0 to 1.8 m by version.

**Only the width of the whole engine (encyclopedia; not a nozzle exit, so not used):** Merlin Vacuum 3.3 m, Rutherford 0.25 m, J-2 2.07 m, RD-180 3.15 m (two chambers), RD-191 1.45 m, YF-100 1.338 m, YF-77 1.5 m, TQ-12 1.5 m, Vulcain 2.1 2.5 m, Vinci 1.84 m.

**Nothing readable:** Raptor Vacuum, BE-4 (only its area ratio 23.3 and 13.4 MPa), BE-3U, BE-7, Archimedes, Reaver, Lightning, Miranda, Aeon R, RD-171MV, YF-100K, TQ-12A, TQ-15A, LE-9 (ratio 37), LE-5B-3, CE-20, S200, P120C, Zefiro, SRB-3, Curie, Prometheus, Helix, Aquila.

Consequence: where the exit size is not published but the area ratio, chamber pressure and thrust are (BE-4, LE-9, CE-20 and the owner's engines), Cortexa calculates the exit from them with its own engine formulas and marks the result Calculated. Where neither is known the engine has no calculated sound and the page says so.

**Measured cases for the check (BYU publications, R)**

| Vehicle | Measured |
|---|---|
| Falcon 9 (note 16) | sound power 195.4 dB; about 147 dB at 285 m; 113 to 117 dB at 8.45 km; peak 20 to 30 Hz at launch, 70 to 80 Hz for the one-engine landing |
| SLS Artemis I | 136.1 dB at 1.48 km; 129 at 5.2 km; 116.6 at 12.1 km; 80.5 at 49.5 km; sound power 202.4 dB |
| Saturn V, Apollo 8 | 163.5, 155.3, 152.0 dB at 81.5, 183, 366 m; peak 15 to 20 Hz |
| Antares 230 | 148.3 dB at 60 m; 144.9 at 100 m; 140.6 at 192 m; sound power 191.5 ± 0.8 dB; peak about 30 Hz |
| Delta IV Heavy | sound power 197 dB, peak 11 to 15 Hz (another paper of the same group: 191 to 194 dB, about 30 Hz) |
| Firefly Alpha, first flight | about 133 dB at 300 m; with one of four engines lost the level fell 0.75 dB and the pitch rose 30 % |
| Starship flights 5 and 6 (note 16) | 145.4 dB at 1 km; 139.4 at 2 km; 131.4 at 5 km |

Not measured or not published: Falcon Heavy, Electron, New Glenn, Ariane, Vega, Soyuz, H3, any Long March, any single engine on a test stand. Predicted by the FAA only: Starship at LC-39A 120 dB at about 10 miles, 111 dB at about 22 miles.

**A correction to a common belief:** the exhaust of a solid booster (about 2.47 km/s) is slower than that of a Merlin (2.98 km/s), not faster (R).

**What the listener is told (R):** OSHA: 90 dBA for 8 h down to 115 dBA for a quarter of an hour, 140 dB peak for a bang. Kennedy Space Center: 108 dBA for at most 2 minutes. Damage to buildings: one claim per 1,000 households at 111 dB, one per 100 at 120 dB; improbable below 140 dB. A boom of 2 psf breaks one window in 10,000 to a million; 4 psf one in 100 to 1,000.

**Aboard and at the pad (R):** inside the fairing of Ariane 6 139.5 dB, of Electron 122.9 dB (feeds the payload check of Stage 1 as a shown value). Water at the pad takes 4 dB at twice the propellant flow and 8 dB at five times (Shuttle); 5 dB in NASA's model test.

**Not found:** pulse rates of small thrusters, lengths of engine start and stop, the sound of separations, any rocket in the air of Mars (Perseverance's microphone gave nothing usable during the descent).

### R9 The Falcon fleet of 2026 and other reusable hardware (report "booster fleet year 2026")

All figures calculated by the researcher from the opened launch and booster lists (encyclopedia, revisions noted in the report), to 19 December 2026.

| Item | Value |
|---|---|
| Launches | 135 (132 Falcon 9, 3 Falcon Heavy), all successful; by month 13, 12, 15, 12, 11, 14, 12, 14, 7, 11, 7, 7 |
| By pad | Vandenberg SLC-4E 79; Cape SLC-40 53; LC-39A 3 (Heavy only) |
| Where the boosters came down (141) | ship OCISLY (Pacific) 69; ASOG (Atlantic) 32; JRTI 11, its last on 21 April, then given to carrying Starship stages; on land LZ-4 10, LZ-40 10, LZ-2 4, LZ-1 1; expended 4; 137 landings of 137 tried |
| Boosters | 27 flew; ten of them flew all 79 Vandenberg launches; 6 new; 26 listed active at the end (table in the report: B1067 37 flights, B1063 36, B1071 35, B1077, B1078, B1080 30 each, down to B1099 with none) |
| Days between two flights of one booster (134 cases) | least 14.2; quarter 31.9; median 41.7; three quarters 58.7; most 230. From Vandenberg median 37.5; from Florida 56.9 |
| Floors | after a landing on a ship never under 20.5 days in 2026; the record of 9.15 days (2025) and both cases under 20 days began with a landing on land |
| Pad | SLC-40 median 4.9 days, least 45 h; SLC-4E median 4.0 days, least 32 h |
| Ship, landing to landing | OCISLY median 4.0 days, least 67 h; ASOG median 5.8, least 90 h |
| Stand-downs 2024 to 2026 | 15 days (July 2024, oxygen line), 3 days (booster fell on the ship), 9 days (March 2025, fire after landing), 5.2 days (February 2026, second stage) |
| Second stages | new for every launch; in 2026 one every 2.6 days (CALC); no rate stated by the company on an opened page |

**Way back (R):** ships wait about 630 to 640 km out for Starlink flights; fastest return to port 50 h; three days in the dated examples; lifted within hours; legs folded; laid down; by road to the hall. One case states "nine days in refurbishment" within a turnaround of 21 days (2022). No sea-state number is published; launches were put off for "poor booster recovery weather" (8 November 2025). Boosters lost after touching down: B1058 in a storm on the way home (2023), B1062 fell over (2024), B1086 burnt and fell (2025); none in 2026.

**Proposed steps, days (only the first line and the last two rest on a source; the others are inference sized to the measured totals)**

| Step | Fastest, landing on land | Usual, landing on a ship |
|---|---|---|
| Secured and towed to port | 0 | 3.0 |
| Lifted off, legs folded, laid down | 1.0 | 1.5 |
| Road to the hall | 0.2 | 0.5 |
| Inspection and work | 4.0 | 12 |
| Waiting for a mission, a pad or a ship | 0.5 | 22 |
| Second stage joined, checks | 1.5 | 1.0 |
| Payload joined to lift-off | 2.0 | 2.0 |
| Total | 9.2 | 42 |

**Fairing halves (R):** ships Bob and Doug (Florida), GO Beyond (California); taken from the water; most flights 40; fastest reflight 9 days 8 h. Shares recovered and time to port: not found.

**Engines (R):** RS-25 rated 27,000 s or 55 missions; the new RL10 qualified with 5,000 s over 28 starts; one Merlin on its 22nd launch (February 2024); 29 of 33 Raptors reused on Starship flight 9; engines of the caught Ship 42 fired again; BE-4: all seven replaced for New Glenn's first reflight. No life limit published for Merlin, Raptor, BE-4.

**Others (R):** New Glenn: one booster landed twice (157 days between), the third destroyed with the pad on 28 May 2026. Electron: no whole stage flown again. Neutron: not flown. Zhuque-3: landed 18 August 2026 (its page contradicts itself on whether it stayed upright), no reflight. Long March 10B: caught in a net 10 July 2026, no reflight. Dragon: crew capsules fly again after a median of 232 days, at the least 137; cargo 322 and 164; certified for 5 flights, working toward 15; splashdowns moved to the Pacific. Orion reuses only boxes and a seat so far.

**Landing places at the freeze:** LZ-1 given up (used once more on 2 October 2026), LZ-2 for Heavy side boosters, LZ-40 inside SLC-40 since 13 February 2026, LZ-4 at Vandenberg.
