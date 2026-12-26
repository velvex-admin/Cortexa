# 16 Sound of rockets; Unreal, Blender and Three.js

Report of a research agent of 26 December 2026, unchanged but for its title and folder names. Only what is marked as read (R, READ) may enter the program, after the page has been opened again.

Marks: **READ** = page or PDF opened. **READ*** = opened through a summarising fetch tool. **SEARCH** = seen only in search results. **CALC** = my arithmetic. **TEST** = I ran it here. "BYU n" = https://physics.byu.edu/docs/publication/n. No file in /home/user/Cortexa was changed.

## Short answers
- **Sound can be calculated.** Thrust, exhaust speed, nozzle diameter, engine count, distance and angle give level and spectrum. For Falcon 9 the calculation agrees with measurement (A2). An open model (SATURN, Apache 2.0) already exists.
- **Synthesis needs almost no storage.** Recordings are best kept for Mars and real launches.
- **Unreal cannot reasonably run on the Chromebook.** The download alone is about ten times the free space.
- **Blender can be used without the owner touching it.** It runs from the command line on another machine and exports glTF files.

## A. Sound

### A1. Formulas

| Quantity | Formula or constant | Source |
|---|---|---|
| Mechanical power | W = ½·F·Ue | SATURN thesis ch. 6, https://scholarsarchive.byu.edu/etd/11034 READ |
| SP-8072 acoustic power | W = 0.005·n·F·Ue (1% of ½FUe; "most probable" 0.5%) | https://ntrs.nasa.gov/api/citations/19710023719/downloads/19710023719.pdf READ |
| Modern efficiency η | 0.33% used in models; Falcon 9 measured 0.30% | BYU 12109, 12208 READ |
| Cluster diameter | Deff = De·√n | SP-8072 READ |
| Strouhal number | Sr = f·Deff/Ue | thesis READ |
| Spectrum peak | SP-8072 Sr≈0.02; Falcon 9 0.010; SLS 0.015 | BYU 12208 READ |
| Relative spectrum L̂(Sr), dB | Sr<0.0036: 8.686·ln Sr+58.6. Up to 0.048: 0.26·(ln Sr)³−15.98·ln Sr−33.88. Above: −8.686·ln Sr−19 | thesis eq. 6.4 READ |
| Maximum level | Lmax = 10log(ηnFUe/2Wref) −10log(4πr²) + 5 dB + 20log(1.9); Wref = 1 pW | BYU 12208 READ |
| Source position in plume | s = 9.85·Sr^−0.21·Deff | thesis READ |
| Loudest angle from plume axis | ≈cos⁻¹√(c₀/Ue); Falcon 9 64° (58–72°), SLS 66° | BYU 12109, 12208 READ |
| Air absorption | ISO 9613-1 equations | https://sengpielaudio.com/AirdampingFormula.htm READ; standard itself not opened |

- **SATURN code:** https://github.com/logmath/saturn READ. MATLAB, Apache 2.0, includes a directivity table. Reported error is about 1 dB near peak radiation within 20 km (SEARCH).
- **Absorption at 15 °C, 70% humidity (CALC):** 125 Hz 0.4 dB/km; 1 kHz 4.1; 4 kHz 27; 8 kHz 95.
- **Do not use ISO absorption alone for rockets.** Over 7 km at 1 kHz, linear theory gives 26 dB and measurement about 15 dB. At 10 kHz it gives over 1200 dB against 30–40 dB measured. Shock waves keep refilling the high frequencies. SATURN uses a fitted loss filter instead (thesis READ).
- **Code warning:** the ISO 9613-1 Python gist by "dbetchkal" differs from the Sengpiel equations in its relaxation terms. Do not copy it.

### A2. Measured vehicles

| Vehicle | Values | Source |
|---|---|---|
| Falcon 9 | 195.4 dB sound power (re 1 pW). About 147 dB at 285 m; peak pressure 149 dB at 750 m. Launch peak 20–30 Hz; one-engine landing 70–80 Hz, 11 dB lower peak | BYU 12208 READ |
| Falcon 9, 12 launches at 8.45 km | 4.7 dB spread (10.9 dBA); three examples 113.0, 114.5, 117.2 dB | BYU 12188 READ |
| SLS, Artemis I | 202.4 dB sound power (SEARCH), η 0.33%, peak ~10–20 Hz (READ). 136 dB at 1.5 km, 129 dB at 5.2 km (READ*) | https://par.nsf.gov/servlets/purl/10500729 ; https://www.eurekalert.org/news-releases/979156 |
| Saturn V | Static fire 202.7 dB, η 0.41%; estimated about 2 dB more in flight | same par.nsf PDF READ |
| Starship, flights 5 and 6 | One launch ≈ 2.2 SLS or ~11 Falcon 9 in acoustic energy. Map circles: 145.4 dB at 1 km, 139.4 at 2 km, 131.4 at 5 km | abstract in https://physics.byu.edu/docs/thesis/1837 ; BYU 12231 READ |
| Delta IV Heavy | 191–194 dB sound power by viewing side; peak ~30 Hz; up to 5 dB louder where all three cores are visible | BYU 12209 READ |
| Vulcan VC2 | Fits only with η halved to 0.17% | BYU 12109 READ |
| Shuttle booster, static | 155 dB about 70 m from nozzle | SEARCH |
| Falcon Heavy, Electron | No usable published level found | – |

**Check (CALC):** the formulas give Falcon 9 195.7 dB sound power, 137.8 dB at 750 m and 115.3 dB at 10 km. One-third-octave peaks come out at 23 Hz for launch and 68 Hz for landing. All are close to the measurements above.

**How engines differ:**
- Ten times the power adds 10 dB.
- A larger cluster diameter gives a deeper sound. A faster exhaust raises the pitch and tilts the loudest angle.
- Widely spaced cores can lower efficiency and make loudness depend on the viewing side.
- Crackle comes from shocks in the waveform and grows with level. Falcon 9 shocks are higher-pitched than those of SLS or Starship (BYU 12208 READ).

### A3. Sonic booms

| Event | Value | Source |
|---|---|---|
| Falcon 9 landing | Three shocks. ~5 psf (250 Pa) at 750 m; over 8 psf at 1–2 km; ~6 psf at 300 m. Heard to at least 25 km; shock spacing nearly constant with distance | BYU 12208, 12033 READ |
| Cause of middle shock | Grid fins and lower body together; models disagree on the share | BYU 12115 READ |
| Super Heavy catch, flight 5 | Over 10 psf at 10 km; also a triple boom | thesis 1837, BYU 12115 READ |
| Super Heavy landing noise | About equal to its launch noise | SEARCH |
| Starship ship landing | Only a **prediction**: maximum 1.72 psf. No measurement found | FAA LC-39A noise report, https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-SSH-LC-39A-Final-EIS-Volume-II-AppC1-Noise-Report-Part1.pdf READ |
| Hot-stage ring, flight 6 | Simple two-shock N-wave about 40 s after the booster boom | BYU 12231 READ |

- 1 psf = 47.88 Pa.
- **Delay (CALC):** distance ÷ 343 m/s, so 2.9 s at 1 km and 29 s at 10 km. A boom must be timed from where on the path it was shed, not from the landing pad.

### A4. Cabin, vacuum, Mars

| Place | Value | Source |
|---|---|---|
| ISS modules, 2023–24 | Cupola 49.2 dBA; Node 3 55.9; Node 2 57.5; Russian MLM 67.4; US sleeping cabins 49–54 (fans high) | https://ntrs.nasa.gov/api/citations/20240006442/downloads/ICES-2024-354%20ISS%20Acoustics.pdf READ |
| Shuttle in orbit, STS-40 | 71–73 dBA daily; Spacelab 73.5–75.5 | https://www.nasa.gov/wp-content/uploads/2023/07/acoustics-technical-brief-ochmo.pdf READ |
| NASA crew-ear limits | 105 dBA launch and entry; 115 dBA abort | limits: same brief READ; phases SEARCH |
| Dragon | Design criterion NC-50 only | SEARCH |
| Orion, Dragon, Shuttle during ascent | No measured dBA found | – |
| Mars sound speed | 240 m/s low pitch, 250 m/s high (split at 240 Hz); 246–257 m/s from laser sparks | JPL READ*; https://pmc.ncbi.nlm.nih.gov/articles/PMC9132769/ READ |
| Mars loudness | ~20 dB weaker for the same source | PMC READ |
| Mars attenuation | 0.21, 0.34, 0.43 per metre in 3–6, 6–11, 11–15 kHz; 0.21/m ≈ 1.8 dB/m (CALC) | PMC READ |
| Audible range | 65 m on Earth, 8 m on Mars | https://www.jpl.nasa.gov/news/what-sounds-captured-by-nasas-perseverance-rover-reveal-about-mars/ READ* |
| Ingenuity | 84 Hz tone | same READ* |
| Rover driving | Bangs, pings, rattles of metal wheels, plus an unexplained scratching noise | https://www.jpl.nasa.gov/news/another-first-perseverance-captures-the-sounds-of-driving-on-mars READ* |

In vacuum nothing is heard outside. An honest version plays only what reaches the listener through cabin air, suit or structure. I found no published transfer figures for structure-borne sound, so any such filter must be labelled Illustrative.

### A5. Recordings

| Source | Files and size | Terms |
|---|---|---|
| https://www.nasa.gov/sounds-from-beyond/ READ (sizes from server) | Rover drive highlights 15.0 MB; long rover microphone file 188 MB; Ingenuity 28.8 MB; Mars with/without rover noise 3.5 MB each; laser file 3.3–12 MB | NASA policy |
| https://www.nasa.gov/artemisaudio READ | Artemis II liftoff MP3 0.65 MB, extended 6.9 MB; Artemis I T-10 s 0.7 MB | NASA policy |
| SuperCam microphone archive, doi 10.17189/1522646 (cited in PMC) | Public; size not checked | Public archive |
| freesound, https://freesound.org/help/faq/ READ | Varies | CC0 free use; BY needs credit; BY-NC non-commercial. Check each file |
| BYU recordings | No public download found; the Atlas V/Vulcan data need US Department of Defense permission | Not usable |

NASA audio is generally not under US copyright; NASA must be credited, logos are excluded, and third-party items are marked (https://www.nasa.gov/nasa-brand-center/images-and-media/ READ*). The two NASA collections can therefore be stored in a private application, with credit. Many Artemis clips contain speech and broadcast processing, so their levels are not calibrated.

### A6. In the browser

**TEST:** Chromium 159, one 2.1 GHz Xeon server, 60 s of stereo sound at 48 kHz.

| Method | Time to make 60 s | Share of real time |
|---|---|---|
| Play a buffer | 0.05 s | 0.1% |
| Noise + 10 moving filters + shaper | 1.7 s | 2.8% |
| Four such voices | 5.5 s | 9% |
| One voice + 2 s convolution | 2.8 s | 4.7% |
| One voice + 4 s convolution | 5.7 s | 9.5% |

- **The Chromebook was not tested and will be slower.**
- Filters are "relatively cheap". Reverb from delay lines is the advised cheaper choice; HRTF panning is "very expensive" (https://padenot.github.io/web-audio-perf/ READ).
- Uncompressed stereo in memory takes 0.38 MB per second (CALC). Synthesis stores only formulas.
- **Calculable:** level, spectrum, peak pitch, direction, delay, distance dulling, engine-count changes, boom timing, and an approximate three-shock boom from published amplitudes.
- **Not calculable from the inputs:** exact crackle, pad reflections, weather swings (several dB), cabin transmission.
- Real levels cannot be reproduced on a laptop, and 10–30 Hz is below small speakers. The application should show the true dB as a number and play a scaled sound marked Illustrative.

## B. Unreal, Three.js, Blender

### B1. Unreal

| Item | Fact | Source |
|---|---|---|
| Recommended (Windows and Linux) | Quad-core 2.5 GHz, 32 GB RAM, 8 GB+ graphics memory; Linux page names GeForce 2080, Ubuntu 22.04 | https://dev.epicgames.com/documentation/unreal-engine/linux-development-requirements-for-unreal-engine and hardware-and-software-specifications page READ |
| Minimum | Only software minimums are given; Linux x86-64 only | same READ |
| Lumen | RTX 2000, RX 6000 or Arc A and newer | same READ |
| Nanite | Graphics card with 64-bit shader atomics | same READ |
| Disk, 5.8.1 Linux | 39 GB download, ~70 GB used after unpacking (one user) | https://forums.unrealengine.com/t/storage-required-to-install-unreal-engine-5-8-1/2740177 READ |
| Empty packaged project | About 280–320 MB (community figures) | SEARCH |
| ChromeOS container | Google: hardware acceleration "isn't yet supported, including GPU" | https://support.google.com/chromebook/answer/9145439 READ |
| Royalty | 5%, only above US$1 million gross per product | Epic EULA PDF READ (undated copy; live page blocked) |
| Seat fee | US$1,850/year only for non-game companies above US$1 million; hobbyists free | SEARCH (2024) |
| Large worlds | Double precision; default maximum 88 million km | large-world-coordinates page READ |
| Cesium for Unreal | Plugin free, Apache 2.0. World Terrain needs an ion account and internet, not available offline. Free tier 10 GB storage, 15 GB streaming/month | https://cesium.com/learn/unreal/unreal-faq/ and ion pricing page READ |
| Pixel Streaming | Needs a remote machine with NVIDIA, AMD or Apple graphics and a live connection | pixel-streaming reference READ |
| Building without editor window | Command-line packaging (BuildCookRun) exists; one user packaged on a machine without a graphics card | https://forums.unrealengine.com/t/1136258 READ. No official statement found |

The 88 million km limit is smaller than most Earth–Mars distances, so shifting origins would still be needed. Lighting bakes and previews need a graphics card (SEARCH).

### B2. Moving an existing application
- No published cost for a Three.js-to-Unreal move was found. I give no estimate.
- **Reusable:** the Python physics, data files and glTF models.
- **Rebuilt:** the engine, shaders, interface and end-to-end tests. This application has 17,380 lines of TypeScript and CSS in `packages/engine/src` and `apps/web/src` (counted).
- **Lost:** running in a browser on a weak machine.

| Project | Engine | Evidence |
|---|---|---|
| NASA Eyes on the Solar System | Three.js, with a "Pioneer" layer | in its own code, https://eyes.nasa.gov/apps/solar-system/ READ |
| SpaceX docking simulator | Three.js | page loads three.min.js, https://iss-sim.spacex.com/ READ |
| NASA DUST, lunar south pole | Unreal 5 (engine version SEARCH) | https://software.nasa.gov/software/MSC-27522-1 READ; by request to NASA |

### B3. Blender

| Item | Fact | Source |
|---|---|---|
| Version and size | 5.2.6 LTS (15 Dec 2026); Linux download 384 MB compressed | https://download.blender.org/release/Blender5.2/ READ; LTS status SEARCH |
| Hardware | 8 GB RAM minimum, 32 GB recommended | SEARCH, secondary (official page blocked) |
| No-window use | `--background`, "UI-less rendering" | Blender manual, command line arguments READ |
| glTF export with baked textures | Supported; the Cycles bake panel is described for glTF | Blender 4.5 manual, scene_gltf2 READ |
| Ownership | GPL does not cover the artwork made with it | Blender manual, license page READ |
| NASA models | "Free to download and use" | https://science.nasa.gov/3d-resources/ READ |

I did not check the accuracy of individual NASA models.

### B4. WebGPU
- **Chrome:** on by default on ChromeOS, Windows and Mac since 113; Linux Intel Gen12+ since 144; Linux NVIDIA on Wayland since 147; other Linux behind a flag (gpuweb Implementation-Status wiki READ).
- **Three.js:** WebGPURenderer falls back to WebGL 2 (https://threejs.org/docs/pages/WebGPURenderer.html READ). Custom ShaderMaterial and onBeforeCompile code must be rewritten (official manual, SEARCH).
- The migration guide's latest release is r189, and it still changes the WebGPU interface often (READ*).
- **This application:** pinned to three 0.187.0; 7 source files use the affected shader or post-processing features.

## Comparison

| | Three.js/WebGL now | Three.js + Blender assets | WebGPU renderer | Unreal |
|---|---|---|---|---|
| Runs on the Chromebook | Yes | Yes, if files stay small | Possibly; test | No |
| Offline | Yes | Yes | Yes | Yes, without Cesium terrain |
| Work | None | Added models | Rewrite shaders | Rebuild picture and interface |
| Visual ceiling | Lower | Better models, baked light | Higher | Highest |
| Effect on physics accuracy | None | None | None | None |

The facts favour staying with Three.js, making models with Blender on the build machine, and leaving WebGPU and Unreal until the stronger PC exists.

## Contradictions
- **Starship versus SLS:** 4–6 times (2024 study) against 2.2 times (2025 study, stations from 1 km). The later one has closer data.
- **Falcon 9 boom maximum:** 6–7 psf (SpaceX estimate) against over 8 psf measured; one 16 psf outlier (BYU 12033).
- **Saturn V static fire:** 204 dB (Lubert 2022 review, BYU 4678) against 202.7 dB (Kellison).
- **SATURN text says the peak is near Sr 0.1;** its own formula peaks at 0.011 (CALC). Likely a misprint.
- **ChromeOS graphics:** Google says unsupported; older press reports describe partial support.

## Unknown
- Full text of the Starship flight 5 and 6 papers (publisher blocked); only abstracts read.
- Measured boom of the Starship ship, and all ascent cabin levels.
- Current Epic licence wording: a revision dated 10 Dec 2026 appears in search only.
- Performance of any sound method on the actual Chromebook.

Downloads (~241 MB, disposable) are in `(temporary folder) The benchmark script is `(temporary folder)
