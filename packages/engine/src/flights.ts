/** Plays a calculated flight back as it happened: the rocket, its flame, its smoke and its path. */

import * as THREE from "three";
import { Model, pose } from "./builds";
import { Globe } from "./globe";
import { locate } from "./geo";
import { Q4, V3, basis, clamp, conj, cross, dot, len, lerp, mix, mul, normal3, rotate, smooth, sub, unit } from "./math";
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
}

export interface FlightShow {
  id: string;
  name: string;
  body: string;
  /** TDB seconds past J2000 at liftoff. */
  liftoff: number;
  url: string;
  file: FlightFile;
  /** Heights (metres up the rocket) below which each spent stage has gone. */
  stages?: number[];
}

export interface FlightNow {
  t: number;
  phase: "waiting" | "climbing" | "coasting" | "orbit" | "down";
  height: number;
  /** What the owner reads: metres above the pad while climbing, above the world's reference level in orbit. */
  shown: number;
  speed: number;
  downrange: number;
  stage: number;
  g: number;
}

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
  /** In the world's own axes. */
  local: V3;
  now: FlightNow = { t: 0, phase: "waiting", height: 0, shown: 0, speed: 0, downrange: 0, stage: 0, g: 0 };

  constructor(
    readonly show: FlightShow,
    private airless: boolean,
    noise: THREE.Texture,
    dust: number,
  ) {
    const f = show.file;
    this.local = f.path_fixed[0]!;
    this.climb = new Track(f.path_fixed.flat(), 0xffb35c, -1);
    this.group.add(this.climb.line);
    if (f.coast) {
      this.coast = new Track(f.coast.flat(), 0x8fc7ff, -1);
      this.group.add(this.coast.line);
    }
    if (f.orbit_path) {
      this.ring = new Track(f.orbit_path.flat(), 0x7ce0c0, 0, true);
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

  wear(m: Model, copy: (m: THREE.Material) => THREE.Material): void {
    const body = m.scene.clone(true);
    body.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.material = copy(o.material as THREE.Material);
        (o.material as THREE.Material).clippingPlanes = [this.cut];
        (o.material as THREE.Material).side = THREE.DoubleSide;
      }
    });
    this.size = m.box.getSize(new THREE.Vector3());
    this.rocket.add(body);
    this.ready = true;
  }

  /** Half the width of the rocket, as the flame sees it. */
  get width(): number {
    return Math.max(1, (this.size.x + this.size.z) / 4);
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
    return { at: mix(a, b, x - i), dir: unit(sub(b, a)), step: len(sub(b, a)) };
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
      let i = 0;
      const ts = s.t;
      if (t > 0) {
        let lo = 0;
        let hi = ts.length - 1;
        while (hi - lo > 1) {
          const m = (lo + hi) >> 1;
          if (ts[m]! <= t) lo = m;
          else hi = m;
        }
        i = lo;
      }
      const j = Math.min(ts.length - 1, i + 1);
      const k = t <= 0 ? 0 : clamp((t - ts[i]!) / Math.max(1e-6, ts[j]! - ts[i]!), 0, 1);
      this.local = mix(f.path_fixed[i]!, f.path_fixed[j]!, k);
      n.phase = t < 0 ? "waiting" : "climbing";
      n.height = lerp(s.height[i]!, s.height[j]!, k);
      n.shown = Math.max(0, n.height - s.height[0]!);
      n.speed = t < 0 ? 0 : lerp(s.air_speed[i]!, s.air_speed[j]!, k);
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
    this.rocket.visible = this.ready && !(n.phase === "down" && f.falls_back);
    const gone = n.stage > 0 ? (this.show.stages?.[n.stage - 1] ?? 0) : 0;
    this.cut.setFromNormalAndCoplanarPoint(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, gone > 0 ? gone : -9999, 0)).applyMatrix4(this.rocket.matrixWorld);
    const airless = this.airless;
    const thin = airless ? 1 : smooth(4e3, 60e3, n.height);
    const w = Math.max(1, (this.size.x + this.size.z) / 4);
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
    this.blaze = burning * (1 - 0.6 * thin) * (0.93 + 0.07 * Math.sin(time * 47) * Math.sin(time * 19));
    this.blazeAt = sub(this.local, mul(nose, Math.min(long * 0.22, above * 0.7) - gone));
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
    this.puffs.visible = t > -3 && t < 300;
    if (!this.puffs.visible) return;
    const pad = this.airless ? PUFFS : PAD;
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
    this.puffs.geometry.dispose();
    this.puffs.material.dispose();
    this.group.removeFromParent();
  }
}
