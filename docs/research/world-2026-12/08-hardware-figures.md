<!-- Research report gathered 24 December 2026, unedited. Not evidence: every figure is read again at its source before it enters register/. -->

# Real-hardware catalogue, frozen at 24 December 2026

Markers: **R** = read on the page, **S** = search summary only, **M** = memory, unverified. "n/f" = not found. A marker at the end of a cell covers every number in that cell unless one is marked separately. Most R figures come from Wikipedia pages; primary NASA/ESA documents are named where used.

Housekeeping: the page-fetch tool automatically saved three NASA PDFs into its own cache at `(session folder)`. I created nothing else and touched nothing in the project.

## 2026 changes that alter statuses

- **Artemis:** Artemis II flew 1–11 April 2026 and is described as a success (R). Artemis III is now a low-Earth-orbit docking and suit test in 2027; the first landing is Artemis IV, early 2028 (R). The larger Moon rocket versions (SLS Block 1B and 2) were cancelled in February 2026 (R).
- **Gateway:** paused "in its current form" on 24 March 2026; its power and propulsion module is being reused for the nuclear-electric spacecraft SR-1 Freedom (R).
- **Lunar Terrain Vehicle:** on 26 May 2026 NASA awarded Astrolab $219M (CLV-1) and Lunar Outpost $220M (Pegasus); Intuitive Machines was not selected (R, nasa.gov).
- **Slipped to 2027:** Blue Moon Mark 1 (S), Griffin-1 (R), IM-3 (R), Blue Ghost Mission 2 (R), Haven-1 (R), the Mengzhou orbital flight (R), Neutron (R), and Chang'e-7, whose launch was scrubbed on 23–24 August 2026 (R/S).
- **Mars relays:** MAVEN was declared lost on 3 June 2026 and Odyssey ended on 7 December 2026 (R). Only MRO and TGO remain among the relays listed in table 9; Tianwen-1 orbiter status n/f.
- **Starship:** Raptor 3 first flew on Flight 12 (22 May 2026); Flight 14 (28 September 2026) was the first to reach orbit but ended early (R).

## 1. Spacesuits for work outside

| Suit (year) | Mass | Pressure | Life support hours | O2 / water carried | CO2 removal | Cooling | Design rates | Cycle life | Status |
|---|---|---|---|---|---|---|---|---|---|
| Apollo A7LB (1971) | 96.2 kg total; suit 35.4 kg; backpack 38 kg (R). NASA paper gives 170 lbf total (R) | 25.5 kPa (R) | 7 h + 30 min backup (R) | O2 at 9.9 MPa, mass n/f; water 5.2 kg; battery 390 Wh (R) | Lithium hydroxide, 1.42 kg (R) | Water garment + sublimator (R) | Apollo/Shuttle average just under 293 W (R) | n/f | RETIRED |
| Shuttle/ISS EMU (1983) | 144.7 kg ISS configuration (R) | 29.6 kPa (R) | 8 h + 30 min (R) | Primary O2 ~6.2 MPa, backup 41 MPa (S); masses n/f | Lithium hydroxide (Shuttle) or regenerable metal oxide (ISS) (S) | Water garment + sublimator (S) | ISS profile 850 BTU/h average, 2,000 peak (R) | 18 built, 11 usable in 2017 (R) | OPERATING |
| Orlan-MKS (2017) | 110 kg (R) | 40 kPa (R) | 7 h (R) | n/f | Lithium hydroxide cartridge (M) | Water loop, automatic temperature control (S) | n/f | 6 years; 15–20 outings (R) | OPERATING |
| Feitian, 2nd generation (2021) | 120 kg (R) | 40 kPa (M) | 8 h (R) | n/f | n/f | n/f | n/f | At least 15 uses (R) | OPERATING |
| Wangyu lunar suit | Not published; "lightweight" (S) | n/f | At least 8 h (R, 2023 statement) | n/f | n/f | n/f | n/f | n/f | IN DEVELOPMENT |
| NASA xEMU | 170.6 kg total: garment 75.7 kg, backpack 94.8 kg dry, + 7.4 kg consumables, + 3.4 kg control unit (R) | Settable 2.8–56.5 kPa; 29.6 kPa nominal (R) | 8 h (S); 30 min purge abort, 60 min backup cooling (R) | O2 0.77 kg primary + 0.77 kg backup at 20.7 MPa (R); water n/f | Amine swing bed regenerated to vacuum (R) | Membrane evaporator, 810 W max, 10 °C water (R) | 352 W average; 879 W for 10 min (R) | n/f | TESTED, never flown |
| Axiom AxEMU | Not published (S) | Not published (S) | At least 8 h; at least 2 h in permanent shadow (S) | n/f | n/f | Water garment unveiled 2026 (R) | n/f | n/f | IN DEVELOPMENT; ISS demo 2027, surface use Artemis IV 2028 (R) |
| SpaceX EVA suit (2024) | Not published (R) | 35 kPa, pure O2 (R) | Umbilical-fed; 26 min 40 s hatch open (R) | None carried (R) | Via umbilical (R) | Umbilical gas flow (S) | n/f | n/f | FLOWN, 12 Sep 2024 |
| Mars suit study (MxEMU) | Recommended starting maximum 104 kg (230 lbm); xEMU would weigh 141 lbf on Mars (R) | n/f | 2/4/6/8 h options studied (S) | n/f | Open, semi-open and closed loops compared (S) | n/f | 1,200 BTU/h used as starting point (R) | n/f | IN DEVELOPMENT (study) |

Sources: ntrs.nasa.gov/citations/20260003038 (NASA paper ICES-2026-127, read in full); ntrs.nasa.gov/citations/20170009505 (xEMU backpack description, pp. 13–16); en.wikipedia.org/wiki/Apollo/Skylab_spacesuit, /Primary_life_support_system, /Extravehicular_Mobility_Unit, /Orlan_space_suit, /Feitian_space_suit, /Axiom_Extravehicular_Mobility_Unit, /Polaris_Dawn, /Lanyue; orbitalradar.com/spacesuits/comparison.

## 2. Rovers

| Rover | Mass | Payload | Wheels | Top speed | Distance | Power | Slope | Temperature | Lifetime / status |
|---|---|---|---|---|---|---|---|---|---|
| Apollo Lunar Roving Vehicle | 210 kg (R) | 440 kg incl. crew (R) | 4 × 81 cm (R) | 13 km/h design; 18 km/h record (R) | 27.8 / 26.6 / 35.9 km on Apollo 15/16/17 (R) | Two 36 V 121 Ah batteries; four 190 W motors (R) | n/f | n/f | FLOWN, RETIRED |
| Lunokhod 1 / 2 | 840 kg (R) | n/f | 8; diameter n/f | 1–2 km/h (R) | 10.5 km / 42 km (R) | Solar + batteries; polonium heater (R); watts n/f | n/f | n/f | 322 days / ~4 months (R); RETIRED |
| Yutu-2 | 140 kg (R) | 4 instruments (R) | 6 | n/f | 1.613 km at Sep 2024 (R) | Solar + radioisotope heaters (R) | n/f | n/f | Design 3 months; listed active (R); OPERATING |
| Pragyan | 26 kg (R) | n/f | 6 | n/f | 101.4 m (R) | 50 W solar (R) | n/f | n/f | 12 days (R); RETIRED |
| VIPER | 430 kg (R) | 1 m drill (R) | n/f | 0.72 km/h (R) | 20 km planned (R) | Solar + battery; watts n/f | n/f | n/f | 100 days; PLANNED on Blue Moon Mark 1, 2027 (R) |
| LTV candidates (2024) | n/f | Moon RACER 400 kg (S) | n/f | FLEX ~17.7 km/h (S) | n/f | n/f | n/f | n/f | Bids $1.692B (Intuitive Machines), $1.727B (Lunar Outpost), $1.928B (Astrolab) (R) |
| LTV winners (26 May 2026) | CLV-1 ~907 kg (R) | n/f | n/f | CLV-1 >9.7 km/h; Pegasus >14.5 km/h (R) | n/f | n/f | n/f | n/f | Pegasus usable up to a year; on the Moon by 2028 (R); IN DEVELOPMENT |
| Japan pressurised rover | n/f | n/f | n/f | n/f | >10,000 km lifetime (S) | Fuel cells (R) | n/f | n/f | 30–45 day trips; delivery no earlier than 2032 (R); IN DEVELOPMENT |
| Tansuo (China) | ~200 kg (R) | 2 astronauts (R) | n/f | n/f | ~10 km traverse (R) | n/f | n/f | n/f | IN DEVELOPMENT |
| Sojourner | 11.5 kg (R) | — | 6 × 13 cm (R) | 0.036 km/h (R) | ~100 m (R) | 13–15 W solar; 150 Wh battery (R) | n/f | −40 to +40 °C inside (R) | 83 sols (R); RETIRED |
| Spirit / Opportunity | 185 kg (R) | n/f | 6 × 25 cm (R) | 0.18 km/h; 0.036 average (R) | Opportunity 42.2 km by Mar 2015 (R); final totals n/f | 140 W solar, 300–900 Wh/sol; 8 × 1 W heaters (R) | 45° static; 30° software limit (R) | −40 to +40 °C (R) | Design 90 sols; ended 2010 / 2018 (R); RETIRED |
| Curiosity | 899 kg (R) | 80 kg (R) | 6 × 50 cm (R) | 90 m/h (R) | 36.86 km at 23 Dec 2026; infobox says 38.16 km (R, conflicting) | 110 W radioisotope, 2.5 kWh/day (R) | 50° static; 30° limit; 12.5° dunes (R) | n/f | Sol 5,112 (R); OPERATING |
| Perseverance | 1,025 kg (R) | n/f | 6 (M) × 52.5 cm (R) | n/f | 45.25 km at 30 Oct 2026 (R) | ~110 W radioisotope (R) | n/f | n/f | Sol 2,077 (R); OPERATING |
| Zhurong | 240 kg (R) | n/f | 6 | n/f | 1.921 km (R) | Solar; no radioisotope heater (R) | n/f | n/f | Design 90 sols; silent since May 2022 (R); RETIRED |
| Rosalind Franklin | 310 kg (R) | 26 kg; 2 m drill (R) | 6 × 25 cm (R) | 70 m/sol (R) | 4 km planned (R) | 1,200 Wh/day solar; 1,142 Wh battery (R) | n/f | n/f | At least 7 months; launch Oct 2028, landing Nov 2030 (R); IN DEVELOPMENT |
| MAPP (Lunar Outpost) | 5–10 kg (S) | 15 kg (S) | n/f | 0.36 km/h (S) | — | n/f | n/f | n/f | FLOWN on IM-2 (M) |
| Rashid | n/f | n/f | n/f | n/f | — | n/f | n/f | n/f | Rashid 1 lost Apr 2023; Rashid 2 planned 2027 (R) |
| Tenacious (ispace) | 5 kg (R) | n/f | n/f | n/f | — | n/f | n/f | n/f | Lost in crash 5 Jun 2025 (R) |
| FLIP (Astrolab) | 500 kg (R) | 30 kg (R) | n/f | n/f | — | n/f | n/f | n/f | PLANNED on Griffin-1, Jan 2027 (R) |

Sources: Wikipedia pages for each rover; nasa.gov/news-release/nasa-provides-update-on-moon-base-rovers-landers-missions (release 26-046).

## 3. Landers

| Lander | Mass | Payload | Propellants | Engine thrust | Accuracy | Surface life / status |
|---|---|---|---|---|---|---|
| Apollo Lunar Module | 15,200 kg; 16,400 kg extended; dry 4,280 / 4,920 kg (R) | 2 crew | Aerozine 50 / nitrogen tetroxide (R) | Descent 45.0 kN, 10–60% throttle; ascent 16 kN; both 311 s (R) | n/f | 75 h (R); RETIRED |
| Chang'e-3 | 3,780 kg launch; 1,200 kg landed (R) | 140 kg rover (R) | n/f | n/f | n/f | Lander still listed active after 13 years (R) |
| Chang'e-4 | 3,780 kg; ~1,200 kg landed incl. rover (R) | Yutu-2 | n/f | n/f | n/f | Landed 3 Jan 2019; in progress (R) |
| Chang'e-5 | 8,200 kg; lander 3,200 kg; ascender ~700 kg (R) | 1,731 g returned (R) | n/f | n/f | n/f | ~2 days (R); FLOWN |
| Chang'e-6 | 8,350 kg (R) | 1,935.3 g returned (R) | n/f | n/f | n/f | ~2 days, June 2024 (R); FLOWN |
| Chang'e-7 | 8,200 kg (R) | 21 payloads, 6 foreign; rover + hopper (R) | n/f | n/f | n/f | Scrubbed Aug 2026; listed 2027 (R); PLANNED |
| Chandrayaan-3 | 1,726 kg (R) | 26 kg rover (R) | n/f | 4 × 800 N throttled (R) | 16 km² target area (R) | 12 days (R); FLOWN |
| SLIM | 590 kg; 120 kg dry (R) | 2 small probes (M) | n/f | n/f | Within 100 m (R) | Survived 3 lunar nights (R); FLOWN |
| Nova-C | 1,908 kg; 675 kg dry (R) | 100–130 kg (R) | Oxygen 845 kg / methane 422 kg (R) | 3,100 N (R) | 1.5 km off on IM-1 (R) | 14 days design; IM-1 and IM-2 both tipped; IM-3 early 2027 (R) |
| Blue Ghost | n/f | 150 kg (R) | Nitrogen tetroxide blend / hydrazine (R) | >1,000 N main (R) | n/f | Mission 1 landed 2 Mar 2025, success; Mission 2 slipped to 2027 (R) |
| Griffin | 1,265 kg (R) | >445 kg (R) | n/f | n/f | n/f | No earlier than Jan 2027 (R); PLANNED |
| Blue Moon Mark 1 | 21,350 kg fuelled (R) | 3,000 kg (R) | Hydrogen / oxygen (R) | 1 × 44 kN, down to 8.9 kN (R) | 100 m target (R) | "First part of 2027" (S); PLANNED |
| Blue Moon Mark 2 | >45,000 kg; 16,000 kg dry (R) | 20 t reusable; 30 t one-way; crew 4 (R) | Hydrogen / oxygen (R) | 3 × 44 kN (R) | n/f | 30 days (R); IN DEVELOPMENT |
| Starship lander | 52 m × 9 m; dry mass n/f (R) | 100 t (R) | Methane / oxygen | 6 Raptors + mid-body landing thrusters (R) | n/f | 4–14 tanker flights needed; fuel-transfer demo early 2027; uncrewed landing late 2027 (R); IN DEVELOPMENT |
| Lanyue | ~26,000 kg with propulsion stage (R) | 2 crew + ~200 kg rover (R) | MMH / nitrogen tetroxide, ~6,000 kg (R) | 4 engines, ~7.5 kN each (inferred, R) | n/f | 3 days planned; tests 7 Aug 2025 (R); IN DEVELOPMENT |
| Argonaut (ESA) | 9,900 kg (R) | 1,500 kg (R) | MMH / nitrogen tetroxide blend (R) | 3 × 6 kN, 50% throttle (R) | n/f | First flight 2030; €862M contract (R); IN DEVELOPMENT |
| Viking | ~600 kg landed (R) | 91 kg science (R) | Hydrazine, 85 kg (R) | 3 × 276–2,667 N (R) | n/f | 6 yr 3 mo / 3 yr 7 mo; 2 × 30 W generators (R) |
| Phoenix | 350 kg landed (R) | n/f | Hydrazine | 12 × 302 N (R) | 100 × 20 km ellipse (R) | 157 sols; 450 W (R) |
| InSight | 358 kg landed (R) | 50 kg (R) | 67 kg incl. pressurant (R) | n/f | 130 × 27 km (R) | 1,440 sols; 600 W (R) |
| Curiosity / Perseverance descent system | 2,401 kg entry system; 899 / 1,025 kg rover (R) | — | Hydrazine, 390 kg (R) | 8 × 400–3,100 N (R) | 20 × 7 km (2012); 7.7 × 6.6 km, within 5 m of target (2021) (R) | Entry 5.8 km/s; 4.5 m heat shield (R) |
| Tianwen-1 lander | 5,000 kg total; orbiter 3,715 kg (R) | 240 kg rover (R) | n/f | 7,500 N (R) | 55 × 22 km; landed 3.1 km from centre (R) | FLOWN |

Sources: Wikipedia pages per vehicle; NASA release 26-046; aerospaceamerica.aiaa.org (Mark 1 slip).

## 4. Crew ships

| Ship | Crew | Mass | Habitable volume | Independent flight | Velocity change | Entry | Abort system | Status |
|---|---|---|---|---|---|---|---|---|
| Orion | 4 (R) | 26,520 kg capsule + service module; capsule 10,400 kg (R) | 8.9 m³ (R) | 21 days (R) | 1,050 m/s (R) | Avcoat shield, 5.03 m; entry speed n/f (R) | Tower, 2,200 kN (R) | FLOWN with crew April 2026 |
| Crew Dragon | 4; 7 emergency (R) | 12,500 kg; 7,700 kg dry (R) | 9.3 m³ pressurised (R) | 10 days; 210 docked (R) | n/f; 2,562 kg propellant (R) | PICA-3 (R) | 8 × 71 kN (R) | OPERATING |
| Starliner | 4 NASA; up to 7 (R) | n/f | 11 m³ (R) | 60 h; 7 months docked (R) | n/f | Boeing ablator; airbags (R) | 4 × 180 kN (R) | Next flight uncrewed cargo, 19 Jan 2027; crewed 2028 (R) |
| Soyuz MS | 3 (R) | 7,290 kg (R) | 10 m³ (R) | ~30 person-days; 240 docked (R) | n/f | n/f | Tower (R) | OPERATING |
| Shenzhou | 3 (R) | ~8,000 kg (R) | 14 m³ (R) | 7 days; ~270 docked (R) | n/f; 4 × 2.5 kN, 290 s (R) | n/f | Tower, 730 kN motors (R) | OPERATING |
| Mengzhou | 6–7 orbit; 3 + 500 kg cargo (R) | 14,000 kg orbit; 21,600 kg lunar (R) | 13 m³ (R) | 21 days (R) | n/f | >9 km/s shown in 2020 test (R) | Tested Jun 2025 and 11 Feb 2026 (R) | TESTED; orbital flight ~2027 (R) |
| Gaganyaan | 3 (R) | 8,200 kg (R) | 8 m³ (R) | 7 days (R) | n/f; 5 × 440 N (R) | n/f | 5 solid motors (R) | IN DEVELOPMENT; first uncrewed flight not reported flown (R) |

Sources: Wikipedia pages per ship.

## 5. Habitats and stations

| Item | Pressurised / habitable volume | Crew | Power | Mass | Status |
|---|---|---|---|---|---|
| ISS (16 pressurised modules) | 1,000 m³ pressurised (R) | 7 (R) | 160 → ~215 kW; last roll-out array added Nov 2026 (S) | 419,725 kg (R) | OPERATING to end of 2030 (R) |
| Tiangong | 340 / 122 m³ (R) | 3; 6 at handover (R) | n/f | ~100 t; modules 22.5 / 23.2 / ~23 t (R) | OPERATING; six modules from 2027 (R) |
| Gateway (whole) | ≥125 m³ (R) | 4 (R) | <50 kW electric propulsion (R) | 63 t (R) | PAUSED 24 Mar 2026 (R) |
| HALO | ~35.5 m³ (S) | 4, 30 days+ (R) | From power module | n/f | Built; corrosion found; fate open (R) |
| Lunar I-Hab | 10 m³ habitable (R, esa.int) | 4, up to 90 days (R) | — | 10 t (R) | Design review, then possible reuse (R) |
| NASA Surface Habitat (reference) | 190 m³ (S) | 2 nominal, up to 4; 7–60 days (S) | Self-powered when crewed (S) | 12 t goal (S) | PLANNED (concept) |
| Italian Multi-Purpose Habitat | n/f | n/f | n/f | n/f | Design contract 25 Jul 2025; launch 2033; 10-year life (S) |
| Sierra Space LIFE (inflatable) | ~300 m³ (S) | n/f | n/f | n/f | Full-scale burst at 77 psi vs 60.8 psi needed (S); TESTED |
| Haven-1 | 45 m³ (R) | 4, 10–30 days (R) | Up to 1,000 W for users (R) | 14,000 kg (R) | No earlier than Q1 2027 (R) |

Sources: Wikipedia ISS, Tiangong, Lunar Gateway, Haven-1; esa.int Gateway_Lunar_I-Hab page; NASA technical-report search results.

## 6. Power units

| Unit | Electrical power | Mass | Lifetime | Status |
|---|---|---|---|---|
| MMRTG | 125 W at start, ~100 W at 14 years; 2 kW heat (R) | 45 kg, 4.8 kg plutonium dioxide (R) | 14–17 years (R) | OPERATING |
| Next-Generation RTG, Mod 1 | 245 W (S) | ~56 kg (S) | n/f | Design review passed; available ~2029 (S) |
| Older GPHS-RTG | ~292 W (S) | 58 kg (S) | — | RETIRED |
| Kilopower / KRUSTY | 1–10 kW design; test ran ~5.5 kW fission heat for 28 h at 850 °C, 20 Mar 2018 (R) | 134 kg prototype; 1,500 kg for 10 kW (R) | 12–15 years (R) | TESTED |
| Fission Surface Power (2022 target) | 40 kW (S) | ≤6,000 kg (S) | ≥10 years (S) | Three $5M design contracts (S) |
| Lunar reactor policy 2025–26 | Launch-ready by 2030; later >100 kW plus 1 kW and 20 kW classes; LR-1 tender issued (S) | n/f | n/f | PLANNED |
| SR-1 Freedom | ~20 kW reactor (S, one trade source); 3 × 12 kW thrusters (S) | n/f | n/f | Launch Dec 2028 (S); IN DEVELOPMENT |
| ISS arrays | ~215 kW total; each roll-out array >20 kW (S) | n/f | — | OPERATING |
| Vertical lunar arrays | ~10 kW class; mast 10–20 m (S) | n/f | 10-year target (S) | TESTED in vacuum chamber 2024 (S) |
| Lithium-ion cells | ~200 Wh/kg tested; NASA goal 265 Wh/kg (S) | — | — | — |
| Fuel cells | Shuttle units: 2,600 h life (S); Apollo ~2 kW system (S) | n/f | — | RETIRED |

Sources: Wikipedia MMRTG, Kilopower; NASA and trade-press search results.

## 7. Life support

| Item | Figure |
|---|---|
| Oxygen per person per day | 0.895 kg (82 kg astronaut; R, NASA baseline document Rev 2, Feb 2022) |
| Carbon dioxide per person per day | 1.085 kg (R) |
| Water per person per day | Drinking 2.00 kg + food rehydration 0.50 kg = 2.50 kg; total potable content 3.217 kg (R) |
| Food per person per day | 0.800 kg dry solids; 1.83 kg as supplied, 2.39 kg with packaging on ISS; 12.778 MJ (R) |
| Outputs per person per day | Urine water 1.42 kg; breath and sweat water 2.946 kg; heat 12.426 MJ (R) |
| ISS water recovery | 98% since June 2023, up from 93–94% (R) |
| ISS oxygen loop | European unit turns 50% of captured CO2 into water and methane, enough for 3 crew (R); overall recovery % n/f |
| Sabatier (US unit) | Installed 2010, removed 2017 (R) |
| Lithium hydroxide | Apollo backpack cartridge 1.4 kg (R); cabin canister capacity n/f |
| Amine swing bed | Orion's dual-bed system flew on Artemis I (S); xEMU bed swaps in <3 s at a 3 mmHg CO2 trigger (R) |
| MOXIE | 122 g oxygen in 16 runs; best 12 g/h at ≥98% purity; last run 7 Aug 2023, 9.8 g (R, nasa.gov); mass and power n/f |
| Chinese CO2 splitting | Plasma prototype for Mars-like CO2, >50% conversion, paper Nov 2026 (S); no suit-mounted version found |

Sources: ntrs.nasa.gov/citations/20210024855 (tables 3-31 and 4-20); en.wikipedia.org/wiki/ISS_ECLSS; NASA MOXIE completion article.

## 8. Helicopters and aircraft

| Vehicle | Figures | Status |
|---|---|---|
| Ingenuity | 72 flights; 2 h 8 min 48 s; 17.242 km; 24 m peak height; 36 km/h; 1.8 kg; 1.21 m rotors; 350 W in flight; 35–40 Wh battery (R) | Ended 18 Jan 2024, blade damage (R); RETIRED |
| SkyFall | 3 helicopters, 2.7 kg each, 1.4 m rotors; ~2.5 min and 1–2 km per flight; ice radar to 3 m depth; released in mid-air; launch late 2028 on SR-1 Freedom, landing autumn 2030 (R, science.nasa.gov) | IN DEVELOPMENT; wind-tunnel rotor tests done 16 Dec 2026 (R) |
| Dragonfly (Titan) | ~875 kg; 8 rotors × 1.35 m; radioisotope generator; launch 5–25 Jul 2028, arrival 2034 (R) | IN DEVELOPMENT |
| Mars Science Helicopter | 0.5–2.0 kg payload (R) | Concept |
| Sample return helicopter | 280 g payload (R) | Concept |

## 9. Relay satellites

| Satellite | Mass | Antenna | Data rates | Status |
|---|---|---|---|---|
| MRO | 2,180 kg; 1,031 kg dry (R) | 3 m; 100 W (R) | To Earth 0.5–6 Mbit/s; to surface 1 kbit/s–2 Mbit/s (R) | OPERATING; fuel to ~2035 (R) |
| Odyssey | 725 kg (R) | n/f | n/f | Ended 7 Dec 2026, out of fuel (R); RETIRED |
| MAVEN | 2,454 kg (R) | n/f | Up to 2,048 kbit/s relay (R) | Contact lost 6 Dec 2025; declared dead 3 Jun 2026 (R) |
| Trace Gas Orbiter | 3,755 kg (R) | 2.2 m; 65 W (R) | n/f | OPERATING (status not stated outright) |
| Queqiao-2 | ~1,200 kg (R) | 4.2 m (R) | Surface up to 5 Mbit/s; to Earth 100 Mbit/s (R) | OPERATING since Mar 2024; 8–10 years (R) |
| Lunar Pathfinder | ~350 kg (S) | n/f | n/f | 8-year life; launch no earlier than 2027 (R/S) |

## 10. Rocket engines

| Engine | Maker | Propellants | Cycle | Thrust sea level / vacuum (kN) | Impulse sea level / vacuum (s) | Mass (kg) | Status |
|---|---|---|---|---|---|---|---|
| Merlin 1D | SpaceX | Oxygen / kerosene | Gas generator | 845 / 981 (R) | 282 / 311 (R) | 470 (R, weak source) | OPERATING |
| Merlin 1D Vacuum | SpaceX | Oxygen / kerosene | Gas generator | — / 981 (R) | — / 348 (R) | n/f | OPERATING |
| Raptor 2 | SpaceX | Oxygen / methane | Full-flow staged | 2,256 / 2,530 (R) | 347 / n/f (R) | 1,630 (R) | FLOWN |
| Raptor 3 | SpaceX | Oxygen / methane | Full-flow staged | 2,452 / 2,697 (R) | 350 / n/f (R) | 1,525 (R) | FLOWN since 22 May 2026 (R) |
| BE-4 | Blue Origin | Oxygen / methane | Oxygen-rich staged | 2,460; uprated 2,847 / n/f (R) | 340 / n/f (R) | 5,400 (R) | OPERATING; New Glenn incidents Apr and May 2026 (S) |
| BE-3U | Blue Origin | Oxygen / hydrogen | Expander bleed | — / 711.5; improved 889.5; shown 941.5 (R) | — / 445 (R) | n/f | OPERATING |
| BE-7 | Blue Origin | Oxygen / hydrogen | Dual expander | — / 44 (R) | — / 460 (R) | n/f | TESTED; 72-min firing Dec 2026 (R) |
| RS-25 | Aerojet Rocketdyne | Oxygen / hydrogen | Staged | 1,860 / 2,279 at 109% (R) | 366 / 452.3 (R) | 3,177 (R) | OPERATING |
| RL10C-1-1 | Aerojet Rocketdyne | Oxygen / hydrogen | Expander | — / 106.0 (R) | — / 453.8 (R) | 188 (R) | OPERATING; C-2 is 110.1 kN, 465.5 s (R) |
| Vulcain 2.1 | ArianeGroup | Oxygen / hydrogen | Gas generator | n/f / 1,324 (R) | n/f; Vulcain 2 was 429 vacuum (R) | 2,000 (R) | OPERATING |
| Vinci | ArianeGroup | Oxygen / hydrogen | Expander | — / 180 (R) | — / 457.2 (R) | 550 (R) | OPERATING |
| P120C | Europropulsion | Solid | — | 4,780 max; ~4,500 average (R) | 280 (R) | 153,000 gross; 141,400 propellant (R) | OPERATING; longer P160C flew 17 Jun 2026 (R) |
| RD-180 | Energomash | Oxygen / kerosene | Oxygen-rich staged | 3,830 / 4,150 (R) | 311 / 338 (R) | 5,480 (R) | OPERATING |
| RD-191 | Energomash | Oxygen / kerosene | Oxygen-rich staged | 1,920 / 2,090 (R) | 310.7 / 337 (R) | 2,290 (R) | OPERATING |
| YF-100 | China (CASC) | Oxygen / kerosene | Oxygen-rich staged | 1,200 / 1,340 (R) | 300 / 335 (R) | n/f | OPERATING |
| YF-100K | China (CASC) | Oxygen / kerosene | Oxygen-rich staged | ~1,250 / n/f (S) | n/f | n/f | FLOWN on Long March 10 test stage, 11 Feb 2026 (R) |
| YF-77 | China (CASC) | Oxygen / hydrogen | Gas generator | 518 / 700 (R) | 316.7 / 428 (R) | n/f | OPERATING |
| YF-75E | China (CASC) | Oxygen / hydrogen | n/f | — / ~92 (S; stage 276.3 kN ÷ 3) | n/f | n/f | IN DEVELOPMENT |
| YF-130 | China (CASC) | Oxygen / kerosene | Oxygen-rich staged | ~5,000 / n/f (R) | 308 (R) | ~6,500 (R) | TESTED 6 Nov 2022 (R) |
| TQ-12 | LandSpace | Oxygen / methane | Gas generator | 658–670 / 745 (R) | 284.5 / 337 (R) | n/f | FLOWN; TQ-12A 828 kN (R); TQ-15 n/f |
| LE-9 | Mitsubishi / JAXA | Oxygen / hydrogen | Expander bleed | n/f / 1,471 (R) | — / 426 (R) | 2,400 (R) | OPERATING |
| LE-5B-3 | Mitsubishi | Oxygen / hydrogen | Expander bleed | — / 137.2 (R, attribution unclear) | — / 448 (R) | 303 (R) | OPERATING |
| Vikas (LVM3 core) | ISRO | UH 25 / nitrogen tetroxide | Gas generator | 736.8 / 821 (R) | 263 / 293 (converted, R) | n/f | OPERATING |
| CE-20 | ISRO | Oxygen / hydrogen | Gas generator | — / 186.36; range 180–220 (R) | — / 442 (R) | 588 (R) | OPERATING; human-rated Feb 2024 (R) |
| Rutherford | Rocket Lab | Oxygen / kerosene | Electric pump | 25 / 26 (R) | 311 / 343 (R) | 35 (R) | OPERATING |
| Archimedes | Rocket Lab | Oxygen / methane | Oxygen-rich staged | 730 / 890 (S) | 329 / 365 (S) | n/f | TESTED; Neutron slipped to 2027 (R) |
| Aeon R | Relativity | Oxygen / methane | Gas generator | 1,150–1,197 / 1,240 (S) | n/f | n/f | TESTED; 475 s firing Oct 2025 (S) |
| Prometheus | ArianeGroup / ESA | Oxygen / methane | Gas generator | 980 / n/f (R) | n/f / 360 (R, unsourced on page) | n/f | TESTED; latest firings Nov 2026 (R) |

Sources: Wikipedia page per engine; search results for YF-100K, YF-75E, Archimedes, Aeon R.

## Could not confirm

- **Suits:** EMU oxygen, water and CO2-cartridge quantities and sublimator rating (NASA's data book exceeds the fetch size limit; the search showed pressures only). Orlan and Feitian consumables. AxEMU mass and pressure (not published). Any official Wangyu figure. Heat-leak values for any suit. xEMU certified cycle life.
- **The CO2-to-oxygen-and-carbon-monoxide suit experiment** the owner described: no suit-specific report found. The nearest matches are the Nov 2026 plasma prototype and the Jan 2025 Tiangong "artificial photosynthesis" runs.
- **Rovers:** Lunokhod wheel size and watts (NASA catalogue page errored). Speeds for Yutu-2, Pragyan, Zhurong, Perseverance. Slope limits for most. Final Spirit and Opportunity distances. Rashid specifications. Pegasus mass. Any hard figures for Eagle, Moon RACER or FLEX. Lunar Cruiser mass, crew and cabin volume.
- **Landers:** Chang'e engine thrusts and propellants. Blue Ghost and Griffin masses and propellants. Starship lander dry mass and cabin volume. Whether Chang'e-7 has a new date. The current Blue Moon Mark 1 date after the New Glenn incidents.
- **Crew ships:** velocity change for all except Orion. Entry-speed limits. Artemis II entry speed and heat-shield findings. Starliner mass.
- **Habitats:** HALO mass. Tiangong power. Italian module size. ISS habitable volume.
- **Power:** SR-1 reactor output (NASA says still under evaluation). LR-1 size. Vertical array mass. Shuttle fuel-cell rating. Battery pack-level density.
- **Life support:** cabin lithium hydroxide canister capacity. ISS overall oxygen recovery percentage. MOXIE mass and power.
- **Relays:** Tianwen-1 orbiter status and rates. Lunar Pathfinder data rates and firm mass (280 vs ~350 kg). Share of rover data carried by TGO.
- **Engines:** vacuum impulse for the Raptors. Vulcain 2.1 sea-level figures. YF-100K and YF-75E official figures. TQ-15. Aeon R impulse. Whether Terran R has flown. Masses for many engines.
- **Conflicts left as read:** Curiosity odometer (36.86 vs 38.16 km). Merlin vacuum impulse (311 vs 348 s). Apollo suit totals (Wikipedia vs NASA paper). Viking generator rating (30 W as read).
