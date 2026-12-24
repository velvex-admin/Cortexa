<!-- Research report gathered 24 December 2026, unedited. Not evidence: every figure is read again at its source before it enters register/. -->

# Moon, Mars and Earth-side inventory as of 24 December 2026

Marks: **R** read on the page, **S** search summary only, **M** memory, unverified. Status: OPERATING / DORMANT / DEAD / IN TRANSIT. Source codes in brackets are listed at the end. Most orbit sizes, antenna lists, launch-site coordinates and inclination limits are M; treat them as placeholders to be checked.

The biggest findings: no lunar landing was attempted in 2026, and Mars lost two NASA orbiters (MAVEN and Odyssey), leaving MRO, TGO and Mars Express as the relay network.

## 1. Moon orbit

| Craft | Status | Latest confirmation | Orbit | Role and relay | Public path |
|---|---|---|---|---|---|
| LRO (NASA) | OPERATING | 11–12 Aug 2026, imaged Falcon 9 crater (S) [f9] | Polar, elliptical, low point near south pole, roughly 20–40 × 165–180 km (M) | Mapping and site survey; no relay service; about 9.5 kg usable propellant in 2026, enough to about 2040 (S) [lro] | Horizons −85 (R) [O]; NAIF `LRO/` exists, but `LRO/kernels/spk/` returned 404 (R) [P] |
| Danuri (KARI) | OPERATING | 5 Aug 2026, imaged the Falcon 9 impact (S) [f9] | Frozen 60 × 200 km polar since late Sep 2025 (S) [dan] | Imaging; funded to end 2027, impact planned 2028 (S) | Horizons −155 (R) |
| Chandrayaan-2 orbiter (ISRO) | OPERATING | May 2026 (S) [cy2] | 100 km polar (S) | Radar and imaging; no relay service | Horizons −152 (R) |
| CAPSTONE (Advanced Space) | OPERATING, NASA mission "Completed" June 2026 | 7 Sep 2026 (R) [L] | 9:2 near-rectilinear halo, about 1,500–3,000 × 70,000 km, 6.5 days (M) | Navigation testbed; cross-link ranging with LRO | Horizons −1176 (R) |
| ARTEMIS P1, P2 (NASA) | OPERATING, unverified | none found in 2026 (M) | Elliptical, about 100s × 18,000 km, about 26 h (M) | Plasma science | Horizons −192, −193 (R) |
| Queqiao-2 (China) | OPERATING | 7 Sep 2026 (R) [L] | 200 × 16,000 km, 24 h, frozen; planned move to 12 h (S) [qq2] | Far-side and south-pole relay; data rate not found | Not in Horizons (R) |
| Queqiao-1 | Unknown | none found | Earth–Moon L2 halo (M) | Relay for Chang'e 4 | None |
| Tiandu-1 | OPERATING | 7 Sep 2026 (R) [L] | 3:1 Earth–Moon resonant orbit since 22 May 2025 (S) | Navigation and laser-ranging test | None |
| Tiandu-2 | Unknown | none found | Lunar elliptical (M) | Navigation and communication test | None |
| DRO-A (CAS) | OPERATING | Aug 2026 (R) [L] | Distant retrograde orbit | 100 Mbps laser downlink to Earth shown Aug 2026 (R) | None |
| DRO-B (CAS) | OPERATING, degraded solar panels | 7 Sep 2026 (R) [L] | 3:2 resonant orbit since Apr 2025 (R) | Links with DRO-A and DRO-L | None |

- **New arrivals in 2026:** none. The Chang'e 7 orbiter, Lunar Pathfinder and Elytra all slipped to 2027 (R) [B].
- **Gateway:** cancelled in 2026 (R) [K].
- **Lunar Trailblazer:** DEAD since 2025 (R) [B].

## 2. Moon surface

**Working or recently working**

| Asset | Status | Latest confirmation | Coordinates |
|---|---|---|---|
| Chang'e 4 lander | OPERATING, unverified in 2026 | Planetary Society page, undated (S) [yutu] | 45.456°S 177.589°E (R) [C] |
| Yutu-2 rover | DORMANT or immobile since Mar 2024; reports conflict | 16 Sep 2026 press report "immobilised" (S) | Same area |
| Chang'e 3 lander | Unknown; Wikipedia still lists "Operational" (R) [B] | none found | 44.12°N 19.52°W (R) |

Everything else on the surface is dead; only passive laser reflectors remain usable (M).

**Landings and impacts, 2023 to 2026** (coordinates R from [C] unless marked)

| Date | Mission | Coordinates | Outcome |
|---|---|---|---|
| 25 Apr 2023 (M) | Hakuto-R M1 | 47.581°N 44.094°E | Crashed |
| 19 Aug 2023 (M) | Luna 25 | 57.865°S 61.360°E | Crashed |
| 23 Aug 2023 | Chandrayaan-3 | 69.373°S 32.319°E | Success; Pragyan drove 101.4 m; DEAD after the first lunar night (M) |
| 19 Jan 2024 | SLIM | 13.316°S 25.251°E | Landed tilted; DEAD 2024 |
| Jan 2024 | Peregrine | none | Leak; burned up at Earth |
| 22 Feb 2024 (M) | IM-1 Odysseus | 80.13°S 1.44°E (M); [C] prints 84.90°S 12.90°E | Tipped; DEAD |
| 1 Jun 2024 | Chang'e 6 | 41.639°S 153.985°W | Success; far-side samples returned |
| 2 Mar 2025 (M) | Blue Ghost M1 | 18.562°N 61.810°E | Full success; DEAD after 14 days |
| 6 Mar 2025 | IM-2 Athena | 84.791°S 29.196°E | On its side; DEAD next day |
| 5 Jun 2025 | Hakuto-R M2 Resilience | 60.444°N 4.588°W | Crashed |
| 5 Aug 2026 | Falcon 9 upper stage, uncontrolled | 19.476°N 93.286°W | Impact near Einstein crater; crater about 18–20 m (S) [f9] |

Artemis II (1 to 10/11 April 2026) was a crewed flyby only (R) [A].

**Historic sites** (R) [C]

| Site | Coordinates | Site | Coordinates |
|---|---|---|---|
| Apollo 11 | 0.674°N 23.473°E | Luna 9 | 7.08°N 64.37°W |
| Apollo 12 | 3.013°S 23.422°W | Luna 13 | 18.87°N 62.05°W |
| Apollo 14 | 3.645°S 17.471°W | Luna 16 | 0.68°S 56.30°E |
| Apollo 15 | 26.132°N 3.634°E | Luna 17 / Lunokhod 1 | 38.28°N 35.00°W |
| Apollo 16 | 8.973°S 15.500°E | Luna 20 | 3.57°N 56.50°E |
| Apollo 17 | 20.191°N 30.772°E | Luna 21 / Lunokhod 2 | 25.85°N 30.45°E |
| Surveyor 1 | 2.474°S 43.339°W | Luna 23 and 24 | 12.75°N 62.20°E |
| Surveyor 3 | 3.015°S 23.418°W | Luna 2 (impact) | 29.1°N 0.0°E |
| Surveyor 5 | 1.461°N 23.195°E | Chang'e 3 | 44.12°N 19.52°W |
| Surveyor 6 | 0.474°N 1.428°W | Chang'e 5 | 43.058°N 51.916°W |
| Surveyor 7 | 40.980°S 11.514°W | Beresheet (crash) | 32.596°N 19.350°E |
| Vikram 2019 (crash) | 70.881°S 22.784°E | | |

**Candidate crewed regions**

- **Artemis:** nine regions (Oct 2024), each about 15 × 15 km and within 6° of the south pole (S) [reg]. NASA pages give no coordinates (R) [svs]. Approximate positions from memory, all M:

| Region | Approximate position (M) |
|---|---|
| Malapert Massif | 86.0°S 3°W |
| Mons Mouton and Mons Mouton Plateau | about 84.6°S 31°E |
| Nobile Rim 1 | about 85.4°S 37°E |
| Nobile Rim 2 | about 84°S 58°E |
| Haworth | about 86.8°S 22°W |
| Peak near Cabeus B | about 84°S 55°W |
| de Gerlache Rim 2 | about 88.7°S 65°W |
| Slater Plain | about 87°S 85°E |

- **Artemis schedule:** Artemis III is now a low-Earth-orbit docking test, no earlier than June 2027; Artemis IV is the first landing attempt, and the Dec 2026 article gives no date (R) [N]. Earlier 2026 reporting had 2028 (S).
- **China:** target is before 2030. A March 2026 Nature Astronomy study proposes Rimae Bode on the near side, with four sites; this is not an official choice (S) [rb]. Position about 12–13°N 3–4°W (M).
- **Chang'e 7 target:** Shackleton rim, about 88.8°S 123°E (M).

## 3. In transit or at the Lagrange points

| Craft | Status | Detail | Mark |
|---|---|---|---|
| ESCAPADE Blue and Gold | IN TRANSIT to Mars | Left a Sun–Earth L2 loiter; Earth flybys 7 Nov (1,609 km) and 9 Nov 2026 (1,046 km); Mars orbit Sep 2027 | R [A][R1] |
| MMX (JAXA) | IN TRANSIT to Mars | Launched 19 Oct 2026 19:41 UTC on H3-24L from Tanegashima; 4,480 kg; no anomalies; Mars orbit Aug 2027; Phobos landing 2030; return 2031 | R [Q] |
| Hera | At Didymos | Arrived early Nov 2026 | R [A] |
| Psyche | IN TRANSIT | Mars flyby 15 May 2026 at 4,500 km | R [A] |
| Europa Clipper | IN TRANSIT | Earth flyby 3 Dec 2026 | R [A] |
| Tianwen-2 | At Kamoʻoalewa | Sampled 5 Dec 2026 | R [A] |
| Roman Space Telescope | Heading to Sun–Earth L2 | Launched 29–30 Aug 2026 | R [A] |
| Sun–Earth L1 space-weather craft | OPERATING (M) | ACE, DSCOVR, SOHO, Wind, Aditya-L1, IMAP, SWFO-L1, Carruthers; all have Horizons entries (R) [O] | M |

## 4. Mars

**Orbit**

| Orbiter | Status | Latest confirmation | Orbit (M) | Relay and end of life |
|---|---|---|---|---|
| MRO | OPERATING; NASA's only live Mars orbiter | 23 Dec 2026, NAIF orbit file updated (R) [P] | About 255 × 320 km, 93°, 112 min | 850.6 Mb/day Feb–May 2026, 1–3 passes/day used (R) [F]; UHF up to 2 Mbps (R); end of life not found |
| Trace Gas Orbiter | OPERATING; main relay | 10 Dec 2026 (R) [F] | 400 km circular, 74° | 2,228.1 Mb/day Feb–May 2026, 2–4 passes/day (R); funding beyond 2026 not confirmed |
| Mars Express | OPERATING; backup relay only | 10 Dec 2026 (R) [F] | About 300 × 10,100 km, 86°, 7 h | Funded to end 2026; extension to 2028–29 requested for MMX support (S) [mex] |
| Tianwen-1 orbiter | OPERATING, thin evidence | Mar 2026, signal re-acquired by amateurs (S) [tw1] | About 265 × 11,000 km, 87° | No public relay |
| Hope (UAE) | OPERATING | 17 Feb 2026, extended to 2028 (S) [hope] | 20,000 × 43,000 km, 25°, 55 h | No relay |
| Mars Odyssey | DEAD, 7 Dec 2026 | (R) [G][H] | About 400 km sun-synchronous | Second reaction wheel failed early Nov 2026; fuel exhausted; was 107.3 Mb/day |
| MAVEN | DEAD | Last contact 6 Dec 2025; declared 3 Jun 2026 (R) [F] | About 180 × 4,500 km | Was 897.5 Mb/day |

**Surface, working**

| Rover | Status | Latest | Position and distance | Health |
|---|---|---|---|---|
| Perseverance | OPERATING | Sol 2,063 on 9 Dec 2026 (R) [H]; position file updated 23 Dec (R) [P] | 45.22 km on 11 Oct 2026, the off-world record; outside Jezero's west rim at "Lac de Charmes", heading to "Rainbow Falls" (R) [I]; landed 18.4457°N 77.4508°E | Main UHF radio failed 30 Oct (S), safe mode, back to normal 9 Dec (R); backup radio at about half power (S); 29 samples; extended to about end 2028 (R) |
| Curiosity | OPERATING | Sols 5104–5110, planned 18 Dec 2026 (R) [J] | More than 38.07 km as of Oct 2026 (R) [I]; climbing "Valle Grande" on Mount Sharp; landed 4.5895°S 137.4417°E | Winter power limits planning (R) |

**Surface, dead** (R) [E]

| Asset | Coordinates | Last contact |
|---|---|---|
| Viking 1 | 22.697°N 48.222°W | 1982 |
| Viking 2 | 48.269°N 225.990°W | 1980 |
| Pathfinder / Sojourner | 19.33°N 33.55°W | 1997 |
| Spirit | 14.572°S 175.479°E | 2010 |
| Opportunity (landing site) | 1.946°S 354.473°E | 2018 |
| Phoenix | 68.22°N 125.7°W | 2008 |
| InSight | 4.502°N 135.623°E | 15 Dec 2022 |
| Zhurong | 25.1°N 109.9°E | DORMANT since 20 May 2022 |
| Ingenuity | Dropped at 18.446°N 77.451°E; final site not confirmed | Retired 25 Jan 2024 |
| Beagle 2 | 11.527°N 90.430°E | — |
| Schiaparelli | 2.05°S 6.21°W | — |

**Candidate sites**

| Site | Coordinates | Mark |
|---|---|---|
| Jezero | 18.4°N 77.5°E | R |
| Oxia Planum (Rosalind Franklin, launch no earlier than Oct 2028) | about 18.2°N 335.4°E | M |
| Arcadia Planitia, Starship candidate image centres | 39.09°N 189.79°E and 38.64°N 190.15°E | S [hi] |
| Erebus Montes | about 39°N 192°E | M |
| Phlegra Montes | about 35–40°N 164°E | M |
| Deuteronilus Mensae | about 44°N 23°E | M |
| Utopia Planitia | Zhurong area | M |

No official crewed site exists.

## 5. Earth–Mars windows

| Window | Departure | Arrival | Flight time | Flown or planned |
|---|---|---|---|---|
| 2026 | "Opens November, about a month" (R) [19]; practical span mid-Oct to mid-Dec (M) | Aug–Sep 2027 | 9–11 months | MMX and the two ESCAPADE craft only (R). No Starship; SpaceX missed it (R) [19] |
| 2028–29 | About Nov 2028 to Jan 2029 (M) | Mid to late 2029 (M) | 7–10 months | Rosalind Franklin, Tianwen-3, Relativity orbiter (R) [D] |
| 2031 | About Dec 2030 to Feb 2031 (M) | Late 2031 | 7–9 months | ISRO lander (R) [D] |
| 2033 | About Apr 2033 (M) | Late 2033 | 6–7 months, lowest energy | — |

Windows repeat every 26 months; ideal transfers take 7–9 months (R) [19].

## 6. Earth orbit

| Item | Status | Latest | Detail |
|---|---|---|---|
| ISS | OPERATING | 2 Dec 2026 (S) [iss] | 51.6°, about 415 km (M); crew 7, Expedition 75; Crew-13 arrived 1 Oct, Soyuz MS-29 on 14 Jul (R) [A] |
| Tiangong | OPERATING | 25 Nov 2026 (R) [A] | 41.5°, about 385 km (M); Shenzhou 24 brought two Chinese crew and the first foreign visitor (Pakistan); one Shenzhou 23 crew member stays a year (S) [sz]; crew 3 after handover (S) |
| Commercial station | None in orbit | — | Haven-1 no earlier than Q1 2027 (S) [hv] |
| TDRS | OPERATING | May 2026 (S) [tdrs] | 6 or 7 satellites, sources differ; no new users since 8 Nov 2024; serving to the mid-2030s |
| GPS and Galileo at the Moon | Demonstrated | 2025 (S) [lug] | LuGRE on Blue Ghost M1 tracked 2 GPS and 2 Galileo satellites (L1/E1, L5/E5) and computed the first position fix on the lunar surface; signals weaker than predicted; slide figures give about 10 km range error and 100 m lateral error |
| Starship | — | (R) [A] | First orbital flight 28 Sep 2026; first ship catch 14 Nov 2026 |
| New Glenn | Grounded | (S) [ng] | Exploded on pad LC-36 on 28 May 2026; return about Jan 2027 |

## 7. Ground stations

| Network | Site and coordinates | Dishes | Bands | Mark |
|---|---|---|---|---|
| NASA DSN | Goldstone 35.427°N 116.890°W | 70 m DSS-14, OFFLINE since 16 Sep 2025 until Oct 2028 (S) [d14]; three 34 m | S, X, Ka; K receive only | Coordinates and bands R [T]; antenna list M |
| NASA DSN | Madrid 40.431°N 4.248°W | 70 m; 34 m including DSS-53 (2022) | Same | R/M |
| NASA DSN | Canberra 35.401°S 148.982°E | 70 m DSS-43; 34 m DSS-35, DSS-36 | Same | R/M |
| NASA lunar sites (LEGS) | White Sands first; three sites wanted by July 2027 | — | — | S [legs] |
| ESA Estrack | New Norcia 31.048°S 116.192°E | 35 m (S/X) and a new 35 m (X/K/Ka), inaugurated 4 Oct 2025, service from about Mar 2026 | — | R [S1] |
| ESA Estrack | Cebreros 40.453°N 4.368°W | 35 m | X/K/Ka | R |
| ESA Estrack | Malargüe 35.776°S 69.398°W | 35 m | X/Ka | R |
| ESA Estrack | Kourou 5.251°N 52.805°W; Kiruna 67.857°N 20.964°E | 15 m each | S/X | R |
| China | Jiamusi about 46.5°N 130.8°E | 66 m | — | M; [U] gives no coordinates |
| China | Kashgar about 38.4°N 76.7°E | Four 35 m | — | M |
| China | Neuquén, Argentina about 38.2°S 70.1°W | 35 m | — | M |
| China, tracking telescopes | Tianma 65 m, Miyun 50 m, Kunming 40 m, Ürümqi 25 m | — | — | R sizes |
| JAXA | Usuda 36.133°N 138.362°E | 64 m; Misasa 54 m is 1.3 km away | X/Ka at Misasa | S [usu] |
| ISRO | Byalalu about 12.9°N 77.4°E | 32 m and 18 m | — | M |
| KARI | Yeoju | 35 m | — | M |
| Commercial | KSAT (Svalbard, Troll), SSC (Esrange, Dongara, Santiago, South Point), Goonhilly 32 m at about 50.05°N 5.18°W | — | — | Use by ESA is R [S1]; coordinates M |

## 8. Launch sites

Coordinates, pads and inclination ranges are M. The 2026 orbital counts are R from [A], a snapshot showing 296 launches in total.

| Site | Coordinates | Operator and main pads | Inclinations | 2026 |
|---|---|---|---|---|
| Kennedy | 28.61°N 80.60°W | 39B: SLS. 39A: Falcon Heavy, Starship pad in build; Dragon flights moved to SLC-40 in Feb 2026 (S) | 28.5–57°, polar by dogleg | 4 |
| Cape Canaveral | 28.49°N 80.58°W | SLC-40 Falcon 9; SLC-41 Vulcan and Atlas; LC-36 New Glenn, damaged; SLC-37 Starship in build | Same | 59 (2 failures) |
| Starbase | 25.997°N 97.156°W | SpaceX; Pad 2 active, Pad 1 being rebuilt (S) | About 26–30° | 2 |
| Vandenberg | 34.63°N 120.61°W | SLC-4E Falcon 9; SLC-3E Vulcan; SLC-2W Firefly | 56–104° | 81 |
| Wallops | 37.83°N 75.49°W | Electron, Minotaur, Neutron pad | 38–60° | 1 |
| Kodiak | 57.44°N 152.34°W | Alaska Aerospace | 59–110° | 0 |
| Kourou | 5.24°N 52.77°W | Ariane 6, Vega C | 5–100° | 7 |
| Baikonur | 45.96°N 63.31°E | Soyuz (31/6), Proton, Soyuz-5 (first flight 30 Apr 2026, R) | 51.6°, 65°, 98° | 6 |
| Vostochny | 51.88°N 128.33°E | Soyuz-2, Angara | 51.7–98° | 1 |
| Plesetsk | 62.93°N 40.58°E | Soyuz-2, Angara | 62.8–98° | 11 |
| Jiuquan | 40.96°N 100.29°E | Long March 2F crew pad; commercial pads | 41–56°, sun-synchronous | 34 (2 failures) |
| Xichang | 28.25°N 102.03°E | Long March 3B, 2C | Geostationary transfer | 7 |
| Taiyuan | 38.85°N 111.61°E | Long March 4, 6A | Polar | 19 |
| Wenchang, state and commercial | 19.61°N 110.95°E | LC-101 Long March 5; LC-201 Long March 7 and 8; new crewed-lunar pad used for the 11 Feb 2026 Long March 10 test (S); commercial pads 1 and 2 active, pads 3 and 4 due Dec 2026 (S) [hn] | 19.6–43°, higher by dogleg | 24 (1 failure) |
| Haiyang sea launches | Port 36.7°N 121.2°E | Yellow Sea and South China Sea barges | Varies | 8 + 2 |
| Tanegashima | 30.40°N 130.97°E | H3 pad LA-Y2 (R) [Q] | 30–99° | 3 |
| Uchinoura | 31.25°N 131.08°E | Epsilon | From 31° | 0 |
| Kii | 33.54°N 135.89°E | Space One | — | 1 failure |
| Sriharikota | 13.72°N 80.23°E | Two pads | From about 18°; polar by dogleg | 4 (1 failure) |
| Mahia | 39.26°S 177.86°E | Rocket Lab, two pads | 30–120° | 20 |
| Andøya | 69.11°N 15.59°E | Isar; first orbit 5 Sep 2026 (R) | 87–108° | 1 |
| SaxaVord | 60.82°N 0.77°W | RFA One slipped to 2027 (S) [rfa] | Polar | 0 |
| Esrange | 67.89°N 21.10°E | No orbital launch found | Polar | 0 |
| Naro | 34.43°N 127.54°E | Nuri | Sun-synchronous | 1 |
| Kwajalein | — | Pegasus air launch 3 Jul 2026 (R) | — | 1 |

## 9. Public trajectory files

| Source | What exists | Size | Mark |
|---|---|---|---|
| NAIF planets | `de440.bsp`, `de442.bsp` | 114 MB each; short versions 31 MB | R [P] |
| NAIF Mars moons | `mar099.bsp` (2 Jun 2025) | 1.1 GB; `mar099s.bsp` 64 MB | R |
| NAIF MRO | About 550 files, updated daily; `mro_psp.bsp` (23 Dec 2026) | 216 MB; whole folder roughly 20 GB (estimate) | R |
| NAIF Perseverance | `m2020_surf_rover_loc.bsp` (23 Dec 2026) | 3.3 MB | R |
| NAIF other folders | Curiosity, Odyssey, MAVEN, InSight, the 2004 rovers, Phoenix, Viking, Pathfinder, Apollo, LRO, Orion (updated 21 Jul 2026); ESA mirrors for Mars Express and TGO (last synced 27 Sep 2025) | Not measured | R |
| NAIF, absent | Danuri, Chandrayaan-2, CAPSTONE, Queqiao, Tiandu, Tianwen-1, Hope, ESCAPADE, MMX | — | R |
| Horizons, on request | Mars: MRO −74, Odyssey −53, MAVEN −202, Mars Express −41, TGO −143, Tianwen-1 −9901491, Hope −62, Curiosity −76, Perseverance −168, InSight −189. In transit: ESCAPADE −9 and −10, MMX −239, Hera −91, Psyche −255, Europa Clipper −159, Artemis II −1024. Earth orbit: ISS −125544, Tiangong −148274 | Text tables, kilobytes to megabytes | R [O] |
| Horizons, absent | Queqiao, Tiandu, Tianwen-2 | — | R |
| Two-line elements | Earth orbit only (ISS 25544, Tiangong 48274, TDRS, navigation satellites); ESCAPADE catalogue numbers 66451 and 66452 (R) [R1]; not valid for lunar or Mars craft | Whole active catalogue a few MB | M |

## Changed in the second half of 2026

- **5 Aug:** uncontrolled Falcon 9 stage hit the Moon near Einstein crater.
- **Late Aug:** Chang'e 7 scrubbed on the pad and pushed to 2027 (S) [ce7].
- **Lunar landers:** Blue Moon Mark 1, IM-3, Griffin-1 and Blue Ghost M2 all slipped to 2027 (R) [B][M1].
- **Aug:** DRO-A demonstrated 100 Mbps laser communications from lunar distance.
- **11 Oct:** Perseverance took the driving record; 30 Oct to 9 Dec radio fault and recovery.
- **19 Oct:** MMX launched. **7 and 9 Nov:** ESCAPADE left for Mars.
- **7 Dec:** Mars Odyssey ended. MAVEN had been declared lost on 3 Jun.
- **Rockets:** Starship reached orbit (28 Sep) and a ship was caught (14 Nov); Long March 10B first-stage recovery (10 Jul); Vulcan VC6L failure (15 Nov) (R) [A].
- **Stations:** Shenzhou 24 with first foreign visitor (25 Nov); Crew-13 (1 Oct).
- **Europe:** Isar Spectrum reached orbit from Andøya (5 Sep); RFA One slipped to 2027.
- **Artemis III:** now no earlier than June 2027, in Earth orbit; crew named (R) [N].

## Could not confirm

- Current status of Queqiao-1, Tiandu-2, the Chang'e 3 lander, ARTEMIS P1/P2 and the Tianwen-1 orbiter's routine work.
- Whether Yutu-2 is alive.
- Queqiao-2 data rates and whether it has moved to the 12-hour orbit.
- Coordinates of the nine Artemis regions and of the Rimae Bode sites.
- MRO propellant and end of life; TGO funding after 2026.
- Curiosity's exact odometer and both rovers' latitude and longitude in December.
- Ingenuity's final coordinates.
- Exact window dates and energies for 2028 to 2033.
- DSN antenna-by-antenna list, including DSS-23 and DSS-33; Chinese, Indian and Korean station coordinates.
- Goonhilly and KSAT lunar service status.
- Which Wenchang pad the Long March 10B used.
- Pad-level detail and inclination limits for every launch site.
- Griffin-1's exact new date (Wikipedia says no earlier than Jan 2027).
- IM-1 coordinates: the Wikipedia table disagrees with my memory.
- Wikipedia summary errors seen: MMX launch shown as 19 or 20 Oct (19 Oct UTC is correct per [Q]); Tianwen-2 launch date garbled.

One side effect to report: fetching a NASA Word file made the tool save a copy by itself at `(session folder)`. I did not open or use it and wrote nothing else.

## Sources

- [A] https://en.wikipedia.org/wiki/2026_in_spaceflight
- [B] https://en.wikipedia.org/wiki/List_of_missions_to_the_Moon
- [C] https://en.wikipedia.org/wiki/List_of_artificial_objects_on_the_Moon
- [D] https://en.wikipedia.org/wiki/List_of_missions_to_Mars
- [E] https://en.wikipedia.org/wiki/List_of_artificial_objects_on_Mars
- [F] https://science.nasa.gov/mars/mars-relay-network-update/
- [G] https://newspaceeconomy.ca/2026/12/16/nasa-mars-odyssey-end-mission-december-2026/
- [H] https://science.nasa.gov/blogs/mars/2026/12/11/nasas-perseverance-returns-to-normal-radio-operations
- [I] https://www.jpl.nasa.gov/news/nasas-perseverance-sets-off-world-record-for-total-distance-driven/
- [J] https://science.nasa.gov/blog/curiosity-blog-sols-5104-5110-imaging-sedimentological-features-at-valle-grande/
- [K] https://jatan.space/moon-monday-issue-305/
- [L] https://jatan.space/moon-monday-issue-291/
- [M1] https://aerospaceamerica.aiaa.org/nasa-expects-one-lunar-launch-this-year-moon-base-manager-says/
- [N] https://www.skyatnightmagazine.com/news/artemis-iii-december-2026-update
- [O] https://ssd.jpl.nasa.gov/api/horizons.api?format=text&COMMAND='MB'
- [P] https://naif.jpl.nasa.gov/pub/naif/ (and `generic_kernels/spk/planets/`, `generic_kernels/spk/satellites/`, `MRO/kernels/spk/`, `MARS2020/kernels/spk/`)
- [Q] https://en.wikipedia.org/wiki/Martian_Moons_eXploration
- [R1] https://en.wikipedia.org/wiki/ESCAPADE
- [S1] https://en.wikipedia.org/wiki/ESTRACK
- [T] https://en.wikipedia.org/wiki/NASA_Deep_Space_Network
- [U] https://en.wikipedia.org/wiki/Chinese_Deep_Space_Network
- [19] https://www.19fortyfive.com/2026/08/the-mars-launch-window-opens-in-november-2026-and-closes-about-a-month-later-the-next-one-is-in-2029/
- [svs] https://science.nasa.gov/svs/artemis-iii-landing-region-candidates
- [reg] https://www.nasa.gov/news-release/nasa-provides-update-on-artemis-iii-moon-landing-regions/
- [lro] https://science.nasa.gov/missions/lro/how-to-fly-moon-spacecraft-for-decades-on-single-tank-of-fuel/
- [dan] https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-427.html
- [cy2] https://www.arabnews.com/node/2645219/world
- [qq2] https://www.planetary.org/space-missions/queqiao-2-chinas-bridge-for-lunar-exploration
- [yutu] https://www.planetary.org/space-missions/change-4
- [f9] https://www.planetary.org/space-images/lro-images-of-spacex-falcon-9-impact-crater-on-the-moon
- [ce7] https://scientificamerican.com/article/china-delays-ambitious-change-7-moon-mission-until-2027
- [rb] https://www.theregister.com/2026/03/09/china_browses_lunar_landing_spots/
- [mex] https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-270.html
- [tw1] https://destevez.net/2026/03/
- [hope] https://www.thenationalnews.com/news/uae/2026/02/17/uae-extends-hope-probes-mars-mission-to-2028
- [hi] https://hirise.lpl.arizona.edu/ESP_060811_2205
- [iss] https://www.nasa.gov/mission/expedition-75/
- [sz] https://en.wikipedia.org/wiki/Shenzhou_24
- [hv] https://payloadspace.com/vast-delays-haven-1-launch-to-2027/
- [tdrs] https://www.nasa.gov/missions/tdrs/nasa-to-embrace-commercial-sector-fly-out-legacy-relay-fleet/
- [lug] https://navi.ion.org/content/73/1/navi.756 and https://www.euspa.europa.eu/newsroom-events/news/gnss-works-moon
- [ng] https://spaceflightnow.com/2026/06/30/blue-origin-outlines-return-to-flight-logistics-for-its-new-glenn-rockets/ and https://universemagazine.com/en/blue-origin-postpones-the-new-glenn-launch-until-january-2027/
- [d14] https://www.nasa.gov/directorates/somd/space-communications-navigation-program/nasa-concludes-antenna-mishap-investigation-releases-report/
- [legs] https://www.nasa.gov/glenn/glenn-expertise-space-exploration/scan/legs/
- [usu] https://en.wikipedia.org/wiki/Usuda_Deep_Space_Center
- [hn] https://www.china-in-space.com/p/wenchang-commercial-launch-site-plans
- [rfa] https://www.advanced-television.com/2026/11/11/rocket-factory-augsberg-scottish-launch-slips/
