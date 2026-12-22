# Cortexa — application architecture, persistence, job orchestration, packaging, storage, backup and development workflow (state as of 22 December 2026)

Reading notes for the report writer:

- Every row marked **[PyPI]**, **[npm]**, **[conda-forge]** or **[crates.io]** was read from that registry's JSON metadata on 2026-12-22 (version, upload date, licence field, `requires_python`/`engines`). The link in the row is the exact endpoint queried.
- "Integration complexity" columns are my assessment (inference), not a measured or vendor-stated value.
- No vendor in this scope publishes hardware minimums that I could verify; hardware requirements for all items below are therefore "host-dependent, not stated by the project" unless a row says otherwise. Rendering-side GPU requirements belong to the rendering research notes.
- GitHub's REST API was not reachable from the research environment, so repository "archived" flags and last-commit dates could not be read directly; maintenance status is judged from registry release dates and official pages.
- Items I know from documentation but did **not** re-fetch today are placed under *Inferences* or *Gaps* and labelled as such.

---

## 1. Desktop shell: Electron vs Tauri 2 vs local web server in a browser / Chromium app-mode window

### Takeaway
Electron is the only one of the three that gives Cortexa one pinned Chromium (same GPU/WebGPU behaviour on Windows, macOS and Linux, and the same engine Playwright tests against); Tauri's own maintainer answered "yes" when asked whether Electron is the better choice for cross-platform WebGPU. Because Cortexa is single-user and never distributed, Electron's cost (≈100 MB+ on disk) is irrelevant and Tauri's benefit (tiny bundle) buys nothing, so the recommendation is a **thin Electron shell around a web app that is served by the local Python back end on `http://127.0.0.1`** and that must also run in a plain Chromium tab (for headless tests and as a fallback).

### Cited Findings

**Technology records**

| Technology | Current version (date) | Licence (SPDX) | FOSS | Maintenance | Platforms | Requires | Integration complexity (assessment) | Key limitations | Docs |
|---|---|---|---|---|---|---|---|---|---|
| Electron | 45.8.2 (2026-12-17); bundles Chromium 156.0.8078.159 and Node.js 24.24.0; 46.0.0-beta.7 in beta | MIT | Yes | Active: new major every 8 weeks; latest three stable majors supported (43/44/45 all received releases on 2026-12-17) | Windows, macOS, Linux | Node.js ≥ 22.12 to install the npm package | Low–medium (thin shell: spawn back end, open window, kill on exit) | Large on disk; 8-week upgrade treadmill; app owns security updates | [electronjs.org/docs](https://www.electronjs.org/docs/latest/) |
| Tauri | 2.13.1 (crate 2026-12-12; `@tauri-apps/cli` 2.13.1); 3.0.0-alpha.7 published 2026-12-13 | Apache-2.0 OR MIT | Yes | Active (2.x stable line plus 3.0 alphas) | Windows (WebView2), macOS (WKWebView), Linux (WebKitGTK), mobile | Rust toolchain; system webview | Medium–high (third language; three different web engines; sidecar lifecycle is manual) | Web engine differs per OS; WebGPU not controllable on macOS/Linux | [v2.tauri.app](https://v2.tauri.app/start/) |
| pywebview | 6.2.1 (2026-04-15) | BSD-3-Clause | Yes | Active (last release 8 months ago) | Windows, macOS, Linux | System webview (same engines as Tauri) | Low | Same per-OS engine variability as Tauri | [PyPI](https://pypi.org/pypi/pywebview/json) |
| Local server + system browser | n/a | n/a | n/a | n/a | Any | A Chromium-family browser for predictable WebGPU | Lowest | No lifecycle control; depends on whichever browser/profile the user has | — |

- Electron 45.8.2 was released 17 Dec 2026 with Chromium 156.0.8078.159 and Node 24.24.0; 44.13.3 (Chromium 152) and 43.10.1 (Chromium 150) were released the same day — [Electron releases](https://releases.electronjs.org/release?channel=stable); npm metadata gives MIT licence, `engines.node >= 22.12.0`, and beta tag 46.0.0-beta.7 — [npm](https://registry.npmjs.org/electron)
- Electron policy: "The latest three *stable* major versions are supported by the Electron team"; major releases are 8 weeks apart — [Electron timelines](https://www.electronjs.org/docs/latest/tutorial/electron-timelines)
- Electron's own rationale for bundling Chromium: with an OS web view "you're limited by the browser version included in the oldest operating system version you need to support"; bundling "gives you, the developer, control"; the cost is disk size ("most apps are >100MB"; zipped apps "around 80 to 100 Megabytes") — [Why Electron](https://www.electronjs.org/docs/latest/why-electron)
- Tauri uses WebView2 (Chromium, self-updating) on Windows, the OS-supplied WebKit on macOS ("unsupported macOS versions **do not** receive WebKit updates") and `webkit2gtk` on Linux, where "it is very hard to compile accurate information about WebKitGTK on the various distros" — [Tauri webview versions](https://v2.tauri.app/reference/webview-versions/)
- Tauri states a minimal app "can be less than 600KB in size" because it uses "the web view already available on every user's system" — [Tauri start page](https://v2.tauri.app/start/)
- Tauri licence and version: crate `tauri` max stable 2.13.1 (created 2026-12-12), newest 3.0.0-alpha.7, licence "Apache-2.0 OR MIT" — [crates.io](https://crates.io/api/v1/crates/tauri); CLI 2.13.1 (2026-12-12), `next` tag 3.0.0-alpha.7 — [npm](https://registry.npmjs.org/@tauri-apps/cli)
- Tauri WebGPU issue #6381 is closed as "not planned". Maintainer statements in the thread: on Windows `--enable-unsafe-webgpu` can be injected via `additionalBrowserArgs` ("Windows only!"); on macOS "You can't enable feature flags in WKWebView to our knowledge" (10 Oct 2024) and "It should work out of the box on macos/ios 26+" (24 Nov 2025); on Linux "No idea about Linux though" (21 Jun 2024); and the maintainer answered "yes" when asked whether Electron is the better choice for cross-platform WebGPU (28 Feb 2025) — [tauri-apps/tauri#6381](https://github.com/tauri-apps/tauri/issues/6381)
- Tauri sidecars: `bundle.externalBin` in `tauri.conf.json`; "a binary with the same name and a `-$TARGET_TRIPLE` suffix must exist on the specified path"; spawn needs `shell:allow-execute`/`shell:allow-spawn` capability entries; the page names "Python CLI applications or API servers bundled using `pyinstaller`" as the common use case and says nothing about terminating the sidecar on exit — [Tauri sidecar docs](https://v2.tauri.app/develop/sidecar/)
- Practitioner report (27 Apr 2026) on a Tauri + PyInstaller sidecar: "PyInstaller onefile spawns a launcher that re-execs the real Python interpreter as its child"; the PID Tauri tracks "is the **launcher's** PID, not the Python process", so killing it orphans the server that holds the port; fixes were to kill the process tree (`pkill -P` / `taskkill /F /T`), add a port-level fallback, and "Block the runtime exit until cleanup finishes" — [timetobuildbob.com](http://timetobuildbob.com/blog/the-launcher-is-not-the-process/) (single-author blog; treat as an experience report, not authority)
- Chrome WebGPU baseline: "WebGPU requires Chrome 113 or greater on ChromeOS, macOS, Windows"; Linux is described on the same page as "not supported on this platform yet" with experimental flags `#enable-unsafe-webgpu` and `#enable-vulkan` — [Chrome WebGPU troubleshooting](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips)
- Chrome on Linux is in a staged rollout: Chrome 144 (Jan 2026) "carefully rolling out WebGPU for Linux, starting with support for Intel Gen12+ GPUs" with a "tentative plan to expand it to more devices (AMD, NVIDIA)" — [New in WebGPU 144](https://developer.chrome.com/blog/new-in-webgpu-144); Chrome 147–148 (Apr 2026): "support is expanding to include modern NVIDIA drivers (2024-05) on Wayland" — [New in WebGPU 147–148](https://developer.chrome.com/blog/new-in-webgpu-147-148)
- WebGPU needs a secure context: "WebGPU is accessible only to secure contexts"; `http:` and `file:` origins do not expose `navigator.gpu`, but `http://localhost` and `http://127.0.0.1` are listed as working — [Chrome WebGPU troubleshooting](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips)
- macOS code signing: a paid Apple Developer account is "99$ per year"; unsigned apps downloaded from a browser are reported as broken / "can not be started"; ad-hoc signing "is useful on ARM (Apple Silicon) devices, where code-signing is required for all apps from the Internet" — [Tauri macOS signing](https://v2.tauri.app/distribute/sign/macos/)
- Playwright "has **experimental** support for Electron automation" via `_electron.launch()`, supports Electron v32+, and "does not intercept the native Electron dialog API" — [Playwright Electron API](https://playwright.dev/docs/api/class-electron)

**Comparison against the brief's criteria (facts above + assessment)**

| Criterion | Electron 45 | Tauri 2.13 | Local server + browser / app-mode |
|---|---|---|---|
| GPU / WebGPU predictability | One Chromium (156) on all OSes; flags settable by the app | Three engines; WebGPU only by flag on Windows, only macOS 26+, unknown on Linux (maintainer statements above) | Depends on the user's installed browser and version |
| Python back end as child process | Node `child_process`; app owns lifecycle | `externalBin` sidecar, target-triple naming, capability entries; lifecycle not documented | Launcher script owns lifecycle; nothing closes the server when the tab closes |
| Installer / disk size | >100 MB (Electron's own figure) | <600 kB minimal app (Tauri's own figure), excluding the Python environment | 0 (no shell) |
| File-system access | Full (Node) + native dialogs | Via Rust commands/plugins with permission config | Only through the back end |
| Extra language/toolchain | None beyond TypeScript | Rust | None |

### Inferences
- The Python environment for Cortexa (NumPy, SciPy, OCCT bindings, meshing, solvers) will itself be measured in gigabytes, so the shell's size difference (≈100 MB vs <1 MB) is not a meaningful criterion here. (Environment size not measured — see Gaps.)
- For an application whose primary product requirement is rendering quality, the deciding criterion is engine determinism. With Tauri, the same build would run on Chromium (Windows), Safari-WebKit (macOS) and WebKitGTK (Linux): three shader compilers and three WebGL/WebGPU implementations to test, none of which matches Playwright's headless Chromium. With Electron the shipped engine and the test engine are the same family.
- Keep the shell **thin and replaceable**: no application logic in the Electron main process. Its only duties: single-instance lock, start the back end (child process, port chosen by the back end, per-launch random token), wait for a "ready" line/health check, open one `BrowserWindow` on `http://127.0.0.1:<port>`, forward native open/save dialogs, and on quit request shutdown then kill the whole process tree. If the web app also runs unmodified in a normal Chromium tab, the shell decision is reversible (Tauri, pywebview or a browser could be swapped in later without touching the app).
- The back end should also protect itself against shell crashes: exit when its parent disappears (stdin closed / parent PID gone) and hold a lock file in the data root so two back ends can never open the same database.
- Because nothing is published and the application is built on the owner's own machine, code signing, notarisation, installers and auto-update are not needed. They become relevant only if builds are produced elsewhere (e.g. CI) and downloaded: then macOS Gatekeeper and Windows SmartScreen warnings apply to unsigned artefacts. (Gatekeeper/SmartScreen specifics are from prior knowledge, not re-verified today.)
- Electron's 8-week cadence does not force 8-week upgrades for an app that loads only its own local content; a scheduled upgrade every few months, done by the AI assistant behind the test suite, is adequate. This is a maintenance task to put in `PROJECT_STATE.md`, not a blocker.
- On Linux, WebGPU availability inside Electron 45 will follow Chromium 156's rollout state for the user's GPU/driver; the renderer therefore needs a WebGL2 path regardless of shell choice (to be confirmed by the rendering notes).
- A Chromium "app-mode" window (`--app=<url>`) is a reasonable zero-dependency fallback launcher, but it relies on a browser the user happens to have and gives no control over GPU flags, cache or lifecycle. (Flag behaviour from prior knowledge; no official end-user documentation was fetched.)

### Gaps
- No measurement of actual installed size for Electron 45 or of memory use for either shell was made; the only size figures are the vendors' own (">100MB", "<600KB").
- Whether Chromium 156 enables WebGPU by default on AMD GPUs or on X11 sessions under Linux was not confirmed; Chrome's posts describe a staged rollout without a "default on" statement.
- WebKitGTK's WebGPU status in December 2026 was not found in any authoritative source.
- The owner's operating system and where development/installation will physically happen (owner's machine vs a cloud session) are unknown; this decides whether unsigned-build warnings matter.
- Electron `utilityProcess`, `requestSingleInstanceLock` and `commandLine.appendSwitch` are referenced from prior knowledge of the Electron API; not re-fetched today.

---

## 2. Python environment and distribution for a non-programmer

### Takeaway
Do not freeze the back end into an executable at all. Use **pixi (conda-forge + PyPI via uv) with a committed multi-platform lockfile** as the single environment manager for Python, native solvers *and* the Node.js toolchain, and a small launcher that runs the locked environment; this is the only checked option that installs CalculiX, FreeCAD, Gmsh and OCCT bindings natively on Windows x64, macOS arm64 and Linux x64 from one lockfile. Linux-only solvers (OpenFOAM) need WSL2 or a container on Windows/macOS and should be deferred to the phase that actually needs them.

### Cited Findings

**Technology records**

| Technology | Version (date) | Licence | FOSS | Maintenance | Platforms | Integration complexity (assessment) | Key limitations | Docs |
|---|---|---|---|---|---|---|---|---|
| uv | 0.14.0 (2026-12-17) | MIT OR Apache-2.0 | Yes | Very active; still 0.x | Win/macOS/Linux | Low | PyPI-style indexes only; cannot install conda-forge solver binaries | [docs.astral.sh/uv](https://docs.astral.sh/uv/) |
| pixi | 0.87.0 (2026-12-14); 0.86.0 on 2026-12-03 | BSD-3-Clause | Yes | Very active; still 0.x | win-64, win-arm64, osx-64, osx-arm64, linux-64, linux-aarch64 (conda-forge builds of pixi itself) | Low–medium | Pre-1.0; conda+PyPI mixing needs care | [pixi.prefix.dev](https://pixi.prefix.dev/latest/) |
| PyInstaller | 6.22.3 (2026-09-12) | GPL-2.0-or-later with bootloader exception | Yes | Active | Win/macOS/Linux; Python ≥3.8,<3.16 | Medium–high for large native stacks | Not a cross-compiler; one-file mode extracts to temp on each start | [pyinstaller.org](https://pyinstaller.org/en/stable/) |
| Nuitka | 4.4.4 (2026-12-17) | AGPL-3.0 (per PyPI metadata since 4.0, 2026-02-05; 2.7 of 2025-04-28 was Apache-2.0) — **relicensed** | Yes | Active | Win/macOS/Linux | High | Compile times; licence change | [PyPI](https://pypi.org/pypi/nuitka/json) |
| PyOxidizer | 0.24.0 (2022-12-30) | MPL-2.0 | Yes | **No release for four years — treat as unmaintained** | — | — | Stale | [PyPI](https://pypi.org/pypi/pyoxidizer/json) |
| Briefcase (BeeWare) | 0.4.8 (2026-12-09) | BSD-3-Clause | Yes | Active; 0.x | Win/macOS/Linux | Medium | Aimed at pure-Python GUI apps | [PyPI](https://pypi.org/pypi/briefcase/json) |
| conda-pack / pixi-pack | conda-pack 0.9.2 (2026-06-16) | BSD-3-Clause | Yes | Active | Per-platform archives | Medium | Archive only unpacks on the platform it was built for | [pixi-pack docs](https://pixi.prefix.dev/latest/deployment/pixi_pack/) |
| Docker Desktop | — | Proprietary; free for personal use | No (Desktop) | Active | Win/macOS/Linux | Medium–high for a non-programmer | Extra daemon/VM; licence terms for non-personal use | [Docker licence](https://docs.docker.com/subscription/desktop-license/) |

- uv installs Python itself: "Python does not publish official distributable binaries", so uv uses Astral's `python-build-standalone` builds, and "By default, uv will automatically download Python versions when they are required" — [uv: installing Python](https://docs.astral.sh/uv/guides/install-python/)
- "uv's lockfile (`uv.lock`) is created with a universal resolution and is portable across platforms"; `tool.uv.environments` can restrict the solved platforms — [uv resolution](https://docs.astral.sh/uv/concepts/resolution/)
- `uv run` locks and syncs automatically; `--locked` makes uv error "instead of updating the lockfile"; `--frozen` uses the lockfile without checking — [uv sync/lock](https://docs.astral.sh/uv/concepts/projects/sync/)
- uv 0.14.0 uploaded 2026-12-17, licence "MIT OR Apache-2.0" — [PyPI](https://pypi.org/pypi/uv/json)
- pixi: "Isolated, easily recreated environments with lock files built-in"; "Support for pyproject.toml and PyPI through uv"; built-in task runner; "Works on Linux, macOS, Windows, and more"; installation is a single script or MSI — [pixi docs](https://pixi.prefix.dev/latest/); latest release v0.87.0 on 14 Dec 2026 — [pixi releases](https://github.com/prefix-dev/pixi/releases); licence BSD-3-Clause and platform list — [conda-forge](https://api.anaconda.org/package/conda-forge/pixi)
- pixi-pack "takes an environment and packs it into a compressed archive that can be shipped to the target machine"; `--create-executable` makes a self-extracting file; "You can only unpack a pack on a system that has the same platform as the pack was created for"; only wheels (not sdists) are supported for PyPI packages — [pixi-pack](https://pixi.prefix.dev/latest/deployment/pixi_pack/)
- **Native package availability (checked today):**
  - OCCT bindings `cadquery-ocp` 8.0.1.1.0 (2026-10-05, Apache-2.0) ships PyPI wheels for `win_amd64`, `macosx_11_0_arm64`, `macosx_11_0_x86_64`, `manylinux_2_28_x86_64/aarch64`, CPython 3.11–3.14 (`requires_python <3.15`) — [PyPI](https://pypi.org/pypi/cadquery-ocp/json)
  - `gmsh` 5.0.0 (2026-12-18) ships PyPI wheels for `win_amd64`, `macosx_12_0_arm64`, `macosx_10_15_x86_64`, `manylinux_2_24_x86_64`; its PyPI licence field is now "AGPLv3+" whereas 4.15.0 (2025-10-26) was "GPLv2+" — **licence change flagged** — [PyPI gmsh 5.0.0](https://pypi.org/pypi/gmsh/json), [PyPI gmsh 4.15.0](https://pypi.org/pypi/gmsh/4.15.0/json)
  - `cantera` 3.2.0 (BSD-3-Clause) ships wheels for all three target platforms, CPython 3.10–3.14 — [PyPI](https://pypi.org/pypi/cantera/json)
  - CalculiX 2.24 on conda-forge: `win-64`, `osx-arm64`, `osx-64`, `linux-64`, `linux-aarch64` — [conda-forge](https://api.anaconda.org/package/conda-forge/calculix)
  - FreeCAD on conda-forge: all five of those platforms — [conda-forge](https://api.anaconda.org/package/conda-forge/freecad)
  - OpenFOAM on conda-forge: **`linux-64` only**, version 2412, last modified 2025-04-22 — [conda-forge](https://api.anaconda.org/package/conda-forge/openfoam)
  - Code_Aster 18.2.1 on conda-forge: **`linux-64` and `win-64` only (no macOS)** — [conda-forge](https://api.anaconda.org/package/conda-forge/code-aster)
  - Node.js 26.15.1, pnpm 12.30.1, restic 0.20.0, rclone 1.76.1, git-lfs 3.8.1, sqlite 3.55.0 and python 3.15.3 are all on conda-forge for `win-64`, `osx-arm64` and `linux-64` — [nodejs](https://api.anaconda.org/package/conda-forge/nodejs), [pnpm](https://api.anaconda.org/package/conda-forge/pnpm), [restic](https://api.anaconda.org/package/conda-forge/restic), [sqlite](https://api.anaconda.org/package/conda-forge/sqlite), [python](https://api.anaconda.org/package/conda-forge/python)
- Python-version constraints visible today: FastAPI ≥3.11, NumPy 2.5.5 ≥3.12, build123d 0.15.0 ≥3.12, `cadquery-ocp` <3.15, `cantera` <3.15 — [fastapi](https://pypi.org/pypi/fastapi/json), [numpy](https://pypi.org/pypi/numpy/json), [build123d](https://pypi.org/pypi/build123d/json), [cadquery-ocp](https://pypi.org/pypi/cadquery-ocp/json), [cantera](https://pypi.org/pypi/cantera/json)
- PyInstaller: "The output of PyInstaller is specific to the active operating system and the active version of Python"; one-file mode "creates a temporary folder" at each start and "The `_MEIxxxxxx` folder is not removed if the program crashes or is killed" — [PyInstaller operating mode](https://pyinstaller.org/en/stable/operating-mode.html); 6.22.3, GPLv2-or-later with exception — [PyPI](https://pypi.org/pypi/pyinstaller/json)
- Nuitka licence field: "GNU Affero General Public License v3" for 4.0 (2026-02-05) and 4.4.4; "Apache License, Version 2.0" for 2.7 (2025-04-28) — [PyPI 4.x](https://pypi.org/pypi/nuitka/json), [PyPI 2.7](https://pypi.org/pypi/nuitka/2.7/json)
- PyOxidizer's last PyPI release is 0.24.0 on 2022-12-30 — [PyPI](https://pypi.org/pypi/pyoxidizer/json)
- Docker Desktop is free for "fewer than 250 employees AND less than $10 million in annual revenue", personal use, education and non-commercial open source — [Docker Desktop licence](https://docs.docker.com/subscription/desktop-license/)

### Inferences
- **Why not freeze (PyInstaller/Nuitka):** Cortexa's back end will import large native stacks (OCCT, VTK-class libraries, NumPy/SciPy) and launch external solver binaries. Freezing such stacks is where hidden-import and bundled-DLL problems concentrate, builds must be repeated on each OS, and the one-file launcher creates the orphan-process problem described in section 1. A locked environment is reproducible, debuggable by the AI assistant with ordinary tools, and has no freeze step to break. Freezing is only worth revisiting if Cortexa must one day be copied to a machine that cannot run the bootstrap.
- **Why pixi rather than uv alone:** uv covers every Python dependency checked today (OCP, Gmsh, Cantera all have wheels), but CalculiX, FreeCAD and Code_Aster are conda-forge binaries, and conda-forge also carries Node.js, pnpm and restic. One `pixi.toml` + `pixi.lock` can therefore pin *the entire toolchain* (Python, native solvers, Node, pnpm, backup tool) for `win-64`, `osx-arm64` and `linux-64`, with PyPI packages resolved by uv inside pixi. pixi tasks (`pixi run start`, `pixi run check`) give the AI assistant and the launcher one command surface on all three OSes.
- **Python version:** the intersection of today's constraints is CPython 3.12–3.14; pin **3.14** (wheels exist for it for every native package checked) and re-evaluate 3.15 when `cadquery-ocp` and `cantera` publish for it.
- **One-click launcher (proposed):** a one-time bootstrap script run by the AI assistant installs the pixi binary, runs `pixi install --locked`, installs JS dependencies with `pnpm install --frozen-lockfile`, builds the front end and creates a desktop shortcut. The shortcut starts the Electron shell from the locked environment; the shell starts the back end. Normal use never touches a terminal or Git. Updates are a scripted "pull → locked install → migrate (after automatic backup) → build" sequence, run by the assistant or by an "Update" button calling the same script.
- **OS differences:**
  - *Windows 11:* everything in the prototype scope runs natively from conda-forge/PyPI. OpenFOAM needs WSL2 (or Docker Desktop, which itself uses WSL2). Windows has no `fork()`, which rules out several Python job queues (section 7). Expect antivirus to slow first-run environment creation.
  - *macOS (Apple Silicon):* everything in the prototype scope runs natively (`osx-arm64`). Code_Aster and OpenFOAM have no native conda-forge build; they would need a Linux VM/container.
  - *Linux x64:* the only platform where every solver named in the brief is natively installable from conda-forge.
- Treat WSL2/containers as a **solver runtime adapter** (native | WSL | container) introduced only when a Linux-only solver is actually scheduled, not as part of the base installation.

### Gaps
- No install was performed: resolved-environment size, first-run duration and cross-platform lock solvability for the full dependency set are unmeasured.
- Whether OpenFOAM has usable arm64 Linux container images for Apple Silicon was not checked (belongs to the solver research notes).
- Podman/Podman Desktop were not researched today (licence and Windows/macOS status unverified).
- Whether conda-forge builds of `ocp`/`pythonocc-core` exist for Python 3.14 specifically was not checked (the PyPI `cadquery-ocp` wheels do cover 3.14).
- The gmsh 5.0.0 AGPL licence indication comes from PyPI metadata only; the upstream licence text was not read. The CAD/meshing researcher should confirm.
- Nuitka's licence page returned HTTP 404; the AGPL change is evidenced only by PyPI metadata.

---

## 3. Back-end framework, progress transport, and modular monolith vs services

### Takeaway
FastAPI (0.168.4, MIT) on Uvicorn is the mainstream, best-documented choice and now has native Server-Sent Events; use one multiplexed SSE stream for job progress and keep WebSocket in reserve for genuinely bidirectional streaming. The back end should be **one process organised as a modular monolith with enforced import boundaries**, not the "separate services" the brief suggests: a single-user, single-machine application has none of the scaling or team-boundary pressures that justify services.

### Cited Findings

| Technology | Version (date) | Licence | FOSS | Maintenance | Requires | Integration complexity (assessment) | Key limitations | Docs |
|---|---|---|---|---|---|---|---|---|
| FastAPI | 0.168.4 (2026-12-21) | MIT | Yes | Very active (still 0.x numbering) | Python ≥3.11; Starlette 1.11.2; Pydantic 2.14.4 | Low | Frequent minor releases; pin exactly | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) |
| Uvicorn | 0.58.0 (2026-12-16) | BSD-3-Clause | Yes | Active | Python ≥3.11 | Low | HTTP/1.1 + WebSocket (see connection-limit note) | [PyPI](https://pypi.org/pypi/uvicorn/json) |
| Litestar | 2.25.0 (2026-10-18) | MIT | Yes | Active; no 3.x on PyPI | Python ≥3.8 | Low–medium | Smaller ecosystem and fewer worked examples | [litestar.dev](https://litestar.dev/) |
| Django | 6.1.4 (2026-12-02) | BSD-3-Clause | Yes | Active | Python ≥3.12 | Medium | Full-stack conventions (templates, auth, admin) mostly unused here | [PyPI](https://pypi.org/pypi/django/json) |
| Pydantic | 2.14.4 (2026-11-19) | MIT | Yes | Active | Python ≥3.10 | Low | — | [PyPI](https://pypi.org/pypi/pydantic/json) |
| import-linter | 2.18 (2026-12-17) | BSD-2-Clause | Yes | Active | Python ≥3.11 | Low | Static import contracts only | [PyPI](https://pypi.org/pypi/import-linter/json) |

- FastAPI 0.168.4 (2026-12-21, MIT, Python ≥3.11) — [PyPI](https://pypi.org/pypi/fastapi/json); Starlette 1.11.2 (2026-12-19, BSD-3-Clause) — [PyPI](https://pypi.org/pypi/starlette/json)
- Native SSE "Added in FastAPI 0.135.0": `yield` from a path operation with `response_class=EventSourceResponse`; `ServerSentEvent` carries `event`, `id`, `retry`; FastAPI sends a keep-alive "`ping` comment every 15 seconds"; resumption works by reading the `Last-Event-ID` header in application code — [FastAPI SSE tutorial](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- Browser behaviour for SSE: "By default, if the connection between the client and server closes, the connection is restarted"; and "When **not used over HTTP/2**, SSE suffers from a limitation to the maximum number of open connections … the limit is *per browser* and is set to a very low number (6)" — [MDN: Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- Litestar's latest PyPI release is 2.25.0 (2026-10-18); no 3.x release exists on PyPI — [PyPI](https://pypi.org/pypi/litestar/json)
- Martin Fowler, "Monolith First" (3 June 2015): "Almost all the successful microservice stories have started with a monolith that got too big and was broken up"; systems "built as a microservice system from scratch" have "ended up in serious trouble"; "you shouldn't start a new project with microservices" — [martinfowler.com](https://martinfowler.com/bliki/MonolithFirst.html)
- The brief itself forbids both extremes: "Do not overcomplicate the initial implementation with unnecessary AI agents, cloud systems or microservices. Avoid building a single monolithic application." — project brief §34 (local file `00_project_brief.md`)

### Inferences
- **Modular monolith, concretely:** one Python distribution (`cortexa`) with sub-packages that may only talk through declared interfaces — e.g. `core` (ids, units, time, errors), `catalog` (bodies, datasets), `ephemeris`, `environment`, `projects`, `assets` (CAS + versions), `missions`, `experiments`, `jobs`, `solvers.<name>` (adapters), `backup`, `api` (FastAPI routers only). Boundaries are enforced in CI with `import-linter` contracts (layers + forbidden imports), so "modular" is a tested property rather than an intention. This satisfies "not a single lump, not microservices".
- The brief's "separate services for scientific data, engineering assets and simulation orchestration" should be read as **separate modules behind interfaces**. The only true process boundary that earns its keep is between the API process and solver/worker subprocesses (section 7), because that boundary provides crash isolation.
- **Why FastAPI over the alternatives for this project:** it generates the OpenAPI document that drives the typed TypeScript client and contract tests (section 12); it is the framework an AI coding assistant will have seen most; Django's batteries (auth, admin, templates, multi-user ORM conventions) are mostly dead weight for a single-user local app; Litestar is technically comparable but offers no decisive advantage to offset its smaller ecosystem.
- **SSE vs WebSocket:** job progress, log tails and "resource changed" notifications are server→client only, so SSE fits: plain HTTP, automatic reconnect, resumable with event ids, trivially testable with an HTTP client. Use exactly **one** multiplexed event stream per window. WebSocket is warranted only for high-rate bidirectional traffic (e.g. an interactive Level-1 simulation streaming state every frame, or binary frames).
- **Connection-limit caveat:** with Uvicorn (HTTP/1.1) the browser's ~6-connections-per-origin limit is shared between the SSE stream and tile/asset requests to the same local origin. Hide the event transport behind a small client interface so it can be switched to WebSocket if tile streaming proves to be throttled by this.
- Run Uvicorn with a single worker process, bound to `127.0.0.1` only, with a per-launch random token required on every request and `Host`/`Origin` validation, so other local web pages cannot call the API.
- Keep the API process light: it must not import heavy native libraries (CAD kernel, meshing) at start-up; those belong in worker subprocesses.

### Gaps
- No benchmark of SSE vs WebSocket latency on localhost was run or found; the recommendation rests on semantics, not measured performance.
- Chromium's separate limit for concurrent WebSocket connections was not verified.
- Django 6's built-in background-task framework was not researched.
- No peer-reviewed evidence specific to "modular monolith for single-user desktop software" was found; the supporting source is practitioner guidance (Fowler) plus the brief's own constraints.

---

## 4. Database: SQLite vs DuckDB vs PostgreSQL vs document stores; ORM and migrations; schema patterns

### Takeaway
SQLite (3.55.0, public domain) in WAL mode is the right system of record: zero administration, a single file, built-in JSON/JSONB, FTS5, an online backup API and limits far beyond Cortexa's needs. Use SQLAlchemy 2.1 + Alembic (batch mode) directly rather than SQLModel, pin SQLite ≥ 3.51.3 (WAL-reset corruption fix), keep the database on a local non-synced disk with a single writing process, and model the engineering universe as immutable version rows plus append-only history enforced by triggers.

### Cited Findings

| Technology | Version (date) | Licence | FOSS | Maintenance | Role fit | Key limitations | Docs |
|---|---|---|---|---|---|---|---|
| SQLite | 3.55.0 (2026-12-07); 3.54.1 (2026-10-16) | Public domain ("blessing") | Yes | Very active | System of record | One writer at a time; WAL needs a local filesystem | [sqlite.org/docs](https://sqlite.org/docs.html) |
| DuckDB | 2.0.1 (2026-11-20); 2.0.0 on 2026-10-21 | MIT | Yes | Very active | Optional analytics over result files | Single read-write process for native files | [duckdb.org/docs](https://duckdb.org/docs/2.0/connect/concurrency.html) |
| PostgreSQL | 19.0 (2026-11-19); 18.7 (2026-11-12) | PostgreSQL licence | Yes | Very active | Not needed | Server process to install, start, upgrade, back up | [postgresql.org](https://www.postgresql.org/) |
| PGlite (embedded Postgres, WASM) | 0.6.4 (2026-12-21) | Apache-2.0 | Yes | Active; 0.x | Not needed | JavaScript/WASM runtime, not Python | [npm](https://registry.npmjs.org/@electric-sql/pglite) |
| pgserver (pip-installable Postgres) | 0.1.4 (2024-06-08) | not stated in metadata | ? | **Stale (no release for 2.5 years)** | Not needed | — | [PyPI](https://pypi.org/pypi/pgserver/json) |
| SQLAlchemy | 2.1.10 (2026-12-04); 2.1.0 on 2026-09-24 | MIT | Yes | Very active | ORM/Core | — | [sqlalchemy.org](https://www.sqlalchemy.org/) |
| Alembic | 1.20.1 (2026-10-22) | MIT | Yes | Active | Migrations | SQLite needs batch ("move and copy") mode | [alembic batch](https://alembic.sqlalchemy.org/en/latest/batch.html) |
| SQLModel | 0.0.51 (2026-12-16) | MIT | Yes | Active but still 0.0.x | Optional | Pre-1.0; couples table and API models | [PyPI](https://pypi.org/pypi/sqlmodel/json) |
| APSW | 3.55.0.0 (2026-12-14) | any-OSI | Yes | Active | Optional (ships current SQLite) | Different API from stdlib `sqlite3` | [PyPI](https://pypi.org/pypi/apsw/json) |

- SQLite 3.55.0 was released 2026-12-07; it adds stricter `PRAGMA integrity_check`/`quick_check` detection and raises the default mmap limit — [SQLite release log](https://sqlite.org/changes.html)
- WAL mode: readers and writers run concurrently, but "Only one writer can run at a time"; "WAL does not work over a network filesystem"; all processes must be on the same host; a long-running reader can prevent checkpoints so the WAL grows; the `-wal` file "is part of the database's persistent state"; WAL mode is persistent across connections — [sqlite.org/wal.html](https://sqlite.org/wal.html)
- **WAL-reset bug:** found and fixed 2026-03-03; "likely affects all versions from 3.7.0 through 3.51.2"; fixed in 3.51.3 (2026-03-13) and later, with backports 3.44.6 and 3.50.7; requires WAL mode plus two or more connections writing/checkpointing at the same instant; a reproducer was published 2026-08-24; upgrading is recommended — [sqlite.org/wal.html](https://sqlite.org/wal.html)
- Online Backup API: produces "a bit-wise identical copy of the source database as it was when the copying commenced"; the source "does not need to be locked for the duration of the copy"; if another connection writes during the backup "the entire backup operation must be restarted"; `VACUUM INTO` is listed as an alternative for a live database; plain file copying is discouraged (blocks writers, risks a corrupt copy on power/OS failure) — [sqlite.org/backup.html](https://sqlite.org/backup.html)
- Limits: maximum database size "about 17.5 terabytes" at the default 4096-byte page size (≈281 TB at 64 KiB pages); default maximum string/BLOB length 1,000,000,000 bytes; default 2000 columns; 10 attached databases by default (max 125) — [sqlite.org/limits.html](https://sqlite.org/limits.html)
- JSON: functions are "built into SQLite by default, as of SQLite version 3.38.0 (2022-02-22)"; JSONB arrived in 3.45.0 (2024-01-15); "SQLite stores JSON as ordinary text" — [sqlite.org/json1.html](https://sqlite.org/json1.html)
- Internal vs external BLOBs: "For BLOBs smaller than 100KB, reads are faster when the BLOBs are stored directly in the database file"; larger BLOBs read faster from separate files — [sqlite.org/intern-v-extern-blob.html](https://sqlite.org/intern-v-extern-blob.html)
- DuckDB: one process can read and write; several processes can only open read-only; multi-process writing requires the "Quack remote protocol" (client–server) or DuckLake with a PostgreSQL catalogue — [DuckDB 2.0 concurrency](https://duckdb.org/docs/2.0/connect/concurrency.html); DuckDB 2.0.0 uploaded 2026-10-21, 2.0.1 on 2026-11-20, MIT — [PyPI](https://pypi.org/pypi/duckdb/json)
- PostgreSQL 19.0 was released 2026-11-19 — [postgresql.org](https://www.postgresql.org/)
- SQLAlchemy 2.1.0 was uploaded 2026-09-24; current 2.1.10 (2026-12-04), MIT, Python ≥3.11 — [PyPI](https://pypi.org/pypi/sqlalchemy/json)
- Alembic batch mode exists because SQLite "has almost no support for the ALTER statement"; Alembic recreates the table, copies rows, drops the old table and renames; `render_as_batch` makes autogenerate emit batch blocks; "batch table operations do not work with foreign keys that enforce referential integrity" (disable `PRAGMA foreign_keys` during the migration); unnamed CHECK constraints are omitted from the recreate and need a naming convention — [Alembic batch migrations](https://alembic.sqlalchemy.org/en/latest/batch.html)
- SQLModel is at 0.0.51 (2026-12-16) — [PyPI](https://pypi.org/pypi/sqlmodel/json)

### Inferences
- **Why SQLite and nothing else:** Cortexa's metadata (projects, asset versions, missions, experiment records, dataset catalogue, job queue, audit log) is at most millions of small rows written by one user. A server database adds an installer, a service, upgrades and a second backup procedure for no functional gain. Document stores add nothing SQLite's JSON functions do not already give. DuckDB is an analytics engine, not a transactional record store; it becomes useful later, read-only, for querying large tabular simulation outputs (e.g. Parquet files) without loading them into SQLite.
- **Operating rules that follow from the cited facts:**
  1. Database on a local disk in an application-data directory — never on a network share or inside a cloud-synced folder (OneDrive/iCloud/Dropbox), since WAL requires a local filesystem and sync clients copy live files. (That Windows 11 and macOS commonly sync Documents/Desktop by default is from prior knowledge, not verified today.)
  2. One writing process: only the back end writes; workers report through their job directory (section 7). This removes multi-process write contention and the trigger condition of the WAL-reset bug class.
  3. Pin SQLite ≥ 3.51.3 in the lockfile and assert `sqlite_version` at start-up (the SQLite linked into Python comes from the environment, not from the application code).
  4. `journal_mode=WAL`, `foreign_keys=ON`, a `busy_timeout`, `synchronous=FULL` (durability over speed for engineering records), STRICT tables, short transactions, no long-lived read transactions.
  5. Back up only through the backup API or `VACUUM INTO`, never by copying the live file.
- **ORM:** use SQLAlchemy 2.1 typed declarative models for persistence and separate Pydantic models for the API. SQLModel merges the two, which is convenient for CRUD demos but couples the HTTP contract to the table layout and is still versioned 0.0.x after several years; in a long-lived schema with immutable history the separation is worth the small extra code.
- **Migrations:** Alembic with `render_as_batch=True` and an explicit constraint naming convention from the first revision; every migration preceded by an automatic online backup; migrations tested against stored fixture databases (section 12).
- **Schema patterns (proposal):**
  - *Identity vs version:* `asset` (stable UUID, owning project, name) and `asset_version` (immutable: id, `asset_id`, `parent_version_id` for lineage/branching, human label such as "v0.3", message, created-at, lifecycle state `draft → released → superseded`, manifest hash). The original import is simply the first immutable version; "never overwrite the only copy" becomes structural.
  - *Content addressing:* `blob(sha256 PK, size, media_type)` and `version_file(version_id, logical_path, sha256, role)`; files live outside the database (section 5), consistent with SQLite's own >100 kB finding. Small payloads (parameters, thumbnails) may stay inline.
  - *Append-only enforcement:* `BEFORE UPDATE`/`BEFORE DELETE` triggers that raise an error on immutable tables (`asset_version`, `experiment_run` after completion, `event_log`), so immutability is guaranteed by the database rather than by application discipline. (Trigger `RAISE` mechanism from prior knowledge of SQLite; not re-fetched.)
  - *Audit trail:* `event_log(seq, timestamp, actor, entity_type, entity_id, action, payload_json, prev_hash, hash)` — append-only, hash-chained so truncation or silent edits are detectable.
  - *References:* cross-project and mission references always store an exact `asset_version_id`; an optional tracking policy ("follow latest released") only produces *suggestions* to re-pin. Dependency status is an explicit enum: `satisfied | incomplete | assumed` (brief §10).
  - *Mutable workspace vs immutable history:* per-project "working state" rows (open tabs, camera, uncommitted edits) are ordinary mutable tables, clearly separated from versioned records.
  - *Semi-structured data:* solver settings and environment snapshots as JSON columns with a `schema_version` field validated by Pydantic; index hot JSON fields through generated columns. Full-text search over names/notes/experiment descriptions with FTS5.
  - *Keys:* time-ordered UUIDs (UUIDv7) for all identities so ids are globally unique across exports/merges and still index-friendly. (Availability of `uuid.uuid7()` in the standard library is from prior knowledge; verify at implementation.)
- A separate small SQLite file for disposable indexes (tile-cache LRU, derived-data cache) keeps churn out of the main database and its backups.

### Gaps
- No measurements of SQLite performance at Cortexa's expected scale were made or needed; no performance figures are claimed.
- Which SQLite version is bundled in the `python-build-standalone` and conda-forge CPython builds the project will actually use was not checked (conda-forge offers `sqlite` 3.55.0 as a separate package).
- SQLite's "How To Corrupt" page, STRICT tables, generated columns, FTS5 external-content tables and the checksum VFS are referenced from prior knowledge; not re-fetched today.
- SQLAlchemy 2.1's specific changes relative to 2.0 were not reviewed.

---

## 5. Versioned engineering assets: content-addressed store + metadata DB vs Git-family tools; lockfile and PDM concepts

### Takeaway
Use Cortexa's own **content-addressed blob store on the filesystem with all identity, version, lineage and reference metadata in SQLite**; do not use Git, Git LFS, git-annex, DVC, lakeFS or Oxen as the storage engine for user designs. Those tools version *trees of files in a repository*, add an external CLI/daemon and their own storage formats, and cannot answer Cortexa's core queries (which missions pin which version, what is assumed vs satisfied) without a second metadata store anyway. Borrow the *concepts* from package managers (manifest vs lockfile, integrity hashes, immutable releases) and PDM (lifecycle states, where-used).

### Cited Findings

| Technology | Version (date) | Licence | Maintenance | What it needs | Why not the storage engine here | Docs |
|---|---|---|---|---|---|---|
| Git LFS | 3.8.1 | MIT (conda-forge metadata) | Active | Git + an LFS server/remote | Pointer files in a Git repo; user designs would live in Git history | [git-lfs.com](https://git-lfs.com/) |
| git-annex | 10.20261215 (2026-12-21) | AGPL-3.0-or-later | Active | Git; Haskell binary | Complex mental model; Git-coupled | [PyPI](https://pypi.org/pypi/git-annex/json) |
| DataLad | 1.8.0 (2026-11-03) | MIT | Active | Git + git-annex | Same as git-annex | [PyPI](https://pypi.org/pypi/datalad/json) |
| DVC | 3.67.1 (2026-03-31) | Apache-2.0 | Stewardship moved to lakeFS (Treeverse); **no PyPI release in almost nine months** | Git for metadata; a cache/remote | Git-coupled; ML-pipeline oriented | [dvc.org](https://dvc.org/) |
| lakeFS | not checked | — | Active (vendor) | Server + object store + metadata store | Server product for data lakes | [lakefs.io](https://lakefs.io/blog/lakefs-acquires-dvc/) |
| Oxen | `oxenai` 0.72.1 (2026-12-21) | not stated in PyPI metadata | Active (frequent releases) | Its own repository format/CLI | Another external repository format; ML-dataset oriented | [PyPI](https://pypi.org/pypi/oxenai/json) |

- Git LFS keeps small pointer files in the Git repository while file contents go to a remote host; current download is v3.8.1 — [git-lfs.com](https://git-lfs.com/); MIT licence, 3.8.1 on conda-forge — [conda-forge](https://api.anaconda.org/package/conda-forge/git-lfs)
- GitHub: files over 50 MiB trigger a warning; "GitHub blocks files larger than 100 MiB"; repositories should stay under 1 GB ("less than 5 GB is strongly recommended"); larger files require Git LFS — [GitHub: large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- GitHub Free/Pro include 10 GiB of LFS storage and 10 GiB of bandwidth per month; with no payment method, exceeding storage blocks pushes of new LFS files and exceeding bandwidth disables LFS until the next month — [GitHub: Git LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)
- lakeFS announced it acquired the DVC open-source project from Iterative.ai and committed to "ongoing maintenance, bug fixes, and compatibility updates"; all claims are from the acquirer's own announcement — [lakeFS blog](https://lakefs.io/blog/lakefs-acquires-dvc/); the GitHub repository is now served at `treeverse/dvc` and is Apache-2.0 — [github.com/iterative/dvc](https://github.com/iterative/dvc); DVC's last four PyPI releases are 3.66.0 (2026-01-06), 3.66.1 (2026-01-08), 3.67.0 (2026-03-14), 3.67.1 (2026-03-31) — [PyPI](https://pypi.org/pypi/dvc/json)
- git-annex 10.20261215 is AGPL-3.0-or-later — [PyPI](https://pypi.org/pypi/git-annex/json)
- Lockfile concept, as documented by uv: "Locking is the process of resolving your project's dependencies into a lockfile"; with `--locked`, "If the lockfile is not up-to-date, uv will raise an error instead of updating the lockfile" — [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- SQLite's measured guidance that BLOBs above roughly 100 kB are read faster from separate files than from the database — [sqlite.org](https://sqlite.org/intern-v-extern-blob.html)
- Open-source PDM/PLM landscape (search results only; maintenance not independently confirmed): EasyPDM (MIT, self-hosted, FreeCAD macros), FreePDM (no releases published), BREP_plm (0.x, embedded SQLite), Manyfold (self-hosted model organiser, mentioned on the FreeCAD blog in Aug 2026), OdooPLM, and openPLM (listed as discontinued) — [alternativeto: EasyPDM](https://alternativeto.net/software/easypdm/about/), [FreePDM](https://github.com/source-code-learning/FreePDM), [BREP_plm](https://docs.rs/crate/BREP_plm/0.8.0), [FreeCAD blog](https://blog.freecad.org/2026/08/06/manyfold-now-with-freecad-thumbnails/), [alternativeto: openPLM](https://alternativeto.net/software/openplm/)

### Inferences
- **Why Git-family tools do not fit the user's designs:**
  1. *Wrong unit of versioning.* Git versions a whole working tree per commit. Cortexa needs per-asset version lineage, cross-project references to a specific version of one asset, and immutable experiment snapshots — a graph over many independently versioned objects. That graph has to live in a queryable database regardless; Git would then be only a blob container with its own, second notion of history to keep consistent.
  2. *Binary CAD/mesh files* do not diff or merge textually, so Git's main strengths are unused while repository growth is permanent.
  3. *Operational surface.* Each tool means a bundled external binary, a repository format to migrate, process spawning and error translation — for a user who "must never need Git".
  4. *Privacy and separation.* The brief requires engineering assets to be separate from application source control; putting user designs into a Git/LFS/DVC repository invites accidental pushes.
- **Recommended store (proposal):** `assets/blobs/sha256/<aa>/<bb>/<hash>`; ingestion = stream to a temp file on the same volume while hashing → fsync → atomic rename → mark read-only → insert `blob` row in the same logical operation; identical content is stored once; nothing is ever modified in place. SHA-256 is preferred over faster hashes because every OS can verify it with built-in tools during recovery. Deletion happens only through an explicit, logged "purge" operation that first proves the blob is unreferenced.
- **Lockfile analogy applied:** a mission/scenario definition is the *manifest* (which assets, optionally with a floating policy such as "latest released"); starting an experiment produces a *lock* — the exact `asset_version_id`s plus blob hashes, dataset versions and solver version — stored immutably with the run. Re-running "the same experiment" means re-using the lock; "re-run with updated designs" means re-resolving the manifest into a new lock and a new run. This is precisely how the brief's requirement "a mission always retains the exact design versions with which it was originally tested" is met.
- **PDM concepts worth borrowing (concepts only):** lifecycle states (in-work/released/obsolete), revision vs version, where-used queries (which assemblies/missions reference a version), assembly structure (BOM) as parent–child version references, and "release freezes content". No open-source PDM found today is both clearly maintained and embeddable; none should be adopted as a dependency.
- Export/import should be self-describing: a project export is a directory (or zip) containing a manifest JSON, the referenced blobs and a metadata snapshot, so that data outlives the application ("The Long Now" ideal, section 15).
- Git remains the right tool for exactly one thing: the application's source code.

### Gaps
- Hash throughput (SHA-256 vs BLAKE3) on the owner's hardware was not measured; no figures are claimed.
- lakeFS's current version, licence details and deployment requirements were not retrieved (the architecture page redirected and was not followed).
- Oxen's licence is not stated in its PyPI metadata and was not confirmed.
- git-annex's current Windows support quality was not verified.
- The open-source PDM projects listed were found by search only; none was evaluated hands-on, and their maintenance status in December 2026 is unconfirmed.
- pnpm's and npm's lockfile/content-addressable-store documentation was not fetched; only uv's lock semantics are cited.

---

## 6. Experiment provenance and reproducibility: adopt a tool or borrow a data model?

### Takeaway
Do not embed AiiDA, MLflow, Sumatra, signac, DVC experiments or Snakemake. Implement Cortexa's own immutable experiment-record tables, shaped so that they map one-to-one onto W3C PROV (entity / activity / agent) and can be exported as an RO-Crate "Process Run Crate". Borrow three ideas: AiiDA's separation of immutable data and process records, signac's hash of the input parameter set as identity, and MLflow's parameters / metrics / artefacts split.

### Cited Findings

| Technology | Version (date) | Licence | Maintenance | What it is | Why not embed | Docs |
|---|---|---|---|---|---|---|
| W3C PROV | PROV-DM, PROV-O, PROV-N, PROV-CONSTRAINTS are W3C Recommendations (30 Apr 2013) | W3C | Stable standard | Provenance data model | It is a vocabulary, not software — adopt as mapping target | [PROV overview](https://www.w3.org/TR/prov-overview/) |
| RO-Crate | 1.3 ("current long term release") | Open spec | Active community | JSON-LD packaging of research data + metadata | Use as an export format | [RO-Crate spec](https://www.researchobject.org/ro-crate/specification) |
| `rocrate` (Python) | 0.17.0 (2026-12-02) | Apache-2.0 | Active | RO-Crate reader/writer | Optional, export only | [PyPI](https://pypi.org/pypi/rocrate/json) |
| `prov` (Python) | 3.3.1 (2026-11-24) | MIT | Active | PROV-N/JSON/XML/RDF library | Optional, export only | [PyPI](https://pypi.org/pypi/prov/json) |
| AiiDA | 2.9.4 (2026-10-22) | MIT | Active | Workflow manager + provenance graph | Framework that owns the data model; daemon features need a broker | [aiida.net](https://aiida.readthedocs.io/projects/aiida-core/en/stable/installation/guide_quick.html) |
| signac | 2.4.2 (2026-11-13) | BSD-3-Clause | Active | File-system data space keyed by parameters | No relational queries across assets/missions | [PyPI](https://pypi.org/pypi/signac/json) |
| Sumatra | 0.8.1 (2025-07-14) | BSD-2-Clause | **Low activity** (0.7.4 in 2015 → 0.8.0 in 2025) | Run tracker | Stale | [PyPI](https://pypi.org/pypi/sumatra/json) |
| MLflow | 3.19.0 (2026-12-21) | Apache-2.0 | Very active | ML experiment tracking server | ML-centred vocabulary; heavy dependency; second database and UI | [mlflow.org](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/) |
| Snakemake | 9.27.2 (2026-11-15) | MIT | Very active | File-based workflow engine | Solves pipeline execution, not record keeping | [PyPI](https://pypi.org/pypi/snakemake/json) |

- W3C defines provenance as "information about entities, activities, and people involved in producing a piece of data or thing"; PROV-O, PROV-DM, PROV-N and PROV-CONSTRAINTS are Recommendations, the remaining family documents are Notes (30 April 2013) — [W3C PROV-Overview](https://www.w3.org/TR/prov-overview/)
- RO-Crate 1.3 is described as the newest and "current long term release" — [RO-Crate specification](https://www.researchobject.org/ro-crate/specification)
- "Workflow Run RO-Crate is an extension of RO-Crate (Research Object Crate) and Schema.org to capture the provenance of the execution of computational workflows at different levels of granularity"; it has Process, Workflow and Provenance Run Crate profiles; a Process Run Crate "can also be implemented outside workflow systems"; runs are modelled as schema.org `CreateAction`; a SKOS mapping to W3C PROV is provided; Snakemake, Nextflow, Galaxy, StreamFlow and COMPSs are listed as implementations — [Workflow Run Crate](https://www.researchobject.org/workflow-run-crate/)
- AiiDA quick install (`verdi presto`) replaces PostgreSQL with SQLite and can run without RabbitMQ, but then "the daemon cannot run", so only `run()` (not `submit()`) works and "Processes cannot be played, paused, or killed"; with SQLite the QueryBuilder lacks `has_key`/`contains` and concurrent writes are serialised; the guide rates SQLite + RabbitMQ as "Production (low-throughput; beta, has limitations)" — [AiiDA quick install guide](https://aiida.readthedocs.io/projects/aiida-core/en/stable/installation/guide_quick.html)
- AiiDA describes itself as "a workflow manager for computational science with a strong focus on provenance, performance and extensibility" (2.9.4, MIT) — [PyPI](https://pypi.org/pypi/aiida-core/json)
- signac: "Manage large and heterogeneous data spaces on the file system" (2.4.2, BSD-3-Clause) — [PyPI](https://pypi.org/pypi/signac/json)
- Sumatra: "A tool for automated tracking of computation-based scientific projects"; releases 0.7.4 (2015-10-16) then 0.8.0 (2025-04-18) and 0.8.1 (2025-07-14) — [PyPI](https://pypi.org/pypi/sumatra/json)
- MLflow: "SQLite is the default backend store"; the file-system backend "is in maintenance mode and will not receive further updates"; the backend store holds run metadata (ids, tags, times, parameters, metrics) while large artefacts go to a separate artefact store — [MLflow backend store](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/)
- The brief's required record content (§22) and failure taxonomy (§23): project id, asset ids and exact versions, environment configuration, initial conditions, materials, boundary conditions, solver and version, numerical settings, outputs, warnings, limitations, confidence/uncertainty; and classification into physical failure, design failure under assumptions, numerical instability, mesh-related failure, convergence failure, invalid/incomplete input, insufficient data, unvalidated approximation — project brief (local file `00_project_brief.md`)

### Inferences
- **Why not adopt a framework:** each candidate wants to be the system of record with its own identifiers, storage layout and (for AiiDA/MLflow) its own service. Cortexa's experiment records must join natively to asset versions, missions, environments and datasets in the same database, carry a domain-specific failure classification and fidelity level (0–3), and remain readable for decades. Wrapping a framework would mean maintaining a synchronisation layer between two models — more code and more risk than owning roughly a dozen tables.
- **Proposed record (immutable once finished):**
  - *Identity/context:* run id, project, mission/scenario, kind, fidelity level 0–3, `rerun_of` / `derived_from`.
  - *Input lock:* exact asset version ids + blob hashes; environment snapshot (body, location, epoch, the evaluated environmental parameters and the dataset versions they came from); initial and boundary conditions; material definitions (by version).
  - *Software agent:* solver name, version string, executable hash (or container image digest), Cortexa commit, environment lockfile hash, OS/CPU summary.
  - *Numerical settings:* mesh parameters, tolerances, time step, seeds.
  - *Execution:* queued/started/finished times, exit status, resource usage if available, log blob hashes.
  - *Outputs:* blobs with roles (result field, report, plot data) + scalar measurements with units and a data-class tag (`measured | calculated | inferred | interpolated | approximated`, brief §23).
  - *Judgement:* outcome classification from the §23 taxonomy, warnings, known limitations, validation status, uncertainty statement.
  - *Input digest:* a hash over the canonicalised input lock (signac-style) so identical experiments are recognised and comparisons "under identical conditions" are a simple equality query.
- **PROV mapping:** asset versions, dataset versions and output blobs are *entities*; a run is an *activity*; the user and the solver build are *agents*; `used`, `wasGeneratedBy`, `wasDerivedFrom` and `wasAssociatedWith` correspond to the lock, output, re-run and solver relations. Keeping this mapping explicit (documented in an ADR) makes later export to PROV-JSON or a Process Run Crate a serialisation task, with no schema change.
- Raw solver output can be very large. The record should keep hashes of everything it produced, but allow raw field data to be pruned later under an explicit, logged policy while the record, key results and digests remain — reproducibility then means "re-runnable from the lock", not "all bytes kept forever".
- Snakemake-style workflow engines become interesting only if multi-step pipelines (mesh → solve → post-process across many cases) need caching and partial re-execution; that is a later optimisation behind the job interface, not a foundation.

### Gaps
- The release date of RO-Crate 1.3 and the current version numbers of the three Run Crate profiles were not shown on the pages fetched.
- AiiDA's native Windows support status was not verified.
- DVC "experiments" and MLflow's Windows behaviour were not examined in detail.
- No source was found that evaluates these tools specifically for desktop engineering applications; the "do not adopt" conclusion is an architectural judgement.

---

## 7. Background job execution without heavy infrastructure

### Takeaway
None of the popular Python task queues fits a cross-platform, zero-infrastructure desktop app: RQ needs Redis and `fork()` (no native Windows), Celery dropped Windows support and needs a broker, Dramatiq needs RabbitMQ or Redis, Procrastinate needs PostgreSQL, and Huey's SQLite mode has no multiprocess workers on Windows and no per-task kill. Since every heavy job in Cortexa is naturally an operating-system process (a solver binary or a Python worker script), build a small supervisor around `subprocess` with a SQLite job table and a per-job directory contract.

### Cited Findings

| Library | Version (date) | Licence | Needs | Windows | Notes | Docs |
|---|---|---|---|---|---|---|
| RQ | 3.1.0 (2026-12-10) | BSD-2-Clause | Redis ≥ 6.2 or Valkey ≥ 7.2 | **No** (needs `fork()`; WSL suggested) | Has `job_timeout` | [python-rq.org](https://python-rq.org/docs/) |
| Celery | 5.7.0 (2026-11-05) | BSD-3-Clause | Broker: RabbitMQ (recommended), Redis, SQS, Qpid | **Not supported since 4.x** | — | [Celery FAQ](https://docs.celeryq.dev/en/stable/faq.html) |
| Dramatiq | 2.2.1 (2026-09-02) | LGPL-3.0-or-later | RabbitMQ (recommended) or Redis | Not stated | — | [dramatiq.io](https://dramatiq.io/installation.html) |
| Procrastinate | 3.12.0 (2026-11-19) | MIT | PostgreSQL 13+ | — | "Postgres-based distributed task processing library" | [procrastinate docs](https://procrastinate.readthedocs.io/en/stable/) |
| Huey | 3.5.5 (2026-12-11); 3.0.0 on 2026-04-14 | not stated in PyPI metadata | Redis by default; SQLite, file and Postgres storages available | Thread workers only | No ack/at-least-once; no per-task timeout documented | [huey docs](https://huey.readthedocs.io/en/latest/consumer.html) |
| APScheduler | 3.11.4 (2026-12-21); 4.0.0a6 (2025-04-27) still alpha | MIT | Nothing | Yes | A scheduler, not an isolated job runner | [PyPI](https://pypi.org/pypi/apscheduler/json) |
| psutil | 7.2.2 (2026-01-28) | BSD-3-Clause | — | Yes | Cross-platform process-tree inspection/termination | [PyPI](https://pypi.org/pypi/psutil/json) |

- RQ: "RQ supports Redis >= 6.2 and Valkey >= 7.2"; "RQ workers will only run on systems that implement `fork()`", so not natively on Windows; `job_timeout` is "the maximum runtime of the job before it's interrupted and marked as `failed`" — [RQ docs](https://python-rq.org/docs/)
- Celery: "Since Celery 4.x, Windows is no longer supported due to lack of resources"; "although using RabbitMQ is recommended you can also use Redis, SQS, or Qpid" — [Celery FAQ](https://docs.celeryq.dev/en/stable/faq.html)
- Dramatiq: "RabbitMQ is the recommended message broker, but Dramatiq also supports Redis"; Python 3.10+ — [Dramatiq installation](https://dramatiq.io/installation.html); licence classifier LGPLv3+ — [PyPI](https://pypi.org/pypi/dramatiq/json)
- Procrastinate uses "PostgreSQL 13+ to store task definitions, manage locks and dispatch tasks" — [Procrastinate docs](https://procrastinate.readthedocs.io/en/stable/)
- Huey storages: Redis is the default ("Huey will default to using Redis running on localhost:6379"); `SqliteHuey` "uses Sqlite, full support for task priorities"; `FileHuey` and `PostgresHuey` also exist — [Huey contrib docs](https://huey.readthedocs.io/en/latest/contrib.html)
- Huey consumer: "Multiprocess support is not available for Windows"; on SIGTERM "any running tasks will be interrupted"; Huey has no acknowledgement mechanism, so tasks killed mid-run "will be lost"; the consumer page documents no per-task timeout or kill of a specific running task — [Huey consumer docs](https://huey.readthedocs.io/en/latest/consumer.html)
- APScheduler 4.x has only alpha releases, the latest being 4.0.0a6 on 2025-04-27; the stable line is 3.11.4 — [PyPI](https://pypi.org/pypi/apscheduler/json)
- Python `subprocess`: `start_new_session` / `process_group` (3.11+) put a child in its own session/group on POSIX; on Windows `CREATE_NEW_PROCESS_GROUP` "is necessary for using `os.kill()` on the subprocess", `CREATE_NO_WINDOW` suppresses a console window, and priority classes such as `BELOW_NORMAL_PRIORITY_CLASS` are available; `terminate()` sends SIGTERM on POSIX but calls `TerminateProcess()` on Windows, where `kill()` is an alias; with `Popen.communicate(timeout=…)` "The child process is not killed if the timeout expires"; `CTRL_BREAK_EVENT` is the reliable console signal for a new process group on Windows — [Python subprocess docs](https://docs.python.org/3/library/subprocess.html)
- Process-tree lesson from the field: killing only the tracked PID leaves children running; kill the tree (`taskkill /F /T` on Windows, process-group kill on Unix) and confirm resources are released — [timetobuildbob.com](http://timetobuildbob.com/blog/the-launcher-is-not-the-process/)
- The brief's requirements: queued jobs, execution status, background processes, cancellation, error handling, saved results, solver isolation, reproducibility; "A failed solver must not crash the application" — project brief §26 (local file `00_project_brief.md`)

### Inferences
- **Design (proposal, a few hundred lines of Python):**
  - *Queue:* a `job` table in the main SQLite database with a strict state machine `queued → starting → running → succeeded | failed | cancelled | timed_out | lost`, plus resource class, priority, timeout and the id of the experiment it belongs to.
  - *Supervisor:* an asyncio task inside the back-end process that starts jobs up to a per-resource-class concurrency limit (default: one heavy solver at a time).
  - *Isolation:* every job is a separate OS process started with `subprocess.Popen` in its own process group/session (POSIX) or new process group (Windows), at below-normal priority, with thread-count environment variables set. A segfaulting solver cannot take down the API.
  - *Job directory contract:* `runs/<run_id>/job.json` (immutable inputs), `events.jsonl` (progress/warnings written by the worker), `stdout.log`, `stderr.log`, `outputs/`, `result.json`. Workers never open the database; on completion the supervisor ingests outputs into the content store and writes the experiment record in one transaction (single-writer rule, section 4).
  - *Progress:* the supervisor tails `events.jsonl`/logs and publishes to the SSE stream.
  - *Cancellation and timeouts:* polite stop (SIGTERM / CTRL_BREAK), grace period, then kill the entire process tree (via `psutil`); wall-clock timeout handled the same way.
  - *Crash recovery:* at start-up, any job recorded as `running` whose process no longer exists is marked `lost` with its partial directory preserved for inspection; nothing is silently retried.
  - *Python work* (meshing, tessellation, result conversion, Level-1 simulations) uses the same mechanism: `python -m cortexa.workers.<name> --job-dir …`. For latency-sensitive CAD operations, a long-lived "warm" worker process speaking JSON over stdio can be supervised the same way.
- **Why this beats a library here:** the supervisor needs exactly the features the libraries lack on Windows (process isolation, kill of a running job, timeouts) and none of the features they are built for (distributed workers, brokers, retries across machines). It is also the most testable option: a worker can be run by hand or from pytest against a job directory with no server.
- **Resource limits — be honest:** portable hard memory limits do not exist in the standard library (POSIX `resource` limits are not available on Windows; Windows needs Job Objects). The baseline should be priority lowering, thread caps, disk-space pre-checks, and timeouts; hard memory/CPU caps arrive only with a container/WSL runtime. (Job Objects and `resource` details are from prior knowledge, not re-verified.)
- **Why microservices and cloud queues are unnecessary:** there is one user, one machine and no independent deployment or scaling unit. A broker or service mesh would add installation steps, background daemons, network failure modes and version skew between components, while providing no isolation beyond what an OS process boundary already gives. The brief (§34) explicitly rules them out.
- Classify exits using the brief's taxonomy at the adapter level: each solver adapter maps exit codes/log patterns to `convergence failure`, `mesh-related failure`, `invalid input`, etc., and anything unrecognised is recorded as `unclassified solver failure` — never as a physical conclusion.

### Gaps
- Huey's licence is not stated in its PyPI metadata (believed MIT; unverified today), and its task-revocation semantics for already-running tasks were not documented on the pages fetched.
- Dramatiq's Windows support status was not stated on the page fetched.
- No verified, portable method for hard memory limits across Windows/macOS/Linux was found.
- Behaviour of process-tree termination on Windows for solver binaries that spawn MPI helpers was not tested.

---

## 8. Large scientific data management outside Git

### Takeaway
Keep scientific datasets entirely out of Git and manage them with a **manifest-driven catalogue** (id, version, source URLs, licence, size, SHA-256, retrieval date) plus a downloader that verifies checksums — Pooch (1.9.0, BSD-3-Clause) provides exactly the download/cache/verify primitive. Separate source code, database, datasets, engineering assets, run outputs and backups as sibling directories under a user-chosen data root, and treat tile and derived-data caches as disposable, size-capped and excluded from backup.

### Cited Findings

| Technology | Version (date) | Licence | Maintenance | Role | Limitations | Docs |
|---|---|---|---|---|---|---|
| Pooch | 1.9.0 (2026-01-30) | BSD-3-Clause | Maintained (one release in 2026) | Download-on-demand with hash verification and local cache | Python-side only; no eviction policy | [fatiando.org/pooch](https://www.fatiando.org/pooch/latest/) |
| DVC | 3.67.1 (2026-03-31) | Apache-2.0 | Slowed release cadence under new steward | Data versioning tied to Git | Git-coupled; more machinery than needed | [dvc.org](https://dvc.org/) |
| platformdirs | 4.16.0 (2026-12-18) | MIT | Active | OS-correct application-data paths | — | [PyPI](https://pypi.org/pypi/platformdirs/json) |

- Pooch is for "downloading files from a server (only when needed)" and "storing them locally in a data cache (a folder on your computer)"; it helps "Make sure everyone running the code has the same version of the data files"; it can download by DOI from repositories such as Zenodo and figshare; built-in processors "unzip/decompress the data after download" — [Pooch documentation](https://www.fatiando.org/pooch/latest/); version 1.9.0 uploaded 2026-01-30, BSD-3-Clause — [PyPI](https://pypi.org/pypi/pooch/json)
- GitHub blocks files over 100 MiB and recommends repositories under 1 GB — [GitHub: large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- The brief requires separation of (1) application source, (2) project database, (3) large scientific datasets, (4) CAD and engineering assets, (5) simulation outputs, (6) backups, and a data catalogue recording "the origin and version of every dataset" — project brief §27 and §4 (local file `00_project_brief.md`)
- WebGPU and other secure-context features work on `http://127.0.0.1` but not on `file:` origins — [Chrome WebGPU troubleshooting](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips)

### Inferences
- **Directory layout (proposal):**

  ```
  <repo>/                      application source (Git). Never contains user data.
    .pixi/, node_modules/      re-creatable environments (git-ignored)
  <DATA_ROOT>/                 chosen at first run; OS app-data dir by default; not cloud-synced
    cortexa.toml               marker + layout version
    db/cortexa.sqlite          system of record (+ -wal/-shm)
    db/snapshots/              rotating online-backup copies
    assets/blobs/sha256/…      immutable engineering files (content-addressed)
    assets/staging/            in-progress imports (same volume → atomic rename)
    runs/<run_id>/             job directories and raw solver output
    datasets/<id>/<version>/   downloaded scientific data (re-creatable from the catalogue)
    cache/tiles/, cache/derived/   disposable
    logs/, exports/
  <BACKUP_TARGET>/             a different physical device: encrypted backup repository
  ```

  `datasets/` should be relocatable to another drive independently of the rest, because it is the largest and the only re-downloadable part.
- **Dataset catalogue:** one small text file per dataset in the repository (e.g. `datasets/catalog/<id>.toml`): title, provider, version/release, list of source URLs (primary + mirrors, satisfying "do not depend on a single provider"), licence and required attribution, citation, format, resolution/coverage, total size, per-file SHA-256, retrieval date and any processing recipe. The catalogue is code-reviewed and versioned with the source; the *data* never enters Git. A `dataset_install` table records what is actually present, verified when, and from which URL.
- **Downloader:** built on Pooch (or an equivalent thin wrapper) and run as a job (section 7), so downloads have progress, cancellation and resumable state; every file is hash-verified before being marked installed; a failed check never yields a partially "installed" dataset. Large downloads always require explicit user consent with the size shown up front.
- **Tile cache design:** route *all* remote imagery/terrain requests through the back end (`/tiles/{dataset}/{version}/{z}/{x}/{y}`), which serves from an installed local pyramid if present, otherwise fetches, validates, stores and returns. Benefits: one place for provenance and licence attribution; an on-disk cache under application control instead of the browser's opaque HTTP cache; everything stays same-origin, which keeps cross-origin isolation simple (section 11). Evict least-recently-used entries against a user-visible, configurable size cap; keep the LRU index in a separate small SQLite file; exclude the cache from backups; never treat cached tiles as the only copy of anything.
- **Size limits:** no size figures are asserted here. The cap should be a setting with usage displayed in the UI, and the catalogue's declared sizes (from the data research notes) should drive a pre-download free-space check.
- Derived products (tessellations, thumbnails, converted meshes) are caches keyed by (input blob hash, converter version, parameters): reproducible, disposable and therefore not backed up.

### Gaps
- Pooch's retry/resume behaviour and progress-bar hooks were not described on the page fetched.
- Whether many small tile files or a packed container (MBTiles/PMTiles/SQLite) performs better on NTFS/APFS/ext4 was not measured or sourced; this should be decided with the rendering research and a small benchmark.
- Actual dataset sizes and therefore concrete cache caps belong to the scientific-data research notes; none are stated here.
- Chromium/Electron HTTP-cache size behaviour was not researched.

---

## 9. Backup and recovery

### Takeaway
Use two layers: (1) consistent SQLite snapshots through the online backup API, verified with `PRAGMA integrity_check`; (2) an encrypted, deduplicating backup of the database snapshots, asset store and run records to an external drive — and optionally an off-site target — using **restic** (0.20.0, BSD-2-Clause, single binary for all three OSes, on conda-forge). BorgBackup has no native Windows support; Kopia is a credible alternative with a GUI and error-correction but had a data-loss race fix in June 2026. Restores must be rehearsed automatically.

### Cited Findings

| Tool | Version (date) | Licence | Maintenance | Platforms | Strengths | Limitations | Docs |
|---|---|---|---|---|---|---|---|
| restic | 0.20.0 (2026-11-19); 0.19.1 (2026-07-05) | BSD-2-Clause | Active | conda-forge builds for win-64, osx-arm64, linux-64 | Client-side encryption, dedup, many back ends, JSON output, `check --read-data` | CLI only | [restic docs](https://restic.readthedocs.io/en/stable/045_working_with_repos.html) |
| Kopia | v0.23.1 (2026-06-16); v0.23.0 (2026-05-12) | Apache-2.0 (not re-verified today) | Active; 0.x | Windows 10+ 64-bit (CLI + KopiaUI), macOS (DMG/ZIP), Linux amd64/armhf/arm64 | GUI, end-to-end encryption, Reed-Solomon error correction | 0.23.1 fixed "a rare race condition that could lead to data loss" | [kopia.io/docs](https://kopia.io/docs/features/) |
| BorgBackup | 1.4.5 (2026-07-18); 2.0.0b25 (2026-09-27) still beta | BSD-3-Clause | Active | Linux, macOS, BSD; **Windows only via WSL/Cygwin, "experimental"** | Mature dedup/encryption | No native Windows | [borg docs](https://borgbackup.readthedocs.io/en/stable/installation.html) |
| rclone | 1.76.1 (conda-forge) | MIT | Active | win-64, osx-arm64, linux-64 | Transport to many cloud providers | Not a backup format by itself | [conda-forge](https://api.anaconda.org/package/conda-forge/rclone) |

- SQLite's backup API yields a consistent copy of a live database without locking it for the duration; `VACUUM INTO` is an alternative; file copying risks a corrupt copy — [sqlite.org/backup.html](https://sqlite.org/backup.html)
- SQLite 3.55.0 strengthened `PRAGMA integrity_check` (surplus partial-index entries) and `PRAGMA quick_check` (out-of-order primary keys in WITHOUT ROWID tables) — [SQLite release log](https://sqlite.org/changes.html)
- restic 0.20.0 (19 Nov 2026) includes security fixes to `restore`; 0.19.1 on 5 Jul 2026 — [restic releases](https://github.com/restic/restic/releases); BSD-2-Clause and Windows/macOS-arm64/Linux builds — [conda-forge](https://api.anaconda.org/package/conda-forge/restic)
- restic verification: by default "the `check` command does not verify that the actual pack files on disk in the repository are unmodified"; `--read-data` verifies all pack contents; `--read-data-subset=n/t`, `x%` or a size checks part of the repository per run; the docs call it "a good idea to regularly use the `check` command" — [restic: working with repositories](https://restic.readthedocs.io/en/stable/045_working_with_repos.html)
- Kopia: "Kopia uses end-to-end encryption, with user-controlled encryption keys" (AES-256 or ChaCha20); "Kopia supports Reed-Solomon error correction algorithm"; back ends include local/network storage, S3-compatible, Azure, Backblaze B2, Google Cloud Storage, WebDAV, SFTP and (experimental) rclone — [Kopia features](https://kopia.io/docs/features/); platforms and installers — [Kopia installation](https://kopia.io/docs/installation/); v0.23.1 (16 June 2026) is "a bugfix release for a rare race condition that could lead to data loss" — [Kopia releases](https://github.com/kopia/kopia/releases)
- BorgBackup: "Running under Windows 10's Linux Subsystem is experimental and has not been tested much yet"; Cygwin likewise; current stable 1.4.5 — [Borg installation](https://borgbackup.readthedocs.io/en/stable/installation.html); Borg 2 is still in beta (2.0.0b25, 2026-09-27) — [PyPI](https://pypi.org/pypi/borgbackup/json)
- **Indicative cloud-target prices (read 2026-12-22):**
  - Backblaze B2: "$6.95 / TB / mo"; "First 10GB storage is always free"; egress free up to 3× average monthly storage, then $0.01/GB — [Backblaze pricing](https://www.backblaze.com/cloud-storage/pricing)
  - Wasabi: from $7.99 per TB per month; minimum monthly charge tied to 1 TB; 90-day minimum storage duration; "No charge for egress or API requests" — [Wasabi pricing](https://wasabi.com/pricing)
  - Hetzner Storage Box: BX11 (1 TB) €3.20/month, BX21 (5 TB) €10.90, BX31 (10 TB) €20.80, BX41 (20 TB) €40.60, all excl. VAT; SFTP, SMB, WebDAV, BorgBackup, Restic, Rclone, rsync; unlimited traffic (plan↔capacity pairing inferred from page order) — [Hetzner Storage Box](https://www.hetzner.com/storage/storage-box/)
  - Cloudflare R2: $0.0185 per GB-month standard storage (subscriptions started before 1 Jan 2027 stay at $0.015 until 15 Mar 2027); 10 GB-month free; no egress charges — [Cloudflare R2 pricing](https://developers.cloudflare.com/r2/pricing/)

### Inferences
- **What is backed up, and what is not:**
  - *Back up:* database snapshots, `assets/blobs`, run records (inputs, logs, key results), settings, exports.
  - *Do not back up:* datasets (re-downloadable and hash-verifiable from the catalogue), tile/derived caches, environments, the Git checkout (it lives on GitHub).
  - *Policy decision:* raw solver output can dominate storage; make "include raw outputs in backups" a visible setting.
- **Procedure (proposal):** on a schedule and on demand ("Back up now" in the UI): take an online-backup snapshot of the database → run `integrity_check` on the snapshot → run restic against the snapshot directory and the asset store → record the backup id, time, sizes and outcome in the database and show "last successful backup" permanently in the UI. Also snapshot automatically before every schema migration and before any purge operation.
- **Why restic over the others for this project:** native on all three OSes (Borg is not), a single binary that the environment lockfile can pin from conda-forge, machine-readable output for integration, and a documented verification command. Kopia is the alternative if the owner prefers a ready-made GUI or wants built-in error correction; either is defensible, but choose one and record it as an ADR.
- **Encryption and cloud:** restic and Kopia encrypt on the client, so any storage target is end-to-end encrypted from the provider's point of view. The repository password must be stored outside the backed-up machine as well (printed/password manager); losing it means losing the backup. The off-site target is optional and can be added later without changing the design.
- **Rule of thumb to implement:** at least three copies (live data, external drive, optional off-site), on at least two devices. A backup on the same physical disk as the data root is a convenience snapshot, not a backup.
- **Restore testing:** an automated "restore drill" job restores the latest snapshot to a temporary directory, opens the database read-only, runs `integrity_check`, verifies a random sample (or all) of blob hashes against the `blob` table, and reports the result in the UI. A backup that has never been restored should be displayed as "unverified".
- **Silent corruption:** content addressing makes blob corruption detectable — a periodic "scrub" job re-hashes stored blobs and compares them with their names; the hash-chained event log detects tampering/truncation; `integrity_check` covers the database; `restic check --read-data-subset` covers the backup repository incrementally. Detection is not repair: repair comes from the other copies, which is why verified backups matter.
- Offer a plain, tool-independent **export** as well (zip of manifest + blobs + database snapshot), so recovery never depends on one backup program remaining available.

### Gaps
- restic's Windows binary could not be seen in the truncated GitHub asset list; Windows availability is evidenced by the conda-forge `win-64` build instead.
- Kopia's licence was not re-verified today; whether KopiaUI supports Apple Silicon natively was not stated on the installation page.
- Prices for iDrive e2, rsync.net and consumer backup services were not collected. All prices above are list prices on the day and exclude taxes.
- Whether the owner's filesystem provides data checksumming (most default desktop filesystems do not, as far as I know) is unknown and unverified.
- No timing or deduplication-ratio measurements exist for Cortexa-like data; none are claimed.

---

## 10. Source control and privacy; why a single HTML file is not adequate

### Takeaway
A private GitHub repository on the Free plan is sufficient: unlimited private repositories and US$12 of included Actions compute per month (≈2,000 Linux two-core minutes), with Windows and especially macOS runners far more expensive per minute. GitHub's free secret scanning and default push protection do **not** cover private user-owned repositories, and branch protection in private repositories requires Pro, so secret and large-file hygiene must be enforced locally (pre-commit) and in CI. User data must be structurally incapable of entering the repository. A single standalone HTML file cannot meet the brief's persistence, job-execution or secure-context requirements.

### Cited Findings
- GitHub Free for personal accounts: unlimited private repositories with a limited feature set, "$12 USD of included compute usage per month" for Actions, "500 MB GitHub Packages storage"; GitHub Pro adds "$18 USD of included compute usage per month" and, in private repositories, required reviewers, protected branches, code owners, Pages and wikis — [GitHub's plans](https://docs.github.com/en/get-started/learning-about-github/githubs-plans)
- Actions pricing: Linux 2-core x64 $0.006/min, Linux 1-core $0.002/min, Linux arm64 2-core $0.005/min, Windows 2-core $0.010/min, macOS $0.062/min; Free plan artefact storage 500 MB; cache 10 GB per repository; standard runners are free for public repositories; self-hosted runners "remain free" — [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- Git LFS quota on Free/Pro: 10 GiB storage and 10 GiB bandwidth per month — [Git LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)
- File limits: warning above 50 MiB, block above 100 MiB, browser upload limit 25 MiB, repositories ideally under 1 GB — [GitHub: large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- Secret scanning availability: free and automatic for public repositories; for organisation-owned private repositories it requires GitHub Secret Protection on Team/Enterprise; for user-owned repositories it is listed only for Enterprise Managed Users — [About secret scanning](https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning)
- Push protection for users "Is enabled by default" and "Stops you from pushing secrets to public repositories on GitHub" — [About push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)
- Tooling versions: pre-commit 4.7.0 (2026-10-12, MIT) — [PyPI](https://pypi.org/pypi/pre-commit/json); detect-secrets 1.5.0 (last release 2024-05-06 — stale) — [PyPI](https://pypi.org/pypi/detect-secrets/json); Ruff 0.17.8 (2026-12-17, MIT) — [PyPI](https://pypi.org/pypi/ruff/json); keyring 25.7.0 (MIT) for OS credential storage — [PyPI](https://pypi.org/pypi/keyring/json)
- Secure-context limits of `file:` pages: WebGPU is not exposed on `file:` origins — [Chrome WebGPU troubleshooting](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips); `SharedArrayBuffer` requires a secure context and cross-origin isolation, which is set by HTTP response headers — [MDN SharedArrayBuffer](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/SharedArrayBuffer)
- Brief requirements: private and local-first; "do not connect unrelated business repositories, accounts or credentials"; "No enormous datasets or generated outputs in ordinary Git history"; "The user should not interact with code repositories during normal use"; "Do not assume a single HTML file is appropriate for the finished system" — project brief §27, §34 (local file `00_project_brief.md`)

### Inferences
- **Included CI compute, converted:** $12 buys about 2,000 minutes on Linux 2-core, 6,000 on Linux 1-core, 1,200 on Windows, or roughly 190 on macOS (arithmetic from the listed per-minute rates). Consequence: run the full pipeline on Linux for every change; run Windows and macOS jobs only for the OS-sensitive parts (launcher, job supervisor, path handling) on a weekly schedule or on demand.
- **Branch strategy for a solo, AI-assisted project:** trunk-based. `main` is always releasable; each task is a short-lived branch with a pull request; CI must be green before a squash merge; tag milestones. Since branch protection is unavailable for private repositories on Free, enforce "no direct pushes to main, CI green before merge" by convention written into the assistant's instructions (or pay for Pro if hard enforcement is wanted).
- **Keeping personal data and datasets out of history — defence in depth:**
  1. *Structural:* the data root lives outside the repository, and the application refuses to start if the configured data root is inside a Git working tree.
  2. *.gitignore:* databases (`*.sqlite*`, `*.db`), environments, build output, `.env`, logs, any `data/`, `runs/`, `exports/` directory.
  3. *pre-commit and CI (same checks in both):* maximum file size (a few hundred kB), forbidden extensions outside `tests/fixtures/` (CAD, mesh, database, archive formats), a secret scanner, and a check that fixtures are synthetic.
  4. *Fixtures:* small, synthetic, purpose-made; never copies of the owner's real projects.
  5. *Secrets:* the application needs none to run. Optional backup-target credentials go in the OS keychain, never in the repository, the database or CI.
  6. *CI hygiene:* no artefact uploads containing user data; logs contain only test output.
- **Account separation:** use only the owner's personal GitHub account and a repository-scoped credential; no organisation, no shared runners, no third-party GitHub Apps beyond the coding assistant.
- The application itself should make no network calls except user-initiated dataset downloads and optional backups: no telemetry, crash reporting or update checks.
- **Why a single standalone HTML file is inadequate (and what it is good for):**
  - It cannot start or supervise solver processes or reach the filesystem beyond per-file user prompts.
  - Its only persistence is browser storage: origin-scoped, quota-limited and evictable — the opposite of a permanent engineering record with backups. (Browser-storage eviction behaviour from prior knowledge.)
  - Opened from disk it is a `file:` origin: no WebGPU, no cross-origin isolation headers, and restrictions on modules, workers and fetch.
  - It offers no modular structure, no dependency management and no automated test surface for a system of this size.
  - A single HTML file remains useful as a throw-away visual experiment (e.g. a shader or camera prototype) — never as the product.

### Gaps
- GitHub Pro's current price was not shown on the page fetched.
- Whether repository rulesets are available on Free private repositories was not stated on the page fetched (only a reference to Team/Enterprise for some ruleset features).
- gitleaks' current version/licence could not be read (not on conda-forge; GitHub API unreachable); it or an equivalent maintained secret scanner must be confirmed at implementation.
- Any 2026 changes to Actions billing beyond the figures on today's billing page were not investigated.

---

## 11. Front-end stack

### Takeaway
React 19.3 + TypeScript 7.1 + Vite 8 is the mainstream stack and is current; use TanStack Query for server state and Zustand for UI state — one store, not three. The 3D renderer should be an **imperative Three.js engine package with no React dependency**, mounted by a single React component, rather than react-three-fiber: R3F's own documentation warns against routing frame-rate updates through React, and an isolated engine is easier to test headlessly and to move into a worker. Enable cross-origin isolation headers from the back end from day one so SharedArrayBuffer and WebAssembly threads are available when needed.

### Cited Findings

| Package | Version (date) | Licence | Notes | Source |
|---|---|---|---|---|
| React / React DOM | 19.3.1 (2026-10-14); 19.3.0 on 2026-09-09 | MIT | React 19.0.0 was 2024-12-05 | [npm](https://registry.npmjs.org/react) |
| TypeScript | 7.1.2 (2026-12-17); 7.0 on 2026-07-08; 6.0.2 on 2026-03-23 | Apache-2.0 | 7.x is the native (Go) compiler | [npm](https://registry.npmjs.org/typescript) |
| Vite | 8.4.5 (2026-12-21); 8.0 on 2026-03-12 | MIT | Node ^20.19 or ≥22.12 | [npm](https://registry.npmjs.org/vite) |
| Zustand | 5.1.1 (2026-12-22) | MIT | — | [npm](https://registry.npmjs.org/zustand) |
| Redux Toolkit | 2.16.0 (2026-11-29) | MIT | — | [npm](https://registry.npmjs.org/@reduxjs/toolkit) |
| Jotai | 3.1.1 (2026-12-22) | MIT | Node ≥22.12 | [npm](https://registry.npmjs.org/jotai) |
| TanStack Query (React) | 5.108.9 (2026-12-18) | MIT | — | [npm](https://registry.npmjs.org/@tanstack/react-query) |
| three | 0.188.0 (2026-12-21) | MIT | Release roughly every 6–7 weeks (0.186 on 2026-09-08, 0.187 on 2026-10-30) | [npm](https://registry.npmjs.org/three) |
| @react-three/fiber | 9.8.2 (2026-10-14); 10.0.0-beta.1 (2026-12-05) | MIT | v9.0.0 was 2025-02-19 | [npm](https://registry.npmjs.org/@react-three/fiber) |
| @react-three/drei | 10.7.9 (2026-09-25) | MIT | — | [npm](https://registry.npmjs.org/@react-three/drei) |
| pnpm | 12.30.1 (2026-12-17); 12.0.0 on 2026-08-26 | MIT | Also on conda-forge | [npm](https://registry.npmjs.org/pnpm) |
| Turborepo / Nx | turbo 2.11.17 (2026-12-17) / nx 24.1.1 (2026-12-03) | MIT | Not needed at this size | [npm turbo](https://registry.npmjs.org/turbo), [npm nx](https://registry.npmjs.org/nx) |
| Comlink | 4.4.2 (2024-11-07) | Apache-2.0 | Small, stable; no release for two years | [npm](https://registry.npmjs.org/comlink) |
| ESLint / typescript-eslint / Biome | 10.17.0 / 8.77.0 / 2.6.12 | MIT / MIT / MIT OR Apache-2.0 | — | [npm eslint](https://registry.npmjs.org/eslint), [npm typescript-eslint](https://registry.npmjs.org/typescript-eslint), [npm biome](https://registry.npmjs.org/@biomejs/biome) |

- TypeScript 7.0 (8 July 2026) is "a 10x faster native port of TypeScript"; "TypeScript 7.0 is made to be compatible with TypeScript 6.0's type-checking and command-line behavior"; but "While TypeScript 7.0 is here, it does not ship with an API" (tools that embed the compiler still need 6.0; a new API was planned for 7.1); defaults changed (`strict` on, `module: esnext`) and options deprecated in 6.0 became errors — [Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- "Vite 8 ships with Rolldown as its single, unified, Rust-based bundler" (released 12 March 2026); requires Node.js 20.19+ or 22.12+ — [Announcing Vite 8](https://vite.dev/blog/announcing-vite8)
- react-three-fiber's own pitfalls page: "Threejs has a render-loop, it does not work like the DOM does"; avoid `setState` in loops or `useFrame`; "Fast updates are carried out in `useFrame` by mutation"; prefer toggling visibility over mounting/unmounting; "In threejs it is very common to not re-mount at all" — [R3F pitfalls](https://r3f.docs.pmnd.rs/advanced/pitfalls)
- SharedArrayBuffer: "To use shared memory your document must be in a secure context and cross-origin isolated"; test with `crossOriginIsolated`; without isolation the constructor is hidden and `postMessage` of a SharedArrayBuffer throws; shared `WebAssembly.Memory` has the same requirement — [MDN SharedArrayBuffer](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/SharedArrayBuffer)
- `http://localhost` and `http://127.0.0.1` count as secure contexts for WebGPU — [Chrome WebGPU troubleshooting](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips)
- Electron 45 bundles Node.js 24.24.0 — [Electron releases](https://releases.electronjs.org/release?channel=stable); Vitest 5 requires Node ^22.12, ^24 or ≥26 — [npm](https://registry.npmjs.org/vitest)

### Inferences
- **State management — three kinds of state, three homes:**
  1. *Server state* (projects, assets, runs, catalogue): TanStack Query, with cache invalidation driven by the SSE event stream.
  2. *UI/application state* (selection, open panels, active project, simulated time, layer toggles): one Zustand store. Its value here is that the store can be read and subscribed to from non-React code, so the engine can react to state changes without React re-renders. (Zustand's vanilla-store API is from prior knowledge of its docs.)
  3. *Scene/engine state* (camera, LOD, GPU resources, per-frame transforms): inside the engine, never in React state.

  Redux Toolkit and Jotai are both sound, but adding either next to Zustand would be a second answer to the same question.
- **Imperative engine vs react-three-fiber:** Cortexa's renderer needs things that cut across a declarative component tree — floating-origin rebasing, multi-scale scene switching, a custom frame loop with LOD streaming budgets, multiple render passes and worker-fed terrain. Build `packages/engine` as plain TypeScript with zero React imports, exposing a typed command/event API (`engine.setTime()`, `engine.flyTo()`, `engine.on('pick', …)`), and mount it from one React component that owns the `<canvas>`. Benefits: unit-testable without a DOM framework, drivable directly by Playwright through a test hook, portable to OffscreenCanvas/worker, and not coupled to R3F's major-version alignment with React (R3F 9 ↔ React 19; R3F 10 is in beta). R3F stays an option for small, isolated 3D widgets (e.g. an asset thumbnail viewer) if ever useful — not for the core.
- **Workers:** start with ordinary Web Workers and transferable `ArrayBuffer`s for terrain decoding, mesh processing and ephemeris evaluation; this needs no special headers. Still send `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` from the back end from the first commit, so that (a) SharedArrayBuffer/WASM threads can be adopted later without an architectural change and (b) any accidental cross-origin resource fails immediately in development. Proxying all remote data through the back end (section 8) is what makes this painless. (Header values from general knowledge; MDN's page links to them without quoting.)
- **Monorepo:** pnpm workspaces are enough — `apps/desktop` (Electron shell), `apps/web` (React UI), `packages/engine`, `packages/api-client` (generated from OpenAPI), `packages/ui` (shared components). The Python back end is a sibling directory managed by pixi/uv. Use pixi tasks as the cross-language task runner; Turborepo/Nx solve build-graph caching problems this project will not have for a long time.
- **Node version:** pin Node 24.x in the environment to match the Node bundled in Electron 45.
- **TypeScript 7 caution:** 7.x is the default and much faster, but its tooling API story changed in 7.0/7.1; verify that the chosen linter stack works with 7.1 during Phase 0, and keep "fall back to TypeScript 6.0 for lint-only tooling" as a documented escape hatch.
- React itself should stay a thin presentation layer: panels, inspectors, project/mission/experiment management. Nothing scientific or numerical should live in React components.

### Gaps
- Whether typescript-eslint 8.77 fully supports TypeScript 7.1's new API was not verified.
- R3F v10's scope (e.g. WebGPU renderer support) was not researched; the pitfalls page says nothing about WebGPU.
- Routing and UI-component libraries were not evaluated (React Router 8.5.5 and TanStack Router 1.171.0 are both current on npm).
- Three.js WebGPU/WebGL2 renderer status is covered by the rendering research notes, not here.

---

## 12. Testing strategy suited to AI-assisted development

### Takeaway
Make every check runnable headlessly from one command, and make numbers — not pixels — the primary oracle: unit and property tests (Vitest, pytest, Hypothesis), numerical regression tests against referenced values with explicit tolerances, contract tests generated from the OpenAPI schema, migration tests against stored fixture databases, and Playwright end-to-end tests that assert on engine state through a test hook and use tolerant, environment-pinned screenshots only as a secondary check. Headless CI on free runners renders with software GL; WebGPU in headless Linux needs special flags and drivers, so the WebGL2 path is what CI can reliably cover.

### Cited Findings

| Tool | Version (date) | Licence | Role | Source |
|---|---|---|---|---|
| Vitest | 5.1.2 (2026-11-25); 5.0.0 on 2026-09-03 | MIT | TypeScript unit tests | [npm](https://registry.npmjs.org/vitest) |
| pytest | 9.2.0 (2026-10-27) | MIT | Python unit/integration tests | [PyPI](https://pypi.org/pypi/pytest/json) |
| Hypothesis | 6.177.3 (2026-12-22) | MPL-2.0 | Property-based tests | [PyPI](https://pypi.org/pypi/hypothesis/json) |
| pytest-regressions | 3.0.0 (2026-12-15) | MIT | Data/numeric regression files | [PyPI](https://pypi.org/pypi/pytest-regressions/json) |
| Playwright | 1.66.1 (2026-12-17) | Apache-2.0 | End-to-end, screenshots, Electron (experimental) | [npm](https://registry.npmjs.org/@playwright/test) |
| Schemathesis | 4.36.5 (2026-12-22) | MIT | Property-based API testing from OpenAPI | [PyPI](https://pypi.org/pypi/schemathesis/json) |
| openapi-typescript / openapi-fetch | 7.13.0 / 0.17.0 (both 2026-02-11) | MIT | Generated TS types + typed fetch client | [npm](https://registry.npmjs.org/openapi-typescript), [npm](https://registry.npmjs.org/openapi-fetch) |
| @hey-api/openapi-ts | 0.99.0 (2026-06-22) | MIT | Alternative generator (0.x) | [npm](https://registry.npmjs.org/@hey-api/openapi-ts) |
| Orval | 8.55.0 (2026-12-21) | MIT | Alternative generator (with TanStack Query hooks) | [npm](https://registry.npmjs.org/orval) |
| mypy / pyright | 2.5.0 (2026-12-16) / 1.1.414 (2026-09-10) | MIT / MIT | Python type checking | [PyPI](https://pypi.org/pypi/mypy/json), [PyPI](https://pypi.org/pypi/pyright/json) |

- Playwright headless: "Playwright ships a regular Chromium build for headed operations and a separate chromium headless shell for headless mode"; setting `channel: 'chromium'` opts into the new headless mode, which is "the real Chrome browser, and is thus more authentic, reliable, and offers more features" — [Playwright browsers](https://playwright.dev/docs/browsers)
- Playwright visual comparison: `await expect(page).toHaveScreenshot()` writes a baseline on first run; baseline names include browser and platform (e.g. `…-chromium-darwin.png`) because "Screenshots differ between browsers and platforms due to different rendering, fonts and more"; "Browser rendering can vary based on the host OS, version, settings, hardware, power source (battery vs. power adapter), headless mode, and other factors"; options `threshold` (default 0.2) and `maxDiffPixels`; comparison uses pixelmatch; baselines are refreshed with `--update-snapshots` — [Playwright visual comparisons](https://playwright.dev/docs/test-snapshots)
- Headless Chrome disables the GPU by default; Google's guide enables WebGPU on Linux with `--no-sandbox --headless=new --use-angle=vulkan --enable-features=Vulkan --disable-vulkan-surface --enable-unsafe-webgpu`, warns that "Some combinations of flags allow detection of the GPU, but don't allow you to actually use the GPU", and shows that without correct drivers `chrome://gpu` reports "Software only, hardware acceleration unavailable" with a SwiftShader renderer — [Chrome: web AI testing with headless WebGPU](https://developer.chrome.com/blog/supercharge-web-ai-testing)
- Playwright's Electron automation is "**experimental**", supports Electron v32+, and cannot intercept native dialogs (they must be stubbed) — [Playwright Electron API](https://playwright.dev/docs/api/class-electron)
- Alembic's SQLite batch mode rebuilds tables and has documented caveats around foreign keys and unnamed constraints — exactly the kind of behaviour migration tests must cover — [Alembic batch migrations](https://alembic.sqlalchemy.org/en/latest/batch.html)
- CI cost constraint: Linux $0.006/min vs Windows $0.010/min vs macOS $0.062/min within a $12 monthly allowance — [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

### Inferences
- **Why this matters more with an AI developer:** the assistant cannot "look at the screen and judge"; it needs fast, deterministic, machine-readable pass/fail signals, and the owner (a non-programmer) needs the test suite to be the guardian of correctness. Every feature should arrive with a test that would fail if the feature were wrong, and a single command (`pixi run check`) should run lint, type checks, unit, contract, migration and end-to-end tests locally and in CI.
- **Layered plan:**
  1. *Unit and property tests:* pure functions for time systems, unit conversions, coordinate/frame transforms, floating-origin arithmetic, version-graph logic, lock resolution, job state machine. Property tests assert invariants (round trips, monotonicity, conservation).
  2. *Numerical regression tests:* reference values stored as small fixtures **with their provenance** (source, retrieval date, stated accuracy) — e.g. ephemeris positions at fixed epochs from the authoritative source, analytical solutions for the first FEA benchmark, textbook rocket-equation cases — compared with explicit, justified tolerances. A changed tolerance is a reviewable decision, not a quiet edit. These tests are what substantiate "validated calculation" in the prototype.
  3. *Contract tests:* the back end emits `openapi.json`; the TypeScript client is generated from it; CI fails if the committed client differs from a fresh generation or if the front end no longer type-checks. Schemathesis fuzzes the running API against the schema (no 500s, responses conform).
  4. *Database tests:* create-from-scratch equals migrate-from-oldest; upgrade from stored fixture databases representing each released schema with data-preservation assertions; `alembic check` for model/migration drift; immutability triggers actually reject UPDATE/DELETE; backup → restore → integrity round trip.
  5. *Job-supervisor tests* with fake solvers (tiny scripts that succeed, fail, hang, flood output, crash, spawn children) to verify timeout, cancellation, tree-kill and crash-recovery behaviour — the one suite that must run on all three operating systems.
  6. *End-to-end tests (Playwright, Chromium):* drive real user flows (create project → import model → new version → run calculation → reopen and compare). For rendering, expose a test-only hook returning engine state (camera pose, selected body, body positions at the simulated time, loaded tile ids, frame "settled" flag) and assert on those numbers. Add a **deterministic scene mode** (fixed simulated time, fixed camera, fixed canvas size and device-pixel ratio, animations frozen, wait for "settled") for a small number of screenshot comparisons with tolerant thresholds. Generate baselines in the same container image that CI uses, as Playwright advises.
  7. *Shell smoke test:* launch the Electron app, confirm the window loads and the back end is reachable, quit, and assert no orphan process or locked database remains.
- **Rendering-test limits to state plainly:** free CI runners have no GPU, so screenshots there come from software rasterisation; they catch regressions in geometry, layout and gross shading, not GPU-specific defects or performance. WebGPU in headless Linux needs flags plus a working Vulkan driver, so treat the WebGL2 path as the CI-verified baseline and run a scripted GPU smoke test (same Playwright suite, headed, on the owner's machine) before milestones.
- **Scientific-integrity tests:** assert that Level 0/1 outputs are labelled as such in API responses, that every numeric result carries units and a data-class tag, and that a failed solver run is never stored with a physical-failure classification unless the adapter explicitly determined it.
- Prefer generated/typed boundaries over mocks: the more of the system that is checked by types and schemas (TypeScript strict, Pydantic, OpenAPI), the fewer behaviours need hand-written tests.

### Gaps
- No test was run to confirm that Playwright 1.66's bundled Chromium renders WebGL2 via SwiftShader on GitHub-hosted Linux runners, or how long such tests take.
- Whether a software Vulkan implementation (e.g. Lavapipe) gives usable headless WebGPU in CI was not established; Google's article describes only a SwiftShader fallback and a hardware-GPU setup.
- Playwright's `maxDiffPixelRatio` option was not described on the page fetched.
- No source was found with empirical results on testing practices for AI-written code; the strategy is a reasoned design.

---

## 13. Documentation-in-repository practices for a long-running AI-assisted project

### Takeaway
Use MADR 4.0.0 architecture decision records (one immutable file per decision under `docs/decisions/`), with `DECISIONS.md` as the human-readable register/index the owner asked for and an added "revisit triggers" section per decision; keep `PROJECT_STATE.md` as the hand-over document updated at the end of every working session; and add a mechanical guard so that dependency or technology changes cannot merge without a corresponding decision record.

### Cited Findings
- MADR 4.0.0 was released 2024-09-17; it is dual-licensed "MIT OR CC0-1.0" — [MADR](https://adr.github.io/madr/)
- MADR template sections: title; Context and Problem Statement; Decision Drivers (optional); Considered Options; Decision Outcome ("Chosen option: …, because …"); Consequences (optional); Confirmation (optional — how compliance will be verified); Pros and Cons of the Options (optional); More Information (optional); optional metadata including status and date — [MADR](https://adr.github.io/madr/)
- File convention: "NNNN-title-with-dashes.md" in `docs/decisions`; status values "{proposed | rejected | accepted | deprecated | … | superseded by ADR-0123}" — [MADR](https://adr.github.io/madr/)
- The owner's stated intent: a Technical Decision Register recording "every major technology decision, its alternatives, why it was selected, and what might justify changing it", to prevent a later developer model "from casually replacing architectural decisions or introducing unnecessary technologies"; and permanent `PROJECT_STATE.md` and `DECISIONS.md` files — project brief, section A (local file `00_project_brief.md`)
- pre-commit 4.7.0 (2026-10-12, MIT) is available for local hooks — [PyPI](https://pypi.org/pypi/pre-commit/json)

### Inferences
- **Proposed document set:**
  - `CLAUDE.md` (assistant instructions): how to build/run/test, the one-command check, architecture guardrails ("no new runtime dependency, service, language or storage engine without an accepted ADR"; "never write user data into the repository"; "never modify an accepted ADR — supersede it"), definition of done, and pointers to the documents below.
  - `PROJECT_STATE.md`: current phase and milestone, what works (with the commands that prove it), what is in progress, known issues, next three tasks, environment/toolchain versions, date and commit of last update. Rewritten, not appended, so it stays short.
  - `DECISIONS.md`: the register — a table of decision id, title, status, date, one-line rationale and link to the ADR file. Generated or checked by a script so it cannot drift from `docs/decisions/`.
  - `docs/decisions/NNNN-*.md`: MADR records. Add two project-specific sections to the template: **Revisit triggers** (the concrete conditions that would justify reopening the decision, per the owner's requirement) and **Rejected alternatives and why** (always filled in). Use MADR's optional **Confirmation** section to name the test or CI check that enforces the decision (e.g. the import-linter contract, the "data root outside repo" start-up check).
  - `docs/architecture/`: system overview, module map and allowed dependencies, data-root layout, data model and immutability rules, job-directory contract, glossary of domain terms.
  - `docs/conventions.md`: naming, units policy (SI internally, explicit unit types), error taxonomy, logging, test conventions.
  - `docs/runbooks/`: install/update, backup and restore drill, schema migration, data-root relocation, recovery from a lost job.
  - `CHANGELOG.md`: human-readable, per milestone.
- **Mechanical guards:** a CI/pre-commit script that fails when dependency manifests or lockfiles change without a change under `docs/decisions/`; a check that every ADR has a valid status and that `DECISIONS.md` lists them all; a reminder check that `PROJECT_STATE.md` was touched in any pull request that changes source code.
- **Seed the register before coding:** the first ADRs should be exactly the decisions in this note (shell, environment manager, back-end framework, database, asset store, provenance model, job runner, backup tool, front-end state and engine boundary, test strategy), each with its revisit triggers.
- Accepted ADRs are immutable; a change of mind is a new ADR that supersedes the old one. This mirrors the application's own "immutable versions, append-only history" principle and gives a later model the reasoning, not just the outcome.
- The project database remains the store of the owner's engineering universe; these files hold development knowledge only, and contain no personal or project data.

### Gaps
- Changelog and commit-message conventions (e.g. "Keep a Changelog", Conventional Commits) were not fetched today; they are mentioned only as familiar options.
- No empirical source was found on which documentation practices best keep long AI-assisted projects coherent; the proposal follows the owner's stated intent and established ADR practice.
- MADR's page shows two folder suggestions (`docs/decisions` and `decisions/`); `docs/decisions` is chosen here.

---

## 14. Cost analysis

### Takeaway
The whole recommended software stack is free and open source, and GitHub Free covers private hosting plus about 2,000 Linux CI minutes a month. Money is only needed for storage hardware — whose prices are unusually high and volatile in December 2026 because of the NAND shortage — and, optionally, an off-site encrypted backup target at roughly €3–8 per terabyte per month.

### Cited Findings

**Free**
- Every recommended component is under a permissive or public-domain licence: Electron (MIT), React (MIT), TypeScript (Apache-2.0), Vite (MIT), three.js (MIT), Zustand (MIT), TanStack Query (MIT), Playwright (Apache-2.0), Vitest (MIT), pnpm (MIT), FastAPI (MIT), Uvicorn (BSD-3-Clause), Pydantic (MIT), SQLAlchemy (MIT), Alembic (MIT), pytest (MIT), Pooch (BSD-3-Clause), psutil (BSD-3-Clause), pixi (BSD-3-Clause), uv (MIT OR Apache-2.0), restic (BSD-2-Clause), SQLite (public domain) — registry links in sections 1–12
- GitHub Free: unlimited private repositories, $12 of included Actions compute per month, 500 MB artefact storage, 10 GB cache per repository, 10 GiB LFS storage and bandwidth — [GitHub plans](https://docs.github.com/en/get-started/learning-about-github/githubs-plans), [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [LFS billing](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)
- Docker Desktop is free for personal use — [Docker Desktop licence](https://docs.docker.com/subscription/desktop-license/)

**May cost money**
- Optional off-site backup storage (list prices, 2026-12-22): Hetzner Storage Box 1 TB €3.20/month, 5 TB €10.90/month (excl. VAT) — [Hetzner](https://www.hetzner.com/storage/storage-box/); Backblaze B2 $6.95/TB/month with the first 10 GB free — [Backblaze](https://www.backblaze.com/cloud-storage/pricing); Wasabi $7.99/TB/month with a 1 TB minimum charge and 90-day minimum retention — [Wasabi](https://wasabi.com/pricing); Cloudflare R2 $0.0185/GB-month (≈$18.50/TB) with 10 GB free and no egress fees — [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/)
- Storage hardware — indicative, volatile:
  - Buffalo cut prices on 30 external SSD models effective 16 December 2026; a 2 TB external Buffalo SSD was listed at about $224 on Amazon US — [hwbusters](https://hwbusters.com/news/buffalo-ssd-prices-drop-up-to-60-in-japan-a-day-before-micron-says-nand-stays-tight/)
  - In August 2026 a 2 TB Kingston XS1000 portable SSD that listed at $139.99 the previous autumn was selling for $235.99 — [Cult of Mac](https://www.cultofmac.com/news/ssd-price-increases)
  - Seagate's December 2026 European list prices reportedly include the 1 TB Expansion portable HDD at €113.99 (Ireland), €115.99 (Germany), £95.99 (UK) — [tech-insider.org](https://tech-insider.org/hdd-prices-vs-ssd-prices-nand-wafers-fall-20-46-percent-seagate-supply/) (aggregator; treat as indicative)
  - Market context: SSD prices rose sharply through 2026 — [Tom's Hardware](https://www.tomshardware.com/pc-components/ssds/state-of-play-ssd-pricing-one-year-into-the-ai-component-crisis-220-percent-price-increases-are-crippling-the-diy-market); NAND wafer spot prices fell about 20% in the first week of December 2026 while Micron expects supply to stay tight through 2027–2028 — [tech-insider.org](https://tech-insider.org/hdd-prices-vs-ssd-prices-nand-wafers-fall-20-46-percent-seagate-supply/), [hwbusters](https://hwbusters.com/news/buffalo-ssd-prices-drop-up-to-60-in-japan-a-day-before-micron-says-nand-stays-tight/) — sources conflict on direction, so check live prices before buying
- Apple Developer Program, $99 per year — only needed to sign/notarise builds for distribution, which Cortexa does not do — [Tauri macOS signing docs](https://v2.tauri.app/distribute/sign/macos/)
- GitHub Actions overage if CI exceeds the allowance: $0.006/min Linux, $0.010/min Windows, $0.062/min macOS — [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

### Inferences
- Minimum sensible spend: one external drive dedicated to backups. Everything else can remain at zero recurring cost.
- A 1 TB off-site target is likely ample for database, assets and key results for a long time (datasets and caches are excluded from backup), which puts optional cloud backup in the range of a few euros or dollars a month at today's list prices. Wasabi's 1 TB minimum and 90-day retention make it poor value for small repositories; B2's free 10 GB may cover the early months entirely.
- CI can stay within the free allowance if full pipelines run on Linux and Windows/macOS jobs are scheduled sparingly; a spending limit of $0 on the account guarantees no surprise charges.
- No commercial data service, cloud compute, database hosting, code-signing certificate or paid developer tool is required by this architecture. The cost of the AI coding assistant itself is outside this note.

### Gaps
- GitHub Pro's price was not captured.
- No authoritative, dated December 2026 retail price series for 2–4 TB external HDDs/SSDs was found; the figures above are spot observations from news sources.
- Taxes, currency conversion and regional availability were not considered.
- Total local disk requirement (environments + datasets + caches) is unknown until the data and solver notes are combined; no figure is given.
- Commercial scientific-data services are covered (or ruled out) in the data research notes, not here.

---

## 15. Recommended architecture, technologies judged unnecessary, and principal risks

### Takeaway
Build Cortexa as a local web application: a React/TypeScript UI with an isolated imperative 3D engine, served by a single FastAPI modular-monolith process that owns one SQLite database and a content-addressed asset store, runs every heavy task as a supervised subprocess with a job-directory contract, and is wrapped in a thin Electron shell — with one pixi lockfile pinning the entire toolchain. Most of the infrastructure the brief lists as candidates (separate services, brokers, server databases, Git-based asset storage, provenance frameworks, freezing tools, Tauri) is unnecessary for a single-user local system.

### Cited Findings
- Local-first principle: "we treat the copy of the data on your local device — your laptop, tablet, or phone — as the primary copy"; the seven ideals are "No spinners: your work at your fingertips", "Your work is not trapped on one device", "The network is optional", "Seamless collaboration with your colleagues", "The Long Now", "Security and privacy by default", "You retain ultimate ownership and control" (Kleppmann, Wiggins, van Hardenberg, McGranaghan, April 2019) — [Ink & Switch: Local-first software](https://www.inkandswitch.com/essay/local-first/)
- "you shouldn't start a new project with microservices" — [Fowler, Monolith First](https://martinfowler.com/bliki/MonolithFirst.html)
- Engine determinism argument for Electron and the Tauri maintainer's own answer on cross-platform WebGPU — [Why Electron](https://www.electronjs.org/docs/latest/why-electron), [tauri#6381](https://github.com/tauri-apps/tauri/issues/6381)
- Windows incompatibility or broker requirements of the common Python job queues — [RQ](https://python-rq.org/docs/), [Celery FAQ](https://docs.celeryq.dev/en/stable/faq.html), [Dramatiq](https://dramatiq.io/installation.html), [Procrastinate](https://procrastinate.readthedocs.io/en/stable/), [Huey consumer](https://huey.readthedocs.io/en/latest/consumer.html)
- SQLite capabilities and the WAL constraints that shape the operating rules — [wal](https://sqlite.org/wal.html), [backup](https://sqlite.org/backup.html), [limits](https://sqlite.org/limits.html), [json1](https://sqlite.org/json1.html)
- Native solver availability by platform (CalculiX and FreeCAD everywhere; Code_Aster without macOS; OpenFOAM Linux-only) — [calculix](https://api.anaconda.org/package/conda-forge/calculix), [freecad](https://api.anaconda.org/package/conda-forge/freecad), [code-aster](https://api.anaconda.org/package/conda-forge/code-aster), [openfoam](https://api.anaconda.org/package/conda-forge/openfoam)
- Licence and stewardship changes observed today: Nuitka Apache-2.0 → AGPL-3.0 at 4.0 — [PyPI 2.7](https://pypi.org/pypi/nuitka/2.7/json), [PyPI 4.x](https://pypi.org/pypi/nuitka/json); gmsh PyPI licence field GPLv2+ → AGPLv3+ at 5.0.0 — [PyPI 4.15.0](https://pypi.org/pypi/gmsh/4.15.0/json), [PyPI 5.0.0](https://pypi.org/pypi/gmsh/json); DVC moved to lakeFS stewardship — [lakeFS](https://lakefs.io/blog/lakefs-acquires-dvc/); Cloudflare R2 storage price rising to $0.0185/GB-month — [R2 pricing](https://developers.cloudflare.com/r2/pricing/)

### Inferences

**Recommended architecture (all items are recommendations derived from the findings above)**

| Concern | Recommendation | Pinned starting point |
|---|---|---|
| Desktop shell | Thin Electron shell; app must also run in plain Chromium on `http://127.0.0.1` | Electron 45.x |
| Environment/toolchain | pixi with one multi-platform lockfile (Python, Node, pnpm, native solvers, restic); PyPI packages via uv inside pixi; no freezing | pixi 0.87, Python 3.14, Node 24 |
| Launcher/installation | One bootstrap script + desktop shortcut; updates by a scripted pull → locked install → backup → migrate → build | — |
| Back end | One FastAPI process on Uvicorn, single worker, loopback only, per-launch token; modular monolith with import-linter contracts | FastAPI 0.168, Uvicorn 0.58, Pydantic 2.14 |
| Progress/events | One multiplexed SSE stream behind a swappable client interface | FastAPI native SSE |
| Database | SQLite, WAL, single writer, STRICT tables, FTS5, JSON columns; SQLAlchemy + Alembic (batch mode) | SQLite ≥ 3.51.3 (3.55.0 current), SQLAlchemy 2.1, Alembic 1.20 |
| Asset storage | SHA-256 content-addressed files + metadata in SQLite; immutable versions; trigger-enforced append-only history; exact-version references; lock snapshots per experiment | — |
| Provenance | Native immutable experiment records mapped to W3C PROV; optional RO-Crate/PROV export later | `rocrate` 0.17 / `prov` 3.3 (export only) |
| Jobs | In-process supervisor + SQLite job table + one OS subprocess per job + job-directory contract; workers never touch the database | stdlib `subprocess`, psutil 7.2 |
| Solver runtimes | Native conda-forge binaries first; WSL2/container adapter only when a Linux-only solver is scheduled | — |
| Datasets | Catalogue files in the repo, data outside Git; verified downloads as jobs; back-end tile proxy with capped disposable cache | Pooch 1.9 |
| Backup | SQLite online-backup snapshots + restic to an external drive (+ optional encrypted off-site); automated restore drills and blob scrubbing | restic 0.20 |
| Front end | React + TypeScript + Vite; TanStack Query (server state) + Zustand (UI state); imperative Three.js engine package with no React imports; Web Workers; COOP/COEP headers on from day one; pnpm workspaces | React 19.3, TypeScript 7.1, Vite 8.4, three 0.188, pnpm 12 |
| Tests | Vitest, pytest, Hypothesis, numerical reference fixtures, OpenAPI-generated client + Schemathesis, migration fixtures, fake-solver suite, Playwright with engine-state assertions and tolerant screenshots | Vitest 5.1, pytest 9.2, Playwright 1.66 |
| Docs/governance | MADR ADRs + `DECISIONS.md` register with revisit triggers, `PROJECT_STATE.md`, `CLAUDE.md` guardrails, CI check tying dependency changes to ADRs | MADR 4.0.0 |
| Source control/CI | Private GitHub repo on Free; trunk-based with short branches; Linux CI on every change, Windows/macOS weekly; local + CI secret and large-file checks | GitHub Free |

Process picture: **Electron shell → (starts) FastAPI back end → (spawns) worker/solver subprocesses**. The renderer talks only HTTP/SSE to the back end. Exactly one process writes the database. Exactly one boundary (API ↔ worker) is a process boundary, chosen because it buys crash isolation.

How this maps to the local-first ideals: the primary copy is on the owner's disk; the network is needed only for optional dataset downloads and backups; open, documented formats plus export serve "The Long Now"; no accounts or telemetry serve privacy and ownership. The two ideals about multi-device sync and collaboration are explicitly out of scope, which is why no sync engine or CRDT library is needed.

**Technologies judged unnecessary (for the foreseeable phases)**

- *Microservices / separate back-end services* for data, assets and simulation — replaced by modules in one process.
- *Message brokers and task-queue frameworks*: Redis, RabbitMQ, Celery, RQ, Dramatiq, Procrastinate, Huey, APScheduler, cloud queues.
- *Server or embedded-server databases*: PostgreSQL, PGlite, pgserver; *document stores*; DuckDB as a system of record (keep it in mind only for later read-only analytics over result files).
- *Git, Git LFS, git-annex, DataLad, DVC, lakeFS, Oxen* as the storage engine for the owner's designs or datasets (Git stays for source code only).
- *Provenance/workflow frameworks embedded in the app*: AiiDA, MLflow, Sumatra, signac, Snakemake.
- *Tauri / Rust shell, pywebview*; *PyInstaller, Nuitka, PyOxidizer, Briefcase*; installers, code signing, notarisation and auto-update.
- *Docker/Podman/WSL2 as a base requirement* (only as a later adapter for Linux-only solvers); Kubernetes or any orchestration.
- *Authentication/user-account systems*, OAuth, multi-tenant features; GraphQL or gRPC layers; HTTP/2/TLS on localhost.
- *SQLModel* (use SQLAlchemy + Pydantic separately); a second ORM.
- *Redux Toolkit and Jotai* alongside Zustand; *react-three-fiber* in the engine core; Turborepo/Nx; server-side-rendering frameworks; service workers/PWA packaging.
- *CRDT/sync engines* and any cloud-primary storage.
- *WebSocket* until a genuinely bidirectional, high-rate stream exists.
- *A single standalone HTML file* as the product.
- *In-app AI agents* (already excluded by the brief for the initial version).

**Principal risks (with mitigations)**

1. **Unknown host and unknown install path.** The owner's OS/hardware and whether the assistant works on the owner's machine or in a cloud session are undecided; this affects bootstrap, updates and unsigned-build warnings. *Mitigation:* decide before Phase 0; make bootstrap/update scripts first-class, tested artefacts; build on the owner's machine.
2. **GPU/WebGPU variability.** WebGPU on Linux is still a staged rollout and CI has no GPU. *Mitigation:* WebGL2 path as the tested baseline; Electron pins the engine; scripted GPU smoke test on the owner's machine before milestones.
3. **Cross-platform process control.** Killing process trees, no `fork()` on Windows, antivirus interference, no portable hard memory limits. *Mitigation:* the fake-solver test suite on all three OSes; conservative concurrency; honest UI about limits.
4. **Data loss through environment, not code.** Database in a cloud-synced or network folder; old SQLite with the WAL-reset bug; backups never restored. *Mitigation:* start-up checks on data-root location and SQLite version; single-writer rule; automatic verified backups and restore drills visible in the UI.
5. **Evolution of immutable records.** Schemas and JSON payloads will change while history must stay readable. *Mitigation:* `schema_version` on every JSON payload, read-time up-converters, migration fixture tests, never rewriting history in place.
6. **Unbounded storage growth.** Raw solver output, tile caches and never-deleted blobs. *Mitigation:* visible usage accounting, capped disposable caches, explicit logged pruning of raw outputs, datasets relocatable to another drive.
7. **Toolchain churn and pre-1.0 components.** Electron's 8-week majors; pixi, uv, FastAPI, restic and several generators are 0.x; TypeScript 7's tooling API is new. *Mitigation:* exact pins in lockfiles, scheduled upgrade sessions behind the full test suite, documented fallbacks (e.g. TypeScript 6 for lint tooling).
8. **Solver availability gaps.** OpenFOAM is Linux-only and Code_Aster has no macOS build on conda-forge. *Mitigation:* choose the first validated solver from those native on all three OSes; introduce the WSL/container adapter only with an ADR.
9. **Licence drift in dependencies.** Observed today for Nuitka and (per PyPI metadata) gmsh. *Mitigation:* a dependency/licence register checked in CI; pin versions; prefer invoking copyleft tools as separate processes; re-check licences at every upgrade. (For a private, undistributed application the practical exposure is low, but this is not legal advice.)
10. **Architectural drift by the AI developer.** A later model may add technologies or blur module boundaries. *Mitigation:* ADR-gated dependency changes, import-linter contracts, `CLAUDE.md` guardrails, `PROJECT_STATE.md` hand-over discipline.
11. **Local-server exposure.** Any process or web page on the machine can attempt to reach a loopback HTTP API. *Mitigation:* loopback bind, per-launch token, `Host`/`Origin` validation, no CORS allowances.
12. **Connection-limit and transport assumptions.** One HTTP/1.1 origin shared by tiles and events may throttle streaming. *Mitigation:* measure in Phase 1; event transport is swappable to WebSocket; tile requests are batched or prioritised by the engine.

### Gaps
- The recommendation has not been validated by a spike: no environment was solved, no shell was launched and no job was run during this research. A Phase 0 "walking skeleton" (shell → back end → one fake job → SSE → database → backup → restore) on the owner's actual machine should confirm it before feature work starts.
- Owner hardware, operating system, available disk space and internet bandwidth are unknown and bound several choices above.
- Interactions with the rendering, CAD and solver research (e.g. whether a geospatial tile library imposes its own server/caching model, or a CAD kernel requires a long-lived process) may refine the tile-proxy and worker designs.
- Legal interpretation of AGPL/GPL obligations for private, undistributed use was not researched.
