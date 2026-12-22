# Engineering solvers, meshing, result visualization and V&V for Cortexa (state as of 22 December 2026)

Conventions used in these notes

- "Verified" = read in this session from the cited primary page, registry API (PyPI JSON, conda-forge/anaconda.org API, npm registry) or downloaded document. Registry facts were pulled live on 2026-12-22.
- "(search summary)" = seen only through a search-tool summary of the cited page, not read directly. Treat as lower confidence.
- "Prior knowledge, unverified" = not confirmed in this session; listed only under Inferences or Gaps.
- GitHub's API and most github.com pages were not reachable from the research sandbox; GitHub facts come from page fetches (which often omit years and asset lists) or from raw README files.
- No performance or accuracy numbers are invented. Where published guidance does not exist, that is stated.

---

## 1. Structural FEA: which solver first?

### Takeaway
CalculiX 2.24 is the most practical first structural solver: it is a single GPL executable driven by a plain-text input deck, has current conda-forge builds for Windows x64, macOS Apple Silicon and Linux, and covers linear static, modal, buckling, heat transfer, coupled thermomechanical and cavity-radiation analysis in one code. Code_Aster, FEniCSx, MOOSE and deal.II are either platform-restricted, heavy to install, or are frameworks that require writing the physics; they should be deferred. scikit-fem (pure Python, BSD) is a useful zero-install fallback for small verification problems, not a general solver.

### Cited Findings

**CalculiX (ccx solver, cgx pre/post)**

- Current version is 2.24: "Version 2.24 of CalculiX is available!" — [dhondt.de](https://www.dhondt.de/); [calculix.de](https://www.calculix.de/). The official pages give no explicit release date; calculix.de shows "Last updated: 22. Nov 13:22:31 CET 2026" — [calculix.de](https://www.calculix.de/). conda-forge 2.24 builds were uploaded 2026-11-22/23 — [conda-forge calculix](https://anaconda.org/conda-forge/calculix). A search summary of Wikipedia gives 10 November 2026 (search summary, unverified) — [Wikipedia: Calculix](https://en.wikipedia.org/wiki/Calculix).
- Licence: GNU GPL "either version 2 of the License, or (at your option) any later version" (SPDX GPL-2.0-or-later) — [calculix.de](https://www.calculix.de/); conda-forge records `GPL-2.0-or-later` — [conda-forge calculix](https://anaconda.org/conda-forge/calculix).
- Official downloads for 2.24: source (`ccx_2.24.src.tar.bz2`), a Linux executable (`ccx_2.24.tar.bz2`), HTML/PDF documentation, test examples (`ccx_2.24.test.tar.bz2`), large fluid and structural test sets, and a Windows zip (`calculix_2.24_4win.zip`, described as "ccx, cgx and the CAD converters from Pascal Mossier" for updating the bConverged distribution; "the programs can also be executed without the installation of the bconverged distribution") — [dhondt.de](https://www.dhondt.de/).
- macOS: the only official macOS material is an installation guide for "Max OS X Mavericks" dated 2015 — [dhondt.de](https://www.dhondt.de/). There is no official macOS binary.
- conda-forge provides `calculix` 2.24 for `linux-64`, `linux-aarch64`, `osx-64`, `osx-arm64` and `win-64` — [conda-forge calculix](https://anaconda.org/conda-forge/calculix). This is the only single install route verified to cover Windows 11, Apple Silicon and Linux.
- A community Homebrew tap (costerwi/homebrew-calculix) existed at version 2.22 and was tested on Apple M2 (search summary; current version unverified) — [CalculiX forum](https://calculix.discourse.group/t/homebrew-packages-for-ccx-and-cgx-for-macos/2729).
- Analysis types listed for 2.24: static (linear and nonlinear), frequency, linear and nonlinear dynamics (implicit and explicit), buckling, steady-state and transient heat transfer, coupled thermomechanical analysis, aerodynamic/hydraulic networks, CFD, electromagnetics, sensitivity — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).
- Elements include 4- and 10-node tetrahedra, 8- and 20-node bricks, wedges, plane stress/strain, axisymmetric, shell, membrane, beam and truss elements; loads include "distributed pressure", "centrifugal loading", "gravity loading", "temperature loading", "prescribed radiation conditions and cavity radiation" — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).
- Input format: Abaqus-style keyword deck (`.inp`): "naming conventions and input style formats for CalculiX are based on those used by ABAQUS" — [dhondt.de](https://www.dhondt.de/).
- Output files: results are "written to an ASCII file with extension .frd"; printed results go to a `.dat` file; "the .sta and .cvg file contain information on the convergence of the calculation" — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- The word "exodus" does not occur anywhere in the ccx 2.24 PDF manual (text search of the downloaded manual in this session) — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf). Exodus II output is therefore not an official ccx feature.
- cgx 2.24 added "send: A limited capability to write vtk/vtu files is available" — [New features in 2.24](https://www.dhondt.de/new_calc.htm).
- Parallelism is by environment variable: `OMP_NUM_THREADS` and `CCX_NPROC_*` variables (e.g. `CCX_NPROC_VIEWFACTOR`, `CCX_NPROC_CFD`, `CCX_NPROC_RESULTS`), with `NUMBER_OF_CPUS` as the cap — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- Linear-solver options at build time: SPOOLES and ARPACK are required for a from-source build; PARDISO "is about twice faster than SPOOLES and seems to scale better"; PaStiX "has prove to accelerate execution times up to a factor of 8", of which "up to a factor of 4" is without GPU and the rest requires Nvidia CUDA — [README.INSTALL](https://www.dhondt.de/ccx_2.24.README.INSTALL); [dhondt.de](https://www.dhondt.de/).
- Published sizing guidance in the manual: OpenMP parallelisation of the iterative/ARPACK path "only pays off for rather big systems, let's say 300,000 degrees of freedom for CFD-calculations or 1,000,000 degrees of freedom for mechanical frequency calculations" — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- Built-in mesh refinement exists: with `*REFINE MESH` "a user-defined part of the input mesh consisting of C3D4 and C3D10 elements is refined according to certain criteria and the calculation is automatically restarted with the refined mesh" (it takes a `LIMIT` parameter and a field such as Mises stress; faces carrying pressure loads "are allowed but are not refined"); 2.24 added a `REPAIR ONLY` parameter — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf); [New features in 2.24](https://www.dhondt.de/new_calc.htm).
- Test suite: the install guide tells users to run the examples in `ccx_2.24/test` and compare with reference files ("compare with beamp.dat.ref"), or run the script "compare" which executes all calculations — [README.INSTALL](https://www.dhondt.de/ccx_2.24.README.INSTALL).
- Maintenance: single principal solver author (Guido Dhondt) and single pre/post author (Klaus Wittig); a talk "on the future of CalculiX" was given at WCCM in Munich, 19–24 July 2026 — [dhondt.de](https://www.dhondt.de/).

**Python tooling for CalculiX**

- pygccx: "A python framework to build, solve and postprocess finite element models made out of 3D solid elements using Gmsh and CalculiX"; scope is "Static, buckling or frequency analysis of 3D structures (only solid elements, no shells or beams)"; prerequisite "Calculix CrunchiX 2.22"; reads `*.frd` or `*.dat` results; licence GPL-3.0; 203 commits, 6 open issues, not archived — [calculix/pygccx](https://github.com/calculix/pygccx).
- pygccx project metadata: version 0.3.0, author Matthias Sedlmaier, requires Python ≥ 3.10, depends on numpy, scipy and `gmsh >= 4.10.3` — [pygccx pyproject.toml](https://raw.githubusercontent.com/calculix/pygccx/master/pyproject.toml). It is not on PyPI or conda-forge (PyPI and conda-forge lookups returned not found) — [PyPI](https://pypi.org/project/pygccx/); [conda-forge](https://anaconda.org/conda-forge/pygccx).
- pycalculix: last release 1.1.4 on 2019-11-30 — [PyPI pycalculix](https://pypi.org/project/pycalculix/). Effectively unmaintained.
- pyccx 0.2.0 (2025-08-17) is another CalculiX wrapper on PyPI — [PyPI pyccx](https://pypi.org/project/pyccx/). Not evaluated further.
- ccx2paraview 3.2.0 (2024-12-19), GPL-3.0: "Converts CalculiX ASCII .frd-file to view and postprocess analysis results in Paraview. Generates von Mises and principal components for stress and strain tensors"; writes one file per output interval — [PyPI ccx2paraview](https://pypi.org/project/ccx2paraview/).
- FreeCAD: current release is 26.3, dated 3 December 2026, with builds for Windows 10+ (x64 and ARM64), macOS 12+ (Apple Silicon and Intel) and Linux AppImage (x86 and aarch64) — [freecad.org downloads](https://www.freecad.org/downloads.php). conda-forge lists licence `LGPL-2.1-or-later` — [conda-forge freecad](https://anaconda.org/conda-forge/freecad).
- FreeCAD FEM workbench: CalculiX is the default structural solver; Elmer, Mystran and Z88 are also supported; buckling was added in 0.20; a refactored CalculiX solver object arrived with 1.1 (search summary; the FreeCAD wiki blocked direct fetch) — [FreeCAD wiki FEM Workbench](https://wiki.freecad.org/FEM_Workbench); [FreeCAD blog, FEM in 1.1](https://blog.freecad.org/2025/09/09/what-is-new-in-fem-for-freecad-1-1/).

**Code_Aster**

- Version 17 is the stable release and version 18 the development branch; development follows a "structured two-year maintenance and innovation cycle"; "The Salome-Meca distribution is built annually from the stable version of Code_Aster" — [code_aster versions](https://code-aster.org/en/product/processus-dev).
- The home page reports 4600 "verification test cases" and describes the code as an "Open-source finite element solver – mechanics, thermal analysis, dynamics" — [code-aster.org](https://code-aster.org/).
- conda-forge `code-aster` is at 18.2.1 (uploaded 2026-12-22), for `linux-64` and `win-64` only, with licence `GPL-3.0-only AND CECILL-C AND Apache-2.0 AND LGPL-3.0-only` — [conda-forge code-aster](https://anaconda.org/conda-forge/code-aster). There is no macOS build.
- Official container route: "Singularity containers are available from the website in the section Download/salome_meca"; native builds need many prerequisites (`./waf configure`) — [codeaster/src README](https://gitlab.com/codeaster/src).
- A Nov-2024 third-party page stated Code_Aster was then Linux-only on conda-forge (search summary) — [adapy FEA software notes](https://krande.github.io/adapy/documents/fea/fea_software.html). The win-64 conda-forge build is therefore recent.

**FEniCSx / DOLFINx**

- Latest stable release is "FEniCSx 0.12 (December 2026)" — [fenicsproject.org/download](https://fenicsproject.org/download/). conda-forge is still at 0.11.0 (June 2026), licence `LGPL-3.0-or-later`, for linux-64, linux-aarch64, osx-64, osx-arm64 and win-64 — [conda-forge fenics-dolfinx](https://anaconda.org/conda-forge/fenics-dolfinx).
- Windows caveats: "PETSc and petsc4py are not available on Windows. Because FEniCS uses just-in-time compilation it is necessary to install Microsoft Visual Studio"; for PETSc on Windows, "install WSL2 and use Ubuntu"; pip wheels are labelled "(beta)"; Docker images "support arm64 and amd64 architectures" — [DOLFINx README](https://raw.githubusercontent.com/FEniCS/dolfinx/main/README.md).

**Elmer FEM**

- Most recent releases: v26.2.1 (29 Apr) and v26.2 (28 Apr, marked "Latest"), preceded by v26.1 (23 Jan) and 9.0 — [elmerfem releases](https://github.com/ElmerCSC/elmerfem/releases). The page omits years; the 26.x numbering implies 2026 (inference).
- Licence badges are "GPL v2" and "LGPL v2.1", with a separate licence-policy file; pre-compiled builds are a "WSL distro", "Windows Installers", a "VirtualBox VM", an Ubuntu PPA and Docker images; macOS is compile-from-source only; physics: "structural mechanics, fluid dynamics, heat transfer, electromagnetics and beyond" — [ElmerCSC/elmerfem](https://github.com/ElmerCSC/elmerfem).
- Elmer is not packaged on conda-forge (lookups for `elmerfem` and `elmer` returned not found) — [conda-forge](https://anaconda.org/conda-forge/elmerfem). `pyelmer` on PyPI was last released 2024-02-16 — [PyPI pyelmer](https://pypi.org/project/pyelmer/).

**MOOSE**

- Licence LGPL-2.1; "finite-element, multiphysics framework primarily developed by Idaho National Laboratory"; "Fully-coupled, fully-implicit multiphysics solver" — [idaholab/moose](https://github.com/idaholab/moose).
- Supported systems are POSIX: modern Linux or a Mac running one of the last two macOS releases; native Windows is not supported, WSL is experimental; the conda route uses the `moose-dev` package; Apptainer is the preferred Linux developer route (search summary) — [MOOSE installation](https://mooseframework.inl.gov/getting_started/installation).

**deal.II**

- Version 9.8.0 was released 2026-08-09; it is "A C++ software library supporting the creation of finite element codes" — [dealii.org](https://www.dealii.org/). conda-forge's `dealii` is stale at 9.3.2 (2021), linux-64 and osx-64 only — [conda-forge dealii](https://anaconda.org/conda-forge/dealii).

**Pure-Python options**

- scikit-fem 12.0.2 (2026-06-05), BSD-3-Clause: "a pure Python 3.10+ library for performing finite element assembly"; "has minimal dependencies", "contains no compiled code", supports 1-D, triangular, quadrilateral, tetrahedral and hexahedral elements — [PyPI scikit-fem](https://pypi.org/project/scikit-fem/); [conda-forge scikit-fem](https://anaconda.org/conda-forge/scikit-fem).
- SfePy 2026.3 (2026-09-29), BSD-3-Clause: "software ... for solving systems of coupled partial differential equations by the finite element method", based on NumPy/SciPy; quarterly releases; conda-forge builds for linux-64, osx-64, osx-arm64 and win-64; PyPI ships source only — [PyPI sfepy](https://pypi.org/project/sfepy/); [conda-forge sfepy](https://anaconda.org/conda-forge/sfepy).
- FElupe 12.7.1 (2026-12-18), GPL-3.0-or-later, pure-Python wheel — [PyPI felupe](https://pypi.org/project/felupe/). Not evaluated further.

**Independent comparison evidence**

- The COFEA project (open benchmark write-ups, not peer-reviewed) ran NAFEMS-style problems in CalculiX, Code_Aster and Elmer. For the elliptic membrane (LE1) it concludes: "all solvers allow to obtain a stress value close to the target of σyy = 92.7 MPa", "Calculix and Code_Aster generally provided similar output, with CalculiX being a slightly more precise in finer meshes"; linear triangles on a coarse mesh gave only 33.79 MPa (CalculiX) against the 92.7 MPa target — [COFEA elliptic membrane results](https://cofea.readthedocs.io/en/latest/benchmarks/004-eliptic-membrane/results.html).
- For a hemispherical shell under point load, only Code_Aster came close to the target and the CalculiX shell elements did not reach the correct solution (search summary) — [COFEA hemispherical shell](https://cofea.readthedocs.io/en/latest/benchmarks/005-hemispherical-shell-point-load/results.html).

**Technology record — structural solvers**

| Tool | Version / date | Licence (SPDX) | FOSS | Maintenance | Windows 11 | macOS Apple Silicon | Linux | Automation interface | Integration complexity | Docs |
|---|---|---|---|---|---|---|---|---|---|---|
| CalculiX ccx | 2.24 / Nov 2026 | GPL-2.0-or-later | Yes | Active, one main author | conda-forge win-64; official zip | conda-forge osx-arm64 (no official binary) | official binary; conda-forge | text deck in, `.frd`/`.dat`/`.sta`/`.cvg` out; subprocess | Low–medium | [manual](https://www.dhondt.de/ccx_2.24.pdf) |
| Code_Aster | 17 stable, 18 dev (conda 18.2.1) | GPL-3.0-only plus others | Yes | Active (EDF), 2-year cycle | conda-forge win-64 (dev line) | None found | conda-forge; Singularity | Python command files | High | [docs](https://codeaster.gitlab.io/doc/docaster) |
| FEniCSx | 0.12 / Dec 2026 | LGPL-3.0-or-later | Yes | Active | conda without PETSc, needs MSVC; else WSL2 | conda, Docker arm64 | conda, apt, Docker | Python API (you write the PDE) | High | [download](https://fenicsproject.org/download/) |
| Elmer | 26.2.1 / Apr 2026 | GPL-2.0 and LGPL-2.1 badges | Yes | Active (CSC) | installer, WSL distro | source build only | PPA, Docker | `.sif` text files; subprocess | Medium–high | [repo](https://github.com/ElmerCSC/elmerfem) |
| MOOSE | rolling | LGPL-2.1 | Yes | Active (INL) | WSL only (experimental) | conda | conda, Apptainer | C++ apps plus input files | Very high | [site](https://mooseframework.inl.gov) |
| deal.II | 9.8.0 / 2026-08-09 | not verified | Yes | Active | not verified | not verified | yes | C++ library | Very high | [site](https://www.dealii.org/) |
| scikit-fem | 12.0.2 / 2026-06-05 | BSD-3-Clause | Yes | Active | pip (pure Python) | pip | pip | Python API | Low (small problems) | [PyPI](https://pypi.org/project/scikit-fem/) |
| SfePy | 2026.3 / 2026-09-29 | BSD-3-Clause | Yes | Active, quarterly | conda-forge | conda-forge | conda-forge | Python API / problem files | Medium | [PyPI](https://pypi.org/project/sfepy/) |

### Inferences
- CalculiX is the best first solver because every analysis the brief names for early structural work (applied force, pressure, von Mises, deformation, modal, thermal stress) is in its documented capability list, it needs no MPI, PETSc or compiler at run time, and one conda-forge package covers all three target operating systems. A crash or divergence is confined to a child process.
- Write a thin, project-owned deck writer and `.frd` reader rather than depending on pygccx. Reasons: pygccx is GitHub-only, targets ccx 2.22, supports only solid elements, and is GPL-3.0 (importing it in-process would make the combined Python program GPL if ever distributed; harmless while private, but an avoidable entanglement). Use pygccx as a reference implementation.
- FreeCAD's FEM workbench is a useful reference and a manual cross-check tool, not a good automation backbone: it would add a ~400–700 MB application as a dependency for something a few hundred lines of deck-writing code can do.
- The conda-forge Code_Aster build tracks the development line (18.x) while the project calls 17 the stable line; combined with no macOS build and a much larger command language, Code_Aster is a poor fit for a non-expert-facing first integration. It becomes interesting later for shells and advanced nonlinear work (COFEA found its shell results better than CalculiX's).
- FEniCSx, MOOSE, deal.II, SfePy and scikit-fem are toolkits in which the developer writes the weak form. They are appropriate for bespoke physics (for example a custom regolith thermal model) but not as the general "press Run" structural solver.
- Shell and beam results from CalculiX need extra caution (internal expansion to solids, plus the COFEA shell result). Restricting stage 1 to solid tetrahedral models avoids this.
- Hardware demand for linear static and modal problems at prototype scale is modest; the only published sizing statement found is the manual's remark about where OpenMP pays off. Actual run times must be measured on the user's machine and recorded, not predicted.

### Gaps
- Exact release date of CalculiX 2.24 is not stated on official pages.
- Whether the conda-forge CalculiX builds use SPOOLES, PaStiX or PARDISO, and whether they are multithreaded on each platform, was not checked.
- deal.II's current licence (LGPL-2.1-or-later versus the announced move to Apache-2.0 with LLVM exception) could not be verified; the licence page returned 404.
- MOOSE publishes no RAM or disk minimum that could be found; the installation pages were behind a bot wall.
- Elmer's precise licence split between solver and libraries (policy file) could not be read.
- FreeCAD FEM wiki pages were blocked; FEM details rest on search summaries. The relationship between FreeCAD "26.3" and the earlier 1.x numbering was not investigated.
- pygccx's last commit date and whether it runs against ccx 2.24 are unknown.
- No peer-reviewed comparison of open-source FEA codes was found in the searches; COFEA is a community project.

---

## 2. Meshing: Gmsh, Netgen/NGSolve, TetGen, quality metrics, convergence studies, meshio

### Takeaway
Gmsh is the meshing default: it has an official Python API on PyPI for all three operating systems and reads STEP through OpenCASCADE. Gmsh 5.0.0 was released four days before this report and its PyPI metadata now declares AGPLv3+ while the project's own licence file still says GPLv2-or-later, so pin 4.15.2 initially and re-check. Netgen is a reasonable second mesher; TetGen is AGPL and not needed. meshio is convenient but has not had a release since January 2024.

### Cited Findings

- Gmsh current stable is 5.0.0, dated 18 December 2026 — [gmsh.info](https://gmsh.info/); [Gmsh CHANGELOG](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/CHANGELOG.txt). Previous releases: 4.15.2 (2026-03-24), 4.15.1 (2026-02-16), 4.15.0 (2025-10-26) — [PyPI gmsh](https://pypi.org/project/gmsh/).
- Gmsh 5.0.0 headline changes: "new parallel 3D Delaunay mesher (pdel3d), used by default", "new JavaScript API and web interface", "new VTK/ParaView and PLY input/output", "new revision 4.2 of the MSH format", plus listed incompatible changes; it "now requires C++17" and "supports OCC 8" — [Gmsh CHANGELOG](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/CHANGELOG.txt).
- Licence per the project: "distributed under the terms of the GNU General Public License (GPL) (version 2 or later, with an exception to allow for easier linking with external libraries)"; "you cannot integrate this version of Gmsh (in full or in parts) in any closed-source software you plan to distribute (commercially or not)" — [gmsh.info](https://gmsh.info/); [LICENSE.txt](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/LICENSE.txt).
- Conflict: the PyPI metadata for gmsh 5.0.0 declares licence `AGPLv3+` with classifier "GNU Affero General Public License v3 or later", whereas 4.15.2, 4.13.1 and 4.11.1 declare `GPLv2+` — [PyPI gmsh JSON](https://pypi.org/pypi/gmsh/json); [PyPI gmsh 4.15.2 JSON](https://pypi.org/pypi/gmsh/4.15.2/json). conda-forge is still at 4.15.2 with `GPL-2.0-or-later` — [conda-forge gmsh](https://anaconda.org/conda-forge/gmsh). No explanation for the change was found on gmsh.info.
- APIs and install: C++, C, Python, Julia, Fortran and JavaScript APIs; `pip install --upgrade gmsh` installs "the official Gmsh app and binary Software Development Kit (SDK)" — [gmsh.info](https://gmsh.info/); [PyPI gmsh](https://pypi.org/project/gmsh/).
- Platform requirements for official binaries: Windows 10 or later; Linux glibc 2.24 or later; macOS 10.15+ (x86) or 12+ (ARM) — [gmsh.info](https://gmsh.info/). PyPI 5.0.0 wheels: `win_amd64`, `macosx_12_0_arm64`, `macosx_10_15_x86_64`, `manylinux_2_24_x86_64` — [PyPI gmsh](https://pypi.org/project/gmsh/).
- On Linux without X, development snapshots need the `-nox` package index — [gmsh.info](https://gmsh.info/).
- Gmsh quality measures: the AnalyseMeshQuality plugin exposes Jacobian determinant, IGE and ICN measures; issue threads report gamma and SIGE being retrievable and SICN needing the `Print.PostSICN` option (search summary) — [Gmsh issue 1676](https://gitlab.onelab.info/gmsh/gmsh/-/issues/1676); [Gmsh work item 1811](https://gitlab.onelab.info/gmsh/gmsh/-/work_items/1811).
- Netgen/NGSolve: `netgen-mesher` and `ngsolve` 6.2.2608 (2026-10-01), licence `LGPL-2.1-only`, wheels for `win_amd64`, `macosx_10_15_universal2` and manylinux x86_64; daily development builds are published — [PyPI netgen-mesher](https://pypi.org/project/netgen-mesher/); [PyPI ngsolve](https://pypi.org/project/ngsolve/). conda-forge `netgen` is at 6.2.2602 for all five platforms — [conda-forge netgen](https://anaconda.org/conda-forge/netgen). Gmsh 5.0 bundles "contrib/Netgen ... v6.2.2608" — [Gmsh CHANGELOG](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/CHANGELOG.txt).
- TetGen: core library version 1.6.0 "released on August 31, 2020"; conda-forge licence `AGPL-3.0-or-later` — [conda-forge tetgen](https://anaconda.org/conda-forge/tetgen); [PyPI tetgen](https://pypi.org/project/tetgen/). The PyVista `tetgen` Python wrapper is 0.8.4 (2026-05-04) and labels itself MIT while embedding the TetGen C++ source — [PyPI tetgen](https://pypi.org/project/tetgen/).
- meshio 5.3.5 (2024-01-31), MIT; reads/writes Abaqus `.inp`, Exodus `.e/.exo`, Gmsh `.msh` (format 2.2, 4.0, 4.1), VTU and many others; the previous release was March 2022 — [PyPI meshio](https://pypi.org/project/meshio/); [meshio README](https://github.com/nschloe/meshio).
- pygmsh's last release was 7.1.17 on 2022-01-28 — [PyPI pygmsh](https://pypi.org/project/pygmsh/). Unmaintained; use the native Gmsh API.
- Solver-side refinement: CalculiX's `*REFINE MESH` automatically refines C3D4 and C3D10 (tetrahedral) regions based on results from the step and restarts the calculation — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- Grid-convergence practice: Celik et al. (2008), "Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications", J. Fluids Eng. 130, doi 10.1115/1.2960953; it recommends Richardson extrapolation, a refinement factor above 1.3, and reporting the apparent order, relative errors and fine-grid convergence index (search summary) — [BibBase record](https://bibbase.org/network/publication/celik-ghia-roache-freitas-coleman-raad-procedureforestimationandreportingofuncertaintyduetodiscretizationincfdapplications-2008).
- Limitation of that practice: "for engineering applications, it is difficult to achieve asymptotic convergence for local quantities" (search summary of Phillips and Roy, 2014) — [Phillips & Roy 2014](https://www.aoe.vt.edu/content/dam/aoe_vt_edu/people/faculty/cjroy/Publications-Articles/re_jfe-phillips-2014.pdf).

**Technology record — meshing**

| Tool | Version / date | Licence | FOSS | Maintenance | OS coverage (verified wheels/packages) | Interface | Notes |
|---|---|---|---|---|---|---|---|
| Gmsh | 5.0.0 / 2026-12-18 (4.15.2 / 2026-03-24) | GPL-2.0-or-later with exception (project); PyPI 5.0.0 says AGPLv3+ | Yes | Active | Win x64, macOS arm64/x86, Linux x64 | Python API, CLI | [docs](https://gmsh.info/doc/texinfo/gmsh.html) |
| Netgen / NGSolve | 6.2.2608 / 2026-10-01 | LGPL-2.1-only | Yes | Active | Win x64, macOS universal2, Linux x64 | Python API | [site](https://ngsolve.org/) |
| TetGen | 1.6.0 / 2020-08-31 | AGPL-3.0-or-later | Yes | Dormant core; wrapper active | all via wrapper | Python wrapper | [WIAS](http://wias-berlin.de/software/tetgen) |
| meshio | 5.3.5 / 2024-01-31 | MIT | Yes | Low activity | pure Python | Python API, CLI | [repo](https://github.com/nschloe/meshio) |

### Inferences
- Pin Gmsh 4.15.2 for the first build. A four-day-old major release with a new default 3-D algorithm, removed features and a changed licence declaration is a poor foundation for reproducible meshes; adopt 5.x after a patch release and after re-running the benchmark suite. Record the Gmsh version and all mesh options with every mesh because algorithm changes alter results.
- For a private, unpublished local tool, neither GPL nor AGPL on Gmsh creates an obligation (see section 9); the discrepancy matters only if Cortexa is ever distributed or exposed to other users over a network.
- An automatic mesh-convergence study is simple to orchestrate: generate three or more meshes with a constant size ratio above 1.3, run the same deck, and compute apparent order and GCI on a few scalar outputs (peak displacement, a probed stress, first natural frequency). Flag the result "not in asymptotic range" when the apparent order is implausible or convergence is oscillatory, and never apply GCI to a stress at a singular point (sharp re-entrant corner, point load).
- Use second-order tetrahedra (C3D10) as the default element for automatic solid meshing. The COFEA LE1 data show how badly coarse linear elements can under-predict stress; this is a general, well-known property of linear tetrahedra and triangles.
- Minimum quality gate before solving: no inverted elements (non-positive Jacobian), a floor on the Gmsh quality measure, and a cap on element count tied to available memory. A failed gate is a "mesh failure", not a design failure.
- meshio is acceptable as an optional converter but should not sit on the critical path given its release gap; Gmsh can write the solver deck mesh directly and the `.frd` reader is project-owned.

### Gaps
- The exact signature and accepted quality names of `gmsh.model.mesh.getElementQualities` were not verified (the GitLab raw file was behind a bot wall). Prior knowledge, unverified: it accepts names such as `minSICN`, `minSIGE` and `gamma`.
- Prior knowledge, unverified: Gmsh can export Abaqus/CalculiX `.inp` meshes directly. Confirm before relying on it.
- Why Gmsh 5.0.0's PyPI metadata says AGPLv3+ is unexplained; ask upstream or inspect the wheel's bundled licence files.
- Whether meshio is formally archived could not be checked (GitHub API blocked).
- The Celik procedure's equations were not read from the paper itself.

---

## 3. CFD: OpenFOAM (two distributions), SU2, automation and hardware

### Takeaway
CFD should be deferred until structural and thermochemical stages work. When it arrives, OpenFOAM is the general-purpose choice but runs natively only on Linux (WSL2, Multipass or containers elsewhere), while SU2 ships native binaries for Windows, macOS and Linux and is the better fit for compressible external aerodynamics. No official OpenFOAM hardware sizing rule exists; the only figures found are forum heuristics and vendor/cloud benchmarks. A non-expert cannot safely automate turbulence-model choice, near-wall meshing or the judgement that a result is converged and mesh-independent.

### Cited Findings

**OpenFOAM Foundation (openfoam.org)**

- Current version: OpenFOAM v14, released 14 July 2026; "distributed only under the GNU General Public Licence v3" — [openfoam.org/download](https://openfoam.org/download/).
- Install routes: "Packaged installation for Ubuntu Linux"; "Compile the OpenFOAM source code to run on other Linux distributions"; "Run on Windows using WSL. A convenient installation using the Ubuntu package"; "Run on macOS using Multipass" — [openfoam.org/download](https://openfoam.org/download/).

**OpenFOAM by OpenCFD (openfoam.com)**

- Current version: OpenFOAM-v2612, "released on 16/12/2026"; "OpenCFD is an affiliate of KEYSIGHT" — [openfoam.com/download](https://www.openfoam.com/download).
- Install routes: precompiled packages for Debian/Ubuntu, openSUSE, CentOS/RedHat/Fedora and Docker; "Mac (using Docker)"; Windows via "Docker", "MinGW" and "Windows 10 native (WSL)" — [openfoam.com/download](https://www.openfoam.com/download).
- conda-forge's `openfoam` package is stale at v2412 (April 2025), linux-64 only, `GPL-3.0-only` — [conda-forge openfoam](https://anaconda.org/conda-forge/openfoam).
- OpenCFD's documentation has a "Verification and Validation" section linking tutorial cases checked against reference data — [OpenFOAM docs V&V](https://doc.openfoam.com/2212/examples/verification-validation/).

**Automation tooling**

- foamlib 1.10.7 (2026-12-01), `GPL-3.0-only` on PyPI, Python ≥ 3.12, pure Python; weekly-cadence releases — [PyPI foamlib](https://pypi.org/project/foamlib/). It offers dict-like `FoamFile`/`FoamFieldFile`, `FoamCase` ("Configure, run, and access results of OpenFOAM cases"), `AsyncFoamCase` and a Slurm variant, and is "Fully compatible: Works with OpenFOAM from both openfoam.com and openfoam.org" — [foamlib README](https://github.com/gerlero/foamlib).
- PyFoam 2026.6 (2026-06-30), GPL v2 or later; its previous release was 2023.7. It can "analyze the logs produced by OpenFoam-solvers", "execute OpenFoam-solvers and utilities and analyze their output simultaneously", and "plots the residuals"; it works "strictly 'from the outside': by writing parameter files and reading the output of the solvers" — [PyPI PyFoam](https://pypi.org/project/PyFoam/).
- fluidfoam 0.3.1 (2026-10-10), GPL-3.0-or-later, is a post-processing reader — [PyPI fluidfoam](https://pypi.org/project/fluidfoam/).

**SU2**

- Current version 8.6.0 "Harrier" — [SU2 README](https://raw.githubusercontent.com/su2code/SU2/master/README.md). Releases: v8.6.0 on 30 Oct (latest), v8.5.0 on 27 Apr, v8.4.0 on 12 Jan — [SU2 releases](https://github.com/su2code/SU2/releases). The page omits years; conda-forge uploaded 8.5.0 on 2026-04-28, which places these in 2026 — [conda-forge su2](https://anaconda.org/conda-forge/su2).
- Licence: "SU2 is available freely for use under the GNU Lesser General Public License, version 2.1" — [SU2 download](https://su2code.github.io/download.html). Conflict: conda-forge metadata lists `GPL-2.0-or-later` — [conda-forge su2](https://anaconda.org/conda-forge/su2).
- Prebuilt binaries: SU2 and SU2-MPI for Linux, macOS and Windows; MPI builds need MPICH (Linux/macOS) or Microsoft MPI (Windows); "Discrete Adjoint functionality is not available when using the binary executables" — [SU2 download](https://su2code.github.io/download.html). conda-forge covers only linux-64 and linux-aarch64 — [conda-forge su2](https://anaconda.org/conda-forge/su2).
- Scope: "computational fluid dynamics and aerodynamic shape optimization", extended to "electrodynamics and chemically reacting flows" — [SU2 README](https://raw.githubusercontent.com/su2code/SU2/master/README.md).
- SU2 maintains a V&V collection including a manufactured-solution case for compressible Navier–Stokes, the 2-D zero-pressure-gradient flat plate and 2-D bump-in-channel RANS verification cases, and a shock-wave/boundary-layer interaction case — [SU2 V&V](https://su2code.github.io/vandv/home/).

**Other candidate**

- CalculiX itself lists "Laminar and turbulent incompressible flow" and "compressible flow" CFD capability — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).

**Hardware and run-time guidance (published sources only)**

- No official OpenFOAM memory-per-cell figure was found. Forum posts give 1 GB, 2 GB and 4 GB per million cells as rules of thumb, and advise testing a similar tutorial because "the RAM needed varies with the solver and the type of mesh" (search summary; user forum, not official) — [CFD Online thread](https://www.cfd-online.com/Forums/openfoam/255626-how-much-ram-does-openfoam-need.html?nojs=1).
- Intel's solution brief describes OpenFOAM as "highly memory bound" (search summary) — [Intel OpenFOAM brief](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2022-05/openfoam-scalable-processors-brief.pdf).
- Community hardware guidance gives about 2–4 CPU cores per memory channel before scaling flattens (search summary; forum) — [CFD Online hardware guide](https://cfd-online.com/Forums/hardware/234076-general-recommendations-cfd-hardware-wip.html).
- AWS reports simpleFoam scaling "linear up to ~900 cores (~40,000 cells per core)" on motorBike meshes of roughly 18 M and 35 M cells; a summary of that work suggests 50K–100K cells per core (search summary; cluster data, not workstation data) — [AWS HPC blog](https://aws.amazon.com/blogs/hpc/getting-the-best-openfoam-performance-on-aws); [CFD Engine newsletter](https://www.cfdengine.com/newsletter/089).

**Technology record — CFD**

| Tool | Version / date | Licence | Maintenance | Windows 11 | macOS Apple Silicon | Linux | Automation | Integration complexity | Docs |
|---|---|---|---|---|---|---|---|---|---|
| OpenFOAM Foundation | v14 / 2026-07-14 | GPL-3.0 | Active, yearly | WSL (Ubuntu package) | Multipass VM | Ubuntu package or source | foamlib, PyFoam, case files | High | [openfoam.org](https://openfoam.org/download/) |
| OpenFOAM (OpenCFD/Keysight) | v2612 / 2026-12-16 | GPL-3.0 (per conda-forge metadata) | Active, twice yearly | Docker, MinGW build, WSL | Docker | packages, Docker | foamlib, PyFoam, case files | High | [openfoam.com](https://www.openfoam.com/download) |
| SU2 | 8.6.0 / 30 Oct (2026 inferred) | LGPL-2.1 | Active | native binary | native macOS binary (CPU architecture not verified) | native binary, conda-forge | config file plus mesh; subprocess; Python wrapper from source | Medium–high | [SU2 docs](https://su2code.github.io/) |
| foamlib | 1.10.7 / 2026-12-01 | GPL-3.0-only | Very active | pure Python | pure Python | pure Python | Python API | Low | [docs](https://foamlib.readthedocs.io/) |
| PyFoam | 2026.6 / 2026-06-30 | GPL-2.0-or-later | Sporadic | pure Python | pure Python | pure Python | CLI utilities, Python | Low–medium | [wiki](http://openfoamwiki.net/index.php/Contrib_PyFoam) |

### Inferences
- The two OpenFOAM lines have diverged in case syntax and solver names over recent versions (prior knowledge, unverified in this session), so Cortexa must pick one distribution and one version and pin it in a container image. Templates written for one will not run unchanged on the other.
- For a single-user desktop, the least fragile OpenFOAM route is a pinned container image (Docker/Podman on Linux and macOS, WSL2 on Windows 11). That adds a multi-gigabyte dependency and a virtualisation layer the user must have enabled; this alone justifies deferring CFD.
- SU2 is attractive for the first compressible external-aerodynamics capability because it is a single binary per platform driven by one config file and one mesh, with a published V&V collection tied to the NASA TMR cases.
- A realistic consumer-PC budget is cases in the hundreds of thousands to low millions of cells; anything larger should be refused or warned about. This is an inference from the memory heuristics above, not a published limit. Run time must be measured, not promised.
- What a non-expert cannot safely automate: choice of turbulence model and wall treatment; boundary-layer mesh resolution (y+); domain size and far-field boundaries; time-step and scheme choice for transient or compressible flows; distinguishing "residuals dropped" from "answer is right"; mesh independence of forces; and anything involving separation, transition, combustion or hypersonics. Cortexa should therefore expose only curated, pre-verified case templates (for example bluff-body drag at low Mach, internal duct flow) with fixed modelling choices and stated validity ranges, and label everything else "exploratory".
- foamlib is the better automation base than PyFoam (cadence, typed API, async), but it requires Python ≥ 3.12, which constrains the orchestration interpreter.

### Gaps
- No official hardware or run-time guidance from either OpenFOAM distribution was found; nothing workstation-specific could be cited.
- SU2 macOS binary architecture (arm64 versus x86_64 under Rosetta) is unverified. Release asset names could not be read.
- openfoam.com's licence statement was not on the page read; GPL-3.0 is taken from conda-forge metadata.
- Syntax divergence between the two OpenFOAM distributions was not verified from documentation in this session.
- Current maintenance state of third-party native builds (Homebrew OpenFOAM on macOS, blueCFD on Windows) was not researched.
- No peer-reviewed open-source CFD code comparison was retrieved.

---

## 4. Thermal and chemistry: Cantera, CoolProp, NASA CEA, RocketCEA, thermal and radiation solvers

### Takeaway
The thermochemistry layer is the easiest win: Cantera, CoolProp and NASA's new open-source CEA are permissively licensed, pip-installable on all three operating systems and callable in-process from Python. NASA CEA was re-released in 2026 as an Apache-2.0 re-implementation with official Python bindings, which makes RocketCEA (GPL, wraps the legacy Fortran) unnecessary. For spacecraft thermal analysis there is no mature open-source equivalent of ESATAN or Thermal Desktop; the practical route is CalculiX conduction plus cavity radiation for component level, and a project-owned lumped-node network with view factors from pyviewfactor (or the alpha-stage pycanha) for system level.

### Cited Findings

**Cantera**

- Current version 3.2.0, released 2025-11-18 (3.2.0b1 on 2025-11-01; 3.1.0 on 2024-12-18); licence BSD-3-Clause; Python `<3.15,>=3.10`; wheels for `win_amd64`, `macosx_11_0_arm64`, `macosx_10_15_x86_64`, manylinux x86_64 and aarch64 — [PyPI Cantera](https://pypi.org/project/Cantera/). conda-forge 3.2.0 covers linux-64, linux-aarch64, osx-64, osx-arm64 and win-64 — [conda-forge cantera](https://anaconda.org/conda-forge/cantera). The stable documentation is labelled "Cantera 3.2.0 documentation" — [Cantera Python examples](https://cantera.org/stable/examples/python/index.html).
- Install routes listed: Conda, Pip, Ubuntu and compiling from source; the science reference covers thermodynamics, kinetics, transport, reactors and 1-D flames — [cantera.org](https://cantera.org/).
- Relevant shipped Python examples include "Converging-Diverging Nozzle", "Isentropic, adiabatic flow", "Adiabatic flame temperature including solid carbon formation", "Equilibrium with charged species and multiple condensed phases", "Sound speeds", "Critical state properties", "Rankine cycle", "Shock-tube species profiles as a function of time", "Laminar flame speed calculation" and "Ignition delay" cases; other languages include "Isentropic nozzle flow" and "Nozzle with compressible flow" — [Cantera Python examples](https://cantera.org/stable/examples/python/index.html).

**CoolProp**

- Current version 8.1.0 (2026-11-23; 8.0.0 on 2026-06-27); licence MIT; Python ≥ 3.9; wheels for `win_amd64`, `win_arm64`, `win32`, macOS arm64 and x86_64, manylinux x86_64 and aarch64, and WebAssembly (pyemscripten) — [PyPI CoolProp](https://pypi.org/project/CoolProp/). conda-forge 8.1.0 covers linux-64, osx-64, osx-arm64 and win-64 — [conda-forge coolprop](https://anaconda.org/conda-forge/coolprop).
- The pure and pseudo-pure fluid list (CoolProp 8.1.0 docs) includes ParaHydrogen, OrthoHydrogen, Hydrogen, Oxygen, Methane, Nitrogen, Helium, Ethanol, NitrousOxide, Ammonia, Xenon, Krypton, CarbonDioxide, Water, Propane, n-Dodecane, Fluorine, Argon and Neon — [CoolProp fluid list](https://coolprop.org/fluid_properties/PurePseudoPure.html).

**NASA CEA (new open-source release)**

- NASA publishes "A modernized version of NASA's Chemical Equilibrium with Applications" under Apache-2.0; it is "a complete re-implementation of the original CEA software, with initial development supported by the NASA Engineering & Safety Center (NESC)" — [nasa/cea](https://github.com/nasa/cea); [CEA documentation](https://nasa.github.io/cea/).
- Applications: "estimation of theoretical rocket performance, Chapman-Jouguet detonation characteristics, and shock-tube parameters for incident and reflected shocks"; "Over 2000 species are contained in the thermodynamic database" — [CEA documentation](https://nasa.github.io/cea/).
- Python: `python -m pip install cea` (Python 3.11 or newer), `import cea`; the binding "has been compiled and run on macOS, Linux, and Windows"; prebuilt executables and shared libraries are on the Releases page; source builds need CMake 3.19+ and a Fortran compiler — [nasa/cea](https://github.com/nasa/cea).
- PyPI `cea` is at 3.3.4 (2026-08-28), Apache-2.0, with wheels for `win_amd64`, `macosx_14_0_arm64`, `macosx_15_0_x86_64` and manylinux x86_64; the first PyPI release (3.0.0) was 2026-02-20, with 12 releases in total to date — [PyPI cea](https://pypi.org/project/cea/). It is not on conda-forge — [conda-forge](https://anaconda.org/conda-forge/cea).
- The documentation reproduces the classic NASA RP-1311 examples (equilibrium examples 1–5 and 14, rocket examples 8–13, detonation example 6, shock examples) — [CEA documentation](https://nasa.github.io/cea/).
- The changelog shows numerically significant fixes during 2026, for example in 3.3.4: "Fixed premature convergence of minor elements such as carbon in database Air ... This can add Newton iterations and slightly change equilibrium results" and corrected downstream shock Mach numbers — [CEA CHANGELOG](https://raw.githubusercontent.com/nasa/cea/main/CHANGELOG.md).
- NASA NESC Technical Bulletin 26-04 is titled "Updates and Modernization of NASA's Chemical Equilibrium with Applications (CEA) Code" — [NASA NESC TB 26-04](https://www.nasa.gov/centers-and-facilities/nesc/tb-26-04-updates-and-modernization-of-nasas-chemical-equilibrium-with-applications-cea-code/).

**RocketCEA and other wrappers**

- RocketCEA 1.2.3 (2026-01-19), GNU GPL: "wraps the FORTRAN CEA code"; "does not use the FORTRAN CEA2.f file directly. Many modifications have been made in order to wrap CEA with f2py"; default units are English with SI available — [PyPI rocketcea](https://pypi.org/project/rocketcea/). PyPI ships a `win_amd64` wheel and a source distribution only — [PyPI rocketcea](https://pypi.org/project/rocketcea/). Not on conda-forge — [conda-forge](https://anaconda.org/conda-forge/rocketcea).
- CEA-Wrap 2.1.2 (2026-09-14), GNU GPL, is another wrapper around the legacy executable — [PyPI CEA-Wrap](https://pypi.org/project/CEA-Wrap/).

**Thermal conduction and radiation**

- CalculiX covers steady-state and transient heat transfer, coupled thermomechanical analysis, "prescribed convection conditions and forced convection" and "prescribed radiation conditions and cavity radiation" — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).
- CalculiX computes view factors for cavity radiation: surfaces are triangulated and "the viewfactor between two triangles is calculated"; there is a `*VIEWFACTOR` keyword (read/write), and view-factor calculation is parallelised via `CCX_NPROC_VIEWFACTOR` — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- pyviewfactor 1.1.1 (2026-11-30), MIT, Python ≥ 3.10: "a lightweight open-source Python library for exact view-factor computations on polygonal meshes" with "geometric visibility analysis, obstruction detection, accurate view factor computation", using a double-contour integration method; it has a JOSS paper badge — [PyPI pyviewfactor](https://pypi.org/project/pyviewfactor/).
- pycanha 0.23.0 (2026-10-05), MIT, "Development Status :: 3 - Alpha", Python ≥ 3.13: "Thermal analysis Python package built on pycanha-core" — [PyPI pycanha](https://pypi.org/project/pycanha/). pycanha-core 0.24.0 (2026-11-23) ships wheels for `win_amd64`, `macosx_26_0_arm64` and `manylinux_2_39_x86_64` — [PyPI pycanha-core](https://pypi.org/project/pycanha-core/). It was presented at an ESA thermal workshop as a lumped-parameter thermal analysis tool with C++ solvers and a Python interface (search summary) — [ESA Indico, Oct 2024](https://indico.esa.int/event/520/contributions/9859/).
- SATMO: "an open-source, MATLAB-based, six-node thermal analysis program designed for satellites in low-altitude circular orbits", validated against Thermal Desktop "to within 1.17 °C for a 10 cm × 10 cm × 10 cm CubeSat"; it "requires a MATLAB license" — [arXiv 2512.07896](https://arxiv.org/abs/2512.07896).
- missiontools (0.2.3, 2026-08-07, MIT) includes a lumped-parameter `ThermalCircuit` class (search summary) — [missiontools thermal API](https://missiontools.readthedocs.io/en/stable/api/thermal.html); [PyPI missiontools](https://pypi.org/project/missiontools/).
- A TU Delft thesis describes open-source modular Python thermal analysis for CubeSats and PocketQubes (search summary) — [TU Delft repository](https://repository.tudelft.nl/record/uuid:74339e69-0fdb-4ce9-96d1-a909e729fb96).
- The industry-standard tools named across these sources (ESATAN, Thermica/Thermisol, Thermal Desktop) are commercial — [Airbus Thermica](https://airbus.com/en/space/customer-services/systema/thermica-and-thermisol); [arXiv 2512.07896](https://arxiv.org/abs/2512.07896).
- FiPy 4.0.3 (2026-06-18), NIST public-domain licence, is a finite-volume PDE library usable for simple diffusion problems — [conda-forge fipy](https://anaconda.org/conda-forge/fipy).

**Technology record — thermal and chemistry**

| Tool | Version / date | Licence | Maintenance | Windows 11 | macOS Apple Silicon | Linux | Interface | Integration complexity | Docs |
|---|---|---|---|---|---|---|---|---|---|
| Cantera | 3.2.0 / 2025-11-18 | BSD-3-Clause | Active, about yearly | wheel | wheel | wheel | Python in-process | Low | [cantera.org](https://cantera.org/) |
| CoolProp | 8.1.0 / 2026-11-23 | MIT | Active | wheel (x64 and ARM64) | wheel | wheel | Python in-process | Low | [coolprop.org](https://coolprop.org/) |
| NASA CEA (`cea`) | 3.3.4 / 2026-08-28 | Apache-2.0 | Active, new in 2026 | wheel | wheel (macOS 14+) | wheel (x86_64) | Python in-process; CLI | Low | [nasa.github.io/cea](https://nasa.github.io/cea/) |
| RocketCEA | 1.2.3 / 2026-01-19 | GPL (version not confirmed) | Sporadic | wheel | source build | source build | Python in-process | Medium (Fortran toolchain off Windows) | [docs](http://rocketcea.readthedocs.org/en/latest/) |
| pyviewfactor | 1.1.1 / 2026-11-30 | MIT | Active | pure Python | pure Python | pure Python | Python | Low | [docs](https://arep-dev.gitlab.io/pyViewFactor/) |
| pycanha | 0.23.0 / 2026-10-05 | MIT | Active, alpha | wheel | wheel (macOS 26) | wheel (glibc 2.39) | Python | Medium, immature | [repo](https://github.com/pycanha-project/pycanha) |

### Inferences
- Use NASA's `cea` package as the reference for rocket performance (chamber temperature, characteristic velocity, ideal specific impulse) and Cantera for anything needing kinetics, transport or custom reactor networks. Cross-checking the two on the same propellant combination is a cheap built-in consistency test.
- The `cea` package is under a year old on PyPI and its changelog shows result-affecting fixes; pin the version in every experiment record and re-run the RP-1311 examples as a regression suite on upgrade.
- RocketCEA should not be a dependency: GPL, legacy modified Fortran, English default units, and no macOS or Linux wheel. It remains useful as an independent cross-check on Windows.
- All chemistry outputs are ideal-equilibrium or frozen-flow theoretical values. They must be labelled as theoretical performance, not delivered engine performance; real engines fall short because of losses these models do not include.
- CoolProp covers the cryogenic propellants the brief implies (para-hydrogen, oxygen, methane, nitrogen, helium), so tank and feed-system property look-ups need no other library.
- For spacecraft thermal work the honest position is: component-level conduction with enclosure radiation is available now through CalculiX; orbit-level thermal balance (solar, albedo, planetary infrared, eclipse) needs a project-owned lumped-node model fed by Cortexa's own ephemeris and environment data. pyviewfactor can supply geometric view factors. pycanha is the only purpose-built open-source candidate found, but it is alpha, needs Python ≥ 3.13 and very recent operating-system baselines.
- Elmer and OpenFOAM both have surface-to-surface radiation models (prior knowledge, unverified in this session) and are fallback options if CalculiX cavity radiation proves inadequate.

### Gaps
- Whether pycanha models orbital heating (solar, albedo, planetary infrared) was not verified; its documentation was not read.
- Elmer's and OpenFOAM's radiation/view-factor documentation was not retrieved; the one search attempted returned only commercial-vendor pages.
- No validation evidence for CalculiX cavity radiation against a spacecraft thermal benchmark was found.
- The content of NESC TB 26-04 could not be extracted (page was navigation-heavy); only its title is verified.
- Whether a Cantera 3.3 or 4.0 is imminent was not determined; PyPI shows 3.2.0 as latest after 13 months.
- NASA's legacy CEA2 distribution status and terms were not researched.

---

## 5. Multiphysics coupling: preCICE, and why to keep solvers separate

### Takeaway
preCICE is the credible open-source coupling library and has official adapters for exactly the solvers shortlisted here (CalculiX, OpenFOAM, SU2, code_aster, FEniCSx), but it is effectively Linux-first and adds another moving part. Cortexa should default to separate, sequential (one-way) solver runs and introduce preCICE only for a specific case where two-way interaction demonstrably changes the answer.

### Cited Findings

- Latest release is v3.5.0; "the preCICE library is licensed under LGPLv3" — [precice.org](https://precice.org/). conda-forge `precice` 3.5.0 was uploaded 2026-11-11 and `pyprecice` 3.5.0 on 2026-11-12; both are built only for `linux-64` and `osx-64` — [conda-forge precice](https://anaconda.org/conda-forge/precice); [conda-forge pyprecice](https://anaconda.org/conda-forge/pyprecice). PyPI `pyprecice` ships source only — [PyPI pyprecice](https://pypi.org/project/pyprecice/).
- Official adapters, hosted and maintained "to work with the latest release of preCICE (unless stated otherwise)": CalculiX (structure part in conjugate heat transfer and fluid–structure interaction), code_aster, deal.II, DuMuX, DUNE, FEniCS (legacy), FEniCSx, Nutils, OpenFOAM (fluid part in CHT, FSI and fluid–fluid) and SU2 (fluid part in FSI); the table carries a "Maintainer needed" note in the SU2 row — [preCICE adapters overview](https://precice.org/docs/adapters/overview/).
- Third-party adapters include Elmer FEM ("looking for maintainers!"), Ansys Fluent ("Experimental") and COMSOL ("Currently not maintained") — [preCICE adapters overview](https://precice.org/docs/adapters/overview/).
- CalculiX's own site lists the preCICE adapter: "An adapter allows to couple CalculiX via preCICE to other solvers (e.g. OpenFOAM, SU2, or any in-house solver) for fluid-structure interaction" — [dhondt.de](https://www.dhondt.de/).
- CalculiX already contains a monolithic "coupled thermomechanical analysis" (steady state and transient) — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).
- MOOSE is the main open-source alternative philosophy: a "Fully-coupled, fully-implicit multiphysics solver" — [idaholab/moose](https://github.com/idaholab/moose).
- The project brief itself instructs: "Do not automatically combine every physics engine into every simulation; use individual solvers where appropriate; investigate multiphysics coupling only when justified" — project brief, Part V §17 (local file `00_project_brief.md`).

### Inferences
- The most common aerospace coupling need at Cortexa's level, thermal stress, does not need preCICE: run a CalculiX heat-transfer step and apply the temperature field to a static step in the same deck or a follow-on deck.
- One-way file-based hand-offs cover most early scenarios: CEA or Cantera gas properties into a nozzle heat-flux estimate into a CalculiX thermal run; CFD surface pressures mapped once on to a structural model; environment temperatures from the solar-system model into thermal boundary conditions. Each hand-off is an explicit, recorded interface with its own assumptions, which suits the experiment-record requirement.
- Two-way coupling is justified only when the feedback is first-order: flexible structures whose deflection changes the aerodynamic load, conjugate heat transfer where wall temperature materially changes the flow, or tightly coupled ablation. These are stage-5 topics.
- Arguments for keeping solvers separate: failures stay isolated and classifiable; each solver can be verified against its own benchmarks; versions can be pinned independently; a coupled run multiplies run time and the number of numerical parameters (coupling scheme, relaxation, data mapping) that a non-expert cannot tune; and preCICE has no verified Windows-native or Apple Silicon conda package, pushing coupled runs into a Linux container anyway.
- If coupling is adopted, the natural pairing is OpenFOAM plus CalculiX inside one Linux container image with preCICE, because both adapters are official and the tutorial cases exist.

### Gaps
- preCICE's own guidance on when partitioned coupling is appropriate was not found on the pages read.
- The meaning and scope of the "Maintainer needed" note (SU2 adapter only, or a general call) is ambiguous in the extracted table.
- Native Windows and Apple Silicon support for preCICE (outside conda-forge) was not verified.
- Which CalculiX and OpenFOAM versions the current adapters support was not checked.

---

## 6. Result formats and visualization in a web-technology front end

### Takeaway
Convert solver output to VTK unstructured-grid files (VTU) on the Python side as the archival analysis format, then derive a lightweight surface payload for the browser. vtk.js still has no unstructured-grid reader, so the choice is between (a) extracting the surface with PyVista/VTK and sending triangles plus per-vertex scalars to Three.js as glTF or raw typed arrays, or (b) embedding a trame/PyVista remote-rendering view. Option (a) fits a Three.js application best; option (b) is a low-effort fallback for large models and volume slicing.

### Cited Findings

- CalculiX writes results to an ASCII `.frd` file and tabular output to `.dat` — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf). ccx2paraview converts `.frd` to VTK/VTU and "Generates von Mises and principal components for stress and strain tensors"; it "Creates separate file for each output interval" — [PyPI ccx2paraview](https://pypi.org/project/ccx2paraview/).
- VTK 9.7.3 (2026-12-21), BSD-3-Clause, wheels for Windows x64, macOS arm64 and x86_64, Linux x86_64 and aarch64 — [PyPI vtk](https://pypi.org/project/vtk/); [conda-forge vtk](https://anaconda.org/conda-forge/vtk).
- PyVista 0.49.3 (2026-11-24), MIT, Python ≥ 3.10, pure-Python wheel — [PyPI pyvista](https://pypi.org/project/pyvista/). Its `Plotter` exposes `export_gltf`, `export_html`, `export_obj`, `export_vrml` and `export_vtksz` — [PyVista docs](https://docs.pyvista.org/user-guide/jupyter/trame.html).
- PyVista's trame backend supports "both server and client-side rendering"; "The server-side rendering mode of the Trame backend works by streaming the current render window to a canvas ... and then passing any user actions from the canvas back to the VTK render window" (via `vtkRemoteView` in trame-vtk) — [PyVista trame docs](https://docs.pyvista.org/user-guide/jupyter/trame.html).
- trame 4.0.0 (2026-09-09), Apache-2.0, Python ≥ 3.10: "a web framework that weaves together open source components into customized visual analytics" — [PyPI trame](https://pypi.org/project/trame/). trame-vtk 2.11.17 (2026-09-22), BSD — [PyPI trame-vtk](https://pypi.org/project/trame-vtk/).
- ParaView 6.2.1 on conda-forge (builds Nov–Dec 2026), BSD-3-Clause, for linux-64, linux-aarch64, osx-64, osx-arm64 and win-64 — [conda-forge paraview](https://anaconda.org/conda-forge/paraview).
- vtk.js 38.3.3 (published 2026-12-21), BSD-3-Clause — [npm @kitware/vtk.js](https://www.npmjs.com/package/@kitware/vtk.js). Its API index lists `XMLPolyDataReader`, `XMLImageDataReader`, `GLTFImporter`, `WarpScalar`, `LookupTable`, `ColorTransferFunction`, `ScalarBarActor`, `Cutter` and `ClipClosedSurface`, and contains no unstructured-grid reader or class (scan of the API index in this session) — [vtk.js API](https://kitware.github.io/vtk-js/api/).
- Kitware forum replies state that vtk.js does not support unstructured grids and that "only Polydata and ImageData can be used for rendering"; the suggested routes are extracting the surface or using trame, where "Supporting unstructured data is built-in" (search summary; some threads are old) — [VTK discourse 13513](https://discourse.vtk.org/t/vtk-js-unstructured-grid/13513); [VTK discourse 14938](https://discourse.vtk.org/t/trying-to-view-vtu-or-vtk-file-in-the-web/14938/4).
- A third-party npm package `vtk-unstructured-viewer` offers VTU parsing but is 0.0.x beta and its listing describes the licence as proprietary (search summary) — [npm vtk-unstructured-viewer](https://npmjs.com/package/vtk-unstructured-viewer).
- three.js 0.188.0 (published 2026-12-21), MIT — [npm three](https://www.npmjs.com/package/three).
- meshio reads and writes VTU, Exodus and Abaqus formats — [meshio README](https://github.com/nschloe/meshio). Gmsh 5.0 adds "new VTK/ParaView and PLY input/output" — [Gmsh CHANGELOG](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/CHANGELOG.txt).
- Exodus II: not produced by official ccx 2.24 (no mention in the manual) — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).

**Technology record — visualization**

| Tool | Version / date | Licence | Role | Notes |
|---|---|---|---|---|
| VTK (Python) | 9.7.3 / 2026-12-21 | BSD-3-Clause | Read/convert/filter results | Heavy wheel; all three OS |
| PyVista | 0.49.3 / 2026-11-24 | MIT | High-level VTK: surface extraction, warp, glTF export | Pure Python on top of VTK |
| trame | 4.0.0 / 2026-09-09 | Apache-2.0 | Embedded remote or local rendering web view | Runs its own Python web server |
| ParaView | 6.2.1 | BSD-3-Clause | Optional expert viewer | Large install; not needed in-app |
| vtk.js | 38.3.3 / 2026-12-21 | BSD-3-Clause | Browser rendering of PolyData/ImageData | No unstructured-grid reader |
| three.js | 0.188.0 / 2026-12-21 | MIT | Main scene renderer (project choice) | Needs custom colour-map shader or vertex colours |
| ccx2paraview | 3.2.0 / 2024-12-19 | GPL-3.0 | `.frd` to VTU | Run as CLI subprocess if used |

### Inferences
- Recommended pipeline: solver output → project-owned parser → VTU (archived with the experiment, opens in ParaView for an expert check) → PyVista `extract_surface` → compact payload for Three.js. The payload is a triangle index buffer, a float32 position buffer, a float32 displacement buffer and one float32 scalar buffer per field (von Mises, temperature, displacement magnitude), delivered either as glTF with custom vertex attributes or as raw binary buffers with a small JSON manifest.
- Keep scalars as raw per-vertex floats and colour-map them in a shader with a look-up texture, rather than baking colours server-side. This makes range changes, colour-map changes and unit switches instant and keeps the true numbers available for probing.
- Apply the displacement scale factor in the vertex shader (position + scale × displacement). Show the scale factor on screen at all times, because an exaggerated deformation is the classic way a results view misleads.
- Compute von Mises stress in the Python layer from the stress tensor and store it explicitly; record whether values are nodal-averaged (extrapolated and smoothed) or integration-point values, since peaks differ.
- PyVista's `export_gltf` is convenient for a first prototype but should be checked for whether it preserves raw scalar arrays or only baked colours.
- Surface-only display loses interior information. For slices and iso-surfaces, compute them in Python on request (PyVista `slice`, `contour`) and send the resulting PolyData the same way, or drop into a trame remote view for exploratory work.
- ccx2paraview is GPL-3.0; invoking its command-line tool as a subprocess keeps it separate. Importing it as a library merges it into the Python process. A project-owned `.frd` reader avoids the question and the single-maintainer risk (last release December 2024).

### Gaps
- Whether PyVista's glTF export retains raw scalar arrays as accessor data was not verified.
- vtk.js's current roadmap for unstructured grids (for example VTK compiled to WebAssembly) was not checked against 2026 release notes; the conclusion rests on the API index and older forum threads.
- No measurement of browser limits (triangle counts, memory) for result meshes was found or made.
- meshio's ability to read CalculiX `.frd` was not verified (prior knowledge, unverified: it does not).

---

## 7. Solver execution: isolation, logs, divergence detection, cancellation, reproducibility

### Takeaway
Run every solver as a child process in its own working directory, supervised by a job queue in the Python backend; use containers or WSL2 only for solvers that have no native build (OpenFOAM, preCICE, Code_Aster on macOS). Convergence state comes from solver-specific files (CalculiX `.sta`/`.cvg`, OpenFOAM logs), and reproducibility comes from recording the exact binary, package build, input files and environment variables with each run.

### Cited Findings

- CalculiX is invoked on a job name (the manual's example is `CalculiX -i beam`) and reads/writes files in the working directory: "the input (.inp) and output files (.dat, .frd, .sta, .cvg)" — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- CalculiX diagnostics: the `.sta` file "contains information on the number of" iterations and increments, and the `.cvg` file "is a synopsis of the screen output"; a file `ResultsForLastIterations.frd` can be generated for debugging — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- CalculiX's documented convergence logic: if no convergence is detected "it is checked whether the number of allowable iterations has been reached, if so the program stops"; divergence is checked "due to non-convergence in a material user subroutine", when "the force residual is larger than in the previous iteration AND larger than in the iteration before the previous iteration", or "due to the violation of a user-defined limit"; on divergence, "if the increment size is fixed by the user the program stops, else a new increment is started with a smaller size (unless the size is smaller than a user-defined quantity, in which case the program stops)" — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- The manual's interpretation rule: "A convergent solution with divergent residuals points to a local minimum, convergent residuals with a divergent solution point to a singular equation system (i.e. infinitely many solutions)" — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- CalculiX message conventions: "*INFO, *WARNING and *ERROR messages" are printed by the Fortran routines — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- Thread control for CalculiX is through `OMP_NUM_THREADS`, `CCX_NPROC_*` and `NUMBER_OF_CPUS` — [ccx 2.24 manual (PDF)](https://www.dhondt.de/ccx_2.24.pdf).
- OpenFOAM tooling: PyFoam can "execute OpenFoam-solvers and utilities and analyze their output simultaneously" and plot residuals from logs — [PyPI PyFoam](https://pypi.org/project/PyFoam/). foamlib's `AsyncFoamCase` can "Run exactly as many cases in parallel as your hardware can handle" — [foamlib README](https://github.com/gerlero/foamlib).
- Container/VM routes that vendors themselves name: OpenFOAM Foundation on Windows via WSL and on macOS via Multipass; OpenCFD via Docker on macOS and Docker, MinGW or WSL on Windows — [openfoam.org/download](https://openfoam.org/download/); [openfoam.com/download](https://www.openfoam.com/download). DOLFINx Docker images "support arm64 and amd64" — [DOLFINx README](https://raw.githubusercontent.com/FEniCS/dolfinx/main/README.md). Code_Aster distributes Singularity containers — [codeaster/src README](https://gitlab.com/codeaster/src).
- Apptainer/Singularity has no native Windows or macOS install; it needs a Linux VM such as WSL2 (search summary) — [Cornell CAC](https://cvw.cac.cornell.edu/containers/intro/installing-apptainer).
- Docker Desktop "is free for: Small businesses (fewer than 250 employees AND less than $10 million in annual revenue), Personal use, Education, Non-commercial open source projects" — [Docker Desktop licence](https://docs.docker.com/subscription/desktop-license/).
- Podman Desktop describes itself as a "free and open source tool for developers to work with containers and Kubernetes" — [podman-desktop.io](https://podman-desktop.io/).
- conda-forge records an exact version and build for each package and platform (the API returns per-file version, subdir and upload time), which is what was used to date the packages in these notes — [anaconda.org API, calculix](https://api.anaconda.org/package/conda-forge/calculix).
- NASA-STD-7009B requires records of M&S inputs and their pedigree and of uncertainty in inputs and results — [NASA-STD-7009B](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf).

### Inferences
- Execution model: one job equals one directory under the simulation-outputs store, containing the generated input files, a manifest and all outputs. The backend launches the solver with `subprocess.Popen` in a new process group (Windows: new process group or job object), with stdout and stderr redirected to a log file that is tailed for progress. The rendering process never loads solver code.
- Cancellation: terminate the process group, wait, then kill; mark the job "cancelled" and keep partial outputs. For containerised solvers, stop the container. A per-job wall-clock limit and a memory guard prevent runaway jobs from freezing the PC.
- Completion is not success. Classify from several signals: exit code; presence and size of the result file; `*ERROR` lines in the log; for CalculiX, the last line of `.sta` showing the final step reached its end time; iteration counts and cut-backs in `.cvg`; NaN or implausible magnitudes in parsed results (for example displacements larger than the model); for OpenFOAM, residual histories, bounding warnings and floating-point exceptions in the log (prior knowledge, unverified for exact message texts).
- Reproducibility record per run: solver name, version string printed by the solver, executable path and SHA-256, package manager build string (conda build or container image digest), operating system and CPU model, thread-count variables, mesher version and options, hashes of all input files, the random seed if any, and wall time. Results from different platforms or linear-solver back ends can differ in the last digits; comparisons should use tolerances.
- Ship solvers through a locked conda environment (conda-lock or pixi lock file) rather than asking the user to install them. One environment can hold CalculiX, Gmsh, VTK/PyVista, Cantera and CoolProp on all three operating systems; `cea` and foamlib come from pip into the same environment.
- Platform differences to plan for: Windows 11 needs WSL2 enabled for any container route (a one-time admin action and several GB of disk); macOS Apple Silicon runs Linux containers as arm64, so x86-only images run under emulation or not at all; Linux needs nothing extra. For stage 1–3 solvers no virtualisation is needed on any platform.
- Python version: foamlib needs ≥ 3.12, `cea` ≥ 3.11, Cantera supports 3.10–3.14, pycanha needs ≥ 3.13. Python 3.12 or 3.13 satisfies the shortlisted set (3.13 if pycanha is wanted).

### Gaps
- Exact CalculiX exit codes for error conditions were not found in the manual text search; behaviour must be characterised empirically with deliberately broken decks.
- OpenFOAM's log messages for divergence and its residual-control settings were not verified from official documentation in this session.
- Podman Desktop's licence identifier and its Windows/WSL2 requirements were not read beyond the home-page description.
- No authoritative source was found on determinism of CalculiX results across thread counts or solver back ends.

---

## 8. Verification, validation and honest labelling

### Takeaway
Cortexa can legitimately say "verified against benchmark X" when its own pipeline (mesher, deck writer, solver build, result reader) reproduces a published reference value within a stated tolerance on the user's machine; it cannot say "validated" unless results are compared with physical test data for the intended use. NASA-STD-7009B gives the vocabulary and a reporting structure, ASME V&V 10/20 give the method, and NAFEMS LE1/LE10, the CalculiX and Code_Aster test suites, the SU2 and OpenFOAM V&V cases and the Turbulence Modeling Resource supply the benchmarks.

### Cited Findings

**Standards and guides**

- NASA-STD-7009B, "Standard for Models and Simulations", approved 2024-03-05, status Active, "Superseding NASA-STD-7009A w/Change 1" — [NASA-STD-7009B PDF](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf); [NASA standards page](https://standards.nasa.gov/standard/NASA/NASA-STD-7009).
- 7009B definitions: "Verification: The process of determining the extent to which an M&S is compliant with its requirements and specifications as detailed in its conceptual models, mathematical models, or other constructs." "Validation: The process of determining the degree to which a model or a simulation is an accurate representation of the real world from the perspective of the intended uses of the M&S." "Credibility: The quality to elicit belief or trust in M&S results." — [NASA-STD-7009B PDF](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf).
- 7009B splits assessment in two. The M&S capability assessment (Appendix E.3) has factors Data Pedigree, Verification, Validation, Development Technical Review and Development Process/Product Management. The M&S results assessment (requirement [M&S 31], Appendix E.4) has six factors: "M&S Use Assessment", "M&S Input Pedigree", "M&S Uncertainty Characterization", "M&S Results Robustness", "M&S Use/Analysis Technical Review" and "M&S Use Process/Product Management" — [NASA-STD-7009B PDF](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf).
- 7009B sets no pass mark: "This Standard levies no requirements with respect to what levels to achieve (the sufficiency threshold levels), merely that the levels be determined and reported" — [NASA-STD-7009B PDF](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf).
- 7009B on sensitivity: "Sensitivity analysis is the study of an M&S' response to variations in input parameters to determine which parameters are key drivers to the M&S's results"; it also asks that results uncertainty, model uncertainty factors and factors of safety be recorded — [NASA-STD-7009B PDF](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf).
- The earlier 7009/7009A Credibility Assessment Scale used eight factors (verification, validation, input pedigree, results uncertainty, results robustness, use history, M&S management, people qualifications); 7009B's structure above replaces that list (search summary for the older list) — [Zang 2010 briefing](https://www3.nd.edu/~powers/vv.presentations/zang.pdf).
- ASME: V&V 10-2019, "Standard for Verification and Validation in Computational Solid Mechanics" (an ANSI listing marks it reaffirmed 2025); V&V 20-2009, "Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer", with supplement VVUQ 20.1-2024 on a multivariate validation metric; V&V 40-2018, "Assessing Credibility of Computational Modeling through Verification and Validation: Application to Medical Devices". ASME is renaming the series with a "VVUQ" prefix (search summary) — [ASME VVUQ](https://www.asme.org/codes-standards/publications-information/verification-validation-uncertainty); [ANSI V&V 10-2019 (R2025)](https://webstore.ansi.org/standards/asme/asme102019r2025); [ANSI V&V 40-2018](https://webstore.ansi.org/standards/asme/asme402018).
- AIAA G-077-1998, "Guide for the Verification and Validation of Computational Fluid Dynamics Simulations", is listed as reaffirmed 2002 and most recent; a 2016 NASA paper said an update was under way (search summary) — [ANSI AIAA G-077-1998 (R2002)](https://webstore.ansi.org/Standards/AIAA/AIAA0771998R2002); [NTRS 20160010173](https://ntrs.nasa.gov/citations/20160010173).

**Benchmark sources**

- NAFEMS: the linear-elastic, temperature and free-vibration tests are in publication TNSB Rev. 3, "The Standard NAFEMS Benchmarks", October 1990 (search summary) — [NAFEMS resource page](https://www.nafems.org/publications/resource_center/r0006/); [Abaqus benchmark overview](https://ceae-server.colorado.edu/v2016/books/bmk/ch04s01ovv01.html).
- LE1 (elliptic membrane, plane stress, 10 MPa outward pressure): target σyy = 92.7 MPa at point D (search summary of Abaqus documentation; value also printed in the COFEA study read directly) — [Abaqus LE1](https://abaqus-docs.mit.edu/2017/English/SIMACAEBMKRefMap/simabmk-c-le1.htm); [COFEA elliptic membrane results](https://cofea.readthedocs.io/en/latest/benchmarks/004-eliptic-membrane/results.html).
- LE10 (thick plate under 1 MPa pressure): target σyy = 5.38 MPa (compressive, −5.38 MPa) at point D (search summary) — [Abaqus LE10](https://abaqus-docs.mit.edu/2017/English/SIMACAEBMKRefMap/simabmk-c-le10.htm); [COMSOL thick plate model](https://doc.comsol.com/6.4/doc/com.comsol.help.models.sme.thick_plate/models.sme.thick_plate.pdf).
- NAFEMS also lists thermal test T1 (membrane with hot spot); FV-numbered free-vibration tests may come from a separate NAFEMS publication (search summary) — [NAFEMS resource page](https://www.nafems.org/publications/resource_center/r0006/).
- CalculiX ships a test-example archive with reference outputs and a "compare" script — [README.INSTALL](https://www.dhondt.de/ccx_2.24.README.INSTALL); [dhondt.de](https://www.dhondt.de/). Additional examples by Prof. Martin Kraska are linked from the official site — [calculix.de](https://www.calculix.de/).
- Code_Aster reports 4600 verification test cases — [code-aster.org](https://code-aster.org/).
- OpenFOAM (OpenCFD) documents verification and validation tutorial cases — [OpenFOAM docs V&V](https://doc.openfoam.com/2212/examples/verification-validation/).
- NASA Turbulence Modeling Resource: "As of 02/24/2026, the entire TMR site has been relocated to GitHub"; its purpose is "to provide a central location where Reynolds-averaged Navier-Stokes (RANS) turbulence models are documented", guided by the AIAA Turbulence Model Benchmarking Working Group, providing "simple test cases and grids, along with sample results (including grid convergence studies) from one or more previously-verified codes"; "it is not the intention of this effort to provide validation of turbulence models for a wide range of complex flows" — [TMR (new site)](https://tmbwg.github.io/turbmodels/).
- SU2's V&V page states the distinction plainly: "Verification activities assess whether a particular model has been implemented correctly in software, within the conditions and numerical checks of each case. No finite set of cases establishes that a solver is free of bugs. Validation activities assess whether a particular model matches the physical reality for a situation of interest, typically via comparison with experiment." Where exact solutions are unavailable, "code-to-code comparisons are made" on "a sequence of refined grids" — [SU2 V&V](https://su2code.github.io/vandv/home/).
- NASA CEA's documentation reproduces the RP-1311 example problems, usable as chemistry regression benchmarks — [CEA documentation](https://nasa.github.io/cea/).
- Mesh-convergence reporting: Celik et al. 2008 (J. Fluids Eng., doi 10.1115/1.2960953) is the standard procedure for Richardson-extrapolation-based discretisation uncertainty and the grid convergence index, requiring iterative convergence first and a refinement factor above 1.3 (search summary) — [BibBase record](https://bibbase.org/network/publication/celik-ghia-roache-freitas-coleman-raad-procedureforestimationandreportingofuncertaintyduetodiscretizationincfdapplications-2008).
- Element and mesh sensitivity is large in practice: on LE1 the COFEA coarse linear-triangle CalculiX result was 33.79 MPa against 92.7 MPa, whereas fine quadratic meshes approached the target — [COFEA elliptic membrane results](https://cofea.readthedocs.io/en/latest/benchmarks/004-eliptic-membrane/results.html).
- The project brief requires four fidelity levels and the eight failure classes, and that "A failed simulation must not automatically mean the design is physically impossible; a successful simulation must not automatically mean the real object is safe" — project brief, Parts V §14 and VII §23 (local file `00_project_brief.md`).

### Inferences

**Claim wording Cortexa can defend**

| Claim shown in the UI | What must be true |
|---|---|
| "Visual only" (Level 0) | No physics claim at all. |
| "Simplified model" (Level 1) | A named closed-form or reduced model with stated assumptions; unit-tested against textbook values. |
| "Numerical solution, unverified configuration" (Level 2) | Solver ran and converged, but this analysis type/element/pipeline version has no passing benchmark on this machine. |
| "Numerical solution; pipeline verified against [benchmark IDs]" (Level 2, verified) | The same solver build, mesher version, element type and analysis type reproduce listed benchmarks within stated tolerance on this installation; plus a mesh-convergence result for this model. |
| "Compared with test data: [source]" (toward Level 3) | A documented comparison with physical measurements relevant to the intended use, with quantified difference and uncertainty. |
| "Validated engineering analysis" | Not claimable by a personal tool on its own evidence. Reserve the word, or use it only when the user attaches external validation evidence and its scope. |

- "Verified against benchmark X" is a statement about code and pipeline correctness for that problem class only. It says nothing about whether the user's model (loads, constraints, material data, geometry idealisation) represents reality. The UI should print the scope next to the badge.
- Build an installation-time and upgrade-time verification suite: LE1 and LE10 (static stress), a pressure-vessel case with a closed-form solution (thick-walled cylinder, Lamé), a cantilever (deflection and first natural frequency against beam theory), a 1-D steady conduction case and a constrained-bar thermal-stress case with closed forms, plus a subset of the official CalculiX tests. Store pass/fail, the achieved error and the software versions; show the suite status in the app.
- For every user analysis at Level 2, run or offer an automatic three-mesh convergence check and report the apparent order and GCI for selected outputs, with an explicit "not converged with mesh" outcome.
- 7009B's results-assessment factors map well on to an experiment record: use assessment (is this analysis type inside the verified envelope), input pedigree (where each material property and load came from: measured, handbook, assumed), uncertainty characterisation, results robustness (sensitivity runs), technical review (none, for a personal tool; say so) and process management (versions, hashes). Reporting levels without claiming sufficiency is consistent with the standard's own stance.
- Safety factors are computed quantities relative to an allowable; label them "margin against [named allowable] under stated assumptions", never "safe".

**Failure classification (brief §23) mapped to observable evidence**

| Class | Typical evidence | What the UI should say |
|---|---|---|
| Invalid or incomplete input | Pre-flight validation fails; solver `*ERROR` on reading the deck; missing material, unconstrained rigid-body motion detected before solve | "The model definition is incomplete: …" |
| Insufficient scientific data | A required property or environment value is missing or flagged low-pedigree/extrapolated | "Not enough data to run this honestly" |
| Mesh-related failure | Mesher fails; inverted or very poor elements; solver reports non-positive Jacobian; results change strongly between mesh levels | "Mesh problem, not a design verdict" |
| Solver convergence failure | Iteration limit reached; repeated increment cut-backs; minimum increment reached (CalculiX `.sta`/`.cvg`) | "The solver did not converge; no result" |
| Numerical instability | NaN/Inf, residual blow-up, floating-point exception, singular matrix, implausible magnitudes | "Numerically unstable run; no result" |
| Design failure under specified assumptions | Converged, mesh-checked result exceeds an allowable (stress above yield, buckling factor below 1, temperature above limit) | "Under these assumptions the design exceeds …" |
| Actual physical failure | Only from physical test data, or from a model validated for that failure mode | Never asserted from simulation alone |
| Unvalidated approximation | Result produced by a model or regime outside the verified envelope (for example linear analysis with large strains, CFD template outside its Mach/Reynolds range) | "Outside the verified range; treat as indicative" |

- Order of checks matters: input → data → mesh → convergence → numerical sanity → engineering assessment. A run should only reach "design failure under assumptions" after passing all numerical gates, which implements the brief's rule that a failed simulation is not a physical verdict.

### Gaps
- NAFEMS target values were confirmed from secondary sources (vendor documentation and COFEA), not from the NAFEMS publication itself, which is not freely available online.
- ASME V&V 10 and 20 texts were not read (paywalled); edition data come from ASME/ANSI listings via search summary. Whether V&V 20 has a revision in progress is unknown.
- Whether AIAA has published a successor to G-077-1998 (R2002) could not be confirmed.
- The NASA standards web page text mentioned "Version B (Change 1)" with a 2016 change date in one extraction, which conflicts with the PDF cover (7009B approved 2024-03-05 superseding 7009A w/Change 1); the PDF is taken as authoritative.
- The count of cases in the CalculiX 2.24 test archive and its coverage by analysis type were not inspected.
- NASA-HDBK-7009 (implementation handbook) status was not checked.

---

## 9. Licensing: GPL solvers invoked as separate executables by a private application

### Takeaway
Using GPL (or AGPL) solvers privately creates no obligation to publish anything, and launching them as separate executables that exchange files keeps Cortexa's own code a separate work under the FSF's own reading. Obligations arise only on distribution, at which point bundled GPL binaries must be accompanied by their licences and source offers, and any Cortexa code that imports GPL Python libraries in-process would need a GPL-compatible licence.

### Cited Findings

- Private use: "The GPL does not require you to release your modified version, or any part of it. You are free to make modifications and use them privately, without ever releasing them." — [GPL FAQ #GPLRequireSourcePostedPublic](https://www.gnu.org/licenses/gpl-faq.html#GPLRequireSourcePostedPublic).
- Separate programs: "pipes, sockets and command-line arguments are communication mechanisms normally used between two separate programs. So when they are used for communication, the modules normally are separate programs. But if the semantics of the communication are intimate enough, exchanging complex internal data structures, that too could be a basis to consider the two parts as combined into a larger program." The FAQ adds that where the line falls "is a legal question, which ultimately judges will decide" — [GPL FAQ #MereAggregation](https://www.gnu.org/licenses/gpl-faq.html#MereAggregation).
- Fork and exec: "A main program that uses simple fork and exec to invoke plug-ins and does not establish intimate communication between them results in the plug-ins being a separate program." Dynamic linking with shared data structures is treated as "a single combined program" — [GPL FAQ #GPLPlugins](https://www.gnu.org/licenses/gpl-faq.html#GPLPlugins).
- Output: "The output of a program is not, in general, covered by the copyright on the code of the program. So the license of the code of the program does not apply to the output" — [GPL FAQ #WhatCaseIsOutputGPL](https://www.gnu.org/licenses/gpl-faq.html#WhatCaseIsOutputGPL).
- Aggregation: "The GPL permits you to create and distribute an aggregate, even when the licenses of the other software are nonfree or GPL-incompatible" — [GPL FAQ #MereAggregation](https://www.gnu.org/licenses/gpl-faq.html#MereAggregation).
- AGPL: "The GNU Affero GPL requires that modified versions of the software offer all users interacting with it over a computer network an opportunity to receive the source." — [GPL FAQ #UnreleasedModsAGPL](https://www.gnu.org/licenses/gpl-faq.html#UnreleasedModsAGPL).
- Gmsh's authors state their reading for their own code: "you cannot integrate this version of Gmsh (in full or in parts) in any closed-source software you plan to distribute (commercially or not)"; a commercial licence is available — [gmsh.info](https://gmsh.info/).
- Licences of the shortlisted components: CalculiX GPL-2.0-or-later — [calculix.de](https://www.calculix.de/); Gmsh GPL-2.0-or-later with exception (PyPI 5.0.0 metadata: AGPLv3+) — [LICENSE.txt](https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/LICENSE.txt), [PyPI gmsh JSON](https://pypi.org/pypi/gmsh/json); OpenFOAM GPL-3.0 — [openfoam.org/download](https://openfoam.org/download/); foamlib GPL-3.0-only — [PyPI foamlib](https://pypi.org/project/foamlib/); PyFoam GPL-2.0-or-later — [PyPI PyFoam](https://pypi.org/project/PyFoam/); pygccx GPL-3.0 — [calculix/pygccx](https://github.com/calculix/pygccx); ccx2paraview GPL-3.0 — [PyPI ccx2paraview](https://pypi.org/project/ccx2paraview/); RocketCEA GPL — [PyPI rocketcea](https://pypi.org/project/rocketcea/); TetGen AGPL-3.0-or-later — [conda-forge tetgen](https://anaconda.org/conda-forge/tetgen); SU2 LGPL-2.1 — [SU2 download](https://su2code.github.io/download.html); preCICE LGPL-3.0 — [precice.org](https://precice.org/); Netgen/NGSolve LGPL-2.1-only — [PyPI ngsolve](https://pypi.org/project/ngsolve/); Cantera BSD-3-Clause — [PyPI Cantera](https://pypi.org/project/Cantera/); CoolProp MIT — [PyPI CoolProp](https://pypi.org/project/CoolProp/); NASA CEA Apache-2.0 — [nasa/cea](https://github.com/nasa/cea); VTK BSD-3-Clause, PyVista MIT, trame Apache-2.0, vtk.js BSD-3-Clause, three.js MIT — [PyPI vtk](https://pypi.org/project/vtk/), [PyPI pyvista](https://pypi.org/project/pyvista/), [PyPI trame](https://pypi.org/project/trame/), [npm vtk.js](https://www.npmjs.com/package/@kitware/vtk.js), [npm three](https://www.npmjs.com/package/three).
- Docker Desktop is free for personal use under Docker's subscription agreement — [Docker Desktop licence](https://docs.docker.com/subscription/desktop-license/).

### Inferences
- For Cortexa as specified (private, unpublished, one user, local), none of these licences imposes any duty. The owner may use, modify and combine all of them freely. This is the practical answer and it holds for GPL and AGPL alike, since AGPL's extra clause concerns other users interacting over a network.
- Design so that the answer stays easy if circumstances change. Keep GPL/AGPL code in separate processes (CalculiX, OpenFOAM, Gmsh via its command-line executable or a small worker process, ccx2paraview via CLI) and keep in-process imports to permissive or LGPL libraries (Cantera, CoolProp, `cea`, VTK, PyVista, NumPy/SciPy, scikit-fem). Then Cortexa's own source could later be shared under any licence, with the solvers remaining user-installed or separately redistributed under their own terms.
- The in-process GPL risks on the shortlist are the Gmsh Python API (it loads the Gmsh shared library into the Python process), foamlib, pygccx and RocketCEA. For a private tool this is fine. If distribution ever becomes a goal, either license the orchestration layer GPL-compatibly or move those imports behind a subprocess boundary.
- File formats and results are not encumbered: meshes, decks and result files produced by GPL tools belong to the user.
- This is an engineering reading of published FSF guidance, not legal advice; the FSF itself says the boundary is ultimately for courts.

### Gaps
- No jurisdiction-specific legal source was consulted.
- The reason for Gmsh's AGPLv3+ PyPI declaration is unknown, so it is unclear whether the 5.0 binary SDK is offered under different terms from the source tree.
- RocketCEA's exact GPL version was not confirmed beyond the truncated PyPI licence text ("GNU GENERAL PUBLIC LICENSE V…").
- Licence terms for the NASA thermodynamic database files shipped with `cea` were not examined separately from the code licence.

---

## 10. Recommended staged solver roadmap and risks

### Takeaway
Integrate in this order: closed-form calculations and property libraries first, then CalculiX with Gmsh for linear static stress, then CalculiX modal/buckling/thermal, then NASA CEA and Cantera for propulsion chemistry, and only then CFD (SU2 before OpenFOAM) and finally coupling. Each stage ships with its own benchmark suite and honest labels; nothing above Level 2 is claimed.

### Cited Findings

- Stage 0 building blocks are pip-installable on Windows x64, macOS arm64 and Linux: CoolProp 8.1.0 (MIT), Cantera 3.2.0 (BSD-3-Clause), `cea` 3.3.4 (Apache-2.0) — [PyPI CoolProp](https://pypi.org/project/CoolProp/); [PyPI Cantera](https://pypi.org/project/Cantera/); [PyPI cea](https://pypi.org/project/cea/).
- Stage 1–2 building blocks have conda-forge builds for win-64, osx-arm64 and linux-64: CalculiX 2.24, Gmsh 4.15.2, VTK 9.7.2, PyVista 0.49.3 — [conda-forge calculix](https://anaconda.org/conda-forge/calculix); [conda-forge gmsh](https://anaconda.org/conda-forge/gmsh); [conda-forge vtk](https://anaconda.org/conda-forge/vtk); [conda-forge pyvista](https://anaconda.org/conda-forge/pyvista).
- CalculiX covers static, frequency, buckling, heat transfer, coupled thermomechanical and cavity-radiation analyses in one executable — [CalculiX capabilities overview](https://www.dhondt.de/ov_calcu.htm).
- SU2 provides native binaries for Linux, macOS and Windows; OpenFOAM requires WSL, Multipass or Docker off Linux — [SU2 download](https://su2code.github.io/download.html); [openfoam.org/download](https://openfoam.org/download/); [openfoam.com/download](https://www.openfoam.com/download).
- preCICE has official CalculiX, OpenFOAM and SU2 adapters, but conda-forge builds exist only for linux-64 and osx-64 — [preCICE adapters overview](https://precice.org/docs/adapters/overview/); [conda-forge precice](https://anaconda.org/conda-forge/precice).
- The brief's prototype requires only "a simple physical test using a validated calculation" and forbids presenting Level 0 or Level 1 output as validated — project brief, §14 and prototype definition (local file `00_project_brief.md`).

### Inferences

**Staged roadmap**

| Stage | Capability | Tools | Runs as | Exit criteria |
|---|---|---|---|---|
| 0 — prototype | Closed-form checks (pressure-vessel hoop stress, beam bending, rocket equation), fluid and gas properties | Python, CoolProp; optionally Cantera | In-process, in a worker | Unit tests against textbook values; labelled Level 1; experiment record stores inputs, formula ID, versions |
| 1 | Linear static stress on solid parts: forces, pressure, gravity; von Mises, displacement; safety margin; automatic mesh-convergence check | Gmsh 4.15.2, CalculiX 2.24, project `.frd` reader, PyVista | Subprocess job queue | LE1, LE10, Lamé cylinder and cantilever benchmarks pass on the user's machine; failure classes implemented; overlays in the browser |
| 2 | Modal and buckling; steady and transient conduction; thermal stress by sequential thermal-then-static; enclosure radiation | Same stack | Subprocess | Frequency, conduction, thermal-stress and a two-surface radiation benchmark pass |
| 3 | Propulsion thermochemistry: equilibrium, chamber conditions, ideal nozzle performance; propellant and tank properties | NASA `cea`, Cantera, CoolProp | In-process worker | RP-1311 examples reproduced; CEA versus Cantera cross-check; outputs labelled theoretical |
| 4 | System-level spacecraft thermal balance (lumped nodes, orbital heat loads) | Project-owned network solver; pyviewfactor; evaluate pycanha | In-process worker | Analytic single-node and two-node cases reproduced; comparison with a published CubeSat case if one can be sourced |
| 5 | CFD from curated templates: first compressible external flow, then incompressible | SU2 8.6 native; later OpenFOAM pinned in a container with foamlib | Subprocess; container | TMR flat-plate and bump cases, SU2 V&V cases reproduced; hard limits on mesh size; "exploratory" label by default |
| 6 | Two-way coupling for one justified scenario (conjugate heat transfer or fluid–structure) | preCICE with OpenFOAM and CalculiX adapters | Linux container | A preCICE tutorial case reproduced; documented reason why one-way was insufficient |
| Deferred indefinitely | Code_Aster, MOOSE, deal.II, FEniCSx as general solvers; Elmer unless a specific physics need (electromagnetics, alternative radiation) appears | — | — | Revisit only with a concrete requirement |

**Why this order**

- Each stage adds one new failure surface. Stages 0–4 need no virtualisation on any operating system and use one locked environment. CFD and coupling are where the platform gap between Linux and Windows/macOS, the hardware demands and the expertise gap are all largest.
- Stage 3 can be pulled ahead of stage 2 without dependency problems if propulsion matters more to the owner than modal or thermal analysis.

**Risks and mitigations**

| Risk | Evidence | Mitigation |
|---|---|---|
| CalculiX depends on one principal author; macOS binaries (and the cross-platform conda builds) are community-packaged | Section 1 | Pin a conda-forge build; keep the deck writer solver-neutral (Abaqus-style keyword subset); keep the official test archive as a regression gate |
| Gmsh 5.0.0 is days old, changes the default 3-D mesher and shows a licence-metadata discrepancy | Section 2 | Stay on 4.15.2; record mesher version in every experiment; re-verify before upgrading |
| meshio and ccx2paraview have long release gaps | Sections 2, 6 | Own the `.frd` reader and the VTU writer; treat both packages as optional |
| vtk.js cannot display unstructured grids | Section 6 | Surface extraction in Python; trame remote view as fallback |
| No native OpenFOAM on Windows or macOS; multi-GB container prerequisite | Section 3 | Defer; prefer SU2 first; make the container runtime an optional add-on with a clear installer step |
| No published workstation sizing for CFD; run times unknowable in advance | Section 3 | Measure and store run time and peak memory per job; estimate from the user's own history; cap mesh size |
| Non-expert misuse of CFD and nonlinear FEA | Sections 3, 8 | Curated templates with validity ranges; default "exploratory" label; mandatory convergence gates |
| NASA `cea` package is new and still changing numerically | Section 4 | Pin version; RP-1311 regression suite; cross-check with Cantera |
| No mature open-source spacecraft thermal tool | Section 4 | Project-owned lumped model with explicit assumptions; label Level 1 until compared with reference cases |
| Python version constraints diverge (foamlib ≥ 3.12, pycanha ≥ 3.13, Cantera ≤ 3.14) | Section 7 | Standardise on Python 3.12 or 3.13; lock the environment |
| Overstating fidelity | Section 8 | Claim-wording table; fidelity level and verification scope printed on every result and export |
| Future wish to share Cortexa | Section 9 | Keep GPL tools behind process boundaries from the start |
| Platform-dependent numerical differences | Section 7 | Compare with tolerances; store platform and build in each record |

### Gaps
- The owner's operating system and hardware are unknown; the roadmap assumes a typical recent consumer PC and should be re-checked once known (in particular Apple Silicon versus Windows for stage 5–6).
- No end-to-end trial of the stage-1 pipeline (Gmsh → CalculiX → `.frd` → VTU → browser) was performed in this research; integration effort ratings are judgements.
- Disk footprint of the locked environment and of the optional container images was not measured.
- Whether the conda-forge CalculiX build on Apple Silicon passes the official test archive is unverified and should be the first technical spike.
