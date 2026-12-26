# Lunar orbits and orion entry: what could be read on 26 December 2026

A research report made for versions 2.13.0 and later. It is no evidence by itself: a figure enters the register only from a page that was opened and read (D-80).

All downloads are in (a temporary folder) No repository file was changed by me.
Marks: READ = seen on the page or in the PDF. PLOT = I read it off a figure (approximate). SEARCH = search summary only. DERIVED = my own calculation, not a published figure.

**Two findings that change the plan**
1. **NRHO is dropped for the first landings.** NASA, 23 Oct 2026 (READ): "the Artemis landers and Orion will no longer rendezvous in a near-rectilinear halo orbit around the Moon and instead meet up in an orbit that differs for each partner".
2. **Artemis II did not fly the Artemis I skip.** A NASA abstract says "Artemis II flew a modified trajectory without the skip entry" (READ, ntrs 20260006849). Artemis I is the only full skip flight to compare with.

## PART 1 – NRHO

### a) Orbit

| Quantity | Value | Source |
|---|---|---|
| Mean period | 6.562 d | White paper [1], READ |
| Perilune **radius** | 3196–3557 km, mean 3366 | [1] READ |
| Apolune **radius** | "approximately 70,000 km" | nrho.lbl [2] READ |
| 2017 baseline, **altitudes** (min/mean/max) | perilune 1458.2/1629.1/1819.6 km; apolune 68267.1/69363.0/70112.0 km; period 6.26/6.56/6.76 d | [3] Table 1, READ |
| CR3BP (three-body model) values, **altitudes** | ~1450 km × ~69500 km, ~6.56 d | [3] footnote, READ |
| Correction in the reference itself | mean 1.86 mm/s per rev | [1] READ |
| Upkeep per year | mean 0.67 m/s with perfect navigation; ~20 m/s with 100 km / 100 cm/s (3σ) errors | [4] READ |
| Upkeep per year, others | "< 5 m/s per year" [5]; 2.6 m/s average [6] | READ |

Force model of the reference [1]: Earth, Moon, Sun and Jupiter; DE430; lunar gravity GRGM660PRIM 8×8; no solar pressure. The span is 2 Jan 2020 to 11 Feb 2035.

Initial state in the rotating frame, from the JPL Three-Body Periodic Orbit API (READ, saved as jplhalo.json):

| | Row A | Row B |
|---|---|---|
| x0 | 1.0196625817475922 | 1.0198302581965100 |
| z0 | −0.18041918731575562 | −0.18054200495908329 |
| ẏ0 | −0.098059824670690757 | −0.098433062793150825 |
| Jacobi constant | 3.04890858931598 | 3.04873315634544 |
| Period (non-dimensional) | 1.4799795545729917 | 1.4821964514185084 |
| Period (DERIVED) | 6.5602 d | 6.5701 d |
| Stability index | 1.25535 | 1.26029 |

- The state is at apolune. The 9:2 orbit lies between the two rows.
- Use JPL's own constants: mass ratio 0.01215058560962404, length unit 389703.264829278 km, time unit 382981.289129055 s. The length unit is not 384400 km.
- Contradiction: a Purdue paper gives a Jacobi constant of about 3.04719, and a NASA paper a stability index of about 1.3 (both SEARCH). The cause may be different constants.

### b) CAPSTONE
- Insertion was completed 13 Nov 2022, 7:39 p.m. EST (00:39 UTC, 14 Nov). READ, nasa.gov/blogs/missions/2022/11/13/capstone-arrives-to-orbit-at-the-moon
- The burn ran 5:22:27–5:39:09 p.m. MT at ~0.44 N (SEARCH).
- Insertion dv: only "~20 m/s" (SEARCH). **No flown value was read.** The SmallSat paper that may hold it refused access (403).
- Orbit: perilune radius near 3,500 km, apolune radius near 70,000 km, ~6.5 d. READ, ntrs 20260006017
- 11 upkeep burns in 269 days and 40 revolutions. READ, ntrs 20240004138

### c) Costs

| Item | Value | Source |
|---|---|---|
| 21-day Orion mission: outbound | 5.1 d; flyby burn 178 m/s; insertion 250.5 m/s | [6] slide 5, READ |
| Same: return | 5.0 d; departure 221.5 m/s; flyby burn 190 m/s; total 840 m/s; 10.9 d stay | [6] READ |
| 60-day mission | 5.4 d out, 15.9 d back; 163.1 + 246.0 + 89.5 + 51.4 + 201.2 m/s; total 751 m/s; 37.6 d stay | [6] READ |
| Orion total capability | "around 1250 m/s" [6]; assumed 1 km/s [7] | READ |
| NRHO ↔ polar LLO, each way | 730 m/s, 0.5 d (equatorial 898 m/s) | [6] READ |
| HLS allocation | 740 m/s each way; 0.5 d coast; 0.25 d in 100 km LLO; 6.5 d on the surface | [8] READ |
| NRHO → LLO / LLO → NRHO | 0.740 / 0.850 km/s | [9] Table 4, READ |
| LLO → surface / surface → LLO | 2.180 / 1.968 km/s, both with 5% reserve | [9] Table 4, READ |
| Descent orbit insertion | 19.4 m/s | [10] READ |
| Surface stay from NRHO | average ~5.6 d [5]; "approximately 6 days" [11]; 6.5 d [8] | READ |
| Total mission via NRHO | ~25–34 d | [5] READ |
| Surface to Orion, abort | 0.5–2.5 d | [5] READ |

- Contradiction: FLARE [9] gives 0.850 km/s for LLO → NRHO, while [6] and [8] give 730–740.
- Error to avoid: [11] writes "3,500 km perilune **above** the lunar north pole". Every other source shows this is a radius.

### d) SPICE kernel
- **Downloaded and working.** https://naif.jpl.nasa.gov/pub/naif/misc/MORE_PROJECTS/DSG/receding_horiz_3189_1burnApo_DiffCorr_15yr.bsp
- 41,020,416 bytes, reachable with curl. sha256: 114bf4bf418237d28b8945e05d7a04d90358199f62d50f9bf14f38b13985f8ec
- Spacecraft ID is −60000. NAIF's label says the centre is Earth (399) and that there are microsecond gaps.
- DERIVED check with de442s: 840 perilunes, radius 3195.9/3368.2/3557.9 km. Apolune radius 70004.5/71101.9/71858.7 km. Mean period 6.56204 d. This matches the white paper.

### e) Orbit for Artemis IV and V (all READ)
Source: nasa.gov/missions/artemis/nasa-partners-accelerate-lander-development-for-2028-moon-missions/ (23 Oct 2026)
- **Starship:** docks with Orion "in Earth orbit", then the lander performs the trans-lunar burn "to send the combined lander and Orion stack to **low lunar orbit**".
- **Blue Moon Mark 2:** three transfer stages take it to "an **elliptical polar orbit** around the Moon", where Orion meets it.
- "neither lander provider has been assigned to a specific Artemis lunar landing mission". So the orbit for IV and V is open between these two.
- Surface time: "several days" (Starship), and two moonwalks of about two hours each on the first missions.
- Ars Technica, Oct 2026 (arstechnica.com/space/2026/10/nasa-updates-lander-plans-for-moon-landings-finally-solves-long-festering-orion-issue/), READ:
  - NASA's chart shows Orion docking about 8,500 km above the surface.
  - A low-lunar-orbit option would use an extended Centaur V. NASA itself confirms it is pursuing both ICPS and a stretched Centaur V for Artemis IV (nasa.gov/?p=1062413).
  - Ars says "high-Earth orbit" for the Starship docking; NASA says only "Earth orbit".
- No perilune, inclination or dv is published for the new orbits. The nearest NASA study is EPO/CoLA [5]: 6500 × 100 km altitude, ~9 h period, ~96 m/s upkeep per ~180 days, 1.6–5 d on the surface. Study [10] lists for it a lunar-orbit-insertion burn of 524.85 m/s on descent.

## PART 2 – Orion entry

### Artemis I
Main source: "Orion Artemis I Entry Performance", AAS 24-174 [12], READ. It is the best validation case.

| Quantity | Value |
|---|---|
| Entry interface (EI), Table 1 | 400,000 ft; lat −25.82847°; lon −120.08071° |
| | inertial speed 36062.65680 ft/s; flight-path angle −5.66367°; azimuth 4.65389° (this report first said −4.65389°; corrected after reading table 1 again) |
| | range to target 3176.65 nmi |
| EI time | 17:20:13 UTC, DERIVED from JPL Horizons; not printed |
| First dip, lowest altitude | ~198 kft at ~115 s, PLOT; **not printed** |
| Peak loads (Fig. 10a) | 1st 4.05 g, 2nd 3.89 g |
| Skip apogee | 287.4 kft (predicted 293.5); ~400 s, PLOT |
| Second entry (Final phase) | EI + 551.425 s |
| Phases after EI (s) | initial roll 1.475; energy management 83.475; up control 102.475; ballistic 256.450; terminal 882.400; cover-parachute deploy 950.125 |
| Bank reversals (s) | 115.475; 390.450; 713.425; 793.425; 827.425; 864.400 |
| Drogues | 22273.99 ft; 27.34817, −118.12188 |
| Mains | 6352.48 ft; 27.35166, −118.11144 |
| Splashdown | 27.34852, −118.10181; miss 2 nmi |
| Splashdown time | 17:40:30 UTC (Horizons object page, READ) |
| L/D in flight | ~0.245–0.265 hypersonic, PLOT; "roughly 5% less" than predicted |
| Air density | "roughly a 10% less dense" than the 1976 standard |

- **Skip apogee is below 400 kft:** 287.4 kft is about 87.6 km, so the capsule never climbed back above EI altitude.
- **Guidance (PredGuid):**
  - Initial bank command is 0°, limited to 15°, until altitude rate exceeds −700 ft/s.
  - It then runs Apollo energy management.
  - A numerical predictor-corrector finds a constant bank angle, with a 25 nmi tolerance.
  - Ballistic phase starts below 6 ft/s² drag. The Apollo final phase runs until 1000 ft/s.
  - Bank rate reaches ±15°/s.
- Flown bank, PLOT: about −90° from ~120 to 390 s, then about +90° until ~550 s. The full curve is in Fig. 12, enough to replay the flight.
- Contradiction: [13] gives 24,581 mph at EI, about 10 ft/s below Table 1.

### Artemis II

| Quantity | Value | Source |
|---|---|---|
| EI | 10 Apr 2026, 7:53 p.m. EDT; 400,000 ft; "about 1,956 statute miles from the splashdown site" | [14] READ |
| Drogues / mains | 23,400 ft, 8:03 p.m. / 5,400 ft, 8:04 p.m. | [14] READ |
| Splashdown | 8:07 p.m. EDT | [14] READ |
| Peak load | about 3.9 g, **pre-flight** | NBC DFW, READ |
| Speed | "within one mile-per-hour of predictions"; no number given | [15] READ |
| EI state, **DERIVED** | 23:53:31 UTC; lat 18.80; lon −145.55; 36,089 ft/s; path angle −5.94°; azimuth 56.2° | Horizons −1024 |

- How I derived the EI state: the Horizons file ends about 18 s before EI, so I coasted it with J2 gravity. The same method on Artemis I gives 36,062.1 ft/s, −5.69° and −25.88° latitude, against the printed 36,062.7, −5.664° and −25.83°. Use the geocentric path angle.
- The last Artemis II file is named 20260410_0908, so it is probably a prediction made before the last burns.
- Contradictions:
  - **Skip or not:** the NASA abstract says no skip, but flight director Henfling said it "will still perform a skip", only shorter ("lofted entry", National Geographic, READ).
  - **Landing miss:** 2.9 miles [15] against 0.59 miles from the "predicted landing site" [16].
  - **Maximum speed:** Mach 35 [14] against Mach 39 [16].

### Capsule data

| Quantity | Value | Source |
|---|---|---|
| Maximum diameter | 198 in | [17] READ |
| CD, CL at Mach 25 | α 155°: ~1.23, ~0.46; α 160°: ~1.35, ~0.40; α 165°: ~1.45, ~0.33; α 170°: ~1.52, ~0.23 | [18] Fig. 1, PLOT |
| Trim angle of attack | ~162–164° | [17] Fig. 28, PLOT |
| L/D at trim | ~0.28 (Mach ~9) falling to ~0.245 (Mach 30+); ±0.035 | [17] Fig. 27, PLOT |
| Landing mass, Artemis I | 8,260 kg | Horizons page, READ |
| Landing mass, Artemis II | ~10,400 kg (Horizons, READ) against 20,500 lb ≈ 9,300 kg (NASA sheet, SEARCH; page now 404) | unresolved |

- Both databases are public only as plots; the numerical tables are not printed. Subsonic and supersonic data: ntrs 20110013645.
- **Early Orion papers assume L/D 0.30–0.35** (ntrs 20070023643). The flight does not support that. Use ~0.25–0.26.

### Heating
- Artemis II: outside temperatures "exceeding 4,000 degrees Fahrenheit" [16] READ. Press articles say about 5,000 °F.
- Cracking and char loss were a factor of ten lower than on Artemis I [16].
- **No W/cm² or J/cm² figure was found in any open source.**

## Not found
- CAPSTONE's flown insertion dv
- First-dip minimum altitude for either flight as a printed number
- Artemis II: dip altitudes, measured loads, path angle, splashdown coordinates
- Entry mass at EI for either flight
- Heat flux and heat load
- Parameters of the new Orion orbits

## Sources
- [1] ntrs.nasa.gov/api/citations/20190030294/downloads/20190030294.pdf
- [2] naif.jpl.nasa.gov/pub/naif/misc/MORE_PROJECTS/DSG/nrho.lbl
- NTRS documents, ntrs.nasa.gov/citations/ plus number: [3] 20230010734; [4] 20180006800; [5] 20220011365; [6] 20160003079 (Whitley & Martinez, slides); [7] 20250002331; [8] 20200002920; [9] 20205001817; [10] 20205004517; [11] 20240009379; [12] 20240000024; [13] 20230012789; [17] 20110013644; [18] 20160011319
- [14] nasa.gov/blogs/missions/2026/04/10/artemis-ii-flight-day-10-re-entry-live-updates/
- [15] nasa.gov/missions/artemis/nasa-on-track-for-future-missions-with-initial-artemis-ii-assessments/
- [16] nasa.gov/missions/artemis/artemis-2/rigorous-analysis-confirms-nasas-artemis-ii-heat-shield-performance/
- JPL orbits: ssd-api.jpl.nasa.gov/periodic_orbits.api?sys=earth-moon&family=halo&libr=2&branch=S&periodmin=6.5&periodmax=6.62&periodunits=d
- Horizons: ssd.jpl.nasa.gov/api/horizons.api, objects −1023 (Artemis I) and −1024 (Artemis II). Near-EI vectors are saved as a1vec.txt and a2vec.txt.
- NBC DFW: nbcdfw.com/news/national-international/artemis-ii-mission-risks/4008237/
- National Geographic: nationalgeographic.com/science/article/artemis-ii-heat-shield-nasa
