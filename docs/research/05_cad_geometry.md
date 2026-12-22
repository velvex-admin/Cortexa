# CAD kernels, geometry libraries, file formats and editing approaches for the Cortexa engineering workshop (state at 22 December 2026)

Method and access notes (read first):

- Versions, dates, licences and wheel platforms come from registry metadata fetched on 22 Dec 2026 (PyPI JSON API, npm registry, crates.io API, conda-forge API) and from files fetched from `raw.githubusercontent.com`. GitHub's API and HTML were not reachable from the research sandbox, so GitHub pages were read through a page-fetch tool that summarises content.
- GitHub release pages show day and month only. Where a year is given for a GitHub release, it is inferred from the matching PyPI/npm/conda upload date and is marked "(year inferred)".
- `wiki.freecad.org` refused automated access (bot wall). FreeCAD wiki content was read from a public HTML mirror (`reqrefusion.github.io/FreeCAD-Documentation-html`). The mirror can lag the live wiki (its 26.3 release-notes page still had an unfilled date placeholder). Official wiki URLs are given alongside.
- `blender.org` pages returned HTTP 403; Blender facts come from `download.blender.org` listings and the Blender source repository.
- "Integration complexity" and all recommendations are the researcher's judgement and are placed under Inferences, never under Cited Findings.
- Nothing was installed or run. No capability below was tested hands-on; "verified" means "stated by the cited primary source".

## 1. Open CASCADE Technology (OCCT): version, licence, capabilities, weaknesses

### Takeaway
OCCT 8.0.2 (tag dated 22 Nov, year inferred 2026) is the current release, licensed LGPL-2.1-only with the Open CASCADE exception, and it remains the only mature open-source B-rep kernel with STEP/IGES exchange and fillets. Its robustness problems (fillets, Booleans, crashes on unusual files) are real and still being fixed in 8.0.x maintenance releases, so any application should isolate it in a worker process.

### Cited Findings
- Release tags listed: V8_0_2 (22 Nov), V8.0.1 (30 Jul), V8_0_0_p1 (17 Jun), V8_0_0 (07 May); 8.0.2 is "the second regular maintenance release in the 8.0 series" — [OCCT releases](https://github.com/Open-Cascade-SAS/OCCT/releases). Years inferred as 2026 from the conda-forge `occt` 8.0.2 package (modified 2026-11-28) — [conda-forge occt](https://anaconda.org/conda-forge/occt).
- The development branch already identifies as 8.1 (`OCC_VERSION_MAJOR 8`, `OCC_VERSION_MINOR 1`) — [version.cmake](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/adm/cmake/version.cmake).
- Licence: "GNU Lesser General Public License version 2.1 ... with a special exception defined in the file `OCCT_LGPL_EXCEPTION.txt`"; "Alternatively, Open CASCADE Technology may be used under the terms of the Open CASCADE commercial license" — [OCCT README](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/README.md). conda-forge records it as `LGPL-2.1-only` — [conda-forge occt](https://anaconda.org/conda-forge/occt).
- The exception lets object code that incorporates OCCT header material be distributed "under terms of your choice, provided that you give prominent notice ... that it makes use of or is based on facilities provided by the Open CASCADE Technology software" — [OCCT_LGPL_EXCEPTION.txt](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/OCCT_LGPL_EXCEPTION.txt).
- Scope: "services for 3D surface and solid modeling, CAD data exchange, and visualization", "ideal for developing software dealing with 3D modeling (CAD), manufacturing/measuring (CAM), or numerical simulation (CAE)" — [OCCT README](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/README.md).
- Documentation and the old forum moved: `dev.opencascade.org/doc/...` now 301-redirects to `occt3d.com/dev/doc/...`; the README lists the forum and tracker as "Historical ... archive (read-only)" with GitHub Issues/Discussions as the live channels — [OCCT README](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/README.md), [STEP guide at new host](https://occt3d.com/dev/doc/overview/html/occt_user_guides__step.html).
- OCCT 8.0.0 changes: "The minimum C++ standard is now C++17"; "ARM64 is a first-class target on both macOS and Windows"; "VTK is no longer enabled by default"; new Gordon-surface classes (`GeomFill_Gordon`), new `TKHelix` toolkit; "STEP read and write are safe under the contract of one reader or writer per thread"; "IGES read is not safe under concurrent use; serialize calls"; "GLTF import handles non-uniform scaling" — [OCCT 8.0.0 release](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0).
- Open data-exchange formats (DE Wrapper table): STEP, XCAF (.xbf), BREP, IGES, OBJ, STL, glTF (.gltf/.glb) and VRML are read and written; PLY is write-only. 3MF, USD, JT and DXF are not in the open DE Wrapper table (the vendor site lists separate "USD Import & Export", "JT Import-Export", "DXF Import-Export" components) — [DE Wrapper guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__de_wrapper.html).
- STEP: "reads STEP files produced in accordance with STEP Application Protocol 214"; "STEP Application Protocol 203 and some parts of AP242 are also supported"; written files "conform to STEP AP 203 or AP 214"; `write.step.schema` options are AP214CD (default), AP214DIS, AP203, AP214IS and AP242DIS; recognised representations include advanced B-rep, faceted B-rep, manifold surface, geometrically bounded wireframe/surface and tessellated; internal unit is millimetres by default; "STEP translation does not improve the quality of the geometry in the original STEP file" — [OCCT STEP guide (8.0.2 docs)](https://occt3d.com/dev/doc/overview/html/occt_user_guides__step.html).
- XDE (XCAF): "allows extending the scope of exchange by translating additional data attached to geometric BREP data"; "supports assemblies by separating shape definitions and their locations"; reads/writes names, colours and layers for STEP and IGES; validation properties are "geometric characteristics of Shapes (volume, centroid, surface area)"; "XDE can read and write GD&T assigned to shapes or their subparts"; names are "pure ASCII strings" — [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html).
- Evidence of fillet/Boolean fragility in the newest release notes: 8.0.0 "Boolean fuse no longer segfaults on lofts", "`BRepFilletAPI_MakeFiller` no longer segfaults with two curves and a rim", "Chamfer and fillet no longer crash when approaching an ellipse"; 8.0.1 removes "a reported hang in Boolean section processing"; 8.0.2 corrects "periodic fillet spines and circular wire offsets" — [OCCT 8.0.0](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0), [OCCT releases](https://github.com/Open-Cascade-SAS/OCCT/releases).
- Downstream testimony: "OpenCASCADE can hang, run out of memory or crash on unusual files" and "nearly all of them use OpenCASCADE under the hood as it is pretty much the only open-source BREP kernel" — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md). "While it's not a nice library to work with, Open CASCADE is the only viable choice if we want to have STEP import/export and fillets/chamfers" — [Dune 3D README](https://raw.githubusercontent.com/dune3d/dune3d/main/README.md).
- Downstream guidance on failures: "Fillets also fail more on complicated geometry"; operations on solids "are slower and more likely to fail"; 2D fillets "are less likely to fail than their 3D counterparts" — [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst), [build123d tips](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/tips.rst).
- The kernel is CPU-only: "The geometry is computed by the OpenCascade kernel, which runs on the CPU; a viewer uses the GPU only to draw the result" — [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst).
- Topological naming: the problem in FreeCAD "stems from the way the internal FreeCAD routines handle updates of the geometrical shapes created with the OCCT kernel" (search-result quotation of the FreeCAD wiki) — [FreeCAD wiki, Topological naming problem](https://wiki.freecad.org/Topological_naming_problem). In script CAD the same effect appears as index-based selections changing: an index "means 'whichever edge the kernel happened to list fourth', and that changes when the model does" — [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst).

### Inferences
- OCCT is the only realistic kernel for Cortexa's exact-geometry requirements (STEP in/out, fillets, assemblies with names/colours). Every credible open-source option in sections 2–4 is OCCT underneath.
- Because OCCT can hang or crash, geometry operations should run in a separate worker process with a timeout and memory cap, so a failed operation never takes down the application (this also satisfies the brief's "a failed solver must not crash the application").
- LGPL-2.1 plus the exception places no burden on a private, undistributed application. If Cortexa were ever distributed, dynamic linking via the Python wheels plus a notice would be the conventional compliance route. This is a reading of the licence text, not legal advice.
- OCCT writes AP242 only as the "DIS" schema and reads "some parts" of AP242. Expect PMI/GD&T and newer AP242 edition-2 content in third-party files to import partially.

### Gaps
- OCCT's own persistent-naming facility (OCAF `TNaming`) was not examined; no source was fetched on whether CadQuery/build123d use it.
- The exact subset of AP242 that OCCT 8.0.2 reads is not stated in the fetched part of the guide (the page was truncated at 100,000 characters).
- No independent, quantitative benchmark of OCCT fillet/Boolean failure rates was found.

## 2. FreeCAD: version, assembly, topological naming, FEM, Python/headless use, FCStd, round-tripping, licence

### Takeaway
FreeCAD 26.3 (3 Dec 2026) is the current stable release and the first on a three-per-year calendar-version schedule; it has a built-in Assembly workbench, a topological-naming mitigation (since 1.0) that reduces but does not eliminate broken references, and a usable headless mode. It is the strongest existing open-source parametric modeller, but it is a separate Qt desktop program: Cortexa can launch it or script it, not embed its interface.

### Cited Findings
- "FreeCAD 26.3", marked Latest, released 03 Dec; "This is the first release on our new schedule of three releases per year with calendar-based version numbers"; next release is 27.1; 26.3 follows 1.1 — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3). Weekly tags `weekly-2026.12.16` etc. confirm the year — [FreeCAD releases](https://github.com/FreeCAD/FreeCAD/releases).
- Earlier milestones: FreeCAD 1.1 announced 25 March 2026 — [FreeCAD blog](https://blog.freecad.org/2026/03/25/freecad-version-1-1-released/); 1.1.1 followed by 15 April 2026 — [OSArch](https://osarch.org/2026/04/15/freecad-1-1-1-released/).
- 26.3 installers: Windows x86_64 (installer and portable), Windows arm64 ("experimental"), macOS x86_64, macOS arm64 (two builds), Linux AppImage x86_64 and aarch64 — [FreeCAD releases](https://github.com/FreeCAD/FreeCAD/releases).
- 26.3 "builds against OpenCASCADE 8 while retaining OpenCASCADE 7 compatibility"; Qt 5 support is deprecated — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3), [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- Licence: LGPL 2.1 text in the repository — [FreeCAD LICENSE](https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/LICENSE); packaged as `LGPL-2.1-or-later` — [conda-forge freecad](https://anaconda.org/conda-forge/freecad).
- Assembly workbench: introduced in FreeCAD 1.0 as "FreeCAD's built-in assembly workbench", using the open-source Ondsel solver. Joints: Fixed, Revolute, Cylindrical, Slider, Ball, Distance, Parallel, Perpendicular, Angle, Rack and Pinion, Screw, Gears, Belt, plus Toggle Grounded and Rigid Group (26.3). Tools: Insert Component, Exploded View, Bill of Materials, Simulation (1.1), Snapshot (26.3), Link Arrays (26.3). Stated limits: "If there are several joints in a line we have to help the solver find a sensible solution" — [Assembly Workbench (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Assembly_Workbench.html); official: [wiki.freecad.org/Assembly_Workbench](https://wiki.freecad.org/Assembly_Workbench).
- 26.3 Assembly additions: "Snapshots, Rigid Group joints, link arrays, video export for simulations, and dragging without a grounded component" — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3).
- The solver repository is LGPL 2.1 and describes itself as "Assembly Constraints and Multibody Dynamics code" — [OndselSolver LICENSE](https://raw.githubusercontent.com/FreeCAD/OndselSolver/main/LICENSE), [OndselSolver README](https://raw.githubusercontent.com/FreeCAD/OndselSolver/main/README.md).
- Topological naming: "The first stable release of FreeCAD to feature this new naming algorithm is 1.0"; the algorithm identifies broken references, suggests a fix, and repairs automatically only when confidence is high ("First, do no harm"); "The algorithm is not intended to fix every failure introduced by topological naming ambiguity"; the advice to attach sketches to origin or datum planes instead of solid faces still applies — [Topological naming problem (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Topological_naming_problem.html).
- 26.3: "Addons can use the toponaming API introduced in 1.0" — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3).
- New in 26.3 and relevant to Cortexa: a Mass Properties command ("volume, mass, surface area, center of gravity, center of volume, and inertia" for parts and assemblies, material-aware) and Part Design "Parametric Defeaturing" — [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html), [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3).
- FEM in 26.3: "automatic hexahedral meshing through new Gmsh refinements, and the refactored CalculiX solver by default"; Elmer heat equation gains radiation heat flux; Z88 solver refactored — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3), [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- Headless use: "FreeCAD can be run without its Graphical User Interface (GUI), a mode commonly referred to as 'headless'"; `FreeCADCmd` runs a script and exits; FreeCAD can be imported as a Python module after adding its library directory to `sys.path` (example paths: `/usr/lib/freecad/lib`, `/Applications/FreeCAD.app/Contents/Resources/lib`, `C:\Program Files\FreeCAD\bin`); console modes cannot create view providers, so `ViewObject` properties (colours, display) are unavailable; workbench modules may load as generic types unless their paths are added; the virtual-display workaround (`xvfb-run`) is described for Linux only — [Headless FreeCAD (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Headless_FreeCAD.html).
- Python API: "FreeCAD offers a broad Python API"; macro recording produces Python — [FreeCAD README](https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/README.md). 26.3 adds a Python typing-stub generator — [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- A conda-forge `freecad` package exists for linux-64, linux-aarch64, osx-64, osx-arm64 and win-64 — [conda-forge freecad](https://anaconda.org/conda-forge/freecad). There is no `freecad` package on PyPI (lookup returned Not Found) — [PyPI](https://pypi.org/pypi/freecad/json).
- FCStd: "a standard zip file containing one or more files in a specific structure"; `Document.xml` stores "only the geometric and parametric definition of the objects, not their visual representation"; `GuiDocument.xml` holds colour/line width; each Part shape is also saved as a `.brp` BREP file; console mode reads only `Document.xml` — [File Format FCStd (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/File_Format_FCStd.html).
- Compatibility behaviour: "There is now a warning when saving files created in older versions" — [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- External assessment of its interaction model: "the modal sketcher that only works in 2D, no constraints in 3D for extrusions and the perils of referencing things in the design" (one developer's stated pain points) — [Dune 3D README](https://raw.githubusercontent.com/dune3d/dune3d/main/README.md).

### Inferences
- Driving FreeCAD from Cortexa is practical in two ways only: (a) launching `FreeCADCmd` with a generated script for conversions, mass properties or batch edits, and (b) opening the FreeCAD desktop program on a file and re-importing the result. Embedding FreeCAD's sketcher or viewport inside a web-technology window is not supported by any source found.
- Round-tripping through STEP keeps exact geometry, assembly tree, names and colours but drops FreeCAD's feature tree; round-tripping through FCStd keeps the feature tree but ties the asset to FreeCAD's file format and version. A Cortexa asset edited in FreeCAD should therefore be stored as "FCStd (source of truth) + STEP snapshot (exchange) + tessellation (display)", with the FreeCAD version recorded.
- Headless mode has no colours or display properties, so colour-preserving conversions should use OCCT XDE through CadQuery/build123d, not headless FreeCAD.
- FreeCAD's interface is powerful but not beginner-friendly; using it as the only construction tool conflicts with the brief's "intuitive visual interface" for a non-engineer.
- FreeCAD's three-releases-a-year cadence and file-version warnings mean FCStd files should be treated as version-sensitive.

### Gaps
- The live `Release_notes_26.3` wiki page could not be read; bundled Python and Qt versions for 26.3 were not confirmed.
- Whether the Ondsel/MbD solver can be called as a standalone library from Python (outside FreeCAD) was not verified.
- FreeCAD's own STEP/glTF/3MF import-export changes in 26.3 were not listed in the sources read.
- The conda-forge `freecad` "latest" label read `2026.09.16`, which looks like a weekly build number; whether conda-forge carries stable 26.3 was not confirmed.

## 3. Python code-CAD on OCCT: CadQuery, build123d, OCP/nanocct bindings, assemblies, export, viewers

### Takeaway
Both Python code-CAD libraries are Apache-2.0, actively maintained and pip-installable with prebuilt OCCT wheels on Windows x64, macOS (Apple Silicon and Intel) and Linux (x86_64 and aarch64). build123d 0.15.0 (18 Dec 2026) is moving fastest, with joints, materials, mass properties and STEP/glTF/3MF export, but it is pre-1.0 and has just switched to a two-month-old binding (`nanocct`); CadQuery 2.8.0 is steadier but its stable release still targets OCCT 7.9.

### Cited Findings
**CadQuery**
- Version 2.8.0 uploaded 2026-06-21; Python >=3.11; licence "Apache Public License 2.0" — [PyPI cadquery](https://pypi.org/project/cadquery/).
- 2.8.0 requires `cadquery-ocp<8.0,>=7.9.3.1` plus `ezdxf`, `multimethod`, `nlopt`, `runtype`, `casadi`, `trame`, `trame-vtk`, `trame-components`, `trame-vuetify`, `pyparsing`, `scipy`, `numba` — [PyPI cadquery JSON](https://pypi.org/pypi/cadquery/json). The development branch (2.9.0dev) pins `cadquery-ocp==8.0.1.1` — [cadquery setup.py](https://raw.githubusercontent.com/CadQuery/cadquery/master/setup.py).
- 2.8.0 highlights: "Free function API is not considered experimental anymore"; "Moved to OCP 7.9"; "Added history support and set operations for selector combining to the free function API"; "STEP import and export unit support"; "Propagation of subshape names to geometric STEP entities" — [cadquery changes.md](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md).
- 2.7.0: "Enable bidirectional mapping of subshapes"; "Add Basic Materials Functionality"; "Materials Support for STEP Import/Export". 2.6.0: "STEP/XBF/XML export for assemblies including names, layers and colors" and matching import — [cadquery changes.md](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md).
- Formats: import DXF, STEP, XML (XCAF), XBF; export DXF, SVG, STEP, STL, AMF, TJS, VRML, VTP, 3MF, glTF, XML, XBF; glTF "is only available for assemblies"; "CadQuery does not support any formats that carry parametric data with them at this time. The only format that is fully parametric is CadQuery's own Python format" — [cadquery importexport.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/importexport.rst).
- STEP units: "By default, unit conversion to millimeters is applied" on import; export defaults to millimetres with `unit`/`outputUnit` options — [cadquery importexport.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/importexport.rst).
- Assembly constraints: Point, Axis, Plane, PointInPlane, PointOnLine, FixedPoint, FixedRotation, FixedAxis. `solve()` sets up "an optimization problem. Each constraint provides a cost function ... The solver varies the location of the assembly's children and attempts to minimize the sum of all cost functions" — [cadquery assy.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/assy.rst).

**build123d**
- Version 0.15.0 uploaded 2026-12-18; licence Apache-2.0; Python >=3.12 — [PyPI build123d](https://pypi.org/project/build123d/), [pyproject.toml](https://raw.githubusercontent.com/gumyr/build123d/dev/pyproject.toml).
- 0.15.0: "build123d now runs on `nanocct`, the nanobind binding of Open CASCADE," replacing `cadquery-ocp`; "Python 3.12 is now the minimum"; "one stable-ABI wheel per platform serves every Python from 3.12 up". Breaking changes in the same release include `matrix_of_inertia`, `principal_properties` and `static_moments` now using material density and returning grams and millimetres. 0.14.0 (04 Dec): "Operations that leave nothing now return an empty shape of the right class instead of `None`"; new `BuildSheet` sheet-metal builder — [build123d releases](https://github.com/gumyr/build123d/releases).
- Dependencies: `nanocct >= 8.0.2.1, < 8.1`, `numpy`, `svgpathtools`, `anytree`, `ezdxf`, `fonttools`, `ipython`, `ocpsvg`, `ocp_gordon`, `trianglesolver`, `scipy`, `webcolors`, `requests`, `lib3mf` (or `py-lib3mf` on Linux aarch64), `bd_materials`, `threejs-materials` — [pyproject.toml](https://raw.githubusercontent.com/gumyr/build123d/dev/pyproject.toml).
- Formats (project's own table): STEP holds exact geometry, colour, labels/tree and units; BREP holds exact geometry only; 3MF triangle meshes with colour, labels and units; STL triangles only; glTF "triangle meshes with materials" (export only); OBJ export only; SVG and DXF for 2D. Functions: `export_step`, `import_step`, `export_brep`, `import_brep`, `export_stl`, `import_stl`, `export_gltf`, `export_obj`, `Mesher` (3MF/STL), `import_svg`, `import_dxf`, `detect_primitives` — [import_export how-to](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst), [import_export reference](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/import_export.rst).
- "`import_step` converts to millimetres as it reads"; a mesh "cannot be turned back into the surfaces it was made from" — [import_export how-to](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst).
- Assemblies: "an assembly is a `Compound` with children. Every shape can have a `label`, a `parent` and `children`"; `copy.copy` "makes a new shape that shares the geometry of the original"; `do_children_intersect()` checks collisions; a deep-copied 100-screw assembly "takes about 5 seconds to run (on an older computer) and produces a file of size 51938 KB" (shallow copies avoid this) — [assemblies how-to](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/assemblies.rst).
- Joints: `RigidJoint`, `RevoluteJoint`, `LinearJoint`, `CylindricalJoint`, `BallJoint`, each attaching parts with explicit position/angle arguments — [joints reference](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/joints.rst).
- No general solver by design: the page "Constraints without a solver" says geometry "is defined precisely at creation time using coordinates, parameters and explicit geometric relationships in code" with "targeted, local geometric solvers" in place of "a general-purpose sketch solver" — [constraints explanation](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/explanation/constraints.rst).
- Materials and mass: `part.material = metals.aluminum()` (default grade 6061-T6), `part.mass()`, `part.material.material.density`; materials come from `bd_materials`, "which is installed with build123d" — [materials how-to](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/materials.rst). 0.15.0 adds density-weighted `center()` and `radius_of_gyration` for assemblies where every part has a material — [build123d releases](https://github.com/gumyr/build123d/releases).
- Selection stability: "Sort, group or filter first, so that the selection" names the intended edge "whatever else changes"; `Select.LAST` / `Select.NEW` return what the last operation made — [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst).
- conda-forge build123d is stale at 0.9.1 (modified 2026-05-09) — [conda-forge build123d](https://anaconda.org/conda-forge/build123d).
- Documentation inconsistency: the installation page says "build123d requires Python 3.11 to 3.14" while the package metadata requires >=3.12 — [installation.rst](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/getting_started/installation.rst), [pyproject.toml](https://raw.githubusercontent.com/gumyr/build123d/dev/pyproject.toml).

**Bindings**
- `cadquery-ocp` 8.0.1.1.0 (2026-10-05), Apache-2.0, Python 3.11–3.14; wheels for macOS arm64 and x86_64, manylinux_2_28 x86_64 and aarch64, and win_amd64; wheel size about 48–68 MB; a `cadquery-ocp-novtk` variant exists — [PyPI cadquery-ocp](https://pypi.org/project/cadquery-ocp/), [PyPI cadquery-ocp-novtk](https://pypi.org/project/cadquery-ocp-novtk/).
- OCP is a "Python wrapper for OCCT using pybind11"; generated sources are Apache-2.0, bundled OCCT headers LGPL-2.1 with exception — [OCP README](https://raw.githubusercontent.com/CadQuery/OCP/master/README.md). conda-forge `ocp` 8.0.2.0 covers linux-64, linux-aarch64, osx-64, osx-arm64, win-64 — [conda-forge ocp](https://anaconda.org/conda-forge/ocp).
- `nanocct` 8.0.2.2 (2026-12-14): "nanobind (stable ABI) Python bindings for Open CASCADE Technology, 1:1 with the OCCT API"; first PyPI release 2026-10-10; one `cp312-abi3` wheel each for macOS arm64, macOS x86_64, manylinux_2_28 x86_64 and aarch64, win_amd64, and a `pyemscripten_2026_0_wasm32` wheel; about 50–55 MB (30 MB for WebAssembly); depends only on numpy — [PyPI nanocct](https://pypi.org/project/nanocct/).
- nanocct wraps OCCT 8.0.2 without VTK; 8.0.2.2 changed "the signatures of 324 members"; build123d's test suite gives "the same outcome, test by test, as with the OCP bindings" — [nanocct repository](https://github.com/build123d/nanocct).
- Neither binding publishes a Windows ARM64 wheel — [PyPI cadquery-ocp](https://pypi.org/project/cadquery-ocp/), [PyPI nanocct](https://pypi.org/project/nanocct/).
- `pythonocc-core` (the third binding) is on conda-forge at 8.0.1.2, LGPL-3.0-or-later; its PyPI entry is an unusable placeholder (version 0.16, no files) — [conda-forge pythonocc-core](https://anaconda.org/conda-forge/pythonocc-core), [PyPI pythonocc-core](https://pypi.org/project/pythonocc-core/).

**Viewers and tessellation**
- `three-cad-viewer` 5.2.2 (2026-12-01), MIT: "A CAD viewer component based on three.js" that displays tessellated shapes defined by `vertices`, `triangles`, `normals` and `edges`, arranged as a hierarchical tree with per-leaf visibility states — [npm three-cad-viewer](https://www.npmjs.com/package/three-cad-viewer), [three-cad-viewer README](https://raw.githubusercontent.com/bernhard-42/three-cad-viewer/master/Readme.md).
- `ocp-tessellate` 3.7.0 (2026-11-20) and `ocp-vscode` 4.4.0 (2026-12-01), both Apache-2.0 — [PyPI ocp-tessellate](https://pypi.org/project/ocp-tessellate/), [PyPI ocp-vscode](https://pypi.org/project/ocp-vscode/). OCP CAD Viewer shows CadQuery and build123d objects "via the three-cad-viewer viewer component" — [ocp-vscode README](https://raw.githubusercontent.com/bernhard-42/vscode-ocp-cad-viewer/main/README.md).
- `ocp-viewer` 1.4.0 (2026-12-01), Apache-2.0: "The standalone OCP CAD viewer", started with `ocp-viewer`, serving "by default `http://127.0.0.1:3939`"; "needs no particular editor" — [PyPI ocp-viewer](https://pypi.org/project/ocp-viewer/), [build123d installation](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/getting_started/installation.rst).
- Yet Another CAD Viewer: glTF-based web viewer with selection of "faces, edges, vertices and locations", measurement, and an in-browser build123d playground powered by OCP.wasm — [YACV README](https://raw.githubusercontent.com/yeicor-3d/yet-another-cad-viewer/master/README.md).
- `cascadio` 0.1.1 (2026-07-28), MIT: converts STEP/IGES bytes to GLB with OCCT; `include_brep=True` adds "for every triangle, which CAD face it came from and the exact plane, cylinder, cone, sphere or torus of that face"; each conversion runs in a separate locked-down worker with timeout and memory limit — [PyPI cascadio](https://pypi.org/project/cascadio/), [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md).

### Inferences
- For a Python back end, build123d is the better fit for Cortexa's needs (labels/tree, joints, materials with density, mass properties, 3MF/glTF/STEP in one package, OCCT 8.0.2). CadQuery is the conservative alternative with a true constraint-based assembly solver. Both sit on the same kernel, so B-rep data (STEP/BREP) moves between them.
- build123d's risk is churn: two releases in December 2026 each carried breaking changes, the binding was replaced in 0.15.0, and nanocct itself is ten weeks old. Pin exact versions (build123d, nanocct) in a lock file and record them in every design revision.
- The viewer stack (ocp-tessellate → three-cad-viewer) is reusable inside a React/Three.js front end because three-cad-viewer is an MIT JavaScript component that consumes plain tessellation data; Cortexa could also write its own tessellation-to-Three.js bridge, which is not a large task.
- Windows-on-ARM machines would have to run the x64 Python build under emulation because no ARM64 wheels exist; this is untested.

### Gaps
- No hands-on test of install time, import time or tessellation speed was made; no performance figures are offered.
- What `detect_primitives` in build123d does was not read (only its name appears in the reference index).
- CadQuery's sketch-constraint capability (`Sketch.constrain/solve`) was not re-verified in this pass.
- Whether CadQuery will ship a stable release on OCCT 8 before Cortexa's build starts is unknown.

## 4. Browser-side kernels: opencascade.js, replicad, Chili3D, CascadeStudio, JSCAD, Manifold, Rust kernels

### Takeaway
In the browser, the only exact-geometry option is still OCCT compiled to WebAssembly, and the original `opencascade.js` project is dormant (last commit March 2023, OCCT 7.6.2); newer builds (replicad's, Chili3D's, CascadeStudio's, `occt-wasm`) carry it forward. Pure-Rust kernels are not ready (Fornjot shut down, truck's crates unreleased since 2024), and JSCAD/Manifold are mesh modellers, not B-rep.

### Cited Findings
- **opencascade.js**: npm `latest` is 1.1.1 (2020-09-27); newest publish is `2.0.0-beta.b5ff984` (2023-03-23); licence LGPL-2.1-only — [npm opencascade.js](https://www.npmjs.com/package/opencascade.js). README badge shows OCCT 7.6.2 — [opencascade.js README](https://raw.githubusercontent.com/donalffons/opencascade.js/master/README.md). Most recent commit 27 March 2023; repository not archived; 52 open issues — [opencascade.js commits](https://github.com/donalffons/opencascade.js/commits/master), [repository](https://github.com/donalffons/opencascade.js).
- **replicad** 1.2.2 (2026-12-09), MIT: "The library to build browser based 3D models with code"; "an abstraction over opencascade" — [npm replicad](https://www.npmjs.com/package/replicad), [replicad README](https://raw.githubusercontent.com/sgenoud/replicad/main/README.md). It ships its own kernel build, `replicad-opencascadejs` 1.2.1 (2026-11-06), LGPL-2.1-only, "OpencascadeJS custom build for replicad" — [npm replicad-opencascadejs](https://www.npmjs.com/package/replicad-opencascadejs). The only building tool is "a simple online workbench to play with the replicad API" — [replicad docs](https://replicad.xyz/docs/intro).
- **Chili3D** 0.8.0 (30 Oct, year inferred 2026): "An open-source, browser-based 3D CAD for AI-assisted, parametric and direct modeling"; TypeScript, Three.js 0.184, "OpenCascade 8.0.1 (OCCT) compiled to WebAssembly via Emscripten", 2D sketch constraints solved by an embedded solver called "garlic"; feature list (extrude, revolve, loft, sweep, hole, shell, fillet, chamfer, boolean, pattern...) replayed on rebuild; "Stable References" by tracked identity; import/export of STEP, IGES, BREP and STL; storage in IndexedDB; licence AGPL-3.0 with "commercial licensing options" and a commercial "Chili3D Pro" edition — [Chili3D README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md), [Chili3D LICENSE](https://raw.githubusercontent.com/xiangechen/chili3d/main/LICENSE), [Chili3D repository](https://github.com/xiangechen/chili3d).
- Chili3D 0.8.0 release notes: "Documents that use the new parametric features are 0.8.0-only"; "No migration is performed — keep a STEP export of important models"; "Degenerate geometry no longer aborts the whole WASM module" — [Chili3D releases](https://github.com/xiangechen/chili3d/releases).
- **CascadeStudio** 2.0.0, MIT: "A Full Live-Scripted CAD Kernel and IDE in the Browser" on "OCCT 8.0"; script-driven (JavaScript or OpenSCAD syntax); STEP/IGES/STL import, STEP/STL/OBJ export; a reusable `cascade-core` npm package (2.0.6, 2026-04-06) — [CascadeStudio README](https://raw.githubusercontent.com/zalo/CascadeStudio/master/README.md), [npm cascade-core](https://www.npmjs.com/package/cascade-core).
- **occt-wasm** 5.28.0 (npm, 2026-12-15; first published 2026-03-27): "OpenCascade (OCCT) V8 compiled to WebAssembly, with a TypeScript API and Web Worker support"; about 4.5 MB with brotli; 170+ methods including XCAF assemblies and STEP/STL/glTF/BREP I/O; no IGES; requires WASM SIMD, tail calls and wasm exceptions; licence "(MIT OR Apache-2.0) AND LGPL-2.1-only WITH OCCT-exception-1.0" — [occt-wasm README](https://raw.githubusercontent.com/andymai/occt-wasm/main/README.md), [npm occt-wasm](https://www.npmjs.com/package/occt-wasm).
- **brepjs** 20.32.3 (2026-12-22), Apache-2.0: TypeScript B-rep API over occt-wasm; "brepjs is only a programmatic API. It has no visual editor, viewport, or file picker"; first published 2026-02-02 with 578 published versions since — [brepjs README](https://raw.githubusercontent.com/andymai/brepjs/main/README.md), [npm brepjs](https://www.npmjs.com/package/brepjs).
- **occt-import-js** 0.0.23 (2024-12-03), LGPL-2.1: reads BREP, STEP and IGES in the browser and returns triangulated JSON; import only — [npm occt-import-js](https://www.npmjs.com/package/occt-import-js), [occt-import-js README](https://raw.githubusercontent.com/kovacsv/occt-import-js/main/README.md).
- **JSCAD** `@jscad/modeling` 2.13.0 (2026-02-22), MIT; a 3.0 alpha line exists (`3.0.8-alpha.0`, 2026-11-07); "modular, browser and command line tools for creating parametric 2D and 3D designs with JavaScript code" — [npm @jscad/modeling](https://www.npmjs.com/package/@jscad/modeling), [JSCAD README](https://raw.githubusercontent.com/jscad/OpenJSCAD.org/master/README.md).
- **Manifold** 4.0.0 (2026-12-09), Apache-2.0, npm `manifold-3d` and PyPI `manifold3d`: "a geometry library dedicated to creating and operating on manifold triangle meshes"; "guaranteed manifold output"; "you'll get an error status if the imported mesh isn't manifold"; "The published WASM package is serial, but still fast" — [Manifold README](https://raw.githubusercontent.com/elalish/manifold/master/README.md), [npm manifold-3d](https://www.npmjs.com/package/manifold-3d), [PyPI manifold3d](https://pypi.org/project/manifold3d/). 4.0 is a breaking release (precision, tracking and normals changed) — [Manifold migrating guide](https://raw.githubusercontent.com/elalish/manifold/master/docs/migrating.md).
- **truck** (Rust), Apache-2.0: latest crates `truck-modeling` 0.6.0, `truck-shapeops` 0.4.0, `truck-stepio` 0.3.0, all last published 2024-09-20 — [crates.io truck-modeling](https://crates.io/crates/truck-modeling), [truck README](https://raw.githubusercontent.com/ricosjp/truck/master/README.md). The repository still receives commits (latest 21 Dec 2026), mostly "cargo upgrade" dependency updates — [truck commits](https://github.com/ricosjp/truck/commits/master).
- **Fornjot** (Rust), 0BSD: "This project has been shut down. Its goals were never reached."; last release 0.49.0 (2024-03-21) — [Fornjot README](https://raw.githubusercontent.com/hannobraun/fornjot/main/README.md), [Fornjot changelog](https://raw.githubusercontent.com/hannobraun/fornjot/main/CHANGELOG.md).
- nanocct's WebAssembly wheel and OCP.wasm mean build123d itself can run in a browser under Pyodide — [PyPI nanocct](https://pypi.org/project/nanocct/), [YACV README](https://raw.githubusercontent.com/yeicor-3d/yet-another-cad-viewer/master/README.md).

### Inferences
- None of the browser libraries is a "foundation for an interactive modeller" in the sense of supplying sketcher, constraint editing and feature tree, except Chili3D (AGPL) and CascadeStudio/replicad (script-only). A browser kernel solves geometry, not interaction design.
- Cortexa already has a local Python back end, so a second OCCT inside the browser duplicates the kernel, adds a 4–50 MB WebAssembly payload and creates two places where geometry can disagree. The cleaner design is one kernel (Python), with the browser doing display and picking only. A browser kernel is justified later only if drag-time previews through the back end prove too slow, which must be measured, not assumed.
- Manifold is useful for exactly one Cortexa job: robust Booleans and repair on imported meshes (through `manifold3d` or trimesh), clearly labelled as mesh edits.
- brepjs and occt-wasm are under a year old with extremely high release churn; treat them as unproven.

### Gaps
- Which OCCT version `replicad-opencascadejs` 1.2.1 wraps was not found.
- The licence of Chili3D's vendored "garlic" solver was not checked.
- No measurement of WebAssembly OCCT performance versus native was found or made.

## 5. 2D sketch constraint solving

### Takeaway
Two reusable solvers exist: `planegcs` (FreeCAD's sketch solver compiled to WebAssembly, LGPL, maintained) and SolveSpace's solver library (GPL-3.0, 2D and 3D). planegcs is the licence-compatible choice for a browser sketcher; a solver is only one part of a sketcher, and build123d deliberately works without one.

### Cited Findings
- `@salusoft89/planegcs` 1.3.0 (2026-10-05): "a 2D geometric constraint solver from FreeCAD ... a port of the C++ code to WebAssembly, so that it can be used in the browser or node environments"; numeric methods "`DogLeg`, `Levenberg-Marquardt`, `BFGS` or `SQP`"; supports points, lines, circles, arcs, ellipses, hyperbola/parabola and arcs, B-splines, "All constraints from planegcs", driving and non-driving constraints; "Higher-level data model (WIP)"; no support yet for "constraints referencing other constraints" — [planegcs README](https://raw.githubusercontent.com/Salusoft89/planegcs/main/README.md), [npm @salusoft89/planegcs](https://www.npmjs.com/package/@salusoft89/planegcs).
- planegcs licence: npm metadata `LGPL-2.0-or-later`; the repository LICENSE file is the LGPL 2.1 text — [npm @salusoft89/planegcs](https://www.npmjs.com/package/@salusoft89/planegcs), [planegcs LICENSE](https://raw.githubusercontent.com/Salusoft89/planegcs/main/LICENSE).
- SolveSpace 3.3 is the latest release (21 Oct, year inferred 2026); "Some small improvements in the web version, including making it multi threaded" — [SolveSpace releases](https://github.com/solvespace/solvespace/releases). Licence GPL version 3 — [SolveSpace COPYING](https://raw.githubusercontent.com/solvespace/solvespace/master/COPYING.txt).
- The solver library works on parameters, entities and constraints in groups; "a point in three-space is represented by three parameters"; initial guesses decide "which solution gets chosen when (finitely many) multiple solutions exist" — [SolveSpace exposed/DOC.txt](https://raw.githubusercontent.com/solvespace/solvespace/master/exposed/DOC.txt).
- Packaged forms: npm `slvs` (`stable` tag 3.3.0, 2026-10-21, "GNU GPL V3"); PyPI `python-solvespace` 3.0.8 (2022-11-11, GPLv3+, wheels for Windows and macOS only); PyPI `py-slvs` 1.0.6 (2023-03-17, GPL 3.0, wheels including macOS arm64 and Linux aarch64) — [npm slvs](https://www.npmjs.com/package/slvs), [PyPI python-solvespace](https://pypi.org/project/python-solvespace/), [PyPI py-slvs](https://pypi.org/project/py-slvs/).
- Dune 3D uses "solvespace's solver" directly and "had to patch the solver to make it sufficiently fast" — [Dune 3D README](https://raw.githubusercontent.com/dune3d/dune3d/main/README.md).
- build123d's position: "robust, maintainable sketches without the overhead and fragility of a general-purpose sketch solver" — [build123d constraints explanation](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/explanation/constraints.rst).
- General limitation of solver-driven sketching: it is "typically strongest for lines and circular arcs, with more limited and less robust behaviour for ellipses, splines and other higher-order curves" — [build123d constraints explanation](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/explanation/constraints.rst).

### Inferences
- A freehand constrained sketcher (draw roughly, then constrain) is the single most expensive interface component of a parametric modeller: it needs the solver plus dragging, snapping, auto-constraints, over/under-constraint diagnosis and dimension editing. planegcs supplies only the first.
- For a non-engineer, dimension-driven profile forms (rectangle, circle, slot, polygon, imported DXF/SVG outline, each with exact numeric fields) cover most early needs without a solver. A planegcs-based sketcher is a sensible later phase, not a prototype item.
- SolveSpace's GPL-3.0 solver should not be linked into Cortexa's code unless the owner accepts GPL terms for any future sharing; planegcs (LGPL) avoids that question.

### Gaps
- No independent benchmark compares planegcs and SolveSpace solver robustness.
- planegcs's degrees-of-freedom/redundancy diagnostics API was not examined in detail.

## 6. Existing open-source web CAD applications to study or adapt, and licence implications

### Takeaway
Chili3D is the closest existing architecture to "interactive parametric CAD in web technology" but is AGPL-3.0; the MIT/Apache projects worth studying are CascadeStudio, replicad, three-cad-viewer and the new Rust application SolidCraft. Several earlier attempts (CADmium, Fornjot, BREP.io's JavaScript kernel) have been abandoned, which is itself evidence of how hard the problem is.

### Cited Findings
| Project | Licence | Status (22 Dec 2026) | What it is | Source |
|---|---|---|---|---|
| Chili3D 0.8.0 | AGPL-3.0 (commercial licence offered; `cpp/` module LGPL-3.0) | Active; 1,366 commits | Browser CAD: OCCT 8.0.1 WASM + Three.js + sketch solver + feature list; monorepo with `core`, `wasm`, `parametric`, `three`, `storage`, `ui` packages | [README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md), [repo](https://github.com/xiangechen/chili3d) |
| CascadeStudio 2.0.0 | MIT | Active (cascade-core 2.0.6, Apr 2026) | Script IDE on OCCT 8.0 WASM; "Modeling History Timeline" | [README](https://raw.githubusercontent.com/zalo/CascadeStudio/master/README.md) |
| replicad 1.2.2 | MIT (kernel build LGPL-2.1-only) | Active | Code-CAD library + workbench | [npm](https://www.npmjs.com/package/replicad) |
| JSCAD 2.x | MIT | Active, "maintained by user group" | Mesh/CSG code-CAD, self-hostable web UI | [README](https://raw.githubusercontent.com/jscad/OpenJSCAD.org/master/README.md) |
| SolidCraft 0.69.0 | MIT OR Apache-2.0 | Active; described in Oct 2026 as "still in early development" | "Open-source parametric 3D CAD for Windows, macOS, Linux and the web", written in Rust with its own kernel layer; "every action is a command you can script from the CLI or Python"; built-in MCP server; STEP, IGES, 3MF, STL, OBJ, glTF and OpenUSD in and out; FreeCAD files in | [README](https://raw.githubusercontent.com/tangency-labs/solidcraft/main/README.md), [Cargo.toml](https://raw.githubusercontent.com/tangency-labs/solidcraft/main/Cargo.toml), [Hackaday](https://hackaday.com/2026/10/17/solidcraft-is-parametric-automation-friendly-cad-for-desktop-and-browser/) |
| Zoo Design Studio | MIT (app and KCL language) | Active | Hybrid code/GUI CAD, but "The 3D view in Design Studio is just a video stream from our hosted geometry engine" | [README](https://raw.githubusercontent.com/KittyCAD/modeling-app/main/README.md), [LICENSE](https://raw.githubusercontent.com/KittyCAD/modeling-app/main/LICENSE) |
| Dune 3D | (desktop, GTK4; licence not checked) | Active | Desktop parametric CAD: OCCT + SolveSpace solver | [README](https://raw.githubusercontent.com/dune3d/dune3d/main/README.md) |
| SolveSpace 3.3 | GPL-3.0 | Active; has a web build | Parametric 2D/3D CAD with its own kernel; no STEP import, no fillets (per Dune 3D's author) | [releases](https://github.com/solvespace/solvespace/releases), [Dune 3D README](https://raw.githubusercontent.com/dune3d/dune3d/main/README.md) |
| CADmium | (not checked) | "This repo is inactive. No PRs or issues will be accepted." | Browser CAD on truck; "Early prototype" | [README](https://raw.githubusercontent.com/CADmium-Co/CADmium/main/README.md) |
| BREP.io (JS) | MIT-style text; "dual-licensing strategy" | "This project is deprecated"; successor rewritten in Rust | Mesh-based feature CAD in the browser | [README](https://raw.githubusercontent.com/mmiscool/BREP/master/README.md) |
| Fornjot | 0BSD | "This project has been shut down. Its goals were never reached." | Rust B-rep kernel | [README](https://raw.githubusercontent.com/hannobraun/fornjot/main/README.md) |

- Design idea shared by Zoo and SolidCraft: "All GUI (or point-and-click) interactions should be actions performed on this code representation under the hood" — [Zoo README](https://raw.githubusercontent.com/KittyCAD/modeling-app/main/README.md); "Everything the user can do in SolidCraft is a command with JSON parameters" — [Hackaday](https://hackaday.com/2026/10/17/solidcraft-is-parametric-automation-friendly-cad-for-desktop-and-browser/).
- SolidCraft file-compatibility policy: "Current builds upgrade older design formats on open. A design saved in a newer format opens with a warning" — [SolidCraft ROADMAP](https://raw.githubusercontent.com/tangency-labs/solidcraft/main/ROADMAP.md).
- Chili3D architecture detail worth studying: abstract `IShape`/`IShapeFactory` interfaces in `core`, with the OCCT implementation isolated in a `wasm` package, a transaction-based undo/redo stack, and tracked sub-shape references (`EdgeRef`, `ProfileRef`) in the `parametric` package — [Chili3D README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md).

### Inferences
- Copyleft and private use: GPL and AGPL obligations attach to conveying the software to others (and, for AGPL, to letting others use a modified version over a network). A private, single-user, never-distributed application does not trigger them. The practical consequence is different: copying Chili3D code into Cortexa would make Cortexa's combined work AGPL for any future sharing, and would mix an AI-assisted codebase with a licence the owner did not choose. Reading Chili3D's architecture for ideas is fine; copying its code should be a recorded, deliberate decision. Not legal advice.
- SolidCraft is the most interesting newcomer because it is permissively licensed, scriptable by CLI/Python and reads FreeCAD files, but it is version 0.x with its own young kernel. It belongs on a watch list as a possible future "external CAD program" alongside FreeCAD, not in the prototype.
- Zoo's design depends on a hosted engine, so it fails Cortexa's local-first requirement regardless of licence.

### Gaps
- SolidCraft's kernel robustness, STEP fidelity and Python API were not tested and are documented only by the project itself; the `LICENSE` file path returned 404 (the README names `LICENSE-MIT` and `LICENSE-APACHE`).
- Licences of Dune 3D and CADmium were not checked.
- Other projects surfaced by search (FluidCAD, 3DCad Studio, JSketcher) were not examined.

## 7. File formats: what each preserves, libraries, units and scale pitfalls

### Takeaway
STEP is the only widely supported open format that preserves exact geometry together with assembly structure, names, colours and declared units; none of the formats carries parametric feature history. glTF is the right display format (metres, +Y up), 3MF the right mesh-with-units format, and STL/OBJ carry no units at all, so every import must record the unit assumption explicitly.

### Cited Findings
| Format | Exact (B-rep) geometry | Assembly tree / instances | Colours | Materials | Parametric history | Units | Source |
|---|---|---|---|---|---|---|---|
| STEP (AP203/AP214/AP242) | Yes | Yes | Yes (via XDE) | Limited; CadQuery 2.7 added "Materials Support for STEP Import/Export" | No | Declared in file | [build123d format table](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst), [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html), [cadquery changes](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md) |
| IGES | OCCT reads and writes it (geometry-type detail not sourced here) | Names, colours, layers via XDE | Yes | No | No | Not sourced here | [OCCT DE Wrapper](https://occt3d.com/dev/doc/overview/html/occt_user_guides__de_wrapper.html), [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html) |
| BREP (OCCT native) | Yes | No ("without their labels, colours or tree") | No | No | No | None | [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst) |
| XBF/XML (OCCT XCAF) | Yes | Yes | Yes | — | No | — | [cadquery importexport](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/importexport.rst) |
| STL | No (triangles) | No | No | No | No | None: "no colour, no names and no units" | [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst) |
| OBJ | No (triangle meshes with texture coordinates) | No | No (build123d's exporter writes no `.mtl`) | No | No | None | [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst) |
| glTF / GLB | No (triangle meshes) | Node hierarchy | Yes | PBR metallic-roughness | No | Metres | [glTF 2.0 specification](https://raw.githubusercontent.com/KhronosGroup/glTF/main/specification/2.0/Specification.adoc) |
| 3MF | No (triangle meshes) | Components and build items | Yes | Properties on objects/triangles | No | `unit` attribute, default millimetre | [3MF Core Specification](https://raw.githubusercontent.com/3MFConsortium/spec_core/master/3MF%20Core%20Specification.md) |
| USD | No (general knowledge; not sourced here) | Yes (general knowledge) | Yes (general knowledge) | Yes (general knowledge) | No | `metersPerUnit`, fallback 0.01 (sourced) | [OpenUSD metrics.h](https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/pxr/usd/usdGeom/metrics.h) |
| FCStd (FreeCAD) | Yes (.brp inside) | Yes | Yes (GuiDocument.xml) | Not checked | Yes (FreeCAD only) | FreeCAD internal | [File Format FCStd (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/File_Format_FCStd.html) |

- glTF: "glTF uses a right-handed coordinate system"; "glTF defines +Y as up"; "The units for all linear distances are meters" — [glTF 2.0 specification](https://raw.githubusercontent.com/KhronosGroup/glTF/main/specification/2.0/Specification.adoc).
- 3MF: `unit` "Specifies the unit used to interpret all vertices, locations, or measurements in the model. Valid values are micron, millimeter, centimeter, inch, foot, and meter", default `millimeter`; right-handed with z "increasing to the top" — [3MF Core Specification](https://raw.githubusercontent.com/3MFConsortium/spec_core/master/3MF%20Core%20Specification.md).
- USD: "If a UsdStage has no authored *metersPerUnit* we fall back to the value ... centimeters, i.e. 0.01" — [OpenUSD metrics.h](https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/pxr/usd/usdGeom/metrics.h).
- STEP application protocols: AP 203 is "Configuration controlled 3D designs of mechanical parts and assemblies"; AP 214 is "Core data for automotive mechanical design processes"; AP 242 edition 1 (December 2014) "was created by merging" AP 203 and AP 214 and added geometric dimensioning and tolerancing, kinematics and tessellation; edition 2 (April 2020) added electrical wire harnesses and enhancements to 3D tolerancing and composite design — [Wikipedia, ISO 10303](https://en.wikipedia.org/wiki/ISO_10303).
- Scale pitfalls documented by the libraries: CAD files "are almost always Z-up" while glTF is Y-up, so cascadio offers `y_up=True` — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md); a STEP file written in inches "would come back 25.4 times as large" when read into millimetres — [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst); for STL, "Whoever reads it has to be told, or guess, what one unit of length is" — [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst).
- Libraries, Python side: OCCT via OCP/nanocct (STEP, IGES, BREP, XBF, glTF, OBJ, STL, VRML; PLY write) — [OCCT DE Wrapper](https://occt3d.com/dev/doc/overview/html/occt_user_guides__de_wrapper.html). `trimesh` 5.2.6 (2026-12-21), MIT: imports "binary/ASCII STL, Wavefront OBJ, ASCII OFF, binary/ASCII PLY, GLTF/GLB 2.0, 3MF, XAML, 3DXML", exports "GLB/GLTF, binary STL, binary PLY, ASCII OFF, OBJ, COLLADA"; STEP loading goes through cascadio; "Loading an untrusted mesh is like running untrusted code" — [trimesh README](https://raw.githubusercontent.com/mikedh/trimesh/main/README.md), [PyPI trimesh](https://pypi.org/project/trimesh/).
- `lib3mf` 2.5.0 (2026-02-23) has wheels for macOS universal2, manylinux x86_64 and win_amd64 only — [PyPI lib3mf](https://pypi.org/project/lib3mf/). `usd-core` 26.11 (2026-10-21) declares licence `LicenseRef-TOST-1.0` — [PyPI usd-core](https://pypi.org/project/usd-core/).
- Assimp: "supports more than 40 file formats for import"; "modified, 3-clause BSD" licence — [Assimp README](https://raw.githubusercontent.com/assimp/assimp/master/Readme.md).
- `meshio` 5.3.5, MIT, converts simulation mesh formats (Abaqus, Gmsh, Nastran, VTK/VTU, ...); last release 2024-01-31 — [PyPI meshio](https://pypi.org/project/meshio/), [meshio README](https://raw.githubusercontent.com/nschloe/meshio/main/README.md).
- Browser side: three.js 0.188.0 (2026-12-21), MIT, ships `GLTFLoader`, `STLLoader`, `OBJLoader`, `3MFLoader`, `USDLoader`, `USDZLoader`, `PLYLoader`, `VRMLLoader` and `DRACOLoader` in `examples/jsm/loaders` (files confirmed present) — [npm three](https://www.npmjs.com/package/three), [three.js loaders directory](https://github.com/mrdoob/three.js/tree/dev/examples/jsm/loaders). `occt-import-js` reads STEP/IGES/BREP with a `linearUnit` option (default millimetre) — [occt-import-js README](https://raw.githubusercontent.com/kovacsv/occt-import-js/main/README.md).

### Inferences
- Recommended internal conventions: millimetres and Z-up inside the CAD back end (matching OCCT, CadQuery, build123d and 3MF defaults), with an explicit, tested conversion to metres/Y-up when writing GLB for the Three.js viewer and again when placing an asset in the solar-system scene. Store the unit and up-axis on every asset record.
- Import policy: STEP → exact, editable B-rep; IGES → B-rep of lower reliability (surfaces may need healing); STL/OBJ/glTF/3MF/USD → mesh assets flagged "mesh — no engineering parameters", with a mandatory unit prompt for STL/OBJ.
- Do all conversions in the Python back end; the browser should receive only GLB/tessellation. This avoids a second STEP reader (`occt-import-js`, stale since 2024) in the front end.
- USD is unnecessary for the engineering workshop; GLB covers display.

### Gaps
- The ISO 10303 statement that STEP carries no feature history is supported here by the CadQuery documentation ("does not support any formats that carry parametric data") and by the property table, not by an ISO source; ISO text was not consulted.
- IGES's standards status (last revision, supersession by STEP) was not sourced in this pass.
- Licence of `lib3mf` is not present in its PyPI metadata and was not checked elsewhere.
- OCCT's open-source USD/3MF/JT/DXF support (or its being commercial-only) was not confirmed.

## 8. Mesh versus B-rep: editability after import, mesh-to-solid reconstruction, repair tools

### Takeaway
An imported triangle mesh can be measured, transformed, cut, Boolean-combined and repaired, but it has no faces, dimensions or features to edit, and conversion to a faithful analytic solid works only for simple prismatic/mechanical shapes. Cortexa must present mesh assets as a separate, clearly labelled class and treat any "convert to solid" result as a new derived asset with a stated fitting error.

### Cited Findings
- "A *mesh* is an approximation in flat triangles, good for printing and display, and it cannot be turned back into the surfaces it was made from" — [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst).
- FreeCAD Part ShapeFromMesh produces "a compound of faces" by default, or "a compound of shells" when sewing with a tolerance; a solid requires a further Part MakeSolid step; "Analyzing and repairing the mesh object, if needed, should be done before launching this command"; "The sewing operation may be computationally demanding"; "Mesh objects have limited editing capabilities in FreeCAD" — [Part ShapeFromMesh (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Part_ShapeFromMesh.html).
- FreeCAD's Reverse Engineering workbench: "At the moment there isn't any functionality present in this workbench"; it "is used as a sandbox by the programmers" (one listed tool: approximate a B-spline surface) — [Reverse Engineering Workbench (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Reverse_Engineering_Workbench.html).
- Why reconstruction is hard: a reconstruction process "should extract primitives, like planes, spheres or cylinders, then it has to compute their boundaries and faces"; scanned meshes (many noisy points) and CAD-derived meshes (few exact points) need different treatment — [HAL lirmm-00857347](https://hal-lirmm.ccsd.cnrs.fr/lirmm-00857347/document).
- `mesh2cad` 0.43.0 (MIT; first release 2026-10-15, latest 2026-12-11; one maintainer), project's own description: "converts an STL, OBJ, or PLY mesh of a simple mechanical part into editable parametric CAD"; "fits planes, cylinders, spheres, cones, and constant-radius rounds"; it "does not recover organic or sculpted shapes, scans, or free-form surfaces"; when a fit is poor STEP output "falls back to a faceted solid that is still valid" — [PyPI mesh2cad](https://pypi.org/project/mesh2cad/).
- Self-reported test of another free tool on a 160,000-triangle organic part: 40,484 output faces, of which 331 were NURBS surfaces and the rest facets; commercial tools "split exact shapes from freeform areas and cover the freeform areas with four-sided patches" (author's own write-up, not independently verified) — [DEV Community, stl2step](https://dev.to/open-madscience/stl2step-37e3).
- A Sandia report set the goal "Given an STL file produce a light weight, approximating STEP file" and listed "Merge adjacent faces when possible" as future work — [OSTI 1508703](https://www.osti.gov/servlets/purl/1508703).
- Mesh Booleans: Manifold gives "guaranteed manifold output" but needs manifold input ("you'll get an error status if the imported mesh isn't manifold"; a `Merge` function fixes "slightly non-manifold meshes") — [Manifold README](https://raw.githubusercontent.com/elalish/manifold/master/README.md). trimesh does "Boolean operations on meshes ... using Manifold3D or Blender" — [trimesh README](https://raw.githubusercontent.com/mikedh/trimesh/main/README.md).
- Repair and analysis tools and licences: trimesh (MIT) can "Repair simple problems with triangle winding, normals, and quad/triangle holes" and "Check if a mesh is watertight, convex, etc." — [trimesh README](https://raw.githubusercontent.com/mikedh/trimesh/main/README.md); PyMeshLab 2025.7.post1 (2026-01-30), "GPL3", wheels for macOS arm64/x86_64, manylinux_2_35 x86_64/aarch64, win_amd64 — [PyPI pymeshlab](https://pypi.org/project/pymeshlab/); MeshLab source "is released under the GPL License" — [MeshLab README](https://raw.githubusercontent.com/cnr-isti-vclab/meshlab/main/README.md); Open3D 0.20.0, MIT — [PyPI open3d](https://pypi.org/project/open3d/); `pymeshfix` 0.18.1 (2026-04-23) — [PyPI pymeshfix](https://pypi.org/project/pymeshfix/); Blender (GPL) — [Blender COPYING](https://raw.githubusercontent.com/blender/blender/main/COPYING).
- Quad remeshing tools: Instant Meshes uses a BSD-style licence (redistribution permitted with notice) — [Instant Meshes LICENSE](https://raw.githubusercontent.com/wjakob/instant-meshes/master/LICENSE.txt); QuadWild is GPL-3.0 — [QuadWild LICENSE](https://raw.githubusercontent.com/nicopietroni/quadwild/master/LICENSE).
- A useful bridge for B-rep-derived display meshes: cascadio's `TM_brep_faces` glTF extension records the source CAD face and its analytic surface per triangle — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md).

### Inferences
- What Cortexa can honestly offer on a mesh asset: inspect, measure (bounding box, volume and mass only if watertight), scale with explicit unit choice, place, mirror, cut by plane, mesh Boolean with other bodies (attach a bracket, cut an opening), repair, decimate, and use as a visual or mass-envelope component in assemblies. What it cannot offer: change a hole diameter, wall thickness or fillet radius, or export meaningful STEP.
- A three-tier conversion workflow matches the evidence: (1) keep as mesh; (2) "faceted solid" (ShapeFromMesh-style sew: a valid but triangle-faced B-rep, heavy and uneditable in practice, useful only so OCCT Booleans can attach exact parts); (3) "reconstructed solid" by primitive fitting for simple mechanical parts, stored as a new asset version with the measured deviation and the tool/version used. Tier 3 tools (mesh2cad, brepjs-mesh2solid) are weeks to months old and should be treated as experimental.
- Quad-remesh plus NURBS surface fitting for organic shapes has no dependable open-source end-to-end pipeline in the sources found; exclude it from scope.
- GPL tools (PyMeshLab, MeshLab, Blender, QuadWild) should be invoked as separate programs if used at all; trimesh + manifold3d (MIT/Apache) cover the essential repair and Boolean needs inside the Python process.

### Gaps
- Point2CAD and other learning-based reconstruction methods were not found by search and were not evaluated.
- No independent accuracy evaluation of mesh2cad exists in the sources; all its claims are self-reported.
- `pymeshfix` licence is absent from its PyPI metadata and was not checked.

## 9. Assemblies: representation, joints and degrees of freedom, solvers, mass properties

### Takeaway
The standard representation (OCCT XDE, STEP, build123d, CadQuery, FreeCAD) is a tree of part definitions referenced by located instances; this maps directly onto Cortexa's "asset version + placement" model. Open-source joint solving exists in two forms, FreeCAD's Ondsel solver (LGPL, inside FreeCAD) and CadQuery's optimisation-based constraint solve (Apache), while build123d uses explicit joints with no solver; mass, centre of mass and inertia from B-rep with assigned density are available in build123d 0.15 and FreeCAD 26.3.

### Cited Findings
- XDE separates definition from placement: "XDE supports assemblies by separating shape definitions and their locations"; a shape is an assembly "if it is defined with Components"; each component references a shared shape with its own location — [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html).
- STEP carries "for an assembly, the tree of parts with their labels and colours" — [build123d import_export](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst).
- build123d: parts have `label`, `parent`, `children`, `location` and `global_location`; "A shape has only one parent, so putting a part into a second assembly takes it out of the first. Use a copy when the same part belongs in two places" — [build123d assemblies](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/assemblies.rst).
- build123d joints (Rigid, Revolute, Linear, Cylindrical, Ball) position one part against another through explicit `attach` parameters (angle, position) — [build123d joints reference](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/joints.rst).
- CadQuery solve: "The solver varies the location of the assembly's children and attempts to minimize the sum of all cost functions"; "In an underconstrained system the solver may not move an object"; initial locations "can cause the solver to converge on one" of several minima — [cadquery assy.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/assy.rst). Dependencies `nlopt` and `casadi` are installed for this — [cadquery setup.py](https://raw.githubusercontent.com/CadQuery/cadquery/master/setup.py).
- FreeCAD Assembly joints and degrees of freedom: 13 joint types plus grounding; the documentation reports cases where a joint "results in two redundantly constrained degrees of freedom" — [Assembly Workbench (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Assembly_Workbench.html).
- SolveSpace's library handles 3D entities and constraints and is GPL-3.0 — [SolveSpace DOC.txt](https://raw.githubusercontent.com/solvespace/solvespace/master/exposed/DOC.txt), [COPYING](https://raw.githubusercontent.com/solvespace/solvespace/master/COPYING.txt).
- Mass properties: build123d 0.15.0 — `matrix_of_inertia`, `principal_properties` and `static_moments` "now use material density and return grams and millimetres"; density-weighted `center()` and `radius_of_gyration` for assemblies — [build123d releases](https://github.com/gumyr/build123d/releases); `part.mass()` and `part.mass(Unit.LB, Unit.IN)` — [build123d materials](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/materials.rst).
- FreeCAD 26.3 Mass Properties command calculates "volume, mass, surface area, center of gravity, center of volume, and inertia" for parts and assemblies, with custom reference frames — [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- CadQuery changelog shows mass-property code still receiving fixes: "Fixed a bug in the calculation of the center of mass of a Compound"; "Added a `tolerance` parameters to the volume calculation" — [cadquery changes.md](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md).
- Interference: build123d `do_children_intersect()` — [build123d assemblies](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/assemblies.rst).

### Inferences
- Cortexa's own database should be the authority for assembly structure: `assembly_version` → list of `instance(part_asset_id, part_version_id, placement 4×4, joint definition, material override)`. The kernel is asked to build a compound from that table for display, mass properties and STEP export. This satisfies the brief's "reference a specific version without duplicating identity" better than any kernel-side document.
- For the prototype, placements set by "mate connector" style explicit joints (rigid, revolute, slider, cylindrical, ball, each with numeric offsets/angles) are enough and need no solver; degrees of freedom are then known by construction (rigid 0, revolute 1, slider 1, cylindrical 2, ball 3). A general mate solver with closed kinematic loops is a later, optional capability; CadQuery's solver or FreeCAD's Assembly workbench (via round trip) are the available routes.
- Mass properties must be validated: compute a known solid (for example a cylinder with a textbook inertia tensor) in the test suite, and always display the density source and whether the body is exact B-rep or a watertight mesh.

### Gaps
- No source was found for using the Ondsel solver outside FreeCAD from Python.
- OCCT's `BRepGProp` accuracy settings and their effect on inertia results were not examined.
- Whether build123d returns inertia about the centre of mass or the origin was not checked.

## 10. Materials: open databases, proprietary sources, FreeCAD's library structure

### Takeaway
There is no single openly licensed aerospace materials database with design allowables. The usable open sources are NIST's cryogenic property fits (US government work), FreeCAD's bundled material cards (per-file LGPL/CC-BY licences) and build123d's `bd_materials` (Apache-2.0, "typical values"); MMPDS, CMH-17, MatWeb and similar are licensed or restricted and must not be copied into Cortexa.

### Cited Findings
- NIST Cryogenic Material Properties index covers "Properties of solid materials from cryogenic- to room-temperatures" for, among others, aluminium 1100, 3003-F, 5083-O, 6061-T6, 6063-T5; beryllium copper; OFHC copper; Inconel 718; Invar; stainless steels 304, 304L, 310, 316; Ti-6Al-4V; titanium 15-3-3-3; polymers (Kapton, Mylar, Teflon, nylon); composites (G-10 fibreglass epoxy, Kevlar-49 composite) — [NIST cryogenics material properties](https://trc.nist.gov/cryogenics/materials/materialproperties.htm).
- Example: the 6061-T6 page gives published coefficients for a polynomial-in-log10(T) thermal-conductivity fit; the range was reported as 1–300 K in a search summary and should be confirmed on the page before use — [NIST 6061-T6](https://trc.nist.gov/cryogenics/materials/6061%20Aluminum/6061_T6Aluminum_rev.htm).
- A newer public Python repository of cryogenic thermal-conductivity data and fits is described in the literature — [arXiv 2509.23422](https://arxiv.org/pdf/2509.23422), [NIST publication page](https://www.nist.gov/publications/cryogenic-materials-repository-public-resource-and-new-measurements-cryogenic-research).
- MMPDS: published by Battelle (secretariat since 1956) and sold through SAE; MMPDS replaced MIL-HDBK-5, whose "last edition, MIL-HDBK-5J, was cancelled by the U.S. Air Force in March of 2006" — [SAE Mobilus MMPDS](https://saemobilus.sae.org/books/metallic-materials-properties-development-standardization-mmpds-handbook-10-b-980), [Battelle press release](https://www.battelle.org/insights/newsroom/press-release-details/battelle-publishes-new-volume-of-mmpds--the--bible--of-aerospace-metallic-material-properties).
- MatWeb: licence is "personal, limited, nonexclusive, nontransferable, nonsublicensable"; data "may not be reproduced either electronically, photographically, or substantively without permission from MatWeb, LLC"; use for AI/ML training is expressly barred — [MatWeb terms](https://apm.matweb.com/reference/terms.aspx), [MatWeb disclaimer](https://matweb.com/reference/disclaimer.aspx).
- NCAMP composite database: "Data is available to the public through the portal at no charge" with free registration; a separate "NCAMP Proprietary Allowables & Specs" list exists; "more than 25 PMCs" are covered — [CompositesWorld](https://compositesworld.com/articles/shared-composite-material-property-databases(2)), [NIAR NCAMP](https://www.wichita.edu/industry_and_defense/NIAR/research/ncamp.php).
- NASA MAPTIS requires account registration and some databases have limited access — [MAPTIS register](https://maptis.nasa.gov/register), [MAPTIS features](https://maptis.nasa.gov/Features).
- FreeCAD material library structure: YAML `.FCMat` cards with `General` (UUID, Author, License, Name), `Inherits` (parent material by UUID) and `Models` blocks each identified by UUID, for example `LinearElastic` (Density, PoissonRatio, ShearModulus, UltimateTensileStrength, YieldStrength, YoungsModulus) and `Thermal` (SpecificHeat, ThermalConductivity, ThermalExpansionCoefficient), with units in the value strings — [AlMg3F24.FCMat](https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/src/Mod/Material/Resources/Materials/Standard/Metal/Aluminum/AlMg3F24.FCMat).
- Licences are per card: `LGPL-2.0-or-later` (AlMg3F24), `CC-BY-3.0` (CalculiX-Steel), `LGPL-2.1-or-later` (Ti-6Al-4V Grade 5, which lists density 4430 kg/m^3, Young's modulus 114 GPa, yield 910 MPa, plus hardness and electromagnetic models) — [CalculiX-Steel.FCMat](https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/src/Mod/Material/Resources/Materials/Standard/Metal/Steel/CalculiX-Steel.FCMat), [Ti-6Al-4V.FCMat](https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/src/Mod/Material/Resources/Materials/Standard/Metal/Titanium/Ti-6Al-4V.FCMat).
- FreeCAD's design: property definitions ("models") are separate YAML files, physical (`Model`) or appearance (`AppearanceModel`), referenced by UUID and inheritable (design page marked "not up-to-date and is kept for historical reasons") — [Material (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Material.html).
- `bd_materials` 0.2.6, Apache-2.0: "Typical-values engineering materials for build123d -- with finishes and three.js PBR looks"; organised as `metals`, `wood`, `plastics` with grades (for example `Titanium_GR5_ANNEALED`) — [PyPI bd-materials](https://pypi.org/project/bd-materials/), [build123d materials](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/materials.rst).

### Inferences
- Cortexa should own a small, curated material table in its database in which every property value records: value, unit, temperature or condition, source, source licence, and a status of "typical / handbook / measured / user-entered". FreeCAD's separation of "material" from "property model", with UUIDs and inheritance, is a sound pattern to copy at smaller scale.
- Seed data can legitimately come from FreeCAD cards (keeping their licence and author fields), bd_materials and NIST cryogenic fits. Values from MMPDS, CMH-17 or MatWeb may be typed in by the owner for personal use with a citation, but should not be bulk-imported or shipped.
- Typical values are not design allowables. The interface should label material-dependent results (mass, stress margins) with the material data's status, consistent with the brief's Level 0–3 fidelity scheme.
- Temperature-dependent cryogenic data (tank walls at 20–90 K) should be stored as the NIST fit coefficients with their validity range, not as single numbers, and must not be extrapolated beyond that range.

### Gaps
- No licence statement appears on the NIST cryogenic index page; the "not subject to copyright in the U.S." statement comes from a search summary of a 2006 NIST paper and should be confirmed.
- Licence and redistribution terms of the Cryogenic Materials Repository, NCAMP data, CMH-17 and Materials Project were not verified. Ansys Granta and Total Materia are commercial products by general knowledge; their terms were not read.
- Current MMPDS distribution terms were not found; one listing for an inactive edition carries a public-release notice, which does not establish the status of current editions.
- No open source with composite laminate allowables or cryogenic mechanical (strength, fracture) data suitable for bulk import was identified.
- The provenance and accuracy of individual FreeCAD and bd_materials values were not audited.

## 11. Parametric design storage: recipe as source of truth, immutable versions, comparison

### Takeaway
No exchange format carries parametric history, so a design that must stay editable has to be stored as its recipe (a script or feature list) plus the kernel version that evaluates it. For Cortexa's immutable revisions, each revision should store the recipe, the evaluated B-rep and a display mesh together, because regenerating old recipes on a newer kernel is not guaranteed to reproduce the same geometry.

### Cited Findings
- "CadQuery does not support any formats that carry parametric data with them at this time. The only format that is fully parametric is CadQuery's own Python format" — [cadquery importexport.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/importexport.rst).
- Recipe-as-truth designs in current tools: Chili3D parametric bodies store "no baked shape, only an ordered list of features, and the list is replayed top to bottom on every rebuild" — [Chili3D README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md); Zoo: "All artifacts—including parts and assemblies—should be represented as human-readable code ... This makes version control ... trivial for CAD" — [Zoo README](https://raw.githubusercontent.com/KittyCAD/modeling-app/main/README.md).
- Recipe-plus-cache design: FreeCAD's FCStd stores the parametric definition in `Document.xml` and each evaluated shape as a `.brp` file "so other components can access it without recalculating" — [File Format FCStd (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/File_Format_FCStd.html).
- Format/version fragility: Chili3D "No migration is performed — keep a STEP export of important models" — [Chili3D releases](https://github.com/xiangechen/chili3d/releases); FreeCAD warns "when saving files created in older versions" — [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html); build123d releases change behaviour (for example mass-property units in 0.15.0) — [build123d releases](https://github.com/gumyr/build123d/releases); nanocct 8.0.2.2 changed 324 member signatures — [nanocct repository](https://github.com/build123d/nanocct).
- Numerical reproducibility is not automatic even with one kernel: occt-wasm avoided relaxed SIMD because it "made geometry non-reproducible across CPUs" — [occt-wasm README](https://raw.githubusercontent.com/andymai/occt-wasm/main/README.md).
- Reference stability in recipes: FreeCAD's naming algorithm aims to "identify" broken references first and repair only with high confidence — [Topological naming problem (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Topological_naming_problem.html); CadQuery added "history support" and "bidirectional mapping of subshapes"; build123d offers `Select.LAST`/`Select.NEW` — [cadquery changes.md](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md), [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst).
- Geometric quantities available for comparison: volume, centroid and surface area ("validation properties") — [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html).

### Inferences
- Proposed revision record (immutable, content-addressed): (1) recipe JSON — ordered feature list with typed parameters, written by the interface, not by hand; (2) generated build123d script (derived, kept for transparency); (3) evaluated B-rep (`.brep` or STEP) with SHA-256; (4) display GLB; (5) summary properties (volume, area, bounding box, centre of mass, mass with material); (6) environment stamp (build123d, nanocct/OCP and OCCT versions, tessellation tolerances). Missions and experiments reference the revision hash, so they always see the stored B-rep, never a re-evaluation.
- Parametric comparison between revisions is a structural diff of the recipe JSON (parameter X changed from 3.0 to 3.5 mm; feature "fillet-2" added). Geometric comparison is: difference in volume/area/mass/centre of mass/bounding box, plus a visual overlay; a Boolean symmetric difference (A−B and B−A volumes) is possible with OCCT but can fail and should be optional.
- Imported designs fit the same scheme: revision 0 is the untouched original file (hash stored, never modified) plus its converted B-rep; later revisions are "base = revision N, then recipe steps" (cut, add boss, attach part), which preserves the original as the brief requires.
- A recipe is only as durable as its references. Recipes should refer to geometry by intent (named datum, "top face of feature F", face tagged at creation) and never by raw index; when a reference cannot be resolved on rebuild, the feature must fail visibly instead of silently binding to different geometry.
- Git is the wrong store for these binary artefacts; a content-addressed file store indexed by the SQLite project database fits better (the storage design itself belongs to another research area).

### Gaps
- No open-source "CAD diff" tool was evaluated; the comparison approach above is a design proposal, not an observed capability.
- Whether OCCT/build123d produce bit-identical B-rep for the same recipe across operating systems was not found in any source.

## 12. Where Blender fits

### Takeaway
Blender (5.3.1, 8 Dec 2026; GPL) is an asset-preparation and mesh-repair tool that can be scripted in Python and run without its interface; it is not a CAD modeller and should stay outside Cortexa's process, invoked as an optional external program.

### Cited Findings
- Blender 5.3.1 builds dated 08 Dec 2026 exist for Linux x64, macOS arm64, Windows x64 and Windows arm64; 5.3.0 is dated 10 Nov 2026; no macOS Intel build appears in the 5.3 directory — [download.blender.org 5.3](https://download.blender.org/release/Blender5.3/). Blender 5.2.0 (14 Jul 2026) is described in release notes as 5.2 LTS — [download.blender.org 5.2](https://download.blender.org/release/Blender5.2/), [Blender 5.2 Python API notes](https://developer.blender.org/docs/release_notes/5.2/python_api/).
- Licence: "Blender uses the GNU General Public License ... Apart from the GNU GPL, Blender is not available under other licenses"; source files carry GPL-2.0-or-later and GPL-3.0-or-later among other identifiers — [Blender COPYING](https://raw.githubusercontent.com/blender/blender/main/COPYING), [SPDX identifiers](https://raw.githubusercontent.com/blender/blender/main/doc/license/SPDX-license-identifiers.txt).
- Python automation: Blender 5.1 upgraded bundled Python to 3.13; 5.2 added a `bpy.data` `all_ids` iterator and other API changes; the `bpy` module has been published on PyPI since 3.4 tied to one specific Python version — [Blender 5.1 Python API notes](https://developer.blender.org/docs/release_notes/5.1/python_api/), [Blender 5.2 Python API notes](https://developer.blender.org/docs/release_notes/5.2/python_api/), [Blender 3.4 Python API notes](https://developer.blender.org/docs/release_notes/3.4/python_api/).
- Blender follows glTF's convention on import (rotating Z-up CAD exports unless they were written Y-up) — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md).
- trimesh can delegate mesh Booleans to Blender — [trimesh README](https://raw.githubusercontent.com/mikedh/trimesh/main/README.md).
- A third-party bridge, blendquery, offers "CadQuery and build123d integration for Blender" — [build123d external tools](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/external.rst).

### Inferences
- Use Blender for: cleaning and decimating downloaded visual models (spacecraft meshes), UV/texture work, baking, and converting formats Cortexa does not read. Run it as `blender --background --python script.py` from the back end, or let the owner use it by hand. Do not `import bpy` inside the Cortexa back end: that would bind the back end to Blender's exact Python version and to the GPL.
- Blender is not required for the prototype; trimesh + manifold3d cover basic mesh handling.
- On an Intel Mac, Blender 5.3 appears unavailable; an older LTS would be needed (to be confirmed).

### Gaps
- blender.org licence and download pages returned HTTP 403, so the official wording on output ownership and add-on licensing was not read.
- Whether macOS Intel support was formally dropped in 5.3 was inferred from the directory listing only.

## 13. Preparing geometry for simulation: defeaturing, meshing hand-off, named faces that survive regeneration

### Takeaway
The hand-off chain is B-rep (STEP/BREP) → Gmsh or Netgen through their OpenCASCADE readers → solver mesh, with boundary-condition regions carried as named groups. Names that survive regeneration have to be created by Cortexa at the recipe level; the kernel will not preserve them automatically. Gmsh's pip package metadata changed to AGPLv3+ in version 5.0.0 while its website and licence file still say GPL v2-or-later, which needs resolving before bundling.

### Cited Findings
- Gmsh 5.0.0 was released 18 December 2026; the website states it is "distributed under the terms of the GNU General Public License (GPL)" "(version 2 or later, with an exception to allow for easier linking with external libraries)", with a commercial licence for closed-source integration — [gmsh.info](https://gmsh.info/). The repository licence file gives the same GPL-2-or-later-with-exception terms — [Gmsh LICENSE.txt](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/LICENSE.txt).
- Conflict: the PyPI metadata for gmsh 5.0.0 declares `AGPLv3+` (classifier "GNU Affero General Public License v3 or later"), whereas 4.15.0 (2025-10-26) and 4.13.1 declared `GPLv2+` — [PyPI gmsh 5.0.0](https://pypi.org/pypi/gmsh/5.0.0/json); contradicted by [gmsh.info](https://gmsh.info/) and [PyPI gmsh 4.15.0](https://pypi.org/pypi/gmsh/4.15.0/json).
- Gmsh pip wheels (5.0.0): macOS x86_64, macOS arm64, manylinux x86_64, win_amd64 (no Linux aarch64 or Windows arm64) — [PyPI gmsh](https://pypi.org/project/gmsh/).
- "Gmsh uses OpenCASCADE for constructive geometry features" and "to import such files, including label and color information from STEP and IGES files"; physical groups are groups of model entities; by default "the output mesh only contains those elements that belong to at least one physical group" — [gmsh.info](https://gmsh.info/), [Gmsh reference manual](https://gmsh.info/doc/texinfo/gmsh.html).
- Netgen: `netgen-mesher` 6.2.2608 (2026-10-01), `LGPL-2.1-only`, wheels for macOS universal2, manylinux x86_64, win_amd64 — [PyPI netgen-mesher](https://pypi.org/project/netgen-mesher/).
- FreeCAD 26.3: Part Design "Parametric Defeaturing"; FEM "automatic hexahedral meshing through new Gmsh refinements" for suitable shapes — [FreeCAD 26.3 release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3), [Release notes 26.3 (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Release_notes_26.3.html).
- Name transport through STEP: CadQuery 2.8.0 "Propagation of subshape names to geometric STEP entities"; STEP/XDE names are "pure ASCII strings" — [cadquery changes.md](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md), [OCCT XDE guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__xde.html).
- Index-based face references are unstable across rebuilds — [build123d FAQ](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/faq.rst).
- `meshio` (MIT) converts between Gmsh, Abaqus/CalculiX `.inp`, Nastran and VTK mesh formats but has had no release since January 2024 — [PyPI meshio](https://pypi.org/project/meshio/), [meshio README](https://raw.githubusercontent.com/nschloe/meshio/main/README.md).
- A project in the build123d ecosystem already chains build123d → CalculiX "stress checks" — [build123d external tools](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/external.rst).

### Inferences
- Boundary-condition groups should be defined in Cortexa as rules attached to the recipe ("faces created by feature F", "planar faces with normal −Z at minimum Z", or an explicit user pick stored with a geometric fingerprint: surface type, area, centroid, normal). At hand-off the back end resolves each rule to the current faces, writes named groups, and refuses to mesh if a rule resolves to nothing or to an ambiguous set. This is the only way to make named faces survive regeneration; it also gives a clean error class ("invalid or incomplete input") for the experiment record.
- Defeaturing for simulation should produce a separate derived "analysis geometry" revision (small fillets and holes removed, optionally mid-surfaces later), linked to the design revision, never overwriting it. OCCT has a defeaturing algorithm that FreeCAD now exposes; its robustness on Cortexa's parts must be tested before promising it.
- Keep Gmsh in its own process (command-line or a small script run by the job runner), exchanging files. That keeps GPL/AGPL code out of Cortexa's process whichever licence applies to 5.0, and gives crash isolation. Not legal advice.
- Simplest first hand-off: build123d exports STEP in millimetres → Gmsh imports via OpenCASCADE → tetrahedral mesh with physical groups → CalculiX `.inp`. Units must be made explicit at this boundary (mm-tonne-s or SI), since STEP states length units but solvers are unit-agnostic.

### Gaps
- The reason for the gmsh 5.0.0 PyPI licence change (deliberate relicensing or metadata error) was not found; the 5.0 changelog was not read.
- Gmsh manual sections on tag changes after Boolean/fragment operations and on `healShapes` were beyond the fetched portion of the page.
- Whether Gmsh reads STEP face names into physical groups automatically (versus labels only) was not confirmed.
- OCCT defeaturing limitations were not sourced.

## 14. Operating-system differences (Windows 11, macOS Apple Silicon, Linux)

### Takeaway
The recommended Python stack installs from prebuilt wheels on Windows 11 x64, macOS on Apple Silicon and Linux x86_64 with no compiler. The weak spots are Windows on ARM (no OCCT binding wheels), Linux aarch64 (no Gmsh or Netgen wheels) and Intel Macs for the newest Blender.

### Cited Findings
| Component | Windows 11 x64 | Windows 11 ARM64 | macOS Apple Silicon | Linux x86_64 | Linux aarch64 | Source |
|---|---|---|---|---|---|---|
| nanocct 8.0.2.2 (build123d ≥0.15) | wheel | none | wheel | wheel (manylinux_2_28) | wheel | [PyPI](https://pypi.org/project/nanocct/) |
| cadquery-ocp 8.0.1.1.0 | wheel | none | wheel | wheel (manylinux_2_28) | wheel | [PyPI](https://pypi.org/project/cadquery-ocp/) |
| manifold3d 4.0.0 | wheel | wheel | wheel | wheel | wheel | [PyPI](https://pypi.org/project/manifold3d/) |
| cascadio 0.1.1 | wheel | none | wheel | wheel | wheel | [PyPI](https://pypi.org/project/cascadio/) |
| lib3mf 2.5.0 | wheel | none | universal2 wheel | wheel | none (build123d uses `py-lib3mf`) | [PyPI](https://pypi.org/project/lib3mf/), [build123d pyproject](https://raw.githubusercontent.com/gumyr/build123d/dev/pyproject.toml) |
| gmsh 5.0.0 | wheel | none | wheel (macOS 12+) | wheel | none | [PyPI](https://pypi.org/project/gmsh/) |
| netgen-mesher 6.2.2608 | wheel | none | universal2 wheel | wheel | none | [PyPI](https://pypi.org/project/netgen-mesher/) |
| pymeshlab 2025.7.post1 | wheel | none | wheel | wheel (manylinux_2_35) | wheel | [PyPI](https://pypi.org/project/pymeshlab/) |
| FreeCAD 26.3 | installer + portable | experimental build | dmg (two arm64 variants) | AppImage | AppImage | [FreeCAD releases](https://github.com/FreeCAD/FreeCAD/releases) |
| Blender 5.3.1 | msi/zip | msi/zip | dmg | tar.xz | not listed | [download.blender.org](https://download.blender.org/release/Blender5.3/) |

- OCCT 8 itself treats ARM64 as "a first-class target on both macOS and Windows" — [OCCT 8.0.0 release](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_0).
- FreeCAD module paths differ by system (`/usr/lib/freecad/lib`, `/Applications/FreeCAD.app/Contents/Resources/lib`, `C:\Program Files\FreeCAD\bin`), and the virtual-display method for running the full GUI unattended is Linux-only — [Headless FreeCAD (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Headless_FreeCAD.html).
- cascadio's sandbox is weaker on Windows: "Windows gives a process no way to take reading files or the network away from itself" — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md).
- uv "downloads the Python it is asked for and keeps the environment in the folder the work is done in", and "the commands below are then the same on Linux, macOS and Windows" — [build123d installation](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/getting_started/installation.rst).
- Browser requirement cited by a comparable application: "a modern browser with WebAssembly and WebGL 2 support" — [Chili3D README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md).

### Inferences
- Windows 11 x64, macOS Apple Silicon and Linux x86_64 are equivalent for the core CAD stack. Differences are operational: locating FreeCAD (path detection per OS), manylinux_2_28 wheels need glibc 2.28 or newer (manylinux_2_35 for PyMeshLab means roughly Ubuntu 22.04 or newer), and macOS unsigned-app prompts for FreeCAD/Blender.
- If the owner's machine is a Windows ARM laptop, the Python back end would have to be the x64 build under emulation; this is untested and should be checked before committing.
- Hardware: the kernel is single-machine CPU work with wheels of roughly 50–70 MB; no GPU is needed for geometry. No performance figures are claimed; memory needs depend on model size and must be measured on the owner's hardware.
- A bundled, pinned Python environment (uv lock file) removes most cross-platform variance.

### Gaps
- Nothing was installed on any of the three systems; the table reflects published wheels and installers only.
- macOS Gatekeeper/notarisation status of FreeCAD 26.3 and Blender 5.3 builds was not checked.

## 15. Feasibility judgement: building an in-application parametric modeller versus integrating an existing CAD program

### Takeaway
A full interactive parametric modeller (freehand constrained sketcher, feature tree with stable references, direct face editing) is not a realistic prototype goal for an AI-built personal project: funded and multi-year efforts have stalled or shut down on exactly this. A constrained, form-driven modeller built on a Python OCCT library is feasible and sufficient for the brief's stated needs, with FreeCAD as an optional external editor for anything beyond it.

### Cited Findings
- Abandoned or stalled attempts: Fornjot "has been shut down. Its goals were never reached" — [Fornjot README](https://raw.githubusercontent.com/hannobraun/fornjot/main/README.md); CADmium "is inactive" and was an "Early prototype" — [CADmium README](https://raw.githubusercontent.com/CADmium-Co/CADmium/main/README.md); BREP.io's JavaScript implementation "is deprecated" and was rewritten from scratch — [BREP.io README](https://raw.githubusercontent.com/mmiscool/BREP/master/README.md); truck's published crates date from September 2024 — [crates.io truck-modeling](https://crates.io/crates/truck-modeling).
- CADmium's own estimate of the problem: "Legacy CAD programs have taken many thousands of years of collective engineering time to get where they are" — [CADmium README](https://raw.githubusercontent.com/CADmium-Co/CADmium/main/README.md).
- The hardest sub-problem took FreeCAD until version 1.0 to mitigate and is still explicitly partial: "The algorithm is not intended to fix every failure" — [Topological naming problem (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Topological_naming_problem.html).
- The one working open web modeller is a large codebase (1,366 commits, eleven packages) and still warns about data: "keep a STEP export of important models" — [Chili3D repository](https://github.com/xiangechen/chili3d), [Chili3D releases](https://github.com/xiangechen/chili3d/releases).
- A newer attempt remains "still in early development" after reaching version 0.69 — [Hackaday](https://hackaday.com/2026/10/17/solidcraft-is-parametric-automation-friendly-cad-for-desktop-and-browser/), [SolidCraft Cargo.toml](https://raw.githubusercontent.com/tangency-labs/solidcraft/main/Cargo.toml).
- Counter-evidence that code-driven modelling is tractable for AI-assisted development: build123d lists agent-oriented tooling in its ecosystem ("Open-source skills that let AI coding agents ... model parts and assemblies in build123d") and a desktop product that bundles "Python and OCP into a single installer" with a live viewer — [build123d external tools](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/reference/external.rst).
- FreeCAD cannot be embedded but can be scripted headlessly, with documented limits (no view providers) — [Headless FreeCAD (mirror)](https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Headless_FreeCAD.html).

### Inferences
Option comparison (researcher's judgement):

| Option | What the owner gets | Effort and risk | Verdict |
|---|---|---|---|
| A. Build a full in-app modeller (browser sketcher + constraints + feature tree + face-level direct edits + stable references) | One seamless interface | Very high. Sketcher interaction, constraint diagnosis and reference stability are each large; failure modes are subtle and corrupt designs silently | Not for the prototype; revisit feature by feature |
| B. Use FreeCAD as the workshop (Cortexa only stores files) | Mature parametric CAD, assemblies, FEM | Low build effort, but a steep learning curve for a non-engineer, two disconnected interfaces, FCStd version sensitivity, no live link to missions | Insufficient alone; valuable as an escape hatch |
| C. Adopt/fork Chili3D | Working browser modeller quickly | AGPL-3.0; browser-only storage model (IndexedDB) would need replacing; pre-1.0 with no migration | Study, do not fork |
| D. Form-driven "recipe" modeller on build123d in the Python back end, Three.js display, FreeCAD as optional external editor | Primitives with exact dimensions, Booleans, holes, fillets/chamfers, patterns, shells, profile extrude/revolve, assemblies with explicit joints, materials, mass properties, STEP/GLB/3MF export, immutable revisions | Moderate. Each feature is a form plus a few lines of kernel code; the kernel, export and mass properties already exist | Recommended |

- Option D meets every explicit requirement in Parts III–IV of the brief (build from primitives with exact dimensions, parametric designs, duplicate-and-modify, assemblies with joints, materials, import preserving the original, export) without a freehand sketcher. What it gives up initially: drawing arbitrary constrained 2D sketches by mouse, and dragging faces of imported solids. Both can be added later (planegcs sketcher; OCCT offset/defeature operations) without changing the storage model.
- "Parametric" in option D means named parameters and an editable ordered feature list that regenerates, which is the same model Chili3D, Zoo and SolidCraft use.
- The honest limitation to state to the owner: complex organic or surfaced shapes (aerodynamic fairings with blended surfaces) will be awkward in a form-driven modeller. For those, the route is to model in FreeCAD (or another CAD program) and import STEP.

### Gaps
- No effort estimate in hours is offered; none of the sources provides one and fabricating one would be misleading.
- Option D's interaction quality (picking faces/edges in the viewer to choose fillet edges, for example) depends on front-end work not researched here.
- SolidCraft was not evaluated hands-on as an alternative external editor.

## 16. Recommended architecture and its risks

### Takeaway
Use one geometry kernel, OCCT, reached through build123d in an isolated Python worker; store every design revision as recipe + B-rep + display mesh + environment stamp; treat meshes as a separate asset class; and keep FreeCAD, Blender and Gmsh as optional external programs behind file-based adapters. The main risks are version churn in the Python CAD stack, OCCT robustness, and reference stability on regeneration.

### Cited Findings
(Facts the recommendation rests on; all cited in earlier sections.)
- build123d 0.15.0 provides labelled assembly trees, joints, materials with density, mass properties and STEP/BREP/STL/3MF/glTF export under Apache-2.0 — [build123d releases](https://github.com/gumyr/build123d/releases), [import_export how-to](https://raw.githubusercontent.com/gumyr/build123d/dev/docs/how_to/import_export.rst).
- Its binding is new and changing: nanocct first released 2026-10-10; 324 signatures changed in 8.0.2.2 — [PyPI nanocct](https://pypi.org/project/nanocct/), [nanocct repository](https://github.com/build123d/nanocct).
- CadQuery 2.8.0 is the stable fallback on the same kernel family, Apache-2.0, with a constraint solver for assemblies — [PyPI cadquery](https://pypi.org/project/cadquery/), [cadquery assy.rst](https://raw.githubusercontent.com/CadQuery/cadquery/master/doc/assy.rst).
- OCCT "can hang, run out of memory or crash on unusual files"; cascadio isolates each conversion in a worker with timeout and memory limit — [cascadio README](https://raw.githubusercontent.com/mikedh/cascadio/main/README.md).
- three-cad-viewer (MIT) and three.js loaders give a ready display path — [npm three-cad-viewer](https://www.npmjs.com/package/three-cad-viewer), [npm three](https://www.npmjs.com/package/three).
- trimesh (MIT) + manifold3d (Apache-2.0) cover mesh load, check, repair and Booleans — [trimesh README](https://raw.githubusercontent.com/mikedh/trimesh/main/README.md), [Manifold README](https://raw.githubusercontent.com/elalish/manifold/master/README.md).
- planegcs (LGPL) is available when a sketcher is added — [planegcs README](https://raw.githubusercontent.com/Salusoft89/planegcs/main/README.md).

### Inferences
**Recommended architecture (proposal)**

1. *Geometry service (Python, back end).* A small module wrapping build123d with a fixed vocabulary of operations: primitives (box, cylinder, cone, sphere, torus, wedge), profile extrude/revolve from dimensioned 2D forms or imported DXF/SVG, Boolean add/cut/intersect, hole, fillet, chamfer, shell, linear/polar pattern, mirror, transform. Each call runs in a worker subprocess with timeout and memory cap; failure returns a classified error, never a crash.
2. *Recipe model.* Ordered feature list in JSON with named parameters and simple expressions; the interface edits the JSON; the service evaluates it. References to faces/edges are stored as intent rules plus a geometric fingerprint, resolved at rebuild, failing loudly when unresolved.
3. *Asset classes.* (a) Parametric part (recipe is source of truth). (b) Imported solid (original STEP/IGES file preserved byte-for-byte; B-rep editable by appended recipe steps). (c) Mesh asset (STL/OBJ/glTF/3MF; labelled "mesh — no editable engineering parameters"; mesh operations only). (d) Assembly (database table of instances: asset version, placement, joint, material). (e) External-CAD part (FCStd as source of truth, STEP snapshot for use).
4. *Revision storage.* Immutable, content-addressed bundle per revision: recipe, generated script, B-rep, GLB, property summary, environment stamp (library and OCCT versions, tolerances). Missions and experiments reference revision hashes.
5. *Display.* Back end tessellates and sends GLB (or three-cad-viewer shape data) with per-face/edge identifiers for picking; front end never runs a kernel in the prototype. Units: millimetres/Z-up in CAD, converted explicitly for the viewer and the solar-system scene.
6. *Import/export adapters.* STEP/IGES/BREP through OCCT (XDE for names, colours, tree); meshes through trimesh; export STEP (AP214 default; AP242 option), GLB, 3MF, STL. Unit and up-axis recorded on every import; STL/OBJ require the user to state units.
7. *External tools (optional, file-based, separate processes).* FreeCAD (advanced editing, FCStd round trip, headless conversions), Blender (visual asset preparation), Gmsh/Netgen (meshing). Each adapter records tool name and version in the revision or experiment record.
8. *Later phases.* planegcs-based 2D sketcher; CadQuery-style mate solving or FreeCAD Assembly round trip for closed kinematic loops; experimental mesh-to-solid primitive fitting; analysis-geometry defeaturing.

**Risks and mitigations**

| Risk | Why it matters | Mitigation |
|---|---|---|
| build123d/nanocct churn (pre-1.0, breaking changes, binding ten weeks old) | Upgrades can change results or break code | Pin exact versions with a lock file; keep all kernel calls behind one module; regression tests on reference parts (volume, mass, inertia); upgrade deliberately; CadQuery as documented fallback |
| OCCT robustness (fillets, Booleans, bad STEP files) | Failed or hung operations | Worker process isolation, timeouts, validity check after every step (shape valid, solid count, volume > 0), clear error messages, "fillets last" guidance |
| Reference instability on regeneration (topological naming) | Edits upstream silently changing what a fillet or load applies to | Intent-based selectors plus fingerprints; fail visibly when unresolved; never auto-rebind without user confirmation; store evaluated B-rep in every revision so history is never recomputed |
| Scope creep toward a full CAD system | Unbounded effort | Fixed operation vocabulary for the prototype; FreeCAD escape hatch; record the decision in the Technical Decision Register |
| Unit and axis errors between CAD (mm, Z-up), glTF (m, Y-up) and planetary scene | Wrong scale or orientation, invalid mass properties | Single conversion function with tests; unit recorded per asset; mandatory unit prompt for STL/OBJ |
| Misrepresenting mesh assets | Violates the brief's integrity rule | Separate asset class, permanent label, parametric tools disabled, converted solids stored as derived assets with deviation report |
| Material data quality | Mass and stress results inherit unverified "typical" values | Per-value source, licence and status fields; results labelled with data status |
| Licence contamination (AGPL Chili3D, GPL SolveSpace/Blender/MeshLab, Gmsh GPL/AGPL ambiguity) | Constrains any future sharing; unclear obligations | No copyleft code linked or copied into Cortexa; external tools only as separate processes; decisions recorded |
| Platform gaps (Windows ARM, Linux aarch64 meshing wheels) | Install failure on unusual hardware | Confirm the owner's hardware before Phase 0; uv-managed environment |
| Reproducibility across kernel versions | Old recipes may evaluate differently later | Environment stamp per revision; stored B-rep is authoritative; re-evaluation creates a new revision |

**Proposed decision-register entries (for the report writer)**
- Kernel: OCCT via build123d (alternatives: CadQuery; FreeCAD as kernel host; browser OCCT WASM; Rust kernels). Change if: build123d stalls or breaks compatibility repeatedly, or CadQuery ships a stable OCCT 8 release with needed features.
- Modeller scope: form-driven recipe modeller (alternatives: full sketcher; FreeCAD-only; Chili3D fork). Change if: the owner's real projects are blocked by missing freehand sketching.
- Browser kernel: none in prototype (alternative: occt-wasm/replicad for previews). Change if: measured interaction latency through the back end is unacceptable.
- Sketch solver when needed: planegcs (alternative: SolveSpace solver, GPL).
- Mesh stack: trimesh + manifold3d (alternatives: PyMeshLab, Blender, Open3D).
- External editor: FreeCAD 26.x (watch: SolidCraft).

### Gaps
- The architecture has not been prototyped; interaction latency of back-end tessellation for live parameter editing is unmeasured.
- Storage layout, job orchestration and the front-end viewer design are owned by other research areas and are only sketched here.
- The owner's operating system and hardware are unknown; items in section 14 need rechecking once known.
- Whether the owner needs freehand sketching early (which would change the phase order) is a product question only the owner can answer.

## 17. Technology records (licence, status, dependencies, hardware, integration complexity, limitations, documentation)

### Takeaway
One-row records for every technology considered, for direct use in the blueprint's technology tables. "FOSS" means an OSI-style open-source licence. Version, date, licence, maintenance and dependency cells are sourced; the "Hardware" and "Key limitations" cells condense findings cited in sections 1–14 and include the researcher's wording. Integration complexity is given under Inferences.

### Cited Findings
| Technology | Version / date | Licence (SPDX) | FOSS | Maintenance | Dependencies | Hardware (researcher's note; "n/s" = not stated by the project) | Key limitations | Documentation | Source |
|---|---|---|---|---|---|---|---|---|---|
| OCCT | 8.0.2 / 22 Nov 2026 (year inferred) | LGPL-2.1-only WITH OCCT-exception-1.0 | Yes | Active (maintenance releases; 8.1 in development) | C++17 toolchain if built; none via wheels | CPU; no GPU needed | Fillet/Boolean robustness; partial AP242; IGES not thread-safe | https://occt3d.com/dev/doc/overview/html/index.html | [releases](https://github.com/Open-Cascade-SAS/OCCT/releases), [README](https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/master/README.md) |
| FreeCAD | 26.3 / 3 Dec 2026 | LGPL-2.1-or-later | Yes | Active (three releases a year) | Bundled (OCCT, Qt, Python, Coin3D) | n/s | Separate Qt program; headless mode lacks display properties; TNP mitigated not solved | https://wiki.freecad.org/ | [release](https://github.com/FreeCAD/FreeCAD/releases/tag/26.3), [conda-forge](https://anaconda.org/conda-forge/freecad) |
| build123d | 0.15.0 / 2026-12-18 | Apache-2.0 | Yes | Very active; pre-1.0 | nanocct, numpy, scipy, ezdxf, lib3mf, bd_materials, others | CPU | Breaking changes between releases; no sketch/assembly solver | https://build123d.readthedocs.io/ | [PyPI](https://pypi.org/project/build123d/), [pyproject](https://raw.githubusercontent.com/gumyr/build123d/dev/pyproject.toml) |
| CadQuery | 2.8.0 / 2026-06-21 | Apache-2.0 | Yes | Active | cadquery-ocp 7.9.x, nlopt, casadi, trame/VTK, numba, scipy | CPU | Stable release on OCCT 7.9; glTF export only for assemblies | https://cadquery.readthedocs.io/ | [PyPI](https://pypi.org/project/cadquery/), [changes](https://raw.githubusercontent.com/CadQuery/cadquery/master/changes.md) |
| nanocct | 8.0.2.2 / 2026-12-14 | Apache-2.0 (bundles LGPL OCCT and others) | Yes | Active; first release Oct 2026 | numpy | CPU; ~50–55 MB wheel | Very new; API signatures still changing; no Windows ARM64 wheel | https://github.com/build123d/nanocct | [PyPI](https://pypi.org/project/nanocct/) |
| cadquery-ocp (OCP) | 8.0.1.1.0 / 2026-10-05 | Apache-2.0 (bindings) + LGPL-2.1 OCCT | Yes | Active | VTK variant or `-novtk` | CPU; ~48–68 MB wheel | Per-Python-version wheels (3.11–3.14); no Windows ARM64 | https://github.com/CadQuery/OCP | [PyPI](https://pypi.org/project/cadquery-ocp/) |
| three-cad-viewer | 5.2.2 / 2026-12-01 | MIT | Yes | Active | three.js | WebGL | Viewer only; expects pre-tessellated data | https://bernhard-42.github.io/three-cad-viewer/ | [npm](https://www.npmjs.com/package/three-cad-viewer) |
| ocp-tessellate / ocp-viewer | 3.7.0 / 1.4.0 (Nov–Dec 2026) | Apache-2.0 | Yes | Active | OCP-based kernel, websockets | — | Tied to OCP-style bindings | https://bernhard-42.github.io/ocp_viewer_docs/ | [PyPI](https://pypi.org/project/ocp-tessellate/), [PyPI](https://pypi.org/project/ocp-viewer/) |
| cascadio | 0.1.1 / 2026-07-28 | MIT (bundles OCCT) | Yes | Active | none | CPU | STEP/IGES → GLB only; weaker sandbox on Windows | https://github.com/mikedh/cascadio | [PyPI](https://pypi.org/project/cascadio/) |
| trimesh | 5.2.6 / 2026-12-21 | MIT | Yes | Very active | numpy; optional manifold3d, lxml, cascadio | CPU | Mesh only; API "mostly stable" but not guaranteed | https://trimesh.org/ | [PyPI](https://pypi.org/project/trimesh/) |
| Manifold | 4.0.0 / 2026-12-09 | Apache-2.0 | Yes | Active | none required | CPU | Needs manifold input; 4.0 breaking changes | https://manifoldcad.org/docs/html/ | [PyPI](https://pypi.org/project/manifold3d/), [npm](https://www.npmjs.com/package/manifold-3d) |
| PyMeshLab | 2025.7.post1 / 2026-01-30 | GPL-3.0 | Yes (copyleft) | Maintained | bundled MeshLab | CPU | GPL; large wheels; needs glibc 2.35 on Linux | https://pymeshlab.readthedocs.io/ | [PyPI](https://pypi.org/project/pymeshlab/) |
| planegcs | 1.3.0 / 2026-10-05 | LGPL-2.0-or-later (npm) / LGPL-2.1 text | Yes | Maintained | none (WASM) | — | Solver only; higher-level model "WIP" | https://github.com/Salusoft89/planegcs | [npm](https://www.npmjs.com/package/@salusoft89/planegcs) |
| SolveSpace solver | 3.3 / 21 Oct 2026 (year inferred) | GPL-3.0 | Yes (copyleft) | Active | — | — | GPL; Python packages stale (2022–2023) | https://solvespace.com/ | [releases](https://github.com/solvespace/solvespace/releases), [COPYING](https://raw.githubusercontent.com/solvespace/solvespace/master/COPYING.txt) |
| opencascade.js | 1.1.1 (2020) / 2.0.0-beta (2023-03) | LGPL-2.1-only | Yes | Dormant since March 2023 | Emscripten build | Browser | OCCT 7.6.2; no releases | https://ocjs.org/ | [npm](https://www.npmjs.com/package/opencascade.js), [commits](https://github.com/donalffons/opencascade.js/commits/master) |
| replicad | 1.2.2 / 2026-12-09 | MIT (+ LGPL kernel build) | Yes | Active | replicad-opencascadejs | Browser | Code-CAD only; no GUI modeller | https://replicad.xyz/ | [npm](https://www.npmjs.com/package/replicad) |
| Chili3D | 0.8.0 / 30 Oct 2026 (year inferred) | AGPL-3.0 | Yes (strong copyleft) | Active | OCCT 8.0.1 WASM, Three.js | Browser with WebGL 2 | AGPL; no document migration; IndexedDB storage | https://github.com/xiangechen/chili3d | [README](https://raw.githubusercontent.com/xiangechen/chili3d/main/README.md) |
| CascadeStudio | 2.0.0 (cascade-core 2.0.6, 2026-04-06) | MIT | Yes | Active | OCCT 8.0 WASM | Browser | Script-driven only | https://zalo.github.io/CascadeStudio | [README](https://raw.githubusercontent.com/zalo/CascadeStudio/master/README.md) |
| occt-wasm / brepjs | 5.28.0 / 20.32.3 (Dec 2026) | (MIT OR Apache-2.0) AND LGPL-2.1-only / Apache-2.0 | Yes | Very active; under one year old | WASM SIMD, tail calls | Browser or Node 24+ | Very high release churn; no IGES; no GUI | https://brepjs.dev/ | [npm](https://www.npmjs.com/package/occt-wasm), [npm](https://www.npmjs.com/package/brepjs) |
| JSCAD | @jscad/modeling 2.13.0 / 2026-02-22 | MIT | Yes | Maintained | none | Browser/Node | Mesh/CSG, not B-rep; no STEP | https://openjscad.xyz/ | [npm](https://www.npmjs.com/package/@jscad/modeling) |
| truck | crates 0.6.0 / 2024-09-20 | Apache-2.0 | Yes | Repository active, no crate release since 2024 | Rust | n/s | No crate release since Sept 2024; fillet capability not found in its README | https://github.com/ricosjp/truck | [crates.io](https://crates.io/crates/truck-modeling) |
| Fornjot | 0.49.0 / 2024-03-21 | 0BSD | Yes | Shut down | Rust | — | Abandoned | https://www.fornjot.app/ | [README](https://raw.githubusercontent.com/hannobraun/fornjot/main/README.md) |
| SolidCraft | 0.69.0 (Dec 2026) | MIT OR Apache-2.0 | Yes | Very active; "early development" | Rust; own kernel | Desktop/web | Unproven kernel and file fidelity | https://docs.solidcraft.io/ | [README](https://raw.githubusercontent.com/tangency-labs/solidcraft/main/README.md) |
| Blender | 5.3.1 / 2026-12-08 | GPL (GPL-2.0-or-later / GPL-3.0-or-later components) | Yes (copyleft) | Active | bundled | n/s | Mesh tool, not CAD; no macOS Intel build listed for 5.3 | https://docs.blender.org/ | [downloads](https://download.blender.org/release/Blender5.3/), [COPYING](https://raw.githubusercontent.com/blender/blender/main/COPYING) |
| Gmsh | 5.0.0 / 2026-12-18 | GPL-2.0-or-later with exception (site, LICENSE); PyPI metadata says AGPLv3+ | Yes (copyleft) | Active | bundled OCCT | CPU (n/s) | Licence metadata conflict; no Linux aarch64 wheel | https://gmsh.info/doc/texinfo/gmsh.html | [gmsh.info](https://gmsh.info/), [PyPI](https://pypi.org/project/gmsh/) |
| Netgen | 6.2.2608 / 2026-10-01 | LGPL-2.1-only | Yes | Active | — | CPU | No Linux aarch64 wheel | https://docu.ngsolve.org/ | [PyPI](https://pypi.org/project/netgen-mesher/) |
| meshio | 5.3.5 / 2024-01-31 | MIT | Yes | No release in almost three years | numpy | — | Possibly unmaintained | https://github.com/nschloe/meshio | [PyPI](https://pypi.org/project/meshio/) |
| three.js | 0.188.0 / 2026-12-21 | MIT | Yes | Very active | — | WebGL/WebGPU | Display only | https://threejs.org/docs/ | [npm](https://www.npmjs.com/package/three) |

### Inferences
- Integration complexity (researcher's estimate): low — trimesh, manifold3d, cascadio, three.js loaders, three-cad-viewer; moderate — build123d or CadQuery behind a service module, planegcs, Gmsh/Netgen by file hand-off, FreeCAD headless scripts; high — FreeCAD two-way round trip with feature preservation, any browser-side kernel alongside a Python kernel, a full sketcher; not advisable — forking Chili3D, Rust kernels, dormant opencascade.js.
- The stack that is entirely permissive or weak-copyleft (Apache/MIT/LGPL) is: OCCT, build123d, nanocct/OCP, CadQuery, trimesh, manifold3d, cascadio, planegcs, three.js, three-cad-viewer, Netgen.

### Gaps
- Documentation URLs for Netgen (`docu.ngsolve.org`) and Blender (`docs.blender.org`) are the well-known official sites but were not fetched in this pass.
- Hardware requirements are stated qualitatively; none of the projects publishes minimum specifications in the sources read.
