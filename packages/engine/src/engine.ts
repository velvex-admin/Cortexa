/** The picture of the three worlds: everything the interface asks for goes through this class. */

import * as THREE from "three";
import { AIRS, Air, GAINS, LIGHTS, TINTS, sunlight } from "./air";
import { BANK, Model, Models, Site, Standing, Structure, ghost, thin } from "./builds";
import { Ephemeris, Window, unpack } from "./ephemeris";
import { CINEMA, FAR, Finish, NEAR, QUALITIES, Quality, affords } from "./finish";
import { Craft, Fleet } from "./fleet";
import { CALM, PadSite, Work, clearSide } from "./pads";
import { FlightNow, FlightPlayer, FlightShow, UNCUT } from "./flights";
import { columns } from "./tiling";
import { Shape, between, eastNorthUp, locate, normal, offset, place } from "./geo";
import { Globe, Lens, Surface } from "./globe";
import { GROUND, Pace, SHARP_ENOUGH, STEPS } from "./pace";
import { wall } from "./wall";
import { Route, type RouteShow } from "./route";
import { Skins } from "./skins";
import { Surround } from "./surround";
import { Anchor, Litter, Road, Yard } from "./litter";
import { FACES, SoilMaps, soilOf, stack } from "./soils";
import { LabelKind, Labels, Mark } from "./labels";
import { DEG, Q4, V3, add, clamp, conj, cross, dot, len, lerp, mul, rotate, smooth, sub, unit, wrap180 } from "./math";
import { makeNoise } from "./noise";
import { Dots, OrbitPath, Sky, orbitTrack } from "./sky";
import { HomeTrack } from "./homing";
import { Outline, Ring } from "./outline";
import { Blast, Heard, Speaker, Way, boom, hear } from "./sound";
import { Clock, Held, daylight, towards } from "./standing";
import { TileLoader } from "./tiles";
import { Pose, View } from "./view";

export interface World {
  id: string;
  /** First and last moment (TDB seconds) at which its position is known. */
  coverage_et?: [number, number] | null;
  name: string;
  parent: string | null;
  class: string;
  radii: V3;
  solid: boolean;
  gm: number;
  orbit_radius: number;
  orbit_period: number;
  day: number;
  surface: { color?: { max_level: number; near?: { box: [number, number, number, number]; level: number }[] }; night?: { max_level: number }; clouds?: unknown };
  height_levels: number;
  height_near?: { box: [number, number, number, number]; level: number }[];
}

export interface Place {
  id: number;
  name: string;
  kind: string;
  lat: number;
  lon: number;
  size_km: number | null;
  rank: number;
}

export interface Tap {
  /** A structure or label the owner touched. */
  structure?: string;
  site?: string;
  /** An entry of the register of the real industry. */
  industry?: string;
  place?: number;
  world?: string;
  craft?: string;
  ground?: { body: string; lat: number; lon: number; height: number };
}

export interface RealPlace extends Site {
  /** The higher, the sooner its name is shown when room is short. */
  weight: number;
  pads: { id: string; name: string; lat: number; lon: number; stand?: number; works?: Work[] }[];
}

export interface Placing {
  site: Site;
  east: number;
  north: number;
  heading: number;
  lift: number;
  slope: number;
  ok: boolean;
  set: boolean;
}

export interface Status {
  fps: number;
  time: number;
  waiting: boolean; // positions are still being fetched
  body: string;
  lat: number;
  lon: number;
  ground: number;
  range: number;
  above: number;
  heading: number;
  tilt: number;
  tiles: number;
  loading: number;
  pictureLevel: number;
  /** Place in the list of layers when the picture was taken from an aircraft, else -1. */
  picturePhoto: number;
  sharp: boolean;
  drawnDetail: boolean;
  enlarged: boolean;
  sunHeight: number;
  /** Local solar time at the place looked at, 0 to 24. */
  hour: number;
  night: boolean; // the night button on Earth
  free: boolean; // a flight or journey is shown on its own, continuing time
  walking: boolean;
  flight: FlightNow | null;
  /** What is heard where the camera stands, while a flight is shown. */
  heard: Heard | null;
  following: boolean;
  missing: string | null; // why the focused world cannot be placed at this date
}

export interface Options {
  canvas: HTMLCanvasElement;
  labels: HTMLElement;
  api: string; // where the back end answers, e.g. "/api"
  sky: string; // where the star files are
  held: Held; // the day that stands still
  quality?: Quality["id"];
  /** Where the pace settled the last time. */
  pace?: number;
}

type Cloud = { day: string; exact: boolean; texture: THREE.Texture };

interface Pass { n: number; show: boolean; now: number; sharp: number; part: "all" | "sun" | "sky"; jitter: [number, number]; disc: [number, number]; patch: [number, number]; lens: [number, number]; seed: number }
const LITTER = { low: 0.3, medium: 1, high: 2, full: 4 };
const SKIN = { low: 512, medium: 1024, high: 2048, full: 2048 };

export class Engine {
  readonly renderer: THREE.WebGLRenderer;
  readonly view: View;
  readonly clock: Clock;
  readonly ephemeris: Ephemeris;
  readonly loader: TileLoader;
  readonly skins: Skins;
  readonly models: Models;
  private scene = new THREE.Scene();
  private camera: THREE.PerspectiveCamera;
  private finish: Finish;
  private quality: Quality;
  private sky: Sky;
  private dots = new Dots(140);
  private pieces = new Dots(1600); // fragments of a break-up
  private labels: Labels;
  private noise = makeNoise();
  private worlds = new Map<string, World>();
  private shapes = new Map<string, Shape>();
  private globes = new Map<string, Globe>();
  private window: Window | null = null;
  private et = 0;
  private lastGood = new Map<string, { p: V3; q: Q4 }>();
  private orbits = new Map<string, OrbitPath | "asked" | "none">();
  private sites: Site[] = [];
  private structures: Structure[] = [];
  private standing = new Map<string, Standing>();
  private light = new THREE.DirectionalLight(0xffffff, 3);
  private fill = new THREE.HemisphereLight(0x88aaff, 0x554433, 0.2);
  private placing: { state: Placing; ghost: Standing; model: Model; material: THREE.MeshBasicMaterial; width: number; maxSlope: number; hide: string | null } | null = null;
  private player: FlightPlayer | null = null;
  private route: Route | null = null;
  private fleet!: Fleet;
  private tallSeen = 0; // how long what flies looked to the camera, so that it can come closer when little is left
  private names: { key: string; body: string; list: Place[]; at: number } = { key: "", body: "", list: [], at: 0 };
  private pin: { body: string; lat: number; lon: number } | null = null;
  private cloud: Cloud | null = null;
  private cloudAsked = "";
  private dirty = 3;
  private smoothFrame = 16;
  private readonly moved: number[] = []; // milliseconds of the pictures drawn while the hand moves the view, the latest of them
  private movedCount = 0;
  private lastFrame = performance.now();
  private raf = 0;
  private status: Status | null = null;
  private statusAt = 0;
  private enlargedNow = false;
  private exposure = 1;
  private anchor: { body: string; lat: number; lon: number; p: V3 } | null = null;
  private stopped = false;
  settings = { orbits: true, labels: true, clouds: true, detail: true, enlarge: true, autoQuality: true, refine: true, nightside: true, industry: true };

  onTap: (t: Tap) => void = () => {};
  onStatus: (s: Status) => void = () => {};
  onPlacing: (p: Placing) => void = () => {};
  onClouds: (c: { day: string; exact: boolean } | null) => void = () => {};
  onProblem: (message: string) => void = () => {};
  /** What lies on the picture, in page pixels: x, y, width, height. */
  set covers(f: () => [number, number, number, number][]) {
    this.labels.covers = f;
  }

  /** The computer took the drawing context away. This engine is done; another can take its place, with nothing else lost. */
  onLost: () => void = () => {};
  /** Set while another full-screen view covers this one. */
  private hidden = false;
  get covered(): boolean { return this.hidden; }
  set covered(on: boolean) {
    this.hidden = on;
    if (on) this.speaker.hush(); // at once: while a careful picture is drawn no frame would do it
  }

  constructor(private o: Options) {
    const canvas = o.canvas;
    this.quality = QUALITIES[o.quality ?? "medium"];
    this.pace = new Pace(o.pace ?? 1);
    const trial = document.createElement("canvas").getContext("webgl2");
    const reversed = !!trial?.getExtension("EXT_clip_control") && !location.search.includes("logdepth");
    trial?.getExtension("WEBGL_lose_context")?.loseContext();
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, depth: false, powerPreference: "high-performance", ...(reversed ? { reversedDepthBuffer: true } : { logarithmicDepthBuffer: true }) });
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // the last pass does its own conversion
    this.renderer.autoClear = false;
    this.renderer.localClippingEnabled = true;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.info.autoReset = false;
    this.camera = new THREE.PerspectiveCamera(42, 1, NEAR, FAR);
    this.camera.matrixAutoUpdate = false;
    this.scene.matrixAutoUpdate = false;
    this.finish = new Finish(this.renderer, this.quality, this.noise);
    const wake = (): void => this.wake();
    this.skins = new Skins(o.api, this.noise);
    this.skins.onArrive = wake;
    this.skins.size = SKIN[this.quality.id];
    this.models = new Models(this.skins);
    this.fleet = new Fleet(this.scene, this.models, this.o.api, (b) => this.shapes.get(b), wake, (b, lat, lon) => this.globes.get(b)?.standAt(lat, lon) ?? null);
    void this.skins.dress(BANK);
    this.litter = new Litter(this.skins);
    this.litter.amount = LITTER[this.quality.id];
    this.sky = new Sky(o.sky, this.noise, wake);
    this.scene.add(this.sky.scene, this.dots.points, this.pieces.points, this.light, this.light.target, this.fill);
    this.light.shadow.bias = -0.0004;
    this.light.shadow.normalBias = 0.25;
    this.light.shadow.mapSize.setScalar(Math.min(this.quality.shadow, this.renderer.capabilities.maxTextureSize));
    this.renderer.shadowMap.autoUpdate = false;
    this.surround = new Surround(this.renderer);
    this.loader = new TileLoader(o.api);
    // coarser pieces fetched only as a safety net change nothing on the screen
    this.loader.onArrive = () => {
      if (!this.globes.get(this.view.pose.body)?.settled) this.wake();
    };
    this.clock = new Clock(o.held);
    this.et = this.clock.now;
    this.ephemeris = new Ephemeris(async (a, b) => {
      const r = await fetch(`${o.api}/ephemeris?start=${a}&end=${b}`);
      if (!r.ok) throw new Error(((await r.json()) as { message?: string }).message ?? "The positions could not be read.");
      const data = await r.arrayBuffer();
      this.wake();
      return data;
    });
    this.ephemeris.onError = (m) => this.onProblem(m);
    this.labels = new Labels(o.labels);
    this.labels.onPick = (id, kind) => this.tapLabel(id, kind);
    this.view = new View(
      {
        shape: (b) => this.shapes.get(b) ?? { id: b, a: 1e6, b: 1e6 },
        centre: (b) => this.centre(b),
        turn: (b) => this.turnOf(b),
        ground: (b, lat, lon) => this.globes.get(b)?.heightAt(lat, lon) ?? 0,
        face: (b) => this.face(b),
      },
      canvas,
      o.labels,
    );
    this.view.onChange = wake;
    this.listen(canvas);
    canvas.addEventListener("webglcontextlost", () => {
      if (this.stopped) return;
      this.stopped = true;
      cancelAnimationFrame(this.raf);
      this.onLost();
    });
  }

  // -- setting up ---------------------------------------------------------------------------------

  setWorlds(list: World[]): void {
    for (const w of list) {
      const known = this.worlds.get(w.id);
      if (known && JSON.stringify([known.height_levels, known.height_near, known.surface.color?.near]) !== JSON.stringify([w.height_levels, w.height_near, w.surface.color?.near])) {
        const g = this.globes.get(w.id); // finer ground has come, or gone: cut it anew
        g?.group.removeFromParent();
        g?.free();
        this.globes.delete(w.id);
      }
      this.worlds.set(w.id, w);
      this.shapes.set(w.id, { id: w.id, a: w.radii[0], b: w.radii[2] });
    }
    const known = list.flatMap((w) => (w.coverage_et ? [w.coverage_et] : []));
    if (known.length) this.ephemeris.limits = [Math.max(...known.map((k) => k[0])), Math.min(...known.map((k) => k[1]))];
    this.wake();
  }

  start(): void {
    document.addEventListener("visibilitychange", this.unseen);
    this.stopped = false;
    const loop = (): void => {
      if (this.stopped) return;
      this.raf = requestAnimationFrame(loop);
      this.tick();
    };
    this.raf = requestAnimationFrame(loop);
  }

  stop(): void {
    this.stopped = true;
    cancelAnimationFrame(this.raf);
    document.removeEventListener("visibilitychange", this.unseen);
    this.speaker.free();
    for (const g of this.globes.values()) g.free();
    this.finish.dispose();
    this.labels.clear();
    this.renderer.dispose();
  }

  /** Fragments of a break-up, as points round the Earth; null: none. Three numbers each, metres along its axes. */
  shards(points: ArrayLike<number> | null): void {
    this.fleet.shards = points ? new Float32Array(points) : null;
    this.wake();
  }

  private rings: Outline[] = [];
  /** Outlines on the Earth, such as closed sea and air; null: none. The camera goes to where all of them are seen. */
  outlines(list: Ring[] | null): void {
    for (const r of this.rings) r.free();
    const shape = this.shapes.get("earth");
    this.rings = list && shape ? list.map((r) => new Outline(r, shape)) : [];
    for (const r of this.rings) this.scene.add(r.mesh);
    if (list?.length && shape) {
      const at = list.flatMap((r) => r.lat.map((lat, i) => place(shape, lat, r.lon[i]!, 0)));
      const middle = unit(at.reduce((s, p) => add(s, p), [0, 0, 0] as V3));
      const far = Math.max(...at.map((p) => len(sub(p, mul(middle, shape.a)))));
      this.view.follow = null;
      void this.view.go({ body: "earth", lat: Math.asin(middle[2]) * 57.29578, lon: Math.atan2(middle[1], middle[0]) * 57.29578, range: Math.max(far * 3.2, 60e3), tilt: 0, heading: 0 });
    }
    this.wake();
  }

  wake(frames = 3): void {
    this.dirty = Math.max(this.dirty, frames);
  }

  setQuality(id: Quality["id"]): void {
    if (this.quality.id === id) return;
    this.quality = QUALITIES[id];
    this.finish.dispose();
    this.finish = new Finish(this.renderer, this.quality, this.noise);
    this.pace = new Pace(id === "full" || id === "high" ? 0 : 1);
    this.skins.size = SKIN[id];
    this.litter.amount = LITTER[id];
    this.light.shadow.mapSize.setScalar(Math.min(this.quality.shadow, this.renderer.capabilities.maxTextureSize));
    this.light.shadow.map?.dispose();
    this.light.shadow.map = null;
    for (const g of this.globes.values()) g.free();
    this.globes.clear();
    this.resized = "";
    this.wake();
  }

  get qualityId(): Quality["id"] {
    return this.quality.id;
  }

  /** What this computer can draw smoothly: the present view is drawn a few times, each time waiting until the graphics chip is done. */
  weigh(): { id: Quality["id"]; ms: number; chip: string } {
    const gl = this.renderer.getContext();
    const one = new Uint8Array(4);
    const times: number[] = [];
    const was = this.full;
    this.full = true; // as a picture at rest is drawn, with nothing left out
    const until = performance.now() + 1500;
    for (let i = 0; i < 7 && (i < 2 || performance.now() < until); i++) {
      const t = performance.now();
      this.paint(t);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one);
      times.push(performance.now() - t);
    }
    this.full = was;
    this.wake();
    times.sort((a, b) => a - b);
    const ms = times[times.length >> 1]!;
    return { id: affords(ms, this.quality.id, window.devicePixelRatio || 1), ms: +ms.toFixed(1), chip: this.chip };
  }

  /** The graphics chip, as the browser names it. */
  get chip(): string {
    const gl = this.renderer.getContext();
    const names = gl.getExtension("WEBGL_debug_renderer_info");
    return String(names ? gl.getParameter(names.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));
  }

  /** Places of the real industry, with the launch pads of each. */
  setReal(places: RealPlace[]): void {
    this.real = places;
    this.padsHere = places.filter((p) => p.body === "earth").flatMap((p) => p.pads.filter((x) => x.works?.length).map((x) => ({ key: `${p.id}/${x.id}`, lat: x.lat, lon: x.lon, stand: x.stand ?? 0, name: x.name, works: x.works! })));
    for (const s of this.padSites.values()) s.site.free();
    this.padSites.clear();
    this.seatFlight();
    this.wake();
  }

  private real: RealPlace[] = [];
  private padsHere: { key: string; lat: number; lon: number; stand: number; name: string; works: Work[] }[] = [];
  /** What stands on the launch pads near the camera. */
  private padSites = new Map<string, { site: PadSite; local: V3; key: string; ready: boolean }>();

  /** The rocket of a flight stands on the deck of its real pad. Flights calculated before a pad was measured anew are drawn some metres aside, and only near the ground. */
  private seatFlight(): void {
    const p = this.player;
    const first = p?.show.file.stretches[0];
    const s = this.shapes.get("earth");
    if (!p || !first || !s || first.world !== "earth" || first.kind !== "climb") return;
    const at = first.path[0]!;
    const q = locate(s, at);
    const near = this.padsHere.map((x) => ({ x, d: len(sub(place(s, x.lat, x.lon, q.height), at)) })).sort((a, b) => a.d - b.d)[0];
    p.seat = near && near.d < 60 ? { key: near.x.key, move: sub(place(s, near.x.lat, near.x.lon, q.height + near.x.stand), at) } : null;
  }

  /** Builds, places and moves the towers of the pads near the camera. Says whether any is seen. */
  private paintPads(focus: string, g: Globe | undefined, turn: THREE.Matrix4, at: V3, focal: number): boolean {
    const v = this.view;
    let any = false;
    const near = g && focus === "earth" && this.settings.industry !== false
      ? this.padsHere.map((x) => ({ x, d: len(sub(place(g.shape, x.lat, x.lon, 0), v.local)) })).filter((x) => x.d < 14e3).sort((a, b) => a.d - b.d).slice(0, 6) : [];
    for (const [k, s] of this.padSites)
      if (!near.some((n) => n.x.key === k)) {
        s.site.free();
        this.padSites.delete(k);
        this.casters++;
      }
    for (const { x, d } of near) {
      let s = this.padSites.get(x.key);
      if (!s) {
        s = { site: new PadSite({ id: x.key, ...x }, (m) => this.skins.copy(m)), local: [0, 0, 0], key: "", ready: false };
        this.padSites.set(x.key, s);
        const mine = s;
        this.dressing++;
        void this.prepare(mine.site.group).catch(() => {}).finally(() => {
          mine.ready = true;
          this.dressing--;
          this.casters++;
          this.wake();
        });
      }
      const key = this.grownAt(g!).toString();
      if (s.key !== key) {
        s.key = key;
        const h = g!.standAt(x.lat, x.lon) ?? g!.heightAt(x.lat, x.lon);
        s.local = place(g!.shape, x.lat, x.lon, h);
        s.site.settle((e, n) => {
          const o = offset(g!.shape.a, x.lat, x.lon, e, n);
          return clamp((g!.standAt(o.lat, o.lon) ?? h) - h, -25, 25);
        });
        this.casters++;
      }
      const { e, n } = eastNorthUp(x.lat, x.lon);
      const u = normal(x.lat, x.lon);
      const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(...e), new THREE.Vector3(...u), new THREE.Vector3(-n[0], -n[1], -n[2])).premultiply(turn);
      const p = new THREE.Vector3(...s.local).applyMatrix4(turn);
      m.setPosition(p.x + at[0], p.y + at[1], p.z + at[2]);
      s.site.group.matrix.copy(m);
      s.site.group.matrixWorldNeedsUpdate = true;
      if (s.ready && s.site.group.parent !== this.scene) this.scene.add(s.site.group);
      const pixels = (s.site.high / Math.max(1, d)) * focal;
      s.site.group.visible = pixels > (this.lean ? 9 : 3);
      if (s.site.shade(pixels > (this.lean ? 140 : 50))) this.casters++;
      s.site.set(this.player?.seat?.key === x.key ? this.player.padNow() : CALM);
      any ||= s.site.group.visible;
    }
    return any;
  }

  setSites(sites: Site[]): void {
    this.sites = sites;
    this.wake();
  }

  setStructures(list: Structure[]): void {
    this.structures = list;
    const live = new Set(list.map((s) => s.id));
    for (const [id, s] of this.standing)
      if (!live.has(id)) {
        s.free();
        this.standing.delete(id);
      }
    for (const item of list) {
      const s = this.standing.get(item.id);
      if (!s) continue;
      if (s.item.url !== item.url) {
        s.free();
        this.standing.delete(item.id);
      } else s.item = item;
    }
    this.wake();
  }

  setPin(p: { body: string; lat: number; lon: number } | null): void {
    this.pin = p;
    this.wake();
  }

  // -- where things are ---------------------------------------------------------------------------------

  private centre(id: string): V3 | null {
    const p = this.window?.absolute(id, this.et);
    if (p) {
      const old = this.lastGood.get(id);
      this.lastGood.set(id, { p, q: this.window!.rotation(id, this.et) ?? old?.q ?? [0, 0, 0, 1] });
      return p;
    }
    return null;
  }

  private turnOf(id: string): Q4 {
    return this.window?.rotation(id, this.et) ?? this.lastGood.get(id)?.q ?? [0, 0, 0, 1];
  }

  private globe(id: string): Globe {
    let g = this.globes.get(id);
    if (!g) {
      const w = this.worlds.get(id)!;
      const s: Surface = { color: w.surface.color?.max_level ?? -1, near: w.surface.color?.near ?? [], height: w.height_levels, heights: w.height_near ?? [], night: w.surface.night?.max_level ?? -1 };
      g = new Globe(id, this.shapes.get(id)!, s, this.loader, TINTS[id] ?? 0x888888, this.quality.quads, this.noise);
      const u = g.shared;
      const air = AIRS[id];
      u.uKind!.value = air ? 1 : 0;
      if (air) {
        u.uTau!.value.set(...air.tau);
        u.uSkyLight!.value.set(...air.sky);
      }
      u.uGain!.value = GAINS[id] ?? 1;
      this.globes.set(id, g);
      this.scene.add(g.group);
    }
    return g;
  }

  // -- each frame ---------------------------------------------------------------------------------------------

  private resized = "";

  private fit(): void {
    const c = this.o.canvas;
    const w = c.clientWidth || 1;
    const h = c.clientHeight || 1;
    const dpr = Math.min(this.quality.pixels, window.devicePixelRatio || 1);
    const key = `${w}x${h}@${dpr.toFixed(3)}`;
    if (key === this.resized) return;
    this.resized = key;
    this.renderer.setPixelRatio(dpr);
    this.renderer.setSize(w, h, false);
    this.finish.size(Math.max(2, Math.floor(w * dpr)), Math.max(2, Math.floor(h * dpr)));
    this.pacing();
    this.view.width = w;
    this.view.height = h;
    this.camera.aspect = w / h;
    this.wake();
  }

  private tick(): void {
    if (this.posing || this.rehearsing) return; // whoever draws now also decides what time it is
    const now = performance.now();
    this.fit();
    if (!this.clock.free && this.clock.of(this.view.pose.body) !== this.clock.world) this.clock.face(this.view.pose.body);
    this.et = this.clock.now;
    const [first, last] = this.ephemeris.limits;
    this.et = clamp(this.et, first + 1, last - 1);
    const rate = this.clock.playing ? this.clock.rate : 0;
    const w = this.ephemeris.at(this.et, rate || 1e-3);
    const waiting = !w;
    if (w) this.window = w;
    if (this.window && !w) this.et = clamp(this.et, this.window.start, this.window.end); // hold still until the next piece arrives
    // At its real pace nothing in the sky moves visibly from one frame to the next, so the picture then rests:
    // twice a second, or often enough for waves when the sea is near. That keeps the computer cool.
    const busy = this.view.moving || this.dirty > 0 || this.placing !== null || this.dusk !== (this.dark ? 1 : 0) || (this.player !== null && this.clock.playing) || (this.clock.playing && Math.abs(this.clock.rate) > 1);
    this.skins.upload(this.renderer);
    // A flight or a passing day moves by itself: thirty pictures a second show it well and keep the computer cool.
    // What the hand moves is drawn as often as the screen allows.
    const watched = busy && !this.view.moving && !this.view.holding && this.placing === null && this.clock.playing && (this.player !== null || Math.abs(this.clock.rate) > 1);
    if (watched && now - this.lastFrame < 31) return;
    if (busy) {
      this.movedAt = now;
      this.pacing();
    }
    // a hand that only pauses goes on in a moment: the careful drawing waits until the view really rests
    const rests = !busy && !this.view.holding && now - this.movedAt > 320;
    const settled = rests && !this.nearSea && !this.unsettled && !waiting && !this.skins.busy;
    if (this.covered) this.speaker.hush();
    if (this.covered || !this.window || (!busy && !rests)) {
      this.lastFrame = now;
      return;
    }
    if (settled && this.settings.refine) {
      this.lastFrame = now;
      const clock = this.et;
      if (this.refined) this.et = this.stood; // the picture on the screen is of this moment
      if (this.refine(now, clock) || this.refined) {
        this.loader.pump();
        this.fetching = this.loader.busy > 0;
        this.report(now, waiting);
        return;
      }
    }
    if (!settled) {
      this.refined = 0;
      this.hadOne = false;
    }
    const calm = this.clock.playing ? (this.nearSea ? 66 : 500) : waiting || this.unsettled || this.fetching ? 1500 : Number.POSITIVE_INFINITY;
    if (!busy && this.full === settled && now - this.drawnAt < calm) {
      this.lastFrame = now;
      return;
    }
    this.full = settled;
    this.drawnAt = now;
    if (this.dirty > 0) this.dirty--;
    if (busy) {
      const ms = now - this.lastFrame;
      if (ms < 500) this.smoothFrame = lerp(this.smoothFrame, ms, 0.12);
      if (!watched && ms < 2000 && (this.view.moving || this.view.holding)) {
        this.moved[this.movedCount++ % 1500] = ms;
      }
      if (this.settings.autoQuality && this.pace.feed(ms, watched ? 31 - 16.7 : 0)) {
        this.pacing();
        this.onPace(this.pace.level);
      }
    }
    this.lastFrame = now;
    if (this.player) this.fly(this.player); // first the rocket, then the camera beside it
    this.view.step();
    this.paint(now);
    this.loader.pump();
    const g = this.globes.get(this.view.pose.body);
    this.unsettled = g ? !g.settled : this.loader.busy > 0;
    this.fetching = this.loader.busy > 0;
    if (g && !this.unsettled && this.grown.id === g.id && !this.view.moving && this.grown.n !== `${g.grown}.${g.shown.length}`) this.wake(2); // stones and plants onto the finest ground
    const t = this.view.target();
    this.nearSea = this.clock.playing && this.view.above < 400 && this.view.pose.body === "earth" && (g?.wetNear(t.lat, t.lon, Math.max(120, this.view.above * 1.2)) ?? false);
    this.report(now, waiting);
  }

  private full = false;
  private lean = false;
  private fetching = false;
  private daylight = 0;
  private posing = false;
  private drawnAt = 0;
  private unsettled = true;
  private nearSea = false;

  /** How much is drawn while moving, as this computer has shown it can. */
  private pace: Pace;
  onPace: (level: number) => void = () => {};
  private movedAt = 0;

  private pacing(): void {
    const level = this.player ? Math.min(this.pace.level, SHARP_ENOUGH) : this.pace.level;
    const step = STEPS[this.settings.autoQuality ? level : 0]!;
    this.finish.sharp(step.ratio);
    this.finish.extras = step.extras;
  }

  // -- the Sun ---------------------------------------------------------------------------------------------

  private dark = false;
  private dusk = 0; // 0 day, 1 night, in between while the button takes effect
  private duskAt = 0;

  /** On Earth it is always day until this is asked for. */
  set night(on: boolean) {
    this.dark = on;
    this.duskAt = performance.now();
    this.wake(4);
  }

  get night(): boolean {
    return this.dark;
  }

  /** How far the picture's own daylight holds: wholly near Earth, not at all beyond a good way to the Moon. */
  private own(eye: V3): number {
    return 1 - smooth(20, 50, len(eye) / this.shapes.get("earth")!.a);
  }

  /** The camera, seen from a world's centre. */
  private eyeFrom(id: string): V3 {
    if (id === this.view.pose.body) return this.view.at;
    const a = this.centre(this.view.pose.body) ?? [0, 0, 0];
    return sub(add(a, this.view.at), this.centre(id) ?? [0, 0, 0]);
  }

  /** Which way the Sun shines from on a world: the one answer everything drawn agrees on. */
  private sunOf(id: string): V3 {
    const c = this.centre(id) ?? this.lastGood.get(id)?.p;
    if (!c || id === "sun") return this.view.at[0] ? unit(mul(this.view.at, -1)) : [1, 0, 0];
    const real = unit(mul(c, -1));
    if (id !== "earth") return real;
    const eye = this.eyeFrom("earth");
    const share = this.own(eye);
    if (share <= 0) return real;
    const q = this.turnOf("earth");
    const drawn = rotate(q, daylight(rotate(conj(q), eye), this.shapes.get("earth")!.a, this.dusk));
    return share >= 1 ? drawn : towards(real, drawn, share);
  }

  /** Which way the Sun stands for the camera. */
  private sunHereOf(eye: V3): V3 {
    return this.shapes.has("earth") && this.own(this.eyeFrom("earth")) > 0 ? this.sunOf("earth") : unit(mul(eye, -1));
  }

  /** The clock of another world takes over, with its positions already here. */
  private async face(id: string): Promise<void> {
    if (this.clock.free || this.clock.of(id) === this.clock.world) return;
    await this.ephemeris.ready(this.clock.at(id));
    if (this.clock.free) return;
    this.clock.face(id);
    this.et = this.clock.now;
    this.window = this.ephemeris.at(this.et, 1e-3) ?? this.window;
  }

  private paint(now: number): void {
    const v = this.view;
    const focus = v.pose.body;
    const focusAt = this.centre(focus) ?? this.lastGood.get(focus)?.p;
    if (!focusAt) return;
    const eye = add(focusAt, v.at); // relative to the Sun
    if (!this.pass && this.dusk !== (this.dark ? 1 : 0)) {
      const step = (now - this.duskAt) / 1800;
      this.duskAt = now;
      this.dusk = clamp(this.dusk + clamp(step, 0, 0.06) * (this.dark ? 1 : -1), 0, 1);
      this.wake(2);
    }
    const sunDir = this.sunHereOf(eye);
    const sunAt = mul(sunDir, len(eye));
    const cam = this.camera;
    cam.fov = v.fov * DEG;
    cam.updateProjectionMatrix();
    const q = new THREE.Quaternion(...v.turn);
    cam.matrix.makeRotationFromQuaternion(q);
    if (this.pass) {
      // the same view through a slightly different spot of the lens, so that edges and depth turn soft
      const [lx, ly] = this.pass.lens;
      const back = (v.height / (2 * Math.tan(v.fov / 2))) / this.pass.sharp;
      cam.matrix.setPosition(...add(mul(rotate(v.turn, [1, 0, 0]), lx), mul(rotate(v.turn, [0, 1, 0]), ly)));
      cam.setViewOffset(v.width, v.height, this.pass.jitter[0] - lx * back, this.pass.jitter[1] + ly * back, v.width, v.height);
    } else if (cam.view) cam.clearViewOffset();
    cam.matrixWorld.copy(cam.matrix);
    cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
    cam.quaternion.copy(q);
    const focal = v.height / (2 * Math.tan(v.fov / 2));
    const dpr = this.renderer.getPixelRatio();
    const rests = this.full || this.pass !== null;
    const px = dpr * (rests ? 1 : this.finish.ratio); // pixels of the picture now being drawn
    this.lean = !rests && !(this.finish.extras && (this.quality.id === "high" || this.quality.id === "full"));
    const wide = this.settings.enlarge && !v.follow && !v.walk ? smooth(Math.log(1.5e9), Math.log(4e10), Math.log(v.pose.range)) : 0;
    const time = (this.pass?.now ?? now) / 1000;
    const marks: Mark[] = [];
    const forward = rotate(v.turn, [0, 0, -1]);
    const project = (p: V3): { x: number; y: number } | null => {
      const c = rotate(conj(v.turn), p);
      if (c[2] >= 0) return null;
      return { x: v.width / 2 + (c[0] / -c[2]) * focal, y: v.height / 2 - (c[1] / -c[2]) * focal };
    };

    // which worlds show a face, which only a point
    this.dots.begin(); this.pieces.begin();
    this.enlargedNow = false;
    const faces = new Set<string>();
    const seen: { id: string; at: V3; r: number; d: number; scale: number }[] = [];
    const named: [World, V3, number, number][] = [];
    let nearestAir: { id: string; share: number; at: V3 } | null = null;
    for (const w of this.worlds.values()) {
      const p = this.centre(w.id);
      if (!p) continue;
      const at = w.id === "sun" ? sunAt : sub(p, eye);
      const d = len(at);
      const r = w.radii[0];
      const px = (r / d) * focal;
      const least = w.class === "star" ? 13 : w.class === "moon" ? 0 : 9;
      const scale = Math.max(1, (least * wide) / px);
      if (scale > 1.02) this.enlargedNow = true;
      seen.push({ id: w.id, at, r: r * scale, d, scale });
      if (w.id === "sun") continue;
      const share = px * scale;
      if (share > 1.6 && dot(at, forward) > -r * 1.5) faces.add(w.id);
      else if (share <= 1.6 && w.class !== "star") {
        const parent = w.parent && w.parent !== "sun" ? this.centre(w.parent) : null;
        const apart = parent ? len(cross(unit(at), unit(sub(parent, eye)))) * focal : 99;
        const pr = w.parent && w.parent !== "sun" ? this.worlds.get(w.parent)!.radii[0] : 0;
        const pd = parent ? len(sub(parent, eye)) : 1;
        if (apart > 3 && !(apart < (pr / pd) * focal && pd < d)) this.dots.add(at, TINTS[w.id] ?? 0xffffff, (w.class === "moon" ? 2.6 : 4.4) * px, clamp(0.35 + share, 0.35, 1.4) * 1.5);
      }
      if (AIRS[w.id] && share > 14 && (!nearestAir || share > nearestAir.share)) nearestAir = { id: w.id, share, at };
      named.push([w, at, share, d]);
    }
    for (const [w, at, share, d] of named) this.labelWorld(marks, w, at, share, d, project, seen); // once it is known what stands in front
    this.dots.end(); this.pieces.end();

    for (const [id, g] of this.globes) if (!faces.has(id)) g.hide();
    this.litter.group.visible = false;
    for (const id of faces) this.paintGlobe(id, seen.find((s) => s.id === id)!, focal, dpr, time, rests);

    // daylight where the camera is
    const target = v.target();
    const turn = this.turnOf(focus);
    const upHere = rotate(turn, normal(target.lat, target.lon));
    const sunHere = focus === "sun" ? 1 : dot(upHere, this.sunOf(focus));
    const focusWorld = this.worlds.get(focus)!;
    const close = focus === "sun" ? 0 : 1 - smooth(0.12, 1.4, v.pose.range / focusWorld.radii[0]);
    const air: Air | undefined = AIRS[focus];
    const inside = air && focusWorld.solid ? Math.exp(-Math.max(0, v.above) / 1000 / air.gasKm / 1.4) : 0;
    const dark = smooth(0.06, -0.2, sunHere);
    const wish = lerp(1, air ? lerp(1, 2.7, dark) : lerp(1, 1.7, dark), close);
    this.daylight = sunHere + 0.12;
    this.exposure = this.pass && !(this.filming && this.pass.n === 0) ? this.exposure : lerp(this.exposure, wish, 0.12);
    if (!this.pass && Math.abs(this.exposure - wish) > 0.01) this.wake(2); // eyes still adapting
    const day = inside * smooth(-0.22, 0.03, sunHere);
    const bright = close * (1 - dark) * 0.55; // eyes used to a sunlit ground see few stars
    const starry = clamp((1 - day) * (1 - bright), 0, 1);
    this.sky.show(starry, px);
    this.paintLights(focus, eye, starry, px, seen, marks, project);
    this.paintSun(sunAt, sunDir, seen, focal, dpr, time, air && inside > 0.02 ? sunlight(mul(air.tau, inside) as V3, sunHere) : null);
    this.paintOrbits(eye, focus, wide);
    this.paintFleet(focus, focusAt, eye, focal, marks, project, seen);
    this.paintBuilds(focus, focusAt, eye, target, sunHere, inside, air, marks, project, focal);
    this.paintFlight(focus, focusAt, eye, time, marks, project);
    this.paintAir(nearestAir, px, focal);
    this.paintLabels(marks, focus, focusAt, eye, target, focal, project);
    this.clouds();
    this.renderer.info.reset();
    this.finish.air.uniforms.uSeed!.value = this.pass?.seed ?? 0;
    this.finish.draw(this.scene, cam, nearestAir !== null, this.exposure, 1, focal * dpr, rests, this.pass && { n: this.pass.n, show: this.pass.show });
  }

  /** The other planets: points of light at their true places (D-78). */
  private paintLights(focus: string, eye: V3, starry: number, px: number, seen: { at: V3; r: number; d: number }[], marks: Mark[], project: (p: V3) => { x: number; y: number } | null): void {
    for (const l of this.o.held.lights) {
      const at = sub(l.position, eye);
      const bright = l.magnitude[focus] ?? l.magnitude.earth ?? 6;
      const show = starry * clamp(0.3 + (3 - bright) * 0.28, 0, 2.2);
      const dir = unit(at);
      if (show < 0.03 || seen.some((s) => { const along = dot(s.at, dir); return along > 0 && len(sub(s.at, mul(dir, along))) < s.r; })) continue;
      this.dots.add(mul(dir, 5e11), LIGHTS[l.name] ?? 0xffffff, clamp(2.2 + (2 - bright) * 0.55, 2, 6) * px, show);
      const p = this.settings.labels && !this.view.walk && starry > 0.6 && bright < 6 ? project(at) : null;
      if (p && p.x > 0 && p.y > 0 && p.x < this.view.width && p.y < this.view.height) marks.push({ id: `light:${l.name}`, kind: "place", text: l.name, x: p.x + 6, y: p.y, weight: 3 });
    }
    this.dots.end(); this.pieces.end();
  }

  private labelWorld(marks: Mark[], w: World, at: V3, share: number, d: number, project: (p: V3) => { x: number; y: number } | null, seen: { id: string; at: V3; r: number }[]): void {
    if (!this.settings.labels || this.view.walk) return;
    const focus = this.view.pose.body;
    const near = share > 60 || (w.id === focus && share > 26);
    if (near) return;
    if (w.class === "moon") {
      const family = w.parent === focus || w.id === focus || this.worlds.get(focus)?.parent === w.parent;
      if (!family && share < 1) return;
      const parent = seen.find((s) => s.id === w.parent);
      if (parent && len(cross(unit(at), unit(parent.at))) * d < parent.r * 1.15) return;
    }
    // hidden behind a nearer world?
    const dir = unit(at);
    for (const s of seen) {
      if (s.id === w.id) continue;
      const along = dot(s.at, dir);
      if (along > 0 && along < d && len(sub(s.at, mul(dir, along))) < s.r) return;
    }
    const p = project(at);
    if (!p || p.x < -40 || p.y < -20 || p.x > this.view.width + 40 || p.y > this.view.height + 20) return;
    marks.push({ id: `world:${w.id}`, kind: w.class === "moon" ? "moon" : "world", text: w.name, x: p.x + Math.max(5, share) + 5, y: p.y, weight: w.class === "moon" ? 40 + share : 90 });
  }

  private lens(id: string, at: V3, scale: number, focal: number, dpr: number): { lens: Lens; turn: THREE.Matrix4; q: Q4 } {
    const q = this.turnOf(id);
    const back = conj(q);
    const eye = mul(rotate(back, mul(at, -1)), 1 / scale);
    const v = this.view;
    const t = Math.tan(v.fov / 2);
    const a = v.width / v.height;
    const axis = (x: number, y: number, z: number): V3 => rotate(back, rotate(v.turn, unit([x, y, z])));
    const planes = [axis(1, 0, -t * a), axis(-1, 0, -t * a), axis(0, 1, -t), axis(0, -1, -t)].map((n) => ({ n, d: -dot(n, eye) }));
    planes.push({ n: axis(0, 0, -1), d: -dot(axis(0, 0, -1), eye) });
    return { lens: { eye, planes, focal: focal * dpr, detail: this.quality.detail }, turn: new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...q)), q };
  }

  private paintGlobe(id: string, s: { at: V3; scale: number }, focal: number, dpr: number, time: number, rests: boolean): void {
    const g = this.globe(id);
    const { lens, turn, q } = this.lens(id, s.at, s.scale, focal, dpr);
    lens.brisk = this.lean;
    if (this.lean && this.settings.autoQuality) lens.detail *= GROUND[this.pace.level] ?? 1;
    if (id === this.view.pose.body && (!this.pass || this.filming)) lens.rush = this.hurry(id, lens.eye, s.scale);
    g.update(lens);
    g.stand(turn, s.at, s.scale);
    const u = g.shared;
    const centre = this.centre(id)!;
    const dist = len(centre);
    const towardsSun = this.sunOf(id);
    const toSun = mul(towardsSun, dist);
    const sun = rotate(conj(q), towardsSun);
    u.uSun!.value.set(...sun);
    u.uSunAngle!.value = 695700e3 / dist;
    u.uEye!.value.set(...lens.eye);
    u.uGrain!.value.set(1 / (focal * dpr * (rests ? 1 : this.finish.ratio)), g.shape.a);
    if (!this.settings.detail) u.uFace!.value.set(0, 0, 0, 0);
    else if (g.surface.height < 0) u.uFace!.value.set(...(FACES[id] ?? [0, 0, 0, 0]));
    u.uTime!.value = time;
    u.uFill!.value = s.scale > 1.02 ? 0.16 : 0; // worlds drawn larger are symbols: their night side stays visible
    const aided = this.settings.nightside && this.view.follow !== null;
    u.uGlim!.value = id === this.view.pose.body ? Math.max(0.022 * (1 - smooth(2e4, 4e5, this.view.above)), aided ? 0.05 : 0) : 0;
    // other worlds near enough to throw a shadow here
    const w = this.worlds.get(id)!;
    const family = [...this.worlds.values()].filter((o) => o.id !== id && o.class !== "star" && (o.parent === id || o.id === w.parent || (w.parent !== "sun" && o.parent === w.parent)));
    let n = 0;
    if (s.scale < 1.01 && !(id === "earth" && this.own(this.eyeFrom("earth")) > 0))
      for (const o of family) {
        if (n >= 4) break;
        const p = this.centre(o.id);
        if (!p) continue;
        const rel = sub(p, centre);
        const l = len(rel);
        // far off the line to the Sun it cannot matter
        if (dot(rel, toSun) < 0 || len(cross(rel, mul(toSun, 1 / dist))) > (w.radii[0] + o.radii[0]) * 1.2 + l * 0.006) continue;
        (u.uBlock!.value as THREE.Vector4[])[n++]!.set(...rotate(conj(q), rel), o.radii[0]);
      }
    u.uBlocks!.value = n;
    if (id === "moon") u.uBlockTint!.value.set(0.075, 0.021, 0.01);
    if (id === "earth") {
      u.uHasClouds!.value = this.cloud && this.settings.clouds ? this.overcast : 0;
      u.uClouds!.value = this.cloud?.texture ?? null;
    }
    // where the drawn grain is pinned to the ground
    const v = this.view;
    if (id === v.pose.body && w.solid) {
      const t = v.target();
      const a = this.anchor;
      const shape = g.shape;
      if (!a || a.body !== id || len(sub(a.p, lens.eye)) > 6000 + v.above * 2) {
        const h = g.heightAt(t.lat, t.lon);
        this.anchor = { body: id, lat: t.lat, lon: t.lon, p: place(shape, t.lat, t.lon, h) };
      }
      const k = this.anchor!;
      const { e, n: north } = eastNorthUp(k.lat, k.lon);
      const p = add(rotate(q, k.p), s.at);
      u.uAnchor!.value.set(...p);
      u.uEast!.value.set(...rotate(q, e));
      u.uNorth!.value.set(...rotate(q, north));
      u.uAloft!.value.set(...rotate(q, normal(k.lat, k.lon)));
      this.lay(id, g);
      const works = this.works(id, g, k);
      // concrete that the flight stands on or comes down on: nothing grows there
      const bare = [...(this.player && this.player.show.file.stretches[0]?.world === id ? this.player.paved : []), ...(id === "earth" ? [...this.padSites.values()].map((x) => x.local) : [])].map((at) => { const d = sub(at, k.p); return { x: dot(d, e), y: dot(d, north), r: 46 }; }).filter((b) => Math.hypot(b.x, b.y) < 5000);
      const from = sub(lens.eye, k.p);
      g.shared.uThrift!.value = this.lean ? 1 : 0;
      // the last refuge of a slow computer: near ground in full only once the view rests
      if (g.shared.uSoil!.value) g.shared.uHasSoil!.value = this.lean && this.settings.autoQuality && this.pace.level >= (this.quality.id === "low" ? 3 : 5) ? 0 : 1;
      const spot = v.target();
      const away = sub(place(g.shape, spot.lat, spot.lon), k.p);
      g.shared.uSoilWay!.value.z = Math.max(smooth(50, 62, Math.abs(k.lat)), smooth(2200, 3600, g.heightAt(k.lat, k.lon) + Math.abs(k.lat) * 25));
      if (this.settings.detail) this.litter.update(g, k, [dot(from, e), dot(from, north)], v.walk ? null : [dot(away, e), dot(away, north)], v.pose.range, turn, s.at, bare.length ? [...works.yards, ...bare] : works.yards, works.roads, `${works.key}/${bare.map((b) => Math.round(b.x)).join()}/${this.grownAt(g)}`, rests);
      if (this.litter.busy) this.wake(2);
      this.litter.group.visible = this.settings.detail && v.above < 700;
      if (this.litter.group.parent !== this.scene) this.scene.add(this.litter.group);
      u.uDetail!.value = this.settings.detail && v.above < 6000 ? 1 - smooth(1500, 6000, v.above) : 0;
    } else u.uDetail!.value = 0;
    g.trim(id === v.pose.body ? this.quality.tiles : 60);
  }

  private passing = { id: "", eye: [0, 0, 0] as V3, at: 0, speed: 0 };
  /** How fast the ground runs by beneath the camera while it goes along with something, metres per second. */
  private hurry(id: string, eye: V3, scale: number): number {
    const p = this.passing;
    const now = wall.now();
    const s = (now - p.at) / 1000;
    if (p.id !== id || scale > 1.02 || !this.view.follow || s > 0.6) this.passing = { id, eye, at: now, speed: 0 };
    else if (s > 0.004) this.passing = { id, eye, at: now, speed: lerp(p.speed, len(sub(eye, p.eye)) / s, 0.25) };
    return this.passing.speed;
  }

  private litter: Litter;
  private grown = { id: "", n: "" };
  /** Changes only once the finest ground here has arrived, so that stones are not laid again for every piece of it. */
  private grownAt(g: Globe): string {
    if (this.grown.id !== g.id || (g.settled && !this.view.moving)) this.grown = { id: g.id, n: `${g.grown}.${g.shown.length}` };
    return this.grown.n;
  }
  private surround: Surround;
  private worked: { key: string; yards: Yard[]; roads: Road[] } = { key: "", yards: [], roads: [] };

  /** Yards round what is built here and ways between, in metres from the anchor. */
  private works(id: string, g: Globe, k: Anchor): { key: string; yards: Yard[]; roads: Road[] } {
    const near = [...this.standing.values()].filter((s) => s.site.body === id && s.body && s.root.parent);
    const key = `${id}/${k.lat}/${k.lon}/${near.map((s) => `${s.item.id}:${s.item.east}:${s.item.north}:${s.box.max.x}`).join()}`;
    if (key === this.worked.key) return this.worked;
    const { e, n } = eastNorthUp(k.lat, k.lon);
    const all = near.map((s) => {
      const d = sub(s.local, k.p);
      const size = s.box.getSize(new THREE.Vector3());
      return { x: dot(d, e), y: dot(d, n), r: clamp(Math.hypot(size.x, size.z) / 2, 3, 90) };
    }).filter((p) => Math.hypot(p.x, p.y) < 5000).sort((a, b) => b.r - a.r);
    const yards: Yard[] = [];
    for (const p of all) if (yards.length < 10 && !yards.some((q) => Math.hypot(p.x - q.x, p.y - q.y) + p.r < q.r + 4)) yards.push({ ...p, r: p.r + 7 });
    const roads: Road[] = [];
    yards.forEach((p, i) => {
      if (i === 0) return;
      const to = yards.slice(0, i).reduce((a, b) => (Math.hypot(a.x - p.x, a.y - p.y) < Math.hypot(b.x - p.x, b.y - p.y) ? a : b));
      if (Math.hypot(to.x - p.x, to.y - p.y) < 1200) roads.push({ ax: p.x, ay: p.y, bx: to.x, by: to.y, w: id === "earth" ? 4.6 : 4 });
    });
    const u = g.shared;
    yards.forEach((p, i) => (u.uYards!.value as THREE.Vector3[])[i]!.set(p.x, p.y, p.r));
    roads.forEach((r, i) => (u.uRoads!.value as THREE.Vector4[])[i]!.set(r.ax, r.ay, r.bx, r.by));
    const snow = id === "earth" && near.some((s) => Math.abs(s.site.lat) > 66);
    u.uWorks!.value.set(yards.length, roads.length, snow ? 3 : id === "earth" ? 1 : 2);
    this.worked = { key, yards, roads };
    return this.worked;
  }

  private soils = new Map<string, "asked" | SoilMaps>();

  /** Fetch the scans of this world's ground the first time it is seen from close by. */
  private lay(id: string, g: Globe): void {
    const u = g.shared;
    if (!this.settings.detail || this.view.above > 7000) return;
    const s = this.soils.get(id);
    if (!s) {
      this.soils.set(id, "asked");
      const soil = soilOf(id);
      void stack(this.skins, soil.layers, { low: 512, medium: 1024, high: 1024, full: 2048 }[this.quality.id], { low: 1, medium: 4, high: 8, full: 16 }[this.quality.id]).then((m) => {
        this.soils.set(id, m);
        this.wake(4);
      }).catch(() => setTimeout(() => this.soils.delete(id), 20000));
      return;
    }
    if (s === "asked" || u.uSoil!.value === s.map) return;
    const soil = soilOf(id);
    u.uSoil!.value = s.map;
    u.uSoilSize!.value = (s.map.image as { width: number }).width;
    u.uSoilMean!.value = s.mean;
    u.uSoilWay!.value.set(soil.relief, soil.own, 0);
    u.uHasSoil!.value = 1;
  }

  private paintSun(at: V3, dir: V3, seen: { id: string; at: V3; r: number; scale: number }[], focal: number, dpr: number, time: number, through: V3 | null): void {
    const me = seen.find((s) => s.id === "sun")!;
    const d = len(at);
    const r = me.r;
    const px = (r / d) * focal;
    const edge = r / Math.sqrt(Math.max(0.02, 1 - (r / d) ** 2));
    const show = Math.max(edge, (1.6 / focal) * d);
    const right = rotate(this.view.turn, [1, 0, 0]);
    const up = rotate(this.view.turn, [0, 1, 0]);
    const back = rotate(this.view.turn, [0, 0, 1]);
    const face = (m: THREE.Mesh, size: number): void => {
      m.matrix.makeBasis(new THREE.Vector3(...right), new THREE.Vector3(...up), new THREE.Vector3(...back)).scale(new THREE.Vector3(size, size, size)).setPosition(...at);
      m.matrixWorldNeedsUpdate = true;
    };
    const u = this.sky.sun.material.uniforms;
    const nearby = smooth(40, 160, px);
    face(this.sky.sun, show);
    u.uTime!.value = time;
    u.uNearby!.value = nearby;
    const q = conj(this.turnOf("sun"));
    const b = [right, up, back].map((k) => rotate(q, k));
    u.uTurn!.value.set(b[0]![0], b[1]![0], b[2]![0], b[0]![1], b[1]![1], b[2]![1], b[0]![2], b[1]![2], b[2]![2]);
    const tint: V3 = through ?? [1, 1, 1];
    u.uTint!.value.set(1, lerp(1, tint[1] / Math.max(tint[0], 1e-4), 0.35), lerp(1, tint[2] / Math.max(tint[0], 1e-4), 0.35));
    // how much of it is hidden behind a world, or behind hills
    let open = 1;
    let total = false;
    const sunAngle = Math.max(r / d, 2 / focal);
    for (const s of seen) {
      if (s.id === "sun") continue;
      const l = len(s.at);
      if (dot(s.at, dir) <= 0 || l > d) continue;
      const rr = Math.asin(Math.min(1, s.r / l));
      const apart = Math.asin(Math.min(1, len(cross(mul(s.at, 1 / l), dir))));
      if (rr > sunAngle * 0.98 && rr < sunAngle * 1.3 && apart < rr - r / d) total = true;
      if (rr > 1e-5) open *= smooth(rr - sunAngle, rr + sunAngle, apart) * 1 + (rr < sunAngle * 0.9 ? 0.6 * (1 - smooth(rr - sunAngle, rr + sunAngle, apart)) : 0);
    }
    if (open > 0 && this.hills()) open = 0;
    const g = this.sky.glow.material.uniforms;
    g.uRays!.value = total ? 0 : 1;
    const size = Math.max(show * 9, (Math.min(this.view.width, this.view.height) * 0.62 * d) / focal);
    face(this.sky.glow, size);
    g.uTint!.value.set(tint[0], tint[1], tint[2]);
    // in totality the Moon's edge is ringed by the corona (its shape here is drawn)
    const corona = open < 0.02 && total ? 0.16 : 0;
    this.sky.glow.material.depthTest = open < 0.5;
    g.uShow!.value = Math.max(open * (1 - nearby * 0.75), corona);
    g.uCore!.value = clamp(0.55 + px * 0.06, 0.55, 1.5) * (0.75 + 0.25 * Math.min(1, dpr));
    this.sky.glow.visible = open > 0.01 || corona > 0;
  }

  private hillsAt = 0;
  private hillsHide = false;

  /** Does the ground between here and the horizon stand in front of the Sun? */
  private hills(): boolean {
    const v = this.view;
    const body = v.pose.body;
    const g = this.globes.get(body);
    if (!g || v.above > 15e3 || !this.worlds.get(body)?.solid) return false;
    const now = performance.now();
    if (now - this.hillsAt < 200) return this.hillsHide;
    this.hillsAt = now;
    const s = g.shape;
    const here = locate(s, v.local);
    const sun = this.sunFrom(body, here.lat, here.lon);
    this.hillsHide = false;
    if (sun.height > 35) return false;
    const h = (sun.heading * Math.PI) / 180;
    const slope = Math.tan((sun.height * Math.PI) / 180);
    for (let d = 40; d < 9e4; d *= 1.16) {
      const p = offset(s.a, here.lat, here.lon, Math.sin(h) * d, Math.cos(h) * d);
      if (g.heightAt(p.lat, p.lon) - (d * d) / (2 * s.a) > here.height + d * slope) {
        this.hillsHide = true;
        break;
      }
    }
    return this.hillsHide;
  }

  private paintOrbits(eye: V3, focus: string, wide: number): void {
    const v = this.view;
    const parent = this.worlds.get(focus)?.parent;
    for (const w of this.worlds.values()) {
      if (!w.parent) continue;
      const root = this.centre(w.parent);
      const have = this.orbits.get(w.id);
      let show = 0;
      if (this.settings.orbits && root && !v.walk) {
        const d = Math.min(len(sub(root, eye)), v.pose.range * 3);
        const size = w.orbit_radius / d;
        const own = w.id === focus ? smooth(0.02, 0.15, v.pose.range / w.orbit_radius) : 1;
        if (w.parent === "sun") show = smooth(0.012, 0.05, size) * (focus === "sun" || wide > 0 ? Math.max(wide, focus === "sun" ? 1 : 0) : 0) * own;
        else if (w.parent === focus || w.parent === parent || w.id === focus) show = smooth(0.03, 0.12, size) * own * smooth(0.5, 3, v.pose.range / (this.worlds.get(w.parent)!.radii[0] || 1)) * (v.follow ? 0.2 : 1);
        show *= 0.42;
      }
      if (show <= 0.004) {
        if (have && typeof have === "object") have.track.line.visible = false;
        continue;
      }
      if (!have || (typeof have === "object" && (this.et < have.start + 0.2 * (have.end - have.start) || this.et > have.end - 0.2 * (have.end - have.start)) && have.whole)) {
        const old = typeof have === "object" ? have : null;
        this.orbits.set(w.id, "asked");
        void fetch(`${this.o.api}/paths/${w.id}?et=${this.et}`).then(async (r) => {
          if (!r.ok) {
            old?.track.free();
            this.orbits.set(w.id, "none");
            return;
          }
          const { header, data } = unpack<{ start: number; end: number; whole: boolean }>(await r.arrayBuffer());
          old?.track.free();
          const track = orbitTrack(w.id, data);
          this.scene.add(track.line);
          this.orbits.set(w.id, { ...header, track });
          this.wake();
        }).catch(() => {
          old?.track.free();
          setTimeout(() => {
            if (this.orbits.get(w.id) === "asked") this.orbits.delete(w.id); // ask again when the server is back
            this.wake();
          }, 4000);
        });
        continue;
      }
      if (typeof have !== "object") continue;
      have.track.set(sub(root!, eye), show, (this.et - have.start) / (have.end - have.start));
    }
  }

  private paintBuilds(focus: string, focusAt: V3, eye: V3, target: { lat: number; lon: number }, sunHere: number, inside: number, air: Air | undefined, marks: Mark[], project: (p: V3) => { x: number; y: number } | null, focal: number): void {
    const g = this.globes.get(focus);
    const at = sub(focusAt, eye);
    const q = this.turnOf(focus);
    const turn = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...q));
    const v = this.view;
    const sites = new Map(this.sites.map((s) => [s.id, s]));
    let any = false;
    const reach = 120e3;
    const shown = new Set<string>();
    const seen = new Map<THREE.BufferGeometry, number>();
    const tall: [Standing, number][] = [];
    if (g)
      for (const item of this.structures) {
        const site = sites.get(item.siteId);
        if (!site || site.body !== focus) continue;
        const d = len(sub(place(g.shape, site.lat, site.lon, 0), v.local));
        if (d > reach || this.placing?.hide === item.id) continue;
        let s = this.standing.get(item.id);
        any = true;
        if (!s) {
          s = new Standing(item, site);
          this.standing.set(item.id, s);
          const mine = s;
          this.dressing++;
          void this.models.get(item.url).then(async (m) => {
            // It appears once its materials and drawing programs are ready; prepared in the middle of a movement they would make it stumble
            await Promise.race([this.skins.settled(), new Promise((r) => setTimeout(r, 6000))]);
            await this.prepare(m.scene);
            mine.wear(m);
            this.casters++;
            this.wake();
          }).catch(() => this.onProblem(`${item.name} could not be shown.`)).finally(() => this.dressing--);
        }
        s.site = site;
        s.stand(g, turn, at);
        if (s.root.parent !== this.scene) {
          this.scene.add(s.root);
          this.casters++;
        }
        shown.add(item.id);
        any = true;
        const size = s.box.isEmpty() ? 0 : s.box.getSize(new THREE.Vector3()).length();
        const dist = len(sub(s.local, v.local));
        s.root.visible = !size || (size / dist) * focal > 1.5;
        tall.push([s, (size / dist) * focal]);
        for (const part of s.parts) seen.set(part, Math.max(seen.get(part) ?? 0, focal / Math.max(1, dist - size / 2)));
        if (this.settings.labels && !v.walk && size && (size / dist) * focal > 46 && (size / dist) * focal < 700 && !this.player) {
          const p = project(add(rotate(q, add(s.local, mul(normal(site.lat, site.lon), s.box.max.y + 4))), at));
          if (p) marks.push({ id: `structure:${item.id}`, kind: "structure", text: item.name, x: p.x - 30, y: p.y - 10, weight: 30 + size / dist });
        }
      }
    if (this.route) {
      const here = !!g && this.route.show.world === focus && !this.player;
      this.route.mesh.visible = here;
      if (here) this.route.set(turn, at, len(sub(this.route.middle, v.local)));
    }
    if (this.paintPads(focus, g, turn, at, focal)) any = true;
    thin(seen, this.full || this.pass ? 0.25 : 1.1);
    for (const [s, pixels] of tall) s.spare(pixels);
    for (const [id, s] of this.standing)
      if (!shown.has(id) && s.root.parent) {
        s.root.removeFromParent();
        this.casters++;
      }
    if (this.placing && g) {
      const p = this.placing;
      p.ghost.item = { ...p.ghost.item, east: p.state.east, north: p.state.north, heading: p.state.heading, lift: p.state.lift };
      p.ghost.stand(g, turn, at);
      if (Math.abs(p.ghost.slope - p.state.slope) > 0.05) {
        p.state = { ...p.state, slope: p.ghost.slope, ok: p.ghost.slope <= p.maxSlope };
        this.onPlacing(p.state);
      }
      p.material.color.setHex(p.state.ok ? 0x7fe0a0 : 0xff9d5c);
      p.material.opacity = 0.5 + 0.12 * Math.sin(performance.now() / 260);
      if (p.ghost.root.parent !== this.scene) this.scene.add(p.ghost.root);
      any = true;
    }
    if (this.player || this.fleet.near || this.litter.group.visible) any = true; // loose stones need light too

    // sunlight and skylight for built things
    const up = rotate(q, normal(target.lat, target.lon));
    const sun = this.sunOf(focus);
    const tint: V3 = air && inside > 0 ? sunlight(air.tau, sunHere) : [1, 1, 1];
    const lit = smooth(-0.02, 0.03, sunHere);
    const part = this.pass?.part ?? "all";
    // one patch of the sky as the only lamp of this pass
    const patch: V3 = part === "sky" ? this.dome(up) : up;
    if (g) {
      const w = g.shared;
      w.uPart!.value.set(part === "all" ? 1 : part === "sun" ? 2 : 0, part === "all" ? 1 : part === "sky" ? 2 : 0, part === "sky" ? 1 : 0, 0);
      w.uPatch!.value.set(...rotate(conj(q), patch));
    }
    this.light.color.setRGB(tint[0], tint[1], tint[2]);
    this.light.intensity = 3.6 * lit * (part === "sun" ? 2 : 1);
    const soft = air ? smooth(-0.16, 0.35, sunHere) * inside : 0;
    if (air) this.fill.color.setRGB(air.sky[0], air.sky[1], air.sky[2]).multiplyScalar(3.4);
    else this.fill.color.setRGB(0.05, 0.05, 0.055);
    this.fill.groundColor.setRGB(0.22, 0.2, 0.18).multiplyScalar(air ? 0.7 * soft : 0.8 * lit);
    if (part === "sky") {
      this.light.color.setRGB(air!.sky[0], air!.sky[1], air!.sky[2]);
      this.light.intensity = 4 * Math.PI * soft;
    }
    this.fill.intensity = air ? Math.max(0.05, soft * 0.3) : 1;
    this.fill.position.set(...up);
    this.skins.ambient.value = part === "all" ? 1 : 0;
    const tone = this.toneHere(g, target, focus);
    if (any) {
      const day = lit * Math.max(0, sunHere) * 1.1;
      const s = air ? air.sky : ([0, 0, 0] as V3);
      const floor: V3 = [tone[0] * (day * tint[0] + s[0] * soft), tone[1] * (day * tint[1] + s[1] * soft), tone[2] * (day * tint[2] + s[2] * soft)];
      const rim: V3 = [(s[0] * 1.7 + 0.16 * tint[0]) * soft, (s[1] * 1.6 + 0.16 * tint[1]) * soft, (s[2] * 1.35 + 0.15 * tint[2]) * soft];
      const least = this.player && v.follow && !air ? 0.035 : this.player && v.follow ? 0.012 : 0.004; // a craft in the shadow of a world must still be seen
      this.scene.environment = this.surround.look(air ? mul(s, 0.9 * soft + least) : [least, least, least], air ? add(rim, [least, least, least]) : [least, least, least], add(floor, [least, least, least]), mul(tint, air ? 0.55 * lit : 0), sun, up, this.full || this.pass ? 0 : 900);
      this.scene.environmentIntensity = 1;
      const k = 0.85;
      this.skins.dust.value.set(tone[0] * k, tone[1] * k, tone[2] * k, focus === "earth" ? 0.7 : 1);
      BANK.color.setRGB(tone[0] * 0.8, Math.min(tone[1], tone[0]) * 0.78, Math.min(tone[2], tone[0] * (focus === "earth" ? 0.82 : 1)) * 0.76);
    }
    const near = any && v.pose.range < 9000;
    this.light.castShadow = near && (lit > 0 || part === "sky");
    if (near) {
      // the middle of the shadowed area: what is being looked at
      const middle = this.player ? add(rotate(q, this.player.local), at) : v.walk ? [0, 0, 0] as V3 : rotate(v.turn, [0, 0, -Math.min(v.pose.range, 8000)]);
      const reach = clamp(v.pose.range * 0.95, 70, 2600);
      const lamp = part === "sky" ? patch : this.pass ? unit(add(sun, add(mul(this.side(sun), this.pass.disc[0]), mul(cross(sun, this.side(sun)), this.pass.disc[1])))) : sun;
      // The shadows are drawn again only when they have changed or the view has left their area, not for every picture
      const back = conj(q);
      const spot = rotate(back, sub(middle, at));
      const from = rotate(back, lamp);
      const s = this.shade;
      const casts = `${focus}/${this.casters}/${this.litter.version}/${this.light.shadow.mapSize.x}`;
      const live = this.pass !== null || this.player !== null || this.placing !== null;
      if (live || casts !== s.key || len(sub(spot, s.middle)) > s.half * 0.2 || reach > s.half || reach < s.half * 0.5 || dot(from, s.from) < 1 - 1.2e-6) {
        this.shade = { key: live ? "" : casts, middle: spot, half: live ? reach : reach * 1.25, from };
        this.renderer.shadowMap.needsUpdate = true;
      }
      const { half } = this.shade;
      const centre = add(rotate(q, this.shade.middle), at);
      this.light.target.position.set(...centre);
      this.light.position.set(...add(centre, mul(rotate(q, this.shade.from), half * 2.5)));
      const c = this.light.shadow.camera;
      c.left = c.bottom = -half;
      c.right = c.top = half;
      c.near = half * 0.4;
      c.far = half * 5;
      c.updateProjectionMatrix();
      this.light.shadow.normalBias = (half / this.light.shadow.mapSize.x) * 2.6;
      this.light.target.updateMatrixWorld();
      this.light.updateMatrixWorld();
      if (!this.renderer.shadowMap.needsUpdate) this.light.shadow.updateMatrices(this.light);
    } else {
      this.light.position.set(...sun);
      this.light.target.position.set(0, 0, 0);
    }
    this.light.updateMatrixWorld();
    this.fill.updateMatrixWorld();
  }

  /** The area the present shadows were drawn for, in the world's own axes. */
  private shade = { key: "", middle: [0, 0, 0] as V3, half: 0, from: [0, 0, 1] as V3 };
  private casters = 0;

  private side(d: V3): V3 {
    return unit(cross(Math.abs(d[2]) > 0.9 ? [1, 0, 0] : [0, 0, 1], d));
  }

  private dome(up: V3): V3 {
    const [a, h] = this.pass!.patch;
    const x = this.side(up);
    const y = cross(up, x);
    const s = Math.sqrt(1 - h * h);
    return add(mul(up, h), add(mul(x, s * Math.cos(a)), mul(y, s * Math.sin(a))));
  }

  private toneAt = { key: "", tone: [0.2, 0.19, 0.17] as V3 };
  private toneHere(g: Globe | undefined, t: { lat: number; lon: number }, focus: string): V3 {
    const key = `${focus}/${t.lat.toFixed(3)}/${t.lon.toFixed(3)}/${this.loader.busy === 0}`;
    if (key !== this.toneAt.key) this.toneAt = { key, tone: (g?.toneAt(t.lat, t.lon) as V3 | null) ?? this.toneAt.tone };
    return this.toneAt.tone;
  }

  // -- refining a still picture --------------------------------------------------------------------------------------

  private pass: Pass | null = null;
  private refined = 0;
  /** The moment for which the world stands while passes are laid over each other: the ground of the Earth moves by up to 465 m in a second. */
  private stood = 0;
  private refinedAt = 0;
  private passedAt = 0;
  private passCost = 0;
  private rested = false;
  private started = 0;
  private hadOne = false;

  /** What changes from one pass to the next: the spot on the pixel, on the lens, on the Sun and in the sky. */
  private passOf(n: number, show: boolean, blur = 0, sharp = 100): Pass {
    const h = (i: number, b: number): number => {
      let f = 1;
      let r = 0;
      for (let k = i + 1; k > 0; k = Math.floor(k / b)) r += (f /= b) * (k % b);
      return r;
    };
    const air = AIRS[this.view.pose.body];
    const skyish = !!air && this.daylight > 0.02 && this.view.pose.range < 9000;
    const i = skyish ? n >> 1 : n;
    const r = Math.sqrt(h(i, 5)) * 0.0062;
    const a = h(i, 7) * Math.PI * 2;
    const lr = Math.sqrt(h(n, 11)) * blur;
    const la = h(n, 13) * Math.PI * 2;
    return {
      n, show, now: this.started, sharp, part: skyish ? (n % 2 ? "sky" : "sun") : "all", jitter: [h(n, 2) - 0.5, h(n, 3) - 0.5], disc: [r * Math.cos(a), r * Math.sin(a)],
      patch: [h(i, 2) * Math.PI * 2, 0.1 + 0.9 * h(i, 3)], lens: [lr * Math.cos(la), lr * Math.sin(la)], seed: h(n, 2),
    };
  }

  /** Has the graphics chip finished what it was last given? Without asking, work piles up and the first movement of the hand has to wait for all of it. */
  private fence: WebGLSync | null = null;
  private drained(): boolean {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    if (this.fence && gl.clientWaitSync(this.fence, 0, 0) === gl.TIMEOUT_EXPIRED && performance.now() - this.passedAt < 5000) return false;
    if (this.fence) gl.deleteSync(this.fence);
    this.fence = null;
    return true;
  }
  private mark(): void {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    this.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
  }

  /** One more pass over a picture in which nothing moves. Returns false when it is as good as it gets. */
  private refine(now: number, clock: number): boolean {
    if (this.refined >= this.quality.passes) {
      if (!this.clock.playing || now - this.refinedAt < 60000) return false;
      this.refined = 0; // the Sun has moved on by a quarter of a degree: begin again, quietly
    }
    if (this.refined === 0) {
      this.stood = this.et = clock;
      this.view.step(); // the camera turns with the world to this very moment, and both stay there for all passes
      this.started = now;
      this.passCost = 0;
    }
    // on a slow computer the interface comes first: passes keep a distance as long as they last themselves
    const gap = now - this.passedAt;
    if (this.refined > 0 && !this.rested && gap > 90) {
      this.passCost = Math.min(2000, gap);
      this.rested = true;
    }
    if (this.passCost > 90 && this.refined > 0 && gap < this.passCost * 2.2) return true;
    if (!this.drained()) return true;
    this.rested = false;
    this.passedAt = now;
    const quiet = this.hadOne && this.refined < Math.min(24, this.quality.passes - 1);
    this.pass = this.passOf(this.refined, !quiet && (this.refined > 2 || !this.passOf(0, true).part.startsWith("s")));
    this.paint(now);
    this.pass = null;
    this.mark();
    if (++this.refined >= this.quality.passes) {
      this.refinedAt = now;
      this.hadOne = true;
    }
    return true;
  }

  private paintFleet(focus: string, focusAt: V3, eye: V3, focal: number, marks: Mark[], project: (p: V3) => { x: number; y: number } | null, seen: { id: string; at: V3; r: number }[]): void {
    const w = this.worlds.get(focus)!;
    this.fleet.real = this.settings.industry;
    for (const r of this.rings) {
      r.mesh.visible = focus === "earth";
      if (r.mesh.visible) r.set(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...this.turnOf(focus))), sub(focusAt, eye));
    }
    this.fleet.paint(this.turnOf(focus), focus, focusAt, eye, this.view.pose.range, w.radii[0], focal, this.settings.labels && !this.view.walk, marks, project,
      (p, size, real, shard) => (shard ? this.pieces.add(p, 0xff8a4a, size * this.renderer.getPixelRatio(), 2.6) : this.dots.add(p, real ? 0xcfdcf2 : 0x9ff0d4, size * this.renderer.getPixelRatio(), 2.2)),
      (p) => {
        const d = len(p);
        const dir = unit(p);
        return seen.some((s) => { const along = dot(s.at, dir); return along > 0 && along < d && len(sub(s.at, mul(dir, along))) < s.r; });
      }, this.player !== null); // during a flight the time runs, and only what takes part in it is known
    this.dots.end(); this.pieces.end();
  }

  setFleet(list: Craft[]): void {
    this.fleet.set(list);
  }

  chooseCraft(id: string | null): void {
    this.fleet.chosen = id;
    this.wake();
  }

  /** Travel to something in orbit and stay beside it. */
  visitCraft(id: string): void {
    const c = this.fleet.get(id);
    if (!c) return;
    this.fleet.chosen = id;
    // how far away to stop depends on how large it is, which its shape tells
    void this.fleet.load(id).then(() => {
      if (this.fleet.chosen === id) this.ride(() => c.body, () => this.fleet.at(c) ?? [0, 0, 1], () => clamp(this.fleet.size(id) * 1.7, 14, 600));
    });
  }

  private paintFlight(focus: string, focusAt: V3, eye: V3, time: number, marks: Mark[], project: (p: V3) => { x: number; y: number } | null): void {
    const p = this.player;
    if (!p) return;
    const from = (w: string): V3 | null => {
      const c = w === focus ? focusAt : (this.centre(w) ?? this.lastGood.get(w)?.p);
      return c ? sub(c, eye) : null;
    };
    const body = p.world;
    const at = from(body);
    const shape = this.shapes.get(body);
    if (!at || !shape) return;
    p.update(this.et, shape, (w) => this.turnOf(w), from, this.sunOf(body), time, this.pass?.seed ?? 0);
    this.globes.get(body)?.shared.uFire!.value.set(...p.blazeAt, p.blaze * p.width ** 2 * 260);
    this.hearken(p, rotate(conj(this.turnOf(body)), mul(at, -1)), body);
    if (p.group.parent !== this.scene) this.scene.add(p.group);
    const where = add(rotate(this.turnOf(body), p.focus), at);
    const s = project(where);
    if (s && len(where) > 2500 && len(where) > p.tall * 25) marks.push({ id: `craft:${p.show.id}`, kind: "craft", text: p.now.craft, x: s.x, y: s.y - 6, weight: 300 });
  }

  private ways: { of: string; list: { way: Way; blasts: Blast[]; home: boolean }[]; homes: { way: Way; t0: number }[]; end: number | null } | null = null;
  private listened = 0;
  private filmed = 1; // how fast the time of the flight runs in the film that is being made
  /** What is heard where the camera stands; the loudspeakers play an illustration of it. */
  readonly speaker = new Speaker();
  private unseen = (): void => { if (document.hidden) this.speaker.hush(); }; // nothing is drawn in a hidden window, so nobody would lower the sound

  private hearken(p: FlightPlayer, ear: V3, body: string): void {
    const file = p.show.file;
    if (this.ways?.of !== p.show.id) {
      const s = file.sound, climb = file.stretches.find((x) => x.kind === "climb");
      const list: { way: Way; blasts: Blast[]; home: boolean }[] = [], homes: { way: Way; t0: number }[] = [];
      if (s && climb) {
        list.push({ way: { t: climb.t, path: climb.path, height: climb.height ?? climb.t.map(() => 0) }, blasts: s.climb, home: false });
        for (const h of s.homes) {
          const d = (file.climb?.dropped as (HomeTrack & { part: number; which?: number })[] | undefined)?.find((x) => x.part === h.part && (x.which ?? 0) === h.which && x.t0 === h.t0);
          if (!d) continue;
          const age: Way = { t: d.t, path: d.path, height: d.height, speed: d.speed };
          list.push({ way: { ...age, t: d.t.map((v) => v + h.t0) }, blasts: h.burns.map((b) => ({ ...b, from: b.from + h.t0, to: b.to + h.t0 })), home: true });
          homes.push({ way: age, t0: h.t0 });
        }
      }
      this.ways = { of: p.show.id, list, homes, end: file.events.find((e) => e.kind === "lost")?.t ?? null };
      this.listened = p.now.t;
    }
    const t = p.now.t, w = this.ways, high = len(ear) - (this.shapes.get(body)?.a ?? 6378137);
    const playing = this.filming ? Math.abs(this.filmed - 1) < 0.06 : this.clock.playing && Math.abs(this.clock.rate - 1) < 0.06;
    const here = body === "earth" ? w.list.map((x) => hear(x.way, x.blasts, ear, high, t, p.show.file.sound?.far, x.home)).filter((x): x is Heard => x !== null) : [];
    this.speaker.set(here, playing);
    if (playing && body === "earth" && t > this.listened && t - this.listened < 2) {
      for (const x of w.homes) {
        const b = boom(x.way, x.t0, ear, high);
        if (b && b.t > this.listened && b.t <= t) this.speaker.strike(b);
      }
      const last = w.end !== null && w.list[0] ? w.list[0].way : null;
      if (last && high < 40e3) {
        const r = len(sub(last.path.at(-1)!, ear)), when = w.end! + r / 340;
        if (when > this.listened && when <= t) this.speaker.strike({ t: when, pascal: Math.min(400, 3e5 / Math.max(r, 300)), count: 1, apart: 0.2 });
      }
    }
    this.listened = t;
  }

  private paintAir(a: { id: string; at: V3 } | null, dpr: number, focal: number): void {
    if (!a) return;
    const air = AIRS[a.id]!;
    const s = this.shapes.get(a.id)!;
    const q = this.turnOf(a.id);
    const back = conj(q);
    const flat = s.a / s.b;
    const u = this.finish.air.uniforms;
    const v = this.view;
    const e = rotate(back, mul(a.at, -1));
    u.uEyeKm!.value.set(e[0] / 1e3, e[1] / 1e3, (e[2] / 1e3) * flat);
    u.uStretch!.value = flat;
    const t = Math.tan(v.fov / 2);
    u.uTan!.value.set((t * v.width) / v.height, t);
    const x = rotate(back, rotate(v.turn, [1, 0, 0]));
    const y = rotate(back, rotate(v.turn, [0, 1, 0]));
    const z = rotate(back, rotate(v.turn, [0, 0, 1]));
    u.uView!.value.set(x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]);
    const sun = rotate(back, this.sunOf(a.id));
    u.uSun!.value.set(...unit([sun[0], sun[1], sun[2] * flat]));
    u.uRadius!.value = s.a / 1e3;
    u.uTop!.value = air.topKm * lerp(1, 1.8, smooth(1.5, 5, len(e) / s.a));
    // from far away the thin shell would be lost between pixels, so it is drawn deeper and thinner
    const swell = lerp(1, 2.4, smooth(1.5, 5, len(e) / s.a));
    u.uRay!.value.set(...mul(air.gas, 1 / swell));
    u.uDust!.value.set(...air.dust);
    u.uDustLoss!.value.set(...air.dustLoss);
    u.uOzone!.value.set(...mul(air.ozone, 1 / swell));
    u.uScale!.value.set(air.gasKm * swell, air.dustKm, air.forward);
    u.uPower!.value = air.power;
    u.uPixel!.value = 1 / (focal * dpr);
    const cloudy = a.id === "earth" && this.cloud && this.settings.clouds;
    u.uHasClouds!.value = cloudy ? this.overcast : 0;
    u.uClouds!.value = this.cloud?.texture ?? null;
    u.uDeep!.value = this.full || this.pass || this.finish.extras ? this.quality.clouds : Math.min(4, this.quality.clouds);
    u.uOpen!.value.set(1, 1, 1.05);
  }

  // -- names ---------------------------------------------------------------------------------------------------------

  private paintLabels(marks: Mark[], focus: string, focusAt: V3, eye: V3, target: { lat: number; lon: number }, focal: number, project: (p: V3) => { x: number; y: number } | null): void {
    const v = this.view;
    const s = this.shapes.get(focus)!;
    const q = this.turnOf(focus);
    const at = sub(focusAt, eye);
    const g = this.globes.get(focus);
    const world = this.worlds.get(focus)!;
    const put = (lat: number, lon: number, lift = 0): { x: number; y: number; d: number } | null => {
      const n = normal(lat, lon);
      const p = place(s, lat, lon, (g?.heightAt(lat, lon) ?? 0) + lift);
      const away = sub(p, v.local);
      if (dot(away, n) > 0 && (v.pose.range > 3000 || len(away) > 40e3)) return null; // over the horizon; a near place may stand higher than the eye
      const w = project(add(rotate(q, p), at));
      if (!w || w.x < -60 || w.y < -20 || w.x > v.width + 60 || w.y > v.height + 60) return null;
      return { ...w, d: len(away) };
    };
    const size = (s.a / (v.pose.range + s.a)) * focal;
    if (size > 60 && focus !== "sun") {
      for (const x of this.sites) {
        if (x.body !== focus) continue;
        const p = put(x.lat, x.lon);
        if (p && p.d > 1400) marks.push({ id: `site:${x.id}`, kind: "site", text: x.name, x: p.x, y: p.y, weight: 150 - p.d / 1e9 });
      }
      if (this.settings.industry && !v.walk && !this.placing && !this.player)
        for (const x of this.real) {
          if (x.body !== focus) continue;
          const p = put(x.lat, x.lon);
          if (!p) continue;
          if (x.pads.length && p.d < 60e3) {
            for (const pad of x.pads) {
              const at = put(pad.lat, pad.lon);
              if (at && at.d > 500) marks.push({ id: `real:${x.id}/${pad.id}`, kind: "real", text: pad.name, x: at.x, y: at.y, weight: 90 });
            }
          } else if (p.d > 500) marks.push({ id: `real:${x.id}`, kind: "real", text: x.name, x: p.x, y: p.y, weight: 40 + x.weight });
        }
      if (this.pin && this.pin.body === focus) {
        const p = put(this.pin.lat, this.pin.lon);
        if (p) marks.push({ id: "pin", kind: "place", text: "◎", x: p.x, y: p.y, weight: 400 });
      }
      if (this.settings.labels && world.surface && !v.walk && !this.placing) {
        this.fetchNames(focus, target, s.a);
        const reach = v.pose.range * 6 + s.a * 0.1;
        for (const n of this.names.body === focus ? this.names.list : []) {
          const p = put(n.lat, n.lon);
          if (p && p.d < reach) marks.push({ id: `place:${n.id}`, kind: "place", text: n.name, x: p.x, y: p.y, weight: 28 - n.rank });
        }
      }
    }
    this.labels.draw(marks);
  }

  private fetchNames(body: string, t: { lat: number; lon: number }, a: number): void {
    const now = performance.now();
    if (now - this.names.at < 450) return;
    const r = this.view.pose.range;
    const rank = body === "earth" ? 1.9 + Math.max(0, Math.log2(2.2e7 / r)) * 0.95 : 12.2 - Math.log2(r / 3.4e4 + 1);
    const half = Math.min(80, ((r * 1.15) / a) * DEG * (1 + Math.min(this.view.pose.tilt, 70) / 45));
    const cos = Math.max(0.05, Math.cos((Math.min(89, Math.abs(t.lat) + half * 0.5) * Math.PI) / 180));
    const wide = Math.min(180, half / cos);
    const step = Math.max(half / 6, 1e-4);
    const key = `${body}/${Math.round(t.lat / step)}/${Math.round(t.lon / step)}/${rank.toFixed(0)}/${Math.round(Math.log2(half) * 2)}`;
    if (key === this.names.key) return;
    this.names.at = now;
    this.names.key = key;
    const w = (d: number): number => ((((d + 180) % 360) + 360) % 360) - 180;
    const west = wide >= 180 ? -180 : w(t.lon - wide);
    const east = wide >= 180 ? 180 : w(t.lon + wide);
    void fetch(`${this.o.api}/names?body=${body}&south=${Math.max(-90, t.lat - half)}&north=${Math.min(90, t.lat + half)}&west=${west}&east=${east}&rank=${rank.toFixed(2)}&limit=110`)
      .then((r2) => (r2.ok ? r2.json() : []))
      .then((list: Place[]) => {
        if (this.names.key !== key) return;
        this.names.list = list;
        this.names.body = body;
        this.wake();
      })
      .catch(() => {});
  }

  /** Earth's clouds are one real satellite picture, that of the standing date once it exists, else the newest. */
  private clouds(): void {
    if (!this.settings.clouds || !this.worlds.has("earth") || !["earth", "moon"].includes(this.view.pose.body)) return;
    const day = this.o.held.date;
    if (day === this.cloudAsked) return;
    this.cloudAsked = day;
    void fetch(`${this.o.api}/clouds?day=${day}`)
      .then(async (r) => {
        if (!r.ok) {
          if (this.cloudAsked === day) this.setCloud(null);
          return;
        }
        const bitmap = await createImageBitmap(await r.blob(), { colorSpaceConversion: "none" });
        const c = document.createElement("canvas");
        c.width = Math.min(bitmap.width, this.renderer.capabilities.maxTextureSize);
        c.height = c.width / 2;
        const t = new THREE.Texture(bitmap as unknown as HTMLImageElement);
        t.format = THREE.RedFormat;
        t.flipY = false;
        t.wrapS = THREE.RepeatWrapping;
        t.minFilter = THREE.LinearMipmapLinearFilter;
        t.needsUpdate = true;
        this.setCloud({ day: r.headers.get("x-cloud-date") ?? day, exact: r.headers.get("x-cloud-exact") === "true", texture: t });
      })
      .catch(() => {});
  }

  /** How much of the clouds beneath is drawn: they give way when the owner comes down to look at the ground. In a flight they stay. */
  private get overcast(): number {
    if (this.player || this.view.walk) return 1;
    return Math.max(0.01, smooth(3.5e4, 1.2e5, this.view.pose.range));
  }

  private setCloud(c: Cloud | null): void {
    this.cloud?.texture.dispose();
    this.cloud = c;
    this.onClouds(c && { day: c.day, exact: c.exact });
    this.wake();
  }

  private report(now: number, waiting: boolean): void {
    if (now - this.statusAt < 180) return;
    this.statusAt = now;
    const v = this.view;
    const t = v.target();
    const g = this.globes.get(t.body);
    const c = this.centre(t.body);
    const level = g?.pictureAt(t.lat, t.lon) ?? -1;
    this.status = {
      fps: 1000 / this.smoothFrame, time: this.et, waiting, body: t.body, lat: t.lat, lon: t.lon, ground: g?.heightAt(t.lat, t.lon) ?? 0,
      range: v.pose.range, above: v.above, heading: ((v.pose.heading % 360) + 360) % 360, tilt: v.pose.tilt, tiles: g?.shown.length ?? 0, loading: (g && !g.settled ? this.loader.busy + 1 : 0) + this.skins.busy + (this.soils.get(t.body) === "asked" ? 1 : 0),
      pictureLevel: level, picturePhoto: g?.photoAt(t.lat, t.lon) ?? -1, sharp: !!g?.settled && this.loader.busy === 0, drawnDetail: (g?.shared.uDetail!.value ?? 0) > 0.05 && v.pose.range < 3000, enlarged: this.enlargedNow,
      sunHeight: c && t.body !== "sun" ? this.sunFrom(t.body, t.lat, t.lon).height : 0, hour: c && t.body !== "sun" ? (((12 + (t.lon - this.sunlit(t.body).lon) / 15) % 24) + 24) % 24 : 12, night: this.dark, free: this.clock.free, walking: v.walk !== null,
      flight: this.player ? { ...this.player.now } : null, heard: this.player ? this.speaker.heard : null, following: v.follow !== null,
      missing: !this.window || t.body === "sun" ? null : { ok: null, no_data: "The position of this world is not known for this moment.", too_fast: `Time runs too fast to show ${this.worlds.get(t.body)?.name ?? "it"}. Slow it down.` }[this.window.status(t.body)],
    };
    this.onStatus(this.status);
  }

  // -- the owner's hands ----------------------------------------------------------------------------------------------------

  private listen(c: HTMLCanvasElement): void {
    let down: { x: number; y: number; t: number } | null = null;
    c.addEventListener("pointerdown", (e) => {
      down = { x: e.offsetX, y: e.offsetY, t: e.timeStamp }; // when it happened, not when a busy page got round to it
    });
    c.addEventListener("pointerup", (e) => {
      const d = down;
      down = null;
      if (!d || e.button !== 0 || Math.hypot(e.offsetX - d.x, e.offsetY - d.y) > 5 || e.timeStamp - d.t > 600) return;
      if (this.placing) {
        this.aim(e.offsetX, e.offsetY, true);
        return;
      }
      this.onTap(this.under(e.offsetX, e.offsetY));
    });
    c.addEventListener("pointermove", (e) => {
      if (this.placing && !this.placing.state.set && e.buttons === 0) this.aim(e.offsetX, e.offsetY, false);
    });
    c.addEventListener("dblclick", (e) => {
      if (this.placing || this.view.walk) return;
      const g = this.view.pick(e.offsetX, e.offsetY);
      if (g) void this.view.go({ lat: g.lat, lon: g.lon, range: Math.max(30, this.view.pose.range * 0.28), heading: this.view.pose.heading, tilt: this.view.pose.tilt });
    });
  }

  private tapLabel(id: string, kind: LabelKind): void {
    const key = id.slice(id.indexOf(":") + 1);
    if (kind === "world" || kind === "moon") this.onTap({ world: key });
    else if (kind === "site") this.onTap({ site: key });
    else if (kind === "real") this.onTap({ industry: key.split("/")[0]! });
    else if (kind === "structure") this.onTap({ structure: key });
    else if (id.startsWith("fleet:")) this.onTap({ craft: key });
    else if (kind === "place" && id.startsWith("place:")) this.onTap({ place: Number(key) });
  }

  private under(x: number, y: number): Tap {
    const v = this.view;
    const focus = v.pose.body;
    const ndc = new THREE.Vector3((2 * x) / v.width - 1, 1 - (2 * y) / v.height, 0);
    const t = Math.tan(v.fov / 2);
    const dir = rotate(v.turn, unit([ndc.x * t * (v.width / v.height), ndc.y * t, -1]));
    const ray = new THREE.Raycaster(new THREE.Vector3(), new THREE.Vector3(...dir), 0.1, 3e5);
    const hits = ray.intersectObjects([...this.standing.values()].filter((s) => s.root.parent).map((s) => s.root), true);
    const ground = this.worlds.get(focus)?.solid ? v.pick(x, y) : null;
    const hit = hits.find((h) => h.object.userData.id);
    if (hit && (!ground || hit.distance < ground.distance + 3)) return { structure: hit.object.userData.id as string };
    const focal = v.height / (2 * t);
    let best: { id: string; miss: number } | null = null;
    const focusAt = this.centre(focus);
    if (focusAt) {
      const eye = add(focusAt, v.at);
      for (const w of this.worlds.values()) {
        const p = this.centre(w.id);
        if (!p) continue;
        const at = w.id === "sun" ? mul(this.sunHereOf(eye), len(eye)) : sub(p, eye);
        const d = len(at);
        if (dot(at, dir) <= 0) continue;
        const px = len(cross(unit(at), dir)) * focal;
        const r = (w.radii[0] / d) * focal;
        const miss = px - r;
        if (miss < 14 && (!best || miss < best.miss)) best = { id: w.id, miss };
      }
    }
    if (ground && (!best || best.id === focus)) return { world: focus, ground: { body: focus, lat: ground.lat, lon: ground.lon, height: ground.height } };
    return best ? { world: best.id } : {};
  }

  // -- placing a structure -------------------------------------------------------------------------------------------------------

  async beginPlacing(o: { site: Site; model: ArrayBuffer | string; heading?: number; east?: number; north?: number; lift?: number; maxSlope?: number; hide?: string }): Promise<void> {
    this.endPlacing();
    const mine = ++this.placings;
    const model = typeof o.model === "string" ? await this.models.get(o.model) : await this.models.parse(o.model);
    if (mine !== this.placings) return; // given up, or replaced, while the shape was loading
    const material = ghost();
    const state: Placing = { site: o.site, east: o.east ?? 0, north: o.north ?? 0, heading: o.heading ?? 0, lift: o.lift ?? 0, slope: 0, ok: true, set: false };
    const g = new Standing({ id: "ghost", siteId: o.site.id, name: "", url: "", east: state.east, north: state.north, heading: state.heading, lift: state.lift }, o.site);
    g.wear(model, material);
    const size = model.box.getSize(new THREE.Vector3());
    this.placing = { state, ghost: g, model, material, width: Math.max(size.x, size.z), maxSlope: o.maxSlope ?? 5, hide: o.hide ?? null };
    this.view.busy = false;
    const v = this.view;
    const wide = clamp(Math.max(size.x, size.y, size.z) * 4.5, 90, 3000);
    const t = v.target();
    const here = between(this.shapes.get(o.site.body)!, o.site, t);
    if (v.pose.body !== o.site.body || v.pose.range > wide * 3 || Math.hypot(here.east, here.north) > 15000) {
      const p = offset(this.shapes.get(o.site.body)!.a, o.site.lat, o.site.lon, state.east, state.north);
      void v.go({ body: o.site.body, lat: p.lat, lon: p.lon, range: wide, tilt: 52, heading: v.pose.body === o.site.body ? v.pose.heading : 0 });
    } else {
      state.east = here.east;
      state.north = here.north;
    }
    this.onPlacing(state);
    this.wake();
  }

  private aim(x: number, y: number, fix: boolean): void {
    const p = this.placing;
    if (!p || this.view.pose.body !== p.state.site.body) return;
    const hit = this.view.pick(x, y);
    if (!hit) return;
    const d = between(this.shapes.get(p.state.site.body)!, p.state.site, hit);
    if (Math.hypot(d.east, d.north) > 20000) return;
    p.state = { ...p.state, east: d.east, north: d.north, set: fix };
    this.onPlacing(p.state);
    this.wake();
  }

  adjustPlacing(change: Partial<Pick<Placing, "heading" | "lift" | "east" | "north" | "set">>): void {
    if (!this.placing) return;
    this.placing.state = { ...this.placing.state, ...change };
    this.onPlacing(this.placing.state);
    this.wake();
  }

  /** Swap the shape while placing, for example after a size was changed. */
  async replacePlacing(model: ArrayBuffer): Promise<void> {
    const m = await this.models.parse(model);
    if (!this.placing) return;
    this.placing.model = m;
    this.placing.ghost.wear(m, this.placing.material);
    this.wake();
  }

  private placings = 0;

  endPlacing(): void {
    this.placings++;
    if (!this.placing) return;
    this.placing.ghost.free();
    this.placing.material.dispose();
    this.placing = null;
    this.wake();
  }

  // -- flights ------------------------------------------------------------------------------------------------------------------------

  /** A way over the ground, or none. */
  showRoute(r: RouteShow | null): void {
    this.route?.free();
    const shape = r ? this.shapes.get(r.world) : null;
    this.route = r && shape ? new Route(r, shape) : null;
    if (this.route) this.scene.add(this.route.mesh);
    this.wake();
  }

  async showFlight(f: FlightShow | null, follow = true): Promise<void> {
    if (this.player) this.globes.get(this.player.world)?.shared.uFire!.value.set(0, 0, 0, 0);
    this.player?.free();
    this.player = null;
    this.ways = null;
    this.speaker.set([], false);
    this.speaker.hush();
    if (!f) {
      if (this.view.follow) {
        this.view.follow = null;
        this.view.pose.lift = 0;
      }
      this.wake();
      return;
    }
    const p = new FlightPlayer(f, (w) => !AIRS[w], this.noise, (w) => TINTS[w] ?? 0x888888);
    this.player = p;
    p.offset = (w, at) => {
      const s = this.shapes.get(w);
      const g = this.globes.get(w);
      if (!s || !g) return 0;
      const q = locate(s, at);
      const h = g.standAt(q.lat, q.lon);
      return h === null ? 0 : h - q.height;
    };
    this.seatFlight();
    this.tallSeen = 0;
    await p.wear(this.models, this.o.api, (x) => this.skins.copy(x));
    if (this.player !== p) return;
    this.fetchAhead(p);
    // every drawing program is made ready before the clock starts, not in the middle of the flight
    await Promise.race([this.skins.settled(), new Promise((r) => setTimeout(r, 5000))]);
    if (this.player !== p) return;
    if (p.group.parent !== this.scene) this.scene.add(p.group);
    // First go there, so that the launch pad and all around it arrive as well; then prepare everything together.
    if (follow) this.followFlight();
    this.wake(3);
    const until = performance.now() + 9000;
    do await new Promise((r) => setTimeout(r, 200));
    while (this.player === p && performance.now() < until && (this.dressing > 0 || this.view.travelling || (this.probe.status?.loading ?? 0) > 0));
    if (this.player !== p) return;
    this.rehearsing = true;
    p.rehearse(true);
    try {
      await this.prepare(p.group, true);
      await this.prepare(this.scene); // the light of the fire changes the programs of all that stands around
      this.drawOnce(); // and one real picture of a single point, because the programs for shadows are only made in drawing
    } finally {
      p.rehearse(false);
      this.rehearsing = false;
    }
    this.casters++;
    this.wake();
  }

  private rehearsing = false;
  private dressing = 0; // structures whose shape has been asked for and does not stand yet

  private drawOnce(): void {
    const r = this.renderer;
    const to = r.getRenderTarget();
    const canvas = this.finish.canvas;
    const old = [canvas.scissorTest, canvas.scissor.clone()] as const;
    canvas.scissorTest = true;
    canvas.scissor.set(0, 0, 1, 1);
    r.setRenderTarget(canvas);
    r.shadowMap.needsUpdate = true;
    r.render(this.scene, this.camera);
    canvas.scissorTest = old[0];
    canvas.scissor.copy(old[1]);
    r.setRenderTarget(to);
  }

  /** Have the drawing programs of some shapes made, without holding up the picture. `cut`: they are cut open by two planes. */
  private async prepare(what: THREE.Object3D, cut = false): Promise<void> {
    const r = this.renderer;
    const to = r.getRenderTarget();
    r.setRenderTarget(this.finish.canvas);
    r.clippingPlanes = cut ? [UNCUT, UNCUT] : [];
    const done = r.compileAsync(what, this.camera, this.scene).catch(() => {});
    r.clippingPlanes = [];
    r.setRenderTarget(to);
    await Promise.race([done, new Promise((ok) => setTimeout(ok, 6000))]);
  }

  /** Ask the server to have the maps along the way ready: some come from far and slowly, and the flight passes over them in seconds. */
  private fetchAhead(p: FlightPlayer): void {
    const want = new Map<string, Set<string>>();
    for (const [world, lat, lon, height] of p.places()) {
      const g = this.globe(world);
      const mine = want.get(world) ?? new Set<string>();
      want.set(world, mine);
      if (mine.size > 900) continue;
      const size = Math.max(200, height * 0.7);
      const z = clamp(Math.floor(Math.log2((Math.PI * g.shape.a) / size)), 3, Math.max(g.surface.color, g.surface.height, 3));
      const y = Math.min(2 ** z - 1, Math.floor(((90 - lat) / 180) * 2 ** z));
      for (let j = Math.max(0, y - 1); j <= Math.min(2 ** z - 1, y + 1); j++) {
        const n = columns(z, j);
        const x = Math.floor((((lon + 540) % 360) / 360) * n);
        for (let i = x - 1; i <= x + 1; i++)
          for (const role of ["c", "h"] as const)
            if (z <= (role === "c" ? g.surface.color : g.surface.height)) mine.add(`${role}.${z}.${((i % n) + n) % n}.${j}`);
      }
    }
    for (const [world, mine] of want) if (mine.size) void fetch(`${this.o.api}/tiles/${world}/ahead`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ want: [...mine] }) }).catch(() => {});
  }

  /** The time of the flight runs by itself at the speed that suits what happens. */
  auto = false;
  private paced = 0;
  private bowed = false;
  private faced = NaN; // the docking to which the camera has already turned; from then on it is the owner's

  /** The camera stands off so far that the whole of the present way is seen. */
  viewPath(): void {
    const p = this.player;
    if (!p) return;
    this.view.follow = null;
    this.view.pose.lift = 0;
    void this.view.go(p.outlook((w) => this.turnOf(w)));
  }

  /** Move what flies to the present moment; the camera beside it changes worlds with it and stays as near as its size asks. */
  private fly(p: FlightPlayer): void {
    const old = p.world;
    p.move(this.et, (w) => this.turnOf(w));
    if (this.auto && this.clock.playing) {
      const now = performance.now();
      const frame = clamp((now - this.paced) / 1000, 0.016, 1.5);
      this.paced = now;
      const rate = this.view.travelling ? 1 : p.pace(frame);
      if (Math.abs(rate / this.clock.rate - 1) > 0.02) this.clock.change(rate, true);
    }
    if (old !== p.world) this.globes.get(old)?.shared.uFire!.value.set(0, 0, 0, 0);
    const v = this.view;
    if (!v.follow || v.travelling) {
      this.tallSeen = p.tall;
      return;
    }
    if (v.pose.body !== p.world && this.shapes.has(p.world)) v.pose = { ...v.pose, body: p.world };
    const look = p.facing(rotate(conj(this.turnOf(p.world)), unit(this.sunOf(p.world))));
    if (look && this.faced !== look.id) {
      const by = wrap180(look.heading - v.pose.heading);
      v.pose.heading += by * 0.08;
      if (Math.abs(by) < 2) this.faced = look.id;
    } else if (!look) this.faced = NaN;
    const down = p.touchdown;
    if (down === null || down > 40) this.bowed = false;
    else if (!this.bowed && down < 26 && !v.holding) { // before a landing it looks down a little, so that the landing place comes into the picture
      v.pose.tilt = lerp(v.pose.tilt, 63, 0.02);
      const side = p.catching ? this.clearHeading(p) : null; // the tower that catches it must not stand before it
      const by = side === null ? 0 : wrap180(side - v.pose.heading);
      v.pose.heading += by * 0.04;
      if (Math.abs(v.pose.tilt - 63) < 0.6 && Math.abs(by) < 3) this.bowed = true;
    }
    if (!this.tallSeen) this.tallSeen = p.tall;
    const next = lerp(this.tallSeen, p.tall, 0.06);
    if (Math.abs(next / this.tallSeen - 1) > 1e-4 && v.pose.range < 3000) v.zoom(Math.max(next / this.tallSeen, Math.min(1, 13 / v.pose.range)));
    this.tallSeen = next;
  }

  followFlight(range?: number): void {
    const p = this.player;
    if (!p) return;
    p.move(this.et, (w) => this.turnOf(w)); // how large it is, is known only now that it has its shape
    this.view.sink = 0.13;
    const early = p.seat !== null && p.now.t < 2;
    if (early && !this.view.follow) this.view.pose.heading = this.clearHeading(p) ?? this.view.pose.heading;
    this.ride(() => p.world, () => p.focus, () => {
      this.tallSeen = p.tall; // the distance belongs to this size; from here on it follows the changes
      return range ?? clamp(p.tall * (early ? 3.4 : 2.6), 14, 900); // on the pad its towers belong into the picture
    }, () => this.player === p);
  }

  private clearHeading(p: FlightPlayer): number | null {
    const pad = this.padsHere.find((x) => x.key === p.seat?.key);
    const s = this.shapes.get("earth");
    if (!pad || !s) return null;
    const up = normal(pad.lat, pad.lon);
    const sun = rotate(conj(this.turnOf("earth")), unit(this.sunOf("earth")));
    const { e, n } = eastNorthUp(pad.lat, pad.lon);
    return clearSide(pad.works, dot(sun, up) > 0 && dot(sun, up) < 0.985 ? Math.atan2(dot(sun, e), dot(sun, n)) * DEG : null);
  }

  /** Go beside something that moves, and move with it. */
  private ride(world: () => string, where: () => V3, near: () => number, still: () => boolean = () => true): void {
    const v = this.view;
    const body = world();
    const at = (): { lat: number; lon: number; height: number } => {
      const s = this.shapes.get(world())!;
      const l = where();
      const n = len(l);
      const lat = s.id === "earth" ? locateLat(s, l) : Math.asin(l[2] / n) * DEG;
      const lon = Math.atan2(l[1], l[0]) * DEG;
      return { lat, lon, height: heightOf(s, l) };
    };
    const go = (): void => {
      v.follow = at;
      v.pose.lift = 0;
      v.approach(near()); // it may have changed its size since the way there began
      this.wake();
    };
    const q = at();
    const want = near();
    if (v.pose.body !== body || v.pose.range > 5e4) void v.go({ body, lat: q.lat, lon: q.lon, range: want, tilt: 78, heading: v.pose.heading, lift: q.height }).then((ok) => { if (ok && still()) go(); });
    else {
      v.pose = { ...v.pose, tilt: Math.max(v.pose.tilt, 72) };
      go();
    }
  }

  /** The stages of this flight that come back: name, and from when to when. */
  get returns(): { name: string; from: number; to: number }[] {
    return this.player?.returns ?? [];
  }

  /** The stage the camera stays with, if it does. */
  get watched(): { name: string; from: number; to: number } | null {
    const p = this.player;
    return p && p.subject !== null ? (p.returns[p.subject] ?? null) : null;
  }

  /** Stay with a stage on its way back instead of the craft; null: with the craft again. */
  watchStage(i: number | null): void {
    const p = this.player;
    if (!p || p.subject === i) return;
    p.subject = i;
    this.followFlight();
    this.wake(3);
  }

  unfollow(): void {
    if (!this.view.follow) return;
    const t = this.view.target();
    this.view.follow = null;
    void this.view.go({ ...t, range: Math.max(this.view.pose.range, 400), tilt: Math.min(60, this.view.pose.tilt), heading: this.view.pose.heading }, 0.6);
  }

  // -- pictures and reports ---------------------------------------------------------------------------------------------------------------

  /** A picture of the present view. With `passes` above one it is drawn that many times over and averaged, as film gathers light. */
  async photograph(o: { width?: number; passes?: number; blur?: number; progress?: (share: number) => void; stop?: () => boolean } = {}): Promise<Blob> {
    const c = this.o.canvas;
    const v = this.view;
    const most = Math.min(this.renderer.capabilities.maxTextureSize, 7680);
    const passes = o.passes ?? 1;
    // work must not pile up in the graphics chip, or the button that stops it could not be reached
    const frame = async (): Promise<void> => {
      const gl = this.renderer.getContext() as WebGL2RenderingContext;
      const done = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      const from = performance.now();
      do await new Promise((r) => setTimeout(r, 6));
      while (done && performance.now() - from < 20000 && gl.clientWaitSync(done, 0, 0) === gl.TIMEOUT_EXPIRED);
      if (done) gl.deleteSync(done);
      await new Promise((r) => requestAnimationFrame(r));
    };
    const usual = this.quality;
    this.posing = true; // from here on the world stands
    v.step();
    const wide = Math.min(o.width ?? c.clientWidth * 2, most, (most * c.clientWidth) / c.clientHeight);
    const k = wide / c.clientWidth;
    try {
      if (passes > 1) {
        this.quality = { ...CINEMA, id: usual.id, detail: Math.max(CINEMA.detail, 170 * k) };
        this.finish.dispose();
        this.finish = new Finish(this.renderer, this.quality, this.noise);
        this.shadowSize(Math.min(this.renderer.capabilities.maxTextureSize, CINEMA.shadow));
      }
      this.renderer.setPixelRatio(k);
      this.renderer.setSize(c.clientWidth, c.clientHeight, false);
      this.finish.size(Math.floor(c.clientWidth * k), Math.floor(c.clientHeight * k));
      this.paint(performance.now());
      if (passes > 1) {
        // let the finest pictures of the ground arrive first
        const until = performance.now() + 45000;
        let calm = 0;
        while (calm < 4 && performance.now() < until && !o.stop?.()) {
          await frame();
          this.skins.upload(this.renderer, true);
          this.paint(performance.now());
          this.loader.pump();
          const g = this.globes.get(v.pose.body);
          calm = (g ? !g.settled : this.loader.busy > 0) || this.skins.busy || this.litter.busy ? 0 : calm + 1;
          o.progress?.(0.15 * (1 - (until - performance.now()) / 45000));
        }
        this.started = performance.now();
        const focal = v.height / (2 * Math.tan(v.fov / 2));
        const sharp = v.walk ? Math.min(400, this.sight()) : Math.max(4, v.pose.range);
        for (let n = 0; n < passes; n++) {
          this.pass = this.passOf(n, n === passes - 1 || n % 12 === 11, ((o.blur ?? 0) * 0.5 * v.height * sharp) / focal, sharp);
          this.paint(performance.now());
          this.pass = null;
          o.progress?.(0.15 + (0.85 * (n + 1)) / passes);
          if (o.stop?.()) throw new Error("The picture was stopped.");
          if (n < passes - 1) await frame();
        }
      }
      const blob = await new Promise<Blob | null>((done) => c.toBlob(done, "image/png"));
      if (!blob) throw new Error("The picture could not be made.");
      return blob;
    } finally {
      this.pass = null;
      if (passes > 1) {
        this.quality = usual;
        this.finish.dispose();
        this.finish = new Finish(this.renderer, usual, this.noise);
        this.shadowSize(Math.min(this.renderer.capabilities.maxTextureSize, usual.shadow));
      }
      this.posing = false;
      this.resized = "";
      this.refined = 0;
      this.hadOne = false;
      this.wake();
    }
  }

  private filming = false;

  /** What the flight that is being shown is doing at this moment. */
  get flightNow(): FlightPlayer["now"] | null {
    return this.player?.now ?? null;
  }

  /**
   * A film of the flight that is being shown. Every picture is drawn for its own moment and takes as long as it needs, so the film
   * runs smoothly whatever computer it was made on. `passes`: how many moments within one picture are averaged, as a real shutter does.
   * `take` is called with each finished picture, while it still stands in the canvas.
   */
  async film(o: { width: number; height: number; fps: number; passes: number; from?: number; until?: number; take: (canvas: HTMLCanvasElement, n: number) => void; next?: () => Promise<void>; stop: () => boolean }): Promise<number> {
    const p = this.player;
    if (!p) throw new Error("There is no flight to film.");
    const c = this.o.canvas;
    const v = this.view;
    const labels = this.settings.labels;
    const before = { rate: this.clock.rate, auto: this.auto };
    const breath = new MessageChannel(); // goes on at full speed when the window is hidden, unlike a timer
    let go: (() => void) | null = null;
    breath.port1.onmessage = () => go?.();
    const pause = (): Promise<void> => new Promise((r) => { go = r; breath.port2.postMessage(0); });
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    const finished = async (): Promise<void> => {
      const done = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      const from = performance.now();
      do await pause();
      while (done && performance.now() - from < 20000 && gl.clientWaitSync(done, 0, 0) === gl.TIMEOUT_EXPIRED);
      if (done) gl.deleteSync(done);
    };
    const step = 1 / o.fps;
    let film = performance.now();
    let et = o.from ?? this.et;
    let n = 0;
    this.posing = this.filming = true;
    this.speaker.tape = [];
    this.auto = false;
    this.settings.labels = false;
    this.clock.change(1, false);
    wall.now = () => film;
    c.style.objectFit = "contain";
    c.style.background = "#000";
    try {
      this.renderer.setPixelRatio(1);
      this.renderer.setSize(o.width, o.height, false);
      this.finish.size(o.width, o.height);
      v.width = o.width;
      v.height = o.height;
      this.camera.aspect = o.width / o.height;
      const end = o.until ?? p.show.liftoff + p.end + (p.show.file.ok && p.show.file.orbit ? 360 : 5);
      let far: boolean | null = null;
      if (o.from !== undefined) {
        this.passing = { id: "", eye: [0, 0, 0], at: 0, speed: 0 }; // a leap is no journey
        this.et = et;
        this.window = this.ephemeris.at(et, 1) ?? this.window;
        if (v.follow) this.followFlight();
      }
      if (v.follow) v.approach(v.wanted, true); // no way to go at the beginning
      p.bare = true;
      let stood = -1;
      for (; et < end && !o.stop(); n++) {
        const rate = v.travelling && !v.follow ? 1 : p.pace(step);
        this.filmed = rate;
        // the camera is led as in the show: beside the craft, and on long ways where all of the way is seen
        const s = p.now;
        const long = s.lasts > 10800 && ["coast", "wait"].includes(s.phase) && s.t > (p.show.file.stretches[s.stretch]?.t[0] ?? 0) + 45 && !s.busy;
        if (long !== far && (far !== null || long)) {
          if (long) this.viewPath();
          else this.followFlight();
        }
        far = long;
        const waited = performance.now();
        let again = false;
        for (let k = 0; k < o.passes; k++) {
          const share = k / o.passes;
          this.et = et + rate * step * 0.5 * share; // the shutter stands open for half the time
          film += k ? (step * 500) / o.passes : 0;
          let w = this.ephemeris.at(this.et, rate);
          if (!w) {
            await this.ephemeris.ready(this.et);
            w = this.ephemeris.at(this.et, rate);
          }
          if (w) this.window = w;
          if (k === 0) {
            if (v.follow && n > 0 && !again && !p.facing([1, 0, 0])) v.pose.heading += 1.1 * step; // it goes slowly round the craft
            again = true;
            this.fly(p);
          } else p.move(this.et, (x) => this.turnOf(x));
          v.step();
          this.skins.upload(this.renderer, true);
          this.pass = { ...this.passOf(k + (n % 7) * o.passes, k === o.passes - 1), n: k, now: film, part: "all", lens: [0, 0] };
          this.paint(film);
          this.pass = null;
          this.loader.pump();
          // the ground of this picture first; what is still missing after a while comes with a later one
          const g = this.globes.get(v.pose.body);
          if (k === 0 && (this.loader.busy > 0 || this.skins.busy || this.litter.busy || (g && !g.settled)) && performance.now() - waited < (n === 0 ? 30000 : stood > 8 ? 700 : 2500)) {
            const from = performance.now();
            do await pause();
            while (performance.now() - from < 60);
            k = -1;
            continue;
          }
          if (k === 0) stood = performance.now() - waited > 650 ? stood + 1 : 0;
          if (k < o.passes - 1) await finished();
        }
        o.take(c, n);
        this.speaker.note(Math.abs(rate - 1) < 0.06);
        await finished();
        await o.next?.();
        et += rate * step;
        film += step * 1000 - (o.passes > 1 ? (step * 500 * (o.passes - 1)) / o.passes : 0);
      }
      return n;
    } finally {
      wall.now = () => performance.now();
      this.pass = null;
      p.bare = false;
      this.posing = this.filming = false;
      this.settings.labels = labels;
      c.style.objectFit = c.style.background = "";
      this.resized = "";
      this.refined = 0;
      this.hadOne = false;
      this.clock.leave(et);
      this.clock.change(before.rate, false);
      this.auto = before.auto;
      v.stop();
      breath.port1.close();
      this.wake(3);
    }
  }

  private shadowSize(n: number): void {
    this.light.shadow.mapSize.set(n, n);
    this.light.shadow.map?.dispose();
    this.light.shadow.map = null;
  }

  /** Metres to what stands in the middle of the view. */
  private sight(): number {
    const v = this.view;
    const u = this.under(v.width / 2, v.height / 2);
    const s = u.structure ? this.standing.get(u.structure) : undefined;
    if (s) return Math.max(3, len(sub(s.local, v.local)));
    if (u.ground) return Math.max(3, len(sub(place(this.shapes.get(u.ground.body)!, u.ground.lat, u.ground.lon, u.ground.height), v.local)));
    return 400;
  }

  /** How smoothly the view has moved under the hand so far; null before there is enough to say. */
  felt(): Record<string, unknown> | null {
    return this.movedCount < 200 ? null : { ...this.told([...this.moved]), pictures: this.movedCount };
  }

  /** What this machine's graphics can do, measured here (gate G1). */
  async examine(seconds = 4): Promise<Record<string, unknown>> {
    const times: number[] = [];
    let last = performance.now();
    const end = last + seconds * 1000;
    while (performance.now() < end) {
      this.wake();
      await new Promise((r) => requestAnimationFrame(r));
      const now = performance.now();
      times.push(now - last);
      last = now;
    }
    return this.told(times);
  }

  private told(times: number[]): Record<string, unknown> {
    const gl = this.renderer.getContext();
    const names = gl.getExtension("WEBGL_debug_renderer_info");
    times.sort((a, b) => a - b);
    const at = (p: number): number => times[Math.min(times.length - 1, Math.floor(times.length * p))] ?? 0;
    const memory = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
    return {
      renderer: names ? gl.getParameter(names.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), vendor: names ? gl.getParameter(names.UNMASKED_VENDOR_WEBGL) : "",
      webgl: gl.getParameter(gl.VERSION), webgpu: "gpu" in navigator, depth: this.renderer.capabilities.reversedDepthBuffer ? "reversed" : "logarithmic",
      largestTexture: this.renderer.capabilities.maxTextureSize, screen: `${screen.width}x${screen.height}@${window.devicePixelRatio}`, drawn: `${this.o.canvas.width}x${this.o.canvas.height}`,
      quality: this.quality.id, pace: this.settings.autoQuality ? this.pace.level : null, sharpness: this.finish.ratio, place: `${this.view.pose.body} ${this.view.pose.lat.toFixed(3)} ${this.view.pose.lon.toFixed(3)} ${Math.round(this.view.pose.range)}`, frames: times.length, frame_ms_median: +at(0.5).toFixed(2), frame_ms_p95: +at(0.95).toFixed(2), frame_ms_worst: +at(1).toFixed(2),
      triangles: this.renderer.info.render.triangles, calls: this.renderer.info.render.calls, browser: navigator.userAgent, heap_mb: memory ? Math.round(memory.usedJSHeapSize / 1e6) : null, page: location.host,
    };
  }

  /** For the automatic tests. */
  get probe(): { status: Status | null; pose: Pose; idle: boolean; failures: number; structures: number; info: unknown } {
    return { status: this.status, pose: this.view.pose, idle: this.loader.busy === 0 && this.dirty === 0, failures: this.loader.failures, structures: [...this.standing.values()].filter((s) => s.body && s.root.parent).length, info: this.renderer.info.render };
  }

  radius(id: string): number {
    return this.worlds.get(id)?.radii[0] ?? 0;
  }

  /** The place on a world where the Sun is overhead now. */
  sunlit(id: string): { lat: number; lon: number } {
    const c = this.centre(id);
    if (!c) return { lat: 0, lon: 0 };
    const s = rotate(conj(this.turnOf(id)), this.sunOf(id));
    return { lat: Math.asin(clamp(s[2], -1, 1)) * DEG, lon: Math.atan2(s[1], s[0]) * DEG };
  }

  /** Where to hover over a world so that the camera looks away from a point of the sky (degrees, J2000). */
  against(id: string, ra: number, dec: number): { lat: number; lon: number } {
    const s = rotate(conj(this.turnOf(id)), mul(normal(dec, ra), -1));
    return { lat: Math.asin(clamp(s[2], -1, 1)) * DEG, lon: Math.atan2(s[1], s[0]) * DEG };
  }

  /** Which way to look to see the Sun from the ground: compass heading and height above the horizon. */
  sunFrom(body: string, lat: number, lon: number): { heading: number; height: number } {
    if (!this.centre(body)) return { heading: 0, height: 0 };
    const s = rotate(conj(this.turnOf(body)), this.sunOf(body));
    const { e, n, u } = eastNorthUp(lat, lon);
    return { heading: Math.atan2(dot(s, e), dot(s, n)) * DEG, height: Math.asin(clamp(dot(s, u), -1, 1)) * DEG };
  }

  placeOf(structure: string): { body: string; lat: number; lon: number } | null {
    const i = this.structures.find((x) => x.id === structure);
    const s = i && this.sites.find((x) => x.id === i.siteId);
    return s ? { body: s.body, ...offset(this.radius(s.body), s.lat, s.lon, i.east, i.north) } : null;
  }

  heightAt(body: string, lat: number, lon: number): number {
    return this.globes.get(body)?.heightAt(lat, lon) ?? 0;
  }
}

function heightOf(s: Shape, p: V3): number {
  const r = len(p);
  const n = mul(p, 1 / r);
  return r - 1 / Math.sqrt((n[0] * n[0] + n[1] * n[1]) / (s.a * s.a) + (n[2] * n[2]) / (s.b * s.b));
}

function locateLat(s: Shape, p: V3): number {
  const e2 = 1 - (s.b * s.b) / (s.a * s.a);
  const rho = Math.hypot(p[0], p[1]);
  let lat = Math.atan2(p[2], rho * (1 - e2));
  for (let i = 0; i < 4; i++) {
    const n = s.a / Math.sqrt(1 - e2 * Math.sin(lat) ** 2);
    lat = Math.atan2(p[2] + e2 * n * Math.sin(lat), rho);
  }
  return lat * DEG;
}
