# Cortexa: state of the project

Updated 24 December 2026. Version 2.0.0, ready for release. The last released version is 1.2.0 (commit `acc8c41`).

## In one paragraph

Version 1 drifted into a game. An examination found 106 errors in it (`docs/research/errors-1.2.0.md`). On 24 December 2026 the owner restated the purpose (D-77) and approved a new plan, `docs/PLAN_CORTEXA_2.md`: a private, faithful copy of the space industry of 31 December 2026 on Earth, the Moon and Mars, and a proving ground for the owner's inventions. The date never changes; the planets are held where Mars is reachable (D-79).

## Stages

| Stage | State |
|---|---|
| 0 Reset | Done. Other worlds, chance, feats and the calendar of 1.2.0 are removed. A world made with version 1 is put away whole, not deleted |
| 1 Three true worlds | Done, except that the speed on the Chromebook has not been measured by the owner. What was corrected and what is open stands at the end of `docs/research/errors-1.2.0.md` |
| 2 Register | 616 entries with sources in `register/`, visible under Industry: search, filters, figures with their mark and source, comparison side by side, marks on the three worlds. Open: nine entries without an owner; events of 24 to 31 December 2026 |
| 3 Rules of proving, suit | Built, under Proving: a suit is entered, calculated at once, saved as a version, tested step by step to readiness 8, reviewed, and compared with the Apollo suit, the station suit and the xEMU. The owner's own suit research has not been entered. Level 9 needs a mission (Stage 5) |
| 4 to 9 | Not started |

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

## Known limits, stated plainly

- **Flights still use the simplified method of version 1** and 26 known errors remain in them until Stage 4. Do not trust their results.
- **Dark lunar craters** are calculated with scattered light and heat from their walls. The result is plausible (39 to 85 K) but has not been compared with a measured map.
- **Winds on Mars** are averages over about 300 km. Hills and craters make their own.
- **Soil** figures are typical values from a few landing places, not of the place itself.
- **Radiation** figures are measured at one place on each world. Solar storms come on top.
- **The free height maps of Earth are 11 to 139 m too low at sharp summits.** At 31 known summits the surveyed height is shown instead.
- **Close ground, stones, plants, small craters, cloud shapes, fire and smoke are drawn,** not surveyed.
- **Speed on the Chromebook is not known.** All measurements here are without a graphics chip.

## Next

1. The flight core (Stage 4).
2. The programmes (Stage 5), then the second proving ground (Stage 6).
