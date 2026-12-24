<!-- Research report gathered 24 December 2026, unedited. Not evidence: every figure is read again at its source before it enters register/. -->

# SpaceX and Blue Origin as of 24 December 2026

Marks: **R** read on the page, **S** search summary only, **M** memory, **calc** my arithmetic. Sources are numbered and listed at the end. Wikipedia pages were edited within the past week unless noted.

Three limits on verification:
- blueorigin.com returned HTTP 429 and nasaspaceflight.com HTTP 403, so Blue Origin facts rest on NASA, trade press and Wikipedia.
- spacex.com returned no readable text.
- I created no files. The fetch tool cached two NASA PDFs on its own, outside the repository, under `(session folder)`.

## SPACEX

### 1. Starship

**Integrated flights** (all FLOWN, all from Starbase; tally 11 successes, 5 failures; R [1] unless marked)

| # | Date | Version | Achieved | Failed |
|---|---|---|---|---|
| 1 | 20 Apr 2023 | V1 | Cleared the pad | No stage separation; destroyed (M) |
| 2 | 18 Nov 2023 | V1 | First hot-staging (M) | Both stages lost |
| 3 | 14 Mar 2024 | V1 | Tank-to-tank propellant transfer inside one ship [12] | Booster lost at 462 m; ship broke up on re-entry |
| 4 | 6 Jun 2024 | V1 | Both stages made controlled splashdowns | Booster tipped over and was destroyed afterwards |
| 5 | 13 Oct 2024 | V1 | First booster tower catch | None listed |
| 6 | 19 Nov 2024 | V1 | Ship splashdown | Booster catch aborted |
| 7 | 16 Jan 2025 | V2 debut | Booster caught | Ship lost |
| 8 | 6 Mar 2025 | V2 | Booster caught | Ship lost |
| 9 | 27 May 2025 | V2 | First booster reflight (B14) | Booster lost; ship leaked and broke up on re-entry |
| 10 | 26 Aug 2025 | V2 | 8 dummy satellites; engine relight in space; both splashdowns | None listed |
| 11 | 13 Oct 2025 | V2, last | Second reflown booster (B15); both splashdowns | None listed |
| 12 | 22 May 2026 | V3 debut, Raptor 3, Pad 2 | Ship flew planned path; 20 dummies and 2 test satellites | Booster boostback failed (20 of 33 engines relit); one vacuum engine out |
| 13 | 24 Jul 2026 | V3 | 20 real Starlink V3 released (suborbital); ship recovered intact from sea | Booster landing burn failed |
| 14 | 28 Sep 2026 | V3 | First orbit, 262 × 275 km, 30.5° [4]; 26 Starlink V3; booster controlled splashdown | One vacuum engine out; six orbits cut to under two |
| 15 | 13 Nov 2026 | V3 | 26 Starlink V3; about 14 orbits; first ship catch, 14 Nov [3] | Booster catch called off for low propellant; destroyed offshore |
| 16 | 21 Dec 2026 | V3 | 24 Starlink V3; booster caught; ship caught 22 Dec after 22 h 32 min; first recovery of a whole orbital rocket [2] | One engine out on landing burn; 2 of about 19,000 tiles lost |

**Version 3, flying now**

| Item | Value | Mark, source |
|---|---|---|
| Height, diameter | 124.4 m stack; booster 72.3 m; ship 52 m; 9 m | R [5][8][11] |
| Propellant | Booster 3,650 t (2,860 t oxygen, 790 t methane); ship 1,600 t | R [5][8] |
| Liftoff mass | About 5,000 to 5,300 t (estimate) | R [5] |
| Dry mass | Not published for V3. Booster about 275 t (page does not label the version); ship about 100 t (company figure from 2021, older version) | R [5], weak |
| Engines | Booster 33 Raptor 3; ship 3 sea-level and 3 vacuum | R [5] |
| Raptor 3 thrust | 250 tf (2,452 kN) sea-level engine; 275 tf (2,697 kN) vacuum engine; 1,525 kg. Company claim, May 2026; the 2024 targets of 280 and 306 tf were not met | R [6][7] |
| Specific impulse | 327 s at sea level, 350 s in vacuum (sea-level engine); about 380 s (vacuum engine). Company figures, not V3-specific | R [5][6] |
| Thrust | Liftoff 33 × 250 tf = 8,250 tf, about 80.9 MN; ship about 15.4 MN | calc; 80.8 MN R [5] |
| Payload | Over 100 t to low orbit reusable (company claim); most actually flown about 44 t (estimate) | R [7][1] |
| Other | 3 grid fins; hot-staging built into the booster | R [7][8] |
| Version 4 (PLANNED) | 142 m; 4,050 t and 2,300 t propellant; 200 t payload (estimates) | R [5] |

- **Catches:** four booster catches (Flights 5, 7, 8, 16) and two ship catches (Flights 15, 16). R [1]
- **Reuse:** two V2 boosters were reflown. No V3 booster and no ship has been reflown; the company says B23 and S43 "will be reflown." R [2]
- **Orbit and payloads:** yes to both. 76 Starlink V3 are in orbit from Flights 14 to 16. calc from [1]

| Site | Status | Mark, source |
|---|---|---|
| Starbase Pad 2 | OPERATING; all V3 flights | R [1] |
| Starbase Pad 1 | Under reconstruction; back in 2027 | R [5], S |
| Kennedy LC-39A | IN DEVELOPMENT. FAA environmental approval 30 Jan 2026 (44 launches a year). Booster B24 arrived 12 Dec and was first loaded with propellant on the pad 18 Dec. No FAA launch licence as of 19 Dec. Flight 17 (B24/S44, Starlink) no earlier than end of January 2027 | R [9][10] |
| Cape SLC-37 | Under construction; NASA chart shows completion Q1 2027 | R [11] |
| Louisiana | PLANNED, 12 pads | R [5] |

### 2. In-space propellant transfer

- **Ship-to-ship: NOT FLOWN.** The only test was tank-to-tank inside one ship on Flight 3. R [12]
- **Date:** it slipped from March 2025 to March 2026, and NASA's October 2026 chart puts it in Q1 2027. R [11][12][15]
- **Profile (PLANNED):** the depot ship launches first, the tanker follows three to four weeks later, they dock, and pressure difference moves the propellant. R [15]
- **Depot (IN DEVELOPMENT):** a long-life ship with extra insulation and batteries. The first tanker flight for the Moon demonstration is in the second half of 2027. R [11][15]
- **Tanker count for one landing:** estimates do not agree.
  - NASA inspector general (Mar 2026): "more than 10" tankers, one every 6 days, starting over 200 days before crew launch. The 12- to 24-day pad turnaround this needs is not yet shown. R [12]
  - Wikipedia launch list: 6 to 22. R [1]
  - SpaceX "10-ish" (2024); a NASA official "high teens" (2023); SpaceX's bid 14. R [14]

### 3. Starship Human Landing System (IN DEVELOPMENT)

- **Design:** 52 m tall, 6 Raptors, crew cabin at the top, crew elevator, launched from Texas and LC-39A. R [11]
- **Other features:** two airlocks, landing legs, mid-body landing thrusters, no heat shield, up to 100 days waiting in orbit. R [12][14]
- **Cargo version:** about 15 t to the surface; Japan's pressurised rover no earlier than fiscal 2032. R [11]
- **Contract:** potential value $4.3 billion, up 6%. R [12]
- **New flight plan (NASA, 23 Oct 2026):** the lander docks with Orion in Earth orbit and its own burn sends both to low lunar orbit. The halo-orbit meeting point is dropped. R [13]
- **Done:**
  - Docking system qualified. R [11]
  - Flight cabin fabrication began September 2026. R [14]
  - 49 contract milestones, company claim of October 2025. S
  - The 2026 flights (orbit, ship catch, V3 booster catch) tick three boxes on NASA's chart. R [11]
- **Not done as of 24 Dec, though charted for Q4 2026:** first Florida flight and first V3 booster reuse. R [11]
- **Remaining, per NASA's chart:** R [11]

| When | Milestone |
|---|---|
| Q1 2027 | Propellant transfer demonstration |
| Q2 2027 | Landing-leg and airlock demonstrations |
| About Q3 2027 | Artemis III: Earth-orbit docking test with Orion; crew stay in Orion |
| Q4 2027 | Lander launch and uncrewed Moon landing demonstration, including lift-off from the surface |
| Early 2028 | Artemis IV, first crewed landing; lander not chosen |
| Late 2028 | Artemis V |

### 4. Mars

| Fact | Status | Mark, source |
|---|---|---|
| No SpaceX vehicle left for Mars in the late-2026 window | Not done | R [16] |
| 8 Feb 2026: company priority moved to a Moon city; Mars city to start "in about 5 to 7 years" | Stated | R [16] |
| Company Mars page: cargo flights "no earlier than 2028" | PLANNED | R [16] |
| 7 Dec 2026: uncrewed Mars landing "within five or six years" (about 2031 to 2032) | Stated | R [16][17] |
| Uncrewed Mars demonstration, about 5 ships, Italian Space Agency experiment, no date | PLANNED | R [1] |
| Others in the window: ESCAPADE left Earth 7 and 9 Nov 2026 (arrives Sep 2027); Japan's MMX launched 20 Oct 2026 | FLOWN | S [50], R [49] |

### 5. Falcon 9, Falcon Heavy, Dragon (OPERATING)

| | Falcon 9 Block 5 | Falcon Heavy |
|---|---|---|
| Size, liftoff mass | 70 m × 3.7 m; 549 t | 70 m × 12.2 m; 1,420 t |
| First stage | 25.6 t empty, 395.7 t propellant; 9 Merlin; 7,607 kN sea level, 8,227 kN vacuum; 283 s / 312 s | Three cores; 22.82 MN at liftoff; 282 s / 311 s |
| Second stage | 3.9 t empty, 92.67 t propellant; 981 kN; 348 s | 4 t empty, 111.5 t fuelled; 934 kN; 348 s |
| Low orbit | 22.8 t expended; 17.4 t reused | 63.8 t expended |
| Transfer orbit | 8.3 t expended; 5.8 t reused | 26.7 t |
| Mars | 4,020 kg | 16.8 t |
| Source | R [18] | R [19] |

- **2026 count:** 135 launches as of 19 Dec (132 Falcon 9, 3 Falcon Heavy). The yearly page shows 134 with no failures. R [20][49]
- **Falcon Heavy 2026:** ViaSat-3 F3 (29 Apr), Roman Space Telescope (30 Aug), NROL-97 (2 Oct). R [19]
- **Records:** R [20]
  - 728 Falcon launches in total.
  - 687 landings in 700 attempts.
  - One booster with 37 flights (reached 25 Aug 2026, S).
  - Fastest turnaround 9 days 3 hours.
  - Fairing halves with 40 flights.

**Dragon** (R [21]): 8.1 m with trunk, 4 m wide, 7.7 t dry, 12.5 t at launch; crew of 4; 3,307 kg up and 2,507 kg down; 16 Draco thrusters (400 N, 300 s); 8 SuperDraco (71 kN each).

| 2026 mission | Launch | Return |
|---|---|---|
| Crew-11 | 1 Aug 2025 | 15 Jan 2026, early, medical |
| CRS-33 cargo | 24 Aug 2025 | 27 Feb 2026 |
| Crew-12 | 13 Feb 2026 | 8 Oct 2026 |
| CRS-34 cargo | 15 May 2026 | 17 Jun 2026 |
| Crew-13 | 1 Oct 2026 | In orbit; planned March 2027 [22] |
| CRS-35 cargo | 13 Oct 2026 | 21 Nov 2026 |

Axiom-5 (January 2027) and Vast-1 (2027) are PLANNED. R [21]

**EVA suit (TESTED):** flown once, on Polaris Dawn, 12 Sep 2024. It runs at 5.1 psi pure oxygen and is fed by an umbilical; the whole cabin was depressurised because Dragon has no airlock. R [23]. I found no 2026 update and no SpaceX Moon suit; NASA's Moon suit is from Axiom Space. R [13]

### 6. Starlink (OPERATING)

| Item | Value | Mark, source |
|---|---|---|
| Satellites | 11,165 in orbit, 11,146 working, 13,146 launched (24 Dec 2026) | R [25] |
| Subscribers | 13.6 million (30 Sep 2026) | R [24] |
| Versions | V2 Mini up to 800 kg; V3 about 2,000 kg, 1 Tbit/s down and 160 Gbit/s up, about 60 per Starship | R [24] |
| Laser links | Over 25,000 lasers in orbit; per-link rate not found | R [26] |
| Direct-to-phone | First satellites 2 Jan 2024; about 640 in orbit (S); sold as "Starlink Mobile" since March 2026; EchoStar spectrum bought, 800 MHz purchase pending | R [24] |
| Moon | Two Starlink mini laser terminals will ride on Orion for Artemis III (PLANNED). A lunar relay is a concept with no schedule (S) | R [26] |
| Mars | "Marslink" proposed Nov 2024, over 4 Mbit/s Earth to Mars. Proposal only | R [24] |

The Starlink page lists the Starship-launched group at 559 km and 43°, while the flight pages show release at about 275 km and 30.5°. R [24][4]

### 7. Corporate, 2026

- SpaceX bought xAI on 2 Feb 2026 in an all-stock deal, then listed on Nasdaq as SPCX on 12 Jun 2026 at $135 a share and a $1.77 trillion valuation, raising $75 to 86 billion. R [27][28]
- It bought the software firm Cursor (closed 14 Aug, $60 billion), and the FCC approved its "Starmind" orbital data-centre constellation of up to 1 million satellites on 25 Nov 2026. R [28], S [29]

## BLUE ORIGIN

### 8. New Glenn

| Flight | Date | Payload | Outcome | Booster |
|---|---|---|---|---|
| NG-1 | 16 Jan 2025 | Blue Ring Pathfinder | Reached orbit | Lost |
| NG-2 | 13 Nov 2025 | NASA ESCAPADE (1,070 kg) | Success | First landing, on the ship Jacklyn |
| NG-3 | 19 Apr 2026 | BlueBird 7 (6,100 kg) | FAILURE: upper-stage engine low on thrust; 265 × 465 km; satellite de-orbited | First reuse; landed |

Source: R [30][31]

- **Ground explosion, 28 May 2026:** the third booster and an upper stage were destroyed in a static fire. The cause was the main oxygen valve on one BE-4. The pad was badly damaged. R [32]
- **Return to flight:** slipped from end-2026 to late January 2027, carrying the first free-flying Blue Ring (now Raven). R [31][33]
- **Upper stage:** passed a hot-fire test at NASA Stennis on 4 Dec 2026. R [33]
- **No New Glenn flew in the second half of 2026.** R [31]

| Item | Value | Mark, source |
|---|---|---|
| Size | 98 m × 7 m; first stage 57.5 m; second stage 23.4 m | R [30] |
| Stage masses | Not published. Tank volumes 850 m³ oxygen and 710 m³ methane, so about 1,270 t first-stage propellant | R [30]; calc with densities from M |
| BE-4 (×7) | 2,450 kN originally, uprated to 2,847 kN; 340 s; 140 bar | R [35] |
| BE-3U (×2) | 711.5 kN originally, 889.5 kN improved; 445 s | R [36] |
| Payload | 45 t low orbit; 13.6 t transfer orbit; 7 t toward the Moon (10 t with third stage) | R [30][34] |
| Reuse design | 25 flights minimum | R [30] |

Larger and newer hardware:
- **9×4 variant (announced 20 Nov 2025, IN DEVELOPMENT):** 9 BE-4, 4 BE-3U, about 120 m, 8.7 m fairing, over 70 t to low orbit, 20 t toward the Moon with a third stage. R [30][34]
- **9×4 schedule:** new pad LC-36B complete Q3 2027; first flight Q4 2027 per NASA's chart. R [11]
- **Third stage GS3 and Northstar engine (announced 5 Nov 2026):** GS3 uses one BE-7. Northstar is 715,000 lbf (3,180 kN). No flight dates. R [34]

### 9. Blue Moon

**Mark 1, cargo (IN DEVELOPMENT, never flown)**
- **Specifications:** 8.05 m × 3.08 m; 21,350 kg fuelled (the launch list says 21,715 kg); 3,000 kg to the surface; one BE-7. R [38][31]
- **BE-7:** 44 kN, throttles to 8.9 kN, hydrogen and oxygen, 460 s. R [37]
- **BE-7 testing (TESTED):** a 72-minute continuous firing was announced on 6 Dec 2026. R [37]
- **First lander, "Endurance":** thermal-vacuum testing at NASA Johnson was complete by 4 May 2026 (S [52]). The first mission was due in 2026 and is now no earlier than Q1 2027, landing near Shackleton crater. R [31][39]
- **Later missions (PLANNED):** VIPER rover Q4 2027; two lunar terrain vehicles 2028; PROMISE rover Q4 2028. R [31]

**Mark 2, crewed (IN DEVELOPMENT)**
- **Specifications:** 16 m, three BE-7, over 45 t at launch, 16 t dry, crew cabin at the bottom with a ladder. R [38][11]
- **Contract:** about $3.1 billion. R [12]
- **Original plan:** a reusable Cislunar Transporter with refuelling in low orbit, a higher "stairstep" orbit and lunar halo orbit. R [12]
- **Hydrogen storage:** solar-powered coolers hold propellant near 20 K. R [38]. Hardware was in test in October 2025 (S). No flight demonstration.
- **Change (NASA, 23 Oct 2026):** Blue Origin "will defer propellant transfer and use three transfer stages" built from Mark 1 and Mark 2 hardware. These send a "Mark 2 Alpha" lander to an elliptical polar lunar orbit. R [13]
- **Build state:** four Mark 2 and three Mark 1 vehicles in build (Jul 2026). R [40]
- **Milestones, per NASA's chart:** R [11]

| When | Milestone |
|---|---|
| Q4 2026 | Design review for the 2028 landing mission; not confirmed held |
| Q2 2027 | BE-7 qualification complete |
| About Q3 2027 | Artemis III test article in Earth orbit |
| End 2027 | Uncrewed lander launch |
| Q1 2028 | Uncrewed landing demonstration |
| Fiscal 2033 or later | Cargo version carrying a surface habitat |

### 10. Other Blue Origin programmes

| Programme | Status | Mark, source |
|---|---|---|
| Blue Ring, renamed **Raven** 15 Dec 2026 | IN DEVELOPMENT. Over 4,000 kg payload, 13 ports, electric and chemical propulsion. A fixed pathfinder flew on NG-1. Two NASA Moon Base task orders (7 Nov 2026) | R [41][42] |
| Mars Telecommunications Network | IN DEVELOPMENT. NASA contract up to $700 million, 1 Sep 2026; Blue Ring-based orbiter due 31 Dec 2028; in service at Mars by 2030 | R [43] |
| Orbital Reef | Blue Origin withdrew, November 2026 | R [44] |
| New Shepard | Paused 30 Jan 2026 for at least two years; last flight NS-38, January 2026; 38 flights | R [45] |
| Blue Alchemist | TESTED on Earth only. Design review September 2025 (S [48]); result of the 2026 autonomous demonstration not found | S |
| Constellations | PLANNED. TeraWave, 5,408 satellites, deployment from Q4 2027; Project Sunrise, filing for 51,600 data-centre satellites | R [33][46] |
| Launch orders | Amazon Leo: 24 launches plus 120 more ordered 3 Dec 2026 (50 on 7×2, 70 on 9×4, from 2029) | S [47] |
| Funding | Over $10 billion first outside round at over $140 billion, 7 Dec 2026 | R [33] |

## Changed in the second half of 2026

- **Starship:**
  - First orbit and first operational payloads (28 Sep).
  - First ship catch (14 Nov).
  - First V3 booster catch and first full recovery (21 to 22 Dec).
  - First booster on the Florida pad (Dec).
- **Lunar architecture:** rewritten on 23 Oct. Starship now pushes Orion from Earth orbit. Blue Origin dropped refuelling for its first landing in favour of three transfer stages. Neither lander is assigned to Artemis IV.
- **Propellant transfer:** slipped from 2026 to Q1 2027.
- **Mars:** the window passed unused by SpaceX; its stated landing date moved to about 2031 to 2032.
- **Falcon:** a booster reached 37 flights; Roman telescope launched on Falcon Heavy; Crew-13 launched.
- **SpaceX corporate:** traded as a public company after June; Cursor deal closed; Starmind approved.
- **New Glenn:** explosion cause found (Aug); return to flight slipped to January 2027; Northstar and GS3 unveiled (Nov).
- **Blue Origin:** won the Mars network contract (Sep); left Orbital Reef (Nov); Amazon's 120-launch order and the $10 billion round (Dec); Blue Ring renamed Raven (Dec).

## Could not confirm

- **Starship V3 dry masses:** none published. Specific impulse figures are not V3-specific.
- **Falcon booster record:** whether any booster passed 37 flights after August.
- **Starlink:** laser data rate per link, and the exact direct-to-phone satellite count.
- **Starship lander reviews:** whether the critical design review (planned August 2026) was held, and whether "Cabin One" was finished by year-end.
- **Florida licence:** whether the FAA launch licence for LC-39A has been issued since 19 Dec.
- **New Glenn:** stage dry and propellant masses, and an exact return-to-flight day.
- **Blue Moon reviews:** whether Blue Origin's Q4 2026 design reviews happened.
- **Zero boil-off:** any 2026 test result.
- **Blue Alchemist:** the 2026 demonstration result.
- **xAI valuation at merger:** sources conflict ($250 billion versus $125 billion).
- **Blue Origin's 15 Dec article:** could not be opened.

## Sources

1. https://en.wikipedia.org/wiki/List_of_Starship_launches
2. https://en.wikipedia.org/wiki/Starship_flight_16
3. https://en.wikipedia.org/wiki/Starship_flight_15
4. https://en.wikipedia.org/wiki/Starship_flight_14
5. https://en.wikipedia.org/wiki/SpaceX_Starship
6. https://en.wikipedia.org/wiki/SpaceX_Raptor
7. https://satnews.com/2026/05/14/spacex-debuts-starship-v3-redefining-heavy-lift-launch-capability/
8. https://en.wikipedia.org/wiki/SpaceX_Super_Heavy
9. https://en.wikipedia.org/wiki/Starship_flight_17
10. https://en.wikipedia.org/wiki/Kennedy_Space_Center_Launch_Complex_39A
11. https://ntrs.nasa.gov/api/citations/20260009199/downloads/HLS%20IAC%202026%20Presentation%20FINAL.pdf
12. https://oig.nasa.gov/wp-content/uploads/2026/03/final-report-ig-26-004-nasas-management-of-the-human-landing-system-contracts.pdf
13. https://www.nasa.gov/missions/artemis/nasa-partners-accelerate-lander-development-for-2028-moon-missions/
14. https://en.wikipedia.org/wiki/Starship_HLS
15. https://en.wikipedia.org/wiki/Starship_Propellant_Transfer_Demonstration
16. https://marsprogress.com/starship/mars-plan/
17. https://universetoday.com/articles/spacex-completes-starship-double-catch-for-the-first-time-ushering-in-full-rocket-reusability
18. https://en.wikipedia.org/wiki/Falcon_9
19. https://en.wikipedia.org/wiki/Falcon_Heavy
20. https://en.wikipedia.org/wiki/List_of_Falcon_9_and_Falcon_Heavy_launches
21. https://en.wikipedia.org/wiki/SpaceX_Dragon_2
22. https://en.wikipedia.org/wiki/SpaceX_Crew-13
23. https://en.wikipedia.org/wiki/Polaris_Dawn
24. https://en.wikipedia.org/wiki/Starlink
25. https://keeptrack.space/starlink-satellite-count
26. https://nasa.gov/blogs/missions/2026/07/16/nasa-taps-spacexs-starlink-to-deliver-artemis-iii-imagery-from-orion
27. https://en.wikipedia.org/wiki/Initial_public_offering_of_SpaceX
28. https://en.wikipedia.org/wiki/SpaceXAI
29. https://satellitetoday.com/connectivity/2026/11/25/fcc-approves-spacexs-1-million-satellite-orbital-data-center-constellation
30. https://en.wikipedia.org/wiki/New_Glenn
31. https://en.wikipedia.org/wiki/List_of_New_Glenn_launches
32. https://en.wikipedia.org/wiki/2026_New_Glenn_rocket_explosion
33. https://www.therundown.ai/news/blue-origin-10b-funding-new-glenn
34. https://spaceflightnow.com/2026/11/05/blue-origin-reveals-new-kick-stage-engines-for-its-new-glenn-rockets/
35. https://en.wikipedia.org/wiki/BE-4
36. https://en.wikipedia.org/wiki/BE-3
37. https://en.wikipedia.org/wiki/BE-7
38. https://en.wikipedia.org/wiki/Blue_Moon_(spacecraft)
39. https://en.wikipedia.org/wiki/Blue_Moon_Pathfinder_Mission_1
40. https://satnews.com/2026/07/06/blue-origin-insulates-lunar-landers-from-launch-pad-recovery-fallout/
41. https://newspaceeconomy.ca/2026/12/17/blue-origin-renames-blue-ring-raven-nasa-lunar-missions/
42. https://en.wikipedia.org/wiki/Blue_Ring
43. https://www.satellitetoday.com/connectivity/2026/09/02/blue-origin-wins-award-for-nasas-mars-telecommunications-network/
44. https://en.wikipedia.org/wiki/Orbital_Reef
45. https://en.wikipedia.org/wiki/New_Shepard
46. https://en.wikipedia.org/wiki/Blue_Origin
47. https://www.satellitetoday.com/launch/2026/12/03/amazon-doubles-down-on-blue-origin-with-120-launch-order/
48. https://www.blueorigin.com/news/blue-alchemist-hits-major-milestone-toward-permanent-sustainable-lunar-infrastructure
49. https://en.wikipedia.org/wiki/2026_in_spaceflight
50. https://science.nasa.gov/science-research/heliophysics/nasas-escapade-completes-powered-earth-flybys-now-en-route-to-mars/
51. https://starlust.org/nasa-reveals-artemis-iii-and-iv-plans-as-spacex-blue-origin-race-to-2028-moon-landing/
52. https://www.nasa.gov/missions/artemis/blue-origin-moon-lander-completes-testing-at-nasa-vacuum-chamber/
