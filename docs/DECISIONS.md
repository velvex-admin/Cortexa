# Decisions

Written by `tools/check_governance.py --write`. Newer records supersede older ones where they say so.

| No. | Decision | Approved by the owner |
|---|---|---|
| [D-01](decisions/D-01.md) | Product architecture: local web application, modular monolith, supervised workers | yes |
| [D-02](decisions/D-02.md) | Shell: ChromeOS Chrome for the interface, Linux environment for the back end; no desktop shell | yes |
| [D-03](decisions/D-03.md) | Environment and toolchain: pixi with one lockfile; nothing frozen | yes |
| [D-04](decisions/D-04.md) | Back-end framework: FastAPI on Uvicorn, one process, loopback only | yes |
| [D-05](decisions/D-05.md) | Database: SQLite with SQLAlchemy and Alembic | yes |
| [D-06](decisions/D-06.md) | Asset storage: content-addressed files with metadata in SQLite | yes |
| [D-07](decisions/D-07.md) | Job execution: supervisor, job table, one process per job, job-directory contract | yes |
| [D-08](decisions/D-08.md) | Front-end stack: React, TypeScript, Vite; TanStack Query and Zustand | yes |
| [D-09](decisions/D-09.md) | The 3D engine is an imperative package with no React dependency | yes |
| [D-10](decisions/D-10.md) | Main renderer: Three.js only; CesiumJS not used at runtime | yes |
| [D-100](decisions/D-100.md) | Everything that is necessary for realism, without asking each time; the docking to the last metre | yes |
| [D-101](decisions/D-101.md) | The halo orbit at the Moon, Artemis IV and V as planned since October 2026, and the skip entry of Orion | yes |
| [D-102](decisions/D-102.md) | Held upright by its engines, past the tower, and what the makers hold back | yes |
| [D-103](decisions/D-103.md) | Starship comes back: the ship on its belly, the booster to its tower | yes |
| [D-104](decisions/D-104.md) | Turns during the climb | yes |
| [D-105](decisions/D-105.md) | On the way: signal, people, cold propellant, standing after a landing | yes |
| [D-106](decisions/D-106.md) | A drive over real ground | yes |
| [D-107](decisions/D-107.md) | Days beside the fixed date, things with serial numbers, work that takes days | yes |
| [D-108](decisions/D-108.md) | As built: hidden differences between a thing and its drawing, by a fixed rule | yes |
| [D-109](decisions/D-109.md) | Rare harm is added up | yes |
| [D-11](decisions/D-11.md) | Renderer back end: `WebGPURenderer` with TSL, WebGL 2 fallback | yes |
| [D-110](decisions/D-110.md) | Does it fit: a payload is judged by the usable space, the adapter and the height of its centre of mass | yes |
| [D-111](decisions/D-111.md) | The life of reusable things, and the real fleet of the freeze | yes |
| [D-112](decisions/D-112.md) | A satellite serves only with its ground part | yes |
| [D-113](decisions/D-113.md) | Limits watched in flight, readings, the investigation, grounding, known faults | yes |
| [D-114](decisions/D-114.md) | Objectives, prediction and comparison; Starship flight by flight | yes |
| [D-115](decisions/D-115.md) | Flights that may not be made; destruction, fall and blast | yes |
| [D-116](decisions/D-116.md) | Orbit: break-up model, clouds, warnings, hits, rules | yes |
| [D-117](decisions/D-117.md) | Sound, synthesised from calculated figures | yes |
| [D-118](decisions/D-118.md) | Faults of the craft after the climb | yes |
| [D-119](decisions/D-119.md) | Walls of tanks: buckling and bursting | yes |
| [D-12](decisions/D-12.md) | Planet surfaces: NASA-AMMOS `3d-tiles-renderer`, one instance per body | yes |
| [D-120](decisions/D-120.md) | The real Starship flights as calculated flights | yes |
| [D-121](decisions/D-121.md) | Closed sea and air, the sea below an escaping crew, and seconds closed by fragments | yes |
| [D-122](decisions/D-122.md) | The comparisons that did not agree | yes |
| [D-123](decisions/D-123.md) | A search for errors, and what it found | yes |
| [D-124](decisions/D-124.md) | The unknown: a hidden nature, measuring, built inventions, and surprises | yes |
| [D-125](decisions/D-125.md) | A base that grows, gathers dust, wears out and is repaired | yes |
| [D-126](decisions/D-126.md) | A laboratory of principles | yes |
| [D-127](decisions/D-127.md) | A second mind inside Cortexa | yes |
| [D-128](decisions/D-128.md) | Mars with people | yes |
| [D-129](decisions/D-129.md) | The nine comparisons of 3.4, and what they led to | requested |
| [D-13](decisions/D-13.md) | Scale and precision: 64-bit universe graph, camera-relative rendering, split depth | yes |
| [D-130](decisions/D-130.md) | What a machine weighs, and a second mind that invents from an empty sheet | requested |
| [D-131](decisions/D-131.md) | Talking with the second mind, on the owner's computer alone | requested |
| [D-132](decisions/D-132.md) | The owner's work is shown where it was done, and every update proves that it kept it | requested |
| [D-133](decisions/D-133.md) | The repository is public, under the Apache License 2.0 | yes |
| [D-14](decisions/D-14.md) | Atmospheres physically based; clouds from dated imagery | yes |
| [D-15](decisions/D-15.md) | Native engines and existing viewers rejected | yes |
| [D-16](decisions/D-16.md) | Ephemerides: SPICE through SpiceyPy in the back end; the browser interpolates | yes |
| [D-17](decisions/D-17.md) | Conventions: time, frames, units | yes |
| [D-18](decisions/D-18.md) | Datasets: manifest-driven catalogue, data outside Git, stream-first through a caching proxy | yes |
| [D-19](decisions/D-19.md) | Provenance: five classes stored, three plain labels shown | yes |
| [D-20](decisions/D-20.md) | One environment provider; lightweight models first | yes |
| [D-21](decisions/D-21.md) | Geometry kernel: OCCT through build123d, in an isolated worker | yes |
| [D-22](decisions/D-22.md) | Design source of truth: recipe plus stored results per immutable revision | yes |
| [D-23](decisions/D-23.md) | Modelling scope: form-driven recipe modeller; FreeCAD as optional external editor | yes |
| [D-24](decisions/D-24.md) | Meshes are a separate, permanently labelled asset class | yes |
| [D-25](decisions/D-25.md) | Exchange formats | yes |
| [D-26](decisions/D-26.md) | Assemblies: database-authoritative, explicit joints, no general solver initially | yes |
| [D-27](decisions/D-27.md) | Materials: curated open library with per-property provenance | yes |
| [D-28](decisions/D-28.md) | Two axes: model fidelity (L0–L2) and evidence (E0–E2) | yes |
| [D-29](decisions/D-29.md) | One source of numerical truth: the Python back end | yes |
| [D-30](decisions/D-30.md) | First structural solver: CalculiX with Gmsh | yes |
| [D-31](decisions/D-31.md) | Results display: VTU archive, surface extraction to Three.js; no vtk.js | yes |
| [D-32](decisions/D-32.md) | Flight: owned calculations in Version 1; TudatPy with GMAT reference in Version 2 | yes |
| [D-33](decisions/D-33.md) | Thermochemistry: NASA CEA, CoolProp, Cantera | yes |
| [D-34](decisions/D-34.md) | Fluid dynamics and coupling deferred | yes |
| [D-35](decisions/D-35.md) | Real-time sandbox physics deferred and fenced | yes |
| [D-36](decisions/D-36.md) | Missions: typed dependency graph, manifest and lock, evidence-linked status | yes |
| [D-37](decisions/D-37.md) | Experiment records: native, immutable, mapped to W3C PROV | yes |
| [D-38](decisions/D-38.md) | Interface: one world, five modes, one selection card | yes |
| [D-39](decisions/D-39.md) | Interface libraries | yes |
| [D-40](decisions/D-40.md) | Character: a game of ownership — no teaching layer | yes |
| [D-41](decisions/D-41.md) | Source control: one private repository, source only | yes |
| [D-42](decisions/D-42.md) | Backup: consistent snapshots to a shared folder or external drive, with restore drills | yes |
| [D-43](decisions/D-43.md) | Installation and update on the Chromebook | yes |
| [D-44](decisions/D-44.md) | Development governance | yes |
| [D-45](decisions/D-45.md) | Local-service security | yes |
| [D-46](decisions/D-46.md) | No in-application AI in the initial versions | yes |
| [D-47](decisions/D-47.md) | Hardware posture: Version 1 on the present Chromebook | yes |
| [D-48](decisions/D-48.md) | Optional remote runner | yes |
| [D-49](decisions/D-49.md) | Sites, holdings and site reports | yes |
| [D-50](decisions/D-50.md) | The Hangar: ready-made structures | yes |
| [D-51](decisions/D-51.md) | Place names from official gazetteers | yes |
| [D-52](decisions/D-52.md) | Version 1 and Version 2 | yes |
| [D-53](decisions/D-53.md) | Renderer: Three.js WebGLRenderer, pinned at r187 (gate G2 fallback adopted) | pending |
| [D-54](decisions/D-54.md) | Planet surfaces: Cortexa's own quadtree | pending |
| [D-55](decisions/D-55.md) | Earth's glow: Cortexa's own single-scattering atmosphere shader | pending |
| [D-56](decisions/D-56.md) | Portable drive: the world travels, the program does not | requested |
| [D-57](decisions/D-57.md) | Backups by Cortexa's own verified copy; restic not used | pending |
| [D-58](decisions/D-58.md) | Lighter packaging for the Chromebook | pending |
| [D-59](decisions/D-59.md) | The stress solver is part of the installation, not an extra pack | pending |
| [D-60](decisions/D-60.md) | Depth: reversed, 32-bit floating point; logarithmic as fallback | pending |
| [D-61](decisions/D-61.md) | What latitude means | pending |
| [D-62](decisions/D-62.md) | Fewer interface libraries; hand-written client | pending |
| [D-63](decisions/D-63.md) | jplephem beside SpiceyPy, and a correction of excerpt files | pending |
| [D-64](decisions/D-64.md) | Maps travel in streams; fine ground is drawn by default | pending |
| [D-65](decisions/D-65.md) | Which third-party pictures are kept in the repository | pending |
| [D-66](decisions/D-66.md) | Cortexa makes room when nobody is there | pending |
| [D-67](decisions/D-67.md) | Scanned materials for structures and near ground | requested |
| [D-68](decisions/D-68.md) | Detailed structures, and renewal of those already standing | requested |
| [D-69](decisions/D-69.md) | Light that settles, clouds with depth, and the cinematic camera | requested |
| [D-70](decisions/D-70.md) | Smooth movement comes first | requested |
| [D-71](decisions/D-71.md) | Sharper real pictures: aerial photographs and the full maps of the moons | requested |
| [D-72](decisions/D-72.md) | The rocket works | requested |
| [D-73](decisions/D-73.md) | Trials, evidence and failures | requested |
| [D-74](decisions/D-74.md) | Reach, and what has not been done yet | requested |
| [D-75](decisions/D-75.md) | What is put into orbit stays there | requested |
| [D-76](decisions/D-76.md) | Worlds without measured heights are drawn in their own manner | requested |
| [D-77](decisions/D-77.md) | Purpose: a private copy of the space industry of December 2026, and a proving ground for inventions | yes |
| [D-78](decisions/D-78.md) | Worlds: the Sun, Earth, the Moon, Mars, Phobos and Deimos | yes |
| [D-79](decisions/D-79.md) | The date stands still on 31 December 2026 | yes |
| [D-80](decisions/D-80.md) | The register: real hardware with public figures | yes |
| [D-81](decisions/D-81.md) | Readiness, evidence and gates; nothing by chance | yes |
| [D-82](decisions/D-82.md) | Models of the surroundings that can be tested against measurements | requested |
| [D-83](decisions/D-83.md) | Flight core: one vehicle from lift-off to the end | requested |
| [D-84](decisions/D-84.md) | Proving calculations and the real cases they must reproduce | requested |
| [D-85](decisions/D-85.md) | Derived data: small tables made from large public archives | requested |
| [D-86](decisions/D-86.md) | Version 2 runs on the present Chromebook | yes |
| [D-87](decisions/D-87.md) | Programmes: the real order of steps, assessment of flights, and programmes of the owner's own | requested |
| [D-88](decisions/D-88.md) | Six kinds of invention, and the wheel, power, habitat, plant and relay calculations | requested |
| [D-89](decisions/D-89.md) | Operating day by day: one net, one clock, named faults, and a search for causes | requested |
| [D-90](decisions/D-90.md) | The evidence book: ranges, comparisons, credibility, and results that others can repeat | requested |
| [D-91](decisions/D-91.md) | An automatic search over designs, with the same tests and gates as the owner's own | requested |
| [D-92](decisions/D-92.md) | Rockets with open parts: gaps with recommendations, judged by the published facts | yes |
| [D-93](decisions/D-93.md) | Open parts for landers, ships and suits | yes |
| [D-94](decisions/D-94.md) | No quality is given up for a small computer | yes |
| [D-95](decisions/D-95.md) | The two longest sums of a flight are also written in C | requested |
| [D-96](decisions/D-96.md) | A film of a flight, drawn picture by picture | requested |
| [D-97](decisions/D-97.md) | First stages that come back and land | yes |
| [D-98](decisions/D-98.md) | Towers on the real launch pads | yes |
| [D-99](decisions/D-99.md) | The wind during the climb | yes |
