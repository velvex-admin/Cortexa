# Surface imagery, topography, tile services and data-preparation pipeline for Cortexa (state on 22 December 2026)

Reading guide. "Verified" means I fetched the cited URL on 22 Dec 2026. Sizes marked ‡ are byte counts read from the file's own HTTP `Content-Range` header; "(page)" sizes are as printed on the product page; "est." is my arithmetic from pixel dimensions (rows × columns × bands × bytes), never a published figure. Unless a row says otherwise, USGS Astropedia products are single GeoTIFFs in simple-cylindrical/equirectangular projection, planetocentric latitude, free of login; longitude direction and range vary by product (section 8).

## 1. Earth, Moon and Mars: best global imagery and elevation, plus regional products

### Takeaway
For all three bodies a complete, free, login-free stack exists today: NASA GIBS + EOX + Copernicus/GEBCO/ETOPO for Earth, and USGS-hosted LRO/Kaguya and MGS/MEX/Viking/Odyssey GeoTIFFs for the Moon and Mars. The practical limits are size (2–23 GB per global file; 5.6 TB for the CTX mosaic) and licence detail (EOX Sentinel-2 cloudless from 2018 onward is non-commercial; the Mars HRSC–MOLA blend is CC BY-SA).

### Cited Findings

**Earth**

| Dataset | Instrument / content | Grid, format | Coverage, limits | Licence, login | Size | Difficulty |
|---|---|---|---|---|---|---|
| Blue Marble Next Generation (NASA Earth Observatory; Stöckli and Simmon), also served by GIBS as `BlueMarble_NextGeneration` (plus `_ShadedRelief`, `_ShadedRelief_Bathymetry`) | MODIS; twelve cloud-free monthly composites of 2004 | Per month: 5,400 × 2,700 (8 km/px), 21,600 × 10,800 (2 km/px) and full 500 m/px in eight tiles, each as JPEG or GeoTIFF. GIBS: JPEG tiles, EPSG:4326, "500m" set (8 levels) | Composite of one year, not a dated observation | NASA media rules, credit NASA; no key | file sizes not captured | Low — [NASA base-map page](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/), [overview](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/), [GIBS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml) |
| GIBS daily true colour: `MODIS_Terra/Aqua_CorrectedReflectance_TrueColor`, `VIIRS_SNPP/NOAA20/NOAA21_CorrectedReflectance_TrueColor` | MODIS, VIIRS | JPEG, "250m" set (9 levels), daily; defaults dated 2026-12-22/23 | Real clouds, swath gaps, sun-glint; this *is* the measured cloud layer. Terra layers stop at 2026-12-02 and Suomi-NPP layers at 2026-11-02; Aqua, NOAA-20 and NOAA-21 are current | as above | streamed | Low — [GIBS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml) |
| GIBS `GOES-East_ABI_GeoColor`, `GOES-West_ABI_GeoColor` | GOES ABI | PNG, "1km" set, 10-minute steps (default 2026-12-22T20:10Z) | Near-real-time clouds, each satellite's disc only | as above | streamed | Low — [GIBS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml) |
| Night lights: `VIIRS_Black_Marble` (yearly, 2012 and 2016), `VIIRS_CityLights_2012`, daily `VIIRS_NOAA20/NOAA21_DayNightBand_At_Sensor_Radiance` | VIIRS Day/Night Band | PNG/JPEG, "500m" set | Annual composites are processed products; daily DNB includes moonlight and clouds. The science-grade Black Marble suite (VNP46, VJ146, VJ246) has daily, monthly and yearly composites | as above | streamed | Low — [GIBS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml); project page moved to [Earthdata](https://www.earthdata.nasa.gov/data/projects/black-marble) |
| Sentinel-2 cloudless (EOX), layers `s2cloudless` (2016), `-2017` … `-2025` | Sentinel-2 MSI annual cloud-free composites | JPEG WMTS at `tiles.maps.eox.at`, EPSG:4326 ("WGS84") and 3857 | Composite, not dated; each year is a separate layer | 2016 and 2017: CC BY 4.0. 2018–2025: CC BY-NC-SA 4.0 (commercial use needs an EOX licence). Attribution mandatory for all. No key | streamed | Low — [EOX capabilities](https://tiles.maps.eox.at/wmts/1.0.0/WMTSCapabilities.xml) |
| Copernicus DEM GLO-30 / GLO-90 | TanDEM-X radar, acquired 2011–2015; surface model (includes buildings, vegetation) | 1°×1° cloud-optimized GeoTIFFs, 1″ / 3″ | Absolute vertical accuracy < 4 m (90 % linear error); no ocean tiles (assume 0 m) | Free under the Copernicus DEM licence; AWS bucket needs no account; Copernicus Data Space needs registration | not published; see Gaps | Medium — [CDSE](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), [AWS registry](https://registry.opendata.aws/copernicus-dem/), [bucket readme](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) |
| GEBCO_2026 Grid | Bathymetry + land compilation | 15″ global, netCDF / GeoTIFF; ice-surface and sub-ice versions; companion Type-Identifier grid says which cells are measured | The TID grid tells, cell by cell, whether a depth is measured or derived | Public domain; free; attribution expected | GeoTIFF 4 GB zipped, 7.2 GB unpacked | Low — [GEBCO](https://www.gebco.net/data-products/gridded-bathymetry-data) |
| ETOPO 2022 | NOAA compilation, land + sea | 15″, 30″, 60″; GeoTIFF / netCDF; ice-surface and bedrock versions; source-ID and geoid-height grids | Compilation of many sources | NOAA; cite DOI 10.25921/fd45-gt74 | not captured | Low — [NOAA NCEI](https://www.ncei.noaa.gov/products/etopo-global-relief-model) |

- The AWS GLO-30 public bucket lists 26,450 tiles against 26,475 for GLO-90, and its registry entry says the data "comes from Copernicus DEM 2021 release"; the December 2023 release that opened Armenia, Azerbaijan and Moldova is described on the Copernicus side — [AWS registry](https://registry.opendata.aws/copernicus-dem/), [CDSE](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
- NASA Earthdata carries the banner "Terra satellite observations ceased on December 1, 2026"; in the GIBS capabilities the Terra MODIS layers default to 2026-12-02 and the Suomi-NPP VIIRS layers to 2026-11-02 (reason for Suomi-NPP not established) — [Earthdata](https://www.earthdata.nasa.gov/data/projects/black-marble), [GIBS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml)
- The CDSE page states the Copernicus DEM datasets "were made available for use in 2019 and will be maintained until 2026" — [CDSE](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)

**Moon**

| Dataset | Instrument | Grid | Coverage, accuracy, limits | Licence | Size | Difficulty |
|---|---|---|---|---|---|---|
| LROC WAC Global Morphology Mosaic 100 m | LRO LROC WAC, 643 nm band, > 15,000 images, Nov 2009–Feb 2011 | 109,164 × 54,582, 8-bit grey | Global; images selected to even out sun-angle differences; monochrome | Public domain, cite authors | 5.96 GB‡ | Low — [USGS](https://astrogeology.usgs.gov/search/map/moon_lro_lroc_wac_global_morphology_mosaic_100m), [LROC](https://data.lroc.im-ldi.com/lroc/view_rdr/WAC_GLOBAL) |
| LOLA global DEM 118 m (256 px/deg) | LRO LOLA, > 6.5 billion shots, Jul 2009–Jul 2013 | 92,160 × 46,080, 16-bit; heights relative to 1,737.4 km sphere | Global, including poles and shadowed ground | Public domain, cite | 8.49 GB‡ | Low — [USGS](https://astrogeology.usgs.gov/search/map/moon_lro_lola_dem_118m) |
| SLDEM2015 (LOLA + Kaguya TC merge) 59 m (512 px/deg) | LOLA + SELENE Terrain Camera stereo | 184,320 × 61,440, 16-bit | ±60° latitude only; typical vertical accuracy ~3–4 m | Public domain, cite | 22.65 GB‡; also JPEG 2000 and tiles at PGDA | Medium (size) — [USGS](https://astrogeology.usgs.gov/search/map/moon_lro_lola_selene_kaguya_tc_dem_merge_60n60s_59m), [PGDA](https://pgda.gsfc.nasa.gov/products/54) |
| LROC WAC GLD100 stereo DTM 118 m | LROC WAC stereo | 109,165 × 47,912, 16-bit | 79°S–79°N; 0.04 % interpolated | Public domain, cite | 10 GB (page) | Medium — [USGS](https://astrogeology.usgs.gov/search/map/moon_lroc_wac_dtm_gld100_118m) |
| LOLA south-pole DEMs ("A New View of the Lunar South Pole from LOLA") | LOLA | Polar stereographic; products to 60°S, 75°S, 80°S, 83°S at 10–60 m/px with error, slope, roughness and permanently-shadowed-region (LPSR) layers | Laser altimetry works in permanent shadow, so these are the base for shadowed craters | NASA GSFC PGDA | not captured | Medium — [PGDA 90](https://pgda.gsfc.nasa.gov/products/90) |
| High-resolution LOLA site DEMs, 5 m/px | LOLA | GeoTIFF, south polar stereographic, MOON_ME frame (DE421) | Named Artemis-region sites only; stated uncertainty ~10–20 cm horizontal, ~2–4 cm vertical; some pixels interpolated | NASA GSFC PGDA | not captured | Medium — [PGDA 78](https://pgda.gsfc.nasa.gov/products/78) |
| Kaguya TC global orthomosaic 474 m | SELENE Terrain Camera, Oct 2007–Oct 2008 (source tiles ~10 m/px) | 23,040 × 11,520, 16-bit, 0–360° | Near-global; some gaps filled with other Kaguya data | cite | 506 MB (page) | Low — [USGS](https://astrogeology.usgs.gov/search/map/moon_selene_kaguya_tc_global_orthomosaic_474m) |
| Kaguya TC DTMs and orthoimages v2 (USGS-processed) | SELENE TC stereo | 155,925 catalogue items, cloud-optimized GeoTIFF | Regional scenes | CC0-1.0 | per scene | High — [USGS STAC](https://stac.astrogeology.usgs.gov/api/search?collections=kaguya_terrain_camera_usgs_dtms_v2&limit=1) |
| Clementine UVVIS 750 nm mosaic 118 m; Lunar Orbiter–Clementine hybrid 59 m | Clementine 1994; Lunar Orbiter | 92,160 × 46,080; 184,320 × 92,160 | High-sun albedo view (complements WAC) | Public domain | 4 GB; 17 GB (page) | Low — [USGS](https://astrogeology.usgs.gov/search/map/moon_clementine_uvvis_global_mosaic_118m), [USGS](https://astrogeology.usgs.gov/search/map/moon_lunar_orbiter_clementine_uvvisv2_hybrid_mosaic_59m) |

**Mars**

| Dataset | Instrument | Grid | Coverage, accuracy, limits | Licence | Size | Difficulty |
|---|---|---|---|---|---|---|
| MOLA MEGDR DEM 463 m (128 px/deg) | MGS MOLA, > 600 million shots, 1999–2001 | 46,080 × 23,040, 16-bit; height above the areoid (GMM-2B gravity) | Global; very sparse poleward of ±87° | CC0 | 2.13 GB‡ | Low — [USGS](https://astrogeology.usgs.gov/search/map/mars_mgs_mola_dem_463m); PDS original at 4–128 px/deg, polar to 512 px/deg, final release 7 May 2003 — [PDS Geosciences](https://pds-geosciences.wustl.edu/missions/mgs/megdr.html) |
| HRSC–MOLA blended DEM 200 m v2 | Mars Express HRSC stereo + MOLA | 106,694 × 53,347, 16-bit | Global; HRSC only where DEMs existed through 2017, MOLA elsewhere | MOLA CC0 + HRSC CC BY-SA 3.0 IGO; cite | 11.38 GB‡ | Medium — [USGS](https://astrogeology.usgs.gov/search/map/mars_mgs_mola_mex_hrsc_blended_dem_global_200m) |
| Viking MDIM 2.1 colourised mosaic 232 m | Viking Orbiter (~4,600 images) | 92,160 × 46,080, RGB | Gap-free; positions good to ~1 pixel (200 m); colour is an older Viking colour mosaic warped onto MDIM 2.1 by NASA Ames, i.e. processed colour, 1970s data | Public domain | 12.74 GB‡ (grey version 4 GB) | Low — [USGS](https://astrogeology.usgs.gov/search/map/mars_viking_colorized_global_mosaic_232m) |
| THEMIS daytime IR 100 m v12; night-time IR v14 | Mars Odyssey THEMIS | 213,390 × 106,696, 8-bit | Day: global. Night: 60°N–60°S. Values are stretched for appearance, not temperatures | Public domain, cite | 22.77 GB‡; 15 GB (page) | Medium — [USGS](https://astrogeology.usgs.gov/search/map/mars_odyssey_themis_ir_day_global_mosaic_100m_v12), [USGS](https://astrogeology.usgs.gov/search/map/mars_odyssey_themis_ir_night_60n60s_mosaic_100m_v14) |
| Global CTX Mosaic V01 (Murray Lab, Caltech) | MRO CTX, 86,571 images, 2006–2020 | 5.0 m/px, 5.7 terapixels, 3,960 tiles of 4°×4°, equirectangular on a 3,396.19 km sphere | 99.5 % of Mars between 88°S and 88°N; semi-controlled; seam maps trace every pixel to its orbit | "Free use … for all purposes"; credit NASA/JPL/MSSS/The Murray Lab; cite paper | 5.6 TB zipped; 11.484 TB unpacked | High (size); streamable — [Murray Lab](https://murray-lab.caltech.edu/CTX/), [USGS](https://astrogeology.usgs.gov/search/map/mars-mro-ctx-global-mosaic-murray-lab-v1) |
| CTX DTMs (USGS, Ames Stereo Pipeline) | MRO CTX stereo | 44,628 catalogue items, cloud-optimized GeoTIFF | Regional | CC0-1.0 | per scene | High — [USGS STAC](https://stac.astrogeology.usgs.gov/api/search?collections=mro_ctx_controlled_usgs_dtms&limit=1) |
| HiRISE DTMs (USGS SOCET SET) | MRO HiRISE stereo | 1,262 catalogue items | Tiny footprints (landing sites, science targets) | CC0-1.0 | per scene | High — [USGS STAC](https://stac.astrogeology.usgs.gov/api/search?collections=mro_hirise_socet_dtms&limit=1); team catalogue at [UA HiRISE](https://www.uahirise.org/dtm/) |
| Gale crater merged DEM 1 m; CTX south-polar DTM mosaic 50 m | HiRISE/CTX/HRSC/MOLA | 32,980 × 57,440, 32-bit; 8,000 × 8,000 | Showcase regional terrain; polar mosaic has valid heights in 37.85 % of pixels | credit authors | 3.6 GB; 245 MB (page) | Medium — [USGS](https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_dem_1m), [USGS](https://astrogeology.usgs.gov/search/map/mars_mro_ctx_south_polar_digital_terrain_model_mosaic_50m) |

### Inferences
- The Moon has no measured global true-colour map in this list; a grey WAC base with an honest "monochrome 643 nm" label is the truthful default. Mars "true colour" is Viking-era processed colour.
- For terrain, LOLA 118 m and MOLA 463 m are the safe global defaults; SLDEM2015 and the HRSC blend are upgrades that need care at their coverage edges (±60°, HRSC footprints).
- Earth clouds should be drawn from a dated GIBS layer and labelled with that date, or omitted; a static "cloud texture" would be invented detail.

### Gaps
- Total download size of Copernicus GLO-30/GLO-90 is not stated on the pages read. Upper bounds by arithmetic only: 26,450 × 3,600² × 4 bytes ≈ 1.37 TB and 26,475 × 1,200² × 4 bytes ≈ 0.15 TB uncompressed.
- ETOPO 2022 and Blue Marble file sizes, and the true ground resolution of the EOX Sentinel-2 cloudless tiles, were not verified today (EOX's EPSG:4326 tile grid has 18 levels, which says nothing about the imagery's real resolution).
- I did not find a LROC WAC colour mosaic page, and the ShadowCam site ([live](https://shadowcam.im-ldi.com/)) was not examined for released map products of permanently shadowed regions.

## 2. Operating status and programmatic-access terms of the services

### Takeaway
Every service checked is up on 22 Dec 2026 and none requires a key for the products above; what has changed is hosting. Several NASA and LROC sites have moved to new domains, USGS global files sit on Amazon S3 behind old URLs, and the Copernicus DEM page gives 2026 as the end of its maintenance period. GIBS, Trek, EOX and USGS all expose tile or range-request interfaces intended for client applications.

### Cited Findings

| Service | Verified state today | Interface | Key / login | Terms for an app | Flags |
|---|---|---|---|---|---|
| NASA GIBS | Live: capabilities list 1,337 layers with daily defaults of 2026-12-22; a tile request returned HTTP 200; docs updated 9 Dec 2026 | WMTS (REST/KVP), WMS, TWMS; EPSG:4326 native, Web Mercator reprojected on the fly | None | Asks clients to show: "We acknowledge the use of imagery provided by services from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS)" | Terra and Suomi-NPP layers have stopped updating (section 1); the service itself is healthy — [capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml), [docs](https://nasa-gibs.github.io/gibs-api-docs/), [advanced](https://nasa-gibs.github.io/gibs-api-docs/access-advanced-topics/) |
| NASA Solar System Treks | Live: portal page modified 18 Dec 2026; per-layer WMTS capabilities and a Moon tile returned normally | RESTful WMTS, one capabilities file per layer, JPEG tiles | None | No terms or rate limits stated on the API page | API page last modified Nov 2019 and tiles date from 2018: maintained but static. One of three portal requests today failed to connect; the retry succeeded — [portal](https://trek.nasa.gov/), [API page](https://trek.nasa.gov/tiles/apidoc/trekAPI.html?body=moon), [example layer](https://trek.nasa.gov/tiles/Moon/EQ/LRO_WAC_Mosaic_Global_303ppd_v02/1.0.0/WMTSCapabilities.xml) |
| USGS Astropedia + `planetarymaps.usgs.gov` | Live. Download URLs redirect to the S3 bucket `asc-pds-services` (us-west-2) and honour HTTP range requests; files last modified Nov 2022 | Direct HTTPS; WMS via MapServer also live | None | USGS-authored data are U.S. public domain; individual pages say "cite authors" | The first 2 kB of ten global files carry no GDAL cloud-optimized marker, so treat them as plain (Big)TIFF — [example](https://planetarymaps.usgs.gov/mosaic/Mars_MGS_MOLA_DEM_mosaic_global_463m.tif), [WMS](https://planetarymaps.usgs.gov/cgi-bin/mapserv?map=/maps/mars/mars_simp_cyl.map&service=WMS&request=GetCapabilities), [policy](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits) |
| USGS Astrogeology STAC API (analysis-ready data) | Live, STAC 1.1.0, 18 collections, all CC0-1.0; docs updated 12 Aug 2026 | STAC API + cloud-optimized GeoTIFF / point clouds on S3 | None | CC0 | Covers scenes (HiRISE, CTX, Kaguya, THEMIS, Galileo, Voyager), not the global mosaics — [API](https://stac.astrogeology.usgs.gov/api/), [docs](https://stac.astrogeology.usgs.gov/docs/) |
| PDS (portal, Geosciences, Imaging, Ring-Moon Systems nodes) | Live; portal lists a release dated 15 Dec 2026; node pages modified Sep–Dec 2026 | HTTPS file trees, node tools | None | NASA media rules: free use, credit NASA, no implied endorsement, third-party items excepted | The Imaging Node archive page source still contains a hidden "lapse in federal government funding … not updating this website" banner: U.S. shutdowns freeze updates — [PDS](https://pds.nasa.gov/), [Imaging archive](https://planetarydata.jpl.nasa.gov/img/data/cassini/cassini_orbiter/coiss_3006/), [Geosciences](https://pds-geosciences.wustl.edu/missions/lro/lola.htm), [Imaging](https://pds-imaging.jpl.nasa.gov/), [RMS](https://pds-rings.seti.org/), [NASA guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) |
| ESA Planetary Science Archive | Live (JavaScript application; page modified 10 Sep 2026) | Search interface, FTP browser | Not established | Not established today | — [PSA](https://psa.esa.int/), [introduction](https://www.cosmos.esa.int/web/psa/psa-introduction) |
| LROC | `lroc.sese.asu.edu` and `wms.lroc.asu.edu` now redirect to `lroc.im-ldi.com` / `data.lroc.im-ldi.com` | Product pages, WMS browser | None | Not captured | Domain moved; old ASU URLs in code will only work while redirects last — [LROC](https://lroc.im-ldi.com/) |
| EOX maps | Live; tile returned HTTP 200 | WMTS | None | Attribution text and links mandatory; per-layer licence as in section 1 | — [capabilities](https://tiles.maps.eox.at/wmts/1.0.0/WMTSCapabilities.xml) |
| Copernicus DEM | CDSE page live (modified today); AWS registry entry modified 18 Dec 2026 | CDSE (registered users); anonymous S3 buckets `copernicus-dem-30m`, `-90m` (eu-central-1) | CDSE: yes. AWS: no | Copernicus DEM licence | "maintained until 2026" — [CDSE](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), [AWS](https://registry.opendata.aws/copernicus-dem/) |
| NASA Earth Observatory, Visible Earth, SVS, Photojournal | Old URLs redirect into `science.nasa.gov`; SVS files now come from `assets.science.nasa.gov` | Web pages, direct files | None | NASA media rules | Old image host `eoimages.gsfc.nasa.gov` did not answer from my environment — [Blue Marble](https://science.nasa.gov/earth/earth-observatory/collections/blue-marble/), [SVS example](https://science.nasa.gov/svs/deep-star-maps-2020/) |
| Murray Lab CTX | Live (page modified Sep 2024) | Tile downloads, web streaming | None | Free for all purposes, credit required | Single university host — [Murray Lab](https://murray-lab.caltech.edu/CTX/) |

### Inferences
- Streaming by an application is explicitly anticipated by GIBS (client acknowledgement wording), Trek ("Map layers are available through the OGC RESTful WMTS protocol"), EOX (attribution rules for map use) and the Murray Lab (asks platform developers to get in touch). USGS permits it by licence and by serving range requests, but its global files are not tile services; Cortexa should download or pre-tile them.
- Because hosts keep moving, every dataset record should store the landing-page URL, the resolved file URL, the retrieval date and a checksum, and Cortexa should keep a local low-resolution copy of everything it can also stream.

### Gaps
- I found no published rate limits for GIBS, Trek or EOX; polite caching and a low request concurrency are prudent but the numbers are not documented in what I read.
- A web search for 2026 funding, retirement or transition announcements about Solar System Treks returned nothing relevant; I did not search news for PDS or USGS Astrogeology. The live checks above are the evidence, and they cannot show future funding risk.
- PSA access terms and login rules were not established.

## 3. Mercury, Venus, Ceres, Vesta, Pluto and Charon

### Takeaway
Each has one clearly best global mosaic and one global elevation model on USGS Astropedia, all small enough (under 1 GB, except the 4 GB Mercury 166 m mosaics and the 109 GB Venus full-resolution radar mosaic) to hold locally in the standard tier. Venus has radar and radar-derived topography only; Pluto and Charon are well imaged on one hemisphere only.

### Cited Findings

| Body | Best global imagery | Best elevation | Coverage and limits | Size | Source |
|---|---|---|---|---|---|
| Mercury | MESSENGER MDIS basemaps: BDR 166 m (92,160 × 46,080, grey, "no large data gaps"); enhanced-colour and MD3-colour mosaics 665 m (23,040 × 11,520, RGB) | MESSENGER global DEM 665 m (stereo-photogrammetric, 16-bit, 0–360°) | Global, 2011–2015. The enhanced-colour and MD3 products are colour composites, not natural colour | 4 GB; 0.80 GB‡; 0.76 GB; DEM 506 MB | [BDR](https://astrogeology.usgs.gov/search/map/mercury_messenger_mdis_global_basemap_bdr_166m), [enhanced colour](https://astrogeology.usgs.gov/search/map/mercury_messenger_mdis_basemap_enhanced_color_global_mosaic_665m), [DEM](https://astrogeology.usgs.gov/search/map/mercury_messenger_global_dem_665m) |
| Venus | Magellan radar: C3-MDIR mosaic 2,025 m (18,775 × 9,388); full-resolution left-look mosaic 75 m (506,928 × 230,948; 80°S–84°N; "about 92 % of the planet") | Magellan global topography 4,641 m (8,192 × 4,096, 16-bit) | Radar backscatter, not visible light. The "synthetic colour" and "colourised topography" versions are tinted artwork over radar | 176 MB‡; 109 GB; topography 65 MB | [C3-MDIR](https://astrogeology.usgs.gov/search/map/venus_magellan_global_c3_mdir_mosaic_2025m), [75 m](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m), [topography](https://astrogeology.usgs.gov/search/map/venus_magellan_global_topography_4641m), [synthetic colour](https://astrogeology.usgs.gov/search/map/venus_magellan_global_c3_mdir_synthetic_color_mosaic_4641m) |
| Ceres | Dawn Framing Camera HAMO mosaic 140 m (21,093 × 10,546, grey; DLR) | Dawn HAMO DTM 137 m (21,600 × 10,800, 16-bit, 0–360°) | Global; a few permanently shadowed polar areas interpolated | 214 MB; 446 MB | [mosaic](https://astrogeology.usgs.gov/search/map/ceres_dawn_fc_global_mosaic_140m), [DTM](https://astrogeology.usgs.gov/search/map/ceres_dawn_fc2_hamo_global_dtm_137m) |
| Vesta | Dawn FC HAMO mosaic 60 m (26,704 × 13,352, grey) | Dawn HAMO DTM 93 m (17,280 × 8,640, 32-bit) | DTM covers ~95 % of the surface | 341 MB; 570 MB | [mosaic](https://astrogeology.usgs.gov/search/map/vesta_dawn_fc_hamo_global_mosaic_60m), [DTM](https://astrogeology.usgs.gov/search/map/vesta_dawn_fc_hamo_global_dtm_93m) |
| Pluto | New Horizons LORRI + MVIC mosaic 300 m (24,888 × 12,444, grey) | New Horizons stereo DEM 300 m, 16-bit | Single flyby (14 July 2015): topography exists only for the hemisphere seen at closest approach. Metadata: planetographic latitude, 0–360° east | 310 MB‡; 591 MB | [mosaic](https://astrogeology.usgs.gov/search/map/pluto_new_horizons_lorri_mvic_global_mosaic_300m), [DEM](https://astrogeology.usgs.gov/search/map/pluto_new_horizons_lorri_mvic_global_dem_300m) |
| Charon | New Horizons mosaic 300 m (12,693 × 6,347) | Stereo DEM 300 m | Same single-flyby limits | 77 MB; 154 MB | [mosaic](https://astrogeology.usgs.gov/search/map/charon_new_horizons_lorri_mvic_global_mosaic_300m), [DEM](https://astrogeology.usgs.gov/search/map/charon_new_horizons_lorri_mvic_global_dem_300m) |

### Inferences
- For Venus, Cortexa should show two clearly different things: the opaque cloud deck (appearance from orbit) and the radar surface (labelled "radar brightness, not what an eye would see").
- Unimaged parts of Pluto, Charon and Vesta's north should be rendered with a neutral "no data" treatment, not smoothed fill.

### Gaps
- No verified natural-colour global mosaics for Ceres, Vesta, Pluto or Charon were collected; colour versions exist in mission releases but I did not confirm sources today.

## 4. Gas and ice giants and rings

### Takeaway
There is no "surface" dataset for the giants, only dated snapshots of ever-changing cloud tops. The provenance-clean sources verified today are Cassini's global maps of Jupiter (December 2000 flyby) and Saturn, archived in the PDS, and the Hubble OPAL programme's per-cycle maps of all four giants, last updated in November 2026. Saturn's rings can be built from measured Cassini occultation profiles.

### Cited Findings
- Cassini's cylindrical colour maps of Jupiter were built from 36 narrow-angle images taken on 11–12 Dec 2000 during the flyby; the smallest visible features are about 120 km across; NASA calls them the most detailed global colour maps of Jupiter produced to that date — [NASA Photojournal PIA07782](https://science.nasa.gov/photojournal/cassinis-best-maps-of-jupiter-cylindrical-map/)
- OPAL (Outer Planet Atmospheres Legacy; PI Amy Simon) is a Hubble high-level science product released 2015-10-13 and last updated 2026-11-18, with per-cycle entries for Jupiter (HST Cycles 22–32), Saturn (25–33), Uranus (22–34) and Neptune (22–33); DOI 10.17909/T9G593; references Simon et al. 2015 and Wong et al. 2020 — [MAST OPAL](https://archive.stsci.edu/hlsp/opal)
- JunoCam products are largely processed by members of the public from raw frames, and the mission credits those contributors — [Mission Juno](https://www.missionjuno.swri.edu/junocam/processing)
- The PDS Atmospheres Node hosts a PDS4 bundle of Cassini ISS global maps of Jupiter and Saturn in several filters (for Saturn: BL1, GRN, MT2, RED and two RGB maps); Saturn images were chosen "to maximize the observed sunlight-illuminated area and to minimize the obstruction caused by Saturn's rings" — [PDS Atmospheres](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/Cassini/sat_global_map.html)
- Saturn ring profiles: version 2 (May 2019) of the Cassini UVIS data set gives ring radial profiles at 1 km and 10 km resolution from more than 200 stellar occultations, as one 438 MB archive (COUVIS_8001); a radio-science counterpart (CORSS_8001) is also held, and the node's search tool serves derived UVIS, VIMS and RSS occultation profiles — [RMS UVIS](https://pds-rings.seti.org/cassini/uvis/), [COUVIS_8001](https://pds-rings.seti.org/holdings/volumes/COUVIS_8xxx/COUVIS_8001/), [CORSS_8001](https://pds-rings.seti.org/holdings/volumes/CORSS_8xxx/CORSS_8001/), [Cassini at RMS](https://pds-rings.seti.org/cassini/)

### Inferences
- Each giant's texture must carry its observation date and instrument in the interface ("Jupiter as seen by Hubble, OPAL cycle N, year Y"). OPAL lets Cortexa offer several epochs, which is itself educational.
- Rings are better drawn from a measured radial brightness/opacity profile revolved around the planet than from a picture; the profile then has a clear provenance.

### Gaps
- No Voyager 2 global cloud map of Uranus or Neptune was verified; OPAL is the verified source for both. Resolution, projection and file sizes of the OPAL and Cassini map products were not captured. Occultation profiles give optical depth, not colour; a measured ring colour profile was not identified.
- Widely used Jupiter/Saturn maps by individual image processors exist, but I could not open those sites today and so cannot state their terms.

## 5. Major moons (one line each)

### Takeaway
USGS Astropedia has a controlled global mosaic for every Galilean moon, Titan, Enceladus, Tethys, Dione, Rhea, Iapetus, Triton and Phobos; resolution ranges from 5 m (Phobos) to 4 km (Titan optical) and almost all carry gaps or low-resolution fill. Global DEMs exist only for Enceladus and Phobos, plus partial Titan radar topography and shape models for Deimos, Mimas and Phoebe; the five large Uranian moons have no released USGS mosaic.

### Cited Findings

| Moon | Best mosaic (resolution, size) | Completeness | DEM / shape | Source |
|---|---|---|---|---|
| Io | Galileo SSI + Voyager colour-merged, 1 km, RGB, 189 MB | No colour within ~5° of the poles | none listed | [USGS](https://astrogeology.usgs.gov/search/map/io_galileo_ssi_voyager_color_merged_global_mosaic_1km) |
| Europa | Voyager + Galileo, 500 m, grey, 184 MB | Nothing south of 83°S; some areas only ~20 km/px | Regional Galileo DTMs in USGS STAC (CC0) | [USGS](https://astrogeology.usgs.gov/search/map/europa_voyager_galileo_ssi_global_mosaic_500m), [STAC](https://stac.astrogeology.usgs.gov/api/) |
| Ganymede | Voyager + Galileo, 1 km grey (131 MB) and 1.4 km colour (190 MB) | Input 400 m to 20 km/px | none listed | [USGS](https://astrogeology.usgs.gov/search/map/ganymede_voyager_galileo_ssi_global_mosaic_1km), [colour](https://astrogeology.usgs.gov/search/map/ganymede_voyager_galileo_ssi_color_global_mosaic_1_4km) |
| Callisto | Galileo + Voyager, 1 km, grey, 110 MB | Input 400 m to 60 km/px | none listed | [USGS](https://astrogeology.usgs.gov/search/map/callisto_galileo_voyager_global_mosaic_1km) |
| Titan | Cassini ISS global 4 km (7.8 MB); ISS 450 m for 65°S–45°N (1.5 GB); radar SAR/HiSAR 351 m (1 GB, "preliminary", swaths only) | The 450 m optical map stops at 65°S and 45°N; the radar mosaic is swath coverage, not wall-to-wall | Cassini radar Global Topographic Data Record: interpolated models relative to a 2,575 km sphere | [ISS 4 km](https://astrogeology.usgs.gov/search/map/titan_cassini_iss_global_mosaic_4005m), [SAR](https://astrogeology.usgs.gov/search/map/titan_cassini_sar_hisar_global_mosaic_351m), [GTDR](https://astrogeology.usgs.gov/search/map/titan_cassini_gtdr_data) |
| Enceladus | Cassini global mosaic 100 m (Schenk 2024), 495 MB | Global | Global DEM 200 m (Schenk & McKinnon 2024), 130 MB‡, from ~100 stereo DEMs | [mosaic](https://astrogeology.usgs.gov/search/map/enceladus-cassini-global-mosaic-100m-schenk), [DEM](https://astrogeology.usgs.gov/search/map/enceladus-cassini-global-dem-200m-schenk) |
| Mimas | Cassini ISS cartographic map, PDS volume `coiss_3006` (resolution not captured); Astropedia itself holds only a Voyager-era airbrushed drawing | not captured | Gaskell shape model V2.0 in PDS; Schenk's stereo topography unreleased | [PDS Imaging](https://pds-imaging.jpl.nasa.gov/volumes/carto.html), [USGS airbrush](https://astrogeology.usgs.gov/search/map/mimas_airbrush_shaded_relief), [USGS inventory](https://fdp.astrogeology.usgs.gov/fdp/saturn/) |
| Tethys | Cassini, 293 m, 64 MB | Global | none listed | [USGS](https://astrogeology.usgs.gov/search/map/tethys_cassini_global_mosaic_293m) |
| Dione | Cassini + Voyager, 154 m, 254 MB | Voyager fills Cassini gaps | none listed | [USGS](https://astrogeology.usgs.gov/search/map/dione_cassini_voyager_global_mosaic_154m) |
| Rhea | Cassini + Voyager, 417 m, 64 MB | Six Voyager images fill the north pole | none listed | [USGS](https://astrogeology.usgs.gov/search/map/rhea_cassini_voyager_global_mosaic_417m) |
| Iapetus | Cassini + Voyager, 803 m, 16 MB | Global, mixed quality | none listed | [USGS](https://astrogeology.usgs.gov/search/map/iapetus_cassini_voyager_global_mosaic_803m) |
| Triton | Voyager 2 colour, 600 m, 287 MB; colour synthesised from orange, violet and ultraviolet filters | "Large gap at the north pole"; one hemisphere only in detail | none listed | [USGS](https://astrogeology.usgs.gov/search/map/triton_voyager_2_global_color_mosaic_600m) |
| Phobos | Viking mosaic 5 m (99 MB); Mars Express SRC mosaic 12 m (16 MB) | Both described as preliminary | Mars Express HRSC global DEM, 100 m grid, 478 kB (Viking used to fill gaps) | [Viking](https://astrogeology.usgs.gov/search/map/phobos_viking_global_mosaic_5m), [SRC](https://astrogeology.usgs.gov/search/map/phobos_mars_express_src_global_mosaic_12m), [DEM](https://astrogeology.usgs.gov/search/map/phobos_mars_express_hrsc_dem_global_100m) |
| Deimos | No global mosaic in USGS holdings | — | Stereo-photoclinometry shape model (Ernst et al. 2015, Small Body Mapping Tool) | [USGS inventory](https://fdp.astrogeology.usgs.gov/fdp/mars/) |
| Phoebe | Cassini ISS mosaic 233 m (DLR; PDS volume `coiss_3001`) | Semi-global | Gaskell shape model V2.0 in PDS | [USGS inventory](https://fdp.astrogeology.usgs.gov/fdp/saturn/), [PDS Imaging](https://pds-imaging.jpl.nasa.gov/volumes/carto.html) |
| Miranda, Ariel, Umbriel, Titania, Oberon | USGS lists only Voyager 2 control networks (Davies et al. 1987); Schenk's mosaics are marked unreleased | Control networks cover 25–45 % of each moon | none | [USGS inventory](https://fdp.astrogeology.usgs.gov/fdp/uranus/) |

- Paul Schenk (LPI) publishes icy-satellite maps made under NASA funding and states they are "public property"; Galilean maps are released and others (Triton, Saturn's icy moons) are announced there — [LPI Icy Moons](https://www.lpi.usra.edu/icy_moons/)

### Inferences
- Most Jupiter- and Saturn-system mosaics use positive-west longitude (see section 8), so they need a longitude flip on import.

### Gaps
- The USGS inventory pages are dated 31 March 2023, so newer Uranian-moon products may exist; a 2025 conference abstract on analysis-ready data for the moons of Uranus appeared in search results but was not read. Hyperion was not checked. The PDS Small Bodies Node (shape models, Stooke maps) blocked automated access today.

## 6. The Sun and the star background

### Takeaway
Use Helioviewer's API for dated solar images (live today) with SDO's own site as an alternative, and build the star background from real catalogues, either directly or through NASA's Deep Star Maps 2020, which is itself rendered from catalogues rather than photographed.

### Cited Findings
- SDO asks that use be attributed as "Courtesy of NASA/SDO and the AIA, EVE, and HMI science teams" — [SDO data rules](https://sdo.gsfc.nasa.gov/data/rules.php)
- The Helioviewer API v2 answered a request for the SDO AIA image closest to 2026-12-21 (4096 × 4096, 0.59″/px); it documents JPEG 2000, screenshot and movie endpoints and sources including SOHO, SDO, STEREO, Solar Orbiter and GOES — [API docs](https://api.helioviewer.org/docs/v2/), [sample call](https://api.helioviewer.org/v2/getClosestImage/?date=2026-12-21T00:00:00Z&sourceId=14)
- Deep Star Maps 2020 (NASA SVS, Ernie Wright, 9 Sep 2020) plots 1.7 billion stars from Hipparcos-2, Tycho-2 and Gaia DR2, helped by the Yale Bright Star Catalog, UCAC3 and XHIP; plate-carrée EXR files from 4,096 × 2,048 to 65,536 × 32,768 in celestial (ICRF/J2000) or galactic coordinates, centred on 0h right ascension with right ascension increasing to the left; the 8k file is 131 MB and the 16k file 443 MB — [NASA SVS](https://science.nasa.gov/svs/deep-star-maps-2020/)
- SDO's site is live: its latest 171 Å image was last modified on 22 Dec 2026 at 22:02 GMT. A storage-failure notice exists in the page source but is commented out, so it is not shown to visitors — [latest image](https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0171.jpg), [SDO data rules](https://sdo.gsfc.nasa.gov/data/rules.php)

### Inferences
- A catalogue-driven point renderer (a few hundred thousand brightest stars) is lighter than a 64k image on a Chromebook and lets Cortexa name every star it draws; the SVS map is the fallback for the Milky Way glow. Either way the label is "rendered from catalogues", not "photograph".

### Gaps
- Helioviewer usage limits and terms were not found on its API front page.
- The 64k star-map file answered a download request but not a size query; its size is unverified.

## 7. Texture packs that are artistic or partly synthetic, and how to label provenance

### Takeaway
Any single "planet texture" is a processed product. Solar System Scope's popular pack states that four of its maps are fictional and that unmapped areas are filled with invented terrain; several official USGS products are synthetic colour or artist-drawn. None of these may be shown as measured imagery without a label.

### Cited Findings
- Solar System Scope textures are "Distributed under Attribution 4.0 International license" and "based on NASA elevation and imagery data"; Ceres, Haumea, Makemake and Eris are listed under "Fictional"; for incompletely mapped bodies, "These 'gaps' are filled with fictional terrain that corresponds with the rest of the landscape". All maps come in 2k, most major bodies in 8k, Uranus and Neptune in 2k only — [Solar System Scope](https://www.solarsystemscope.com/textures/)
- USGS itself distributes non-measured renderings next to measured data: Venus "synthetic colour" and "colourised topographic" mosaics, and an airbrushed Mimas relief map — [Venus synthetic colour](https://astrogeology.usgs.gov/search/map/venus_magellan_global_c3_mdir_synthetic_color_mosaic_4641m), [Mimas](https://astrogeology.usgs.gov/search/map/mimas_airbrush_shaded_relief)
- Measured mosaics still contain synthesis: Triton's colour is built from orange/violet/ultraviolet filters; Mars colour is a warped older mosaic; THEMIS values are "only a visual representation" — [Triton](https://astrogeology.usgs.gov/search/map/triton_voyager_2_global_color_mosaic_600m), [Mars](https://astrogeology.usgs.gov/search/map/mars_viking_colorized_global_mosaic_232m), [THEMIS](https://astrogeology.usgs.gov/search/map/mars_odyssey_themis_ir_day_global_mosaic_100m_v12)
- Per-pixel provenance layers already exist and can be reused: GEBCO's Type-Identifier grid, ETOPO's source-ID grids and the CTX mosaic's seam maps — [GEBCO](https://www.gebco.net/data-products/gridded-bathymetry-data), [ETOPO](https://www.ncei.noaa.gov/products/etopo-global-relief-model), [Murray Lab](https://murray-lab.caltech.edu/CTX/)

### Inferences
- Proposed provenance classes, stored per dataset and shown in the interface: **M** measured mosaic (single instrument, dated); **P** processed/merged measurement (multi-mission blend, colour balanced, gap-filled from lower resolution); **S** synthetic colour or false colour over measured brightness; **I** interpolated or modelled (DEM fill, gravity-derived bathymetry); **A** artistic (airbrush, painted, procedurally invented). Anything of class S, I or A gets a visible badge; class A is never the default where an M or P product exists.
- Minimum manifest per dataset: identifier, body, title, publisher, landing URL, resolved file URL, mission/instrument, product version, observation period, publication date, retrieval date, byte size, SHA-256, licence, exact attribution string, coordinate system (authority code and WKT), latitude type, longitude direction and range, reference radius or datum, units and scale/offset, no-data value, provenance class, known gaps, and the processing log (tool versions and commands) for every derived tile set.

### Gaps
- Planet Pixel Emporium timed out and Björn Jónsson's map page sat behind a bot check, so I could not quote their licences or which maps contain invented fill. Until verified, treat both, and Celestia add-on textures, as class A/P with unknown terms.
- Solar System Scope does not say which pixels of a given map are invented, so its maps cannot be split into measured and synthetic parts.

## 8. Pipeline: GDAL, cloud-optimized GeoTIFF, planetary coordinate systems, terrain encodings

### Takeaway
The whole preparation chain can be run with pip-installable open-source tools (GDAL 3.13 line, PROJ 9.9 with built-in IAU 2015 planetary codes); the real risk is coordinate conventions, which differ between products of the same body.

### Cited Findings
- Current releases: GDAL 3.13.4 (11 Dec 2026); PROJ 9.9.1 and proj-data 1.26 (15 Dec 2026) — [GDAL download](https://gdal.org/en/stable/download.html), [PROJ download](https://proj.org/en/stable/download.html)
- Python wheels bundle the native libraries: in a fresh virtual environment today, rasterio 1.5.2 reported GDAL 3.12.2 and pyproj 3.8.0 reported PROJ 9.8.1, with no system GDAL installed — local check; packages from [PyPI rasterio](https://pypi.org/project/rasterio/), [PyPI pyproj](https://pypi.org/project/pyproj/)
- That PROJ database contains an `IAU_2015` authority with 2,201 coordinate systems. Pattern (body code × 100 + suffix): `IAU_2015:30100` Moon sphere, planetocentric; `30110` / `30115` Moon equirectangular centred on 0° / 180°; `30130` / `30135` Moon north / south polar; `49900` Mars sphere planetocentric; `49901` Mars ellipsoid planetographic; `49902` Mars ellipsoid planetocentric; `49910`, `49930`, `49935` Mars projected; `19900` Mercury, `29900` Venus, `39900` Earth, `40100` Phobos, `50100` Io, `50200` Europa, `60600` Titan, `80100` Triton, `99900` Pluto, `90100` Charon, `200000100` Ceres, `200000400` Vesta — local query of PROJ 9.8.1 `proj.db`; see [PROJ](https://proj.org/en/stable/)
- Conventions really do vary in the published metadata: Galilean and Saturnian moon mosaics are positive-west; Titan's optical mosaics are positive-west but its radar mosaic is positive-east, 0–360°; Pluto and Charon are tagged planetographic latitude; THEMIS and the Mercury DEM use 0–360° while MOLA and Viking use −180–180°; the Viking mosaic is on an ellipsoid (3,396.19 / 3,376.2 km) while the CTX mosaic uses a 3,396.19 km sphere; MOLA heights are above an areoid but LOLA heights are above a sphere — [Io](https://astrogeology.usgs.gov/search/map/io_voyager_galileo_ssi_global_mosaic_1km), [Titan SAR](https://astrogeology.usgs.gov/search/map/titan_cassini_sar_hisar_global_mosaic_351m), [Pluto](https://astrogeology.usgs.gov/search/map/pluto_new_horizons_lorri_mvic_global_mosaic_300m), [THEMIS](https://astrogeology.usgs.gov/search/map/mars_odyssey_themis_ir_day_global_mosaic_100m_v12), [Viking](https://astrogeology.usgs.gov/search/map/viking_mdim2_1_grayscale_global_mosaic_232m), [CTX](https://astrogeology.usgs.gov/search/map/mars-mro-ctx-global-mosaic-murray-lab-v1), [MOLA](https://astrogeology.usgs.gov/search/map/mars_mgs_mola_dem_463m), [LOLA](https://astrogeology.usgs.gov/search/map/moon_lro_lola_dem_118m)
- Some pixel values are scaled: the Venus 75 m mosaic stores 8-bit numbers with scaling factor 0.2 and offset −20 — [USGS](https://astrogeology.usgs.gov/search/map/venus_magellan_sar_fmap_left_look_global_mosaic_75m)
- Tool versions on PyPI: rio-cogeo 7.0.4 (writes and validates cloud-optimized GeoTIFF), rio-pmtiles 1.2.2 (raster to PMTiles single-file tile archive), rio-rgbify 0.4.0, whose last upload was in August 2016 — [rio-cogeo](https://pypi.org/pypi/rio-cogeo/json), [rio-pmtiles](https://pypi.org/pypi/rio-pmtiles/json), [rio-rgbify](https://pypi.org/pypi/rio-rgbify/json)
- GIBS stores imagery in EPSG:4326 and produces Web Mercator on the fly — [GIBS docs](https://nasa-gibs.github.io/gibs-api-docs/access-advanced-topics/)
- GDAL tiling: `gdal raster tile` (added in 3.11) cuts tiles with schemes including `raster`, `WebMercatorQuad`, `WorldCRS84Quad` and `GlobalGeodeticOriginLat270`; since 3.13 `gdal2tiles` (profiles mercator, geodetic, raster; `--xyz` for north-origin numbering) runs on top of it. The COG driver builds overviews itself and offers JPEG, DEFLATE, ZSTD, WEBP, LERC and JXL compression — [gdal raster tile](https://gdal.org/en/stable/programs/gdal_raster_tile.html), [gdal2tiles](https://gdal.org/en/stable/programs/gdal2tiles.html), [COG driver](https://gdal.org/en/stable/drivers/raster/cog.html)
- Terrain-RGB decodes as height = −10000 + (R × 256² + G × 256 + B) × 0.1, i.e. 0.1 m steps starting at −10 km — [Mapbox](https://docs.mapbox.com/data/tilesets/reference/mapbox-terrain-rgb-v1/). MapLibre's `raster-dem` source accepts Mapbox, Terrarium or custom encodings (colour factors plus a base shift) — [MapLibre style spec](https://maplibre.org/maplibre-style-spec/sources/)
- 3D Tiles 1.1 is an OGC Community Standard (document 22-025r4, approved 17 Dec 2022) with glTF tile content and implicit tiling — [OGC](https://docs.ogc.org/cs/22-025r4/22-025r4.html). PMTiles is a single-file tile archive read through HTTP range requests — [Protomaps](https://docs.protomaps.com/pmtiles/)
- Quantized-mesh builders: mago3DTerrainer (Java, Gaia3D; presented at FOSS4G 2025) turns GeoTIFF into Cesium quantized-mesh terrain; `alcesium-terrain-maker` 0.1.1 (PyPI, June 2026, Python ≥ 3.11) is a young GeoTIFF-to-quantized-mesh generator; `quantized-mesh-tile` 0.7.0 (MIT) is only an encoder/decoder, last uploaded in 2016 — [FOSS4G 2025](https://talks.osgeo.org/foss4g-2025/talk/VUAJZK/), [alcesium-terrain-maker](https://pypi.org/pypi/alcesium-terrain-maker/json), [quantized-mesh-tile](https://pypi.org/pypi/quantized-mesh-tile/json)
- ARM64 Linux wheels have been published for rasterio and pyproj (for example rasterio 1.4.4 `manylinux_2_28_aarch64`) — [PyPI rasterio](https://pypi.org/pypi/rasterio/json), [PyPI pyproj](https://pypi.org/pypi/pyproj/json)

### Inferences
- Recommended chain per dataset: download → checksum → `gdalinfo` and record CRS → normalise to one house convention (planetocentric, positive-east, −180–180°, body-fixed sphere or ellipsoid as declared, heights converted to radius or to a stated datum) → write cloud-optimized GeoTIFF as the archival master → cut web tiles (imagery as JPEG/WebP pyramid in a geographic, not Mercator, tiling so poles survive; elevation as Terrain-RGB PNG or quantized-mesh) → pack into one file per body (PMTiles or MBTiles) so a Chromebook file system is not flooded with small files.
- Encodings: Terrain-RGB is the simplest (plain PNG, any tool can make it with a few lines of rasterio/NumPy, which matters because rio-rgbify looks unmaintained); quantized-mesh gives smaller, crack-free meshes but needs a dedicated builder; full 3D Tiles is only needed for true 3D regional models. The renderer chosen in `01_rendering_engine.md` (Three.js with NASA-AMMOS 3DTilesRendererJS) is reported there to read XYZ/TMS/WMTS imagery plus quantized-mesh and Terrain-RGB, so Terrain-RGB first, quantized-mesh later, is the low-risk order. The standard −10 km floor and 0.1 m step were chosen for Earth: check each body's DEM minimum (small irregular bodies measured from a sphere may fall below it) and record a per-body base shift and scale in the manifest.
- Polar caps need separate polar-stereographic tile sets (codes ending 30/35) for the Moon and Mars; equirectangular tiles degrade badly above ~80°.
- Do the heavy conversions off the Chromebook, or strictly windowed and one file at a time: a 20 GB GeoTIFF cannot be opened naively in a few GB of RAM.

### Gaps
- GitHub was unreachable through my network path, so release versions and maintenance state of mago3DTerrainer, Cesium Terrain Builder forks, HERE's TIN Terrain, `3d-tiles-tools`, go-pmtiles, USGS ISIS and Ames Stereo Pipeline are unverified; no quantized-mesh builder was tested on a non-Earth ellipsoid.
- I confirmed that ARM64 wheels exist in the release history, not that the newest rasterio and pyproj releases ship them.
- GDAL's named tiling schemes are Earth-defined; whether `raster` or a custom tiling-scheme file gives clean global tiles for IAU 2015 systems needs a short test.

## 9. What to hold locally, stream and cache: three storage tiers

### Takeaway
A Chromebook can carry every body in the solar system at low resolution in roughly 3 GB, leaving 8–10 GB for a bounded tile cache; the standard tier is about 61 GB of verified full-resolution global files plus cache; the maximal tier is about 0.3 TB before the two giants (Copernicus GLO-30 and the 5.6 TB CTX mosaic).

### Cited Findings
- Verified sizes used below are those in sections 1, 3 and 5 (USGS product pages and file headers), GEBCO's 7.2 GB GeoTIFF and the Murray Lab's 5.6 TB / 11.484 TB — [GEBCO](https://www.gebco.net/data-products/gridded-bathymetry-data), [Murray Lab](https://murray-lab.caltech.edu/CTX/)

### Inferences

| Tier | Held locally | Streamed (online only, optional) | Cache | Total |
|---|---|---|---|---|
| Chromebook | Derived, down-sampled base maps: Earth, Moon, Mars imagery at ≤ 23,040 × 11,520 and elevation at 64 px/deg or coarser; every other body at ≤ 8,192 × 4,096 or native if smaller; star catalogue and the 8k star map (131 MB). Est. ≈ 3 GB compressed (≈ 5 GB if stored uncompressed) | GIBS (Earth daily, night lights, Blue Marble), EOX Sentinel-2 cloudless, Trek WMTS (Moon, Mars and others), Helioviewer | Least-recently-used tile cache capped at 8 GB (user-adjustable 2–12 GB), keyed by layer + date + tile | ≈ 11–13 GB |
| Standard | Full-resolution globals: Moon WAC 5.96 + LOLA 8.49; Mars MOLA 2.13 + HRSC blend 11.38 + Viking colour 12.74; Mercury 5.3; Venus 0.34; Ceres 0.66; Vesta 0.91; Pluto 0.90; Charon 0.23; moons ≈ 4.8; GEBCO 7.2 → ≈ 61 GB; plus Saturn ring profiles 0.44 and the 16k star map 0.44 | Same as above, plus CTX and regional DTMs on demand | 20–30 GB | ≈ 85–95 GB, before optional ETOPO 15″ and Blue Marble masters (sizes unverified) |
| Maximal (external drive) | Standard plus SLDEM2015 22.65, GLD100 10, Lunar Orbiter hybrid 17, Clementine 4, THEMIS day 22.77 + night 15, Viking grey 4, Venus 75 m 109, Gale 3.6, Europa controlled mosaics 1.6 → ≈ 271 GB; optionally GLO-90 (≤ 0.15 TB), GLO-30 (≤ 1.37 TB), CTX (5.6 TB zipped, 11.5 TB unpacked) | Only dated/live layers | 50 GB+ | ≈ 0.3 TB core; 2 TB with both Copernicus sets; ≥ 12 TB drive if CTX is unpacked |

- Rules that follow from sections 1–2: (a) nothing is stream-only — every streamed layer has a local low-resolution fallback of stated provenance; (b) each streamed layer has at least two providers where they exist (GIBS or EOX for Earth base imagery; Trek or self-tiled USGS files for Moon/Mars); (c) cached tiles inherit the manifest of their layer and expire only for dated layers; (d) Sentinel-2 cloudless 2018+ is acceptable for this private, non-commercial use but must be flagged so it is never redistributed commercially.

### Gaps
- The Chromebook figures are estimates from pixel arithmetic and typical compression, not measurements; they should be confirmed by actually building the tier once.
- Cache behaviour under each provider's undocumented rate limits is untested.
