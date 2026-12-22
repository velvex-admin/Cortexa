# Physical environment models and measured datasets for Cortexa (state as of 22 December 2026)

**Evidence tags used in every row**

- **[V]** read directly in this run on 22 Dec 2026 (web page, data-host directory listing, or PyPI/conda-forge registry metadata).
- **[A]** checked in this run against the publication's own abstract (OpenAlex/Crossref record for the DOI).
- **[S]** taken from a web-search summary in this run; the underlying page was not read in full.
- **[R]** bibliographic pointer recalled from memory, not re-read. No number in this file rests on [R] alone.

**Access notes for this run.** The LMD Mars Climate Database site (`www-mars.lmd.jussieu.fr`) refused connections (HTTP 503 / connection reset), NREL's spectra page returned 502, and LASP LISIRD pages render by JavaScript and returned no text. Facts about those sources are therefore [S] or listed under Gaps. No benchmark was run on any hardware; all performance statements are arithmetic, not measurement.

---

## 1. Earth, Moon and Mars first — what is freely obtainable and practical

### Takeaway
Everything needed for a first, honest Earth–Moon–Mars environment layer is free and small: gravity coefficients (0.9–88 MB per body, truncatable), IGRF-14/WMM2025 (tens of kB), NRLMSIS via `pymsis`, and published measurement constants; all core Python evaluators have Linux x86_64 and aarch64 builds. The heavy or conditional items are the Mars Climate Database (request form, no redistribution, size unconfirmed), NASA GRAM Suite (request through NASA's catalogue), AE9/AP9-IRENE (Windows binaries; other platforms by source request) and the web-only SPENVIS and OLTARIS services.

### Cited Findings

#### 1a. Gravity

| Body / model | What it is | Degree, format, size | Accuracy / limits stated by source | Source |
|---|---|---|---|---|
| Earth — EGM2008 | Physical model fitted to satellite (GRACE), altimetry and terrestrial gravity | Complete to degree/order 2159, extra coefficients to 2190; ICGEM `.gfc` ASCII | Vertical deflections within ±1.1 to ±1.3 arc-seconds of independent astrogeodetic values over USA and Australia [A] | [Pavlis et al. 2012](https://doi.org/10.1029/2011JB008916); [ICGEM list](https://icgem.gfz.de/tom_longtime) [V] |
| Earth — newer static models on ICGEM | Same class | EIGEN-6C4 (2014, deg 2190); XGM2019e_2159 (2019, deg 2190); SGG-UGM-2 (2020, deg 2190); GOCO06s (2019, deg 300, satellite-only); GOCO2025s (2025, deg 300, satellite-only); WHU-CASM-UGM2025_2159 (2026, deg 2190; parent model to degree 11000); Tongji-GMMG2025S (2026, satellite-only) | Not extracted | [ICGEM static models](https://icgem.gfz.de/tom_longtime) [V] |
| Moon — GRAIL GRGM family (GSFC) | Physical model from GRAIL inter-satellite tracking | `gggrx_1200a_sha.tab` 88,059,844 bytes; 1200B (file dated 2020) and 1200L same size class; `gggrx_0900c_sha.tab` 49.6 MB; `gggrx_0660pm_sha.tab` 26.7 MB (PDS SHADR ASCII) | GRGM900C: fits extended-mission Ka-band range-rate at 0.13 µm/s RMS; residual signal remains beyond degree 900 [A] | [PDS GRAIL SHADR](https://pds-geosciences.wustl.edu/grail/grail-l-lgrs-5-rdr-v1/grail_1001/shadr/) [V]; [Lemoine et al. 2014](https://doi.org/10.1002/2014GL060027) |
| Moon — JPL GL family | Same data, independent solution | `jggrx_0420a` 10.8 MB; `0660b` 26.7 MB; `0900c/d` 49.6 MB; `1500e` 137.5 MB; `1800f` 198.0 MB (files dated 26 Mar 2025) | Not extracted | [PDS GRAIL SHADR](https://pds-geosciences.wustl.edu/grail/grail-l-lgrs-5-rdr-v1/grail_1001/shadr/) [V] |
| Mars — GMM-3 (GSFC) and JGMRO (JPL) | Physical model from MGS, Odyssey, MRO radio tracking | `gmm3_120_sha.tab` 900,604 bytes (degree 120); `jgmro_120d`, `120f` same size; **new `jgmro_120g_sha.tab` dated 23 Sep 2026** | Not extracted; content of 120G not characterised | [PDS MRO SHADR](https://pds-geosciences.wustl.edu/mro/mro-m-rss-5-sdp-v1/mrors_1xxx/data/shadr/) [V]; [Genova et al. 2016](https://doi.org/10.1016/j.icarus.2016.02.050) |
| GSFC distribution point | PGDA lists "Lunar Gravity Field: GRGM1200A is the latest GRAIL gravity field from NASA GSFC", "Mars Gravity Field: GMM-3", "Patched Local Lunar Gravity Solutions" | — | PGDA's "latest" wording predates the 1200B files on PDS | [PGDA](https://pgda.gsfc.nasa.gov/) [V] |

- `pyshtools` exposes these as ready-made datasets: Earth (EGM2008, EIGEN_6C4, XGM2019E, GOCO06S, GGM05C), Moon (GRGM900C, GRGM1200B, GL0900D, GL1500E, GL1800F), Mars (GMM3, MRO120F), plus shape models; files are downloaded on first use with `pooch` into a local cache and can be truncated with `lmax` — [SHTOOLS datasets](https://shtools.github.io/SHTOOLS/python-datasets.html) [V]
- ICGEM also lists Moon, Mars and Venus models (e.g. GL0660B, GRGM660PRIM, JGL165P1, GMM-2B, `shgj180ua01`) in `.gfc` form — [ICGEM celestial bodies](https://icgem.gfz.de/tom_celestial) [V]

#### 1b. Magnetic field

| Model | What it is | Validity, degree, size | Licence / access | Source |
|---|---|---|---|---|
| IGRF-14 | Empirical spherical-harmonic model of Earth's core field (IAGA) | Coefficients finalised November 2024; `IGRF14.shc` 42 kB. IGRF generations give a definitive field for the previous epoch, a field for the new epoch and a predictive linear secular variation for the following five years (pattern stated for IGRF-13 [A]) | Zenodo record CC-BY-4.0; NCEI Geomag 7.0 code public domain; NCEI asks users to read a "Model Health Warning" | [NCEI IGRF](https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field) [V]; [Zenodo IGRF-14](https://doi.org/10.5281/zenodo.14218973) [V]; [Alken et al. 2021](https://doi.org/10.1186/s40623-020-01288-x) |
| WMM2025 | Empirical core-field model (NGA/DGC; NCEI and BGS) | Released 17 Dec 2024; **expires 31 Dec 2029**; coefficients to degree 12 | Distributed by NCEI; downloads pass a voluntary survey page; NCEI warns its cloud migration has made many portals temporarily unavailable | [NCEI WMM](https://www.ncei.noaa.gov/products/world-magnetic-model) [V]; degree 12 per [NCEI WMMHR](https://www.ncei.noaa.gov/products/world-magnetic-model-high-resolution) [V] |
| WMMHR2025 | WMM plus crust | Core field and secular variation degrees 1–15; crustal field degrees 16–133 from MF7 (CHAMP) | As WMM | [NCEI WMMHR](https://www.ncei.noaa.gov/products/world-magnetic-model-high-resolution) [V] |
| Earth lithosphere | Empirical | SWARM_MLI_2D_0501 (degree 133), NGDC_720_V3 (degree 740), WDMAM2_800 (degree 800) | Via pyshtools datasets | [SHTOOLS datasets](https://shtools.github.io/SHTOOLS/python-datasets.html) [V] |
| Mars crustal — Langlais 2019 | Inference from MGS and MAVEN magnetometer and electron-reflectometer data | Degree 134, about 160 km resolution at the surface; remanent field "may reach several thousand nT locally"; no active global field | pyshtools `Mars.Langlais2019` | [Langlais et al. 2019](https://doi.org/10.1029/2018JE005854) [A] |
| Mars crustal — others | Same class | Morschhauser 2014 (degree 110) [A]; `PINN2025` (degree 139) listed in pyshtools [V] | pyshtools | [Morschhauser et al. 2014](https://doi.org/10.1002/2013JE004555); [SHTOOLS datasets](https://shtools.github.io/SHTOOLS/python-datasets.html) |
| Moon crustal | Inference from Kaguya and Lunar Prospector data at 10–45 km altitude | Tsunakawa 2015 (`T2015_449`): mapped at 0.2° points, highest intensity 718 nT near the Crisium antipode [A]; Ravat 2020 (degree 450) [V] | pyshtools | [Tsunakawa et al. 2015](https://doi.org/10.1002/2014JE004785); [Ravat et al. 2020](https://doi.org/10.1029/2019JE006187) |

- `pyshtools` still ships `IGRF_13` (valid 1900–2020), not IGRF-14 — [SHTOOLS datasets](https://shtools.github.io/SHTOOLS/python-datasets.html) [V]
- The `ppigrf` README cites IGRF-14 under DOI 10.5281/zenodo.14012302, while the Zenodo record found by search is 10.5281/zenodo.14218973 (25 Nov 2024) — [ppigrf on PyPI](https://pypi.org/pypi/ppigrf/json) [V]; [Zenodo](https://doi.org/10.5281/zenodo.14218973) [V]

#### 1c. Atmospheres

| Model | What it is | Range, version, size | Licence and access | Source |
|---|---|---|---|---|
| US Standard Atmosphere 1976 | Static reference profile (approximation of mid-latitude mean) | Implemented by `ussa1976` 0.3.4, `ambiance` 1.3.1, `fluids` 1.3.1 (each under 2.2 MB) | MIT / Apache-2.0 / MIT | [ussa1976](https://pypi.org/pypi/ussa1976/json), [ambiance](https://pypi.org/pypi/ambiance/json), [fluids](https://pypi.org/pypi/fluids/json) [V] |
| NRLMSIS 2.0 / 2.1 | Empirical model: temperature, eight species densities and mass density, "from the ground to the exobase" | NRL tarball `nrlmsis2.1.tar.gz` 177 kB | NRL "Open Source Academic Research License": research, academic and non-profit use; no sale of the software or of data products without NRL consent [S] | [Emmert et al. 2021](https://doi.org/10.1029/2020EA001321) [A]; [NRL download directory](https://map.nrl.navy.mil/map/pub/nrl/NRLMSIS/NRLMSIS2.1/) [V]; [licence text mirror](https://www.nco.ncep.noaa.gov/pmb/codes/nwprod/aqm.v7.0.11/sorc/chgres_cube.fd/msis2.1.fd/nrlmsis2.1_license.txt) |
| `pymsis` | Wrapper for MSISE-00, MSIS 2.0, MSIS 2.1 | 0.13.0 (8 Sep 2026); "will automatically download and access the F10.7 and ap data for you if you have an internet connection" | MIT wrapper; model under the NRL licence | [pymsis PyPI](https://pypi.org/pypi/pymsis/json) [V]; [pymsis docs](https://swxtrec.github.io/pymsis/) [V] |
| Mars Climate Database (LMD) | Gridded statistics from Mars Planetary Climate Model (GCM) runs, validated against observations; **not measurement** | v6.1 released Dec 2022; v6.2 "should be released around mid-2026". Extends to about 350 km; scenarios: climatology, cold, warm, dust storm; three EUV levels; add-on single-year scenarios MY24–MY37 | "Freely available upon request via an online form"; quick-look web interface. Terms forbid passing it to third parties and commercial use [S]. Package = netCDF data plus Fortran access software with C, Matlab, IDL and Python examples [S] | [EPSC2026-776](https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-776.html) [V]; [LMD access page](https://www-mars.lmd.jussieu.fr/mars/access.html) [S] |
| NASA GRAM Suite (MFS-33888-1) | Engineering model: mean values and statistical variations of density, temperature, pressure, winds, composition along a path; C++ library | Release type "General Public Release". v2.0.0 with Python API (Oct or Nov 2023 — sources conflict) [S]. Later user guides: Mars-GRAM 2024, Uranus-GRAM 2024, Titan-GRAM 2026 (Aug 2026), Neptune-GRAM 2026 (Sep 2026). As of mid-2026 the release covered every body with a relevant atmosphere except Saturn | Requested through the NASA Software Catalog | [NASA catalog](https://software.nasa.gov/software/MFS-33888-1) [V]; [NTRS 20260005602](https://ntrs.nasa.gov/citations/20260005602) [V]; [NTRS 20260007686](https://ntrs.nasa.gov/citations/20260007686), [20260008847](https://ntrs.nasa.gov/citations/20260008847), [20240012934](https://ntrs.nasa.gov/citations/20240012934) [V] |
| Mars dust climatology (Montabone et al.) | Gridded data product reconstructed from TES, THEMIS and MCS retrievals | Daily maps of 9.3 µm absorption column dust optical depth; files through MY36; kriged maps at 3° × 3°; netCDF, 74 MB (MY24–26) to 348 MB (complete archive) | No formal registration [S] | [LMD dust climatology](https://www-mars.lmd.jussieu.fr/mars/dust_climatology) [S]; [Montabone et al. 2015](https://doi.org/10.1016/j.icarus.2014.12.034) |

#### 1d. Illumination and thermal environment

| Quantity | Dataset / model | Key values | Source |
|---|---|---|---|
| Total solar irradiance | Direct measurement (SORCE/TIM) | 1360.8 ± 0.5 W m⁻² at the 2008 solar minimum; replaces the older 1365.4 ± 1.3 W m⁻² | [Kopp & Lean 2011](https://doi.org/10.1029/2010GL045777) [A] |
| Solar reference spectrum | TSIS-1 Hybrid Solar Reference Spectrum (measurement-anchored composite) | 202–2730 nm at 0.01 to ~0.001 nm; uncertainty 0.3% (460–2365 nm), 1.3% elsewhere; represents solar minimum between cycles 24 and 25; a version 2 (2023) extends it | [HSRS paper record](https://experts.colorado.edu/display/pubid_336113) [S]; [LASP TSIS data](https://lasp.colorado.edu/tsis/data/) [V, page exists] |
| Lunar surface temperature, global | LRO Diviner gridded product | 0.5° (2 ppd) global dataset at 0.25 h local-time resolution from 5.5 years of data; equatorial daytime maxima ~387–397 K, ~95 K before sunrise; rocky areas can be more than 50 K warmer at night | [Williams et al. 2017](https://doi.org/10.1016/j.icarus.2016.08.012) [A]; [Diviner team maps](https://www.diviner.ucla.edu/data) [V] |
| Lunar temperature, archive | PDS products: GDR L2/L3 (Jul 2009–Oct 2016), GCP (to Apr 2015), PCP polar cumulative (to Mar 2020), PRP polar resource, RCP regional, GHRM mosaics (to Aug 2022) | Sizes not extracted | [PDS Diviner](https://pds-geosciences.wustl.edu/missions/lro/diviner.htm) [V] |
| Lunar regolith thermophysics | Inference from Diviner | Thermal inertia 55 ± 2 J m⁻² K⁻¹ s⁻¹ᐟ² at 273 K; density 1,100 kg m⁻³ (surface) to 1,800 (1 m); conductivity 7.4 × 10⁻⁴ to 3.4 × 10⁻³ W m⁻¹ K⁻¹; scale height ~7 cm | [Hayne et al. 2017](https://doi.org/10.1002/2017JE005387) [A] |
| Lunar polar illumination and shadow | LOLA-based products: "Lunar Polar Illumination"; 5 m/px DEM mosaic for 87–90°S; enhanced 5 m/px models of Artemis III candidate regions; LROC "Permanently Shadowed Regions Atlas" | Calculated from topography, not observed directly | [PGDA](https://pgda.gsfc.nasa.gov/) [V]; [LROC PSR atlas](https://www.lroc.asu.edu/atlases/psr) [V]; [Mazarico et al. 2011](https://doi.org/10.1016/j.icarus.2010.10.030) |
| Mars near-surface thermal | Direct measurement (InSight HP³) | Soil thermal conductivity 0.039 ± 0.002 W m⁻¹ K⁻¹ over 0.03–0.37 m depth | [Grott et al. 2021](https://doi.org/10.1029/2021JE006861) [A] |
| Thermal models | KRC (surface/subsurface temperatures; downloadable, Mac and Linux build instructions); `heat1d` 0.3.2 (MIT, pure Python, last release 2020) | — | [KRC wiki](https://krc.mars.asu.edu/) [V]; [heat1d](https://pypi.org/pypi/heat1d/json) [V] |

#### 1e. Radiation

| Item | What it is | Facts | Access | Source |
|---|---|---|---|---|
| MSL RAD, cruise | Direct measurement | Shortest round trip with comparable shielding: 0.66 ± 0.12 Sv dose equivalent | Published | [Zeitlin et al. 2013](https://doi.org/10.1126/science.1235989) [A] |
| MSL RAD, Mars surface | Direct measurement | About 300 days at solar maximum; reports absorbed dose and dose equivalent (per-day values not in abstract — see Gaps) | Published | [Hassler et al. 2014](https://doi.org/10.1126/science.1244797) [A] |
| Chang'e-4 LND, lunar surface | Direct measurement | Total absorbed dose rate in silicon 13.2 ± 1 µGy/h; neutral component 3.1 ± 0.5 µGy/h [A]. Dose equivalent about 60 µSv/h, quoted as 1,369 µSv/day [S] | Published | [Zhang et al. 2020](https://doi.org/10.1126/sciadv.aaz1334); [Sci.News](https://www.sci.news/space/radiation-dose-rates-lunar-surface-08893.html) |
| AE8/AP8 trapped belts | Legacy empirical flux maps | `aep8` 1.1.2 (BSD-3-Clause, wraps IRBEM's AE8/AP8, solar min/max) and `radbelt` 0.1.8 (NOSA); both ship x86_64 and aarch64 wheels | Fully offline | [aep8](https://pypi.org/pypi/aep8/json) [V]; [radbelt](https://pypi.org/pypi/radbelt/json) [V] |
| AE9/AP9-IRENE V1.58.001 | Empirical, statistical trapped-particle and plasma model (4 Mar 2024) | "Distribution A: Approved for public release; distribution unlimited"; package = 32/64-bit PC executables, GUI and command line; needs a public account. **Non-Windows: source must be requested from AFRL and may not be redistributed**; source copyright 2024 AER Inc. | Account or email request | [AFRL downloads](https://www.vdl.afrl.af.mil/programs/ae9ap9/downloads.php) [V]; [news](https://www.vdl.afrl.af.mil/programs/ae9ap9/news.php) [V] |
| ESA SPENVIS 4.6.14 | Web front end to many models | Free of charge; registration required; runs on ESA's server | Online only | [SPENVIS](https://www.spenvis.oma.be/) [V] |
| NASA OLTARIS | Web tool on HZETRN transport | No charge; "must register and get approval from the site administrators"; offers BON 2010/2014/2020, Matthiä 2013, SINP 2016 GCR, AP8/AP9, lunar and Mars surface environments | Online only, approval-gated | [OLTARIS](https://oltaris.nasa.gov/) [V] |
| Badhwar–O'Neill 2020 | Empirical GCR model driven by ACE/CRIS flux or sunspot number | Average relative error under 1%; within ±15% for 26,269 of 27,646 measurements (95%) | Paper and NASA TP public; code route not found | [Slaba & Whitman 2020](https://doi.org/10.1029/2020SW002456) [A]; [NTRS 20190033460](https://ntrs.nasa.gov/citations/20190033460) [V] |
| NASA design environments | SLS-SPEC-159 DSNE Revision I (public, Nov 2021); Lunar Thermal Analysis Guidebook incl. regolith thermo-optical properties (Sep 2022) — the guidebook states DSNE takes precedence | Public PDFs | NTRS | [NTRS 20210024522](https://ntrs.nasa.gov/citations/20210024522) [V]; [NTRS 20220013412](https://ntrs.nasa.gov/citations/20220013412) [V] |

#### 1f. Surface properties

| Body | Property | Value and status | Source |
|---|---|---|---|
| Moon | Reference text | *Lunar Sourcebook* ch. 9 "Physical Properties of the Lunar Surface", ©1991 Cambridge University Press, hosted by LPI | [LPI](https://www.lpi.usra.edu/publications/books/lunar_sourcebook/) [V] |
| Moon | Bulk density, friction, cohesion (secondary citations of the Sourcebook) | Density about 1.30 g/cm³ at the surface rising toward 1.92 g/cm³ below ~100 cm; internal friction 30–50° (Apollo-era), approaching 55° within the first metre in a newer non-linear model; cohesion above ~3 kPa below 50 cm; a 2026 paper uses 0.52 kPa and 42° for 0–15 cm | [NTRS 20220014634](https://ntrs.nasa.gov/api/citations/20220014634/downloads/Final%20IEEE%20paper%20formatted%20footnote%20added.pdf) [S]; [Connolly & Carrier LPSC 2023](https://ntrs.nasa.gov/api/citations/20220018853/downloads/LPSC%202023%20Abstract_Connolly_Carrier_v2.pdf) [S]; [arXiv 2602.03829](https://arxiv.org/abs/2602.03829) [S] |
| Moon | Thermal | See Hayne et al. 2017 in 1d | [Hayne et al. 2017](https://doi.org/10.1002/2017JE005387) [A] |
| Mars (InSight site) | Duricrust cohesion | 2–15 kPa depending on assumed friction angle; 5.8 kPa from a scoop test. An EPSC 2022 abstract gives 4–25 kPa — **sources conflict** | [Spohn et al. 2022](https://doi.org/10.1007/s11214-022-00941-z) [A]; [EPSC2022-408](https://meetingorganizer.copernicus.org/EPSC2022/EPSC2022-408.html) [S] |
| Mars (InSight site) | Soil density | 1211 (+149/−113) kg m⁻³, derived from thermal measurements | [Spohn et al. 2022, full text](https://link.springer.com/content/pdf/10.1007/s11214-022-00941-z.pdf) [S] |
| Mars (InSight site) | Grain size / cementation | Low conductivity implies 85–95% of particles smaller than 104–173 µm and minimal cementation | [Grott et al. 2021](https://doi.org/10.1029/2021JE006861) [A] |

#### 1g. Evaluation software (registry metadata, 22 Dec 2026) [V]

| Package (version, upload date) | Licence | Linux x86_64 / aarch64 | Purpose | Integration difficulty (my assessment) |
|---|---|---|---|---|
| [pyshtools](https://pypi.org/pypi/pyshtools/json) 4.14.1 (2026-02-23) | BSD-3-Clause on PyPI; [conda-forge](https://api.anaconda.org/package/conda-forge/pyshtools) metadata says GPL-2.0-or-later | Wheels for both; conda-forge both; wheel up to 40 MB | Spherical-harmonic gravity, magnetic, topography | Low–medium |
| [ppigrf](https://pypi.org/pypi/ppigrf/json) 2.2.0 (2026-12-01) | MIT | Pure Python | IGRF | Low |
| [pygeomag](https://pypi.org/pypi/pygeomag/json) 1.1.0 (2024-12-21) | MIT | Pure Python | WMM | Low |
| [pymsis](https://pypi.org/pypi/pymsis/json) 0.13.0 (2026-09-08) | MIT + NRL model licence | Wheels for both; not on conda-forge | NRLMSIS | Low |
| [aep8](https://pypi.org/pypi/aep8/json) 1.1.2 (2026-11-17) | BSD-3-Clause | Wheels for both; Python ≥3.12 | AE8/AP8 | Low |
| [spiceypy](https://pypi.org/pypi/spiceypy/json) 8.4.0 (2026-11-11) | MIT | Wheels for both | Geometry for illumination | Low–medium |
| [boule](https://pypi.org/pypi/boule/json) 0.7.0, [harmonica](https://pypi.org/pypi/harmonica/json) 0.7.0 | BSD-3-Clause | Pure Python | Reference ellipsoids, normal gravity | Low |
| [planetMagFields](https://pypi.org/pypi/planetMagFields/json) 1.9.1 (2026-11-26) | GPL-3.0-or-later | Pure Python | Planetary field models with 2-D and 3-D plotting | Low (GPL obligations) |
| [JupiterMag](https://pypi.org/pypi/JupiterMag/json) 1.5.1 (2026-04-23) | GPL-3.0-or-later | x86_64 wheel only; **no aarch64 wheel** | JRM33, VIP4 and others; C++ core | Medium; high on ARM |
| [con2020](https://pypi.org/pypi/con2020/json) 1.2.9, [geopack](https://pypi.org/pypi/geopack/json) 1.0.13 | MIT | Pure Python | Jupiter current sheet; Tsyganenko external field | Low–medium |
| [obspy](https://pypi.org/pypi/obspy/json) 1.5.2 | LGPL-3.0 | PyPI x86_64 only; [conda-forge](https://api.anaconda.org/package/conda-forge/obspy) has linux-aarch64 | Seismic reference models | Medium |
| [PlanetProfile](https://pypi.org/pypi/PlanetProfile/json) 3.1.2, [burnman](https://pypi.org/pypi/burnman/json) 3.2.0 | GPL | Pure Python | 1-D interior models (icy moons; mineral physics) | High |
| [vtk](https://pypi.org/pypi/vtk/json) 9.7.3 / [pyvista](https://pypi.org/pypi/pyvista/json) 0.49.3 | BSD / MIT | vtk wheels for both (136 MB) | 3-D field-line rendering | Medium |

- Stale packages to avoid: `igrf` 13.0.2 (2021), `wmm2020` 1.1.1 (2021), `geomag` 0.9.2015 (2014), `nrlmsise00` 0.1.2 (GPLv2, x86_64 wheels only), `marstime` 0.5.6 (2019) — [PyPI](https://pypi.org/pypi/igrf/json) [V]
- The PyPI package `pymcd` computes Mel-Cepstral Distortion for speech; it is unrelated to the Mars Climate Database — [pymcd](https://pypi.org/pypi/pymcd/json) [V]

### Inferences
- **File-size arithmetic.** PDS SHADR tables use 122 bytes per coefficient record (88,059,844 bytes ≈ 721,802 records for degree 1200). A degree-N model has (N+1)(N+2)/2 coefficient pairs: 7,381 at degree 120; 65,341 at 360; 721,801 at 1200; 2,401,336 at 2190. Stored as float64 pairs that is 0.1 MB, 1 MB, 11.5 MB and 38 MB. Converting once to a binary cache removes the size problem for every body.
- **Practical degree.** Cost per evaluation point scales with the number of coefficients. For orbit propagation, degree 8–20 is ample and degree 50–70 is the sensible ceiling, because terms decay as (R/r)ⁿ: at 400 km above Earth the degree-100 term is attenuated to about 0.2% of its surface amplitude. For surface maps, pre-compute rasters once (Earth degree 360 ≈ 56 km half-wavelength; Moon degree 420–660; Mars degree 120 ≈ 89 km) rather than evaluating live. A full degree-2190 grid is about 38 million samples (~300 MB as float64) and should not be generated on the Chromebook.
- **Offline discipline.** pyshtools datasets and pymsis space-weather indices download on first use. For a local-first tool, fetch once, store the file hash and retrieval date, and never fetch silently.
- **Space weather is the time-dependence problem.** MSIS output for a past date needs observed F10.7/Ap; for a future date it is a scenario, not a prediction, and must be labelled so.
- **MCD and Cortexa's licence posture.** The no-redistribution and no-commercial terms are compatible with private personal use but mean MCD data can never be bundled into anything shared. The owner must file the request personally.
- **Honest offline radiation.** What can be shown offline without overclaiming: (i) AE8/AP8 trapped-particle flux as a static, legacy solar-min/max climatology; (ii) published measured dose rates with their date, solar-cycle phase and shielding context; (iii) nothing more. Dose behind user-defined shielding, solar-particle-event statistics and AE9/AP9 percentiles require tools Cortexa should link to (SPENVIS, OLTARIS) rather than imitate.
- **Mars and Moon have no global dipole.** Their magnetic layer should be a crustal-anomaly map at a stated altitude, never dipole field lines.

### Gaps
- **MCD:** full-version size, whether v6.2 is actually released, and the exact licence wording could not be read (site unreachable). Recalled but unverified: native grid of several degrees with a high-resolution mode using MOLA topography.
- **GRAM Suite:** exact current suite version and the wording of NASA's usage agreement. Recalled, unverified: NASA defines "General Public Release" as broad release without nationality restrictions; a non-US owner should confirm at request time.
- **MSL RAD surface rates:** recalled values (about 0.64 mSv/day on the surface, about 1.8 mSv/day in cruise) were not confirmed against the paper; do not display until checked.
- **LRO CRaTER:** no dose values retrieved.
- **Lunar Sourcebook recommended values** (recalled: 1.50 ± 0.05 g/cm³ for 0–15 cm, 1.66 ± 0.05 for 0–60 cm) not confirmed against chapter 9. Mars soil mechanics from Viking, Pathfinder, MER and Phoenix not retrieved.
- **Mars thermal inertia maps** (TES, THEMIS): resolution, size and host not verified; **Diviner product sizes** and polar map resolution not verified.
- **GM and J2 tables** for all bodies: not fetched here (NAIF `gm_de440.tpc` and gravity-model C20 terms are the expected sources; see the astrodynamics notes).
- **WMM/IGRF numerical accuracy figures**, USSA76 validity ceilings per package, and individual ICGEM model licences were not extracted.
- **GeographicLib:** the Python package (2.1, MIT) was confirmed to exist; my recollection that gravity and magnetic evaluation live only in the C++ library was not verified.
- Whether a DSNE revision later than I is public was not established. BON2020 source-code availability not found.

---

## 2. Other bodies (compact)

### Takeaway
Gravity coefficients exist for every major body and are tiny; atmospheres beyond Mars rest on one or two probes plus engineering models (GRAM); magnetic models are solid for Jupiter and Saturn, single-flyby for Uranus and Neptune; radiation models for Jupiter exist but their distribution terms were not established.

### Cited Findings

| Body | Gravity | Atmosphere | Magnetic field | Notes |
|---|---|---|---|---|
| Venus | MGNP180U / `shgj180u.a01`, degree 180, 2.0 MB — [PDS Magellan](https://pds-geosciences.wustl.edu/mgn/mgn-v-rss-5-gravity-l2-v1/mg_5201/gravity/) [V] | Venus-GRAM in GRAM Suite — [NTRS 20210021299](https://ntrs.nasa.gov/citations/20210021299) [V] | No model located | Shape: VenusTopo719 [V] |
| Mercury | GGMES100V08 0.63 MB; JGMESS160A (degree 160); HgM008 — [PDS MESSENGER](https://pds-geosciences.wustl.edu/messenger/mess-h-rss_mla-5-sdp-v1/messrs_1001/data/shadr/) [V]; [PGDA](https://pgda.gsfc.nasa.gov/) [V] | None modelled here | Offset dipole, southward moment 190 nT·R_M³, magnetic equator offset north by 486 ± 74 km, RMS residual under 14 nT — [Anderson et al. 2012](https://doi.org/10.1029/2012JE004159) [A] | — |
| Titan | `Durante2019_gravity` — [SHTOOLS](https://shtools.github.io/SHTOOLS/python-datasets.html) [V] | Titan-GRAM 2026 User Guide — [NTRS 20260007686](https://ntrs.nasa.gov/citations/20260007686) [V]; Huygens HASI in situ profile — [Fulchignoni et al. 2005](https://doi.org/10.1038/nature04314) [R] | None | Interior now contested (section 3) |
| Jupiter | `Kaspi2023_gravity` [V]; Juno mid-mission update — [Durante et al. 2020](https://doi.org/10.1029/2019GL086572) [A] | Galileo probe (direct measurement, one site at the edge of a 5-µm hot spot): 1029 km above to 133 km below the 1-bar level; 429 K at 22 bar; ~160 K isothermal layer at 90–290 km — [Seiff et al. 1998](https://doi.org/10.1029/98JE01766) [A]. Jupiter-GRAM in suite [V] | JRM33 from 32 of Juno's first 33 orbits: coefficients "reasonably well determined through degree and order 13", useful information to degree 18, dynamo radius 0.81 R_J — [Connerney et al. 2022](https://doi.org/10.1029/2021JE007055) [A] | Radiation: GIRE3 is used as the comparison model in Juno work — [Juno JEDI/UVS paper](https://doi.org/10.1016/j.nima.2021.165244) [A] |
| Saturn | `Jacobson2022_gravity` [V]; differential rotation to at least 9000 km depth — [Iess et al. 2019](https://doi.org/10.1126/science.aat2965) [A] | First Saturn-GRAM presented 2026, built from Pioneer, Voyager and Cassini occultations; not in the release as of June 2026 — [NTRS 20260005602](https://ntrs.nasa.gov/citations/20260005602) [V] | Extremely axisymmetric; magnetic equator displaced north; small-scale high-degree axisymmetric structure — [Dougherty et al. 2018](https://doi.org/10.1126/science.aat5434) [A] | — |
| Uranus | `Jacobson2014_gravity` [V] | Uranus-GRAM 2024 — [NTRS 20240011228](https://ntrs.nasa.gov/citations/20240011228) [V] | Not retrieved | — |
| Neptune | `Jacobson2009_gravity` [V] | Neptune-GRAM 2026 User Guide (Sep 2026) — [NTRS 20260008847](https://ntrs.nasa.gov/citations/20260008847) [V] | Not retrieved | — |
| Ganymede | `Ganymede2022` [V] | — | Permanent plus induced moments — [Kivelson et al. 2002](https://doi.org/10.1006/icar.2002.6834) [R, title only] | — |
| Io, Europa, Callisto, Enceladus | Anderson 1996–2001 sets; `Iess2014_gravity`, `Park2024_gravity` [V] | — | — | Body-to-dataset mapping inferred from list order |

### Inferences
- Giant-planet "surfaces" are a convention (the 1-bar level). Profiles should be plotted against pressure, with the Galileo probe labelled as one atypical site.
- GRAM outputs for Uranus, Neptune and Saturn are families of profiles spanning uncertainty; show the envelope, not one line.
- JupiterMag lacking an aarch64 wheel matters if the Chromebook is ARM; `planetMagFields` (pure Python) is the safer first choice, subject to GPL-3.0.

### Gaps
- Recalled but unverified: VIRA (Kliore et al. 1985) as the Venus reference atmosphere; Uranus (Q3, AH5) and Neptune (O8) Voyager 2 field models; Saturn "Cassini 11" naming; Ganymede dipole strength; Jupiter cloud-layer pressures; which bodies `planetMagFields` covers.
- GIRE3 and other Jovian radiation models: no download location or licence found.
- PDS Atmospheres node locations for the Galileo probe and HASI data were not confirmed (a guessed URL returned 404).

---

## 3. Interiors

### Takeaway
Only Earth has a seismically well-constrained interior; Moon and Mars are partly constrained and their core values are still moving (Mars's core radius fell from 1830 to about 1650–1675 km in 2023 and gained a disputed inner core in 2025); everything else is geodesy-plus-theory. Cutaways must show ranges and dates, not crisp Earth-style shells.

### Cited Findings

| Body | Evidence and current values | Class |
|---|---|---|
| Earth | Standard 1-D seismic reference models: PREM — [Dziewonski & Anderson 1981](https://doi.org/10.1016/0031-9201(81)90046-7) [R]; evaluators `obspy`, `burnman` [V] | Well constrained |
| Moon | Apollo seismograms reanalysed by array processing: core about 60% liquid by volume, with partial melt — [Weber et al. 2011](https://doi.org/10.1126/science.1199375) [A]; later "lunar solid inner core" study — [Briaud et al. 2023](https://doi.org/10.1038/s41586-023-05935-7) [A, title]; GRAIL/LRO Love numbers indicate "a soft layer inside the Moon" — [PGDA](https://pgda.gsfc.nasa.gov/) [V] | Partly constrained |
| Mars | Liquid core radius 1830 ± 40 km, density 5.7–6.3 g/cm³ — [Stähler et al. 2021](https://doi.org/10.1126/science.abi7730) [A]. Revised: 1650 ± 20 km, 6.5 g/cm³, molten silicate layer above the core — [Samuel et al. 2023](https://doi.org/10.1038/s41586-023-06601-8) [A]; 1675 ± 30 km, 6.65 ± 0.1 g/cm³, silicate layer 150 ± 15 km — [Khan et al. 2023](https://doi.org/10.1038/s41586-023-06586-4) [A]. Solid inner core 613 ± 67 km — [Bi et al. 2025](https://doi.org/10.1038/s41586-025-09361-9) [A]; not independently confirmed, and InSight ended in 2022 — [Eos](https://eos.org/articles/scientists-may-have-finally-detected-a-solid-inner-core-on-mars) [S] | Partly constrained (one station) |
| Mercury | Geodesy only: solid inner core with radius 0.3–0.7 of the outer core — [Genova et al. 2019](https://doi.org/10.1029/2018GL081135) [A] | Partly constrained |
| Venus | Spin state and moment of inertia measured by radar — [Margot et al. 2021](https://doi.org/10.1038/s41550-021-01339-7) [A, title]; loading Love numbers awaited from VERITAS — [PGDA](https://pgda.gsfc.nasa.gov/) [V] | Speculative |
| Jupiter | Juno gravity implies a dilute core: 7–25 Earth masses of heavy elements; in one model spread to 63% of the radius at 18% by mass — [Wahl et al. 2017](https://ui.adsabs.harvard.edu/abs/2017GeoRL..44.4649W/abstract) [S]; [Militzer et al. 2022](https://authors.library.caltech.edu/records/sa0ey-17g31) [S] | Partly constrained (non-unique) |
| Saturn | "A diffuse core in Saturn revealed by ring seismology" — [Mankovich & Fuller 2021](https://doi.org/10.1038/s41550-021-01448-3) [A, title]; deep winds — [Iess et al. 2019](https://doi.org/10.1126/science.aat2965) [A] | Partly constrained (non-unique) |
| Uranus, Neptune | Only low-degree gravity solutions exist (`Jacobson2014`, `Jacobson2009`) — [SHTOOLS](https://shtools.github.io/SHTOOLS/python-datasets.html) [V] | Speculative |
| Titan | Earlier picture: ~2000 km low-density rocky core, ~600 km hydrosphere, ocean inferred from tides — [EPSC2026-669](https://doi.org/10.5194/epsc2026-669) [A]. **Now contested:** 3–4 TW dissipation (Q ≈ 5) "precludes a subsurface ocean" — [Petricca et al. 2025](https://doi.org/10.1038/s41586-025-09818-x) [A]; slushy high-pressure ice favoured — [JPL](https://www.jpl.nasa.gov/news/nasa-study-suggests-saturns-moon-titan-may-not-have-global-ocean/) [S] | Partly constrained, disputed |
| Enceladus | Measured libration "requires a global subsurface ocean" — [Thomas et al. 2016](https://doi.org/10.1016/j.icarus.2015.08.037) [A, title] | Partly constrained |
| Europa, Ganymede, Callisto | Forward models: `PlanetProfile` 3.1.2 builds self-consistent 1-D ocean-world interiors — [PyPI](https://pypi.org/pypi/PlanetProfile/json) [V] | Partly constrained to speculative |

### Inferences
Rules for cutaways:
1. Every boundary carries its method (seismic, geodetic, gravity-inversion, theory) and publication year; depths are drawn as bands whose width is the published uncertainty.
2. Three visual grades: solid line (well constrained), dashed (partly), gradient with no line (speculative or diffuse). Jupiter's and Saturn's cores are gradients by physics, not by ignorance — say so.
3. Where published models disagree (Mars core, Titan ocean), offer a model selector listing each named study rather than one blended picture.
4. Do not reuse Earth's layer names or colours where the layer is not established: no "inner core" on Venus, no crisp "mantle" in gas giants, "hydrosphere" rather than "ocean" for Titan.
5. Uranus and Neptune get an explicit "illustrative — competing models" banner.

### Gaps
- Not retrieved: ak135; lunar core radii; Venus moment-of-inertia value; Saturn diffuse-core extent (recalled as about 60% of radius); Europa, Ganymede and Callisto ocean evidence papers.

---

## 4. Visualising magnetic field lines and magnetospheres honestly

### Takeaway
Field lines traced from a published internal-field model are a legitimate calculated product if drawn only where that model is valid and labelled "internal field only"; a realistic magnetosphere needs an external-field model driven by solar-wind inputs, which offline can only be a stated scenario.

### Cited Findings
- Internal-field coefficients have stated resolution limits that bound what may be drawn: JRM33 is well determined to degree 13 — [Connerney et al. 2022](https://doi.org/10.1029/2021JE007055) [A]; WMM2025 expires 31 Dec 2029 — [NCEI](https://www.ncei.noaa.gov/products/world-magnetic-model) [V]; IGRF comes with a Model Health Warning — [NCEI IGRF](https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field) [V]
- Tools: `planetMagFields` (2-D and 3-D visualisation), `JupiterMag` (internal models; coordinates in planetary radii, R_J = 71,492 km), `con2020` (Jovian current sheet), `geopack` and `PyGeopack` 1.3.1 (Tsyganenko external field; PyGeopack has x86_64 and aarch64 wheels) — [planetMagFields](https://pypi.org/pypi/planetMagFields/json), [JupiterMag](https://pypi.org/pypi/JupiterMag/json), [con2020](https://pypi.org/pypi/con2020/json), [geopack](https://pypi.org/pypi/geopack/json), [PyGeopack](https://pypi.org/pypi/PyGeopack/json) [V]
- Mars has no active field but local remanent fields of up to several thousand nT; lunar anomalies peak at 718 nT in the mapped data — [Langlais et al. 2019](https://doi.org/10.1029/2018JE005854) [A]; [Tsunakawa et al. 2015](https://doi.org/10.1002/2014JE004785) [A]
- Saturn's field is axisymmetric to a degree unlike Earth's; Mercury's dipole is offset north — [Dougherty et al. 2018](https://doi.org/10.1126/science.aat5434) [A]; [Anderson et al. 2012](https://doi.org/10.1029/2012JE004159) [A]

### Inferences
- Trace lines numerically (fixed-step Runge–Kutta) from the actual coefficients; do not draw idealised dipole arcs unless labelled "dipole approximation".
- Seed lines by equal magnetic flux or state that density is decorative; colour by |B| with a numeric legend.
- Stop internal-only lines at a stated radius (a few planetary radii) and show a note that the outer shape is controlled by the solar wind.
- Bow shock and magnetopause, if shown, are empirical surfaces for a named solar-wind pressure and must display those inputs and the word "scenario".
- Truncate each model at its resolved degree and print that degree on screen.
- For Venus, Mars and the Moon show induced or crustal structure only; never an Earth-like dipole.
- Animation must not imply the field lines move as drawn unless the model is time-dependent (IGRF secular variation is; the others are static).

### Gaps
- No external-field model was checked in detail for licence or valid input ranges; no magnetopause formula was verified (the Shue et al. 1998 paper retrieved is an event study, not the model definition).

---

## 5. Staged implementation recommendation

### Takeaway
Stage 1 fits in well under 100 MB and uses only pip-installable, ARM-compatible packages; MCD, GRAM, IRENE and high-degree fields are deferred because of access conditions, size or build effort, not because they are unavailable.

### Cited Findings
- All Stage 1 components have verified Linux x86_64 and aarch64 availability and permissive wrappers — see table 1g [V]
- Stage 1 data files verified as small: IGRF-14 42 kB; GMM-3 0.9 MB; JGGRX_0420A 10.8 MB; NRLMSIS source 177 kB — [Zenodo](https://doi.org/10.5281/zenodo.14218973), [PDS MRO](https://pds-geosciences.wustl.edu/mro/mro-m-rss-5-sdp-v1/mrors_1xxx/data/shadr/), [PDS GRAIL](https://pds-geosciences.wustl.edu/grail/grail-l-lgrs-5-rdr-v1/grail_1001/shadr/), [NRL](https://map.nrl.navy.mil/map/pub/nrl/NRLMSIS/NRLMSIS2.1/) [V]

### Inferences

| Stage | Earth | Moon | Mars | Notes |
|---|---|---|---|---|
| **1 — lightweight core** | GM + J2; EGM2008 truncated to degree ≤70 for orbits; IGRF-14 (`ppigrf`), WMM2025 (`pygeomag`); USSA76 in the lower atmosphere and NRLMSIS 2.1 above it (`pymsis`; hand-over altitude to be set from each package's documented ceiling) with cached indices; TSI 1361 W m⁻² scaled by inverse square; AE8/AP8 (`aep8`) | GM + J2; GRAIL truncated to degree ≤70 (from JGGRX_0420A or GRGM1200B via `lmax`); Diviner 0.5° temperature climatology; Hayne 2017 regolith constants; LND dose rate as a dated constant | GM + J2; GMM-3 (full degree 120 is only 0.9 MB); a simple analytic exponential atmosphere labelled "approximated"; InSight conductivity and density as site-specific constants; RAD cruise figure as a dated constant | Every value stored with a provenance record (section 6) |
| **2 — location detail** | Degree-360 gravity raster; WMMHR2025 or lithospheric model; space-weather history file | Tsunakawa/Ravat crustal field map; LOLA polar illumination products; Diviner polar maps; 1-D thermal model for arbitrary sites | Langlais 2019 crustal field; Montabone dust climatology (≤348 MB); thermal inertia map; MCD web interface consulted manually | Rasters pre-computed once, stored as tiles |
| **3 — heavy or conditional** | AE9/AP9-IRENE (source request if not on Windows); links out to SPENVIS and OLTARIS | Full-degree GRAIL (88–198 MB per file); 5 m polar DEM illumination | MCD full version (owner files the request; keep on external storage until size is known); GRAM Suite (catalogue request, C++ build) | Do not bundle; record licence acceptance date |
| **Defer** | — | — | — | Giant-planet atmospheres and fields beyond illustrative profiles; Jovian radiation; interior forward modelling (PlanetProfile, burnman); any shielding or dose transport |

- Before Stage 1 code is written, resolve three Gaps: MSL RAD surface values, Lunar Sourcebook recommended values, and GM/J2 sources.
- Determine the Chromebook's CPU architecture first (`uname -m`); it decides whether JupiterMag and PyPI obspy are usable without compiling.

### Gaps
- No timing or memory measurements exist for any of these on the target machine.

---

## 6. Provenance-labelling scheme

### Takeaway
Five mandatory classes — measured, calculated, inferred, interpolated, approximated — plus a small metadata record make it impossible to show a number without saying where it came from, when it is valid and how far it can be trusted.

### Cited Findings
- Published values change: Mars core radius 1830 ± 40 km (2021) became 1650 ± 20 km and 1675 ± 30 km (2023) — [Stähler 2021](https://doi.org/10.1126/science.abi7730), [Samuel 2023](https://doi.org/10.1038/s41586-023-06601-8), [Khan 2023](https://doi.org/10.1038/s41586-023-06586-4) [A]
- Models carry expiry dates and stated error statistics: WMM2025 to 31 Dec 2029 — [NCEI](https://www.ncei.noaa.gov/products/world-magnetic-model) [V]; BON2020 within ±15% for 95% of measurements — [Slaba & Whitman 2020](https://doi.org/10.1029/2020SW002456) [A]
- Some widely used "data" are model output: the MCD is derived from GCM simulations validated against observations — [EPSC2026-776](https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-776.html) [V]

### Inferences

| Class | Definition | Example from this catalogue | Badge |
|---|---|---|---|
| **Measured** | Reported by an instrument at a stated place and time, with its published uncertainty | LND 13.2 ± 1 µGy/h; InSight conductivity 0.039 ± 0.002 W m⁻¹ K⁻¹ | M |
| **Calculated** | Evaluated from a published model inside its validity range | IGRF-14 field at a point in 2026; gravity from GMM-3; polar illumination from LOLA topography | C |
| **Inferred** | Derived by inversion or interpretation of indirect data; non-unique | Mars core radius; Jupiter dilute core; Hayne regolith density profile; crustal field at the surface | I |
| **Interpolated** | Filled between measured or gridded samples in space or time | Diviner temperature between grid cells or local-time bins; dust opacity between sols | P |
| **Approximated** | Simplified stand-in chosen for lightness; known to be wrong in detail | USSA76 for a specific day; exponential Mars atmosphere; point-mass gravity | ~ |

Record attached to every displayed value:

- `class` (one of the five); `source` (citation and URL or DOI); `source_version` and file hash; `retrieved_on`.
- `valid_for`: time span, altitude or depth range, body-fixed region.
- `uncertainty`: as published, or the literal text "not stated by source" — never invented.
- `conditions`: solar-cycle phase, dust scenario, shielding, local time, as applicable.
- `status`: current / superseded / disputed / expired / out-of-range.
- `licence` and whether the datum may leave the machine.

Rules:

1. A derived value takes the weakest class in its chain (calculated from an inferred model displays as inferred).
2. Outside `valid_for`, the value is greyed and re-labelled approximated with an "extrapolated" flag; expired models (for example WMM after 2029) show a warning rather than silently continuing.
3. Scenario-driven outputs (future space weather, Mars dust year) display the scenario name next to the number.
4. Model output is never labelled measured, however authoritative the model; gridded mission products are "measured" only at native sampling and "interpolated" elsewhere.
5. Disputed quantities list each named study; the interface offers no single "true" value.
6. A quantity with no source in the catalogue is not displayed.

### Gaps
- The scheme has not been tested against a real interface; badge wording should be checked with the owner, who is not a programmer.
