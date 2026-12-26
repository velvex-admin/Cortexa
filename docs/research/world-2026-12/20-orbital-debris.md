# 20 Orbital debris and its consequences

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

Marks: **R** = opened and read; **S** = search result only; **CALC** = my arithmetic; **memory** = not verified. Sources [n] are listed at the end. I wrote no files; PDFs were read from the fetch tool's own cache.

## A. NASA Standard Breakup Model

Johnson et al. 2001 is paywalled and was not opened. Equations are copied from Krisko 2011 [1], NASA's 2026 conjunction handbook [3] and Apetrii et al. 2024 [2], which reprints the 2001 constants.

| Item | Equation (L_c in m, M in kg, v in km/s) | Mark |
|---|---|---|
| Explosion | N(≥L_c) = 6·S·L_c^−1.6 | R [1] |
| Collision | N(≥L_c) = 0.1·M^0.75·L_c^−1.71 | R [1][3] |
| Specific energy | ε = ½·(min(M1,M2)/max(M1,M2))·v_rel²; catastrophic if ε &gt; 40 000 J/kg (40 J/g) | R [3] |
| M, catastrophic | M = M_target + M_projectile | R [1][3] |
| M, non-catastrophic | M = M_projectile·v² | R [1][3] |
| Characteristic length | L_c = (X+Y+Z)/3 | R [2] |
| Area | A = 0.540424·L_c² for L_c &lt; 0.00167 m; A = 0.556945·L_c^2.0047077 otherwise (m²) | R [2][5] |
| Mass | m = A/(A/m) | R [2] |
| Δv | ν = log10(Δv in m/s) is normal, σ = 0.4. Explosion mean = 0.2χ + 1.85; collision mean = 0.9χ + 2.9; χ = log10(A/m in m²/kg) | R [2][5] |
| Mass conservation | Power law from 1 mm to 1 m. Explosions add 2–8 large fragments above 1 m. Catastrophic collisions put the remaining mass in several large fragments in the last bin. Non-catastrophic collisions fill until M = M_p·v², then one cratered-target remnant. | R [1] |

Scale factor S (R [2], Table 1; Krisko says only "between 0.1 and 1"):

| Parent | S |
|---|---|
| Proton ullage motor; Molniya satellite | 0.1 |
| Tsyklon third stage | 0.25 |
| Soviet anti-satellite | 0.3 |
| Soviet battery-related explosion | 0.5 |
| Soviet EORSAT | 0.6 |
| Rocket body (derived from 600–1000 kg stages) | 1 |
| Titan Transtage | 2 |

Area-to-mass distribution, with λ = log10(L_c) and χ = log10(A/m): p(χ) = α·N(μ1,σ1) + (1−α)·N(μ2,σ2). Explicit forms are my expansion (CALC) of the constants in [2] Tables 5–7 (R); end values check.

| Parameter | Upper stage, L_c &gt; 11 cm | Spacecraft, L_c &gt; 11 cm |
|---|---|---|
| α | 1 (λ ≤ −1.4); 1 − 0.3571(λ+1.4); 0.5 (λ ≥ 0) | 0 (λ ≤ −1.95); 0.3 + 0.4(λ+1.2); 1 (λ ≥ 0.55) |
| μ1 | −0.45 (λ ≤ −0.5); −0.45 − 0.9(λ+0.5); −0.9 (λ ≥ 0) | −0.6 (λ ≤ −1.1); −0.6 − 0.318(λ+1.1); −0.95 (λ ≥ 0) |
| σ1 | 0.55 | 0.1 (λ ≤ −1.3); 0.1 + 0.2(λ+1.3); 0.3 (λ ≥ −0.3) |
| μ2 | −0.9 | −1.2 (λ ≤ −0.7); −1.2 − 1.333(λ+0.7); −2.0 (λ ≥ −0.1) |
| σ2 | 0.28 (λ ≤ −1.0); 0.28 − 0.1636(λ+1); 0.1 (λ ≥ 0.1) | 0.5 (λ ≤ −0.5); 0.5 − (λ+0.5); 0.3 (λ ≥ −0.3) |

- **L_c &lt; 8 cm (both types):** single normal. μ = −0.3 (λ ≤ −1.75); −0.3 − 1.4(λ+1.75); −1.0 (λ ≥ −1.25). σ = 0.2 (λ ≤ −3.5); 0.2 + 0.1333(λ+3.5) above.
- **8–11 cm bridge:** [2] prints ζ̄ = 4.3·log10(L_c) + 4.9, compared with a random number. I could not check this against the original.

Not verified by reading: the original 2001 text, the direction law for Δv (users assume isotropic [4]), and the bridge function.

Known limits (R): DebriSat produced over 294 000 fragments ≥ 2 mm against a model estimate of about 85 000 [10]. The explosion law was fitted to 600–1000 kg stages [1].

## B. Real fragmentations

| Date | Object, mass | Orbit at event | Cause | Catalogued (left) | Max ΔP / Δi | Mark |
|---|---|---|---|---|---|---|
| 11 Jan 2007 | Fengyun-1C, 950 kg dry | 860 km, 98.6° | deliberate impact | 3532 (2837) | 33.4 min / 5.0° | R [6] |
| 19 Feb 2007 | Briz-M 2006-006B, 2600 kg dry, ~8 t propellant | 14 705 × 495 km, 51.5° | propulsion | 107 (97); &gt;1000 ≥10 cm estimated | 48.6 / 2.6° | R [6] |
| 10 Feb 2009 | Cosmos 2251, 900 kg | 789 km, 74.0° | accidental collision | 1714 (1064) | 9.4 / 24.7° | R [6] |
| 10 Feb 2009 | Iridium 33, 556 kg dry | 789 km, 86.4° | same | 657 (330) | 8.0 / 0.8° | R [6] |
| 16 Oct 2012 | Briz-M 2012-044C, 2510 kg dry, ~10 t propellant | 5010 × 265 km, 49.9° | propulsion | 118 (15) | 38.9 / 0.8° | R [6] |
| 3 Feb 2015 | DMSP F13, 767 kg | 840 km, 98.8° | battery | 238 (212) | not given | R [6] |
| 25 Nov 2015 | NOAA-16, 1475 kg | 858 × 842 km, 98.9° | likely battery | 458 (457) | TBD | R [6] |
| 31 Aug 2018 | Atlas V Centaur 2014-055B, 2243 kg | 35 090 × 8112 km, 22.3° | unknown | 105 [6]; 109 [11] | 82.5 / 0.9° | R |
| 6 Apr 2019 | Atlas V Centaur 2018-079B, 2243 kg | 35 092 × 8526 km, 12.2° | unknown | 181 [6]; 214 [11] | 184.1 / 3.4° | R |
| 12 Jul 2020 | H-2A F-40 fairing part, &gt;100 kg | 643 × 595 km, 97.9° | unknown | 88 (3) | 3.9 / 0.7° | R [6] |
| 15 Nov 2021 | Cosmos 1408, 1750 kg dry | 479.5 km, 82.6° | deliberate impact | 1760 (990 at May 2022); most decayed by 2024 [3] | 9.7 / 1.5° | R [6] |
| 12 Nov 2022 | Long March 6A stage 2022-151B, ~6000 kg | 847 × 813 km, 98.8° | not stated | 793 | — | R [7][10] |
| 26 Jun 2024 | Resurs-P1, 6 t | 388 × 353 km, 97° | not stated | 18 (17 re-entered by 26 Aug) | — | R [10] |
| 6 Aug 2024 | Long March 6A stage 2024-140U, 5800 kg dry | 857 × 797 km, 89° | not stated | 283 by 15 Sep 2024; mostly 500–900 km | — | R [10] |
| 6 Sep 2024 | Atlas V Centaur 2018-022B, 2.2 t | 34 949 × 7622 km, 9.3° | passivation-related, likely | &gt;10 seen, 0 catalogued | — | R [11] |
| 19 Oct 2024 | Intelsat 33e (operational) | 35 797 × 35 773 km, 0.037° | not stated | 18 by 13 Jan 2025 | — | R [11] |
| 17 Jan 2025 | Unnamed payload, 3980 kg | MEO | propulsion | 0 (67 asserted) | — | R [7] |
| 1 Jun 2025 | Unnamed rocket body, 2020 kg | elliptical | unknown | 2 | — | R [7] |
| 5 Nov 2025 | Shenzhou-20 window | ~390 km | debris under 1 mm; through-crack over 1 cm; crew returned on Shenzhou-21 | — | — | R [22] |
| 17 Dec 2025 | Starlink-35956 | 418 km | tank vented; "small number" of slow objects | ESA lists a 530 kg LEO payload on 18 Dec, 10 asserted (same event, my inference) | — | S; R [7] |
| 29 Mar 2026 | Starlink-34343 | ~560 km | "internal energetic source" | tens | — | R [23] |
| 9 Jun 2026 | ZhuQue-2E stage 2026-128C | 416 × 327 km, 54.53° | after payload release | 7 (4 re-entered by 16 Jul) | — | R [9] |
| late Aug 2026 | Chinese Long March rocket body | LEO | — | tens to hundreds | — | S |
| Sep 2026 | USA 32 | — | — | — | — | S |
| 5 Oct 2026 | Meteor 2-7 | 855 km, 81° | unknown | tens | — | R [24] |
| 9 Dec 2026 | Chinese satellite launched Jul 2026 | LEO | — | ~20; a second December event is undisclosed | — | R [25] |

Cause shares:

| Source | Shares | Mark |
|---|---|---|
| NASA history, 268 breakups to 1 May 2022 | accidental explosion 128 (47.8 %); deliberate explosion 53 (19.8 %); deliberate collision 8 (3.0 %); accidental collision 7 (2.6 %); unknown 72 (26.9 %) | CALC from R [6] |
| NASA, to end 2024 | 214 of 282 breakups counted as accidental explosions; about 3 a year | R [12] |
| ESA, 661 events, all history | propulsion 27.53 %; unknown 27.53 %; anomalous 19.49 %; deliberate 8.78 %; aerodynamics 4.76 %; electrical 4.76 %; accidental 3.72 %; small impactor 2.53 %; collision 0.89 % | R [7] |
| ESA, last 10 years | propulsion 43.33 %; unknown 22.22 %; anomalous 13.33 %; electrical 7.78 %; small impactor 5.56 %; accidental, aerodynamics, deliberate 2.22 % each; collision 1.11 % | R [7] |

ESA also gives 9.8 non-deliberate events a year over 20 years, and 18 years as the age after which explosion probability is taken as zero (R [7]). NASA does not tabulate the battery/propulsion split in text.

Model check at ≥ 10 cm (CALC): Fengyun-1C 878 against 3532 catalogued; Cosmos 2251 843 against 1714; Iridium 33 587 against 657; Cosmos 1408 1388 against 1760; explosion with S = 1 gives 239 against 793 for the 2022 stage. The model under-predicts large modern events by a factor of 2–4.

## C. Population at end of 2026

| Quantity | Value | Mark |
|---|---|---|
| Catalogued on orbit, 25 Dec 2026 | 35 789 (payloads 20 805, of which active 17 744; debris and rocket bodies 14 984) | R [14] |
| US catalogue, 4 Aug 2026 | 34 054 (spacecraft 19 154; other 14 900) | R [9] |
| ESA tracked, 17 Nov 2026 | ~47 620; ~15 700 functioning | R [15] |
| ESA end 2025 | 44 964, including 11 087 unidentified; LEO 25 060 | R [7] |
| Model population, Feb 2026 | 68 450 &gt; 10 cm; 1.5 million 1–10 cm; 230 million 1 mm–1 cm | R [15] |
| Model population, Aug 2024 | 54 000; 1.2 million; 130 million | R [7] |
| Starlink, 25 Dec 2026 | 13 146 launched; 11 164 in orbit; 11 145 working; 9800 in operational orbit | R [13] |
| Starlink orbits | New launches at 462–467 km (53.16° and 97.29°), 482–484 km (43°), 448–450 km. Licence moves the 525/530/535 km shells to 480/485/475 km and adds 340–365 km shells. | R [8][9][17] |
| Guowang | 306 launched, 251 operational (source labels it "Xingwang"; my mapping). One batch at 1133 × 1136 km, 50° | R [13][8] |
| Qianfan | 276 launched, 224 operational; 1067 × 1070 km, 89° | R [13][9] |
| Kuiper; OneWeb | 498 launched (590–630 km, 51.9°); 692 launched (~1200 km, 87.9°) | R [13] |
| ISS | 413 × 423 km, 51.6° | R [9] |
| Tiangong | 389 × 391 km, 41.47° (docked Tianzhou-10 and Shenzhou-23) | R [9] |

Spatial density (objects per km³), ESA report Fig. 2.9, reference population 1 Aug 2024. I recovered the values from the figure's embedded plot coordinates (25 km bins), so treat them as read from a figure. Flux = density × 10 km/s (CALC).

| Altitude (km) | &gt; 10 cm | &gt; 1 cm | Flux &gt; 1 cm (per m² per year) |
|---|---|---|---|
| 300–325 | 3.2e-9 | 2.3e-8 | 7e-6 |
| 400–425 | 1.3e-8 | 5.7e-8 | 1.8e-5 |
| 450–475 | 3.3e-8 | 9.8e-8 | 3.1e-5 |
| 500–525 | 3.6e-8 | 1.4e-7 | 4.4e-5 |
| 550–575 | 2.7e-7 | 3.9e-7 | 1.2e-4 |
| 600–625 | 2.0e-8 | 1.9e-7 | 5.9e-5 |
| 700–725 | 2.1e-8 | 4.4e-7 | 1.4e-4 |
| 800–825 | 3.9e-8 | 8.2e-7 (peak) | 2.6e-4 |
| 850–875 | 3.3e-8 | 6.2e-7 | 2.0e-4 |
| 900–925 | 2.4e-8 | 4.7e-7 | 1.5e-4 |
| 1000–1025 | 1.6e-8 | 3.2e-7 | 1.0e-4 |
| 1200–1225 | 2.4e-8 | 1.7e-7 | 5.2e-5 |
| 1400–1425 | 1.9e-8 | 9.2e-8 | 2.9e-5 |
| 1500–1525 | 1.2e-8 | 2.1e-7 | 6.6e-5 |
| 2000 | 1.6e-9 | 5.2e-8 | 1.6e-5 |

- The &gt; 10 cm peak at 525–575 km is Starlink as of August 2024; it has since moved down to about 460–485 km (R [8][17]).
- No published curve for &gt; 1 mm was found. The two reference models differ by up to 100× at 1 mm, and by 2.3× at 1 cm at 800 km (R [19]).
- ESA puts the risk concentration near 850 km at 70–80° inclination (R [7]).

## D. How a cloud develops

| Phase | Time scale | Cause | Mark |
|---|---|---|---|
| Ellipsoid | minutes | Δv spread | R [20] |
| Ring along the orbit, pinched at the breakup point | "within a few hours" | different periods | R [20] |
| Pinch point disperses over hundreds of km | days; drifts to a node in weeks to months (88 days for Iridium 33) | J2 on node and perigee | R [20] |
| Band around the Earth | complete when fastest node drift laps slowest; even spread "generally years" | J2 | R [20] |

Formulas (standard textbook forms, **memory**; the numbers are CALC):
- Period: P = 2π·√(a³/μ); ΔP/P = 1.5·Δa/a; Δa ≈ 2a·Δv_along/v.
- Node drift: dΩ/dt = −1.5·J2·(R_E/p)²·n·cos i, with p = a(1−e²).
- Perigee drift: dω/dt = 0.75·J2·(R_E/p)²·n·(5cos²i − 1).
- Ring closure time ≈ P²/ΔP_spread; band closure time ≈ 360°/ΔΩ̇_spread.

| Case | Node drift (°/day) | Ring closes, ±100 m/s (±10 m/s) | Band closes, ±100 m/s |
|---|---|---|---|
| 400 km, 51.6° | −5.00 | 20 h (8 d) | 1.1 yr |
| 550 km, 53° | −4.49 | 20 h (8 d) | 1.2 yr |
| 480 km, 82.6° | −1.00 | 20 h (8 d) | ~5 yr |
| 800 km, 98.6° | +0.99 | 21 h (9 d) | ~5 yr |
| 850 km, 89° | −0.11 | 21 h (9 d) | ~6 yr (inclination spread only) |

Decay: dP/dt = −3π·a·ρ·(C_d·A/m). Density below 500 km: ρ = 6e-10·exp(−(h−175)/H) kg/m³, H = T/m, T = 900 + 2.5(F10.7−70) + 1.5·Ap, m = 27 − 0.012(h−200) (R [21]). Lifetime in days (CALC, C_d = 2.2, Ap = 10):

| A/m (m²/kg) | Start (km) | F10.7 = 70 | 150 | 200 |
|---|---|---|---|---|
| 0.005 | 400 | 577 | 235 | 157 |
| 0.005 | 500 | 6105 | 1661 | 924 |
| 0.01 | 400 | 289 | 117 | 78 |
| 0.01 | 500 | 3055 | 832 | 462 |
| 0.1 | 400 | 29 | 12 | 8 |
| 0.1 | 500 | 307 | 83 | 46 |
| 1.0 | 500 | 31 | 8 | 5 |

Above 500 km only published statements were found: below 600 km "several years"; at 800 km "often centuries"; above 1000 km "1,000 years or more" (R [16]).

## E. Collision risk in practice

- **Rate from flux:** N = F·A_c·t, with F = n·v_rel; P = 1 − exp(−N).
- **Per conjunction (R [3]):** project the combined covariance C onto the plane normal to relative velocity. Pc = (1/√det(2πC))·∬ exp(−rᵀC⁻¹r/2) dx dy over the hard-body circle of radius R.
- **Closed upper bound, used in US conjunction messages (R [3]):** Pc &lt; [erf(X+) − erf(X−)]·[erf(Y+) − erf(Y−)]/4, with X± = (x_miss ± R)/(√2·σx) and likewise for Y.

| Practice | Value | Mark |
|---|---|---|
| NASA red / yellow | Pc &gt; 1e-4 mitigation; &gt; 1e-7 attention | R [3][26] |
| First screening | 7 days before closest approach in LEO; 10 days elsewhere | R [3] |
| Decision point | 12–24 h before closest approach | R [3] |
| ESA | manoeuvre prepared above ~1e-4; hundreds of alerts a week; ~2 per satellite per week need an analyst; more than 1 manoeuvre per satellite per year; monitoring from 1e-6 | R [27][7] |
| Starlink threshold | 3e-7 in SpaceX's report; "one in one million" in the FCC order | R [18][17] |
| Starlink manoeuvres, 1 Dec 2025–31 May 2026 | 207 152 (Gen1 65 137, ~36 per satellite-year; Gen2 142 015, ~46); six collision-avoidance "outages" on Gen1 | R [18] |
| Starlink, previous half-year | 148 696 | S |
| ISS rule | manoeuvre if Pc &gt; 1 in 10 000 | R [16] |
| ISS box | about 4 × 50 × 50 km | S |
| ISS 1-in-100 000 rule; crew shelter when warning is too late | — | memory / S |
| ISS manoeuvres | 40 by 25 Nov 2024 (two that month); 41 on 30 Apr 2025, raising the orbit 0.53 km; NASA's page still says 41 in late 2026 | R [28][12][16] |
| Warnings | conjunction data messages from the 18th and 19th Space Defense Squadrons via Space-Track | R [3][18] |
| TraCSS | "remains in a pilot phase" (19 Dec 2026) | R [29] |
| Manoeuvre size | 0.01–0.05 m/s at least 20 h ahead; ISS 0.53 km raise ≈ 0.30 m/s | S; CALC |
| Cost | observations or communications interrupted; fuel shortens the mission | R [27] |

A per-year ISS table was not found, only running totals.

## F. What an impact does

| Size or condition | Effect | Mark |
|---|---|---|
| Micrometres | surface pits | R [30] |
| Millimetres | clear-hole penetration; highest mission-ending risk for robotic craft | R [30][8] |
| Under 1 mm | cracked the Shenzhou-20 window | R [22] |
| &gt; 1 cm | mission-critical damage; ISS critical parts withstand up to 1 cm | R [30][16] |
| ~10 cm | most likely catastrophic breakup | R [30] |
| 40 J/g | target-to-projectile mass ratio 1250 at 10 km/s; 2450 at 14 km/s (CALC). A 1000 kg satellite needs 0.8 kg at 10 km/s; a 6 t stage 4.8 kg. | R [31] |
| Fragments able to break a like-sized target | 90–100 per catastrophic collision; 45 % of catalogued-object collisions are catastrophic | R [31] |

- **LEO closing speed:** average 10 km/s, maximum 15 km/s (R [16]). ESA says "typically about 14 km/s" (R [30]). Geometry: v_c = √2·v_o·√(1 − cos θ); a published weighted mean is 9.7 km/s (R [32]). No tabulated distribution was found.
- **GEO:** up to 4 km/s (S).
- **Blast wave:** none in vacuum. A blast needs a medium; an explosion releases fragments, hot gas and radiation (S, popular-science source). I found no agency page stating this.
- **Gas reach (CALC):** 10 t of gas spread over a 1 km sphere gives about 1 Pa of dynamic pressure at 1 km/s, and 0.001 Pa at 10 km. Damage at distance is from fragments only.

## G. Rules

| Rule | Content | Mark |
|---|---|---|
| US practices 2019 | explosion probability &lt; 0.001; collision with ≥ 10 cm objects &lt; 0.001; small-debris damage preventing disposal &lt; 0.01; released debris &gt; 5 mm under 100 object-years; disposal reliability ≥ 0.9 (goal 0.99); ≤ 25 years; re-entry casualty risk &lt; 1 in 10 000; stored energy depleted | R [33] |
| FCC five-year rule | satellites launched after 29 Sep 2024 that end below 2000 km must be disposed of within 5 years | R [34] |
| FCC enforcement | Dish, 2 Oct 2023: EchoStar-7 left at 122 km instead of 300 km above GEO; $150 000 and a compliance plan | R [35] |
| Starlink licence | semi-annual reports; no further deployment after more than 100 post-failure object-years | R [17] |
| ESA standard 2023 | lifetime under 5 years and cumulative collision probability &lt; 1e-3; disposal success above 90 %; "zero debris created by 2030" | R [7][36] |
| Protected regions | LEO below 2000 km; GEO 35 786 ± 200 km | R [37] |
| GEO graveyard | ΔH = 235 km + 1000·C_R·A/m (km) | R, Wikipedia only [38] |
| GEO zone, US | 35 586–35 986 km; stay above for 100 years | R [33] |
| ISO 24113 | not opened | S |

## H. One breakup makes the next more likely

- NASA's model with no launches after 2004 holds the LEO population level to 2055, then growth. It gives 18.2 collisions in 200 years (10.8 catastrophic), about 60 % between 900 and 1000 km (R [39]).
- Later NASA runs give +330 % in 200 years with no disposal, +110 % with the 25-year rule at 90 % compliance, and +100 % with a 5-year rule (R [40]).
- ESA's 2026 runs show growth even with no launches; current behaviour carries 4 times the risk of its sustainability threshold (R [7]).
- Kessler's 2010 paper gave a 63 % chance of another catalogued collision by 2012 (R [31]).
- The CRASH Clock was 164 days in 2018 and about 5.5 days in June 2025 (R, abstract [41]). A December 2026 figure of 2.2 days is from a secondary site only (R [42]).

## I. What can be calculated and what can only be stated

| Honestly calculable | Published number only |
|---|---|
| Fragment counts by size, area, mass and Δv from the model, sampled at fixed quantiles so no dice are needed | Whether and when an object explodes (rates per year by class) |
| Fragment orbits, ring and band formation, decay with a stated atmosphere | Background density; sub-centimetre populations (models disagree up to 100×) |
| Which catalogued orbits cross the cloud, and the added collision rate n·v·A | Real covariances, so real Pc values |
| Catastrophic or not, from 40 J/g | Component-level damage from a given hit |
| Avoidance Δv and propellant | Operators' actual decisions and warning timing |
| Rule compliance | True fragment yield of modern satellites (model low by 2–4×) |

## Contradictions and gaps

- **Non-catastrophic mass:** NASA 2011 and 2026 use M_p·v²; Apetrii 2024 prints M_p·v. I recommend NASA's form.
- **Masses:** Cosmos 1408 is 1750 kg (NASA), 2180 kg (ESA) or 2200 kg [4]; Iridium 33 is 556 or 661 kg.
- **Counts:** Centaur fragments differ between NASA documents (181 vs 214; 105 vs 109). NOAA-16 is "unknown" in NASA's table but "battery" on its sheet.
- **Not found:** the 2025 ESA events' names; USA 32 and August 2026 details; Intelsat 33e mass and cause; Resurs-P1 cause; Gabbard ranges for 2022–2026 events (the period and inclination spreads above are the published substitute); any NASA issue after September 2026.

## Sources

1. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv15i4.pdf
2. https://d-nb.info/1353572714/34
3. https://www.nasa.gov/wp-content/uploads/2026/08/ca-handbook-volume2-nasa-sp-20205011318-rev2-vol2.pdf
4. https://arxiv.org/pdf/2111.12196
5. https://arxiv.org/pdf/2407.18197
6. https://orbitaldebris.jsc.nasa.gov/library/HOOSF_16e.pdf
7. https://www.sdo.esoc.esa.int/publications/Space_Environment_Report_I10R0_20260501.pdf
8. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv30i1.pdf
9. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv30i3.pdf
10. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv28i4.pdf
11. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv29i1.pdf
12. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv29i3.pdf
13. https://planet4589.org/space/con/star/stats.html and https://planet4589.org/space/con/conlist.html
14. https://celestrak.org/satcat/boxscore.php
15. https://sdup.esoc.esa.int/discosweb/statistics/
16. https://orbitaldebris.jsc.nasa.gov/faq/
17. https://docs.fcc.gov/public/attachments/DA-26-36A1.pdf
18. https://api-prod.fcc.gov/icfs-attachment/exp/api/v1/bff0244acfb947505791bf252f851ce6
19. https://conference.sdo.esoc.esa.int/proceedings/sdc8/paper/11/SDC8-paper11.pdf
20. https://conference.sdo.esoc.esa.int/proceedings/sdc7/paper/530/SDC7-paper530.pdf
21. https://www.sws.bom.gov.au/Category/Educational/Space%20Weather/Space%20Weather%20Effects/SatelliteOrbitalDecayCalculations.pdf
22. https://www.ecns.cn/cns-wire/2025-12-01/detail-ihexksem8479900.shtml
23. https://earthsky.org/space/starlink-satellite-breaks-up-debris-artemis-risk/ and https://www.scientificamerican.com/article/spacex-starlink-satellite-suffers-mysterious-anomaly-in-orbit/
24. https://earthsky.org/space/another-satellite-breakup-meteor-2-7-oct-5-2026/
25. https://satnews.com/2026/12/21/office-of-space-commerce-signs-crada-to-feed-leolabs-data-into-tracss-after-leo-debris-events/
26. https://www.nasa.gov/cara/step-2-close-approach-risk-assessment
27. https://www.esa.int/Space_Safety/Space_Debris/Automating_collision_avoidance
28. https://orbitaldebris.jsc.nasa.gov/quarterly-news/pdfs/ODQNv29i2.pdf
29. https://spacenews.com/leolabs-detects-two-potential-debris-events-in-leo/
30. https://www.esa.int/Space_Safety/Space_Debris/Hypervelocity_impacts_and_protecting_spacecraft
31. https://aquarid.physics.uwo.ca/kessler/Kessler%20Syndrome-AAS%20Paper.pdf
32. https://spaceacademy.net.au/watch/debris/collvel.htm
33. https://orbitaldebris.jsc.nasa.gov/library/usg_orbital_debris_mitigation_standard_practices_november_2019.pdf
34. https://docs.fcc.gov/public/attachments/FCC-22-74A1.pdf
35. https://docs.fcc.gov/public/attachments/DA-23-888A1.pdf
36. https://www.esa.int/Space_Safety/Space_Debris/Mitigating_space_debris_generation
37. https://conference.sdo.esoc.esa.int/proceedings/sdc4/paper/35/SDC4-paper35.pdf
38. https://en.wikipedia.org/wiki/Graveyard_orbit
39. https://vesta.astro.amu.edu.pl/Staff/Iwona/Science-2006-Liou-340-1.pdf
40. https://www.brookings.edu/wp-content/uploads/2020/05/Space-Junk-PPT_J.C.-Liou_5.13.20.pdf
41. https://arxiv.org/abs/2512.09643
42. https://cosmicherald.com/article/starlink-crash-viewer-207152-maneuvers-crash-clock-december-2026
