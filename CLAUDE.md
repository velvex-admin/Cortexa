# Rules for working on Cortexa

- Read `docs/PROJECT_STATE.md` and `docs/DECISIONS.md` before acting. Do not rely on conversation memory.
- The owner is not a programmer. Whatever they must do is written as numbered steps in plain words with exact commands. Be formal and direct; do not soften bad news.
- Cortexa is a game: no lessons, quizzes or unprompted explanations; plain words on screen.
- This project is private and unrelated to any business of the owner. Do not publish it, connect it to other services, or save anything about it to assistant memory.
- Do not add, replace or remove a dependency without a decision record and an entry in `docs/dependencies.json`.
- `packages/engine` must not import React. Workers must not open the database. `tools/check.sh` checks both the layers and the rules.
- All physics is computed in `backend/`. The browser only draws and interpolates.
- Every value shown is labelled Real, Calculated or Illustrative. Every result has an outcome class and names its limits.
- Never commit scientific data, user data, solver output or secrets.
- Before committing: `CORTEXA_TEST_DATA=<folder holding datasets/> tools/check.sh`, and for interface changes `node tests/e2e/play.cjs <address with key>`. Report failures verbatim.
- Never delete anything on the owner's machine on your own initiative.

## Finding things

| Path | Holds |
|---|---|
| `backend/cortexa/api` | Server, routes, setup, drives |
| `backend/cortexa/{astro,data,environment}` | Positions, maps and heights, conditions at a place |
| `backend/cortexa/{simulation,workers}` | Flights, journeys, stress tests, trials, reach, fleet; workers are separate processes |
| `backend/cortexa/rocketry` | Engines and rockets worked out from the owner's choices |
| `backend/cortexa/{registry,geometry,missions,experiments}` | Projects, designs, versions, plans, records |
| `packages/engine/src` | The 3D engine |
| `apps/web/src` | The interface |
| `catalogue/`, `hangar/` | Data sources with checksums; ready-made structures |
| `scripts/` | Install, uninstall, release |

## Running it for development

    pixi install -e dev && pnpm install
    CORTEXA_DATA=<folder> PYTHONPATH=backend .pixi/envs/dev/bin/python -m cortexa.api.app
    scripts/release.sh          # writes dist/cortexa-<version>.tar.gz
