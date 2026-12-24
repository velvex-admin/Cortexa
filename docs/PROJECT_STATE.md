# Cortexa: state of the project

Updated 24 December 2026. Version 2.1.0. Version 2.0.0 (Stages 0, 1, 2 in part, 3) was built the same day; the last version the owner has installed is 1.2.0 (commit `acc8c41`).

## In one paragraph

Version 1 drifted into a game. An examination found 106 errors in it (`docs/research/errors-1.2.0.md`). On 24 December 2026 the owner restated the purpose (D-77) and approved a new plan, `docs/PLAN_CORTEXA_2.md`: a private, faithful copy of the space industry of 31 December 2026 on Earth, the Moon and Mars, and a proving ground for the owner's inventions. The date never changes; the planets are held where Mars is reachable (D-79).

## Stages

| Stage | State |
|---|---|
| 0 Reset | Done. Other worlds, chance, feats and the calendar of 1.2.0 are removed. A world made with version 1 is put away whole, not deleted |
| 1 Three true worlds | Done, except that the speed on the Chromebook has not been measured by the owner. What was corrected and what is open stands at the end of `docs/research/errors-1.2.0.md` |
| 2 Register | 616 entries with sources in `register/`, visible under Industry: search, filters, figures with their mark and source, comparison side by side, marks on the three worlds. Open: nine entries without an owner; events of 24 to 31 December 2026 |
| 3 Rules of proving, suit | Built, under Proving: a suit is entered, calculated at once, saved as a version, tested step by step to readiness 8, reviewed, and compared with the Apollo suit, the station suit and the xEMU. The owner's own suit research has not been entered. Level 9 needs a mission (Stage 5) |
| 4 Flights | Built. One vehicle from lift-off to the end (D-83): 25 of 70 real rockets and 45 real craft can fly, together with the owner's own, from real pads to orbit, stations, the Moon and Mars and back. The 26 errors of version 1 are corrected or gone, except winds during the climb and launch corridors |
| 5 to 9 | Not started |

## What was compared with outside data

`tests/backend/test_environment_truth.py`, data in `tests/fixtures/places.json`.

| What | Compared with | Remaining difference |
|---|---|---|
| Sunlight near the lunar south pole | NASA's 18.6-year average, 53 places | 0.014 on average (of 1) |
| Earth in view there | NASA's map, 24 places | under 0.05 |
| Permanent shadow | NASA's map | the map itself is used |
| Lunar ground temperature | Diviner: 385 K noon, 101 K midnight, 95 K before sunrise | under 8 K |
| Mars pressure through the year | Curiosity, sols 10 to 2000 | under 7 % |
| Mars ground temperature | Curiosity | 2 °C at night, 7 °C by day |
| Mars air temperature | Curiosity, Viking 1 | 5 to 13 °C |
| Sunlight through dust | Appelbaum and Flood, NASA TM-102299 | 3 % in clear air, 8 % in a storm |

`backend/cortexa/proving/reference.py`, shown under Proving, "How far to trust it": ten published cases of real suits. Largest differences: oxygen 11 % too low, water 9 % too low, heat entering on the Moon about 50 W too low.

`backend/cortexa/flight/reference.py`, shown under Settings, Checks:

| Flight | What | Real | Calculated |
|---|---|---|---|
| Artemis II | Height over the Moon at the closest point | 6,545.0 km | 6,543.5 km |
| Artemis II | Distance from the measured place after 40 hours and 1.1 million km | 0 | 18 km |
| Apollo 11 | Mass in orbit after the climb from the Moon | 2,689 kg | 2,663 kg |
| Apollo 11 | Speed change of the landing | 2,065 m/s | 2,067 m/s |
| Apollo 11 | Greatest load on the return | 6.5 g | 6.3 g |
| Saturn V AS-510 | Mass in the parking orbit | 140,976 kg | 140,073 kg |
| Perseverance | Greatest load; height of the parachute; fuel | 10.7 g; 10.0 km; 298 kg | 10.7 g; 8.9 km; 283 kg |
| Starshine 1, 2, 3 | Days until the air brought them down | 258; 131; 478 | 173; 107; 454 |
| Apollo 11; Mars 2028 | Speed to leave the Earth for the Moon; energy to leave for Mars | 3,159 m/s; 9.3 km²/s² | 3,167 m/s; 9.1 km²/s² |

## Known limits, stated plainly

- **Payloads of rockets with few published figures come out too high.** Compared with the makers' own figures for low orbit: Saturn V 9 % too low; Falcon Heavy 5 %, Vulcan 8 %, Falcon 9 14 % too high; Long March 5B, 10A and 2F, Electron, Atlas V and Zhuque-3 27 to 57 % too high; H3-24L twice the published figure. Starship's published figure includes the fuel for coming back, the calculated one does not. The empty masses of many stages are estimates. Do not plan close to the limit of such a rocket.
- **45 of the 70 rockets cannot fly,** because their stages are not published. Cortexa says so and does not invent them.
- **No wind during the climb, no launch corridors, no turns.** The launch weather rules belong to Stage 5.
- **Boosters that come back** are not calculated: a rocket is flown to its end without recovery.
- **The last metres of a docking** are not calculated; the way ends about one metre beside the port.
- **Lifetimes of low orbits** are right to about a third, and only for the activity of the Sun of autumn 2026.
- **Dark lunar craters** are calculated with scattered light and heat from their walls. The result is plausible (39 to 85 K) but has not been compared with a measured map.
- **Winds on Mars** are averages over about 300 km. Hills and craters make their own.
- **Soil** figures are typical values from a few landing places, not of the place itself.
- **Radiation** figures are measured at one place on each world. Solar storms come on top.
- **The free height maps of Earth are 11 to 139 m too low at sharp summits.** At 31 known summits the surveyed height is shown instead.
- **Close ground, stones, plants, small craters, cloud shapes, fire and smoke are drawn,** not surveyed.
- **Speed on the Chromebook is not known.** All measurements here are without a graphics chip.

## Next

1. The programmes (Stage 5), with the weather and the corridors at the pad.
2. The second proving ground (Stage 6): rover, habitat, power, local resources, radio.
3. What is open in the register (Stage 2).
