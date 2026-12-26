# 23 The ground part of satellites

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

**Marks.** R = page opened. S = search result only. CALC = my arithmetic. memory = not checked.

**How pages were read.** Almost all R pages went through a summarising page reader, not raw text. Only [2], [41] and [42] were read as raw PDF text. Re-open any figure before a register entry (D-80).


## Main findings
1. **Mars relay has thinned sharply.** MAVEN was declared lost on 3 June 2026 and Odyssey was ended on 7 December 2026. In Feb–May 2026 ESA's Trace Gas Orbiter (TGO) carried about 70 % and MRO about 27 % of rover data (CALC from [34]).
2. **One 70 m deep-space dish is out.** DSS-14 (Goldstone) has been offline since 16 September 2025; NASA gives October 2028 for the end of the repair and upgrade period [1].
3. **The licence clocks are exact and usable as steps:** ITU 7 years, 90 days, then 10 % / 50 % / 100 % at +2 / +5 / +7 years [41][42]; FCC 50 % in 6 years, all in 9 [44].
4. **Polar-station advantage is published only in words:** Svalbard sees all 14 daily passes [15]; a mid-latitude station sees a satellite "several times each day", with a typical 14-minute pass [22].

## A. What each kind of satellite needs

| Kind | Must exist | Numbers from real systems | Loss when one part is missing |
|---|---|---|---|
| GEO communications | Control centre, TT&amp;C stations, gateways, user terminals, landing rights | ViaSat-3 F1: reflector fault left "less than 10 %" of throughput [38] R | MUOS terminals (report 15) |
| LEO broadband | Control, gateways or laser links, terminals, a licence per country | OneWeb: 654 satellites, 38–39 gateways in service in 2025, 5 more needed for full global coverage (S). Amazon Leo: no gateway count published (S) | No gateway in view and no laser link: no service there. No published percentage |
| Direct-to-phone | Gateways, partner operator's spectrum, national authorisation | AST: more than 60 gateways deployed, installed or planned (Dec 2026); about 25 satellites give non-continuous service, 45–60 continuous; service moved to early 2027 (S) | Below about 45 satellites: service only part of the day (S) |
| Navigation | Control centres, TT&amp;C, uplink stations, monitoring network, time and geodesy references | Galileo: 2 control centres (Oberpfaffenhofen, Fucino); 6 TT&amp;C stations with 13 m S-band dishes; 5 uplink sites with 3 m C-band dishes; 24 nominal satellites in 3 planes [51][52] R. BeiDou: 1 master, 2 upload, 30 monitor stations (S, older generation); inter-satellite links allow stations inside China only (S) | Galileo 5 and 6 (section D) |
| Earth observation, optical | Control, X-band stations, processing centre | Landsat: 5 stations; Svalbard sees "every orbit" [22] R. Planet: 15 sites, 2,800 contacts a day, 15 TB a day (S, 2020–21) | Data wait for the next station |
| Earth observation, radar | Same, plus high downlink volume | Sentinel-1: Matera, Maspalomas, Svalbard, Inuvik; laser relay (EDRS) at 1.8 Gbit/s (S). ICEYE: not found | Sentinel-1B: radar power failure, 100 % lost [39] R |
| Weather, GEO | Two operations sites, backup site, rebroadcast | GOES-R: Suitland, Wallops, backup at Fairmont; 6 new and 4 upgraded antennas [53] R | Backup takes over [53] R |
| Weather, polar | Polar stations north and south | JPSS: Svalbard and McMurdo, Troll as substitute; a missed polar station delays data by half an orbit, about 50 minutes (S) | Latency, not loss |
| Science at L2 | Deep-space network, science centre | Webb: 34 m DSN dishes, 2–3 contacts a day of 2–6 h [31] R; up to 57 GB a day, 68 GB recorder (S) | Recorder fills in about 1.2 days without contact (CALC from S figures) |
| Science in LEO | Relay satellites, control, science centre | Hubble: 18 GB a week, 1 Mbit/s recorded data through TDRS, five emergency ground stations [33] R | Without relay: brief station passes only |
| Relay | Its own ground terminal; users with matching radios | TDRS: 15 % → 85 % → over 99 % of each orbit [21] R. Queqiao-2: 4.2 m dish, 100 Mbit/s Ka-band to Earth [36] R | Far side or Mars surface: 0 % of high-rate data |
| Crewed station | Relay satellites, control centre | Tianlian: 9 operational of 12 launched; three first-generation satellites gave 70 % of the orbit against 15 % without [9] R | Falls to station passes, about 15 % [9][21] R |
| University small satellite | One station, frequency licence | US streamlined rule: at most 10 satellites, 180 kg, 6 years, 600 km or propulsion [45] R | Never heard from: 18–30 % (report 15) |

GPS, Starlink and TDRS-terminal figures are in report 15. Iridium: 66 active satellites, 6 planes, 781 km, four Ka-band cross-links each, 5 gateways listed [54] R.

## B. Networks

**Rentable or agency networks**

| Network | Sites and antennas | Bands | Source |
|---|---|---|---|
| KSAT | "More than 270 antennas at 26 sites" (Feb 2023); "28 locations" (Aug 2024) | S, X, Ka | [14][15] R |
| Svalbard | 78°13′47″N 15°24′28″E; "over 160 antennas"; civil satellites only under its concession | C, L, S, X, K | [15][16] R |
| Troll | 72°S; four antennas added in 2023; with Svalbard gives two contacts per orbit | – | [14][16] R |
| SSC | 11 own stations with coordinates (below), plus 10 partner stations | Not on page | [17] R |
| AWS Ground Station | 11 sites: Alaska, Bahrain, Cape Town, Dubbo, Hawaii, Ireland, Ohio, Oregon, Punta Arenas, Singapore, Stockholm. Seoul ended 16 June 2026. No coordinates | S 2200–2290 MHz, X 7750–8500 MHz (S) | [12] R |
| Azure Orbital | Ended 18 December 2024; antennas sold (S). Microsoft's page now redirects to the retirement notice | – | [13] |
| Leaf Space | 40+ stations at 20+ locations (S) | – | – |
| ATLAS | Not found | – | – |
| NASA Near Space Network | Serves out to 2 million km. TDRS closed to new missions on 8 Nov 2024; 7 active TDRS. Commercial ground providers: Intuitive Machines, KSAT, SSC, Viasat. Commercial relay targeted by 2031 | S, Ku, Ka | [19][20][21] R |
| ESA Estrack | Kourou, Kiruna, Santa Maria, a 4.5 m dish at New Norcia; rented time at South Point, Santiago, Troll, Svalbard, Dongara | S, X | [4] R |
| ISRO ISTRAC | Bengaluru, Lucknow, Mauritius, Sriharikota, Port Blair, Thiruvananthapuram, Brunei, Biak. Byalalu deep-space dishes 32 m, 18 m, 11 m (S) | – | [10] R |
| JAXA | Seven domestic sites, including Katsuura, Masuda, Okinawa and Usuda/Misasa; overseas Kiruna, Maspalomas, Mingenew, Santiago. Usuda 64 m, Misasa 54 m (S) | – | [11] R |
| China | Yuan Wang 3, 5, 6, 7 active. SSC ended Chinese contracts at Kiruna, Santiago and Dongara (announced 2020) | – | [7][8] R |

SSC coordinates [17] R: Clewiston 26.75, −81.05; Esrange 67.88, 21.07; Inuvik 68.32, −133.54; Irbene 56.56, 21.86; North Pole (Alaska) 64.80, −147.50; Punta Arenas −52.93, −70.85; Santiago −33.15, −70.66; Siracha 13.10, 100.93; South Point 19.01, −155.66; Western Australia −29.05, 115.35; Stockholm 59.21, 18.08.

**Polar against mid-latitude**
- Svalbard is "the only station in the world that can communicate with satellites on each of their 14 daily passes" [15] R.
- At Sioux Falls a Landsat pass "lasts 14 minutes from horizon to horizon" and occurs "several times each day" [22] R.
- Upper bound at Svalbard: 14 × 14 = 196 minutes a day (CALC; real passes are shorter).
- No published minutes-per-day table for a mid-latitude station was found. Four to six passes a day is memory.

**Deep space**

| Network | Stations | State at end of 2026 |
|---|---|---|
| NASA DSN, Goldstone (35°25′36″N 116°53′24″W, S) | DSS-14 (70 m); DSS-23, 24, 25, 26 (34 m) | DSS-14 offline since 16 Sep 2025; repair $4.1–4.6 million; upgrade period "expected to be completed by October 2028" [1] R. DSS-23 began work 3 Aug 2026 [3] R |
| DSN, Canberra (35°24′05″S 148°58′54″E, S) | DSS-43 (70 m); DSS-34, 35, 36 | DSS-43 listed with 100 kW S-band and 80 kW X-band and no pending mark [2] R (my reading of a chart). DSS-33 due 2029 [3] R |
| DSN, Madrid (40°25′53″N 4°14′53″W, S) | DSS-63 (70 m); DSS-53, 54, 55, 56, 65 | DSS-63 at 20 kW; 80 kW upgrade "TBD" [2] R. No outage found |
| ESA | New Norcia 1, Cebreros, Malargüe, all 35 m | X-band; Ka receive at two [4] R. New Norcia 3 inaugurated Oct 2025, service "in 2026" (S); entry not confirmed |
| China | Jiamusi 64 m; Kashgar four 35 m dishes (equal to about 66 m); Neuquén, Argentina, 35 m and 13.5 m | [6][7] R |

- Dishes in service: 12 of 34 m and 2 of 70 m (CALC from [1][2][3]).
- **Contradiction:** the August 2026 chart shows "05/28" in the DSS-14 column; NASA's text says October 2028.
- **Contradiction:** other sources give 66 m for Jiamusi (memory).

## C. Commissioning

**Standard steps (my synthesis from the cases below)**

| Step | Ground contact needed? | Typical time |
|---|---|---|
| Separation, automatic Sun pointing, solar array | No (automatic) | Minutes |
| First signal | Yes | Minutes to hours |
| Early orbit phase: health checks, deployments | Yes, near-continuous | 2–5 days |
| Orbit raising | Yes, periodic | GEO chemical about 2 weeks; GEO electric 4–7 months; LEO constellation weeks |
| Platform and payload tests, calibration | Yes | 1–4 months |
| Handover to operations | Review | Day 60 to day 290 |

**Published timelines**

| Satellite | Timeline | Source |
|---|---|---|
| Sentinel-2C | Launch 5 Sep 2024 03:50 CEST; separation 04:48; first signal 05:02 (14 minutes); array confirmed in the first 12-minute contact via Troll; early orbit phase ended Friday evening; commissioning about three months | [24] R |
| Landsat 9 | Day 0–30 activation and manoeuvres; 30–60 first images and cross-calibration; 60–120 verification; 120 acceptance review; 130 instrument handover; 280 ownership passes to USGS | [23] R |
| Galileo 29 and 30 | Launch 28 Apr 2024; final slots 24 June (57 days); test review 21 Aug (115 days); in service by 5 Sep (130 days) | [25] R, CALC |
| GPS III SV-07 | Launch 16 Dec 2024, set healthy 22 Jan 2025: 37 days | S, CALC |
| SWOT | Launch 16 Dec 2022; science orbit July 2023; science phase from 26 July 2023 (222 days) | [28] R, CALC |
| PACE | Launch 8 Feb 2024; 60-day checkout planned; data public 11 Apr 2024 (63 days) | S |
| Eutelsat 172B (Airbus, all-electric) | Launch 1 June 2017; electric raising from 8 June, "four-month phase"; service planned November 2017; "almost six times less propellant" | [27] R |
| GEO chemical | GOES-19: 12 days to geostationary orbit | CALC from report 15 |
| Starlink batch | Raising begins "within days after insertion"; shells now at 463–485 km | [30] R |
| Starlink, 2019 batch | 440 km to 550 km in three to four weeks | S |
| OneWeb | 450 km to 1,200 km in "about a month" | S |
| Chandrayaan-3 | Launch 14 July 2023; translunar injection 1 Aug (day 18); lunar orbit 5 Aug (22); lander separation 17 Aug (34); landing 23 Aug (40) | [26] R, CALC |
| Deep-space craft | Psyche planned 100 days of initial checkout; Dawn 80 days | S |

**Waiting without contact**
- Webb's array opened "approximately 30 minutes after launch", then "power positive" [32] R. The automatic trigger at 33 minutes and a battery lasting "only a few hours" are S.
- A general "must acquire the Sun within N minutes" figure was not found. The 30- and 45-minute CubeSat waiting rules could not be confirmed.

## D. Reached orbit, could not do the job

| Reason | Case | What was lost | Source |
|---|---|---|---|
| Wrong orbit | Galileo 5 and 6, 22 Aug 2014 | Orbit 13,713 × 25,900 km. Recovered with 11 manoeuvres in 17 days, lowest point raised over 3,500 km; ground track repeats every 20 days instead of 10; first signal 29 Nov 2014 | [37] R |
| Wrong orbit | Starlink, 11 July 2024 | 20 satellites left at about 135 km; all lost | S |
| Wrong orbit (drag) | Starlink, 3 Feb 2022 | 38 of 49 lost after a geomagnetic storm | S |
| Deployment | ViaSat-3 F1, launched April 2023 | "Less than 10 %" of throughput; $420 million insured; no replacement | [38] R |
| Deployment | Lucy array 353–357° of 360°; JUICE radar antenna stuck April 2023; Galileo probe antenna 1991, 134,000 bit/s planned | Lucy and JUICE continued; Galileo fell to tens of bit/s | S |
| Power | Inmarsat-6 F2, 2023, during orbit raising | Never entered service; $348 million insured | [38] R |
| Power | Sentinel-1B, 23 Dec 2021 | Radar 28 V bus unrecoverable; mission ended 3 Aug 2022 | [39] R |
| Ground not ready | MUOS, GPS OCX | See report 15 | – |
| Ground not ready | SBIRS staring sensor | Not fully usable until 2016–17 | S |
| No relay | Mars rovers | No line of sight to Earth "about 12 hours per day"; links up to 2 Mbit/s | [34] R |
| Licence | Swarm, 12 Jan 2018 | Four satellites launched after an FCC denial (Dec 2017, tracking concerns); $900,000 penalty; three years of pre-launch reports | [40] R |
| Licence | Boeing, 2023 | Gave up a 147-satellite licence; paid $2.2 million | [46] R |
| Landing rights | Namibia, 23 Mar 2026 | Starlink service licence and spectrum refused; cease-and-desist Nov 2024 | [47] R |
| Landing rights | South Africa | 30 % local ownership rule; no licence | S |
| Sanctions, jamming | Iran, Russia | Iran jammed terminals (Jan 2026); unregistered terminals cut off in Ukraine (Feb 2026) | S |
| Interference limits | ITU Article 22 power limits protecting GEO | Under study; no rule change agreed for 2027 | S (sources conflict) |

**Mars relay, megabits per day [34] R**

| Orbiter | Through 2025 | Feb–May 2026 | Share Feb–May 2026 (CALC) |
|---|---|---|---|
| TGO (ESA) | 1,562.7 | 2,228.1 | 69.9 % |
| MRO | 447.5 | 850.6 | 26.7 % |
| Odyssey | 170.4 | 107.3 | 3.4 % |
| MAVEN | 897.5 | 0 | – |
| Mars Express | Backup | Backup | – |

- MAVEN: last heard 6 Dec 2025, declared ended 3 June 2026 [34] R.
- Odyssey: end-of-mission command 7 Dec 2026 after a second reaction-wheel fault [35] R.
- Left: TGO and MRO, with Mars Express as backup. Odyssey's share was small.
- **Contradiction:** one outlet gives MAVEN 18 % of surface data; the NASA table gives 29 % through 2025 (CALC).

## E. Licences as steps

| Step | Rule | Time | Source |
|---|---|---|---|
| ITU 1: advance publication or coordination request | Starts the clock | Day 0 | [42] R |
| ITU 2: coordination | Comments from other administrations | 4 months (S) | – |
| ITU 3: notification | Planned date of use at most 3 years after notification | – | [42] R |
| ITU 4: bring into use | Within 7 years of step 1. One satellite, able to transmit and receive, kept in the notified position or plane for 90 continuous days; confirm within 30 days | 7 years | [42] R |
| ITU 5: suspension | At most 3 years; tell the Bureau within 6 months, or the period shrinks day for day | – | [42] R |
| ITU 6: milestones (constellations) | 10 % at 7-year limit + 2 years; 50 % at + 5; 100 % at + 7; each plus 30 days to report. Failure: number of satellites reduced | – | [41] R |
| US launch | FAA decision within 180 days of an accepted application; pre-application is not counted | 180 days (S) | – |
| US operation, Part 25 | GEO: in operation within 5 years. Constellation: 50 % within 6 years, the rest within 9 | – | [44] R |
| US small-satellite route | 10 satellites or fewer; 180 kg; 6 years in orbit; 600 km or below, or propulsion; 10 cm or larger; collision probability 0.001 or less | – | [45] R |
| US debris | Disposal within 5 years of mission end, for satellites launched after 29 Sep 2024 | – | S |
| US remote sensing (NOAA) | Tier 1, 2 or 3 by whether the same data already exist elsewhere; tier set within 7 days of a complete application | Decision time not found | [48] R |
| UK | Orbital operator licence from the CAA; fee £6,500; €60 million insurance for a standard mission (S) | About nine months per one search result; the opened page gives none | [49] R |
| France | Authorisation for launch, control in orbit and return; CNES checks conformity; law of 4 June 2008, technical rules revised 28 June 2024 | Not published | [50] R |
| China | Not found | – | – |

**Real durations**
- Swarm applied April 2017 and was denied December 2017: 8 months [40] R.
- Amazon's grant date is 30 July 2020 (CALC from the 6-year rule and report 15).
- US experimental (Part 5) and amateur (Part 97) durations: not found.

## F. Contact figures for validation

| Link | Published figure | Source |
|---|---|---|
| LEO before relay satellites | About 15 % of each orbit | [21] R |
| LEO through TDRS | 85 % with two satellites; over 99 % after Guam (1998) | [21] R |
| Hubble | 18 GB a week; 10–20 downlinks a day (S); up to 91 % coverage (S, old) | [33] R |
| Chinese station through Tianlian | 70 % with three first-generation satellites; up to 30 minutes per satellite per pass (S). Current figure not found | [9] R |
| Polar LEO over Svalbard | 14 of 14 passes | [15] R |
| Landsat at Sioux Falls | 14 minutes per pass, several a day | [22] R |
| LRO at White Sands | 100 Mbit/s through an 18 m dish; 55 GB a day for the camera (S) | – |
| Webb | 2–3 contacts a day, 2–6 h each | [31] R |
| Mars rovers | Table in D; MRO 1–3 and TGO 2–4 relay passes a day | [34] R |
| Queqiao-2 | Planned eight hours of contact per 12-hour orbit. Infobox orbit: 254 × 16,941 km, 26.18 h | [36] R |

**Contradiction:** Queqiao-2's period is given as 12, 24 and 26.18 hours within one article.

## G. Rules a simulation can use

**Calculable from geometry and the list of what exists**
1. Contact fraction = time a control station or relay is above the horizon ÷ orbit time. Check against 15 %, 85 %, 99 % [21].
2. Passes per day for each station from latitude and orbit. Check against Svalbard 14 of 14 [15] and 14 minutes per pass [22].
3. Data delivered = the smaller of data collected and contact time × link rate. A recorder that fills stops collection (Webb: 57 GB a day against 68 GB, S).
4. Latency = time to the next station pass (JPSS: half an orbit, about 50 minutes, S).
5. Navigation: service only inside the designed orbit; an off-design orbit changes the ground-track repeat (Galileo 5 and 6, 20 days instead of 10 [37]).
6. Broadband and direct-to-phone: service at a place = satellite in view AND (gateway in view OR laser path) AND national licence AND terminal.
7. Lunar far side and Mars surface: high-rate data = 0 without an orbiter in view; volume = passes × rate.
8. Licence state: ITU and FCC clocks as dated steps; missing a milestone reduces the licensed number [41][44].
9. Commissioning: not in service before the published day for its class (table C).

**To be stated as published fact, not calculated**
- ViaSat-3 F1 "less than 10 %" [38]; Sentinel-1B 0 % [39]; MUOS and OCX (report 15).
- Mars relay megabits per day [34].
- The DSS-14 outage [1].
- Early-failure rates (report 15), as reference only.
- Country refusals [47].

## Not found
- Minutes per day at a mid-latitude station; KSAT's current antenna total; ATLAS, ICEYE and Meteosat ground figures.
- BeiDou-3 and Galileo monitoring-station counts; Amazon Leo gateway count.
- A battery-survival figure after separation.
- NOAA, UK and French decision times; China's licence steps; Part 5 and Part 97 durations.
- Whether Galileo 5 and 6 were later admitted to service.
- Current status pages for DSS-43 and DSS-63.
- A SkyTerra case; any deployment failure on Sentinel-1A or 1B (1B was a power failure).
- These would not open: FCC pages, the FAA blog, KSAT's own site, the Space Force GPS page, NOAA operations notices.

## Sources (opened unless marked S)
1. https://www.nasa.gov/directorates/somd/space-communications-navigation-program/nasa-concludes-antenna-mishap-investigation-releases-report/
2. https://rapweb.jpl.nasa.gov/Planning/DSN_Assets_and_Capabilities-v2.2026-08.pdf
3. https://www.jpl.nasa.gov/news/new-next-gen-dish-adds-muscle-to-nasas-deep-space-network/
4. https://www.esa.int/Enabling_Support/Operations/ESA_Ground_Stations/Estrack_ground_stations
5. (S) https://www.esa.int/Newsroom/Press_Releases/ESA_inaugurates_deep_space_antenna_in_Australia
6. https://en.wikipedia.org/wiki/Chinese_Deep_Space_Network
7. https://features.csis.org/hiddenreach/china-ground-stations-space
8. https://en.wikipedia.org/wiki/Yuan_Wang-class_tracking_ship
9. https://en.wikipedia.org/wiki/Tianlian
10. https://www.isro.gov.in/ISRO_EN/ISTRAC.html
11. https://track.sfo.jaxa.jp/en/facilities/index.html
12. https://docs.aws.amazon.com/ground-station/latest/ug/aws-ground-station-antenna-locations.html
13. (S) https://www.datacenterdynamics.com/en/news/microsoft-retires-ground-station-services-sells-antenna-to-sli/ ; redirect seen at https://learn.microsoft.com/en-us/azure/orbital/about-ground-stations
14. https://satnews.com/2023/02/07/ksat-expands-their-global-ground-network-including-four-antennas-in-antarctica/
15. https://www.esa.int/ESA_Multimedia/Images/2024/08/KSAT_ground_station_in_Svalbard
16. https://en.wikipedia.org/wiki/Svalbard_Satellite_Station
17. https://sscspace.com/services/satellite-ground-stations/our-stations/
18. (S) https://leaf.space/about-us/
19. https://www.nasa.gov/technology/space-comms/what-is-the-near-space-network/
20. https://www.nasa.gov/missions/tdrs/nasa-to-embrace-commercial-sector-fly-out-legacy-relay-fleet/
21. https://www.nasa.gov/missions/tdrs/tdrs-an-era-of-continuous-space-communications
22. https://www.usgs.gov/landsat-missions/landsat-data-space-earth
23. https://www.usgs.gov/media/images/landsat-9-commissioning-and-operations-phases-after-launch
24. https://www.esa.int/Enabling_Support/Operations/A_smooth_start_to_life_in_orbit_for_Sentinel-2C
25. https://www.esa.int/Applications/Satellite_navigation/New_Galileo_satellites_operational_after_successful_in-orbit_testing
26. https://www.isro.gov.in/Chandrayaan3.html
27. https://satnews.com/2017/10/11/airbus-electric-eutelsat-172b-super-speedy-satellite-makes-geostationary-orbit-in-record-time/
28. https://cnes.fr/en/projects/swot
29. (S) https://pace.gsfc.nasa.gov ; https://ntrs.nasa.gov/citations/20240011486
30. https://space-safety.starlink.com/docs/space-safety-articles/constellation_altitudes
31. https://science.nasa.gov/mission/webb/science-overview/science-explainers/how-do-we-communicate-with-webb
32. https://science.nasa.gov/blogs/webb/2021/12/25/solar-array-deployed
33. https://science.nasa.gov/mission/hubble/observatory/design/design-communications/
34. https://science.nasa.gov/mars/mars-relay-network/
35. https://earthsky.org/space/mars-odyssey-mission-ends/
36. https://en.wikipedia.org/wiki/Queqiao-2
37. https://www.esa.int/Applications/Satellite_navigation/Galileo_satellite_recovered_and_transmitting_navigation_signals
38. https://www.satellitetoday.com/content-collection/viasat-to-recover-just-10-of-viasat-3-no-plans-for-a-replacement-satellite/
39. https://www.esa.int/Applications/Observing_the_Earth/Copernicus/Sentinel-1/Mission_ends_for_Copernicus_Sentinel-1B_satellite
40. https://www.arrl.org/news/view/fcc-reaches-900-000-settlement-in-unauthorized-satellite-launch-case
41. https://www.itu.int/en/ITU-R/space/WRS22space/WRS22_RES35.pdf
42. https://www.itu.int/en/ITU-R/space/WRS20space/32%20Bringing%20into%20use%20of%20GSO%20and%20NGSO%20satellite%20networks.pdf
43. https://www.itu.int/hub/2020/01/itu-members-agree-to-new-milestones-for-non-geostationary-satellite-deployment/
44. https://www.law.cornell.edu/cfr/text/47/25.164
45. https://www.law.cornell.edu/cfr/text/47/25.122
46. https://aviationweek.com/space/commercial-space/boeing-relinquishes-license-leo-broadband-constellation
47. https://techcentral.co.za/namibia-rejects-starlink/279362/
48. https://www.law.cornell.edu/cfr/text/15/960.6
49. https://cms.law/en/gbr/legal-updates/operating-an-orbital-object-in-the-uk-what-operators-need-to-know
50. https://cnes.fr/en/projects/los
51. https://gssc.esa.int/navipedia/index.php/Galileo_Ground_Segment
52. https://www.gsc-europa.eu/galileo/system
53. https://www.nesdis.noaa.gov/our-satellites/currently-flying/goes-east-west/geostationary-satellites-ground-systems
54. https://en.wikipedia.org/wiki/Iridium_satellite_constellation

Other S items (GPS SV-07, OneWeb, AST, Planet, JPSS, the Starlink losses, the debris rule, the FAA 180 days, power limits, SBIRS, Lucy, JUICE, the Galileo probe) have no opened page; each needs one before use.
