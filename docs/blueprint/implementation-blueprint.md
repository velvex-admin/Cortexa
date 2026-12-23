# Cortexa — Implementation Blueprint

> **Later note, 23 December 2026.** Version 1 has been built. This document is the plan it was built from and is kept unchanged. For what exists, see `docs/PROJECT_STATE.md`; where the two differ, the newer decision records in `docs/decisions/` apply.

**Version 1.1 · 22 December 2026 · Status: proposed, awaiting the owner's go-ahead**

**Companion documents:** *Technical Decision Register* · *Version 1 Specification and Build Plan* · Research annexes A1–A10

No implementation has begun. The repository has not been modified. Nothing has been saved to assistant memory.

**What changed in revision 1.1.** The owner gave three directions after reading version 1.0, and supplied measurements from the Chromebook:

1. Cortexa is to be **a game, not a course**: the owner owns the solar system, travels it, and builds on it. Anything that reads like school is removed.
2. The first deliverable is **Version 1, built to the limit of the present Chromebook**; a later Version 2 follows a hardware upgrade.
3. Building must work both ways: the owner's **own designs**, and **ready-made structures** that can simply be installed at a site — and **where** something is built must matter.
4. Device facts: x86_64 processor; 6.4 GiB of memory visible to Linux; a 26 GB Linux disk with **2.8 GB free**.

Sections 1, 13, 14.3, 15.2, 18, 19 and 20 are rewritten; §4.10, §6.11, §7.8 and §10.7 are new.

### How to read this document

- **[D-nn]** refers to an entry in the Technical Decision Register.
- **(A*n* §*m*)** refers to a research annex, where the sources are cited: A1 rendering · A2 surface datasets · A3 ephemerides, frames and time · A4 environment models · A5 CAD and geometry · A6 engineering solvers · A7 astrodynamics and vehicle simulation · A8 application architecture · A9 interface and learning design · A10 Chromebook platform.
- Version numbers are those current on 22 December 2026.
- **Almost everything here rests on documentary research, not on running the software.** Each unverified item is assigned to a gate (§18.4) or listed under "Gaps" in its annex. No performance figure is given anywhere, because none has been measured.

---

## 1. Executive summary and refined project definition

### 1.1 Summary

**Cortexa is a sandbox game set in the real solar system. The owner holds all of it: flies from world to world, claims sites, installs ready-made structures or builds new ones, launches from the bases built, and sees what the real conditions of each place do to each idea.**

It is built on real data — positions from NASA's ephemerides, surfaces from mission imagery and terrain, named places from the official gazetteers, conditions from published models — because that is what makes the game worth playing: a launch base in Antarctica behaves differently from one in Florida for real reasons. But the data stays under the surface. Nothing lectures. The owner learns the way one learns any good sandbox game: by trying things and watching what happens.

The architecture in one paragraph: an interface in the Chromebook's own Chrome browser — a React application around a Three.js engine — talks to one local Python program inside the Chromebook's Linux environment. That program owns a database and a file store, computes where everything is with NASA's SPICE toolkit, serves map tiles and site conditions, and runs heavy work (the geometry kernel, the solvers) in separate processes so nothing freezes or crashes the game. Everything the owner builds is kept as versions that are never overwritten.

**The principal decisions**

| Area | Decision |
|---|---|
| Character | A game of ownership and building; no lessons, quizzes or scores [D-40] |
| Renderer | Three.js only. CesiumJS cannot show more than one globe. |
| Worlds | Streamed real imagery and terrain through a local caching proxy; official place names on every mapped world |
| Positions | NASA SPICE through SpiceyPy; never an animated approximation |
| Sites | A claim anywhere on any world, with a plain-language report of what that place means for what is built there [D-49] |
| Building | A **Hangar** of ready-made structures to install, the owner's own designs, and imported models [D-50] |
| Flying | Launches and transfers computed by Cortexa-owned, tested calculations — fast enough to play with |
| Stress tests | CalculiX, as an optional pack, at the end of Version 1 |
| Persistence | SQLite plus a content-addressed store; versions that cannot be overwritten |
| Honesty | Three plain labels on screen — Real, Calculated, Illustrative — with full sourcing one click away [D-19] |
| Process | A binding decision register, so that a later developer cannot quietly replace the architecture |

**The hardware, measured.**

| Fact | Value | Consequence |
|---|---|---|
| Processor | x86_64 | Every planned component has a build. The ARM risk is closed. |
| Memory visible to Linux | 6.4 GiB | Consistent with an 8 GB Chromebook (an inference). Enough for Version 1; solver jobs are admitted only if they fit. |
| Linux disk | 26 GB, **2.8 GB free** | **Version 1 cannot be installed in 2.8 GB.** Space must be freed or the Linux disk enlarged before installation (§14.3). This is the first thing to resolve. |
| Graphics capability | Not yet measured | Measured by the first diagnostic page; WebGL 2 is assumed, WebGPU is a bonus |

**Version 1** (§18, §20) is five stages, each playable on its own: the solar system; real places; build and install; make it fly; push it. It is designed to fit a lean storage budget of about 5 GB of data plus the software environment. **Version 2** follows a hardware upgrade and adds what this machine cannot carry: larger local map sets, atmospheres rendered for other worlds, numerical trajectory work, fluid dynamics.

### 1.2 Refined project definition

> **Cortexa is the owner's private solar system: real, time-true and explorable, in which the owner claims places, builds and installs technology, launches and connects it into missions, and keeps everything ever built — learning by playing, never by being taught.**

| Pillar | Provides |
|---|---|
| The world | The solar system as it is: real positions, real surfaces, real place names, real conditions |
| The holdings | Sites claimed, structures installed, vehicles flown — the owner's growing presence across the system |
| The hangar and workshop | Ready-made structures to install; tools to build, import, version and assemble the owner's own |
| The proving ground | Launches, transfers and stress tests whose outcomes follow from real conditions |
| The record | Projects, versions, missions and results, permanent and independent of any AI conversation |

**Design rules**

1. **Play first.** Every feature is judged by whether it makes exploring and building more enjoyable. Nothing appears on screen to instruct.
2. **Consequences, not explanations.** The game shows what a place or a choice *does* ("launching from here adds about 409 m/s"), not a paragraph about why. A one-line "what is this?" exists only when asked for.
3. **The world is real.** Nothing invented is passed off as real. Where data does not exist, the world says so in a word, not an essay.
4. **Results are not oversold.** A calculation is labelled for what it is. "Validated" and "safe" are reserved words.
5. **Nothing the owner makes is ever lost or overwritten.**
6. Cortexa is a game and a personal sandbox. It is not certified engineering software and must not be used for safety decisions about real hardware.

### 1.3 Where this blueprint departs from the original brief

| # | The brief | Finding or direction | Position taken |
|---|---|---|---|
| 1 | "Separate services"; "avoid a monolith"; "no microservices" | Mutually contradictory for a single-user local application | One program with enforced internal modules, plus isolated workers (§2.1) |
| 2 | "CesiumJS where appropriate" | One globe per scene | Not used at runtime; its open formats are (§3.1) |
| 3 | Four fidelity levels on one ladder, ending in "validated" | Conflates model complexity with evidence | Two grades kept in the record; plain verdicts on screen (§11.1, §13.6) |
| 4 | "First validated engineering solver" | A personal tool can verify against benchmarks; it cannot validate without physical test data | "Verified" is what is delivered; "validated" is reserved (§12) |
| 5 | Custom construction "from scratch", unrestricted | A full interactive parametric modeller is beyond a realistic first target | A constrained modeller, a Hangar of ready-made structures, and FreeCAD for the rest (§7) |
| 6 | Code_Aster, GMAT and Basilisk as leading candidates | Poor fit as primary tools | CalculiX; TudatPy with GMAT as reference; Basilisk later (§11.4) |
| 7 | "Detailed cloud systems" | Procedural clouds are invented detail | Clouds from dated satellite imagery (§3.8) |
| 8 | "All … moons" | 460 moons are catalogued besides the Moon; controlled global mosaics exist for fewer than twenty | All as a catalogue with positions; imagery only where it exists |
| 9 | "Realistic internal cutaway visualizations" | Only Earth's interior is well constrained | Schematic cut-aways, deferred to Version 2 |
| 10 | Three dependency states | A "satisfied" dependency would stay green after its vehicle changed | Two derived states added (§10.3) |
| 11 | "Every experiment must be reproducible" | Bit-identical results across versions cannot be guaranteed | Re-runnable in the same pinned environment (§12.3) |
| 12 | Blender among the core tools | An asset-preparation program | Optional and external |
| 13 | OpenFOAM for airflow and drag | Not practical on this hardware or for a non-expert | Version 2, as bounded templates (§11.6) |
| 14 | "Do not approach this as a conventional game"; an engineering workstation with dense scientific panels | **The owner wants a game**: ownership, travel, building, fun; no academic teaching | Game-first interface and plain language; the science stays underneath (§13) |
| 15 | No notion of owning or claiming places | The owner wants to build *somewhere*, and for the place to matter | Sites, holdings and site reports (§6.11, §10.7) |
| 16 | Build everything oneself or import | The owner also wants ready-made structures to install | The Hangar (§7.8) |
| 17 | Silent on place names | The owner expects named, described places | Official gazetteers integrated (§4.10) |
| 18 | Silent on hardware | A Chromebook with 2.8 GB of free disk | A lean Version 1 and a disk gate before installation (§14.3, §15.2) |
| 19 | Silent on a local service's exposure | Any web page can attempt to call a loopback service | Token, header validation, loopback binding (§2.7) |
| 20 | Silent on how a later developer is constrained | The owner asked for exactly this | Decision register with binding rules and mechanical checks |

On item 14: the brief's warning against "a basic 3D game" is kept in one sense only — Cortexa's world is real data, not invented scenery. In every other sense the owner's direction overrides the brief.

### 1.4 What is needed from the owner before building starts

1. **Disk space.** At least 15 GB free in the Linux environment (a planning figure, to be confirmed by measurement), by enlarging the Linux disk or removing files (§14.3).
2. The go-ahead to begin, which also authorises the first commit of these documents to the repository.
3. Two answers that can wait until the first session: whether the repository should stay under its present account (§17.3), and where backups should go.
## 2. Complete system architecture

### 2.1 Architectural position

Cortexa is a **local web application**: an interface that runs in the Chromebook's own Chrome browser, served by one local back-end process inside the Chromebook's Linux environment, which in turn supervises separate worker processes for heavy computation. [D-01]

The brief asks for three things that contradict one another: "avoid building a single monolithic application", "do not overcomplicate … with … microservices", and "separate services for scientific data, engineering assets and simulation orchestration". The resolution is a **modular monolith**: one back-end process whose internal modules have strict, mechanically enforced boundaries, plus exactly one process boundary — between the back end and its workers — chosen because it buys crash isolation. A single-user, single-machine application has none of the scaling or team pressures that justify separate services (A8 §3).

### 2.2 Deployment on the owner's machine

```
ChromeOS (host)                                Linux environment (virtual machine)
┌──────────────────────────────────┐           ┌────────────────────────────────────────────────┐
│ Chrome — Cortexa app window       │  HTTP +   │ Cortexa back end — one Python process (FastAPI)  │
│  • React interface                │  events   │  modules: registry · data · astro · environment  │
│  • Three.js engine (uses the GPU) │◀────────▶│           geometry · simulation · experiments    │
│  • Web Workers                    │ localhost │           missions · api                         │
└──────────────────────────────────┘           │  SQLite database (single writer) · asset store   │
                                                │            │ starts and supervises               │
                                                │            ▼                                     │
                                                │ Workers — separate operating-system processes    │
                                                │  CAD kernel · importers · mesher · solvers       │
                                                └────────────────────────────────────────────────┘
```

Why this split is forced by the hardware (A10):

- Google states that hardware acceleration "isn't yet supported" inside the Linux environment. A browser or Electron window running *inside* Linux would render on an unsupported virtual GPU. ChromeOS's own Chrome uses the real GPU. All 3D rendering therefore belongs in ChromeOS Chrome. [D-02]
- A server listening on `localhost` inside Linux is reachable from ChromeOS Chrome with no configuration, and `http://localhost` is a secure context, so WebGPU and shared memory work without certificates.
- Linux processes do not start at login and do not survive logout. A launcher icon must start the back end (§2.8).

The same build also runs as a tab in any desktop Chromium, which is how it is tested headlessly and how it would run on a future desktop computer. An Electron shell is deferred; it becomes worthwhile only on Windows, macOS or desktop Linux.

### 2.3 Back-end modules

One Python package, `cortexa`, with these modules. Dependencies point downward only; the rule is enforced in continuous integration by an import-contract check, so a later developer cannot blur the boundaries unnoticed.

| Layer | Module | Responsibility |
|---|---|---|
| 5 | `api` | HTTP routes, event stream, request/response schemas. Nothing imports it. |
| 4 | `missions` | Missions, scenarios, dependencies, requirement evaluation (§10) |
| 3 | `simulation` | Job supervisor, solver adapters, verification suite, result conversion (§11) |
| 3 | `experiments` | Experiment records, locks, comparison (§12) |
| 2 | `geometry` | Recipes, CAD-worker client, import/export, display meshes, mass properties (§7–8) |
| 2 | `environment` | Environment provider: gravity, atmosphere, magnetic field, radiation, illumination, thermal (§6) |
| 1 | `astro` | Time systems, reference frames, ephemerides, astronomical events (§5) |
| 1 | `data` | Dataset catalogue, verified downloads, tile proxy and cache (§4) |
| 1 | `registry` | Projects, assets, versions, content store, assemblies, materials, issues, workspace state, event log (§9) |
| 0 | `core` | Identifiers, units, provenance types, settings, errors. Imports nothing. |

### 2.4 Front-end packages

| Package | Content | Rule |
|---|---|---|
| `engine` | The Three.js renderer: universe graph, cameras, planets, layers, asset display, picking | **No React imports.** Driven through a typed command/event interface. [D-09] |
| `web` | The React interface: frame, workspaces, panels, forms | Talks to the engine only through that interface |
| `api-client` | Client generated from the back end's OpenAPI description | Never hand-edited |
| `shared` | Types, unit formatting, provenance badge definitions | |

The engine is isolated because frame-rate updates must not pass through React, and because an engine with no interface dependencies can be tested headlessly and moved into a worker (A8 §11). State is held in one small store for interface state and one query cache for server data. [D-08]

### 2.5 Background jobs

Every heavy task — a solver run, a meshing operation, a file import, a dataset download — is an operating-system process supervised by the back end. No task-queue framework or message broker is used: each popular one requires Redis, RabbitMQ or PostgreSQL, and none offers per-job process kill on all platforms (A8 §7). [D-07]

| Element | Design |
|---|---|
| Queue | A `job` table with the states `queued → starting → running → succeeded / failed / cancelled / timed_out / lost` |
| Isolation | One process per job, in its own process group, at reduced priority, with thread counts capped. A crashing solver cannot take down the application. |
| Job directory contract | `runs/<id>/job.json` (immutable inputs), `events.jsonl` (progress and warnings), `stdout.log`, `stderr.log`, `outputs/`, `result.json` |
| Single-writer rule | Workers never open the database. On completion the back end ingests outputs and writes the record in one transaction. |
| Progress | The supervisor follows `events.jsonl` and publishes to the interface over one server-sent-event stream |
| Cancellation | Polite stop, grace period, then termination of the whole process tree |
| Crash recovery | At start-up, any job marked running whose process has gone is marked `lost`, with its directory preserved. Nothing is retried silently. |
| Admission control | Before a solve, the problem size is estimated and compared with a threshold calibrated on the actual device; the job is refused with an explanation if it would exhaust memory. One heavy job at a time. |
| Runner | Local by default. Because a job is fully described by its directory, an optional runner that sends the directory to another machine the owner controls can be added later without changing anything else. [D-48, deferred] |

### 2.6 Interfaces between the visual world and the numerical world

The brief requires that the visual environment and the solvers "exchange data through defined interfaces". There are three:

1. **Ephemeris window** (`astro` → engine): positions and orientations of bodies over a time span, with the kernel versions that produced them (§5).
2. **Environment snapshot** (`environment` → interface and solvers): for a body, location and time, the requested quantities, each with value, unit, provenance class, model identifier and version, validity range and uncertainty (§6). The same object is displayed in the context panel, frozen into an experiment lock, and handed to a solver adapter.
3. **Result payload** (`simulation` → engine): surface geometry with per-vertex fields, named metrics, and the grades and outcome class of the run (§11.5, §12).

### 2.7 Security and privacy

- The back end binds to the loopback address only, on one fixed port, with ChromeOS network port-forwarding left off.
- Any web page open in the browser can attempt to call a loopback service. The back end therefore requires a per-launch token, validates the `Host` and `Origin` headers, and grants no cross-origin access. [D-45]
- Cross-origin isolation headers are enabled from the first day so that shared memory is available to workers; consequently all tiles and textures are served same-origin through the back end's proxy.
- There is no telemetry, no account and no cloud dependency. Outbound connections are made only by the back end, only to the data providers named in the dataset catalogue, and only to fetch data.

### 2.8 Installation, launch and update

| Step | Design |
|---|---|
| One-time installation | The owner pastes one line into the Linux terminal. The script installs the environment manager (pixi), builds the locked environment, creates the data root, writes a launcher entry and icon, and runs a self-test (load the CAD kernel, solve a small CalculiX case, load an ephemeris kernel, report CPU architecture and disk space). |
| Daily use | The owner clicks the Cortexa icon in the ChromeOS launcher. A start script starts the back end if it is not running, waits for it to report healthy, and opens the application window. The page is installed once as an application window from Chrome's menu. |
| Update | A menu command (and a second launcher icon) runs: back up → fetch the new release → install the locked environment → migrate the database → self-test → restart. If any step fails, the previous version remains in place. |
| Environment | One lockfile covers `linux-64` and `linux-aarch64` and pins Python, Node.js, the solvers and every library. Nothing is frozen into an executable. [D-03] |

How the release reaches the Chromebook from the private repository — a release archive downloaded through the browser, or a read-only access token used by the update script — is settled in Stage 0 (Build Plan §3). In either case the owner never operates Git during normal use. [D-43]

### 2.9 Technologies in the brief's candidate list that are not used

| Candidate or implication in the brief | Disposition | Reason |
|---|---|---|
| Separate back-end services | Modules in one process | No scaling or team boundary to serve |
| CesiumJS | Not used at runtime | One globe per scene; see §3.1 |
| Unreal Engine | Rejected | Proprietary; large-world coordinates still labelled beta; no advantage for a data-heavy workstation |
| Blender | Optional external program | Asset preparation only; not part of the product |
| Code_Aster | Not adopted | §11.4 |
| GMAT and Basilisk as primary engines | GMAT as reference; Basilisk later | §11.4 |
| Message brokers, task-queue frameworks, containers | Not used | §2.5; containers only if a Linux-only solver is ever scheduled |
| Git LFS or DVC for datasets and designs | Not used | §9.2, §15 |
| Standalone HTML file | Rejected | Cannot provide persistence, job execution or a kernel process |
| PostgreSQL or other database servers | Not used | SQLite's limits are far beyond the need |

---

## 3. Planetary visualization architecture

### 3.1 Main renderer

**Three.js is the single renderer. CesiumJS is not used at runtime.** [D-10]

| Question in the brief | Answer | Evidence |
|---|---|---|
| Which is the main renderer? | Three.js (r188, MIT) | A1 §1, §9 |
| Are both necessary? | No. Running both means two canvases with no shared depth buffer. | A1 §2 |
| Why not CesiumJS? | A CesiumJS scene has exactly one globe and one ellipsoid; the Moon and Mars ellipsoids *replace* Earth rather than sit beside it. It is WebGL-only. It cannot represent a solar system. | A1 §2 |
| How are bodies other than Earth supported? | NASA-AMMOS `3d-tiles-renderer` (0.5.5, Apache-2.0, JPL) renders streamed, level-of-detail surfaces on any triaxial ellipsoid inside a Three.js scene; several bodies can share one scene and one cache; its own examples render the Moon and Mars. [D-12] | A1 §3 |
| What is kept from the Cesium ecosystem? | Its open formats (3D Tiles, quantized-mesh terrain) | A1 §9 |

**Native engines and existing viewers were examined and rejected.** [D-15] Godot requires a custom-compiled double-precision build; Bevy and its large-world library are pre-1.0 and out of step with each other; Unreal and Unity are proprietary. None offers a planetary streaming stack comparable to what exists for Three.js, and none makes a form-rich engineering interface easier. OpenSpace and CosmoScout VR (both MIT) cannot be embedded, but they are the best source of proven designs and are used as visual references (A1 §6, §7).

### 3.2 Renderer back end — a provisional decision with a gate

Three.js now develops new features only for `WebGPURenderer` and its shading language (TSL), which falls back automatically to WebGL 2. The older `WebGLRenderer` is maintained without new features. However, the official manual still calls `WebGPURenderer` "experimental", and its interfaces change between releases (A1 §1).

**Decision:** write all custom shading in TSL and target `WebGPURenderer`, with its WebGL 2 back end as a mandatory, continuously tested path. **This is frozen only after a Stage 0 verification spike passes on the owner's Chromebook.** The recorded fallback is `WebGLRenderer` with Three.js pinned at r187 or earlier. [D-11]

The WebGL 2 path is not a secondary concern for this project: WebGPU is enabled on ChromeOS only on devices with Vulkan support, and automated tests in the cloud render in software. On this hardware WebGL 2 may be the primary path (A10 §2).

Spike criteria (all must pass, on both back ends):

1. One streamed globe with an imagery overlay and elevation renders correctly.
2. Earth and Moon in one scene at true scale and distance; the camera flies surface → orbit → other body with no visible jitter one metre from a surface object and no depth artefacts.
3. The depth strategy of §3.4 works.
4. The atmosphere component runs with the pinned Three.js version, or the pin or fork required is identified.
5. The build runs in ChromeOS Chrome on the owner's device and reports which back end is active, the maximum texture size and the frame time.

### 3.3 Scale: one universe, many frames

No library provides this end to end; it is application code and the main rendering risk. [D-13]

- **Universe graph.** Every object's position is held on the CPU in 64-bit numbers, in the frame of its parent: Sun → planetary system barycentre → body → site → asset. Positions come from the ephemeris window (§5).
- **Camera-relative rendering.** Each frame, the render origin is re-based to the frame nearest the camera, and only small 32-bit offsets are sent to the GPU. Jitter at astronomical distances is thereby avoided.
- **Local frames.** On a surface, a local east-north-up frame at the site carries engineering objects, so that an asset one metre across sits in a coordinate system whose origin is metres away, not millions of kilometres.

| Scale in the brief | Representation |
|---|---|
| 1. Solar system | Bodies as points or small discs with labels; orbit paths sampled from the ephemeris; optional exaggeration, always labelled |
| 2. Planetary system | Planet and moons at true relative scale; orbit paths; rings |
| 3. Body | Ellipsoid with the global base map; atmosphere; lighting; layers |
| 4. Surface | Streamed imagery and elevation tiles, refined with distance |
| 5. Local site | Highest available tiles in a local frame; resolution limit shown |
| 6. Engineering object | The asset's display mesh in the local frame, lit by the same Sun |

### 3.4 Depth

One conventional depth buffer cannot span one metre to ten billion kilometres. The scene is drawn in two passes — far (space) and near (local) — with a reversed floating-point depth buffer in the near pass, and logarithmic depth where the WebGL 2 extension for reversed depth is missing (A1 §5).

### 3.5 Body classes

Earth-like structure is not imposed on bodies that lack it. Each body has a class that determines what can be drawn at all.

| Class | Examples | Surface | Notes |
|---|---|---|---|
| Rocky body with global imagery and elevation | Earth, Moon, Mars, Mercury | Streamed tiles | Highest detail |
| Rocky body, radar only | Venus | Radar mosaic, labelled as radar, not as a photograph | No optical surface imagery exists |
| Icy or rocky moon, partial coverage | Europa, Ganymede, Titan, Enceladus, Triton, Pluto, Charon | Global mosaic where it exists; unmapped regions drawn as *unmapped* | No invented fill |
| Gas or ice giant | Jupiter, Saturn, Uranus, Neptune | **None.** Cloud-top map as a dated snapshot | Descent is shown as an atmospheric profile view (§6), not a landing |
| Small irregular body | Phobos, Deimos, small moons, asteroids | Shape model where published | |
| Catalogued body without imagery | Most of the several hundred known moons | Sized ellipsoid in a neutral material, labelled "no global imagery exists" | Position from ephemeris where available |
| Star | The Sun | Observed solar imagery on an emissive sphere | |

### 3.6 Surface streaming

- One tile renderer per body, sharing a byte-capped cache.
- The engine requests tiles only from the back end, which serves them from local tile sets or fetches them from the provider, records provenance, and caches them on disk within a fixed size budget (§4, §15). The engine never contacts a data provider directly.
- Where tiles run out, the last real level is shown and a **resolution chip** states the ground resolution under the cursor. Imagery is never sharpened, hallucinated or procedurally "enhanced".
- Per-body budgets, the maximum texture size and the quality tier are set from the measured capability of the device (§14.3).

### 3.7 Light, shadow and exposure

- The Sun is the only primary light, positioned by the ephemeris. Day, night, phases and seasons follow from geometry, not animation.
- Eclipses and the shadows of rings and moons are computed analytically per pixel from the true sizes and positions of the bodies (umbra and penumbra of an extended Sun), not with shadow maps (A1 §5).
- Real brightness ratios in space exceed what a display can show. Exposure is automatic with a manual override, and the interface states when exposure has been raised to make a dim scene visible.

### 3.8 Atmospheres and clouds

- **Scattering.** Physically based precomputed atmospheric scattering, behind a Cortexa interface so the implementation can be replaced. The starting implementation for Earth is `@takram/three-atmosphere` (MIT). It is treated as a starting point and reference, not a guaranteed dependency: its WebGL path is, in its own words, "effectively limited to Earth", its repository showed no release after May 2026, and its WebGPU path is the only one that exposes full atmosphere parameters. Mars, Venus and Titan require a Cortexa-owned implementation of the same published method with per-body parameters from §6 (A1 §4). [D-14]
- **Clouds.** The brief asks for "detailed cloud systems where supported by data" and also forbids invented detail. Procedural volumetric clouds are invented detail. Cortexa therefore draws Earth's clouds from **dated satellite imagery** as a layer, labelled with its date. Any procedural cloud effect, if ever added for appearance, is off by default and watermarked "illustrative".

### 3.9 Rings and stars

- **Rings** are drawn from radial profiles of measured optical depth and colour (Cassini occultation and imaging data for Saturn), with analytic mutual shadowing between ring and planet.
- **Stars** are drawn from a real catalogue, with positions, magnitudes and colours, so that the sky is correct for any viewpoint and date. A panoramic Milky Way image may be added behind them, with its source stated.

### 3.10 Scientific layers

Terrain and illumination are part of Version 1. The other layers in this table belong to Version 2.

| Layer | Rendering | Honesty rule |
|---|---|---|
| Terrain | Elevation tiles; optional exaggeration | Exaggeration factor shown on screen |
| Interior | Cut-away through the ellipsoid showing shells at reference-model radii | Labelled "schematic — model-derived", with a confidence class per boundary (§6) |
| Gravity | Draped colour map of anomaly or acceleration | Model name and degree shown |
| Magnetic field | Field lines traced by the back end from the field model | Labelled as model field lines; magnetosphere boundaries shown as empirical surfaces |
| Atmosphere structure | Translucent shells or a side profile | Layer boundaries are conventions, shown as such |
| Illumination | Sunlit fraction and shadow maps for a date range | Calculated from elevation data of stated resolution |
| Radiation | Labelled regions or values at the cursor | Measured points distinguished from model fields |

### 3.11 Rules for visual integrity

1. Every texture and tile has a catalogue entry with source, version, licence and provenance class.
2. Artistic or partly synthetic planet textures are not used as scientific layers.
3. AI-generated imagery is never used to depict a real body.
4. Snapshots carry their date. Exaggerations carry their factor. Schematics carry the word "schematic".
5. Where data does not exist, the interface says so.
## 4. Scientific data-source catalogue

### 4.1 Principles

1. **Everything shown has a catalogue entry** — source, version, licence, attribution, checksum, retrieval date (§4.7). [D-18]
2. **No single provider.** Each streamed layer names at least two sources where two exist.
3. **Nothing is stream-only.** Every streamed layer has a local low-resolution fallback of stated provenance, so the application remains usable offline.
4. **Hosts move.** During this research several NASA and LROC sites were found on new domains, with old addresses surviving only as redirects. Each record therefore stores the landing page, the resolved file address, the retrieval date and a checksum.
5. **Product type is declared.** Every imagery or terrain product is one of: *measured mosaic* (one instrument, dated); *processed composite* (multi-mission blend, colour-balanced, gap-filled); *synthetic or false colour*; *interpolated or modelled*; *artistic*. The last three carry a visible badge. An artistic product is never a default and never a scientific layer.

All services below were live on 22 December 2026 and none requires an account or key for the products listed (A2 §2). Full records with addresses are in Annex A2.

### 4.2 Earth

| Dataset | Content | Resolution | Licence and access | Size | Use |
|---|---|---|---|---|---|
| Blue Marble Next Generation (NASA; also on GIBS) | MODIS cloud-free monthly composites of 2004 — a *processed composite*, not a dated observation | 500 m | NASA media terms; credit NASA | Streamed | Base imagery; local fallback |
| NASA GIBS daily true colour (MODIS, VIIRS) | Dated observations with real clouds | 250 m | As above; acknowledgement wording requested | Streamed | **The measured cloud layer** (§3.8); dated views |
| Sentinel-2 cloudless (EOX) | Annual cloud-free composites | Up to 10 m at source; served resolution not verified | 2016–2017: CC BY 4.0. **2018–2025: CC BY-NC-SA 4.0** (non-commercial). Attribution mandatory. | Streamed | Second source for base imagery; acceptable for private use, flagged against redistribution |
| VIIRS Black Marble (GIBS) | Night lights; annual composites are processed products | 500 m | NASA | Streamed | Night side |
| Copernicus DEM GLO-30 / GLO-90 | Radar surface model, 2011–2015; includes buildings and vegetation; no ocean | 30 m / 90 m | Copernicus DEM licence; anonymous download from AWS | Upper bounds: GLO-90 0.15 TB; GLO-30 1.37 TB | Regional terrain on demand; never held whole on the present hardware |
| GEBCO 2026 grid | Land and sea-floor elevation; a companion grid states which cells are measured | 15″ (~460 m) | Public domain | 7.2 GB | Global terrain; much of the ocean floor is interpolated, and the companion grid lets Cortexa say where |
| ETOPO 2022 (NOAA) | Land and sea compilation | 15″–60″ | NOAA; cite | Not captured | Low-resolution global terrain for the local tier |

Two service facts verified in the research: NASA's Terra satellite ceased observations on 1 December 2026, and the Suomi-NPP layers in GIBS have not updated since 2 November 2026 (reason not established); Aqua, NOAA-20 and NOAA-21 remain current. The Copernicus page gives 2026 as the end of the DEM's maintenance period.

### 4.3 Moon

| Dataset | Instrument | Resolution | Notes | Size | Use |
|---|---|---|---|---|---|
| LROC WAC global morphology mosaic | LRO wide-angle camera, 643 nm | 100 m | Global; **monochrome**; long shadows at the poles | 5.96 GB | Base imagery |
| LOLA global DEM | LRO laser altimeter, > 6.5 billion shots | 118 m | Global including permanently shadowed ground; interpolated between tracks near the equator | 8.49 GB | Base terrain |
| SLDEM2015 | LOLA merged with Kaguya stereo | 59 m | ±60° latitude only; vertical accuracy about 3–4 m | 22.65 GB | Later upgrade |
| LOLA south-polar products | Laser altimeter | 5–60 m | Slope, roughness and permanently-shadowed-region layers; named Artemis-region sites at 5 m | Per product | Polar sites; illumination studies |
| Kaguya Terrain Camera orthomosaic | SELENE | 474 m | Near-global | 0.5 GB | Small second source |

There is **no measured global true-colour map of the Moon** in these archives. The honest default is the grey 643 nm mosaic, labelled as such.

### 4.4 Mars

| Dataset | Instrument | Resolution | Notes | Size | Use |
|---|---|---|---|---|---|
| MOLA gridded elevation | MGS laser altimeter, 1999–2001 | 463 m | Global; sparse poleward of ±87° | 2.13 GB | Base terrain |
| HRSC–MOLA blended DEM v2 | Mars Express stereo with MOLA | 200 m | Seams possible at footprint edges; **CC BY-SA 3.0 IGO** for the HRSC part | 11.38 GB | Later upgrade |
| Viking MDIM 2.1 colourised mosaic | Viking Orbiters | 232 m | Gap-free; colour is an older mosaic warped on by NASA Ames — *processed colour from 1970s data* | 12.74 GB | Base imagery, labelled |
| THEMIS infrared mosaics | Mars Odyssey | 100 m | Values are stretched for appearance; not temperatures | 22.77 GB (day) | Later layer |
| CTX global mosaic (Caltech Murray Lab) | MRO context camera, 2006–2020 | 5 m | 99.5 % of Mars between ±88°; free for all purposes with credit | **5.6 TB** zipped | Streamed only; single university host |
| HiRISE and CTX terrain models (USGS) | MRO stereo | ~1 m and ~20 m | Small regional scenes; CC0 | Per scene | On demand |

### 4.5 Other bodies

| Body | Best global products (USGS unless stated) | Honest limitation |
|---|---|---|
| Mercury | MESSENGER mosaics (166 m) and elevation model | — |
| Venus | Magellan radar mosaic and radar-derived topography | **Radar only.** No optical surface imagery exists. USGS "synthetic colour" Venus products are not measured colour. |
| Ceres, Vesta | Dawn mosaics and elevation models | — |
| Pluto, Charon | New Horizons mosaics and elevation models | One hemisphere well imaged |
| Galilean moons, Titan, Enceladus, Tethys, Dione, Rhea, Iapetus, Triton, Phobos | Controlled global mosaics, 5 m (Phobos) to 4 km (Titan, optical) | Almost all have gaps or low-resolution fill. Global elevation models exist only for Enceladus and Phobos. Triton's colour is built from non-visible filters. |
| The five large moons of Uranus | No released USGS global mosaic | Voyager 2 saw one hemisphere |
| Jupiter, Saturn, Uranus, Neptune | Cassini global maps of Jupiter (December 2000) and Saturn; Hubble OPAL annual maps of all four, last updated November 2026 | **Dated snapshots of changing cloud tops.** There is no surface dataset. |
| Saturn's rings | Cassini occultation profiles (measured optical depth) | — |
| Sun | Helioviewer interface to Solar Dynamics Observatory images; SDO's own site as second source | Dated images |
| Stars | Real catalogues; NASA's Deep Star Maps 2020, itself rendered from catalogues | The star map is a rendering, not a photograph |

### 4.6 What must not be presented as measured

The widely used Solar System Scope texture pack states that four of its maps (Ceres, Haumea, Makemake, Eris) are fictional and that unmapped areas of other bodies are "filled with fictional terrain". It is not used. Official archives also distribute non-measured renderings beside measured data — synthetic-colour Venus, an airbrushed Mimas — and these are catalogued with their true product type (A2 §7).

### 4.7 Catalogue record

Identifier · body · title · publisher · landing address · resolved file address · mission and instrument · product version · observation period · publication date · retrieval date · size · SHA-256 · licence · exact attribution text · coordinate system · latitude type · longitude direction and range · reference radius or datum · units, scale and offset · no-data value · product type · known gaps · and, for every derived tile set, the processing log with tool versions and commands.

### 4.8 Services

| Service | Role | Terms for an application | Risk noted |
|---|---|---|---|
| NASA GIBS | Earth imagery tiles | Intended for clients; acknowledgement text requested; no published rate limit | Individual satellites retire |
| NASA Solar System Treks | Moon, Mars and other bodies as tiles | "Available through the OGC RESTful WMTS protocol"; no terms or limits stated | Maintained but static since 2018–2019 |
| USGS Astrogeology (Astropedia; S3) | Global mosaics and elevation models as files; range requests honoured | Public domain; cite authors | Files are plain TIFF, not tile services: download or pre-tile |
| USGS STAC interface | Regional scenes as cloud-optimised files | CC0 | Scenes only, not global mosaics |
| EOX | Sentinel-2 cloudless tiles | Attribution mandatory; licence per year | Non-commercial from 2018 |
| NASA PDS nodes | Primary archives | NASA media terms | Updates freeze during US government shutdowns |
| Caltech Murray Lab | CTX mosaic | Free with credit | Single host |

No published rate limits were found for GIBS, Treks or EOX. The proxy therefore fetches with low concurrency and caches everything it fetches.

### 4.9 Preparation pipeline

Open-source tools throughout: GDAL 3.13 and PROJ 9.9, which includes the IAU 2015 planetary coordinate codes (A2 §8).

`download → verify checksum → record coordinate system → convert to the house convention → archival master → web tiles → one packed file per body`

- **House convention:** planetocentric latitude, east-positive longitude, −180° to 180°, heights relative to a stated datum. The principal risk in this pipeline is not tooling but coordinate conventions, which differ between products of the same body; every conversion is tested against known landmarks.
- **Elevation encoding:** Terrain-RGB first (a plain image any tool can produce); quantized-mesh later if needed.
- **Poles:** separate polar-stereographic tile sets for the Moon and Mars; equirectangular tiles degrade badly above about 80° latitude.
- **Packing:** one file per body, so that the Chromebook's file system is not flooded with small files.
- **Where it runs:** a 20 GB source file cannot be processed in a few gigabytes of memory except strictly windowed. The low-resolution base-map packs for the Chromebook tier are therefore built once in the development environment and delivered as verified downloads; whether they are hosted as release assets of the private repository or assembled on the device from the providers' own low-zoom tiles is decided in milestone M4. Larger tiers are prepared only when the owner has a drive to hold them.

### 4.10 Place names

The owner expects worlds with named, describable places. Official, openly available gazetteers supply them. These sources were checked only briefly on 22 December 2026 and are not covered by the annexes; exact files, sizes and licence wording are confirmed in Stage B. [D-51]

| Scope | Source | Content | Terms | Status |
|---|---|---|---|---|
| Moon, Mars, Mercury, Venus, moons, asteroids | IAU Gazetteer of Planetary Nomenclature (hosted by USGS) | Every officially named feature: name, feature type, coordinates, size, origin of the name. Per-body downloads as shapefile, KML and delimited text; east-positive, planetocentric coordinates. | US government site | Download formats confirmed from the site's own pages; a single all-bodies file was not confirmed |
| Earth — countries, regions, cities, physical features | Natural Earth | Country and region outlines; 7,342 populated places at its most detailed scale; named physical features; glaciated areas | Public domain | Confirmed |
| Earth — denser settlement names | GeoNames | Cities above a population threshold | Creative Commons Attribution; version to be confirmed | Optional |

Rules: names fade in with zoom and are searchable from the command bar; selecting a name shows its type, size and the origin of its name in a line or two; a longer description is never bundled or shown unasked — the card offers a link to open an encyclopedia entry in the browser. Names are data like any other and carry a catalogue entry.
## 5. Solar-system astronomical modelling strategy

### 5.1 Decision

Positions and orientations are computed by **NASA's SPICE toolkit (CSPICE N0067) through SpiceyPy 8.4.0 (MIT)**, running in one dedicated worker of the local back end. That service is the single source of astronomical truth; the browser interpolates what it is given and never computes ephemerides itself. [D-16]

| Candidate | Finding (A3) | Disposition |
|---|---|---|
| SpiceyPy on CSPICE, in the back end | Current; wheels for Linux x86_64 and ARM64; reference implementation used by missions | **Adopted** |
| CSPICE compiled to WebAssembly in the browser | `timecraftjs` stale since 2021; `cspice-wasm` is only a reserved name; `@rybosome/tspice` is credible but under a year old | Not adopted; re-evaluate later |
| `astronomy-engine` (JavaScript) | Accurate only to about one arcminute; no release since December 2023; not traceable to the JPL ephemerides | Rejected |
| Skyfield, jplephem | Independent readers of the same files | Used only as test-time cross-checks |
| ANISE | No ARM64 Linux build in its last twelve releases | Not used |
| JPL Horizons as the primary source | Online only; one request at a time; may not be embedded in a web page | Supplement only (§5.9) |

CSPICE is not thread-safe and keeps global state, so exactly one worker owns it and all requests are queued to it.

A circular-orbit animation is never substituted for these calculations. Orbit paths drawn in the scene are sampled from the ephemeris; orbital elements are shown only as read-outs labelled "osculating at this date".

### 5.2 Data files (kernels)

| Set | Contents | Size | Status |
|---|---|---|---|
| **Core** (installed by default) | Leap seconds (`naif0012.tls`); planetary constants and rotation models (`pck00011.tpc`); masses (`gm_de440.tpc`); planetary ephemeris (`de442s.bsp`); lunar orientation and frame kernels; high-precision Earth orientation; Mars's moons (`mar099s.bsp`) | **118.5 MB**, eight files | Measured |
| **Major moons** (added on demand) | Date-range excerpts (1950–2050 by default) of the Jupiter, Saturn, Uranus, Neptune and Pluto satellite kernels | About 0.4 GB | **Estimate by extrapolation, not measured.** To be measured before it is promised. |
| Major moons, official files | The smallest unmodified NAIF files that add the major moons | 2.54 GB | Measured. NAIF publishes no short versions; the Jupiter file alone is 1.14 GB. |
| Everything | Every current satellite kernel | About 13.9 GB | Not suitable for the present hardware |

Every kernel is listed in a manifest with name, size, checksum, source address, retrieval date, time coverage and, for excerpts, the recipe that produced it. Every ephemeris payload sent to the interface carries the manifest hash, so any displayed position can be traced to exact files. Loading the Core set took 27 ms and about 48 MB of memory in the test container; kernels are read on demand, so memory is not a constraint (measured on x86_64, not on the Chromebook).

**Coverage limits are real and are shown to the user.** The planetary file covers 1849–2150 (a 119.8 MB alternative covers 1550–2650); the Mars-moon file covers 1995–2050; the high-precision Earth orientation file is refreshed twice weekly by NAIF and the copy examined ends on 19 March 2027. A long-span lower-precision Earth file (1962–2126) is installed alongside it, the high-precision file is refreshed whenever the machine is online, and the interface states which is in use. Outside coverage the time control shows "no data" rather than extrapolating.

### 5.3 Time

- **Internal time:** seconds of Barycentric Dynamical Time past the J2000 epoch, as a 64-bit number.
- **Display:** UTC, converted by SPICE; other time scales on request.
- **Simulated clock:** an anchor (real instant, simulated instant) and a rate. Changing the rate re-anchors; nothing accumulates error.
- **Leap seconds:** the General Conference on Weights and Measures resolved in October 2026 that UTC becomes continuous from 20 May 2027. The current leap-second file is therefore very probably the last. Cortexa relies only on the kernels for the relation between time scales and makes no assumption of its own (A3 §5).

### 5.4 Reference frames and coordinates

These conventions are fixed once and used everywhere. [D-17]

| Purpose | Frame |
|---|---|
| Inertial positions | `J2000`, aligned with the International Celestial Reference Frame |
| Planets and moons, body-fixed | IAU frames from `pck00011.tpc` (the 2015 IAU report, the latest generic kernel) |
| Earth, body-fixed | ITRF93 from the high-precision kernel. The built-in simple Earth frame differs by about 9.6 km at the equator and is not used for surface work. |
| Moon, body-fixed | Mean Earth / polar axis frame, the frame of lunar maps |
| Surface coordinates | Planetocentric latitude and east-positive longitude internally; each body's customary display convention is stored in the catalogue |

IAU rotation models are accurate to roughly 0.1° and do not exist for many small moons. Where rotation is assumed (for example, synchronous rotation), the interface says so.

### 5.5 What the scene shows

A free-camera 3D scene has no single observer, so it shows **geometric** positions at the simulated instant. Corrections for light travel time and aberration are large at solar-system scale (Neptune's displacement is about 75,859 km) but belong only to observer-specific read-outs: sky views, sub-observer points, eclipse timing.

### 5.6 Service outputs and interpolation

| Output | Content |
|---|---|
| Body list | Identifier, parent, class, coverage |
| Ephemeris window | For a time span: position and velocity of each body relative to its parent at sample times (denser for fast moons); orientation as quaternions |
| Events | Eclipses and occultations, equinoxes and solstices, sub-solar points, local solar time, illumination angles at a site |
| Tags on every payload | Frame, time scale, correction flag, manifest hash |

The engine interpolates positions with Hermite polynomials in 64-bit arithmetic, composes the parent chain, and converts to camera-relative 32-bit values only at the last step (§3.3). An automated test compares interpolated values with direct SPICE evaluation across time rates and fails if the error exceeds the recorded bound.

### 5.7 Verification already performed

In the research container, three independent readers (jplephem, Skyfield, ANISE) agreed with CSPICE on `de442s.bsp` to about 7 mm (A3 §3). This supports acceptance criterion A1 of §21.3.

### 5.8 Body catalogue

- The catalogue is **generated from the kernels**, then enriched with physical parameters from the planetary constants file, the mass file and JPL's published tables. It is regenerated when kernels are updated, because counts change several times a year.
- As of December 2026 JPL lists **460 planetary satellites besides the Moon**: Mars 2, Jupiter 115, Saturn 293, Uranus 29, Neptune 16, Pluto 5. The researcher's own count of kernel identifiers differs by one for Jupiter and for Saturn and was not reconciled.
- Five dwarf planets are recognised (Ceres, Pluto, Haumea, Makemake, Eris). Only Pluto is in the standard kernels; the others, and any asteroid or comet, are obtained as small-body ephemeris files from JPL Horizons and cached.
- "All moons" is therefore achievable as a *catalogue with positions*. It is not achievable as imagery (§3.5, §4).

### 5.9 Online supplements

JPL Horizons and the Small-Body Database are used for small bodies, catalogue data and spot-check validation. JPL's fair-use policy allows one request at a time, asks for caching and forbids embedding the interfaces in a web page; calls are therefore made only by the back end, serially, and cached. The policy also asks automated clients to identify themselves with contact information. Cortexa sends a generic product name by default; whether to add a contact address is a setting left to the owner.

### 5.10 Deferred

Spacecraft trajectories from archived mission kernels, and Earth-orbiting satellites from published orbital elements with an SGP4 propagator, are added in Version 2.
## 6. Planetary environmental modelling strategy

### 6.1 One environment provider

All environmental information — for display, for placing a design, and for feeding a solver — comes from a single back-end interface. [D-20]

```
environment.query(body, location, time, quantities[])  →  EnvironmentSnapshot
   location = surface site (latitude, longitude, altitude)  |  orbital state  |  depth in an atmosphere
   each quantity → { value, unit, class, source, source_version, valid_for, uncertainty, conditions, status }
```

The same snapshot is shown in the context panel, frozen into an experiment's lock (§12.1) and handed to a solver adapter. Each body's profile lists which quantities exist for it; a quantity that does not apply (a surface pressure for Jupiter, a global magnetic dipole for Mars) is absent, not zero.

### 6.2 Provenance record

Every value carries the five-class label of §12.6 and this record (A4 §6):

| Field | Content |
|---|---|
| `source`, `source_version` | Citation, address or DOI, version, file hash, retrieval date |
| `valid_for` | Time span, altitude or depth range, region |
| `uncertainty` | As published, or the literal text "not stated by source". Never invented. |
| `conditions` | Solar-cycle phase, dust scenario, local time, shielding, as applicable |
| `status` | current · superseded · disputed · expired · out of range |
| `licence` | Terms, and whether the datum may be redistributed |

Rules:

1. A derived value takes the **weakest class in its chain**: a quantity calculated from an inferred model is displayed as inferred.
2. Outside its validity range a value is greyed and re-labelled approximated with an "extrapolated" flag. Expired models show a warning instead of silently continuing (the World Magnetic Model 2025 expires on 31 December 2029).
3. Model output is never labelled measured, however authoritative the model. Gridded mission products are measured only at their native sampling and interpolated elsewhere.
4. Scenario-driven outputs (a Mars dust year, future space weather) display the scenario name beside the number.
5. Disputed quantities list each named study. The interface offers no single "true" value.
6. A quantity with no source in the catalogue is not displayed.

### 6.3 Staged implementation

Stage 1 occupies well under 100 MB and uses only packages with builds for both x86_64 and ARM64 Linux (A4 §5).

| Stage | Earth | Moon | Mars |
|---|---|---|---|
| **1 — Lightweight core** (Version 1) | Point mass and J2; EGM2008 gravity truncated to degree ≤ 70; IGRF-14 (`ppigrf`) and WMM2025 magnetic field; US Standard Atmosphere 1976 below, NRLMSIS 2.1 (`pymsis`) above; solar irradiance 1361 W/m² scaled by inverse square; AE8/AP8 trapped radiation | Point mass and J2; GRAIL gravity truncated to degree ≤ 70; Diviner surface-temperature climatology (0.5°); published regolith constants; measured surface dose rate as a dated constant | Point mass and J2; GMM-3 gravity (full degree 120 is 0.9 MB); a simple exponential atmosphere **labelled approximated**; lander-site constants; measured radiation figures as dated constants |
| **2 — Location detail** (Version 1 where small; otherwise Version 2) | Higher-degree gravity raster; lithospheric field; space-weather history | Crustal magnetic-field map; polar illumination products from LOLA; a one-dimensional thermal model for arbitrary sites | Crustal magnetic field (Langlais 2019); dust climatology; thermal-inertia map |
| **3 — Heavy or conditional** | AE9/AP9-IRENE; links to SPENVIS and OLTARIS | Full-degree GRAIL fields; 5 m polar illumination | Mars Climate Database; NASA GRAM Suite |
| **Deferred** | Giant-planet atmospheres and fields beyond tabulated profiles; Jupiter's radiation belts; interior forward modelling; any shielding or dose-transport calculation | | |

Sizes verified in the research: IGRF-14, 42 kB; GMM-3, 0.9 MB; a degree-420 lunar field, 10.8 MB; full-degree lunar fields, 88–198 MB each.

### 6.4 Models with access conditions

None of these was found to carry an explicit nationality bar, but two sets of terms were not read in full. Cortexa bundles none of them; where the owner obtains one, the date of licence acceptance is recorded.

| Model | Condition (A4) | Treatment |
|---|---|---|
| NRLMSIS 2.x (upper atmosphere) | Research, academic and non-profit use; no sale of derived software or data (from a search summary; licence text not read in full) | Used for private, non-commercial work; the condition is recorded in the catalogue |
| Mars Climate Database 6.1 | Request form; no onward distribution; no commercial use; size unconfirmed | Stage 3. The owner files the request. Until then Mars's atmosphere is the approximated Stage 1 model, and says so. |
| NASA GRAM Suite | "General Public Release", obtained on request through NASA's software catalogue; C++ build | Stage 3 |
| AE9/AP9-IRENE | Public release ships Windows executables only; source on request, not redistributable | Stage 3; AE8/AP8 serves until then |
| ESA SPENVIS, NASA OLTARIS | Web services only; OLTARIS needs approval | Linked from the interface, not integrated |

### 6.5 Rules for particular bodies

- **Jupiter, Saturn, Uranus, Neptune.** No surface is drawn or implied. The environment is a function of pressure level: temperature, pressure, density and composition from tabulated probe and occultation profiles, with cloud layers at their published levels. A descending probe is shown against this profile; below the depth reached by measurement the display states that values are model extrapolations.
- **Mars and the Moon.** Crustal magnetic anomalies only (local fields of up to several thousand nanotesla on Mars; up to 718 nT in the mapped lunar data). Never a dipole.
- **Venus.** Surface conditions from the reference atmosphere; radar-derived surface; no intrinsic field.
- **Titan.** Atmosphere from probe data and the engineering model; subsurface ocean presented as disputed (§6.6).
- **Airless bodies.** Vacuum is stated as such; thermal conditions come from illumination and surface properties.

### 6.6 Interiors

Only Earth has a seismically well-constrained interior. The Moon and Mars are partly constrained and their values are still moving: the radius of Mars's core was published as 1830 ± 40 km in 2021 and revised to about 1650–1675 km in 2023 with a molten silicate layer; a solid inner core reported in 2025 is not independently confirmed. A December 2025 paper argues that Titan may have no subsurface ocean. Everything else rests on gravity, shape and theory (A4 §3).

Rules for cut-aways:

1. Every boundary states its method (seismic, geodetic, gravity inversion, theory) and publication year, and is drawn as a band whose width is the published uncertainty.
2. Three visual grades: solid line (well constrained), dashed (partly constrained), gradient without a line (speculative or physically diffuse). The cores of Jupiter and Saturn are gradients because they are dilute, not because of ignorance; the display says so.
3. Where published models disagree, a selector lists each named study. No blended picture is offered.
4. Earth's layer names and colours are not reused where a layer is not established: no "inner core" on Venus, no crisp "mantle" in a gas giant.
5. Uranus and Neptune carry the banner "illustrative — competing models".

### 6.7 Magnetic fields

Field lines are traced numerically by the back end from the published coefficients — not drawn as idealised dipole arcs — truncated at the degree the model resolves, with that degree shown. Lines of an internal-field model stop at a stated radius, with a note that the outer shape is governed by the solar wind. A bow shock or magnetopause, if shown, is an empirical surface for a named solar-wind pressure and carries the word "scenario" (A4 §4).

### 6.8 Radiation

In the first stages radiation is presented as **measured values with their date, place and conditions**, and as trapped-particle model fields for Earth. Cortexa does not compute dose behind shielding; that requires transport codes and is deferred. Two commonly quoted daily dose rates from the Curiosity rover's detector were recalled by the researcher but not confirmed against the source and **must not be displayed until checked**; only the round-trip figure (0.66 ± 0.12 Sv) is verified.

### 6.9 To resolve before Stage 1 is coded

1. The surface and cruise dose rates of §6.8.
2. Recommended lunar regolith and Martian soil property values from their primary handbooks.
3. A single cited source table for the mass parameter and J2 of every body.
4. The current version, size and exact terms of the Mars Climate Database (its site refused connections during research).

### 6.10 Known traps

- The package named `pymcd` on PyPI is a speech-processing metric, not a Mars Climate Database client.
- `pyshtools` is declared BSD-3-Clause on PyPI but GPL-2.0-or-later in conda-forge's metadata; unresolved. It also still ships IGRF-13, so `ppigrf` 2.2.0 is used for the geomagnetic field.
- The PyPI packages `igrf`, `wmm2020`, `geomag` and `nrlmsise00` are stale and are not used.

### 6.11 Site reports: making the place matter

Wherever the owner claims a site or drops a structure, the environment provider produces a **site report**: the conditions of that exact place, stated as consequences for what is being built. This is the mechanism that makes a launch base in Antarctica different from one in North America. [D-49]

| Quantity | Source | Shown as |
|---|---|---|
| Latitude, longitude, elevation | Terrain data | Position; height above datum |
| Ground slope and roughness under the footprint | Elevation tiles at the best available resolution | "Level", "sloping 6°", "too steep for this pad" |
| Gravity | Body gravity model | Weight of the structure here compared with Earth |
| Spin boost for launches | Rotation rate and latitude (about 465 m/s at Earth's equator, falling to zero at the poles) | "Launching east from here adds about 409 m/s" |
| Lowest orbit tilt reachable directly | Latitude | "Direct orbits from here are tilted at least 28°" |
| Daylight | Ephemeris and rotation | Hours of sun today; length of polar night or lunar night |
| Sun height and solar power | Ephemeris; irradiance scaled by distance | "A panel here yields about …" (Calculated) |
| Air: pressure, density, temperature aloft | Atmosphere model for the body, where one exists | Drag on ascent; "no air — no parachutes" |
| Surface climate on Earth: temperature range, wind | **Source to be selected in Stage B** — candidates are published climate normals or NASA's point-query service; neither was researched in the annexes | Until a source is integrated, Earth sites show no climate figures rather than guessed ones |
| Ice, land or sea | Natural Earth land, ocean and glaciated-area outlines; GEBCO for depth | "On ice sheet", "at sea" |
| Surface temperature on the Moon | Diviner climatology (Stage 2 of §6.3) | Day and night range |
| Line of sight to Earth or the Sun | Ephemeris and local horizon from terrain | "Earth is visible 54 % of the time" |

Each line carries its Real / Calculated / Illustrative mark. The report is short by default — five or six lines chosen for the kind of structure being placed — and expandable. Two reports can be pinned side by side. A report is frozen into any test run from that site (§12.1), so results always record the place they were obtained.
## 7. Engineering workshop architecture

### 7.1 Scope, stated candidly

The brief asks for a workshop in which a non-programmer can build "from scratch", parametrically, with assemblies, joints and materials. Read literally, that is a request for a parametric CAD program, which is the single hardest thing in this project. Funded, multi-year attempts at an interactive open-source web modeller have stalled or shut down (Fornjot, CADmium, the `opencascade.js` project itself) (A5 §4, §6, §15). Cortexa will therefore not attempt to equal FreeCAD or Onshape. It will provide a **form-driven "recipe" modeller** that is sufficient for the stated needs, and it will hand anything beyond that to FreeCAD through files. [D-23]

| Capability | Version 1 | Version 2 | Not planned |
|---|---|---|---|
| Primitives with exact dimensions (box, cylinder, cone, sphere, torus, wedge) | Yes | | |
| Parametric 2D profiles on a work plane (rectangle, circle, regular polygon, slot, points-defined polygon) → extrude, revolve | Yes | loft, sweep | |
| Booleans (join, cut, intersect), fillet, chamfer, shell, linear/polar pattern, mirror | Join, cut | The rest | |
| Named parameters and expressions with units | Yes | Design tables | |
| Assemblies with placements and explicit joints | Placements | Joints, limits, mass roll-up | General constraint solving in Version 1 |
| Freehand sketching with geometric constraints | | Candidate, using `planegcs` (LGPL) | Guaranteed |
| Free-form surfacing, sheet metal, 2D drawings | | | Use FreeCAD |
| Direct editing of imported exact geometry | Add / cut / drill / transform | Defeature | Feature recognition |

### 7.2 Geometry kernel and process model

- **Kernel:** Open CASCADE Technology (OCCT 8.0.x, LGPL-2.1 with exception), the only mature open-source boundary-representation kernel with STEP exchange (A5 §1). [D-21]
- **Access:** the Python library build123d (0.15.0, Apache-2.0), with CadQuery (2.8.0, Apache-2.0) as the recorded fallback. build123d is pre-1.0 and switched to a two-month-old OCCT binding (`nanocct`) in December 2026; the exact versions are pinned in the lockfile and upgraded only deliberately (A5 §3).
- **Isolation:** OCCT still crashes or hangs on some fillets, Booleans and unusual files. The kernel therefore runs only inside a supervised worker process, never inside the API process. A long-lived "warm" worker (JSON over standard input/output) serves interactive edits; batch operations such as import run as ordinary jobs (§2.5). A crash costs one operation, not the application.
- **The browser does display and picking only.** No geometry kernel runs in the front end.

### 7.3 Design representation: the recipe

No exchange format carries parametric history (A5 §7, §11). A design that must remain editable is therefore stored as its **recipe**: an ordered, schema-versioned list of typed features with parameters. [D-22]

```
recipe (JSON, schema_version)
├─ units           declared display units; every length carries a unit
├─ parameters      named values and expressions ("tank_radius = 4.5 m")
├─ features[]      { id, type, inputs, parameters, tags }   e.g. cylinder, extrude, cut, fillet
└─ selections[]    named faces/edges for joints, materials and boundary conditions
```

Regeneration pipeline, executed by the worker for every edit and every commit:

1. recipe → generated build123d script (stored for audit);
2. script → exact geometry (B-rep);
3. B-rep → display mesh (GLB) with a map from triangles to face and edge identifiers, for picking;
4. B-rep + material densities → property summary (volume, area, bounding box, mass, centre of mass, inertia).

Each committed revision stores **all** of these together with a stamp of the library and kernel versions, because regenerating an old recipe on a newer kernel is not guaranteed to reproduce identical geometry (A5 §11). Missions and experiments reference the stored result by hash and never re-evaluate.

**Stable references.** When a recipe is edited, the kernel's internal face numbering can change (the "topological naming problem"; FreeCAD's own mitigation "is not intended to fix every failure") (A5 §2). Cortexa stores each named selection as an intent rule ("the top face of feature F3", "edges of F3 parallel to Z") plus a geometric fingerprint (surface type, centroid, area). On regeneration the reference is re-resolved; if it cannot be resolved unambiguously, the dependent feature, joint or boundary condition is marked **broken** and shown to the user. It is never silently re-pointed.

### 7.4 Interaction model

- A feature tree on the left; a property form for the selected feature; exact numeric input beside every on-screen manipulator; live preview from the warm worker.
- Every edit is an edit to the recipe, so undo/redo is a history of recipe states. Working changes live in a mutable draft; **"Save version"** commits an immutable revision (§9.3).
- A guided build mode walks a first-time user through "choose a starting shape → set dimensions → add or remove material → name it → save a version". Templates are stored as data (worked example recipes), not as hard-coded aerospace objects, so the workshop is not tied to one industry.
- The viewport labels the asset class at all times: **Parametric** (has a recipe), **Exact geometry** (imported B-rep, no recipe) or **Mesh** (triangles only).

### 7.5 Assemblies

The Cortexa database, not the kernel, is the authority for assemblies. [D-26]

- An assembly is an asset whose revision contains **instances**: `{ asset_version_id, placement (translation in metres + unit quaternion, in the parent frame), optional joint, optional material override, name }`. Instances may themselves be assemblies.
- Joints are explicit and typed: rigid, revolute, prismatic, cylindrical, ball; each with axis, limits and current value, anchored to named selections on the two parts. This matches build123d's joint model, which deliberately has no solver (A5 §9).
- There is no general constraint solver in the first phases. If closed kinematic loops become necessary, CadQuery's constraint solve (Apache-2.0) or FreeCAD's assembly solver (LGPL, inside FreeCAD) are the candidates; adopting either requires a decision record.
- The kernel is used to build a compound for display, interference checks (Boolean common), mass roll-up and export.
- An instance pins an exact `asset_version_id`. Updating a part to a newer version is an explicit action that creates a new assembly revision.

### 7.6 Materials

There is no openly licensed aerospace materials database with design allowables: MMPDS is sold, MatWeb forbids reproduction, NCAMP and MAPTIS require registration (A5 §10). [D-27]

- Materials are versioned records. Each property (density, modulus, yield strength, conductivity, …) stores value, unit, temperature range, provenance class (§12.6) and source.
- The initial library is seeded only from sources whose terms permit it: NIST cryogenic property fits, FreeCAD material cards (honouring each card's own licence) and build123d's `bd_materials` (Apache-2.0).
- Every seeded value is labelled **"typical value — not a design allowable"**. The owner may add private materials with their own sources. Proprietary databases are never copied into Cortexa.

### 7.7 External programs

| Program | Role | Integration |
|---|---|---|
| FreeCAD 26.3 (LGPL-2.1+) | Optional external editor for work beyond the recipe modeller; reader of `.FCStd` files | File-based adapter: "Open in FreeCAD" exports STEP; the returned file is imported as a **new version**. Headless `FreeCADCmd` converts `.FCStd` to STEP. FreeCAD cannot be embedded in a web window (A5 §2). |
| Blender 5.3 (GPL) | Optional mesh repair and visual-asset preparation | Invoked as a separate program; never linked. Not part of the product. |
| Gmsh | Meshing for simulation (§11) | Separate process. |

None of these is required to run Cortexa. Each is installed only when its feature is first used.

### 7.8 The Hangar: ready-made structures

The owner wants to install things that already exist, not only things built by hand. The **Hangar** is a library of ready-made structures that can be dropped onto any site. [D-50]

| Source of a Hangar item | Description | Label |
|---|---|---|
| **Cortexa originals** | Generic structures authored as recipes and shipped with the game: launch pad, launch tower, tank farm, hangar building, habitat module, dome, solar field, antenna dish, landing pad, rover, cargo lander, a generic two-stage rocket. Each has a few adjustable sizes and stated mass, footprint and, where relevant, performance figures. | "Generic design" |
| **The owner's designs** | Anything built in the workshop or assembled from other items | The owner's name for it |
| **Imported models** | STEP, GLB, 3MF or STL files the owner obtains — including openly published models of real spacecraft — imported under their own terms (§8) | "Imported", with its source |

Rules:

- Cortexa does not ship recreations of real, proprietary vehicles. The owner may import any model they hold the right to use; the source and terms are recorded with it.
- Every Hangar item is an ordinary versioned asset (§9). Installing one creates an instance that pins the exact version, so improving a design later never silently changes what is already standing on Mars.
- An item declares what it needs from a site — footprint, maximum slope, and, for launch equipment, the properties the flight calculations use (mass, thrust, propellant). The site report checks those needs.
- Cortexa originals are deliberately simple shapes in Version 1. Visual richness grows with the hardware.

---

## 8. CAD import and export strategy

### 8.1 What each format actually carries

| Format | Exact geometry | Assembly tree | Names / colours | Units | Parametric history | Cortexa asset class on import |
|---|---|---|---|---|---|---|
| STEP (AP203/214/242) | Yes | Yes | Yes | Declared | **No** | Exact geometry |
| IGES | Surfaces; often unsewn | Weak | Partial | Declared | No | Exact geometry (with repair warning) |
| BREP (OCCT native) | Yes | No | No | None | No | Exact geometry |
| FreeCAD `.FCStd` | Yes | Yes | Yes | Yes | Yes, but only inside FreeCAD | Exact geometry (via FreeCAD); original kept |
| glTF / GLB | No (triangles) | Yes (nodes) | Yes | Metres, +Y up | No | Mesh |
| 3MF | No | Components | Yes | Declared (default mm) | No | Mesh |
| STL | No | No | No | **None** | No | Mesh |
| OBJ | No | Groups | Materials | **None** | No | Mesh |

Sources: A5 §7. OCCT reads only parts of AP242 and writes it in a draft schema; this is recorded as a limitation, not hidden.

### 8.2 Import workflow

1. **Preserve.** The original file is stored unmodified in the content-addressed store before anything else happens. It becomes version 1 of a new asset and can never be overwritten (§9).
2. **Identify.** Format, declared units and structure are read. Where a format has no units (STL, OBJ), the user is asked once, shown the resulting bounding-box dimensions for a sanity check, and the answer is recorded as an explicit assumption.
3. **Classify.** The asset is labelled *Exact geometry* or *Mesh* (§7.4). This label is permanent for that version.
4. **Derive.** A display mesh and a property summary are generated. For STEP assemblies the tree is mapped to Cortexa instances.
5. **Report.** Import warnings (unsewn surfaces, invalid solids, missing units, unsupported entities) are stored with the version and shown.

### 8.3 Meshes are a separate asset class

An imported triangle mesh has no faces, dimensions or features. Cortexa will state this in the interface and will never present a mesh as parametrically editable. [D-24]

| Operation on a mesh asset | Available |
|---|---|
| Inspect, measure, section, transform, scale with stated units | Yes |
| Use in assemblies and missions; assign a material and a declared mass | Yes |
| Boolean combination with other meshes (Manifold, Apache-2.0) | Later |
| Repair (holes, normals, duplicate faces) | Later, optional tools |
| Structural simulation | Only after volume meshing succeeds, labelled "mesh-derived geometry" |
| Edit dimensions or features | **No** |

**Reconstruction.** Conversion of a mesh to a faithful exact solid works only for simple prismatic shapes; FreeCAD's own reverse-engineering workbench states that it has no such functionality, and the newer primitive-fitting tools are weeks to months old with self-reported claims only (A5 §8). The supported route is therefore **re-modelling over the mesh**: the mesh is shown as a ghosted reference while the user builds a new parametric asset, and the deviation between the two is measured and stored. Any automatic "convert to solid" result, if ever added, is a new derived asset with a stated fitting error.

### 8.4 Export

The exchange formats are fixed as follows. [D-25]

| Target | Format | Notes |
|---|---|---|
| Other CAD programs | STEP | Exact geometry, assembly tree, names, colours, units |
| Visualisation, Blender | GLB | Metres, +Y up |
| 3D printing | 3MF (preferred), STL | Units stated; STL export records the unit in the file name and export log |
| Another Cortexa installation, or archive | Asset bundle (zip) | Manifest, recipe, generated script, B-rep, GLB, properties, version stamp, original import |

Every export is logged with the exact source version.

### 8.5 Units and axes

- Scene, physics and API values are SI (metres, kilograms, seconds).
- Recipes store every length with an explicit unit. The kernel evaluates in millimetres (the OCCT and STEP convention); conversion happens at one tested boundary.
- Axis conventions are converted at import and export (glTF is +Y up; the workshop is +Z up). A round-trip test for each format is part of the acceptance suite (§21).

### 8.6 Hand-off to simulation

Exact geometry goes to the mesher as STEP or BREP. Boundary-condition regions are carried as the recipe's named selections, which become mesh groups. Names that survive regeneration exist only because Cortexa creates them at recipe level; the kernel does not preserve them (A5 §13).

---

## 9. Persistent project and asset management architecture

This section answers Part III of the brief. It is built first, in Stage 0, because every later capability writes into it.

### 9.1 Principles

1. **The database is the record.** Nothing about the owner's engineering universe depends on an AI conversation, a browser session or a file name.
2. **Identity is separate from version.** An asset is a stable identity; its versions are immutable.
3. **Nothing is overwritten.** Committed versions, experiment records and the event log are append-only, enforced by database triggers rather than by application discipline.
4. **References are exact.** Any reference from an assembly, mission or experiment stores an exact version identifier.
5. **One writer.** Only the back-end process writes the database. Workers never open it.
6. **Open, recoverable formats.** A project can be exported as a self-describing bundle that outlives the application.

### 9.2 Storage layout

Source code and user data are structurally separate; user data cannot enter the Git repository because it does not live inside it.

```
~/CortexaData/                     (location chosen at installation; may be an external drive)
├─ db/cortexa.sqlite               system of record (SQLite, WAL mode)
├─ db/cache-index.sqlite           disposable indexes (tile cache, derived data)
├─ assets/blobs/sha256/aa/bb/…     content-addressed files: imports, B-rep, GLB, recipes
├─ runs/<run_id>/                  job directories: inputs, logs, raw solver output
├─ datasets/                       scientific datasets held locally (§4, §15)
├─ cache/tiles/                    streamed tiles; size-capped; disposable
├─ backups/                        local snapshots (§15.4)
└─ logs/
```

Files are ingested by streaming to a temporary file while hashing, then an atomic rename; identical content is stored once; a stored file is never modified. Deletion happens only through an explicit, logged purge that first proves the content is unreferenced. [D-06]

### 9.3 Core data model

| Table | Purpose | Mutability |
|---|---|---|
| `project` | Name, description, status (`active`, `paused`, `archived`), timestamps | Mutable fields; changes logged |
| `asset` | Stable identity: owning project, name, kind (`part`, `assembly`, `material`, `document`, `mesh`) | Mutable name only |
| `asset_version` | One immutable revision: parent version(s), label ("v0.3"), message, lifecycle state, manifest hash, asset class | **Immutable** after commit |
| `version_file` | Files of a version: logical path, role (`original`, `recipe`, `brep`, `display`, `properties`), content hash | Immutable |
| `blob` | Content hash, size, media type | Immutable |
| `assembly_instance` | Instances inside an assembly version (§7.5) | Immutable |
| `asset_draft` | The mutable working copy of an asset between commits | Mutable |
| `mission`, `scenario`, `mission_node`, `dependency`, `requirement` | §10 | Definitions mutable; evaluations immutable |
| `experiment`, `experiment_lock`, `result_metric`, `job` | §12 | Immutable once completed |
| `dataset`, `dataset_version` | Scientific data catalogue (§4) | Versions immutable |
| `issue` | Unresolved engineering issues per project, linked to assets, missions or experiments | Mutable; history logged |
| `workspace_state` | Per-project interface state: layout, camera, simulated time, selection, layers, open items | Mutable |
| `site`, `installation` | Claimed places and the structures standing on them (§10.7) | Sites mutable; installations pin exact versions; removals keep history |
| `note` | Chronicle entries and the owner's own notes (§13.8) | Append-only with edits as new revisions |
| `event_log` | Append-only audit trail; each row carries the hash of the previous row | Append-only |

Identifiers are time-ordered UUIDs (UUIDv7). Semi-structured payloads (solver settings, environment snapshots, recipes) are JSON with a `schema_version` field, validated on write and up-converted on read. Names, notes and experiment descriptions are indexed for full-text search. [D-05]

### 9.4 Version semantics

| Concept | Meaning in Cortexa |
|---|---|
| **Draft** | Mutable working copy. Autosaved. Not referenceable by missions or experiments. |
| **Commit ("Save version")** | Creates an immutable `asset_version` whose parent is the version the draft started from. |
| **Label** | Human name for a version ("v0.3 — revised tank"). Labels can be added; versions cannot be changed. |
| **Branch** | A second child of the same parent. Version history is a graph, not a line. |
| **Clone** | A new asset whose first version records `derived_from` another asset's version. Used to start a variant in another project. |
| **Lifecycle** | `draft → released → superseded`. Releasing freezes nothing further (a version is already immutable); it marks the version as the one others should use. |
| **Restore** | "Return to v0.2" creates a new draft from v0.2. History is never rewound. |
| **Original import** | Always version 1, immutable. "Never overwrite the only copy" is therefore structural (brief §9). |

### 9.5 Projects

- Projects are independent containers. Opening, closing or switching a project changes only which `workspace_state` is loaded; no other project's data is touched.
- The project dashboard shows status, last activity, open drafts, running jobs, and the count of unresolved issues and of broken or stale dependencies (§10.3). This satisfies the brief's requirement to see which projects are active, paused or have unresolved engineering issues.
- An asset belongs to one project but may be **referenced** from any project or mission. A "where used" query lists every assembly, mission and experiment that pins a given version.

### 9.6 Comparing versions

| Comparison | Method |
|---|---|
| Parametric | Difference between two recipes: parameters and features added, removed, changed |
| Properties | Table of volume, mass, centre of mass, bounding box, with deltas |
| Geometric | Side-by-side and overlaid display with a colour map of surface deviation; Boolean difference volume where both are exact solids |
| Assembly | Instances added, removed, re-pinned or moved |

### 9.7 Integrity and evolution

- Immutable tables reject updates and deletes at the database level.
- The hash-chained event log makes truncation or silent editing detectable.
- A periodic scrub re-hashes stored files and reports any mismatch.
- Every schema migration is preceded by an automatic backup and tested against stored fixture databases from earlier versions. History is never rewritten in place.
- Start-up checks refuse to run if the data root is on a cloud-synchronised or network folder (a known cause of SQLite corruption) or if the SQLite version predates the write-ahead-log corruption fix (3.51.3) (A8 §4).

---

## 10. Cross-project dependency and mission architecture

### 10.1 Concepts

| Concept | Definition |
|---|---|
| **Mission** | A named objective that connects assets from one or more projects. |
| **Scenario** | One variant of a mission (for example "150 t cargo, Shackleton rim, 2031"). Scenarios are compared with one another. |
| **Node** | A participant: vehicle, facility, payload, resource, location or activity. A node may reference an asset. |
| **Dependency** | A typed, directed edge between nodes: *transports*, *delivers to*, *requires*, *enables*, *supplies*. |
| **Requirement** | A checkable statement attached to a dependency, for example "payload capacity to lunar surface ≥ 100 t". |
| **Evidence** | What supports a requirement: a declared property of a pinned version, or a specific experiment result. |
| **Location** | A body plus either a body-fixed site (latitude, longitude, altitude, frame) or an orbit (state or elements at an epoch, frame), with a time or time window. |

### 10.2 Manifest and lock

Borrowed from software package managers (A8 §5). [D-36]

- The scenario is a **manifest**: it names assets and, optionally, a policy such as "follow the latest released version".
- Running an evaluation or experiment produces a **lock**: the exact asset version identifiers and file hashes, dataset versions, environment snapshot and solver versions. The lock is stored immutably with the result.
- "Repeat the same test" reuses the lock. "Test again with the updated vehicle" re-resolves the manifest into a new lock and a **new** result. The earlier result is untouched.

This is how the brief's rule — a mission always retains the exact design versions with which it was originally tested — is met.

### 10.3 Dependency status

The brief requires three states. Two more are derived automatically, because without them a "satisfied" dependency would silently remain green after its vehicle changed.

| Status | Meaning | Set by |
|---|---|---|
| **Assumed** | Asserted by the user; no evidence attached | User |
| **Incomplete** | Evidence required but missing, partial or not yet run | System |
| **Satisfied** | Evidence exists, was produced with the currently pinned versions, and meets the requirement | System |
| **Violated** *(derived)* | Evidence exists and does not meet the requirement | System |
| **Stale** *(derived)* | Was satisfied, but a pinned version, environment or dataset has since changed | System |

A status always shows what it rests on: the evidence item, its fidelity level and its evidence grade (§11.1). A dependency satisfied only by a Level 1 calculation says so.

### 10.4 Examining consequences

"Changing the cargo capacity of the selected vehicle should allow the user to examine consequences" is implemented as **budget propagation**, not as simulation:

1. Asset versions expose declared or computed properties (dry mass, propellant mass, payload capacity, volume, power, delta-v from the rocket equation).
2. Requirements are predicates over those properties and over experiment results.
3. When a scenario is re-pinned to a different version, the affected requirements are re-evaluated and the interface shows a **difference view**: which dependencies changed status, which budgets moved and by how much.
4. Nothing recorded is altered; the re-evaluation is a new, stored evaluation.

Budget propagation is bookkeeping at Level 1. It is labelled as calculated from declared properties and never presented as a mission simulation.

### 10.5 The owner's example, expressed in this model

```
[Vehicle: heavy cargo lander @ v0.4]──transports──▶[Payload: habitat module set]
        │ requirement: payload to lunar surface ≥ 100 t   (evidence: experiment E-17, Level 2)
        ▼ delivers to
[Location: Shackleton rim site]──hosts──▶[Facility: lunar base @ v0.2]
                                              │ requires: delivered mass ≥ 80 t (status: satisfied)
                                              ▼ supplies
                              [Vehicle: surface transporter @ v0.1]──distributes──▶[Facility expansion]
                                              requirement: range ≥ 12 km  (status: ASSUMED)
```

Re-pinning the lander to v0.5 with a smaller payload turns the first requirement *stale*, then *violated* once re-evaluated, and the base expansion downstream becomes *incomplete*. The scenario recorded against v0.4 remains exactly as it was.

### 10.6 Phasing

| When | Mission capability |
|---|---|
| Version 1, Stage D | Missions linking sites, vehicles and cargo; dependencies; the five statuses; exact pinning; where-used |
| Version 2 | Requirements evaluated automatically against properties and test results; difference view; timelines, resource flows, multi-vehicle campaigns; trajectory legs from the numerical engine |

### 10.7 Sites and holdings

A **site** is a claimed place: a body, a position, a name the owner gives it, and everything installed there. Sites are first-class records in the registry. [D-49]

| Record | Content |
|---|---|
| Site | Body; latitude, longitude, elevation; frame; name; date claimed; project |
| Installation | A structure at a site: the pinned asset version, position and heading within the site, date installed, state (planned, standing, removed) |
| Holdings | Derived, never stored separately: all sites and installations, counted per world, drawn on the system map and the home view (§13.4) |

- A site belongs to a project but is visible from the whole solar system; missions link sites to one another (§10.1 "Location").
- Removing a structure marks it removed and keeps its history. Nothing the owner built disappears from the Chronicle.
- A launch is flown *from a site*, with that site's report as its conditions; a delivery arrives *at a site*. This ties the proving ground to the map.

Version 1 has no resources, money or construction time: the owner asked to build freely. A rules mode with budgets and supply could be layered on later without changing this model, and is left as the owner's future choice.
## 11. Physics and engineering solver integrations

### 11.1 Fidelity and evidence are two different things

The brief defines four levels on a single ladder, ending in "Level 3 — validated engineering analysis". That ladder conflates two independent questions: *what kind of model produced the number* and *what evidence supports it*. A closed-form rocket-equation result can be thoroughly verified; a computational fluid dynamics run can be numerically sophisticated and wrong. Cortexa therefore records two attributes for every result. [D-28]

| Axis | Grade | Meaning |
|---|---|---|
| **Fidelity** | L0 Visual | Appearance and placement only. No physics claim. |
| | L1 Simplified model | A named closed-form or reduced model with stated assumptions. |
| | L2 Numerical solution | Produced by an external numerical solver on a discretised model. |
| **Evidence** | E0 None | The calculation ran. Nothing more is claimed. |
| | E1 Verified | On this installation, the same pipeline reproduces listed published benchmarks within a stated tolerance; for L2, a mesh-convergence result exists for this model. |
| | E2 Compared with physical data | A documented comparison with relevant measurements, with quantified difference and uncertainty. |

Mapping to the brief: Level 0 = L0; Level 1 = L1; Level 2 = L2; **Level 3 = L2 with E2**. Cortexa cannot produce E2 from its own evidence: it requires physical test data that the owner attaches, or a published experimental comparison for the same class of problem. The word "validated" is reserved for that case and its scope is always printed beside it (A6 §8). "E1 Verified" is a statement about the correctness of the calculation pipeline for a class of problem; it says nothing about whether the user's loads, constraints and material data represent reality.

### 11.2 One source of numerical truth

All physics is computed in the Python back end or its workers. The front end displays and interpolates; it does not compute engineering results. [D-29]

This departs from one research recommendation (an orbit propagator inside the browser, A7 §1). The reasons: one implementation to verify instead of two; reference tests run in one language against published values; and on the same machine a request to the local back end costs milliseconds. The decision is revisited if interactive trajectory editing exceeds a 100 ms response.

### 11.3 Solver adapter contract

Every external tool is integrated through the same adapter, so that tools can be added or replaced without touching the rest of the system.

| Step | Responsibility |
|---|---|
| `describe` | Report tool name, exact version, build and licence for the experiment record |
| `preflight` | Validate inputs before any computation; refuse incomplete models with a plain-language reason |
| `prepare` | Write solver input files into the job directory from the locked inputs |
| `run` | Start the solver as a supervised subprocess (§2.5); stream progress |
| `parse` | Convert results to the archival format and extract named metrics |
| `classify` | Map exit codes, logs and checks to an outcome class (§12.4) |
| `benchmarks` | The published cases this adapter must reproduce to earn E1 |

Engines with conflicting dependency pins run in separate locked environments (for example, GMAT's Python interface supports only Python 3.10–3.12) (A7).

### 11.4 Integration plan

| Capability | Tool (version; licence) | Fidelity | When | Notes |
|---|---|---|---|---|
| Orbital elements, two-body motion, Lambert transfers, rocket equation, delta-v budgets | Cortexa-owned Python (NumPy/SciPy) | L1 | Version 1 · D | Verified against textbook worked examples and one independent library |
| Fluid and propellant properties | CoolProp (MIT) | L1 | Version 2 | In-process |
| Linear static stress, pressure loading | **CalculiX 2.24** (GPL-2.0+) with **Gmsh 4.15.2** (GPL-2.0+) | L2 | Version 1 · E | First external solver. Separate executables. |
| Modal, buckling, conduction, thermal stress, enclosure radiation | CalculiX | L2 | Version 2 | Same adapter |
| Rocket performance from propellant choice | **NASA CEA 3.3.4** (Apache-2.0) | L1 | Version 2 | NASA's 2026 re-implementation with official Python bindings; makes RocketCEA unnecessary |
| Gas mixtures, reaction kinetics | Cantera 3.2 (BSD-3) | L1–L2 | Version 2 | In-process |
| Numerical propagation: n-body, spherical-harmonic gravity, drag, radiation pressure, finite burns | **TudatPy 1.1.0** (BSD-3) | L2 | Version 2 | Primary engine. conda only; **no ARM64 Linux build** (A10) |
| Independent reference for trajectory results | **NASA GMAT R2026a** (Apache-2.0) | L2 reference | Version 2 | Headless, one process per job. Used to cross-check, not to drive the interface |
| Fallback numerical propagation | Orekit 13.1 via `orekit-jpype` (Apache-2.0) | L2 | If needed | Requires a Java runtime; installable on ARM64 |
| Ascent to orbit | Cortexa-owned 3-degree-of-freedom point-mass model | L1 | Version 1 · D | Earth first, because the owner's first example is an Earth launch base; then the Moon and Mars. Point-mass model with drag, gravity and spin boost; labelled Calculated |
| Optimised ascent | Dymos 1.16 / OpenMDAO 3.46 (Apache-2.0) | L2 | Version 2 | |
| Attitude dynamics | Basilisk 2.13 (ISC) | L2 | Version 2 | |
| Entry and descent | Cortexa-owned 3-DOF ballistic/lifting model with correlation heating | L1 | Version 2 | Parachutes, ablation, guidance and 6-DOF entry are explicitly deferred |
| Rover mobility on soil | PyChrono 10.0 (BSD-3) or MuJoCo 4.2 (Apache-2.0) | L2 / L1 | Version 2 | |
| System-level spacecraft thermal | Cortexa-owned lumped-node network; view factors from `pyviewfactor` (MIT) | L1 | Version 2 | No mature open-source equivalent of the commercial tools exists (A6 §4) |
| Aerodynamics | SU2 8.6 (LGPL-2.1), then OpenFOAM | L2 | Version 2 | See §11.6 |
| Two-way coupled physics | preCICE (LGPL-3.0) | L2 | Version 2 | Only for a specific case where coupling demonstrably changes the answer |
| Local-scale interactive sandbox (driving, contact) | Rapier or Jolt in the browser | L1, watermarked | Version 2 | Single precision; unsuitable for orbital motion (A7 §7). The only permitted exception to §11.2, and it never produces recorded engineering results [D-35] |

**Rejected or not adopted:** Code_Aster (no macOS build; only the development line is packaged for Windows; steep learning curve), MOOSE, deal.II, FEniCSx and Elmer (frameworks requiring the physics to be written, or heavy installations), RocketCEA (superseded), poliastro and hapsira (archived or dormant), Nyx (AGPL-3.0), lamberthub (GPL-3.0; usable as a test oracle only) (A6 §1, A7 §1).

### 11.5 Results display

Solver output is converted in Python to VTK unstructured-grid files (VTU), which are the archival analysis format. For display, the surface is extracted with PyVista and sent to the Three.js engine as triangles with per-vertex values; colour mapping, the deformation scale factor and the legend are applied in the engine. vtk.js is not used: it has no unstructured-grid reader (A6 §6). [D-31]

Overlays offered for structural results: von Mises stress, displacement magnitude with a stated scale factor, principal stresses, temperature, and margin against a named allowable. A margin is labelled "margin against [named allowable] under stated assumptions", never "safe".

### 11.6 Fluid dynamics: an honest position

Fluid dynamics is deferred to the last engineering phase, for three reasons established in the research (A6 §3): [D-34]

1. OpenFOAM has no native build outside Linux, and no official hardware sizing exists; the only figures found are forum heuristics.
2. A non-expert cannot safely automate the choice of turbulence model, near-wall meshing, or the judgement that a result is converged and independent of the mesh.
3. On the owner's present hardware class (§14), three-dimensional cases of useful size are unlikely to be practical. No performance figure is claimed, because none has been measured.

When introduced, it will be through curated, bounded templates (for example, axisymmetric flow over a body within a stated Mach and Reynolds range), each with its own benchmark, and any use outside the template range will be classified "unvalidated approximation".

### 11.7 Body-specific models

The environment in which a vehicle operates is supplied by the environment provider (§6), not hard-coded in the vehicle model. Launch from the Moon uses vacuum and lunar gravity; from Mars, the Martian atmosphere model, gravity and ambient-pressure effects on thrust; from Earth, atmosphere, drag and maximum dynamic pressure. A visual launch animation that is not driven by a recorded trajectory calculation is watermarked "illustrative animation".

---

## 12. Experiment management and validation architecture

### 12.1 The experiment record

Every simulation, calculation or evaluation that produces a number the user may rely on is stored as an immutable experiment record. [D-37]

| Group | Fields |
|---|---|
| Identity | Experiment id, project, mission/scenario (if any), title, purpose, timestamps |
| Lock | Exact asset version ids and file hashes; material versions; dataset versions; environment snapshot; recipe hashes |
| Set-up | Initial conditions, boundary conditions, loads, mesh settings, numerical settings, units |
| Execution | Solver name, exact version and build; environment lockfile hash; machine description; start, end, exit status; job directory |
| Outputs | Named metrics with units; result files (hashes); logs |
| Assessment | Fidelity grade, evidence grade, outcome class, warnings, assumptions, known limitations, uncertainty statement, credibility summary |
| Lineage | The experiment this one repeats or varies, and what was changed |

The record's data model maps one-to-one onto the W3C PROV concepts of entity, activity and agent, so that it can later be exported in a standard research format. No external experiment-tracking framework is embedded (A8 §6).

### 12.2 Lifecycle

`set-up (draft) → pre-flight check → lock → queued job → run → ingest → classify → assess → immutable record`

- The set-up is a short checklist, not a wizard. Defaults are visibly marked as defaults.
- The lock is taken at the moment of submission. Later edits to assets do not affect a queued or completed run.
- Workers never write to the database. On completion the back end ingests outputs into the content store and writes the record in one transaction.
- A failed, cancelled or lost run is also a record. Nothing is retried silently.

### 12.3 What "reproducible" means here

The brief requires every experiment to be reproducible. The defensible definition is: **the record contains everything needed to run the same computation again in the same pinned software environment**. Bit-identical results across different kernel, solver or operating-system versions cannot be guaranteed and are not claimed. Each record therefore stores its own outputs permanently, and a "re-run" is a new experiment whose difference from the original is itself a recorded result.

### 12.4 Outcome classification

A run is classified by passing a fixed sequence of gates: **input → data → mesh → convergence → numerical sanity → engineering assessment**. Only a run that passes every numerical gate can reach an engineering verdict. This implements the brief's rule that a failed simulation is not a statement about the physical design.

| Outcome class | Typical evidence | What the interface says |
|---|---|---|
| Invalid or incomplete input | Pre-flight fails; solver rejects the input; unconstrained rigid-body motion | "The model definition is incomplete: …" |
| Insufficient scientific data | A required property or environment value is missing, extrapolated or of low pedigree | "Not enough data to run this honestly." |
| Mesh-related failure | Mesher fails; inverted or very poor elements; results change strongly between mesh levels | "Mesh problem — not a verdict on the design." |
| Solver convergence failure | Iteration limit; repeated increment cut-backs | "The solver did not converge. There is no result." |
| Numerical instability | Not-a-number values, residual blow-up, singular matrix, implausible magnitudes | "Numerically unstable run. There is no result." |
| Unvalidated approximation | Model used outside its verified range (for example, linear analysis with large strains) | "Outside the verified range. Treat as indicative only." |
| Design exceeds a limit under stated assumptions | Converged, mesh-checked result exceeds a named allowable | "Under these assumptions the design exceeds …" |
| Completed within limits under stated assumptions | Converged, mesh-checked, within the named allowables | "Under these assumptions the design remains within …" |
| Unclassified solver failure | Anything the adapter does not recognise | Reported as such; never interpreted |

**Actual physical failure** is never asserted from simulation alone. It can be recorded only from physical test data. Equally, "completed within limits" is never rendered as "safe".

### 12.5 Verification suite

At installation and after every upgrade of a solver, mesher or kernel, Cortexa runs a verification suite on the owner's machine and stores the achieved errors and software versions. The suite status is visible in the application, and the E1 grade is available only for analysis types whose benchmarks currently pass.

| Area | Benchmarks |
|---|---|
| Structural | NAFEMS LE1 and LE10; thick-walled cylinder under pressure (Lamé solution); cantilever deflection and first natural frequency (beam theory); constrained-bar thermal stress; a subset of the official CalculiX tests |
| Thermal | One-dimensional steady conduction (closed form) |
| Orbital mechanics | Textbook worked examples (Vallado, Curtis); agreement with JPL Horizons vectors; the NASA engineering-safety 6-DOF check cases where applicable; energy and angular-momentum conservation; time-step convergence order |
| Ephemerides and frames | Positions and orientations against JPL Horizons at fixed epochs (§5) |
| Geometry | Volumes and mass properties of primitives against closed forms; format round-trips |

The reference values for NAFEMS LE1 and LE10 were obtained from vendor documentation, not from the NAFEMS publication; they are to be confirmed against the primary source before the suite is frozen (A6, gaps).

For every user analysis at L2, an automatic three-level mesh-convergence check is offered, reporting the apparent order of convergence and a grid-convergence index for the selected outputs, with an explicit "not converged with mesh" outcome.

### 12.6 Provenance of displayed values

Every value stored in Cortexa carries one of five classes. On screen they are condensed to three plain labels — Real, Calculated, Illustrative — with the full class one click away (§13.6). [D-19]

| Class | Definition | Example |
|---|---|---|
| **Measured** | Directly observed by an instrument; dataset and version cited | Lunar elevation from the LOLA altimeter |
| **Calculated** | Computed from stated inputs by a stated model | Surface gravity from a gravity-field model at a location |
| **Inferred** | Deduced indirectly from other observations through a model | Core radius of Mars from seismology |
| **Interpolated** | Estimated between measured or modelled points | Elevation between altimeter tracks; temperature between tabulated altitudes |
| **Approximated** | Simplified estimate with known error, used where nothing better is integrated | Equilibrium temperature from a single-node energy balance |

### 12.7 Uncertainty and credibility

Each result is reported as a best estimate with an uncertainty statement and a short credibility summary structured on NASA-STD-7009B (2024), which reports factors without setting pass thresholds (A6 §8):

- **Use assessment:** is this analysis type inside the verified envelope?
- **Input pedigree:** where each material property, load and environment value came from, by provenance class.
- **Uncertainty characterisation:** stated, estimated from sensitivity runs, or "not characterised".
- **Results robustness:** mesh convergence; sensitivity to the principal inputs.
- **Technical review:** none. Cortexa is a personal tool; the summary says so.
- **Process:** versions and hashes are complete.

### 12.8 Search and comparison

Experiments are searchable by project, asset, version, mission, solver, outcome class, grade and free text. Any two or more runs can be pinned and compared: inputs side by side with differences highlighted, metrics in a table with deltas, and result overlays in a split view. Comparison "under identical conditions" is enforced by showing explicitly which locked inputs differ.

---

## 13. User interface structure

### 13.1 Character: a game of ownership, not a course

The owner's direction is explicit: Cortexa must be fun, visually striking, and learned by playing — "not an educational magazine". The interface is therefore designed as a sandbox game. [D-40]

| Rule | In practice |
|---|---|
| The world fills the screen | Panels are few, small and dismissible. Beauty and motion come first. |
| Plain words | "Build", "Test", "Holds", "Fails" — no jargon on the surface. Technical terms live one click down. |
| Consequences, not explanations | A site shows what it *does* to a plan. Text never appears to instruct. |
| Nothing unprompted | No tutorials, pop-up lessons, quizzes, scores for knowledge or reading assignments. A first-run hint strip (move, select, build) can be switched off and never returns. |
| "What is this?" on request only | Any name or number has a one-line answer when the owner asks. It is never longer than two sentences by default. |
| The owner's presence is visible | Sites, structures and flights appear in the world and on the system map. The solar system visibly fills with what has been built. |

Removed from version 1.0 of this blueprint: three-depth explanations, glossary linking, guided investigations with prediction steps, the laboratory notebook and the adjustable guidance level.

### 13.2 The frame

| Position | Element |
|---|---|
| Top left | Where am I: *Solar System › Earth › Antarctica › Base Aurora › Pad 1* |
| Top centre | Search and command bar: any world, named place, site, structure or action |
| Top right | **Holdings** counter (sites, structures, flights); activity indicator for running jobs |
| Left rail | Mode selector; map layers |
| Right | Card for whatever is selected (collapsible) |
| Bottom | Time: date, speed in words ("1 day per second"), play, pause, jump to an event |

### 13.3 Five modes

| Mode | What the owner does there | Internal module |
|---|---|---|
| **Explore** | Fly anywhere; find named places; see conditions; claim sites | world, data, environment |
| **Build** | Open the Hangar; install ready-made structures; make and edit designs; assemble | geometry |
| **Missions** | Link sites, vehicles and cargo into plans; see what depends on what | missions |
| **Test** | Launch, transfer, stress-test; watch outcomes; compare attempts | simulation, experiments |
| **Chronicle** | The automatic history of the owner's solar system: what was built, where, when; versions; past tests | registry |

Switching mode never changes project. [D-38] Switching project restores that project's own camera, date, selection and open items. Sources, licences and the data catalogue sit under a single "Under the hood" entry in settings, out of the way.

### 13.4 Home: "Your Solar System"

The opening view is the system map with the owner's holdings marked on it: a glowing point for each site, a count per world, and the most recent activity. Selecting a point flies there. This is the game's sense of ownership, and it is generated entirely from the registry (§10.7).

### 13.5 Selecting and installing

- **Selecting** anything — a world, a named place, a site, a structure, a flight — fills one card with a few key facts and actions. Two more tabs exist and stay closed until wanted: *Details* and *Sources*.
- **Installing** is one gesture: open the Hangar, pick a structure (ready-made or the owner's own), drop it on the ground. It settles on the real terrain, shows its footprint and the slope beneath it, and the site report (§6.11) immediately shows how that structure fares there.
- **Comparing places** is built in: pin two sites and see their reports side by side — the direct answer to "Antarctica or North America?".

### 13.6 Honesty without homework

The integrity rules of §12 are kept in the stored record and simplified on screen. [D-19]

| On screen | Meaning | Underneath |
|---|---|---|
| **Real** | Observed by an instrument | Measured |
| **Calculated** | Worked out from real data by a stated method | Calculated, inferred, interpolated |
| **Illustrative** | A stand-in or an estimate; treat as a picture, not a fact | Approximated; anything outside its valid range; cosmetic animation |

A small mark beside a value or layer carries the label; the full five-class record, source, date and uncertainty are in the Sources tab. Test results appear as a plain verdict — **Holds**, **Fails**, **No answer** (with the reason in a phrase: "the mesh was too coarse", "the numbers ran away") — with grades and assumptions in Details. A flight shown without a calculation behind it carries the Illustrative mark.

### 13.7 Travel and spectacle

- One camera everywhere: it orbits whatever is in focus and moves faster the farther away it is. Fly-to transitions zoom out, travel and zoom in, and can be interrupted.
- Time-lapse: sunrises, seasons, eclipses, orbits. "Jump to" the next eclipse, sunrise at a site, or a launch window.
- **Photo mode**: hide the interface, frame the shot, save the image.
- Place names fade in with zoom on every mapped world (§4.10).
- A "true scale" switch wherever sizes or distances are exaggerated for visibility.
- Visual priorities for Version 1 on this hardware, in order: correct lighting and shadows; sharp real imagery and terrain near the camera; Earth's atmosphere and night lights; rings; real stars; smooth motion. Effects that the machine cannot carry are left for Version 2 rather than faked.

### 13.8 Chronicle

An automatic, dated timeline: sites claimed, structures installed, versions saved, flights flown, tests run — each entry a link back to the thing itself. It also notes *firsts* ("first site on Mars", "first flight to reach orbit") as they happen. There are no points, levels or targets; the owner's solar system is the score.

### 13.9 Libraries

All permissively licensed (A9 §7). [D-39]

| Need | Choice | Recorded fallback |
|---|---|---|
| Components | Radix UI primitives with shadcn/ui and Tailwind CSS | Base UI |
| Panel layout | Dockview (MIT core only) | FlexLayout |
| Dependency graphs | React Flow (`@xyflow/react`) with dagre layout | — |
| Tables | TanStack Table and Virtual | — |
| Charts | Apache ECharts | uPlot for very large series |
| Command bar | `cmdk` | Vendored copy |
| 3D helpers | `camera-controls`, `three-mesh-bvh`, transform gizmos | — |

Excluded on licence grounds: Shepherd.js and Intro.js (AGPL), Dockview's enterprise features, GSAP (not open source).

### 13.10 Comfort and checks

Full keyboard reach; visible focus; readable contrast on a dark scene; no meaning by colour alone; a reduced-motion setting; scalable text. Anything that may take longer than a second shows progress and can be cancelled. Frame-rate targets are set after measurement on the device; none is asserted here.

Each stage of Version 1 ends with the owner simply playing it and saying what was dull, confusing or missing. Those remarks are fixed before the next stage begins.
## 14. Software and hardware requirements

### 14.1 Major technologies

Versions are those current on 22 December 2026 and are pinned in the lockfiles at Stage 0. All are free and open source. For *why each is suitable* and *which alternatives were considered*, see the Technical Decision Register entry in the last column; full records with sources are in the annexes.

| Technology (version) | Role | Licence | Maintained (latest release) | Key dependencies | Hardware demand | Integration complexity | Known limitations | Register |
|---|---|---|---|---|---|---|---|---|
| Three.js (r188) | Renderer | MIT | Yes (21 Dec 2026) | Browser with WebGL 2 or WebGPU | GPU; texture and memory limits of the browser | Medium–high: precision, depth and frames are application code | `WebGPURenderer` officially experimental; no built-in floating origin | D-10, D-11, D-13 |
| `3d-tiles-renderer` (0.5.5) | Streamed planet surfaces | Apache-2.0 | Yes, very active (15 Dec 2026) | Three.js | GPU memory budget per body | Medium | Use under `WebGPURenderer` undocumented; frequent deprecations | D-12 |
| `@takram/three-atmosphere` (0.19.1) | Atmospheric scattering, Earth | MIT | Uncertain: no release since 6 May 2026 | Three.js | GPU | Medium | Earth-centric; clouds procedural | D-14 |
| React 19, TypeScript, Vite | Interface | MIT / Apache-2.0 | Yes | Node.js | None notable | Low | — | D-08 |
| FastAPI (0.168), Uvicorn, Pydantic | Back end | MIT / BSD-3 | Yes | Python 3.12–3.14 | None notable | Low | 0.x version numbers | D-04 |
| SQLite (3.55), SQLAlchemy 2.1, Alembic | System of record | Public domain / MIT | Yes | — | None notable | Low | One writer; must not sit on a synchronised or shared folder | D-05 |
| pixi (0.87) | Locked environment | BSD-3 | Yes | conda-forge, PyPI | Disk for the environment; size to be measured at G3 | Low–medium | 0.x version | D-03 |
| SpiceyPy 8.4.0 / CSPICE N0067 | Ephemerides, frames, time | MIT / NAIF terms | Yes (Nov 2026) | NumPy; kernels | 118.5 MB Core kernels; about 48 MB memory measured | Low | Not thread-safe; kernel coverage limits | D-16 |
| build123d 0.15.0 on OCCT 8.0.2 | Geometry kernel | Apache-2.0 / LGPL-2.1 with exception | Yes (18 Dec 2026) | `nanocct` binding; Python ≥ 3.12 | Processor and memory grow with model complexity | Medium–high | Pre-1.0; binding two months old; kernel robustness | D-21 |
| CadQuery 2.8.0 | Fallback kernel interface | Apache-2.0 | Yes (Jun 2026) | `cadquery-ocp` (OCCT 7.9) | As above | Medium | Stable release on the older kernel | D-21 |
| FreeCAD 26.3 | Optional external editor | LGPL-2.1+ | Yes (3 Dec 2026) | Qt | A desktop program; inside the Chromebook's Linux environment it has no GPU acceleration | Low (file adapter) | Cannot be embedded | D-23 |
| Gmsh **4.15.2** | Meshing | GPL-2.0+ with exception | Yes; 5.0.0 released 18 Dec 2026 with an unresolved licence declaration | OCCT | Memory grows with mesh size | Medium | ARM64 build only on conda-forge | D-30 |
| CalculiX 2.24 | Structural and thermal solver | GPL-2.0+ | Yes | conda-forge build | Memory and time grow with model size; nothing measured | Medium | Text input; project-owned result reader needed | D-30 |
| PyVista / VTK | Result conversion | MIT / BSD-3 | Yes | — | Software rendering only inside Linux; used for conversion, not display | Low | — | D-31 |
| NASA CEA 3.3.4 | Rocket performance | Apache-2.0 | Yes (Aug 2026) | — | Light | Low | — | D-33 |
| CoolProp; Cantera 3.2 | Fluid properties; chemistry | MIT; BSD-3 | Yes | — | Light | Low | — | D-33 |
| TudatPy 1.1.0 | Numerical astrodynamics | BSD-3 | Yes (Oct 2026) | conda channel `tudat-team` | Light to moderate | Medium | **No ARM64 Linux build** | D-32 |
| NASA GMAT R2026a | Trajectory reference | Apache-2.0 | Yes (Apr 2026) | Manual download; Python 3.10–3.12 for its interface | x86_64 | Medium–high | Automation limits; one initialisation per process | D-32 |
| Orekit 13.1 via `orekit-jpype` | Fallback astrodynamics | Apache-2.0 | Yes | Java runtime | Light to moderate | Medium | Wrapper lags the Java release | D-32 |
| restic 0.20 | Backup | BSD-2 | Yes | — | Light | Low | Behaviour on ChromeOS shared folders to be verified (G6) | D-42 |
| pytest, Hypothesis, Vitest, Playwright | Tests | MIT / Apache-2.0 | Yes | Headless Chromium | — | Low | Headless tests render in software | D-44 |
| Radix UI, shadcn/ui, Tailwind, Dockview core, React Flow, TanStack Table, ECharts | Interface components | MIT / Apache-2.0 | Yes; some small libraries release rarely | React | — | Low | Open-core and relicensing risks noted | D-39 |

### 14.2 Software requirements on the owner's machine

- ChromeOS with its Linux development environment enabled, and the current Chrome browser.
- Nothing else is installed by hand. The installer adds pixi and the locked environment inside Linux. No Docker, no database server, no system-wide packages beyond what the installer checks for.
- FreeCAD, Blender and GMAT are optional and are installed only when their feature is first used.

### 14.3 Hardware: the Chromebook, measured and assessed

The owner supplied these readings from the Linux environment on 22 December 2026. [D-47]

| Reading | Value | Assessment |
|---|---|---|
| Processor architecture | x86_64 | Every planned component has a build, including TudatPy. |
| Memory visible to Linux | 6.4 GiB total, 5.9 GiB available, no swap | Consistent with an 8 GB device (an inference). Sufficient for Version 1. ChromeOS, the 3D scene in Chrome and Linux share the machine's memory, so solver jobs are admitted only if they fit, one at a time. |
| Linux disk | 26 GB, 22 GB used, **2.8 GB free** | **Insufficient.** See below. |
| Host name | `penguin` | The classic container variant of the Linux environment. |
| Graphics, WebGPU, total internal storage, model | Not yet known | Measured by the diagnostics page at gate G1 |

**The disk must be dealt with first.** Version 1's data is designed to fit about 5 GB (§15.2). The software environment — Python, the geometry kernel, scientific libraries, the JavaScript toolchain — has not been measured and will be several gigabytes. Free space also has to cover backups in transit and working files. The planning figure is **at least 15 GB free before installation**; it is a planning figure, replaced by a measurement at gate G3. Three ways to reach it, in order of preference:

1. **Enlarge the Linux disk** in ChromeOS settings (Linux development environment → Disk size), if the Chromebook's internal storage has room. This setting is known from general experience of ChromeOS; it was not confirmed in the research pages.
2. **Free space inside Linux.** 22 GB is already in use by something. The command below lists the largest folders so the owner can decide what is no longer needed. Nothing should be deleted on the developer's initiative.
3. **Put re-downloadable bulk elsewhere.** Map packs and the tile cache may sit on an SD card or USB drive shared into Linux. The database and the owner's creations may not (§15.3).

```bash
du -h --max-depth=1 ~ 2>/dev/null | sort -h | tail -n 15
```

**What this machine carries, and what waits.** No performance figure for any of these tools on a Chromebook exists in published guidance; these are judgements until measured.

| Version 1 on this Chromebook | Version 2, after a hardware upgrade |
|---|---|
| The whole solar system, time-true; streamed real imagery and terrain within a small cache | Large map sets held locally; higher-resolution terrain everywhere |
| Sites, holdings, the Hangar, building, importing, versions | Richer, heavier structure models |
| Earth's atmosphere and night lights if the graphics processor allows; plain shading otherwise | Atmospheres for Mars, Venus and Titan; volumetric effects |
| Launches and transfers by Cortexa's own fast calculations | Numerical trajectory engine with reference cross-checks |
| Small stress tests in CalculiX, as an optional pack | Larger structural and thermal models; bounded fluid dynamics |

Other facts that shape the design (A10): there is **no dependable GPU inside the Linux environment**, so all rendering is in ChromeOS Chrome, and WebGL 2 is a first-class path; the Linux environment is in transition between variants, so Cortexa depends only on what they share; replacing ChromeOS with another Linux is not recommended.

**When to upgrade.** When the owner wants what the right-hand column lists, or when the diagnostics page shows the graphics processor cannot hold a smooth frame rate at the lowest quality tier. A desktop or laptop with a discrete GPU, 32 GB of memory and 1 TB of storage would carry everything in this blueprint. Nothing in the architecture changes for it: the same Linux stack runs there, and the data root moves with a backup and restore.

### 14.4 Development and test environment

Development is performed by the AI assistant in a cloud Linux container (x86_64) with headless Chromium. Automated tests there render in software and therefore exercise the WebGL 2 path. Behaviour on the real processor and GPU is established by the self-test and the diagnostics report that the owner exports from the device.
## 15. Storage and data-management requirements

### 15.1 Separation

The brief's six categories are kept physically separate:

| Category | Location | In Git | In backups |
|---|---|---|---|
| 1. Application source code | Private repository | Yes | By Git |
| 2. Project database | `db/` in the data root, on the Linux disk | No | **Yes** |
| 3. Scientific datasets | `datasets/`; bulk may sit on an external or shared folder | No (only catalogue manifests) | No — re-downloadable from the catalogue |
| 4. Engineering assets | `assets/` content store | No | **Yes** |
| 5. Simulation outputs | `runs/`; results ingested into the content store | No | Records and result files: yes. Raw scratch: no. |
| 6. Backups | External drive or shared folder; optional off-site | No | — |

Git Large File Storage, DVC and similar tools are not used (D-06, D-18). The repository's ignore rules and pre-commit checks reject data files.

### 15.2 Storage budget for Version 1

The Linux disk has 2.8 GB free at present (§14.3), so Version 1 uses a **lean tier**, smaller than the tier proposed in the research.

| Item | Size | Basis |
|---|---|---|
| Locked software environment | **Unknown; several gigabytes** | Measured at gate G3. Optional packs (stress testing; numerical trajectories) are installed only when first used. |
| Ephemeris Core set | 118.5 MB | Measured (A3) |
| Major-moon excerpts (optional) | About 0.4 GB | Estimate; to be measured |
| Environment models and place names | Under 0.2 GB | Verified file sizes (A4); gazetteers are small text files |
| Base maps: Earth, Moon, Mars at reduced resolution; other bodies smaller; star map | About 1.5 GB | Estimate, derived by halving the linear resolution of the 3 GB set estimated in A2 §9; to be confirmed by building it |
| Tile cache | 2 GB by default; adjustable 1–8 GB | Fixed cap; least-recently-used eviction |
| The owner's projects, structures and results | Grows with use | Displayed in the interface |
| **Total data** | **About 4–5 GB, plus the environment** | |

Larger tiers exist for later and are not installed on this Chromebook:

| Tier | Held locally | Total |
|---|---|---|
| Comfortable (after the disk is enlarged) | The 3 GB base-map set and an 8 GB cache | About 11–13 GB |
| Standard (Version 2) | Full-resolution global mosaics and elevation for the Moon, Mars, Mercury and the smaller bodies, and GEBCO for Earth (about 61 GB), plus a 20–30 GB cache | About 85–95 GB |
| Maximal (Version 2) | Standard plus the higher-resolution lunar and Martian products and Venus radar at full resolution | About 0.3 TB; multi-terabyte only with Copernicus GLO-30 or the CTX mosaic |

Heavy components are optional packs, installed only when first used, so that the base installation stays small. [D-52]

### 15.3 Rules

1. **The live database and the content store stay on the Linux disk.** ChromeOS shared folders, Google Drive and removable drives reach Linux through a network-style file server whose locking behaviour is undocumented, and a removable drive can vanish mid-write (A10 §4). Shares are used only for import, export, backup and re-downloadable bulk.
2. **Every cache is capped and disposable.** Cached tiles inherit their layer's catalogue entry; tiles of dated layers expire; others persist until evicted. Browser storage is a disposable second level that Chrome may clear.
3. **Storage use is visible**: by category, with the cap and the free space remaining.
4. **Raw solver output is pruned only by an explicit, logged action.** The experiment record, its metrics and its archived result files are kept.
5. **Stored files are verified**: checksums at ingestion and download; a periodic scrub.
6. **Datasets are relocatable**: the `datasets/` directory may be pointed at a larger drive without touching the database.

### 15.4 Backup and recovery

| Layer | Mechanism | Frequency |
|---|---|---|
| Consistent database snapshot | SQLite's online backup, followed by an integrity check. The live file is never copied. | Before every update and migration; at the end of each session |
| Encrypted, deduplicated backup of snapshots, content store and experiment records | restic, to a shared folder or external drive; optionally to an encrypted off-site target | When the target is available; "Back up now" button; last backup date always shown |
| Tool-independent export | A self-describing archive: manifest, files, metadata snapshot | On demand, and automatically at intervals while the data is small |
| Whole Linux environment | ChromeOS's own Linux backup: manual, large, restorable only on the same processor architecture | Only before operating-system-level changes |

Restores are rehearsed automatically: a backup is restored into a temporary data root and verified, and the result is shown in the interface. A backup that has never been restored is not counted as a backup.

**Recovery on a new machine:** install Cortexa → restore the latest backup into an empty data root → verify hash chain and content hashes → datasets and kernels are re-downloaded from the catalogue. The software environment is reproducible from the lockfile and is never backed up.
## 16. Cost analysis

| Item | Cost | Basis |
|---|---|---|
| All software in the recommended stack | None | Every component is free and open source (§14.1) |
| Scientific data | None | Public agency archives (§4). No commercial data service is required. |
| Private source repository and automated tests | None | GitHub Free: unlimited private repositories and about 2,000 Linux test-minutes per month. A spending limit of zero prevents any charge. (A8 §10, §14) |
| Computer | None initially | The owner's existing Chromebook, subject to §14.3 |
| External drive for backups and bulk data | **The one recommended purchase** | Prices are high and volatile in December 2026 because of the flash-memory shortage. Spot observations only: a 2 TB external SSD at roughly US$224–236; a 1 TB portable hard drive at roughly €114. These are news-source observations, not quotations. (A8 §14) |
| Off-site encrypted backup | Optional; roughly €3–8 per terabyte per month at list prices | Backblaze B2's free 10 GB may cover the early period entirely (A8 §14) |
| AI development assistance | The owner's existing subscription | Not estimated. The research for this blueprint consumed one full five-hour usage allowance; development should therefore be planned as small, self-contained sessions (§18.6). |
| Hardware upgrade | Not required to begin; may become the honest recommendation | See §14.3. No price was researched and none is given. |

Costs deliberately avoided: cloud computing, hosted databases, commercial map or terrain services, code-signing certificates, paid developer tools.

---

## 17. Licensing and privacy

### 17.1 Software licences

| Class | Components | Consequence for Cortexa |
|---|---|---|
| Permissive (MIT, Apache-2.0, BSD, ISC, public domain) | Three.js, `3d-tiles-renderer`, React, Vite, FastAPI, SQLAlchemy, SQLite, pixi, build123d, CadQuery, NASA CEA, CoolProp, Cantera, TudatPy, GMAT, Orekit, Basilisk, restic, the interface libraries | None beyond keeping notices |
| Weak copyleft (LGPL) | OCCT, FreeCAD, `planegcs`, SU2, preCICE | Usable as libraries or separate programs |
| Strong copyleft (GPL) | CalculiX, Gmsh 4.15.x, Blender | Run only as separate executables exchanging files |
| Network copyleft (AGPL) | Chili3D, Nyx, Shepherd.js, Intro.js, TetGen, Vallado's published code | **Not linked, not copied.** Published reference *numbers* may be used; code may not. |

Position, with its limits stated:

- The Free Software Foundation's own guidance confirms that private, undistributed use of GPL and AGPL software creates no obligation to publish anything, and that programs run as separate executables exchanging files are normally separate works (A6 §9, A7 §10). This is a reading of published guidance, not legal advice.
- To preserve the owner's future options, Cortexa nonetheless keeps copyleft tools behind process boundaries or as test-only dependencies, and never imports GPL Python libraries into its own process without a decision record. The in-process Gmsh Python interface is such a case; meshing therefore runs in a worker.
- **Open item — Gmsh.** Version 5.0.0 (18 December 2026) declares AGPLv3-or-later in its package metadata, while the project's website and licence file still say GPLv2-or-later with an exception. Cortexa pins 4.15.2 until this is resolved (A5 §13, A6 §2).
- A dependency and licence register is checked automatically on every change, and licences are re-checked at every upgrade. Licence drift was observed during this research, not merely hypothesised.

### 17.2 Data licences

Each dataset's licence, required attribution and any restriction are fields of the data catalogue (§4.4) and are shown in the application's Sources tier and in an attribution screen. Material-property sources that forbid reproduction are never copied into Cortexa (§7.6).

### 17.3 Privacy and separation

- Private repository; nothing is published. No telemetry, no accounts, no cloud-primary storage. [D-41]
- User data lives outside the repository (§9.2) and therefore cannot be committed by accident.
- GitHub's free secret scanning and push protection do **not** cover private repositories owned by a personal account, and branch protection there requires a paid plan (A8 §10). Secret and large-file checks are therefore enforced locally before each commit and again in automated tests.
- **Observation for the owner.** The repository is currently hosted under the account `velvex-admin`. The brief's own rule (brief §27) is not to connect business accounts to this project. If that account is associated with a business, transferring the repository to a personal account before development begins would satisfy the rule. This is the owner's decision; nothing has been changed.

---

## 18. Development roadmap

### 18.1 Principle

The owner's instruction is to build as much as possible on the present machine, call it **Version 1**, and expand after a hardware upgrade. Version 1 is therefore organised as five stages, each of which is playable when it ends. The brief's numbered phases remain as the long-run list of capabilities; the table in §18.5 shows which stage draws on which phase. No calendar dates are given: pace depends on session length and usage allowance, and inventing dates would be fabrication.

### 18.2 Version 1

| Stage | Name | What the owner can do when it ends | Exit gate |
|---|---|---|---|
| **0** | Foundations | Install, start and update Cortexa; see the diagnostics page | Gates G0–G6 (§18.4) |
| **A** | *The solar system is yours* | Fly the whole system at any date; watch orbits, phases, eclipses; select any world; photo mode; the home view (empty, waiting for holdings) | Positions match reference values; smooth travel across all scales |
| **B** | *Real places* | Come down to Earth, the Moon and Mars on real imagery and terrain; see and search official place names; read the conditions of any spot | Every layer catalogued; place names correct at known landmarks; offline still usable |
| **C** | *Build and install* | Claim sites; open the Hangar and install ready-made structures on real terrain; build simple structures of one's own; import models; save versions; compare two sites side by side; watch holdings appear on the system map | Nothing built can be overwritten or lost; both seeded projects resume independently |
| **D** | *Make it fly* | Launch a rocket from any of one's sites and see whether it reaches orbit and why; plan a transfer to the Moon or Mars; link sites and vehicles into a mission; every attempt recorded and comparable | Flight calculations match textbook cases; the same rocket from two sites gives the expected difference |
| **E** | *Push it* | Stress-test a structure (does the tank hold?); richer visuals to the limit of the graphics processor; Chronicle with firsts; backup, restore and storage tools polished | Verification suite passes on the device; the owner has played every stage |

The brief's prototype checklist (§33 of the brief) is fully met at the end of Stage D, with the solver-based test arriving in Stage E.

### 18.3 Version 2 (after a hardware upgrade)

In an order the owner sets at the time:

- Larger local map sets and higher-resolution terrain; atmospheres for Mars, Venus and Titan; the gas giants' atmospheric descent view; interiors and magnetic-field layers.
- The full workshop: profiles, fillets, patterns, assemblies with joints, richer Hangar models.
- Numerical trajectory engine with GMAT cross-checks; ascent optimisation; entry and landing; rovers on soil.
- Modal and thermal analysis; propulsion chemistry; bounded fluid dynamics.
- Requirement evaluation and difference view for missions; timelines and campaigns.
- An optional rules mode (budgets, supply) if the owner wants one.
- Optional AI assistance, last. An assistant may propose; it may not commit a version, overwrite a design or alter a record without the owner's explicit confirmation. [D-46]

### 18.4 Stage 0 gates

| Gate | Question | Passes when |
|---|---|---|
| **G0 Disk** | Is there room? | At least 15 GB free in the Linux environment (planning figure), or a recorded decision to place bulk data on shared storage |
| G1 Device | What can the graphics processor do? | The diagnostics page records WebGPU and WebGL 2 capability, maximum texture size and a frame-time sample |
| G2 Rendering | Does the renderer decision hold? | The five criteria of §3.2 pass; otherwise the fallback is adopted and recorded |
| G3 Environment | Does the locked environment install, and how large is it? | The self-test passes; the installed size is recorded |
| G4 Persistence | Is history really immutable and recoverable? | Trigger tests, a backup-and-restore drill and a migration fixture test pass |
| G5 Operation | Can the owner install, start and update without help? | Done once by the owner from written steps |
| G6 Backup target | Does backup to a shared folder or external drive work? | A backup written to the chosen target is restored and verified |

### 18.5 How the stages draw on the brief's phases

| Brief phase | Stage 0 | A | B | C | D | E | Version 2 |
|---|---|---|---|---|---|---|---|
| 0 Architecture and infrastructure | ● | | | | | | |
| 1 Solar system foundation | | ● | ● | | | | ● |
| 2 Scientific environments | | | ● | ● | | | ● |
| 3 Engineering workspace | ● (registry) | | | ● | | | ● |
| 4 Physics laboratory | | | | | ● | ● | ● |
| 5 Integration | | | | ● | ● | | ● |
| 6 Advanced engineering | | | | | | | ● |
| 7 Optional AI | | | | | | | ● |

### 18.6 Working method

- Work proceeds in small slices, each ending with passing tests, an updated `PROJECT_STATE.md` and, where a technology choice was made, a decision record.
- No dependency or technology may be added, replaced or removed without a decision record. This is checked mechanically (§21.1).
- Each stage ends with the owner playing it. What the owner finds dull or confusing is fixed before the next stage.

---

## 19. Risks and limitations

### 19.1 Risks

| # | Risk | Severity | Mitigation |
|---|---|---|---|
| 1 | **Scope.** The full brief describes several products at once: a planetary viewer, a CAD program, a simulation laboratory and a mission planner. Comparable open-source projects are the work of teams over many years. | Very high | Vertical-slice prototype; strict phase gates; a constrained modeller instead of a CAD program; external solvers instead of new ones; explicit "not planned" lists |
| 2 | **Hardware.** The Chromebook has no dependable GPU inside Linux, about 6.4 GiB of memory for Linux, and **2.8 GB of free disk**. | High; the disk is a blocker until resolved (gate G0) | Rendering in ChromeOS Chrome; WebGL 2 path first-class; stream-first data with capped caches; admission control for solves; optional remote runner; an honest upgrade threshold (§14.3) |
| 3 | **Platform transition.** The ChromeOS Linux environment is changing (a new container-less variant), and Google's Android-based successor has an incomplete Linux terminal. | Medium–high | Depend only on what all variants share: Debian userland, localhost forwarding, a browser front end. The installer detects its environment. (A10 §1) |
| 4 | **Experimental renderer.** `WebGPURenderer` is officially experimental; dependent libraries are out of step with one another. | High | Stage 0 gate; exact version pins; a tested compatibility matrix; recorded fallback |
| 5 | **Pre-1.0 and dormant dependencies.** build123d and its two-month-old kernel binding; the atmosphere library with no release since May 2026; pixi, uv and others at 0.x. | Medium | Pins; interfaces around each; named fallbacks; scheduled upgrade sessions behind the full test suite |
| 6 | **Kernel robustness.** OCCT fails on some fillets, Booleans and files. | Medium | Process isolation; failures reported as geometry failures, not crashes |
| 7 | **Broken references on regeneration.** | Medium | Intent rules with fingerprints; visible "broken" state; never silent re-pointing (§7.3) |
| 8 | **External data services.** Providers move, throttle or close services. | Medium | Catalogue with several sources per layer; local base maps; cached tiles; no single-provider dependency (§4) |
| 9 | **False authority.** Realistic rendering makes unverified numbers look trustworthy. | High | Grades, badges, watermarks and result cards as first-class interface elements; reserved vocabulary (§11.1, §12) |
| 10 | **Architectural drift by the developing model.** | Medium–high | Decision register with revisit triggers; mechanical checks tying dependency changes to decision records; import contracts; state document |
| 11 | **Verification gap.** The assistant develops in a cloud container and cannot see the owner's screen or GPU. | Medium | Numbers, not pixels, as the primary test oracle; a diagnostics panel the owner can export; gate G2 run on the device |
| 12 | **Data loss.** | High impact, low likelihood with mitigations | Immutable store; single writer; data root on the Linux disk, never on a share; automatic verified backups with restore drills |
| 13 | **Storage growth.** | Medium | Usage accounting in the interface; capped disposable caches; explicit, logged pruning of raw solver output |
| 14 | **Usage allowance.** Long sessions and parallel research exhaust the assistant's allowance. | Medium | Small slices; documents that let a new session resume without re-deriving context |
| 15 | **Not fun.** A truthful simulation can still be dull to play. | High for this owner | Game-first rules (§13.1); each stage ends with the owner playing it; dull or confusing parts are fixed before new features |
| 16 | **Single maintainer.** The owner cannot repair the code unaided. | Medium | Mainstream technologies; complete tests; self-test and "doctor" commands; documentation written for a future assistant |

### 19.2 Limitations to be understood from the start

1. Cortexa is a game and a personal sandbox. **Its results are not certified engineering analysis** and must not be used to make safety decisions about real hardware.
2. It will not equal FreeCAD or Onshape as a modeller, nor GMAT as a mission-analysis tool, nor a commercial thermal or fluid-dynamics package.
3. Most of the several hundred known moons have no global imagery; most interiors are models with wide uncertainty; gas-giant maps are dated snapshots.
4. Fluid dynamics of useful size is unlikely to be practical on the present hardware.
5. Visual quality will be below that of a native game engine. The brief ranks scientific integrity above effects, and this is accepted.
6. Many statements in this blueprint are the result of documentary research, not of running the software. Each such item is assigned to a Stage 0 gate or flagged in the annexes under "Gaps".

---

## 20. Initial prototype specification — Version 1

Full detail, milestones and acceptance tests are in the companion document *Version 1 Specification and Build Plan*.

### 20.1 Contents

| Brief §33 item | In Version 1 | Stage |
|---|---|---|
| Interactive solar-system navigation | Sun, planets, the Moon and the principal moons; orbit paths; selection; fly-to; time control; photo mode; home view of holdings | A |
| Earth, Moon and Mars in high detail | Reduced-resolution base maps held locally; streamed imagery and terrain through the caching proxy | B |
| Scientifically sourced imagery and terrain | Every layer from the data catalogue; official place names | B |
| Time-dependent positioning | SPICE ephemerides; any date within coverage | A |
| Environmental information at a location | Site reports with consequences for what is built there; two sites side by side | B, C |
| Persistent project manager | Projects, sites, holdings, per-project state | C |
| Two independent engineering projects | Two seeded examples the owner can replace | C |
| Model import workflow | STEP, GLB and STL import with the original preserved | C |
| Versioned design storage | Versions that cannot be overwritten; labels; branch; restore; compare | C |
| Saved experiment record | Every launch, transfer and stress test recorded with exactly what was used | D |
| A simple physical test using a validated calculation | A launch to orbit from a chosen site and a transfer (Stage D, Cortexa-owned calculations verified against textbook cases); a pressurised tank in CalculiX verified against the closed-form answer (Stage E) | D, E |
| Resume both projects independently | Each project returns to its own camera, date, selection and open items | C |
| *Added at the owner's direction* | Sites and holdings; the Hangar of ready-made structures; site comparison; Chronicle | C, E |

### 20.2 Outside Version 1

Atmospheres rendered for worlds other than Earth; interiors and magnetic-field layers; the gas giants' descent view; the workshop beyond primitives, join and cut; assemblies with joints; numerical trajectory propagation; entry, landing and rover simulation; modal and thermal analysis; fluid dynamics; resources or budgets; any AI feature; any platform other than the owner's Chromebook and the test container.

### 20.3 Completion

Version 1 is complete when every acceptance test in §21.3 passes on the owner's device, the Stage 0 gates are recorded as passed, and the owner has played each stage.

---

## 21. Testing and acceptance criteria

### 21.1 Test strategy

The developing assistant cannot see the owner's display. **Numbers, not pixels, are the primary oracle.** Every check runs headlessly from one command.

| Layer | Tooling | What it establishes |
|---|---|---|
| Unit and property tests | pytest, Hypothesis, Vitest | Correctness of functions, including units and frame conversions |
| Numerical reference tests | pytest with stored reference values and explicit tolerances | Ephemerides, environment models, owned physics, geometry properties |
| Solver verification suite | The benchmarks of §12.5 | Eligibility for the E1 grade |
| Persistence tests | Trigger tests; migration tests against stored fixture databases; backup-and-restore drill | Immutability and recoverability |
| Job-system tests | A fake solver that can succeed, fail, hang, crash and flood output | Isolation, cancellation, timeouts, recovery |
| Contract tests | Client generated from the OpenAPI description; schema-driven fuzzing | Front end and back end agree |
| End-to-end tests | Playwright driving headless Chromium; assertions on engine state through a test hook; tolerant screenshots as a secondary check | Whole workflows |
| Governance checks | Import contracts; licence register; secret and large-file scan; "dependency change requires decision record" | The architecture stays as decided |
| On-device checks | Self-test and diagnostics report exported by the owner | Behaviour on the real GPU and processor |

Automated tests in the cloud render in software, so they cover the WebGL 2 path; WebGPU is checked on the device.

### 21.2 Tolerances

Tolerances proposed below are **acceptance targets**, not measured performance. Each is confirmed or revised with evidence when its test is first implemented, and the value used is recorded.

### 21.3 Version 1 acceptance criteria

| # | Criterion | Target |
|---|---|---|
| A1 | Positions of the Sun, planets and Moon agree with an independent evaluation of the same ephemeris files | Within 1 m |
| A2 | The same positions agree with JPL Horizons at ten fixed epochs | Within the documented difference between ephemeris versions; the threshold is fixed in Stage A and recorded |
| A3 | Interpolated positions in the engine agree with back-end values at any time rate | Error below the visible threshold at every scale; bound fixed in Stage A |
| A4 | Body orientation: the sub-solar point on Earth, Moon and Mars agrees with reference values | Within 0.01° |
| A5 | A known solar eclipse is shown at the correct date, time and location | Shadow centre within the tolerance set by the elevation and ephemeris data used |
| A6 | The camera can travel across all six scales without visible jitter or depth artefacts | Screenshot tests at fixed camera states pass on both renderer back ends |
| A7 | Every tile and texture displayed has a catalogue entry | 100 %; a test fails on any uncatalogued source |
| A8 | Every value in a context panel carries a provenance class and a source | 100 % |
| A9 | Environment read-outs at five reference locations match stored reference values | Per-quantity tolerances recorded with the model |
| A10 | A committed version cannot be changed or deleted | Database refuses; test proves it |
| A11 | An imported file is retrievable byte-for-byte after any number of later edits | Hash equality |
| A12 | STEP export followed by re-import preserves volume and bounding box | Within 0.01 % |
| A13 | Two projects are closed and reopened; each restores its own camera, time, selection and open items | Exact |
| A14 | Rocket-equation and Hohmann-transfer results match textbook worked examples | Within 0.1 % |
| A15 | The pressure-loaded cylinder in CalculiX matches the closed-form stresses at the converged mesh | Within 2 %; convergence index reported |
| A16 | A deliberately broken input, a non-converging case and a crashing solver are each classified correctly and none terminates the application | Correct outcome class in every case |
| A17 | An experiment record contains every field of §12.1 and is reproducible from its lock | Re-run produces a new record whose metrics agree within solver tolerance |
| A18 | A backup is restored into an empty data root and verified | Hash chain and content hashes intact |
| A19 | With the network disconnected, the application starts and the solar system, base maps, projects and recorded experiments remain usable | Yes |
| A20 | The owner installs, starts, uses and updates Cortexa from written steps without assistance | Yes |
| A21 | Official place names appear at the correct positions at twenty known landmarks on Earth, the Moon and Mars | Within the resolution of the base map |
| A22 | A Hangar structure dropped on terrain rests on the surface and reports the slope beneath it | Height within the vertical resolution of the terrain tile; slope within 1° of a direct calculation |
| A23 | The same rocket launched east from an equatorial site and from a polar site differs in delivered velocity by the difference in spin boost | Within 1 % of the analytic value |
| A24 | Installing a structure pins its version: editing the design afterwards leaves the installed structure unchanged until the owner chooses to update it | Exact |
| A25 | With the cache at its cap, further streaming evicts old tiles and total data stays within the configured budget | Yes |

---

## Annexes

The research notes behind this blueprint. Each section of each annex separates cited findings (with source addresses) from inference, and lists what could not be verified.

| Annex | Subject | File |
|---|---|---|
| A1 | Rendering engine and planetary-scale visualization | `01_rendering_engine.md` |
| A2 | Surface imagery and topography datasets, services, preparation pipeline | `02_surface_datasets.md` |
| A3 | Ephemerides, reference frames, time, body catalogue | `03_ephemerides_frames_time.md` |
| A4 | Environment models: gravity, magnetic fields, atmospheres, radiation, interiors | `04_environment_models.md` |
| A5 | CAD kernels, formats and the workshop | `05_cad_geometry.md` |
| A6 | Structural, thermal, fluid and chemical solvers; verification and validation | `06_engineering_solvers.md` |
| A7 | Astrodynamics, launch and vehicle simulation | `07_astrodynamics_vehicle_sim.md` |
| A8 | Application architecture, persistence, jobs, storage, backup, testing | `08_app_architecture_persistence.md` |
| A9 | Interface patterns and learning design | `09_interface_learning_design.md` |
| A10 | Chromebook platform | `10_chromebook_platform.md` |
| — | The owner's original brief | `00_project_brief.md` |

## Glossary

| Term | Meaning |
|---|---|
| Back end | The local program that stores data and performs calculations; it has no window of its own |
| B-rep (exact geometry) | A solid described by its true surfaces and edges, as CAD programs use, in contrast to a mesh |
| Content-addressed store | A file store in which each file is named by a fingerprint of its contents, so it can never be silently altered |
| Ephemeris | A published table of where a body is at each moment |
| Fidelity / evidence grade | How a result was modelled (L0–L2) / what supports it (E0–E2) (§11.1) |
| Hangar | The library of ready-made structures that can be installed at a site |
| Holdings | Everything the owner has claimed and built, across all worlds |
| Kernel (CAD) | The software library that computes exact geometry |
| Kernel (SPICE) | A data file of ephemerides, orientations or constants |
| Lockfile / lock | An exact list of versions: of software (environment) or of designs and data (experiment) |
| Mesh | A surface or volume made of triangles or small elements |
| Provenance | Where a value or image came from, and how |
| Recipe | The ordered list of steps that builds a design; Cortexa's editable form of a model |
| Site | A place the owner has claimed on a world |
| Solver | A program that computes a numerical solution, for example stresses in a structure |
| Tile | One small square of a map at one zoom level |
| Verification / validation | Checking that a calculation is done correctly / checking that it matches physical reality |
| WebGPU, WebGL 2 | The newer and the older way a browser uses the graphics processor |
| Worker | A separate process that does heavy work so the application stays responsive |
