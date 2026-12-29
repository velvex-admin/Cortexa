# Measured Mars entries for comparison (opened documents only)
Page = page of the PDF file. "Read off a figure" = my reading of a plot, not a printed number. "Derived" = my arithmetic.

## Sources opened
- [SEIFF] Seiff & Kirk, Structure of the atmosphere of Mars in summer at mid-latitudes, JGR 82(28), 1977, pp. 4364-4378. https://atmos.nmsu.edu/data_and_services/atmospheres_data/MARS/viking/logs/Seiff%20JGR%201977.pdf
- [CR145148] Viking '75 Project, Viking Lander System Primary Mission Performance Report, NASA CR-145148, 1977. https://ntrs.nasa.gov/api/citations/19770022101/downloads/19770022101.pdf
- [JPL7838] O'Neil et al., Viking Navigation, JPL Publication 78-38. https://ntrs.nasa.gov/api/citations/19800012912/downloads/19800012912.pdf
- [TP1793] Blanchard & Walberg, NASA TP-1793, 1980. https://ntrs.nasa.gov/api/citations/19810006446/downloads/19810006446.pdf
- [EDQ06] Edquist, Computations of Viking Lander Capsule Hypersonic Aerodynamics, 2006 (AIAA 2006-6137). https://ntrs.nasa.gov/api/citations/20060047743/downloads/20060047743.pdf
- [EDQ08] Edquist et al., Viking Afterbody Heating Computations and Comparisons to Flight Data. https://ntrs.nasa.gov/api/citations/20080013561/downloads/20080013561.pdf
- [DESAI] Desai et al., AIAA 2008-7346. https://ntrs.nasa.gov/api/citations/20080034645/downloads/20080034645.pdf
- [NEWSTEP] NASA/TM-2019-220282, Mars Phoenix EDL Trajectory and Atmosphere Reconstruction Using NewSTEP. https://ntrs.nasa.gov/api/citations/20190026499/downloads/20190026499.pdf
- [MRV18] Johnson, Braden, Sostaric, Cerimele, Lu, EDL Performance for a Mid-L/D Ratio Vehicle at Mars. https://ntrs.nasa.gov/api/citations/20180001748/downloads/20180001748.pdf
- [MRV19] Johnson, Lu, Cerimele, Mid-L/D 6-DOF EDL Performance Using Tunable Apollo Powered Guidance. https://ntrs.nasa.gov/api/citations/20190001192/downloads/20190001192.pdf
- [MRV20] Johnson & Sostaric, Fractional Polynomial Powered Descent Guidance. https://ntrs.nasa.gov/api/citations/20200000240/downloads/20200000240.pdf
- [RIGID] Polsgrove et al., EDLAS: Rigid Decelerators (on disk, dl-mars/rigid; also NTRS 20180006608)
- [EDLAS3] Cianciolo et al., EDLAS Phase 3 Summary (on disk, dl-mars/edlas; NTRS 20200002905)

## 1. Viking
| Quantity | VL1 | VL2 | Source, page, quote |
|---|---|---|---|
| Entry mass | 980.8 kg (also 983.9) | not found | TP1793 p10 "The assembled 3.5-m-diameter lander capsule weighed 980.8 kg at entry"; EDQ08 p6 "the entry mass at atmospheric interface for the VL1 aeroshell was 983.9 kg" |
| Reference area | pi D^2/4, D = 3.5 m -> 9.62 m2 (derived) | same | EDQ06 p2 "Sref reference area, piD2/4", p4 "3.5 m flight vehicle" |
| Design trim, L/D | -11.1 deg, 0.18 | same | EDQ06 p2 |
| Flight trim | 10.5 deg (M25) -> 12 deg (M14); L/D 0.16-0.19 | - | EDQ06 p7 "gradual increase in total a from 10.5 deg to 12 deg with decreasing Mach number from 25 to 14. Measured trim L/D for the same Mach number range is 0.16 to 0.19" |
| Flight trim, lower Mach | ~-12 at M13, -12.6 at M5-7, ~-11.5 near M3 (read off Fig. 70) | ~-12.5 at M8-12, -12.9 at M6 (read off) | JPL7838 p299 Fig. 70, "OBSERVED AVERAGE L/D = 0.193"; CR145148 p70 "Both vehicles trimmed at about 2 deg higher negative angles of attack than expected and thus both displayed a higher lift-to-drag ratio" |
| C_D (a = 11.2, CO2) | continuum: 1.47 at Re about 1e4 (above ~65 km), rising to ~1.6 at Re >= 1e5 (4.6 km/s), 1.6 (3.4 km/s), ~1.58 (2.4 km/s) | same | SEIFF p6 Fig. 5 (read off); text "laminar continuum CD = 1.47 to an assumed value of 2.0 in free molecule flow" |
| C_A scale found in flight | 1.012 | 1.007 | JPL7838 p299 |
| Tunnel, M6 air | CA 1.555 CL -0.2723 CD 1.531 L/D -0.1779 at 11.05 deg | | EDQ06 p10 Table 5 |
| Lift direction | up throughout the aeroshell phase; no bank programme | same | EDQ06 p6 "Roll control was used to keep the lift vector pointed upward"; CR145148 p70 "Attitude hold in roll was retained to keep the RA antenna pointed toward the planet"; SEIFF p7 "The third component of acceleration, ay, remained essentially zero" |
| When not lift-up | before 0.05 g attitude only held at -11.1 deg (from 6 min before entry; -20 deg before that); after mortar fire no lift | | EDQ08 p6; JPL7838 p266 (a from E to .05 g: -10.9/-10.4 VL1; -11.2/-10.7 VL2) |
| Entry interface | 243.84 km (800,000 ft) | same | EDQ08 p6 |
| Inertial speed / angle | 4.60978-4.60989 km/s, -16.995 to -16.999 deg | 4.61216-4.6134 km/s, -17.084 to -17.042 deg | JPL7838 p266 Table 9 (estimates; two methods) |
| Relative speed / angle | 4.418 km/s (4.42), -17.63 deg | 4.477 km/s; angle not printed, about -17.5 in Fig. 53 (read off) | SEIFF p7; TP1793 p9; JPL7838 p291 |
| Inertial azimuth, latitude (areocentric) | 54.145 deg, 12.50 N | 44.754 deg, 36.48 N | JPL7838 p266 |
| Entry radius | 3635.41 km | 3628.77 km | JPL7838 p266 |
| Peak axial deceleration MEASURED | 71 m/s2 (7.24 g, derived) | 73 m/s2 (7.44 g, derived) | SEIFF p7 "The peak axial deceleration, about 73 m/s2 on Viking 2 and 71 m/s2 on Viking 1, occurred at altitudes just above 30 km" |
| Peak normal | - | 1.74 m/s2 | SEIFF p7 |
| Peak dynamic pressure | 96.5 lb/ft2 = 4620 Pa (98 = 4692 in CR145148) | 99.3 = 4755 Pa (96 = 4597 in CR145148) | JPL7838 p266; CR145148 p70 Table V-6. Predicted 112.49 / 115.75 |
| Level flight | ~28 km, ~50 km long | same | SEIFF p7 "experienced periods of essentially horizontal flight extending over about 50 km at altitudes near 28 km"; CR145148 p70 "flew almost horizontally over 100 miles" (the two lengths differ: different definition of level) |
| Relative path angle | about -10 at 11700 s; reaches ~0 at 11755-11780 s (242-267 s after entry), never clearly positive (read off) | ~0 near 11600 s | JPL7838 p286 Fig. 36, p291 Fig. 53 |
| Times from separation, actual | entry 11513; 0.05 g 11652; qmax 11707; 1.1 km/s 11760; mortar 11943; touchdown 12051 | 11358; 11495; 11553; 11606; 11792; 11901 | JPL7838 p267 Table 10 |
| Time entry to mortar | 430 s (429 in EDQ08 p7); predicted 420 | 434 s; predicted 410 | derived |
| Parachute: height | 19,273 ft = 5.874 km (radar, above terrain) | 19,224 ft = 5.859 km | CR145148 p70 Table V-5. SEIFF p3: "5.80 and 5.92 km above the terrain" |
| Parachute: relative speed | 763 ft/s = 232.6 m/s | 778 ft/s = 237.1 m/s | CR145148 p70 |
| Parachute: path angle | -53.4 deg | -50.8 deg | CR145148 p70 |
| Parachute: Mach | 1.1 | 1.1 (1.05 in JPL7838) | CR145148 p70; JPL7838 p266 |
| Parachute: dynamic pressure | 6.7 lb/ft2 = 321 Pa (6.8 = 326) | 7.9 = 378 Pa **versus** 6.3 = 302 Pa | CR145148 p70 / JPL7838 p266. The two sources disagree for VL2; 6.3 is the one consistent with Mach 1.05 |
| Terrain | -1.4 km (LTARP) | -2.8 km | JPL7838 p266 |

Density, measured (SEIFF p8 Table 4, kg/m3; claimed within about 1 % below 90 km):

| km | VL1 | VL2 | | km | VL1 | VL2 |
|---|---|---|---|---|---|---|
| 120 | 1.60e-8 | 8.86e-9 | | 56 | 5.96e-5 | 5.27e-5 |
| 100 | 1.67e-7 | 1.42e-7 | | 52 | 9.56e-5 | 8.23e-5 |
| 88 | 8.33e-7 | 5.79e-7 | | 48 | 1.57e-4 | 1.20e-4 |
| 80 | 2.57e-6 | 2.11e-6 | | 44 | 2.65e-4 | 1.94e-4 |
| 76 | 4.66e-6 | 3.83e-6 | | 40 | 4.10e-4 | 3.14e-4 |
| 72 | 7.70e-6 | 6.71e-6 | | 36 | 6.25e-4 | 5.04e-4 |
| 68 | 1.17e-5 | 1.07e-5 | | 32 | 9.32e-4 | 7.92e-4 |
| 64 | 1.88e-5 | 1.82e-5 | | 28 | 1.38e-3 | 1.22e-3 |
| 60 | 3.19e-5 | 3.26e-5 | | 0 | 0.015 at reference ellipsoid (SEIFF p6) | 0.015 |

There is no accelerometer density between 28 km and ~5 km ("presently terminates at the region where horizontal flight begins", SEIFF p7).
Against the standard: JPL7838 p254: "the reconstructed atmosphere closely resembled the min rho_s atmosphere at high altitude, and thus a lower qmax would be encountered". No percentage printed in the pages read.
Table 2 of EDQ06 (p8) gives a second VL1 track: 48.0 km 4400 m/s M23.3 a10.58; 41.3 / 4100 / 21.3 / 10.71; 37.3 / 3800 / 19.0 / 11.09; 34.5 / 3500 / 17.2 / 11.44; 32.5 / 3200 / 15.6 / 11.72; 31.2 / 2900 / 14.0 / 11.93.
Caution: EDQ08 p7: "For a given velocity, the LTARP altitude is up to 2 km lower than the TRAJ altitude" - published Viking heights differ by up to 2 km.

## 2. Phoenix
| Quantity | Measured | Predicted | Source |
|---|---|---|---|
| Entry interface | radius 3522.2 km; inertial 5.6 km/s, -13.0 deg +/-0.007 | same | DESAI p2-3 |
| Relative at interface | 5516.00 m/s, -13.16 deg, M 27.87, areodetic altitude 143.52 km | | NEWSTEP p24 Table 6 (NOTE: 125 km is a radius convention; true height above the ellipsoid at 68 N is 143.5 km) |
| Inertial state J2000 | X 1060304.168, Y -645136.486623493, Z 3296270.9865079 m; V 1464.27469596, 5350.16886003, -770.68622121 m/s | | NEWSTEP Table 1 |
| Mass, diameter | 572.743 kg, 2.65 m (S = 5.515 m2 derived) | | NEWSTEP p5 |
| Ballistic coefficient | 65 kg/m2 | | Planetary Mission Entry Vehicles guide, Phoenix sheet (on disk); C_D 1.6 derived, no C_D printed in the pages read |
| Peak deceleration | 8.5 Earth g at 123 s | 9.3 g at 121 s (99 %: 8.7-9.8) | DESAI p3, p11 |
| Peak deceleration state | t 122.39 s, M 18.28, q 5100.33 Pa, 3674.25 m/s, 32.09 km, -6.23 deg, a 3.81 | | NEWSTEP p24 |
| Total angle of attack | ~3 deg from 75 to 125 s; ~0.9 deg from 125 to 190 s; 4.73 at mortar | 0.5; 0.25; 2.3 | DESAI p4, p11 |
| Bank | lift-up (180 deg in their convention) until ~115 s, then -0.7 deg/s to 107 deg just before parachute | 180 | DESAI p5 |
| Parachute | 227.84 s; M 1.7; q 488.9 Pa; 387.6 m/s; -27.1 deg; 13.3 km above ground; 7.39 m/s2 | 221.44 s; M 1.65; 490 Pa; 12.9 km | DESAI p6, p11 |
| Parachute, 2nd reconstruction | 227.72 s; M 1.75; 492.06 Pa; 391.37 m/s; 10.79 km areodetic; -27.05 deg (text p20: 491.5 +/-58.6 Pa, M 1.715 +/-0.118, 3 sigma) | | NEWSTEP p20, p24 |
| Landing | 21 km downtrack, 5.3 km crosstrack of the last prediction; 446.1 s | 436.2 s mean | DESAI p3, p12 |
| Density | "a few percent lower to a maximum reduction of 8% at 29 km" between 13 and 48 km; alone worth 4.2 km downtrack | | DESAI p10 |

NEWSTEP Table 6 track (t s, M, q Pa, V m/s, h km, gamma deg, aT deg): 104.23, 25, 3013.56, 4959.23, 41.46, -7.31, 2.70 | 118.38, 20, 4967.75, 4004.65, 33.79, -6.48, 3.65 | 122.39, 18.28, 5100.33, 3674.25, 32.09, -6.23, 3.81 | 130.29, 15, 4789.61, 3036.31, 29.32, -5.90, 1.55 | 145.04, 10, 3344.24, 2082.40, 25.44, -6.24, 0.67 | 173.41, 5, 1538.78, 1057.88, 19.98, -9.42, 0.43 | 227.72, 1.75, 492.06, 391.37, 10.79, -27.05, 4.91.

## 3. CobraMRV, 20 t payload (SIMULATIONS by NASA, nothing measured)
| Quantity | Value | Source |
|---|---|---|
| Entry state | 4.7 km/s, relative path angle -10.2 deg, 125 km, heading north; earlier paper ~130 km, 4,700 m/s | MRV19 p4; MRV20 p2; MRV18 p3. RIGID: 4.8 km/s, from a 250 x 33,800 km orbit |
| Mass | 61.8 t (updated 58.8 t); 62 t at entry, 66 t launch | MRV20 p2; EDLAS3 Table 1 |
| Size | length 19.8 m, "surface area of 160 m2", L/D 0.54, ballistic coefficient 379 kg/m2 | MRV19 p2. EDLAS3: 22 x 7.3 x 8.8 m, 380 kg/m2, L/D 0.55 |
| C_D, C_L | not printed; derived C_D*A = 163 m2, C_D ~1.02, C_L ~0.55 on 160 m2 | 61.8 t / 379 |
| Angle of attack | 55 deg, sideslip 0 through entry | MRV19 p4 |
| Bank vs time (3DOF, read off) | 0 (lift up) to 150 s; jumps to ~+97..100 at 175 s, falls linearly to +76 at 248 s; reversal to -76, shrinking to ~-15 at 303 s; +15 from 305 to 435 s; -15 to PDI (~500-535 s) | MRV18 p4 Fig. 3a, p6 Fig. 5c. "three bank reversals" MRV19 p4 |
| Bank law | magnitude linear in energy, from phi0 (solved) to phi_f (fixed) | MRV19 p3 |
| Path (read off) | 45 km at 4.7 km/s; 35 km at 4.5; 30 at 4.0; 23 at 3.0; 16.5 at 2.0; minimum ~15 km at 1.5; climbs to ~18 km at 0.95 km/s; 7.3 km at 0.6 km/s | MRV18 p6 Fig. 5a |
| Path angle (read off) | -10.5 at start, -2 at 170 s, -3 at 230 s, +2.2 at 340 s, 0 at 385 s, -15 at 500 s | MRV18 p6 Fig. 5d |
| Peak g | nominal 2.65 (3DOF), 2.6 (6DOF) near 215-235 s (read off); Monte Carlo mean 2.52, max 3.13 | MRV18 p6; MRV19 p11 Table 2 |
| Peak dynamic pressure | mean 8.33 kPa, 6.4-11.4 | MRV19 p11 |
| Powered descent start | "7.28 km altitude, 604 m/s velocity, and -14.95 deg flight path angle" | MRV18 p4 |
| Mach, q at start | ~2.35, ~1130 Pa (read off); "closer to Mach 2.1" with 120 kN engines | MRV20 p7 Fig. 6; EDLAS3 |
| Thrust | 8 x 100 kN = 800 kN; 80 % = 640 kN constant; then 184 kN (23 %) for the last 12.5 m; initial acceleration 10.9 m/s2 | MRV18 p3-4. T/W 2.94 Mars weight, 1.11 Earth weight at start (derived), mass at start 58.7 t (derived) |
| Throttle limits | rate 80 %/s, startup 55-56 %/s, minimum 20 % | MRV18 p8; MRV20 p11 |
| Propellant | 1.074e4 kg main engines, gravity turn (figure label); 11.6 t mean (10.7-12.9) Apollo-type guidance; 10.0 t mean (8.94-11.1) + 0.35 t RCS with FP2DG | MRV18 p4 Fig. 2d; MRV19 p12 Table 3; MRV20 p13 |
| Attitude in powered flight | commanded from 55 to 90 deg angle of attack, bank and sideslip to zero, 2 deg/s | MRV18 p7-8 |
| Drag/lift in powered flight | NOT used: "Descent and landing was modeled with no aerodynamics since the main engines are assumed to likely dominate"; "provides a conservative nominal trajectory". Later: "aerodynamic axial force equivalent to the thrust of a single engine or more can be produced after PDI" | MRV18 p3; MRV19 p11; MRV20 p6-7 |

RIGID (EDLAS phase 2) uses bank plus angle-of-attack modulation; angle of attack at ignition spreads 50-70 deg; touchdown within 50 m needed 20 % more thrust than 640 kN with the pure gravity turn.
MRV19 Table 2 prints "Velocity 5.24 E+03" as mean between 504 and 571: a misprint for 524 m/s.

## Not opened / not found
- Martin Marietta TN-3770218 "Entry Data Analysis for Viking Landers 1 and 2": not found on NTRS by search; known here only through EDQ06/EDQ08/JPL7838.
- Euler, Adams, Hopper (NTRS 19780048019) and NTRS 19760028364: catalogue entries without a file.
- Kirk/Intrieri/Seiff; Blanchard & Desai JSR 2011: not looked for beyond the NTRS search, not opened.
- VL2 entry mass, VL2 relative path angle as a printed number, Phoenix C_D, CobraMRV C_L/C_D tables: not found in the documents opened.
