# The register: the space industry on 31 December 2026

One JSON file per group, all in this folder. Each file is `{"sources": {...}, "entries": [...]}`. `tools/check_register.py` reads every file and lists what is wrong. Nothing enters without a source.

## A source

```json
"nasa-sls-facts": {"title": "SLS Block 1 reference guide", "publisher": "NASA", "url": "https://…", "read": "2026-12-24"}
```

Source ids are lower-case words joined by hyphens. The same page keeps one id. A source is listed only if somebody opened the page and found the figure on it. Prefer the maker or the agency, then a peer-reviewed paper, then the trade press, then an encyclopedia.

## An entry

```json
{
  "id": "falcon-9", "kind": "rocket", "tier": "A", "name": "Falcon 9 Block 5",
  "owner": "spacex", "country": "US", "status": "operating",
  "trl": 9, "trl_note": "Flies every week",
  "summary": "One or two plain sentences: what it is and what it is for.",
  "now": "What is true of it on 31 December 2026, with dates.",
  "confirmed": "2026-12",
  "sources": ["…ids of pages the text rests on"],
  "figures": { "height_m": {"value": 70, "basis": "published", "source": "spacex-users-guide"},
               "dry_mass_kg": {"value": null, "basis": "not_published"} },
  "facts": { "propellants": "liquid oxygen and kerosene" },
  "links": ["merlin-1d", "ccafs-slc-40"]
}
```

- `tier`: **A** can be operated or tested in Cortexa; its figures must be complete, as far as they are published. **B** is listed only.
- `status`: `operating` (in regular use), `flown` (has flown, not in regular use), `tested` (tested on Earth or in part), `development`, `planned`, `paused`, `cancelled`, `ended`.
- `basis` of a figure: `published` (stated by its maker or an agency), `measured` (measured in use), `estimate` (an outside estimate or a figure worked out from others; say how in `note`), `not_published` (value `null`, no source).
- Optional in a figure: `note`, `as_of`, `low` and `high` when sources differ.
- `trl`: 1 to 9 on NASA's scale. `trl_note` says what earned it. Write "estimate" in it when no source states the level.
- Figures use the names in `VOCABULARY` of `tools/check_register.py`; the unit is part of the name (SI, except where the name says otherwise). Anything else worth keeping goes into `more`: `[{"label": "…", "value": …, "unit": "…", "basis": "…", "source": "…"}]`.
- Text is plain, short and exact. No advertising, no guesses, no logos.

## Kinds with a structure of their own

- **rocket**: `stages`, from the ground up. Each: `{"name", "role": "booster"|"core"|"stage"|"kick", "count": 2, "engine": "engine id", "engines": 9, "propellants": "lox/rp1"|"lox/lh2"|"lox/ch4"|"nto/udmh"|"nto/mmh"|"solid", "figures": {propellant_kg, dry_mass_kg, thrust_sl_n, thrust_vac_n, isp_sl_s, isp_vac_s, burn_s, diameter_m, length_m}}`. Thrusts are for the whole stage (one booster), not for one engine. Boosters burn together with the core.
- **ship** and **lander**: `parts`, from the lowest to the highest as they stand on the rocket: `{"name", "look": "service"|"trunk"|"capsule"|"cone"|"lander"|"ascent"|"sail", "shell": "capsule"|"cone" (what meets the air), "stays": true if it cannot be let go before the next burn, "passive": true if it has no engine that is calculated, "figures": {dry_mass_kg, propellant_kg, thrust_n, isp_s, diameter_m, throttle_min_pct, tower_kg}}`. A flight uses them. `tower_kg` is what is let go during the climb (escape tower, covers).
- **spacecraft** and **station**: `orbit`: `{"body", "periapsis_km", "apoapsis_km", "inclination_deg", "period_h", "basis", "source", "note"}` (heights above the surface), or `{"text": "…"}` for halo orbits and craft under way. Add `horizons` if JPL Horizons knows it.
- **place**: `body`, `lat`, `lon` (east positive, −180 to 180), `type`: `launch_site`, `ground_station`, `test_facility`, `field_site`, `works`, `control`, `landing`, `impact`, `candidate`. Launch sites have `pads`: `[{"id", "name", "lat", "lon", "rockets": [ids], "status", "note"}]` and `azimuth_deg`: `[min, max]` where known. Ground stations have `antennas`: `[{"name", "diameter_m", "bands": ["S","X"], "status"}]`. Test facilities have `limits` (see the vocabulary) and `tests`, a list of words from: `vacuum`, `thermal`, `solar`, `vibration`, `acoustic`, `shock`, `gravity`, `pool`, `mars_air`, `dust`, `radiation`, `arcjet`, `drop`, `field`. Landings and impacts have `date`, `mission`, `outcome`.
- **technology**: `field` (for example `life support`), `evidence`: `[{"date", "what", "where": "laboratory"|"chamber"|"earth_field"|"orbit"|"moon"|"mars"|"deep_space", "result", "source"}]`, `unproven`: what nobody has shown yet, `next`: the next real step.
- **programme**: `steps`: `[{"id", "name", "state": "done"|"next"|"planned", "date": "2026-04-11" or "2027 (planned)", "needs": [step ids], "proves": "what it shows", "uses": [entry ids], "source"}]`. `needs` holds only what really must come first.
- **organisation**: `type`: `agency`, `company`, `institute`; `role` in one line.
