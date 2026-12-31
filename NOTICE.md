# Notice

Cortexa
Copyright 2026 the author of Cortexa (https://github.com/velvex-admin)

The source code, the documents and the register of this repository are licensed under the Apache License, Version 2.0 (see `LICENSE`). The following parts come from others and keep their own terms.

## Data inside this repository

| File | Origin | Terms |
|---|---|---|
| `backend/cortexa/environment/tables/mars-climate.xz` | Derived from OpenMARS, The Open University | CC BY 4.0 |
| `backend/cortexa/safety/people.npz` | Derived from WorldPop, global mosaic of 2020 at 1 km | CC BY 4.0 |
| `backend/cortexa/environment/tables/mars-ground.npz` | Derived from the Thermal Emission Spectrometer data of Putzig and Mellon (2007), NASA Planetary Data System | Public NASA planetary data |
| `backend/cortexa/environment/tables/moon-shadow.npz` | Derived from product 69 of NASA's Planetary Geodesy Data Archive (Mazarico and others) | Public NASA planetary data |
| `backend/cortexa/flight/winds.json` | Derived from the Integrated Global Radiosonde Archive 2.2, NOAA National Centers for Environmental Information | Public |
| `backend/cortexa/data/tones.json` | Derived from pictures and surveys of the Lunar Reconnaissance Orbiter Camera (NASA, Goddard Space Flight Center, Arizona State University) and HiRISE (NASA, JPL, University of Arizona, USGS) | Public |
| `apps/web/public/sky/stars.bin` | Derived from the Bright Star Catalogue, 5th edition | Public; cite the catalogue |
| `apps/web/public/sky/milkyway.jpg` | Derived from Deep Star Maps 2020, NASA's Scientific Visualization Studio | NASA media guidelines |

How each was derived is in `tools/derive/` and `tools/build_sky.py`.

## Data that is fetched while Cortexa runs

Maps, heights, pictures and positions are not part of this repository. Cortexa fetches them from their publishers. `catalogue/` names each source with its terms and attribution. **One of them, "Sentinel-2 cloudless 2024" by EOX IT Services, is licensed CC BY-NC-SA 4.0: it may not be used commercially.** Whoever uses Cortexa commercially must remove it from `catalogue/imagery.json` or obtain a licence.

## Pictures in the documents

The pictures in `docs/pictures/` show Cortexa itself. The ground in them comes from:

- The National Map, U.S. Geological Survey (public domain)
- Sentinel-2 cloudless 2024 by EOX IT Services GmbH, https://s2maps.eu (contains modified Copernicus Sentinel data 2024), CC BY-NC-SA 4.0. The pictures that show the Earth are therefore licensed CC BY-NC-SA 4.0 as well.
- Lunar Reconnaissance Orbiter Camera and LOLA, NASA

## Software

`docs/LICENCES.md` lists every package that is installed with Cortexa, with its licence. CalculiX (GPL-2.0-or-later) is run as a separate program and is not part of this repository.

## Names

Names of companies, agencies, rockets and spacecraft belong to their owners and are used only to identify the real things. Cortexa is not connected with, endorsed by or approved by any of them.
