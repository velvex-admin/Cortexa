# Cortexa: state of the project

Updated 24 December 2026. Version 1.2.0.

## In one paragraph

Version 1.1.0 runs on the owner's Chromebook. The owner called it a great upgrade, reported lag while looking around at Pad 39A, found Europa unrealistic, and asked for more realism and more features. **Version 1.2.0 answers that:** movement is drawn far more lightly, close pictures of Earth and the moons are sharper, icy worlds have relief and colour, and there is a rocket works with trials, failures and a fleet in orbit. **It has not yet run on the Chromebook,** so the cure for the lag is measured only in software drawing.

## What is in it

| Stage | State |
|---|---|
| 0 Foundations | Done. Installer, launcher, update with rollback, self-test, safety copies with a proof, portable drive |
| A The solar system | Done. Sun, 8 planets, Pluto and 21 moons at their real positions from 2000 to 2050; real star map; eclipses, ring shadows; time control; photo mode |
| B Real places | Done. pictures of Earth and the Moon to about 10 m per pixel, Mars to about 5 m, Venus by radar to 75 m; real heights for Earth and the Moon to about 30 m and for Mars to about 460 m; daily clouds; city lights; 25,376 official names; conditions at any spot. Air is drawn on Earth, Mars, Venus, Titan and Pluto, which is more than planned |
| C Build | Done. Claiming, site reports, comparison; 18 ready-made structures; workshop with exact sizes, join and cut, repeats; versions, labels, branching, comparison; import of STEP, GLB, STL; export |
| D Fly | Done. Launch from any site; journeys between worlds; missions as a board of linked cards; every attempt recorded and comparable |
| E Push it | Done. Pressure-tank stress test (CalculiX); quality adapts itself to the machine; Chronicle with firsts |

| R Realism (1.1.0) | Done. Scanned materials; all 15 structures rebuilt in detail, with an offer to renew standing ones; near ground with stones, plants, roads and craters; pictures that refine themselves when still; clouds with depth; fire and smoke; cinematic camera (D-67 to D-69) |
| W Works (1.2.0) | Done. Smooth movement; aerial photographs of six countries; full maps of the moons and Galileo's close-ups of Europa; drawn relief and colour for sixteen worlds; rocket works with own engines, stages and boosters; trials and failures; reach; falling stages; own things in orbit; feats not done yet (D-70 to D-76) |

## Gates

| Gate | State | Evidence |
|---|---|---|
| G0 Disk | Accepted by the owner with 11.3 GB free | Installed size measured: program 982 MB, data 474 MB, and since 1.1.0 materials of about 200 MB more, map store up to 2 GB |
| G1 Device | **Open** | Needs the Chromebook |
| G2 Rendering | Passed with the fallbacks D-53, D-54, D-60, in software rendering only | On the device: open |
| G3 Environment | Passed in the container | Clean installation, self-test 7 of 7, and the whole play test on the installed copy |
| G4 Persistence | Passed | `test_registry`, `test_storage`, `test_drive`; the machine was once cut off while the game ran, and the world opened undamaged |
| G5 Operation | **Open** | Needs the owner |
| G6 Portable drive | Passed between two simulated computers | A real drive on ChromeOS: open |

## Verification

- `tools/check.sh`: rules, layers, types, engine tests and all server tests.
- `tests/e2e/play.cjs`: plays the real interface: travel, claim, walk, place, remove and undo, launch, compare, tank test, mission board, chronicle, workshop, branching, export, safety copy, photograph; and what happens with haste, interruptions, the last known day and a server that goes away.
- Positions against JPL Horizons on ten dates: Earth and Mars within 1 m, the Moon within 4 m, most others within 6 km, Jupiter within 15 km, Triton within 341 km. The remainders are differences between editions of NASA's own files.
- Eclipses of 2024 and 2027 match published times and places.
- Two independent reviews of the code: one of the server and installer, one of the 3D engine and interface. Each found fifteen real faults. All thirty were corrected and, where a test could be written, tested.
- Looking closely at pictures afterwards found three more, also corrected: the sea lay on the sea bed, the ground west of the middle of the Moon was smeared, and hard shadows were stamped on the lunar poles.
- Flight and journey formulas reproduce 7 textbook examples. Stress: Lamé's cylinder within 0.6 %.
- Acceptance list (blueprint 21.3): A6 was judged by eye on screenshots, not by automatic comparison. A20 needs the owner. The rest have automated tests.

- Version 1.2.0, on an installed copy: the update from 1.1.0 took 11 seconds here with the building blocks already fetched, self-test 7 of 7, all eight parts of the play test passed, 21 standing structures were renewed in about 40 seconds. A fresh installation into an empty home folder took 3.5 minutes, self-test 7 of 7.
- Update from 1.0.0 to 1.1.0 on an installed copy: 55 seconds here, self-test 7 of 7, all 20 standing structures renewed in place in about two minutes.
- Version 1.1.0 found one more old fault while testing: after a direct jump to a very high place, such as the summit of Olympus Mons, the ground was not drawn. Corrected and tested.

## Known limits, stated plainly

- **Close ground, stones, plants, roads, small craters, cloud shapes, fire and smoke are drawn,** not surveyed. The satellite picture, the heights and where the clouds are remain real.
- **Earth from a few hundred metres up** is sharp (0.6 to 2.4 m per pixel) in Switzerland, the Netherlands, Spain, France, Japan and the United States. Elsewhere the picture is still 10 m per pixel and looks soft; Vandenberg is one such gap.
- **Speed on the Chromebook is not known.** Drawn without a graphics chip, a moving picture at Pad 39A takes a little over half the time of 1.1.0 at the first light level and a sixth at the lowest. A resting picture is as expensive as before.

- **Rockets and structures are generic.** Their figures are realistic, but they are nobody's real product.
- **Launch calculation is simplified:** one point flying a gravity turn through standard air, no wind, no structural loads in flight. How often engines and tanks fail is a rule of the game.
- **The rocket works estimate masses within about a quarter** and know nothing of bending, heating or landing. "Out of reach" means in one launch without refuelling and without help from other planets.
- **Things in orbit repeat one orbit for ever.** Their orbits do not turn or sink, and they cannot dock, move or fall.
- **The edges of Galileo's strips on Europa are visible.** Between them only the 500 m map exists; what is finer there is drawn.
- **Titan:** no path to orbit is found from its surface, because its thick air needs a longer powered climb than Cortexa can plan. It answers "no path was found" and does not blame the rocket.
- **Journeys** use the two-body method with real planet positions. Arrival is a burn into orbit; landing is not simulated.
- **The stress test covers one shape only:** a cylinder with round ends under pressure.
- **Weather is a long-term average,** not today's. Clouds are real pictures, one to three days old.
- **Fine ground at walking height is drawn,** and labelled so. Settings can switch it off.
- **Worlds with maps but no height data** (most moons, Mercury, Venus, Pluto) have flat ground. Their ridges and craters are light and shade, not hills to climb.
- **Detail needs the internet** the first time a place is visited; afterwards it is kept. NASA's server for lunar and Martian heights is slow: the finest ground there can take a minute to arrive.
- **The edge of the sea** follows survey data. Off some coasts small patches of water look dull instead of shining.
- **Time runs from 2000 to 2050.** It stops there and says so.
- **Earth's finest pictures** (EOX, Sentinel-2) are licensed for non-commercial use only. That is fine for a private game; it would not be for a product.

## For the owner to decide

These decisions were taken while the owner was away and are marked "pending" in `docs/DECISIONS.md`: D-53, D-54, D-55, D-57, D-58, D-59 to D-66 (D-67 to D-76 follow from the owner's requests). All are reversible.

## Next

1. The owner installs 1.2.0, looks around at Pad 39A, and sends the report from Settings, Checks. It names the place, the light level and the sharpness reached.
2. Adjust the light levels to the measured speed.
3. Whatever the owner finds dull, confusing or missing.
4. The large drive is not needed for any of this. When it comes: finer heights and pictures kept locally.
