# 14 Starship: tests, data, what is still to be shown

Report of a research agent of 26 December 2026, unchanged but for its title and folder names. Only what is marked as read (R, READ) may enter the program, after the page has been opened again.

**Main finding: both stages were caught on one flight, exactly once: Flight 16, launched 21 Dec 2026, ship caught 22 Dec.** SpaceX: "Starship Flight 16 marked the first time that an orbital rocket has been recovered in its entirety." [M16]
- **Booster catches: 4.** B12 (F5), B14 (F7), B15 (F8), B23 (F16, the first V3).
- **Ship catches: 2.** S42 (F15, 14 Nov), S43 (F16, 22 Dec).
- **Orbital flights: 3.** F14, F15, F16. September's F14 was the first; no catch was attempted.
- **Reflown:** two older boosters (B14, B15). **No ship and no V3 booster has been reflown.** [SFN16]
- F16 was the "fifth and final Starship launch of 2026". [SFN16]

Marks: R = page opened; S = search summary only. R* = opened through a tool that returns extracts, so re-check wording before quoting.

**Source key**
- [Mn] R: SpaceX mission text, `https://content.spacex.com/api/spacex-website/missions/starship-flight-n` (F1: `/starship-flight-test`). Public page: spacex.com/launches/starship-flight-n
- [U:id] R: SpaceX posts, `https://content.spacex.com/api/spacex-website/updates`, by updateId. Public page: spacex.com/updates
- [W] R: https://en.wikipedia.org/wiki/List_of_Starship_launches (source of vehicle numbers)
- [W13], [W15], [W16] R: Wikipedia Starship_flight_test_13, Starship_flight_15 (tagged AI-generated), Starship_flight_16
- [SFN16] R*: https://spaceflightnow.com/2026/12/22/double-catch-historic-milestone-for-spacexs-revolutionary-starship-launcher/
- [SQ16] R: https://spaceq.ca/starship-flight-16-first-v3-booster-catch/
- [OIG] R: https://oig.nasa.gov/wp-content/uploads/2026/03/final-report-ig-26-004-nasas-management-of-the-human-landing-system-contracts.pdf

## 1. Flights

| # | Date (UTC) | Booster / ship | Achieved | Failed; stated cause | Change for next flight |
|---|---|---|---|---|---|
| 1 | 20 Apr 2023 | B7/S24 | Liftoff, ~39 km | Leak fires cut the link to the flight computer; destruct slow; pad foundation failed | Leak mitigation, fire suppression, requalified destruct system, flame deflector, hot staging, electric engine steering [U:starship-upgrades] |
| 2 | 18 Nov 2023 | B9/S25 | Full 33-engine ascent, hot staging, ~150 km | Booster: oxygen filter blockage. Ship: leak and fire during planned oxygen vent | Filtration, leak and fire protection [U:flight-2-report] |
| 3 | 14 Mar 2024 | B10/S28 | Full ship ascent, door test, header-to-main tank transfer, first entry | Booster: filter blockage, lost at 462 m. Ship: clogged roll valves, lost ~65 km; relight skipped | More filtration, extra roll thrusters, hot-stage jettison [U:flight-3-report] |
| 4 | 6 Jun 2024 | B11/S29 | Both soft splashdowns [M4] | – | – |
| 5 | 13 Oct 2024 | B12/S30 | **First booster catch**; ship splashdown [M5] | Chine damage, flap damage [W] | – |
| 6 | 19 Nov 2024 | B13/S31 | First in-space relight; both splashdowns | Catch aborted by tower health checks [M6] | Tower sensor protection (The Register, R: https://www.theregister.com/2025/01/06/spacex_starship_test/) |
| 7 | 16 Jan 2025 | B14/S33 | **Catch 2** | Ship: harmonic response stronger than in testing, leaks, fire | 60 s static fire, new feedlines, thrust target, vents, purge [U:flight-7-report] |
| 8 | 6 Mar 2025 | B15/S34 | **Catch 3** | Ship: centre-engine hardware failure. Booster relights: igniter thermal conditions | Joint preload, purge, drain; igniter insulation [U:flight-8-report] |
| 9 | 27 May 2025 | B14-2/S35 | First booster reflight (29 of 33 engines reused); ship full ascent | Booster: ~17° angle of attack overloaded transfer tube. Ship: tank-pressurisation diffuser failed | Lower angle; diffuser redesigned, tested >10× life [U:flight-9-report] |
| 10 | 26 Aug 2025 | B16/S37 | "Every major objective was met"; first payload deployment; relight [M10] | Aft damage [W] | – |
| 11 | 13 Oct 2025 | B15-2/S38 | All major objectives; new landing-burn sequence; bank manoeuvre [M11] | – | V3 |
| 12 | 22 May 2026 | B19/S39 | First V3, Pad 2; ship splashdown on two engines | Booster partial boostback, hard impact; one ship vacuum engine lost; relight not done [M12, W] | FAA closed 13 Jul. Causes: heat effects on propulsion parts, wrong engine alarm settings; four corrective actions (S: https://www.barchart.com/story/news/3263559/faa-closes-spacex-starship-flight-12-investigation-clears-flight-13-for-launch). Startup sequence modified [M13] |
| 13 | 24 Jul 2026 | B20/S40 | 20 real Starlink V3 (suborbital); relight; ship intact, later recovered [M13, W13] | Booster landing-burn relight incomplete, hard impact; **cause not found** | "Upgrades and software changes", undetailed |
| 14 | 28 Sep 2026 | B21/S41 | **First orbit**, 26 satellites, first deorbit burn, Pacific splashdown | Ship vacuum engine shut down early (**cause not found**); six orbits cut to under two; booster relit 31/33, then 11/13 [M14, W] | – |
| 15 | 13 Nov 2026 | B22/S42 | **First ship catch**, 22.5 h, 26 satellites | "The boostback burn ended early due to low fuel mass, with the root cause under investigation"; booster diverted offshore [M15]. Musk: slight engine underperformance [W15] | Two fewer satellites; most booster engines cut 1 s earlier; more reserve [W16, SQ16] |
| 16 | 21 Dec 2026 | B23/S43 | **Both caught**, 24 satellites | One centre engine failed to light for landing, compensated; ~2 of ~19,000 tiles lost [SFN16] | – |

Versions: F1–6 were V1. F7–11 were second-generation ships on **first-generation** boosters [M11]; Wikipedia labels those boosters "Block 2". F12 onward are V3.

F16 times: booster caught ~6.5 min after liftoff; ship ~22 h 32 min, 2:46 pm EST.

Contradictions:
- F16 orbits: 14 [SFN16], about 15 [W, SQ16].
- F13 landing burn: 10 of 13 engines [W13], five (Wikipedia, main Starship article), "a subset" [M13].
- "Four misses this year" headlines: only F15 aborted a tower catch; F12–14 were planned as sea landings.
- Reflight plan: SpaceFlightNow's launch-day page says none stated; two days later it reports Musk saying both F16 stages "will be reflown".

## 2. Still to be demonstrated

No single official ordered list was found. Order below is my compilation.

| Step | Published status |
|---|---|
| First Florida launch (F17, B24) | LC-39A complete, B24 there for tanking tests [SQ16]; "as soon as late January" [SFN16]. The ship's static fires in Texas finish in January [U:starship-to-florida] |
| Ship reflight | Goal "early next year" [SFN16]. S42 goes on display, so not that ship |
| V3 booster reflight | Not done; work and time needed not stated [SFN16] |
| Long-duration flight | Extended time in orbit, measuring propulsion and thermal behaviour, storage, boil-off [U:moon-and-beyond]. Targeted 2026; no such dedicated flight found |
| Ship-to-ship transfer | Not attempted; planned 2027 [SFN16]; early 2027 per Shotwell, 20 Oct (R: https://newspaceeconomy.ca/2026/10/21/spacex-targets-weekly-starship-launches-in-2027-and-early-orbital-refueling-tests/). Slipped from Mar 2025 to Mar 2026 [OIG], then missed |
| Artemis III | Low-orbit docking test with a Starship test lander, 2027. Passive docking unit fit-checked with Orion's adapter (R*: https://www.nasa.gov/blogs/missions/2026/12/23/nasa-advances-artemis-iii-rocket-test-preparations-spacecraft-build/) |
| Depot and tankers | "More than 10" tankers; target one every 6 days; begins >200 days before crew launch [OIG]. Wikipedia: 6–22 |
| Uncrewed lunar landing | Must land precisely, transmit health for 2 h, **and ascend**. Life support, airlocks and elevator not required [OIG]. Within 100 m of target (R: https://ntrs.nasa.gov/api/citations/20250008727/downloads/IAC%2025%20B3%201%20v3.pdf). OIG expected end 2026; no current firm date found |
| Crewed landing, Artemis IV | 2028 (S) |
| SLC-37 | First tower standing; SpaceX "very confident" of flying in 2027 [SQ16] |
| Mars | Crewed flyby announced, no date [U:first-starship-interplanetary-mission]; uncrewed landing date to be announced [W] |

**Transfer demonstration**
- A first ship launches and stays up; a second launches, meets it and docks. Hardware: four docking drogues on V3, probes on tankers, DragonEye sensors, radio-frequency propellant gauges [U:moon-and-beyond, U:starship-v3].
- A NASA paper says the long-duration objectives may come first, with transfer at the end (same NTRS link).
- Second launch three to four weeks later, transfer by pressure difference: Wikipedia only (R: https://en.wikipedia.org/wiki/Starship_Propellant_Transfer_Demonstration).
- Amount to be moved and settling thrust: **not found**.
- Only precedent: ~5 t of liquid oxygen between tanks inside one ship, F3 [U:moon-and-beyond].

GAO-26-108556 (Jul 2026) could not be opened. Search summary: SpaceX more than a year behind on design review, long-duration, transfer and uncrewed landing; transfer is a top risk (S: https://www.gao.gov/assets/gao-26-108556.pdf). Whether the August 2026 critical design review took place: not found.

**Licensing**
- Boca Chica assessment covers up to 25 launches a year; a proposal for 100, later 456, is under review (R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship).
- LC-39A impact statement covers up to 44 a year; this is not itself a licence (R: https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc).

## 3. What flights yield

**Starship: experiment, measurement, use**

| Experiment | Result or use |
|---|---|
| Tiles removed; metallic tiles, one actively cooled; catch fittings; tapered tile edge after F6 hot spots; rear flaps stressed at peak entry pressure (F9 plan, R: https://www.asdnews.com/news/aerospace/2025/05/23/starships-ninth-flight-test) | Before F15, SpaceX said "dozens" of removed tiles and harsher entries showed "a significant factor of safety" [U:starship-catch] |
| Booster descent angle ~17° (F9) | Structural limit found; angle lowered |
| Centre engine deliberately disabled (F10) | Backup engine worked [M10]; F16 later needed similar compensation [W16] |
| Boostback run to oxygen depletion (F14) | Booster performance limit [M14] |
| Satellites photographing the heat shield (F12–16) | One input to the go for return [U:starship-catch] |
| S40 recovered from sea | Heat-shield samples and data [W13] |
| S42 engines test-fired | One fired about a week after flight, "very little refurbishment"; more than a dozen tests since [SQ16] |

Instrumentation: "More than 500 physical sensors" for temperature, pressure, acceleration "and more" [U:orbital-starship]. V3 adds ~50 camera views and a 480 Mbps link [U:starship-v3]. Reports also cite tank and nosecone pressure, methane level, attitude error, igniter thermal conditions.

Not published: raw data, tile temperatures, heat flux, propellant residuals, boil-off rates.

**Falcon 9** (R: https://en.wikipedia.org/wiki/Falcon_9_first-stage_landing_tests)

| Flight | Lesson |
|---|---|
| 29 Sep 2013 | Three-engine entry burn worked; roll exceeded control and fuel was flung outward |
| CRS-3, Apr 2014 | Legs and stronger nitrogen thrusters; zero-speed water touchdown |
| Sep 2014 | Three burns: boostback, entry, landing |
| CRS-5, Jan 2015 | Hit ship hard; fin hydraulic fluid ran out |
| Orbcomm-2, Dec 2015 | First ground landing |
| Jason-3, Jan 2016 | Leg latch failed, possibly ice |

CRS-6 cause not verified.

**NASA–SpaceX data sharing** (R: https://ntrs.nasa.gov/api/citations/20170008535/downloads/20170008535.pdf)
- Two flights reconstructed. Measured: chamber pressure, attitude and rates, thrust-vector commands and responses, temperature, heat flux, external pressure, strain; plus infrared imagery from two aircraft.
- NASA ran four flow codes **before** seeing the flight data, then compared. The codes tended to over-predict thrust. This is a good model for a "predict, fly, compare" loop.

**NASA structure**
- Shuttle: a Detailed Test Objective is "a test or measurement made to verify the function of a vehicle system for certification"; a Detailed Supplementary Objective ranks lower (R: https://ntrs.nasa.gov/citations/19850016437).
- Artemis I: four ranked priorities, then Flight Test Objectives and Development Flight Test Objectives, each scored fully / partially / not achieved. Orion's 123: 81 full, 25 partial, 15 open, 2 not achieved; 19 of the partial to repeat on Artemis II (R: https://ntrs.nasa.gov/api/citations/20230012789/downloads/IAC%202023Artemis%20I%20paper-FINALSTRIVES.pdf).
- Artemis II post-flight: laser scans of heat-shield recession, X-ray, sample extraction; char loss down by a factor of ten (R: https://www.nasa.gov/missions/artemis/artemis-2/rigorous-analysis-confirms-nasas-artemis-ii-heat-shield-performance/).

**FAA mishap process** (R: https://www.faa.gov/space/compliance_enforcement_mishap)
- Triggers include "Failure to complete a launch or reentry as planned".
- Operator preserves data, files a preliminary written report within five days, finds root cause and corrective actions.
- Return to flight either when the final report is accepted, or by a separate FAA determination while the investigation stays open.
- FAA findings for F13–F16: not found.
- OIG: each mishap costs an estimated 1–3 months.

## 4. Operating limits

| Item | Published | Achieved |
|---|---|---|
| Payload | V3 designed for 100 t fully reusable (S: SEC filing https://www.sec.gov/Archives/edgar/data/1181412/000162828026040364/spaceexplorationtechnologib.htm) | 26 satellites, ~44 t: Wikipedia **extrapolation**, not SpaceX's figure. F16: 24, ~40.6 t |
| Satellites per ship | Up to 60 eventually [SFN16] | 26 |
| Payload bay | 2020 guide: 9 m outer diameter, up to 22 m extended height (R, secondary: https://www.universetoday.com/145548/want-to-buy-flights-on-starship-heres-the-new-spacex-payload-users-guide-no-prices-unfortunately); 8 m usable diameter (S) | That guide shows a clamshell; flown ships use the PEZ dispenser. **V3 door and bay dimensions not found** |
| Weather limits | **No numeric limits found.** Do not substitute Falcon's or SLS's | F13 delayed by weather |
| Pad turnaround | 12–24 days needed, not yet shown as of Mar 2026 [OIG] | Gaps in 2026: 63, 66, 46, **38** days (calculated) |
| Booster reuse | Future boosters "multiple launches per day" (asdnews, above) | B14 131 days, B15 221 days between flights (calculated) |
| Rate | About weekly in first half of 2027 [SFN16] | Five in 2026 |

**Booster catch criteria:** healthy booster and tower, plus "a final manual command from the mission's Flight Director" before boostback ends; otherwise it defaults offshore (R: https://www.digitaltrends.com/space/spacex-starship-sixth-test-flight/). "Thousands" of criteria [M5]; thresholds not published.

**Ship return criteria** [U:starship-catch]
- Checked: engine health, power and communications, computers and navigation sensors, tank and feedline integrity, tank pressure, attitude control.
- Go/no-go before orbit insertion. Early splashdown zones: Hawaii (early and late), Chile (mid-mission).
- After deorbit: deliberate tumble, or late diversion to the Gulf.

## Limits of this work
NASASpaceflight.com, SEC and GAO documents could not be opened; SpaceNews was paywalled. Vehicle numbers and several F13–F16 details rest on Wikipedia. Pre-flight objectives for F12–F16 come from SpaceX planned timelines and posts, not a formal list. No project file was changed; downloads are in (temporary folder) with four small helper scripts in (temporary folder)
