# Launch noise: published measurements that bear on four differences

Everything quoted was opened and read, except where marked. Lines headed "Worked out here" are arithmetic on the published figures, not published figures. "Read off the figure" means a value taken by eye from a plot or map.

## Sources

| Key | Document | Address |
|---|---|---|
| A | Gee et al., SLS far-field, JASA Express Lett. 3, 023601 (2023). Read only as text extracts returned by the web reader, NOT as a PDF; figures not seen | https://pubs.aip.org/asa/jel/article/3/2/023601/2874351 |
| B | Kellison & Gee, SLS versus Saturn V, JASA Express Lett. 3, 113601 (2023) | https://par.nsf.gov/servlets/purl/10500729 |
| C | Kellison et al., AIAA 2024-3033 | https://par.nsf.gov/servlets/purl/10585019 |
| D | Kellison et al., POMA 51, 040004 (2023) | https://physics.byu.edu/docs/publication/11899 |
| E | Anderson, Gee, Hart, POMA 52, 040017 (published 16 Nov 2026) | https://physics.byu.edu/docs/publication/12267 |
| F | Shepherd, Cunningham, Gee, NG-19, POMA 56, 040006 (Jan 2026) | https://physics.byu.edu/docs/publication/12175 |
| G | Gee et al., Saturn-V letter, JASA 152, 1068 (2022) | https://physics.byu.edu/docs/publication/8748 |
| H | Eldred, NASA SP-8072 (1971) | https://ntrs.nasa.gov/api/citations/19710023719/downloads/19710023719.pdf |
| I | Mathews et al., SATURN model, JASA 160, 4961 (18 Dec 2026) | https://physics.byu.edu/docs/publication/12275 |
| J | Pulsipher, Gee, Hart, Delta IV Heavy, AIAA 2026-3594 | https://physics.byu.edu/docs/publication/12209 |
| K | Kellison, Gee, Hart, Falcon 9, AIAA 2026-3443 | https://physics.byu.edu/docs/publication/12208 |
| L | Lubert, Gee, Tsutsumi, review, JASA 151, 752 (2022) | https://physics.byu.edu/docs/publication/4678 |
| M | Kandula, Vu, Lindsay, clustered engines | https://ntrs.nasa.gov/api/citations/20120000605/downloads/20120000605.pdf |
| N | Yancey et al., Firefly Alpha engine out, POMA 46, 040005 (2025) | https://physics.byu.edu/docs/publication/12086 |
| O | Ares I Scale Model Acoustic Test, above-deck water | https://ntrs.nasa.gov/api/citations/20120001741/downloads/20120001741.pdf |
| P | NASA NESC page on microphone arrays | https://www.nasa.gov/centers-and-facilities/nesc/identification-of-noise-sources-during-launch-using-phased-array-microphone-systems/ |

## 1. SLS, Artemis I

Stations (maximum 1-second mean after lift-off, unweighted). C Fig. 3 p. 6 gives azimuth clockwise from north; C Fig. 4 legend p. 7 gives levels.

| Station | km | Bearing | dB | Source |
|---|---|---|---|---|
| P05 | 1.43 | 115.4° | 137.5 | C |
| P06 | 1.45 | 292.7° | 138.8 | C |
| P07 | 1.48 | 180.3° | 136.2 (136.1 in D) | C |
| P09 | 1.77 | 350.4° | 134.5; ignition pulse 141.2 | C |
| Station 2 | "nearly 1 km closer" than 5.15 | not obtained | 1.6 below Station 4 | A |
| Station 4 | 5.15 | near the Saturn V viewing area; bearing not obtained | "approximately 128" | A |
| C2 | 12.1 | south (map, by eye) | 116.6 | D p. 4 |
| P10 / C3 | 17.8 | west-southwest, west bank | 112.4 / 112.6 | D p. 4 |
| P12 | 22.0 | southwest, west bank | 106.7 | D p. 4 |
| P11 | 30.4 | "southwest of the pad" (south-southwest on map) | 100.4 | D p. 4, 8 |
| R1 | 31.9 | "due west" | < 65.0 (= background) | D p. 4, 8 |
| R2 | 49.5 | west | 80.5 | D p. 4, 7 |

- **The 129 dB was not found.** A: "At Station 4, near the Saturn-V viewing area, the maximum OASPL was approximately 128 dB"; A-weighted "at 5.15 km approaches 106 dB". Abstract: "127 to 136 dB". A figure label could read 128.x; the figure was not seen.
- One-second mean, not peak. A: "Fig. 2 includes the maximum 1 s-averaged OASPL during liftoff for each measurement site."
- Louder than expected? A says it only against environmental assessments: "the assessment indicated that the OASPL would drop below 110 dB at 4.5 km"; "A nearly 20 dB measured deviation". No sentence was found that says 5 km is above spherical spreading. "Assuming spherical spreading holds (and it may not)".
- Worked out here: P05-P09 carried spherically to 5.15 km give 125.2-127.8, mean 126.2. Station 4 is about 2 dB above that; Station 2 is about equal to or below it.
- Weather. A: "Wind direction could be a partial explanation for the lower sound levels at Station 2 ... as winds at a 40 m height were ~5 m/s toward north-north-east"; "a near-ground meteorological layer of significance is likely" (from an interference dip at 1-2 kHz). No temperature found.
- Microphones. B p. 2: "inverted above a plastic 40.6 cm (16 in.) diameter ground plate", i.e. pressure doubling, about +6 dB over free field. R1: 2.4 m above ground; R2: 1.5 m (D p. 5).
- Highest level: "when the launch vehicle was around 25° above the horizon" (A); "during the T+8 s-T+18 s roll maneuver" (B p. 4).

**Power.** B p. 3: level corrected spherically to 1.43 km, against angle to the jet, integrated; "Once the OAPWL is found, 3 dB is subtracted to account for a COUGAR microphone near a finite-impedance ground surface". Stations: P05 202.6, P06 202.9, P07 202.2, P09 201.9; average 202.4 +/- 0.5 dB, efficiency 0.33 % (B Table 1).

**That power has since been corrected by the same group.** E p. 10: "Kellison and Gee (2023) attempted to remove ground-reflection effects ... but only removed 3 dB ... Thus, their estimate of 202.4 dB for the SLS sound power should be corrected to 200.4 dB (-3 dB more for ground reflections and +1 dB for forward-direction radiation)." "SLS has an acoustic efficiency of about 0.2%". Same page: Delta IV Heavy 197 -> 192 dB, "less than 0.1%". Atlas V 401: 193.0 dB, 0.34 %, peak directivity 4.7 dB at 67° (E pp. 7-8).
K p. 17: SLS at 100 D_eff "145.4 dB ... accounting for ground reflections would adjust this value to 139.6 dB"; "Falcon 9 is ~3 dB greater".
Consequence: the MEASURED levels on the ground do not change. A calculation using 0.33 % for SLS must not also add full pressure doubling (+6 dB): 0.33 % already holds 3 dB of it.

**R1 and R2.** D p. 8: "R1 levels did not exceed 65 dB, the maximum level associated with the prelaunch ambient noise. Observers at R1 reported only hearing a brief low-frequency thumping". "R1 is at least 45 dB lower than this prediction. It is notable the launch was clearly audible (maximum level of 80.5 dB) 20 km farther west at R2, evidence that there are complex meteorological effects". "Although an explanation is still being sought, one possible contributor is that the path toward P11 ... was mostly over the Indian River, while there was mostly dense vegetation and urban areas between the pad and R1. Differences in near-ground temperature gradients ...". No later paper that settles it was found.
80.5 dB is called "maximum OASPL", compared with 136.1 dB unweighted: NOT A-weighted. Position "approximate radial directly to the west of the pad", 49.5 km, trees in the line of sight; peak at 3 Hz (D Table 1 p. 10: C2 18, C3 16, P10 14, P12 10, P11 6, R2 3 Hz).
Worked out here, spherical from the four near stations, measured minus spherical: C2 -2.2; P10 -3.0; P12 -6.9; P11 -10.4; R1 below -45; R2 -26 dB.
F9 likewise: spherical to about 5 km "and then begins rolling off faster" (K p. 16).

## 2. Antares NG-19, Wallops

F Table 1 p. 3; bearings worked out here from the map Fig. 1 (+/- 5°).

| Station | m | Side | Bearing | dB max |
|---|---|---|---|---|
| 1 | 60 | S | ~192° | 148.3 |
| 2 | 100 | W | ~271° | 144.9 |
| 3 | 192 | NW | ~304° | 140.6 |
| 4 | 193 | NE | ~38° | 141.9 |
| 5 | 209 | SW | ~244° | 140.6 |

- Power 191.5 +/- 0.8 dB; efficiency 0.37-0.53 % (p. 3). Peak near 30 Hz; density Strouhal peak near 0.018 (p. 4). The paper says the method is that of B, so the correction in E (-2 dB) would apply too; that is a conclusion drawn here.
- Worked out here: stations 3-5 brought back spherically give 151.4 dB at 60 m and 147.0 at 100 m; measured is 3.1 and 2.1 dB less.
- Time of maximum, read off Fig. 3: station 1 about 3 s, station 2 about 4-5 s, stations 3-5 about 5.5-7 s after lift-off. Fall: station 1 from 148 to about 120 dB in 10 s.
- Height within 1 dB of the maximum, p. 9 Table 2, in D_e: station 1 0-6; 2 7-22; 3 17-50; 4 16-50; 5 15-35.
- Angle of maximum: station 5 near 70°, stations 2-4 roughly 60°; station 1: "levels from 85° to 35° all being within 3 dB" (pp. 5-6).
- Reason given, p. 5: "Station 1 ... having a max level several dB lower than stations 3 - 5 ... likely caused by station 1 being close enough to the deflected plume that significant extended source effects are present." p. 7: up to 8 dB in certain frequencies and angles. p. 9: "the deflected plume acts like a second nozzle oriented 90° from the rocket". p. 10: early noise "(i.e. within approximately 15 s of liftoff) cannot be adequately described near the pad using a fixed point source model".
- Direction of the trench: NOT stated. The paper places station 1 (S) in "its proximity to the trench".
- Water: not discussed in F. P: "acoustics from the plume are effectively mitigated by the sound suppression on the launch pad surface", while the flow from the trench opening evolves as a source. No dB.

## 3. Saturn V and clusters

G Fig. 3 p. 1071, launch, "at the times of maximum received level", octave bands, each the mean of two microphones. Read off the figure; the sums give 163.6 / 155.4 / 152.1 against the published 163.5 / 155.3 / 152.0.

| Hz | 2 | 4 | 8 | 16 | 31.5 | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 81.5 m | 149.6 | 152.6 | 154.6 | **157.4** | 155.6 | 155.1 | 153 | 151.6 | 149 | 145.1 | 144.8 | 139.5 | 136.5 |
| 183 m | 136 | 141.7 | 149.2 | **149.5** | 148.5 | 146.2 | 142.5 | 140.6 | 138.3 | 135.8 | 133.9 | 131 | 130.4 |
| 366 m | 135.6 | 143.9 | 144.9 | **146.9** | 144.4 | 142.2 | 136.3 | 134.2 | 130.1 | 127.8 | 123.7 | 118.8 | 116.9 |

- Loudest octave 16 Hz at all three. G p. 1069: "characteristic frequencies of about 15-20 Hz, consistent with measured Saturn-V spectra (McInerny, 1992)". G p. 1070: D_eff = 3.76 x sqrt(5) = 8.41 m. G's own estimate at 204 dB: 162.0 / 154.9 / 148.9 dB.
- Static firing: 202.7 dB, 0.41 % (B p. 5, from Kramer 1966); with an undeflected jet 204.7 dB, 0.66 % "(predicted)"; "nearly identical peak frequencies" to SLS. Allgood (NTRS 20120003777): approximately 204 dB. E p. 10: how Kramer treated the ground "is not clearly stated".

**Rule for clusters.** H Sec. 2.1.2: spectra of clusters fit "when the Strouhal number of the cluster is based on a diameter of a single nozzle having an exit area equal to the total exit area of the cluster"; "In both cases, the nozzles are judged to be so close that the noise results primarily from the combined flow. If the nozzles should be spaced farther apart, the noise spectra could be affected by both the individual flows and the combined flow"; when the flow is deflected, "the deflector will cause the flows to mix rapidly, thus producing a combined single flow" (p. 9). H Fig. 7 rests on 4, 5, 8 and 16 nozzles.
L p. 761: S-I, eight engines "separated by about 1 De", and one F-1 gave "nearly identical overall power levels and sound power spectra" (Tedrick 1964); "as the nozzle spacing increases ... the radiated spectrum can have at least two peaks".
M eq. (4) p. 5, after Eldred 1963, distance x4 where the jets have joined, with x_t the core length, r_e3 the radius of one nozzle, r_2 the radius of the cluster (not defined in M's list of symbols; meaning inferred here), n nozzles:
  x4/x_t = 2 (r_2/r_e3 - 1)/(sqrt(n) - 1) for x > x_t;  (r_2/r_e3 - 1)/(sqrt(n) - 1) for x < x_t.
Zone 1 upstream of x4: n separate jets, high pitch. Zone 2 downstream: one jet, low pitch. No published formula was found that gives ONE peak frequency as a function of spacing.
J p. 8 (of the file): Delta IV Heavy: D_eff = 1.25 D (not 1.73 D): "chosen" so that the peak Strouhal number is 0.01; single gives 0.008, fully merged 0.014. Source 55 m below the nozzles = 18 x 1.25 D.
N: one of four engines lost: +28 % pitch measured, +20 % predicted (observers' estimate); -0.75 dB against -1.2 dB.
C p. 14 and 18: SLS with only its boosters as sqrt(2) x 3.80 = 5.37 m, density peak at Sr 0.012; with core engines 0.015. No double peak seen.
K p. 14-16: Falcon 9 "with its nine plumes that merge almost instantly"; D_eff = D sqrt(9) = 2.76 m; 195.4 +/- 0.7 dB, 0.30 %; density peak Sr 0.010; third-octave peak 40 and 31.5 Hz. I Table I: Starship D_eff 7.53 m (33 engines, sqrt(n)), efficiency 0.4 % fitted, root mean square error 0.9 dB to 20 km.

**Two different peaks must not be mixed.** SATURN's 0.01 (I eq. 4) is the peak of power PER HERTZ. Worked out here from eq. (4): per hertz 0.0108; in third-octave or octave bands 0.021.
I eq. (4), Lw(Sr): 8.686 ln Sr + 58.6 below 3.6e-3; 0.26 (ln Sr)^3 - 15.98 ln Sr - 33.88 between; -8.686 ln Sr - 19 above 4.8e-2. (The middle line is garbled in the text; this form joins both neighbours to 0.02 dB.) Source place, eq. (6): 9.85 Sr^-0.21 D_eff.

Worked out here, band peak x width / jet speed:
| | full merging | one nozzle |
|---|---|---|
| Saturn V, 16 Hz octave, 2600 m/s | 0.052 | 0.023 |
| SLS, 17 Hz, 2400 m/s | 0.038 | 0.027 |
| Atlas V, 40 Hz, 3100 m/s | 0.026 | 0.018 |
So Saturn V and SLS both sound higher than full merging predicts and near what one nozzle predicts. No source says this of Saturn V; an octave is also only good to a factor 1.4 either way.

## 4. What the pad does

**Deflecting the jet, total power** (H Fig. 4 p. 7, read off the figure; undeflected 0.22 %): 150° bucket 0.17 (-1.1 dB); 90° bucket 0.15 (-1.7); flat plate at 22 diameters 0.14 (-2.0); 45° flat 0.10 (-3.4); 45° curved 0.06 (-5.6); cone 0.06 (-5.6); flat plate at 6 diameters 0.03 (-8.7). B p. 5 reads the same figure as "curved 45°-deflection plate (-5.2 dB) and a 150°-deflection closed-bucket deflector (-1.2 dB)".
**But the level ON the vehicle rises** when the flow is deflected (H Fig. 15), until nozzle and deflector are "at least several core lengths (70 to 100 ...)" apart.
**Trench direction, SLS**: B p. 3: "the flame trench causes highly directional noise radiation until T+5 s as P09's levels are ~15 dB greater than those for P07 (in the opposite direction)".
**Ducts, level at the vehicle** (L p. 771-772): Ariane 5, 1/47 model, 31.5 Hz octave: longer by 10 / 15 / 30 m gives 4 / 5 / 8 dB less, "confirmed by flight measurements". No further gain beyond 15 D (Titan III). Covering, Vega 1/33 model: "only a 1-2 dB reduction was observed at the frequencies lower than 150 Hz". Closing platform openings, Vega: 1.5-2 dB. Epsilon: 2.9 dB. H Sec. 2.4 p. 24, level on the vehicle: turning the exhaust through the smallest angle, "in the order of 10 dB"; "a roof over the deflector to form a tunnel ... reductions of 20 dB or more can be expected", "especially when the vehicle is close to the launch stand".
**Water** (mass of water / mass of propellant):
| Ratio | Less by | Where | Source |
|---|---|---|---|
| 1 | "little effect is noticed for an eight-engine configuration" | power | H Sec. 2.4 p. 23 |
| 2 | 4 dB | Shuttle | L p. 773 (Himelblau) |
| 2 to 3.5 | reductions shown, no figure in the text; "other configuration variables may be responsible" | full-size single engines | H p. 23 |
| 2 | 10 dB of power | model study | H p. 23 |
| 3.5 | 5 dB overall; 5-6 at 20-200 Hz; 3 at 250-2000 Hz | Ares I model, at the vehicle | O |
| 4.5 | no more than 3.5 | same | O |
| 5 | 8 dB | Shuttle | L p. 773 |
| rainbirds | 2-3 dB | Shuttle | L p. 773 |
All of these are for the time when the jet still strikes the pad. None gives a level on the ground at 60-400 m.

## Not opened
- Gee 2023 (A) as a document: PDF refused (403), BYU copy asks for a login. The publisher's page was read once through the web reader. A second, direct download of that page was blocked by this session's permission rules and was not tried another way. So the level at Stations 2 and 3, their exact distances and all bearings of A are missing.
- Cunningham's thesis on NG-19 (scholarsarchive etd/11383): blocked by a robot check. Only a search summary was seen: peak angle about 60° instead of 70°; 40 Hz source moves from pad centre through the trench and back to the vehicle within ten seconds.
- Kellison et al. 2025, plume noise near the pad in Artemis I, JASA Express Lett. 5, 103601: login; no file at NTRS (20250005743).
- Starship flights 5 and 6 (JASA Express Lett. 4, 113601; 5, 023602): login. Used only as quoted in I.
- McInerny 1992, Kramer 1966, Tedrick 1964, Eldred 1963, Gely 2000/2005, Himelblau 2001: seen only as cited by others.
