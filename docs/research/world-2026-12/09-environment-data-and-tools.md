<!-- Research report gathered 24 December 2026, unedited. Not evidence: every figure is read again at its source before it enters register/. -->

# Research report: environment data and free calculation tools for the test ground (24 Dec 2026)

**Marks:** R = read on the page, S = search summary, M = memory or estimate. All run times in Part 2 are M.

**Bottom line**
- A selected starter set of measured data (about 3–5 GB) and all the lightweight tools (about 2 GB, M) fit in the 11 GB free. The full climate and terrain archives do not.
- The best Mars atmosphere source (Mars Climate Database) is free only on personal request, forbids redistribution and business use, and I could not confirm its size because the host site returned errors on every attempt.
- Lumped models (heat, human, life support, power, link, wheel-soil, 3-DoF entry) run in seconds on this computer. CFD, grain-level soil, full particle-transport radiation and large fabric finite-element models do not run acceptably.
- Smallest useful upgrade: an external USB 3 SSD, 256 GB minimum, 500 GB to 1 TB recommended. No compute upgrade is needed for the lumped test ground.

---

## PART 1: ENVIRONMENT DATA

### Mars: atmosphere, weather, dust

| Data | Source | Licence / access | Size | Resolution | Offline use |
|---|---|---|---|---|---|
| Mars Climate Database (MCD) 6.1 (Dec 2022); 6.2 "around mid-2026", release not confirmed | https://www-mars.lmd.jussieu.fr/mars/access.html ; https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-776.html | Free on request by online form (name, institution, use). No transfer to third parties, no business use (S). Cannot be bundled in an open-source project. | **Not found.** Per-scenario folders can be installed alone (M). | High-resolution mode uses 32 px/deg MOLA; surface to about 350 km; dust scenarios plus individual Mars Years 24–37 (R) | netCDF files plus a Fortran routine; basic Python example included; community wrapper https://github.com/aymeric-spiga/mcd-python needs compiling (S) |
| Mars-GRAM (in GRAM Suite 2.2.0) | https://software.nasa.gov/software/MFS-33888-1 | NASA "General Public Release"; request through the catalogue (R). No licence text on the page. | Not found | Engineering model with dispersions | C++, Linux supported (R). Python bindings not confirmed. |
| OpenMARS reanalysis MY28–35 | https://ordo.open.ac.uk/articles/dataset/OpenMARS_continuous_MY28-35_standard_database/24573205 | CC BY 4.0 (R) | **72.8 GB**, 182 files, about 407 MB each (R) | 2-hourly; winds, temperature by height, column dust; grid not stated on the page | netCDF; read with xarray. Must be reduced to a small surface look-up on another machine or drive. |
| OpenMARS MY24–27 | https://ordo.open.ac.uk/articles/dataset/OpenMARS_MY24-27_standard_database/7352270 | CC BY-NC-ND 4.0 (R) | **26.9 GB**, 68 files (R) | same | same |
| Column dust climatology (Montabone) | https://www-mars.lmd.jussieu.fr/mars/dust_climatology | Open access, cite the papers (S) | 177 MB (MY34), 221 MB each (MY35, MY36) (S) | Daily maps, 6°×3° to 6°×5° for MY24–31 (S) | netCDF. **Best small source for dust opacity by place and season.** |
| Curiosity REMS weather station | https://pds.nasa.gov/data/pds4/releases/atmos/msl_rems-20260803/ | Public (PDS) | Not found | Sols 1–4843; pressure, air and ground temperature, humidity, UV (S); wind sensor degraded (M) | Text tables |
| Perseverance MEDA | https://pds.nasa.gov/data/pds4/releases/atmos/mars2020_meda-20260811/ | Public (PDS) | Not found | Bundle v6; about 12 h per sol at 1 Hz; mission release 15 reaches sol 1739 (S) | Text tables, derived level |
| MRO MCS profiles | https://atmos.nmsu.edu/data_and_services/atmospheres_data/MARS/mcs.html | Public (PDS) | Not found | Temperature, dust, ice by height | Not needed if OpenMARS or the dust maps are used |

Recommendation for this computer: dust climatology, plus REMS and MEDA tables, plus a reduced surface table cut from OpenMARS or MCD. Label model output "Calculated" and station records "Real".

### Mars: surface, radiation, soil, terrain

| Item | Values and source | Mark |
|---|---|---|
| Thermal inertia (TES, Putzig & Mellon 2007) | 20 px/deg (about 3 km), day and night maps, 50 MB binary each, 5–5000 tiu. https://se.psi.edu/inertia/2007 ; https://www.mars.asu.edu/data | S |
| THEMIS 100 m mosaic | Listed at ASU; size not found | S |
| Dust on solar panels | Typical loss 0.2 % per sol, observed 0.05–2 % per sol; Pathfinder about 0.25 % per sol. Review: https://hal.sorbonne-universite.fr/hal-03369920v1/document . MER "dust factor" is the fraction of light passing the dust layer. | S |
| Airborne dust grain | Effective radius about 1.5 µm; magnetic; soil perchlorate about 0.5–1 % by weight (Phoenix) | M |
| Radiation, surface (Curiosity RAD) | 0.210 ± 0.040 mGy/day galactic cosmic rays, range 180–225 µGy/day (S). Dose equivalent 0.64 mSv/day (M, not confirmed in search). Hassler et al. 2014; https://ntrs.nasa.gov/citations/20180007641 | S / M |
| Solar particle events at the surface | 20 May 2024: 8,100 µGy, largest since landing. https://www.jpl.nasa.gov/news/nasa-watches-mars-light-up-during-epic-solar-storm . Sept 2017 event recorded; peak value not found. | S |
| Ultraviolet | REMS UV channels are in the REMS archive. Light reaches the surface down to about 200 nm (M). | M |
| Soil mechanics (MER, Sullivan 2011) | Friction angle 30°–37°, cohesion 0–2 kPa in trenches, 0–11 kPa in scuffs. doi:10.1029/2010JE003625 | S (secondary page) |
| Pressure and temperature ranges | About 600–1,000 Pa; about −130 to +20 °C; air density about 0.015–0.02 kg/m³ | M |

| Mars terrain | Size | Pixel | Source | Mark |
|---|---|---|---|---|
| MOLA global | 2 GB | 463 m | https://astrogeology.usgs.gov/search/map/mars_mgs_mola_dem_463m | S |
| HRSC–MOLA blend global | 11 GB | 200 m | https://astrogeology.usgs.gov/search/map/mars_mgs_mola_mex_hrsc_blended_dem_global_200m | S |
| CTX global image mosaic | 3.9 TB (beta01; V01 total not found), 3,960 tiles | 5 m | https://murray-lab.caltech.edu/CTX/ | S |
| Gale merged DEM | 3.6 GB | 1 m | https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_dem_1m | S |
| Jezero HiRISE mosaic | 5.3 GB (zip) | 1 m | https://astrogeology.usgs.gov/search/map/mars-sample-return-terrain-relative-navigation-hirise-dtm-mosaic | S |
| Jezero CTX DEM (whole crater) | 87 MB | 20 m | https://astrogeology.usgs.gov/search/map/mars_2020_science_investigation_ctx_dem_mosaic | S |
| Single HiRISE DTM | Not found | 1 m | https://stac.astrogeology.usgs.gov/docs/data/mars/hirise_dtms/ | — |

Global coverage at 200 m or finer does not fit. Single sites at 1–20 m do.

### Moon

| Data | Size | Resolution | Source | Mark |
|---|---|---|---|---|
| LOLA south pole heights, 80°S to pole | 181 MB / 685 MB / 2.6 GB | 80 / 40 / 20 m | https://pgda.gsfc.nasa.gov/products/90 | R |
| LOLA 83°S to pole | 4.8 GB | 10 m | same | R |
| LOLA 60°S to pole | 210 MB / 785 MB / 2.9 GB | 240 / 120 / 60 m | same | R |
| LOLA 87–90°S mosaic | 3.3 GB heights, 4.9 GB slope | 5 m | https://pgda.gsfc.nasa.gov/products/81 | R |
| 27 landing-site models with error maps | Not listed | 5 m | https://pgda.gsfc.nasa.gov/products/78 | R |
| Permanent shadow map, 80°S | 148 MB; 506,349 regions | 20 m | products/90 | R |
| Average sunlight, Earth visibility, permanent shadow, both poles | Not listed | 240 / 120 / 60 m; hourly average over 18.6 years | https://pgda.gsfc.nasa.gov/products/69 | R |
| LOLA global | 8 GB | 118 m | https://astrogeology.usgs.gov/search/map/moon_lro_lola_dem_118m | S |
| LOLA + Kaguya merge, 60°N–60°S | 22 GB | 59 m | https://astrogeology.usgs.gov/search/map/moon_lro_lola_selene_kaguya_tc_dem_merge_60n60s_59m | S |
| Diviner polar temperature maps | Not found | 240 m, summer and winter, to 80° | https://ode.rsl.wustl.edu/moon/pagehelp/Content/Missions_Instruments/LRO/DIVINER/PCP.htm | S |
| Diviner regolith model (Hayne 2017) | Not found | 128 px/deg, ±70° | https://arxiv.org/abs/1711.00977 | S |

No licence text is stated on the PGDA pages; they ask for citation (Barker 2021, Barker 2023, Mazarico 2011).

| Moon property | Values | Mark |
|---|---|---|
| Surface temperature | About 390–400 K at equatorial noon, about 95–100 K at night, about 25–50 K in shadowed craters (Paige 2010, Williams 2019) | M |
| Regolith thermal | Thermal inertia 55 ± 2 at 273 K, density-change scale about 7 cm (S). Conductivity 7.4×10⁻⁴ W/m/K at the surface, 3.4×10⁻³ at depth (M). | S / M |
| Regolith mechanics (Lunar Sourcebook ch. 9, https://www.lpi.usra.edu/publications/books/lunar_sourcebook/) | Bulk density 1.50 g/cm³ (0–15 cm), 1.66 (0–60 cm); cohesion 0.1–1 kPa near the surface, about 3 kPa at 30–60 cm; friction angle 30°–50°; boot pressure about 7 kPa gives about 1 cm sinkage. Verify each in the book. | M |
| Dust | Median grain 40–130 µm, 10–20 % by weight under 20 µm; sharp, glassy, electrostatically clinging | M |
| Radiation, surface (Chang'e-4 LND) | About 60 µSv/hour dose equivalent. doi:10.1126/sciadv.aaz1334 | S |
| Radiation, orbit (CRaTER) | About 250 µGy/day at the 2009–10 solar minimum; peak about 11.7 cGy/year corrected to the surface. https://prediccs.sr.unh.edu/papers/schwadron2011JE003978-pip.pdf | S |
| Micrometeoroids | NASA MEM 3: General Public Release on request, source code not available, covers Moon and Mars orbit (S). https://software.nasa.gov/software/MFS-32205-2 . Grün 1985 flux is a closed formula that can be coded directly. | S |
| Moonquakes | Apollo network 1969–77: about 13,000 events; 28 shallow quakes up to about magnitude 5 lasting over 10 minutes; deep tidal quakes at 700–1,200 km | M |

### Earth: test facilities for the globe

Co-ordinates are M (approximate to 0.01°); figures are S unless marked.

| Facility | Lat, Lon | Key figures |
|---|---|---|
| JSC Chamber A, Houston | 29.56, −95.09 | 16.8 m diameter × 27.4 m high; 1×10⁻⁶ torr; 90 K shroud. https://www.nasa.gov/johnson/chamber_a |
| JSC Chamber B | 29.56, −95.09 | 7.6 × 7.9 m; human-rated; suited-crew weight relief. https://www.nasa.gov/johnson/chamber_b |
| Space Power Facility, Armstrong Test Facility, Ohio | 41.36, −82.68 | 30.5 m × 37.2 m, 22,653 m³; below 4×10⁻⁶ torr in under 8 h; −160 to +80 °C shroud; acoustic 163 dB; vibration table for 120,000 lb. https://www.nasa.gov/glenn/armstrong-test-facility/space-environments-complex/ |
| ESTEC Large Space Simulator, Noordwijk | 52.22, 4.42 | 10 m × 15 m, 2,300 m³; 6 m sun beam. https://www.esa.int/Enabling_Support/Space_Engineering_Technology/Test_centre/Large_Space_Simulator_LSS |
| KM6, Beijing | 40.07, 116.26 | Main chamber 12 m × 22.4 m (one source says 16 m); crewed-spacecraft testing |
| KM8, Tianjin | 39.08, 117.53 | 17 m × 35 m; largest in China. https://cgwic.com/News/2016/0720h.html |
| Aarhus Mars wind tunnel | 56.17, 10.20 | About 40 m³; 0.02–1000 mbar; to about −170 °C; wind to 30 m/s or more; dust injection. https://phys.au.dk/forskning/forskningsomraader/planetology/aarhus-wind-tunnel-ii |
| DLR Berlin Mars Simulation Facility | 52.43, 13.53 | Small Mars-condition chambers (M) |
| ESA–DLR LUNA hall and EAC pool, Cologne | 50.85, 7.13 | About 700 m² regolith hall; 10 m pool (M) |
| JPL 25-ft Space Simulator and Mars Yard | 34.20, −118.17 | 7.6 m diameter; rover thermal tests at Mars pressure (M) |
| ARGOS, JSC | 29.56, −95.09 | Adjustable offload from full gravity to weightless; walking, running, jumping. https://technology.nasa.gov/patent/MSC-TOPS-60 |
| Neutral Buoyancy Laboratory, Houston | 29.61, −95.13 | 62 × 31 × 12 m, 6.2 million gallons (M, not verified) |
| Hydrolab, Star City | 55.88, 38.11 | 23 m diameter × 12 m deep (M) |
| Novespace A310, Bordeaux | 44.83, −0.70 | 22 s weightless; Moon 0.16 g and Mars 0.38 g arcs about 25 s. https://cnes.fr/en/projects/zero-g |
| Glenn SLOPE lab (wheels in simulant) | 41.41, −81.86 | M |
| KSC Swamp Works regolith bin | 28.52, −80.65 | M |
| White Sands (hypervelocity impact) | 32.50, −106.61 | M |
| NASA Space Radiation Laboratory, Brookhaven | 40.87, −72.88 | Heavy-ion beams (M) |
| Ames Arc Jet (heat shields) | 37.41, −122.06 | M |

| Analogue site | Lat, Lon (M) |
|---|---|
| Haughton-Mars station, Devon Island | 75.43, −89.87 |
| Black Point Lava Flow, Arizona (Desert RATS) | 35.69, −111.47 |
| SP Crater, Arizona (Artemis moonwalk tests) | 35.58, −111.63 |
| MDRS, Utah | 38.41, −110.79 |
| HI-SEAS, Mauna Loa | 19.60, −155.49 |
| Lanzarote lava tubes (ESA PANGAEA) | 29.18, −13.45 |
| Lava Beds, California | 41.71, −121.51 |
| McMurdo Dry Valleys | −77.5, 162 |
| Concordia Station | −75.10, 123.33 |
| Yungay, Atacama | −24.09, −69.91 |
| Rio Tinto, Spain | 37.72, −6.55 |
| Askja, Iceland | 65.05, −16.75 |

---

## PART 2: FREE CALCULATION TOOLS

| Need | Best open option | Licence | Size (M) | Python | Run time, 4 cores (M) | Limits |
|---|---|---|---|---|---|---|
| Heat balance, day-night | Own lumped network on SciPy; **pycanha** (https://pycanha.readthedocs.io); **heat1d** for ground temperature (https://github.com/phayne/heat1d) | SciPy BSD; pycanha not found; heat1d MIT (S) | under 100 MB | Yes | 100 nodes × 10 sols: seconds | No open equal of Thermal Desktop/SINDA with fluid loops. Low-pressure convection must be coded by hand. |
| View factors | pyviewfactor; View3D | MIT; GPL-3 (M) | under 300 MB | Yes / wrapper | 1,000 facets: seconds to minutes | No specular surfaces |
| Human heat | **pythermalcomfort**: two-node Gagge and JOS-3 (https://pypi.org/project/pythermalcomfort/) | MIT (S) | under 50 MB | Yes | Milliseconds to seconds | Validated for clothed people in air at 1 atm. A liquid-cooling garment and suit gas loop must be added. I know of no open Fiala or Wissler code (M). |
| Suited metabolic rates | Apollo surface average 234 kcal/h (272 W); range 780–1,200 Btu/h; PLSS design 1,200 Btu/h (NASA TN D-7883) | Public | — | — | — | S |
| Life-support mass balance | Own stoichiometry plus NASA BVAD Rev 2, Feb 2022 (https://ntrs.nasa.gov/citations/20210024855) | Public (S) | — | Yes | Instant | O₂ 0.82 and CO₂ 1.04 kg per person-day are M; verify. LiOH takes 0.92 kg CO₂ per kg in theory. |
| Structure, pressure shells | CalculiX (present) | GPL-2 | present | Via files | 100k unknowns: minutes | About 300k unknowns is the ceiling in 6.4 GB |
| Fabric and soft goods | CalculiX membranes; Kratos (BSD), FEBio (MIT), FEniCSx (LGPL) | as listed (M) | 0.2–1 GB | Kratos, FEniCSx yes | Minutes to hours | No wrinkling model in CalculiX; inflation from slack converges poorly; woven-fabric data scarce. Use hand formulas (pD/2t, pD/4t) first. |
| Suit joint torque | Empirical only: Matty, 6 suits, 16 joints, 2 pressures (https://ntrs.nasa.gov/citations/20100017776); MIT robot work (https://dspace.mit.edu/handle/1721.1/81367); mobility database (NTRS 20030056700); suited strength TP-3613 (https://ntrs.nasa.gov/citations/19960027884) | Public | — | Curve fits | Instant | Raw tables not found as downloads; curves must be digitised. No predictive open tool. |
| Wheel-soil | Own Bekker-Wong-Reece; **Project Chrono SCM** (https://anaconda.org/conda-forge/pychrono) | BSD-3 (M) | 0.3–0.5 GB | Yes | Formula: ms. SCM: about real time (S) | Soil constants for Moon and Mars are uncertain; low gravity not captured by Earth tests. Grain-level methods need an NVIDIA GPU (S). |
| Solar power with dust | pvlib + Appelbaum-Flood Mars irradiance tables (NASA TM-102299) + dust factor 0.2 %/sol with cleaning events | BSD-3 (M) | under 100 MB | Yes | Seconds per Mars year | Cleaning events are random; spectrum shift under dust |
| Batteries | PyBaMM, or simple circuit model | BSD-3 (M) | about 0.3 GB | Yes | Seconds to minutes | Cold-temperature parameters limited |
| Radioisotope | Own decay curve (Pu-238, 87.7 years) plus thermocouple ageing | — | — | Yes | Instant | Fit to Curiosity record |
| Radiation behind shielding | Offline: look-up tables from published transport results (for example NASA TP-3300, M). Web: OLTARIS v5.01 (https://oltaris.nasa.gov/sign_up); SPENVIS (ESA, M). | Tables public; web by account | under 10 MB | Yes | Instant | OLTARIS eligibility not confirmed (form has a country field). Neither web tool works offline. |
| Radiation, full transport | Geant4 (conda-forge) | Geant4 licence, permissive (M) | 3–5 GB with data (M) | Third-party binding (M) | Hours per case | Too heavy for routine use |
| Link budgets, relay visibility | Own Friis budget with DSN handbook 810-005 values; SPICE (present) for line of sight with a terrain horizon mask; ITU-Rpy for Earth air (MIT, M) | — | under 50 MB | Yes | Seconds | Antenna patterns and multipath simplified |
| Orbits and trajectories | SPICE (present) + **one** of: Orekit via orekit-jpype (https://pypi.org/project/orekit-jpype/), tudatpy (https://anaconda.org/tudat-team/tudatpy), Basilisk (`pip install bsk`) | Apache-2 (S); BSD-3 (S); ISC (M) | 0.2–1 GB | Yes | Seconds to minutes | orekit-jpype needs Java 11+. GMAT (Apache-2, about 1 GB, M) is a desktop program with weak Python use. poliastro was archived Oct 2023; its fork hapsira last released Dec 2023 (S); do not build on either. |
| Entry, descent, landing | Own 3-DoF integrator with Sutton-Graves heating; AMAT (https://pypi.org/project/AMAT/); Dymos | AMAT GPLv3 (S, older releases differ); Dymos Apache-2 (M) | under 200 MB | Yes | Seconds; 1,000-run Monte Carlo: minutes | No 6-DoF parachute dynamics |
| Plume-surface | **No trustworthy light open tool.** Empirical erosion laws (Roberts; Metzger) only | — | — | Yes | Instant | Must be labelled Illustrative |
| Design search | OpenMDAO, Optuna, pymoo | Apache-2, MIT, Apache-2 (M) | under 100 MB each | Yes | 1 s model: 10,000 designs in under an hour | Only as good as the models underneath |
| Uncertainty and validation | SciPy Sobol/Latin hypercube, SALib (MIT, M); **NASA-STD-7009B** (5 Mar 2024) and handbook 7009B (3 Feb 2026) (https://standards.nasa.gov) | — | small | Yes | Scales with model cost | 7009B credibility factors (verification, validation, input pedigree, uncertainty, robustness, use history; list is M) map onto the existing Real/Calculated/Illustrative labels and outcome classes |

---

## PART 3: REFERENCE CASES

| Tool | Reference case | Published figures | Source | Mark |
|---|---|---|---|---|
| Human heat, suit, life support | Apollo surface EVAs | 234 kcal/h average; 780–1,200 Btu/h range; design 1,200 Btu/h for 4 h; oxygen, feedwater and LiOH tables | NASA TN D-7883 (Waligora et al.). Heat-leak figure not found. | S |
| Radioisotope power | Curiosity generator | About 110–114 W at landing; about 1 W lost per 80 sols | https://www.planetary.org/articles/0514-book-excerpt-curiosity-mmrtg | S |
| Solar with dust and cleaning | Opportunity, Spirit | Dust factor record with cleaning events; 2018 storm ended the mission | MER power papers on NTRS; exact series not retrieved | S / M |
| Solar with dust, no cleaning | InSight | About 5,000 Wh/sol at landing to about 500 Wh/sol in 2022 | M; verify | M |
| Entry and landing | Perseverance, 18 Feb 2021 | Peak stagnation pressure 29.07 kPa at Mach 17.24, 21.74 km; density below 40 km within 12 % of prediction, up to 150 % higher aloft; axial force 2 % under prediction; peak deceleration about 100–110 m/s² (read from a figure) | https://ntrs.nasa.gov/citations/20210024320 | R |
| Wheel-soil, Moon | Apollo 15 rover | Sinkage versus slip, measured versus computed energy | NASA TR R-401, https://ntrs.nasa.gov/citations/19730008090 . **Numbers not retrieved.** | S |
| Wheel-soil, Mars | MER trenches; Opportunity at Purgatory (2005); Curiosity at Hidden Valley (2014) | Friction 30°–37°, cohesion 0–2 kPa; high-slip embedding events | Sullivan 2011; events M | S / M |
| Ground and air temperature | InSight | Thermal inertia 183 ± 25, albedo 0.16 | Piqueux 2021; https://elib.dlr.de/210686 | S |
| Weather model | REMS and MEDA against MCD or OpenMARS at the same place and season | Pressure cycle, daily temperature range | PDS links above | S |
| Radiation | Curiosity RAD; Chang'e-4 LND | 0.21 mGy/day; about 60 µSv/h | above | S |
| Lunar thermal | Diviner maps against heat1d; Apollo 15/17 heat-flow probes | Thermal inertia 55, scale 7 cm | Hayne 2017 | S |
| Sunlight at the pole | PGDA average-illumination maps against own SPICE + terrain calculation | Per-pixel fraction | products/69 | R |

---

## PART 4: WHAT WILL NOT RUN ACCEPTABLY

**Will not fit on the disk (11 GB free):**
- OpenMARS in full (99.7 GB).
- CTX imagery (3.9 TB or more).
- Lunar 59 m merge (22 GB).
- HRSC–MOLA 200 m (11 GB).
- LOLA 118 m global (8 GB) together with anything else.
- MCD in full: size unknown; assume it does not fit until checked.

**Will not run acceptably (4 cores, 6.4 GB, no graphics card):**
1. CFD of entry heating, parachutes or engine plumes on the ground. Only coarse 2-D cases run, in hours.
2. Grain-level soil simulation. Chrono's granular methods need an NVIDIA card.
3. Geant4 radiation transport as a routine step: hours per case, 3–5 GB installed.
4. Finite-element models above about 300,000 unknowns, and wrinkling fabric inflation.
5. Running a Mars climate model.
6. Large Monte Carlo campaigns on any model slower than about 1 second per run.
7. More than one or two heavy workers at once, because of memory.
8. Drawing multi-gigabyte terrain without tiling and level of detail.

**Will run well:** every lumped model in Part 2, Chrono SCM for one rover, CalculiX to about 300,000 unknowns, 3-DoF entry Monte Carlo, and design search over fast models.

**Starter set that fits (about 3 GB of data, 5 GB with tools):** MOLA 463 m (2 GB); lunar south pole 80 m heights and 20 m shadow map (0.33 GB); TES thermal inertia (0.1 GB); dust climatology for three years (0.6 GB); Jezero CTX DEM (0.09 GB); tools about 2 GB. REMS and MEDA tables are additional; their sizes were not found. The 5 m polar mosaic (3.3 GB) and Gale 1 m (3.6 GB) leave too little room for solver output if added.

**Smallest upgrade:**
- Data: an external USB 3 SSD, 256 GB minimum, 500 GB to 1 TB recommended. This is the only upgrade the test ground needs.
- Heavy physics (items 1–3): a desktop with 8 or more cores, 32 GB of memory and an NVIDIA card with 8–12 GB, or an hourly rented machine. Not required for the plan as scoped.

---

## Not found, and other notes

- **Not found:** MCD download size and whether 6.2 is released (host returned HTTP 503 each time); sizes of REMS, MEDA, MCS, the THEMIS mosaic, Diviner products, illumination files and single HiRISE DTMs; CTX V01 total; Apollo rover sinkage and energy numbers; Apollo suit heat-leak value; OLTARIS eligibility rules; pycanha licence; install sizes of Chrono, Geant4, GMAT and Orekit data; a measured 2024–26 Curiosity power figure.
- **Owner actions implied:** MCD and Mars-GRAM each need a personal request form; OLTARIS and SPENVIS need accounts.
- **One side effect:** I created no files myself, but the page-reading tool automatically saved one fetched PDF (2.1 MB, the Perseverance reconstruction paper) outside the repository at `(session folder)`. I left it in place.
