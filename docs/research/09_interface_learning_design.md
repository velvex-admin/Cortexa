# Interface patterns, front-end interface libraries and learning-design evidence for Cortexa (state as of 22 December 2026)

**How to read these notes.** "Cited Findings" are facts read from the linked source during this session. Items marked **‡** come from a search-engine result summary only; the page itself was not opened, so wording and numbers must be re-checked before they are quoted. "Inferences" are my own design reasoning and are not established facts. All npm figures (version, publish date, licence string, dependency list, deprecation notice) were read from the npm registry API (`https://registry.npmjs.org/<package>`) on 22 December 2026; licence changes were found by walking each package's full version history in the same API. GitHub repository pages and the GitHub API were not reachable from this session (access is limited to the project's own repository), so the "archived" flag of a repository could not be read directly; release recency on npm is used as the maintenance signal instead.

---

## 1. Reference products and what to learn from each

### Takeaway
The strongest transferable patterns are: a single "focus object" camera model with distance-scaled speed (OpenSpace), a time bar that can be minimised (NASA Eyes), a named-version / branch / visual-compare history (Onshape), a set-up tree whose nodes show completion status (SimScale), a three-tree split of "things I have / what happens / what came out" (GMAT), and an explicit, readable "limitations and approximations" statement next to results (NASA Ames Trajectory Browser). The recurring weaknesses are expert-only configuration (scripts, dense property lists), many competing navigation conventions, and visuals that look authoritative without saying what is measured and what is modelled.

### Cited Findings

**NASA Eyes on the Solar System (browser application, NASA/JPL)**
- NASA describes Eyes as software that "turns your browser into a spacecraft to explore hundreds of planets, moons, and over 170 real NASA missions and their data in … interactive 3D". — [NASA Eyes blog header](https://science.nasa.gov/blogs/eyes/2026/07/01/nasas-eyes-software-june-release-notes/)
- The 30 June 2026 release added a full Cassini trajectory view (cumulative orbit lines 2004–2017) and embed options that remove or minimise the time controls, show all minor moons, or show the heliosphere — i.e. the time bar and optional object classes are treated as switchable interface layers. — [NASA Eyes June 2026 release notes](https://science.nasa.gov/blogs/eyes/2026/07/01/nasas-eyes-software-june-release-notes/)
- Eyes on Exoplanets (11 June 2026) replaced its welcome screen with a quick overview plus a link to a video tutorial, and gave every one of 4,716 stars its own description panel. — [NASA Eyes June 2026 release notes](https://science.nasa.gov/blogs/eyes/2026/07/01/nasas-eyes-software-june-release-notes/)
- The Mars Relay Network view shows "predicted versus actual data transmission values, which are not always the same number" — a shipped precedent for presenting predicted and observed values side by side. — [NASA Eyes June 2026 release notes](https://science.nasa.gov/blogs/eyes/2026/07/01/nasas-eyes-software-june-release-notes/)
- ‡ Navigation is by left-button drag and scroll wheel, keyboard alternatives or on-screen controls; right-click menus measure the distance between two objects and track how it changes over time. — [PC Gamer coverage](https://pcgamer.com/nasas-3d-space-exploration-tool-eyes-on-the-solar-system-now-works-in-browser)
- ‡ The original release let users fast-forward or rewind time across 1950–2050. — [JPL news release, 2011](https://www.jpl.nasa.gov/news/nasa-gives-public-new-internet-tool-to-explore-the-solar-system/)
- The OpenSpace authors note that the Eyes executables are "non-extensible applications". — [Bock et al., OpenSpace: A System for Astrographics (IEEE TVCG 2020, author copy)](https://par.nsf.gov/servlets/purl/10200184)

**OpenSpace (open-source astrovisualisation, AMNH / Linköping / NYU / Utah)**
- Scope: "from the millimeter scale showing instruments on spacecrafts to billions of light years"; developed through "an iterative participatory design process" with planetarium presenters and scientists. — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184)
- Navigation: "the user designates an arbitrary scene graph node as the Focus Node, which results in all interactions being performed relative to that node"; interactions are orbit, translation along the camera–focus line, roll, and a local pan rotation; optional "friction" slows the camera "over a period of a few seconds if no continuous interaction is performed". — [Bock et al. 2020, §4.2.4](https://par.nsf.gov/servlets/purl/10200184)
- "All interaction components are automatically scaled exponentially by the distance from the camera to the focus node… when navigating the surface of a planetary body, the user expects the camera to move in the velocity ranges of meters per second, whereas [for galaxy surveys] million light-years per second." The camera follows the focus node, and co-rotates with it below a user-defined distance threshold so the user can "place the camera on the surface of a planetary body and see the movements of other objects when playing back time". — [Bock et al. 2020, §4.2.4](https://par.nsf.gov/servlets/purl/10200184)
- Time: one unified simulation time; "Delta Time determines the speed at which time advances" (simulation time per wall-clock time) and the user changes it interactively "to inspect events that occur at different timescales". — [Bock et al. 2020, §4.2.4](https://par.nsf.gov/servlets/purl/10200184)
- Interface: the GUI is a web page built with React and Redux, rendered through the Chromium Embedded Framework and connected by WebSocket; it can be moved to another device (tablet, phone) so the interface does not "clutter the view". The project migrated from a native immediate-mode GUI to this web GUI for flexibility. — [Bock et al. 2020, §4.2.5](https://par.nsf.gov/servlets/purl/10200184)
- Weakness acknowledged by the authors: configuration is Lua script, so "it [is] impossible to validate configurations before executing them", and declarative-style scripts are harder for people who "do not have experience using a programming language". — [Bock et al. 2020, §4.2.2](https://par.nsf.gov/servlets/purl/10200184)
- Session provenance: the system "records the camera position and orientation as well as the current time and delta time each frame" plus every executed script, so a session can be replayed, paused, interacted with and resumed. — [Bock et al. 2020, §4.4](https://par.nsf.gov/servlets/purl/10200184)
- Current documentation lists a Navigation Panel, Time Panel, Keybinds Panel and Profile Editor, "Automatic Flight Paths", "Idle Motion", and input by "touch screens, game controllers (such as Xbox controllers), and SpaceMouse devices". — [OpenSpace documentation: Navigation](https://docs.openspaceproject.com/latest/using-openspace/navigation/index.html)

**Celestia, Cosmographia, Stellarium, SpaceEngine, Universe Sandbox**
- Celestia is described in the OpenSpace paper as an open-source "interactive visualization system showing the solar system and objects in the universe" with virtual texturing. — [Bock et al. 2020, related work](https://par.nsf.gov/servlets/purl/10200184)
- NAIF's SPICE-enhanced Cosmographia page still announces Version 4.2 with a "Release Announcement — December 2022"; no newer release is listed. — [NAIF Cosmographia](https://naif.jpl.nasa.gov/naif/cosmographia.html)
- Stellarium's latest version is 26.3, with a browser edition ("Stellarium Web"); its feature tour relies on single-key toggles for overlays ("Press N to bring up the nebula labels") and a "View window" for intensity settings. — [stellarium.org](https://stellarium.org/)
- SpaceEngine's manual includes a "Flight School" section and exposes level-of-detail and "Landscape loading speed" as user settings, with stated performance impact per option. — [SpaceEngine user manual](https://spaceengine.org/manual/user-manual/)
- Universe Sandbox describes itself as "a physics-based space simulator" that "merges gravity, climate, collision, and material interactions"; it is sold as a Steam Early Access title for Windows and macOS. — [universesandbox.com](https://universesandbox.com/)

**Kerbal Space Program (KSP), Juno: New Origins, Children of a Dead Earth**
- ‡ KSP 1.6 ("To Vee or not To Vee") added "Delta-v per Stage and Delta-v Tool App": delta-v and related figures per stage and for the whole vessel, visible while building and in flight. — [KSP 1.6 announcement](https://kerbalspaceprogram.com/news/1-6-to-vee-or-not-to-vee-is-now-available)
- ‡ Before 1.6, players relied on community add-ons (for example Kerbal Engineer Redux) for delta-v readouts and argued at length for a built-in one. — [KSP forum thread "Should KSP have a delta-v readout"](https://forum.kerbalspaceprogram.com/topic/70330-should-ksp-have-a-delta-v-readout/page/27)
- In a first-year engineering course using KSP, "No groups were successful from their first launch and all had to make improvements"; the instructors saw rapid iteration as the feature "the game was able to uniquely demonstrate". Students left to "discover the orbital mechanics through free exploration… began to express difficulty", and a second group given early instruction "seemed to have a better experience". — [Ranalli & Ritzko, IEEE Frontiers in Education 2013 (author preprint)](https://jranalli.github.io/preprints/Ranalli2013FIE.pdf)
- Juno: New Origins' maker offers its games free to verified educators for school-owned devices. — [simplerockets.com Education](https://www.simplerockets.com/Education)
- Children of a Dead Earth's developer blog presents the product as built on modelled engineering quantities (radiation types, delta-v, optics resolution at range) explained in long technical articles. — [Children of a Dead Earth developer blog](https://childrenofadeadearth.wordpress.com/)

**Onshape and FreeCAD 1.x**
- Onshape's "Versions and history" panel creates named, view-only versions, branches a version into a new workspace, compares any two history entries, merges, and restores an earlier point; creating a version asks for a name and description. — [Onshape help: Versions and History](https://cad.onshape.com/help/Content/Document/versions_and_history.htm)
- Onshape Compare shows a feature list for each side and "a visual representation of the differences… with a slider bar to show more or less of each history point", colour-coded blue (base) and red (target); list icons mark identical, changed, missing and moved features. — [Onshape help: Comparing](https://cad.onshape.com/help/Content/Document/compare.htm)
- FreeCAD 1.1 was released on 24 March 2026. Interface changes include three-point lighting, a search bar in Preferences, a Theme Editor, a "Clarify Selection" tool (temporary transparency plus a pick-list of nearby faces, edges and vertices), and an overhauled Transform tool that "allows for precise inputs besides dragging in the 3D view". — [FreeCAD 1.1 release notes (documentation mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_1.1.html)
- FreeCAD ships many mouse-navigation styles (CAD — the default — Blender, Gesture, Maya-Gesture, OpenCascade, OpenInventor, OpenSCAD, Revit, Siemens NX, SolidWorks, TinkerCAD, Touchpad); "the selected style is used for all workbenches". — [FreeCAD: Mouse navigation (documentation mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Mouse_navigation.html)

**GMAT and the NASA Ames Trajectory Browser**
- ‡ GMAT's desktop interface is organised as a Resources tree (configured objects), a Mission tree (the command sequence), an Output tree (reports and plots, filled after a run), a Command Summary and a Script Editor. — [GMAT documentation: Tour of GMAT](https://documentation.help/GMAT/TourOfGmat.html)
- The Trajectory Browser provides "a search engine, a visualizer and mission summaries for designing trajectories to planets and small-bodies". — [NASA Ames Trajectory Browser](https://trajbrowser.arc.nasa.gov/)
- Its user guide classifies missions in a small matrix (one-way or round-trip × flyby or rendezvous) and carries a "Limitations and approximations" section listing ephemeris uncertainty, ephemeris fidelity and the restricted set of trajectory configurations in the database. — [Trajectory Browser user guide](https://trajbrowser.arc.nasa.gov/user_guide.php)

**SimScale, PrePoMax, FreeCAD FEM**
- SimScale: choosing an analysis type generates "a simulation tree… showing the steps necessary for that particular simulation setup"; each step carries a status icon (for example a "Complete state" for steps such as Geometry, Numerics and Simulation control that need no further input, and an "Optional state"). — [SimScale documentation: Simulation Setup](https://www.simscale.com/docs/simulation-setup/)
- ‡ SimScale tells users to work "through the simulation tree from top to bottom"; a run can start only when every node shows a green check mark. — [SimScale documentation](https://www.simscale.com/docs/content/simulation.html)
- PrePoMax is "an open-source pre and post-processor for the Calculix FEM solver based on a modern user interface"; it imports CAD through Open Cascade, meshes with Netgen or Gmsh, and shows results as "3D scalar fields with animations" and 2D history plots. — [prepomax.fs.um.si](https://prepomax.fs.um.si/)
- FreeCAD's FEM workbench frames the workflow as preprocessing (analysis features, mesh) → solving with an external solver → postprocessing, and warns that "the amount of manual setup will depend on the operating system". FreeCAD 1.1 added animation of FEM results. — [FreeCAD: FEM Workbench (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/FEM_Workbench.html); [FreeCAD 1.1 release notes](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_1.1.html)

### Inferences
- **Borrow the interaction model, not the content.** A focus-object camera (everything is relative to what is selected), speed proportional to distance, and a co-rotation threshold near a surface give one consistent navigation rule from the whole system down to a rover-sized object. This is a general technique described in a published paper, not a product design.
- **Web-technology interfaces are a proven fit for this class of tool**: OpenSpace deliberately moved its interface to React over a WebSocket and decoupled it from the renderer. That supports the React/TypeScript working assumption and a clean separation between the 3D viewport and the panels.
- **What to avoid from the visualisation tools**: script-only configuration (OpenSpace), long flat property lists, and one-key toggles that are invisible until memorised (Stellarium). A non-expert needs every layer to be discoverable in a panel, with keys as accelerators only.
- **What to avoid from the games**: KSP shipped for years without the one number (delta-v) that makes staging understandable, and players filled the gap with add-ons. For Cortexa the derived engineering quantities (delta-v per stage, thrust-to-weight, mass budget) should be first-class, always-visible read-outs with their formula one click away.
- **Onshape's history model maps directly onto the brief's §8–§9**: immutable named versions, a workspace as the only editable thing, branch instead of overwrite, and a graphical compare with a slider.
- **The SimScale tree plus GMAT's three trees suggest Cortexa's laboratory layout**: left = "what I have" (assets, environment, materials), centre = viewport, right = "set-up checklist" with status, bottom = "what came out" (runs, plots).
- **The Trajectory Browser's limitations page is the tone to copy**: plain statements of what is approximated, placed beside the tool, not buried.
- **Information density**: Eyes and Universe Sandbox keep the scene nearly full-screen and attach information to the selected object; FreeCAD, GMAT and PrePoMax surround a small viewport with permanent trees and toolbars. Cortexa should default to the former in exploration and move toward the latter only inside the workshop and laboratory.

### Gaps
- I did not operate any of these products in this session; descriptions come from documentation, release notes and one research paper. Onboarding flows of SpaceEngine, Universe Sandbox, Celestia, Juno: New Origins and Children of a Dead Earth are not documented in the pages I could read.
- KSP's manoeuvre-node and map-view interaction details could not be read (the KSP wiki returned a bot-check page). Only the 1.6 delta-v feature is sourced, and only via search summary.
- No published design write-up was found for NASA Eyes' interface decisions.
- Onshape's Part Studio feature list and "rollback bar" help page could not be located at the URL tried; only versions, branching and compare are sourced.

---

## 2. Navigation across scales

### Takeaway
Use one object-relative camera whose speed scales with distance to the focused object, move between scale levels with animated "fly-to" transitions that zoom out, travel and zoom in, and keep the user oriented with an always-visible location breadcrumb, a small overview inset, a scale indicator and a time bar that states the rate in plain units. Published work supports each element separately; no study was found that evaluates the combination for a solar-system application.

### Cited Findings
- Shneiderman's "Visual Information-Seeking Mantra" is "overview first, zoom and filter, then details on demand", with seven tasks: overview, zoom, filter, details-on-demand, relate, history, extract. ‡ — [Shneiderman 1996, "The Eyes Have It" (seminar abstract)](https://hci.stanford.edu/seminar/abstracts/97-98/980220-shneiderman.html)
- ‡ Cockburn, Karlson and Bederson classify multi-scale interfaces as overview+detail (spatial separation of views), zooming (temporal separation), focus+context (both in one view) and cue-based techniques, and give guidelines for each. — [Cockburn et al., ACM Computing Surveys 2008 (Microsoft Research copy)](https://www.microsoft.com/en-us/research/wp-content/uploads/2008/01/cockburn-ComputingSurveys09.pdf)
- ‡ van Wijk and Nuij derive an "optimal" (smooth and efficient) camera path for combined zooming and panning from a model of perceived velocity; D3's `interpolateZoom` and Mapbox's `flyTo` implement it. A 2018 follow-up notes the original path is not smooth at its start and end and suits interruption poorly. — [D3 documentation: zoom interpolation](https://d3js.org/d3-interpolate/zoom); [Reach & North, "Smooth, Efficient, and Interruptible Zooming and Panning"](https://arxiv.org/pdf/1801.09358)
- OpenSpace scales every camera interaction "exponentially by the distance from the camera to the focus node" and lets the user change the factor to tune sensitivity. — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184)
- OpenSpace documents "Automatic Flight Paths" to targets and an "Idle Motion" mode. — [OpenSpace documentation: Navigation](https://docs.openspaceproject.com/latest/using-openspace/navigation/index.html)
- OpenSpace exposes one simulation clock and a user-adjustable rate so that "seconds in the case of rover motions on Mars, or tens of thousands of years in the case of stellar movement" can both be inspected. — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184)
- NASA Eyes lets the time controls be minimised or removed in embedded views. — [NASA Eyes June 2026 release notes](https://science.nasa.gov/blogs/eyes/2026/07/01/nasas-eyes-software-june-release-notes/)
- CesiumJS's camera controller has explicit minimum and maximum zoom distances and collision detection that stops the camera passing through terrain or 3D tiles. — [CesiumJS ScreenSpaceCameraController](https://cesium.com/learn/cesiumjs/ref-doc/ScreenSpaceCameraController.html)
- The `camera-controls` library for Three.js supports smooth programmatic transitions, distance limits, "infinity dolly", boundaries, and distinguishes dolly (moving the camera) from zoom (changing the lens). — [camera-controls README](https://unpkg.com/camera-controls@3.1.2/README.md)
- Nielsen's heuristics include "Visibility of System Status" and "Recognition Rather than Recall". — [NN/g: 10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- After a delay of more than 10 seconds, "assume that users will need to reorient themselves when they return". — [NN/g: Response Times](https://www.nngroup.com/articles/response-times-3-important-limits/)

### Inferences
- **Location breadcrumb (always visible, top-left):** `Solar System › Earth system › Moon › Shackleton rim (89.9° S) › Lander v0.3`. Each segment is clickable (fly up to that level) and opens a sibling list (other moons, other sites). This is "recognition rather than recall" applied to the six scale levels in the brief.
- **Search-and-fly-to through the command palette:** typing a body, a named surface feature, a saved place, a project or an asset flies there. One entry point for the whole world reduces the need for menus.
- **Places (bookmarks):** a saved place should store camera pose relative to its focus object, simulation time, time rate and the active layer set, so returning restores the whole view, not only the position. This mirrors OpenSpace's recorded session state.
- **Overview inset:** a small schematic of the current parent system (not to scale, labelled as such) with a "you are here" marker; it collapses to an icon. This is the overview+detail pattern; keep it optional because two views cost attention.
- **Scale indicator:** a scale bar whose unit steps through m, km, thousands of km, AU, plus the camera's distance or altitude above the focus object. A logarithmic "zoom ladder" with labelled rungs (system, planet system, body, region, site, object) doubles as a control.
- **Fly-to transitions:** zoom out until both origin and target are in view, travel, zoom in; cap the duration, make it interruptible, and offer an instant cut. Never leave the user with an empty black frame: keep at least one labelled reference object in view.
- **True scale versus readable scale:** at system level, bodies are sub-pixel at true scale. Any size or distance exaggeration must be a named, visible mode ("Bodies enlarged ×500 for visibility") with a one-click return to true scale.
- **Time bar:** date and time with the time standard shown on demand, play/pause, step, and discrete rates expressed in words ("1 second = 1 hour"). Provide "Now" and "Jump to event" (next eclipse, opposition, local sunrise at the selected site). Clamp the rate when the camera is near a surface so the sky does not strobe.
- **Orientation aids:** a compass or axis gizmo, the direction to the Sun and to the parent body, and "frame selection", "level horizon" and "go up one level" commands.

### Gaps
- No controlled study was found comparing breadcrumbs, minimaps or zoom ladders for astronomical-scale navigation; the recommendations combine general HCI guidance with product practice.
- The Cockburn review and Shneiderman paper were not read in full; only abstract-level statements are cited.
- No authoritative convention was found for presenting simulation time rate; products differ.

---

## 3. Layer and overlay control, legends and colour maps

### Takeaway
Present each scientific layer as an independent, clearly named row with visibility, opacity, a legend that includes units and range, and a provenance indicator; restrict colour-mapped data to perceptually uniform, colour-vision-deficiency-safe maps chosen by data type (sequential, diverging, cyclic), and never use rainbow-style maps. The colour-map evidence is strong and specific; the layer-panel layout is design inference.

### Cited Findings
- Crameri, Shephard and Heron: colour maps "that visually distort data through uneven colour gradients or are unreadable to those with colour-vision deficiency remain prevalent"; these "include, but are not limited to, rainbow-like and red–green colour maps". — [Crameri et al., Nature Communications 11:5444 (2020), full text via Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- "0.5% of women and 8% of men are subject to a colour-vision deficiency." — [Crameri et al. 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- "For non-scientific colour maps, like jet, … visual error can be >7% of the displayed data variation", whereas for a map such as batlow "the resulting error introduced to the data by the colouring is negligibly small". — [Crameri et al. 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- A scientific colour map is perceptually uniform, perceptually ordered ("individual colours… can be sequentially ordered effortlessly without consulting the colour bar"), readable with colour-vision deficiency and in grey-scale. "Improved" rainbows "such as Google's Turbo" are named as still problematic. — [Crameri et al. 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- Classes are sequential, diverging, multi-sequential and cyclic; types are continuous, discrete and categorical. For data centred on a meaningful value "a divergent or a multi-sequential colour map should be chosen". "The colour bar should be perceptually uniform." — [Crameri et al. 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- Crameri's "Scientific colour maps" are at version 9.0.0 (18 November 2026), archived on Zenodo (doi:10.5281/zenodo.1243862), described as "Works for colour-blind readers and in greyscale… permanently archived, and free for all". — [fabiocrameri.ch/colourmaps](https://www.fabiocrameri.ch/colourmaps/)
- cividis was built by mathematically optimising a map for colour-vision deficiency with a modern colour-appearance model; the paper states that deficiency "affects more than 4% of the population" and calls viridis "the current gold standard colormap". — [Nuñez, Anderton & Renslow, PLOS ONE 2018](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0199239)
- Kovesi's ColorCET collection: vendor maps "may have sections of low perceptual contrast that prevent you from seeing significant features" and "points of locally high colour contrast leading to the perception of false anomalies"; a sine-on-ramp test image is provided to check any map. — [colorcet.com](https://colorcet.com/)
- `d3-scale-chromatic` 3.1.1 (ISC, published 3 November 2026) is the standard JavaScript source of sequential, diverging and cyclic schemes. — [npm registry: d3-scale-chromatic](https://registry.npmjs.org/d3-scale-chromatic); [D3 documentation](https://d3js.org/d3-scale-chromatic)
- OpenSpace specifies layers per globe inside the scene-graph node and places every object at a human-readable interface path such as "/Solar System/Planets/Jupiter". — [Bock et al. 2020, Fig. 7](https://par.nsf.gov/servlets/purl/10200184)
- WCAG 2.2 requires a contrast ratio of at least 4.5:1 for text and 3:1 for large text. — [W3C: Understanding Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

### Inferences
- **Layer panel anatomy (one row per layer):** eye toggle · name · opacity · small legend swatch · provenance badge · "about" button. Expanding a row shows the full legend (colour bar with numeric ticks, unit, range, linear or logarithmic scaling), source dataset and version, native resolution, date of the data, and a one-paragraph "what am I looking at".
- **Only offer layers that exist for the body.** The list is generated from the data catalogue, so Jupiter never shows "terrain" and the Moon never shows "atmosphere". A greyed "no data available for this body" line teaches the absence rather than hiding it.
- **Two kinds of layers:** mutually exclusive base appearances (natural colour, shaded relief, a colour-mapped scalar such as elevation or gravity anomaly) and additive overlays (field lines, graticule, terminator, orbit lines, labels, site markers). Radio-button behaviour for the first group and check-box behaviour for the second prevents unreadable stacks.
- **Default colour-map policy:** sequential data (elevation, temperature, pressure, radiation dose) → batlow, viridis or cividis; signed or anomaly data (gravity anomaly, magnetic anomaly, deviation from a reference) → a diverging map centred on zero; angular data (longitude, aspect, local solar time) → a cyclic map. No rainbow, jet or Turbo anywhere. Categorical layers (geological units) use a small, labelled, colour-vision-safe palette plus pattern or outline.
- **Dark-scene caveat:** maps whose low end is near black disappear against space. Use lightness-clamped variants or a thin limb outline, and test every map on the actual scene.
- **Honest geometry labels:** terrain exaggeration is always printed on screen ("Relief ×10"); interior cutaways carry a permanent tag such as "Interior: model, not imaged"; field-line renderings state the model name and epoch.
- **Resolution limit cue:** when the camera asks for more detail than the data holds, show a quiet chip ("Sharpest available data here: ~100 m per pixel") instead of silently magnifying or inventing detail.
- **Keep the legend on screen whenever a colour-mapped layer is on**, and let hovering the surface read back the value with unit, coordinates and provenance.

### Gaps
- No empirical study was found on layer-panel layouts for planetary data viewers specifically.
- I did not verify the exact set of scheme names shipped in `d3-scale-chromatic` 3.1.1 from its documentation page in this session; Crameri's maps would in any case be bundled as data files.
- The licence text of Scientific colour maps 9.0 was not read in this session; confirm it before bundling.

---

## 4. Communicating uncertainty and data quality

### Takeaway
Adopt a small, fixed vocabulary for where a value comes from and how far a result has been validated, show it with redundant cues (icon shape, word and texture — not colour alone), and report every simulation result as a best estimate with an uncertainty statement, a credibility summary and explicit caveats, as NASA's modelling standard requires. Empirical work supports blur ("fuzziness") and position as intuitive signs of uncertainty and finds colour saturation weak; evidence about what non-experts understand best is task-dependent.

### Cited Findings
- NASA-STD-7009B (Standard for Models and Simulations, approved March 2024) says results reported to a decision maker should include "(1) the best estimate of the results, (2) a statement on the uncertainty in the results, (3) objective, credibility supporting, assessments of the M&S capabilities and M&S results, (4) explicit caveats accompanying the results…, and (5) the risks associated with accepting the results". — [NASA-STD-7009B](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf)
- The standard requires a record of assessed results against six factors — Use Assessment, Input Pedigree, Uncertainty Characterization, Results Robustness, Use/Analysis Technical Review, and Use Process/Product Management — alongside development factors that include Data Pedigree and Development Technical Review. Every factor's lowest level (0) is "Insufficient evidence". — [NASA-STD-7009B, §4.3.6 and Appendix E](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf)
- "This Standard levies no requirements with respect to what levels to achieve…, merely that the levels be determined and reported." Pedigree is defined as "a record of traceability from the data's source through all aspects of its" handling. — [NASA-STD-7009B](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf)
- MacEachren et al. tested how intuitively visual variables signify uncertainty: "Fuzziness and location work particularly well; value and arrangement are also rated highly and both size and transparency are potentially usable… saturation, often cited as intuitively related to uncertainty, was ranked quite low." The authors flag that the tests used static point symbols and call for work on interactive displays. — [MacEachren et al., IEEE TVCG 18(12), 2012](https://geography.wisc.edu/cartography/projects/publications/MacEachrenEtAl_2012_TVCG.pdf)
- The IPCC guidance separates two scales: *confidence*, a qualitative judgement built from the amount and quality of evidence ("limited", "medium", "robust") and the degree of agreement ("low", "medium", "high"), and *likelihood*, a calibrated probability term (for example "likely" means 66–100%). It advises describing overwhelming findings "as statements of fact without using uncertainty qualifiers". — [IPCC AR5 Guidance Note on Consistent Treatment of Uncertainties](https://www.ipcc.ch/site/assets/uploads/2017/08/AR5_Uncertainty_Guidance_Note.pdf)
- ‡ Padilla, Kay and Hullman's review chapter groups techniques into visual encodings, graphical annotations and hybrids, including intervals, gradient and violin plots, quantile dot plots, ensemble plots, icon arrays and animated "hypothetical outcome plots". — [Padilla, Kay & Hullman, "Uncertainty Visualization" (draft copy)](https://moodle2.units.it/pluginfile.php/466375/mod_resource/content/0/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf)
- ‡ Kale, Kay and Hullman found quantile dot plots gave the least bias when people estimated magnitudes, while other formats gave the least bias for decisions — the best format depends on the task. — [Kale et al., "Visual Reasoning Strategies for Effect Size Judgments"](https://mucollective.northwestern.edu/files/2020%20-%20Kale,%20Visual%20Reasoning%20Strategies%20for%20Effect%20Size%20Judgements.pdf)
- NASA's Trajectory Browser publishes its "limitations, approximations and sources of error" (for example, "the highest-fidelity ephemerides that match observational data are not always used"). — [Trajectory Browser user guide](https://trajbrowser.arc.nasa.gov/user_guide.php)
- NN/g on messages: "Use noticeable, redundant, and accessible indicators" and "Design errors based on their impact" — distinguish "good to know" notices from those that block progress. — [NN/g: Error-Message Guidelines](https://www.nngroup.com/articles/error-message-guidelines/)

### Inferences
- **Provenance class (for every displayed value, layer and texture).** A closed list such as: *Measured* (direct observation, with instrument and date) · *Derived* (computed from measurements by a stated method) · *Modelled* (output of a physical model) · *Interpolated* (filled between measurements) · *Approximated* (simplified formula or constant) · *Assumed* (entered by the user or a default) · *Illustrative* (visual only, no numerical meaning). The brief's own list (measured, calculated, inferred, interpolated, approximated) fits inside this.
- **Validation tier (for every simulation result),** aligned with the brief's fidelity levels: *Level 0 Illustrative* · *Level 1 Simplified model* · *Level 2 Numerical solution, not validated* · *Level 3 Validated against a benchmark or experiment* — with the benchmark named. The tier is stored with the run and cannot be raised by the interface.
- **Encoding rules.** Use an icon whose *shape* differs by class, always accompanied by the word on hover or in the details panel; solid outline for measured, dashed for interpolated, hatched fill for approximated regions on maps; a soft, blurred edge for boundaries whose position is uncertain (supported by MacEachren's result). Do not rely on colour saturation or on colour alone.
- **Numbers.** Show value ± interval where an interval exists; otherwise show significant figures that match the provenance (a "≈" prefix for approximated values). Never print solver output at full floating-point precision in the main view.
- **Result card (the standard layout for any simulation outcome):** headline value with unit → uncertainty statement → validation tier badge → the three most important assumptions → "What this does and does not tell you" in two plain sentences → expandable full record (inputs, solver and version, mesh and convergence, warnings). This is NASA-STD-7009's five reporting items reduced to a card.
- **Level 0 and Level 1 viewport output carries a persistent watermark** ("Illustrative — not a calculated result" or "Simplified model"). A launch animation must never look like a validated trajectory.
- **Outcome classification.** Give each of the brief's eight failure classes its own icon and sentence template (for example "The solver did not converge. This says nothing yet about whether the design would fail."), separating "the design failed under these assumptions" from "the calculation failed".
- **Calibrated words.** If verbal confidence is used, use a fixed scale defined in the glossary (IPCC-style: evidence × agreement), never free-text adjectives.
- **Do not overwhelm:** the main view shows only the badge and the tier; everything else is one click away. Fully measured, well-established values (a planet's mass) need no qualifier in the main view.

### Gaps
- No study was found testing provenance badges or validation-tier labels with non-expert users of engineering simulation; the scheme above is a reasoned proposal that needs usability testing with the owner.
- The Padilla et al. chapter was located only as a circulated draft; its conclusions are cited at summary level.
- NASA-STD-7009B's level definitions (1–4) for each factor were not transcribed; only the factor names, reporting list and Level 0 wording were read.

---

## 5. Persistent multi-project workspaces

### Takeaway
Treat each project as a saved workspace (panel layout, camera, time, selection, layers, open documents) that reopens exactly as left; give designs an Onshape-style timeline of named immutable versions with branching and a graphical compare; show missions as a typed dependency graph whose edges carry an explicit satisfied / incomplete / assumed state; and keep experiments in a sortable run table with pin-and-compare. The individual patterns are documented in shipping tools; their combination for this domain is design inference.

### Cited Findings
- Onshape: versions are view-only; branching a version creates a new workspace; any two history entries can be compared; "Restore" returns a branch to an earlier point; the graph shows merges; versions have a name and description. — [Onshape help: Versions and History](https://cad.onshape.com/help/Content/Document/versions_and_history.htm)
- Onshape Compare: two feature lists, a blue/red visual difference with a slider, icons for changed / missing / moved items, and the option to list all features rather than only differences. — [Onshape help: Comparing](https://cad.onshape.com/help/Content/Document/compare.htm)
- Dockview layouts "can be saved and restored using `api.toJSON()` and `api.fromJSON()`", and its free edition includes "Save and restore layouts", "Full state capture" and "Custom panel state". — [Dockview core concepts](https://dockview.dev/docs/core/overview); [Dockview licensing table](https://dockview.dev/docs/overview/licence)
- OpenSpace records camera, time and time-rate per frame plus every executed script so a session can be replayed and resumed. — [Bock et al. 2020, §4.4](https://par.nsf.gov/servlets/purl/10200184)
- MLflow Tracking organises work as *runs* ("parameters, code versions, metrics, and output files") grouped into *experiments*, with an interface for searching and comparing runs. — [MLflow Tracking documentation](https://mlflow.org/docs/latest/ml/tracking/)
- React Flow (`@xyflow/react`) is MIT-licensed and documents automatic layout through Dagre, ELK, d3-hierarchy and d3-force. — [React Flow Pro page](https://reactflow.dev/pro); [React Flow layouting guide](https://reactflow.dev/learn/layouting/layouting)
- FreeCAD 1.1 shows thumbnails for more model formats (STEP, STL) among recent files on its start page. — [FreeCAD 1.1 release notes](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_1.1.html)
- On interruption: even when state is saved, "it can be difficult for users to remember what they were doing and recover their context and the mental model of the process". — [NN/g: Wizards](https://www.nngroup.com/articles/wizards/)

### Inferences
- **Home dashboard = project cards.** Each card: thumbnail of the last viewport, name, status chip (*Active*, *Paused*, *Needs attention*), count of open issues, last activity, and a one-line "where you left off" ("Editing Tank assembly v0.3 — structural run #12 finished with 2 warnings"). One primary button: **Resume**.
- **Workspace snapshot per project,** written automatically on switch and on exit: panel layout (serialised JSON), active workspace mode, open asset and version, camera pose relative to its focus object, simulation time and rate, selected object, active layers, scroll positions, unsaved form drafts. Switching projects swaps the whole snapshot; nothing leaks between projects.
- **Status must be derived, not hand-set**, wherever possible: "Needs attention" appears when a run failed, a mission dependency is broken, or a referenced version has a newer successor.
- **Version timeline.** A horizontal or vertical track with named versions (solid markers, immutable), automatic checkpoints (small ticks) and branches. Selecting two markers opens Compare. The originally imported file is always the first, locked marker.
- **Visual comparison of revisions.** Three modes: side-by-side with linked cameras; overlay with removed and added material in two colour-vision-safe colours and a blend slider; and a property table (mass, bounding box, material, parameter values) with changed rows highlighted. For meshes without parameters, say so ("Imported mesh — geometry compared, no parameters").
- **Mission dependency graph.** Node types: environment or site, asset@version, facility, cargo, scenario, result. Edge states: *Satisfied* (solid line, check icon, links to the run that proves it) · *Incomplete* (dashed, clock icon) · *Assumed* (dotted, "A" icon, with the stated assumption) · *Broken* (red outline with a cross, for example a capacity exceeded). A permanent legend, a filter by state, and a "what breaks if I change this?" highlight that walks downstream edges. Each asset node shows its pinned version and a small "newer version exists" marker rather than updating silently.
- **Experiment history.** A table (one row per run) with pinned baseline, column chooser, filters by project, asset, version, environment, solver, validation tier and outcome class. **Compare** selects two to four runs and shows: an inputs diff (only what differs), key outputs as small multiples on shared axes, result fields side by side with a locked common colour scale, and a banner stating whether the runs are comparable ("Same environment and loads — only wall thickness differs").
- **Lab notebook entries link to runs and versions by identifier**, so the narrative survives later edits.

### Gaps
- No evaluated design was found for showing satisfied / incomplete / assumed dependency states; requirement-management and systems-engineering tools may have conventions that were not researched here.
- MLflow's compare-runs views were not inspected in detail; only the run and experiment model is sourced.
- How much state can be restored cheaply (for example, a half-loaded terrain view) depends on the rendering architecture and is outside this topic.

---

## 6. Progressive disclosure for expert tools

### Takeaway
Use two disclosure levels at most (Basic, then Advanced), a persistent set-up checklist instead of a modal wizard for simulation and construction, defaults that are visibly marked as defaults, validation that waits until the user has had a chance to answer, and error messages that say what happened and what to try. Guidance should fade as the owner gains experience, because guidance that helps novices can hinder experienced users.

### Cited Findings
- Progressive disclosure: "Initially, show users only a few of the most important options. Offer a larger set of specialized options upon request." It improves "learnability, efficiency of use, and error rate". — [NN/g: Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- "Designs that go beyond 2 disclosure levels typically have low usability because users often get lost when moving between the levels." The two things to get right are the split between initial and secondary features and an obvious, well-labelled way to progress. — [NN/g: Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- Wizards (staged disclosure) "work well for processes that are performed only occasionally"; "use wizards for novice users or infrequent processes". Disadvantages: more clicks when repeated, hard to compare information across steps, "not gracefully interruptible", may block access to other parts of the application, and "limit the users' control and creativity". — [NN/g: Wizards](https://www.nngroup.com/articles/wizards/)
- Wizard recommendations: show a list of the steps with the current one highlighted; label buttons with what comes next; "allow users to exit the wizard midway and save state". "If there are substantial benefits to users from being able to complete steps in an arbitrary sequence, then… this functionality is not suited to be provided as a wizard." — [NN/g: Wizards](https://www.nngroup.com/articles/wizards/)
- SimScale's simulation tree lists the required steps for the chosen analysis type and marks each with a status; steps such as Numerics and Simulation control start "Complete" with defaults. — [SimScale: Simulation Setup](https://www.simscale.com/docs/simulation-setup/)
- Error messages: display "close to the error's source"; "avoid prematurely displaying errors"; "use human-readable language"; "offer constructive advice"; "don't blame the user"; "preserve the user's input"; show obscure codes only for diagnostics. — [NN/g: Error-Message Guidelines](https://www.nngroup.com/articles/error-message-guidelines/)
- Heuristics relevant to editing: "User Control and Freedom" and "Error Prevention". — [NN/g: 10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- FreeCAD 1.1's Transform tool combines a 3D dragger with precise numeric input, and its "Clarify Selection" tool resolves ambiguous picks with a list. — [FreeCAD 1.1 release notes](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_1.1.html)
- ‡ Expertise-reversal effect: instructional methods that help novices can lose their benefit or become harmful as learners gain knowledge; the design implication is "to adjust instructional methods and procedures as learners acquire more expertise". — [Kalyuga 2007, Educational Psychology Review](https://www.doi.org/10.1007/S10648-007-9054-3)

### Inferences
- **Guided set-up checklist, not a modal wizard.** For "run a structural test" or "place an asset in an environment", show a docked list of steps with status (done · needs input · optional · problem). Each step opens a focused task panel; the 3D view stays live; steps can be revisited in any order the dependencies allow; the checklist persists with the project so an interrupted set-up resumes mid-way. This keeps the wizard's clarity and removes its documented drawbacks.
- **Templates as worked examples.** "Start from: pressurised tank under internal pressure" pre-fills a complete, runnable set-up that the user edits. This is safer than an empty form and doubles as instruction.
- **Basic / Advanced only.** Basic shows the handful of inputs that change the answer most; Advanced reveals solver controls. Anything needing a third level belongs in a separate panel.
- **Defaults are labelled and explained:** a small "default" tag, the reason ("typical for aluminium 6061") and its provenance class (*Assumed*). Changing a default is recorded in the run record.
- **Pre-flight check before any run:** a plain-language list ("No material assigned to Part 3", "Mesh is coarse near the fillet; results there may be unreliable") with a "take me there" link per item; blocking problems are separated from warnings.
- **Unit-aware inputs:** every numeric field shows its unit, accepts other units typed in ("12 in"), converts on entry and stores SI.
- **Error message template:** *what happened* · *why this usually happens* · *what you can try* (as buttons where possible) · *technical details* (collapsed, copyable).
- **Undo and non-destructive editing expectations:** unlimited undo/redo with a visible history list in the workshop; parametric features remain editable in a feature list; imports are never modified in place; destructive actions (delete version, discard branch) go to a recoverable bin; simulations never alter the design they test.
- **Two construction modes:** *Guided build* (primitive → dimensions → placement → material, one decision at a time) and *Free build* (full tool palette). The mode is a toggle, not a skill gate.
- **Fading guidance:** hints carry a "don't show again" control and a single global "Guidance: Full / Light / Off" setting.

### Gaps
- No study was found comparing wizard-style and tree-style set-up for finite-element or CAD tools with novices.
- The Kalyuga finding is cited from an abstract-level summary.
- CAD-specific usability evidence (sketch constraints, feature trees) for non-engineers was not found in this session.

---

## 7. Open-source front-end libraries (state on 22 December 2026)

### Takeaway
A conservative, fully permissive stack exists for every interface need: Radix UI or Base UI primitives with shadcn/ui components, Dockview's MIT core for panels, React Flow for graphs, TanStack Table, Apache ECharts (plus uPlot for very large time series), Three.js helpers from drei and camera-controls, and axe-core for accessibility checks. Watch three licence traps — Shepherd.js and Intro.js are AGPL, Dockview is now open-core, and GSAP is not open source — and several widely used small libraries have not shipped a release in 18 months or more.

### Cited Findings

**Licence changes, deprecations and non-open-source items (verified from registry version histories or licence files)**
- **shepherd.js** changed from MIT to AGPL-3.0 at version 14.0.1 (10 October 2024); 16.0.0 (11 November 2026) is "dual-licensed under AGPL-3.0… and a Commercial License". — [npm registry: shepherd.js](https://registry.npmjs.org/shepherd.js); [Shepherd licence file](https://unpkg.com/shepherd.js@16.0.0/LICENSE.md)
- **intro.js** has declared AGPL-3.0 since version 2.5.0 (2017); current 8.8.0. — [npm registry: intro.js](https://registry.npmjs.org/intro.js)
- **Dockview** is open-core: `dockview`, `dockview-core` and `dockview-react` 8.11.1 are MIT; a separate `dockview-enterprise` package is under a commercial "Dockview Software Licence Agreement" (version 1.5, effective 22 July 2026) and is "unlocked with a licence key". Enterprise-only features: pinned tabs, multi-row tabs, advanced tab overflow, drag-and-drop compass and smart guides, auto-hide and dock-to edge groups, layout history, spatial keyboard navigation and keyboard docking. Everything else — dockable grid, floating groups, pop-out windows, save and restore, theming, ARIA roles — is in the free edition. — [Dockview licensing](https://dockview.dev/docs/overview/licence); [dockview-enterprise licence](https://unpkg.com/dockview-enterprise@8.11.1/LICENCE.md); [npm registry: dockview](https://registry.npmjs.org/dockview)
- **dhtmlx-gantt** declared GPL-2.0 up to version 9.x and declares MIT from 10.0.0 (11 June 2026); current 10.1.2. — [npm registry: dhtmlx-gantt](https://registry.npmjs.org/dhtmlx-gantt)
- **flexlayout-react** changed its declared licence from ISC to MIT at 0.10.0 (14 July 2026); both are permissive. — [npm registry: flexlayout-react](https://registry.npmjs.org/flexlayout-react)
- **wx-react-gantt** (GPLv3) is deprecated: "no longer actively maintained. Use @svar-ui/react-gantt instead… an MIT license". — [npm registry: wx-react-gantt](https://registry.npmjs.org/wx-react-gantt)
- **@base-ui-components/react** is deprecated: "Package was renamed to @base-ui/react". — [npm registry: @base-ui-components/react](https://registry.npmjs.org/@base-ui-components%2Freact)
- **@bryntum/gantt** on npm is a placeholder pointing to separately licensed editions. — [npm registry: @bryntum/gantt](https://registry.npmjs.org/@bryntum%2Fgantt)
- **gsap** 3.15.1 declares "Standard 'no charge' license" — free of charge but not an open-source licence. — [npm registry: gsap](https://registry.npmjs.org/gsap)
- **React Flow** remains MIT ("and it will be forever"); the paid "Pro" subscription buys examples and support, not features. — [React Flow Pro](https://reactflow.dev/pro)
- **elkjs** 0.12.2 declares "EPL-2.0 OR GPL-3.0-or-later" (weak copyleft, not permissive). — [npm registry: elkjs](https://registry.npmjs.org/elkjs)
- **@pmndrs/uikit** and **@pmndrs/handle** declare "SEE LICENSE IN LICENSE"; the bundled licence text is the MIT licence. — [uikit licence file](https://unpkg.com/@pmndrs/uikit@1.0.78/LICENSE); [handle licence file](https://unpkg.com/@pmndrs/handle@6.6.32/LICENSE)

**No npm release for 18 months or more (last release before 22 June 2025)** — [npm registry](https://registry.npmjs.org/) entries for each package
- golden-layout 2.6.0 (September 2022) · gantt-task-react 0.3.9 (July 2022) · @react-three/a11y 3.0.0 (May 2022) · three-mesh-ui 6.5.4 (March 2023) · react-cmdk 1.3.9 (April 2023) · @buge/ts-units 1.2.3 (December 2023) · litegraph.js 0.7.18 (January 2024) · @glideapps/glide-data-grid 6.0.3 (February 2024) · @use-gesture/react 10.3.1 (March 2024) · safe-units 2.0.1 (May 2024) · reactflow 11.11.4 (June 2024; superseded by @xyflow/react) · unitmath 1.1.1 (October 2024) · eslint-plugin-jsx-a11y 6.10.2 (October 2024) · tweakpane 4.0.5 (November 2024) · zundo 2.3.0 (November 2024) · @dnd-kit/core 6.3.1 (December 2024) · onborda 1.2.5 (December 2024) · react-markdown 10.1.0 (March 2025) · **uplot 1.6.32 (March 2025)** · **cmdk 1.1.1 (March 2025)** · three-viewport-gizmo 2.2.0 (March 2025) · @reactour/tour 3.8.0 (May 2025) · @phosphor-icons/react 2.1.10 (May 2025). Older still: dagre 0.8.5 (2019; superseded by @dagrejs/dagre) and convert-units 2.3.4 (2018).

**Library records.** Version, date, licence and dependency columns are from the npm registry (link in the first column). "Integration" and "Limitations" are my assessments unless a source is linked. All listed licences other than AGPL, EPL/GPL and the GSAP and Dockview-enterprise terms are permissive open-source licences.

*Component systems*

| Library (registry) | Version · published | Licence (SPDX) | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [radix-ui](https://registry.npmjs.org/radix-ui) (unified primitives) | 1.9.1 · 2026-12-17 | MIT | Yes | Active | 55 internal primitive packages; React peer | Low–medium: unstyled, you supply all styling | No data grid, charts or layout; styling effort | [radix-ui.com/primitives](https://www.radix-ui.com/primitives) |
| [shadcn](https://registry.npmjs.org/shadcn) (CLI for shadcn/ui) | 4.24.1 · 2026-12-04 | MIT | Yes | Active | CLI only; components are copied into the repository | Low: generated code is owned and editable in-repo | More code to maintain in-repo; depends on Tailwind conventions | [ui.shadcn.com/docs](https://ui.shadcn.com/docs) |
| [@base-ui/react](https://registry.npmjs.org/@base-ui%2Freact) | 1.10.0 · 2026-12-18 | MIT | Yes | Active (package renamed in December 2025) | 5 | Low–medium: unstyled | Younger than Radix; smaller ecosystem | [base-ui.com](https://base-ui.com/react/overview/quick-start) |
| [@mantine/core](https://registry.npmjs.org/@mantine%2Fcore) | 9.9.1 · 2026-12-10 | MIT | Yes | Active | 5 (+ @mantine/hooks) | Low: styled, batteries included | Its look must be overridden for a bespoke dark workstation theme | [mantine.dev](https://mantine.dev/) |
| [@blueprintjs/core](https://registry.npmjs.org/@blueprintjs%2Fcore) | 6.25.1 · 2026-12-17 | Apache-2.0 | Yes | Active | 9 | Low: styled, desktop-density | Distinctive visual style; heavier CSS | [blueprintjs.com/docs](https://blueprintjs.com/docs/) |
| [react-aria-components](https://registry.npmjs.org/react-aria-components) | 1.23.0 · 2026-12-02 | Apache-2.0 | Yes | Active | 8 | Medium: unstyled, strong accessibility and internationalised number/date inputs | More verbose API | [react-spectrum.adobe.com/react-aria](https://react-spectrum.adobe.com/react-aria/index.html) |
| [@ark-ui/react](https://registry.npmjs.org/@ark-ui%2Freact) | 5.40.3 · 2026-12-10 | MIT | Yes | Active | 69 (state-machine packages, includes a tour component) | Medium | Large dependency set | [ark-ui.com](https://ark-ui.com/) |
| [@headlessui/react](https://registry.npmjs.org/@headlessui%2Freact) | 2.2.10 · 2026-04-07 | MIT | Yes | Slower (8 months since release) | 5 | Low | Small component set | [headlessui.com](https://headlessui.com/) |

*Dockable and split layouts*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [dockview](https://registry.npmjs.org/dockview) / dockview-react | 8.11.1 · 2026-12-03 | MIT (core); commercial for dockview-enterprise | Core yes; enterprise no | Active, now company-backed | 0 (core) | Medium: imperative API, JSON save/restore, floating and pop-out windows | Open-core: some conveniences are paid (see above); future feature placement is the vendor's choice | [dockview.dev](https://dockview.dev/) |
| [flexlayout-react](https://registry.npmjs.org/flexlayout-react) | 0.11.2 · 2026-11-16 | MIT | Yes | Active | 0 | Medium: JSON model drives layout | Pre-1.0 version numbering; fewer window features than Dockview | project repository (github.com/caplin/FlexLayout — not reachable from this session) |
| [rc-dock](https://registry.npmjs.org/rc-dock) | 5.2.0 · 2026-12-12 | Apache-2.0 | Yes | Active | 6 | Medium | Smaller community | [ticlo.github.io/rc-dock](https://ticlo.github.io/rc-dock/) |
| [golden-layout](https://registry.npmjs.org/golden-layout) | 2.6.0 · 2022-09-26 | MIT | Yes | **Stale: no release in over four years** | 0 | High with React (not React-native) | Unmaintained in practice | [golden-layout.github.io](https://golden-layout.github.io/golden-layout/) |
| [react-mosaic-component](https://registry.npmjs.org/react-mosaic-component) | 7.3.0 · 2026-12-16 | Apache-2.0 | Yes | Active | 10 | Low–medium: tiling only | No tabs or floating windows | — |
| [react-resizable-panels](https://registry.npmjs.org/react-resizable-panels) | 4.28.0 · 2026-12-22 | MIT | Yes | Very active | 0 | Low: fixed split panes | No docking or drag-rearrangement | [react-resizable-panels.vercel.app](https://react-resizable-panels.vercel.app/) |
| [allotment](https://registry.npmjs.org/allotment) | 1.20.6 · 2026-10-12 | MIT | Yes | Active | 6 | Low: split panes | No docking | — |
| [@lumino/widgets](https://registry.npmjs.org/@lumino%2Fwidgets) | 2.11.0 · 2026-11-26 | BSD-3-Clause | Yes | Active (JupyterLab) | 11 | High: not React-based | Needs bridging to React | — |

*Node graphs and graph layout*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [@xyflow/react](https://registry.npmjs.org/@xyflow%2Freact) (React Flow 13) | 13.1.0 · 2026-12-10 | MIT | Yes | Active | 4 | Low–medium: nodes are React components | No built-in automatic layout; shows an attribution mark by default | [reactflow.dev](https://reactflow.dev/) |
| [@dagrejs/dagre](https://registry.npmjs.org/@dagrejs%2Fdagre) | 3.1.5 · 2026-12-11 | MIT | Yes | Active | 1 | Low: layered layout for directed graphs | Simple layouts only | — |
| [elkjs](https://registry.npmjs.org/elkjs) | 0.12.2 · 2026-11-25 | EPL-2.0 OR GPL-3.0-or-later | Yes (copyleft) | Active | 0 | Medium: many options, runs in a worker | Licence is not permissive; large bundle | — |
| [d3-dag](https://registry.npmjs.org/d3-dag) | 2.0.0 · 2026-11-23 | MIT | Yes | Active | 4 | Medium | Smaller user base | — |
| [cytoscape](https://registry.npmjs.org/cytoscape) | 3.35.1 · 2026-12-09 | MIT | Yes | Active | 0 | Medium: canvas rendering, own styling language | Nodes are not React components | [js.cytoscape.org](https://js.cytoscape.org/) |
| [@antv/x6](https://registry.npmjs.org/@antv%2Fx6) | 3.1.8 · 2026-08-11 | MIT | Yes | Active | 4 | Medium | Documentation is primarily Chinese-first | [x6.antv.antgroup.com](https://x6.antv.antgroup.com/) |
| [rete](https://registry.npmjs.org/rete) | 2.0.6 · 2025-06-30 | MIT | Yes | Slow (18 months) | 1 | Medium–high: aimed at visual programming | More than a dependency view needs | [retejs.org](https://retejs.org/) |
| [litegraph.js](https://registry.npmjs.org/litegraph.js) | 0.7.18 · 2024-01-08 | MIT | Yes | **Stale** | 0 | High | Not React-based | — |

*Timelines and Gantt views*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [vis-timeline](https://registry.npmjs.org/vis-timeline) | 8.7.0 · 2026-12-22 | Apache-2.0 OR MIT | Yes | Active | 0 direct; 8 peer packages (moment, vis-data, …) | Medium: imperative, needs a React wrapper | Peer-dependency weight; own styling | [visjs.github.io/vis-timeline](https://visjs.github.io/vis-timeline/docs/timeline/) |
| [frappe-gantt](https://registry.npmjs.org/frappe-gantt) | 1.4.2 · 2026-12-21 | MIT | Yes | Active | 0 | Low | Simple feature set; not React-native | [frappe.io/gantt](https://frappe.io/gantt) |
| [@svar-ui/react-gantt](https://registry.npmjs.org/@svar-ui%2Freact-gantt) | 2.8.5 · 2026-12-04 | MIT | Yes | Active | 17 | Low–medium | Young package (first published October 2025) | [docs.svar.dev](https://docs.svar.dev/react/gantt/) |
| [dhtmlx-gantt](https://registry.npmjs.org/dhtmlx-gantt) | 10.1.2 · 2026-12-18 | MIT declared since 10.0.0 (GPL-2.0 before) | Yes per registry metadata | Active | 0 | Medium | Recent relicensing — read the licence file and edition notes before use | [docs.dhtmlx.com/gantt](https://docs.dhtmlx.com/gantt/) |
| [gantt-task-react](https://registry.npmjs.org/gantt-task-react) | 0.3.9 · 2022-07-10 | MIT | Yes | **Stale** | 0 | Low | Unmaintained | — |

*Scientific charting*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [echarts](https://registry.npmjs.org/echarts) | 6.1.0 · 2026-05-19 | Apache-2.0 | Yes | Active (Apache project) | 2 | Medium: option-object API; thin React wrapper needed | Large bundle; default palettes must be replaced with scientific maps | [echarts.apache.org](https://echarts.apache.org/en/index.html) |
| [uplot](https://registry.npmjs.org/uplot) | 1.6.32 · 2025-03-14 | MIT | Yes | **Slow: 21 months since release** | 0 | Medium: low-level API | Author states: no stacked series by design; "if you need 60fps performance with massive streaming datasets, uPlot can only get you so far"; "docs are a perpetual work in progress" — [uPlot README](https://unpkg.com/uplot@1.6.32/README.md) | [uPlot README](https://unpkg.com/uplot@1.6.32/README.md) |
| [plotly.js](https://registry.npmjs.org/plotly.js) | 4.4.0 · 2026-12-22 | MIT | Yes | Active | 42 | Medium | Heaviest option | [plotly.com/javascript](https://plotly.com/javascript/) |
| [@observablehq/plot](https://registry.npmjs.org/@observablehq%2Fplot) | 0.6.19 · 2026-11-05 | ISC | Yes | Active | 3 (includes d3) | Low: concise grammar, SVG output | Pre-1.0; SVG limits very large data; modest interactivity | observablehq.com/plot (rate-limited during this session) |
| [d3](https://registry.npmjs.org/d3) | 7.9.2 · 2026-11-03 | ISC | Yes | Active | 30 modules | High: build charts by hand | Development effort | [d3js.org](https://d3js.org/) |
| [vega-lite](https://registry.npmjs.org/vega-lite) | 6.5.0 · 2026-10-08 | BSD-3-Clause | Yes | Active | 6 (+ vega) | Medium: JSON specification | Runtime size | — |
| [recharts](https://registry.npmjs.org/recharts) / [chart.js](https://registry.npmjs.org/chart.js) | 3.11.3 · 2026-11-29 / 4.6.3 · 2026-12-06 | MIT / MIT | Yes | Active | 10 / 1 | Low | Dashboard-oriented rather than scientific | — |

*Tables, command palettes, onboarding*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [@tanstack/react-table](https://registry.npmjs.org/@tanstack%2Freact-table) | 9.3.7 · 2026-12-22 | MIT | Yes | Very active | 2 | Medium: "headless" — logic only, you render the table | No ready-made appearance | [tanstack.com/table](https://tanstack.com/table/latest) |
| [@tanstack/react-virtual](https://registry.npmjs.org/@tanstack%2Freact-virtual) | 3.15.4 · 2026-12-18 | MIT | Yes | Active | 1 | Low | — | [tanstack.com/virtual](https://tanstack.com/virtual/latest) |
| [ag-grid-community](https://registry.npmjs.org/ag-grid-community) | 37.0.0 · 2026-12-09 | MIT (community edition) | Yes (community) | Active | 2 | Low: complete grid | Advanced features are in a paid edition | [ag-grid.com](https://www.ag-grid.com/react-data-grid/) |
| [cmdk](https://registry.npmjs.org/cmdk) | 1.1.1 · 2025-03-14 | MIT | Yes | **Slow: 21 months** | 4 (Radix dialog) | Low: unstyled, composable, built-in filtering — [cmdk README](https://unpkg.com/cmdk@1.1.1/README.md) | Release cadence | [cmdk README](https://unpkg.com/cmdk@1.1.1/README.md) |
| [kbar](https://registry.npmjs.org/kbar) | 1.1.0 · 2026-12-08 | MIT | Yes | Active | 5 | Low | Fewer composition options | [kbar.vercel.app](https://kbar.vercel.app/) |
| [driver.js](https://registry.npmjs.org/driver.js) | 1.14.0 · 2026-11-13 | MIT | Yes | Active | 0 | Low: highlights DOM elements | Cannot point at objects inside the 3D canvas without custom anchors | [driverjs.com](https://driverjs.com/) |
| [react-joyride](https://registry.npmjs.org/react-joyride) | 3.2.0 · 2026-07-09 | MIT | Yes | Active | 10 | Low | Same canvas limitation | — |
| [shepherd.js](https://registry.npmjs.org/shepherd.js) / [intro.js](https://registry.npmjs.org/intro.js) | 16.0.0 / 8.8.0 | **AGPL-3.0 (or commercial)** | Copyleft | Active | 0 | Low | **Licence unsuitable as a default choice** | [shepherdjs.dev](https://www.shepherdjs.dev/) · [introjs.com](https://introjs.com/) |

*3D manipulation, camera and measurement (Three.js ecosystem)*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [three](https://registry.npmjs.org/three) — includes `TransformControls` (translate / rotate / scale gizmo with snapping) as an add-on | 0.188.0 · 2026-12-21 | MIT | Yes | Very active | 0 | Low | Add-ons must be imported explicitly; frequent releases with breaking changes | [TransformControls](https://threejs.org/docs/pages/TransformControls.html) |
| [@react-three/fiber](https://registry.npmjs.org/@react-three%2Ffiber) | 9.8.2 · 2026-10-14 | MIT | Yes | Active | 10 | Medium | Version must track React and Three.js | [r3f.docs.pmnd.rs](https://r3f.docs.pmnd.rs/) |
| [@react-three/drei](https://registry.npmjs.org/@react-three%2Fdrei) — gizmos: PivotControls, TransformControls, GizmoHelper, DragControls, Grid | 10.7.9 · 2026-09-25 | MIT | Yes | Active | 21 | Low | Large helper collection; import selectively | [drei.docs.pmnd.rs](https://drei.docs.pmnd.rs/gizmos/pivot-controls) |
| [camera-controls](https://registry.npmjs.org/camera-controls) | 3.1.2 · 2025-11-17 | MIT | Yes | Active (13 months since release) | 0 | Low–medium | Not designed for planetary-scale precision; needs a focus-relative wrapper | [camera-controls](https://yomotsu.github.io/camera-controls/) |
| [three-mesh-bvh](https://registry.npmjs.org/three-mesh-bvh) | 0.10.1 · 2026-12-09 | MIT | Yes | Active | 0 | Medium: fast ray-casting and distance queries for picking and measuring | Measurement tools themselves must be written | — |
| [three-viewport-gizmo](https://registry.npmjs.org/three-viewport-gizmo) | 2.2.0 · 2025-03-14 | MIT | Yes | Slow (21 months) | 0 | Low: orientation cube, works with OrbitControls or camera-controls — [README](https://unpkg.com/three-viewport-gizmo@2.2.0/README.md) | Release cadence; drei's GizmoHelper is an alternative | [README](https://unpkg.com/three-viewport-gizmo@2.2.0/README.md) |
| [@pmndrs/uikit](https://registry.npmjs.org/@pmndrs%2Fuikit) | 1.0.78 · 2026-10-27 | MIT (licence file) | Yes | Active | 6 | Medium: interface elements drawn inside the 3D scene | Only needed for in-scene panels | — |
| [troika-three-text](https://registry.npmjs.org/troika-three-text) | 0.54.0 · 2026-11-25 | MIT | Yes | Active | 4 | Low: crisp text labels in 3D | — | — |
| [tweakpane](https://registry.npmjs.org/tweakpane) / [lil-gui](https://registry.npmjs.org/lil-gui) / [leva](https://registry.npmjs.org/leva) | 4.0.5 (2024-11) / 0.21.0 (2025-10) / 0.10.1 (2025-10) | MIT | Yes | Slow | 0 / 0 / 11 | Low | Developer debug panels, not end-user interface | [tweakpane](https://tweakpane.github.io/docs/) · [lil-gui](https://lil-gui.georgealways.com/) |

*Units, numbers, internationalisation, accessibility, supporting pieces*

| Library (registry) | Version · published | Licence | Free/open source | Maintenance | Runtime dependencies | Integration | Known limitations | Documentation |
|---|---|---|---|---|---|---|---|---|
| [mathjs](https://registry.npmjs.org/mathjs) (units module) | 15.3.0 · 2026-11-23 | Apache-2.0 | Yes | Active | 9 | Low–medium: `math.unit(value, 'unit')`, prefixes, conversion | Large if imported whole | [mathjs units](https://mathjs.org/docs/datatypes/units.html) |
| [js-quantities](https://registry.npmjs.org/js-quantities) | 1.9.0 · 2026-12-03 | MIT | Yes | Active | 0 | Low | Smaller unit catalogue | — |
| [convert](https://registry.npmjs.org/convert) | 8.3.0 · 2026-12-14 | MIT | Yes | Active | 0 | Low: conversion only | No dimensional arithmetic | [convert.js.org](https://convert.js.org/) |
| `Intl.NumberFormat` (built into the browser) | — | — | — | Web standard | 0 | Low: locale-aware number and unit formatting | Limited unit list | [MDN](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/NumberFormat) |
| [i18next](https://registry.npmjs.org/i18next) + [react-i18next](https://registry.npmjs.org/react-i18next) | 27.2.16 · 2026-12-20 / 18.0.4 · 2026-12-19 | MIT | Yes | Very active | 0 / 1 | Low | Runtime string lookup | [i18next.com](https://www.i18next.com/) |
| [react-intl](https://registry.npmjs.org/react-intl) (FormatJS) | 13.0.0 · 2026-12-19 | BSD-3-Clause | Yes | Active | 3 | Low–medium: ICU message format | Verbose | [formatjs.github.io](https://formatjs.github.io/) |
| [@lingui/core](https://registry.npmjs.org/@lingui%2Fcore) / [@inlang/paraglide-js](https://registry.npmjs.org/@inlang%2Fparaglide-js) | 6.13.0 · 2026-12-11 / 3.5.1 · 2026-12-09 | MIT | Yes | Active | 2 / 12 | Medium: compile-time extraction | Build-step coupling | [lingui.dev](https://lingui.dev/) |
| [axe-core](https://registry.npmjs.org/axe-core) + [@axe-core/playwright](https://registry.npmjs.org/@axe-core%2Fplaywright) | 4.14.1 · 2026-11-16 / 2026-11-24 | MPL-2.0 | Yes (file-level copyleft) | Active | 0 / 1 | Low: automated checks in tests | Cannot see inside the WebGL canvas | [deque.com/axe](https://www.deque.com/axe/) |
| [eslint-plugin-jsx-a11y](https://registry.npmjs.org/eslint-plugin-jsx-a11y) | 6.10.2 · 2024-10-26 | MIT | Yes | **Slow: 26 months** | 15 | Low | May lag new lint tooling | — |
| [zustand](https://registry.npmjs.org/zustand) / [immer](https://registry.npmjs.org/immer) | 5.1.1 / 11.2.26 · both 2026-12-22 | MIT | Yes | Very active | 0 | Low: interface state; Immer for undo patches | — | [zustand docs](https://zustand.docs.pmnd.rs/) |
| [katex](https://registry.npmjs.org/katex) | 0.19.1 · 2026-10-23 | MIT | Yes | Active | 1 | Low: formula rendering | Pre-1.0 numbering | [katex.org](https://katex.org/) |
| [@tiptap/core](https://registry.npmjs.org/@tiptap%2Fcore) / [@blocknote/core](https://registry.npmjs.org/@blocknote%2Fcore) | 3.35.3 · 2026-12-18 / 0.59.0 · 2026-12-22 | MIT / MPL-2.0 | Yes | Active | 0 / 20 | Medium: rich-text notebook editor | Some Tiptap extensions are paid | [tiptap.dev/docs](https://tiptap.dev/docs) |
| [fuse.js](https://registry.npmjs.org/fuse.js) | 7.5.0 · 2026-07-13 | Apache-2.0 | Yes | Active | 0 | Low: fuzzy search for the palette | — | [fusejs.io](https://www.fusejs.io/) |
| [react-arborist](https://registry.npmjs.org/react-arborist) | 5.3.1 · 2026-12-22 | MIT | Yes | Active | 4 | Low: virtualised tree view (feature tree, project tree) | — | — |
| [lucide-react](https://registry.npmjs.org/lucide-react) / [@tabler/icons-react](https://registry.npmjs.org/@tabler%2Ficons-react) | 1.95.0 · 2026-12-22 / 3.61.0 · 2026-12-21 | ISC / MIT | Yes | Very active | 0 / 1 | Low | Domain icons (orbits, solvers) must be drawn | [lucide.dev](https://lucide.dev/) |
| Fonts via [Fontsource](https://registry.npmjs.org/@fontsource-variable%2Finter): Inter, IBM Plex, JetBrains Mono, B612 | 5.3.x · December 2026 | OFL-1.1 | Yes | Active | 0 | Low: self-hosted, works offline | — | [fontsource.org](https://fontsource.org/) |
| [motion](https://registry.npmjs.org/motion) | 15.0.3 · 2026-12-15 | MIT | Yes | Active | 1 | Low: interface animation | Use sparingly | [motion.dev](https://motion.dev/) |
| [react-hotkeys-hook](https://registry.npmjs.org/react-hotkeys-hook) / [tinykeys](https://registry.npmjs.org/tinykeys) | 5.4.0 · 2026-11-09 / 4.0.1 · 2026-09-25 | MIT | Yes | Active | 0 | Low: keyboard shortcuts | — | — |

- Dockview describes itself as "The docking layout manager for React… tabs, groups, drag & drop, floating panels, and popout windows. Touch and mobile ready. Zero dependencies." — [dockview.dev](https://dockview.dev/)
- TanStack Table is "a headless engine for sorting, pagination, filtering, faceting, grouping, aggregation, row expansion, row and cell selection… column pinning, column ordering, visibility, resizing". — [tanstack.com/table](https://tanstack.com/table/latest)
- uPlot is "~45 KB min" and its author reports creating "an interactive chart containing 150,000 data points in 90ms" from a cold start (author's benchmark, not independently verified). — [uPlot README](https://unpkg.com/uplot@1.6.32/README.md)
- The WebHID interface needed for 3D mice is "Limited availability… not Baseline because it does not work in some of the most widely-used browsers"; the Gamepad API is "Baseline, widely available". — [MDN: WebHID API](https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API); [MDN: Gamepad API](https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API)

### Inferences
- **Suggested default selection (one per need, all permissive):** Radix UI primitives with shadcn/ui components and Tailwind CSS 4.3 · Dockview MIT core for panel layout · `@xyflow/react` with `@dagrejs/dagre` for the dependency graph · TanStack Table + TanStack Virtual · Apache ECharts as the general chart library, adding uPlot only if profiling shows ECharts is too slow for long time series · drei gizmos + `camera-controls` (wrapped for focus-relative, distance-scaled motion) + `three-mesh-bvh` for picking and measuring · `cmdk` (or `kbar`) for the palette · `driver.js` for the few interface tours · `i18next` wiring with English only at first · axe-core in automated tests · Inter (variable) and JetBrains Mono via Fontsource · Lucide icons.
- **Why shadcn/ui over a styled kit:** the components live in the repository as readable source, so an AI maintainer can restyle and fix them without waiting on an upstream release, and a dense dark "workstation" look is easier to reach than by overriding Mantine or Blueprint. The cost is more owned code. Blueprint is the reasonable alternative if a ready-made dense desktop look is preferred over custom styling.
- **Dockview risk management:** the features Cortexa needs are in the MIT edition today. Record in the decision register that paid-only features must not be adopted, pin the version, and keep FlexLayout (MIT, zero dependencies, JSON model) as the documented fallback.
- **Do not expose free docking by default.** Ship fixed, named workspace layouts (Explore, Workshop, Mission, Laboratory, History) with resizable regions; unlock drag-rearrangement as an advanced setting. Docking freedom is a common source of "lost panel" problems for non-experts.
- **Measurement tools** (distance, angle, surface distance along terrain, bounding dimensions) have no standard library; plan them as first-party code on top of ray-casting.
- **Unit correctness belongs in the data and simulation layer**; the interface library only formats and converts for display and input. Store SI, display in the user's preferred unit, and show the unit on every number.
- **Avoid adopting** golden-layout, gantt-task-react, litegraph.js, the legacy `reactflow` package, Shepherd.js, Intro.js and GSAP, for the maintenance or licence reasons recorded above.
- **Pin and vendor small stale-but-useful libraries** (uPlot, cmdk, three-viewport-gizmo): they are small enough to maintain locally if upstream stops.

### Gaps
- Repository "archived" status could not be read (GitHub not reachable from this session); flags above rest on npm release dates. A package can be quiet because it is finished rather than abandoned.
- Bundle sizes, rendering performance and React 19.3 compatibility were not measured; no performance figure here is an independent benchmark.
- dhtmlx-gantt's licence file could not be fetched; only the registry's declared licence was read.
- Observable Plot's documentation site was rate-limited and FlexLayout's documentation lives on GitHub; neither was re-read.
- No maintained open-source library was found specifically for 3D measurement tools or for 3D-mouse input in the browser.

---

## 8. Learning design

### Takeaway
The evidence consistently favours *guided* exploration over unguided discovery: simulations help, and help more when they include scaffolding, feedback and prompts; letting learners attempt a problem before the explanation can deepen understanding for older learners; and explanations work best when they are short, placed next to the thing they describe, signposted and user-paced. Direct evidence for Kerbal Space Program and Universe Sandbox as learning tools is thin and mostly anecdotal, and almost all of the research comes from classrooms with teachers, not a single self-directed adult.

### Cited Findings

**Guided versus unguided discovery**
- Alfieri et al. meta-analysed 164 studies: explicit instruction beat unassisted discovery (d = −0.38, 95% CI −0.44 to −0.31, 580 comparisons), while enhanced or assisted discovery beat other forms of instruction (d = 0.30, 95% CI 0.23 to 0.36, 360 comparisons). "Unassisted discovery does not benefit learners, whereas feedback, worked examples, scaffolding, and elicited explanations do." — [Alfieri et al., Journal of Educational Psychology 103(1), 2011](https://www.fisme.science.uu.nl/publicaties/literatuur/2011_alfieri_discovery_learning.pdf)
- ‡ Lazonder and Harmsen synthesised 72 studies of inquiry learning and found guidance improved learning activities, performance success and learning outcomes (reported by a secondary summary as d ≈ 0.66, 0.71 and 0.50). — [University of Twente record](https://research.utwente.nl/en/publications/supporting-inquiry-learning-a-meta-analysis/); [secondary summary of effect sizes](https://www.koji.so/visuals/discovery-learning-guidance-meta-analysis-effect-sizes)

**Simulation-based learning**
- SRI's meta-analysis of 59 studies of computer simulations in K–12 STEM: simulation versus no simulation, achievement g+ = 0.62 (k = 46, N = 2,947, 95% CI 0.45–0.79); simulation with instructional enhancements versus the same simulation without, g+ = 0.49 (k = 50, N = 3,342, 95% CI 0.36–0.61). — [D'Angelo et al., Simulations for STEM Learning, SRI 2014](https://www.sri.com/wp-content/uploads/2021/12/simulations-for-stem-learning-executive-summary.pdf)
- For scientific inquiry and reasoning skills the first comparison was small and not significant (g+ = 0.26, k = 6); the enhancement comparison was g+ = 0.41 (k = 11). — [D'Angelo et al. 2014](https://www.sri.com/wp-content/uploads/2021/12/simulations-for-stem-learning-executive-summary.pdf)
- Stated limits: school-age participants only; studies "predominately in science education"; most outcome tests were paper-based; the authors "could not conduct moderator analysis of specific simulation features". — [D'Angelo et al. 2014](https://www.sri.com/wp-content/uploads/2021/12/simulations-for-stem-learning-executive-summary.pdf)

**Productive failure (problem solving before instruction)**
- ‡ Sinha and Kapur's meta-analysis (53 studies, 166 comparisons) found a moderate effect favouring problem-solving-then-instruction over instruction-then-problem-solving (Hedges' g = 0.36, 95% CI 0.20–0.51), larger (g 0.37–0.58) when the design followed productive-failure principles closely; effects reversed for younger pupils (grades 2–5) and for domain-general skills. — [Sinha & Kapur, Review of Educational Research 91(5), 2021 (record)](https://ouci.dntb.gov.ua/works/4KnMgZq7)

**Multimedia and cognitive-load principles** (median effect sizes from Mayer's 2021 synthesis, as reported by Mayer; largely laboratory studies)
- Coherence — remove extraneous material: supported in 18 of 19 tests, median d = 0.86. Signaling — highlight essential material: 26 of 28, d = 0.70. Spatial contiguity — put words next to the graphic they describe: 9 of 9, d = 0.82. Temporal contiguity: 8 of 8, d = 1.31. — [Mayer, "Research-Based Principles for Designing Multimedia Instruction"](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)
- Segmenting — user-paced chunks: 7 of 7, d = 0.67. Pre-training — learn names and characteristics of key concepts first: 10 of 10, d = 0.78, but it "may not apply to high prior knowledge learners". Generative activity (summarising, explaining, drawing): 37 of 44, d = 0.71. Redundancy is weak (8 of 12, d = 0.10). — [Mayer, same chapter](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)
- Mayer cautions that "more work is needed to better delineate the boundary conditions" and that the evidence is mostly from laboratory studies. — [Mayer, same chapter](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)
- ‡ Expertise reversal: guidance that helps novices can stop helping, or interfere, as expertise grows; instruction should adapt. — [Kalyuga 2007](https://www.doi.org/10.1007/S10648-007-9054-3)

**Retrieval and spacing**
- ‡ Dunlosky et al. rated ten study techniques; only practice testing and distributed (spaced) practice received "high utility"; rereading and highlighting rated low. — [Dunlosky et al., Psychological Science in the Public Interest 14(1), 2013 (summary)](https://www.aft.org/ae/fall2013/dunlosky)

**Space simulation games in education**
- Ranalli and Ritzko used KSP in a first-year engineering design course (58 students; comparison cohort of 909 without the game). The measure was a self-efficacy survey, **not a test of learning**: technology self-efficacy rose (+0.54) and communication self-efficacy rose (+0.62), while one engineering self-efficacy scale fell (−0.24). The authors list obstacles to interpretation — "relatively small sample size", a different instructor, different student mix — and conclude the data "would benefit from additional investigation". — [Ranalli & Ritzko 2013](https://jranalli.github.io/preprints/Ranalli2013FIE.pdf)
- The same paper reports that "students needed some guidance to understand the link between the video game and the academic content". — [Ranalli & Ritzko 2013](https://jranalli.github.io/preprints/Ranalli2013FIE.pdf)
- ‡ Berthoud and Walsh built orbit-visualisation exercises with GMAT, evaluated by before-and-after questionnaire, and concluded that 3D visualisation exercises "may" improve conceptual understanding of some astrodynamics topics, especially for students who struggle. — [Berthoud & Walsh, European Journal of Engineering Education 2020 (Bristol record)](https://research-information.bris.ac.uk/en/publications/using-visualisations-to-develop-skills-in-astrodynamics/)
- ‡ A 2025 instructor report on teaching Kepler's laws with KSP describes student projects and claims deep understanding, without a control group. — [arXiv:2508.13259](https://arxiv.org/html/2508.13259)
- ‡ For Universe Sandbox, the search found an expert-rated development study for primary school and a product review, but no controlled study of learning gains. — [Common Sense Education review](https://www.commonsense.org/education/game/universe-sandbox)

### Inferences
- **Position Cortexa as guided discovery.** The world is free to explore, but every phenomenon has an optional scaffold. This is the configuration the meta-analyses favour (enhanced discovery; simulation plus enhancements). Pure sandbox play is the weakest-supported design.
- **Explanations at three depths, always attached to the object:** (1) one sentence on hover or selection; (2) a short "Why does this happen?" card with one labelled diagram drawn from the live scene; (3) a "Go deeper" section with the governing relationship, the numbers currently in play, assumptions and sources. Depth 1 serves coherence, depth 2 serves spatial contiguity and signaling, depth 3 serves the curious without burdening others.
- **"Why" cards tied to live data.** Example: selecting a lunar south-pole crater shows "Permanently shadowed: the Sun never rises more than 1.5° above this horizon", with the Sun's current elevation read from the simulation and a button that plays a lunar day. The explanation is true of *this* scene at *this* time.
- **Glossary linking as pre-training.** Technical terms in any panel are links that open a compact definition with a tiny illustration and "see it in the world". A term is defined where it is first needed rather than in a front-loaded tutorial.
- **Guided investigations (optional, short, resumable).** A question, a prediction, a few steps of doing, an observation, then the explanation — for example "Which needs more propellant to reach orbit: the Moon or Mars? Guess first." The predict-then-explain order borrows from productive failure; because the evidence is weaker for domain-general skills and comes from taught settings, the explanation must always follow, and the prediction must be skippable.
- **Experiments as the main teacher.** Change one input, run, compare with the previous run. The compare view (Section 5) is therefore a learning feature. Suggest "try changing one thing" variations after each run.
- **Personal lab notebook.** Automatically captures snapshots, parameters and results; invites one sentence: "What did you expect? What happened?" Writing an explanation is a generative activity. Entries link back to the exact scene and run.
- **Light retrieval without quizzes.** On resuming a project, show "Last time you found that… — still what you expect?" beside the relevant result. Revisiting a concept in a new context (the same pressure formula on Mars and on Earth) provides spacing naturally. No scores.
- **Milestones, not points.** An optional "field log" records firsts (first orbit computed, first validated benchmark reproduced). Avoid streaks, badges for time spent or anything that rewards clicking over understanding.
- **Fade the scaffolding.** A global guidance level and per-hint dismissal prevent the reversal effect as the owner gains expertise.
- **Honesty as pedagogy.** Showing which values are measured and which are modelled, and why a simplified model differs from a validated one, teaches how science and engineering actually know things.

### Gaps
- No study was found of self-directed adult learning in a personal simulation environment of this kind; applying classroom findings to a single adult owner is an extrapolation.
- No rigorous controlled study of learning gains from KSP or Universe Sandbox was found; available work is small, self-report or anecdotal.
- The Lazonder and Harmsen effect sizes come from a secondary summary and should be checked against the paper. The Sinha and Kapur, Kalyuga, Dunlosky and Berthoud findings are cited at abstract level.
- Evidence on gamification elements (points, badges) and on lab-notebook features in simulation software was not researched.

---

## 9. Performance and comfort

### Takeaway
Design to the long-standing response-time limits (about 0.1 s to feel direct, 1 s to keep the train of thought, 10 s before attention is lost) and to a smooth, steady frame rate during camera motion; make large scale changes brief, eased, interruptible and optional; and treat the dark theme as a deliberate choice for a space scene, compensating with strong contrast and larger text because dark themes slightly reduce reading performance for people with normal vision. Quantitative evidence on motion sickness for desktop 3D navigation is limited.

### Cited Findings
- "0.1 second is about the limit for having the user feel that the system is reacting instantaneously"; "1.0 second is about the limit for the user's flow of thought to stay uninterrupted"; "10 seconds is about the limit for keeping the user's attention focused". Over 10 seconds needs "a percent-done indicator as well as a clearly signposted way for the user to interrupt the operation". — [NN/g: Response Times — The 3 Important Limits](https://www.nngroup.com/articles/response-times-3-important-limits/)
- Animations should be "timed according to a real-time clock" rather than tied to machine speed. — [NN/g: Response Times](https://www.nngroup.com/articles/response-times-3-important-limits/)
- Google's RAIL model: users "perceive animations as smooth so long as 60 new frames are rendered every second. That's 16 ms per frame", leaving about 10 ms of application work per frame; respond to input within 100 ms (process events within 50 ms); "users notice when frame rates vary"; dragging, panning and pinch-zoom count as animation. — [web.dev: RAIL](https://web.dev/articles/rail)
- OpenSpace applies optional camera "friction" that slows motion over a few seconds. — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184)
- ‡ van Wijk and Nuij's zoom-and-pan path is designed around perceived velocity; the later critique notes abrupt starts and stops. — [Reach & North 2018](https://arxiv.org/pdf/1801.09358)
- ‡ In virtual-environment studies, navigation along each translational axis raised nausea ratings and simulator-sickness scores. — [So et al., Human Factors 2001](https://www.ieda.ust.hk/dfaculty/so/pdf/So-et-al-2001a-HumanFactors.pdf)
- ‡ The illusion of self-motion (vection) is widely treated as a driver of visually induced sickness, and a larger field of view strengthens it, but at least one display-comparison study found no correlation between vection and sickness — the link is contested. — [Keshavarz et al., Frontiers in Psychology 2019](https://www.frontiersin.org/articles/10.3389/fpsyg.2019.00158/pdf)
- ‡ A NATO technical report on cybersickness covers frame rate and jitter and lists limiting visual flow or field of view, limiting visual acceleration and providing rest-frame cues as mitigation approaches. — [NATO STO-TR-HFM-MSG-323](https://www.sto.nato.int/publications/STO%20Technical%20Reports/STO-TR-HFM-MSG-323/$$TR-HFM-MSG-323-ALL.pdf)
- Dark themes: "in users with normal vision, light mode leads to better performance most of the time", because a brighter display contracts the pupil and sharpens focus; "larger font sizes and bright ambient light may erase some of this advantage"; some people with cataract-type conditions do better in dark mode; NN/g recommends letting users switch. — [NN/g: Dark Mode vs. Light Mode](https://www.nngroup.com/articles/dark-mode/)
- Minimum text contrast is 4.5:1 (3:1 for large text). — [W3C: Understanding Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- Inter is a free typeface (SIL Open Font License 1.1) "designed for" screens, with tabular numbers ("fixed-width numbers… useful for tabular data") and a slashed zero. — [rsms.me/inter](https://rsms.me/inter/)
- B612 (an open cockpit-display typeface) is available under OFL-1.1 through Fontsource; the former project address `b612-font.com` now serves unrelated gambling content and must not be used as a source. — [npm registry: @fontsource/b612](https://registry.npmjs.org/@fontsource%2Fb612)
- SpaceEngine exposes level of detail and loading speed as user settings with stated performance cost. — [SpaceEngine user manual](https://spaceengine.org/manual/user-manual/)

### Inferences
- **Interaction targets (design goals, not measurements):** camera motion at the display's refresh rate with 60 frames per second as the target and steadiness prioritised over peaks; if the scene cannot hold it, lower detail during motion and refine when the camera rests. Panel interactions acknowledge within 100 ms. Anything over 1 s shows activity; anything over 10 s shows progress, can be cancelled and runs in the background (all solver runs).
- **Keep the React interface off the frame loop.** Values that change every frame (clock, camera altitude) update through a throttled channel a few times per second, so panels never cause dropped frames.
- **Comfortable scale transitions:** ease in and out; cap duration at a few seconds regardless of distance; keep the horizon level and avoid roll; keep a fixed reference visible (the breadcrumb, the inset, a faint star field that does not streak); never flash from black space to a bright full-screen surface — fade exposure. Provide "Reduce motion" (instant cut with a cross-fade) and honour the operating system's reduced-motion setting.
- **Speed discipline:** distance-scaled speed means apparent motion of nearby surfaces stays moderate; add a ceiling on angular velocity near surfaces and gentle friction.
- **Dark theme, done carefully:** the scene needs a dark surround to preserve contrast and immersion, but reading panels should use near-black (not pure black) surfaces with off-white text at or above 4.5:1, body text no smaller than about 14 px, and comfortable line height. Offer a lighter "reading" surface for long documents (notebook, explanations) and a user-selectable light theme for the workshop.
- **Typography for dense data:** one sans-serif family for interface and data (Inter) with tabular figures switched on for every number; a monospace face only for identifiers and code; units in a lighter weight after a thin space; right-align numeric columns; fixed significant figures per quantity; no all-capitals labels for long strings.
- **Colour budget:** reserve saturated colour for data and state; keep chrome neutral so scientific colour maps are not competing with the interface.
- **Expose a simple quality control** ("Smooth / Balanced / Detailed") rather than individual rendering switches.

### Gaps
- No study was found quantifying motion sickness for desktop, monitor-based solar-system navigation or the effect of frame rate on it; the motion-sickness items are cited from search summaries of virtual-reality-oriented work and may not transfer.
- No authoritative latency or frame-rate standard specific to desktop scientific visualisation was found; RAIL and the 0.1/1/10 s limits are general guidance.
- No peer-reviewed evidence was gathered on typography for dense technical displays; the typography points are practice-based inference.
- Actual achievable frame rates depend on the owner's hardware, which is unknown.

---

## 10. Input devices

### Takeaway
Adopt one orbit / pan / zoom convention across every workspace, with selectable presets for people used to other tools, and treat trackpad and touch as fully supported but secondary. Gamepads are straightforward because the browser Gamepad API is widely available; 3D mice are not, because WebHID is limited to Chromium-based browsers and the vendor's driver can block it.

### Cited Findings
- `camera-controls` default mapping: orbit = left-button drag or one-finger move; dolly = middle-button drag, wheel, or two-finger pinch; truck (pan) = right-button drag or two- or three-finger move. — [camera-controls README](https://unpkg.com/camera-controls@3.1.2/README.md)
- FreeCAD offers a dozen navigation styles modelled on other tools; its default "does not require the use of keyboard keys except to make multi-selections"; a Touchpad style uses a modifier key with the touchpad; the chosen style applies to all workbenches. — [FreeCAD: Mouse navigation (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Mouse_navigation.html)
- FreeCAD 1.1 added SolidWorks and Siemens NX navigation styles and navigation-cube animation changes — evidence that users expect the conventions of tools they already know. — [FreeCAD 1.1 release notes](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_1.1.html)
- OpenSpace supports "keyboard and mouse, joysticks, and gamepads", multi-touch, and (in current documentation) "game controllers (such as Xbox controllers), and SpaceMouse devices". — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184); [OpenSpace documentation: Navigation](https://docs.openspaceproject.com/latest/using-openspace/navigation/index.html)
- Three.js `TransformControls` provides translate, rotate and scale modes with optional rotation and scale snapping. — [Three.js TransformControls](https://threejs.org/docs/pages/TransformControls.html)
- drei documents PivotControls, TransformControls, DragControls, GizmoHelper and Grid under "gizmos". — [drei documentation](https://drei.docs.pmnd.rs/gizmos/pivot-controls)
- The Gamepad API is "Baseline: widely available". — [MDN: Gamepad API](https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API)
- WebHID is "Limited availability" and "experimental". — [MDN: WebHID API](https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API)
- ‡ WebHID has shipped in Chrome and Edge since version 89; 3Dconnexion's 3DxWare driver can prevent WebHID from receiving input (reported on macOS and Windows); on Linux a SpaceNavigator was not recognised by Firefox or Chrome in one test. — [Chrome for Developers: WebHID](https://developer.chrome.com/articles/hid?authuser=6); [3Dconnexion forum](https://forum.3dconnexion.com/viewtopic.php?p=125693); [Cornell note on SpaceMouse on Linux](https://www.cs.cornell.edu/~curran/articles/space_navigator_quirk)
- Dockview's free edition lists "Touch and pen support" for panel drag and drop. — [Dockview licensing table](https://dockview.dev/docs/overview/licence)
- ‡ NASA Eyes offers on-screen navigation controls in addition to mouse and keyboard. — [PC Gamer coverage](https://pcgamer.com/nasas-3d-space-exploration-tool-eyes-on-the-solar-system-now-works-in-browser)

### Inferences
- **Default scheme ("Cortexa"):** left-drag orbit around the focus object; right-drag or Shift+left-drag pan; wheel or pinch zoom toward the pointer; double-click to focus and fly to an object; middle-drag pan as an alias. Identical in the solar system, on a surface and in the workshop.
- **Presets:** "CAD-style", "Blender-style" and "Trackpad" (two-finger scroll orbits, pinch zooms, modifier pans) chosen once in settings and applied everywhere. Do not ship a dozen.
- **Fly mode (surface and local scale):** W/A/S/D with mouse-look, speed on the wheel, entered explicitly and left with Escape; an on-screen hint shows the active mode.
- **Keyboard essentials, shown in the command palette next to each command:** `Ctrl/Cmd+K` palette · `F` frame selection · `Home` system overview · `Esc` cancel or go up one level · `Space` play/pause time · `,` and `.` slower/faster · `Ctrl/Cmd+Z` and `Shift+Ctrl/Cmd+Z` undo/redo · `G`/`R`/`S` move/rotate/scale in the workshop · number keys for standard views.
- **On-screen controls** (zoom buttons, orientation cube, home) so that everything works with a trackpad and without memorised keys.
- **Touch:** support pinch, two-finger pan and tap-to-select for touch-screen laptops; keep targets at least about 40 px in touch contexts. Do not design the workshop around touch.
- **Gamepad (optional, later):** left stick translate, right stick look, triggers for speed, shoulder buttons for time rate; useful for relaxed exploration.
- **3D mouse (defer):** it depends on the desktop shell. A Chromium-based shell can use WebHID; a shell that uses the operating system's own web view may not offer it on macOS or Linux, in which case a native bridge would be required. Coordinate with the desktop-shell decision before promising it.
- **Direct manipulation with numbers:** every gizmo drag shows the live value and accepts typed input, as FreeCAD 1.1's transform tool now does; snapping on by default with a visible indicator.

### Gaps
- No usability study was found comparing navigation conventions for novices in combined astronomy and CAD contexts.
- Current WebHID availability in non-Chromium desktop web views, and the present behaviour of 3Dconnexion's driver, were not verified from primary sources.
- Gamepad mappings are convention-based; no source was consulted.

---

## 11. Concrete recommendations and main usability risks (synthesis)

### Takeaway
Build Cortexa's interface as a full-screen 3D world with a thin, consistent frame — breadcrumb, command palette, time bar, context panel — and five fixed workspace layouts; make provenance, validation tier and guidance first-class interface elements; and choose a small permissive library set. The largest risks are clutter and mode confusion from combining nine tools, visuals being mistaken for validated results, disorientation across scales, and guidance that is either absent or nagging.

### Cited Findings
- Guidance and scaffolding improve learning from exploration and simulation (enhanced discovery d = 0.30; simulation enhancements g+ = 0.49). — [Alfieri et al. 2011](https://www.fisme.science.uu.nl/publicaties/literatuur/2011_alfieri_discovery_learning.pdf); [D'Angelo et al. 2014](https://www.sri.com/wp-content/uploads/2021/12/simulations-for-stem-learning-executive-summary.pdf)
- Two disclosure levels are the practical maximum. — [NN/g: Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- Results should carry best estimate, uncertainty, credibility assessment and caveats. — [NASA-STD-7009B](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf)
- Rainbow-type colour maps distort data and exclude readers with colour-vision deficiency. — [Crameri et al. 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595127/fullTextXML)
- Focus-relative, distance-scaled navigation and a web-technology interface are proven at universe scale. — [Bock et al. 2020](https://par.nsf.gov/servlets/purl/10200184)
- Named immutable versions, branching and graphical compare are a shipped, documented pattern. — [Onshape help: Versions and History](https://cad.onshape.com/help/Content/Document/versions_and_history.htm)
- Dockview's free edition covers docking, floating windows and layout persistence; some features are commercial. — [Dockview licensing](https://dockview.dev/docs/overview/licence)

### Inferences

**Recommendations**
1. **One world, one frame.** The 3D view fills the window in every workspace. Permanent frame elements only: location breadcrumb (top-left), command palette and search (top-centre), project switcher and status (top-right), time bar (bottom, collapsible), context panel for the selected object (right, collapsible), layer and tool rail (left, icons with labels on hover).
2. **Five named workspaces with fixed default layouts** — *Explore* (bodies, layers, places), *Workshop* (feature tree, tools, properties), *Mission* (dependency graph, timeline), *Laboratory* (set-up checklist, runs, results), *History* (versions, experiments, notebook). Switching workspace never changes project; switching project restores its own workspace. Free docking is an advanced option.
3. **Selection drives everything.** Selecting any object — planet, site, part, run — fills the context panel with the same three tiers: summary, details, sources. One pattern learned once.
4. **Provenance and validation are interface primitives.** A shared badge component (class icon + word) and a result-card component (value, uncertainty, tier, assumptions, caveat) are used wherever a number or field appears. Level 0 and Level 1 output is watermarked in the viewport.
5. **Layers are data-driven and labelled.** Per-body layer lists from the data catalogue; legend with unit and range always visible; approved colour maps only; exaggeration and model-based geometry labelled on screen; resolution-limit chip.
6. **Navigation kit:** focus-relative camera with distance-scaled speed; interruptible fly-to; breadcrumb; places; overview inset; scale bar; time bar with worded rates and event jumps; "true scale" toggle.
7. **Guided set-up checklist** for simulations and for first builds; templates as worked examples; Basic and Advanced only; labelled defaults; pre-flight check; unit-aware inputs; plain-language, constructive messages.
8. **History that cannot be lost:** immutable imports, named versions, branches, recoverable deletes, global undo; graphical compare for designs and pin-and-compare for runs.
9. **Learning woven in, not bolted on:** three-depth explanations on every object; "why" cards bound to live values; glossary links; optional guided investigations with predict-then-explain; automatic lab notebook; a global guidance level that the owner can turn down.
10. **Library set (all permissive):** Radix UI + shadcn/ui + Tailwind; Dockview MIT core (FlexLayout as fallback); `@xyflow/react` + `@dagrejs/dagre`; TanStack Table and Virtual; Apache ECharts (uPlot if needed); drei gizmos, `camera-controls`, `three-mesh-bvh`; `cmdk`; `driver.js`; i18next scaffolding; axe-core in tests; Inter and JetBrains Mono self-hosted; Lucide icons. Record in the decision register: no AGPL tour libraries, no Dockview enterprise features, no GSAP, colour maps limited to the approved list.
11. **Accessibility baseline:** full keyboard reach for panels, visible focus, 4.5:1 text contrast, no meaning by colour alone, reduced-motion setting, scalable interface text.
12. **Usability checks with the owner at every phase:** five to ten realistic tasks ("find tomorrow's sunrise at Shackleton rim", "compare tank v0.2 and v0.3", "say which numbers on this card are measured") observed without help; fix the top problems before adding features.

**Main usability risks and mitigations**
| Risk | Why it matters | Mitigation |
|---|---|---|
| Clutter and mode confusion from nine tool areas in one product | The owner is not an expert; every extra panel competes with the scene | Five fixed workspaces, one selection pattern, two disclosure levels, palette as universal entry |
| Visuals mistaken for validated results | Realistic rendering lends false authority to Level 0/1 output | Watermarks, tier badges, result cards, provenance on every value, honest geometry labels |
| Disorientation across scales and time | Jumps of many orders of magnitude and fast time rates lose the user | Breadcrumb, inset, scale bar, eased interruptible fly-to, worded time rate, "Home" and "up one level" |
| Guidance mismatch | Unguided exploration teaches poorly; persistent hand-holding irritates and can hinder | Optional scaffolds, global guidance level, dismissible hints, templates |
| Free-form panels get lost | Docking systems let users hide or detach what they need | Fixed layouts by default, "Reset layout", layout saved per project |
| CAD is intrinsically hard | Sketching, constraints and assemblies defeat many beginners; imported meshes are not editable models | Guided build mode, primitives first, clear "mesh versus parametric" labelling, numeric input beside every gizmo |
| Jank and long waits | Dropped frames harm comfort; silent waits read as crashes | Frame-steady rendering, interface off the frame loop, progress and cancel for long jobs |
| Dark-theme reading fatigue | Dark themes slightly reduce reading performance for normal vision | High contrast, larger text, lighter reading surface for long text, theme choice |
| Colour-only or rainbow encodings | Misreads data; excludes colour-vision deficiency | Approved maps, redundant shape and texture, legends with units |
| Dependency drift | Open-core shifts (Dockview), relicensing (Shepherd), stale small libraries (uPlot, cmdk) | Pin versions, record fallbacks, vendor small libraries, review licences at each upgrade |
| Learning features become a quiz or nagware | Would contradict "a world, not a quiz application" | No scores or streaks; prompts are optional and tied to the user's own experiments |
| Evidence transfer | Learning research is mostly from taught classrooms, not one self-directed adult | Treat learning features as hypotheses; observe the owner and adjust |

### Gaps
- None of these recommendations has been tested with the owner; all are design inference built on the cited evidence.
- The owner's hardware, operating system, display size and input devices are unknown; layout densities, text sizes and frame-rate goals need confirming against them.
- Coordination needed with adjacent research topics: the rendering engine and desktop shell determine camera precision, WebHID availability and how the interface is separated from the frame loop; the data catalogue determines which provenance fields exist to display.
