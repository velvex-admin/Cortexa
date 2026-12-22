# Rendering engine and planetary-scale 3D visualization technology for Cortexa (state as of 22 December 2026)

*Evidence conventions used in these notes.* "Cited Findings" are facts I fetched and read today (22 Dec 2026) from the linked primary source (npm registry metadata, raw repository files, official docs) unless the bullet says "search summary" or "secondary", in which case I only saw a search-engine summary of the page and it should be treated as lower confidence. "Inferences" are my own reasoning or arithmetic. "Gaps" are things I could not verify. `github.com` HTML and the GitHub API were not reachable from this environment, so repository facts come from `raw.githubusercontent.com` files and npm; star counts and commit dates came through an intermediary page-summariser and are marked as such. No performance figures are given anywhere because none could be verified.

---

## 1. Three.js: latest release, WebGPURenderer/TSL maturity versus WebGLRenderer, WebGL2 fallback, logarithmic and reversed-Z depth, 64-bit precision, known limits

### Takeaway
Three.js r188 (npm `three@0.188.0`, 21 Dec 2026, MIT) is actively released roughly every 7–11 weeks and its maintainers now put all new features into `WebGPURenderer` + TSL, which has an automatic WebGL2 backend fallback but is still officially labelled "experimental"; `WebGLRenderer` is maintained without new features and r188 deleted a batch of its legacy post-processing passes. Three.js gives you both depth strategies (logarithmic and reversed-Z) and CPU-side 64-bit model-view matrices, but no built-in floating origin, reference-frame hierarchy or planet LOD: Cortexa must supply those itself.

### Cited Findings

**Version, licence, cadence**
- `three` latest is `0.188.0`, published 2026-12-21; licence `MIT`; no runtime dependencies. Recent releases: 0.185.0 (2026-06-25), 0.186.0 (2026-09-08), 0.187.0 (2026-10-30), 0.188.0 (2026-12-21). — [npm registry: three](https://registry.npmjs.org/three)
- The `dev` branch `package.json` reads `"version": "0.188.0"`. — [three.js package.json](https://github.com/mrdoob/three.js/blob/dev/package.json)
- The project's own guidance: "When updating old projects, it's recommended to update the library in increments of 10"; deprecation warnings last for 10 releases. — [three.js Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide)

**Maturity of WebGPURenderer and TSL (official wording)**
- "`WebGPURenderer` is designed to be the modern alternative to the long-standing `WebGLRenderer` … it's built to be a universal renderer. If a device/browser doesn't support WebGPU, the renderer can automatically fall back to using a WebGL 2 backend." — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- "The renderer itself is still in an experimental state although its maturity level has been greatly improved in the last years. Still, depending on your application and scene setup, you will encounter missing features or a better performance with `WebGLRenderer`." — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- "State of WebGLRenderer": "`WebGLRenderer` is still maintained and the recommended choice for pure WebGL 2 applications. However … there are no plans to add larger new features to the renderer since the project's focus is now on `WebGPURenderer`". — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- Migration constraints: "Custom materials based on `ShaderMaterial`, `RawShaderMaterial` and modifications of built-in materials via `onBeforeCompile()` are not supported in `WebGPURenderer`" and "`EffectComposer` with its effect passes are not supported"; both must be ported to node materials/TSL. — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- TSL: "developers can write shader code with JavaScript in a platform-independent manner. Shader code written in TSL can be transpiled to WGSL or GLSL depending on the available backend." Import path is `three/webgpu` and `three/tsl`. — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- r187→r188 removed from the WebGL examples/addons: `SSRPass`, `TAARenderPass`, `GTAOPass`, `SAOPass`, `SSAOPass`, `GammaCorrectionShader`, `ProgressiveLightMap`, `Water2`/`Refractor` and several shaders; the guide says to use `GTAONode`/`SSAONode` "with `WebGPURenderer` instead". `LightProbe` was deprecated in the same release. — [three.js Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide)
- API churn inside the WebGPU path is still frequent: r182→183 renamed `PostProcessing` to `RenderPipeline`; r186→187 changed custom-light registration from `renderer.library.addLight(...)` to `CustomLight.registerNode(...)`; r187→188 refactored `SSRNode` integration. — [three.js Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide)
- A user-reported forum thread is titled "WebGPURenderer 2x slower CPU and 5–10x slower first frame than WebGLRenderer on many-mesh scenes (r183, same on both backends)". This is a user report seen only as a search result; I did not verify the measurements. — [three.js forum thread](https://discourse.threejs.org/t/webgpurenderer-2x-slower-cpu-and-5-10x-slower-first-frame-than-webglrenderer-on-many-mesh-scenes-r183-same-on-both-backends/91904)

**WebGL2 fallback behaviour**
- `forceWebGL: true` makes `WebGPURenderer` use "a WebGL 2 backend no matter if WebGPU is supported or not"; the WebGPU backend supports only 4 MSAA samples (higher values are clamped). — [three.js docs: WebGPURenderer](https://threejs.org/docs/pages/WebGPURenderer.html)
- The common `Renderer` has a `getFallback` callback "to provide a fallback backend, if the primary backend can't be targeted". — [Renderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/common/Renderer.js)
- `WebGLRenderer` throws "WebGL 1 is not supported since r163" and creates a `webgl2` context only. — [WebGLRenderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/WebGLRenderer.js)
- The WebGPU backend requests the adapter with `featureLevel: 'compatibility'` and records `compatibilityMode` when the device lacks `core-features-and-limits`. — [WebGPUBackend.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/webgpu/WebGPUBackend.js)

**Depth buffers**
- `WebGLRenderer` constructor options: `logarithmicDepthBuffer` ("It may be necessary to use this if dealing with huge differences in scale in a single scene") and `reversedDepthBuffer` ("Requires the `EXT_clip_control` extension"). The capability flags report `true` only when the extension is present. — [WebGLRenderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/WebGLRenderer.js); [three.js docs: WebGLRenderer](https://threejs.org/docs/pages/WebGLRenderer.html)
- `WebGPURenderer` (common `Renderer`) has the same two options; `logarithmicDepthBuffer` is "Ignored when a reversed depth buffer is in use" (the code sets it to `false` if both are `true`). — [Renderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/common/Renderer.js)
- The options were renamed recently (`reverseDepthBuffer` → `reversedDepthBuffer` in r179; shader defines renamed in r180), i.e. reversed-Z support is a 2025-era addition. — [three.js Migration Guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide)

**64-bit precision at astronomical scale**
- `Matrix4.elements` is a plain JavaScript `Array<number>` (IEEE-754 doubles), not a `Float32Array`. — [Matrix4.js source](https://github.com/mrdoob/three.js/blob/dev/src/math/Matrix4.js)
- `WebGLRenderer` computes the model-view matrix on the CPU per object: `object.modelViewMatrix.multiplyMatrices( camera.matrixWorldInverse, object.matrixWorld )`. — [WebGLRenderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/WebGLRenderer.js)
- `WebGPURenderer.highPrecision`: "Enables or disables high precision for model-view and normal-view matrices. When enabled, will use CPU 64-bit precision for higher precision instead of GPU 32-bit for higher performance. NOTE: 64-bit precision is not compatible with `InstancedMesh` and `SkinnedMesh`." It is off unless set. — [Renderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/common/Renderer.js)

**Limits**
- WebGPU default limits (what a device gets unless more is requested): `maxTextureDimension2D` 8192 (4096 in compatibility mode), `maxTextureDimension3D` 2048, `maxTextureArrayLayers` 256, `maxBufferSize` 256 MiB. — [W3C WebGPU specification, limits](https://www.w3.org/TR/webgpu/#limits)
- Three.js passes `requiredLimits` from the constructor to `requestDevice`, and the default is `{}`: higher limits are not requested automatically; "The request will fail if the adapter cannot provide these limits." — [WebGPUBackend.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/webgpu/WebGPUBackend.js)
- Crowd-sourced WebGL2 `MAX_TEXTURE_SIZE`: ≥8192 on 98 % of reporting devices, ≥16383 on 85 %; by platform ≥16383 on 95 % of Windows reports, ≥16384 on 94 % of macOS reports, ≥16383 on 64 % of Linux reports. — [Web3D Survey: MAX_TEXTURE_SIZE](https://web3dsurvey.com/webgl2/parameters/MAX_TEXTURE_SIZE)
- Crowd-sourced WebGPU adapter `maxTextureDimension2D`: ≥16384 on 100 % of Windows, 99 % of macOS and 96 % of Linux reports. — [Web3D Survey: maxTextureDimension2D](https://web3dsurvey.com/webgpu/limits/maxTextureDimension2D)

**Ecosystem packages that matter for the choice**
- `postprocessing` (pmndrs) 6.39.6 (2026-11-01), licence `Zlib`, declares peer `three ">= 0.168.0 < 0.188.0"`, i.e. it does not yet declare support for r188. — [npm registry: postprocessing](https://registry.npmjs.org/postprocessing)
- `@react-three/fiber` 9.8.2 (2026-10-14), `MIT`, peers `react >=19 <19.4`, `three >=0.156`; a `10.0.0-beta.1` exists (2026-12-05). Its docs say the WebGPU renderer is "still a work in progress and not fully backward-compatible with all of Three's features" and that the `gl` prop may return a promise to construct it. — [npm registry: @react-three/fiber](https://registry.npmjs.org/@react-three/fiber); [R3F v9 migration guide](https://r3f.docs.pmnd.rs/tutorials/v9-migration-guide)

**Technology record — Three.js**
- Licence `MIT`; free and open source; actively maintained (4 releases in the last 6 months); dependencies none; needs a WebGL2- or WebGPU-capable GPU and browser engine; official docs [threejs.org/docs](https://threejs.org/docs/) and [manual](https://threejs.org/manual/). — [npm registry: three](https://registry.npmjs.org/three)

### Inferences
- Three.js has no documented floating-origin, reference-frame or double-precision vertex facility; what it offers is (a) double-precision scene-graph math on the CPU and (b) a camera-relative model-view product computed in doubles (always in `WebGLRenderer`, opt-in via `highPrecision` in `WebGPURenderer`). This removes *object-origin* jitter but not jitter *inside* a mesh whose vertices are far from its own origin, so large meshes (planet tiles) must be authored relative to a local tile origin. The incompatibility of `highPrecision` with `InstancedMesh` means instanced content (star fields, particle swarms) needs its own camera-relative scheme.
- Arithmetic check of what JavaScript doubles buy: a float32 at 1e13 m has a spacing of 2^20 ≈ 1,048,576 m, whereas a float64 at 1e13 m has a spacing of 2^-9 ≈ 0.002 m. Heliocentric positions in metres stored as doubles therefore resolve millimetres out to ~1e13 m, but must never be handed to the GPU un-rebased.
- Because `ShaderMaterial`, `onBeforeCompile` and `EffectComposer` do not run on `WebGPURenderer`, and legacy WebGL passes are being deleted, a codebase started in 2027 that wants to stay upgradeable should write all custom shading in TSL node materials. TSL code also runs on the WebGL2 backend, so this choice does not sacrifice the fallback.
- A single 16384 × 8192 RGBA8 planet texture is 512 MiB uncompressed (≈683 MiB with mipmaps) by arithmetic, so monolithic "16K" textures are a poor fit even where the size limit allows them; tiled/streamed imagery or GPU-compressed (KTX2) textures are the practical route.
- Integration complexity (assessment): low for basic scenes; high for a solar-system renderer, because floating origin, per-body frames, depth strategy, planet LOD, atmosphere and HDR exposure are all application code or third-party add-ons.

### Gaps
- No official statement of minimum hardware for Three.js was found.
- I found no authoritative, current figure for per-tab GPU memory ceilings in Chromium or WebKit; any number would be a guess.
- Whether reversed-Z in `WebGPURenderer` uses a 32-bit float depth attachment by default was not checked in source; it matters for the precision benefit and must be confirmed in a spike.
- The forum performance report above was not reproduced.

---

## 2. CesiumJS: latest release, licence, ownership and roadmap; one globe or many; non-Earth ellipsoids; what depends on Cesium ion; Three.js interoperability; suitability as the main renderer

### Takeaway
CesiumJS 1.148.1 (2 Dec 2026, Apache-2.0, owned by Bentley Systems, monthly releases) is an excellent single-body virtual globe with first-class Moon and Mars ellipsoids and curated Moon/Mars tilesets on Cesium ion, but its scene model has exactly one globe and one ellipsoid, it is WebGL-only with WebGPU only "explored longer term", and combining it with Three.js means two canvases without a shared depth buffer. It is therefore unsuitable as Cortexa's main renderer for a whole solar system; its *formats and data* (3D Tiles, quantized-mesh, ion-hosted Moon/Mars) are what is worth using.

### Cited Findings

**Version, licence, ownership, cadence**
- `cesium` latest is `1.148.1`, published 2026-12-02; licence `Apache-2.0`; it depends on `@cesium/engine ^26.7.0`, `@cesium/widgets`, and the new `@cesium/core` and `@cesium/gltf` packages. — [npm registry: cesium](https://registry.npmjs.org/cesium)
- Releases are monthly: 1.145 (2026-09-02), 1.146 (2026-10-01), 1.147 (2026-11-02), 1.148 (2026-12-01), 1.148.1 (2026-12-02); the changelog on `main` already carries a "1.149 – 2027-01-04" heading for the next release. — [CesiumJS CHANGES.md](https://github.com/CesiumGS/cesium/blob/main/CHANGES.md)
- "It's been just over nine months since Cesium joined Bentley Systems" (written 23 June 2025); the roadmap centres on bringing iTwin digital-twin capabilities to Cesium, 3D Tiles and open standards, reality modelling and AI analysis in Cesium ion. — [Cesium roadmap blog, June 2025](https://cesium.com/blog/2025/06/23/cesium-roadmap-for-bridging-the-built-and-natural-environment/)
- WebGPU: "Longer term, we'll explore using WebGPU as a generational advancement in Graphics API. We're also interested in unifying the 3D Tiles selection and traversal algorithms using Cesium Native via WebAssembly". — [Cesium roadmap blog, June 2025](https://cesium.com/blog/2025/06/23/cesium-roadmap-for-bridging-the-built-and-natural-environment/)
- A text search of the full changelog through 1.149 finds no WebGPU entry; 2026 additions are dominated by BIM/CAD-oriented glTF extensions (`BENTLEY_materials_*`), vector tiles/MVT, Gaussian splats, a composable camera `Controller` framework (1.144) and experimental 3D Tiles 2.0 loading (1.148.1). — [CesiumJS CHANGES.md](https://github.com/CesiumGS/cesium/blob/main/CHANGES.md)

**One globe per scene**
- `Scene` holds a single `this._globe` and a single `this._ellipsoid = options.ellipsoid ?? Ellipsoid.default`. — [Scene.js source](https://github.com/CesiumGS/cesium/blob/main/packages/engine/Source/Scene/Scene.js)
- `Ellipsoid.default` was added in 1.119 (2024-07-01) as "a central place to specify a default ellipsoid value to be used throughout the API", together with `Scene.ellipsoid`, `CesiumWidget.ellipsoid`, `Viewer.ellipsoid`. — [CesiumJS CHANGES.md](https://github.com/CesiumGS/cesium/blob/main/CHANGES.md)
- Community answers state that Cesium "generally supports a single central body in a scene" and that separate globes need separate `Viewer` instances (search summaries of older forum threads). — [Cesium forum: second globe](https://community.cesium.com/t/how-to-render-a-entity-with-ellipse-on-my-custom-second-globe-maybe-the-moon/36021); [cesium-dev: bodies other than the Earth](https://groups.google.com/g/cesium-dev/c/_zKyk0fRd-g)

**Non-Earth ellipsoids and the data they need**
- `Ellipsoid.MARS` was added in 1.133 (2025-09-02) "for use with Mars terrain and imagery". — [CesiumJS CHANGES.md](https://github.com/CesiumGS/cesium/blob/main/CHANGES.md)
- Official Moon recipe: `Cesium.Ellipsoid.default = Cesium.Ellipsoid.MOON;` then a `Viewer` with `globe: false` ("This is a global 3D Tiles tileset so disable the globe to prevent it from interfering with the data"), `sceneModePicker: false` ("2D and Columbus View are not currently supported for global 3D Tiles tilesets"). — [Cesium Moon](https://cesium.com/platform/cesium-ion/content/cesium-moon-terrain/)
- Official Mars recipe is identical with `Ellipsoid.MARS`, `baseLayerPicker: false`, `geocoder: false`, and `Cesium3DTileset.fromIonAssetId(3644333)`. — [Cesium Mars](https://cesium.com/platform/cesium-ion/content/cesium-mars/)
- Cesium Moon content: 3D Tiles built from LRO data; mid-latitude imagery LROC WAC 100 m and LOLA/Kaguya terrain 59 m; polar LOLA terrain from 60 m down to 5 m (87.5°–90°) and LROC NAC polar imagery at 1 m (85.5°–90°). — [Cesium Moon](https://cesium.com/platform/cesium-ion/content/cesium-moon-terrain/)
- Cesium Mars content: CRS `IAU_2015:49901`; global imagery 232 m (Viking colourised mosaic), global terrain 200 m (MGS MOLA–MEX HRSC blend); Jezero imagery 6 m / terrain 20 m; Gale imagery 25 cm / terrain 1 m. — [Cesium Mars](https://cesium.com/platform/cesium-ion/content/cesium-mars/)

**What depends on Cesium ion versus fully local**
- "By default, CesiumJS uses several external data sources which require internet access at runtime, though none of these dependencies are required." Default imagery is ion/Bing; the geocoder uses `api.cesium.com`; CesiumJS ships low-resolution Natural Earth II imagery; 3D Tiles and glTF "are static assets that do not require any server-side operations", but a local HTTP server is recommended because browsers treat `file://` as cross-origin. — [CesiumJS Offline Guide](https://github.com/CesiumGS/cesium/blob/main/Documentation/OfflineGuide/README.md)
- Cesium ion plans (USD): Community "Free (individual) … Personal and non-commercial use … Support through the Cesium community forum"; Commercial $149/month individual; Premium $499/month individual. Community quotas: 10 GB storage, 15 GB/month streaming, 1,000 global-imagery sessions/month, 1,000 Google Photorealistic root tiles/month, 50,000 geocodes/month, 10 Asset Depot clips/month. — [Cesium ion pricing](https://cesium.com/platform/cesium-ion/pricing/)
- Cesium Moon and Cesium Mars require "a Cesium ion account"; self-hosting them is an enterprise "Cesium ion Self-Hosted … let's talk" offering, and use is governed by the ion Terms of Service and content attribution guide. — [Cesium Mars](https://cesium.com/platform/cesium-ion/content/cesium-mars/); [Cesium Moon](https://cesium.com/platform/cesium-ion/content/cesium-moon-terrain/)

**Depth handling (relevant technique)**
- Since 1.45 CesiumJS uses "a hybrid multi-frustum / logarithmic depth buffer approach"; the original design used three frusta (1–1,000 m, 1,000–1e6 m, 1e6–1e9 m) rendered back-to-front with depth cleared between them. — [Cesium blog: logarithmic depth](https://cesium.com/blog/2018/05/24/logarithmic-depth/)
- Current defaults in source: `farToNearRatio = 1000.0` (non-log) and `logarithmicDepthFarToNearRatio = 1e9`. — [Scene.js source](https://github.com/CesiumGS/cesium/blob/main/packages/engine/Source/Scene/Scene.js)

**Interoperability with Three.js**
- The only Cesium-published integration recipe (2017 guest post) layers two separate HTML canvases and synchronises cameras: "I separated both frameworks into different layers of view, referring to the HTML Canvas Element, and I combined their controllers within the same coordinate system", copying Cesium's `frustum.fovy` into the Three.js camera each frame. — [Cesium blog: Integrating Cesium with Three.js](https://cesium.com/blog/2017/10/23/integrating-cesium-with-threejs/)

**Technology record — CesiumJS**
- Licence `Apache-2.0`; free and open source (the ion service is commercial SaaS with a free non-commercial tier); actively maintained (monthly); bundled dependencies include draco3d, meshoptimizer, ktx-parse, protobufjs, lerc; WebGL2-capable GPU; docs [cesium.com/learn/cesiumjs](https://cesium.com/learn/cesiumjs-learn/) and [reference](https://cesium.com/learn/cesiumjs/ref-doc/). — [npm registry: @cesium/engine](https://registry.npmjs.org/@cesium/engine)

### Inferences
- Because `Ellipsoid.default` is a process-wide static and a `Scene` has one globe, showing Earth and Moon (or Mars and Phobos) as full-detail bodies in one continuous view is not something CesiumJS's architecture supports; you would switch viewers or reconfigure globals when changing body, which contradicts the brief's requirement for coherent scale transitions across the whole system.
- The two-canvas Three.js integration has no shared depth buffer, so a Three.js engineering model could not be correctly occluded by Cesium terrain (or vice versa) without extra work; it also doubles GPU contexts. This makes "Three.js for objects + CesiumJS for planets" a poor hybrid.
- CesiumJS is WebGL-only today and its owner's investment is in digital twins/BIM, so it is unlikely to gain multi-body or deep-space features soon.
- What Cortexa should take from Cesium: the open formats (3D Tiles, quantized-mesh), the ion-hosted Moon and Mars tilesets as an *optional online* high-detail source under the free non-commercial tier, and its depth-buffer design notes. All three are usable from Three.js via 3DTilesRendererJS (section 3).
- Integration complexity (assessment): low for a single-Earth viewer; very high to bend into a multi-body solar system.

### Gaps
- I did not read the Cesium ion Terms of Service text itself, so whether Community-tier tiles may be cached to disk for offline use is unverified; assume not until checked.
- I could not read the GitHub issue tracker, so I cannot cite a current maintainer statement on multiple globes or WebGPU beyond the June 2025 roadmap.
- The Moon ion asset id is taken from the 3DTilesRendererJS example (2684829), not from Cesium's own page.

---

## 3. NASA-AMMOS 3DTilesRendererJS (`3d-tiles-renderer`): version, licence, maintenance; globes on arbitrary ellipsoids in Three.js; overlays, quantized-mesh, GlobeControls, Cesium ion and other plugins; Moon/Mars evidence; limitations

### Takeaway
`3d-tiles-renderer` 0.5.5 (15 Dec 2026, Apache-2.0, JPL/Caltech) is very actively maintained and already contains almost everything needed to render a streamed, level-of-detail planet on any triaxial ellipsoid inside a Three.js scene: an `Ellipsoid` class, `GlobeControls`, XYZ/TMS/WMTS/WMS image overlays, quantized-mesh and Terrain-RGB elevation, generated ellipsoid surfaces, Cesium ion authentication, and byte-capped LRU caching. Its own examples render the Moon and Mars. Several `TilesRenderer` instances can live in one scene, which is exactly what CesiumJS cannot do.

### Cited Findings

**Version, licence, maintenance**
- `3d-tiles-renderer` latest `0.5.5`, published 2026-12-15; licence `Apache-2.0`; releases 0.5.0 (2026-07-15), 0.5.1 (08-07), 0.5.2 (08-24), 0.5.3 (09-18), 0.5.4 (11-03), 0.5.5 (12-15). — [npm registry: 3d-tiles-renderer](https://registry.npmjs.org/3d-tiles-renderer)
- Peer dependencies: `three >=0.167.0`; optional `@react-three/fiber ^8.17.9 || ^9.0.0`, `react ^18.3.1 || ^19`, `@babylonjs/core >=8.0.0`, `playcanvas >=2.23.0`. Runtime dependencies: `pbf`, `pmtiles`, `@mapbox/vector-tile`. — [npm registry: 3d-tiles-renderer](https://registry.npmjs.org/3d-tiles-renderer)
- "JavaScript renderer implementation for the 3D Tiles format with support for Three.js, Babylon.js and PlayCanvas. The renderer supports most of the 3D Tiles spec features with a few exceptions." Copyright California Institute of Technology, U.S. Government sponsorship acknowledged. — [3DTilesRendererJS README](https://github.com/NASA-AMMOS/3DTilesRendererJS)
- Repository page (via page summariser): about 2.6k stars, 91 open issues, 14 open pull requests, not archived. — [3DTilesRendererJS repository](https://github.com/NASA-AMMOS/3DTilesRendererJS)

**Arbitrary ellipsoids and globe navigation**
- `Ellipsoid`: "Represents a triaxial ellipsoid defined by three semi-axis radii", constructor `(x, y, z)`, with cartographic↔Cartesian conversion, surface normals, east-north-up frames and ray intersection. — [three renderer API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/renderer/API.md)
- `TilesRenderer.ellipsoid` defaults to WGS84 and "May be overridden by the `3DTILES_ellipsoid` extension. Specified in the local frame of `TilesRenderer.group`." — [three renderer API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/renderer/API.md)
- `GlobeControls`: "Camera controls for navigating a globe-shaped tileset. Extends EnvironmentControls with ellipsoid-aware rotation, globe inertia, and automatic near/far plane adjustment"; `setEllipsoid(ellipsoid, ellipsoidGroup)` binds it to any ellipsoid and to the group whose world matrix defines the body frame. — [three renderer API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/renderer/API.md)

**Imagery, terrain and data-source plugins**
- `ImageOverlayPlugin` "composites one or more tiled image overlays onto 3D tile geometry by generating per-tile textures from image sources (XYZ, TMS, WMTS, WMS, GeoJSON, etc.)", with ordered layers, per-overlay opacity/tint/alpha mask and tile splitting. Overlay classes: `XYZTilesOverlay` (configurable `projection`, default `EPSG:3857`), `TMSTilesOverlay`, `WMTSTilesOverlay` (with `WMTSCapabilitiesLoader`), `WMSTilesOverlay`, `CesiumIonOverlay`, `GoogleMapsOverlay`, `GeoJSONOverlay`, `MVTOverlay`, `PMTilesOverlay`, `DeepZoomOverlay`. — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)
- `GeneratedSurfacePlugin` "generates tiled surface geometry from a tiling scheme"; with a cartographic source it "supports both planar and ellipsoidal geometry via the `projection` option". — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)
- `QuantizedMeshPlugin` "adds support for the Cesium quantized-mesh terrain format. Fetches the `layer.json` descriptor … and dynamically generates 3D Tiles tile content", with options for skirts, `generateNormals` and a solid closed mesh. — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)
- `TerrainRGBMeshPlugin`/`TerrariumMeshPlugin` (added 0.5.2) build terrain from raster elevation tiles, "displaced on the GPU with the tile's elevation texture", with `heightScale` (vertical exaggeration) and `sampleCartographicElevation(lat, lon)`. — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md); [CHANGELOG](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/CHANGELOG.md)
- `CesiumIonAuthPlugin` handles "token refresh, asset endpoint resolution, and attribution collection". Other shipped plugins include `TilesFadePlugin`, `TileCompressionPlugin`, `UpdateOnChangePlugin`, `UnloadTilesPlugin`, `BatchedTilesPlugin`, `LoadRegionPlugin`, `TileFlatteningPlugin`, `ReorientationPlugin`, `DebugTilesPlugin`, `TilesetMetadataPlugin`, `PotreePlugin`. — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)

**Evidence of Moon and Mars use**
- Official examples: "Cesium Ion Lunar – Lunar surface tiles", "Cesium Ion Mars – Mars surface tiles", and "Dingo Gap Mars – Multiple tilesets"; the README header image is a Mars scene; Mars demos also exist for the Babylon.js and PlayCanvas back ends. — [3DTilesRendererJS README](https://github.com/NASA-AMMOS/3DTilesRendererJS)
- The lunar/Mars example loads ion asset `2684829` (Moon) or `3644333` (Mars) with `CesiumIonAuthPlugin`, then calls `controls.setEllipsoid( tiles.ellipsoid, tiles.group )` on a `GlobeControls`; it uses a plain `WebGLRenderer` and a `PerspectiveCamera` with near 1 and far 160,000,000. — [example/three/ionLunar.js](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/example/three/ionLunar.js)

**Streaming, caching, several bodies at once**
- "Multiple TilesRenderers with Shared Caches and Queues": several renderers can share one `lruCache`, `downloadQueue`, `parseQueue` and `processNodeQueue` "to cut down on memory and correctly prioritize downloads". — [USAGE.md](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/USAGE.md)
- 0.5.2 added "Dedicated queues for each host to avoid blocking on slow servers"; 0.5.5 added a per-tile `resourceTracker` for memory accounting and shares one image between tiles that reference the same URL. — [CHANGELOG](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/CHANGELOG.md)

**Documented limitations**
- "Cache limits are hard caps. No new tiles load once the `LRUCache` reaches `maxSize` or `maxBytesSize`. If the tiles needed for the current view do not fit then coarser tiles are displayed and refinement stops." — [3DTilesRendererJS README](https://github.com/NASA-AMMOS/3DTilesRendererJS)
- Terrain-RGB tiles: frustum culling of the tile meshes is "not supported since the geometry bounds do not include the gpu displacement", and raycast hits "do not report triangle indices". — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)
- The renderer warns when a 3D Tiles 1.1 tileset uses an unsupported feature; a "Feature Complete" milestone tracks what is missing. Pre-1.0 versioning with deprecations in most releases (e.g. `getBytesUsed`, r3f `QueryManager`, `GeneratedSurfacePlugin` `shape` option). — [CHANGELOG](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/CHANGELOG.md); [README](https://github.com/NASA-AMMOS/3DTilesRendererJS)
- A text search of the whole changelog finds no mention of "WebGPU" or "TSL". — [CHANGELOG](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/CHANGELOG.md)

**Technology record — 3DTilesRendererJS**
- Licence `Apache-2.0`; free and open source; actively maintained (six releases July–December 2026); depends on `three >=0.167`; no stated hardware minimum; docs are the in-repo [USAGE.md](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/USAGE.md) and API files. — [npm registry: 3d-tiles-renderer](https://registry.npmjs.org/3d-tiles-renderer)

### Inferences
- This library, not CesiumJS, is the practical way to get Cesium-grade streamed planets into a multi-body Three.js scene: one `TilesRenderer` per body, each parented under that body's frame `Group`, sharing one cache budget.
- For bodies without a ready-made 3D Tiles set, the fully local path is: pre-tile public imagery to XYZ/TMS (or a PMTiles archive) and elevation to quantized-mesh or Terrain-RGB with open tools, serve them from a local HTTP endpoint, and use `GeneratedSurfacePlugin`/`QuantizedMeshPlugin` + `ImageOverlayPlugin` on the body's ellipsoid. This needs no Cesium ion account.
- Compatibility with `WebGPURenderer` is not documented by the project. The takram WebGPU Storybook has "3d-tiles-renderer-integration" stories (section 4), which is indirect evidence that it works, but the overlay compositing and GPU-displaced terrain plugins use materials whose WebGPU behaviour must be verified in a spike before committing.
- `GlobeControls` adjusts near/far for one globe; a solar-system camera that hands over between bodies and to free space needs a custom controller layered on top.
- Integration complexity (assessment): medium. The pieces exist; the work is data preparation, multi-body orchestration and renderer-backend verification.

### Gaps
- No evidence was found for gas-giant or small-body (non-ellipsoid shape model) use; irregular bodies such as Phobos need ordinary meshes or 3D Tiles built from shape models.
- I did not verify non-Mercator (equirectangular, polar stereographic) planetary tile sets end to end; `XYZTilesOverlay.projection` and the 0.5.3 `ProjectionScheme` work suggest support but polar projections in particular are unconfirmed.
- Contributor count and last-commit date were not retrievable.

---

## 4. Atmosphere and cloud rendering for Three.js: @takram/three-geospatial (three-atmosphere, three-clouds); alternatives; underlying methods (Bruneton and Neyret 2008; Hillaire 2020); physically based versus artistic

### Takeaway
`@takram/three-atmosphere` 0.19.1 (MIT) is the best available Three.js atmosphere: a Bruneton precomputed-scattering implementation whose newer WebGPU/TSL path adds Hillaire's multiple-scattering LUT, light shafts, reversed-depth support and a fully parameterised `AtmosphereParameters` class. However its WebGL path is, by its own README, "effectively limited to Earth's atmosphere", clouds are not yet ported to WebGPU and are procedural rather than data-driven, and the repository shows no release since 6 May 2026 and no visible commits since 27 May 2026. Treat it as a strong starting point for Earth and as reference code, not as a guaranteed long-term dependency for Mars, Venus and Titan.

### Cited Findings

**Versions, licence, dependencies**
- `@takram/three-atmosphere` 0.19.1 and `@takram/three-clouds` 0.7.6, `@takram/three-geospatial` 0.9.1, `@takram/three-geospatial-effects` 0.6.4: all published 2026-05-06, all `MIT`. — [npm: three-atmosphere](https://registry.npmjs.org/@takram/three-atmosphere); [npm: three-clouds](https://registry.npmjs.org/@takram/three-clouds); [npm: three-geospatial](https://registry.npmjs.org/@takram/three-geospatial)
- WebGL-path peer dependencies: `three >=0.170.0`, `postprocessing >=6.36.7`, and for the React bindings `@react-three/fiber >=9.0.4`, `@react-three/postprocessing`, `@react-three/drei`, `react >=19`. Runtime dependency on `astronomy-engine`. — [npm: three-atmosphere](https://registry.npmjs.org/@takram/three-atmosphere)
- The WebGPU entry point `@takram/three-atmosphere/webgpu` requires `three >=0.182.0`. — [three-atmosphere WEBGPU.md](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/WEBGPU.md)
- Package status per the monorepo README: atmosphere "Beta", clouds "Beta", core "Alpha", effects "Alpha". The work "originally started as a prototype … of a Web GIS engine developed by Eukarya … Our contribution to the project concluded in March 2025." — [three-geospatial README](https://github.com/takram-design-engineering/three-geospatial)

**WebGL versus WebGPU support**
- "I'm actively working on WebGPU support. This involves a complete rewrite of the API … Once all packages support WebGPU, the current shader-chunk-based architecture will be archived and superseded by the node-based implementation. This does not mean dropping WebGL support, because a WebGL fallback will still be possible, but the new API will be incompatible with the current one." Status table: atmosphere WebGPU "Done", core "Done", clouds "Work in progress", effects "To be merged with core". — [three-geospatial README](https://github.com/takram-design-engineering/three-geospatial)
- WebGPU atmosphere design: "based on Eric Bruneton's Precomputed Atmospheric Scattering and uses the 4D scattering LUT with several improvements. The key difference … is that higher-order scattering is computed using the multiple scattering LUT proposed in Sébastien Hillaire's [paper]. It also performs raymarching of scattered light between the camera and scene objects by default, which completely eliminates artifacts due to floating-point precision." — [three-atmosphere WEBGPU.md](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/WEBGPU.md)
- 0.19.0 (2026-04-27) added to the WebGPU path: "preliminary support for moonlight", "`AerialPerspectiveNode`: Added support for reversed depth buffers", "`ShadowLengthNode` for epipolar volumetric shadow sampling", "Hillaire's multiple scattering LUT". — [three-atmosphere CHANGELOG](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/CHANGELOG.md)
- The WebGPU docs describe "World origin rebasing … Instead of moving the camera, it moves and rotates the world coordinates to reduce loss of floating-point precision" via a `matrixWorldToECEF` uniform, and register the light with `renderer.library.addLight(AtmosphereLightNode, AtmosphereLight)`. — [three-atmosphere WEBGPU.md](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/WEBGPU.md)

**Can parameters be changed for Mars, Venus, Titan?**
- WebGL path limitation, verbatim: "Although you can generate custom precomputed textures, the implementation is effectively limited to Earth's atmosphere. For rendering atmospheres of other planets, consider implementing Sébastien Hillaire's A Scalable and Production Ready Sky and Atmosphere Rendering Technique." Also: "The reference frame is fixed to ECEF and cannot be configured" and "WebGPU is not supported" on that path. — [three-atmosphere README](https://github.com/takram-design-engineering/three-geospatial/tree/main/packages/atmosphere)
- WebGPU path exposes `AtmosphereParameters` with `bottomRadius` (default 6,360,000), `topRadius` (6,420,000), `rayleighDensity`, `rayleighScattering`, `mieDensity`, `mieScattering`, `mieExtinction`, `miePhaseFunctionG`, an absorption density profile and extinction ("e.g. ozone"), `solarIrradiance`, `sunAngularRadius`, and `worldToUnit`; "spectral parameters are simplified to only 3 wavelengths: 680 nm, 550 nm, and 440 nm". `AtmosphereContext` also takes an `ellipsoid` option. — [three-atmosphere WEBGPU.md](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/WEBGPU.md)
- The atmosphere is "approximated as a sphere, with a radius between the ellipsoid's major and minor axes"; a `correctAltitude` option compensates. — [three-atmosphere README](https://github.com/takram-design-engineering/three-geospatial/tree/main/packages/atmosphere)

**Clouds**
- `@takram/three-clouds`: "geospatial volumetric clouds" with Beer shadow maps, temporal upscaling, light shafts and haze; requires pmndrs `postprocessing`. Limitations: at most 4 cloud layers; temporal upscaling "prone to ghosting and smearing"; "Local weather is not tiled across the entire globe. It is tiled using cube-sphere UV, which results in several seams". — [three-clouds README](https://github.com/takram-design-engineering/three-geospatial/tree/main/packages/clouds)
- Every clouds release since 0.7.4 (April 2026) "contains internal dependency updates only". — [three-clouds CHANGELOG](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/clouds/CHANGELOG.md)

**Maintenance signal**
- The commits page for `main` lists its most recent commits as 27 May 2026 ("Apply uniformFlow to select where appropriate", "Update README"), and the "active branches" page lists none (both read through a page summariser on 22 Dec 2026). The atmosphere changelog has an "Unreleased" section with a breaking change to `AerialPerspectiveNode`. — [three-geospatial commits](https://github.com/takram-design-engineering/three-geospatial/commits/main/); [active branches](https://github.com/takram-design-engineering/three-geospatial/branches/active); [three-atmosphere CHANGELOG](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/CHANGELOG.md)
- Date conflict: the changelog dates 0.19.1 as 2026-05-26, while npm records 0.19.1 as published 2026-05-06. — [three-atmosphere CHANGELOG](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/atmosphere/CHANGELOG.md); contradicted by [npm: three-atmosphere](https://registry.npmjs.org/@takram/three-atmosphere)

**Underlying methods**
- Bruneton and Neyret 2008, "Precomputed Atmospheric Scattering": renders the atmosphere "from any viewpoint from ground level to outer space, while taking Rayleigh and Mie multiple scattering into account", using a formulation "precomputable for all view points, view directions, and sun directions" evaluated at runtime "in constant time, without any sampling". — [HAL record inria-00288758](https://inria.hal.science/inria-00288758); reference implementation [ebruneton.github.io](https://ebruneton.github.io/precomputed_atmospheric_scattering/)
- Hillaire 2020, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique": "does not require any high dimensional Lookup Tables (LUTs)", proposes "a new approximation to evaluate light multiple scattering", and "the atmosphere composition can change dynamically … without requiring heavy LUT update"; scales from mobile to high-end PCs. — [Hillaire, EGSR 2020 (PDF)](https://sebh.github.io/publications/egsr2020.pdf)

**Alternatives seen**
- CosmoScout VR's `csp-atmospheres` plugin "supports multiple atmospheric models"; v1.10.0 added refraction of light through the atmosphere and eclipse shadows that "consider the atmosphere of the occluder. This is used for Earth and Mars." It is C++/OpenGL, MIT. — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr); [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)
- Babylon.js documents a "Geospatial" feature set (geospatial camera, large-world rendering, loading 3D Tiles via 3DTilesRendererJS); `@babylonjs/core` is 9.40.0 (2026-12-14), `Apache-2.0`. — [Babylon.js docs: Geospatial](https://doc.babylonjs.com/features/featuresDeepDive/geospatial/); [npm: @babylonjs/core](https://registry.npmjs.org/@babylonjs/core)

**Technology record — @takram/three-atmosphere / three-clouds**
- Licence `MIT`; free and open source; maintenance uncertain (no release since 2026-05-06, see above); depends on Three.js (and pmndrs `postprocessing` on the WebGL path); no stated hardware minimum; docs are the in-repo READMEs and two Storybooks ([WebGL](https://takram-design-engineering.github.io/three-geospatial/), [WebGPU](https://takram-design-engineering.github.io/three-geospatial-webgpu)). — [three-geospatial README](https://github.com/takram-design-engineering/three-geospatial)

### Inferences
- **Physically based versus artistic.** Bruneton/Hillaire scattering is physically based within stated simplifications: spherically symmetric density profiles, three wavelengths instead of a spectrum, Rayleigh + Mie + one absorber. Fed with measured Earth coefficients it is a defensible model output, and under the brief's provenance rule should be labelled "calculated". The takram clouds are procedural noise driven by "local weather" textures, i.e. plausible but not observed cloud fields, so they are artistic/procedural and must not be presented as measured. Real cloud fields would have to come from observed imagery layers draped as overlays.
- **Other bodies.** With the WebGPU path, changing radii, density profiles and scattering/absorption coefficients is supported by the API, so thin Rayleigh-dominated or dust-dominated atmospheres (Mars) are plausibly reachable by parameter sets. Optically thick atmospheres (Venus, Titan) and gas giants with no surface are outside what a clear-sky single-shell model represents well; expect to need a separate treatment (opaque cloud deck plus limb haze). No ready parameter sets ship with the library.
- **Version pinning risk.** The takram WebGPU docs still use `renderer.library.addLight(...)`, which Three.js r187 replaced with `registerNode(...)` (section 1). Combined with seven months without a release, the WebGPU path probably needs `three` pinned at or below r186, or a local fork, to run. The WebGL path depends on pmndrs `postprocessing`, which does not declare support for r188.
- Because the licence is MIT and the method is published, the durable strategy is to treat the library as replaceable: wrap it behind a Cortexa "atmosphere provider" interface, start with it for Earth, and be ready to vendor/fork it or write a Hillaire-style TSL implementation for generic bodies.
- Integration complexity (assessment): medium for Earth with the documented setup; high for non-Earth bodies and for multi-body scenes, since the examples assume one atmosphere context in an ECEF frame.

### Gaps
- Whether more than one `AtmosphereContext` (e.g. Earth and Mars visible together) can be active in one renderer was not verified.
- I found no source giving validated scattering parameter sets for Mars, Venus or Titan in this library's format.
- Commit dates were read through a summariser; if development moved to an unlisted fork or private branch I would not see it.
- I did not fetch Babylon.js's atmosphere add-on documentation, so its capabilities are not characterised here.

---

## 5. Core techniques and established best practice (precision, reference frames, depth, terrain LOD, tile streaming, terrain normals and shadows, rings, eclipses, stars, HDR and exposure)

### Takeaway
The established recipe, used by Cesium, OpenSpace, CosmoScout VR, Godot and Unreal alike, is: keep all positions in 64-bit on the CPU in a hierarchy of per-body frames, hand the GPU only small camera-relative 32-bit numbers, split or re-map depth (reversed-Z float, logarithmic, or multiple frusta) because 1 m to 1e13 m cannot fit one conventional depth buffer, stream quadtree-tiled imagery and elevation with a byte-budgeted cache, and compute rings and eclipse shadows analytically rather than with shadow maps. All of these are implementable in Three.js; none comes for free.

### Cited Findings

**Floating origin and camera-relative rendering**
- The problem and the fix, as documented by a web engine: "GPUs are still limited to 32-bit floating point, so when we have large coordinates … we will notice jittering"; the mitigation is "floating origin, first described by Chris Thorne". — [Babylon.js docs: Floating Origin](https://doc.babylonjs.com/features/featuresDeepDive/scene/floating_origin/)
- The standard virtual-globe treatments are "relative to center" (RTC) and "relative to eye" (RTE) vertex transforms; reference text and a practitioner write-up. — [Cozzi and Ring, 3D Engine Design for Virtual Globes](https://virtualglobebook.com/); [Ohlarik, "Precisions, Precisions"](https://help.agi.com/AGIComponents/html/BlogPrecisionsPrecisions.htm)
- Godot's renderer: "We don't need doubles to do an operation with high precision, instead we can emulate double precision using two-single precision floating point numbers", and "we can separate out the rotation/scale transform from the translation transform and only do the translation in double precision". — [Godot: Emulating double precision on the GPU](https://godotengine.org/article/emulating-double-precision-gpu-render-large-worlds/)
- Unity HDRP: "camera-relative rendering replaces the world origin with the position of the Camera". — [Unity HDRP: Camera-relative rendering](https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.0/manual/Camera-Relative-Rendering.html)
- Three.js equivalents: CPU double model-view in `WebGLRenderer`; opt-in `highPrecision` in `WebGPURenderer`. — [Renderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/common/Renderer.js)
- Alternative design (Bevy `big_space`): "Absolute coordinates without drift, unlike camera-relative or periodic recentering solutions. Chunks the world into nestable integer grids, from `i8` up to `i128`." — [big_space README](https://github.com/aevyrie/big_space)

**Hierarchical reference frames per body**
- OpenSpace is "designed to visualize the entire known universe" in one application; its README points to a system paper and a globe-rendering paper as the design references. — [OpenSpace README](https://github.com/OpenSpace/OpenSpace); [OpenSpace system paper, DOI 10.1109/TVCG.2019.2934259](https://doi.org/10.1109/TVCG.2019.2934259)
- CosmoScout VR: "Positioning of celestial bodies and space crafts based on SPICE", described in "CosmoScout VR: A Modular 3D Solar System Based on SPICE". — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr); [DOI 10.1109/AERO53065.2022.9843488](https://doi.org/10.1109/AERO53065.2022.9843488)
- In 3DTilesRendererJS each tileset's ellipsoid is "Specified in the local frame of `TilesRenderer.group`", and `GlobeControls` takes the group "whose world matrix defines the ellipsoid frame". — [three renderer API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/renderer/API.md)

**Depth buffer strategies**
- Reversed-Z with a floating-point depth buffer is the generally recommended way to distribute depth precision. — [Reed, "Depth Precision Visualized"](https://www.reedbeta.com/blog/depth-precision-visualized/); also hosted at [NVIDIA Developer](https://developer.nvidia.com/content/depth-precision-visualized)
- Logarithmic depth for planetary scales. — [Outerra: Maximizing depth buffer range and precision](https://outerra.blogspot.com/2012/11/maximizing-depth-buffer-range-and.html)
- Cesium's production answer is a hybrid: logarithmic depth inside each frustum plus multiple frusta when the range is too large (log far-to-near ratio 1e9 per frustum). — [Cesium blog: logarithmic depth](https://cesium.com/blog/2018/05/24/logarithmic-depth/); [Scene.js source](https://github.com/CesiumGS/cesium/blob/main/packages/engine/Source/Scene/Scene.js)
- A peer-reviewed comparison written for exactly this use case exists: Gilg et al., "Comparison of Depth Buffer Techniques for Large and Detailed 3D Scenes" (2021). — [DOI 10.18420/vrar2021_12](https://doi.org/10.18420/vrar2021_12) (listed in [CosmoScout citation file](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/citation.md))
- Three.js exposes both `logarithmicDepthBuffer` and `reversedDepthBuffer`; on WebGL2 reversed-Z needs `EXT_clip_control`; on `WebGPURenderer` logarithmic is ignored when reversed is on. — [WebGLRenderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/WebGLRenderer.js); [Renderer.js source](https://github.com/mrdoob/three.js/blob/dev/src/renderers/common/Renderer.js)

**Terrain level of detail: cube-sphere quadtrees, clipmaps, 3D Tiles**
- CDLOD (Strugar): quadtree of fixed-resolution grids with distance-based LOD and vertex-shader morphing between levels. — [CDLOD repository and paper](https://github.com/fstrugar/CDLOD)
- Geometry clipmaps (Losasso and Hoppe): nested regular grids centred on the viewer. — [Hoppe: Geometry clipmaps](https://hhoppe.com/proj/geomclipmap/)
- Virtual-globe terrain (chunked LOD, geometry clipmapping on ellipsoids) is covered in the reference text. — [Cozzi and Ring, 3D Engine Design for Virtual Globes](https://virtualglobebook.com/)
- OpenSpace's planet renderer is published as "Globe Browsing: Contextualized Spatio-Temporal Planetary Surface Visualization". — [DOI 10.1109/TVCG.2017.2743958](https://doi.org/10.1109/TVCG.2017.2743958)
- CosmoScout VR renders "highly detailed level-of-detail planets based on WebMapServices" at 1:1 scale (`csp-lod-bodies`). — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr)
- 3D Tiles is an OGC Community Standard (1.1 is OGC 22-025r4); quantized-mesh is an open terrain tile format published by Cesium. — [OGC 3D Tiles 1.1](https://docs.ogc.org/cs/22-025r4/22-025r4.html); [quantized-mesh specification](https://github.com/CesiumGS/quantized-mesh)
- In Three.js the tile-based route is already implemented (`GeneratedSurfacePlugin`, `QuantizedMeshPlugin`, `TerrainRGBMeshPlugin`). — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md)

**Tile streaming and caching**
- Byte- and count-capped `LRUCache` (hard caps), per-host download queues, shared caches across tilesets, per-tile resource tracking. — [3DTilesRendererJS README](https://github.com/NASA-AMMOS/3DTilesRendererJS); [CHANGELOG](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/CHANGELOG.md)
- Static tiles need only a plain HTTP server; `file://` is treated as cross-origin by browsers. — [CesiumJS Offline Guide](https://github.com/CesiumGS/cesium/blob/main/Documentation/OfflineGuide/README.md)
- OpenSpace's repository "does not contain any data"; imagery and kernels are synchronised from project servers (0.22.0 moved the default map-layer and data-sync servers from Utah to New York, per a search summary of the changelog). — [OpenSpace README](https://github.com/OpenSpace/OpenSpace); [OpenSpace 0.22.0 changelog](https://docs.openspaceproject.com/releases-v0.22/about/releases/changelogs/0.22.0/index.html)

**Normals and shadows on terrain**
- `QuantizedMeshPlugin` can `generateNormals` and blend skirt normals; Terrain-RGB tiles are lit with terrain normals unless `unlit`; an "Offscreen Shadows" example shows shadows from tiles outside the view. — [three plugins API](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/src/three/plugins/API.md); [3DTilesRendererJS README](https://github.com/NASA-AMMOS/3DTilesRendererJS)
- takram core (WebGPU) adds an experimental `CascadedShadowMapsNode` and a `ScreenSpaceShadowNode` with reversed-depth support (0.9.0). — [three-geospatial core CHANGELOG](https://github.com/takram-design-engineering/three-geospatial/blob/main/packages/core/CHANGELOG.md)
- CosmoScout VR makes surface reflectance configurable per body ("The Moon uses the Hapke BRDF per default now", unreleased changes). — [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)

**Planetary rings**
- OpenSpace `RenderableRings` takes a `Size` (radius in metres), a one-dimensional radial `Texture`, an `Offset` to limit ring width, a `NightFactor` for the unlit side and a `ColorFilter`. — [OpenSpace docs: RenderableRings](https://docs.openspaceproject.com/latest/reference/asset-components/Renderable/RenderableRings.html)
- CosmoScout VR `csp-rings`: "Draws simple rings around celestial bodies. The rings can be configured with an inner and an outer radius and a texture." — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr)

**Eclipse shadows (umbra and penumbra)**
- Schneegans, Gilg, Ahlers and Gerndt, "Real-Time Rendering of Eclipses without Incorporation of Atmospheric Effects", Computer Graphics Forum 41, 2022. — [DOI 10.1111/cgf.14676](https://doi.org/10.1111/cgf.14676) (listed in [CosmoScout citation file](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/citation.md))
- CosmoScout VR 1.10.0: "Eclipse shadows now consider the atmosphere of the occluder … As light is refracted through the atmosphere, the shadow is not completely dark anymore. Instead, some copper-red light is now shed on the Moon during a lunar eclipse." — [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)

**Star fields from real catalogues**
- CosmoScout VR renders Tycho, Tycho-2 and Hipparcos catalogues; since 1.10.0 "The default configuration now uses the five million brightest stars from ESA's Gaia [DR3] catalog", with "Glare Discs and Software-Rasterized Points" modes. — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr); [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)
- OpenSpace uses "AMNH's Digital Universe catalog of extrasolar datasets (stars, galaxies, quasars, …)". — [OpenSpace README](https://github.com/OpenSpace/OpenSpace)
- takram `Stars`: "Represents the brightest stars as points at an infinite distance", from a binary file "containing the position and magnitude of the stars". — [three-atmosphere README](https://github.com/takram-design-engineering/three-geospatial/tree/main/packages/atmosphere)

**HDR, tone mapping and exposure**
- CosmoScout VR lists "HDR-Rendering"; it draws "proxies for celestial objects when they are smaller than a few pixels in HDR mode", which "drastically reduces flickering", has an auto-exposure range of [-16, 12] (unreleased), and can return "actual luminance values of the scene before tone mapping". — [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)
- Three.js tone-mapping operators: `NoToneMapping`, `LinearToneMapping`, `ReinhardToneMapping`, `CineonToneMapping`, `ACESFilmicToneMapping`, `AgXToneMapping`, `NeutralToneMapping`, `CustomToneMapping`, with `toneMappingExposure`; tone mapping is applied only when rendering to screen. — [three.js docs: WebGLRenderer](https://threejs.org/docs/pages/WebGLRenderer.html)

### Inferences
- **Recommended scene structure for Cortexa (design inference).** Keep an application-level "universe graph" in doubles (frames: solar-system barycentre → planetary-system barycentre → body-fixed → site/local → asset). Each frame, choose the frame nearest the camera as the render origin, express every visible node relative to it in doubles, then write those small numbers into Three.js `Object3D` transforms. This is floating origin plus per-body frames, and it keeps Three.js's own matrices small so that 32-bit GPU paths (instancing, post-processing, depth reconstruction) stay accurate.
- **Depth over 1 m to 1e13 m (design inference).** No single mapping is needed if rendering is split by scale: a "far" pass for stars, orbits and distant bodies drawn as impostors/spheres, and a "near" pass for the focused body and engineering objects, with depth cleared in between, in the manner of Cesium's multi-frustum design. Within the near pass, reversed-Z (preferably float depth) is the first choice and logarithmic depth the fallback where `EXT_clip_control` is missing on WebGL2. The Gilg et al. comparison should be read before finalising.
- **Terrain (design inference).** Hand-writing CDLOD or clipmaps on a cube-sphere gives the most control and suits GPU-generated detail, but 3D Tiles/quantized-mesh streaming through 3DTilesRendererJS is already built, handles real datasets and provenance cleanly, and matches the brief's "never invent detail" rule. Use the tile route; keep CDLOD as the documented alternative if the tile route fails performance or WebGPU verification.
- **Rings and eclipses (design inference).** For spherical occluders and a disc light source the shadow terms are closed-form: (a) planet shadow on rings = ray–sphere test from the ring fragment towards the Sun; (b) ring shadow on the planet = intersect the fragment-to-Sun ray with the ring plane and sample the radial opacity texture; (c) eclipse penumbra = fraction of the solar disc covered by the occluder's disc as seen from the fragment (circle–circle overlap, optionally with limb darkening), per the Schneegans et al. paper. These are cheap per-fragment TSL functions and are more accurate at planetary scale than shadow maps.
- **Sub-pixel bodies and exposure (design inference).** A physically scaled scene has a brightness range far beyond a display, so Cortexa needs a floating-point HDR target, an explicit exposure control (auto with manual override) and point-proxy rendering for bodies smaller than a pixel, following CosmoScout's approach.

### Gaps
- OpenSpace's "Dynamic Scene Graph" paper (Axelsson et al., 2017) is the canonical reference for camera-attached, per-body frames; I recalled it from memory and did not re-fetch it, so its DOI should be verified before it is cited in the blueprint.
- The CDLOD repository URL could not be re-fetched from this environment (GitHub HTML blocked); the Wiley page for the eclipse paper returned HTTP 403 to my client, so its contents were not re-read today.
- I found no citable open-source documentation for analytic ring–planet mutual shadows; the formulation above is standard geometry stated as inference.
- No source was fetched for star-catalogue licences (Hipparcos, Tycho-2, Gaia, Yale BSC, HYG); the data-catalogue researcher should confirm these.

---

## 6. Native alternatives: Godot 4.x large world coordinates, Bevy with big_space, Unreal Engine 5 Large World Coordinates, Unity

### Takeaway
All four engines can address the precision problem, but each adds a cost that is hard to justify for a data-heavy, form-rich workstation written and tested by an AI assistant: Godot needs a custom-compiled double-precision editor and export templates per operating system; Bevy and `big_space` are pre-1.0 with breaking releases every few months; Unreal and Unity are proprietary, heavyweight and (for Unreal) still label Large World Coordinates as beta. None offers a planetary streaming stack comparable to what already exists for Three.js, and none integrates Python other than through a separate process, which a web shell does equally well.

### Cited Findings

**Godot**
- Godot is "free and open source software released under the permissive MIT license". — [Godot licence page](https://godotengine.org/license/)
- The `stable` documentation is labelled "Godot Engine 4.8"; `master` is already 4.9-dev. Secondary sources date the 4.8 stable release to 10 December 2026. — [Godot docs: Large world coordinates](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html); [godot version.py](https://github.com/godotengine/godot/blob/master/version.py); [Phoronix: Godot 4.8](https://phoronix.com/news/Godot-4.8-Released)
- Large world coordinates: "This process requires recompiling the editor and all export template binaries you intend to use … add the `precision=double` SCons option"; binaries get a `.double` suffix and are set as custom export templates. — [Godot docs: Large world coordinates](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html)
- "Enabling large world coordinates comes with a performance and memory usage penalty"; "The shaders do not use double-precision floats for performance reasons, but an alternative solution is used to emulate double precision for rendering using single-precision floats"; "2D rendering currently doesn't benefit". — [Godot docs: Large world coordinates](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html)
- "Large world coordinates are typically required for 3D space or planetary-scale simulation games." — [Godot docs: Large world coordinates](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html)
- Godot 4.8 requires .NET 10 for C# projects (an example of toolchain churn between minor versions). — [Godot 4.8 release page](https://godotengine.org/releases/4.8/)

**Bevy and big_space**
- Bevy is dual-licensed MIT/Apache-2.0. Releases: 0.18 (13 Jan 2026), 0.19 (19 Jun 2026), 0.20 (8 Oct 2026). — [Bevy README](https://github.com/bevyengine/bevy); [Bevy news](https://bevy.org/news/); [Bevy 0.20](https://bevy.org/news/bevy-0-20/)
- `big_space` 0.13.0 (2026-10-07), `MIT OR Apache-2.0`, "A floating origin plugin for bevy"; its support table ends at Bevy 0.19 ↔ big_space 0.13, i.e. no listed release for Bevy 0.20 yet. — [big_space Cargo.toml](https://github.com/aevyrie/big_space/blob/main/Cargo.toml); [big_space README](https://github.com/aevyrie/big_space); [big_space CHANGELOG](https://github.com/aevyrie/big_space/blob/main/CHANGELOG.md)
- Each Bevy upgrade forces renames in dependants (0.19: `SceneRoot` → `WorldAssetRoot`, `shadows_enabled` → `shadow_maps_enabled`, etc.). — [big_space CHANGELOG](https://github.com/aevyrie/big_space/blob/main/CHANGELOG.md)

**Unreal Engine 5**
- Large World Coordinates "introduces support for double-precision data variant types in Unreal Engine 5 … providing a 64-bit double to your core data types"; the documentation page carries the banner "Learn to use this Beta feature, but use caution when shipping with it." — [Unreal docs: Large World Coordinates](https://dev.epicgames.com/documentation/en-us/unreal-engine/large-world-coordinates-in-unreal-engine-5)
- Unreal Engine 5.8 shipped in June 2026 and Epic called it "the last planned major Unreal Engine 5 release", with UE6 early access targeted for the end of 2027 (search summary of Epic's announcement). The LWC docs page I fetched is nevertheless labelled "Unreal Engine 5.9 Documentation". — [Epic: Unreal Engine 5.8 is now available](https://www.unrealengine.com/news/unreal-engine-5-8-is-now-available); conflicting label on [Unreal docs: Large World Coordinates](https://dev.epicgames.com/documentation/en-us/unreal-engine/large-world-coordinates-in-unreal-engine-5)
- Licence is Epic's proprietary EULA (source-available, not open source). Epic's FAQ says it is free for "students, educators, hobbyists, and most non-games companies making less than $1 million USD in annual gross revenue"; games owe a 5 % royalty above $1 million lifetime revenue per product (search summaries; the EULA page itself returned HTTP 403 to my client). — [Unreal Engine EULA](https://www.unrealengine.com/eula/unreal); [Unreal Engine FAQ](https://www.unrealengine.com/en-US/faq)
- Cesium publishes its Moon dataset "visualized in Cesium for Unreal", i.e. a Cesium plugin exists for Unreal. — [Cesium Moon](https://cesium.com/platform/cesium-ion/content/cesium-moon-terrain/)

**Unity**
- Proprietary licence. "The Financial Threshold for Unity Personal is $200,000 USD for the most recent twelve (12) month period … If your Total Finances exceed $200,000 USD you may not use Unity Personal at all". — [Unity Editor Software Terms](https://unity.com/legal/editor-terms-of-service/software)
- HDRP offers camera-relative rendering to render "distant GameObjects (with large world space coordinates) in a more robust and numerically stable way". — [Unity HDRP: Camera-relative rendering](https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.0/manual/Camera-Relative-Rendering.html)

### Inferences
- **Suitability for a data-heavy engineering UI (assessment).** Cortexa's interface is mostly panels, tables, trees, forms, plots, version diffs and a CAD workspace around a 3D view. HTML/React is the strongest toolkit for that and is what the brief already prefers; game-engine UI systems (Godot Control nodes are the best of the four) can do it but with far less ecosystem (no mature data-grid, charting or rich-text components).
- **Python back ends (assessment).** None of the four runs scientific Python in-process in shipped applications. All would talk to a local Python service over HTTP/WebSocket or pipes, exactly as a web front end does, so native engines give no integration advantage for SPICE, CAD or solver orchestration.
- **AI-written and AI-tested code (assessment).** A TypeScript/Three.js codebase can be built, unit-tested and screenshot-tested headlessly with standard tooling on any OS. Godot's double build means compiling the engine for each target OS and keeping custom templates in sync with every engine update; Bevy means long Rust compile cycles and frequent breaking migrations, with `big_space` lagging the engine; Unreal means C++/Blueprint assets that are largely binary and editor-driven, which an AI assistant cannot easily create or review as text; Unity is similar and proprietary.
- **Where a native engine would win.** Raw draw-call throughput, mature shadowing/global illumination, and (Unreal + Cesium for Unreal) a ready streamed-planet stack with very high visual quality. The brief says not to introduce Unreal without a clear technical advantage; visual ceiling alone does not outweigh the UI, licensing, toolchain and AI-maintainability costs for a personal project.
- Ranking for this project (assessment): web stack (Three.js) first; Godot double-precision build as the credible open-source fallback if browser GPU limits prove blocking; Bevy only for a developer who wants Rust; Unreal/Unity not recommended.

### Gaps
- I did not extract the "Limitations" and "Known incompatibilities" lists from the Godot page verbatim (a search summary says GDExtension binaries are incompatible between single- and double-precision builds and that multiplayer peers must use the same build type).
- I found no primary source confirming whether official double-precision Godot builds are distributed by anyone; the docs say you must compile.
- Unity's lack of engine-wide double-precision transforms is my understanding, not verified today.
- Whether `big_space` has an unreleased branch for Bevy 0.20 is unknown.
- Python scripting support in the Unreal editor and Godot GDExtension language bindings were not researched in depth.

---

## 7. Existing open-source solar-system software: OpenSpace, Celestia, Cosmographia (SPICE-enhanced), Stellarium, CosmoScout VR, NASA Eyes: licence, architecture, data pipeline, activity; reuse, embed or extend?

### Takeaway
None of these can be embedded as Cortexa's renderer: OpenSpace and CosmoScout VR are standalone C++/OpenGL applications without Apple Silicon support, Celestia's stable line dates from 2023 and is GPL, Cosmographia has been frozen since December 2022, Stellarium is a sky planetarium rather than a solar-system fly-through, and NASA Eyes publishes no source or licence that I could find. They are, however, the best source of proven designs and of asset/data definitions to borrow: OpenSpace (MIT) and CosmoScout VR (MIT) in particular.

### Cited Findings

**OpenSpace**
- Licence `MIT` (copyright 2014–2026). Latest release 0.22.1 (2026-11-05); 0.22.0 (2026-06-09); 0.21.4 (2026-05-01). — [OpenSpace LICENSE.md](https://github.com/OpenSpace/OpenSpace/blob/master/LICENSE.md); [OpenSpace version overview](https://docs.openspaceproject.com/latest/about/releases/index.html)
- "works on multiple operating systems (Windows and Linux)"; "requires support for OpenGL version 4.6"; "the Apple Silicon series of chips do not support OpenGL natively and Metal 2 does not support `double` precision accuracy"; builds need CMake 4.0+ and a C++23 compiler. — [OpenSpace README](https://github.com/OpenSpace/OpenSpace)
- Features: AMNH Digital Universe catalogue, "High-resolution planetary images for major objects in the solar system (Earth, Moon, Mars, Venus, …)", animated mission models, user-defined profiles, "Lua, JavaScript, and Python interfaces into the engine", dome/multi-projector output. The repository "does not contain any data". A separate web GUI repository exists. — [OpenSpace README](https://github.com/OpenSpace/OpenSpace)
- Funded/developed by Linköping University, AMNH and NASA-related programmes; published system and globe-rendering papers. — [OpenSpace README](https://github.com/OpenSpace/OpenSpace); [DOI 10.1109/TVCG.2019.2934259](https://doi.org/10.1109/TVCG.2019.2934259); [DOI 10.1109/TVCG.2017.2743958](https://doi.org/10.1109/TVCG.2017.2743958)

**Celestia**
- Licence GNU GPL "either version 2 of the License, or (at your option) any later version" (`GPL-2.0-or-later`); README copyright line "2001–2023". — [Celestia README](https://github.com/CelestiaProject/Celestia)
- Stable release 1.6.4, 5 November 2023; written in C++; runs on Windows, macOS, Linux, iOS, Android; 1.7.0 exists only as development/beta builds (the `master` CMake project version is 1.7.0). — [Wikipedia: Celestia](https://en.wikipedia.org/wiki/Celestia); [Celestia CMakeLists.txt](https://github.com/CelestiaProject/Celestia/blob/master/CMakeLists.txt)

**Cosmographia (SPICE-enhanced)**
- NAIF distributes "SPICE-enhanced Cosmographia Mission Visualization Tool, Version 4.2, Release Announcement — December 2022", with binaries for macOS, Windows and Linux; it visualises "planet ephemerides, sizes and shapes; spacecraft trajectories and orientations; and instrument fields-of-view and footprints" from SPICE kernels plus JSON catalogue files; "free to all persons, including commercial entities, subject to the license and disclaimer provisions"; "NAIF hasn't the resources" to author catalogues for users. — [NAIF: Cosmographia](https://naif.jpl.nasa.gov/naif/cosmographia.html)
- The original open-source project lists automatic texture downloading, run-time catalogue loading, shadows and reflections on models, realistic stars and atmospheres, TLE updates. — [Cosmographia README](https://github.com/claurel/cosmographia)

**Stellarium**
- "a free open source planetarium for your computer. It shows a realistic sky in 3D, just like what you see with the naked eye, binoculars or a telescope." Latest version 26.3; builds for Linux, macOS 11+ (universal) and Windows (x86_64 and ARM64), Qt6. Licence file is GNU GPL version 2. — [Stellarium README](https://github.com/Stellarium/stellarium); [stellarium.org](https://stellarium.org/); [Stellarium COPYING](https://github.com/Stellarium/stellarium/blob/master/COPYING)

**CosmoScout VR (DLR)**
- Licence `MIT`; "a modular virtual universe developed at the German Aerospace Center (DLR)". Latest tagged release v1.10.0 (2025-01-27); `main` carries unreleased work (new main menu, plugin manager, configurable BRDFs, CMake 4 compatibility). — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr); [CosmoScout VR changelog](https://github.com/cosmoscout/cosmoscout-vr/blob/main/docs/changelog.md)
- Architecture: C++ with nearly all dependencies as git submodules; plugin-based ("most functionality is loaded at run-time"); SPICE positioning; LOD planets streamed from Web Map Services; configurable Rayleigh/Mie atmospheres; rings; stars; HDR; user interface "Completely written in JavaScript with help of the Chromium Embedded Framework"; an HTTP control/capture API (`csp-web-api`). Runs on Linux and Windows; macOS is an unchecked box. — [CosmoScout VR README](https://github.com/cosmoscout/cosmoscout-vr)

**NASA Eyes on the Solar System**
- "NASA's Eyes is a suite of 3D visualization applications … The apps are all run inside a regular web browser"; it follows "over 150 NASA missions". Release notes are posted roughly monthly (e.g. October 2026 notes dated 2 Nov 2026). — [NASA Eyes](https://science.nasa.gov/eyes/); [NASA Eyes October 2026 release notes](https://science.nasa.gov/blogs/eyes/2026/11/02/nasas-eyes-software-october-release-notes/)

### Inferences
- **Reuse or embed?** No. Embedding a C++/OpenGL 4.6 application inside a web or Electron UI is not practical, OpenSpace and CosmoScout VR exclude Apple Silicon Macs (an OS the owner may have), and GPL code from Celestia or Stellarium would impose copyleft on anything that links it. A new renderer on Three.js is justified.
- **Use alongside?** OpenSpace is the nearest thing to Cortexa's Phase 1 vision and is worth installing as a visual and behavioural reference ("does our Earth–Moon view look as good and place bodies identically?") on Windows or Linux. CosmoScout VR's HTTP capture API could similarly produce reference images.
- **What to borrow.**
  - From OpenSpace (MIT): the asset files that enumerate which SPICE kernels, map-layer endpoints and textures define each body (this description of the asset files is from my prior knowledge of the project and was not re-verified today); the GlobeBrowsing design; ring and eclipse parameterisation.
  - From CosmoScout VR (MIT, papers): the eclipse-shadow method, the depth-buffer comparison, HDR/exposure and sub-pixel proxy handling, BRDF choices (Hapke for the Moon), WMS-based LOD body design, and the architecture precedent of a web-technology UI over a native renderer.
  - From Cosmographia/NAIF: the SPICE-kernel-plus-JSON-catalogue pattern for describing missions and bodies.
  - From Celestia: catalogue formats and add-on conventions as ideas only; copying its GPL data/code into Cortexa needs a licence decision even for a private project that is never distributed.
- NASA Eyes proves that a browser-based, WebGL-class renderer is sufficient for a credible whole-solar-system experience with real mission data, which supports the web-stack choice.

### Gaps
- NASA Eyes: I found no public source repository, engine name or licence; a search summary mentions an older Blend4Web-based version but nothing current. It cannot be assumed reusable.
- Celestia's own website was behind an anti-bot challenge, so release status comes from Wikipedia and the repository rather than the project site.
- The licence of the original Cosmographia source was not confirmed (no `LICENSE` file at the path I tried), and NAIF's licence text was not read.
- OpenSpace's macOS status beyond the README sentence, and the exact URLs/terms of its map-layer servers, were not verified. Stellarium's "or later" GPL clause was not verified.

---

## 8. GPU API availability as of December 2026 (WebGPU in Chrome/Edge on Windows, macOS, Linux; Safari/WKWebView; Firefox; WebView2; Electron; Tauri 2) and which desktop shell is most predictable

### Takeaway
WebGPU is on by default in Chromium on Windows and macOS (since 113) and, since 2026, on Linux for Intel Gen12+ (Chrome 144) and recent NVIDIA drivers under Wayland (Chrome 147), with other Linux GPUs still behind a flag; Safari has it from version 26; Firefox has it on Windows and Apple Silicon macOS but, as far as I can verify, not yet on Linux stable. Electron (bundled Chromium, identical on all three operating systems) gives the most predictable GPU behaviour; Tauri 2 uses three different system webviews and is weakest on Linux, where WebKitGTK has documented GPU problems and no evidence of WebGPU.

### Cited Findings

**Browser engines**
- Chromium (Chrome, Edge): WebGPU on "Mac, Windows (x86/x64), ChromeOS" since 113; Linux "Intel Gen12+: 144", "NVIDIA (driver 535.183.01+) Wayland: 147", "Others: Behind a flag" (`--enable-unsafe-webgpu --ozone-platform=x11 --use-angle=vulkan --enable-features=Vulkan,VulkanFromANGLE`); Windows ARM64 behind a flag. — [gpuweb wiki: Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- Chrome 144: "The Chrome team is carefully rolling out WebGPU for Linux, starting with support for Intel Gen12+ GPUs but with a tentative plan to expand it to more devices (AMD, NVIDIA). This implementation uses an architecture where WebGPU uses Vulkan and the rest of Chromium stays on OpenGL". Chrome 147–148: "support is expanding to include modern NVIDIA drivers (2024-05) on Wayland". — [Chrome: New in WebGPU 144](https://developer.chrome.com/blog/new-in-webgpu-144); [Chrome: New in WebGPU 147–148](https://developer.chrome.com/blog/new-in-webgpu-147-148)
- Firefox: Windows since 141; macOS Apple Silicon since 145 (macOS 26+) and 147 (all macOS versions); Intel Macs and Linux "Enabled by default in Nightly, but not Stable/Beta. Mozilla expects to ship on Linux in 2026." — [gpuweb wiki: Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- I read the Firefox x.0 release notes for 148 through 162 and the 163 beta notes: only 148 mentions WebGPU (service-worker support); none announces WebGPU on Linux. — [Firefox 162 release notes](https://www.firefox.com/en-US/firefox/162.0/releasenotes/); [Firefox 148 release notes](https://www.firefox.com/en-US/firefox/148.0/releasenotes/)
- Safari: "In macOS Tahoe 26, iOS 26, iPadOS 26, and visionOS 26, WebGPU is supported and enabled by default." — [gpuweb wiki: Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- caniuse lists Chrome and Edge 113–159 as "Supported", Safari 26.0–27.x as "Partial support", Firefox 141–165 as "Disabled by default" (one status per browser, not per operating system), and 86.74 % global usage with full support. — [caniuse: WebGPU](https://caniuse.com/webgpu)

**Desktop shells**
- Electron: latest stable 45.8.2 (2026-12-18), `MIT`; 46.0.0-beta.7 published 2026-12-22. The 45-x-y branch pins Chromium `156.0.8078.159`. "Electron targets Chromium even-number versions, releasing every 8 weeks". — [npm registry: electron](https://registry.npmjs.org/electron); [Electron 45-x-y DEPS](https://github.com/electron/electron/blob/45-x-y/DEPS); [Electron release timelines](https://www.electronjs.org/docs/latest/tutorial/electron-timelines)
- Tauri: `@tauri-apps/api` 2.13.0 (2026-11-28) and `@tauri-apps/cli` 2.13.1 (2026-12-12), `Apache-2.0 OR MIT`; a 3.0.0-alpha line exists. — [npm: @tauri-apps/api](https://registry.npmjs.org/@tauri-apps/api); [npm: @tauri-apps/cli](https://registry.npmjs.org/@tauri-apps/cli)
- "Tauri uses WebView2 which is based on Microsoft Edge and therefore Chromium. WebView2 can update itself"; "Tauri uses WebKit on macOS (through WKWebView) and Linux (through webkit2gtk)"; on Linux "it is very hard to compile accurate information about WebKitGTK on the various distros". — [Tauri: Webview Versions](https://v2.tauri.app/reference/webview-versions/)
- Tauri's own Linux guidance (updated 25 Nov 2026): "On some setups, most often NVIDIA GPUs, WebKitGTK and the graphics driver disagree and you get anything from a blank window to subtle rendering problems"; "WebGL2 context creation succeeds even when the result is backed by a software rasterizer or a slow presentation path"; "WebKitGTK masks the WebGL renderer string … reports Apple GPU on every Linux machine"; "If your app has a WebGL rendering path, give it a non WebGL fallback on Linux". — [Tauri: Linux Graphics Issues](https://v2.tauri.app/develop/debug/linux-graphics/)
- WebKitGTK and WebGPU: the WebKitGTK news page contains no mention of WebGPU; a 2023 WebKit bug records that WebGPU was unsupported in GTK builds (`navigator.gpu` null), and a January 2026 WebKit bug "Enable WebGPU in OpenSource builds" was committed (the last two are search summaries). — [WebKitGTK news](https://webkitgtk.org/news.html); [WebKit bug 257694](https://bugs.webkit.org/show_bug.cgi?id=257694); [WebKit bug 306223](https://bugs.webkit.org/show_bug.cgi?id=306223)
- WKWebView: an Apple Developer Forums thread reports WebGPU working in Safari but not in WKWebView before it was enabled by default; a WebKit contributor replied it "will work when it's enabled by default" (search summary; thread predates macOS 26). — [Apple Developer Forums thread 770862](https://developer.apple.com/forums/thread/770862)
- A 2023 Tauri maintainer comment said the WebGPU flag was then "only available in the non-stable webview2 channels" (search summary; predates current WebView2). — [Tauri issue 6381](https://github.com/tauri-apps/tauri/issues/6381)

**Operating-system summary (from the sources above)**

| | Windows 11 | macOS (Apple Silicon) | Linux |
|---|---|---|---|
| Chromium / Electron | WebGPU default since 113 | WebGPU default since 113 | Default only for Intel Gen12+ (144) and NVIDIA ≥535.183.01 on Wayland (147); otherwise behind flags |
| System webview (Tauri) | WebView2 (Chromium, self-updating) | WKWebView (WebKit; WebGPU in Safari 26+) | WebKitGTK; no evidence of WebGPU; documented GPU/driver problems |
| Firefox | Default since 141 | Default since 145/147 | Nightly only (as far as verified) |

Sources for the table: [gpuweb wiki](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status); [Tauri: Webview Versions](https://v2.tauri.app/reference/webview-versions/); [Tauri: Linux Graphics Issues](https://v2.tauri.app/develop/debug/linux-graphics/).

### Inferences
- **Most predictable shell: Electron.** It ships one known Chromium build on Windows, macOS and Linux, so the WebGPU/WebGL2 feature set, shader compiler and bug set are the same build everywhere and change only when Cortexa upgrades Electron. Tauri would mean three engines (Chromium, WebKit, WebKitGTK), two of which lag on WebGPU and one of which (WebKitGTK) can silently fall back to software rendering. For a GPU-critical application built and tested by an AI assistant that cannot see the owner's screen, eliminating engine variance is worth Electron's larger download and memory footprint.
- **WebView2 on Windows** should behave like Edge and therefore have WebGPU, but I have no direct source; if Tauri were ever reconsidered for Windows only, test `navigator.gpu` first.
- **Linux remains the weak platform even with Electron.** AMD GPUs and NVIDIA under X11 are still behind Chromium flags as of the sources read; Electron lets the application pass Chromium switches at start-up (documented at [Electron command-line switches](https://www.electronjs.org/docs/latest/api/command-line-switches), not re-read today), but the safe design is: try WebGPU, fall back to the WebGL2 backend automatically, and show the active backend in a diagnostics panel.
- **Electron's Chromium lags Chrome by a few versions** (Electron 45 pins Chromium 156, while caniuse's newest listed shipping Chrome is 159), which is harmless here because the Linux WebGPU rollouts cited landed in 144 and 147.
- Because the owner's OS is unknown, the rendering code must be validated on both backends (WebGPU and WebGL2) from the first prototype.

### Gaps
- Whether Firefox shipped WebGPU on Linux in a point release, or under a staged rollout not mentioned in x.0 release notes, is unverified; the gpuweb wiki may also be stale (a search summary says it was last edited 28 May 2026).
- No current primary source was found for WebGPU in WebView2 or in WKWebView on macOS 26+, nor for WebKitGTK's WebGPU status in its 2026 stable releases.
- The exact Chromium version bundled with Electron 46 was not checked.
- Chromium's behaviour on hybrid-GPU laptops (integrated versus discrete adapter selection) was not researched; three.js exposes `powerPreference`, but its effect per OS is unverified.

---

## 9. Recommendation: main renderer, whether Three.js and CesiumJS are both needed, and the principal technical risks

### Takeaway
Use **Three.js as the single main renderer**, with **NASA-AMMOS 3DTilesRendererJS** for streamed planetary surfaces on per-body ellipsoids, inside an **Electron** shell; write custom shading in **TSL** and target `WebGPURenderer` with its WebGL2 backend as the mandatory fallback, subject to a short Phase 0 verification spike. **CesiumJS is not needed** as a runtime: keep only Cesium's open formats (3D Tiles, quantized-mesh) and, optionally, Cesium ion's Moon/Mars tilesets as an online data source.

### Cited Findings
- Only Three.js + 3DTilesRendererJS supports several streamed globes on arbitrary ellipsoids in one scene (shared caches across multiple `TilesRenderer` instances; Moon and Mars examples), whereas a CesiumJS `Scene` has one globe and one ellipsoid. — [3DTilesRendererJS USAGE.md](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/USAGE.md); [CesiumJS Scene.js](https://github.com/CesiumGS/cesium/blob/main/packages/engine/Source/Scene/Scene.js)
- Three.js's maintainers direct new work to `WebGPURenderer`/TSL, keep a WebGL2 fallback, and still call the renderer experimental. — [three.js manual: WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html)
- CesiumJS is WebGL-only with WebGPU only on a "longer term" exploration list, and its Three.js integration is two layered canvases. — [Cesium roadmap blog](https://cesium.com/blog/2025/06/23/cesium-roadmap-for-bridging-the-built-and-natural-environment/); [Cesium blog: Integrating Cesium with Three.js](https://cesium.com/blog/2017/10/23/integrating-cesium-with-threejs/)
- Cesium Moon and Mars tilesets are consumable from Three.js through `CesiumIonAuthPlugin`, under the free Community tier's "Personal and non-commercial use" terms and quotas. — [example/three/ionLunar.js](https://github.com/NASA-AMMOS/3DTilesRendererJS/blob/master/example/three/ionLunar.js); [Cesium ion pricing](https://cesium.com/platform/cesium-ion/pricing/)
- The atmosphere library's WebGL path is Earth-only and slated for archiving; its WebGPU path is parameterised but the project has been quiet since May 2026. — [three-atmosphere README](https://github.com/takram-design-engineering/three-geospatial/tree/main/packages/atmosphere); [three-geospatial README](https://github.com/takram-design-engineering/three-geospatial); [three-geospatial commits](https://github.com/takram-design-engineering/three-geospatial/commits/main/)
- Electron bundles a single Chromium on all three operating systems; Tauri's Linux webview has documented GPU problems. — [Electron 45-x-y DEPS](https://github.com/electron/electron/blob/45-x-y/DEPS); [Tauri: Linux Graphics Issues](https://v2.tauri.app/develop/debug/linux-graphics/)

### Inferences

**Recommended rendering stack (all free and open source)**

| Layer | Choice | Licence | Why | Fallback if it fails |
|---|---|---|---|---|
| Renderer | Three.js r18x, `WebGPURenderer`, TSL materials, WebGL2 backend fallback | MIT | Only web renderer with multi-body tile streaming, both depth strategies, CPU 64-bit model-view, and a forward path | `WebGLRenderer` with Three.js pinned ≤ r187 |
| Planet surfaces | `3d-tiles-renderer` 0.5.x (one `TilesRenderer` per body, shared LRU cache) | Apache-2.0 | Ellipsoids, overlays, quantized-mesh/Terrain-RGB, Moon/Mars proven | Own cube-sphere CDLOD quadtree in TSL |
| Atmosphere | Behind a Cortexa interface: `@takram/three-atmosphere` for Earth first; own Hillaire-style TSL model for other bodies | MIT | Best available; physically based; replaceable | Fork/vendor takram at a pinned commit |
| Precision | Application "universe graph" in doubles; per-body frames; render origin re-based to the nearest frame each frame; `highPrecision` on | n/a | Established practice (Cesium, OpenSpace, Godot) | none (required) |
| Depth | Scale-split passes (far/space, near/local); reversed-Z in the near pass; logarithmic where `EXT_clip_control` is missing | n/a | Covers 1 m to 1e13 m without one impossible depth range | Three-frustum scheme as in early Cesium |
| Rings, eclipses | Analytic per-fragment TSL functions | n/a | Exact for spheres and discs; no shadow-map resolution limits | none |
| Shell | Electron (current stable) | MIT | Same GPU stack on Windows, macOS, Linux | Run in desktop Chrome/Edge against the local server |

**Are Three.js and CesiumJS both needed?** No. Running both doubles the runtime, splits the camera and depth buffer across two canvases, and still leaves CesiumJS limited to one body. Everything Cortexa needs from the Cesium ecosystem is a file format or a hosted dataset, and both are reachable from Three.js. The brief's phrase "CesiumJS where appropriate" resolves to "nowhere at runtime; its formats everywhere".

**Why not start on `WebGLRenderer`?** It is the lower-risk choice for 2027 alone, and it is the documented fallback. But new Three.js features, the atmosphere library's future, and the removal of legacy WebGL passes all point one way, and code written as `ShaderMaterial`/`EffectComposer` would have to be rewritten later. Writing in TSL from day one keeps both backends available. This is a judgement call that the Phase 0 spike should confirm or overturn.

**Phase 0 verification spike (must pass before the renderer decision is frozen)**
1. One 3DTilesRendererJS globe with an XYZ imagery overlay and quantized-mesh terrain renders correctly under `WebGPURenderer` on both the WebGPU and the forced WebGL2 backend.
2. Two bodies (Earth and Moon) in one scene at true scale and distance, camera flying surface → orbit → other body, with no visible jitter at 1 m from a surface object and no depth artefacts.
3. Reversed-Z near pass plus far pass works on both backends; fall back to logarithmic depth where needed.
4. `@takram/three-atmosphere/webgpu` runs with the pinned Three.js version, or the pin/fork needed is identified.
5. The same build runs in Electron on the owner's actual OS and GPU, and reports which backend is active.

**Principal technical risks**
1. **`WebGPURenderer` is officially experimental** and its API still changes release to release (r183, r187, r188). Mitigation: pin exact versions, upgrade deliberately in small steps, keep the WebGL2 backend continuously tested, and record the fallback to `WebGLRenderer` in the decision register.
2. **Dependency version skew.** `postprocessing` excludes r188; takram's WebGPU docs use an API removed in r187; `3d-tiles-renderer` deprecates APIs in most releases. Mitigation: a tested compatibility matrix in the repository and lock-file discipline; no caret ranges for rendering packages.
3. **Atmosphere dependency may be dormant** and is Earth-centric. Mitigation: provider interface, vendored fork option, and budget for an in-house Hillaire implementation for Mars and other bodies; label procedural clouds as non-measured.
4. **3DTilesRendererJS under `WebGPURenderer` is unverified** for overlay compositing and GPU-displaced terrain. Mitigation: spike item 1; fallback to `WebGLRenderer` or to quantized-mesh only.
5. **Linux GPU variance.** WebGPU is default only for some Intel/NVIDIA configurations in Chromium; WebGL2 fallback is essential. If the owner uses Linux with AMD or X11, expect the WebGL2 path to be the primary one.
6. **Browser GPU memory and texture limits.** WebGPU's default 8192 texture limit must be raised explicitly; cache caps in 3DTilesRendererJS are hard limits that stop refinement. Mitigation: request `requiredLimits` from the adapter, set per-body byte budgets, prefer tiled and compressed textures over monolithic maps, expose a quality setting.
7. **Depth and precision across 13 orders of magnitude** is application code that no library provides end to end; errors show up as jitter and z-fighting only at certain scales. Mitigation: automated screenshot tests at fixed camera states spanning all six navigation scales named in the brief.
8. **Data licensing and offline use.** Cesium ion content is account-gated, quota-limited and non-commercial on the free tier, and offline caching rights are unverified; a local, self-tiled dataset path must exist for every body so the project never depends on one provider (a brief requirement).
9. **Visual ceiling versus native engines.** A web renderer will not match Unreal's lighting out of the box. The brief ranks scientific integrity above effects, so this is accepted; the Godot double-precision build is the recorded escape route if web GPU limits ever prove blocking.
10. **AI-built verification gap.** The developing assistant cannot see the owner's display. Mitigation: headless rendering tests in CI-like scripts, a built-in diagnostics/"renderer report" panel, and reference comparisons against OpenSpace screenshots for the same date and viewpoint.

**Differences by operating system**
- Windows 11: best case. Chromium WebGPU by default; near-universal 16K texture support in survey data.
- macOS (Apple Silicon): Chromium WebGPU by default in Electron; OpenSpace/CosmoScout VR are not available as references on this platform.
- Linux: plan for WebGL2 as the common path; WebGPU only on listed GPU/driver/compositor combinations; avoid Tauri/WebKitGTK entirely.

### Gaps
- No performance measurements exist for this stack on consumer hardware; frame-rate and memory budgets must be measured in the Phase 0 spike on the owner's machine, not estimated.
- The owner's operating system and GPU are unknown, so the WebGPU-first versus WebGL2-first default cannot be finalised.
- Babylon.js 9 (Apache-2.0; documented geospatial camera, large-world rendering and 3D Tiles loading through the same NASA library) is a credible alternative web engine that I did not evaluate in depth; it should be recorded in the decision register as "considered, not selected: smaller planetary/atmosphere ecosystem than Three.js, not verified".
- Cesium ion Terms of Service, Cesium ion content caching rules, and star-catalogue licences were not read and need the data-catalogue researcher's confirmation.
