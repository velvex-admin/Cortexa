# The 106 errors of version 1.2.0

Examination of 24 December 2026. The state of each is kept here; the stage that handles it is in `docs/PLAN_CORTEXA_2.md`, section 10.

## A. Flights and journeys

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| A1 | Critical | Flights pass through mountains | A lander launched from the floor of Shackleton crater passes up to 2.6 km below the ground and is reported as "reached". From Tycho crater it is 3.2 km. From Shackleton, Tycho and Hadley, more than half of the checked points lie below the ground. The search for a path has no minimum height and never compares the path with the terrain map. | Check the whole path against the terrain; rise vertically first; insert into orbit at a safe height (Apollo used about 18 km). | simulation/flight/ascent.py, _search_hop |
| A2 | Critical | The same fuel is used twice | The two-stage rocket puts 14 t into Earth orbit with 183 m/s left. The same rocket with the same 14 t is then declared able to reach the Moon (needs 3,953 m/s), Mars (5,887) and Venus (7,710). A journey starts again with full tanks. | One continuous vehicle state from launch to end: stages, fuel, orbit, time. | simulation/flights.py:113 |
| A3 | Critical | Rockets slide sideways off the pad | Every launch that does not head exactly east. For a polar orbit from Cape Canaveral, after 10 seconds the rocket is 208 m high and already 4 km west of the pad; after 60 seconds, 24 km. The path is drawn in one flat plane while the ground turns away beneath it. | Calculate the flight in three dimensions. | simulation/flight/run.py, _paths |
| A4 | Critical | Good rockets are declared failures | To a 5,000 km orbit: 0 t fails, 1 t fails, 3 t succeeds, 6 t fails. More engine thrust also turns success into failure. The search for a path gives up, and Cortexa blames the rocket. | A proper optimiser with throttling; "no path found" must never be filed as a failure of the rocket. | ascent.py:191, 406, 416 |
| A5 | Critical | Space engines work at full thrust on the ground | A rocket whose engines give no thrust at sea level is shown as "it would stay on the ground" in Rocket works, and is then launched successfully. | Store the nozzle size; stop using 0 to mean "unknown". | rocketry/engines.py:110, ascent.py:55 |
| A6 | Major | The launch form offers absurd combinations | On the Moon it proposes the 418 t Earth rocket by default. It has 9 times more thrust than it needs, reaches orbit in 91 seconds and arrives with 195 t of fuel. There is no warning. | Propose vehicles that suit the world; explain why a choice is unsuitable. | apps/web/src/Tests.tsx |
| A7 | Major | No limit on force, air pressure or heating | An overpowered design flies at 43.6 g and at about 30 times the normal air pressure on the vehicle, without comment. Nothing would survive that. | Limits that throttle the engines, and a verdict when the structure would break. | ascent.py:369 |
| A8 | Major | A 110 km orbit is accepted as lasting | It is accepted "with 1,077 m/s to spare" and the craft circles forever. By Cortexa's own air table it would come down in about 2 minutes; at 200 km in about 2 days. | Calculate and show the lifetime of every orbit. | simulation/flight/run.py:21 |
| A9 | Major | Orbits that cannot exist are accepted | An orbit 5,000 km above Phobos is "reached", although Phobos holds objects only within about 17 km of its centre; beyond that, Mars takes them. | Refuse orbits outside the reach of a moon's gravity; later, true three-body orbits. | api/routes.py:906 |
| A10 | Major | Orbiters at giant planets are declared impossible | Cortexa demands 17.8 km/s to stop at Jupiter, because it brakes into a circle just above the clouds. The real Juno probe planned 0.54 km/s, into a long ellipse. | Let the owner choose the arrival orbit. | simulation/flight/run.py:28 |
| A11 | Major | No arrival uses the air | Every arrival is by engine alone. Returning from the Moon is charged 3.1 km/s of braking; Apollo and Orion used a heat shield. | Direct entry, capture and braking by air. | flight/run.py |
| A12 | Major | Satellites follow frozen orbits | The flattening of the Earth, the air, the Moon and the Sun do not act on them. At 400 km the position is wrong by about 1,100 km after one day. Sun-synchronous orbits, which most Earth-observation satellites use, cannot exist in Cortexa. | A real orbit propagator with these forces. | packages/engine/src/fleet.ts |
| A13 | Major | Journeys use one body's gravity at a time | I predicted the real Artemis II flight for four days. With the Earth's gravity only: 15,679 km wrong. With the Moon, the Sun and the Earth's flattening: 167 km. | Numerical integration with all relevant bodies. | simulation/flight |
| A14 | Major | Impossible journeys are "within limits" | Earth to the Sun is accepted, although it needs 201 km/s; the fastest real rockets manage a small fraction of that. A launch in the year 2285 is accepted although planet positions end in 2049. | Limits of validity for every calculation, and an outcome "outside range". | simulation/flights.py |
| A15 | Major | The speed budget does not add up | 73 m/s are missing from the listed losses: the loss from air pressing on the nozzles is never reported. The steering loss is measured in an unusual way and cannot be compared with literature. | List every loss in the usual definition and show that the sum closes. | simulation/verify.py:55 |
| A16 | Major | The result can depend on chance | For a 1,500 km orbit, five repeats of the search give between -33 and +84 m/s: success or failure by luck. A fixed starting number hides it. | Refine the best path and check it with several starts. | ascent.py |
| A17 | Major | Booster failure is not physical | If one of two boosters fails, the other burns the fuel of the failed one at half thrust. In reality the vehicle turns and breaks up. | Uneven thrust, loss of control, abort. | flight/run.py:82 |
| A18 | Major | Failing makes an engine more reliable | From 30% risk, two good tests give 19%, but five failures give 0.9%. | A real reliability method with published flight records. | rocketry/engines.py:127 |
| A19 | Major | Some weights miss the stated accuracy | Delta IV main stage 38% too light; half an RD-180 engine 57% too light. The documents promise a quarter and a third. | Calibrate against a larger table of real stages and engines. | rocketry |
| A20 | Major | Impossible engines are accepted | Example: one engine with ten times the thrust of a Saturn V engine at 330 bar. There is no fuel mixture, cooling or pump calculation. | NASA's own combustion program (CEA) and checks of feasibility. | rocketry/engines.py |
| A21 | Major | Rocket works knows only low orbit and simple transfers | No transfer to geostationary orbit, no sun-synchronous orbit, no free return around the Moon. Payload to Mars for a Falcon-like rocket is 20% below the published figure. | Payload curves for all usual orbits. | rocketry/reach |
| A22 | Minor | Dropped stages land in the wrong place | 17 to 114 km off for launches that do not head east. | Follows from A3. | flight/run.py:200 |
| A23 | Minor | The rocket freezes and then jumps | At engine cut-off the drawn flight stands still for up to 1.1 s, then jumps 1 to 9 km. | Follows from A3. | flights.ts |
| A24 | Minor | Launches only to the north | Real polar launches from California fly south. No range safety, no turns during the climb. | Both directions, permitted corridors. | api, ascent.py |
| A25 | Minor | A failed flight reports loads that never happened | Lost at 60 s: the graph says 2.3 g, the table 6.8 g. | Recalculate after cutting the flight. | flight/run.py, _end |
| A26 | Minor | Smaller wrong statements | Tank test shows a cylinder's expected value for a sphere (89 instead of 52 MPa). On Venus "the engines push -1085%". Return journeys repeat the wrong speed. The server lets the space tug lift off from the ground. | Correct each one. | several |

## B. Missions and design: why it felt like blocks without purpose

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| B1 | Critical | Impossible missions are approved | A rocket that lifts 10 t, together with a 38 t tug, passes every check. The checks look at single links, never at the whole. | One ledger of mass, fuel, power and time for the whole mission. | missions/plans.py:110 |
| B2 | Critical | Landing is never calculated | "Delivers to a place on Mars" is satisfied as soon as something reaches an orbit around Mars. | Entry, descent and landing as separate, checked phases. | missions/plans.py |
| B3 | Critical | A solid block reaches orbit | I gave a 6 x 6 x 4 m block typed-in engine figures. Result: "Works. Reaches a 200 km orbit with 284,776 m/s to spare". Its own weight was ignored. | Weight, tanks and engines must follow from the design; limits for typed figures. | registry, simulation/flights.py |
| B4 | Major | Missions have no aim | There is no field for an objective, a requirement, a phase, a success criterion or a result. The mission screen starts empty. What exists is a list of achievements. | See part 5: missions begin with a need and measurable requirements. | missions, Missions.tsx |
| B5 | Major | After orbit there is nothing to do | No further burn, no release of a satellite, no landing, no docking. This is why your flight "just rolled around the Moon". | Events and manoeuvres after launch. | simulation, FlightBar |
| B6 | Major | Your satellite can do nothing | It has a weight, a width and a power figure. The program has no antenna, signal, pointing, battery, data or contact with the ground. | Working subsystems (part 5). | hangar/satellite.json |
| B7 | Major | The Workshop knows only shapes | Boxes and cylinders that can be added, cut and repeated. No materials, wall thickness, centre of mass, connections or parts with a function. | Design from requirements to subsystems to real components; the shape comes last. | Workshop.tsx, geometry |
| B8 | Major | One density for everything | Weight is volume times 300 kg per cubic metre, whatever the part is. | Real materials and real component weights. | geometry/designs.py:63 |
| B9 | Major | Three unconnected ways to define a rocket | Hangar, Workshop and Rocket works follow different rules. | Merge into one vehicle model. | several |
| B10 | Major | One rocket, two contradictory descriptions | A rocket from Rocket works can be opened in the Workshop and turned into a 5 m slab that still weighs 497 t and still "carries" 10 t. | Open it in the right place; one source of figures. | Bars.tsx:79, Chronicle.tsx:45 |
| B11 | Major | Dates in a mission are not compared | A mission launched in December 2026 continues with a journey that leaves in November 2028. | A single timeline. | missions/plans.py |
| B12 | Major | Rocket works loses unsaved work | Close it after moving a slider and the change is gone, without a warning. | Draft and undo, as in the Workshop. | Works.tsx:176 |
| B13 | Minor | A rocket cannot carry a tug | The link is refused with "That kind of link does not fit those two things". | Allow vehicles as payloads. | missions/plans.py |
| B14 | Minor | Cargo without meaning | The default is "Just a weight". The list also offers six launch towers and the rocket itself. | Offer real payloads with a function. | Tests.tsx |
| B15 | Minor | No sense of size; decimal comma refused | A dish 2,000 km wide is accepted. "2,5" gives "Cannot work out". | Limits, and accept both notations. | geometry |
| B16 | Minor | "Change something" forgets the settings | Cargo, height, tilt and date are lost when a test is repeated with a change. | Carry all settings over. | Tests.tsx:255 |

## C. Places: conditions that are wrong

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| C1 | Critical | Dark craters are reported as sunlit | Floor of Shackleton crater: "The Sun does not set for another 46 days", with a solar power figure and -110 °C. In reality the floor is permanently dark and far colder. Cortexa assumes a flat horizon everywhere. | Calculate the real horizon from the height map, for light, power, temperature and radio. | environment/provider.py:71, 247 |
| C2 | Major | Visibility of the Earth is wrong on slow worlds | Iapetus: "Earth is always in the sky". The truth is about half the time. Only 27 days are examined on every world. | Examine whole days of the world concerned. | provider.py:95 |
| C3 | Major | Mercury is far too cold | 294 to 315 °C at the hottest place, depending on the date asked; the published maximum is about 427 °C. Solar power there is up to 38% too low. | Use the Sun's distance at local noon. | provider.py:75, 250 |
| C4 | Major | Mars has one temperature everywhere | About -28 °C on average at Jezero and nearly the same at the pole. NASA's mean value is about -59 °C. Season and time of day are ignored. | Tables from the Mars climate database. | environment/atmosphere.py |
| C5 | Major | Mars air pressure is too high and has no season | 699 Pa against a mean of 636 Pa; the real value swings between 400 and 870 Pa. At 100 km height the air is about 20 times too dense, which would ruin any landing calculation. | Seasonal cycle, then the same climate tables. | environment/atmosphere.py:58 |
| C6 | Major | Mountain weather is that of the valley | Everest: -10 °C in December and 13 km/h of wind. The published January mean is -36 °C. | Correct for height; state the averaging area. | provider.py:221 |
| C7 | Major | The sea has no depth | The deepest place in the ocean: "0 m, level ground". The truth is about 10,900 m. | Add the world sea-floor map (7.5 GB, can be reduced). | data/heights.py:373 |
| C8 | Major | Measured heights exist but are not used | No heights for Mercury, Venus, Pluto, Charon and others, although public maps exist (0.07 to 0.6 GB each). Relief there is drawn, not measured. | Add them. Most fit on the present disk. | catalogue |
| C9 | Major | All map pictures are half as sharp as they could be | One borderline number (0.71 instead of just under 0.7071) halves the east-west sharpness on every world. Mars is delivered at 10 x 20 m instead of the 5 m stated. | Correct the number, serve one level more, state the true sharpness. | data/tiling.py:14, tiling.ts |
| C10 | Major | Mars close-ups are drowned in old colour | The sharp picture is mixed with a blurred colour map of the 1970s. At Jezero more than half of the fine detail is lost. | Take only the hue from the old map; offer the original. | data/maps.py:298 |
| C11 | Major | One kind of ground for all airless worlds | Europa, which is bright ice, is calculated as dark rock. | A table of measured values for each world. | provider.py:250 |
| C12 | Major | Mount Everest is 139 m too low, and the test accepts it | 8,710 m instead of 8,849 m. K2 is about 260 m too low. My test was set around the wrong value. | True values in the tests, better heights, stated error. | tests/backend/test_sky.py:83 |
| C13 | Major | "No air, measured" where there is air | Triton and Pluto have thin air that has been measured. | Say "not modelled" instead of "measured 0". | provider.py:192 |
| C14 | Minor | Eclipses by the planet are ignored for moons | Io loses about 2 of every 42 hours of sunlight to Jupiter; the reports leave such eclipses out. | Include them in light and power. | provider.py |
| C15 | Minor | No local gravity | Gravity is uniform apart from height. The Moon's dense regions, which bring low orbits down, are missing. | Gravity maps from the GRAIL mission (small). | environment/gravity.py |
| C16 | Minor | Smaller errors | False slopes at the poles of Mars; Triton 93 to 273 km from its correct place; dates end a day early in 2049. | Correct each one. | data/heights.py:386, kernels |

## D. Lag and picture

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| D1 | Critical | The camera aims at where the rocket was | The camera is aimed first and the rocket is moved afterwards. In orbit the rocket is then 600 m to 10 km away from the picture centre. The slower the computer, the worse. In the test the rocket was missing while playing and present when paused. | Move the rocket first, then aim the camera, with one time per picture. | engine.ts:475, 1242 |
| D2 | Major | The Moon arrives too slowly during a flight | 100 to 540 map pieces were waiting during your kind of flight, from a slow public server, while the camera moved at 1.6 km per second just above the ground. | Load the flight path in advance; keep lunar maps on the disk. | loader, data/maps.py |
| D3 | Major | The start of a flight stalls | Drawing programs rise from 22 to 49 at the moment you press the button, with single stalls of seconds in the test. | Prepare them before the button is pressed. | flights.ts, engine.ts |
| D4 | Major | Quality falls to the lowest level at once | On the Moon launch the rocket became blocky and stayed so. | Lower the background first, never the vehicle. | pace.ts |
| D5 | Major | Work blocks the picture | Single pictures needed up to 375 ms of calculation, with pauses of 1 to 1.7 s in the first 10 seconds (test computer). | Move unpacking and terrain building off the main thread. | globe.ts, loader |
| D6 | Major | Opening the Workshop about 16 times restarts Cortexa | The browser removes the oldest 3D view, which is the main one. Unsaved work is lost. | One shared view; restore instead of restart. | bench.ts:264, engine.ts:247 |
| D7 | Major | Structures cost half of all drawing | At Cape Canaveral about half of the triangles and drawing calls. | Simplified models at a distance; fewer calls. | builds.ts |
| D8 | Major | The server's memory grows | 1.27 GB in one long session, on a computer with 6.4 GB. | Find the cause; set a limit. | backend |
| D9 | Major | Without internet, new places stay blurred | Only what was visited before is stored, up to 2 GB. | Downloaded regions. This is what a drive is for. | data |
| D10 | Major | Invented relief is not labelled | Near Enceladus the screen names NASA's map while the fine relief is drawn by Cortexa. | Label it at every height. | globe.ts:300 |
| D11 | Minor | A flight over the night side is black | From about 2 minutes on, your flight showed almost nothing. | Show the ground outline, coordinates and a choice of light. | engine |
| D12 | Minor | Orbits are drawn from straight lines | The height of a "200 km" orbit wobbles between 195 and 199 km. | Calculate every position. | flights.ts:300 |
| D13 | Minor | Night ground near towns glows yellow | A coarse night-light map is stretched over the ground. | Fade it out near the ground. | shaders.ts:431 |
| D14 | Minor | No limit on pictures per second | A flight draws as fast as it can, which heats the computer. | Steady 30 per second. | engine.ts |
| D15 | Minor | Drawing materials are not released after a flight | After eight replays the count rose from 270 to 818. | Release them. | flights.ts:557 |

## E. Interface

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| E1 | Major | "Speed" changes its meaning in mid-flight | At engine cut-off it jumps from 7,331 to 7,787 m/s: first relative to the air, then relative to the stars. | Show both, with names. | flights.ts:340 |
| E2 | Major | "Height" is not defined | A 60 km orbit reads 53.8 km, because height is measured above the ground below. | Name the reference. | FlightBar |
| E3 | Major | Graphs without axes, with a wrong time | "Up to 5.2 g at 8 min" gives the end of the flight, not the moment of the peak. | Proper axes, zoom, comparison of runs. | ui.tsx:145 |
| E4 | Major | The table of checks cannot be read | Bare numbers without unit, expected value or tolerance. A scientist would look here first. | Expected, achieved, tolerance, source. | Settings |
| E5 | Major | A journey gives eight numbers | No diagram of departure and arrival dates, no list of burns, no arrival speed. | The standard diagram and a table of manoeuvres. | Results |
| E6 | Major | Nothing can be exported for others | No table file, and no trajectory file in the international format. | CSV and the CCSDS trajectory format, which professional programs read. | api |
| E7 | Major | The banner about new models covers panels | It returns at every start and blocked the button "Watch it fly" in a narrow window. | Move it; ask once. | App.tsx:233 |
| E8 | Major | Soft words hide the science | "Push", "Weighs", "Fuel economy" instead of thrust, mass and specific impulse with units. | Correct terms, each opening to its meaning, formula and source. | apps/web |
| E9 | Major | Typed figures are labelled "Real" | "Real" is defined as measured by instruments. | A fourth label: Entered. | Selection.tsx:313 |
| E10 | Major | One drawing error blanks the whole page | There is no protection around the panels. | Contain the error and keep the rest. | apps/web |
| E11 | Minor | Times without a time zone | No universal time, although all mission work uses it. | UTC, with local time on request. | Bars.tsx:113 |
| E12 | Minor | Build can refer to another place | The panel still said "Audit base" with a Cape Canaveral structure selected. | Follow the selection. | Build |
| E13 | Minor | Keyboard and small targets | 13 of 33 controls cannot be reached by keyboard; 13 are too small. | Correct all. | apps/web |
| E14 | Minor | Labels show through panels | Place names appear beneath cards. | Hide them there. | apps/web |

## F. Data safety

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| F1 | Critical | A damaged planet file is not noticed | After 3,000 altered bits, Cortexa still reported the same fingerprint while the Moon moved by up to 0.7 km. A record can claim data that were not used. | Verify the files at the start and before every record. | astro/kernels.py:113 |
| F2 | Major | A monthly download can disable the program | A Wi-Fi login page saved in place of the data file makes all positions unavailable. | Check the new file before replacing the old one. | api/services.py:168 |
| F3 | Major | A flight lost in a crash leaves no record | The design promises that failed and lost runs are recorded. | File it as lost. | simulation/jobs.py:76 |
| F4 | Major | A damaged design file is delivered unchecked | The ordinary safety copy does not repair it either. | Verify on reading. | registry/store.py |
| F5 | Major | A full disk stops the maps | The picture has arrived but cannot be stored, and the request fails. | Show it without storing it. | data/maps.py:126 |
| F6 | Major | Most sources have no fingerprint | Pictures 0 of 51, terrain 0 of 11, names 0 of 32. The design requires all. | Add them. | catalogue |
| F7 | Major | All position work waits in one queue | A simple question took 1 s instead of 0.01 s while six long ones ran. | Several worker processes. | astro |
| F8 | Minor | Some faulty requests are not refused properly | Impossible coordinates and dates give "Something went wrong" or are accepted, such as latitude 95. | One shared check. | api/routes.py |
| F9 | Minor | Missing limits | A site name of 100,000 letters; a structure moved 1,000,000 km; files of any size read into memory. | Limits. | api/routes.py:586, 868 |
| F10 | Minor | Eight of 51 map sources state no terms of use | This matters on the day you show Cortexa in public. | Clarify or replace them. | catalogue |
| F11 | Minor | Old working files are never cleared | Backups and run folders grow slowly. | Clear by rule, with your consent. | registry |

## G. Evidence: what a professional would reject first

| No. | Weight | Error | Evidence | Correction | Where |
|---|---|---|---|---|---|
| G1 | Major | "Verified" is given too easily | Seven internal checks give every launch the grade E1, including the flights through mountains. None compares a launch with a real one. | Grades only within the range that was compared with outside data. | simulation/verify.py |
| G2 | Major | No uncertainty anywhere | Every record says "not characterised". Professionals trust a number only with its uncertainty. | Ranges from many varied runs. | experiments/records.py:51 |
| G3 | Major | Nobody else could repeat a result | The record lacks versions of materials, terrain, solver and data files. A repeated test draws its data afresh. | A complete record that another person can run again. | simulation/flights.py:195 |
| G4 | Major | Some tests confirm the program's own error | Everest is the example (C12). | Outside values only. | tests |
| G5 | Major | Large areas are never compared with reality | Temperature, Mars and Venus air, solar power, climate and launch results. | 30 to 50 outside cases with source, tolerance and achieved error. | tests |
| G6 | Major | Game rules are written into scientific records | Failure chances are "a rule of this game". | Remove or separate them. | decision D-73 |
| G7 | Minor | 13 of 197 tests fail when run together | They pass when run in groups, which is how I ran them. | Isolate the position service. | tests/backend |
| G8 | Major | Promised in the blueprint, not built | Magnetic field, radiation, upper air, local horizon, detailed gravity, Vesta and Ceres, sea floor, standard stress tests, export for research. | Build or strike out, each by decision. | docs/blueprint |

## State on 24 December 2026, version 2.2

| Group | Corrected | Gone with the reset | Open |
|---|---|---|---|
| A Flights and journeys | A1 to A9, A11, A13 to A16, A19, A20, A22, A23, A25, A26; A17 (such a flight is refused with the reason); A21 for the orbits, the Moon and Mars, but payloads of rockets with few published figures are too high; A24 for both directions and the published corridors | A10, A12, A18 | A24: turns during the climb. Wind during the climb |
| B Missions and design | B1, B2 and B5 (one ledger from lift-off to the end; landing is calculated), B4 (programmes with aim, requirements and reviews), B11 (one timeline for each flight), B13, B14, B16 | none | B3 (a shape from the Workshop with typed-in engine figures is still taken at its word), B6 to B10, B12, B15: designs made of parts that do something, with Stage 6 |
| C Places | C1, C2, C4 to C7, C9, C10, C12, C14 to C16 (C15 for flights; the weight at a place still follows from height and latitude alone) | C3, C8, C11, C13 | none |
| D Lag and picture | D1 to D4, D6 to D8, D10 to D15; D5 in part | none | D5: large pieces are still unpacked on the main thread, but only a few milliseconds of it for each picture. D9: needs a drive |
| E Interface | E1 to E14. E5: the planets stand still (D-79), so the diagram shows the length of the way and not the date of departure | none | none |
| F Data safety | F1 to F5, F8 to F11; F6 in part | none | F6: live map services offer no fingerprint; each piece is fingerprinted when it is stored. F7: far fewer questions since the date stands still, not measured again |
| G Evidence | G4 for the summits; G7 (all 226 tests pass together in one process, 230 s); G5 in part (light, temperature, air pressure, dust and flights are compared with outside data; solar power and the climate of the Earth are not); G8 in part (horizon, radiation at one place on each world, sea floor) | G6 | G1, G2, G3 and the rest of G5 and G8: Stages 3, 4 and 8. |

How the corrections were measured (without a graphics chip, on the test computer):

| Error | Before | Now |
|---|---|---|
| D2 maps along a flight | asked for when already below | up to 1,200 pieces asked for before the clock starts |
| D3 drawing programs made during lift-off | 27 | 0 |
| D8 memory of the server after 670 batches of maps | 9,400 MB | 588 MB at most, 484 MB afterwards |
| D12 a 200 km orbit | 195 to 199 km | within 10 m |
