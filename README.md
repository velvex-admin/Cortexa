# Cortexa

**The space industry of 31 December 2026, calculated on your own computer: Earth, the Moon and Mars in 3D, real rockets from real pads, and a proving ground for your own inventions.**

![A Falcon Heavy climbing from Launch Complex 39A, with its height, speed, load and loudness](docs/pictures/falcon-heavy-climb.jpg)

Cortexa is a local web application. A Python server does the physics; a browser draws the result. There is no account and no cloud, and what you make stays on your computer.

Two rules shape everything in it:

- **Nothing happens by chance.** A flight fails because a calculated limit was broken, or because a built part differs from its drawing by a fixed, hidden rule. No dice are thrown.
- **Every number says where it comes from.** Real, calculated or illustrative, with its source. What nobody has published stays empty.

It is one person's project, begun on 22 December 2026 and built with [Claude Code](https://claude.com/claude-code). [How it was built](#how-it-was-built) says who did what.

## What it does

| Area | What is there |
|---|---|
| **Three worlds** | Earth, the Moon and Mars from real maps and heights, with fine public surveys of 45 places on the Moon and Mars |
| **Register** | 617 rockets, craft, pads, companies and programmes, each figure marked as published, measured, estimated or not published |
| **Flights** | From lift-off to landing as one calculation: wind, staging, returning boosters, docking, landings on the Moon and Mars, entry |
| **Consequences** | Boosters with serial numbers and a history, satellites that need ground stations and a licence, debris, closed airspace, grounded types |
| **Faults** | Hidden causes, instrument readings, and an investigation that has to find the cause before the type flies again |
| **Proving ground** | Your own suit, rover, habitat, power station, oxygen plant or relay, tested step by step like NASA's readiness levels |
| **Operations** | A base or machine through up to 1,500 days of weather, dust, wear and deliveries; expeditions to Mars with people |
| **Laboratory** | Machines from basic blocks with closed books of energy and matter, and a "second mind" that searches for designs from a goal |

<table>
<tr>
<td width="50%"><img src="docs/pictures/booster-landed.jpg" alt="A Falcon 9 first stage standing on Landing Zone 2 in its dust"><br>A first stage after its calculated return to Landing Zone 2</td>
<td width="50%"><img src="docs/pictures/moon-landing.jpg" alt="The Blue Ghost lander standing on the Moon"><br>A Blue Ghost lander after four and a half calculated days</td>
</tr>
<tr>
<td><img src="docs/pictures/evidence.jpg" alt="The list of comparisons with published values"><br>Every comparison with reality, inside the program</td>
<td><img src="docs/pictures/second-mind.jpg" alt="Designs proposed for power through the lunar night"><br>The second mind, asked to keep electronics warm through a lunar night</td>
</tr>
</table>

## How well it agrees with reality

Cortexa compares itself with 342 published values. **336 lie within the allowed difference; six do not.** The allowed differences were set by the project, and nobody outside it has examined them.

| Real event | What | Published | Calculated |
|---|---|---|---|
| Artemis II | Closest height over the Moon | 6,545 km | 6,544 km |
| Apollo 11 | Speed change of the landing | 2,065 m/s | 2,067 m/s |
| Falcon 9, CRS-30 | First stage on the ground | T+470 s | T+465 s |
| Artemis I | Rise between the two dives of the entry | 87.6 km | 90.7 km |
| Perseverance | Height at which the parachute opened | 10.0 km | 8.9 km |
| Saturn V, Apollo 8 | Greatest angle of attack in the measured wind | 2.5° | 2.4° |

The six that fail: the loudness of SLS at two distances, the loudness and pitch of Antares, the pitch of a Saturn V, and the weight of one small apparatus. They are listed with the rest in [`docs/PROJECT_STATE.md`](docs/PROJECT_STATE.md), together with everything known to be missing or wrong.

**Do not use Cortexa to decide anything about real hardware or real people.** It is not certified, not reviewed from outside, and not connected with any company or agency it names.

## Running it

You need Linux on an Intel or AMD processor (a Chromebook's Linux works), `gcc`, `curl`, Node.js 22 with `pnpm`, [pixi](https://pixi.sh), and about 4 GB of free disk space. The first start downloads maps and positions.

```bash
git clone https://github.com/velvex-admin/Cortexa.git && cd Cortexa
```

```bash
pixi install -e dev && pnpm install && tools/build_swift.sh && pnpm build
```

```bash
CORTEXA_DATA=~/CortexaData pixi run -e dev python -m cortexa.api.app
```

Open the address that it writes to `~/CortexaData/launch.url`.

To make the single file that installs Cortexa with an icon, run `scripts/release.sh`; it writes `dist/cortexa-<version>.tar.gz`. Installing, updating and moving to another computer are described in the [user guide](docs/USER_GUIDE.md).

## How it is made

```
browser   apps/web (React)  ->  packages/engine (Three.js, no React)     draws and interpolates only
             |
server    backend/cortexa (FastAPI, SQLite)                              all physics
             |
workers   one process per long calculation, without access to the database
```

- **Calculations:** NumPy, SciPy and SPICE; the longest sums of a flight also in C, with the same results as the Python; CalculiX for stress.
- **Data:** `register/` holds the industry as JSON with about 1,000 source addresses; `catalogue/` names every map and data source with its terms.
- **Layers** between the parts of the server are checked by machine, as are the rules for dependencies and data.
- **Tests:** 58 groups of checks run side by side, and a browser test plays through the real interface part by part.

```bash
CORTEXA_TEST_DATA=<folder that holds datasets/> tools/check.sh
```

```bash
node tests/e2e/play.cjs <address with key>
```

The folder `datasets/` is made by Cortexa itself at its first start, inside its data folder. Without it the checks that need real maps are reported as skipped.

## How it was built

The owner is not a programmer. The owner decides what Cortexa is for, what is built and what is good enough, and tries each version on a Chromebook. **Claude Code wrote the code, did the research and ran the tests**, as the commit history shows.

What kept that honest is written down in the repository:

- [`CLAUDE.md`](CLAUDE.md): the rules Claude works under
- [`docs/DECISIONS.md`](docs/DECISIONS.md): 133 decisions with reasons, alternatives and what would reopen them
- [`docs/research/`](docs/research): what was read before building, with sources
- [`docs/PLAN_FUTURE.md`](docs/PLAN_FUTURE.md): stages that end only when a comparison with outside data is met
- [`docs/research/errors-1.2.0.md`](docs/research/errors-1.2.0.md): the 106 errors that an examination found in version 1, before most of it was rebuilt

## State

Version 3.5.1. All planned stages are built. The program is in use by its owner; further building waits for a stronger computer. Corrections with a source are welcome as [issues](https://github.com/velvex-admin/Cortexa/issues), above all wrong figures in the register and comparisons that Cortexa ought to pass.

## Licence

Copyright 2026 Adam Mustafa. [Apache License 2.0](LICENSE). Some data keep their own terms, and one map source may not be used commercially: see [`NOTICE.md`](NOTICE.md).
