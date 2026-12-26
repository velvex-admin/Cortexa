# 25 Engine nozzles and measured sound

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

Most of the engine list has no readable nozzle exit diameter. Only ten engines or motors have a figure that is explicitly a nozzle exit; the rest are encyclopedia "engine diameter" fields or nothing. Measured far-field levels were found only for US vehicles.

**Marks.** R = I read the number in the page or PDF text. R* = read through the summarising fetch tool; open again before use. S = search result only. CALC = my arithmetic. 1 in = 0.0254 m; g = 9.80665 m/s².

**Sources.**
- BYU n = https://physics.byu.edu/docs/publication/n
- W:x = https://en.wikipedia.org/wiki/x (an encyclopedia)
- NGcat = https://cdn.northropgrumman.com/-/media/wp-content/uploads/NG-Propulsion-Products-Catalog.pdf?v=1.0.0 (maker catalogue, release dated 2016)
- NG63 = https://cdn.northropgrumman.com/-/media/wp-content/uploads/GEM-63-GEM-63XL-Datasheet.pdf?v=1.0.0 (maker data sheet)
- FAA-G = https://www.faa.gov/sites/faa.gov/files/2022-06/AppendixG_ExhaustPlumeCalculations.pdf
- FAA-39A = https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-SSH-LC-39A-Final-EIS-Volume-II-AppC1-Noise-Report-Part1.pdf
- FAA-F9 = https://www.faa.gov/media/91721
- FAA-NG = https://www.faa.gov/space/stakeholderengagement/blue-origin-new-glenn/Blue-Origin-New-Glenn-SLC-36-Draft-EA-September-2026-Main.pdf
- SLSpwl = https://par.nsf.gov/servlets/purl/10500729
- ULA = https://www.ulalaunch.com/docs/default-source/rockets/2023_vulcan_user_guide.pdf
- A6 = https://ariane.group/app/uploads/sites/4/2024/10/Mua-6_Issue-2_Revision-0_March-2021.pdf
- EL = https://rocketlabusa.com/assets/Electron-Payload-User-Guide-7.0-v6.pdf
- ASMAT = https://ntrs.nasa.gov/api/citations/20120001741/downloads/20120001741.pdf

## A. Engines

"Engine dia." means the encyclopedia's infobox field. It is the largest width of the engine, not stated to be the nozzle exit, and for multi-chamber engines it spans all chambers.

### A1. Explicit nozzle exit figure

| Engine | Exit diameter | Ratio; exhaust | Source |
|---|---|---|---|
| Merlin 1D | 0.92 m | Ue 2984 m/s; 845 kN | BYU 12208 table, R |
| Raptor 2 | exit radius 25.718 in, so 1.306 m (CALC) | 34.34:1 "booster engine" (W:SpaceX_Raptor, R) | FAA-G, R |
| F-1 | 3.76 m | 16:1 with extension; Ue 2.6 km/s | BYU 8748, R; ratio W:Rocketdyne_F-1, R |
| RS-25 | 90.7 in = 2.304 m (CALC); throat 10.3 in | 78:1 infobox; sea-level 366 s = 3589 m/s (CALC) | W:RS-25 text and infobox, R |
| RL10A-4-2 | 1.17 m | 84:1 | W:RL10 "nozzle diameter" table, R* |
| RL10C-1 / C-1-1 | 1.45 / 1.57 m | 130:1 / 155:1 | same, R* |
| RL10B-2, C-2-1 / C-3 / E-1 | 2.15 / 1.85 / 1.87 m | 280:1 / 215:1 / none | same, R* |
| GEM 63 / GEM 63XL | 54 in (137 cm) / 56 in (142 cm) | XL sea-level Ue ≈2.47 km/s (estimate in BYU 12109, R) | NG63, R |
| Shuttle booster (RSRM) | 149.64 in = 3.801 m (CALC) | 7.72 average | NGcat, R |
| SLS five-segment booster | 149.6 in = 3.800 m (CALC) | 7.72 average | NGcat, R |
| Castor 30XL | 78.7 in = 1.999 m (CALC) | 56:1 (W:Castor_(rocket_stage), R) | NGcat, R |
| Vikas | ~1.0 m (Vikas-1, 13.9:1); ~1.5 m (Vikas-2); ~1.8 m (Vikas-X, 2B) | sea-level 262 s | W:Vikas_(rocket_engine) table, R* |

### A2. Engine diameter only (encyclopedia infobox)

| Engine | Engine dia. | Ratio; sea-level impulse | Source |
|---|---|---|---|
| Merlin 1D Vacuum | 3.3 m | – | W:SpaceX_Merlin, R |
| Raptor (all) | 1.3 m | Raptor 3 sea-level 350 s = 3432 m/s (CALC), R* | W:SpaceX_Raptor, R |
| Rutherford | 0.25 m | 311 s = 3050 m/s (CALC) | W:Rutherford_(rocket_engine), R |
| J-2 | 6.8 ft = 2.07 m | 27.5:1; 200 s | W:Rocketdyne_J-2, R |
| RD-180 (2 chambers) | 3.15 m | 36.87; 311 s; chamber 25.66 MPa | W:RD-180, R; BYU 12109, R |
| RD-170 family (4 chambers) | 3.8 m | 36.87; 309 s | W:RD-170, R |
| RD-107 / RD-108 | 1850 / 1950 mm | RD-107 263.3 s | W:RD-107 tables, R |
| RD-0124 | 2400 mm | – | W:RD-0124, R |
| RD-191 | 1.45 m | 37:1; 310.7 s | W:RD-191, R |
| YF-100 | 1.338 m | 35; 300 s | W:YF-100, R |
| YF-77 | 1.5 m | 49; 316.7 s | W:YF-77, R |
| YF-130 | "~3–3.3 m" | – | W:YF-130, R |
| YF-20 (YF-24 redirects here) | 0.84 m | 12.69; 259 s | W:YF-20, R |
| TQ-12 | 1.5 m | 45; 284.5 s | W:TQ-12, R |
| Vulcain 2 / 2.1 | 2.09 / 2.5 m | 58.2:1 / blank | W:Vulcain_(rocket_engine), R |
| Vinci | 1.84 m | 240 | W:Vinci_(rocket_engine), R |

### A3. Not found

- **Ratio or performance only:**
  - BE-4: area ratio 23.3, chamber 13.4 MPa (BYU 12109, R); 2446.5 kN sea level (ULA, R).
  - BE-3U: 445 s vacuum (R*).
  - Archimedes: 730 kN, 329 s sea level (R*).
  - LE-9: 37:1 (W:LE-9, R).
  - CE-20: 100 (W:CE-20, R).
  - Rutherford Vacuum: 343 s (EL, R).
- **Motor case diameter only, nozzle not found:** P120C 3.4 m; Zefiro 40 2.4 m; Zefiro 9 1.9 m; SRB-3 2.5 m (all Wikipedia, R).
- **Nothing readable:** Raptor Vacuum, BE-7, Reaver 1, Lightning 1, Miranda, Aeon R, RD-171MV, YF-100K, TQ-12A, TQ-15A, LE-5B-3, S200, Curie, Prometheus, Helix, Aquila.
- **Do not use:** W:LE-5 prints "diameter 4 m" for the LE-5 family, which is implausible.

## B. Measured sound beyond the earlier report

| Vehicle or event | Level (unweighted maximum unless stated) | Distance | Spectrum peak | Source |
|---|---|---|---|---|
| Saturn V, Apollo 8 | 163.5 / 155.3 / 152.0 dB | 81.5 / 183 / 366 m horizontal | 15–20 Hz | BYU 8748, SLSpwl, R |
| Saturn V, 1960s model (not measured) | 124–125 dB at the Vehicle Assembly Building; 105–110 dB in nearby towns; 113 dB at 11.2 km | – | 16 Hz octave | BYU 8748, R |
| SLS Artemis I | 127–136 dB | 1.4–5.2 km | – | BYU 11899, R |
| SLS Artemis I | 136.1 / 129 / 116.6 / 80.5 dB | 1.48 / 5.2 / 12.1 / 49.5 km | high-frequency roll-off typical of shocks | BYU 11899, 12086, R |
| Antares 230 (NG-19) | 148.3 / 144.9 / 140.6 / 141.9 / 140.6 dB | 60 / 100 / 192 / 193 / 209 m | ~30 Hz | BYU 12175, R |
| Antares 230 | sound power 191.5 ± 0.8 dB re 1 pW | – | – | BYU 12175, R |
| Firefly Alpha, first flight | ~133 dB (1 s); peak 146 dB (400 Pa) | ~300 m | – | BYU 12086, R |
| Firefly Alpha, one of four engines lost | 0.75 dB drop (predicted 1.2); pitch shift 30% (predicted 20%) | – | – | BYU 12086, R |
| Delta IV Heavy | sound power 197 dB re 1 pW | stations 0.33–19 km | 11–15 Hz | BYU 7741, R |
| Atlas V 401; Vulcan VC2 (inputs only) | 3.83 MN, 6.06 GW; 9.02 MN, 12.9 GW | – | – | BYU 12109, R |
| Shuttle booster static fire | 155 dB | ~67 m off axis, 70 m downstream | – | S |

**Predicted contours from environmental reports (not measurements):**

| Case | Value | Source |
|---|---|---|
| Starship launch, LC-39A (35 engines × 2.94 MN = 103 MN) | A-weighted 100–140 dB within ~8 miles; unweighted 120 dB at ~10 miles, 111 dB at ~22 miles; below 108 dBA beyond ~5 miles | FAA-39A, R |
| Starship ship landing | 90 dBA at ~5 miles; 108 dBA at ~1.5 miles | FAA-39A, R |
| Static fires at LC-39A | Ship: 90 dBA ~3 miles west. Booster: 90 dBA ~4.5 miles west | FAA-39A, R |
| New Glenn launch, SLC-36 | Over 130 dB within ~1.75 miles; 125–130 dB A-weighted exposure level within 1 mile; over 100 dB exposure level to ~9 miles; 115 dBA only inside the base; booms under 1 psf on land | FAA-NG (draft, Sept 2026), R |
| Falcon 9, SLC-40 | 115 dBA, 134 dB and 140 dB contours all inside base property; no distances printed in the text | FAA-F9, R |

**Not found:**
- Measured levels for Falcon Heavy. A National Academies report describes 70 sites from 0.2 to 27 km, but the site refused access (S).
- Measured levels for Electron, Atlas V 551, Delta IV Medium, Ariane 5 and 6, Vega, Soyuz, H-IIA, H3, any Long March, and New Glenn.
- Shuttle launch levels at known distances, and a Saturn V press-site measurement.
- Any Starship measurement published in 2026.
- A level at distance for a single RS-25, Raptor, BE-4 or Merlin static fire. The Stennis RS-25 paper gives only the array position, 460 ft from the stand (https://ntrs.nasa.gov/api/citations/20230002422/downloads/PhasedArray_Stennis_IJAA2023.pdf, R).

## C. Listener exposure and thresholds

| Item | Value | Source |
|---|---|---|
| OSHA permitted exposure | 90 dBA 8 h; 92/6 h; 95/4 h; 97/3 h; 100/2 h; 102/1.5 h; 105/1 h; 110/0.5 h; 115/0.25 h or less | https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.95 R* |
| OSHA impulse limit; action level | 140 dB peak; 85 dBA 8-hour average | same, R* |
| NIOSH recommended limit | 85 dBA for 8 h, halved for every 3 dB | https://www.cdc.gov/niosh/noise/prevent/understand.html R* |
| NIOSH durations (CALC, 8 h × 2^−((L−85)/3)) | 94 dBA 1 h; 100 dBA 15 min; 109 dBA 1.9 min; 115 dBA 28 s | CALC |
| Kennedy Space Center limit | 108 dBA for 2 minutes or less | FAA-39A, R |
| Structural damage claims | 1 per 1,000 households at 111 dB; 1 per 100 at 120 dB (Guest and Slone 1972, static tests) | FAA-F9, FAA-NG, R |
| Structural damage | "Improbable below 140 dB"; none expected below 134 dB; over 130 dB for more than 1 s "potentially damaging" (1977 guideline) | FAA-F9, FAA-NG, R |
| Boom audibility | 0.2 psf heard if expected; 0.5 psf noticed; about 4 psf used as the impulsive hearing criterion | FAA-F9, R |
| 140 dB as pressure | 200 Pa = 4.18 psf | CALC |
| Boom at 2 psf ("low threshold for glass breakage") | Windows 1 in 10,000 to 1 in 1,000,000; plaster 1 in 1,000 to 1 in 10,000; walls under 1 in 1,000,000 | FAA-39A, R |
| Boom at 4 psf | Windows 1 in 100 to 1 in 1,000; plaster the same | FAA-39A, R |
| Boom, general | Sound structures undamaged up to 11 psf; rare minor damage at 2–5 psf | FAA-39A, R |

**Viewing distances.** SLS gave 129 dB at 5.2 km and 136 dB at about 1.5 km (above). Falcon 9 and Starship have only the figures in the earlier report: 113–117 dB at 8.45 km, and 131.4 dB at 5 km. I found no published level for a named public viewing point.

## D. Payload acoustics and water

| Vehicle | Level inside fairing | Source |
|---|---|---|
| Ariane 6 | 139.5 dB overall (20–2828 Hz) | A6, R |
| Electron | 122.9 dB overall, maximum predicted | EL, R |
| Vulcan | Curves in figures only (95% probability, 50% fill); no number in the text | ULA, R |
| Falcon 9 / Falcon Heavy / Starship | 131.3 dB (Cape), 131.4 dB (Vandenberg) / 135.2 dB / 137.7 dB | S; SpaceX site returned "not found" |
| New Glenn | "Exceeding 138 dB" (news report of a lander test) | S |
| Long March, Neutron | Not found | – |

| Water system | Reduction | Source |
|---|---|---|
| Shuttle pad | 4 dB overall at water flow 200% of propellant flow; 8 dB at 500% (Himelblau 2001) | BYU 4678, R |
| Ares I scale model, above-deck water at 3.5× propellant flow | 5 dB overall; 5–6 dB at 20–200 Hz; 3 dB at 250–2000 Hz; no gain at 4.5× | ASMAT, R |
| General | 3–5 dB typical | S |

## E. Engines that sound different

| Type | Published fact | Source |
|---|---|---|
| Solid boosters | Slightly underexpanded at sea level, where liquid engines are overexpanded. Loudest angle 60–65°. Crackle comes from shocks in the waveform. | BYU 4678, SLSpwl, R |
| Solid boosters: exhaust speed | About 2.47 km/s, **lower** than Merlin's 2.98 km/s. The assumption of a faster solid exhaust is wrong. | BYU 12109, 12208, R |
| Hydrogen | RS-25 sea-level exhaust 3.59 km/s (CALC). Delta IV Heavy peak 11–15 Hz. | W:RS-25; BYU 7741, R |
| Methane | Raptor 3 3.43 km/s (CALC). BE-4 340 s, not labelled sea level or vacuum (R*). | W:SpaceX_Raptor, W:BE-4 |
| Small electric-pump engines | Nine Rutherfords: Deff = 0.25·√9 = 0.75 m; peak = Sr·Ue/Deff = 41–81 Hz for Sr 0.01–0.02 (CALC). No measurement to check against. | CALC |
| Engine count | Losing one of four engines raised pitch 30% (Firefly Alpha, above). | BYU 12086, R |
| Lift-off transient | Falcon 9 ignition overpressure peaks at 2–3 Hz. SLS flame trench is directional until T+5 s (one station ~15 dB higher). Shuttle vibration peaks 5 s after lift-off at ~90 m altitude. | BYU 12208, SLSpwl, BYU 4678, R |
| Pulsed thrusters | Shuttle: primary 870 lbf, vernier 24 lbf, minimum pulse 0.08 s (S). That gives at most 12.5 pulses per second (CALC). | S |
| Mars | Perseverance's landing microphone "did not collect usable data during the descent". First surface sound 20 Feb 2021. | https://www.jpl.nasa.gov/news/nasas-mars-perseverance-rover-provides-front-row-seat-to-landing-first-audio-recording-of-red-planet R* |

**Not found:** Draco and Starship thruster pulse rates; engine start and shutdown durations; stage-separation and pyrotechnic-bolt sound; aerospike; any measured or modelled sound of a rocket landing in Mars air.

## Contradictions

- **RS-25:** the same encyclopedia page gives 69:1 in text and 78:1 in the infobox. Its printed throat and exit give 77.5 (CALC). Exit 90.7 in against "diameter 96 in".
- **F-1:** 3.76 m (BYU) against 12.2 ft = 3.72 m (encyclopedia).
- **Delta IV Heavy:** 197 dB and 11–15 Hz (BYU 7741) against 191–194 dB and ~30 Hz in the earlier report (BYU 12209).
- **Vulcain 2.1:** 2.5 m (encyclopedia infobox) against 2.1 m nozzle outlet (a product listing, S).
- **Raptor thrust:** the FAA model uses 2.94 MN per engine; SpaceX gives 250 tf = 2.45 MN for Raptor 3 (R*).
- **BE-4 thrust:** 2446.5 kN (ULA) against 2,460 kN and 2,850 kN "improved" (encyclopedia, R*).
- **Electron fairing level** is 9–17 dB below the other vehicles. It is printed so.

## F. Could not be read

- SpaceX Falcon and Starship user's guides (server refused).
- National Academies report 25834 (bot protection).
- Wallops noise appendix, Stennis environmental document and Long March 3C manual (no text returned).
- Shuttle reaction-control reference (empty page).
- Neutron guide (no extractable text).
- Encyclopedia pages for BE-4, BE-3, Archimedes and LE-9 were read only through the fetch tool or partly, because of rate limits.
- Full vehicle table of the 2022 launch-noise review (BYU 4678). My search of its text found no far-field levels for the Shuttle, Ariane, H-II, Soyuz or Long March.

No file under /home/user/Cortexa was created or changed. The tools saved one fetched PDF and one command log in their own temporary folders.
