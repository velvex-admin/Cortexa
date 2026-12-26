# Lift off wind starship: what could be read on 26 December 2026

A research report made for versions 2.13.0 and later. It is no evidence by itself: a figure enters the register only from a page that was opened and read (D-80).

**Marks.** READ = I opened the page or PDF. READ-graph = I read the value off a plotted curve, so ±2–5 %. SEARCH = seen only in a search summary; do not register it. MY SUM = my own arithmetic.
Files and extracted text are in (a temporary folder) Nothing in the repository was changed.

## PART 1

### Sources
- **S8**: AS-503 flight evaluation, ntrs.nasa.gov/api/citations/19690015314/downloads/19690015314.pdf
- **S11**: AS-506, ibiblio.org/apollo/Documents/lvfea-AS506-Apollo11.pdf
- **S15**: AS-510, …/19730025086/downloads/19730025086.pdf
- **S17**: AS-512, …/19730025089/downloads/19730025089.pdf
- **SK**: SA-513, …/19730025115/downloads/19730025115.pdf

("…" = ntrs.nasa.gov/api/citations)

### a) Lift-off beside the tower (all READ)

**S8, p. 11-3/11-4**
- "wind blowing away from the tower resulted in a clearance of 11.0 meters (36 ft) between S-IC fin tip A and the top of the tower".
- "Center engine translation was a maximum of 12 meters (39.4 ft) south and 8 meters (26.2 ft) east", during the first 240 m.
- Less than 25 % of the available clearance was used.
- Wind from the north, 5.1 m/s at 18.3 m. Lateral motion was 1.9 cm at 61 cm of rise.
- Table 11-1, available / actual clearance: fin tip to swing arms 862.79 / 650 cm; engine bell to holddown post 85.1 / 74.9 cm; thrust structure 8.26 / 7.1 cm.

**S8, Fig. 11-3 (READ-graph).** Fin tip A, positive = towards the tower. The tower face is at about +10 to 11 m and its top at about 113 m.

| Height m | 0 | 40 | 80 | 120 | 160 | 200 | 240 |
|---|---|---|---|---|---|---|---|
| Range time s | 0.33 | 6.1 | 8.3 | 9.0* | 11.4 | 12.7 | 13.2 |
| Fin tip m | 0 | +2 | +1 | −2 | −5 | −8 | −10 |

*The printed 9.0 s does not fit a smooth climb; about 10 s would. Treat it as a misprint. Above the camera data the curve is marked "extrapolated".

**Yaw manoeuvre away from the tower**

| Flight | Start–end s | Largest average engine angle in it |
|---|---|---|
| AS-503 | 1.76–9.72 | −0.5° at 3.1 s |
| AS-506 | from 1.7 | −0.44° at 3.2 s |
| AS-510 | to 9.7 | −0.61° at 3.2 s |
| AS-512 | 1.7–9.7 | −0.73° at 3.2 s |

- **AS-506:** there was no camera data. "simulations with flight data show that less than 15 percent of the available clearance was used". Wind 3.3 m/s from the south.
- **AS-510 and AS-512:** I found no measured clearance in metres.
- **Artemis I** (…/20250000509, READ): the clearance curves are published with the axis numbers removed, so there are no metres. Times: "liftoff" about T+1 s, tower cleared about T+8 s, lightning wires cleared T+10 s. SLS steers attitude only, not distance ("not permitted to perform distance keeping"). The simulation rose more slowly than the flight.
- **Shuttle twang/drift:** no amplitude found. A Flight International article (READ, flightglobal.com/dynamic-overshoot/11898.article) says a 2.5 s lift-off delay was added in 1980 "to give the vehicle time to rebound", with lift-off at T+6.332 s.

### b) Ground-wind limits

| Rocket | Limit | Height | Mark |
|---|---|---|---|
| Falcon 9 crew | sustained 30 mph | 162 ft | READ, nasa.gov/wp-content/uploads/2021/07/falcon9_crewdragon_launch_weather_criteria_fact_sheet.pdf |
| SLS Artemis I | peak 29 to 39 kt | 132.5 to 457.5 ft | READ, nasa.gov/wp-content/uploads/2022/03/artemis_i_weather_criteria_fact_sheet_0.pdf |
| Atlas V (MSL) | 33 kt (38 mph) | "at the launch pad" | READ, www3.nasa.gov/centers/kennedy/pdf/633165main_atlas-5-weather.pdf |
| Shuttle | peak 19–34 kt by direction | 60 ft | READ, …633165main_weather-rules-march2011.pdf |
| Saturn V | no launch rule found; design 3-sigma wind 19.55 m/s (38 kt) | 161.5 m | READ, S15 T10-2, S17 T10-1, SK T9-1 |

- **Contradiction:** other pages give 35 mph or 30 kt for Falcon 9 (SEARCH). Use the NASA sheet.
- **Not found:** Ariane 5/6 and Soyuz (a text search of the manuals found no wind limit) and Starship.

### c) Greatest engine swivel

| Engine | Angle | Mark |
|---|---|---|
| F-1 | "+5.0 degrees square pattern", 5°/s; S-IC-13 text: 5° 9′ | READ, SA-504 Flight Manual (ibiblio.org/apollo/Documents/Saturn_V_Flight_Manual_SA_504.pdf); SK p. B-1 |
| J-2 | ±7°, 8°/s | READ, same manual |
| RS-25 (Shuttle) | ±10.5° / ±8.5°, 10°/s | READ, TM-78309, …/19810002597 |
| Shuttle SRB | ±5.0°, 5°/s | READ, same |
| RD-180 | 8° | READ, lpre.de/energomash/RD-180 |
| RD-191 | 8° | READ, Wikipedia only |
| BE-4 | ±5° | READ, Wikipedia only |
| Raptor | 15° in two axes | READ, everydayastronaut.com/spacex-raptor-engine-comparison (secondary) |
| Merlin 1D | 5° (first stage) | READ, same page (secondary) |
| Vulcain | ±6° | SEARCH (AIAA guide, page blocked) |

- **Contradictions for RS-25:** Everyday Astronaut says 12.5°, a NASA talk says ±11° (SEARCH), and shuttle documents say 10.5° in both axes (SEARCH).
- **Not found:** P120C, YF-100, LE-9, RS-68.

**Used in flight, in the region of greatest dynamic pressure (READ)**

| Flight | Average engine pitch / yaw ° | Angle of attack pitch / yaw ° | Peak wind |
|---|---|---|---|
| AS-503 | whole S-IC burn only: −0.5 (at 112.8 s) / −0.5 (at 3.1 s) | 2.0 / 2.5 | 34.8 m/s |
| AS-506 | 0.2 / 0.3 | 1.6 / 1.4 | 9.6 |
| AS-510 | 0.54 / 0.26 | 2.63 / 1.34 | 18.6 |
| AS-512 (December) | 0.38 / 0.58 | 2.23 / 4.45 | 45.1 |
| SA-513 | −0.34 / 0.39 | −2.02 / 1.96 | 34.4 |

S17 calls 12 % of the available yaw deflection used "near the 99 percentile" December yaw wind (29.7 m/s).

### d) Balance in the wind, Saturn V

**Greatest dynamic pressure (READ)**
- AS-503: 78.90 s, 3.720 N/cm², 13.43 km. Mach 1 at 61.48 s.
- AS-510: 82.0 s, 3.68 N/cm², 13.7 km.
- Mach at that moment, AS-503: about 1.8 (READ-graph, Fig. 4-5).

**Wind-tunnel data, TM X-53770, Fig. 22a (READ-graph), …/19690009748.** Reference diameter 10.06 m. Centre of pressure in calibres forward of station 100 in (the engine gimbal).

| Mach | 0.5 | 0.9 | 1.2 | 1.5 | 2 | 3 | 4 | 5 | 7.8 |
|---|---|---|---|---|---|---|---|---|---|
| Normal-force slope per degree | 0.083 | 0.101 | 0.093 | 0.082 | 0.077 | 0.074 | 0.071 | 0.069 | 0.078 |
| Centre of pressure, calibres | 3.35 | 2.75 | 3.3 | 3.95 | 4.35 | 4.4 | 4.3 | 4.4 | 5.3 |

Design error bands: ±6 % on the coefficient, ±0.2 calibre on the centre of pressure.

**Mass data, AS-503, Fig. 21-1 (READ-graph)**

| Range time s | 0 | 40 | 80 | 120 | 150 |
|---|---|---|---|---|---|
| Mass, 10⁶ kg | 2.83 | 2.28 | 1.74 | 1.20 | 0.80 |
| Centre of mass, calibres from station 2.50 m | 2.7 | 2.75 | 3.05 | 3.6 | 4.3 |
| Pitch inertia, 10⁶ kg·m² | 890 | 815 | 725 | 600 | 450 |

**AS-510, Table 16-10 (READ, exact)**

| Event | Mass kg | Centre of mass m | Pitch inertia | Roll inertia |
|---|---|---|---|---|
| Holddown release | 2,902,833 | 30.452 | 890.4 (poorly legible) | 3.629 |
| Outboard cutoff | 832,551 | 46.993 | 438.331 | 3.612 |

Inertia in 10⁶ kg·m².

- **Independent check:** TN D-5869, Fig. 6 (ibiblio.org/apollo/Documents/tn_d-5869_1970023342.pdf, READ): "unstable except for a short period of time around the 60th flight second".
- **Axial coefficient** (S8, Fig. 20-2): peaks at 0.56 near Mach 1.2, about 0.43 at Mach 2.
- **MY SUM:** AS-510 with 2.63°, slope 0.08, arm 1.1 calibre, and four outboard engines at the rated 1,522,000 lbf gives a steady swivel of about 0.47°. Measured 0.54°. The data set is consistent.
- **Warning:** the flight reports say flight stability could not be derived (angles too small). The coefficients are wind-tunnel values.

### e) NASA wind standard, TM-2008-215633 (…/20090022159, READ)

**Classic gust, eq. 2.73–2.74**
- u = (A/2){1−cos[π(H−Hb)/30]} over the first 30 m, then a plateau at A, then a mirror-image fall. Total thickness 60–300 m.
- A = 6 m/s below 300 m; (3/700)(Hb−300)+6 from 300 to 1000 m; 9 m/s above 1000 m.
- Multiply by 0.85 when combined with wind shear.

**Ground profile, eq. 2.1–2.2**
- u(z) = u18.3 (z/18.3)^k, with k = c·u18.3^(−3/4).
- c has mean 0.52 and standard deviation 0.36. Use mean + 3σ for design. Valid below 150 m, Kennedy only.

**Gust factor, 10 min, at u18.3 = 10.3 m/s:** 1.575 at 18.3 m, 1.437 at 61 m, 1.355 at 152 m (Table 2-25).

**Peak wind for a 1-h exposure, worst month and hour (Table 2-2)**

| Risk | 10 m | 18.3 m | 61 m | 152.4 m |
|---|---|---|---|---|
| 10 % | 13.9 | 15.7 | 20.0 | 24.1 m/s |
| 5 % | 15.8 | 17.7 | 22.1 | 26.2 |
| 1 % | 20.3 | 22.3 | 26.9 | 31.0 |

December surface peak winds at Kennedy: I found no separate table, only the worst-month envelope. HDBK-1001A did not download.

## PART 2

### a) Ship

**Best source: DLR paper, Herberhold et al., CEAS Space Journal 2025 (elib.dlr.de/214509/1/s12567-025-00625-8.pdf, READ).** It reconstructs Flight 4 only.
- Entry at 111 km, 7411 m/s, path angle −1.05°. Levels out at 68 km. Greatest deceleration 15 m/s² at 30 km.
- Angle of attack: best fit is 70°, lowered to 55°, then 90° below 20 km. These are fitted, not measured.
- "below 1 km altitude at a velocity of 100 m/s, it reorients"; three engines relight.
- Dry mass 118 t (V1) and 126 t (V2), both models. For deorbit plus landing burn 20 t is reserved, plus 36 t reserves and residuals.
- Reference area 63.82 m².

Trimmed coefficients (Fig. 9, READ-graph, surface-inclination method, not CFD):

| Angle | Lift, Mach 4 / 24 | Drag, Mach 4 / 24 |
|---|---|---|
| 50° | 4.0 / 3.0 | 5.6 / 4.75 |
| 60° | 3.7 / 2.9 | 7.35 / 6.3 |
| 70° | 2.7 / 1.9 | 8.8 / 6.9 |
| 90° | −0.4 / −0.5 | 9.65 / 8.1 |

An earlier DLR paper (elib.dlr.de/196379, READ) uses 70°, lift/drag about 0.3, ballistic coefficient 510 kg/m². A forum post gives drag 8.5–10.4 at 60–70° (SEARCH; higher than DLR).

**Flown positions, Flights 13 and 15** (stardash.live/data/flight13-derived.csv and flight15-derived.csv, READ). This is SpaceX's public tracker feed, recorded by a fan site. The feed's own speed field is zero, so speed is derived from position. Sampled every 10 s and 30 s.

| Flight 13 time | Altitude km | Speed relative to Earth m/s |
|---|---|---|
| 47:20 | 83.2 | 7423 |
| 49:50 | 70.1 | 7187 |
| 52:20 | 65.8 | 6444 |
| 55:40 | 60.3 | 5468 |
| 58:10 | 52.1 | 4034 |
| 59:50 | 43.3 | 2723 |
| 61:30 | 34.3 | 1358 |
| 62:20 | 27.4 | 737 |
| 63:00 | 18.4 | 268 |
| 63:40 | 11.2 | 177 |
| 64:20 | 5.5 | 128 |
| 64:50 | 2.11 | 109 |
| 65:00 | 1.07 | 99 |

- **Flight 15 (from orbit, caught):** 100.0 km 7476 m/s; 80.98 km 7374; 69.7 km 6785; 59.1 km 5267; 48.8 km 3499; 39.2 km 1946; 29.3 km 849; 17.2 km 249; 7.8 km 140; 4.1 km 113.
- Largest speed loss about 1.6 g (Flight 13), 1.35 g (Flight 15).
- **MY SUM:** Flight 13 at 2.1 km gives mass/(drag coefficient × area) of about 580 kg/m² falling sideways, ignoring wind.

**Event times (READ, Wikipedia; mostly SpaceX's pre-flight schedule, not measured)**

| Flight | Entry | Flip | Burn start | 3→2 engines | 2→1 | Touchdown |
|---|---|---|---|---|---|---|
| 4 | 44:54 | 65:36 | 65:39 | – | – | 65:56 |
| 5 | 48:03 | 65:15 | 65:20 | – | – | 65:40 |
| 11 | 47:43 | 66:00 | 65:58 | 66:09 | – | 66:25 |
| 13 | 47:30 | 65:03 | 65:01 | 65:12 | 65:19 | 65:21 |

The burn therefore lasts about 17–27 s. Ship catches: Flights 15 and 16 (Wikipedia, READ).

**Not found:** measured time of peak heating, ship's actual entry mass, Block 3 dry mass, landing propellant from SpaceX. No peer-reviewed CFD coefficients at 60–70° found.

### b) Super Heavy (DLR paper, READ, Flights 2–4)
- All but three engines cut about 160 s; hot staging 6–8 s later at 1520–1590 m/s and 71–74 km.
- It turns 150° in 15 s, 13 engines burn, and they stop 1 min after separation.
- Highest point 110 km. Fastest 1200 m/s (Flight 3) and 1240 m/s (Flight 4) at 25 km. Drag peaks above 50 m/s².
- 13 engines relight below 2 km, still transonic, again above 50 m/s², down to about 60 m/s; then three engines.
- Speed just before relight is not stated in the text; see Fig. 11.
- Return propellant 265 t (calculated, return to site). Dry mass 311 t (V1) and 319 t (V2), models; Wikipedia says 275 t.
- Zero-lift drag, engines first (Fig. 6, READ-graph): 0.55 subsonic, 1.5 near Mach 2, 1.38 near Mach 8. The authors needed 25° angle of attack to match the braking, so drag may be underestimated. Peak dynamic pressure in the simulation was 150 kPa.
- The paper's "vertical velocities of 500 m/s towards the launch site" is evidently a slip for horizontal.
- Landing burn: Flight 4 7:09–7:24 (12 of 13 lit); Flight 5 6:30–6:54, caught.
- Catches found: Flights 5, 7 (SEARCH), 8 and 16. Flights 12 and 13 hit the water after failed landing burns.
- Contradiction on Flight 15's booster: "splashdown successfully" (Wikipedia) against "lost" (space.com, SEARCH).

### c) Falcon 9-like first stage descending
DLR RFZ model, "based on the SpaceX Falcon 9", engines first, planar fins not grid fins, CFD (elib.dlr.de/204233, Table 2, READ):

| Mach | 0.75 | 0.85 | 0.95 | 1.05 | 1.15 | 1.25 | 1.35 | 1.45 |
|---|---|---|---|---|---|---|---|---|
| Total drag coefficient | 1.014 | 1.063 | 1.178 | 1.502 | 1.616 | 1.664 | 1.699 | 1.725 |
| of which fins | 0.048 | 0.051 | 0.100 | 0.174 | 0.179 | 0.175 | 0.167 | 0.157 |

I found no reference area stated. A finer simulation differed by 14.4 % at Mach 0.85. No measured Falcon 9 value found.

### d) Heating

**Correlations**
- **Sutton–Graves original (TR R-376, …/19720003329, Table III, READ):** heat-transfer coefficient K (enthalpy form): air 0.1113; CO₂ 0.1210; 85 % CO₂/15 % N₂ 0.1173. No listed mixture matches Mars exactly; pure CO₂ and 85/15 bracket it.
- **Speed form for Earth (arxiv.org/pdf/2611.16291, READ):** q = 1.7415×10⁻⁴ √(ρ/Rn) V³ (SI). The authors' Detra–Kemp–Riddell formula gives 18 % more.
- **Mars speed-form constant:** not found.
- **Tauber–Sutton for air (same paper, second-hand, READ):** q = 4.736×10⁴ Rn^a ρ^1.22 f(V) W/cm², a = min(1.072×10⁶ V^−1.88 ρ^−0.325, 1).
  - f: 9.0 km/s 1.5; 9.5 → 9.7; 10 → 35; 10.5 → 81; 11 → 151; 11.5 → 238; 12 → 359; 13 → 660; 14 → 1065; 16 → 2040.
  - Valid for 10–16 km/s and radius 0.3–3 m. The Mars version was not found.

**Values to compare with**

| Flight | Value | Kind |
|---|---|---|
| Apollo 4 | radiometer peak about 24–27 W/cm²·sr; prediction about 30 | measured, READ-graph |
| Apollo 4 | cold-wall convective peak 214 Btu/ft²s (243 W/cm²) at 30,040 s, 185,985 ft, 32,146 ft/s | calculated, READ |
| Apollo 4 | total radiative peak about 190 Btu/ft²s (216 W/cm²) | calculated, READ-graph |
| Shuttle, belly x/L 0.026 | STS-2 about 18, STS-3 18.5, STS-5 20 Btu/ft²s (20 / 21 / 23 W/cm²) | from flight thermocouples, READ-graph |
| Shuttle, 1-ft reference sphere | about 65 / 67 / 61 Btu/ft²s | calculated from flown path, READ-graph |
| Mars 2020, stagnation plug MTH01 | 30.4 W/cm² (28.6–32.6) | from flight thermocouples, READ |
| Mars 2020, hottest plug MTH02 | 68.4 W/cm² (59.1–78.8), turbulent | same |

- Apollo 4: TM X-58091, …/19720017314. It includes a full altitude–speed–density table (Table I), good for a direct test.
- Shuttle: Columbia vol. 3, …/19830024568.
- Mars 2020: …/20210024562 Table 5; region named in …/20220007618.
- **Orion EFT-1 and Artemis I:** no peak W/cm² found in the NASA papers opened.

## Cautions
1. No register entry should rest on a SEARCH line, and the Wikipedia/Everyday Astronaut angles are secondary.
2. READ-graph values should be redigitised if tighter than about 3 % is needed.
3. The StarDash files are a third-party recording ("redistributed as recorded", no warranty). Keep them out of the repository.
