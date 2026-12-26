# 13 Aboard, the signal, standing after a landing, stones

Report of a research agent of 26 December 2026, unchanged. Only what is marked READ may enter the program.

Marks: **READ** = I opened the page or PDF. **SEARCH** = seen only in a search summary; do not register these. **CALC** = my arithmetic. Wikipedia figures are flagged as such.
Long base addresses: NTRS = https://ntrs.nasa.gov/api/citations/

## 1. Boil-off

| Item | Figure | Source |
|---|---|---|
| S-IVB, Apollo 11 | LH2 vented in parking orbit 966 kg, boiled off 1081 kg. Vent open 758.5–9320.4 s, so about 454 kg/h CALC | READ AS-506 evaluation report (MPR-SAT-FE-69-9) §7.5, local copy lift/as506.txt; web address not found |
| Apollo 15 | vented 2293 lbm, boiled 2513 lbm; vent 753.9–9667.1 s; about 460 kg/h CALC | READ NTRS 19730025086 |
| Apollo 16 | vented 1803 lbm, boiled 2183 lbm; LOX about 20 lbm | READ NTRS 19730025090 |
| Apollo 17 | vented 2195 lbm, boiled 2405 lbm; LOX about 10 lbm; vent 761.8–11,020.8 s; LH2 32,675 lbm at first cutoff (Table 7-3). About 383 kg/h, or 7.4 % of that LH2 in 2.85 h, CALC | READ NTRS 19730025089 |
| Centaur on Titan IV (TC-15 / TC-11), 3-layer insulation | LO2 1.5 / 1.0 %/day; LH2 4.1 / 5.1 %/day; whole stage 2.0 / 1.6 %/day, of full tanks | READ ULA AIAA 2007-5845, Tables 2–4, https://www.ulalaunch.com/docs/default-source/upper-stages/centaur-upperstage-applicability-for-several-day-mission-durations-with-minor-insulation-modifications-2007-5845.pdf |
| Other Centaur flights, LO2 | 1.8–2.6 %/day (coasts 58–86 min) | READ same, Table 2 |
| Centaur with 20–25 more layers (projection) | LO2 0.8, LH2 2.5, whole stage 1.1 %/day | READ same, Table 5 |
| Proposed Centaur-based LO2 depot | "less than 0.1%" of tank volume per day (design claim) | READ NTRS 20130010201 |
| Starship lander | "can loiter up to 100 days"; "more than 10" tankers; one every 6 days. No boil-off rate given | READ NASA OIG IG-26-004, https://oig.nasa.gov/wp-content/uploads/2026/03/final-report-ig-26-004-nasas-management-of-the-human-landing-system-contracts.pdf |
| Blue Origin | "holding, with proto-flight hardware, 90 and 20 Kelvin in lab environments" (Oct 2025). Ground only, no rate | READ https://spaceflightnow.com/2025/10/28/blue-origin-details-lunar-exploration-progress-amid-artemis-3-contract-shakeup/ |
| Centaur V | up to 12 h in orbit; no percentage | SEARCH |

- The Centaur rates are heat flow divided by latent heat. The paper says the LO2 tank was not actually vented on those flights.
- **Not found:** ICPS, Ariane ESC-A/Vinci, any official Starship rate, and any passive methane rate in %/day. Leave these empty.

## 2. Radiation

**Artemis I** (Nature 634, 48; READ https://pmc.ncbi.nlm.nih.gov/articles/PMC11446838/; Extended Data Table 1 read as an image from https://www.osti.gov/pages/servlets/purl/2447574)

| Sensor | Inner belt | Outer belt | Cosmic rays | Whole mission |
|---|---|---|---|---|
| HPU (most shielded, 45 g/cm²) | 1.45 mGy / 1.80 mSv | 0.08 / 0.12 | 10.75 / 24.7 | 12.28 / 26.7 |
| HSU1 (storm shelter) | 1.49 / 1.88 | 0.08 / 0.13 | 10.32 / 27.1 | 11.90 / 29.2 |
| HSU2 (cabin, 25 g/cm²) | 3.13 / 3.94 | 0.13 / 0.18 | 10.21 / 31.2 | 13.47 / 35.4 |

- Peak inner-belt rate: 134 µGy/min in the shelter, 287 µGy/min in the cabin. Inner belt 07:12–07:42 UTC, outer belt 08:45–10:45 UTC.
- Deep space: 0.96–1.24 mSv/day over 25 days, so about 0.41–0.43 mGy/day CALC.
- Turning the ship 90° halved the belt dose rate. The Moon blocked about a third of cosmic rays at close approach.
- Same paper, Table 2, all scaled to December 2022 (mSv/day): ISS 0.68; lunar surface 0.81; low lunar orbit 1.55; Mars transit 1.58; Mars surface 0.65.

| Item | Figure | Source |
|---|---|---|
| Curiosity, cruise | 1.84 ± 0.30 mSv/day; 0.48 ± 0.08 mGy/day; Q 3.82. **Your figure is verified** | READ Hassler Table 1, https://authors.library.caltech.edu/42648/1/RAD_Surface_Results_paper_SCIENCE_12nov13_FINAL.pdf |
| Mars surface (2012–13) | 0.64 ± 0.12 mSv/day; 0.21 ± 0.04 mGy/day | READ same |
| Solar events in cruise | 1.2–19.5 mSv each (5 events) | READ same, Table 2 |
| Chang'e-4 | 13.2 ± 1 µGy/h in silicon; 1369 µSv/day. ISS at the same time 731 µSv/day | READ https://pmc.ncbi.nlm.nih.gov/articles/PMC7518862/ |
| Career limit | below 600 mSv, all ages and sexes [V1 4030] | READ https://www.nasa.gov/wp-content/uploads/2023/03/radiation-protection-technical-brief-ochmo.pdf |
| Solar event limit | below 250 mSv, reference = sum of October 1989 events [V1 4031] | READ same |
| Large solar event in a capsule | 210–259 mSv; 65–68 after stowage optimised at launch; 73–83 on return | READ same, p. 8 |
| Orion shelter design limit | at most 150 mSv | READ Nature paper |
| August 1972 event in the Apollo CM (estimate) | 360 rad skin, 35 rad blood-forming organs | READ https://www.nasa.gov/wp-content/uploads/static/history/SP-368/s2ch3.htm |

**Apollo mean skin dose, rad** (READ, same SP-368 page, Table 2; 1 rad = 10 mGy): A7 0.16, A8 0.16, A9 0.20, A10 0.48, A11 0.18, A12 0.58, A13 0.24, A14 1.14, A15 0.30, A16 0.51, A17 0.55. Individuals ±20 %. Organs about 40 % lower.

**Artemis II:** no official figure found. "About 12 mSv" comes from one weak news site (SEARCH; page did not open). Do not use it.

**Contradictions**
- Lunar surface 1.369 (measured 2019, solar minimum) against 0.81 (scaled to 2022). Both are valid for their dates.
- Mars cruise 1.84 against 1.58, same reason.
- NTRS 20250006168 Table 1 prints "mSv/yr" where only mSv/day makes sense. Do not copy it.

## 3. Supplies and endurance

NASA/TP-2015-218570/REV2, February 2022, Table 3-31 (READ NTRS 20210024855/downloads/BVAD_2.15.22-final.pdf), 82 kg person, kg per person-day:

| O2 | CO2 out | Dry food | Water in food | Drinking water | Urine water | Breath and sweat | Faecal water |
|---|---|---|---|---|---|---|---|
| 0.895 | 1.085 | 0.800 | 0.760 | 3.217 | 1.420 | 2.946 | 0.101 |

- Metabolic water is 0.490.
- Lower–upper range (Table 4-1): O2 0.61–1.08; CO2 0.74–1.31.
- ISS food with packaging: 2.39, up from 1.83.

| Craft | Free flight | Source |
|---|---|---|
| Orion | 4 crew, up to 21 days (84 person-days CALC) | READ https://www.nasa.gov/humans-in-space/orion-spacecraft/orion-overview/ |
| Crew Dragon | "approximately five days", 4 crew, "20 person-days" | READ ICES-2020-333, https://web.mit.edu/2.70/Reading%20Materials/SpaceX%20Dragon%20capsule%20ICES-2020-333.pdf |
| Soyuz MS | up to 5 days | READ http://www.russianspaceweb.com/soyuz-ms.html; Wikipedia says about 30 person-days |
| Shenzhou | 3 crew, 7 days ("可自主飞行7天") | READ https://www.cmse.gov.cn/art/2015/9/9/art_944_20614.html |
| Mengzhou | 21 days design life | READ, Wikipedia only |
| Starliner | 60 hours | READ, Wikipedia only (cites AIAA 2011-7101) |
| Apollo CSM | 14 days | SEARCH |
| Extended LM | up to 75 h on the Moon | READ, Wikipedia only |
| HLS | surface expedition "about 6.5 days" | READ NTRS 20230012221 |

**Contradiction:** Wikipedia gives Dragon 10 days, from a 2009 DragonLab sheet. The engineering paper is the better source.

## 4. Communication

**DSN** (READ 810-005 module 301 Rev M, 2020, https://deepspace.jpl.nasa.gov/dsndocs/810-005/301/301M.pdf)
- Generic elevation limits: receive 6.0°, low-power transmit 10.0°, high-power transmit 13.5°.
- DSS-43 above 20 kW: 17.4°. Near-overhead tracking ends at about 89–89.7°.
- Positions (Table 5, east longitude; sign printed only on the degrees):

| Station | Latitude | Longitude | Height |
|---|---|---|---|
| DSS-14 | 35°25′33.243″ | 243°06′37.662″ | 1001.390 m |
| DSS-43 | −35°24′08.727″ | 148°58′52.562″ | 688.867 m |
| DSS-63 | 40°25′52.355″ | 355°45′07.169″ | 864.816 m |

**Other stations**
- ESTRACK (SEARCH, Wikipedia): Cebreros 40°27′10″N 4°22′03″W, 794 m; New Norcia 31°02′53″S 116°11′31″E; Malargüe 35°46′34″S 69°23′54″W, 1550 m. ESA's pages say a minimum elevation applies but give no number.
- China (READ, Wikipedia map data): Kashi 38.4214 N 76.7144 E; Jiamusi 46.4939 N 130.7706 E. Neuquén coordinates not found. Jiamusi is 66 m in a UN slide deck and 64 m on Wikipedia.
- TDRS: 100 % of an orbit between 73 and 3000 km (SEARCH, attributed to 450-SNUG).

**Re-entry blackout, Apollo** (entry interface = 400,000 ft)

| Flight | Entry interface | Begin | End | Length CALC | Source |
|---|---|---|---|---|---|
| Apollo 8 | 146:46:12.8 | 146:46:37 | 146:51:42 | 5 min 05 s | READ NTRS 19700033031 |
| Apollo 14 | 215:47:45 | 215:48:02 | 215:51:19 | 3 min 17 s | READ https://an.rsl.wustl.edu/apollo/data/A14/resources/A14_MissionReport.pdf |
| Apollo 15 | 294:58:55 | 294:59:13 | 295:02:31 | 3 min 18 s | READ NTRS 19720021182; the text prints 295:59:13, an evident slip |
| Apollo 16 | 265:37:31 | 265:37:47 | 265:41:01 | 3 min 14 s | READ NTRS 19720026127 |
| Apollo 17 | 301:38:38 | 301:38:55 | 301:42:15 | 3 min 20 s | READ NTRS 19730015117 |

- **Apollo 11:** the report says blackout occurred but gives no times.

**Other craft**

| Craft | Figure | Source |
|---|---|---|
| Artemis II | "expected to last about six minutes"; ends at "about 150,000 feet" (flight director). Planned, not measured | READ https://www.nasa.gov/?p=982861; altitude from NBC, READ |
| Artemis I | not found | – |
| Soyuz | about 5 min 40 s, 90 km down to 35 km | READ https://russianspaceweb.com/soyuz-landing.html |
| Crew-2 Dragon | seven minutes | READ https://spaceflightnow.com/2021/11/09/spacex-crew-capsule-brings-astronauts-home-after-nearly-200-days-in-orbit/ |
| Curiosity, UHF | about 70 s degraded, about 30 to 95 s after entry; total loss about 40–80 s | READ https://ipnpr.jpl.nasa.gov/progress_report/42-197/197A.pdf |
| Perseverance, UHF | about 60 s degraded | READ https://ipnpr.jpl.nasa.gov/progress_report/42-233/42-233B.pdf |
| Pathfinder (X-band), InSight, Schiaparelli | 30 s, about 52 s, about 57 s | READ same |

**Behind the Moon**

| Flight | Figure | Source |
|---|---|---|
| Artemis II | lost 6:44 p.m. (schedule), regained 7:24 p.m. ET, about 40 min | READ https://www.cbsnews.com/live-updates/artemis-moon-lunar-flyby/ |
| Apollo 8, first pass | predicted 32 min 37 s with the burn, 22 min without; about 45 min per later orbit | READ https://www.nasa.gov/history/50-years-ago-apollo-8-in-lunar-orbit/ |
| Apollo 11, first pass | lost 075:41:23; return predicted 076:15:29, about 34 min CALC | SEARCH |

## 5. Landing stability

**Apollo LM design** (READ TN D-6850, NTRS 19720018253; READ Rogers 1973, https://www.nasa.gov/wp-content/uploads/static/history/alsj/LM_Landing%20Gear1973010151.pdf)
- Vertical speed up to 7 ft/s allows horizontal 4 ft/s. Between 7 and 10 ft/s, horizontal = 40/3 − (4/3)·vertical.
- Tilt from vertical up to 6°; turning rate up to 2°/s.
- General slope up to 6°; effective slope up to 12° including stones and hollows; 24 in from highest to lowest point under the gear.
- Footpad radius from the centre axis: 167 in (4.24 m).
- Stable landing probability: 0.998 on slopes up to 12°; 0.967 anywhere in the site.
- Mass at landing 16,153.2 lb, X centre of mass at station 213.5 in (Apollo 11 report, Table A-I). I could not tie that station to the footpad plane, so **no centre-of-mass height or static tip angle was found**.

**Actual landings**

| Flight | Vertical, ft/s | Horizontal, ft/s | Final attitude | Source |
|---|---|---|---|---|
| 11 | 1.7 | 2.1 left | slope about 4° (read off Rogers fig. 8) | READ TN D-6850 |
| 12 | 3.2–3.5 | 1.7 forward, 0.4 left | 3° up, 3.8° left; slope 4–5° | READ NTRS 19760072997 |
| 14 | 3.1 | 1.7 (+Y), 1.7 (+Z) | 1.8° down, 6.9° right; about 7° | READ mission report |
| 15 | 6.8 | 1.2 (+Y), 0.6 (+Z) | 6.9° up, 8.6° left; about 11° | READ mission report |
| 16 | not given ("data became noisy") | not given | 2.5° up, roll 0 | READ mission report |
| 17 | about 3 | not given | 5.3° up, 2.6° left | READ mission report |

**Others**

| Lander | Figures | Source |
|---|---|---|
| IM-1 | 3.9 m tall, 1.6 m diameter; first contact 7.80 m/s, flight path −48.99°, so about 5.9 m/s down and 5.1 m/s sideways CALC | READ NASA TM 20250010290 |
| IM-1, company | about 6 mph down, 2 mph sideways (planned 2 and 0) | READ https://space.com/intuitive-machines-odysseus-moon-lander-tipped-over |
| IM-1 afterwards | about 12° slope; upright two seconds; rested about 30° from horizontal | READ https://www.space.com/intuitive-machines-odysseus-moon-lander-broken-leg |
| IM-2 | causes named: laser altimeter interference, polar lighting, crater recognition. No official speed or slope | READ https://www.space.com/astronomy/moon/heres-why-the-private-athena-lunar-lander-toppled-over-on-the-moon |
| Blue Ghost | 6.6 ft tall, 11.5 ft wide. Speed: NASA planned about 3 ft/s; press about 1 km/h | READ space.com, NASA blog, Aerospace America |
| Peregrine/Griffin sites | effective slope ≤ 10°; rocks ≤ 0.3 m preferred | READ Astrobotic user guide, https://science.nasa.gov/wp-content/uploads/2023/11/astrobotic-lunar-landers-pug.pdf (local copy) |
| Starship HLS, Blue Moon | 171 ft and 53 ft tall (52 ft elsewhere in the same report); tilt not to exceed 8° | READ OIG IG-26-004 |
| Surveyor | will not topple at ≤ 20 ft/s vertical, slope ≤ 15°, protuberances ≤ 10 cm; shock absorbers rated 20 ft/s vertical, 7 ft/s horizontal | READ NTRS 19670029911, 19690002490 |
| Chang'e-3 | rejects rocks or holes above 20 cm | READ https://pmc.ncbi.nlm.nih.gov/articles/PMC9570552/ |
| Chang'e-3 | touchdown below 3.8 m/s vertical, 1 m/s horizontal; site slope ≤ 8° | SEARCH |

- **Main contradiction:** the company's IM-1 speed is about a third of NASA's lidar reconstruction. Prefer the NASA figure.
- The 8° tilt limit protects crew work after landing. The report does not present it as a tip-over angle.
- **Not found:** leg span and centre-of-mass height for Nova-C, Griffin, Blue Moon, Starship HLS and the Chang'e landers.

## 6. Stones

**Mars** (Golombek and Rapp law, READ as restated in Golombek 2021, https://authors.library.caltech.edu/records/d1t32-akr32)
- F(D) = k·exp[−q·D], with q = 1.79 + 0.152/k. D is in metres; F is the area fraction covered by rocks of diameter D or larger.
- Number per m² CALC: N(≥D) = ∫ from D upwards of (4/πx²)·k·q·e^(−qx) dx. The paper says numbers come from numerical integration.
- Hemispherical assumption: height = D/2. InSight near field: k just over 3 % (SEARCH).

**Moon** (READ NASA DSNE SLS-SPEC-159 Rev I §3.4.1.4, NTRS 20210024522)
- N(≥D) = C·D^γ per 100 m², D in metres, valid only below 2 m.

| Site | C | γ |
|---|---|---|
| Surveyor 1 | 0.234 | −2.11 |
| Surveyor 3 | 0.069 | −2.56 |
| Surveyor 5 | 0.014 | −2.65 |
| Surveyor 6 | 0.058 | −2.51 |
| Surveyor 7 (extreme, Tycho rim) | 2.739 | −1.82 |

- Chang'e-3 has C 0.085 only.
- NASA calls Surveyor 1 a 91st-percentile case, usable for initial design when the site is unknown.
- Height/diameter = 0.60, σ 0.28.
- Mean area covered by rocks of about 1 m and up: 0.3 % overall; maria 0.5 %, highlands 0.3 %. No values exist for the poles.
- Chance of a stone higher than h in area A m² CALC: P = 1 − exp[−(A/100)·C·(h/0.6)^γ]. This assumes random scatter.

**Limits of real machines**

| Machine | Limit | Source |
|---|---|---|
| Curiosity | 65 cm | READ fact sheet, https://solarsystem.nasa.gov/docs/MSL%20Fact%20Sheet%20REV-141119.pdf |
| Curiosity | 75 cm | READ https://www.jpl.nasa.gov/news/five-things-about-nasas-mars-curiosity-rover/ |
| Curiosity design; MER | below 0.5 m; 0.2 m | READ https://marsoweb.nas.nasa.gov/landingsites/msl/memoranda/MSL_Eng_User_Guide_v2.pdf |
| Perseverance | 40 cm **and** 52.5 cm on the same NASA page | READ https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/ |
| Lunar Roving Vehicle | 30 cm step, 70 cm crevasse, 20–23° slope, 35.6 cm clearance loaded | READ NTRS 19730008090; a university slide says 35 cm step |
| Curiosity landing | chance of a rock above 0.6 m in 4 m² below 0.25 %, about 10 % rock abundance | READ MSL guide v2; another version says 0.55 m (SEARCH) |
| Phoenix, InSight landing | rocks of concern 0.35–0.45 m high | READ Golombek 2021 |

- **0.65 m is verified for Curiosity only, not for Perseverance.**
