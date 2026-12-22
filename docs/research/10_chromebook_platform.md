# Cortexa on a Chromebook: platform constraints and deployment approach

State as of 22 December 2026. "Cited Findings" were checked against the linked source in this pass; package facts are live PyPI and anaconda.org metadata from that date. "Inferences" are my reasoning. "Gaps" could not be verified. *(excerpt)* marks sources read only as search-result excerpts.

**Recommended shape (inference):** back end (FastAPI, SQLite, OCCT, CalculiX, SPICE) in the Linux environment, installed once by a guided script into a pixi environment; front end in ChromeOS's own Chrome at `http://localhost:<fixed port>`, installed as a PWA; a launcher icon starts the back end. No Electron, browser or Docker inside Linux.

## 1. Linux environment (Crostini): status, architecture, distribution

### Takeaway
The Linux environment remains a supported ChromeOS feature but is in transition: new installs since M147 use "Baguette" (Debian directly in a VM, no container), and Google's Android-based Googlebook OS has a separate, less complete Linux Terminal. The installer must detect its environment, not assume it.

### Cited Findings
- Linux is off by default. It is enabled at Settings > About ChromeOS > Developers and provides "a Debian environment". Work or school devices may block it. — [Google Chromebook Help](https://support.google.com/chromebook/answer/9145439?hl=en)
- Classic architecture: a crosvm virtual machine (`termina`) running LXC containers, stored in the user's encrypted storage alongside browser data. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- Linux processes "do not survive logout" and do not start at login. An ungraceful stop such as power loss can lose data. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- Baguette, "the next generation of architecture for Linux on ChromeOS", removes containers and runs Linux "directly in a virtualized guest". It is the default from M147 (flag `#containerless-crostini`) for new installs only; upgrade instructions for existing installs are still to come. — [Google, Linux on ChromeOS news](https://developers.google.com/chromeos/app-development/develop/news)
- Baguette deprecates UI-based Debian upgrade, UI install of `.deb` apps, multi-container support and Ansible setup. IME support and graphics acceleration are listed as no longer supported: they may work but will not be fixed. — [Google, Linux on ChromeOS news](https://developers.google.com/chromeos/app-development/develop/news)
- Googlebook OS (formerly "Aluminium OS") is Android-based and ships a "Googlebook Linux Terminal Preview": a Debian VM with localhost port forwarding. GUI apps, GPU acceleration and background persistence are "coming", undated. — [Chrome Unboxed, 13 Oct 2026](https://chromeunboxed.com/google-just-revealed-the-future-roadmap-for-googlebooks-linux-terminal/), reporting a Google post I did not read
- Existing Chromebooks keep ChromeOS updates to the end of their support period; some will be offered a Googlebook OS upgrade, list unpublished. *(excerpt)* — [PCWorld, 28 Sep 2026](https://www.pcworld.com/article/3245608/google-will-let-some-chromebooks-upgrade-to-googlebook-os.html)

### Inferences
- Build only on what classic Crostini, Baguette and the Googlebook terminal share: Debian userland, localhost forwarding, browser front end. Avoid `.deb` installs, extra containers and Linux GUI windows.
- The installer should record architecture, `/etc/os-release` and whether it runs in a container.

### Gaps
- The default Debian release is not confirmed by an official source (my recollection: Debian 12 for classic Crostini; Baguette unknown).
- Whether the owner's device runs classic Crostini or Baguette, and its Googlebook OS eligibility, are unknown.

## 2. GPU: inside Linux versus ChromeOS Chrome

### Takeaway
Treat the Linux environment as having no dependable GPU; all 3D rendering belongs in ChromeOS Chrome. WebGPU is on by default only on Chromebooks with Vulkan support, so the WebGL2 fallback is mandatory.

### Cited Findings
- Linux environment: "Hardware acceleration isn't yet supported, including GPU and video decode." — [Google Chromebook Help](https://support.google.com/chromebook/answer/9145439?hl=en)
- Under Baguette, graphics acceleration is no longer supported. — [Google, Linux on ChromeOS news](https://developers.google.com/chromeos/app-development/develop/news)
- Community routes exist: a "Crostini GPU Support" flag (virgl, OpenGL) and experimental Venus (Vulkan) needing hand-built Mesa drivers. — [Chrome Unboxed](https://chromeunboxed.com/how-to-enable-vulkan-crostini/)
- WebGPU shipped by default in Chrome 113 "on ChromeOS devices with Vulkan support". — [Chrome for Developers](https://developer.chrome.com/blog/webgpu-release)
- Chrome's team notes some devices lack modern graphics APIs ("ChromeOS (Vulkan adoption on the rise)") and is only "exploring" a compatibility mode for "ChromeOS with OpenGL ES 3.1". — [Chrome 122](https://developer.chrome.com/blog/new-in-webgpu-122), [Chrome 146](https://developer.chrome.com/blog/new-in-webgpu-146)
- The implementation-status page (edited 2 Oct 2026) lists ChromeOS from 113 with no per-GPU detail. Desktop Linux Chrome is on by default only for Intel Gen12+ (144) and NVIDIA on Wayland (147); other GPUs need flags. — [gpuweb wiki](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- WebGPU requires a secure context; a blocklisted GPU shows in `chrome://gpu`. — [Chrome for Developers](https://developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips)

### Inferences
- The proposed conclusion holds. Chrome or Electron inside Linux would sit on an unsupported virtual GPU that desktop-Linux Chrome does not enable for WebGPU, whereas ChromeOS Chrome uses the real GPU.
- Server-side rendering in Linux (pyvista/vtk off-screen) would be software rendering. Send geometry to the browser; keep server rendering to thumbnails.
- Whether an ARM or older Intel Chromebook gets WebGPU depends on that board's Vulkan support. Detect at run time and fall back to WebGL2.

### Gaps
- No per-chipset WebGPU list for ARM Chromebooks was found. WebGL2 availability was not separately sourced; confirm with `chrome://gpu`.

## 3. Networking and secure contexts

### Takeaway
A server listening on localhost in Linux is reachable from ChromeOS Chrome at `http://localhost:PORT` with no setup. `localhost` is a secure context, so WebGPU and SharedArrayBuffer work without TLS; `penguin.linux.test` does not qualify.

### Cited Findings
- "ChromeOS will forward ports from localhost into Crostini." All listening ports are tunnelled except those below 1024, 2222 and 5355; tunnelled ports accept traffic only from the ChromeOS browser user. — [ChromiumOS port forwarding](https://www.chromium.org/chromium-os/developer-library/reference/security/port-forwarding/)
- The `chunnel` service "tunnels traffic for servers that listen on `localhost`", because "`localhost` is allowed as a secure origin in Chrome". — [vm_tools README](https://chromium.googlesource.com/chromiumos/platform2/+/HEAD/vm_tools/README.md)
- Google's guidance: start the server in Linux and open `localhost:PORT` in Chrome; `penguin.linux.test` is "a fallback". — [Google, web development on ChromeOS](https://developers.google.com/chromeos/app-development/develop/web-environment)
- `http://localhost` is a secure context; trustworthy origins include `127.0.0.0/8`, `::1`, `localhost` and `*.localhost`. Plain `http://example.com` is not. — [MDN](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts)
- SharedArrayBuffer needs a secure context plus cross-origin isolation. — [MDN](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/SharedArrayBuffer)

### Inferences
- `http://penguin.linux.test` is plain HTTP on a non-localhost name, hence not a secure context. Use `localhost` only.
- Browser storage and the installed PWA are bound to the exact origin, port included. Fix one port above 1024 permanently (not 2222 or 5355) and fail clearly if it is taken.
- Cross-origin isolation requires COOP and COEP headers from the back end, after which tiles and textures must be same-origin. Proxy and cache remote tiles through the back end.
- Bind to loopback and leave ChromeOS's port-forwarding setting off, so nothing is exposed to the network.
- The PWA can open while the back end is stopped. Cache the app shell in a service worker and show "start Cortexa from the launcher".

### Gaps
- Forwarding is documented for the classic container; confirm it under Baguette on the device.
- Service-worker secure-context rules were not separately fetched (standard behaviour).

## 4. Storage

### Takeaway
The Linux disk, browser storage and ChromeOS files share one internal drive. Keep authoritative data on the Linux disk, use shared and removable folders for import, export and backup, and cap every cache.

### Cited Findings
- Linux data sits in the same per-user encrypted storage as browser data. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- Folders are shared via right-click > "Share with Linux" and appear under `/mnt/chromeos`; shares are managed under Settings > Developers > Linux development environment > Manage shared folders. — [chromeos.dev Linux setup](https://chromeos.dev/en/linux/setup)
- Shared paths, including Downloads, Google Drive and removable media, reach the VM through a 9P file server, not a native disk. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- A VM disk image can live on an SD card or USB stick, but only through `crosh` commands (`vmc create-extra-disk`, `vmc start termina --extra-disk`). — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- Chrome allows all sites up to 80% of the disk and one origin up to 60%. Storage is "best effort" by default and evicted least-recently-used first; persistence must be requested. — [web.dev](https://web.dev/articles/storage-for-the-web)
- Chromebook Plus devices have at least 128 GB. — [Google Chromebook Help](https://support.google.com/chromebook/answer/14128000?hl=en)

### Inferences
- On a 64 GB device the app must budget explicitly: show disk use, cap the tile cache, evict oldest first.
- Keep SQLite, CAD files and SPICE kernels on the Linux disk. A 9P share is a poor home for a live SQLite database (its locking and memory-mapping behaviour is undocumented), and removable drives can vanish mid-write. Only re-downloadable bulk (tile packs, large kernels) belongs on a shared external folder.
- Prefer a server-side tile cache on the Linux disk (backed up, movable) to the Cache API or OPFS, which Chrome may evict. Browser storage is a disposable second level.

### Gaps
- Linux disk sizing and resizing were not verified. My recollection, unconfirmed: a "Disk size" control in the Linux settings.
- Shared-folder performance and exact mount paths for Drive and removable media were not verified.
- No official minimum storage for non-Plus Chromebooks was found.

## 5. Memory and CPU

### Takeaway
Only the Chromebook Plus floor is published: 8 GB RAM with a 12th-gen Core i3 or Ryzen 3 class processor. I found no published figure for the Linux VM's memory share and no solver or CAD benchmarks on Chromebooks, so none are given.

### Cited Findings
- Chromebook Plus minimum: "Intel Core i3 12th Generation or above, or AMD Ryzen 3 5000 series or above", 8 GB RAM or more, 128 GB storage or more. The page lists no ARM processor. — [Google Chromebook Help](https://support.google.com/chromebook/answer/14128000?hl=en)
- The Baguette announcement mentions the ability to mount swap files. — [Google, Linux on ChromeOS news](https://developers.google.com/chromeos/app-development/develop/news)
- There is no built-in emulation of another CPU architecture. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)

### Inferences
- On a 4 GB device, ChromeOS, a 3D scene in Chrome and the Linux VM share that memory. Small linear-static models and simple CAD are plausible; large meshes are not. This is qualitative judgement, not measurement.
- The back end should estimate problem size before solving, warn or refuse above a threshold calibrated on the actual device, and run one solve at a time.
- Run CAD and FE work in separate worker processes so an out-of-memory kill cannot take down the API server or corrupt SQLite.

### Gaps
- The Linux VM's memory share and non-Plus hardware minimums are unverified.
- Conflict: third-party launch coverage, seen only in search excerpts and not pinned to one page, gives the AMD floor as Ryzen 3 7000 series.

## 6. CPU architecture and package availability on Linux aarch64

### Takeaway
Every component has a Linux aarch64 build except tudatpy. On aarch64, gmsh and CalculiX come only from conda-forge, which is the main argument for pixi.

### Cited Findings
- To identify the CPU: open `chrome://settings/help/details` and match the board name to the public device list, or run `uname -m` in crosh (`x86_64` or `aarch64`). — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)

| Component | x86_64 | aarch64 | Source |
|---|---|---|---|
| numpy 2.5.5, scipy 1.18.1 | wheel | wheel | [PyPI](https://pypi.org/pypi/scipy/json) |
| spiceypy 8.4.0 | wheel | wheel | [PyPI](https://pypi.org/pypi/spiceypy/json) |
| fastapi, uvicorn, pyvista | pure Python | pure Python | [PyPI](https://pypi.org/pypi/pyvista/json) |
| vtk 9.7.3 | wheel | wheel | [PyPI](https://pypi.org/pypi/vtk/json) |
| build123d 0.15.0 | pure Python | pure Python | [PyPI](https://pypi.org/pypi/build123d/json) |
| nanocct 8.0.2.2 (build123d's OCCT binding) | abi3 wheel | abi3 wheel | [PyPI](https://pypi.org/pypi/nanocct/json) |
| cadquery-ocp 8.0.1.1.0 (and `-novtk`) | wheel | wheel | [PyPI](https://pypi.org/pypi/cadquery-ocp/json) |
| gmsh | PyPI 5.0.0 wheel | **no PyPI wheel**; conda-forge 4.15.2 | [PyPI](https://pypi.org/pypi/gmsh/json), [conda-forge](https://anaconda.org/conda-forge/gmsh) |
| CalculiX `ccx` 2.24 | conda-forge | conda-forge | [conda-forge](https://anaconda.org/conda-forge/calculix) |
| tudatpy 1.1.0 | tudat-team channel | **none** | [tudat-team](https://anaconda.org/tudat-team/tudatpy) |

- build123d 0.15.0 (18 Dec 2026) requires Python 3.12 or later and `nanocct>=8.0.2.1,<8.1`, not cadquery-ocp. On aarch64 it selects `py-lib3mf`, which has aarch64 wheels. — [PyPI](https://pypi.org/pypi/build123d/json)
- cadquery-ocp wheels cover Python 3.11 to 3.14. — [PyPI](https://pypi.org/pypi/cadquery-ocp/json)
- tudatpy is absent from PyPI and conda-forge; the tudat-team channel publishes linux-64, osx-64, osx-arm64 and win-64 only. — [anaconda.org](https://anaconda.org/tudat-team/tudatpy)
- conda-forge's build123d is 0.9.1 (May 2026), far behind PyPI. — [conda-forge](https://anaconda.org/conda-forge/build123d)

### Inferences
- On ARM, tudatpy needs a source build (feasibility unverified) or must be optional. Keep spiceypy as the baseline and tudatpy as an x86_64-only extra.
- gmsh differs by a major version between PyPI and conda-forge. Use one source on both architectures.
- Python 3.12 to 3.14 is the common window. build123d's switch to nanocct is days old, so pin versions.

### Gaps
- Availability is from package metadata only; nothing was installed or run on an ARM Chromebook.

## 7. Environment management and one-click launch

### Takeaway
Use pixi with one lockfile for linux-64 and linux-aarch64, skip Docker, and launch from a launcher icon that starts the back end, with a PWA as the window.

### Cited Findings
- pixi 0.87.0 and uv 0.14.0 are published for linux-64 and linux-aarch64. — [conda-forge pixi](https://anaconda.org/conda-forge/pixi), [conda-forge uv](https://anaconda.org/conda-forge/uv)
- Installed Linux applications "show up in the launcher, and choosing one will start up your Linux container again". — [chromeos.dev Linux setup](https://chromeos.dev/en/linux/setup)
- The in-guest `garcon` daemon handles application launching and passes URL-open requests out to ChromeOS. — [vm_tools README](https://chromium.googlesource.com/chromiumos/platform2/+/HEAD/vm_tools/README.md), [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)
- Classic Crostini's VM runs only LXC directly, so Docker must be installed inside the container. Baguette lists running your own containers (Docker, Podman) as a benefit. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/), [Google news](https://developers.google.com/chromeos/app-development/develop/news)
- Conflict: chromeos.dev still describes double-click `.deb` installs, which the Baguette announcement lists as deprecated. — [chromeos.dev Linux setup](https://chromeos.dev/en/linux/setup)

### Inferences
- pixi fits because the stack is split: `ccx`, gmsh and OCCT from conda-forge, current build123d from PyPI. uv alone cannot supply `ccx` or aarch64 gmsh.
- Docker adds disk, memory and a second layer to debug; it is unnecessary here.
- One-time install: the owner pastes one line into the Terminal. The script installs pixi, builds the environment from the lockfile, writes a `.desktop` entry and icon, and runs a self-test (import OCCT, solve a tiny CalculiX deck, load a SPICE kernel).
- Daily use: the launcher icon runs a start script (start the server if needed, wait for health, open the URL). The owner installs the page once as a PWA.
- The assistant's cloud container is x86_64, so an ARM install is first genuinely tested on the Chromebook; the self-test matters most there.

### Gaps
- Untested: whether a windowless `.desktop` entry launches cleanly from the ChromeOS launcher, and which command reliably opens ChromeOS Chrome from Linux.

## 8. Backup

### Takeaway
ChromeOS has a built-in whole-environment backup, but it is manual, large and architecture-bound. Cortexa needs its own small data backup to a shared folder.

### Cited Findings
- Settings > Advanced > Developers > Linux > Back up and restore saves a `.tini` file to a chosen Files location. Restoring deletes current Linux apps and data. — [Google Chromebook Help](https://support.google.com/chromebook/answer/9592813?hl=en)
- It "uses a lot of disk space" and restores only on the same CPU architecture; otherwise rename `.tini` to `.tar.gz` and copy files out. — [Google Chromebook Help](https://support.google.com/chromebook/answer/9592813?hl=en)
- `vmc export` in crosh writes the whole VM image to Downloads or removable storage. — [ChromiumOS containers FAQ](https://www.chromium.org/chromium-os/developer-library/guides/containers/containers-and-vms/)

### Inferences
- Keep data (SQLite, projects, settings) in one directory apart from the environment, which is reproducible from the lockfile.
- Provide a "Back up now" button that writes a consistent SQLite snapshot plus project files as one archive into a ChromeOS-shared folder (Google Drive or USB), and shows the last backup date.
- Reserve the `.tini` backup for before OS-level changes; on a 64 GB device it may not fit.

### Gaps
- No scheduled Linux backup is documented. Large-file behaviour in a shared Drive folder was not verified.

## 9. Alternatives

### Takeaway
Replacing ChromeOS is possible only on Intel and AMD models and suits a non-programmer poorly. Optional remote solving and, below Chromebook Plus class, a hardware upgrade are the honest options.

### Cited Findings
- MrChromebox firmware supports Intel and AMD x86_64 Chromebooks only; ARM is excluded. UEFI Full ROM requires disabling hardware write protection; RW_LEGACY does not. *(excerpt)* — [supported devices](https://docs.mrchromebox.tech/docs/supported-devices.html), [firmware types](https://docs.mrchromebox.tech/docs/firmware/types.html)

### Inferences
- Reflashing means opening the device, losing verified boot and automatic updates, and risking driver gaps. Not recommended for this owner.
- Remote solving: make the solver a job queue with a pluggable runner. By default it runs `ccx` locally; an optional runner sends only the input deck to a machine the owner controls and fetches results. Projects and database stay on the Chromebook.
- Recommend an upgrade when the device has 4 GB RAM, lacks WebGPU and renders WebGL2 poorly, has 64 GB or less alongside large tile caches, or is ARM while tudatpy is required. The sensible floor is x86_64 Chromebook Plus class (8 GB, 128 GB).
- A Googlebook is not yet a safe target: its Linux GUI and GPU support are still "coming".

### Gaps
- No performance measurements exist for this stack on any Chromebook; calibrate limits on the actual device.
