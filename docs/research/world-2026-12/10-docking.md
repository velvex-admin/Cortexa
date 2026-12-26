# Docking: what could be read on 26 December 2026

A research report made for versions 2.13.0 and later. It is no evidence by itself: a figure enters the register only from a page that was opened and read (D-80).

DOCKING FIGURES. R = I read it on the page or PDF. S = seen only in a search summary, so do not register it. "Calc" = my arithmetic.
Downloads: (a temporary folder) (text next to each file). No project file changed.
NTRS PDFs: https://ntrs.nasa.gov/api/citations/ID/downloads/ID.pdf

## 1. Contact limits

| Mechanism | Closing | Lateral offset / speed | Angles | Rates | Source |
|---|---|---|---|---|---|
| IDSS Rev F (July 2022), Table 3.3.1.1-2, p.3-37 | 0.05–0.10 m/s | 0.10 m / 0.04 m/s | pitch+yaw 4.0° (vector sum), roll 4.0° | 0.20°/s each | R [A] |
| NDS Block 1, "design to" (2013), Table 3.8.1.1-1 | 0.03–0.06 m/s | 110 mm / 0.04 m/s | 5° all axes | 0.40°/s roll, 0.15°/s others | R, NTRS 20150014481 |
| NDS Block 1, 2018 paper, Table 1 | 3–6 cm/s | 11 cm / 4 cm/s | 5° | 0.2°/s | R, NTRS 20180004167 |
| Soyuz probe-drogue, 1999 crew manual, PDF p.60 | 0.1–0.35 m/s | ±340 mm / <0.1 m/s | roll ±10°, pitch/yaw ±7° | ±0.6°/s | R [B] |
| Mir contacts (Kvant data) | 0.1–0.3 m/s | 0.15–0.3 m / <0.1 m/s | – | roll <0.7°/s, pitch+yaw <0.6°/s | R, NTRS 19930013076 |
| Apollo probe-drogue | 0.1–1.0 ft/s | 0–1.0 ft / 0–0.5 ft/s | 0–10°, rotational −60°±10° | 0–1.0°/s | R, NTRS 19720018207 |
| 1973 International Docking Mechanism (study) | 0.05–0.3 m/s | ±0.3 m / ±0.1 m/s | ±7° | 1°/s | R, NTRS 19730010144 |
| Chinese (Shenzhou-8) | – | error "must be within 18 cm" (press) | – | – | R [C] |

[A] https://ntrs.nasa.gov/api/citations/20220011643/downloads/IDSS%20IDD%20Rev%20F%20Final_07262022.pdf
- IDSS also gives reference masses and inertias (5–25 t vehicles, 350 t station) in Table 3.3.1.2-1, and maximum loads in Table 3.3.1.4-1 (tension 3,900 N). These are useful for the contact model.
- I found no revision after F. The standard's own site still offers Rev E.

[B] https://www.planet4589.org/space/articles/pao/CrewManual1999.pdf
[C] https://www.chinanews.com.cn/gn/2011/11-24/3483509_3.shtml

**Berthing with an arm**
- Draft Gateway standard IRSIS (March 2019): net speed <8 mm/s, net angular rate <0.04°/s, grapple fixture ≤3.75 m from the centre of mass. The two rates are marked "to be confirmed". R [D]
- Dragon 1 capture point: 10 m below the station, then "commanded to free drift". R [E]
- Limits for Dragon, Cygnus or HTV themselves: not found.

[D] https://www.internationaldeepspacestandards.com/wp-content/uploads/2024/02/rendezvous_baseline_final_3-2019.pdf
[E] https://www.nasa.gov/pdf/649910main_cots2_presskit_051412.pdf

## 2. Approach profiles and comparison cases

**Case 1: ATV-1, 3 Apr 2008 (CEST). R**, https://www.esa.int/Science_Exploration/Human_and_Robotic_Exploration/ATV/ATV-1_Jules_Verne

| Point | Arrive | Depart |
|---|---|---|
| S2, 3.5 km behind, 100 m above | 14:04 | 14:36 |
| S3, 249 m | 15:16 | 15:52 |
| S4, 19 m | 16:13 | 16:29 |
| S41, 11 m | 16:31 | 16:37 |
| Capture | 16:40 | – |
| Hooks closed | 17:14 | – |

- After S3, speed falls "from about 40 cm per second to 7 cm per second".
- Calc averages: S3–S4 0.18 m/s; S4–S41 0.07 m/s; S41–capture 0.06 m/s.
- **Contradiction on the same page:** its introduction says docking 16:45 and hooks closed 16:52. Another ESA page puts the points at 280, 25 and 12 m.

**Case 2: ATV-3, March 2012 (CEST), planned. R**, https://www.dlr.de/en/blog/archive/2012/timeline-for-atv-3-docking
- S2 depart 22:30:27. S3 23:10:27–23:46:57. S4 00:10:27–00:23:27. S41 00:25:57–00:30:57. Docking 00:33:00.
- The page also lists burn durations and Δv for each manoeuvre.

**Case 3: Crew-13 Dragon, 1 Oct 2026 (GMT). R**, https://www.nasa.gov/wp-content/uploads/2026/09/crew-13-10-1-launch-revc.pdf

| Planned event | Time |
|---|---|
| Approach initiation, 7.5 km (90 s, 0.66 m/s) | 21:34 |
| Waypoint 0, 400 m below | 22:19 |
| Docking axis, about 220 m | 22:43 |
| 20 m arrive / depart | 22:54 / 22:55 |
| Contact | 23:00 |
| Docking complete | 23:13 |

- Actual docking: 7:05 p.m. EDT = 23:05 GMT. R, https://www.nasa.gov/blogs/spacestation/2026/10/01/dragon-docks-bringing-spacex-crew-13-to-station/
- The Crew-1 plan has the same 400 m → 220 m → 20 m → contact intervals, except a 5-minute hold at 20 m. R, https://www.nasa.gov/sites/default/files/atoms/files/crew-1_rendezvous_timeline.pdf
- Calc averages: 220→20 m 0.30 m/s; 20→0 m 0.07 m/s.
- Demo-2 press report: 0.98 ft/s, later "a little less than 0.33 feet per second". R, https://news.yahoo.com/spacex-astronaut-capsule-docks-international-144123777.html

**Case 4: Shenzhou-8, 3 Nov 2011 (Beijing). R**, https://www.chinanews.com.cn/gn/2011/11-03/3433706.shtml
- 400 m hold for about 3 min. 140 m reached 01:16, left about 4 min later at 0.5 m/s. 30 m reached 01:23, left at 0.2 m/s.
- Contact 01:28 [C]. Four aft engines fire at contact. Locked 01:36.

**Case 5: Soyuz MS-26, 11 Sept 2024 (Moscow). R**, https://russianspaceweb.com/soyuz-ms-26.html
- Planned: flyaround 22:15–22:20 from about 400 m; station-keeping 22:20–22:21; final approach from about 200 m 22:21; contact 22:33:03.
- Actual contact 22:32:09. Hatches opened 00:58.
- **Contradiction:** the text calls the flyaround "three-minute".

**Soyuz TMA-07M, 21 Dec 2012 (UTC). R**, https://en.wikipedia.org/wiki/Soyuz_TMA-07M (secondary)
- 400 m at 13:50. Seven-minute flyaround, hold at 190 m, final approach 13:58, contact 14:09.

**Soyuz manual [B]. R**
- Proximity phase starts at <400 m and <2 m/s. Station-keeping at 100–200 m. Berthing at 0.25 m/s.
- **Contradiction inside the manual:** the control section says angular misalignment ≤4°; the mechanism table says ±7°/±10°.

**Case 6: Shuttle STS-130 V-bar, planned. R**, JSC-63400 p.242, Fig. 25.22, https://ibiblio.org/apollo/Shuttle/20110023479.pdf

| Range (ft) | Closing (ft/s) | Time (h:mm after MC2) |
|---|---|---|
| 320 | 0.20 | 1:25 |
| 110 | 0.15 | 1:42 |
| 75 | 0.10 | 1:46 |
| 30 | 0.07 (5-minute hold if required) | 1:54 |
| 0 | 0.10 | 2:05 |

- Actual contact speed from post-flight analysis: 0.113 ft/s (PDF p.244).

**Case 7: Apollo 11. R**, https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_MissionReport.pdf
- Transposition: separation 03:17:04.6, docking 03:24:03.1.
- Lunar orbit: terminal phase initiation 127:03:51.8, braking 127:36:57.3, station-keeping 127:52:05.3, docking 128:03:00.
- Turnaround distance was about 100 ft against 66 ft predicted, and used more propellant than budgeted. R, https://ibiblio.org/apollo/Documents/19690031184.pdf

**Apollo closing speeds, ft/s (crew estimates). R**

| Mission | Translunar | Lunar orbit |
|---|---|---|
| 9 | 0.3 | 0.1 |
| 10 | 0.2 | 0.2–0.3 |
| 11 | 0.1–0.2 | 0.1 |
| 12 | 0.1–0.2 | 0.2 |
| 13 | 0.2 | – |

- Source: NTRS 19720018207, Table V (Apollo 9 "LOR" is its LM-active docking). JSC-63400 gives Apollo 15 at ~0.1.
- Apollo 14's failed attempts, film analysis: 0.043–0.152 m/s by contact. R, NTRS 19730010157, Table I.
- Apollo 17: the first lunar-orbit attempt, "probably less than 0.1", likely failed because it was too slow. This is a good capture test case. R, JSC-63400.

**Others**
- **Dragon C2, May 2012, planned:** 250 m 05:28:58; 220 m hold 06:08:58; resume 06:23:58; 30 m 07:13:58; resume 07:28:43; capture point 07:48:43; capture 08:06:43. R, https://cbsnews.com/network/news/space/home/spacenews/files/spacex_cots2_timeline.html. Actual times not found.
- **HTV-X, planned:** 500→250 m 23 min; 250 m hold 40 min; to 30 m 33 min; 30 m hold 25 min; 30→10 m 15 min. Thruster on-time cut from 50 to 30 ms close in. R (Japanese), https://www.mext.go.jp/content/20250725-mxt_uchukai01-000043941_04.pdf
- **Starliner, June 2024:** 200 m hold, 10 m hold, docked 1:34 p.m. EDT. R, https://www.nasa.gov/blogs/spacestation/2024/06/06/boeings-crew-flight-test-on-starliner-docks-to-station/
- **Artemis II:** stop at about 300 ft, crew flies to about 30 ft, twice. R (plan), https://www.nasa.gov/humans-in-space/key-test-drive-of-orion-on-nasas-artemis-ii-to-aid-future-missions. Flown, about 70 minutes. R (NASA blog, 1 Apr 2026). Speeds and propellant not found.

## 3. Approach rules

- **0.1% rule:** "This dictates a closure velocity of 0.1% of the range to the target per second." R, NTRS 19890019649. NTRS 19900016238 (abstract read) calls it "overly conservative". Both are studies; I found no NASA flight rule stating it. The STS-130 plan runs faster than the rule inside 110 ft (0.15 ft/s at 110 ft, calc).
- **Zones:** approach ellipsoid 4×2×2 km (IRSIS citing SSP 50808). IRSIS: approach sphere 1 km radius, keep-out sphere 200 m radius, corridor ±10° inside it. The IRSIS numbers are all "to be confirmed" and written for cislunar space. R [D]
- **Contradiction:** the Planetary Society calls the keep-out sphere "200 meters wide"; IRSIS says radius.
- **Shuttle corridor:** 8°, then 5°; optional angular correction at 30 ft. R, JSC-63400 p.137. It does not say whether these are half-angles.
- **Abort:** must place the vehicle on a 24-hour safe free-drift path (duration to be confirmed), first stop closing, then open; possible at all times. Structural clearance 1 m (to be confirmed). R [D]
- **ISS station entry gates:** go/no-go before approach initiation, before the keep-out sphere, and before contact. R [D]

## 4. Small thrusters

| Craft | Figures | Mark |
|---|---|---|
| Draco | 400 N (90 lbf), NTO/MMH; Dragon 1 had 18 [E]. Wikipedia: 16, Isp 300 s | R |
| Orion service module | 24 RCS; 216 N, Isp >275 s, minimum on-time 28 ms, 5 Hz, mixture 1.65. Eight auxiliary, 490 N | R, https://ntrs.nasa.gov/api/citations/20240003648/downloads/382_BELAIR_ARTEMIS_I_ENGINE_PERFORMANCE_FINAL.pdf ; ESA |
| Orion crew module | 12 × 160 lbf | R, https://www.nasa.gov/wp-content/uploads/2015/06/fs-2014-08-004-jsc-orion_quickfacts-web.pdf |
| Soyuz (1999) | 14 × 13.8 kgf (translation and attitude), 12 × 2.5 kgf (attitude only); flow 0.4 kg/s; 2 kg per 1 m/s | R [B], PDF p.143 |
| ATV | 28 × 220 N, 4 × 490 N | R, ESA |
| Apollo service module | 100 lbf; minimum electrical pulse 12 ms, peak 70–80 lb, decay to zero about 65 ms | R, NTRS 19730017174; https://www.ibiblio.org/apollo/ApolloProjectOnline/Documents/SMA2A-03-BLOCK%20II%20Volume%201%2019691015/aoh-v1-2-05-rcs.pdf |
| Starliner | 28 RCS and 20 OMAC (CBS, R); "100-pound thrust class" (militaryaerospace.com, R) against 85 lbf (S) | conflict |
| Cygnus | 32 × 7 lbf hydrazine | S |

**Propellant:** Apollo 11 service module RCS, whole mission: 560 lb used, 590 planned. R (mission report §8.11). Nothing read gives docking alone, for Apollo or ATV.

## 5. Ports and mechanisms, December 2026

**ISS, 21 Dec 2026.** Six craft attached: Cygnus XL, Crew-13 Dragon, Soyuz MS-29, Progress 95, 96, 97. R, https://www.nasa.gov/blogs/spacestation/2026/12/21/crew-redocks-dragon-spacecraft-to-different-station-port/

| Port | Occupant |
|---|---|
| Harmony, space-facing | Crew-13 Dragon (moved 21 Dec, 7:08 a.m. EST) |
| Harmony, forward | Empty |
| Unity, Earth-facing | Cygnus XL (berthed) |
| Prichal | Soyuz MS-29 |
| Rassvet | Progress 97 |
| Progress 95 and 96 | ports not read |

**Mechanisms**
- **Starliner:** NDS Block 1. R, NTRS 20180004167.
- **Dragon:** its own active system; docks to the station's IDA adapters.
- **Starship HLS:** derived from Dragon 2, active or passive. R, https://www.nasa.gov/image-article/nasa-spacex-test-starship-lunar-lander-docking-system
- **Blue Moon Mk2:** own "pressurized docking system", ground-tested in 2026; Orion docks at its side, but nose-to-nose with Starship; Orion is the chaser. R, https://www.nasa.gov/directorates/esdmd/artemis-campaign-development-division/human-landing-system-program/how-nasas-artemis-iii-lander-test-will-pave-way-for-moon-landings/ The page does not name IDSS.
- **Orion:** docks in 2027 (Artemis III). Mechanism model not named on any page I read.
- **Soyuz:** probe and drogue [B]. **Progress:** the same type is not confirmed from a page I read.
- **Cygnus and HTV-X:** captured by arm and berthed. An automatic-docking HTV-X demonstration is planned for HTV-X3. R, https://www.giho.mitsubishielectric.co.jp/giho/pdf/2026/2607112.pdf S sources assign it to HTV-X2.
- **Shenzhou and Tianzhou:** Chinese androgynous mechanism based on APAS; GB/T 34512-2017 refers to IDSS Rev D. R, https://en.wikipedia.org/wiki/Chinese_Docking_Mechanism (secondary)
- **Tiangong:** Shenzhou-23 docked at Tianhe's radial port, 25 May 2026, 02:45. R, https://www.news.cn/tech/20260525/b1c185cd9042443ea3bf1b95fc00166e/c.html Port occupancy in December not found.
- **Mengzhou and Lanyue:** they dock with each other in lunar orbit; mechanism type not found.

**Contact to hatch**

| Flight | Sequence | Contact to hatch (calc) |
|---|---|---|
| Demo-2 | Docked 10:16, 12 hooks closed 10:27 (R, NASA blog 31 May 2020); hatch 1:02 p.m. (S) | 2 h 46 |
| Crew-13 | 7:05 → 9:19 p.m. EDT (R) | 2 h 14 |
| Soyuz MS-29 | 1:52 → 4:30 p.m. EDT, 14 July 2026 (R) | 2 h 38 |
| Soyuz MS-26 | 22:32:09 → 00:58 (R) | 2 h 26 |
| Soyuz, Sept 2015 | 07:39:03 → 10:15 GMT (R, ESA blog) | 2 h 36 |

- Cygnus XL, 1 Dec 2026: captured 2:54 a.m. EST (R); installed 5:37 a.m. (S).
- Separate leak-check durations: not found.

## Not found
- APAS and Shuttle–ISS contact limits
- ATV contact limits (the De Pasquale paper at mai.ru refused the connection)
- Full Chinese contact table
- SSP 50808 text
- Real capture boxes for Dragon, Cygnus, HTV
- Isp for Soyuz and Apollo SM thrusters; minimum impulse for Draco, Soyuz, Starliner, Cygnus
- Any thruster data for Shenzhou or Starship
- Tianzhou approach times

Spaceflight Now returned 403, so nothing from it is used.

## Recommended comparison cases
1. **Best actual flights:** ATV-1 (minute-level times; allow for the 16:40/16:45 conflict), Shenzhou-8 (times plus two speeds), Soyuz MS-26 (actual contact to the second, but waypoints are planned).
2. **Plan against actual:** Crew-13 has exact planned waypoints and arrived 5 minutes late; the reason is not published.
3. **Contact and capture:** STS-130 at 0.113 ft/s, and the failed attempts of Apollo 14 and 17.
