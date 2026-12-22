# Astrodynamics, trajectory, launch, EDL, surface-vehicle and real-time physics tools for Cortexa (state as of 22 December 2026)

**How to read these notes.** "Cited Findings" are facts I retrieved in this session (22 Dec 2026) from the linked primary source: package registries (PyPI, conda, npm, crates.io, Maven Central), official docs, repository READMEs/licence files, NASA catalogues. "Inferences" are my reasoning or prior knowledge that I did **not** re-verify online; they are labelled. "Gaps" are things I could not verify. Version/date/licence/wheel-platform facts come from the registry's own metadata API for the linked package page. No performance or accuracy figures are mine; any number quoted is the source's own.

Fidelity vocabulary used throughout (from the project brief, Part V §14): L0 visual, L1 simplified physics, L2 numerical engineering simulation, L3 validated analysis.

---

## 1. Mission-analysis and astrodynamics libraries: which is the practical primary engine?

### Takeaway
No single tool covers everything; the practical split is **(a)** a small in-app L1 propagator that Cortexa owns, **(b)** one scriptable Python L2 engine run as a background job — **TudatPy 1.1.0 (BSD-3, conda-only)** is the best functional fit for a whole-solar-system application, with **Orekit via `orekit-jpype` (Apache-2.0, pip + JVM)** as the pip-only fallback — and **(c) NASA GMAT R2026a (Apache-2.0)** run headless as the independent reference for cross-checks. poliastro is archived (Oct 2023) and hapsira has not released since Dec 2023; Nyx is AGPL-3.0 and lamberthub is GPL-3.0, so both are better kept as optional/test-only tools.

### Cited Findings

#### 1.1 Technology records (versions, licences and platform builds read from registries on 22 Dec 2026)

| Tool | Latest version / date | Licence (SPDX) / FOSS | Maintenance | OS & install route | Automation interface | Source |
|---|---|---|---|---|---|---|
| **NASA GMAT** | R2026a; release files dated 2–3 Apr 2026 (previous: R2025a Apr–May 2025; R2022a Jan 2023) | Apache-2.0 / FOSS | Active, roughly annual | Prebuilt: Windows zip; Linux tarballs (built on Ubuntu 22.04 and CentOS 7, tested on Ubuntu 24.04 / RHEL 8); macOS DMG. Not on PyPI or conda-forge | GMAT script language; `GmatConsole` command-line program; bundled `gmatpy` Python API; GUI | [SourceForge R2026a files](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/), [R2026a README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download), [NASA catalogue GSC-19640-1](https://software.nasa.gov/software/GSC-19640-1) |
| **Basilisk** (`bsk`) | 2.13.0, uploaded 22 Dec 2026 (2.12.0: 21 Sep 2026) | ISC / FOSS | Very active (13 PyPI releases since Aug 2025) | `pip install "bsk[all]"`. Wheels: Windows 10/11 x86_64; macOS 11+ **arm64 only**; Linux x86_64 + aarch64. Python ≥3.9,<3.16 | Python (SWIG) scripting of C/C++/Rust modules | [PyPI bsk](https://pypi.org/project/bsk/), [Install docs](https://avslab.github.io/basilisk/Install.html), [LICENSE](https://raw.githubusercontent.com/AVSLab/basilisk/develop/LICENSE) |
| **Orekit** (Java) | 14.0, released 9 Dec 2026 (major release); 13.1.10 on 17 Nov 2026 | Apache-2.0 / FOSS | Very active, formal release votes | Java library on Maven Central | Java API | [Maven Central](https://repo1.maven.org/maven2/org/orekit/orekit/), [forum: Orekit 14.0 released](https://forum.orekit.org/t/orekit-14-0-released/5563) |
| **Orekit Python wrappers** | `orekit-jpype` 13.1.9.1 (4 Dec 2026), pure-Python wheel, needs `jpype1==1.7.1` + a JVM (optional `jdk4py` extra). conda-forge `orekit` (JCC wrapper) 13.1 (25 Apr 2026) for linux-64, osx-64, osx-arm64, win-64 | Apache-2.0 / FOSS | Active, but **still on Orekit 13.1.x** — no 14.0 wrapper yet | pip (JPype) or conda (JCC) | Python calling Java classes | [PyPI orekit-jpype](https://pypi.org/project/orekit-jpype/), [conda-forge orekit](https://anaconda.org/conda-forge/orekit) |
| **Tudat / TudatPy** | TudatPy 1.1.0 (conda files uploaded 22 Oct 2026) | BSD-3-Clause / FOSS | Active (docs banner announces 1.1.0) | **conda only**, channel `tudat-team` + `conda-forge`; builds for linux-64, osx-64, osx-arm64, win-64. Not on PyPI, not on conda-forge | Python API over C++ core | [anaconda tudat-team/tudatpy](https://anaconda.org/tudat-team/tudatpy), [installation docs](https://docs.tudat.space/en/latest/getting-started/installation.html), [LICENSE](https://raw.githubusercontent.com/tudat-team/tudatpy/master/LICENSE) |
| **poliastro** | 0.17.0 (10 Jul 2022); Python ≥3.8,<3.11 | MIT / FOSS | **Archived, read-only since 14 Oct 2023** | pip / conda (old Pythons only) | Python | [PyPI poliastro](https://pypi.org/project/poliastro/), [GitHub repo (archived)](https://github.com/poliastro/poliastro) |
| **hapsira** (poliastro fork) | 0.18.0 (24 Dec 2023) — the only release; pins `matplotlib<3.8` | MIT / FOSS | **Stale** (no release in 3 years) | pip / conda-forge (noarch) | Python | [PyPI hapsira](https://pypi.org/project/hapsira/), [README](https://raw.githubusercontent.com/pleiszenburg/hapsira/main/README.md) |
| **boinor** | 0.20.0 (8 Jun 2026); 5 releases since Jan 2025; requires astropy ≥6.1, numba ≥0.61, numpy ≥2.0.2; Python ≥3.10 | MIT / FOSS | Active, small team | pip (pure Python) | Python | [PyPI boinor](https://pypi.org/project/boinor/), [README](https://raw.githubusercontent.com/boinor/boinor/main/README.md) |
| **Nyx** (`nyx-space`) | 2.6.0 (12 Sep 2026), Rust crate + Python wheels (macOS x86_64/arm64, Linux x86_64, Windows); Python ≥3.11 | **AGPL-3.0-or-later** (plus a "premium" feature dual-licensed for entities over US$1M revenue) / FOSS, strong network copyleft | Active | pip or cargo | Rust API, Python bindings | [PyPI nyx-space](https://pypi.org/project/nyx-space/), [README](https://raw.githubusercontent.com/nyx-space/nyx/master/README.md) |
| **ANISE** | 0.10.6 (PyPI 12 Aug 2026; crates.io 17 Dec 2026); wheels for macOS x86_64/arm64, Linux, Windows | MPL-2.0 / FOSS | Active | pip or cargo | Rust + Python; SPICE-kernel reader/frames | [PyPI anise](https://pypi.org/project/anise/), [README](https://raw.githubusercontent.com/nyx-space/anise/master/README.md) |
| **pykep 3** | 3.1.0 (11 Nov 2026); 3.0.0 on 24 May 2026 after 2.6 in Oct 2020 | MPL-2.0 / FOSS | Active (ESA ACT); v2 no longer maintained | **conda-forge recommended** (linux-64/aarch64, osx-64, osx-arm64, win-64). PyPI wheels are **Linux-only**; depends on `pygmo` and a pinned `heyoka==7.10.1` | Python over C++ (kep3) | [PyPI pykep](https://pypi.org/project/pykep/), [installation docs](https://esa.github.io/pykep/installation.html), [conda-forge pykep](https://anaconda.org/conda-forge/pykep) |
| **lamberthub** | 1.0.0 stable (16 Sep 2024); 2.0.0rc9 pre-release (12 Oct 2026) | **GPL-3.0** / FOSS, copyleft | Low-cadence, single maintainer | pip (numba, numpy, scipy) | Python | [PyPI lamberthub](https://pypi.org/project/lamberthub/), [README](https://raw.githubusercontent.com/jorgepiloto/lamberthub/main/README.md) |
| **python-sgp4** | 2.27 (3 Jul 2026); wheels for Windows, macOS x86_64/arm64, Linux | MIT / FOSS | Active | pip | Python (C++ accelerated) | [PyPI sgp4](https://pypi.org/project/sgp4/) |
| **satellite.js** (SGP4 in JS) | 7.2.0 (11 Nov 2026) | MIT / FOSS | Active | npm | JavaScript/TypeScript | [npm satellite.js](https://www.npmjs.com/package/satellite.js) |
| **NASA 42** | No versioned releases found; source repo | Not verified this session (see Gaps) | Maintained by NASA GSFC author | Build from source with Makefile; Windows via MSYS ("Install-msys.txt") | C program driven by input files; socket IPC interface | [README](https://raw.githubusercontent.com/ericstoneking/42/master/README.md) |
| **Astropy** | 8.0.3 (17 Nov 2026); Python ≥3.11 | BSD-3-Clause / FOSS | Very active | pip / conda, all OS incl. win-arm64 | Python (time scales, frames, units) | [PyPI astropy](https://pypi.org/project/astropy/) |
| **astroquery** (JPL Horizons client) | 0.4.12 (30 Nov 2026) | BSD-3-Clause / FOSS | Active | pip | Python | [PyPI astroquery](https://pypi.org/project/astroquery/) |
| **Skyfield / jplephem / SpiceyPy** | Skyfield 1.55 (7 Aug 2026); jplephem 2.24 (23 Jan 2026); SpiceyPy 8.4.0 (11 Nov 2026, wheels for Windows, macOS x86_64/arm64, Linux) | MIT / FOSS | Active | pip | Python ephemeris access | [skyfield](https://pypi.org/project/skyfield/), [jplephem](https://pypi.org/project/jplephem/), [spiceypy](https://pypi.org/project/spiceypy/) |
| **REBOUND** (n-body) | 5.2.5 (17 Dec 2026); wheels for Windows, macOS x86_64/arm64, Linux | **GPL-3.0-only** / FOSS, copyleft | Very active | pip | Python over C | [PyPI rebound](https://pypi.org/project/rebound/) |
| **heyoka.py** (Taylor integrator) | 7.15.0 (3 Dec 2026); PyPI wheels Linux-only, conda-forge all OS | MPL-2.0 / FOSS | Active | conda (pip on Linux) | Python over C++/LLVM | [PyPI heyoka](https://pypi.org/project/heyoka/), [conda-forge heyoka.py](https://anaconda.org/conda-forge/heyoka.py) |
| Other modern Python libs seen | `brahe` 1.10.0 (4 Dec 2026, MIT); `satkit` 0.25.0 (6 Dec 2026, MIT OR Apache-2.0) — both with Windows/macOS-arm64/Linux wheels | permissive / FOSS | Active | pip | Python over Rust | [brahe](https://pypi.org/project/brahe/), [satkit](https://pypi.org/project/satkit/) |

#### 1.2 GMAT specifics
- GMAT describes itself as "a software system for space mission design, navigation, and optimization applicable to missions anywhere in the solar system", with "high-fidelity space system models, optimization and targeting, built-in scripting", driven "from a fully featured, interactive GUI or from a custom script language"; used as a design tool for ARTEMIS, LCROSS and LRO and operationally for ACE, SDO, SOHO, TESS and WIND. — [R2026a README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download)
- Licence text in the R2026a README is Apache License 2.0; NASA's catalogue lists the release type as "Open Source" for Windows, Linux, macOS. — [README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download); [NASA catalogue](https://software.nasa.gov/software/GSC-19640-1)
- Headless running: the README documents a `GmatConsole` command-line program in the `bin` folder on Windows, Linux and macOS. The GUI on Linux and macOS is labelled **Beta** (`GMAT_Beta`, `GMAT-R2026a_Beta.app`). — [README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download)
- macOS: the README says R2026a "is provided as a universal DMG file and is compatible with macOS 14.5 (Sonoma) and above on Intel or Apple Silicon Macs"; **conflict:** the file itself is named `gmat-mac-x64-R2026a-signed.dmg`. — [README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download); contradicted in naming by [file listing](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/). The previous release was Apple-Silicon-only (Intel Macs could not open R2025a), and R2026a is the first notarised macOS build (both from search summaries of these pages, not opened directly). — [Mac R2025a installation guidance](https://gmat.atlassian.net/wiki/spaces/GW/pages/2921332741/Mac+R2025a+Installation+Guidance); [gmat-info mailing list](https://www.mail-archive.com/gmat-info@lists.sourceforge.net/msg00012.html)
- Python API: R2025a "updated [the API] to provide support for commands" and bundled an API Cookbook. — [R2025a announcement](https://gmat.atlassian.net/wiki/spaces/GW/blog/2025/05/16/2962227204/Announcing+GMAT+R2025a+Release)
- A third-party wrapper, `gmat-run` 0.6.0 (22 May 2026, MIT), loads a `.script`, lets Python set fields (`mission["Sat.SMA"] = 7000`), runs it and returns reports as pandas DataFrames; it targets R2026a as primary and tests on Ubuntu, Windows and macOS. — [gmat-run getting started](https://astro-tools.github.io/gmat-run/getting-started/); [PyPI gmat-run](https://pypi.org/project/gmat-run/)
- `gmatpy` constraints reported by that project: it "cannot be cleanly reinitialised once it has been loaded into a Python interpreter" (one GMAT install per process); R2026a ships `gmatpy` builds for **Python 3.10, 3.11 and 3.12 only**; there is no built-in wall-clock timeout. — [gmat-run known limitations](https://astro-tools.github.io/gmat-run/known-limitations/)
- Optimal control (CSALT / EMTG plugins) "requires additional installation steps". — [README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download)
- Bundled models named in the README credits include JPL SPICE, MSISE-90 and NRLMSISE-00 density models and IRI-2007. — [README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download)

#### 1.3 Basilisk specifics
- Positioning: "faster-than realtime spacecraft simulations, including repeatable Monte-Carlo simulation options, as well as … real-time options for hardware-in-the-loop"; used for "developing new guidance, estimation and control solutions" and "supporting flight software development". — [Basilisk docs home](https://avslab.github.io/basilisk/)
- Documented simulation modules include spherical-harmonics and polyhedral gravity, exponential / MSIS / tabular atmospheres, drag and faceted drag effectors, radiation pressure and faceted SRP, reaction wheels, thrusters, fuel tank and fuel slosh, gravity gradient, eclipse, SPICE interface and adaptive Runge–Kutta integrators. — [Basilisk docs search index](https://avslab.github.io/basilisk/searchindex.js)
- Prebuilt wheels cannot be extended in place with legacy external C++ modules; that needs a source build. No wheel exists for Intel macOS. — [Install docs](https://avslab.github.io/basilisk/Install.html)
- Its 3-D viewer, Vizard, is a separate Unity-based program. — [Basilisk docs home](https://avslab.github.io/basilisk/)

#### 1.4 Tudat specifics
- "Installation is supported exclusively through the use of a conda package manager". — [Tudat installation](https://docs.tudat.space/en/latest/getting-started/installation.html)
- Scope: "ranging from the study of reentry dynamic to interplanetary missions"; C++ core exposed to Python. — [Tudat docs home](https://docs.tudat.space/en/latest/)
- Acceleration settings in the API include point-mass, spherical-harmonic, polyhedron and ring gravity, aerodynamic, radiation pressure, relativistic corrections, empirical and custom accelerations, quasi-impulsive shots and `thrust_from_engine(s)`. — [TudatPy API: acceleration](https://py.api.tudat.space/en/latest/dynamics/propagation_setup/acceleration.html)
- Preliminary mission-design tools listed in the docs: Lambert targeters, patched-conic multiple gravity assists, shape-based low-thrust models. — [Tudat Space docs](https://tudat-space.readthedocs.io)

#### 1.5 Other tools
- Nyx's README states "any software that incorporates, links to, or depends on Nyx must also be released under the AGPLv3 license" and that Nyx contributed to Firefly Blue Ghost 1 and CAPSTONE. — [Nyx README](https://raw.githubusercontent.com/nyx-space/nyx/master/README.md)
- pykep's core: "multiple revolutions Lambert's problem, low-thrust problems, multiple asteroid rendezvous problems", with SPICE, SGP4 and heyoka Taylor integration support; used for GTOC competitions and preliminary analysis of HERA and M-ARGO. — [pykep docs](https://esa.github.io/pykep/)
- NASA 42 models "multi-body spacecraft attitude dynamics (rigid and/or flexible)", two- and three-body orbits "anywhere in the solar system", multiple spacecraft, and "inter-spacecraft and spacecraft-surface contact forces [that] support landers, rovers"; its "primary purpose is to support design and validation of attitude control systems". — [42 README](https://raw.githubusercontent.com/ericstoneking/42/master/README.md)
- JEOD (JSC Engineering Orbital Dynamics) is designed to work inside NASA's Trick simulation framework. — [JEOD README](https://raw.githubusercontent.com/nasa/jeod/main/README.md); [Trick README](https://raw.githubusercontent.com/nasa/trick/master/README.md)

### Inferences
- **Recommended primary L2 engine: TudatPy**, because its documented scope (multi-body environments, aerodynamics, thrust, re-entry, Lambert/MGA) matches a whole-solar-system app that also wants Mars/Moon/entry cases, its licence is permissive, and it is Python-native. Its cost is the conda-only install: Cortexa must ship or create a managed conda/micromamba environment for the solver worker. That cost is acceptable because solvers already run as background jobs outside the UI process.
- **Fallback primary: Orekit via `orekit-jpype`**, the only heavyweight engine installable with pip alone on all three OSes (pure-Python wheel plus a JVM). Trade-offs: Java-style verbose API, wrapper lags the Java release (13.1.x vs 14.0), and (prior knowledge, not re-verified) its atmosphere/drag models are Earth-centred, so Mars/Moon work needs more custom code.
- **GMAT is best used as the reference, not the embedded engine.** It is not pip/conda installable, `gmatpy` binds one install per process and only Python 3.10–3.12, and the non-Windows GUI is beta. Driving it as a subprocess (`GmatConsole` with a generated `.script`, or `gmat-run` in a throw-away worker process) fits these constraints and gives an independent second answer for L3 evidence.
- **Basilisk should be added only when attitude dynamics/GN&C is in scope**; it is the easiest to install (pip) but is spacecraft-simulation-centric rather than a transfer-design tool.
- **Run every engine in its own isolated environment and process** with file/JSON exchange. Pins collide otherwise: pykep pins `heyoka==7.10.1`, orekit-jpype pins `jpype1==1.7.1` (JPype latest is 1.8.1), Basilisk caps numpy/pandas, gmatpy needs Python ≤3.12 while AMAT needs ≥3.12. Python **3.12** is the only minor version that satisfies both gmatpy R2026a and AMAT in one interpreter.
- boinor appears to continue the poliastro/hapsira lineage (same description, dependency set and 0.18+ numbering); I did not capture an explicit statement of that lineage. It is a reasonable pure-Python helper for two-body work, but a small-team project is a risk as a foundation.
- For the first prototype, two-body/Lambert/patched-conic maths is small enough to implement and unit-test inside Cortexa, using the libraries above only as test oracles. This avoids binding the prototype to any external engine.

### Gaps
- GMAT R2026a release notes and the official API User's Guide were not readable online (they ship inside the package at `docs/GMAT_API_OC_HTML/index.html` per a search snippet of the GMAT wiki); exact `GmatConsole` flags were not verified from an official R2026a page. An older mirror describes `--minimize --exit` options for the GUI binary ([documentation.help mirror](https://documentation.help/gmat/CommandLine.html), not opened: HTTP 403).
- A December 2025 gmat-users mailing-list post reportedly could not produce a ReportFile through the Python API ([gmat-users archive](https://sourceforge.net/p/gmat/mailman/gmat-users), search snippet only). Unverified whether R2026a fixed it.
- Whether the R2026a macOS DMG is truly universal (README) or Intel-only under Rosetta (file name) needs a test on an Apple Silicon Mac.
- NASA 42 and Trick/JEOD licences were not verified (I recall NASA Open Source Agreement 1.3, which is not GPL-compatible; unconfirmed).
- No official minimum hardware requirements were found for any of these tools.
- An older Tudat docs page reportedly calls the Windows install "unstable" (search snippet of [tudat-space.readthedocs.io](https://tudat-space.readthedocs.io/en/stable/_src_getting_started/installation.html)); current docs did not show that wording in the part I read. Needs a Windows 11 install test.
- Orekit feature list could not be fetched (orekit.org and its GitLab are behind a JavaScript bot check).

---

## 2. Progressive capabilities: which tools verify which, and which reference cases exist

### Takeaway
Every capability on the list has at least two independent open tools plus a published reference, so each Cortexa calculation can be checked against something external. The most useful ready-made references are the NASA NESC 6-DOF check-cases (including orbital cases), GMAT's V&V paper, Basilisk's reproducible GMAT/Orekit comparison, Vallado's published routines and SGP4 test set, and JPL Horizons vectors.

### Cited Findings
- **NESC check-cases:** NASA/TM-2015-218675 (Murri, Jackson, Shelton, Jan 2015) compared seven simulation tools on atmospheric and exo-atmospheric (orbital) cases; the NESC Academy page hosts downloadable data including an orbital check-case bundle and "orbital case 02: ISS orbit propagation". — [NTRS 20150001263](https://ntrs.nasa.gov/citations/20150001263); [Vol. II appendices](https://ntrs.nasa.gov/citations/20150001264); [NESC flightsim page](https://nescacademy.nasa.gov/flightsim/2015)
- **GMAT V&V:** "Verification and Validation of the General Mission Analysis Tool (GMAT)" (Hughes, Qureshi, Cooley, Parker, Grubb; AIAA/AAS 2014) describes the test programme and comparison against independent tools for R2013a. — [NTRS 20140017798](https://ntrs.nasa.gov/citations/20140017798)
- **Basilisk vs GMAT vs Orekit:** Basilisk publishes an "Accuracy Comparison with GMAT and Orekit" produced with **Orekit 13.1 and GMAT R2026a**, with scripts and case definitions (`benchmarks/accuracyComparison`, `cases.json`); it warns it is "a rough comparison", hand-generated, and "not a ranking of the tools". — [Basilisk accuracy comparison](https://avslab.github.io/basilisk/Support/User/accuracyComparison.html)
- **LuPNT cross-validation** against Orekit v13.1 and GMAT R2022a reports Kepler-propagation differences and gravity-field-choice effects for LEO and MEO/HEO cases. — [LuPNT cross-validation](https://stanford-navlab.github.io/LuPNT/pages/cross_validation.html)
- **Student comparison study:** ISAE-SUPAERO report comparing poliastro and TudatPy with CelestLab and GMAT (2022). — [Zenodo 6797323](https://zenodo.org/records/6797323)
- **Open Space Toolkit** publishes cross-platform validation notebooks against GMAT/Orekit for mission-sequence scenarios. — [OSTk validation notebook](https://open-space-collective.github.io/open-space-toolkit-astrodynamics/_build/html/_notebooks/OSTk%20Cross%20Platform%20Validation%20%28Mission%20Sequence%20Scenario%201%29.html)
- **Vallado's routines** from *Fundamentals of Astrodynamics and Applications* are now on GitHub under **AGPL-3.0** (the C++ SGP4 code from AIAA 2006-6753 keeps unrestricted terms); a Python port `valladopy` 0.5.0 (14 Dec 2026) is also AGPL-3.0. — [CelesTrak repo README](https://raw.githubusercontent.com/CelesTrak/fundamentals-of-astrodynamics/main/README.md); [PyPI valladopy](https://pypi.org/project/valladopy/)
- **JPL Horizons API** v1.3 (June 2025) returns state vectors/ephemerides via `https://ssd.jpl.nasa.gov/api/horizons.api`. — [Horizons API docs](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- **Nyx** states its propagators are validated against GMAT. — [Nyx VALIDATION.md (v1.0.0-beta.1)](https://docs.rs/crate/nyx-space/1.0.0-beta.1/source/VALIDATION.md)
- **Dymos worked examples** usable as reference problems: SSTO Earth launch, SSTO lunar ascent (linear-tangent and polynomial controls), two-burn orbit raise (finite burn), Space Shuttle re-entry. — [Dymos docs](https://openmdao.github.io/dymos/)

### Inferences
Capability-to-tool map (tool capabilities marked † are from prior knowledge, not re-verified this session):

| Capability | In-app L1 (Cortexa-owned) | L2 engine | Independent cross-check | Published reference |
|---|---|---|---|---|
| Two-body propagation, orbital elements | Yes (Kepler/universal variables) | TudatPy, Orekit† | GMAT, boinor | Vallado / Curtis / Bate-Mueller-White worked examples; NESC orbital cases |
| Hohmann, bi-elliptic, plane change, delta-v budget | Yes (closed form) | — | GMAT targeting† | Textbook examples |
| Patched conics | Yes | TudatPy MGA | GMAT | Textbook examples; Horizons flyby geometry |
| Lambert targeting, porkchop plots | Yes (own solver) | TudatPy, pykep | lamberthub (GPL, test-only), boinor | Vallado examples; known launch windows vs Horizons planet states |
| n-body gravity | Optional simplified | TudatPy, GMAT | REBOUND (GPL), Basilisk | Horizons vectors for planets/spacecraft |
| Spherical-harmonic gravity | No | TudatPy, Orekit†, GMAT†, Basilisk | Basilisk comparison cases | Basilisk/GMAT/Orekit comparison; LuPNT tables |
| Atmospheric drag | Simplified exponential only | TudatPy, Orekit†, GMAT, Basilisk | cross-engine | Basilisk comparison cases |
| Solar radiation pressure | No | TudatPy, GMAT†, Basilisk, Orekit† | cross-engine | Basilisk comparison cases |
| Impulsive burns | Yes | all | GMAT | Textbook examples |
| Finite burns, propellant accounting | Simplified (rocket equation + constant thrust) | TudatPy (thrust + mass), GMAT†, Dymos | cross-engine | Dymos two-burn orbit raise |
| Orbit insertion, rendezvous | Simplified (CW equations) | GMAT†, TudatPy | 42, Basilisk | Textbook CW examples |
| Attitude dynamics | No (L0 pointing only) | Basilisk; later 42 | Orekit attitude laws† | Basilisk unit-test reports† |
| TLE-based Earth satellites | satellite.js / sgp4 | — | Skyfield | SGP4 verification TLE set (AIAA 2006-6753) |

- Numbers from Vallado/Curtis/BMW examples can be used as test vectors; the AGPL applies to Vallado's *code*, so copy the published input/output values, not the source.
- Historical missions make good end-to-end checks: fetch a spacecraft's Horizons state at epoch, propagate with the L2 engine, compare to Horizons later. Divergence is expected where the real mission manoeuvred; the test must document that.

### Gaps
- I did not open the GMAT V&V paper's result tables, the NESC volumes, or the textbooks, so no specific numerical tolerances from them are recorded here.
- GMAT is said to ship sample missions (implied by the gmat-run example "Load, run, and plot a stock GMAT sample"); I did not list them. Whether GMAT's internal acceptance-test suite is publicly downloadable was not confirmed.
- No single published benchmark comparing GMAT, Orekit and Tudat together was found.
- Textbooks (Vallado; Curtis; Bate, Mueller and White) were not accessed online; they are bibliographic references only.

---

## 3. Launch and ascent

### Takeaway
No open tool is a turnkey orbital launch-vehicle simulator for Earth, Mars and Moon. The realistic route is a Cortexa-owned 3-DOF point-mass ascent model (L1, clearly labelled), with **Dymos 1.16.0** for optimised ascent (L2) and **RocketPy 1.14.0** for 6-DOF sounding-rocket-class atmospheric flight; OpenRocket is a GUI cross-check for model rockets only.

### Cited Findings
- **RocketPy** 1.14.0 (2 Dec 2026), MIT, pure Python (numpy, scipy, matplotlib, netCDF4), Python ≥3.10; conda-forge also has 1.14.0. — [PyPI rocketpy](https://pypi.org/project/rocketpy/); [LICENSE](https://raw.githubusercontent.com/RocketPy-Team/RocketPy/master/LICENSE)
- RocketPy features: nonlinear 6-DOF with variable mass, LSODA integration, ISA atmosphere plus custom profiles, soundings and forecasts, solid/hybrid/liquid motors, Monte Carlo dispersion, multi-stage rockets and control laws; it describes itself as a tool for "high-power rocket trajectory simulation". — [RocketPy README](https://raw.githubusercontent.com/RocketPy-Team/RocketPy/master/README.md)
- RocketPy's own validation table (two student rockets, apogees of about 461 m and 1,310 m): apogee error 0.45 % and −0.75 %; maximum velocity error −4.24 % and 2.31 %. — [RocketPy README](https://raw.githubusercontent.com/RocketPy-Team/RocketPy/master/README.md)
- RocketPy docs also contain a 3-DOF simulation mode with a "Limitations and Warnings" section. — [RocketPy 3-DOF docs](https://docs.rocketpy.org/en/latest/user/three_dof_simulation.html)
- **OpenRocket:** latest stable line is 24.12; 26.11.beta.01 was released 18 Nov 2026 (new 3-D engine); GPL-3.0; Java-based, cross-platform; supports staging and clustering. Python scripting exists through `orhelper` 0.2.1 (18 Nov 2026, GPL-2.0-only). — [OpenRocket release notes](https://raw.githubusercontent.com/openrocket/openrocket/unstable/ReleaseNotes.md); [README](https://raw.githubusercontent.com/openrocket/openrocket/unstable/README.md); [PyPI orhelper](https://pypi.org/project/orhelper/)
- **OpenMDAO** 3.46.0 (16 Dec 2026) and **Dymos** 1.16.0 (30 Oct 2026), both Apache-2.0 and pure Python (`pip install dymos`; Python ≥3.11). conda-forge Dymos lags at 1.14.0. — [PyPI openmdao](https://pypi.org/project/openmdao/); [PyPI dymos](https://pypi.org/project/dymos/); [conda-forge dymos](https://anaconda.org/conda-forge/dymos)
- Dymos is "a library for optimal control of dynamic multidisciplinary systems" using Gauss-Lobatto collocation, Radau pseudospectral and shooting; examples include SSTO Earth launch, SSTO lunar ascent, two-burn orbit raise, shuttle re-entry and a water rocket. — [Dymos docs](https://openmdao.github.io/dymos/)
- Dymos works "out-of-the-box" with OpenMDAO's SciPy driver for simple problems; `pyoptsparse` (IPOPT/SNOPT access) is "recommended" for harder ones. pyoptsparse 2.17.3 is on conda-forge for all three OSes (LGPL-3.0-only). — [Dymos installation](https://openmdao.github.io/dymos/installation.html); [conda-forge pyoptsparse](https://anaconda.org/conda-forge/pyoptsparse)
- **JSBSim** 1.3.3 (LGPL-2.1+) is an open 6-DOF flight-dynamics library with Python wheels for Windows, macOS universal2 and Linux. — [PyPI jsbsim](https://pypi.org/project/jsbsim/)
- **Public vehicle data for sanity checks:** SpaceX publishes the Falcon User's Guide as a PDF (May 2025 edition URL returns a PDF); NASA's "Apollo by the Numbers: A Statistical Reference" is on NTRS. — [Falcon User's Guide PDF](https://www.spacex.com/assets/media/falcon-users-guide-2025-05-09.pdf); [NTRS 20010008244](https://ntrs.nasa.gov/citations/20010008244)

### Inferences
- RocketPy and OpenRocket target sub-orbital hobby/sounding rockets with Earth atmosphere data; neither should be presented as an orbital launch-vehicle trajectory tool. Use them only for that vehicle class.
- A Cortexa L1 ascent model is tractable: planar or 3-DOF point mass over a rotating sphere, gravity turn after pitch-over, thrust and Isp interpolated between sea-level and vacuum values using ambient pressure, drag from a Cd-versus-Mach table, staging events, dynamic-pressure tracking (max-Q), integrated with SciPy `solve_ivp` and event detection. It must be labelled "simplified 3-DOF, no guidance optimisation, no winds, no structural limits".
- Scope by body: **Moon** is the easiest honest case (vacuum; Dymos has a lunar SSTO example). **Mars** needs only a different gravity, radius, rotation and a thin-atmosphere table. **Earth** needs the standard atmosphere and is the most drag- and max-Q-sensitive.
- Dymos is the L2 step: it turns "does this vehicle reach orbit and with what payload" into an optimal-control problem. It needs careful problem scaling, so wrap it in fixed templates rather than exposing raw settings to the user.
- Sanity checks against real vehicles should compare coarse quantities (burn-out velocity, staging time, max-Q time/altitude, payload to LEO) using public user-guide numbers, and report differences as "simplified model versus published figure", never as validation.

### Gaps
- I did not open the Falcon User's Guide or Apollo by the Numbers, so I cannot list which stage masses, thrust, Isp or trajectory events each actually tabulates. Saturn V flight evaluation reports exist on NTRS by prior knowledge but my search did not return their record IDs.
- Whether RocketPy supports non-Earth bodies or flight to orbital velocity was not verified.
- Other open ascent tools (e.g. NASA's OTIS/POST2) are not openly downloadable to my knowledge; not re-verified.
- No verified public source for detailed aerodynamic coefficient tables of real launch vehicles was found.

---

## 4. Propulsion performance inputs and their link to trajectory tools

### Takeaway
Start with the rocket equation and user-entered Isp/thrust; add NASA's own re-implemented **CEA 3.3.4 (Apache-2.0, pip wheels for all three OSes)** to compute Isp and nozzle performance from propellant choice. RocketCEA (GPL-3.0, Fortran build) is no longer the best route; Cantera 3.2.0 (BSD-3-Clause) is for general chemistry later.

### Cited Findings
- NASA published a "complete re-implementation of the original CEA software" (initial development supported by NESC) under Apache-2.0; PyPI package `cea` first appeared 20 Feb 2026 (3.0.0) and is at 3.3.4 (28 Aug 2026) with wheels for macOS arm64 (14+), macOS x86_64 (15+), Linux x86_64 and Windows x86_64; depends only on numpy ≥2; Python ≥3.11. — [nasa/cea README](https://raw.githubusercontent.com/nasa/cea/main/README.md); [PyPI cea](https://pypi.org/project/cea/)
- CEA applications include "estimation of theoretical rocket performance"; the thermodynamic database has over 2,000 species. — [nasa/cea README](https://raw.githubusercontent.com/nasa/cea/main/README.md)
- **RocketCEA** 1.2.3 (19 Jan 2026), GPL-3.0; PyPI offers a source distribution and a Windows x86_64 wheel only. — [PyPI rocketcea](https://pypi.org/project/rocketcea/)
- A community package `pycea` is marked "DEPRECATED — replaced by the official nasa/cea package". — [PyPI pycea](https://pypi.org/project/pycea/)
- **Cantera** 3.2.0 (18 Nov 2025), BSD-3-Clause, wheels for Windows, macOS x86_64/arm64 and Linux; Python ≥3.10,<3.15. — [PyPI cantera](https://pypi.org/project/cantera/)

### Inferences
- Data flow: the user picks a propellant pair, mixture ratio, chamber pressure and nozzle area ratio; CEA returns vacuum and sea-level Isp, characteristic velocity and thrust coefficient; Cortexa stores these in an engine record (thrust, Isp versus ambient pressure, mass flow); the ascent or transfer model reads the engine record. Trajectory tools consume the engine record, never CEA directly, so CEA stays optional.
- CEA gives ideal equilibrium/frozen performance; real engines deliver less. Cortexa should store an explicit efficiency factor and label CEA outputs "theoretical".
- RocketCEA on macOS/Linux requires a Fortran compiler (prior knowledge), which is a poor fit for a non-programmer's machine; the NASA wheel removes that problem.

### Gaps
- I did not verify the `cea` Python API surface (e.g. whether rocket-problem outputs match legacy CEA2 field names) or its documentation URL.
- No published comparison between the new NASA `cea` package and legacy CEA2/RocketCEA results was located.

---

## 5. Entry, descent and landing; aerodynamic heating

### Takeaway
Open EDL tooling is thin and conceptual-level. **AMAT 2.4.1 (GPL-3.0)** is the only maintained open Python package aimed at entry/aerocapture studies; the industrial tools it names (POST2, DSENDS) are not open. Cortexa should offer a labelled L1 3-DOF ballistic/lifting entry with correlation-based heating, and explicitly defer everything else.

### Cited Findings
- **AMAT** (Aerocapture Mission Analysis Tool) 2.4.1 (24 Oct 2026), GPL-3.0-or-later, pure Python, Python ≥3.12. — [PyPI amat](https://pypi.org/project/amat/)
- AMAT is for "rapid conceptual design of aerocapture and atmospheric Entry, Descent, and Landing (EDL) missions", with atmosphere models, aeroheating models and an interplanetary trajectory database, for "all atmosphere-bearing Solar System destinations"; it positions higher-fidelity tools such as POST2 and DSENDS as "most often not required" for conceptual studies. — [AMAT about page](https://amat.readthedocs.io/en/stable/about.html)
- AMAT has a peer-reviewed software paper. — [JOSS 10.21105/joss.03710](https://joss.theoj.org/papers/10.21105/joss.03710)
- NASA's GRAM Suite (planetary atmospheres used for EDL work) is a "General Public Release" obtained via "Request Software", not an open download (see §9). — [NASA catalogue MFS-33888-1](https://software.nasa.gov/software/MFS-33888-1)
- Tudat's stated scope includes "the study of reentry dynamic". — [Tudat docs home](https://docs.tudat.space/en/latest/)
- Dymos includes a Space Shuttle re-entry optimal-control example. — [Dymos docs](https://openmdao.github.io/dymos/)

### Inferences
- L1 entry model Cortexa can own: 3-DOF point mass with ballistic coefficient and optional L/D, exponential or tabulated atmosphere, outputs of peak deceleration, peak dynamic pressure, and stagnation-point convective heat rate from an engineering correlation (Sutton–Graves type) with integrated heat load. Check against closed-form Allen–Eggers ballistic-entry results and against AMAT/Tudat for the same inputs.
- **Explicitly defer:** CFD aerothermodynamics, radiative heating, ablation/thermal-protection sizing, parachute inflation and multibody descent, 6-DOF entry stability, guidance (bank-angle, powered-descent), rarefied-flow (DSMC) regimes, and landing-site dispersion Monte Carlo. Results in these areas must not be implied by an L1 model.
- "Atmospheric probe descending into Jupiter" (brief §20) is an L1-only scenario for a long time: entry speeds there make radiative heating dominant, which correlation-level models do not capture.

### Gaps
- Which heating correlations AMAT implements, and whether its dynamics are planar 3-DOF, were not stated on the pages I read.
- I found no maintained open-source tool for parachute/descent multibody dynamics or TPS sizing suitable for this project; open ablation and thermochemistry codes exist by prior knowledge (e.g. PATO, Mutation++) but were not verified and are research-grade.
- No open validation dataset for EDL (e.g. reconstructed Mars entry trajectories) was located in this session.

---

## 6. Surface vehicles and rovers

### Takeaway
**Project Chrono 10.0.0 (BSD-3-Clause) with PyChrono from conda-forge** is the one open tool with deformable-terrain (terramechanics) models and ready-made Viper and Curiosity rover models; **MuJoCo 4.2.0 (Apache-2.0, pip)** is the easier rigid-body option without soil mechanics. Both run as Python background jobs.

### Cited Findings
- **Chrono** release 10.0.0 is dated 27 Mar 2026 (9.0.1: 3 Jul 2024); the README describes it as "distributed under a permissive BSD license". — [Chrono CHANGELOG](https://raw.githubusercontent.com/projectchrono/chrono/main/CHANGELOG.md); [Chrono README](https://raw.githubusercontent.com/projectchrono/chrono/main/README.md)
- **PyChrono** 10.0.0 is on conda-forge (2 Apr 2026, BSD-3-Clause) for linux-64, linux-aarch64, osx-64, osx-arm64 and win-64; the `projectchrono` channel carries 11.0.0 development builds. — [conda-forge pychrono](https://anaconda.org/conda-forge/pychrono); [projectchrono channel](https://anaconda.org/projectchrono/pychrono)
- PyChrono caveats from its own docs: "Python is slower than C++" and "the Chrono Python module does not cover all the features of the C++ API". — [PyChrono introduction](https://api.projectchrono.org/pychrono_introduction.html)
- Chrono::Vehicle terrain models: flat, rigid, CRG, **SCM (Soil Contact Model)**, granular DEM, FEA, and **CRM** (SPH-based continuum). SCM represents terrain as "an implicit regular Cartesian grid whose deformation is achieved via vertical deflection of its nodes" and "allows computing vehicle-terrain contact forces in close to real-time". Deformable terrain works only with rigid or FEA tyres and tracked vehicles, not with handling tyre models. — [Chrono terrain models](https://api.projectchrono.org/vehicle_terrain.html)
- Chrono's API documentation has robot-model groups for **Viper** and **Curiosity**. — [Viper model](https://api.projectchrono.org/group__robot__models__viper.html); [Curiosity model](https://api.projectchrono.org/group__robot__models__curiosity.html)
- Chrono was used on NASA-sponsored VIPER rover work, with simulations compared against tests at NASA Glenn's SLOPE lab. — [UW–Madison engineering news](https://engineering.wisc.edu/news/robotic-space-rovers-keep-getting-stuck-uw-engineers-have-figured-out-why)
- Chrono::CRM is presented as a fast, scalable rover–terrain simulator (Oct 2025). — [SBEL news](https://sbel.wisc.edu/2025/10/04/sbel-researchers-develop-chronocrm-simulator-for-fast-and-scalable-rover-terrain-interaction/); [arXiv 2507.05643](https://arxiv.org/abs/2507.05643)
- **MuJoCo** 4.2.0 (16 Dec 2026; 4.0.0 on 6 Nov 2026), Apache-2.0, `pip install mujoco`, Python ≥3.11; binary wheels (`mujoco-core`) for Windows x86_64, macOS arm64, Linux x86_64/aarch64. conda-forge is behind at 3.17.0. — [PyPI mujoco](https://pypi.org/project/mujoco/); [MuJoCo changelog](https://mujoco.readthedocs.io/en/latest/changelog.html); [conda-forge mujoco-python](https://anaconda.org/conda-forge/mujoco-python)
- An npm package `@mujoco/mujoco` 4.2.0 (Apache-2.0) tracks the same version. — [npm @mujoco/mujoco](https://www.npmjs.com/package/@mujoco/mujoco)
- NASA 42 lists spacecraft-surface contact forces that "support landers, rovers". — [42 README](https://raw.githubusercontent.com/ericstoneking/42/master/README.md)

### Inferences
- SCM is the right first terramechanics model: semi-empirical (Bekker–Wong type, per the search summary of Chrono literature) and near real-time; CRM/DEM are far heavier and should be deferred. Soil parameters for lunar or Martian regolith are uncertain inputs and must be stored with the experiment as assumptions.
- MuJoCo suits mechanism questions (suspension articulation, tipping, wheel torque on rigid ground under 1.62 or 3.71 m/s² gravity) and is simpler to install; it does not model sinkage or slip in loose soil.
- Rover runs are batch jobs producing time histories (position, slip, sinkage, power) that the UI replays; they should not be confused with the in-browser L1 driving sandbox (§7).

### Gaps
- I did not verify which Chrono features (SCM, robot models, CRM) are exposed in the conda-forge PyChrono 10.0.0 build, nor any Python demo names.
- No published lunar-regolith SCM parameter set was located in this session.
- MuJoCo's determinism guarantees and low-gravity contact behaviour were not checked.
- GPU needs: Chrono's README mentions optional GPU back-ends; I found no stated minimum hardware for CPU-only SCM runs.

---

## 7. Real-time interactive physics in the web front end (L1, clearly labelled)

### Takeaway
**Rapier (JS/WASM 0.21.0, Apache-2.0)** and **Jolt (jolt-physics 1.1.2, MIT)** are both maintained and suitable for a labelled local-scale sandbox (rover driving, landing contact, object placement). Neither is suitable for orbital motion: Rapier publishes no double-precision npm build, Jolt says single precision is adequate only within about 5 km of the origin, and Jolt states it "should mainly be used for games or VR simulations". Orbits belong in a separate double-precision propagator.

### Cited Findings
- **Rapier JS:** `@dimforge/rapier3d` 0.21.0 (25 Sep 2026), Apache-2.0, with `-compat`, `-simd` and `-deterministic` package variants. — [npm @dimforge/rapier3d](https://www.npmjs.com/package/@dimforge/rapier3d); [npm rapier3d-deterministic](https://www.npmjs.com/package/@dimforge/rapier3d-deterministic)
- Rapier's docs state the WASM/JS version "is fully cross-platform deterministic" given identical initial conditions and insertion order, and warn that `Math.sin`/`Math.cos` are not cross-platform deterministic inputs. — [Rapier determinism](https://rapier.rs/docs/user_guides/javascript/determinism)
- Double precision exists as Rust crates (`rapier3d-f64` 0.36.1, 10 Oct 2026), but no f64 npm package exists (`@dimforge/rapier3d-f64` returns 404). — [crates.io rapier3d-f64](https://crates.io/crates/rapier3d-f64); [npm registry lookup](https://registry.npmjs.org/@dimforge%2Frapier3d-f64)
- **Jolt:** MIT; "The simulation runs deterministically"; "this library should mainly be used for games or VR simulations"; "an optional double precision mode that allows large worlds". — [Jolt README](https://raw.githubusercontent.com/jrouwe/JoltPhysics/master/README.md)
- Jolt determinism needs identical API call order and identical binary; cross-platform determinism needs the `CROSS_PLATFORM_DETERMINISTIC` build option ("approximately 8% slower"). — [Jolt docs](https://jrouwe.github.io/JoltPhysics/)
- Jolt precision: "If all simulation takes place within roughly 5 km from the origin, floating point precision is accurate enough"; with `JPH_DOUBLE_PRECISION` "all positions will be stored as doubles" and the simulation "runs 5-10% slower". — [Jolt docs](https://jrouwe.github.io/JoltPhysics/)
- **JoltPhysics.js:** npm `jolt-physics` 1.1.2 (21 Nov 2026), MIT, seven flavours (WASM, WASM-compat, asm.js, multithreaded and debug variants). — [npm jolt-physics](https://www.npmjs.com/package/jolt-physics); [JoltPhysics.js README](https://raw.githubusercontent.com/jrouwe/JoltPhysics.js/main/README.md)
- Other web engines by registry status: `cannon-es` 0.20.0 last published 12 Aug 2022 (stale); `ammo.js` npm package last published 2016; `physx-js-webidl` 2.9.1 (24 Oct 2026, MIT); `@mujoco/mujoco` 4.2.0 (Apache-2.0). — [cannon-es](https://www.npmjs.com/package/cannon-es); [ammo.js](https://www.npmjs.com/package/ammo.js); [physx-js-webidl](https://www.npmjs.com/package/physx-js-webidl); [@mujoco/mujoco](https://www.npmjs.com/package/@mujoco/mujoco)

### Inferences
- **Why game physics must stay separate from engineering results:** these engines use single precision (or doubles for positions only), fixed-step low-order integrators, iterative contact solvers tuned for stability and speed, and a single uniform gravity vector. Their own documentation frames them as game engines. They carry no error control, units, or validation evidence, so their outputs are L1 by construction and must never be written into an experiment record as L2/L3 results.
- Orbital-scale coordinates (10⁶–10¹² m) exceed single-precision resolution by many orders of magnitude; even with a floating origin, a game engine cannot represent central-force orbital motion or time-warp correctly. Use a local surface-fixed or vehicle-fixed frame for the rigid-body sandbox and set its gravity vector from the selected body.
- Low gravity is only a parameter change in these engines, but contact tuning (sleep thresholds, restitution, solver iterations) is calibrated for Earth-like scenes; expect retuning. Not verified.
- Choice: Rapier is the lighter integration with a documented cross-platform determinism claim; Jolt offers documented double-precision positions in C++. Either works for L1; pick one, run it in a Web Worker, and tag every frame "Simplified real-time physics — not an engineering result".
- `@mujoco/mujoco` looks like an official WASM build (version-locked to MuJoCo releases) and MuJoCo computes in double precision; it could later give a higher-quality in-browser sandbox. Treat as unverified until tested.

### Gaps
- Whether any JoltPhysics.js npm flavour is compiled with `JPH_DOUBLE_PRECISION` or cross-platform determinism was not found.
- Whether Rapier's default (non-`-deterministic`) npm builds still guarantee cross-platform determinism is unclear: the docs say yes, but a separate `-deterministic` package has existed since March 2025.
- The underlying Jolt C++ version shipped in `jolt-physics` 1.1.2 was not checked.
- No published accuracy study of these engines against analytical mechanics cases was found.

---

## 8. Numerical integration practice and acceptance tests for the in-app propagator

### Takeaway
Use the right integrator for each job: analytic Kepler for on-rails motion and high time-warp, a fixed-step symplectic scheme for interactive conservative n-body, and an adaptive high-order scheme (in the Python engine) whenever drag, thrust or close encounters matter. Acceptance tests should check convergence order, bounded energy and angular-momentum error, reversibility, time-warp invariance and agreement with an independent reference.

### Cited Findings
- REBOUND's IAS15 is an adaptive 15th-order integrator that "chooses its timesteps automatically" and is in most cases "accurate down to machine precision"; it "can handle arbitrary (velocity dependent) forces". — [REBOUND integrators docs](https://rebound.readthedocs.io/en/latest/integrators/); [Rein & Spiegel 2015, arXiv:1409.4779](https://arxiv.org/abs/1409.4779)
- WHFast is "an implementation of the symplectic Wisdom-Holman integrator" using a fixed timestep; it is designed for long-term gravitational simulations. — [REBOUND integrators docs](https://rebound.readthedocs.io/en/latest/integrators/); [Rein & Tamayo 2015, arXiv:1506.01084](https://arxiv.org/abs/1506.01084)
- When forces are non-Hamiltonian the idea of a symplectic integrator "breaks down"; IAS15 is described as the safest default, and MERCURIUS switches from a Kepler splitting to IAS15 during close encounters. — [arXiv:1409.4779](https://arxiv.org/abs/1409.4779); [REBOUNDx paper, arXiv:1908.05634](https://arxiv.org/abs/1908.05634)
- Game-engine determinism requires the same operations in the same order and, across platforms, deterministic maths inputs. — [Rapier determinism](https://rapier.rs/docs/user_guides/javascript/determinism); [Jolt docs](https://jrouwe.github.io/JoltPhysics/)
- Basilisk's comparison notes that results depend on "step sizes that are not equivalent" between tools, so run times and differences are not rankings. — [Basilisk accuracy comparison](https://avslab.github.io/basilisk/Support/User/accuracyComparison.html)

### Inferences
Standard numerical practice (not sourced this session), stated as design guidance:
- **Fixed versus adaptive:** fixed-step symplectic methods (leapfrog/velocity-Verlet, Wisdom–Holman) keep energy error bounded with no long-term trend for conservative problems, but lose that property if the step is changed on the fly or dissipative forces are added. Adaptive Runge–Kutta or IAS15-type methods control local error and handle drag, thrust and close approaches, at the price of slow energy drift set by the tolerance.
- **Time-warp stability:** time-warp must change how many fixed physics steps run per rendered frame, or switch the object to analytic Kepler propagation; it must never enlarge the step beyond a set fraction of the shortest orbital period in the scene. Thrusting or atmospheric flight should cap or disable high warp.
- **Proposed acceptance tests** (thresholds are to be calibrated in the prototype, not asserted here):
  1. *Analytic two-body:* circular and high-eccentricity orbits over many periods against the closed-form Kepler solution; record position error versus time.
  2. *Convergence order:* halve the step and confirm the error falls by the factor expected for the method's order.
  3. *Invariants:* relative energy and angular-momentum error stay bounded (symplectic) or under a stated drift per orbit (adaptive); plot, do not just assert.
  4. *Reversibility:* integrate forward then backward and recover the initial state within tolerance.
  5. *Time-warp invariance:* the same scenario at 1×, 100× and 10,000× warp ends in the same state within tolerance.
  6. *Sphere-of-influence hand-over:* state continuity across patched-conic transitions.
  7. *Independent reference:* same initial state propagated by the L2 engine (TudatPy/Orekit) and by GMAT; and planetary n-body positions against JPL Horizons over a year.
  8. *Reproducibility:* identical inputs give bit-identical outputs on one machine; integrator name, step, tolerance and code version are written into the experiment record.
  9. *Failure classification:* step-size underflow, non-finite state and tolerance failure are reported as numerical errors, distinct from physical outcomes (brief §23).
- JavaScript numbers are IEEE-754 doubles, so an in-browser orbital propagator written in TypeScript (or Rust/WASM with f64) has adequate precision; rendering needs camera-relative coordinates because GPUs use single precision.

### Gaps
- No general numerical-analysis reference (e.g. Hairer, Lubich and Wanner) was fetched; the guidance above rests on the REBOUND papers plus standard practice.
- I did not find published, tool-independent tolerance values suitable for an educational propagator; thresholds must be set empirically.
- REBOUND's per-integrator documentation pages returned HTTP 429 to direct fetch; quotations come from search snippets of that page and from the arXiv papers.

---

## 9. Space-environment hooks (atmospheres, gravity fields, ephemerides)

### Takeaway
Ephemerides and Earth atmosphere/gravity models are openly available through standard Python packages; planetary atmospheres are the weak point because NASA's GRAM Suite is request-only. Cortexa should define one "environment provider" interface and feed every solver from it.

### Cited Findings
- **Ephemerides / SPICE:** SpiceyPy 8.4.0 (MIT) wraps NAIF SPICE with wheels for all three OSes; ANISE (MPL-2.0) is a Rust alternative to the SPICE toolkit with Python wheels; jplephem and Skyfield (MIT) read JPL ephemeris files; astroquery gives Horizons access. — [spiceypy](https://pypi.org/project/spiceypy/); [ANISE README](https://raw.githubusercontent.com/nyx-space/anise/master/README.md); [jplephem](https://pypi.org/project/jplephem/); [astroquery](https://pypi.org/project/astroquery/)
- **JPL Horizons API** (v1.3, June 2025) for state vectors of planets, moons, small bodies and spacecraft. — [Horizons API docs](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- **Earth upper atmosphere:** `pymsis` 0.13.0 (8 Sep 2026, MIT) wraps the NRLMSIS models with wheels for Windows, macOS (15+) and Linux; `nrlmsise00` 0.1.2 is GPLv2 and last released 2023. GMAT bundles MSISE-90 and NRLMSISE-00; Basilisk has exponential, MSIS and tabular atmosphere modules. — [pymsis](https://pypi.org/project/pymsis/); [nrlmsise00](https://pypi.org/project/nrlmsise00/); [GMAT README](https://sourceforge.net/projects/gmat/files/GMAT/GMAT-R2026a/README.txt/download); [Basilisk search index](https://avslab.github.io/basilisk/searchindex.js)
- **Earth standard atmosphere:** `ambiance` 1.3.1 (Apache-2.0, ICAO 1993, last release 2022); `ussa1976` 0.3.4 (MIT, last release 2023); RocketPy defaults to the International Standard Atmosphere (ISO 2533). — [ambiance](https://pypi.org/project/ambiance/); [ussa1976](https://pypi.org/project/ussa1976/); [RocketPy standard atmosphere](https://docs.rocketpy.org/en/latest/user/environment/1-atm-models/standard_atmosphere.html)
- **Planetary atmospheres:** NASA's GRAM Suite 2.2.0 (Earth, Mars, Venus, Jupiter, Titan, Uranus, Neptune) is a "General Public Release" via "Request Software" for Windows, Linux and macOS; it uses SPICE for ephemerides. — [NASA catalogue MFS-33888-1](https://software.nasa.gov/software/MFS-33888-1)
- NASA Glenn publishes a simple analytic Mars atmosphere model derived from Mars Global Surveyor measurements. — [NASA GRC Mars atmosphere model](https://www.grc.nasa.gov/www/k-12/airplane/atmosmrm.html)
- **Gravity fields:** `pyshtools` 4.14.1 (23 Feb 2026, BSD-3-Clause) provides spherical-harmonic tools with wheels for Windows, macOS arm64 and Linux. — [pyshtools](https://pypi.org/project/pyshtools/)
- AMAT ships atmosphere models for atmosphere-bearing destinations (GPL-3.0). — [AMAT about page](https://amat.readthedocs.io/en/stable/about.html)

### Inferences
- A minimal provider interface has four calls: `ephemeris(body, epoch, frame)` returning a state vector; `gravity(body)` returning GM, radius and optional harmonic coefficients; `atmosphere(body, altitude, lat/lon, epoch)` returning density, pressure, temperature and speed of sound; and `rotation(body, epoch)`. Each return value carries its source and fidelity tag (measured / modelled / approximated), as the brief requires.
- Each external engine brings its own environment data (GMAT data files, Tudat resources, Orekit data). For cross-checks to be meaningful, the experiment record must state which ephemeris, gravity field and atmosphere each engine used.
- For Mars at L1, a tabulated or exponential profile with stated uncertainty is honest and sufficient; GRAM can be requested later if the owner wants it.

### Gaps
- GRAM Suite licence terms beyond "General Public Release / Request Software" were not read; turnaround time and redistribution limits are unknown.
- The Mars Climate Database and other non-NASA planetary atmosphere sources were not investigated here.
- Which specific gravity-field coefficient sets (Earth, Moon, Mars) each engine bundles was not verified; this overlaps with the planetary-data research topic.
- Standard file interfaces (CCSDS OEM/OPM ephemeris messages, SPICE kernels) are supported by several of these tools by prior knowledge; not re-verified per tool.

---

## 10. Licensing implications for a private, unpublished application

### Takeaway
For a private, single-user, never-distributed application, GPL and AGPL tools can be used without any obligation to publish Cortexa's source. The constraint is future optionality: linking GPL/AGPL code into Cortexa's own process would force those terms on any later distribution, so copyleft tools should be kept as separate, replaceable processes or test-only dependencies.

### Cited Findings
- "The GPL does not require you to release your modified version, or any part of it. You are free to make modifications and use them privately, without ever releasing them." — [GNU GPL FAQ #GPLRequireSourcePostedPublic](https://www.gnu.org/licenses/gpl-faq.html#GPLRequireSourcePostedPublic)
- Making and running copies without distributing them: the licence requires "Nothing. The GPL does not place any conditions on this activity." — [GNU GPL FAQ #NoDistributionRequirements](https://www.gnu.org/licenses/gpl-faq.html#NoDistributionRequirements)
- "The GPL permits anyone to make a modified version and use it without ever distributing it to others." — [GNU GPL FAQ #UnreleasedMods](https://www.gnu.org/licenses/gpl-faq.html#UnreleasedMods)
- AGPLv3's network clause applies "if the program is expressly designed to accept user requests and send responses over a network". — [GNU GPL FAQ #AGPLv3InteractingRemotely](https://www.gnu.org/licenses/gpl-faq.html#AGPLv3InteractingRemotely)
- Linking a program with a GPL library means the program must be released under a GPL-compatible licence *when released*. — [GNU GPL FAQ #LinkingWithGPL](https://www.gnu.org/licenses/gpl-faq.html#LinkingWithGPL)
- Nyx's author asserts that software that "incorporates, links to, or depends on Nyx must also be released under the AGPLv3". — [Nyx README](https://raw.githubusercontent.com/nyx-space/nyx/master/README.md)
- Licences found for tools in scope: Apache-2.0 (GMAT, Orekit, OpenMDAO, Dymos, NASA CEA, MuJoCo, Rapier); ISC (Basilisk); BSD-3-Clause (Tudat, Chrono, Astropy, Cantera, pyshtools); MIT (RocketPy, sgp4, Skyfield, SpiceyPy, Jolt, boinor, hapsira); MPL-2.0 (pykep, ANISE, heyoka); LGPL (JSBSim 2.1+, pyoptsparse 3.0-only); GPL-3.0 (lamberthub, OpenRocket, REBOUND, RocketCEA, AMAT); GPL-2.0-only (orhelper); AGPL-3.0 (Nyx, Vallado's routines, valladopy). — sources as cited in §§1–9.

### Inferences
- Practical policy: (1) Cortexa's own code and anything it imports in-process should be permissive or weak-copyleft (Apache, BSD, MIT, ISC, MPL, LGPL). (2) GPL/AGPL tools run as separate executables or worker processes exchanging files, or are used only in the development test suite as oracles. (3) Never copy source from AGPL/GPL projects (e.g. Vallado's routines, lamberthub) into Cortexa; re-implement from the published algorithms and use their numbers as test vectors. (4) Record every tool's licence in the Technical Decision Register.
- Because Cortexa is local and single-user, the AGPL network clause is not triggered by a local web UI talking to a local Python process. If Cortexa were ever hosted for others, AGPL components would require offering source to those users.
- MPL-2.0 is file-level copyleft: unmodified use as a library places no obligation on Cortexa's own files.
- This is engineering guidance, not legal advice; a lawyer should be consulted before any distribution.

### Gaps
- Whether process-separated use of an AGPL library truly avoids "combined work" status is contested and untested in court; Nyx's README takes the broad view.
- The NASA Open Source Agreement terms (NASA 42, Trick, JEOD — if that is their licence) were not reviewed.
- Data licences (GRAM, ephemerides, gravity fields, vehicle user guides) are outside this note.

---

## 11. Recommended staged roadmap, operating-system differences and risks

### Takeaway
Build the first prototype on Cortexa-owned, unit-tested two-body and rocket-equation calculations using only pip-installable permissive Python packages, then add one external engine at a time behind a common adapter: TudatPy for L2 propagation and transfer design, GMAT as the reference, then Dymos, CEA, Basilisk, PyChrono/MuJoCo as their features come into scope.

### Cited Findings
Operating-system differences (from registry build lists and official install docs cited in §§1–7):

| Tool | Windows 11 (x86_64) | macOS (Apple Silicon) | Linux (x86_64) |
|---|---|---|---|
| GMAT R2026a | Zip, `GMAT.exe` / `GmatConsole.exe`; may need SmartScreen "Unblock" | DMG, macOS 14.5+, notarised; GUI is beta; universal-vs-x64 naming conflict | Tarballs (Ubuntu 22.04 / CentOS 7 builds); GUI is beta |
| Basilisk `bsk` | pip wheel | pip wheel (arm64 only; no Intel Mac wheel) | pip wheel (x86_64, aarch64) |
| TudatPy | conda (`win-64`) | conda (`osx-arm64`) | conda (`linux-64`) |
| orekit-jpype | pip + JVM | pip + JVM | pip + JVM |
| pykep 3 | conda only | conda only | conda or pip |
| Nyx / ANISE | pip wheels | pip wheels | pip wheels |
| RocketPy, Dymos, OpenMDAO, boinor | pip (pure Python) | pip | pip |
| NASA `cea` | pip wheel | pip wheel (macOS 14+) | pip wheel |
| RocketCEA | pip wheel | source build (Fortran) | source build (Fortran) |
| PyChrono | conda-forge | conda-forge | conda-forge |
| MuJoCo | pip wheel | pip wheel (arm64) | pip wheel |
| REBOUND | pip wheel | pip wheel | pip wheel |
| heyoka.py | conda only | conda only | conda or pip |
| NASA 42 | build under MSYS | build with Makefile | build with Makefile |
| Rapier / Jolt (WASM) | same npm package on all OSes | same | same |

### Inferences
**Stage 0 — first prototype (brief §33: "a simple physical test using a validated calculation").**
- L1 in-app propagator (TypeScript or Rust/WASM, double precision, in a Web Worker): analytic Kepler orbits for bodies and craft; `satellite.js` only if real Earth satellites are shown. Labelled "Simplified two-body model".
- Python job runner with numpy/scipy/astropy and an ephemeris reader (SpiceyPy or jplephem). Cortexa-owned functions for Tsiolkovsky delta-v with staging, Hohmann transfer, orbital period/velocity, and one Lambert solver.
- The "validated calculation": e.g. a staged delta-v budget or Hohmann transfer reproduced against a textbook worked example and against one independent library (boinor or TudatPy) in the test suite; the experiment record stores inputs, code version, reference and difference.
- Out of scope: any external solver in the shipped prototype, n-body, drag, attitude, ascent simulation.

**Stage 1 — numerical mission analysis (L2).** Add TudatPy in a managed conda/micromamba environment as a subprocess worker: n-body, spherical harmonics, drag, SRP, finite burns with mass, Lambert/porkchop and gravity-assist design. Add the acceptance tests of §8. Fallback if conda fails on the user's OS: orekit-jpype.

**Stage 2 — reference verification (toward L3).** Install GMAT R2026a; generate scripts from templates and run via `GmatConsole` or `gmat-run` in a fresh process per job; store GMAT-versus-Tudat differences with each experiment. Add Horizons-based historical trajectory checks and the NESC orbital check-cases.

**Stage 3 — launch and propulsion.** Cortexa-owned 3-DOF ascent (L1) for Moon, then Mars, then Earth; NASA `cea` for engine performance; Dymos for optimised ascent (L2) using its SSTO examples as regression cases; RocketPy only for sounding-rocket-class vehicles.

**Stage 4 — attitude, EDL and surface vehicles.** Basilisk for attitude dynamics; L1 entry with correlation heating checked against AMAT/Tudat; PyChrono (SCM terrain, Viper/Curiosity) or MuJoCo for rover batch runs; Rapier or Jolt for the labelled in-browser sandbox.

**Deferred indefinitely unless justified:** Nyx (AGPL), NASA 42 and Trick/JEOD (source builds), CFD aerothermal, ablation, parachute dynamics, CRM/DEM terrain, optimal-control plugins of GMAT (CSALT/EMTG).

**Risks.**
1. *Installation fragility across OSes* — conda-only (TudatPy, pykep, PyChrono), manual installers (GMAT), JVM (Orekit). Mitigation: one isolated environment per engine, created by a scripted installer; a health-check per engine; engines optional so the app works without them.
2. *Version drift* — Orekit 14.0 is out but wrappers are 13.1.x; MuJoCo jumped to 4.x in Nov 2026 with conda lagging; Basilisk released today. Mitigation: pin exact versions, record solver version in every experiment, upgrade deliberately.
3. *GMAT automation gaps* — single-init `gmatpy`, Python ≤3.12, beta GUI off Windows, anecdotal API reporting issue. Mitigation: subprocess-per-job, script-file route as primary.
4. *False confidence* — agreement between two tools sharing the same inputs is verification, not validation against reality. Mitigation: label cross-checks as "code-to-code comparison", keep fidelity levels visible, state assumptions.
5. *Scope creep in vehicle simulation* — ascent, EDL and terramechanics each hide expert-level modelling. Mitigation: fixed templates with documented limits; explicit deferral list.
6. *Maintainer risk* — boinor, lamberthub, AMAT, gmat-run and JoltPhysics.js depend on very small teams. Mitigation: keep them behind adapters or as test-only tools; own the core maths.
7. *Licence contamination* — accidental in-process import or code copying from GPL/AGPL projects. Mitigation: the policy in §10 plus a dependency-licence check in CI.
8. *Compute load on consumer hardware* — unknown; no vendor figures found. Mitigation: measure in the prototype, enforce job time limits and cancellation.

### Gaps
- None of the installations were actually executed in this session; all platform statements come from registry metadata and official install pages. A three-OS install test of TudatPy, GMAT R2026a, orekit-jpype and PyChrono is the first verification step.
- Run-time performance, memory needs and accuracy of every tool on consumer hardware are unmeasured here; no figures are claimed.
- The user's operating system is unknown; if it is an Intel Mac, Basilisk and MuJoCo have no current prebuilt wheels and GMAT support depends on the unresolved universal-DMG question.
- Whether a micromamba-managed environment can be created silently for a non-programmer on Windows 11 (antivirus, path-length, permissions) is untested.
