# Rules for working on Cortexa

- Read `docs/PROJECT_STATE.md` and `docs/DECISIONS.md` before acting. Do not rely on conversation memory.
- The owner is not a programmer. Whatever they must do is written as numbered steps in plain words with exact commands. Be formal and direct; do not soften bad news.
- Purpose (D-77): a personal, faithful copy of the space industry of 31 December 2026 on Earth, the Moon and Mars, and a proving ground for the owner's inventions. It is not a game: nothing by chance (hidden differences of built things follow a fixed rule, rare harm is added up: D-108, D-109), no invented missions, no money. Correct technical terms, each explained on request; no lessons, no quizzes. Never call anything safe, certified or approved by an agency.
- The plan is `docs/PLAN_FUTURE.md` with `docs/PROPOSAL_NEXT.md` (before it `docs/PLAN_CONSEQUENCES.md` and `docs/PLAN_CORTEXA_2.md`). A stage ends only when its "finished only when" is met, by comparison with outside data.
- The date is always 31 December 2026 (D-79), with a count of days beside it that only the owner moves (D-107): planets held where Mars is reachable, Earth always in daylight with a night button, the Moon and Mars on their own clocks.
- A figure enters `register/` only from a page that was opened and read (D-80). What nobody has published stays empty.
- The repository is public since 31 December 2026 under the Apache License 2.0 (D-133): whatever is committed can be read by anyone. The project is personal and unrelated to any business of the owner. Do not commit anything private, connect it to other services, publish it elsewhere, or save anything about it to assistant memory. New third-party data goes into `NOTICE.md` with its terms.
- Do not add, replace or remove a dependency without a decision record and an entry in `docs/dependencies.json`.
- `packages/engine` must not import React. Workers must not open the database. `tools/check.sh` checks both the layers and the rules.
- All physics is computed in `backend/`. The browser only draws and interpolates.
- Every value shown is labelled Real, Calculated or Illustrative; figures in the register are Published, Measured, Estimate or Not published. Every result has an outcome class and names its limits.
- Never commit scientific data, user data, solver output or secrets.
- Before committing: `CORTEXA_TEST_DATA=<folder holding datasets/> tools/check.sh`, and for interface changes `node tests/e2e/play.cjs <address with key>`. Report failures verbatim.
- Never delete anything on the owner's machine on your own initiative.

## Finding things

| Path | Holds |
|---|---|
| `backend/cortexa/api` | Server, routes, setup, drives |
| `backend/cortexa/{astro,data,environment}` | Positions, maps and heights, conditions at a place |
| `backend/cortexa/{simulation,workers}` | Flights, journeys, stress tests, trials, reach, fleet; workers are separate processes |
| `backend/cortexa/proving` | Inventions: a suit's working day, published cases, the ladder of tests and reviews |
| `backend/cortexa/operating` | A base or a machine through months and years: weather, net, stores, contact, faults, causes |
| `backend/cortexa/fleet`, `backend/cortexa/ground` | Days, single things and their work; satellites and their ground part |
| `backend/cortexa/faults` | How rockets are built, causes of failure, readings, the search for the cause, grounding |
| `backend/cortexa/campaign` | Objectives and their scores, the sixteen real Starship flights, the depot |
| `backend/cortexa/safety` | People below a path, stations beside it, blast, falling pieces, refusals |
| `backend/cortexa/orbit`, `simulation/skies.py` | Break-ups, clouds of fragments, risk and rules in orbit |
| `backend/cortexa/evidence` | Ranges, the list of all comparisons, credibility, files for others and their repetition |
| `backend/cortexa/search` | The automatic search over designs: what parts weigh, the method, its published problems |
| `backend/cortexa/gaps`, `backend/cortexa/completing` | Real rockets, landers, ships and suits with open parts: ranges, recommendations, the published facts as judges, and how often they are fooled |
| `backend/cortexa/mind` | The second mind: reads machines and inventions, joins 28 principles, blind trials; `invent.py` invents from the goal, block by block |
| `backend/cortexa/talk` | Talking with it: a language model on this computer, fetched only when the owner asks; it cannot write a figure |
| `backend/cortexa/expedition` | Mars with people: the ways, the ship, the landing, the climb, the people, journeys |
| `backend/cortexa/laboratory` | Machines from basic blocks: substances, stores and processes, the solver and its books, machines to begin from, what blocks weigh, open tasks of NASA |
| `backend/cortexa/unknown`, `backend/cortexa/using` | Open questions of the Moon and Mars with their hidden truth, instruments; built inventions, what can be expected, their use and its surprises |
| `backend/cortexa/rocketry` | Engines and rockets worked out from the owner's choices |
| `backend/cortexa/{registry,geometry,missions,experiments}` | Projects, designs, versions, plans, records |
| `packages/engine/src` | The 3D engine |
| `apps/web/src` | The interface |
| `catalogue/`, `hangar/` | Data sources with checksums; ready-made structures |
| `scripts/` | Install, uninstall, release |
| `README.md`, `docs/USER_GUIDE.md` | For outside readers; for the owner (names the present release file) |

## Running it for development

    pixi install -e dev && pnpm install
    CORTEXA_DATA=<folder> PYTHONPATH=backend .pixi/envs/dev/bin/python -m cortexa.api.app
    scripts/release.sh          # writes dist/cortexa-<version>.tar.gz
