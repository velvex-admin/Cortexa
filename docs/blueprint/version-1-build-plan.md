# Cortexa — Version 1 Specification and Build Plan

> **Later note, 23 December 2026.** Version 1 has been built. This document is the plan it was built from and is kept unchanged. For what exists, see `docs/PROJECT_STATE.md`; where the two differ, the newer decision records in `docs/decisions/` apply.

**Version 1.1 · 22 December 2026 · Status: proposed, awaiting the owner's go-ahead**

This document tells the developer exactly what to build, in what order, and how completion is judged. It is subordinate to the *Implementation Blueprint* (architecture) and the *Technical Decision Register* (binding decisions). "Blueprint §9.3" and "D-11" point to those documents.

No implementation has begun. Nothing in the repository has been changed.

---

## 1. What Version 1 is

A sandbox game set in the real solar system, running on the owner's Chromebook. The owner flies anywhere, sees real places with their real names, claims sites, installs ready-made structures or builds new ones, launches from the bases built, and keeps everything. It is learned by playing. Nothing in it teaches.

**Three tests for every feature**

1. Is it fun or beautiful, or does it make building easier? If not, it does not belong in Version 1.
2. Does it tell the truth? Real data underneath; plain labels on top (Blueprint §13.6).
3. Does it fit the machine? x86_64, 6.4 GiB of memory for Linux, a lean storage budget (Blueprint §14.3, §15.2).

---

## 2. Scope

### 2.1 In Version 1

| Stage | Content |
|---|---|
| **0 Foundations** | Installer, launcher, updater, self-test, diagnostics page; walking skeleton; registry core; backup and restore |
| **A The solar system is yours** | Sun, planets, the Moon, Phobos and Deimos, and the giant planets' major moons if the excerpt set is installed; real stars; orbit paths; lighting, phases and eclipses; fly-to; time control and time-lapse; photo mode; home view |
| **B Real places** | Earth, Moon and Mars on real imagery and terrain (lean base maps locally, streaming through the caching proxy); Earth night lights and dated cloud imagery; atmosphere glow on Earth if the graphics processor allows; official place names, searchable; conditions at any spot |
| **C Build and install** | Sites and holdings; site reports and side-by-side comparison; the Hangar with about a dozen generic structures; installing on real terrain; building from primitives with exact sizes, join and cut; importing STEP, GLB and STL; versions, labels, branch, restore, compare; two seeded projects |
| **D Make it fly** | Launch from any site with a Hangar rocket or the owner's own figures: does it reach orbit, and what did the site contribute; transfers to the Moon and Mars; missions linking sites, vehicles and cargo; every attempt recorded and comparable |
| **E Push it** | Stress test of a pressurised tank in CalculiX (optional pack) with a plain verdict; visual quality raised to the limit measured on the device; Chronicle with firsts; storage, backup and restore tools polished |

### 2.2 Outside Version 1

Atmospheres rendered for worlds other than Earth; interiors and magnetic-field layers; the gas giants' descent view; workshop features beyond primitives, join and cut; assemblies with joints; numerical trajectory propagation; entry, landing and rover simulation; modal and thermal analysis; fluid dynamics; resources, money or construction time; lessons, quizzes or scores; any AI feature; any other platform.

---

## 3. Stage 0 gates

Each gate is recorded in `PROJECT_STATE.md` with its evidence. A failed gate triggers its stated fallback and a decision record; it is never worked around silently.

| Gate | Procedure | Pass condition | If it fails |
|---|---|---|---|
| **G0 Disk** | The owner frees space or enlarges the Linux disk (Blueprint §14.3); `df -h ~` is read again | At least 15 GB free (planning figure) | Agree with the owner where bulk data goes, or trim the base maps and cache further; record the decision |
| **G1 Device** | The diagnostics page records WebGPU availability, WebGL 2 limits, maximum texture size and a frame-time sample | A complete report exists | — |
| **G2 Rendering** | The five criteria of Blueprint §3.2, on the device and in the test container | All pass | Adopt `WebGLRenderer` (D-11 fallback); if tiles fail, own quadtree (D-12 fallback) |
| **G3 Environment** | `pixi install` from the lockfile, then the self-test; the installed size is recorded | The core environment loads the geometry kernel and an ephemeris kernel | Identify and replace the failing package under a decision record |
| **G4 Persistence** | Trigger tests; migration fixture test; backup-and-restore drill | All pass | Blocker; fix before any feature work |
| **G5 Operation** | The owner installs, starts and updates from the written steps | Done without assistance | Simplify the steps and repeat |
| **G6 Backup target** | Back up to the chosen shared folder or drive; restore to an empty data root; verify | Hashes intact | Use rotated archives (D-42 fallback) |

**Already known from the owner's readings:** x86_64; 6.4 GiB memory visible to Linux; Linux disk 26 GB with 2.8 GB free; host name `penguin`.

**Delivery route (decided at G5).** Two candidates for getting releases from the private repository onto the Chromebook:

1. *Release archive.* The owner downloads a release archive in Chrome while signed in to GitHub and moves it into the Linux files folder; the update script consumes it. No credential is stored on the Chromebook.
2. *Read-only token.* A fine-grained, read-only, single-repository token is stored once in Linux; the update command fetches releases itself.

Route 1 is the default because it stores no credential.

**Work that does not wait for G0.** Milestones M0–M2 are developed and tested in the cloud container and need nothing installed on the Chromebook. G0 must pass before the first installation, which is wanted as early as M1.

---

## 4. Milestones

A milestone is complete when its acceptance criteria (Blueprint §21.3) pass in automated tests and, where marked, on the device.

| Milestone | Stage | Deliverables | Acceptance |
|---|---|---|---|
| **M0 Scaffold and governance** | 0 | Repository layout (§5); lockfile for `linux-64`, with a small core environment and separate optional packs; one-command test runner; import contracts; licence register; secret and large-file checks; "dependency change requires decision record" check; `PROJECT_STATE.md`, `DECISIONS.md`, decision records for D-01 to D-52; the three planning documents and annexes under `docs/` | A deliberately bad change is rejected by each check |
| **M1 Walking skeleton** | 0 | Interface shell → back end → fake job → event stream → database → backup → restore; job supervisor with the fake solver; installer, launcher, updater, self-test, diagnostics page | G0, G1, G3, G5, G6; A16 (fake solver); A18 |
| **M2 Registry core** | 0 | Projects, assets, versions, content store, drafts, sites, installations, event log, per-project state | G4; A10, A11, A13 |
| **M3 The solar system** | A | Rendering spike, then: universe graph, camera-relative rendering, split depth; astronomy service, kernel manifest, ephemeris windows, interpolation; bodies, orbit paths, shadows and eclipses, stars; time control; selection, fly-to; photo mode; home view | G2; A1–A6 |
| **M4 Real places** | B | Data catalogue; verified downloads; caching tile proxy with size cap; lean base maps; streamed imagery and terrain for Earth, Moon, Mars; night lights and dated clouds; place names with search; environment provider (Stage 1 subset); selection card with Sources | A7, A8, A9, A19, A21, A25 |
| **M5 Build and install** | C | Sites, holdings on the system map; site report and comparison; geometry worker; Hangar with the generic structures; drop-on-terrain placement with footprint and slope; primitives with join and cut; import; version graph, labels, branch, restore, compare; export; seeded projects | A11, A12, A13, A22, A24 |
| **M6 Make it fly** | D | Rocket equation, ascent model, two-body and Lambert calculations with reference tests; launch from a site with trajectory drawn from the calculation; transfer planner; missions graph with pinned versions and statuses; experiment records with lock; attempt comparison | A14, A17, A23 |
| **M7 Push it** | E | Optional stress-test pack: CalculiX and Gmsh adapters, pressurised-tank test, mesh-convergence check, result overlay, plain verdict, verification suite, outcome classification; visual quality tiers from device measurements; Chronicle; storage accounting; restore drill in the interface | A15, A16, A20; every criterion re-run on the device |

Ordering: M0 → M1 → M2 are sequential. M3 follows M1. M4 follows M3. M5 follows M2 and M4. M6 follows M5. M7 is last.

Each stage ends with the owner playing it. What the owner finds dull, confusing or missing is fixed before the next stage begins.

---

## 5. Repository layout

```
cortexa/
├─ apps/
│  └─ web/                    React interface (frame, modes, cards)
├─ packages/
│  ├─ engine/                 Three.js engine — no React imports
│  ├─ api-client/             generated from the OpenAPI description
│  └─ shared/                 types, unit formatting, label definitions
├─ backend/
│  └─ cortexa/
│     ├─ core/  registry/  data/  astro/  environment/
│     ├─ geometry/  simulation/  experiments/  missions/  api/
│     └─ workers/             cad, importer, flight, mesher, calculix, fake_solver
├─ catalogue/                 dataset, kernel and gazetteer manifests (small text files)
├─ hangar/                    recipes for the generic structures
├─ verification/              benchmark definitions and reference values
├─ tools/                     install, start, update, backup, doctor
├─ tests/                     end-to-end and cross-cutting tests
├─ docs/
│  ├─ blueprint/              the three planning documents
│  ├─ research/               annexes A1–A10
│  ├─ decisions/              one file per decision record
│  ├─ PROJECT_STATE.md
│  └─ DECISIONS.md
├─ CLAUDE.md                  guardrails for the developing assistant
├─ pixi.toml  pixi.lock
└─ package.json  pnpm-workspace.yaml
```

User data lives in the data root (Blueprint §9.2), never here. Ignore rules and pre-commit checks reject databases, kernels, tiles, CAD files and solver output.

---

## 6. First interfaces

### 6.1 Back end (illustrative; the OpenAPI description is authoritative)

| Group | Operations |
|---|---|
| System | health; diagnostics; storage usage; self-test status; backup now; last backup |
| Events | one server-sent-event stream: job progress, registry changes |
| Projects | list, create, update status, open (returns saved state), save state |
| Sites | claim, rename, list, get report, compare two, list holdings |
| Hangar and assets | list Hangar; install at site; remove; create, import, get draft, update draft, save version, list versions, label, branch, restore, compare, export |
| Astronomy | body list with coverage; ephemeris window; events in a time span; state at an instant |
| Data | catalogue list; tile (`/tiles/{layer}/{z}/{x}/{y}`); place-name search; cache statistics |
| Environment | query (body, location, time, quantities) |
| Flights and tests | set up, check, submit, get, list, compare |
| Jobs | list, get, cancel |
| Missions | list, get, create, update graph |

### 6.2 Engine

| Direction | Messages |
|---|---|
| Interface → engine | set time and rate; focus body; fly to location; set layer visibility; show sites and installations; place structure (preview and commit); draw trajectory; select by identifier; set quality tier; photo mode; apply saved camera |
| Engine → interface | selection changed; hover information (body, coordinates, place name, ground resolution); drop position with height and slope; camera state for saving; capability report; frame statistics |
| Test hook | A read-only state snapshot (camera, focused body, body positions, loaded tile counts, placed structures) on which end-to-end tests assert |

---

## 7. The Hangar in Version 1

Generic Cortexa originals, authored as recipes, deliberately simple in shape:

| Structure | Adjustable | Declares |
|---|---|---|
| Launch pad | Size | Footprint, slope limit |
| Launch tower | Height | Footprint |
| Tank farm | Tank count and size | Footprint, capacity |
| Hangar building | Length, width, height | Footprint |
| Habitat module | Length, diameter | Footprint, volume |
| Dome | Diameter | Footprint, volume |
| Solar field | Area | Footprint, output from the site's sunlight |
| Antenna dish | Diameter | Footprint |
| Landing pad | Size | Footprint, slope limit |
| Rover | — | Mass |
| Cargo lander | Size | Mass, payload |
| Two-stage rocket | Size class | Stage masses, propellant, thrust, specific impulse |

Rocket figures are generic and labelled as such. The owner may edit them, or import a model and enter figures for it.

## 8. Seed content

Two example projects are created at first start so that the game is not empty. They are placeholders to rename or delete.

| Project | Contents |
|---|---|
| A — Polar launch base | A site in Antarctica with a pad, tower and tank farm from the Hangar; a matching site in Florida for comparison; from Stage D, one recorded launch from each |
| B — Lunar foothold | A site near the lunar south pole with a landing pad and habitat module; one primitive-built structure with two versions; a mission linking it to Project A's rocket |

---

## 9. Working agreement for the developer

1. **Start of every session:** read `PROJECT_STATE.md`, then `DECISIONS.md`. Do not rely on conversation memory.
2. **Work in slices** small enough to finish, test and document within the session.
3. **Tests are first-class:** numerical results are tested against cited reference values with explicit tolerances.
4. **Decisions are binding** (Register rules 1–7). A dependency or technology change without a decision record is a defect.
5. **The owner's design rules outrank developer preference.** No lessons, quizzes, unprompted explanations or dense panels. Plain words on the surface. When in doubt, choose what is more fun and more beautiful, provided it is true.
6. **Never fabricate.** No performance figure, accuracy figure, dataset property or citation is written unless it was measured or read.
7. **Never present more than was achieved.** If a test fails, say so with the output. If a step was skipped, say so.
8. **No user data and no secrets in the repository.**
9. **The owner is not a programmer.** Anything the owner must do is written as numbered steps in plain language, with exact commands to paste.
10. **Nothing is deleted on the owner's machine** on the developer's initiative.
11. **End of every session:** update `PROJECT_STATE.md`; commit; state what was done, what was not, and what is next.
12. **Scope discipline.** Items in §2.2 are not built during Version 1, however convenient. If the machine cannot carry a stage as designed, the stage is trimmed and the cut is recorded.

---

## 10. Document templates

### 10.1 `PROJECT_STATE.md`

```
# Cortexa — Project State
Last updated: <date> · Session: <n>

## Where we are
Stage / milestone: …        Next slice: …

## Gates
G0 … G6: passed / failed / pending — evidence

## Done since last update
## In progress
## Known problems and open questions   (owner input needed? yes/no)

## Device facts
x86_64 · 6.4 GiB memory for Linux · Linux disk free: … · renderer back end: … · max texture size: …

## Storage in use
environment … · base maps … · cache … · owner's data …

## Verification status
Flight … / Ephemerides … / Geometry … / Structural (if pack installed) …

## Pinned versions of note
three · 3d-tiles-renderer · build123d · binding · SpiceyPy · kernels manifest hash
```

### 10.2 `DECISIONS.md`

```
# Cortexa — Decision Index
| ID | Title | Status | Date | Supersedes | Record |
|----|-------|--------|------|------------|--------|
| D-01 | Local web application, modular monolith | Accepted | 2026-12-22 | — | docs/decisions/D-01.md |
```

### 10.3 Decision record

```
# D-NN <title>
Status: Proposed | Accepted | Provisional (gate) | Deferred | Superseded by D-MM
Date:            Approved by owner: yes/no (date)

## Context          what forced a decision
## Decision         one paragraph
## Alternatives     each with the reason it was not chosen
## Consequences     what becomes easier, harder, or fixed
## Revisit if       observable conditions
## Evidence         sources, measurements, test results
```

### 10.4 `CLAUDE.md` (guardrails, abridged)

```
- Read docs/PROJECT_STATE.md and docs/DECISIONS.md before acting.
- Cortexa is a game: no lessons, quizzes or unprompted explanations; plain words on screen.
- Do not add, replace or remove a dependency without a decision record.
- engine/ must not import React. Workers must not open the database.
- All physics is computed in the back end.
- Every stored value has a provenance class; every result has grades and an outcome class.
- Never commit data, kernels, tiles, CAD files, solver output or secrets.
- Run the full check command before committing. Report failures verbatim.
```

---

## 11. Inputs from the owner

| # | Item | Status |
|---|---|---|
| 1 | Processor, memory, disk | **Received:** x86_64; 6.4 GiB; 2.8 GB free of 26 GB |
| 2 | **Free disk space: at least 15 GB** (Blueprint §14.3) | **Needed before the first installation (gate G0)** |
| 3 | Backup target: external drive or Google Drive folder | Needed by M1 |
| 4 | Whether the repository stays under its present account | Needed before the first commit of code; the owner may answer in the first session |
| 5 | Delivery route 1 or 2 (§3) | Needed by M1 |
| 6 | What the owner most wants to build first | Shapes the Hangar and the seed projects |

To see what is using the Linux disk, paste this into the Linux terminal:

```bash
du -h --max-depth=1 ~ 2>/dev/null | sort -h | tail -n 15
```

---

## 12. First session for the developer

1. Confirm the owner's go-ahead and items 2 and 4 of §11.
2. M0: create the layout, lockfile, checks and documents; place the planning documents and annexes under `docs/`; write the decision records and index.
3. Begin M1 with the fake solver and the walking skeleton.
4. Deliver the installer and diagnostics page as early as possible: the graphics capability of the device steers every visual decision after it.
