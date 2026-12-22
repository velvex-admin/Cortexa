# Ephemerides, reference frames, time systems and body catalogue for Cortexa (state at 22 December 2026)

Conventions used in these notes:
- "Measured locally" means run in this research session with SpiceyPy 8.4.0 / CSPICE N0067 on Linux **x86_64** (not on the Chromebook, and not on aarch64) against kernels downloaded from [NAIF generic_kernels](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/). MD5 sums of the downloaded de442s.bsp and mar099s.bsp matched NAIF's published checksums.
- Sizes are exact byte counts from NAIF listings, or MB = 10^6 bytes derived from them. NAIF's web listings show binary units (for example "31M" for de442s.bsp).
- NAIF IDs: 0 = solar system barycentre (SSB), 1–9 = planetary system barycentres, 10 = Sun, 399 = Earth, 301 = Moon, x99 = planet centre, x01… = moons.

## 1. NAIF SPICE Toolkit and SpiceyPy

### Takeaway
CSPICE N0067 (January 2022) is still the current Toolkit. SpiceyPy 8.4.0 (MIT, November 2026) bundles it and publishes Linux wheels for both x86_64 and aarch64, so a `pip install` works on either Chromebook architecture. CSPICE is not thread-safe, so exactly one worker must own it.

### Cited Findings
- "The current SPICE Toolkit version is N0067, released January 3, 2022." Languages: Fortran, C, IDL, MATLAB, Java (alpha); Python is third-party — [NAIF Toolkit](https://naif.jpl.nasa.gov/naif/toolkit.html)
- NAIF's own C packages cover PC/Linux/gCC 64-bit, Mac/Intel, Mac/M1, Windows, Cygwin and Solaris; there is no NAIF-built Linux ARM64 package — [NAIF C Toolkit](https://naif.jpl.nasa.gov/naif/toolkit_C.html)
- "SPICE code is not thread safe. No mechanisms to ensure thread safe behavior exist in standard ANSI C or FORTRAN 77. NAIF has no plans to use non-standard features in CSPICE." — [Common Problems Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/problems.html)
- Usage rules (they act as the "SPICE Software License"): mirroring the unmodified Toolkit needs written clearance, but "including the SPICE Toolkit modules (source and object code) … as part of a package supporting a customer-built SPICE-based tool is entirely appropriate", including third-party interfaces. Software is export-designated "Technology and Software Publicly Available". Acknowledgement is encouraged. The Toolkit should be obtained from the NAIF site — [NAIF Rules](https://naif.jpl.nasa.gov/naif/rules.html)
- SpiceyPy 8.4.0 was uploaded 2026-11-11; licence MIT; needs Python >= 3.10 and numpy >= 1.23.5; wheels for CPython 3.10–3.15 on manylinux x86_64 **and aarch64** (about 2.3 MB each), macOS, Windows, plus a Pyodide/WebAssembly wheel (`pyemscripten_2026_0_wasm32`). 40 releases since 2016, six of them in 2026 — [PyPI spiceypy](https://pypi.org/project/spiceypy/)
- SpiceyPy is "written using ctypes and Cython"; its vectorised Cython layer `cyice` shipped during the 8.x series, and the changelog records many `cyice` memory-safety fixes in 8.3.0 and 8.4.0 (out-of-bounds reads, missing error checks) with more queued as unreleased — [SpiceyPy changelog](https://github.com/AndrewAnnex/SpiceyPy/blob/main/CHANGELOG.md)
- Measured locally: the wheel needs no separate CSPICE install; `tkvrsn` reports `CSPICE_N0067`. Importing costs about 25 MB of resident memory. Loading eight kernels (118 MB on disk) took 27 ms and brought resident memory to 48 MB; after 100,000 state evaluations spread over 40 years it was 49 MB.
- Measured locally (per call): `spkpos` 6.6 µs, `spkezr` with LT+S 16.3 µs, `pxform` 8.6 µs; vectorised `cyice.spkpos_v` 1.3 µs per epoch, `cyice.spkezr_v` (LT+S) 7.2 µs, `cyice.pxform_v` 2.9 µs.

### Inferences
- Binary kernels are read on demand, so RAM does not scale with kernel size; disk is the Chromebook constraint, not memory.
- Because `cyice` is new and still receiving memory-safety fixes, the plain ctypes API (`spiceypy.spkezr` etc.) is the conservative default; it is fast enough (tens of thousands of states per second).
- The architecture needs a single SPICE owner (one process, or one thread behind a queue). Kernel loading is global state, so "load, compute, unload per request" patterns must not run concurrently.

### Gaps
- aarch64 wheels were confirmed on PyPI but not executed on ARM hardware here.
- No announcement of a successor Toolkit (N0068) was found; whether one is planned is unknown.

## 2. Kernel set: small and fuller sets, provenance, memory

### Takeaway
Eight files totalling **118.5 MB** give the Sun, planets, Moon, Phobos and Deimos plus orientation for all bodies with IAU models. NAIF publishes no short versions of the giant-planet moon kernels: the smallest official files that add the major moons lift the total to **2.54 GB**, and every current satellite kernel together is about 13.9 GB. Date-range excerpts are the practical route to a compact moon set.

### Cited Findings

**Planetary ephemerides** — [planets directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/), [aa_summaries.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_summaries.txt)

| File | Bytes | Coverage (TDB) | Status |
|---|---|---|---|
| de442s.bsp | 32,701,440 | 1849-12-26 to 2150-01-22 | newest (posted 2025-02-06); subset of de442 |
| de442.bsp | 119,771,136 | 1549-12-31 to 2650-01-25 | newest full file |
| de440s.bsp / de440.bsp | 32,726,016 / 119,799,808 | as above | 2020; the documented baseline |
| de441_part-1/-2.bsp | 1,651,119,104 + 1,656,830,976 | years −13,200 to +17,191 | long-span companion to DE440 |
| de430, de431, de432s, de435, de438 | — | — | superseded, still listed |

- DE442 was integrated 13 May 2024. It "is essentially an update of the planetary ephemeris DE440, incorporating Uranus occultation data as well as additional Mars orbiter ranging data and Juno ranging data spanning an additional four years", created to support the Uranus satellite ephemeris — [de442_tech-comments.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442_tech-comments.txt)
- DE440 covers 1550–2650; DE441 "is less accurate than DE440 for the current century, but covers a much longer duration". Inner-planet orbits are tied to ICRF3 "with an average accuracy of about 0.2 mas". Reported rms residuals: MESSENGER ranges about 0.7 m, Mars Express ranges about 2 m, Juno VLBA about 0.4 mas, Cassini VLBA 0.6–0.8 mas, Pluto stellar occultations about 8 and 11 mas — [Park et al. 2021](https://doi.org/10.3847/1538-3881/abd414)
- de442s holds barycentres 1–9, Sun, Mercury 199, Venus 299, Moon 301 and Earth 399. It has **no** planet centres 499–999 — [aa_summaries.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_summaries.txt). Measured locally: `spkpos('499')` and `spkpos('599')` raise `SPKINSUFFDATA` with de442s alone; with mar099s loaded the Mars centre is 0.14 m from the Mars barycentre.
- NAIF builds the short file with its `spkmerge` utility; `de442s.mrg` is the command file — [de442s.mrg](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de442s.mrg)

**Satellite ephemerides** (each file also carries the planet centre x99) — [satellites directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/), [aa_summaries.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/aa_summaries.txt), [readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/AAREADME_Satellite_SPKs)

| File | MB | Moons (NAIF IDs) | Coverage |
|---|---|---|---|
| mar099s.bsp | 67.6 | 401–402 | 1995–2050 |
| mar099.bsp | 1,227.6 | 401–402 | 1600–2600 |
| jup365.bsp | 1,136.6 | 501–505, 514–516 (Galileans + four inner) | 1600–2200 |
| jup365_2200_2600.bsp (Oct 2026) | 1,463.6 | same | 2200–2600 |
| jup347.bsp | 921.4 | 506–513, 517–572, 55501–55526 (90 irregulars) | 1799–2200 |
| jup348.bsp / jup349.bsp (2026) | 59.8 / 97.5 | 55527–55530 / 55531–55544 | 1799–2199 |
| sat441.bsp | 661.6 | 601–609, 612–614, 632, 634 | 1749–2250 |
| sat415.bsp | 624.3 | 610, 611, 615–618, 632, 633, 649, 653 | 1949–2050 |
| sat456.bsp | 120.8 | 619–631, 636–648, 650–652, 654–666 | 1749–2150 |
| sat457 / sat455 / sat459.bsp | 199.3 / 291.6 / 84.3 | 79 + 128 + 18 provisional (65067–65303) | 1750–2150 |
| sat480.bsp (Jul 2026) | 12.6 | 65304 | 1950–2050 |
| sat393_daphnis.bsp | 0.009 | 635 | 1949–2050 |
| ura184_part-3.bsp | 386.9 | 701–705, 716–724, 75051 | 1600–2399 |
| ura184_part-1 / -2.bsp | 2,062.5 each | 706–715, 725–727, 75052 | 1900–2100 |
| nep097.bsp | 105.3 | 801 (Triton) | 1600–2399 |
| nep098_part-1/-2/-3.bsp (Jul 2026) | 821.8 / 1,791.9 / 1,791.9 | 801–803 / 804–806 / 807, 808, 814 | 1800–2199 |
| nep105.bsp / nep104.bsp | 210.5 / 333.2 | 802 / 809–813, 85051–85052 | 1600–2400 |
| plu060.bsp | 135.2 | 901–905 | 1800–2199 |

- The Moon is not in the satellites folder; it is in every DE file — [readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/AAREADME_Satellite_SPKs)
- Moons without built-in names need the matching `*_nameid.tf` files (for example jup347, jup348, jup349, sat455–sat459, sat480, nep098, nep104) — [fk/satellites](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/)
- JPL's own directory is ahead of NAIF's: it lists sat458.bsp, sat481.bsp (2026-12-01) and sat482.bsp (2026-12-03), none of which is in the NAIF folder — [SSD satellites bsp](https://ssd.jpl.nasa.gov/ftp/eph/satellites/bsp/)

**Constants, orientation, frames, time** — [pck directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/), [pck readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/aareadme.txt), [fk/satellites readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/aareadme.txt), [lsk directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/)

| File | Bytes | Role and notes |
|---|---|---|
| naif0012.tls | 5,257 | leap seconds; last entry 2017-01-01 |
| pck00011.tpc | 131,226 | radii and IAU rotation models (WGCCRE 2015); released 2022-12-27; Mars-system data need Toolkit N0067 or later |
| gm_de440.tpc | 12,406 | GM values (DE440 for planets, satellite release forms for moons) |
| moon_pa_de440_200625.bpc | 12,863,488 | lunar principal-axis orientation, 1549–2650 |
| moon_de440_250416.tf | 19,478 | defines MOON_PA and MOON_ME |
| earth_latest_high_prec.bpc | 5,182,464 (build of 2026-12-21) | ITRF93 orientation 2000-01-01 to 2027-03-19; "updated at least twice per week"; predicted after the last datum |
| earth_1962_260806_2126_combined.bpc | about 30 MB (listing) | ITRF93 1962–2126; low accuracy after August 2026 |
| earth_620120_260806.bpc | about 12 MB (listing) | high-accuracy history 1962–2026 |
| mars_konopliv_2026_v1.tpc | about 18 kB | new Mars orientation model, released 2026-10-03 |
| L1/L2/L4/L5_de441.bsp | about 3 MB each | Sun–Earth Lagrange points 391, 392, 394, 395; 1900–2151 |

- Loading an older PCK (for example pck00010.tpc) after pck00011.tpc makes Mars-system orientation unusable (`SPICE(INSUFFICIENTANGLES)`); `mars_rotation_reset_v1.tpc` and `mars_iau2000_v1.tpc` exist to work around this — [pck readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/aareadme.txt)
- The high-precision Earth kernel is for "earth orientation accuracy of several microradians" — [earth_latest_high_prec.cmt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/earth_latest_high_prec.cmt)
- NAIF publishes MD5 sums (de442s.bsp `cc49327e06088124c0e39d8dde9f0b58`; mar099s.bsp `fd7302dfbaa0c63ce85b1e98923ee6a1`); both matched the local downloads — [planets checksums](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/aa_checksums.txt), [satellites checksums](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/aa_checksums.txt)
- Measured locally: `ktotal`/`kdata` list every loaded kernel and `spkcov` returns exact coverage (Phobos in mar099s: 1994-12-31 to 2049-12-31 UTC), so provenance and coverage can be read back at run time.
- jplephem can cut a date-range excerpt, optionally filtered by target, and with a URL input fetches "only the blocks of the remote file that are necessary"; its documented example pulls three months of `jup365.bsp` from NAIF into a 1.2 MB file — [PyPI jplephem](https://pypi.org/project/jplephem/)

**Proposed sets (sums of the byte counts above)**

| Set | Contents | Total |
|---|---|---|
| Minimal | naif0012, pck00011, gm_de440, de442s, moon_pa_de440 + moon_de440 frame kernel, earth_latest_high_prec | 50.9 MB |
| Core (default) | Minimal + mar099s | 118,509,999 bytes = 118.5 MB |
| Fuller (official files) | Core + jup365 + sat441 + ura184_part-3 + nep097 + plu060 | 2,544,039,343 bytes = 2.54 GB |
| Everything | all current non-"xl" satellite kernels | about 13.9 GB |

### Inferences
- Size scales linearly with time span: mar099 (1,000 years, 1,227.6 MB) predicts 67.5 MB for 55 years against the real 67.6 MB, and de442 → de442s agrees similarly. On that basis, 1950–2050 excerpts would be roughly 190 MB (jup365), 132 MB (sat441), 48 MB (ura184_part-3), 13 MB (nep097) and 34 MB (plu060): about 0.42 GB, or about 0.54 GB with the Core set. jplephem's three-month example implies a higher rate for jup365, so treat 190–480 MB per century as the range until measured.
- For provenance, store a manifest per installed kernel: file name, bytes, SHA-256 (plus NAIF's MD5 where published), source URL, download date, coverage from `spkcov`, and for excerpts the parent file's checksum and the exact command. Stamp every computed result with the manifest hash.
- Where a planet centre is missing (Minimal set, or no moon kernel), alias the centre to the system barycentre. Rough offsets from mass ratios (not checked against kernels): Mars 0.14 m (measured), Jupiter up to about 200 km, Saturn about 300 km, Uranus and Neptune tens of km, Pluto about 2,100 km. The Pluto offset is visible and needs plu060.
- Keep exactly one generic text PCK loaded, and load kernels through one ordered meta-kernel.

### Gaps
- Excerpt sizes are estimates; no large satellite kernel was downloaded.
- NAIF's `spkmerge` has no NAIF-built Linux ARM64 binary; jplephem's excerpt is pure Python but was not run here against NAIF.
- DE442's lunar orientation has no separate NAIF PCK (the newest lunar PCK is DE440-based); the inconsistency should be negligible for a viewer but was not quantified.

## 3. Where computation runs: local Python service versus in-browser engines

### Takeaway
A local Python service using SpiceyPy should be the single source of truth, serving sampled states that the browser interpolates. Browser-side CSPICE builds exist but are either stale or under a year old, and the VSOP-based astronomy-engine is neither traceable to DE44x nor accurate enough.

### Cited Findings

| Option | Version, date | Licence | What it is | Fit |
|---|---|---|---|---|
| SpiceyPy | 8.4.0, 2026-11-11 | MIT | real CSPICE N0067; aarch64 wheels | reference engine ([PyPI](https://pypi.org/project/spiceypy/)) |
| jplephem | 2.24, 2026-01-23 | MIT | pure-Python SPK reader, types 2, 3 and linear type 9 | excerpt tool; cross-check ([PyPI](https://pypi.org/project/jplephem/)) |
| Skyfield | 1.55, 2026-08-07 | MIT | pure Python on jplephem; own IAU 2000A precession–nutation | independent cross-check ([PyPI](https://pypi.org/project/skyfield/), [accuracy notes](https://rhodesmill.org/skyfield/accuracy-efficiency.html)) |
| Astropy | 8.0.3, 2026-11-17 | BSD-3-Clause | aarch64 wheel; JPL ephemerides through jplephem, frames through PyERFA | heavier, not needed ([PyPI](https://pypi.org/project/astropy/), [docs](https://docs.astropy.org/en/stable/coordinates/solarsystem.html)) |
| ANISE | 0.10.6, 2026-08-12 (1.0.0rc0 on 2026-12-17) | MPL-2.0 | Rust rewrite of SPICE core; thread-safe; reads SPK, BPC, PCK, FK | **no Linux aarch64 wheel** in the last 12 releases ([PyPI](https://pypi.org/project/anise/), [repository](https://github.com/nyx-space/anise)) |
| @rybosome/tspice | 0.1.1, 2026-12-16 (first release Jan 2026) | MIT (+ NAIF rules) | CSPICE as WebAssembly and native addon; "648 of the 651 routines"; Web Worker mode; linux-arm64 addon | most complete browser candidate, but young ([npm](https://www.npmjs.com/package/@rybosome/tspice), [repository](https://github.com/rybosome/tspice)) |
| cspice-wasm | 0.0.0 placeholder, 2026-07-11 | Apache-2.0 | CSPICE in WebAssembly with worker pool; "not yet published to npm (the name is reserved)" | not usable as a dependency yet ([npm](https://www.npmjs.com/package/cspice-wasm), [repository](https://github.com/PaulMRamirez/cspice-wasm)) |
| timecraftjs | 2.0.0, 2021-06-22 | Apache-2.0 | NASA-AMMOS time-conversion library on Emscripten CSPICE | stale for 5.5 years ([npm](https://www.npmjs.com/package/timecraftjs)) |
| @selimcan/spk-reader | 1.0.0, 2026-12-17 | MIT | zero-dependency SPK type 2/3 reader with HTTP range support; no frames, time or aberration | five days old ([npm](https://www.npmjs.com/package/@selimcan/spk-reader)) |
| astronomy-engine | 2.1.19, 2023-12-14 | MIT | truncated VSOP87; "accurate to within ±1 arcminute"; Galilean moons only | not traceable to DE44x ([npm](https://www.npmjs.com/package/astronomy-engine), [repository](https://github.com/cosinekitty/astronomy)) |
| webspice; @gamergenic/js-spice | 0.0.2 (2023); 1.0.2 (2024) | MIT | experimental WebAssembly port; Node native addon | not maintained ([webspice](https://www.npmjs.com/package/webspice), [js-spice](https://www.npmjs.com/package/@gamergenic/js-spice)) |

- Measured locally on de442s, 2,000 epochs across 1960–2049: jplephem, Skyfield and ANISE each agree with CSPICE to about 7×10⁻⁶ km (7 mm) for Earth relative to the SSB and 2.5×10⁻⁷ km for the Moon relative to Earth.
- ANISE states translations match SPICE to machine precision and rotations to under two arcseconds in axis pointing and one arcsecond in angle — [ANISE readme](https://github.com/nyx-space/anise)
- SpiceyPy gained a Pyodide/WebAssembly build in 8.1.0 (April 2026) and ships `cyice` in that wheel from 8.4.0 — [SpiceyPy changelog](https://github.com/AndrewAnnex/SpiceyPy/blob/main/CHANGELOG.md)

### Inferences
- One arcminute at 1 au is about 43,500 km, more than three Earth diameters; astronomy-engine therefore fails the traceability requirement even though it is convenient.
- In-browser CSPICE normally holds kernels in WebAssembly memory, so the 118.5 MB Core set is plausible but multi-hundred-megabyte moon kernels are not on a modest-RAM Chromebook. This is a second reason to keep SPICE in the local service.
- A SPICE-sampled state stream has to be validated once (interpolated versus direct SPICE). For cubic Hermite interpolation of a near-circular orbit sampled N times per period, the relative position error is about (2π/N)⁴/384: 2.4×10⁻⁷ at N = 64, 1.5×10⁻⁸ at N = 128, 9×10⁻¹⁰ at N = 256.
- If an offline browser-only mode is ever wanted, tspice is the candidate to re-evaluate, since it runs the same CSPICE code.

### Gaps
- No WebAssembly build was executed here; tspice and cspice-wasm accuracy relative to native CSPICE is unverified. Repository activity could not be queried (GitHub API access was unavailable); maintenance was judged from registry release dates only.

## 4. JPL Horizons API and Small-Body Database API

### Takeaway
Horizons and SBDB are online supplements, not the core: they supply small bodies, cross-checks and catalogue data, must be called from the local service (one request at a time, cached), and Horizons will generate SPK files only for asteroids and comets.

### Cited Findings
- Horizons API version 1.3 (June 2025); endpoint `https://ssd.jpl.nasa.gov/api/horizons.api`; output `json` or `text`; `EPHEM_TYPE` = OBSERVER, VECTORS, ELEMENTS, SPK or APPROACH; a file-based variant exists — [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- "Binary SPK file generation is restricted to small-bodies only (asteroids and comets)"; the SPK is returned base-64 encoded — [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- Vector tables accept `VEC_CORR` = NONE (geometric), LT or LT+S, and TDB or UT time; `CAL_FORMAT` selects Gregorian-only or mixed Julian/Gregorian switching at 1582-Oct-5 — [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- "System barycenters are available over longer time-spans than planet-centers because planet-centers are defined by satellite solutions"; example: Jupiter 599 over 1600–2500, barycentre 5 over 9999 B.C. to A.D. 9999. "Many small or recently discovered natural satellites do not have defined rotation models" — [Horizons manual](https://ssd.jpl.nasa.gov/horizons/manual.html)
- Fair-use policy for all SSD APIs: limit requests to what is necessary and cache results; "submit only one API request at a time"; back off on errors; automated clients "must provide a valid, application-specific User-Agent request header that includes correct product name, version, and contact information"; JPL may throttle or block; "You may not embed these APIs in your website (per NASA CORS policy)"; formats can change (check the `version` field); best-effort service with no guarantee of permanence — [SSD API documentation](https://ssd-api.jpl.nasa.gov/doc/index.php)
- SBDB API version 1.3 (September 2021): look up one object by `sstr`, `des` or `spk`; options include `phys-par`, `discovery`, `ca-data`, `vi-data`, `full-prec`, `alt-des` — [SBDB API](https://ssd-api.jpl.nasa.gov/doc/sbdb.html)
- JPL's satellite ephemerides page names the files Horizons uses: MAR099, JUP365, JUP347–349, SAT441 and later Saturn sets, URA184, NEP098, NEP105 — [JPL satellite ephemerides](https://ssd.jpl.nasa.gov/sats/ephem/files.html)

### Inferences
- The browser cannot call these APIs directly; the Python service does, serially, with a persistent cache keyed by full request URL, storing the raw response, retrieval time and API version.
- Offline behaviour: core astronomy is unaffected; small bodies remain available only if their Horizons SPK (or cached vectors) was fetched earlier. Anything from Horizons should carry a "source: Horizons, retrieved <date>" label.
- The required User-Agent contact field is a privacy decision for the owner; it should be a setting, not hard-coded.

### Gaps
- No numeric rate limit is published. Which planetary ephemeris Horizons currently uses (DE441 or later) was not verified.
- Saved SBDB Query API responses from the interrupted session give counts of 1,602,982, 895,910 and 4,099; the file names suggest all asteroids, numbered asteroids and comets, but the query strings were not preserved, so treat these as indicative.
- The SPK data type of Horizons small-body files (believed to be type 21, which jplephem does not read but CSPICE does) was not re-verified.

## 5. Reference frames and time systems

### Takeaway
Work internally in TDB seconds past J2000 and the ICRF-aligned `J2000` frame. Use IAU body-fixed frames from pck00011 for planets and moons, ITRF93 for Earth and MOON_ME for lunar maps. UTC becomes continuous on 20 May 2027, so naif0012.tls is very likely the last leap-second kernel.

### Cited Findings
**Frames**
- "The rotational offset between the J2000 frame and the ICRS has magnitude of under 0.1 arcseconds"; DE4xx ephemerides, compatible satellite ephemerides, ITRF93 orientation and the lunar PA frame are referenced to the ICRF, which SPICE labels `J2000` — [Frames Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/frames.html)
- `ECLIPJ2000` is the mean ecliptic and equinox of J2000 — [Frames Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/frames.html). Measured locally: obliquity 23.439291111° (84381.448″), the IAU 1976 value Horizons also documents — [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- pck00011 orientation models come from the WGCCRE 2015 report and are "claimed … to be accurate to 0.1 degree"; NAIF "strongly cautions against using" `IAU_EARTH` for accurate work (prime-meridian error "at least 150 arcseconds"); rotation formulas use TDB with epoch J2000 — [pck00011.tpc](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc)
- Latest WGCCRE publications found: the 2015 report ([Archinal et al. 2018](https://doi.org/10.1007/s10569-017-9805-5)) and its correction ([2019](https://doi.org/10.1007/s10569-019-9925-1)). NAIF's readme (revised 2026-10-03) and JPL's physical-parameter page still cite 2015 — [pck readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/aareadme.txt), [JPL planetary physical parameters](https://ssd.jpl.nasa.gov/planets/phys_par.html)
- Measured locally (2026-12-22): `IAU_EARTH` versus `ITRF93` differ by 0.087° (about 9.6 km at the equator). `ITRF93` lookups fail with `FRAMEDATANOTFOUND` outside the binary kernel's span (1990 and 2028 both failed with the high-precision file).
- Lunar frames: `MOON_PA` (principal axes, from DE440) and `MOON_ME` (mean Earth/polar axis, aligned with the DE421 ME frame); the default lunar body-fixed frame is `IAU_MOON` unless an association kernel is loaded — [fk/satellites readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/aareadme.txt). Measured locally: PA versus ME 0.0289° (875 m on the surface); `IAU_MOON` versus ME 0.0021° (62 m).
- Planetographic longitude increases west for prograde rotators and east for retrograde ones; "The earth, moon, and sun are exceptions: planetographic longitude is measured positive east" — [recpgr_c](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/recpgr_c.html)

**Time**
- In SPICE "ET means TDB"; TDB − TT is periodic with amplitude about 0.001658 s and SPICE's formula is accurate to about 0.000030 s — [Time Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/time.html)
- No leap second at the end of December 2026; UTC − TAI = −37 s since 2017-01-01 — [IERS Bulletin C 72](https://hpiers.obspm.fr/iers/bul/bulc/bulletinc.dat); naif0012.tls "will remain current until at least July 1, 2027" — [NAIF announcements](https://naif.jpl.nasa.gov/naif/announcements.html)
- The 28th CGPM (13–15 October 2026), Resolution 5: "continuous UTC will become effective on 20 May 2027" and "the maximum value for the difference |UT1-UTC| will be 3 600 seconds (1 hour)". It recalls the 2022 decision to raise the limit "in, or before, 2035" and a March 2025 estimate of a 30 % probability of a negative leap second by 2035 — [CGPM Resolution 5 (2026)](https://www.bipm.org/en/cgpm-2026/resolution-5)
- The same meeting adopted a resolution "On the definition of an international lunar reference time scale and its traceability to UTC" — [28th CGPM](https://www.bipm.org/en/cgpm-2026)
- The Earth binary PCKs include UT1−TAI and polar motion; the long-term predict kernel "does not estimate changes in UT1-TAI" in its extended region — [pck readme](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/aareadme.txt)
- Measured locally: TDB − UTC = 69.184 s on 2026-12-22; SPICE keeps that offset for all later dates and uses 41.184 s for all dates before 1972. `str2et` accepts any date (year 1000, year 3000) without an SPK and treats dates as Gregorian by default (1582 OCT 10 accepted); `timout` can print Gregorian or Julian calendar dates. Leap-second strings round-trip (`2016-12-31T23:59:60`).
- Measured locally, outside coverage: de442s fails for Earth at 1849-06-01 and 2150-06-01; mar099s fails for Phobos at 1990 and 2051 (`SPKINSUFFDATA`).

### Inferences
- With continuous UTC from May 2027, naif0012.tls should remain correct indefinitely; UT1 − UTC will then drift past 0.9 s, so code must never assume the two are close and should take Earth rotation only from the binary PCK.
- Variable-rate clock: store `(et_anchor, wall_anchor, rate)` and compute `et = et_anchor + rate × (monotonic_now − wall_anchor)`; re-anchor on every rate change, pause or jump. Do not accumulate per-frame increments. A 64-bit float resolves about 0.1 µs near the present and about 15 µs at ±3,000 years.
- Display UTC only from 1972 onward; label earlier dates as TT/TDB (or "UT, approximate").
- Build a per-body coverage table from `spkcov` at start-up and let the time control show bodies as "no data" beyond it, rather than extrapolating. For Earth orientation outside the binary PCK span, fall back to `IAU_EARTH` with a visible lower-accuracy flag.
- Small moons without IAU rotation models can be drawn as synchronously locked, labelled as an assumption.
- Use `MOON_ME` for lunar maps and surface coordinates and `MOON_PA` only for dynamics.

### Gaps
- Crossref searches found no WGCCRE report later than the 2019 correction, and IAU/USGS working-group pages returned 404, so a newer report cannot be ruled out.
- How IERS will publish Bulletin C after May 2027 was not found.

## 6. Light-time and aberration: geometric versus apparent positions

### Takeaway
A free-camera 3D scene should show geometric (uncorrected) positions at the simulation epoch; corrected positions belong to observer-specific outputs such as sky views, sub-observer points and eclipse timing.

### Cited Findings
- SPICE distinguishes "geometric" (true) from "apparent" vectors; `NONE` returns the geometric state, `LT` corrects for one-way light time, `LT+S` adds stellar aberration (Newtonian), `CN`/`CN+S` use a converged solution; stellar aberration depends only on the observer's velocity — [Aberration Corrections Required Reading](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/abcorr.html)
- Measured locally from Earth's centre on 2026-12-22 (geometric versus LT+S):

| Target | Light time (s) | Shift (km) | Shift (arcsec) |
|---|---|---|---|
| Moon | 1.20 | 13.9 | 0.75 |
| Sun | 490.9 | 14,854 | 20.8 |
| Mars | 494.8 | 7,323 | 4.4 |
| Jupiter | 2,356.8 | 12,011 | 3.1 |
| Neptune | 14,891.8 | 75,859 | 3.5 |

### Inferences
- Apparent positions are defined per observer, so mixing them in one scene would make bodies mutually inconsistent. Geometric states in one inertial frame give a self-consistent snapshot.
- The shifts are tens of arcseconds at most, invisible at orrery scale but relevant when reporting what an observer sees; expose the correction as an explicit, labelled option on observer-centric read-outs.

### Gaps
- Relativistic light deflection is not modelled by these SPICE corrections; not needed for a viewer.

## 7. Body catalogue

### Takeaway
JPL lists 460 planetary satellites besides the Moon (Mars 2, Jupiter 115, Saturn 293, Uranus 29, Neptune 16, Pluto 5), and NAIF's current kernels hold ephemerides for essentially all of them. The catalogue should be generated from the kernels themselves and enriched from pck00011, gm_de440 and JPL's physical-parameter tables.

### Cited Findings
- "A total of 460 planetary satellites (including those of Pluto but not Earth)": Mars 2, Jupiter 115, Saturn 293, Uranus 29, Neptune 16 (Pluto's five make up the total). The table includes S/2024 J1 and S/2025 U1 although the page footer still reads "last updated 2023-May-23" — [JPL satellite discovery circumstances](https://ssd.jpl.nasa.gov/sats/discovery.html)
- Distinct satellite IDs in NAIF's current kernels: Mars 2; Jupiter 116 (72 numbered 501–572 plus 44 provisional); Saturn 292 (66 numbered 601–666 plus 226 provisional); Uranus 29; Neptune 16; Pluto 5 — counted from [aa_summaries.txt](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/satellites/aa_summaries.txt)
- Physical parameters with references: GM, mean radius, density, magnitude and albedo for moons — [JPL satellite physical parameters](https://ssd.jpl.nasa.gov/sats/phys_par/); planets — [JPL planetary physical parameters](https://ssd.jpl.nasa.gov/planets/phys_par.html). Triaxial radii and rotation: pck00011; GM: gm_de440.tpc (also at `https://ssd.jpl.nasa.gov/ftp/xfr/gm_Horizons.pck`) — [gm_de440.tpc](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/gm_de440.tpc)
- Measured locally via `bodvrd`: Earth radii 6378.1366 / 6356.7519 km; Mars 3396.19 / 3376.2 km; Moon 1737.4 km; Mars GM 42,828.3736 km³/s².
- The Minor Planet Center lists five dwarf planets: Ceres, Pluto, Eris, Makemake, Haumea — [MPC dwarf planets](https://minorplanetcenter.net/dwarf_planets)
- Small-body kernels: `sb441-n16.bsp` (615.8M in the listing; the 16 most massive main-belt perturbers used for DE440/441) and `sb441-n373s.bsp` (936.6M) — [asteroids_de441 directory](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/), [perturber memo](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/SB441_IOM392R-21-005_perturbers.pdf). NAIF's own asteroid kernel dates from 2010 (`codes_300ast_20100725.bsp`) — [asteroids directory](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/asteroids/)
- Asteroid IDs exist in two schemes: the perturber memo uses 2000000 + number (Interamnia = 2000704) while a saved SBDB Query response returns 20000001 for Ceres — [perturber memo](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/SB441_IOM392R-21-005_perturbers.pdf), [SBDB Query API](https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html)

### Inferences
- Populate the catalogue by scanning installed kernels (`spkobj`, `spkcov`), then joining names (`bodc2n` plus `*_nameid.tf`), radii, GM and JPL table values, each field stored with its source. A body appears only if an ephemeris covers it, which enforces traceability.
- Of the dwarf planets only Pluto is in the planetary and satellite kernels; Ceres, Eris, Makemake and Haumea need a Horizons-generated SPK each (small files, fetched once) or the large sb441 kernels.
- Default catalogue: Sun, eight planets, Moon, Phobos, Deimos, Pluto barycentre; then major moons as excerpts are installed. The hundreds of irregular moons are optional.
- Keep an explicit ID-mapping table for asteroids (both schemes).

### Gaps
- Per-planet kernel counts differ by one from JPL's table for Jupiter (116 versus 115) and Saturn (292 versus 293); not reconciled. Counts will change: three Saturn files appeared at JPL in 2026 that NAIF has not yet posted.

## 8. Derived quantities, orbit paths and numerical precision

### Takeaway
SPICE already provides every derived quantity needed; orbit paths should be sampled from the ephemeris rather than drawn as fixed ellipses; all geometry stays in 64-bit floats, parent-relative, until the final camera-relative conversion.

### Cited Findings

| Need | Routine | Local check |
|---|---|---|
| Sub-solar and sub-observer points | [`subslr`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/subslr_c.html), [`subpnt`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/subpnt_c.html) | sub-solar latitude −23.436° on 2026-12-22 |
| Season (solar longitude Ls) | [`lspcn`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/lspcn_c.html) | Mars Ls = 39.23° |
| Local true solar time | [`et2lst`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/et2lst_c.html) (24-hour clock, noon when the Sun is on the meridian; planetocentric or planetographic longitude) | Mars, longitude 0: 00:20:10 |
| Eclipses and occultations | [`gfoclt`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/gfoclt_c.html), [`occult`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/occult_c.html) | geocentric search of 2027 found two solar-eclipse windows (6 Feb, 2 Aug) in 1.1 s |
| Illumination, terminator, limb | [`ilumin`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/ilumin_c.html), [`termpt`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/termpt_c.html), [`limbpt`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/limbpt_c.html) | not run |
| Distance, separation and coordinate events | [`gfdist`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/gfdist_c.html), [`gfsep`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/gfsep_c.html), [`gfposc`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/gfposc_c.html) | not run |
| Osculating elements | [`oscltx`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/oscltx_c.html) | Mars: a = 227,956,453 km, e = 0.093377, i = 1.8474°, period 687.05 d |
| Orientation | [`pxform`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/pxform_c.html), [`sxform`](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/sxform_c.html) | 8.6 µs per call |

- JPL's approximate Keplerian elements have nominal longitude errors of 15–600 arcsec over 1800–2050 (Saturn 600″, Jupiter 400″) and are "not intended to represent any sort of mean" — [JPL approximate positions](https://ssd.jpl.nasa.gov/planets/approx_pos.html)

### Inferences
- Osculating elements are exact only at their epoch, so a fixed ellipse drifts from the true path (most visibly for the Moon). Draw each path by sampling the ephemeris over one period around the current time, relative to the parent, and refresh as time advances. Use an `oscltx` ellipse, labelled approximate, only where coverage is shorter than one period (for example Pluto's 248 years inside de442s's 300).
- A 32-bit float carries 24 significant bits: at Neptune's distance (about 4.5×10⁹ km) its spacing is several hundred kilometres. Keep 64-bit positions on the CPU, request states relative to the parent body directly from SPICE, and subtract the camera position in 64-bit before handing 32-bit values to the GPU. JavaScript numbers are 64-bit, so the browser can interpolate without loss.
- Eclipse searches are fast enough to run on demand per year and cache.

### Gaps
- Illumination and surface-point routines were not exercised; topocentric eclipse circumstances need an observer site and ITRF93.

## 9. Recommended design and main risks

### Takeaway
Run one local Python "astronomy service" that owns SpiceyPy and a checksummed kernel manifest, serves parent-relative sampled states, orientations and events in TDB/J2000, and treats Horizons/SBDB as cached online extras; ship the 118.5 MB Core set by default and add moon excerpts on demand.

### Cited Findings
- All supporting facts are cited in sections 1–8; this section is synthesis.

### Inferences
**Recommended design**
1. **Engine**: SpiceyPy (ctypes API) in a single dedicated worker; all requests queued to it. Skyfield or jplephem only as a test-time cross-check.
2. **Data**: `kernels/` folder with one generated meta-kernel and `manifest.json` (name, bytes, SHA-256, NAIF MD5, URL, date, coverage, excerpt recipe). Default = Core set. "Add moons" action runs a date-range excerpt (1950–2050 by default) of jup365, sat441, ura184_part-3, nep097 and plu060, then records the result.
3. **Service outputs**: body list with coverage; batches of position and velocity relative to each body's parent at chosen knots (denser for fast moons); orientation quaternions from `pxform`; events (eclipses, seasons, sub-solar points, local solar time); every payload tagged with frame, time scale, aberration flag and manifest hash.
4. **Browser**: Hermite interpolation in 64-bit, compose parent chains, camera-relative conversion for the GPU; never computes ephemerides itself.
5. **Time**: TDB seconds past J2000 internally; anchored variable-rate clock; UTC via SPICE for display; the time control limited by the coverage table.
6. **Scene semantics**: geometric states for the 3D view; LT+S only in observer read-outs.
7. **Online extras**: serial, cached Horizons/SBDB client inside the service for small bodies and spot-check validation.

**Main risks**

| Risk | Consequence | Mitigation |
|---|---|---|
| Giant-planet moon kernels are 0.1–1.1 GB each | storage exhausted | excerpts; measure real sizes first; keep moons optional |
| CSPICE not thread-safe, global kernel pool | corrupted results under concurrency | single worker and queue |
| aarch64 untested here; ANISE has no aarch64 wheel; NAIF utilities lack Linux ARM builds | install surprises | confirm CPU early; depend only on SpiceyPy, numpy, jplephem |
| High-precision Earth kernel ends 2027-03-19 and is refreshed twice weekly | Earth orientation fails offline after expiry | also install the 1962–2126 combined kernel; refresh when online; flag accuracy |
| Coverage edges (de442s 1849–2150, mar099s 1995–2050, sat415 and sat480 to 2050) | errors at extreme dates | coverage table; "no data" state; optional de442 full file (119.8 MB) for 1550–2650 |
| UTC regime change on 20 May 2027; UT1−UTC unbounded in practice | wrong assumptions about UT1 | rely on LSK plus binary PCK only |
| Mixed PCKs break Mars orientation; new Mars model files | runtime errors | one generic PCK; controlled load order |
| Moon counts and kernel versions change several times a year | stale catalogue | catalogue generated from kernels; manifest update check |
| Browser SPICE libraries immature | pressure to move computation client-side | keep service authoritative; re-evaluate tspice later |
| SSD API fair-use limits, CORS ban, format changes | blocked or broken online features | serial cached client, version check, graceful offline |
| IAU rotation models accurate to about 0.1°, absent for many small moons | misleading surface orientation | show model source; label assumed synchronous rotation |
| Interpolation error in the browser | silent inaccuracy | automated comparison against direct SPICE in tests |

### Gaps
- None of this was run on the target Chromebook; RAM, storage and CPU architecture remain unknown.
- Excerpt sizes, WebAssembly options and Horizons SPK handling need a short prototype to confirm.
