/** Loose stones, grass and shrubs around the camera. Always the same ones in the same place, but drawn, not surveyed (D-67). */

import { GAINS } from "./air";
import * as THREE from "three";
import { mergeVertices } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { Globe, Memo } from "./globe";
import { eastNorthUp, offset, place } from "./geo";
import { V3, clamp, smooth, sub } from "./math";
import { Skins } from "./skins";

export interface Yard { x: number; y: number; r: number }
export interface Road { ax: number; ay: number; bx: number; by: number; w: number }
export interface Anchor { body: string; lat: number; lon: number; p: V3 }

interface Kind {
  id: "pebble" | "stone" | "boulder" | "grass" | "shrub";
  reach: number;
  cell: number;
  size: [number, number];
  most: number;
  shapes: THREE.BufferGeometry[];
  material: THREE.MeshStandardMaterial;
  cast: boolean;
}

/** Same numbers for the same spot, whatever was visited before. */
function luck(i: number, j: number, k: number): number {
  let h = (i * 374761393 + j * 668265263 + k * 1274126177) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = Math.imul(h ^ (h >>> 16), 2246822519);
  return ((h ^ (h >>> 13)) >>> 0) / 4294967296;
}
function drift(x: number, y: number, k: number): number {
  const i = Math.floor(x);
  const j = Math.floor(y);
  const s = (x - i) ** 2 * (3 - 2 * (x - i));
  const t = (y - j) ** 2 * (3 - 2 * (y - j));
  return (luck(i, j, k) * (1 - s) + luck(i + 1, j, k) * s) * (1 - t) + (luck(i, j + 1, k) * (1 - s) + luck(i + 1, j + 1, k) * s) * t;
}

function rock(seed: number, detail: number): THREE.BufferGeometry {
  const raw = new THREE.IcosahedronGeometry(1, detail);
  raw.deleteAttribute("normal");
  raw.deleteAttribute("uv");
  const g = mergeVertices(raw, 1e-4);
  const p = g.getAttribute("position");
  const cuts = Array.from({ length: 9 }, (_, i) => {
    const a = luck(seed, i, 1) * Math.PI * 2;
    const z = luck(seed, i, 2) * 2 - 1;
    const s = Math.sqrt(1 - z * z);
    return { n: new THREE.Vector3(s * Math.cos(a), z, s * Math.sin(a)), d: 0.58 + 0.36 * luck(seed, i, 3) };
  });
  const long = new THREE.Vector3(0.85 + 0.4 * luck(seed, 1, 9), 0.55 + 0.3 * luck(seed, 2, 9), 0.75 + 0.35 * luck(seed, 3, 9));
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const bump = drift(v.x * 2.1 + 7, v.y * 2.1 + v.z * 1.7 + seed, 11) * 0.22 + drift(v.x * 5 + 3, v.z * 5 + v.y * 4.1 + seed, 12) * 0.1;
    for (const c of cuts) {
      const over = v.dot(c.n) - c.d;
      if (over > 0) v.addScaledVector(c.n, -over * 0.92);
    }
    v.multiplyScalar(0.92 + bump).multiply(long);
    p.setXYZ(i, v.x, v.y, v.z);
  }
  g.computeVertexNormals();
  return g;
}

function tuft(seed: number): THREE.BufferGeometry {
  const p: number[] = [];
  const c: number[] = [];
  const n: number[] = [];
  for (let b = 0; b < 8; b++) {
    const a = luck(seed, b, 21) * Math.PI * 2;
    const r = luck(seed, b, 22) * 0.55;
    const x = Math.cos(a * 3.1) * r;
    const z = Math.sin(a * 3.1) * r;
    const tall = 0.55 + 0.6 * luck(seed, b, 23);
    const lean = 0.2 + 0.55 * luck(seed, b, 24);
    const w = 0.03 + 0.022 * luck(seed, b, 25);
    const at = (t: number, s: number): number[] => [x + Math.cos(a) * lean * t * t + Math.sin(a) * w * s * (1 - t * 0.9), tall * t * (1 - 0.18 * t), z + Math.sin(a) * lean * t * t - Math.cos(a) * w * s * (1 - t * 0.9)];
    const [l0, r0, l1, r1, tip] = [at(0, -1), at(0, 1), at(0.55, -1), at(0.55, 1), at(1, 0)];
    p.push(...l0!, ...r0!, ...l1!, ...r0!, ...r1!, ...l1!, ...l1!, ...r1!, ...tip!);
    for (const t of [0, 0, 0.55, 0, 0.55, 0.55, 0.55, 0.55, 1]) {
      const k = 0.42 + 0.75 * t;
      c.push(k, k, k * (1 - 0.15 * t));
      n.push(Math.cos(a) * 0.35, 0.9, Math.sin(a) * 0.35);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
  return g;
}

function bush(seed: number): THREE.BufferGeometry {
  const p: number[] = [];
  const c: number[] = [];
  const n: number[] = [];
  const v = (x: THREE.Vector3): void => void p.push(x.x, x.y, x.z);
  for (let i = 0; i < 120; i++) {
    const a = luck(seed, i, 31) * Math.PI * 2;
    const h = luck(seed, i, 32);
    const out = 0.55 + 0.45 * Math.sqrt(luck(seed, i, 33));
    const lump = 0.75 + 0.5 * drift(Math.cos(a) * 1.7 + 5, Math.sin(a) * 1.7 + h * 2.3 + seed, 34);
    const s = Math.sqrt(1 - h * h);
    const at = new THREE.Vector3(Math.cos(a) * s * out * lump, 0.06 + h * out * 0.92 * lump, Math.sin(a) * s * out * lump);
    const face = new THREE.Vector3(Math.cos(a) * s + (luck(seed, i, 35) - 0.5) * 1.3, h + 0.35, Math.sin(a) * s + (luck(seed, i, 36) - 0.5) * 1.3).normalize();
    const side = new THREE.Vector3().crossVectors(face, new THREE.Vector3(luck(seed, i, 37) - 0.5, 0.4, luck(seed, i, 38) - 0.5)).normalize();
    const along = new THREE.Vector3().crossVectors(side, face);
    const w = 0.04 + 0.03 * luck(seed, i, 39);
    const q = (x: number, y: number): THREE.Vector3 => at.clone().addScaledVector(side, x * w).addScaledVector(along, y * w * 1.9);
    v(q(0, -1)); v(q(1, 0)); v(q(0, 1)); v(q(0, -1)); v(q(0, 1)); v(q(-1, 0));
    const k = (0.45 + 0.85 * out * (0.45 + 0.55 * h)) * (0.8 + 0.4 * luck(seed, i, 40));
    for (let j = 0; j < 6; j++) {
      c.push(k, k, k * 0.85);
      n.push(at.x * 0.8 + face.x * 0.3, at.y * 0.8 + 0.35, at.z * 0.8 + face.z * 0.3);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
  g.normalizeNormals();
  return g;
}

/** How stony a world is. */
const STONES: Record<string, number> = { earth: 0.3, mars: 1.25, venus: 1.5, titan: 0.9, moon: 0.85 };

export class Litter {
  readonly group = new THREE.Group();
  private kinds: Kind[];
  private meshes = new Map<string, THREE.InstancedMesh[]>();
  private last = new Map<string, { x: number; y: number; key: string }>();
  /** 0 none, 1 usual, more for the best pictures. */
  amount = 1;

  constructor(skins: Skins) {
    this.group.matrixAutoUpdate = false;
    const stone = new THREE.MeshStandardMaterial({ roughness: 0.95 });
    stone.name = "stones";
    void skins.dress(stone);
    const leaf = new THREE.MeshStandardMaterial({ roughness: 0.85, vertexColors: true, side: THREE.DoubleSide });
    const near = [1, 2, 3].map((s) => rock(s, 2));
    const big = [4, 5, 6, 7].map((s) => rock(s, 4));
    for (const g of [...near, ...big]) round(g);
    this.kinds = [
      { id: "pebble", reach: 13, cell: 0.42, size: [0.02, 0.09], most: 1100, shapes: near, material: stone, cast: false },
      { id: "stone", reach: 75, cell: 2.9, size: [0.09, 0.42], most: 700, shapes: near, material: stone, cast: true },
      { id: "boulder", reach: 520, cell: 27, size: [0.5, 2.2], most: 420, shapes: big, material: stone, cast: true },
      { id: "grass", reach: 20, cell: 0.3, size: [0.22, 0.75], most: 5200, shapes: [1, 2, 3].map(tuft), material: leaf, cast: false },
      { id: "shrub", reach: 170, cell: 3.3, size: [0.5, 2.3], most: 1400, shapes: [1, 2, 3].map(bush), material: leaf, cast: true },
    ];
  }

  /** `below` and `ahead`: the points below the camera and looked at, in metres east and north of the anchor. `far`: metres from the camera to the latter. */
  update(g: Globe, anchor: Anchor, below: [number, number], ahead: [number, number] | null, far: number, turn: THREE.Matrix4, centre: V3, yards: Yard[], roads: Road[], key: string, hurry: boolean): void {
    const at = new THREE.Vector3(...anchor.p).applyMatrix4(turn);
    this.group.matrix.copy(turn).setPosition(at.x + centre[0], at.y + centre[1], at.z + centre[2]);
    this.group.matrixWorldNeedsUpdate = true;
    const stony = STONES[g.id] ?? 0.7;
    // from the air they stand around what is looked at, so that looking around it changes nothing
    const [x, y] = ahead ?? below;
    for (const k of this.kinds) {
      const plant = k.id === "grass" || k.id === "shrub";
      const reach = k.reach * (k.id === "boulder" ? 1 : Math.sqrt(Math.max(0.3, this.amount)));
      const list = this.meshes.get(k.id);
      if (this.amount <= 0 || (ahead && far > reach * 2.2) || (plant && g.id !== "earth")) {
        list?.forEach((m) => (m.visible = false));
        this.last.delete(k.id);
        this.jobs.delete(k.id);
        continue;
      }
      const was = this.last.get(k.id);
      const full = `${key}/${this.amount}/${g.id}/${anchor.lat}/${anchor.lon}`;
      if (was && was.key === full && Math.hypot(was.x - x, was.y - y) < reach * 0.16) {
        list?.forEach((m) => (m.visible = m.count > 0));
        continue;
      }
      if (this.jobs.has(k.id) && was?.key === full) continue;
      this.last.set(k.id, { x, y, key: full });
      this.jobs.set(k.id, this.sow(k, g, g.shape.a, anchor, x, y, reach, stony, yards, roads, plant));
    }
    // a little at a time: a whole meadow at once would be felt
    const until = performance.now() + (hurry ? 1000 : 2.2);
    for (const [id, job] of this.jobs) {
      while (performance.now() < until) if (job.next().done) {
        this.jobs.delete(id);
        break;
      }
      if (performance.now() >= until) break;
    }
  }

  private jobs = new Map<string, Generator<void, void>>();
  /** Counts what has been laid down, for the shadows. */
  version = 0;

  get busy(): boolean {
    return this.jobs.size > 0;
  }

  private *sow(k: Kind, g: Globe, a: number, anchor: Anchor, x: number, y: number, reach: number, stony: number, yards: Yard[], roads: Road[], plant: boolean): Generator<void, void> {
    const most = Math.round(k.most * Math.max(1, this.amount));
    let list = this.meshes.get(k.id);
    if (list && list[0]!.instanceMatrix.count < most) {
      list.forEach((m) => { m.removeFromParent(); m.dispose(); });
      list = undefined;
    }
    if (!list) {
      list = k.shapes.map((shape) => {
        const m = new THREE.InstancedMesh(shape, k.material, most);
        m.frustumCulled = false;
        m.castShadow = k.cast;
        m.receiveShadow = true;
        m.setColorAt(0, new THREE.Color(1, 1, 1));
        m.count = 0;
        this.group.add(m);
        return m;
      });
      this.meshes.set(k.id, list);
    }
    const counts = list.map(() => 0);
    const places = list.map(() => [] as number[]);
    const colors = list.map(() => [] as number[]);
    const memo = { tone: {} as Memo, wet: {} as Memo, top: {} as Memo };
    const { e, n, u } = eastNorthUp(anchor.lat, anchor.lon);
    const frame = new THREE.Matrix4().makeBasis(new THREE.Vector3(...e), new THREE.Vector3(...u), new THREE.Vector3(-n[0], -n[1], -n[2]));
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const tilt = new THREE.Euler();
    const color = new THREE.Color();
    const i0 = Math.floor((x - reach) / k.cell);
    const i1 = Math.floor((x + reach) / k.cell);
    const j0 = Math.floor((y - reach) / k.cell);
    const j1 = Math.floor((y + reach) / k.cell);
    const kind = k.id.charCodeAt(0) + k.id.length * 7;
    for (let j = j0; j <= j1; j++) {
      yield;
      for (let i = i0; i <= i1; i++) {
        const px = (i + luck(i, j, kind)) * k.cell;
        const py = (j + luck(i, j, kind + 1)) * k.cell;
        const d = Math.hypot(px - x, py - y);
        if (d > reach) continue;
        const chance = luck(i, j, kind + 2);
        const patch = drift(px / (k.cell * 9), py / (k.cell * 9), kind + 3);
        if (!plant && chance > stony * (0.12 + 1.1 * patch * patch)) continue;
        if (yards.some((w) => Math.hypot(px - w.x, py - w.y) < w.r + 1) || roads.some((r) => far(px, py, r) < r.w + 0.6)) continue;
        const spot = offset(a, anchor.lat, anchor.lon, px, py);
        const tone = g.toneAt(spot.lat, spot.lon, memo.tone);
        const bright = tone ? tone[0] * 0.2126 + tone[1] * 0.7152 + tone[2] * 0.0722 : 0.2;
        if (g.id === "earth") {
          if (!tone || g.wetAt(spot.lat, spot.lon, memo.wet)) continue;
          const top = Math.max(tone[0], tone[1], tone[2], 1e-3);
          const green = clamp((tone[1] - Math.max(tone[0], tone[2] * 1.1)) / top * 5 + (0.06 - bright) * 9 + 0.15, bright < 0.3 ? 0.62 - bright : 0, 1);
          if (tone[2] > tone[1] * 1.7 && tone[2] > tone[0] * 2.2) continue; // water the survey missed
          if (plant ? bright > 0.3 || chance > green * (0.5 + 1.2 * patch) : green > 0.6 && chance > 0.05) continue;
        }
        const which = Math.floor(luck(i, j, kind + 4) * list.length);
        if (counts[which]! >= most) continue;
        const big = k.size[0] + (k.size[1] - k.size[0]) * luck(i, j, kind + 5) ** (plant ? 1.6 : 3.4);
        const size = big * smooth(1, 0.82, d / reach);
        const p = sub(g.surfaceAt(spot.lat, spot.lon, memo.top) ?? place(g.shape, spot.lat, spot.lon, g.heightAt(spot.lat, spot.lon)), anchor.p);
        tilt.set(plant ? 0 : (luck(i, j, kind + 6) - 0.5) * 0.7, luck(i, j, kind + 7) * Math.PI * 2, plant ? 0 : (luck(i, j, kind + 8) - 0.5) * 0.7);
        m.compose(new THREE.Vector3(), q.setFromEuler(tilt), new THREE.Vector3(size, size * (plant ? 0.8 + 0.4 * chance : 1), size)).premultiply(frame);
        const sink = plant ? -0.02 : size * (0.12 + 0.3 * luck(i, j, kind + 9));
        m.setPosition(p[0] - u[0] * sink, p[1] - u[1] * sink, p[2] - u[2] * sink);
        m.toArray(places[which]!, counts[which]! * 16);
        const vary = 0.72 + 0.5 * luck(i, j, kind + 10);
        if (plant) {
          const dry = luck(i, j, kind + 11) * 0.6;
          color.setRGB((0.15 + 0.2 * dry) * vary, (0.2 + 0.14 * dry) * vary, (0.055 + 0.05 * dry) * vary);
          if (tone) color.lerp(new THREE.Color(tone[0], tone[1], tone[2]).multiplyScalar(1.4), 0.25);
        } else if (tone) color.setRGB(tone[0], tone[1], tone[2]).multiplyScalar(vary * (g.id === "earth" ? 0.62 : 1.05 * (GAINS[g.id] ?? 1)));
        else color.setRGB(0.3, 0.29, 0.27).multiplyScalar(vary);
        color.toArray(colors[which]!, counts[which]! * 3);
        counts[which]!++;
      }
    }
    list.forEach((mesh, w) => {
      (mesh.instanceMatrix.array as Float32Array).set(places[w]!);
      (mesh.instanceColor!.array as Float32Array).set(colors[w]!);
      mesh.instanceMatrix.clearUpdateRanges();
      mesh.instanceMatrix.addUpdateRange(0, counts[w]! * 16);
      mesh.instanceColor!.clearUpdateRanges();
      mesh.instanceColor!.addUpdateRange(0, counts[w]! * 3);
      mesh.count = counts[w]!;
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
      mesh.instanceColor!.needsUpdate = true;
    });
    if (k.cast) this.version++;
  }

  free(): void {
    for (const l of this.meshes.values()) l.forEach((m) => m.dispose());
    this.group.removeFromParent();
  }
}

/** Distance from a road's middle line. */
export function far(x: number, y: number, r: Road): number {
  const dx = r.bx - r.ax;
  const dy = r.by - r.ay;
  const t = clamp(((x - r.ax) * dx + (y - r.ay) * dy) / Math.max(1e-6, dx * dx + dy * dy), 0, 1);
  return Math.hypot(x - r.ax - dx * t, y - r.ay - dy * t);
}

function round(g: THREE.BufferGeometry): void {
  const p = g.getAttribute("position");
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    uv[i * 2] = p.getX(i) + p.getY(i) * 0.6;
    uv[i * 2 + 1] = p.getZ(i) + p.getY(i) * 0.7;
  }
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
}
