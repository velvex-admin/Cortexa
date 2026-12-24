/** Plays a calculated flight back as it happened: the rocket, its flame, its smoke and its path. */

import * as THREE from "three";
import { Model, pose } from "./builds";
import { Globe } from "./globe";
import { locate } from "./geo";
import { Q4, V3, add, basis, between, clamp, conj, cross, dot, finer, len, lerp, mix, mul, normal3, rotate, smooth, sub, unit } from "./math";
import * as S from "./shaders";
import { Track } from "./sky";

export interface FlightFile {
  reached: boolean;
  series: Record<"t" | "height" | "air_speed" | "speed" | "q" | "g" | "pitch" | "mass" | "stage", number[]>;
  path_fixed: V3[];
  coast?: V3[];
  coast_seconds?: number;
  orbit_path?: V3[];
  orbit_seconds?: number;
  falls_back?: boolean;
  /** What was let go on the way: which part, when, and where it went. */
  dropped?: { part: number | "nose"; t0: number; t: number[]; path_fixed: V3[]; lands: boolean }[];
  nose_off_s?: number | null;
  mishap?: { kind: "engine_out" | "explosion" | "breakup"; t: number; stage: number; left: number } | null;
}

/** One stage as the picture needs it: how far up the rocket it reaches, and what comes off with it. */
export interface StageShow { top: number; boosters: number; ring: number; wide: number }

export interface FlightShow {
  id: string;
  name: string;
  body: string;
  /** TDB seconds past J2000 at liftoff. */
  liftoff: number;
  url: string;
  file: FlightFile;
  stages?: StageShow[];
  /** Width of the body without its boosters, and where the nose begins (metres). */
  core?: number;
  noseFrom?: number;
}

export interface FlightNow {
  t: number;
  phase: "waiting" | "climbing" | "coasting" | "orbit" | "down";
  height: number;
  /** What the owner reads: metres above the pad while climbing, above the world's reference level in orbit. */
  shown: number;
  /** Relative to the stars, metres per second. */
  speed: number;
  /** Relative to the air (or to the ground where there is none); known only while the engines burn. */
  air: number | null;
  downrange: number;
  stage: number;
  g: number;
}

/** Something that has left the rocket. */
interface Piece {
  group: THREE.Group;
  drop: NonNullable<FlightFile["dropped"]>[number] | null;
  /** Its middle, metres up the rocket; which way it is pushed off (rocket's own axes). */
  middle: number;
  away: [number, number];
  /** What cuts it out of the whole, in the rocket's axes and in the picture's. */
  local: THREE.Plane[];
  planes: THREE.Plane[];
  spin: number[];
  nose?: V3;
}

/** A plane that cuts nothing: with two planes on every part, one drawing program serves them all. */
export const UNCUT = new THREE.Plane(new THREE.Vector3(0, 1, 0), 1e12);
const PUFFS = 260;
const PAD = 150;

export class FlightPlayer {
  readonly group = new THREE.Group();
  readonly climb: Track;
  readonly coast: Track | null = null;
  readonly ring: Track | null = null;
  private rocket = new THREE.Group();
  private plume: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private puffs: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial>;
  /** The light of the fire on everything near it. */
  private lamp = new THREE.PointLight(0xff8a3c, 0, 900, 2);
  /** How brightly the engine burns now, and where (world's own axes). */
  blaze = 0;
  blazeAt: V3 = [0, 0, 0];
  private spots: Float32Array;
  private looks: Float32Array;
  private size = new THREE.Vector3(4, 40, 4);
  private cut = new THREE.Plane();
  private ready = false;
  private body: THREE.Group | null = null;
  private pieces: Piece[] = [];
  private jets: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>[] = [];
  /** In the world's own axes. */
  local: V3;
  now: FlightNow = { t: 0, phase: "waiting", height: 0, shown: 0, speed: 0, air: null, downrange: 0, stage: 0, g: 0 };

  constructor(
    readonly show: FlightShow,
    private airless: boolean,
    noise: THREE.Texture,
    dust: number,
  ) {
    const f = show.file;
    this.local = f.path_fixed[0]!;
    this.climb = new Track(finer(f.path_fixed, 3).flat(), 0xffb35c, -1);
    this.group.add(this.climb.line);
    if (f.coast) {
      this.coast = new Track(finer(f.coast, 6).flat(), 0x8fc7ff, -1);
      this.group.add(this.coast.line);
    }
    if (f.orbit_path) {
      this.ring = new Track(finer(f.orbit_path, 6, true).flat(), 0x7ce0c0, 0, true);
      this.group.add(this.ring.line);
    }
    // the flame: a box in which the drawing step follows every line of sight through the fire
    const g = new THREE.BoxGeometry(2, 1, 2).translate(0, -0.5, 0);
    this.plume = new THREE.Mesh(g, new THREE.ShaderMaterial({
      vertexShader: S.PLUME_VERT, fragmentShader: S.PLUME_FRAG, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: {
        uTime: { value: 0 }, uShow: { value: 0 }, uThin: { value: 0 }, uNoise: { value: noise }, uSeed: { value: 0 }, uGround: { value: 9 },
        uEyeAt: { value: new THREE.Vector3() }, uSize: { value: new THREE.Vector2(1, 1) },
      },
    }));
    this.plume.frustumCulled = false;
    this.plume.renderOrder = 40;
    this.rocket.matrixAutoUpdate = false;
    this.rocket.add(this.plume);
    this.rocket.add(this.lamp);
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
      uniforms: { uTint: { value: new THREE.Vector3() }, uSunTint: { value: new THREE.Vector3() }, uSoft: { value: new THREE.Vector3() }, uSunWay: { value: new THREE.Vector3() }, uFlame: { value: new THREE.Vector4() }, uNoise: { value: noise } },
    }));
    this.puffs.frustumCulled = false;
    this.puffs.matrixAutoUpdate = false;
    this.puffs.renderOrder = 30;
    this.group.add(this.puffs);
    this.dust = new THREE.Color(dust);
  }

  private dust: THREE.Color;
  private made: THREE.Material[] = [];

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

  wear(m: Model, copy: (m: THREE.Material) => THREE.Material): void {
    // one set of materials for each piece that can go its own way, because each is cut out of the whole by its own planes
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
    this.body = part([this.cut, UNCUT], () => true);
    this.size = m.box.getSize(new THREE.Vector3());
    this.rocket.add(this.body);
    const f = this.show.file;
    const stages = this.show.stages ?? [];
    const top = m.box.max.y;
    const add = (o: Omit<Piece, "group" | "planes" | "spin"> & { local: THREE.Plane[]; keep: (b: string) => boolean }): void => {
      const planes = o.local.map((p) => p.clone());
      while (planes.length < 2) planes.push(UNCUT);
      const group = new THREE.Group();
      group.matrixAutoUpdate = false;
      group.add(part(planes, o.keep));
      group.visible = false;
      this.group.add(group);
      this.pieces.push({ ...o, group, planes, spin: [0.11 + 0.05 * this.pieces.length, 0.6 + this.pieces.length] });
    };
    const over = (y: number): THREE.Plane => new THREE.Plane(new THREE.Vector3(0, 1, 0), -y);
    const under = (y: number): THREE.Plane => new THREE.Plane(new THREE.Vector3(0, -1, 0), y);
    const nose = (b: string): boolean => b === "nose";
    for (const d of f.dropped ?? []) {
      if (d.part === "nose") {
        for (const s of [1, -1]) add({ drop: d, middle: (top + (this.show.noseFrom ?? top * 0.8)) / 2, away: [s, 0], local: [new THREE.Plane(new THREE.Vector3(s, 0, 0), 0)], keep: nose });
        continue;
      }
      const s = stages[d.part];
      if (s?.boosters) {
        for (let i = 0; i < s.boosters; i++) {
          // a slice of the circle for each booster
          const a = (i / s.boosters) * Math.PI * 2;
          const h = Math.PI / s.boosters;
          const side = (x: number, sign: number): THREE.Plane => new THREE.Plane(new THREE.Vector3(-Math.sin(x) * sign, 0, -Math.cos(x) * sign), 0);
          add({ drop: d, middle: s.top * 0.4 || top * 0.3, away: [Math.cos(a), -Math.sin(a)], local: s.boosters === 2 ? [new THREE.Plane(new THREE.Vector3(Math.cos(a), 0, -Math.sin(a)), 0)] : [side(a - h, 1), side(a + h, -1)], keep: (b) => b === "booster" });
        }
        continue;
      }
      const low = d.part > 0 ? (stages[d.part - 1]?.top ?? 0) : 0;
      const high = s?.top ?? 0;
      if (high > low) add({ drop: d, middle: (low + high) / 2, away: [0, 0], local: [over(low), under(high)], keep: (b) => !b });
    }
    // a rocket that is lost comes apart along the way it would have fallen
    if (f.mishap && f.mishap.kind !== "engine_out" && f.coast) {
      const gone = Math.max(0, stages[(f.series.stage.at(-1) ?? 0) - 1]?.top ?? 0);
      for (let i = 0; i < 4; i++) {
        const y = [gone + ((top - gone) * i) / 4, gone + ((top - gone) * (i + 1)) / 4] as const;
        add({ drop: null, middle: (y[0] + y[1]) / 2, away: [Math.cos(i * 2.4), Math.sin(i * 2.4)], local: [over(y[0]), under(y[1])], keep: () => true });
      }
    }
    // a flame of its own for each booster
    const first = stages[0];
    if (first?.boosters && first.boosters <= 4)
      for (let i = 0; i < first.boosters; i++) {
        const j = new THREE.Mesh(this.plume.geometry, this.plume.material.clone());
        j.material.uniforms.uNoise = this.plume.material.uniforms.uNoise!;
        j.frustumCulled = false;
        j.renderOrder = 40;
        const a = (i / first.boosters) * Math.PI * 2;
        j.position.set(Math.cos(a) * first.ring, 0.2, -Math.sin(a) * first.ring);
        this.rocket.add(j);
        this.jets.push(j);
      }
    this.ready = true;
  }

  /** What has come off and what is falling apart. */
  private shed(t: number, turnQ: Q4, turn: THREE.Matrix4, centre: V3): void {
    const f = this.show.file;
    for (const p of this.pieces) {
      let at: V3;
      let age: number;
      if (p.drop) {
        age = t - p.drop.t0;
        const last = p.drop.t.at(-1)!;
        p.group.visible = age >= 0 && age < last + (p.drop.lands ? 20 : 0);
        if (!p.group.visible) continue;
        const ts = p.drop.t;
        let i = 0;
        while (i < ts.length - 2 && ts[i + 1]! <= age) i++;
        const k = clamp((age - ts[i]!) / Math.max(1e-6, ts[i + 1]! - ts[i]!), 0, 1);
        at = mix(p.drop.path_fixed[i]!, p.drop.path_fixed[i + 1]!, k);
      } else {
        age = t - this.end;
        p.group.visible = age >= 0 && age < (f.coast_seconds ?? 0);
        if (!p.group.visible) continue;
        at = rotate(conj(turnQ), this.sample(f.coast!, age / f.coast_seconds!).at);
      }
      // it leaves the way the rocket stood at that moment, then slowly turns over
      p.nose ??= this.noseAt(p.drop ? p.drop.t0 : this.end);
      const nose = p.nose;
      const right = unit(cross(Math.abs(nose[2]) > 0.95 ? [1, 0, 0] : [0, 0, 1], nose));
      pose(p.group, turn, centre, at, basis(right, nose, cross(right, nose)));
      const slip = Math.min(age * (p.drop ? 1.6 : 7), 400) + (p.drop ? 0 : 1.5);
      const roll = smooth(0.4, 6, age) * age * p.spin[0]! * (p.drop ? 0.55 : 2.2);
      const own = new THREE.Matrix4().makeTranslation(p.away[0] * slip, p.middle - (p.drop && !p.away[0] && !p.away[1] ? Math.min(age * 2.2, 60) : 0), p.away[1] * slip)
        .multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(roll, 0, roll * p.spin[1]!)))
        .multiply(new THREE.Matrix4().makeTranslation(0, -p.middle, 0));
      p.group.matrix.multiply(own);
      p.group.updateMatrixWorld(true);
      p.local.forEach((w, i) => p.planes[i]!.copy(w).applyMatrix4(p.group.matrixWorld));
    }
  }

  private noseAt(t: number): V3 {
    const s = this.show.file.series;
    const f = this.show.file.path_fixed;
    let i = Math.max(0, s.t.findIndex((x) => x >= t));
    if (s.t.at(-1)! < t) i = s.t.length - 1;
    const j = Math.max(0, i - 1);
    const up = normal3(f[i]!);
    const dir = unit(sub(f[i]!, f[j === i ? i : j]!));
    const flat = sub(dir, mul(up, dot(dir, up)));
    const along = len(flat) > 1e-6 ? unit(flat) : up;
    const p = (s.pitch[i]! * Math.PI) / 180;
    return unit([up[0] * Math.sin(p) + along[0] * Math.cos(p), up[1] * Math.sin(p) + along[1] * Math.cos(p), up[2] * Math.sin(p) + along[2] * Math.cos(p)]);
  }

  /** Half the width of the rocket, as the flame sees it. */
  get width(): number {
    return Math.max(1, this.wide());
  }

  /** Half the width of what is flying now. */
  private wide(): number {
    const core = this.show.core;
    const s = this.show.stages?.[this.now.stage];
    if (!core) return (this.size.x + this.size.z) / 4;
    return s?.boosters && !this.jets.length ? s.ring + s.wide / 2 : core / 2;
  }

  get height(): number {
    return this.size.y;
  }

  get end(): number {
    return this.show.file.series.t.at(-1)!;
  }

  private sample(points: V3[], share: number, loop = false): { at: V3; dir: V3; step: number } {
    const n = points.length;
    const x = loop ? (((share % 1) + 1) % 1) * n : clamp(share, 0, 1) * (n - 1);
    const i = Math.min(loop ? n - 1 : n - 2, Math.floor(x));
    const a = points[i]!;
    const b = points[(i + 1) % n]!;
    return { at: between(points, i, x - i, loop), dir: unit(sub(b, a)), step: len(sub(b, a)) };
  }

  /** Where it is at a moment, known before anything is drawn, so that the camera beside it does not trail behind. */
  move(et: number, turn: Q4): void {
    const f = this.show.file;
    const t = et - this.show.liftoff;
    const u = t - this.end;
    const still = (p: V3): V3 => rotate(conj(turn), p);
    if (u < 0) {
      const { i, j, k } = this.between(t);
      this.local = mix(f.path_fixed[i]!, f.path_fixed[j]!, k);
    } else if (f.coast && f.coast_seconds && u < f.coast_seconds) this.local = still(this.sample(f.coast, u / f.coast_seconds).at);
    else if (f.orbit_path && f.orbit_seconds) this.local = still(this.sample(f.orbit_path, (u - (f.coast_seconds ?? 0)) / f.orbit_seconds, true).at);
    else if (f.coast?.length) this.local = still(f.coast.at(-1)!);
  }

  /** Where the way leads: latitude, longitude and height, from the pad on. */
  places(): [number, number, number][] {
    const f = this.show.file;
    const every = Math.max(1, Math.floor(f.path_fixed.length / 160));
    return f.path_fixed.filter((_, i) => i % every === 0).map((p, i) => {
      const n = unit(p);
      return [Math.asin(n[2]) * 57.29578, Math.atan2(n[1], n[0]) * 57.29578, f.series.height[i * every]!];
    });
  }

  /** The two known moments round this one, and how far it lies between them. */
  private between(t: number): { i: number; j: number; k: number } {
    const ts = this.show.file.series.t;
    let i = 0;
    let hi = ts.length - 1;
    while (t > 0 && hi - i > 1) {
      const m = (i + hi) >> 1;
      if (ts[m]! <= t) i = m;
      else hi = m;
    }
    const j = Math.min(ts.length - 1, i + 1);
    return { i, j, k: t <= 0 ? 0 : clamp((t - ts[i]!) / Math.max(1e-6, ts[j]! - ts[i]!), 0, 1) };
  }

  /** Move everything to a moment; `turn` is the world's rotation, `centre` its place relative to the camera. */
  update(et: number, globe: Globe, turnQ: Q4, turn: THREE.Matrix4, centre: V3, sun: V3, time: number, seed = 0): void {
    const f = this.show.file;
    const s = f.series;
    const t = et - this.show.liftoff;
    const n = this.now;
    n.t = t;
    let nose: V3;
    let head = 0;
    let burning = 0;
    const inertial = (p: V3): V3 => rotate(conj(turnQ), p);
    if (t < this.end) {
      const ts = s.t;
      const { i, j, k } = this.between(t);
      this.local = mix(f.path_fixed[i]!, f.path_fixed[j]!, k);
      n.phase = t < 0 ? "waiting" : "climbing";
      n.height = lerp(s.height[i]!, s.height[j]!, k);
      n.shown = Math.max(0, n.height - s.height[0]!);
      n.speed = lerp(s.speed[i]!, s.speed[j]!, k);
      n.air = t < 0 ? 0 : lerp(s.air_speed[i]!, s.air_speed[j]!, k);
      n.g = t < 0 ? 1 : lerp(s.g[i]!, s.g[j]!, k);
      n.stage = s.stage[i]!;
      head = (i + k) / (ts.length - 1);
      const up = normal3(this.local);
      const dir = unit(sub(f.path_fixed[j]!, f.path_fixed[i]!));
      const along = t <= 0 || dot(dir, up) > 0.9999 ? up : unit(sub(dir, mul(up, dot(dir, up))));
      const pitch = (lerp(s.pitch[i]!, s.pitch[j]!, k) * Math.PI) / 180;
      nose = t < 4 ? up : unit(mix(up, unit([up[0] * Math.sin(pitch) + along[0] * Math.cos(pitch), up[1] * Math.sin(pitch) + along[1] * Math.cos(pitch), up[2] * Math.sin(pitch) + along[2] * Math.cos(pitch)]), smooth(4, 14, t)));
      const lost = s.mass[i]! - s.mass[j]!;
      burning = t > -2.2 && (t < 0 || (lost > 0 && s.stage[i] === s.stage[j])) ? smooth(-2.2, -0.4, t) : 0;
    } else {
      head = 1;
      n.air = null;
      const u = t - this.end;
      if (f.coast && f.coast_seconds && u < f.coast_seconds) {
        const p = this.sample(f.coast, u / f.coast_seconds);
        this.local = inertial(p.at);
        nose = inertial(p.dir);
        n.phase = "coasting";
        n.speed = p.step / (f.coast_seconds / (f.coast.length - 1));
      } else if (f.orbit_path && f.orbit_seconds) {
        const p = this.sample(f.orbit_path, (u - (f.coast_seconds ?? 0)) / f.orbit_seconds, true);
        this.local = inertial(p.at);
        nose = inertial(p.dir);
        n.phase = "orbit";
        n.speed = p.step / (f.orbit_seconds / f.orbit_path.length);
      } else {
        const end = f.coast?.at(-1);
        if (end) this.local = inertial(end);
        nose = normal3(this.local);
        n.phase = "down";
        n.speed = 0;
      }
      n.height = n.shown = locate(globe.shape, this.local).height;
      n.stage = s.stage.at(-1)!;
      n.g = 0;
    }
    const start = f.path_fixed[0]!;
    n.downrange = Math.acos(clamp(dot(unit(start), unit(this.local)), -1, 1)) * globe.shape.a;
    this.nose = nose;
    // the rocket
    const right = unit(cross(Math.abs(nose[2]) > 0.95 ? [1, 0, 0] : [0, 0, 1], nose));
    pose(this.rocket, turn, centre, this.local, basis(right, nose, cross(right, nose)));
    this.rocket.updateMatrixWorld(true);
    const lost = !!f.mishap && f.mishap.kind !== "engine_out" && t >= this.end;
    this.rocket.visible = this.ready && !lost && !(n.phase === "down" && f.falls_back);
    const gone = n.stage > 0 ? (this.show.stages?.[n.stage - 1]?.top ?? 0) : 0;
    this.body?.traverse((o) => {
      const b = o instanceof THREE.Mesh ? (o.geometry as THREE.BufferGeometry).userData.belongs : null;
      if (b === "booster") o.visible = !(this.show.stages?.[0]?.boosters && n.stage > 0);
      if (b === "nose") o.visible = f.nose_off_s === undefined || f.nose_off_s === null || t < f.nose_off_s;
    });
    if (this.ready) this.shed(t, turnQ, turn, centre);
    this.cut.setFromNormalAndCoplanarPoint(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, gone > 0 ? gone : -9999, 0)).applyMatrix4(this.rocket.matrixWorld);
    const airless = this.airless;
    const thin = airless ? 1 : smooth(4e3, 60e3, n.height);
    const w = Math.max(1, this.wide());
    const wide = w * lerp(1.7, 7, thin);
    const long = w * lerp(17, 26, thin) * (0.96 + 0.04 * Math.sin(time * 31));
    this.plume.position.y = gone + 0.2;
    this.plume.scale.set(wide, long, wide);
    const u = this.plume.material.uniforms;
    u.uTime!.value = time;
    u.uSeed!.value = seed;
    u.uShow!.value = burning * (1 - 0.35 * thin);
    u.uThin!.value = thin;
    u.uSize!.value.set(wide, long);
    const upright = dot(nose, normal3(this.local));
    const above = Math.max(0, n.height - s.height[0]!) + gone;
    u.uGround!.value = t < this.end && upright > 0.5 ? Math.max(0.02, (above + 0.6) / long / upright) : 9;
    this.plume.visible = burning > 0.01;
    if (this.plume.visible) {
      this.plume.updateMatrixWorld(true);
      u.uEyeAt!.value.set(0, 0, 0).applyMatrix4(this.back.copy(this.plume.matrixWorld).invert());
    }
    this.jets.forEach((j, i) => {
      const s = this.show.stages![0]!;
      j.visible = this.plume.visible && n.stage === 0;
      if (!j.visible) return;
      const k = Math.max(0.6, s.wide / 2);
      const wide2 = k * lerp(1.7, 7, thin);
      const long2 = k * lerp(19, 28, thin);
      j.scale.set(wide2, long2, wide2);
      j.updateMatrixWorld(true);
      const v = j.material.uniforms;
      for (const name of ["uTime", "uShow", "uThin"] as const) v[name]!.value = u[name]!.value;
      v.uSeed!.value = seed + i * 0.37;
      v.uSize!.value.set(wide2, long2);
      v.uGround!.value = t < this.end && upright > 0.5 ? Math.max(0.02, (above + 0.6) / long2 / upright) : 9;
      v.uEyeAt!.value.set(0, 0, 0).applyMatrix4(this.back.copy(j.matrixWorld).invert());
    });
    // a rocket that is torn apart: a ball of fire that burns out within seconds
    const burst = lost ? Math.exp(-(t - this.end) * 0.8) * smooth(0, 0.12, t - this.end) : 0;
    if (burst > 0.01) {
      const big = w * (16 + 26 * (1 - burst));
      this.rocket.visible = true;
      if (this.body) this.body.visible = false;
      this.plume.visible = true;
      this.plume.position.y = big * 0.6 + this.size.y * 0.3;
      this.plume.scale.set(big, big * 1.2, big);
      this.plume.updateMatrixWorld(true);
      u.uShow!.value = burst * 2.4;
      u.uThin!.value = 0.12;
      u.uSize!.value.set(big, big * 1.2);
      u.uGround!.value = 9;
      u.uEyeAt!.value.set(0, 0, 0).applyMatrix4(this.back.copy(this.plume.matrixWorld).invert());
      burning = burst * 9;
    } else if (this.body) this.body.visible = true;
    this.blaze = burning * (1 - 0.6 * thin) * (0.93 + 0.07 * Math.sin(time * 47) * Math.sin(time * 19));
    this.blazeAt = sub(this.local, mul(nose, Math.min(long * 0.22, above * 0.7) - gone));
    if (lost) this.blazeAt = f.path_fixed.at(-1)!;
    this.lamp.position.y = gone - Math.min(long * 0.2, above * 0.6) - 0.5;
    this.lamp.intensity = this.blaze * w * w * 900;
    // paths
    this.climb.set(centre, t > -1 ? 0.9 : 0.25, head, turn);
    const after = t - this.end;
    this.coast?.set(centre, after > 0 ? 0.8 : 0.16, after > 0 ? clamp(after / (f.coast_seconds ?? 1), 0, 1) : 1);
    this.ring?.set(centre, after > (f.coast_seconds ?? 0) ? 0.7 : 0.12, 1);
    this.smoke(t, turn, centre, sun);
  }

  private back = new THREE.Matrix4();
  nose: V3 = [0, 0, 1];

  /** Clouds of steam at the pad and a trail in thick air; flat sheets of dust where there is none. */
  private smoke(t: number, turn: THREE.Matrix4, centre: V3, sun: V3): void {
    const f = this.show.file;
    const start = f.path_fixed[0]!;
    const up = normal3(start);
    const e = unit(cross([0, 0, 1], up));
    const n = cross(up, e);
    const w = Math.max(2, this.size.x / 2);
    const at = (i: number): number => ((Math.sin(i * 127.1) * 43758.5453) % 1 + 1) % 1;
    const m = new THREE.Matrix4().copy(turn);
    const o = new THREE.Vector3(...start).applyMatrix4(turn);
    m.setPosition(o.x + centre[0], o.y + centre[1], o.z + centre[2]);
    this.puffs.matrix.copy(m);
    this.puffs.matrixWorldNeedsUpdate = true;
    const lost = f.mishap && f.mishap.kind !== "engine_out" ? t - this.end : -1;
    this.puffs.visible = (t > -3 && t < 300) || (lost >= 0 && lost < 16);
    if (!this.puffs.visible) return;
    const pad = this.airless && lost < 0 ? PUFFS : PAD;
    // the hot gas flies on with the wreck at first, then the air holds it back
    const last = f.path_fixed.at(-1)!;
    const drift = this.airless ? 1 : (1 - Math.exp(-0.12 * lost)) / Math.max(1e-3, 0.12 * lost);
    const burst = lost >= 0 ? add(sub(last, start), mul(add(sub(this.local, last), mul(this.noseAt(this.end), this.size.y * 0.42)), drift)) : null;
    const body = Math.max(w, this.size.y * 0.075);
    if (burst) this.blazeAt = add(burst, start);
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
          const reach = this.airless ? age * 26 * push : 62 * push * (1 - Math.exp(-age * 0.55));
          const rise = this.airless ? 1.5 + age * 0.5 : 3 + (age * 1.7 + 12 * (1 - Math.exp(-age * 0.3))) * at(i + 900);
          p = [e[0] * Math.cos(a) * reach + n[0] * Math.sin(a) * reach + up[0] * rise, e[1] * Math.cos(a) * reach + n[1] * Math.sin(a) * reach + up[1] * rise, e[2] * Math.cos(a) * reach + n[2] * Math.sin(a) * reach + up[2] * rise];
          size = w * (this.airless ? 1.5 + age * 1.6 : 2.6 + 7 * (1 - Math.exp(-age * 0.4)) + age * 0.18);
          show = this.airless ? 0.35 * smooth(0, 0.4, age) * smooth(5, 1, age) : 0.78 * smooth(0, 0.7, age) * smooth(52, 16, age);
        }
      } else if (burst) {
        // the cloud of a rocket that burst: thrown out at once, then hanging in the air
        const a = at(i) * Math.PI * 2;
        const z = at(i + 300) * 2 - 1;
        const far = body * (1.5 + 13 * (1 - Math.exp(-lost * 1.5)) + (this.airless ? lost * 9 : 0)) * (0.25 + 0.75 * at(i + 600));
        const flat = Math.sqrt(1 - z * z);
        p = add(burst, [e[0] * Math.cos(a) * flat * far + n[0] * Math.sin(a) * flat * far + up[0] * z * far, e[1] * Math.cos(a) * flat * far + n[1] * Math.sin(a) * flat * far + up[1] * z * far, e[2] * Math.cos(a) * flat * far + n[2] * Math.sin(a) * flat * far + up[2] * z * far]);
        size = body * (1.6 + 4.5 * (1 - Math.exp(-lost * 1.1)) + lost * 0.25);
        show = 0.9 * smooth(0, 0.12, lost) * smooth(this.airless ? 3 : 15, this.airless ? 0.3 : 4, lost);
      } else {
        const k = (i - pad) / (PUFFS - pad);
        const born = 0.5 + k * 48;
        const age = t - born;
        if (age > 0) {
          const s = f.series.t;
          const j = Math.max(0, s.findIndex((x) => x >= born) - 1);
          const b = f.path_fixed[j + 1] ?? f.path_fixed[j]!;
          const q = mix(f.path_fixed[j]!, b, clamp((born - s[j]!) / Math.max(1e-6, (s[j + 1] ?? born + 1) - s[j]!), 0, 1));
          p = sub(q, start);
          size = w * (1.6 + 5 * (1 - Math.exp(-age * 0.12)) + len(p) * 0.012);
          show = 0.55 * smooth(0, 1.2, age) * smooth(170, 40, age) * smooth(17e3, 9e3, f.series.height[j]!);
        }
      }
      this.all[i] = [p[0], p[1], p[2], size, show, at(i + 77)];
    }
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
    const c = this.airless ? this.dust : new THREE.Color(0.86, 0.86, 0.85);
    u.uTint!.value.set(c.r, c.g, c.b);
    u.uSunTint!.value.set(1.05 * day, lerp(1.02, 0.72, low) * day, lerp(0.96, 0.48, low) * day);
    if (this.airless) u.uSoft!.value.set(0.02, 0.02, 0.02);
    else u.uSoft!.value.set(0.01 + 0.17 * day, 0.012 + 0.2 * day, 0.016 + 0.26 * day);
    u.uSunWay!.value.set(...sun);
    const b = sub(this.blazeAt, start);
    u.uFlame!.value.set(b[0], b[1], b[2], this.airless ? 0 : this.blaze * 2.6);
  }

  private all: number[][] = [];

  free(): void {
    this.climb.free();
    this.coast?.free();
    this.ring?.free();
    this.plume.geometry.dispose();
    this.plume.material.dispose();
    this.lamp.dispose();
    this.jets.forEach((j) => j.material.dispose());
    this.made.forEach((m) => m.dispose());
    this.made = [];
    this.puffs.geometry.dispose();
    this.puffs.material.dispose();
    this.group.removeFromParent();
  }
}
