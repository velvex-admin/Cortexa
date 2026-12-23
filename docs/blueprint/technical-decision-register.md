# Cortexa — Technical Decision Register

> **Later note, 23 December 2026.** Version 1 has been built. This document is the plan it was built from and is kept unchanged. For what exists, see `docs/PROJECT_STATE.md`; where the two differ, the newer decision records in `docs/decisions/` apply.

**Version 1.1 · 22 December 2026 · Status: proposed, awaiting the owner's go-ahead**

Revision 1.1 records the owner's direction — a game, not a course; Version 1 on the present Chromebook; ready-made structures; places that matter — and the measured device facts. Entries D-18, D-19, D-32, D-38, D-40 and D-47 are amended; D-49 to D-52 are new.

## Purpose and rules

This register records every major technology decision for Cortexa: what was decided, which alternatives were considered, why the choice was made, and what would justify changing it. It exists so that a developer — human or AI — working on Cortexa later cannot casually replace an architectural decision or introduce an unnecessary technology.

**Binding rules for whoever develops Cortexa**

1. A decision marked **Accepted** stands until one of its *Revisit if* conditions is demonstrably met.
2. Changing a decision, or adding, replacing or removing a dependency or technology, requires a new decision record in `docs/decisions/` that names the entry it supersedes, states the evidence, and is approved by the owner. The change and its record are committed together.
3. A decision marked **Provisional** is frozen or replaced by its named gate (Blueprint §18.4).
7. **The owner's design rules (Blueprint §1.2 and §13.1) rank above developer preference.** A feature that lectures, quizzes or clutters is a defect even if it is technically correct. Until then its fallback remains viable and tested.
4. Preference, novelty, or a newer version being available are not grounds for change.
5. Anything in the *Not to be introduced* list at the end of this register requires a decision record before it may appear in the codebase.
6. `DECISIONS.md` in the repository is the index of this register; `PROJECT_STATE.md` records where development stands. Both are updated in the same session as the work they describe.

**Status values:** Accepted · Provisional (gate named) · Deferred (not built yet; direction recorded).

**Evidence references:** A1–A10 are the research annexes (rendering; surface datasets; ephemerides; environment models; CAD; solvers; astrodynamics; application architecture; interface and learning; Chromebook platform). Versions quoted are those current on 22 December 2026 and are pinned in the lockfiles at Stage 0.

---

## A. Platform and process

### D-01 Product architecture: local web application, modular monolith, supervised workers
- **Status:** Accepted
- **Decision:** A browser interface served by one local Python back-end process organised as modules with enforced boundaries; heavy work in separate worker processes.
- **Alternatives:** separate back-end services (as the brief suggests); microservices; a single unstructured application; a standalone HTML file; a native desktop application.
- **Why:** One user and one machine give no scaling or team boundary to justify services. One process boundary (back end ↔ worker) buys crash isolation. A standalone HTML file cannot provide persistence, job execution or a kernel process.
- **Revisit if:** more than one simultaneous user, or a module must be deployed on another machine.
- **Evidence:** A8 §3, §15.

### D-02 Shell: ChromeOS Chrome for the interface, Linux environment for the back end; no desktop shell
- **Status:** Accepted for the present hardware
- **Decision:** The interface runs in ChromeOS's own Chrome at `http://localhost:<fixed port>`, installed as an application window. The back end runs in the Chromebook's Linux environment. No Electron or Tauri shell.
- **Alternatives:** Electron (the best choice on Windows, macOS and desktop Linux); Tauri 2; a browser or Electron running inside the Linux environment.
- **Why:** Google states that GPU acceleration is not supported inside the Linux environment; ChromeOS Chrome uses the real GPU. Localhost forwarding needs no set-up and `localhost` is a secure context. Tauri on Linux uses WebKitGTK, which has documented GPU problems and no evidence of WebGPU.
- **Revisit if:** the owner moves to Windows, macOS or desktop Linux — then adopt a thin Electron shell around the unchanged web application.
- **Evidence:** A10 §2–3; A1 §8; A8 §1.

### D-03 Environment and toolchain: pixi with one lockfile; nothing frozen
- **Status:** Accepted
- **Decision:** pixi manages Python, Node.js, native solvers and libraries from conda-forge and PyPI, with one committed lockfile for `linux-64` and `linux-aarch64`. Engines with conflicting pins get separate named environments in the same manifest.
- **Alternatives:** uv alone; plain conda/mamba; Docker or Podman; PyInstaller, Nuitka or Briefcase bundles.
- **Why:** CalculiX is not on PyPI, and Gmsh has no ARM64 wheel there; both are on conda-forge. Current build123d is on PyPI only. pixi is the one tool that resolves both sources into one lockfile. Containers add disk, memory and a second layer to debug.
- **Revisit if:** pixi cannot solve the environment on the owner's architecture (gate G3), or a required package leaves conda-forge.
- **Evidence:** A8 §2; A10 §6–7.

### D-04 Back-end framework: FastAPI on Uvicorn, one process, loopback only
- **Status:** Accepted
- **Decision:** FastAPI 0.168 on Uvicorn, a single worker, bound to the loopback address. One multiplexed server-sent-event stream carries progress and change notifications.
- **Alternatives:** Litestar; Django; plain ASGI; WebSocket for events.
- **Why:** Mainstream, best documented, generates the OpenAPI description from which the client is built, and now has native server-sent events. WebSocket is held in reserve for a genuinely bidirectional high-rate stream.
- **Revisit if:** a bidirectional stream is required, or the event stream measurably throttles tile loading.
- **Evidence:** A8 §3.

### D-05 Database: SQLite with SQLAlchemy and Alembic
- **Status:** Accepted
- **Decision:** SQLite ≥ 3.51.3 in write-ahead-log mode, strict tables, full synchronous durability, one writing process. SQLAlchemy 2.1 for persistence, separate Pydantic models for the interface, Alembic for migrations. A second small SQLite file holds disposable cache indexes.
- **Alternatives:** PostgreSQL (including embedded variants); DuckDB; document stores; SQLModel.
- **Why:** Zero administration, one file, built-in JSON and full-text search, an online backup interface, limits far beyond the need. SQLModel couples the interface contract to the table layout and is still at version 0.0.x.
- **Revisit if:** multi-user access is required. DuckDB may be added later for read-only analytics over result files only.
- **Evidence:** A8 §4.

### D-06 Asset storage: content-addressed files with metadata in SQLite
- **Status:** Accepted
- **Decision:** User files are stored once, by SHA-256, outside the database and never modified. Identity, version lineage and references live in SQLite. Committed versions, completed experiments and the event log are append-only, enforced by database triggers.
- **Alternatives:** Git, Git LFS, git-annex, DVC, lakeFS or Oxen as the storage engine; an open-source product-data-management system.
- **Why:** Those tools version trees of files per repository. Cortexa needs per-asset lineage, exact cross-project references and immutable experiment snapshots — a graph that must live in a queryable database in any case. They also add an external program and invite accidental publication of private designs.
- **Revisit if:** multi-device synchronisation becomes a requirement.
- **Evidence:** A8 §5.

### D-07 Job execution: supervisor, job table, one process per job, job-directory contract
- **Status:** Accepted
- **Decision:** An asynchronous supervisor inside the back end runs each job as its own operating-system process, described entirely by a job directory. Workers never open the database.
- **Alternatives:** Celery, RQ, Dramatiq, Huey, Procrastinate, APScheduler; cloud queues.
- **Why:** Each framework needs Redis, RabbitMQ or PostgreSQL, and none provides per-job process kill everywhere. Every heavy job here is naturally a process.
- **Revisit if:** jobs must be distributed across several machines routinely (see D-48 for the single-remote-runner case).
- **Evidence:** A8 §7; A6 §7.

### D-08 Front-end stack: React, TypeScript, Vite; TanStack Query and Zustand
- **Status:** Accepted
- **Decision:** React 19, TypeScript, Vite, pnpm workspaces. TanStack Query for server state; one Zustand store for interface state.
- **Alternatives:** Redux Toolkit, Jotai; server-rendering frameworks; Turborepo or Nx.
- **Why:** Mainstream, current, well documented and testable headlessly — the properties that matter when an AI assistant writes and maintains all code.
- **Revisit if:** none foreseen.
- **Evidence:** A8 §11.

### D-09 The 3D engine is an imperative package with no React dependency
- **Status:** Accepted
- **Decision:** The renderer is a separate TypeScript package driven through a typed command and event interface, mounted by one React component.
- **Alternatives:** react-three-fiber for the whole scene.
- **Why:** react-three-fiber's own documentation warns against routing frame-rate updates through React. An isolated engine is testable headlessly and can move into a worker.
- **Revisit if:** none foreseen. Small React helpers for gizmos remain permissible at the interface edge.
- **Evidence:** A8 §11.

---

## B. Rendering

### D-10 Main renderer: Three.js only; CesiumJS not used at runtime
- **Status:** Accepted
- **Decision:** Three.js is the single renderer. CesiumJS is not a runtime dependency. Cesium's open formats (3D Tiles, quantized-mesh) are used.
- **Alternatives:** CesiumJS as main renderer; both together; Babylon.js.
- **Why:** A CesiumJS scene has exactly one globe and one ellipsoid; the Moon and Mars ellipsoids replace Earth rather than sit beside it; it is WebGL-only. Running both gives two canvases with no shared depth buffer.
- **Revisit if:** CesiumJS gains multi-body scenes, or Three.js proves unable to meet gate G2 on either back end. Babylon.js was not evaluated in depth and is the first alternative to examine.
- **Evidence:** A1 §2, §9.

### D-11 Renderer back end: `WebGPURenderer` with TSL, WebGL 2 fallback
- **Status:** **Provisional — gate G2**
- **Decision:** Write custom shading in TSL and target `WebGPURenderer`, with its WebGL 2 back end continuously tested. Exact versions pinned; no caret ranges for rendering packages.
- **Fallback:** `WebGLRenderer` with Three.js pinned at r187 or earlier.
- **Alternatives:** start on `WebGLRenderer` (lower risk today, but all new Three.js features and the atmosphere library's future are on the other path, and shader code would need rewriting later).
- **Why:** One shading codebase for both back ends and a forward path. The official manual still calls `WebGPURenderer` experimental, which is why this is gated.
- **Revisit if:** gate G2 fails; or a pinned upgrade breaks the WebGL 2 path and cannot be repaired within one session.
- **Evidence:** A1 §1, §9; A10 §2.

### D-12 Planet surfaces: NASA-AMMOS `3d-tiles-renderer`, one instance per body
- **Status:** Accepted, subject to G2 criterion 1
- **Decision:** Streamed imagery and elevation on per-body ellipsoids with a shared, byte-capped cache.
- **Fallback:** a Cortexa-owned cube-sphere quadtree.
- **Alternatives:** Cesium ion-hosted tiles as the only source; `three-globe`; an own implementation from the start.
- **Why:** It already provides ellipsoids, image overlays, quantized-mesh and Terrain-RGB elevation and globe controls; its own examples render the Moon and Mars; it is maintained by JPL and very active.
- **Revisit if:** it does not work under the chosen renderer back end, or maintenance stops.
- **Evidence:** A1 §3.

### D-13 Scale and precision: 64-bit universe graph, camera-relative rendering, split depth
- **Status:** Accepted
- **Decision:** Positions are held in 64-bit numbers in a hierarchy of per-body frames; the render origin is re-based each frame; the scene is drawn in far and near passes with reversed floating-point depth, or logarithmic depth where the extension is missing.
- **Alternatives:** one absolute-scale scene; a single logarithmic depth buffer; three frusta.
- **Why:** The established practice of Cesium, OpenSpace, Godot and Unreal. No library provides it end to end.
- **Revisit if:** none; this is required.
- **Evidence:** A1 §5.

### D-14 Atmospheres physically based; clouds from dated imagery
- **Status:** Accepted
- **Decision:** Precomputed atmospheric scattering behind a Cortexa interface. `@takram/three-atmosphere` is the starting implementation for Earth, pinned and vendorable. Other bodies use a Cortexa-owned implementation of the same published method. Clouds are drawn from dated satellite imagery; procedural effects are off by default and watermarked "illustrative".
- **Alternatives:** procedural volumetric clouds as the default; an artistic atmosphere shader.
- **Why:** The brief forbids invented detail. The takram library is the best available but Earth-centric, with no release since May 2026.
- **Revisit if:** the library is archived (vendor it), or a maintained multi-body alternative appears.
- **Evidence:** A1 §4.

### D-15 Native engines and existing viewers rejected
- **Status:** Accepted
- **Decision:** No Godot, Bevy, Unreal or Unity; no embedding of OpenSpace, Celestia, Cosmographia or CosmoScout VR. OpenSpace and CosmoScout VR (MIT) are design and visual references.
- **Why:** Godot needs a custom double-precision build; Bevy's large-world library lags its engine; Unreal and Unity are proprietary. None offers a comparable planetary streaming stack, none eases a form-rich engineering interface, and none is embeddable.
- **Revisit if:** web GPU limits prove blocking on capable hardware. The recorded escape route is a Godot double-precision build.
- **Evidence:** A1 §6–7.

---

## C. Astronomy

### D-16 Ephemerides: SPICE through SpiceyPy in the back end; the browser interpolates
- **Status:** Accepted
- **Decision:** CSPICE N0067 via SpiceyPy 8.4.0 in one dedicated worker. Kernels are listed in a checksummed manifest. The Core set (118.5 MB) is installed by default; major-moon excerpts are added on demand. The engine interpolates sampled states and never computes ephemerides.
- **Alternatives:** CSPICE in WebAssembly in the browser; `astronomy-engine`; Skyfield as primary; Horizons as primary.
- **Why:** The reference implementation, with ARM64 wheels. Browser builds are stale or under a year old; `astronomy-engine` is accurate only to about an arcminute and unmaintained since 2023. Three independent readers agreed with CSPICE to about 7 mm in the research container.
- **Revisit if:** time-scrubbing latency is unacceptable after window caching — then evaluate `@rybosome/tspice` in a browser worker.
- **Evidence:** A3 §1–3, §9.

### D-17 Conventions: time, frames, units
- **Status:** Accepted
- **Decision:** Internal time is TDB seconds past J2000. Inertial frame `J2000`. Body-fixed IAU frames from `pck00011.tpc`; ITRF93 for Earth; Mean Earth frame for lunar maps. Planetocentric latitude and east-positive longitude internally. SI units throughout the interface between components; every quantity crossing a boundary carries its unit. The 3D scene shows geometric positions; light-time and aberration corrections appear only in observer read-outs.
- **Alternatives:** UTC as internal time; apparent positions in the scene; mixed units.
- **Why:** Avoids the classic errors of time-scale and frame confusion; a free camera has no single observer.
- **Revisit if:** a new IAU orientation report is issued as a generic kernel.
- **Evidence:** A3 §5–6.

---

## D. Scientific data and environment

### D-18 Datasets: manifest-driven catalogue, data outside Git, stream-first through a caching proxy
- **Status:** Accepted (amended in 1.1: lean tier)
- **Decision:** Every dataset has a catalogue entry (identifier, version, source addresses, licence, attribution, size, checksum, retrieval date, product type). Catalogue files live in the repository; data lives in the data root. Version 1 uses a **lean tier**: reduced-resolution base maps held locally (about 1.5 GB, an estimate) and a tile cache capped at 2 GB by default. Higher resolution is streamed on demand through the back end, which records provenance. Each layer names more than one source where one exists.
- **Alternatives:** download everything locally; stream directly from providers in the browser; Git LFS or DVC; a single provider such as Cesium ion.
- **Why:** The Linux disk has 2.8 GB free; the brief forbids dependence on a single provider; cross-origin isolation requires same-origin tiles.
- **Revisit if:** the Linux disk is enlarged (move to the 3 GB set and an 8 GB cache) or the data root moves to a large drive (Version 2 tiers).
- **Evidence:** A2; A8 §8; A10 §3–4; owner's disk reading.

### D-19 Provenance: five classes stored, three plain labels shown
- **Status:** Accepted (amended in 1.1)
- **Decision:** Every stored value carries one of five classes — measured, calculated, inferred, interpolated, approximated — with source, version, validity range, uncertainty, conditions and status. On screen these are condensed to three words: **Real**, **Calculated**, **Illustrative**, shown as a small mark; the full record is in the Sources tab. A derived value takes the weakest class in its chain. No source, no display.
- **Alternatives:** five badges on every value (version 1.0 of this register); a single confidence score; colour-only coding.
- **Why:** The owner wants a game, not a data sheet; the distinction the brief requires is preserved in full underneath.
- **Revisit if:** the three labels prove misleading in a specific case.
- **Evidence:** A4 §6; A9 §4; owner's direction.

### D-20 One environment provider; lightweight models first
- **Status:** Accepted
- **Decision:** A single `environment.query` interface supplies the interface and every solver. Stage 1 uses small, freely obtainable models (truncated gravity fields, IGRF-14/WMM2025 via `ppigrf`, US Standard Atmosphere with NRLMSIS 2.1, an explicitly approximated Mars atmosphere, Diviner climatology, AE8/AP8). The Mars Climate Database, GRAM Suite and AE9/AP9-IRENE are Stage 3 and are never bundled.
- **Alternatives:** integrate the Mars Climate Database or GRAM first; hard-code environment values in vehicle models; several unrelated environment interfaces.
- **Why:** Stage 1 is under 100 MB and ARM-compatible; the heavier models have request forms, redistribution limits or build effort.
- **Revisit if:** the owner obtains the Mars Climate Database or GRAM — each then becomes an additional provider behind the same interface.
- **Evidence:** A4 §1, §5; A7 §9.

---

## E. Engineering workshop

### D-21 Geometry kernel: OCCT through build123d, in an isolated worker
- **Status:** Accepted
- **Decision:** OCCT 8.0.x via build123d 0.15, pinned together with its binding, running only in supervised worker processes.
- **Fallback:** CadQuery 2.8 (Apache-2.0).
- **Alternatives:** OCCT in WebAssembly in the browser (`opencascade.js` is dormant; newer builds are script-only); Rust kernels (Fornjot shut down; truck unreleased since 2024); mesh modellers (JSCAD, Manifold — not exact geometry); driving FreeCAD as the kernel.
- **Why:** OCCT is the only mature open-source exact-geometry kernel with STEP. build123d has joints, materials, mass properties and all needed exports, with wheels for x86_64 and ARM64. Isolation is required because OCCT can crash or hang.
- **Revisit if:** build123d's new binding proves unstable (switch to CadQuery), or a browser kernel becomes maintained and interactive.
- **Evidence:** A5 §1, §3–4, §16.

### D-22 Design source of truth: recipe plus stored results per immutable revision
- **Status:** Accepted
- **Decision:** An editable design is a schema-versioned recipe. Each committed revision stores the recipe, the generated script, the exact geometry, the display mesh, the property summary and a version stamp. Missions and experiments reference stored results by hash and never re-evaluate. Named selections are intent rules with geometric fingerprints and fail visibly when unresolved.
- **Alternatives:** store only exact geometry; store only the recipe and regenerate; rely on FreeCAD files.
- **Why:** No exchange format carries parametric history, and regeneration on a newer kernel is not guaranteed to reproduce the same geometry.
- **Revisit if:** none foreseen.
- **Evidence:** A5 §7, §11.

### D-23 Modelling scope: form-driven recipe modeller; FreeCAD as optional external editor
- **Status:** Accepted
- **Decision:** Primitives, parametric profiles, extrude/revolve, Booleans, fillets, patterns and transforms, edited through forms and manipulators. No freehand constraint sketcher in the prototype. FreeCAD is reached through files.
- **Alternatives:** build a full interactive parametric modeller; embed FreeCAD; adapt Chili3D (AGPL-3.0).
- **Why:** Funded multi-year attempts at a full web modeller have stalled or closed. FreeCAD cannot be embedded in a web window. The constrained modeller meets the brief's stated needs.
- **Revisit if:** the owner's real projects are repeatedly blocked by the modeller's limits — then add a `planegcs`-based sketcher under a new decision record.
- **Evidence:** A5 §2, §5–6, §15.

### D-24 Meshes are a separate, permanently labelled asset class
- **Status:** Accepted
- **Decision:** Imported triangle meshes are never presented as parametrically editable. Any conversion to a solid is a new derived asset with a stated fitting error. The supported reconstruction route is re-modelling over the mesh.
- **Why:** Mesh-to-solid conversion is reliable only for simple prismatic shapes; the available tools are immature.
- **Revisit if:** a reconstruction tool with independent validation appears.
- **Evidence:** A5 §8.

### D-25 Exchange formats
- **Status:** Accepted
- **Decision:** STEP for exact geometry and assemblies; GLB for display; 3MF (preferred) and STL for meshes; a Cortexa asset bundle for archive. The original import is always preserved. Units are recorded on every import; unit-less formats require an explicit, recorded answer.
- **Alternatives:** IGES as a primary format; proprietary formats; USD.
- **Why:** STEP is the only widely supported open format preserving exact geometry, structure, names, colours and units.
- **Revisit if:** none foreseen.
- **Evidence:** A5 §7.

### D-26 Assemblies: database-authoritative, explicit joints, no general solver initially
- **Status:** Accepted
- **Decision:** An assembly revision is a set of instances pinning exact asset versions with placements and optional typed joints. The kernel builds compounds for display, interference, mass roll-up and export.
- **Alternatives:** kernel-authoritative assemblies (OCCT XDE documents); a constraint solver from the start (CadQuery's, or FreeCAD's inside FreeCAD).
- **Why:** Exact version pinning and cross-project reference are database concerns. build123d's joint model has no solver by design.
- **Revisit if:** closed kinematic loops are needed.
- **Evidence:** A5 §9.

### D-27 Materials: curated open library with per-property provenance
- **Status:** Accepted
- **Decision:** Versioned material records seeded only from sources whose terms permit it (NIST cryogenic fits, FreeCAD cards under their own licences, `bd_materials`). Every seeded value is labelled "typical value — not a design allowable".
- **Alternatives:** copy values from MMPDS, MatWeb or similar.
- **Why:** Those sources are sold or forbid reproduction. No open aerospace database with design allowables exists.
- **Revisit if:** an openly licensed allowables database is published.
- **Evidence:** A5 §10.

---

## F. Simulation

### D-28 Two axes: model fidelity (L0–L2) and evidence (E0–E2)
- **Status:** Accepted
- **Decision:** Every result records fidelity and evidence separately. The brief's Level 3 corresponds to L2 with E2. "Validated" is reserved for results compared with physical data, with scope stated. "Safe" is never used.
- **Alternatives:** the brief's single four-level ladder.
- **Why:** A single ladder implies that a more complex solver is more trustworthy. Verification and validation are distinct from model complexity.
- **Revisit if:** none foreseen.
- **Evidence:** A6 §8.

### D-29 One source of numerical truth: the Python back end
- **Status:** Accepted
- **Decision:** All engineering and astrodynamics numbers are computed in Python. The front end displays and interpolates. The only exception is a watermarked local sandbox (D-35), which never produces recorded results.
- **Alternatives:** a propagator in a browser worker (recommended in A7); physics duplicated in TypeScript and Python.
- **Why:** One implementation to verify; reference tests in one language; a local request costs milliseconds.
- **Revisit if:** interactive trajectory editing exceeds a 100 ms response after optimisation.
- **Evidence:** A7 §1, §8 (contrary recommendation noted).

### D-30 First structural solver: CalculiX with Gmsh
- **Status:** Accepted
- **Decision:** CalculiX 2.24 as a separate executable, meshed by Gmsh **pinned at 4.15.2**, both from conda-forge, each in a worker. A project-owned reader for CalculiX result files.
- **Alternatives:** Code_Aster (no macOS build; development line only on conda-forge for Windows; steep learning curve); FEniCSx, MOOSE, deal.II, Elmer (frameworks or heavy installations); scikit-fem (kept as a zero-install cross-check for small problems).
- **Why:** One executable driven by a text file, with builds for x86_64 and ARM64 Linux, covering static, modal, buckling, thermal and radiation analysis.
- **Revisit if:** the verification suite cannot be made to pass on the device; or Gmsh's licence position is clarified (then reconsider version 5).
- **Evidence:** A6 §1–2; A10 §6.

### D-31 Results display: VTU archive, surface extraction to Three.js; no vtk.js
- **Status:** Accepted
- **Decision:** Results are archived as VTK unstructured grids; PyVista extracts surfaces and fields; the engine draws them.
- **Alternatives:** vtk.js (no unstructured-grid reader); remote rendering with trame (software rendering inside the Chromebook's Linux environment).
- **Why:** Fits a Three.js application; keeps all rendering on the real GPU.
- **Revisit if:** volume slicing of large models is needed on capable hardware.
- **Evidence:** A6 §6; A10 §2.

### D-32 Flight: owned calculations in Version 1; TudatPy with GMAT reference in Version 2
- **Status:** Accepted
- **Decision:** Version 1 flies on Cortexa-owned, tested calculations: two-body motion, Lambert transfers, the rocket equation and a point-mass ascent with drag, gravity and spin boost. They are fast enough to play with and are verified against textbook cases. Numerical propagation with TudatPy 1.1.0, cross-checked by GMAT R2026a, is a Version 2 optional pack; each engine runs in its own environment and process.
- **Fallback:** Orekit through `orekit-jpype`.
- **Alternatives:** GMAT or Basilisk as the primary engine (as the brief suggests); poliastro (archived 2023); Nyx (AGPL-3.0).
- **Why:** The owner's machine is x86_64, so TudatPy is available, but disk and memory are better spent on the world in Version 1. TudatPy's documented scope fits a whole-solar-system application and it is BSD-licensed; GMAT's strength is as an independent, flight-proven reference.
- **Revisit if:** the owned calculations cannot express what the owner wants to fly. The choice of TudatPy over Orekit rests on documented scope, not a tested comparison.
- **Evidence:** A7 §1–3, §11; owner's device reading.

### D-33 Thermochemistry: NASA CEA, CoolProp, Cantera
- **Status:** Accepted
- **Decision:** NASA's Apache-licensed CEA 3.3.4 with official Python bindings for rocket performance; CoolProp for fluid properties; Cantera for general chemistry.
- **Alternatives:** RocketCEA (GPL, wraps legacy Fortran — superseded).
- **Evidence:** A6 §4; A7 §4.

### D-34 Fluid dynamics and coupling deferred
- **Status:** Deferred
- **Decision:** No fluid dynamics before the last engineering phase. When introduced: curated bounded templates, SU2 before OpenFOAM, each with its own benchmark. preCICE coupling only for a specific case where it demonstrably changes the answer.
- **Why:** No native OpenFOAM outside Linux, no official sizing guidance, judgement a non-expert cannot safely automate, and hardware that is unlikely to cope.
- **Revisit if:** the owner has capable hardware and a concrete need.
- **Evidence:** A6 §3, §5.

### D-35 Real-time sandbox physics deferred and fenced
- **Status:** Deferred
- **Decision:** Rapier or Jolt may later provide a local-scale, watermarked sandbox. Never for orbital motion; never a source of recorded results.
- **Why:** Both are single precision; Jolt's own documentation says it is mainly for games.
- **Evidence:** A7 §7.

---

## G. Missions and experiments

### D-36 Missions: typed dependency graph, manifest and lock, evidence-linked status
- **Status:** Accepted
- **Decision:** Missions are graphs of nodes and typed dependencies carrying requirements. A scenario is a manifest; each evaluation produces an immutable lock of exact versions. Status is assumed, incomplete or satisfied, plus the derived states violated and stale. Consequences of a change are shown by budget propagation at L1.
- **Alternatives:** only the brief's three states; automatic updating of recorded missions to the newest design versions; a project-management tool.
- **Why:** Without *stale*, a dependency would remain green after its vehicle changed. Automatic updating would violate the brief.
- **Revisit if:** none foreseen.
- **Evidence:** A8 §5; A9 §5.

### D-37 Experiment records: native, immutable, mapped to W3C PROV
- **Status:** Accepted
- **Decision:** Cortexa's own tables, shaped to map onto the PROV entity/activity/agent model, with optional standard export later.
- **Alternatives:** AiiDA, MLflow, Sumatra, signac, DVC experiments, Snakemake.
- **Why:** Each brings its own daemon, storage or assumptions; none models pinned engineering assets and mission dependencies.
- **Evidence:** A8 §6.

---

## H. Interface

### D-38 Interface: one world, five modes, one selection card
- **Status:** Accepted (amended in 1.1)
- **Decision:** The world fills the screen. Five modes: **Explore, Build, Missions, Test, Chronicle**. A home view, "Your Solar System", shows the owner's holdings. Selecting anything fills one card: a few facts and actions, with Details and Sources closed until wanted. Data catalogue and licences sit under "Under the hood" in settings.
- **Alternatives:** an engineering workstation with dense panels (the brief; version 1.0); free docking by default; separate applications.
- **Evidence:** A9 §11; owner's direction.

### D-39 Interface libraries
- **Status:** Accepted
- **Decision:** Radix UI with shadcn/ui and Tailwind; Dockview (MIT core only); React Flow; TanStack Table; Apache ECharts; `cmdk`; `driver.js`.
- **Excluded:** Shepherd.js and Intro.js (AGPL); Dockview enterprise features; GSAP (not open source).
- **Revisit if:** a chosen library is relicensed or abandoned; fallbacks are named in Blueprint §13.8.
- **Evidence:** A9 §7.

### D-40 Character: a game of ownership — no teaching layer
- **Status:** Accepted (replaces the "learning layer" of version 1.0)
- **Decision:** Cortexa is played, not studied. No tutorials beyond a dismissible first-run hint strip; no lessons, quizzes, knowledge scores, guided investigations, glossary pop-ups or notebooks. Text never appears to instruct. The game shows consequences ("launching from here adds about 409 m/s"), and a one- or two-sentence "what is this?" exists only on request. The Chronicle records what the owner has done and notes firsts; there are no points or levels.
- **Alternatives:** three-depth explanations, "why" cards and guided investigations (version 1.0, drawn from learning research); a conventional game with invented scenery and scoring.
- **Why:** The owner's explicit instruction: fun and visually striking, learned by experimenting, "not an educational magazine".
- **Revisit if:** the owner asks for more guidance in a specific area.
- **Evidence:** owner's direction; A9 §8 for what was removed.

---

## I. Operations and governance

### D-41 Source control: one private repository, source only
- **Status:** Accepted
- **Decision:** A private GitHub repository holding source, tests, catalogue files and documentation. Short-lived branches; automated tests on Linux for every change. Local and automated checks for secrets and large files. User data is outside the repository by construction.
- **Open item for the owner:** whether the repository should remain under its present account (Blueprint §17.3).
- **Evidence:** A8 §10.

### D-42 Backup: consistent snapshots to a shared folder or external drive, with restore drills
- **Status:** Accepted; target verified at gate G6
- **Decision:** SQLite's online backup produces a consistent snapshot; the snapshot, asset store and experiment records are written to a ChromeOS-shared folder or external drive by restic (encrypted, deduplicated), with a plain self-describing archive export as the tool-independent recovery path. Restores are rehearsed automatically and the last backup date is shown.
- **Alternatives:** ChromeOS's whole-environment Linux backup alone (manual, large, tied to CPU architecture); BorgBackup; Kopia; copying the live database file.
- **Revisit if:** restic does not behave on ChromeOS shared folders — then use rotated archives.
- **Evidence:** A8 §9; A10 §8.

### D-43 Installation and update on the Chromebook
- **Status:** **Provisional — gate G5**
- **Decision:** One pasted line installs; a launcher icon starts the back end and opens the window; an update command backs up, fetches, installs, migrates, self-tests and restarts, leaving the previous version in place on failure. The delivery route from the private repository (browser-downloaded release archive, or a read-only token) is chosen at G5.
- **Evidence:** A10 §7.

### D-44 Development governance
- **Status:** Accepted
- **Decision:** Decision records in a standard format; this register as index; a state document updated every session; import contracts; a mechanical check that a dependency change is accompanied by a decision record; numbers rather than pixels as the primary test oracle.
- **Evidence:** A8 §12–13.

### D-45 Local-service security
- **Status:** Accepted
- **Decision:** Loopback binding, one fixed port, per-launch token, `Host` and `Origin` validation, no cross-origin allowances, cross-origin isolation headers, no telemetry, outbound requests only from the back end to catalogued providers.
- **Evidence:** A8 §15 (risk 11); A10 §3.

### D-46 No in-application AI in the initial versions
- **Status:** Accepted
- **Decision:** As the brief requires. Any later assistant may propose but not commit, overwrite or alter records without explicit confirmation.

### D-47 Hardware posture: Version 1 on the present Chromebook
- **Status:** Accepted (amended in 1.1 with measurements)
- **Decision:** Build for the measured machine: x86_64; 6.4 GiB of memory visible to Linux; a 26 GB Linux disk with 2.8 GB free. Rendering in ChromeOS Chrome with WebGL 2 as a first-class path; a lean data tier; one heavy job at a time, admitted only if it fits; optional packs for heavy components. Installation does not proceed until gate G0 (disk) passes. Depend only on what all variants of the ChromeOS Linux environment share.
- **Revisit if:** the owner changes hardware — then open Version 2.
- **Evidence:** A10; owner's readings of 22 December 2026.

### D-49 Sites, holdings and site reports
- **Status:** Accepted (new in 1.1)
- **Decision:** A site is a claimed place on any world, stored in the registry; installations pin exact asset versions at a site; holdings are derived and drawn on the system map. Every site has a report that states the real conditions of the place as consequences for what is built there, and two reports can be compared side by side. Version 1 has no resources, money or construction time.
- **Alternatives:** free placement with no persistent site; an economy or resource model in Version 1.
- **Why:** The owner wants to own, build anywhere, and have the place matter — "Antarctica is much different from North America". The owner asked to build freely.
- **Revisit if:** the owner wants a rules mode (budgets, supply); it can be layered on this model.
- **Evidence:** owner's direction; A4 §5 for the available conditions. Earth surface-climate data is not yet sourced (Blueprint §6.11).

### D-50 The Hangar: ready-made structures
- **Status:** Accepted (new in 1.1)
- **Decision:** A library of installable structures from three sources: generic Cortexa originals authored as recipes; the owner's own designs; and models the owner imports. Each is an ordinary versioned asset declaring its footprint, slope limit and, for flight hardware, the properties the calculations need. Cortexa ships no recreations of real proprietary vehicles; imported models keep their source and terms.
- **Alternatives:** build-it-yourself only (the brief); bundling third-party model packs.
- **Why:** The owner wants to install things "whose structure has been built before" as well as things built by hand.
- **Revisit if:** an openly licensed model collection with clear terms is identified — then it may be offered as a catalogued download.
- **Evidence:** owner's direction; A5 §7 for formats.

### D-51 Place names from official gazetteers
- **Status:** Accepted; sources to be confirmed in Stage B (new in 1.1)
- **Decision:** IAU Gazetteer of Planetary Nomenclature for other worlds; Natural Earth (public domain) for Earth; GeoNames optional. Names are catalogued data, shown with zoom, searchable, with type, size and name origin in a line or two. Long descriptions are not bundled; the card links out.
- **Alternatives:** no names; scraped encyclopedia text bundled into the game.
- **Why:** The owner expects named, described places; bundled encyclopedia text would be both a licensing burden and the "educational magazine" the owner rejected.
- **Revisit if:** a source's terms prove unsuitable on reading.
- **Evidence:** brief web checks on 22 December 2026 (not in the annexes): gazetteer downloads per body in shapefile, KML and delimited text; Natural Earth public-domain terms and 7,342 populated places.

### D-52 Version 1 and Version 2
- **Status:** Accepted (new in 1.1)
- **Decision:** Version 1 is everything that fits the present Chromebook, delivered as Stage 0 and five playable stages (A–E). Heavy components — the stress-test solver, and later the numerical trajectory engine — are optional packs installed on first use. Version 2 begins after a hardware upgrade and is ordered by the owner at that time.
- **Why:** The owner's instruction: push the present machine to its limit, then expand.
- **Revisit if:** gate G0 or G1 shows the machine cannot carry a stage as designed — then that stage is trimmed and the cut recorded, not silently dropped.
- **Evidence:** owner's direction and device readings.

### D-48 Optional remote runner
- **Status:** Deferred
- **Decision:** Jobs run locally. Because a job is fully described by its directory, a runner that executes a job directory on another machine the owner controls may be added without architectural change. Data remains local-first.
- **Revisit if:** the owner needs analyses the Chromebook cannot run.
- **Evidence:** A10 §9.

---

## Not to be introduced without a new decision record

CesiumJS at runtime · Unreal, Unity, Godot or Bevy · react-three-fiber in the engine · Electron or Tauri (until D-02's condition is met) · any message broker or task-queue framework (Redis, RabbitMQ, Celery, RQ, Dramatiq, Huey, Procrastinate) · PostgreSQL or any database server · document stores · Docker, Podman or Kubernetes · Git LFS, DVC, git-annex, lakeFS or Oxen for user data · AiiDA, MLflow or similar tracking frameworks · SQLModel · Redux or Jotai · GraphQL or gRPC · authentication or account systems · any AGPL-licensed library linked or copied · Gmsh 5 · Code_Aster, MOOSE, deal.II, FEniCSx, Elmer · OpenFOAM, SU2 or preCICE before Phase 6 · vtk.js · any in-application AI agent · any cloud service as a required component · any lesson, quiz, knowledge score, guided tutorial or unprompted explanatory text · any resource, money or construction-time system (until the owner asks for one).
