# 24 Starship: handling, catch, propellant in orbit, lander, Florida

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

Research report, 26 Dec 2026. No file under `/home/user/Cortexa` was created or changed.

Marks: **R** = page or PDF opened and read; **R2** = read on a secondary page that relays another source; **S** = search result only; **CALC** = my arithmetic; **memory** = not checked.

**Access limits.** web.archive.org is blocked, so the archived pre-flight versions of the mission pages (snapshots exist for all five flights) could not be read. GAO-26-108556, NASASpaceflight.com, Numerama and two Space.com pages refused the connection.

## Source key

- [Mn] R: `https://content.spacex.com/api/spacex-website/missions/starship-flight-n` (count-down, planned time line, post-flight text)
- [U:id] R: `https://content.spacex.com/api/spacex-website/updates`, ids `starship-v3`, `starship-to-florida`, `starship-catch`, `orbital-starship`, `moon-and-beyond`, `sharing-the-sky`, `starship-sonic-boom`, `starship-static-fire-update`, `building-starship`, `flight-9-report`
- [OIG] R: https://oig.nasa.gov/wp-content/uploads/2026/03/final-report-ig-26-004-nasas-management-of-the-human-landing-system-contracts.pdf
- [IAC26] R: https://ntrs.nasa.gov/api/citations/20260008717/downloads/HLS%20IAC%202026%20FINAL.pdf (NASA, Oct 2026)
- [IAC25] R: https://ntrs.nasa.gov/api/citations/20250008727/downloads/IAC%2025%20B3%201%20v3.pdf
- [EIS] R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-SSH-LC-39A-Final-EIS-Volume-I.pdf (Jan 2026)
- [ROD] R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-SSH-LC-39A-Final-EIS-ROD.pdf
- [BRO] R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-39A-EIS_Brochure_Final_pages.pdf
- [TEA] R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship/Final_Tiered_EA_Additional_Launch_Trajectories_Starship_RTLS_mission_profiles_SpaceX_Starship-Super_Heavy_Boca_Chica.pdf (Feb 2026)
- [NIST] R: https://webbook.nist.gov/cgi/fluid.cgi (saturation tables, O2 `C7782447`, CH4 `C74828`)
- [TM] R: https://ntrs.nasa.gov/api/citations/20020004360/downloads/20020004360.pdf (NASA/TM-2001-211221)
- [CPD] R: https://ntrs.nasa.gov/api/citations/20120010675/downloads/20120010675.pdf (NASA KSC/ULA depot study)
- [KUT] R: https://www.ulalaunch.com/docs/default-source/extended-duration/settled-cryogenic-propellant-transfer-2006-4436.pdf
- [HOF] R: https://ntrs.nasa.gov/api/citations/20220018513/downloads/AIAA%20SciTech%202023%20-%20Operational%20Techniques%20for%20CFM.pdf
- [HAU] R (abstract only): https://ntrs.nasa.gov/citations/20250001056
- [ISCPT] R: https://ntrs.nasa.gov/citations/20250004625
- [MEY] R: https://ntrs.nasa.gov/api/citations/20230000361/downloads/M%20Meyer%20Concept%20study%20CFM%20for%20Mars%20rev%20Unmarked%20121322.pdf
- [NRHO] R: https://www.nasa.gov/wp-content/uploads/2023/10/nrho-artemis-orbit.pdf (NASA Architecture Workshop, June 2023)
- [TP] R: https://www.nasa.gov/directorates/stmd/2020-nasa-tipping-point-selections/
- [N3] R: https://www.nasa.gov/missions/artemis/nasa-artemis-mission-progresses-with-spacex-starship-test-flight/
- [NA3] R: https://www.nasa.gov/directorates/esdmd/artemis-campaign-development-division/human-landing-system-program/how-nasas-artemis-iii-lander-test-will-pave-way-for-moon-landings/
- [SFN-a] R: https://spaceflightnow.com/2026/12/14/spacexs-starship-super-heavy-booster-arrives-in-florida-for-pre-launch-testing/
- [SFN-b] R: https://spaceflightnow.com/2026/12/18/spacex-places-first-starship-booster-on-florida-launch-pad-ahead-of-testing/
- [SFN-c] R: https://spaceflightnow.com/2026/12/22/double-catch-historic-milestone-for-spacexs-revolutionary-starship-launcher/
- [SFN12a] R: https://spaceflightnow.com/2026/05/12/spacex-targets-may-19-for-debut-of-starship-super-heavy-version-3-launch-pad-2/
- [SFN12b] R: https://spaceflightnow.com/?p=73432
- [TES] R: https://www.teslarati.com/spacex-confirms-starship-flight-16-launch-date-double-catch-attempt/
- [TPR] R: https://www.tpr.org/text/news/2026-09-25/spacex-plans-to-launch-one-of-its-most-ambitious-flights-in-south-texas-on-monday-heres-what-to-expect
- [SQ15] R: https://spaceq.ca/starship-flight-15-ship-catch-booster-lost/
- [SAT] R: https://satnews.com/2026/11/03/nasa-graphic-outlines-artemis-iv-starship-refueling-architecture-as-launch-estimates-vary/
- [SHA] R2: https://shattered.io/starship-two-catches-reflight-hard-part-flight-16-dec-23/ (relays NASASpaceflight without a link)
- [WH] R: https://en.wikipedia.org/wiki/Starship_HLS; [WS] R: https://en.wikipedia.org/wiki/SpaceX_Starship
- [14] = the earlier report, `docs/research/world-2026-12/14-starship-tests-and-data.md`

## A. Handling on the ground

| Item | Fact | Mark |
|---|---|---|
| Build, Texas | Starfactory, with a Gigabay next to it (completion targeted for end 2026). Both stages are turned from vertical to horizontal ("breakover") in the Starbase Gigabay before sea transport. | R [U:building-starship, U:starship-to-florida] |
| Massey's, June 2025 | 18 Jun 2025, about 11 p.m. CT: the Flight 10 ship was lost while loading propellant for a six-engine static fire. First indication: failure of a nitrogen pressure vessel in the nose. | R [U:starship-static-fire-update] |
| Massey's, now | Rebuilt with a heavier gantry, bunker and blast wall; static fires again from 14 Apr 2026; expanding eastwards. SpaceX's own page of 24 Apr 2026 says only "New pad and new test site". | S (fan trackers); R for the quote (`…/page/starship`) |
| Florida Gigabay | 380 ft tall, 24 work cells, vehicles up to 81 m, cranes up to 400 US tons, beside HangarX. | R [U:building-starship] |
| Road, Texas | Horizontal, down Highway 4 to the Port of Brownsville. Closure times: not found. | R [U:starship-to-florida] |
| Barge | "You'll Thank Me Later": roll-on roll-off, no engines, towed by tugs, one stage per trip, supplies tank purge and pressure. Trip "expected to take less than a week". A second barge is being built. | R [U:starship-to-florida] |
| First transport | Booster 24, shipped without engines. Left Brownsville 7–8 Dec (another source says 4 Dec). Reached the Kennedy turn basin 12 Dec. Rolled off 13 Dec from about 7:45 a.m. EST, about 4 miles to Gigabay. | Departure S (contradictory); arrival R [SFN-a]; voyage 4–5 days CALC |
| Ship for Florida | Finishes static fires in Texas, ships in January 2027. | R [U:starship-to-florida] |
| Roll to LC-39A | Vertical on self-propelled transporters, more than six miles. Left Gigabay just after 12:35 a.m. EST, on the mount about 10:30 a.m., about ten hours. Date 17 Dec. | R [SFN-b]; date S |
| Lifting | Tower arms lift the booster onto the mount. Pad 2 arms are shorter, with electromechanical main actuators. Lift duration and wind limits: not found. | R [SFN-b, U:starship-v3] |
| Florida test order | Propellant loading test without engines (targeted 18 Dec), back to Gigabay, 33 engines installed, 33-engine static fire at the pad, back to Gigabay, full stack, wet dress rehearsal, launch. | R [U:starship-to-florida, SFN-b] |
| Propellant loaded | "more than 5,000 metric tonnes (11+ million pounds)" in the 11 May 2026 rehearsal. | R [SFN12a, quoting SpaceX] |
| Capacity by stage | Booster 3,650 t, ship 1,600 t; sum 5,250 t. The FAA analysed an envelope of 4,100 t and 2,650 t. | S and R [WS]; CALC; R [EIS] |
| Loading rate | More than 5,000 t in about 34 min: at least 147 t/min (2.5 t/s). | CALC |
| Tank farm | "increased storage capacity and significantly more pumps". No figure. | R [U:starship-v3] |
| Water deluge, LC-39A | About 400,000 gal (1.5 million L) per launch, 300,000 gal per static fire, 68,000 gal per landing at the tower; about 92 % vaporised. | R [EIS] |
| Static fire | FAA basis: up to 15 s, daytime only, one per stage per launch, no airspace closure. Booster 23 did a "full-duration" static fire on 12 Dec 2026. First V3 static fire 16 Mar 2026, 10 engines, cut short by ground equipment. | R [EIS, SFN-a]; S |
| After a catch, Flight 16 | Booster: connections released at T+09:13:04, made safe in nearly 8 h, left for Mega Bay 1 at 12 h 35 min after catch. Ship: about 8 h, in Mega Bay 2 after 11 h. | R2 [SHA] |
| Pad turnaround | Needed 12–24 days, not yet shown. Best achieved gap 38 days. On Flight 16 the same tower caught the booster and, about 22 h later, the ship. | R [OIG]; CALC [14]; R [M16] |

**Count-down of Flight 16, copied from [M16] ("All Times Approximate")**

| T minus | Event |
|---|---|
| 00:50:00 | SpaceX Flight Director conducts poll and verifies GO for propellant load |
| 00:36:05 | Ship LOX (liquid oxygen) load underway |
| 00:35:53 | Booster LOX load underway |
| 00:34:54 | Ship fuel (liquid methane) load underway |
| 00:33:55 | Booster fuel load underway |
| 00:21:40 | Raptor begins engine chill on booster and ship |
| 00:02:50 | Booster propellant load complete |
| 00:02:10 | Ship propellant load complete |
| 00:00:30 | SpaceX flight director verifies GO for launch |
| 00:00:17 | Flame diverter activation |
| 00:00:03 | Booster engine startup command |
| 00:00:00 | Excitement guaranteed |

- Loading therefore lasts about 33 min for the booster and about 34 min for the ship (CALC).
- The start order differs by flight. Flight 15: booster LOX 35:33, booster fuel 35:30, ship LOX 35:12, ship fuel 35:11. Flight 14: 36:33, 35:00, 34:13, 34:11. Flights 12–13 began at 37:30 with ship LOX and chilled engines at 21:30 (R [M12–M15]).
- The page states no hold options. Flight 12's first attempt went "in and out of multiple holds at T-minus 40 seconds" (R [SFN12b]). Flight 16 slipped one day for a ground propellant leak (S).

## B. The catch

| Item | Fact | Mark |
|---|---|---|
| Booster catch points | V3 has three grid fins, each 50 % larger, which "include a new catch point". | R [U:starship-v3] |
| Ship catch points | "two catch fittings just below the forward flaps"; the last engine shuts down once the ship "registers contact with the tower arms". | R [U:starship-catch] |
| Booster time line, Flight 16 plan | Boostback 02:25–03:02; landing burn 06:04–06:29 with catch. Burn 25 s. | R [M16]; CALC |
| Booster landing engines | 13, then 5, then 3 (Flight 14). On Flight 16 one of three centre engines did not light; the other two compensated. | R [M14, SFN-c] |
| Booster commit | "Thousands of distinct vehicle and pad criteria"; a manual command from the Flight Director before boostback ends, otherwise offshore. Thresholds not published. | R [M5]; [14] |
| Booster abort, Flight 15 | Boostback "ended early due to low fuel mass". Guidance "triggered an automated abort during coast and diverted itself" offshore, burned to a hover over the Gulf, then the flight termination system fired. | R [M15] |
| Ship commit | Go or no-go before the orbit burn; return only if status meets "internally developed, and FAA-approved, conditions". Early endings near Hawaii (early, late) and off Chile (mid). | R [U:starship-catch] |
| Ship return checks, Flight 16 plan | 01:27:36 Hawaii; 07:02:53 Chile; 20:38:32 Hawaii; deorbit burn 21:35:27–21:35:37 on one sea-level engine. | R [M16] |
| Ship approach | Entry over the Pacific, small turns over sparsely populated northern Mexico and south Texas, north of South Padre Island, out over the Gulf, final turn south. | R [U:starship-catch] |
| Ship terminal sequence, plan | Entry 22:10:01; transonic 22:29:07; subsonic 22:29:47; burn start 22:31:51; flip 22:31:52; three to two engines 22:32:01; two to one 22:32:08; catch 22:32:09. Burn 18 s. | R [M16]; CALC |
| Ship abort after deorbit | Deliberate tumble so that it breaks up before land, or a late diversion into the Gulf. | R [U:starship-catch] |
| Sonic boom | Overpressure "increases only a few pounds per square foot"; the strongest effect is beside the pad, an area "cleared well in advance of launch". FAA: under 1 psf may go unnoticed; 1 in 10,000 chance of breaking a large window near 2 psf; over 4 psf on parts of Merritt Island "relatively infrequent". | R [U:starship-sonic-boom, EIS] |
| Airspace | Launch and booster return closures last 40 min to 2 h; ship return 40 to 60 min, along about 3,700 nautical miles west of Starbase. No night ship returns to Starbase. On Flight 15 the launch airspace reopened within 11 minutes. | R [TEA, U:sharing-the-sky] |

Not published: landing accuracy, load at the catch points, arm travel and closing speed, height and speed at the flip, radius of the cleared area.

## C. Propellant in orbit

### C1. Boil-off

**Formula** (the same as equation 1 of [CPD]):

- ṁ = Q / h_fg, with ṁ in kg/s, Q in W, h_fg in J/kg
- loss in % per day = 100 · 86,400 · Q / (h_fg · M), with M in kg
- absorbed heat on a bare wall: Q = α·S·A_sun + α·a·S·F·A + ε·q_IR·F·A, minus what the wall radiates. Here α is solar absorptance, ε infrared emittance, a albedo, F the view factor to Earth, A area in m². The values of α and ε for Starship's steel and tiles are not published.

| Property at saturation | Oxygen | Methane | Mark |
|---|---|---|---|
| Temperature at 1.013 bar | 90.19 K | 111.67 K | R [NIST] |
| Heat of vaporisation at 1.013 bar | 213.1 kJ/kg | 510.8 kJ/kg | R |
| The same at 2.013 bar | 205.7 kJ/kg (97.31 K) | 493.1 kJ/kg (120.72 K) | R |
| Liquid density at 1.013 bar | 1,141.2 kg/m³ | 422.4 kg/m³ | R |
| Surface tension | 0.01315 N/m | 0.01292 N/m | R |
| Loss per 1 kW of heat leak | 405 kg/day | 169 kg/day | CALC |

| Heat source in low Earth orbit | Value to use | Mark |
|---|---|---|
| Sun | 1,367 W/m² median; 1,322 cold; 1,414 hot | R [TM] |
| Earth infrared, low inclination, 24 h average | 235 W/m² (cold case) to 260 W/m² (hot case) | R [TM] |
| Albedo, same cases | 0.16 to 0.20–0.22, plus a correction of 0.04 at beta angle 0° | R [TM] |
| Values used in the NASA depot study | Sun 429.2 BTU/h·ft² (1,354 W/m²); Earth infrared 70.2 (221 W/m²); albedo 0.35 | R [CPD]; conversion CALC |

| Published rate | Conditions | Mark |
|---|---|---|
| "well under 0.05% per day" | Depot in low Earth orbit, sun shields, ten layers of insulation, passive only; 55 t oxygen and 5 t hydrogen | R [CPD] |
| Under 0.1 % per day for oxygen | ULA passive depot concept | S |
| Zero boil-off | Oxygen and methane tanks with 35 insulation layers and a cryocooler; assumed cooler lifts 169 W at 90 K for 8 W of power per W | R [MEY] |
| Starship | Not published. The transfer test "will measure thermal properties and boiloff rates… to inform the eventual number of tanker launches". | R [IAC26] |

For scale: 0.05–0.1 % per day of 1,600 t is 0.8–1.6 t per day (CALC). No rate for the transit to the Moon was found.

### C2. Settling

| Item | Fact | Mark |
|---|---|---|
| Criterion | Bond number Bo = ρ·a·R²/σ. Below "about 10" the liquid creeps up the walls. | R [HOF] |
| For a 4.5 m radius tank | Bo = 10 at a = 5.7×10⁻⁶ m/s² for oxygen and 1.5×10⁻⁵ m/s² for methane (6×10⁻⁷ g and 1.5×10⁻⁶ g). | CALC |
| Flown values | Centaur: 10⁻³ g, reduced to 2×10⁻⁴ g, then 8×10⁻⁵ g for coasts of 20 min to 2 h; shown down to 10⁻⁵ g. Saturn: 2×10⁻⁵ g. | R [KUT] |
| Cost | A 100 t system uses 100 lb/h of settling propellant at 10⁻⁴ g and 10 lb/h at 10⁻⁵ g. | R [KUT] |
| Thrust for two docked ships of 3,000 t in all | About 2.9 kN at 10⁻⁴ g. | CALC |
| Flight 3 | Oxygen moved from header tank to main tank during coast; "settled using a controlled milli-g level acceleration". | R [IAC25, HAU] |
| Flight 3 quantity | Contract: 10 t. NASA on the day: "thousands of pounds". SpaceX: "approximately five metric tons". NASA paper: "multiple metric tons". | R [TP, N3, U:moon-and-beyond, HAU] — contradiction |
| Thrusters | NASA says only that it studies "thrusters that control Starship's orientation". Type and thrust not stated. | R [N3] |

### C3. Transfer between ships

| Item | Fact | Mark |
|---|---|---|
| Sequence | A first ship stays in orbit and measures storage and boil-off; a second launches, meets it and transfers. NASA now describes one long-duration test that "will conclude with" the transfer. | R [U:moon-and-beyond, IAC26] |
| Docking | V3 ships carry four docking drogues on the leeward side and propellant feed connections; tankers add probes. The loading connection is reused. DragonEye sensors; radio-frequency level gauges. | R [U:starship-v3, U:moon-and-beyond] |
| Active ship | Not stated in words. The second ship does the rendezvous and tankers carry the probes, so the tanker is the active side (my inference). | — |
| Method | NASA's guideline covers settled and unsettled transfer and gives no numbers. Pressure difference: Wikipedia only. | R [ISCPT]; [14] |
| Flow rate, duration, chill-down loss, demonstration quantity | Not found. | — |
| Ship capacity (V3) | 1,600 t. Split by propellant not published. | S and R [WS] |
| Lander tanks | "1200 ton tanks of lunar Starship" (Musk, 2021). | R [WH] |
| Depot | "optimized for propellant storage and mitigation of cryogenic propellant boiloff". Capacity not published. | R [IAC25] |
| Per tanker | Not published. Design payload 100 t reusable; Musk assumed about 150 t in 2021. | S [14]; R [WH] |

| Flights to fill | Who | Mark |
|---|---|---|
| 4 to 8; "closer to six or eight" | Musk, 2021 and 2026 | R [WH, SAT] |
| "10-ish" | SpaceX vice-president, Jan 2024 | R [WH] |
| "more than 10" | NASA OIG, Mar 2026 | R [OIG] |
| 14 | SpaceX bid, conservative | R [WH] |
| 16 launches overall | GAO, 2021 | R [SAT] |
| "high teens" | NASA official, Nov 2023 | R [WH] |
| up to 22 | Aerospace Safety Advisory Panel member, Oct 2026 | R [SAT] |

- Formula: N = ceiling[(M_lander + boil-off + chill-down + residuals) / m_tanker]. Example: 1,600 t at 100 t per tanker gives 16 before losses (CALC).
- Interval: SpaceX targets one tanker every 6 days. Aggregation begins "more than 200 days" before crew launch. The fuelled lander can wait up to 100 days in lunar orbit (R [OIG]).
- Campaign length at 6 days: 10 tankers 54 days, 16 tankers 90 days, 22 tankers 126 days (CALC).
- Boil-off during a campaign of T days at rate r: roughly r·T/2 of the final load if filling is even. At 0.1 % per day over 90 days that is about 4.5 % (CALC, illustrative; r is unknown for Starship).

### C4. NASA milestones, in order, as of December 2026

| Milestone | Must show | Date | Mark |
|---|---|---|---|
| Tank-to-tank transfer | Oxygen between tanks in one ship | Done 14 Mar 2024 | R |
| Long-duration flight | Propulsion and thermal behaviour, storage, boil-off | Targeted 2026; not flown | R [U:moon-and-beyond] |
| Ship-to-ship transfer | Large-scale transfer between two Starships | Mar 2025, then Mar 2026 [OIG]; "near-term" [IAC26]; 2027 [SFN-c]; "later in 2027" [SHA] | R, R, R, R2 |
| Critical design review | Design mature enough for final build | Forecast Aug 2026 [OIG]. Whether held: not found | R |
| Artemis III | Orion docks in low Earth orbit with a standard V3 Starship carrying a docking assembly on the nose. Orion is chaser, Starship is target and must control the joined stack. No life support; crew do not enter. One launch, from Kennedy, no orbital refuelling. | 2027 | R [IAC26, NA3] |
| Uncrewed lunar landing | Land within 100 m of target; send telemetry for at least two hours; relight a main engine. OIG: lift off and relight; life support, airlocks and elevator not required. | OIG expected end 2026; "late 2027" per Wikipedia | R [IAC26, OIG]; R [WH] |
| Design certification review; lunar orbit checkout review | The second is held in lunar orbit; crew do not launch before it | No dates | R [IAC25] |
| Artemis IV; Artemis V | Crewed landings; provider for each not yet assigned; missions "currently being rebaselined" | Early 2028; late 2028 | R [IAC26] |

## D. The lunar lander version

| Item | Fact | Mark |
|---|---|---|
| Height | "about 171 feet" (52 m) | R [OIG, NA3] |
| Engines | Six Raptor 3: three vacuum, three sea-level. Separate landing engines high on the hull: Wikipedia only, from a 2020 talk. | R [IAC26]; R [WH] |
| Cabin | Pressurised habitable volume "more than 600 m³"; two airlocks of about 13 m³ each. | R [U:moon-and-beyond, IAC26] |
| Elevator | "A simple pulley system will lower two crew members… in an elevator basket". It sits about 115 ft above the ground and is a top programme risk. | R [IAC26, OIG] |
| Legs | Full-scale drop test "at flight energies onto simulated lunar regolith" completed. Number and geometry not published. | R [U:moon-and-beyond] |
| Cargo | NASA cargo version 15 t; SpaceX states up to 100 t. | R [IAC26, U:moon-and-beyond] |
| Surface stay | About 6.5 days, one period of the halo orbit. | R [IAC25] |
| Dry mass | Not published; no official estimate found. | — |

**Velocity budget** (NASA, "approximate", "exclusive of attitude control, contingency, or other decrements") R [NRHO]:

| Leg | Δv | Time |
|---|---|---|
| Low Earth orbit to trans-lunar | 3,200 m/s | — |
| Trans-lunar to near-rectilinear halo orbit | 450 m/s | 5 days |
| Halo orbit to low lunar orbit | about 750 m/s | 0.5 day |
| Descent | about 2,050 m/s | — |
| Ascent back to the halo orbit | about 2,610 m/s | — |
| Sum | about 9,060 m/s | CALC |

With a specific impulse of 375 s (memory, not published for Raptor 3) the mass ratio is e^(9,060 / (9.80665 × 375)) ≈ 11.7. With 1,600 t of propellant, burnout mass could be about 149 t (CALC, illustrative).

## E. Florida and the next steps

| Item | Fact | Mark |
|---|---|---|
| Environmental review | Signed 29–30 Jan 2026: up to 44 launches and 88 landings a year at LC-39A. SLC-37 (up to 76 a year) still under review. | R [ROD, SFN-a] |
| Licence | The review "does not guarantee" one. Whether a licence for LC-39A has been issued: not found. | S; — |
| Launch azimuth | 40° to 115°. Polar launches excluded. | R [EIS] |
| Booster return | To the tower, nominally arriving from due east, or to a platform in the Atlantic, or expended. | R [EIS] |
| Ship return | From the south-west or north-west, eastwards to LC-39A. "Final airspace restrictions have not yet been derived for Starship RTLS." | R [EIS] |
| Aviation | Average delay about 40 min, up to 2 h for launches and up to 1 h for ship re-entries; may affect the Bahamas. | R [BRO] |
| Closures at Kennedy | Up to 396 h a year for tests and 462 h for launches and re-entries. | R [ROD] |
| First Florida flight | Payload Starlink V3. "Late January" if all goes well (Kennedy director); Musk: January; first stacking in the first quarter of 2027 (relayed). Trajectory and recovery plan: not stated. | R [SFN-a, SFN-b]; R2 [SHA] |
| Reflight | Musk: both Flight 16 stages "will be reflown". Shotwell: fly a second stage again "by early next year". | R [SFN-c] |
| Rate in 2027 | Musk: weekly at some point in the first half. | R [SFN-c] |

## F. Predict, fly, compare

The mission pages now hold only post-flight text. Objectives below come from each page's planned time line and from pre-flight posts and previews. For Flight 13 no pre-flight text could be opened.

| Flight | Objective stated before | Outcome | Result |
|---|---|---|---|
| 12 | Show each new element in flight [SFN12a] | Flew; one booster engine and one ship vacuum engine lost | Partly |
| 12 | Booster boostback 02:30–03:30, landing burn 06:34, Gulf, no catch | Partial boostback, hard splashdown | Missed |
| 12 | Deploy 20 simulators and 2 imaging satellites | All deployed; ship imaged | Met |
| 12 | Engine relight at 38:37 | Not done [14] | Missed |
| 12 | Entry with one tile removed, flap stress test, banking turn | Data gathered | Met |
| 12 | Flip and landing burn, three to two to one engines | Splashdown on two engines | Partly |
| 13 | 33-engine ascent, hot staging | Done | Met |
| 13 | Boostback 02:25–03:03 | All 33 lit, burn ended early | Partly |
| 13 | Landing burn 06:27, splashdown | "a subset" lit, hard splashdown | Missed |
| 13 | Deploy 20 Starlink V3 | Done | Met |
| 13 | Relight at 38:58 | Done | Met |
| 13 | Entry, banking, soft splashdown | Intact in the Indian Ocean | Met |
| 14 | Boostback to oxygen depletion; landing burn; Gulf | 31 of 33, then 11 of 13 engines; splashed down | Partly |
| 14 | Safe suborbital path, then orbit burn at 25:17 | Vacuum engine shut down early, compensated; orbit reached | Met |
| 14 | Deploy 26 satellites | Done | Met |
| 14 | Six orbits in about 10 h [TPR]; deorbit at 08:52:37 | Cut short "out of an abundance of caution" | Missed |
| 14 | First deorbit burn; splashdown off Chile [TPR] | Burn done; landed in the northern Pacific zone | Partly |
| 15 | Booster catch at 06:35 | 32 of 33 relit; early cut-off; diverted | Missed |
| 15 | Orbit, 26 satellites, three imaging the heat shield | Done | Met |
| 15 | About 21 h coast with three return checks | Done | Met |
| 15 | Deorbit, entry over land, catch | Caught at 22.5 h | Met |
| 16 | Booster catch at 06:29 (cut-off 1 s earlier, more reserve [TES]) | Caught; one centre engine did not light | Met |
| 16 | 24 satellites | Done | Met |
| 16 | Ship catch at 22:32:09 | Caught | Met |

**What is said to be compared with prediction**

- Structural loads: "higher than predicted forces on the booster structure, specifically on the booster's fuel transfer tube"; "pre-flight analysis did not show a predicted failure" (R [U:flight-9-report]).
- Entry heating: "much larger than anticipated heating on both protected and unprotected areas" (R, `flight-3-report`).
- Engine thrust: "lower than expected landing burn thrust" (R, same).
- Engine performance and propellant: "Slight underperformance of engines… is the reason" (Musk); "low fuel mass alarm" (R [SQ15]).
- Heat shield and flaps: entries gave "a significant factor of safety"; rear flaps were stressed deliberately (R [U:starship-catch, M12]).
- Fluid models: NASA and SpaceX compare "simulation results and measured flight test data" for the Flight 3 transfer (R [HAU]).
- Aerodynamics: NASA "Flight Reconstruction of the Starship Landing Maneuver using OVERFLOW", Nov 2026 (R, record only: https://ntrs.nasa.gov/citations/20260009706).
- Shared with NASA: "access to flight data from missions not funded under the HLS contract" (R [U:moon-and-beyond]).

No numbers are published for tile temperatures, flap loads, propellant residuals or catch loads.

## G. Not found — leave empty

1. Catch: accuracy, catch-point loads, arm travel and speed, numeric commit thresholds, height and speed of the ship's flip, cleared-area radius.
2. Ground: wind limits and durations for lifting and stacking, tank farm capacity, deluge quantity at Starbase Pad 2, Texas road-closure times, static fire durations in 2026, Massey's status from a primary source.
3. Vehicle: V3 capacity by propellant, mixture ratio, dry masses, Raptor 3 specific impulse.
4. Transfer: flow rate, duration, pressure difference, chill-down loss, demonstration quantity, settling thrust for two ships, thruster type, depot capacity, propellant per tanker.
5. Boil-off: any rate for Starship, the depot or the lunar transit; surface optical properties.
6. Lander: dry mass, propellant load (beyond the 2021 remark), landing engines, leg design, SpaceX's own velocity budget.
7. Schedule: whether the critical design review was held; firm dates for the long-duration flight, the transfer and the uncrewed landing; GAO-26-108556 text.
8. Florida: a licence for LC-39A, the first flight's trajectory and recovery plan, final airspace rules for ship return.
9. Pre-flight mission-page texts for Flights 12–16 (archived, not reachable).

