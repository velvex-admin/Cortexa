# 19 Flight safety, destruction and blast

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

**Marks:** R = page or PDF opened and read; S = search result only; CALC = my arithmetic; memory = not verified. Web pages were read through a summarising reader, and the PDFs ([6]–[9], [11]–[14], [18], [19], [23]) as raw text. eCFR and Legifrance refused access, so Part 450 was read on Cornell LII and the French text in a CNES consultation copy. No project file was touched; one temporary file was created by mistake outside the project and removed.

## A. Rules that decide whether a flight may take place

### A1. United States, 14 CFR Part 450 (all R)

| Subject | Limit | Section |
|---|---|---|
| Collective risk, public | Ec ≤ 1×10⁻⁴ per launch (lift-off to orbital insertion) and per re-entry | 450.101(a)(1), (b)(1) [1] |
| Collective risk, neighbouring operations personnel | Ec ≤ 2×10⁻⁴ | same |
| Individual risk | Pc ≤ 1×10⁻⁶ public; ≤ 1×10⁻⁵ neighbouring personnel | 450.101(a)(2), (b)(2) |
| Aircraft | Probability of impact by casualty-capable debris ≤ 1×10⁻⁶; airspace above this is closed | 450.101(a)(3), 450.133(d) [3] |
| Critical assets | P(loss of function) ≤ 1×10⁻³ per asset; ≤ 1×10⁻⁴ for a critical payload | 450.101(a)(4) |
| High-consequence protection | Conditional expected casualties (CEC) ≤ 1×10⁻³ for every foreseeable failure mode, or flight abort, or demonstrated reliability | 450.101(c) |
| Flight safety system grade | CEC &gt; 1×10⁻²: system per 450.145 (design reliability 0.999 at 95 % confidence, onboard and ground parts each). CEC 1×10⁻³ to 1×10⁻²: system per 450.143 | 450.108(b) [2], 450.145(b) [4] |
| Flight safety limits | Must keep 450.101 met, keep CEC ≤ 1×10⁻² in uncontrolled areas, stop flight before a period of materially increased exposure if a critical parameter is out of range (the "gate"), and account for data loss and time delay | 450.108(c), (d) |
| Abort rules | Abort when valid data show a limit violated; when the vehicle approaches a state that would disable the system; when tracking is invalid and further flight could violate a limit | 450.108(f) |
| Disposal | Meet re-entry criteria or target a broad ocean area | 450.101(d) |
| Notification | Publish the region holding, with 97 % probability, all casualty-capable debris from normal events | 450.101(f) |
| Ship areas | 97 % containment of planned debris; area where P(impact on or near a vessel) &gt; 1×10⁻⁵ | 450.133(b) |
| Land areas | 97 % containment; where individual risk is exceeded; where population must be reduced to meet Ec | 450.133(c) |
| Collision avoidance | Inhabitable object: Pc ≤ 1×10⁻⁶, or ellipsoid 200 km in-track × 50 km cross-track and radial, or 200 km sphere. Active payload: Pc ≤ 1×10⁻⁵ or 25 km sphere. Tracked debris with radar cross-section &gt; 0.1 m²: Pc ≤ 1×10⁻⁵ or 2.5 km sphere | 450.169(a) [5] |
| Screening | From 150 km to insertion and at least 3 h from lift-off; none if apogee &lt; 150 km; result needed ≥ 3 h before window; launch times that violate are closed | 450.169(b)–(f) |

Status 2026: Part 450 applies to all licences since 10 March 2026 (S). Five proposed amendments were published on 5 October 2026, one on overpressure blast analysis; I found no final rule (S, https://www.hklaw.com/en/insights/publications/2026/10/faa-proposes-5-rules-to-streamline-part-450-commercial-space-licensing).

### A2. RCC 321-23, November 2023 (R [8])

| Criterion | Public | Mission-essential / neighbouring |
|---|---|---|
| Individual casualty, per mission | 1×10⁻⁶ | 1×10⁻⁵ |
| Expected casualties, per mission | 1×10⁻⁴ | 3×10⁻⁴ (neighbouring alone 2×10⁻⁴) |
| Individual fatality (advisory) | 1×10⁻⁷ | 1×10⁻⁶ |
| Expected fatalities (advisory) | 3×10⁻⁵ | 3×10⁻⁴ |
| Annual expected casualties | 3×10⁻³ | 3×10⁻² |
| Aircraft hazard volume | Impact probability &gt; 1×10⁻⁶ (non-mission) | &gt; 1×10⁻⁵ |
| Ship warning area | &gt; 1×10⁻⁵ | &gt; 1×10⁻⁴ |
| Crewed spacecraft | Pc ≤ 1×10⁻⁶, or 200 × 50 × 50 km, or 200 km sphere | — |
| Active satellites (advisory) | Pc ≤ 1×10⁻⁴, or 25 × 7 × 7 km, or 25 km sphere | — |
| Catalogued objects &gt; 1 m² (provisional, 2023) | Aggregate Pc ≤ 1×10⁻⁵, or 8 km in-track × 1 km | — |

Catastrophic risk: meet the curve of Figure 3-1 (not legible in text) or 450.101(c).

Thresholds of harm (R [6] §12.1.5, 9.8):

| Target | Threshold below which debris is ignored |
|---|---|
| Person in the open | 11 ft·lbf (14.9 J, CALC) and 34 ft·lbf/in² (7.1 J/cm², CALC) |
| Person under a roof | 17 ft·lbf (23 J) on the roof |
| Aircraft | Mass &lt; 0.4 g ignored; any fragment &gt; 300 g assumed to cause a casualty |
| Blast, person in the open | 2 psig |
| Blast, falling walls and roofs | 1 psi |
| Blast, windows | 0.25 psig for debris analysis; far-field analysis must go below 0.1 psi |

### A3. Other countries

| Country | Published rule | Mark |
|---|---|---|
| France (Kourou) | Probability of at least one victim: 2×10⁻⁵ for lift-off to orbit including failures; 10⁻⁷ per nominal falling element; 2×10⁻⁵ for controlled re-entry of an orbited element; 10⁻⁴ only if controlled re-entry is impossible; 2×10⁻⁵ for recovery of each reusable element. The 99.999 % impact zone must not touch any state's territory or territorial waters without its agreement. Return of a space object: 10⁻⁴ (art. 20, 23, 44, 46) | R [11]: December 2022 consultation copy showing the text in force. The 28 June 2024 amendment was not read (S) |
| Japan | Guideline requires risk "satisfying international standards" and tabulates 1×10⁻⁴ (US, ESA) and 2×10⁻⁵ (France); blast area threshold 6.9 kPa (1.0 psi); fragments &gt; 15 J counted. I did not see a separate Japanese number in the pages read | R [12] |
| New Zealand | Safety case required under the 2017 Act; no numeric criteria found | S; not published as far as found |
| China | No published numeric criterion found. Practice: evacuation notices to villages under the path. 2019 Long March 3B from Xichang: notice to 14 villages, cut power 20 min before, shelter; a booster crushed a building; no injuries. 1996 Long March 3B: at least 6 dead, 57 injured (official) | R [22] |
| China, later cases | June 2024 hypergolic stage fell beside a village in Guizhou; December 2023 booster near a home in Hunan; grid fins and parachutes tested to shrink drop zones; Philippine agency issues advisories for Wenchang launches | S |
| Russia / Kazakhstan | Numbered drop zones in Kazakhstan and Altai; Proton held to three azimuths; first-stage zones about 310 km, second-stage about 1,985 km downrange; Kazakhstan blocked launches in 2012 over a zone | S (https://russianspaceweb.com/baikonur_downrange.html) |
| India | No numeric criterion found; polar launches from Sriharikota turn to avoid Sri Lanka | S |

### A4. Re-entry

| Item | Fact | Mark |
|---|---|---|
| 1 in 10,000 rule | NASA-STD-8719.14 (controlled and uncontrolled, fragments &gt; 15 J), ESA, US ranges, FAA, France for uncontrolled return | R [12], [11] |
| Controlled re-entry | Footprint placed over uninhabited ocean; at least 263 spacecraft sent to the South Pacific area, about 2,688 km from land | R (https://www.nasa.gov/odpo/reentry/); count S |
| Long March 5B cores (21–23 t; sources differ) | 2020 debris on Ivory Coast villages; 2021 Indian Ocean; July 2022 debris on Borneo; 4 Nov 2022 Spain closed airspace 40 min, 300 flights delayed | S |
| Falcon 9 stage, Poland, 19 Feb 2025 | Deorbit burn not made (oxygen leak, per SpaceX); re-entry 04:46–04:48; tanks found at Komorniki and near Wiry; no injuries | S |
| Starship flight 7, 16 Jan 2025 | Debris on the Turks and Caicos; debris response area active 71 min, closure about 86 min; at least 11 aircraft inside, one fuel emergency | R [15] |
| Starship flight 8, 6 Mar 2025 | Zones active about 30 min; 171 departures delayed, 28 diverted | R [15], [25] |
| Starship flight 9, 27 May 2025 | Airspace closed in advance for 1,600 nmi; 1 aircraft diverted, 1 held 24 min | R [15] |
| 2026 | Starship flight 12 (22 May): booster failed to relight and fell in the Gulf; mishap investigation ordered. Zhuque-2E stage debris found in Minnesota and Kalimantan (attribution unofficial) | S |

### A5. Overflight

| Site | Refused or constrained | Mark |
|---|---|---|
| Florida | Polar corridor used since 30 Aug 2020 only with autonomous termination and a turn after clearing the coast, then over Cuba | S |
| Starbase | February 2026 decision adds paths over northern Florida and south past Yucatán, Cuba, Jamaica, Caymans, and ship returns across Mexico (hazard area about 3,700 nmi). Foreign states "would be expected to close" their airspace; trajectories designed "with limited population overflight" | R [14]; Mexico's objection S |
| Vandenberg | Southward only; eastward crosses land | S |
| Israel | Westward (retrograde) over the Mediterranean to avoid neighbours | S |
| Kourou | Sector about −10.5° to +91.5° or +93.5° (sources differ) | S |
| Sriharikota, Wenchang | Turn round Sri Lanka; stages fall off Luzon | S |

## B. Flight termination

| Item | Fact | Mark |
|---|---|---|
| Triggers | See 450.108(f) above. On data loss a countdown timer starts ("duration of acceptable data loss") | R [2], [7] §10.3 |
| Delay | Hardware typically &lt; 1 s; human officer 3–5 s; autonomous at millisecond level | R [7] §10.4, [21] |
| Action | Engine shut-down, or explosive charges that open the tanks; article describes a "cord laced with small explosives" | R [6] §8.2.2, [21] |
| Starship flight 1 | All detonators fired; vehicle tumbled intact about 40 s before breaking up; 63 corrective actions; longer cord fitted | R [21] |
| Crewed vehicle | Escape must start automatically on a destruct command, with a delay before destruction | R [18] 4.7.1.5 |
| Fragment count, liquid stage explosion (dry weight W 1,000–50,000 lb) | Fragments &gt; 300 g: 2.5·W^0.52 to 7.5·W^0.52. Casualty area (ft²): 48·W^0.52 to 72·W^0.52. With little propellant: count ÷ 3, area − ⅓ | R [6] §9.8.2 |
| Casualty area per fragment | A = π(r_fragment + 1 ft)² | R [6] §9.8 |
| Classes | β = W/(C_D·A) in lb/ft². Within a class: β_max/β_min &lt; 1.7, mass and area ratios &lt; 2. Catalogue down to 1 psf (aircraft) and 3 psf (people); ≤ 1.3 psf negligible on the ground | R [6] §8, 9.6 |
| Imparted velocity | Maxwellian, quoted maximum = 97th percentile | R [6] §9.7.3 |
| Footprint shortcut | 97 % debris footprint with mean wind plus 10-mile radius; add 1,000 ft for inert debris | R [7] §13.4.2 |

No vehicle-specific debris catalogue was found in a public document.

Simple fall method (CALC, my formulation, not from the circulars):
1. β_SI [kg/m²] = 4.882 × β [psf].
2. Terminal speed v_t(z) = √(2·β_SI·g/ρ(z)), with ρ = 1.225·exp(−z/H), H ≈ 7,200 m.
3. Fall time from height h: t ≈ (2H/v_t0)·(1 − exp(−h/2H)), where v_t0 is the sea-level value.
4. Impact point = vacuum impact point of the breakup state + wind × t.
5. Checks: β = 3 psf gives v_t0 = 15.3 m/s and 8 min from 10 km. β = 0.1 psf gives about 86 min from high altitude, which agrees with the 71–86 min closure of flight 7.

## C. Explosions at the pad

| Propellants | TNT equivalence, launch pad | Test stand | Mark |
|---|---|---|---|
| Oxygen/kerosene | 20 % up to 500,000 lb plus 10 % of the excess | 10 % | R [9] Table 5-22, [10] |
| Oxygen/hydrogen | Larger of 8·W^(2/3) lb (W in lb) or 14 % | same | R |
| N₂O₄ with hydrazines | 10 % | 5 % | R |
| Oxygen/methane | Minimum 100 % "until further notice"; may go up or down | same | R [9] §5.33.20.9 (approved 13 July 2026) |
| Solids | Class 1.1 or 1.3 curves by impact speed | — | R [6] §12.12, figures only |

Methane tests: mixed liquid methane/oxygen behaves as a sensitive high explosive, with overpressure above equal masses of C-4 in limited tests (R [24]). The 2025 test summary gives no numbers on its abstract page (R, https://ntrs.nasa.gov/citations/20250001327).

Formulas:
- Yield: Y = F_TNT × w; scaled distance K = d/Y^(1/3) in ft/lb^(1/3) (K_metric = K/2.52) (R [6] §12.10, [9]).
- Pressure at K (R [9] App. E): 24 → 2.3 psi; 30 → 1.7; 40 → 1.2; 50 → 0.9; 60 → 0.7; 70 → 0.6; 80 → 0.5; 90 → 0.4; 100 → 0.3; 150 → 0.2; 328 → 0.0655.
- Fit: P [psi] ≈ 1.2·(40/K)^1.3, within about 20 % for K 24–330 (CALC).
- Fireball radius (ft, W in lb): 5.02·W^0.316 kerosene; 5.52·W^0.306 hydrogen; 4.43·W^0.316 hydrazine; use hydrogen for others (R [6] §12.14). Inside the radius counts as a casualty.
- Fireball duration: t [s] = 0.196·W^0.349, scatter 84 %, data up to 250,000 lb (R [13]).
- Fragments: public area distance not less than 1,250 ft for 450–30,000 lb (R [10]).

| Pressure | Effect | Mark |
|---|---|---|
| 2.3 psi (K24) | Unstrengthened buildings about 20 % damage | R [9] |
| 1.7 psi (K30) | About 10 % damage; aircraft landing or taking off may crash | R |
| 1.2 / 0.9 psi (K40/K50) | Inhabited building distance; about 5 % damage; injuries from glass | R |
| Window breakage (small / medium / large pane) | 1.2 psi: 85/100/100 %. 0.5 psi: 16/94/100 %. 0.2 psi: 1/8/49 %. 0.0655 psi: 0/0.1/0.8 % | R [9] Table E-3 |

| Event | Published | Check | Mark |
|---|---|---|---|
| N1 5L, 1969 | Fell from about 200 m; up to 85 % of propellant did not detonate; pad wrecked; windows out at 6 km, one at 35 km; debris to 10 km; repair at least 1 year. Yield: "4.5–5 tons" on one page, about 7 kt on others — contradictory | With about 2,400 t propellant (memory), the kerosene rule gives about 263 t TNT, K = 236 at 6 km, P ≈ 0.12 psi: a few per cent of large panes, consistent. 35 km needs atmospheric focusing. Fireball about 408 m, 43 s (extrapolated) | R [16]; CALC |
| Antares, 2014 | Destruct sent just before ground impact; pad and nearby buildings damaged; no yield or distances | — | R [23] |
| AMOS-6, 2016 | Pad returned to service 15 Dec 2017 (about 14 months); no yield | — | S |
| Starship flight 1, 2023 | Pad concrete thrown; material to 10 km; 385 acres of debris; 3.5-acre fire | — | R [21]; S |
| Starship S36, 18 Jun 2025 | Pressure vessel failure; test stand and tank farm badly damaged; no yield | — | S |
| New Glenn, 28 May 2026 | Static fire; both stages destroyed; origin a main oxygen valve on one engine; transporter-erector to be replaced, tower repairable, tanks and water tower not significantly damaged; debris cleared by 25 June; return to flight moved to January 2027; no injuries; no yield or distances | By the NASA rule the siting yield equals propellant mass | R [17] |

## D. Closures in practice

| Item | Figure | Mark |
|---|---|---|
| Starship, Florida-overflight path | Hazard area about 1,600 nmi; active 40 min to 2 h; 7–120 aircraft per launch at night, 133–400 at peak; up to 8,800 per year | R [14] |
| Starship ship return | About 3,700 nmi; 40–60 min; 20–200 aircraft per operation; up to 4,400 per year | R [14] |
| Starship flight 9 forecast | 175 flights, average delay 40 min; flight 8 area was 885 nmi | R [15]; S |
| Boca Chica access restrictions | 500 h per year plus 300 h for anomaly response | R [14] |
| Boca Chica evacuation | Homes within about 2 miles; residents told to leave for overpressure risk (2021) | S; current zone not found |
| Falcon 9 | Launch hazard box near the pad roughly 4.6 × 12 nmi; airspace windows 50 min to 4.7 h | S |
| SLS Artemis II (April 2026) | Hazard box about 169 × 33 nmi (CALC from S coordinates); airspace active from 1 h before | S |
| Crewed Falcon 9 timeline | Arm retract T−42 min, escape armed T−38, loading from T−35 (CALC from S times) | S |

Pad clear distance during crewed fuelling: not found.

## E. Crewed flights

| Item | Fact | Mark |
|---|---|---|
| Abort coverage | "From the launch pad until Earth-orbit insertion", for loss of thrust and loss of control | R [18] 4.7.1.2 |
| Weather | No launch if pad wind at 162 ft &gt; 30 mph; no launch if downrange weather violates splashdown limits for an escape; over 50 locations monitored for wind, waves, lightning, precipitation | R [19] |
| Splashdown limits | Wind ≤ 10–12 knots; lightning not within 10 miles; wave limits as a height/period relation (no numbers published) | R [20] |
| Loss of crew | Required 1 in 270 for a 210-day mission; 1 in 500 for ascent and entry. Reported for the first crewed Dragon: 1 in 276, with 1 in 60 loss of mission | S |

Boeing's figure: not found.

## F. A flight is refused when…

| Refusal | Inputs | Source |
|---|---|---|
| Ec &gt; 1×10⁻⁴ (France 2×10⁻⁵) | Failure probability by time, debris classes, population grid | 450.101(a)(1); French art. 20 |
| Individual risk &gt; 1×10⁻⁶ at an occupied place | Same, per location | 450.101(a)(2) |
| CEC &gt; 1×10⁻³ with no termination system | Worst failure at each instant, population under footprint | 450.101(c) |
| CEC &gt; 1×10⁻² and system below 0.999 | System reliability | 450.108(b), 450.145 |
| Aircraft or ship inside a hazard area at lift-off | Contours 1×10⁻⁶ (air), 1×10⁻⁵ (sea); traffic | 450.133; RCC 3.3, 3.4 |
| Planned impact zone (99.999 %) touches foreign territory | Stage impact dispersion | French art. 23 |
| Conjunction at the chosen lift-off second | Catalogue, trajectory | 450.169 |
| Uncontrolled re-entry risk &gt; 1×10⁻⁴ | Surviving fragments &gt; 15 J, inclination, year | NASA-STD-8719.14; French art. 44 |
| Inhabited building inside K40/K50 arc of the pad | Propellant mass, equivalence | NASA-STD-8719.12B |
| Critical asset loss &gt; 1×10⁻³ | Blast and debris at neighbouring pads | 450.101(a)(4) |
| Crewed: abort-zone weather out of limits, or pad wind &gt; 30 mph | Wind, sea state along track | NASA fact sheet |
| Crewed: no abort capability over part of ascent | Escape envelope | NASA-STD-8719.29 |

**Not found:** RCC 321 supplement text; Figure 14 yield values; published debris catalogues; yields for AMOS-6, S36 and New Glenn; Chinese, Indian and New Zealand numeric criteria; current French 2024 text; pad clear distance for crewed fuelling; current Boca Chica evacuation zone.

## Sources read
1. https://www.law.cornell.edu/cfr/text/14/450.101
2. https://www.law.cornell.edu/cfr/text/14/450.108
3. https://www.law.cornell.edu/cfr/text/14/450.133
4. https://www.law.cornell.edu/cfr/text/14/450.145
5. https://www.law.cornell.edu/cfr/text/14/450.169
6. https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_450.115-1B.pdf
7. https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_450.108-1_Flight_Abort_Rule_Development.pdf
8. https://www.trmc.osd.mil/wiki/download/attachments/113019901/321-23_Common_Risk_Criteria_Test_Ranges.pdf
9. https://standards.nasa.gov/system/files/tmp/NASA-STD-8719.12_RevsionB_final.pdf
10. https://www.law.cornell.edu/cfr/text/14/appendix-E_to_part_420
11. https://cnes.fr/sites/default/files/drupal/202211/default/rt_ng_pour_consultation.pdf
12. https://www8.cao.go.jp/space/english/activity/documents/guidelines1-1.pdf
13. https://ntrs.nasa.gov/api/citations/19650022652/downloads/19650022652.pdf
14. https://www.faa.gov/space/stakeholder_engagement/spacex_starship/Final_Tiered_EA_Additional_Launch_Trajectories_Starship_RTLS_mission_profiles_SpaceX_Starship-Super_Heavy_Boca_Chica.pdf
15. https://www.propublica.org/article/spacex-faa-launch-airlines-safety-explosions-florida-caribbean
16. https://www.russianspaceweb.com/n1_5l.html
17. https://en.wikipedia.org/wiki/2026_New_Glenn_rocket_explosion
18. https://standards.nasa.gov/sites/default/files/standards/NASA/Baseline/0/NASA-STD-871929-Baseline.pdf
19. https://www.nasa.gov/wp-content/uploads/2021/07/falcon9_crewdragon_launch_weather_criteria_fact_sheet.pdf
20. https://www.nasa.gov/reference/nasa-spacex-crew-launch-return-operations/
21. https://aerospaceamerica.aiaa.org/features/termination-shock/
22. https://www.cnbc.com/2019/11/26/chinese-rocket-crushes-houses-after-government-warning-to-residents.html
23. https://www.nasa.gov/sites/default/files/atoms/files/orb3_irt_execsumm_0.pdf
24. https://ntrs.nasa.gov/citations/20230003742
25. https://www.flyingmag.com/exploding-spacex-starship-disrupts-air-travel-for-second-time/
