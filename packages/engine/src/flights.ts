/** Plays a calculated flight back as it happened, from the pad to wherever it ends: the parts that are left, their flames, the smoke at the pad and the path. */

import * as THREE from "three";
import { Gear, HomeTrack, HomeWay, onWay, paceHome } from "./homing";
import { Loud } from "./sound";
import { Model, Models, PartShow, StackRow, flat, level, pose } from "./builds";
import { Shape, locate } from "./geo";
import { PadNow } from "./pads";
import { Q4, V3, add, basis, clamp, conj, cross, dot, finer, hermite, len, lerp, mix, mul, normal3, rotate, smooth, sub, unit } from "./math";
import * as S from "./shaders";
import { Track } from "./sky";

/** A piece of the way within the reach of one world. `fixed`: along axes that turn with it, `stars`: along the axes of the stars. */
export interface Stretch {
  world: string;
  frame: "fixed" | "stars";
  kind: "climb" | "coast" | "burn" | "descent" | "ground" | "ascent" | "entry" | "wait" | "approach";
  name: string;
  t: number[];
  path: V3[];
  /** Velocities at the same moments: with them the way between two points is exact. */
  v?: V3[];
  speed: number[];
  mass: number | number[];
  height?: number[];
  air_speed?: number[];
  g?: number[];
  q?: number[];
  /** Degrees between the rocket and the air stream, when it climbs in a wind. */
  slant?: number[];
  push?: number[];
  nose?: V3[] | null;
  heat?: number[];
  stage?: number[];
  /** The last way to another craft: how far it still is from the port, which end of the ship touches it, and whose port it is. */
  far?: number[];
  touch?: "nose" | "tail";
  to?: string;
}

export interface FlightEvent { t: number; kind: string; what: string; stack?: string[]; name?: string; part?: string; stage?: number | null; turned?: string[]; speed?: number }
interface Drop { part: number | "fairing"; booster: boolean; all: boolean; t0: number; t: number[]; path: V3[]; lands: boolean; which?: number; v?: V3[]; nose?: V3[]; height?: number[]; speed?: number[]; home?: HomeWay }

/** Who hears the craft: how long a word takes to it, and when nobody hears it. */
export interface Signal {
  t: number[]; delay_s: number[]; total_s: number; silent_s: number; farthest_m: number;
  silent: { from: number; to: number; why: "earth" | "moon" | "mars" | "glow" }[];
  networks: { network: string; share: number; stations: { id: string; name: string; hours: number }[] }[];
}

/** What the flight costs the people on board. */
export interface Aboard {
  crew: number; days: number; own_days: number; dose_msv: [number, number]; career_msv: number; storm_msv: [number, number]; belts: number;
  parts: { where: string; days: number; msv: [number, number] }[];
  needs: { oxygen_kg: number; water_kg: number; food_kg: number; carbon_kg: number };
  ship?: { name: string; person_days: number; used: number; enough: boolean };
}

export interface FlightFile {
  version: number;
  ok: boolean;
  why: string;
  stretches: Stretch[];
  events: FlightEvent[];
  climb?: { dropped: Drop[]; seconds: number };
  others: { name: string; world: string; t: number[]; path: V3[]; v?: V3[]; touch?: "top" | "bottom"; turned?: boolean }[];
  orbit?: { world: string; period_s: number; path: V3[] } | null;
  signal?: Signal | null;
  aboard?: Aboard | null;
  sound?: Loud | null;
}

/** Where the shapes are: the rocket, and every part of what it carries by its name. */
export interface Outfit { rocket: { url: string } | null; parts: Record<string, PartShow>; waiting: Record<string, string[]>; start: string[] }

export interface FlightShow {
  id: string;
  name: string;
  /** TDB seconds past J2000 at lift-off. */
  liftoff: number;
  file: FlightFile;
  outfit: Outfit;
}

export interface FlightNow {
  t: number;
  phase: "waiting" | Stretch["kind"] | "orbit" | "down" | "return";
  /** What this piece of the way is called. */
  name: string;
  world: string;
  height: number;
  /** What the owner reads: metres above the pad while climbing, above the world's reference level elsewhere. */
  shown: number;
  /** Metres per second: relative to the stars, or to the ground where the piece is told that way. */
  speed: number;
  /** Relative to the air (or to the ground where there is none); known only during the climb. */
  air: number | null;
  downrange: number;
  stage: number;
  g: number | null;
  /** Which piece of the way this is, and how long it lasts, seconds. */
  stretch: number;
  lasts: number;
  /** Metres to the port, on the last way to another craft. */
  port: number | null;
  /** Something is seen now that asks for the camera beside the craft, even in the middle of a long way. */
  busy: boolean;
  /** What flies now: the rocket, or the parts of the craft that are left. */
  craft: string;
}

/** A plane that cuts nothing: with two planes on every part, one drawing program serves them all. */
/** A flame. It adds its light, and hides a part of what is behind it. */
export function plumeOf(noise: THREE.Texture): THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> {
  const m = new THREE.Mesh(new THREE.BoxGeometry(2, 1, 2).translate(0, -0.5, 0) as THREE.BufferGeometry, new THREE.ShaderMaterial({
    vertexShader: S.PLUME_VERT, fragmentShader: S.PLUME_FRAG, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: {
      uTime: { value: 0 }, uShow: { value: 0 }, uThin: { value: 0 }, uNoise: { value: noise }, uSeed: { value: 0 }, uGround: { value: 9 },
      uEyeAt: { value: new THREE.Vector3() }, uSize: { value: new THREE.Vector2(1, 1) }, uOuter: { value: new THREE.Vector3(...FLAMES.kerosene!.outer) }, uInner: { value: new THREE.Vector3(...FLAMES.kerosene!.inner) }, uStuff: { value: new THREE.Vector2(1, 1) },
    },
  }));
  m.frustumCulled = false;
  return m;
}

/** How high above the ground the tower holds a booster that comes back; the same as in `simulation/flights.py`. */
const CAUGHT = 20;

export const UNCUT = new THREE.Plane(new THREE.Vector3(0, 1, 0), 1e12);
const PUFFS = 260;
const PAD = 150;
/** Parts that stay folded until the craft is free of its rocket. */
const FOLDED = new Set(["wing", "leg"]);
const CANOPY = 0xf0803c;

/** One thing that can fly alone: a stage of the rocket or a part of the craft. */
interface Unit {
  name: string;
  group: THREE.Group;
  /** Where it begins and ends in its own shape. */
  low: number;
  high: number;
  radius: number;
  look: string;
  port: { at: V3; ahead: V3; across: V3 } | null;
  /** Meshes by what they belong to. */
  pieces: Map<string, THREE.Object3D[]>;
}

/** What a flame looks like by what burns: colours, how bright it is in thick and in thin air, its length in widths, and the trail it leaves. Drawn after films of launches, not measured. */
const FLAMES: Record<string, { outer: V3; inner: V3; thick: number; thin: number; long: number; trail: number }> = {
  kerosene: { outer: [1, 0.4, 0.09], inner: [1, 0.82, 0.5], thick: 0.62, thin: 1, long: 30, trail: 0.7 },
  methane: { outer: [0.92, 0.36, 0.42], inner: [0.86, 0.72, 1], thick: 0.42, thin: 0.9, long: 26, trail: 0.35 },
  hydrogen: { outer: [0.75, 0.42, 0.4], inner: [0.82, 0.8, 1], thick: 0.16, thin: 0.6, long: 20, trail: 0.2 },
  storable: { outer: [1, 0.42, 0.16], inner: [1, 0.74, 0.52], thick: 0.32, thin: 0.9, long: 22, trail: 0.25 },
  solid: { outer: [1, 0.5, 0.16], inner: [1, 0.9, 0.7], thick: 1.1, thin: 1.4, long: 32, trail: 1.5 },
};
const flame = (r: StackRow | null | undefined): (typeof FLAMES)[string] => FLAMES[r?.fuel ?? ""] ?? FLAMES.kerosene!;

/** Something of the rocket that has left it. */
interface Piece { group: THREE.Group; drop: Drop; middle: number; away: [number, number]; local: THREE.Plane[]; planes: THREE.Plane[]; spin: [number, number]; nose?: V3 }

/** A stage that comes back and lands. */
interface Homing { drop: HomeTrack; row: StackRow; group: THREE.Group; planes: THREE.Plane[]; local: THREE.Plane[]; gear: Gear; plume: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>; lamp: THREE.PointLight; side: V3; long: number; first: V3 }

/** Something of the craft that is left behind: it drifts away, falls, or stays on the ground. */
interface Leaving { names: string[]; t: number; until: number; how: "drift" | "fall" | "rise" | "stay"; pieces?: string[]; group: THREE.Group; at?: V3; middle: number }

export class FlightPlayer {
  readonly group = new THREE.Group();
  private tracks: { track: Track; of: Stretch; from: number; to: number }[] = [];
  private ring: Track | null = null;
  private rocket = new THREE.Group();
  private hull: Unit | null = null;
  private rows: StackRow[] = [];
  private nose: { low: number; high: number; radius: number; floor: number } | null = null;
  private top = 0;
  private units = new Map<string, Unit>();
  private plume: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  /** The glowing air behind a craft that comes down fast. */
  private glow: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private puffs: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial>;
  private canopies = new THREE.Group();
  private lamp = new THREE.PointLight(0xff8a3c, 0, 900, 2);
  /** How brightly the engine burns now, and where (world's own axes). */
  blaze = 0;
  blazeAt: V3 = [0, 0, 0];
  private spots: Float32Array;
  private looks: Float32Array;
  private pieces: Piece[] = [];
  private homes: Homing[] = [];
  /** Which stage on its way back the camera stays with; null: the craft itself. */
  subject: number | null = null;
  private leaving: Leaving[] = [];
  private others = new Map<string, { group: THREE.Group; names: string[]; from: number }>();
  private jets: { mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>; row: StackRow }[] = [];
  private stacks: { t: number; names: string[] }[] = [];
  private orbitAt = Infinity; // when the climb is over and the parts stand for themselves
  private freeAt = Infinity; // when the craft leaves the last stage
  private topAt = Infinity; // when the nose or the escape tower is let go
  private burns = new Map<number, [number, number]>(); // by stage: from when to when it burns
  private chutes: { t: number; until: number; many: number; wide: number }[] = [];
  private ready = false;
  private made: THREE.Material[] = [];
  private dust: THREE.Color;
  /** When it strikes the ground instead of landing on it: from then on there is no craft any more, only what the blow throws up. */
  private struck: { t: number; speed: number; dust: THREE.Color } | null = null;
  private back = new THREE.Matrix4();
  readonly end: number;
  /** The world within whose reach the craft is now. */
  world: string;
  /** Where the craft is, in that world's own axes; and the middle of what is left of it, at which the camera looks. */
  local: V3 = [0, 0, 0];
  focus: V3 = [0, 0, 0];
  axis: V3 = [0, 0, 1];
  /** How long the thing that flies is now, metres. */
  tall = 40;
  now: FlightNow;
  /** For a film: no line of the way beside the craft. */
  bare = false;

  constructor(readonly show: FlightShow, private airless: (world: string) => boolean, noise: THREE.Texture, tint: (world: string) => number) {
    const f = show.file;
    const first = f.stretches[0]!;
    this.world = first.world;
    this.end = Math.max(...f.stretches.map((s) => s.t.at(-1)!));
    this.now = { t: 0, phase: "waiting", name: "", world: this.world, height: 0, shown: 0, speed: 0, air: null, downrange: 0, stage: 0, g: null, stretch: 0, lasts: 0, busy: false, port: null, craft: show.name };
    this.local = this.focus = first.path[0]!;
    this.dust = new THREE.Color(tint(first.world));
    const hit = show.file.events.find((x) => x.kind === "crashed");
    if (hit) this.struck = { t: hit.t, speed: hit.speed ?? 100, dust: new THREE.Color(tint(show.file.stretches.at(-1)!.world)) };
    for (const s of f.stretches) {
      if (s.kind === "ground" || s.kind === "wait" || s.path.length < 2) continue;
      const colour = s.kind === "burn" ? 0xff6a3c : s.frame === "fixed" ? 0xffb35c : 0x8fc7ff;
      const track = new Track(finer(s.path, s.path.length > 500 ? 1 : 4).flat(), colour, -1);
      this.group.add(track.line);
      this.tracks.push({ track, of: s, from: s.t[0]!, to: s.t.at(-1)! });
    }
    if (f.orbit && f.ok) {
      this.ring = new Track(finer(f.orbit.path, 4, true).flat(), 0x7ce0c0, 0, true);
      this.group.add(this.ring.line);
    }
    this.read();
    const flame = (): THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> => {
      const m = plumeOf(noise);
      m.renderOrder = 40;
      m.visible = false;
      return m;
    };
    this.plume = flame();
    this.glow = flame();
    this.glow.rotation.x = Math.PI;
    this.flame = flame;
    this.rocket.matrixAutoUpdate = false;
    this.rocket.add(this.plume, this.glow, this.lamp, this.canopies);
    this.group.add(this.rocket);
    const q = new THREE.InstancedBufferGeometry();
    const plane = new THREE.PlaneGeometry(2, 2);
    q.setIndex(plane.index);
    q.setAttribute("position", plane.getAttribute("position"));
    this.spots = new Float32Array(PUFFS * 4);
    this.looks = new Float32Array(PUFFS * 2);
    q.setAttribute("place", new THREE.InstancedBufferAttribute(this.spots, 4).setUsage(THREE.DynamicDrawUsage));
    q.setAttribute("look", new THREE.InstancedBufferAttribute(this.looks, 2).setUsage(THREE.DynamicDrawUsage));
    this.puffs = new THREE.Mesh(q, new THREE.ShaderMaterial({
      vertexShader: S.PUFF_VERT, fragmentShader: S.PUFF_FRAG, transparent: true, depthWrite: false,
      uniforms: { uTint: { value: new THREE.Vector3() }, uSunTint: { value: new THREE.Vector3() }, uSoft: { value: new THREE.Vector3() }, uSunWay: { value: new THREE.Vector3() }, uTop: { value: new THREE.Vector3(0, 0, 1) }, uFlame: { value: new THREE.Vector4() }, uNoise: { value: noise } },
    }));
    this.puffs.frustumCulled = false;
    this.puffs.matrixAutoUpdate = false;
    this.puffs.renderOrder = 30;
    this.group.add(this.puffs);
  }

  private flame: () => THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;

  /** What the list of events says about who flies when. */
  private read(): void {
    const { file: f, outfit } = this.show;
    if (outfit.start.length) this.stacks.push({ t: -1e12, names: outfit.start });
    const lit = new Map<number, number>();
    for (const e of f.events) {
      if (e.stack) this.stacks.push({ t: e.t, names: e.stack });
      if (e.kind === "orbit" && e.t < this.orbitAt) this.orbitAt = e.t;
      if (e.kind === "fairing off") this.topAt = Math.min(this.topAt, e.t);
      if (e.kind === "lit" && e.stage != null) lit.set(e.stage, e.t);
      if (["dropped", "boosters off", "burnt out", "lost"].includes(e.kind) && e.stage != null && !this.burns.has(e.stage)) this.burns.set(e.stage, [lit.get(e.stage) ?? -2.2, e.t]);
      if (e.kind === "chute") {
        const main = /main|^parachute/i.test(e.what);
        this.chutes.forEach((c) => (c.until = Math.min(c.until, e.t)));
        this.chutes.push({ t: e.t, until: Infinity, many: /^main/i.test(e.what) ? 3 : 1, wide: main ? 1 : 0.32 });
      }
      if (e.kind === "landed" || (e.kind === "drop" && /parachute/.test(e.what))) this.chutes.forEach((c) => (c.until = Math.min(c.until, e.t)));
    }
    const climb = f.stretches[0]!.kind === "climb" ? f.stretches[0]! : null;
    if (climb) {
      const over = climb.t.at(-1)!;
      for (const [s, t] of lit) if (!this.burns.has(s)) this.burns.set(s, [t, over]);
      const only = climb.stage?.at(-1);
      if (only !== undefined && !this.burns.has(only)) this.burns.set(only, [lit.get(only) ?? -2.2, over]);
      this.orbitAt = Math.min(this.orbitAt, f.stretches.length > 1 ? over : Infinity);
      this.freeAt = this.stacks.find((s, i) => i > 0 && s.names[0] !== this.stacks[0]!.names[0])?.t ?? Infinity;
    } else this.orbitAt = this.freeAt = -Infinity;
  }

  /** Everything that will ever be seen of this flight, shown at once: for preparing it, not for looking at. */
  rehearse(on: boolean): void {
    this.group.traverse((o) => {
      if (on) {
        o.userData.was = o.visible;
        o.visible = true;
      } else if ("was" in o.userData) {
        o.visible = o.userData.was as boolean;
        delete o.userData.was;
      }
    });
  }

  /** Fetch the shapes and put them on. A part whose shape cannot be read is simply not seen. */
  async wear(models: Models, api: string, copy: (m: THREE.Material) => THREE.Material): Promise<void> {
    const { outfit, file } = this.show;
    const read = (url: string): Promise<Model | null> => models.get(api + url).catch(() => null);
    const [rocket, ...parts] = await Promise.all([outfit.rocket ? read(outfit.rocket.url) : null, ...Object.values(outfit.parts).map((p) => read(p.url))]);
    if (rocket) this.dressRocket(rocket, copy);
    Object.entries(outfit.parts).forEach(([name, p], i) => {
      const m = parts[i];
      if (m) this.units.set(name, this.unit(name, m, p.look, copy));
    });
    // what is let go in space or on the ground
    let before: string[] = this.stacks[0]?.names ?? [];
    for (const e of file.events) {
      if (!e.stack && e.kind !== "drop") continue;
      const after = e.stack ?? before;
      const gone = before.filter((n) => !after.includes(n));
      if (e.kind === "split" && e.name) {
        this.wait(e.name, gone, e.t);
        // whoever stays without a path of its own is seen falling behind
        if (gone.length && !file.others.some((o) => o.name === e.name && o.t.at(-1)! > e.t + 5)) this.leave({ names: gone, t: e.t, until: e.t + 900, how: "drift" });
      }
      else if (e.kind === "drop") {
        const landed = file.events.some((x) => x.kind === "landed" && x.t <= e.t) && file.stretches.some((s) => s.kind === "ground" && s.t[0]! <= e.t && e.t <= s.t.at(-1)! + 1);
        const air = file.stretches.some((s) => s.kind === "entry" && s.t[0]! < e.t && e.t <= s.t.at(-1)!);
        if (gone.length) this.leave({ names: gone, t: e.t, until: landed ? Infinity : e.t + 900, how: landed ? "stay" : "drift" });
        else if (air && /shield/i.test(e.what)) this.leave({ names: after.slice(0, 1), pieces: ["shield"], t: e.t, until: e.t + 90, how: "fall" });
        else if (air && /shell/i.test(e.what)) this.leave({ names: after.slice(0, 1), pieces: ["back"], t: e.t, until: e.t + 60, how: "rise" });
      }
      before = after;
    }
    for (const [name, names] of Object.entries(outfit.waiting)) this.wait(name, names, -Infinity);
    const canopy = new THREE.SphereGeometry(1, 20, 8, 0, Math.PI * 2, 0, Math.PI * 0.42) as THREE.BufferGeometry;
    const cloth = new THREE.MeshStandardMaterial({ color: CANOPY, roughness: 0.9, side: THREE.DoubleSide });
    const cord = new THREE.LineBasicMaterial({ color: 0xd8d2c4, transparent: true, opacity: 0.6 });
    this.made.push(cloth, cord);
    for (let i = 0; i < 3; i++) {
      const g = new THREE.Group();
      const rim: number[] = [];
      for (let k = 0; k < 14; k++) {
        const a = (k / 14) * Math.PI * 2;
        rim.push(Math.sin(Math.PI * 0.42) * Math.cos(a), Math.cos(Math.PI * 0.42), Math.sin(Math.PI * 0.42) * Math.sin(a), 0, -3.4, 0);
      }
      g.add(new THREE.Mesh(canopy, cloth), new THREE.LineSegments(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(rim, 3)), cord));
      this.canopies.add(g);
    }
    this.ready = true;
  }

  private unit(name: string, m: Model, look: string, copy: (m: THREE.Material) => THREE.Material): Unit {
    const group = m.scene.clone(true);
    const known = new Map<THREE.Material, THREE.Material>();
    const pieces = new Map<string, THREE.Object3D[]>();
    group.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const was = o.material as THREE.Material;
      let mine = known.get(was);
      if (!mine) {
        known.set(was, (mine = copy(was)));
        this.made.push(mine);
      }
      o.material = mine;
      const b = ((o.geometry as THREE.BufferGeometry).userData.belongs as string | undefined) ?? "";
      pieces.set(b, [...(pieces.get(b) ?? []), o]);
    });
    const p = m.facts?.part;
    const holder = new THREE.Group();
    holder.add(group);
    holder.visible = false;
    this.rocket.add(holder);
    return { name, group: holder, low: 0, high: p?.high ?? m.box.max.y, radius: p?.radius ?? Math.max(m.box.max.x, m.box.max.z), look, pieces, port: p?.port ? { at: flat(p.port.at), ahead: flat(p.port.ahead), across: flat(p.port.across) } : null };
  }

  private dressRocket(m: Model, copy: (m: THREE.Material) => THREE.Material): void {
    const st = m.facts?.stack;
    const size = m.box.getSize(new THREE.Vector3());
    this.rows = st?.parts ?? [{ id: "stage0_", stage: 0, booster: false, low: 0, high: m.box.max.y, radius: Math.min(size.x, size.z) / 2, engines: 1, nozzle: 0.3 * size.x, rings: [[1, 0]], jet: 0 }];
    this.nose = st?.nose ?? null;
    this.top = (st?.top ?? m.box.max.y) + (st?.ring ?? 0);
    this.hull = this.unit("", m, "stage", copy);
    // one set of materials for each piece that is cut out of the whole by its own planes
    const part = (planes: THREE.Plane[], keep: (belongs: string) => boolean): THREE.Group => {
      const g = m.scene.clone(true);
      const gone: THREE.Object3D[] = [];
      g.traverse((o) => {
        if (!(o instanceof THREE.Mesh)) return;
        if (!keep((o.geometry as THREE.BufferGeometry).userData.belongs ?? "")) return void gone.push(o);
        this.made.push((o.material = copy(o.material as THREE.Material)));
        (o.material as THREE.Material).clippingPlanes = planes;
        (o.material as THREE.Material).side = THREE.DoubleSide;
      });
      gone.forEach((o) => o.removeFromParent());
      return g;
    };
    const cutOut = (o: { drop: Drop; middle: number; away: [number, number]; local: THREE.Plane[]; keep: (b: string) => boolean }): void => {
      const planes = o.local.map((p) => p.clone());
      while (planes.length < 2) planes.push(UNCUT);
      const group = new THREE.Group();
      group.matrixAutoUpdate = false;
      group.add(part(planes, o.keep));
      group.visible = false;
      this.group.add(group);
      const n = this.pieces.length;
      this.pieces.push({ drop: o.drop, middle: o.middle, away: o.away, local: o.local, group, planes, spin: [0.11 + 0.05 * n, 0.6 + n] });
    };
    for (const d of this.show.file.climb?.dropped ?? []) {
      if (d.part === "fairing") {
        if (this.nose) for (const s of [1, -1]) cutOut({ drop: d, middle: (this.nose.low + this.nose.high) / 2, away: [s, 0], local: [new THREE.Plane(new THREE.Vector3(s, 0, 0), 0)], keep: (b) => b === "nose" });
        continue;
      }
      const row = this.rows.find((x) => x.stage === d.part);
      if (!row) continue;
      if (d.home && d.nose && d.v) {
        this.bring(d as Drop & HomeTrack, row, part, copy);
        continue;
      }
      const own = row.id.slice(0, -1);
      if (d.all) {
        const above = new Set(this.rows.filter((x) => x.stage >= (d.part as number)).map((x) => x.id.slice(0, -1)));
        cutOut({ drop: d, middle: (row.low + this.top) / 2, away: [0, 0], local: [], keep: (b) => above.has(b) || (b === "nose" && d.t0 < this.topAt) });
      } else if (row.booster) {
        const n = row.count ?? 2;
        for (let i = 0; i < n; i++) {
          // a slice of the circle for each booster
          const a = (i / n) * Math.PI * 2;
          const h = Math.PI / n;
          const side = (x: number, sign: number): THREE.Plane => new THREE.Plane(new THREE.Vector3(-Math.sin(x) * sign, 0, -Math.cos(x) * sign), 0);
          cutOut({ drop: d, middle: (row.low + row.high) / 2, away: [Math.cos(a), -Math.sin(a)], local: n === 2 ? [new THREE.Plane(new THREE.Vector3(Math.cos(a), 0, -Math.sin(a)), 0)] : [side(a - h, 1), side(a + h, -1)], keep: (b) => b === own });
        }
      } else cutOut({ drop: d, middle: (row.low + row.high) / 2, away: [0, 0], local: [], keep: (b) => b === own });
    }
    for (const row of this.rows) {
      if (!row.booster || (row.count ?? 0) > 6) continue;
      for (let i = 0; i < row.count!; i++) {
        const mesh = this.flame();
        const a = (i / row.count!) * Math.PI * 2;
        mesh.position.set(Math.cos(a) * row.ring!, row.jet + 0.2, -Math.sin(a) * row.ring!);
        this.rocket.add(mesh);
        this.jets.push({ mesh, row });
      }
    }
  }

  /** One stage that lands: its own shape, with legs, fins and a flame. */
  private bring(d: Drop & HomeTrack, row: StackRow, part: (planes: THREE.Plane[], keep: (belongs: string) => boolean) => THREE.Group, copy: (m: THREE.Material) => THREE.Material): void {
    const own = row.id.slice(0, -1);
    const n = row.count ?? 1;
    const i = d.which ?? 0;
    const a = (i / n) * Math.PI * 2;
    const h = Math.PI / n;
    const slice = (x: number, sign: number): THREE.Plane => new THREE.Plane(new THREE.Vector3(-Math.sin(x) * sign, 0, -Math.cos(x) * sign), 0);
    const local = !row.booster ? [] : n === 2 ? [new THREE.Plane(new THREE.Vector3(Math.cos(a), 0, -Math.sin(a)), 0)] : [slice(a - h, 1), slice(a + h, -1)];
    const planes = local.map((p) => p.clone());
    while (planes.length < 2) planes.push(UNCUT);
    const side: V3 = row.booster ? [Math.cos(a) * row.ring!, 0, -Math.sin(a) * row.ring!] : [0, 0, 0];
    const group = new THREE.Group();
    group.matrixAutoUpdate = false;
    group.visible = false;
    const body = part(planes, (b) => b === own);
    body.position.set(-side[0], -row.low, -side[2]);
    const long = row.high - row.low;
    const gear = new Gear(d.home, row.radius, long, copy);
    const plume = this.flame();
    const lamp = new THREE.PointLight(0xff8a3c, 0, 900, 2);
    group.add(body, gear.group, plume, lamp);
    this.group.add(group);
    if (gear.ship) this.group.add(gear.ship);
    this.homes.push({ drop: d, row, group, planes, local, gear, plume, lamp, side, long, first: d.nose[0]! });
  }

  /** The real pad from which this flight rises: how far the drawn rocket stands from the calculated point, because of the deck it stands on. */
  seat: { key: string; move: V3 } | null = null;

  /** Whether the stage that is watched comes back to the tower of its pad. */
  get catching(): boolean {
    return this.subject !== null && this.homes[this.subject]?.drop.home.by === "tower";
  }

  /** What the towers of its pad have to know. */
  padNow(): PadNow {
    const t = this.now.t;
    const x = this.homes.find((h) => h.drop.home.by === "tower");
    const radius = this.rows[0]?.radius ?? 2;
    return { t: t < -5 ? -5 : t, radius, home: x && t > x.drop.t0 ? { left: x.drop.t0 + x.drop.t.at(-1)! - t, foot: Math.max(0, onWay(x.drop, t - x.drop.t0).height) + CAUGHT, long: x.long, radius: x.row.radius } : null };
  }

  /** Where the ground is paved: the pad, and the landing places on land that belong to it. */
  get paved(): V3[] {
    const first = this.show.file.stretches[0];
    return [...(first?.kind === "climb" ? [first.path[0]!] : []), ...this.homes.filter((x) => x.drop.home.to === "pad").map((x) => x.drop.path.at(-1)!)];
  }

  /** The stages that come back, by name. */
  get returns(): { name: string; from: number; to: number }[] {
    return this.homes.map((x) => ({ name: x.drop.home.stage, from: x.drop.t0, to: x.drop.t0 + x.drop.t.at(-1)! }));
  }

  /** Seconds until the stage that is watched stands; null when none is. */
  get touchdown(): number | null {
    const x = this.subject === null ? undefined : this.homes[this.subject];
    return x ? x.drop.t0 + x.drop.t.at(-1)! - this.now.t : null;
  }

  /** Where the foot of a returning stage is, which way its nose points, and what it does. */
  private homeAt(x: Homing, t: number): ReturnType<typeof onWay> & { middle: V3; age: number } {
    const d = x.drop;
    const age = t - d.t0;
    const s = onWay(d, age);
    const world = this.show.file.stretches[0]!.world;
    const up = normal3(s.at);
    let foot = s.at;
    if (d.home.to !== "sea") foot = this.settled(world, foot, d.path.at(-1)!);
    if (d.home.by === "tower") foot = add(foot, mul(up, CAUGHT * (1 - smooth(60, 6000, s.height)))); // the end of its way is no ground: it hangs between the arms
    foot = add(foot, mul(up, x.gear.stands * smooth(900, 100, s.height)));
    // it turns round its middle; close to the ground it is its foot that follows the way
    const half = x.long / 2;
    const middle = add(foot, mul(age < 20 ? x.first : unit(mix(x.first, s.nose, smooth(20, 70, age))), half));
    return { ...s, middle, age };
  }

  private home(t: number, turn: THREE.Matrix4, centreOf: (w: string) => V3 | null, time: number, seed: number): void {
    const first = this.show.file.stretches[0]!;
    const c = centreOf(first.world);
    for (const x of this.homes) {
      const age0 = t - x.drop.t0;
      x.group.visible = !!c && this.world === first.world && age0 >= 0;
      if (x.gear.ship) x.gear.ship.visible = !!c && this.world === first.world && t > x.drop.t0 - 30;
      if (!x.group.visible || !c) continue;
      const s = this.homeAt(x, t);
      const end = x.drop.t.at(-1)!;
      const base = sub(s.middle, mul(s.nose, x.long / 2));
      pose(x.group, turn, c, base, FlightPlayer.frame(s.nose));
      if (x.row.booster) { // at first it stands beside the middle stage, and moves off to its side
        const n = Math.hypot(x.side[0], x.side[2]) || 1;
        const out = 1 - smooth(40, 110, s.age);
        const push = 1 + Math.min(s.age * 2.4, 30) / n;
        x.group.matrix.multiply(new THREE.Matrix4().makeTranslation(x.side[0] * push * out, 0, x.side[2] * push * out));
      }
      x.group.updateMatrixWorld(true);
      x.local.forEach((w, j) => x.planes[j]!.copy(w).applyMatrix4(new THREE.Matrix4().copy(x.group.matrixWorld).multiply(new THREE.Matrix4().makeTranslation(-x.side[0], -x.row.low, -x.side[2]))));
      x.gear.set(smooth(end - 9, end - 4.5, s.age), smooth(12, 16, s.age));
      const b = s.burn;
      const slow = b && b.what === "land" && s.speed < 90;
      const many = b ? (slow ? b.engines : b.first) : 0;
      const look = flame(x.row);
      const thin = smooth(4e3, 60e3, s.height);
      const one = x.row.nozzle / 2;
      const w = many ? Math.max(0.35, many <= 1 ? one * 1.25 : Math.min(x.row.radius, one * (1 + Math.sqrt(many)))) : 1;
      const long = w * lerp(look.long * 1.15, 26, thin) * (0.96 + 0.04 * Math.sin(time * 31));
      const high = Math.max(0.1, s.height + x.gear.stands);
      x.plume.position.y = 0.2;
      this.blow(x.plume, w * lerp(1.7, 5.2, thin), long, b ? 1 - 0.35 * thin : 0, thin, seed + 0.13, time, high < long * 1.5 ? Math.max(0.02, (high + 0.4) / long) : 9, look);
      x.lamp.position.y = -Math.min(long * 0.2, high * 0.7) - 0.5;
      x.lamp.intensity = b ? w * w * 900 * (0.93 + 0.07 * Math.sin(time * 47)) * (1 - 0.6 * thin) : 0;
      if (b && this.homes[this.subject ?? -1] === x) { // it lights up the ground beneath it
        this.blaze = (1 - 0.6 * thin) * (0.93 + 0.07 * Math.sin(time * 47));
        this.blazeAt = sub(base, mul(s.nose, Math.min(long * 0.22, high * 0.7)));
        this.width = w;
      }
      if (x.gear.ship) {
        const last = x.drop.path.at(-1)!;
        const up = normal3(last);
        const along = unit(cross([0, 0, 1], up));
        pose(x.gear.ship, turn, c, last, basis(along, up, cross(along, up)));
        x.gear.ship.updateMatrixWorld(true);
      }
    }
  }

  /** A second copy of some parts, one on top of the other, with the materials of the first. */
  private copyOf(names: string[], only?: string[]): { group: THREE.Group; high: number; station: boolean } {
    const group = new THREE.Group();
    group.matrixAutoUpdate = false;
    group.visible = false;
    let y = 0;
    let station = false;
    const last = this.rows.filter((r) => !r.booster).at(-1);
    for (const n of names) {
      const u = this.units.get(n);
      const g = (u ?? (n === this.stacks[0]?.names[0] ? this.hull : null))?.group.clone(true);
      if (!g) continue;
      const hull = !u && last;
      const drop: THREE.Object3D[] = [];
      g.visible = true;
      g.traverse((o) => {
        if (!(o instanceof THREE.Mesh)) return;
        const b = ((o.geometry as THREE.BufferGeometry).userData.belongs as string | undefined) ?? "";
        o.visible = true;
        if (hull ? `${b}_` !== last.id : only ? !only.includes(b) : b === "tower" || (b === "inner" && u?.look === "cone" && !only)) drop.push(o);
      });
      drop.forEach((o) => o.removeFromParent());
      if (u?.port) station = true;
      g.position.set(0, y - (hull ? last.low : 0), 0);
      g.quaternion.identity();
      group.add(g);
      y += hull ? last.high - last.low : (u?.high ?? 0);
    }
    this.group.add(group);
    return { group, high: y, station };
  }

  private wait(name: string, names: string[], from: number): void {
    const c = this.copyOf(names);
    this.others.set(name, { group: c.group, names, from });
  }

  private leave(o: Omit<Leaving, "group" | "middle">): void {
    const c = this.copyOf(o.names, o.pieces);
    this.leaving.push({ ...o, group: c.group, middle: c.high / 2 });
  }

  // -- where it is ---------------------------------------------------------------------------------------------------------------------

  private stretchAt(t: number): Stretch {
    const all = this.show.file.stretches;
    let i = 0;
    while (i < all.length - 1 && t >= all[i]!.t.at(-1)!) i++;
    return all[i]!;
  }

  /** The two known moments round `t` and how far it lies between them. */
  private static span(ts: number[], t: number): { i: number; k: number } {
    let i = 0;
    let hi = ts.length - 1;
    while (hi - i > 1) {
      const m = (i + hi) >> 1;
      if (ts[m]! <= t) i = m;
      else hi = m;
    }
    return { i, k: clamp((t - ts[i]!) / Math.max(1e-6, (ts[i + 1] ?? ts[i]!) - ts[i]!), 0, 1) };
  }

  /** Place and direction on a path that is known at uneven moments. */
  private static along({ t: ts, path, v }: { t: number[]; path: V3[]; v?: V3[] }, t: number): { at: V3; dir: V3; i: number; k: number } {
    const { i, k } = FlightPlayer.span(ts, t);
    if (path.length < 2) return { at: path[0]!, dir: normal3(path[0]!), i: 0, k: 0 };
    const slope = (j: number): V3 => {
      if (v) return v[j]!;
      const a = Math.max(0, j - 1);
      const b = Math.min(path.length - 1, j + 1);
      if (a === j || b === j) return mul(sub(path[b]!, path[a]!), 1 / Math.max(1e-6, ts[b]! - ts[a]!));
      const d0 = ts[j]! - ts[a]!;
      const d1 = ts[b]! - ts[j]!;
      if (d0 < 1e-6 || d1 < 1e-6) return mul(sub(path[b]!, path[a]!), 1 / Math.max(1e-6, d0 + d1));
      return add(mul(sub(path[b]!, path[j]!), d0 / d1 / (d0 + d1)), mul(sub(path[j]!, path[a]!), d1 / d0 / (d0 + d1)));
    };
    const a = path[i]!;
    const b = path[i + 1]!;
    const h = Math.max(1e-6, ts[i + 1]! - ts[i]!);
    const [va, vb] = [slope(i), slope(i + 1)];
    const at = hermite(a, va, b, vb, h, k);
    const ahead = mix(va, vb, k);
    return { at, dir: len(ahead) > 1e-9 ? unit(ahead) : normal3(at), i, k };
  }

  /** During a long stay only the first and the last moment are known: the craft goes round and round between them. */
  private round(s: Stretch, t: number): { at: V3; dir: V3 } {
    const a = s.path[0]!;
    const b = s.path[1]!;
    const all = this.show.file.stretches;
    const before = all[all.indexOf(s) - 1];
    const p = before && before.frame === "stars" && before.path.length > 1 ? before.path.at(-2)! : null;
    const n = unit(p ? cross(p, a) : cross(a, b));
    const w = s.speed[0]! / len(a);
    const T = s.t[1]! - s.t[0]!;
    const goal = Math.atan2(dot(n, cross(a, b)), dot(a, b));
    const turns = Math.round((w * T - goal) / (2 * Math.PI));
    const angle = ((goal + 2 * Math.PI * turns) * (t - s.t[0]!)) / T;
    const side = cross(n, a);
    const at = add(mul(a, Math.cos(angle)), mul(side, Math.sin(angle)));
    return { at: mul(unit(at), lerp(len(a), len(b), (t - s.t[0]!) / T)), dir: unit(cross(n, at)) };
  }

  /** Turning over from one attitude to another. */
  private static swing(a: V3, b: V3, k: number, up: V3): V3 {
    const c = clamp(dot(a, b), -1, 1);
    let n = cross(a, b);
    if (len(n) < 0.02) n = cross(a, Math.abs(dot(a, up)) > 0.95 ? cross(up, [1, 0.3, 0.2]) : up);
    if (len(n) < 1e-6) return b;
    n = unit(n);
    const w = Math.acos(c) * k;
    return unit(add(mul(a, Math.cos(w)), mul(cross(n, a), Math.sin(w))));
  }

  /** Which way the craft points on a stretch: up the rocket. In the stretch's own axes. */
  private attitude(s: Stretch, t: number, dir: V3, at: V3, i: number, k: number): V3 {
    const up = normal3(at);
    if (s.kind === "ground") return up;
    if (s.nose?.length) {
      const n = mix(s.nose[i]!, s.nose[Math.min(i + 1, s.nose.length - 1)]!, k);
      return len(n) > 1e-6 ? unit(n) : up;
    }
    if (s.kind === "entry") return mul(dir, -1);
    if (s.kind === "burn") return s.speed.at(-1)! < s.speed[0]! ? mul(dir, -1) : dir;
    void t;
    return dir;
  }

  /** Everything about a moment that is known without drawing anything: first of all where the camera has to look. */
  move(et: number, turn: (world: string) => Q4): void {
    const f = this.show.file;
    const t = et - this.show.liftoff;
    const n = this.now;
    n.t = t;
    let dir: V3;
    let at: V3;
    let axis: V3;
    let fixed: boolean;
    if (t >= this.end && f.ok && f.orbit) {
      const share = (((t - this.end) / f.orbit.period_s) % 1) * f.orbit.path.length;
      const i = Math.floor(share);
      const [a, b] = [f.orbit.path[i]!, f.orbit.path[(i + 1) % f.orbit.path.length]!];
      at = mul(unit(mix(a, b, share - i)), lerp(len(a), len(b), share - i));
      dir = axis = unit(sub(b, a));
      fixed = false;
      n.phase = "orbit";
      n.stretch = f.stretches.length;
      n.lasts = Infinity;
      n.busy = false;
      n.name = "In orbit";
      n.speed = len(sub(b, a)) / (f.orbit.period_s / f.orbit.path.length);
      n.g = 0;
      this.world = f.orbit.world;
      n.air = null;
    } else {
      const s = this.stretchAt(t);
      n.stretch = f.stretches.indexOf(s);
      n.lasts = s.t.at(-1)! - s.t[0]!;
      n.busy = s.kind === "approach" || f.events.some((e) => e.kind === "docked" && t > e.t - 20 && t < e.t + 40);
      const u = clamp(t, s.t[0]!, s.t.at(-1)!);
      const got = s.kind === "wait" ? { ...this.round(s, u), i: 0, k: 0 } : FlightPlayer.along(s, u);
      ({ at, dir } = got);
      const { i, k } = got;
      const j = Math.min(i + 1, s.t.length - 1);
      axis = this.attitude(s, t, dir, at, i, k);
      const past = f.stretches[f.stretches.indexOf(s) - 1];
      if (s.kind === "descent" && past?.kind === "entry" && past.nose?.length && t < s.t[0]! + 6) axis = FlightPlayer.swing(past.nose.at(-1)!, axis, smooth(s.t[0]!, s.t[0]! + 6, t), normal3(at)); // from its belly on to its tail
      if (s.kind === "climb") axis = t < 4 ? normal3(at) : axis;
      else if (["coast", "wait", "ground"].includes(s.kind)) {
        // it turns over in time for what comes next
        const next = f.stretches[f.stretches.indexOf(s) + 1];
        const T = s.t.at(-1)! - s.t[0]!;
        const early = Math.min(180, 0.25 * T);
        if (next && next.frame === s.frame && s.kind !== "ground" && t > s.t.at(-1)! - early) {
          const p = FlightPlayer.along(next, next.t[0]!);
          axis = FlightPlayer.swing(axis, this.attitude(next, next.t[0]!, p.dir, p.at, 0, 0), smooth(s.t.at(-1)! - early, s.t.at(-1)! - 0.1 * early, t), normal3(at));
        }
      }
      if (s.kind === "entry") {
        // under its parachutes it hangs, whatever the wind does to the way
        const open = this.chutes[0]?.t ?? Infinity;
        if (t > open) axis = unit(mix(axis, normal3(at), smooth(open, open + 12, t)));
      }
      fixed = s.frame === "fixed";
      this.world = s.world;
      if (s.kind === "approach" && s.touch === "nose") at = add(at, mul(axis, -this.standing(this.namesAt(t)) * smooth(s.t[0]!, s.t[0]! + 90, t))); // the path is that of the nose
      else {
        // both are one body now, reckoned from the lower end: what was the port does not jump
        const met = f.events.findLast((e) => e.kind === "docked" && e.t <= t && t < e.t + 240);
        const path = met && f.stretches.find((x) => x.kind === "approach" && x.to === met.name && Math.abs(x.t.at(-1)! - met.t) < 1);
        if (met && path && !this.namesAt(t).some((x) => this.units.get(x)?.port)) {
          const mine = met.turned && f.others.find((o) => o.name === met.name)?.touch === "top" ? met.turned : null;
          const all = this.namesAt(t);
          const other = this.others.get(met.name!)?.names ?? [];
          const below = path.touch === "tail" || mine ? all.filter((x) => other.includes(x)) : all.filter((x) => !other.includes(x));
          at = add(at, mul(axis, -this.standing(below) * (1 - smooth(met.t + 60, met.t + 240, t))));
        }
      }
      if (fixed) at = this.settled(s.world, at, s.kind === "climb" || s.kind === "ascent" ? s.path[0]! : s.path.at(-1)!);
      if (s.kind === "ground" || s.kind === "ascent") {
        // it stands on what it leaves behind, and rises from there
        const foot = this.leaving.filter((l) => l.how === "stay" && l.t <= t && f.stretches.slice(0, n.stretch + 1).some((x) => x.kind === "ground" && x.world === s.world && x.t[0]! <= l.t + 1 && l.t <= x.t.at(-1)! + 1));
        const up = foot.reduce((m, l) => Math.max(m, l.middle * 2), 0);
        if (up) at = add(at, mul(normal3(at), up * (s.kind === "ground" ? 1 : 1 - smooth(50, 2000, s.height ? lerp(s.height[i]!, s.height[j]!, k) : 0))));
      }
      const get = (a?: number[]): number | null => (a ? lerp(a[i]!, a[j]!, k) : null);
      n.phase = t < 0 ? "waiting" : t >= this.end ? "down" : s.kind;
      n.name = s.name;
      n.speed = t < 0 || n.phase === "down" ? 0 : (get(s.speed) ?? 0);
      n.air = s.air_speed ? (t < 0 ? 0 : get(s.air_speed)) : null;
      n.g = s.g ? (t < 0 ? 1 : get(s.g)) : s.kind === "approach" || s.kind === "coast" || s.kind === "wait" ? 0 : null;
      n.stage = s.stage?.[i] ?? 0;
      n.height = get(s.height) ?? NaN;
    }
    n.world = this.world;
    const names = this.namesAt(t);
    n.craft = t < this.freeAt || !names.length ? this.show.name : names.length > 2 ? `${names.at(-1)} and ${names.length - 1} more` : [...names].reverse().join(" and ");
    if (!fixed) {
      const back = conj(turn(this.world));
      at = rotate(back, at);
      axis = rotate(back, axis);
      this.dir = rotate(back, dir);
    } else this.dir = dir;
    this.local = at;
    this.axis = axis;
    const { low, high } = this.extent(t);
    const cloth = this.canopy(t);
    const top = cloth ? high + cloth.size * 4.4 * smooth(0, 4, t - cloth.t) : high;
    n.port = null;
    this.tall = Math.max(2, (top - low) * (cloth ? 0.8 : 1));
    this.focus = add(at, mul(axis, (low + top) / 2));
    const near = t < this.end ? this.stretchAt(t) : null;
    if (near?.kind === "approach" && near.far) {
      // both craft are seen: the farther apart, the wider
      const { i, k } = FlightPlayer.span(near.t, t);
      const far = lerp(near.far[i]!, near.far[Math.min(i + 1, near.t.length - 1)]!, k);
      n.port = far;
      const other = f.others.find((o) => o.name === near.to);
      const share = smooth(0, 60, t - near.t[0]!);
      if (other) {
        const there = fixed ? FlightPlayer.along(other, t).at : rotate(conj(turn(this.world)), FlightPlayer.along(other, t).at);
        this.focus = mix(this.focus, there, 0.5 * share);
      }
      this.tall = Math.max(this.tall, 0.8 * far * share + 10);
    }
    const x = this.subject === null ? undefined : this.homes[this.subject];
    if (!x || t < x.drop.t0 || this.world !== f.stretches[0]!.world) return;
    const h = this.homeAt(x, t);
    this.focus = h.middle;
    this.tall = x.long;
    const done = h.age >= x.drop.t.at(-1)!;
    Object.assign(n, { phase: "return", name: done ? "Landed" : h.burn ? { back: "Push back", brake: "Braking burn", land: "Landing burn" }[h.burn.what] : h.age < 12 ? "Turning round" : "Falling back", craft: x.drop.home.stage, speed: h.speed, air: h.speed, g: h.g, height: h.height, busy: true, lasts: x.drop.t.at(-1)! });
  }

  private dir: V3 = [1, 0, 0];

  /** How tall these parts stand one above the other. */
  private standing(names: string[]): number {
    return names.reduce((h, n) => h + (this.units.get(n)?.high ?? 0), 0);
  }

  /** The parts that hang nose to nose on the ship: they are drawn upside down for as long as both are together. */
  private turnedAt(t: number): Set<string> {
    const out = new Set<string>();
    for (const e of this.show.file.events) {
      if (e.t > t) break;
      if (e.kind === "docked" && e.turned) e.turned.forEach((x) => out.add(x));
      else if (e.stack && out.size && !e.stack.some((x) => !out.has(x))) out.clear(); // alone again: it stands upright
    }
    return out;
  }

  /** How much higher the ground is drawn at a place than the flight was calculated with. Maps of different fineness disagree by metres; on Mars the
      picture counts heights from an even ellipsoid, the flight from the true zero surface, which lies up to some hundred metres off it. */
  offset: (world: string, at: V3) => number = () => 0;

  /** The drawn place of a point near the ground at `foot`: it stands on the ground that is seen, and higher up keeps to its calculated way. */
  private settled(world: string, at: V3, foot: V3): V3 {
    const share = 1 - smooth(60, 6000, len(at) - len(foot));
    if (share > 0 && this.seat && foot === this.show.file.stretches[0]!.path[0] && len(sub(at, foot)) < 2e4) at = add(at, mul(this.seat.move, share));
    return share > 0 && len(sub(at, foot)) < 2e4 ? add(at, mul(normal3(foot), share * this.offset(world, foot))) : at;
  }

  /** The parachutes that are open, and how wide each is. */
  private canopy(t: number): { t: number; many: number; size: number } | null {
    const open = this.chutes.find((c) => t >= c.t && t < c.until);
    if (!open || t >= this.end) return null;
    const names = this.namesAt(t);
    const body = Math.max(1, ...names.map((n) => this.units.get(n)?.radius ?? 0));
    return { t: open.t, many: open.many, size: Math.max(1.6, body * 3.2) * open.wide };
  }

  /** How fast the time may run so that everything is seen and nothing takes long: slow where much happens, fast on the way. */
  pace(frame: number): number {
    const t = this.now.t;
    const f = this.show.file;
    const home = this.subject === null ? undefined : this.homes[this.subject];
    if (home && t >= home.drop.t0 && this.world === f.stretches[0]!.world) return paceHome(home.drop, t - home.drop.t0, frame);
    if (t >= this.end) return f.ok && f.orbit ? 60 : 1;
    if (t < 14) return 1;
    const s = this.stretchAt(t);
    const dock = f.events.find((e) => e.kind === "docked" && e.t + 40 > t);
    if (s.kind === "approach" && s.far) {
      const { i, k } = FlightPlayer.span(s.t, t);
      const j = Math.min(i + 1, s.t.length - 1);
      const far = lerp(s.far[i]!, s.far[j]!, k);
      return Math.min(clamp(1.6 * far, 4, 80) * (lerp(s.speed[i]!, s.speed[j]!, k) < 0.01 ? 2 : 1), Math.max(3, (s.t.at(-1)! - t) / 2));
    }
    if (dock && t > dock.t - 15) return 3;
    if (["coast", "wait", "ground"].includes(s.kind) && t - s.t[0]! < 45 && f.events.some((e) => ["docked", "landed", "split", "drop", "joined"].includes(e.kind) && Math.abs(e.t - s.t[0]!) < 2)) return 3;
    const T = s.t.at(-1)! - s.t[0]!;
    const [from, to] = [s.t[0]!, s.t.at(-1)!];
    let r: number;
    if (s.kind === "climb") {
      const soon = this.show.file.events.some((e) => e.t > t - 5 && e.t < t + 3 && ["dropped", "boosters off", "fairing off", "orbit", "engine out", "lost"].includes(e.kind));
      r = soon ? 2 : 10;
    } else if (s.kind === "burn") r = clamp(T / 9, 1, 60);
    else if (s.kind === "entry" || s.kind === "descent" || s.kind === "ascent") {
      r = clamp(T / 45, 1, 12);
      if (s.kind !== "ascent") r = Math.min(r, Math.max(1, (to - t) / 12));
      else if (t - from < 8) r = 1;
    } else if (s.kind === "ground") r = clamp(T / 5, 1, 1e6);
    else r = clamp(T / 9, 1, 3e6);
    // it slows down towards the next piece, so that its beginning is not jumped over
    const till = dock && dock.t - 15 < to ? dock.t - 15 : to;
    return clamp((till - t) / Math.max(0.3, 3 * frame), 1, r);
  }


  /** From where the whole of the present way is seen: straight above its plane. */
  outlook(turn: (world: string) => Q4): { body: string; lat: number; lon: number; range: number } {
    const f = this.show.file;
    const s = this.now.stretch < f.stretches.length ? f.stretches[this.now.stretch]! : null;
    const path = s ? s.path : f.orbit!.path;
    const far = Math.max(...path.map(len));
    let n = cross(path[0]!, path[Math.floor(path.length * 0.3)]!);
    if (len(n) < 1e-6 * far * far) n = cross(path[0]!, [0.2, 0.1, 1]);
    n = unit(n);
    if (n[2] < 0) n = mul(n, -1);
    // not quite from above: a little depth shows how it lies
    n = unit(add(n, mul(unit(path[path.length - 1]!), 0.35)));
    if (!s || s.frame === "stars") n = rotate(conj(turn(this.world)), n);
    return { body: this.world, lat: Math.asin(clamp(n[2], -1, 1)) * 57.29578, lon: Math.atan2(n[1], n[0]) * 57.29578, range: far * 2.7 };
  }

  /** Where to look, degrees from north, so that a docking is seen from the side of the ship and not from behind the station; null at any other time.
      `sun` points to the Sun, as the world turns. */
  facing(sun: V3): { id: number; heading: number } | null {
    const t = this.now.t;
    const f = this.show.file;
    const e = f.events.find((x) => x.kind === "docked" && t > (f.stretches.find((s) => s.kind === "approach" && s.to === x.name && Math.abs(s.t.at(-1)! - x.t) < 1)?.t[0] ?? x.t - 20) && t < x.t + 40);
    if (!e) return null;
    const up = normal3(this.local);
    const east = unit(cross([0, 0, 1], up));
    const north = cross(up, east);
    const back = Math.atan2(-dot(this.dir, east), -dot(this.dir, north)) * 57.29578;
    const lit = (h: number): number => -dot(sun, add(mul(north, Math.cos(h / 57.29578)), mul(east, Math.sin(h / 57.29578))));
    return { id: e.t, heading: lit(back + 24) > lit(back - 24) ? back + 24 : back - 24 };
  }

  /** From where to where what is left reaches along its own axis. */
  private extent(t: number): { low: number; high: number } {
    const main = this.rows.filter((r) => !r.booster);
    const crowd = (names: string[]): number => names.reduce((h, n) => h + (this.units.get(n)?.high ?? 0), 0);
    if (t < this.orbitAt) {
      const left = main.filter((r) => t < (this.burns.get(r.stage)?.[1] ?? Infinity));
      const low = left[0]?.low ?? 0;
      return { low, high: this.nose && t < this.topAt ? this.nose.high : (this.nose?.floor ?? this.top) + crowd(this.stacks[0]?.names.slice(1) ?? []) };
    }
    const names = this.namesAt(t);
    const last = main.at(-1);
    if (t < this.freeAt && last) return { low: last.low, high: (this.nose?.floor ?? this.top) + crowd(names.slice(1)) };
    const station = names.find((x) => this.units.get(x)?.port);
    // the ship first, for as long as the docking is news; then the station around it
    if (station) return this.show.file.events.some((e) => e.kind === "docked" && t >= e.t - 1 && t < e.t + 40) ? { low: -7, high: 7 } : { low: -30, high: 30 };
    return { low: 0, high: crowd(names) };
  }

  private namesAt(t: number): string[] {
    let out = this.stacks[0]?.names ?? [];
    for (const s of this.stacks) if (s.t <= t) out = s.names;
    return out;
  }

  /** Where the way leads over the worlds: world, latitude, longitude and height. */
  places(): [string, number, number, number][] {
    const out: [string, number, number, number][] = [];
    for (const s of this.show.file.stretches) {
      if (s.frame !== "fixed" || !s.height) continue;
      const every = Math.max(1, Math.floor(s.path.length / 120));
      s.path.forEach((p, i) => {
        if (i % every) return;
        const n = unit(p);
        out.push([s.world, Math.asin(n[2]) * 57.29578, Math.atan2(n[1], n[0]) * 57.29578, s.height![i]!]);
      });
    }
    for (const x of this.homes) {
      const every = Math.max(1, Math.floor(x.drop.path.length / 120));
      x.drop.path.forEach((p, i) => {
        if (i % every && i < x.drop.path.length - 1) return;
        const n = unit(p);
        out.push([this.show.file.stretches[0]!.world, Math.asin(n[2]) * 57.29578, Math.atan2(n[1], n[0]) * 57.29578, Math.max(60, x.drop.height[i]!)]);
      });
    }
    return out;
  }

  /** Half the width of what burns now, as the ground sees it. */
  width = 2;

  // -- drawing ---------------------------------------------------------------------------------------------------------------------------

  private static frame(axis: V3): Q4 {
    const right = unit(cross(Math.abs(axis[2]) > 0.95 ? [1, 0, 0] : [0, 0, 1], axis));
    return basis(right, axis, cross(right, axis));
  }

  /** The lowest point of some meshes in the shape they belong to. */
  private static foot(os: THREE.Object3D[]): number {
    let low = Infinity;
    for (const o of os) {
      const g = (o as THREE.Mesh).geometry as THREE.BufferGeometry | undefined;
      if (!g) continue;
      if (!g.boundingBox) g.computeBoundingBox();
      low = Math.min(low, g.boundingBox!.min.y + o.position.y);
    }
    return Number.isFinite(low) ? low : 0;
  }

  /** Put the parts that fly now in their places, one above the other. */
  private arrange(t: number): { low: number; engine: Unit | StackRow | null } {
    const names = this.namesAt(t);
    const main = this.rows.filter((r) => !r.booster);
    const climbing = t < this.orbitAt;
    const bound = t < this.freeAt;
    const last = main.at(-1);
    if (this.hull) {
      this.hull.group.visible = bound;
      for (const [b, os] of this.hull.pieces) {
        const row = this.rows.find((r) => r.id === `${b}_`);
        const on = b === "nose" ? t < this.topAt : row ? (climbing ? t < (this.burns.get(row.stage)?.[1] ?? Infinity) || row === last : row === last) : true;
        for (const o of os) o.visible = on;
      }
    }
    for (const u of this.units.values()) u.group.visible = false;
    const inside = bound ? names.slice(this.hull ? 1 : 0) : names;
    const base = bound && this.hull ? (this.nose?.floor ?? this.top) : 0;
    const hidden = bound && this.nose !== null && t < this.topAt;
    const station = inside.map((n) => this.units.get(n)).find((u) => u?.port) ?? null;
    let y = base;
    const over = station ? new Set<string>() : this.turnedAt(t);
    for (const name of [...inside.filter((x) => !over.has(x)), ...inside.filter((x) => over.has(x)).reverse()]) {
      const u = this.units.get(name);
      if (!u || u === station) continue;
      u.group.visible = !hidden;
      u.group.position.set(0, y + (over.has(name) ? u.high : 0), 0);
      u.group.quaternion.set(over.has(name) ? 1 : 0, 0, 0, over.has(name) ? 0 : 1);
      y += u.high;
      for (const [b, os] of u.pieces) {
        const shed = (what: RegExp): boolean => this.show.file.events.some((e) => e.kind === "drop" && e.t <= t && what.test(e.what));
        const on = b === "tower" ? t < this.topAt && climbing : FOLDED.has(b) ? !bound : b === "shield" ? !shed(/heat shield/i) : b === "back" ? !shed(/back shell/i) : b === "inner" ? shed(/heat shield|back shell/i) : true;
        for (const o of os) o.visible = on;
      }
      // what came out of its shell stands on its own feet
      if (u.pieces.has("inner") && !bound && ["shield", "back"].every((b) => !u.pieces.get(b)?.some((o) => o.visible))) u.group.position.y -= FlightPlayer.foot(u.pieces.get("inner")!);
    }
    if (station?.port) {
      // the ship hangs at the port with its nose to the station; the picture keeps the station level
      station.group.visible = true;
      const back = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...FlightPlayer.frame(this.axis))).invert();
      const r = back.multiply(level(station.port, this.dir, normal3(this.local)));
      const p = new THREE.Vector3(...station.port.at).applyMatrix4(r);
      station.group.quaternion.setFromRotationMatrix(r);
      station.group.position.copy(p).multiplyScalar(-1);
      const ahead = new THREE.Vector3(...station.port.ahead).applyMatrix4(r);
      let far = 0;
      for (const name of [...inside].reverse()) {
        const u = this.units.get(name);
        if (!u || u === station) continue;
        far += u.high;
        u.group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), ahead.clone().multiplyScalar(-1));
        u.group.position.copy(ahead).multiplyScalar(far);
      }
    }
    const lowest = climbing ? (main.find((r) => t < (this.burns.get(r.stage)?.[1] ?? Infinity)) ?? last ?? null) : bound && last ? last : (inside.map((n) => this.units.get(n)).find((u) => u && u.look !== "trunk") ?? null);
    return { low: climbing || bound ? ((lowest as StackRow | null)?.jet ?? 0) : 0, engine: lowest };
  }

  private blow(m: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>, wideNow: number, longNow: number, show: number, thinNow: number, seedNow: number, time: number, ground: number, look: (typeof FLAMES)[string] = FLAMES.kerosene!): void {
    m.visible = show > 0.01;
    if (!m.visible) return;
    m.scale.set(wideNow, longNow, wideNow);
    m.updateMatrixWorld(true);
    const u = m.material.uniforms;
    u.uTime!.value = time;
    u.uSeed!.value = seedNow;
    u.uShow!.value = show;
    u.uThin!.value = thinNow;
    u.uSize!.value.set(wideNow, longNow);
    u.uGround!.value = ground;
    u.uOuter!.value.set(...look.outer);
    u.uInner!.value.set(...look.inner);
    u.uStuff!.value.set(look.thick, look.thin);
    u.uEyeAt!.value.set(0, 0, 0).applyMatrix4(this.back.copy(m.matrixWorld).invert());
  }

  /** Draw a moment; `turn` is the world's rotation, `centre` the place of a world relative to the camera, null when it is not known. */
  update(et: number, shape: Shape, spin: (world: string) => Q4, centreOf: (world: string) => V3 | null, sun: V3, time: number, seed = 0): void {
    this.move(et, spin);
    const f = this.show.file;
    const n = this.now;
    const t = n.t;
    const turnQ = spin(this.world);
    const turn = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...turnQ));
    const centre = centreOf(this.world)!;
    const s = this.stretchAt(t);
    const start = f.stretches[0]!;
    const above = locate(shape, this.local).height;
    if (!Number.isFinite(n.height)) n.height = above;
    if (n.phase === "return") {
      n.shown = Math.max(0, n.height);
      const x = this.homes[this.subject!]!;
      n.downrange = Math.acos(clamp(dot(unit(start.path[0]!), unit(this.homeAt(x, t).at)), -1, 1)) * shape.a;
    } else n.shown = s.kind === "climb" && start.height ? Math.max(0, n.height - start.height[0]!) : s.kind === "ground" ? 0 : s.kind === "descent" ? Math.max(0, n.height) : s.kind === "ascent" ? Math.max(0, n.height - s.height![0]!) : above;
    if (n.phase !== "return") n.downrange = this.world === start.world ? Math.acos(clamp(dot(unit(start.path[0]!), unit(this.local)), -1, 1)) * shape.a : 0;
    const airless = this.airless(this.world);
    const { low, engine } = this.arrange(t);
    pose(this.rocket, turn, centre, this.local, FlightPlayer.frame(this.axis));
    this.rocket.updateMatrixWorld(true);
    const lost = this.show.file.climb?.dropped.find((d) => d.all);
    const gone = !!lost && t >= lost.t0;
    this.rocket.visible = this.ready && !gone && !(this.struck && t >= this.struck.t);
    if (this.ready) this.shed(t, turn, centre, turnQ, spin, centreOf);

    // the fire
    const burning = this.fire(t, s);
    const thin = airless ? 1 : smooth(4e3, 60e3, n.height);
    const row = engine && "engines" in engine ? engine : null;
    const reach = row ? Math.min(row.radius, Math.max(...row.rings.map((r) => r[1])) + row.nozzle / 2) : engine ? 0.42 * (engine as Unit).radius : 1;
    const mainOn = row && s.kind === "climb" ? this.lit(row, t) : burning;
    // a small thruster makes a small flame: its push is known from the acceleration
    const weak = s.kind === "burn" && n.g ? clamp(Math.sqrt(n.g / 0.15), 0.15, 1) : 1;
    const w = (this.width = Math.max(0.35, reach * weak));
    const wide = w * lerp(1.7, 5.2, thin);
    const look = row ? flame(row) : { ...FLAMES.storable!, long: 17 };
    const long = w * lerp(look.long, 26, thin) * (0.96 + 0.04 * Math.sin(time * 31));
    const upright = dot(this.axis, normal3(this.local));
    const overGround = s.height && ["climb", "descent", "ascent"].includes(s.kind) ? Math.max(0, n.height - (s.kind === "climb" ? start.height![0]! : 0)) + low : Infinity;
    const ground = (longNow: number): number => (Number.isFinite(overGround) && upright > 0.5 ? Math.max(0.02, (overGround + 0.6) / longNow / upright) : 9);
    this.plume.position.y = low + 0.2;
    this.blow(this.plume, wide, long, mainOn * (1 - 0.35 * thin), thin, seed, time, ground(long), look);
    let side = 0;
    this.jets.forEach(({ mesh, row: r }, i) => {
      const on = s.kind === "climb" ? this.lit(r, t) : 0;
      side = Math.max(side, on);
      const k = Math.max(0.5, Math.min(r.radius, Math.max(...r.rings.map((x) => x[1])) + r.nozzle / 2));
      const l = k * lerp(flame(r).long, 28, thin);
      this.blow(mesh, k * lerp(1.7, 7, thin), l, on * (1 - 0.35 * thin), thin, seed + i * 0.37, time, ground(l), flame(r));
    });
    if (!this.jets.length) side = this.rows.some((r) => r.booster && this.lit(r, t) > 0) && s.kind === "climb" ? 1 : 0;
    // the air glows round a craft that comes in fast
    const hot = s.kind === "entry" && s.heat && !s.nose?.length && t < this.end ? s.heat[FlightPlayer.span(s.t, t).i]! / Math.max(1, ...s.heat.slice(0, 1), this.hottest(s)) : 0;
    const body = engine && !("engines" in engine) ? (engine as Unit).radius : 2;
    this.glow.position.y = -0.12 * body;
    this.blow(this.glow, body * 2.3, body * 15, hot > 0.05 ? 0.6 * smooth(0.05, 0.6, hot) : 0, 0.35, seed + 0.61, time, 9);
    const fire = Math.max(mainOn, side);
    this.blaze = Math.max(fire * (1 - 0.6 * thin), 0.5 * smooth(0.2, 0.9, hot)) * (0.93 + 0.07 * Math.sin(time * 47) * Math.sin(time * 19));
    if (gone) this.blaze = 0;
    this.blazeAt = sub(this.local, mul(this.axis, Math.min(long * 0.22, overGround * 0.7) - low));
    this.lamp.position.y = low - Math.min(long * 0.2, overGround * 0.6) - 0.5;
    this.lamp.intensity = this.blaze * w * w * 900;
    // parachutes
    const open = this.canopy(t);
    const high = open ? this.extent(t).high : 0;
    this.canopies.children.forEach((g, i) => {
      g.visible = !!open && s.kind === "entry" && i < open.many;
      if (!g.visible || !open) return;
      const size = open.size * smooth(0, 3, t - open.t + 0.4);
      const lean = open.many > 1 ? 0.34 : 0.03 * Math.sin(time * 0.7);
      const a = (i / open.many) * Math.PI * 2;
      g.scale.setScalar(size);
      g.rotation.set(lean * Math.cos(a), 0, -lean * Math.sin(a));
      g.position.set(0, high + size * 3.4 * Math.cos(lean), 0).add(new THREE.Vector3(-Math.sin(g.rotation.z), 0, Math.sin(g.rotation.x)).multiplyScalar(size * 3.4));
    });
    // paths; beside the craft they would only be a tangle of lines before the eye
    const away = smooth(400, 3e4, len(add(rotate(turnQ, this.focus), centre)));
    for (const k of this.tracks) {
      const c = centreOf(k.of.world);
      if (!c) {
        k.track.line.visible = false;
        continue;
      }
      const here = t >= k.from && t < k.to;
      const low = ["climb", "ascent", "entry", "descent"].includes(k.of.kind);
      const show = (k.of.world !== this.world ? 0.25 : here ? 0.85 : t < k.from ? 0.16 : 0.45) * (here && low && !this.bare ? 1 : away);
      const ts = k.of.t;
      const { i, k: part } = FlightPlayer.span(ts, t);
      const head = here ? (i + part) / (ts.length - 1) : t < k.from ? 0 : 1;
      k.track.set(c, k.of.kind === "climb" && t < 0 && !this.bare ? 0.25 : show, head, k.of.frame === "fixed" ? new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...spin(k.of.world))) : undefined);
    }
    const oc = f.orbit ? centreOf(f.orbit.world) : null;
    if (this.ring && oc) this.ring.set(oc, (t >= this.end ? 0.7 : 0.1) * away, 1);
    else if (this.ring) this.ring.line.visible = false;
    if (this.ready) this.home(t, turn, centreOf, time, seed);
    if (this.struck && t >= this.struck.t && t < this.struck.t + 90) this.spray(this.struck, t - this.struck.t, turn, centre, sun);
    else if (start.kind === "climb") {
      const c = centreOf(start.world);
      const touch = this.homes.filter((x) => t > x.drop.t0 + x.drop.t.at(-1)! - 7 && t < x.drop.t0 + x.drop.t.at(-1)! + 45);
      if (c && touch.length && this.world === start.world) this.whirl(touch, t, turn, centre, sun);
      else if (c && t < 300 && this.world === start.world) this.smoke(t, turn, centre, sun);
      else this.puffs.visible = false;
    } else this.puffs.visible = false;
  }

  private hot = new Map<Stretch, number>();
  private hottest(s: Stretch): number {
    let h = this.hot.get(s);
    if (h === undefined) this.hot.set(s, (h = Math.max(...s.heat!)));
    return h;
  }

  private lit(r: StackRow, t: number): number {
    const b = this.burns.get(r.stage);
    if (!b) return 0;
    return t >= b[0] && t < b[1] ? smooth(b[0], b[0] + (b[0] < 0 ? 1.8 : 0.6), t) : 0;
  }

  /** How strongly an engine burns now, 0 to 1. */
  private fire(t: number, s: Stretch): number {
    if (t >= this.end) return 0;
    if (s.kind === "burn") return 1;
    if (s.kind === "climb") return 0;
    if (s.push && t >= s.t[0]!) {
      const { i, k } = FlightPlayer.span(s.t, t);
      const p = lerp(s.push[i]!, s.push[Math.min(i + 1, s.push.length - 1)]!, k);
      return p > 0.01 ? 0.45 + 0.55 * Math.min(1, p) : 0;
    }
    return 0;
  }

  /** What has come off, what was left behind and what waits elsewhere. */
  private shed(t: number, turn: THREE.Matrix4, centre: V3, turnQ: Q4, spin: (w: string) => Q4, centreOf: (w: string) => V3 | null): void {
    const first = this.show.file.stretches[0]!;
    const fc = centreOf(first.world);
    for (const p of this.pieces) {
      const age = t - p.drop.t0;
      const ts = p.drop.t;
      p.group.visible = !!fc && age >= 0 && age < ts.at(-1)! + (p.drop.lands ? 20 : 0);
      if (!p.group.visible) continue;
      const { i, k } = FlightPlayer.span(ts, age);
      const at = mix(p.drop.path[i]!, p.drop.path[Math.min(i + 1, ts.length - 1)]!, k);
      // it leaves the way the rocket stood at that moment, then slowly turns over
      if (!p.nose) {
        const q = FlightPlayer.along(first, p.drop.t0);
        p.nose = this.attitude(first, p.drop.t0, q.dir, q.at, q.i, q.k);
      }
      const fturn = first.world === this.world ? turn : new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...spin(first.world)));
      pose(p.group, fturn, fc!, at, FlightPlayer.frame(p.nose));
      const slip = Math.min(age * 1.6, 400);
      const roll = smooth(0.4, 6, age) * age * p.spin[0] * 0.55;
      const own = new THREE.Matrix4().makeTranslation(p.away[0] * slip, p.middle - (!p.away[0] && !p.away[1] ? Math.min(age * 2.2, 60) : 0), p.away[1] * slip)
        .multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(roll, 0, roll * p.spin[1])))
        .multiply(new THREE.Matrix4().makeTranslation(0, -p.middle, 0));
      p.group.matrix.multiply(own);
      p.group.updateMatrixWorld(true);
      p.local.forEach((w, j) => p.planes[j]!.copy(w).applyMatrix4(p.group.matrixWorld));
    }
    for (const l of this.leaving) {
      const age = t - l.t;
      l.group.visible = age >= 0 && t < l.until;
      if (!l.group.visible) continue;
      const up = normal3(this.local);
      if (l.how === "stay") {
        // where the craft stood when it left
        const s = this.show.file.stretches.find((x) => x.kind === "ground" && x.t[0]! <= l.t + 1 && l.t <= x.t.at(-1)! + 1);
        if (!s || s.world !== this.world) {
          l.group.visible = false;
          continue;
        }
        const at = this.settled(s.world, s.path[0]!, s.path[0]!);
        pose(l.group, turn, centre, at, FlightPlayer.frame(normal3(at)));
        for (const o of l.group.children) this.unfold(o, true);
      } else if (l.how === "drift" && this.units.get(l.names[0] ?? "")?.port) {
        const port = this.units.get(l.names[0]!)!.port!;
        const m = turn.clone().multiply(level(port, this.dir, up));
        const p = new THREE.Vector3(...port.at).applyMatrix4(m);
        const q = new THREE.Vector3(...sub(this.local, mul(this.dir, 2 + 0.4 * age))).applyMatrix4(turn);
        m.setPosition(q.x - p.x + centre[0], q.y - p.y + centre[1], q.z - p.z + centre[2]);
        l.group.matrix.copy(m);
      } else {
        const off = l.how === "drift" ? mul(this.axis, -(1.2 + 0.7 * age + l.middle * 2 * Math.min(1, age * 0.4))) : l.how === "fall" ? add(mul(up, -Math.min(4000, 1.5 + 9 * age * Math.min(1, age / 3))), mul(this.dir, -0.4 * age)) : add(mul(up, Math.min(3000, 1 + 16 * age)), mul(this.dir, 2 * age));
        const roll = l.how === "drift" ? 0 : 0.35 * age;
        pose(l.group, turn, centre, add(this.local, off), FlightPlayer.frame(roll ? FlightPlayer.swing(this.axis, this.dir, Math.min(1, roll * 0.3), up) : this.axis));
      }
      l.group.updateMatrixWorld(true);
    }
    const now = this.namesAt(t);
    for (const [name, o] of this.others) {
      const path = this.show.file.others.find((x) => x.name === name);
      const c = path ? centreOf(path.world) : null;
      const joined = o.names.some((x) => now.includes(x));
      o.group.visible = !!path && !!c && t >= o.from && !joined && t >= path.t[0]! && t <= path.t.at(-1)! + 1;
      if (!o.group.visible || !path || !c) continue;
      const p = FlightPlayer.along(path, t);
      const port = this.units.get(o.names[0] ?? "")?.port;
      const m = port ? level(port, p.dir, normal3(p.at)) : new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...FlightPlayer.frame(path.turned ? mul(p.dir, -1) : p.dir)));
      // its path is that of the place where the other craft docks
      const foot = port && path.touch ? new THREE.Vector3(...port.at).applyMatrix4(m) : new THREE.Vector3(0, path.touch === "top" ? this.standing(o.names) : 0, 0).applyMatrix4(m);
      m.setPosition(p.at[0] + c[0] - foot.x, p.at[1] + c[1] - foot.y, p.at[2] + c[2] - foot.z);
      o.group.matrix.copy(m);
      o.group.updateMatrixWorld(true);
      void turnQ;
    }
  }

  private unfold(o: THREE.Object3D, on: boolean): void {
    o.traverse((x) => {
      if (x instanceof THREE.Mesh && FOLDED.has(((x.geometry as THREE.BufferGeometry).userData.belongs as string | undefined) ?? "")) x.visible = on;
    });
  }

  /** Clouds of steam at the pad and a trail in thick air; flat sheets of dust where there is none. */
  private smoke(t: number, turn: THREE.Matrix4, centre: V3, sun: V3): void {
    const s = this.show.file.stretches[0]!;
    const airless = this.airless(s.world);
    const start = this.settled(s.world, s.path[0]!, s.path[0]!);
    const up = normal3(start);
    const e = unit(cross([0, 0, 1], up));
    const n = cross(up, e);
    const body = this.rows[0]?.booster ? (this.rows[0].ring ?? 2) + this.rows[0].radius : (this.rows[0]?.radius ?? 2);
    const w = Math.max(2, Math.max(body, ...this.rows.map((r) => (r.ring ?? 0) + r.radius)));
    const at = (i: number): number => ((Math.sin(i * 127.1) * 43758.5453) % 1 + 1) % 1;
    const m = new THREE.Matrix4().copy(turn);
    const o = new THREE.Vector3(...start).applyMatrix4(turn);
    m.setPosition(o.x + centre[0], o.y + centre[1], o.z + centre[2]);
    this.puffs.matrix.copy(m);
    this.puffs.matrixWorldNeedsUpdate = true;
    this.puffs.visible = t > -3 && t < 300;
    if (!this.puffs.visible) return;
    const pad = airless ? PUFFS : PAD;
    const trail = Math.max(...this.rows.filter((r) => r.stage === 0 || r.booster).map((r) => flame(r).trail), 0.2);
    for (let i = 0; i < PUFFS; i++) {
      let p: V3 = [0, 0, 0];
      let size = 0;
      let show = 0;
      if (i < pad) {
        const born = -2.2 + (i / pad) * 11;
        const age = t - born;
        if (age > 0) {
          const a = at(i) * Math.PI * 2;
          const push = 0.5 + at(i + 500);
          const reach = airless ? age * 26 * push : 62 * push * (1 - Math.exp(-age * 0.55));
          const rise = airless ? 1.5 + age * 0.5 : 3 + (age * 1.7 + 12 * (1 - Math.exp(-age * 0.3))) * at(i + 900);
          p = add(add(mul(e, Math.cos(a) * reach), mul(n, Math.sin(a) * reach)), mul(up, rise));
          size = w * (airless ? 1.5 + age * 1.6 : 2.6 + 7 * (1 - Math.exp(-age * 0.4)) + age * 0.18);
          show = airless ? 0.35 * smooth(0, 0.4, age) * smooth(5, 1, age) : 0.78 * smooth(0, 0.7, age) * smooth(52, 16, age);
        }
      } else {
        const k = (i - pad) / (PUFFS - pad);
        const born = 0.5 + k * 48;
        const age = t - born;
        if (age > 0) {
          const q = FlightPlayer.along(s, born);
          p = sub(q.at, start);
          size = w * (1.6 + 5 * (1 - Math.exp(-age * 0.12)) + len(p) * 0.012);
          show = Math.min(0.85, 0.55 * trail) * smooth(0, 1.2, age) * smooth(170, 40, age) * smooth(17e3, 9e3, s.height?.[q.i] ?? 0);
        }
      }
      this.all[i] = [p[0], p[1], p[2], size, show, at(i + 77)];
    }
    this.lay(m, start, up, sun, turn, airless);
  }

  /** What the last burn whirls up around the landing place: dust on land, spray at sea. */
  private whirl(landing: Homing[], t: number, turn: THREE.Matrix4, centre: V3, sun: V3): void {
    const last = landing[0]!.drop.path.at(-1)!;
    const origin = landing[0]!.drop.home.to === "sea" ? last : this.settled(this.world, last, last);
    const up = normal3(origin);
    const e = unit(cross([0, 0, 1], up));
    const n = cross(up, e);
    const at = (i: number): number => ((Math.sin(i * 127.1) * 43758.5453) % 1 + 1) % 1;
    const m = new THREE.Matrix4().copy(turn);
    const o = new THREE.Vector3(...origin).applyMatrix4(turn);
    m.setPosition(o.x + centre[0], o.y + centre[1], o.z + centre[2]);
    this.puffs.matrix.copy(m);
    this.puffs.matrixWorldNeedsUpdate = true;
    this.puffs.visible = true;
    for (let i = 0; i < PUFFS; i++) {
      const x = landing[i % landing.length]!;
      const w = Math.max(1.6, x.row.radius);
      const down = x.drop.t0 + x.drop.t.at(-1)!;
      const many = Math.floor(PUFFS / landing.length);
      const k = Math.floor(i / landing.length) / many;
      const age = t - (down - 4.5 + k * 5.2);
      const place = sub(x.drop.path.at(-1)!, last);
      if (age <= 0 || k > 0.62) {
        this.all[i] = [0, 0, 0, 0, 0, 0];
        continue;
      }
      const a = at(i) * Math.PI * 2;
      const reach = w * 2 + 34 * (0.5 + at(i + 500)) * (1 - Math.exp(-age * 0.5));
      const p = add(place, add(add(mul(e, Math.cos(a) * reach), mul(n, Math.sin(a) * reach)), mul(up, 1.5 + (age * 1.1 + 5 * (1 - Math.exp(-age * 0.4))) * at(i + 900))));
      this.all[i] = [p[0], p[1], p[2], w * (1.5 + 3.4 * (1 - Math.exp(-age * 0.4)) + age * 0.14), (x.drop.home.to === "sea" ? 0.2 : 0.3) * smooth(0, 0.8, age) * smooth(22, 5, age), at(i + 77)];
    }
    this.lay(m, origin, up, sun, turn, false);
  }

  /** What a blow throws up: each clod on its own arc, as high as the gravity of that world lets it. Drawn, not calculated. */
  private spray(hit: { speed: number; dust: THREE.Color }, age: number, turn: THREE.Matrix4, centre: V3, sun: V3): void {
    const origin = this.local;
    const up = normal3(origin);
    const e = unit(cross([0, 0, 1], up));
    const n = cross(up, e);
    const at = (i: number): number => ((Math.sin(i * 127.1) * 43758.5453) % 1 + 1) % 1;
    const m = new THREE.Matrix4().copy(turn);
    const o = new THREE.Vector3(...origin).applyMatrix4(turn);
    m.setPosition(o.x + centre[0], o.y + centre[1], o.z + centre[2]);
    this.puffs.matrix.copy(m);
    this.puffs.matrixWorldNeedsUpdate = true;
    this.puffs.visible = true;
    const g = { moon: 1.62, mars: 3.71 }[this.world as string] ?? 9.81;
    const fast = Math.min(hit.speed, 300) * 0.3;
    for (let i = 0; i < PUFFS; i++) {
      const v = fast * at(i + 31) ** 1.6;
      const lift = 0.6 + 0.8 * at(i + 211);
      const air = this.airless(this.world) ? age : 3 * (1 - Math.exp(-age / 3)); // air stops it
      const h = v * Math.sin(lift) * air - 0.5 * g * age * age * (this.airless(this.world) ? 1 : 0.04);
      const a = at(i) * Math.PI * 2;
      const reach = v * Math.cos(lift) * air;
      const lies = h < 0 && this.airless(this.world);
      const p = add(add(mul(e, Math.cos(a) * reach), mul(n, Math.sin(a) * reach)), mul(up, Math.max(h, 0) + 0.8));
      this.all[i] = [p[0], p[1], p[2], 1.2 + 0.05 * reach + age * 0.12, lies ? 0 : 0.42 * smooth(0, 0.15, age) * smooth(80, 12, age), at(i + 77)];
    }
    const was = this.dust;
    this.dust = hit.dust;
    this.lay(m, origin, up, sun, turn, true);
    this.dust = was;
  }

  /** Puts what is in `all` before the eye. */
  private lay(m: THREE.Matrix4, start: V3, up: V3, sun: V3, turn: THREE.Matrix4, airless: boolean): void {
    // the farthest first, so that nearer smoke covers what is behind it
    const eye = new THREE.Vector3(0, 0, 0).applyMatrix4(this.back.copy(m).invert());
    const far = (q: number[]): number => (q[0]! - eye.x) ** 2 + (q[1]! - eye.y) ** 2 + (q[2]! - eye.z) ** 2;
    const shown = this.all.filter((q) => q[4]! > 0.003).sort((a, b) => far(b) - far(a));
    shown.forEach((q, i) => {
      this.spots.set([q[0]!, q[1]!, q[2]!, q[3]!], i * 4);
      this.looks[i * 2] = q[4]!;
      this.looks[i * 2 + 1] = q[5]!;
    });
    this.puffs.geometry.instanceCount = shown.length;
    this.puffs.geometry.getAttribute("place").needsUpdate = true;
    this.puffs.geometry.getAttribute("look").needsUpdate = true;
    const u = this.puffs.material.uniforms;
    const sunUp = dot(sun, new THREE.Vector3(...up).transformDirection(turn).toArray() as V3);
    const day = smooth(-0.04, 0.1, sunUp);
    const low = smooth(0.35, 0.02, sunUp);
    const c = airless ? this.dust : new THREE.Color(0.86, 0.86, 0.85);
    u.uTint!.value.set(c.r, c.g, c.b);
    u.uSunTint!.value.set(1.05 * day, lerp(1.02, 0.72, low) * day, lerp(0.96, 0.48, low) * day);
    if (airless) u.uSoft!.value.set(0.02, 0.02, 0.02);
    else u.uSoft!.value.set(0.01 + 0.17 * day, 0.012 + 0.2 * day, 0.016 + 0.26 * day);
    u.uSunWay!.value.set(...sun);
    u.uTop!.value.set(...up);
    const b = sub(this.blazeAt, start);
    u.uFlame!.value.set(b[0], b[1], b[2], airless ? 0 : this.blaze * 2.6);
  }

  private all: number[][] = [];

  free(): void {
    this.tracks.forEach((k) => k.track.free());
    this.homes.forEach((x) => x.gear.free());
    this.ring?.free();
    for (const m of [this.plume, this.glow, ...this.jets.map((j) => j.mesh)]) {
      m.geometry.dispose();
      m.material.dispose();
    }
    this.canopies.traverse((o) => {
      if (o instanceof THREE.Mesh || o instanceof THREE.LineSegments) (o.geometry as THREE.BufferGeometry).dispose();
    });
    this.lamp.dispose();
    this.made.forEach((m) => m.dispose());
    this.made = [];
    this.puffs.geometry.dispose();
    this.puffs.material.dispose();
    this.group.removeFromParent();
  }
}
