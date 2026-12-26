# 18 Anticipating and investigating failures

Report of a research agent of 26 December 2026, unchanged but for its title and notes on its temporary files. Only what is marked as read (R) may enter the program, after the page has been opened again (D-80).

Marks: **R** = opened and read; **S** = search result only; **CALC** = my arithmetic; **memory** = not verified this session.

## A. Anticipation before a test

### A1. Failure modes, effects and criticality analysis

| Item | MIL-STD-1629A (1980) — R | ECSS-Q-ST-30-02C (2009) — R (text mirror) |
|---|---|---|
| Steps | (a) define system, missions, phases, failure definitions; (b) block diagrams; (c) identify all item and interface failure modes and effects; (d) assign severity by worst consequence; (e) detection methods and compensating provisions; (f) corrective design or actions; (g) effects of those actions; (h) document, list what design could not correct | Describe product; identify failure modes and effects; assume each failure is the only one; assign severity; detection; compensating provisions; corrective actions for critical items; document; critical items list |
| Sheet columns | Identification number · item/functional identification · function · failure modes and causes · mission phase/operational mode · effects (local, next higher level, end) · detection method · compensating provisions · severity class · remarks | Identification number · item · function · failure mode · cause · phase · effects (local, end) · severity · detection/symptoms · compensating provisions · recommendations · remarks |
| Criticality sheet adds | Failure probability or data source · β · α · λp · t · Cm · Cr | Severity number SN · probability number PN · criticality number CN |
| Severity | I Catastrophic (death or system loss); II Critical (severe injury, mission loss); III Marginal (delay, degradation); IV Minor (unscheduled repair) | 1 Catastrophic (SN 4); 2 Critical (SN 3); 3 Major (SN 2); 4 Minor/negligible (SN 1) |
| Likelihood | A Frequent &gt;0.20 of the item's overall failure probability; B Reasonably probable 0.10–0.20; C Occasional 0.01–0.10; D Remote 0.001–0.01; E Extremely unlikely &lt;0.001 | PN 4 Probable P&gt;1E-1; PN 3 Occasional 1E-3&lt;P≤1E-1; PN 2 Remote 1E-5&lt;P≤1E-3; PN 1 Extremely remote P≤1E-5 (the standard calls this an example) |
| Criticality | Cm = β·α·λp·t; Cr = ΣCm. β: actual loss 1.00, probable 0.10–1.00, possible 0–0.10, none 0 | CN = SN × PN (1–16). Critical item if catastrophic or CN ≥ 6; in plain FMEA, a single-point failure of severity 1–3 |

- **Stated limits (R):** 1629A says "This standard does not apply to software". Each failure is treated as the only one in the system. The 1984 notice is in the copy read; cancellation in 1998 is S.
- **Worked example:** I found no published space worksheet. A row built from NASA's CRS-7 facts (R), labelled as my construction:

| Item | Function | Mode and cause | Phase | Local → end effect | Detection | Provision | Class |
|---|---|---|---|---|---|---|---|
| Rod end of the helium bottle strut, stage 2 oxygen tank | Hold bottle against buoyancy | Fracture; industrial-grade 17-4 PH casting, unscreened | Ascent | Bottle freed → hits dome → tank rupture → vehicle lost | None; under 1 s | None; single failure point | I (ECSS 1; critical item) |

### A2. Fault tree analysis (NASA Fault Tree Handbook, v1.1, 2002 — R)

1. Identify the objective.
2. Define the top event.
3. Define scope.
4. Define resolution.
5. Define ground rules.
6. Construct the tree.
7. Evaluate it.
8. Interpret and present.

| Symbol | Meaning (Table 4-1) |
|---|---|
| AND / OR | All inputs occur / at least one occurs |
| COMBINATION | n of the inputs occur |
| EXCLUSIVE OR | Exactly one occurs |
| PRIORITY AND | All occur in a set order |
| INHIBIT | One input, in the presence of an enabling condition |
| Basic / undeveloped / house / conditioning event | No further development / not developed (low consequence or no information) / normally expected / restriction on a gate |

- **Minimal cut set:** the smallest set of basic events that, all occurring, cause the top event. It is found by Boolean reduction (A·A=A, A+A·B=A). A single-event cut set is a single point failure.
- **Example (ch. 11, monopropellant thruster):** top event "thruster supplied with propellant after thrust cutoff"; 9 gates, 8 basic events.
  - Seven minimal cut sets: E6·E7, E6·E8, E5·E7, E5·E8, E1·E3, E1·E4, E1·E2. No single point failure.
  - With the handbook's hypothetical probabilities the sets sum to 2.3×10⁻⁴ by the rare-event approximation (re-added: 2.32×10⁻⁴, CALC).
- The handbook's section 4.8 is titled "FMEAs Cannot be Combined to Make a Fault Tree" (R, contents page).

### A3. Hazard analysis and risk matrix (MIL-STD-882E, 2012 — R via a conference deck reproducing Tables I–III; the standard itself was not opened)

Eight elements: document the approach; identify hazards; assess risk; identify mitigations; reduce risk; verify and validate; accept risk; manage life-cycle risk.

| Severity | Criteria |
|---|---|
| 1 Catastrophic | Death, permanent total disability, irreversible significant environmental impact, or loss ≥ $10M |
| 2 Critical | Permanent partial disability, hospitalisation of ≥3 people, reversible significant environmental impact, or $1M–$10M |
| 3 Marginal | Lost work day(s), reversible moderate environmental impact, or $100K–$1M |
| 4 Negligible | Less than a lost work day, minimal impact, or &lt; $100K |

| Probability | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| A Frequent | High | High | Serious | Medium |
| B Probable | High | High | Serious | Medium |
| C Occasional | High | Serious | Medium | Low |
| D Remote | Serious | Medium | Medium | Low |
| E Improbable | Medium | Medium | Medium | Low |
| F Eliminated | Eliminated | Eliminated | Eliminated | Eliminated |

- The levels are qualitative ("likely to occur often" down to "so unlikely…"). Improbable is "generally considered" below one in a million. Training, warnings or protective equipment cannot move a hazard to F.
- A possible later revision (2023) was seen only in search (S).
- NPR 8715.3 and NASA-STD-8719.x were not opened.
- **Example (constructed):** the CRS-7 strut hazard, judged before flight as "unlikely but possible", is 1D = Serious.

### A4. System-theoretic process analysis (Leveson &amp; Thomas, 2018)

The handbook could not be opened (503 and 403), so this rests on a secondary paper (R) and memory.

1. Define the purpose: losses, hazards, constraints.
2. Model the control structure.
3. Identify unsafe control actions.
4. Identify loss scenarios.

- **Hazard (handbook, quoted by the secondary paper):** "a system state or set of conditions that, together with a particular set of worst-case environmental conditions, will lead to a loss".
- **Four ways a control action is unsafe:** not provided; provided and causes a hazard; wrong timing or order; wrong duration.
- **Why it finds more:** it "does not presuppose failure mechanisms" and examines harm "even when processes are operating as-designed" (secondary, R).
- **Example (Ariane 501 board report, R):** no part broke.
  - The inertial unit did what its specification said and shut its processor down on an exception; the backup did the same 0.05 s earlier.
  - The flight computer read the diagnostic pattern as flight data and commanded full nozzle deflection.
  - Unsafe control action: "shutdown provided during flight". A single-failure FMEA does not contain this.

### A5. Probabilistic risk assessment (NASA/SP-2011-3421)

- The guide was not opened. Its existence and editors (Stamatelatos, Dezfuli) are S; the outline is memory: objectives, familiarisation, initiating events, event trees, fault trees, data, quantification, uncertainty, ranking.
- The Fault Tree Handbook foreword (R) says the method uncovered "design and operational weaknesses that escaped even some of the best deterministic safety and engineering experts".
- Its admitted limit (Cross &amp; Vesely 2018, abstract R): new vehicles had "significantly higher failure rates in early flights" than assessments predicted, because the assessment models a mature vehicle.
- **How deterministic software can show a probability:** display a number, never draw from it.
  1. Published record, labelled Published: 52 launch-vehicle errors in 795 US orbital flights 1980–2015 (R).
  2. A value calculated from the owner's own count of flights, labelled Calculated, with the formula shown (section E).

### A6. Margins, test levels, envelope expansion, instrumentation

| Topic | Figure | Mark |
|---|---|---|
| GSFC-STD-7000 | Qualification and protoflight: 1.25 × limit load; vibration and acoustics at flight level +3 dB | S |
| GSFC-STD-7000 | Durations 2 min (qualification) / 1 min (protoflight, acceptance); thermal ±10 °C beyond predicted | memory |
| SMC-S-016 | Acceptance at maximum predicted environment; qualification +6 dB; thermal 10 °C beyond acceptance | memory |
| Part-level margin | Maker's recommended 4:1 factor of safety ignored on the CRS-7 rod end | R |
| "Test like you fly" | Aerospace guides TOR-2010(8591)-6 and TOR-2014-02537 exist; not opened | S |
| "Test like you fly" | Ariane board R2: closed-loop system test with real equipment; R10: trajectory data in test requirements | R |
| Envelope expansion | NASA's Type A definition excludes departures from controlled flight that were "pre-briefed" or mitigated through the flight test process | R |
| Envelope expansion | Each flight goes a step further; no defining document was opened | memory |
| Saturn V | 22 telemetry links, more than 3,500 measurements | S |
| Falcon 9 CRS-7 | Millisecond timeline; 115 indications in 800–900 ms; data lost to telemetry buffering (finding TF-4) | R |
| Falcon 9 | "About 3,000 channels" | memory |
| Shuttle, Starship | No count found | — |

## B. Investigation after a failure

### B1. FAA (14 CFR 450.173 and 401.7 — R via Cornell LII; eCFR blocked the request)

1. Notify the FAA Washington Operations Center immediately if there is a fatality or serious injury; otherwise within 24 hours.
2. Send a written preliminary report within 5 days. Contents: date and time; sequence of events; intended and actual locations; debris impact points; vehicle and payload; casualties; damage and cost; hazardous materials; containment actions; weather; consequences for similar vehicles.
3. Carry out emergency response and preserve data and physical evidence.
4. Investigate root causes and report the results to the FAA.
5. Identify and implement preventive measures before the next flight, unless the Administrator approves otherwise.
6. Keep records (450.219(b)).

- **"Mishap" (401.7)** is one definition with nine triggers: fatality or serious injury; safety-critical system malfunction; safety organisation or procedure failure; high risk to people; substantial damage to outside property; unplanned substantial damage to own property; unplanned permanent loss of the vehicle; debris outside the planned area; failure to complete as planned.
- There are no numbered classes. They were proposed and dropped (memory).

### B2. NASA NPR 8621.1D (R)

| Class | Damage or mission-failure cost | Injury |
|---|---|---|
| A | ≥ $2,000,000, or crewed hull loss | Fatality or permanent total disability |
| B | $500,000–$2,000,000 | Permanent partial disability, or ≥3 hospitalised |
| C | $50,000–$500,000 | Lost-time injury, or 1–2 hospitalised |
| D | $20,000–$50,000 | Other recordable injury |
| Close call | &lt; $20,000 with mishap potential | First aid or less |

- **Time limits:** safety office notified within 1 hour (A, B, high visibility); Administrator within 24 hours; recorded within 24 hours; provisional board list within 48 hours; board appointed within 7 workdays; status report every 30 workdays; report delivered ≥5 workdays before endorsement review. No fixed due date for the report.
- **Board:** A needs at least 5 members, B at least 3; an odd number of voting members; majority independent; federal personnel; non-voting ex officio; legal and public affairs advisers. The Administrator appoints for A.
- **Causes:**
  - Proximate: "the event that occurred, including any conditions existing immediately before the undesired outcome".
  - Intermediate: existed before the proximate cause and directly resulted in it.
  - Root: "primarily associated with organizational factors".
- **Report (A, B):** signatures; executive summary; narrative; data gathered; timeline; analysis techniques; event and causal factor tree; findings; recommendations; minority report. Witness names are excluded.
- **Evidence:** the board impounds data, records and equipment and never releases originals. Only the chair releases the site.
- A structured method is mandatory, with fault tree analysis named as an example. Recommendations must be "clear, verifiable, achievable, measurable, and traceable".
- An interim directive (NID 8621.157) may supersede parts; it was not opened.

### B3. ESA, CNES and Arianespace inquiry boards (R)

| Case | Failure | Board | Report | Days (CALC) | Board and outcome |
|---|---|---|---|---|---|
| Ariane 501 | 4 Jun 1996 | Began 13 Jun | 19 Jul 1996 | 45 | Appointed by ESA Director General and CNES Chairman; 9 members and 5 advisers; 14 recommendations |
| Vega VV15 | 10 Jul 2019 | Appointed 11 Jul | 4 Sep 2019 | 56 | Co-chaired by ESA Inspector General and an Arianespace senior vice president; cause "most likely" a thermo-structural failure of the Z23 forward dome; inadvertent neutralisation "unlikely" |

- Ariane 501 evidence: telemetry to H0+42 s, radar, optical films, and both recovered inertial units.
- VV15 flight resumption was conditional on a verification plan and validated corrective actions.

### B4. Closed fault trees

| Case | What was published |
|---|---|
| Falcon 9 CRS-7, NASA review (R) | All blocks closed (first stage, propulsion, avionics, electrical, Dragon) except Stage 2. Of 115 telemetry indications, 9 stayed unexplained. One alternative closed by analysis; one by a 15-configuration test (2–27 Oct 2015). Graded "non-credible", "credible", "most probable", "probable". SpaceX named a material defect "most probable"; NASA held four other causes "equally credible". 4 findings, 3 recommendations. Corrected for Jason-3, 17 Jan 2016. |
| Columbia (S) | More than 1,000 items closed; closed elements in Appendix D.3, open ones in D.4. One briefing gave 234 blocks with 17 possibly permanently open. Some elements "may never be closed". |
| Antares Orb-3 (S) | Three credible root causes, not reduced to one: turbopump design robustness; titanium and silica debris; workmanship defect. Orbital ATK rated debris "possible but unlikely". |

The words "exonerated / possible / probable" as a fixed scale were not found in a primary source. NASA's wording is in the CRS-7 row. Fishbone diagrams: no source opened.

## C. Finding the fault in telemetry

Techniques (memory; NASA-HDBK-1002 and related papers not opened): fixed limits; rate and trend checks; measured minus predicted (residuals); voting among redundant sensors; signatures.

| Case | Tell-tale and time | Mark |
|---|---|---|
| CRS-7 | No precursor: "no obviously degrading or trending conditions". Anomaly at 139.1 s, 44.7 km, 1,559 m/s; fine to conflagration in 800–900 ms. | R |
| Challenger | Smoke at 0.678 s (cameras only). Flame at 58.788 s. Right booster chamber pressure diverges at 60.004 s. Tank breach at 64.660 s. Hydrogen ullage pressure deviates at 66.764 s. Strut severed at 72.204 s. Right booster 19 psi low at 73.124 s. Last data at 73.618 s. Found by reconstruction. | R |
| Apollo 13 | Fans on at about 56 h; wire short; fire; pressure rise; rupture. Gauge stopped at 80 °F while heaters passed 1,000 °F. Switches rated 28 V were used at 65 V; tank dropped 2 inches earlier. | R |
| Apollo 13 | Peak about 1,008 psia; 1.8 s data loss. | memory |
| Ariane 501 | Nominal to H0+36 s. Backup unit lost at 36.7 s; active unit 0.05 s later. Break-up at about 39 s. | R |
| Vega VV15 | "Sudden and violent event" at 130.850 s; deviation at 135 s; neutralisation at 213 s; signal lost at 314 s. | R |
| Electron, Sept 2023 | At 151 s the second-stage supply voltage dropped sharply; arc under Paschen's law; three rare conditions together. | S |
| Antares Orb-3 | Rubbing and oxygen fire in the E15 turbopump. | S |
| Starliner 2024 | Computer deselected 5 of 28 thrusters on approach; overheating in the "doghouses"; helium leaks. | S |
| Soyuz MS-22 | Coolant loop leak, 0.8 mm hole; cabin held at or below 30 °C. | S |

## D. Faults nobody has documented

| Evidence | Figure | Mark |
|---|---|---|
| NASA/TM-2017-219497 (Go et al.) | 795 US flights, 52 errors: process 48%, design 35%, unknown 11%, weather 6% | R |
| Same report | Design flaws include "a lack of understanding of the physical phenomena"; no maturity growth seen | R |
| Cross &amp; Vesely 2018 | Early failures exceed predictions; systemic errors persist through "limited entire-system testing" | R (abstract) |
| Guikema &amp; Paté-Cornell 2004 | Mean failure rate about 1/3 on first flight, 1/4 on second | S |
| Benjamin, Dezfuli, Everett 2016 | Unknown risks "frequently involve complex intra-system interactions" | S |
| Tafazoli study | 156 failures on 130 of about 4,000 spacecraft; 41% in the first year | S |
| NASA-STD-7009A | Purpose: "reduce the risks associated with M&amp;S-influenced decisions" by communicating credibility | R (abstract) |
| NASA-STD-7009A | Eight factors, including validation and results uncertainty; the scale "does not purport to measure credibility" | S |
| Ariane 501 | Inertial unit never tested against the Ariane 5 trajectory | R |
| CRS-7 | Part used "without proper modeling or adequate load testing" | R |

**Basis for the sentence.** "A calculation can only produce the failures whose physics it contains" is supported by:
- the Ariane and CRS-7 rows above;
- 1629A's exclusion of software and its single-failure assumption;
- the early-flight evidence.

The reverse also holds: analysis finds what experts and tests missed (Fault Tree Handbook foreword, R). Only 11% of launch errors stayed undetermined. A published design-versus-part-versus-operations split for satellites was not found.

**Classes outside any design-level simulation, and their guards**

| Class | Example | Guard (a step the owner may or may not perform) |
|---|---|---|
| Material flaw | CRS-7 rod end "material defect" (R) | Lot screening; proof load on every part |
| Workmanship, debris | Orb-3 (S) | Inspection; cleanliness control; acceptance hot-fire |
| Wrong procedure on real hardware | Apollo 13, 65 V on 28 V switches (R) | Review of every deviation; re-test afterwards |
| Software reuse or typing error | Ariane 501 (R); Titan IV Centaur constant, 1999 (memory) | Closed-loop test with flight data; independent check of constants |
| Installed wrongly | Vega VV17 cables; Proton 2013 sensors (memory) | Keyed connectors; end-to-end polarity test |

## E. Deciding a design is ready

| Rule | Figure | Mark |
|---|---|---|
| NPD 8610.7D Category 1 (high risk, Class D) | 1 instrumented success, or none (first flight usable) | R |
| Category 2 (medium; Class C, D, some B) | 6 consecutive successes (89%); or 3 with ≥2 consecutive plus design review; or 1 with deeper NASA review | R |
| Category 3 (low; Class A–D) | 14 consecutive (95%); or 6 with ≥3 consecutive; or 3 with ≥2 consecutive plus extensive evaluation | R |
| Basis of the percentages | Binomial at 50% confidence | R |
| Check | 0.5^(1/6) = 0.891; 0.5^(1/14) = 0.952. At 90% confidence: 0.681 and 0.848 | CALC |
| Air Force New Entrant Certification Guide | Three successes with at least two consecutive; guide not opened, multi-option structure unconfirmed | S |
| Commercial crew | Loss of crew no worse than 1 in 270; 1 in 500 each for ascent and entry; Shuttle about 1 in 90 at retirement | S |
| Falcon 9 before crew | Seven flights in frozen configuration | memory |
| Rule of succession, uniform prior | After n successes and no failure, (n+1)/(n+2): n=0 → 0.50; 1 → 0.67; 3 → 0.80; 6 → 0.875; 14 → 0.94 | CALC; S |
| Counter-examples | CRS-7 failed after 13 straight successes of that version; Vega after 14 | R |

## Contradictions and gaps

- 882E numbers severity 1–4 and 1629A uses I–IV. ECSS reverses the numbers (catastrophic = SN 4).
- NASA and SpaceX disagreed on the CRS-7 initiating cause. NASA and Orbital ATK disagreed on Orb-3 debris.
- The Columbia counts differ (234 blocks versus more than 1,000 items); the units are not the same.
- Not opened: STPA Handbook, SP-2011-3421, NPR 8715.3, NASA-STD-7001, GSFC-STD-7000, SMC-S-016, the New Entrant guide, NPR 8705.2, Soyuz MS-10 report, Rocket Lab's own statement, Orb-3 summary.

## Sources

- R — https://extapps.ksc.nasa.gov/reliability/Documents/milstd1629_FMEA.pdf
- R — https://ecss-reader.pages.dev/docs/standards/product-assurance/ECSS-Q-ST-30-02C
- R — https://extapps.ksc.nasa.gov/reliability/Documents/Fault_Tree_Handbook_with_Aerospace_Applications_August_2002.pdf
- R — https://ndia.dtic.mil/wp-content/uploads/2012/system/track914789.pdf
- R — https://arxiv.org/html/2506.01782v1
- R — https://www.law.cornell.edu/cfr/text/14/450.173
- R — https://www.law.cornell.edu/cfr/text/14/401.7
- R — https://nodis3.gsfc.nasa.gov/displayDir.cfm?t=NPR&amp;c=8621&amp;s=1D (chapters 1–5, Appendix A)
- R — https://nodis3.gsfc.nasa.gov/displayDir.cfm?t=NPD&amp;c=8610&amp;s=7D
- R — https://www.nasa.gov/wp-content/uploads/2018/03/public_summary_nasa_irt_spacex_crs-7_final.pdf
- R — https://www.nasa.gov/history/rogersrep/v1ch3.htm
- R — https://nssdc.gsfc.nasa.gov/planetary/lunar/ap13acc.html
- R — https://www-users.cse.umn.edu/~arnold/disasters/ariane5rep.html
- R — https://esa.int/Newsroom/Press_Releases/Vega_flight_VV15_findings_of_the_Independent_Inquiry_Commission_s_investigations
- R — https://ntrs.nasa.gov/api/citations/20170009844/downloads/20170009844.pdf
- R — https://ntrs.nasa.gov/citations/20180006828
- R — https://ntrs.nasa.gov/citations/20160011121
- S — https://www.nasa.gov/sites/default/files/atoms/files/orb3_irt_execsumm_0.pdf
- S — https://govinfo.library.unt.edu/caib/news/report/pdf/vol2/part03.pdf
- S — https://www.space.com/rocket-lab-cause-launch-failure-september-2023
- S — https://interfax.com/newsroom/top-stories/86679/
- S — https://www.iapsam.org/psam12/proceedings/paper/paper_382_1.pdf
- S — https://standards.nasa.gov/sites/default/files/standards/GSFC/B/0/gsfc-std-7000b_signature_cycle_04_28_2021_fixed_links.pdf
- S — https://www.dodig.mil/reports.html/Article/2340408/
- S — https://gao.gov/products/GAO-18-476
- S — https://apolloexplorer.co.uk/books/sp-4204/ch21-5.html
