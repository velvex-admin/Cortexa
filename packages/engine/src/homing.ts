/** What a stage wears on its way back, and what it lands on. Sizes follow what is published for Falcon 9; the rest is drawn. */

import * as THREE from "three";
import { V3, clamp, len, lerp, sub, unit } from "./math";

export interface HomeWay {
  to: "pad" | "sea" | "far"; by: "legs" | "net" | "tower"; place: string; latitude: number; longitude: number; stage: string; used_kg: number; touch_ms: number; seconds: number; top_m: number;
  burns: { what: "back" | "brake" | "land"; from: number; to: number; engines: number; first: number }[];
}

/** Legs that fold down, fins that open, and for a landing at sea the ship. The foot of the stage is at zero, y points to its nose. */
export class Gear {
  readonly group = new THREE.Group();
  readonly ship: THREE.Group | null = null;
  /** How high the foot of the stage stands above the ground on its legs, metres. */
  readonly stands: number;
  private legs: { pivot: THREE.Group; strut: THREE.Mesh; around: number }[] = [];
  private fins: THREE.Group[] = [];
  private made: (THREE.Material | THREE.BufferGeometry)[] = [];

  constructor(way: HomeWay, private radius: number, long: number, copy: (m: THREE.Material) => THREE.Material) {
    const r = radius;
    const mat = (color: number, rough: number, metal = 0): THREE.MeshStandardMaterial => {
      const m = copy(new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal })) as THREE.MeshStandardMaterial;
      this.made.push(m);
      return m;
    };
    const mesh = (g: THREE.BufferGeometry, m: THREE.Material): THREE.Mesh => {
      this.made.push(g);
      const x = new THREE.Mesh(g, m);
      x.castShadow = x.receiveShadow = true;
      return x;
    };
    const dark = mat(0x26282b, 0.55, 0.2);
    const metal = mat(0x7d8187, 0.4, 0.8);
    this.stands = way.by === "legs" ? 0.62 * r : 0;
    if (way.by === "legs") {
      const n = r > 3 ? 6 : 4;
      for (let i = 0; i < n; i++) {
        const around = ((i + 0.5) / n) * Math.PI * 2;
        const holder = new THREE.Group();
        holder.rotation.y = around;
        const pivot = new THREE.Group();
        pivot.position.set(1.02 * r, 1.25 * r, 0);
        const L = 4.35 * r;
        const blade = mesh(new THREE.CylinderGeometry(0.16 * r, 0.36 * r, L, 4, 1).rotateY(Math.PI / 4).scale(0.45, 1, 1.5).translate(0, L / 2, 0), dark);
        const foot = mesh(new THREE.CylinderGeometry(0.24 * r, 0.3 * r, 0.12 * r, 12).rotateZ(Math.PI / 2).translate(0, L, 0), metal);
        pivot.add(blade, foot);
        const strut = mesh(new THREE.CylinderGeometry(0.075 * r, 0.1 * r, 1, 8).translate(0, 0.5, 0), metal);
        holder.add(pivot, strut);
        this.group.add(holder);
        this.legs.push({ pivot, strut, around });
      }
    }
    for (let i = 0; i < 4; i++) {
      const holder = new THREE.Group();
      holder.rotation.y = (i / 4) * Math.PI * 2;
      const pivot = new THREE.Group();
      pivot.position.set(1.02 * r, long - 0.9 * r, 0);
      const wide = 0.66 * r;
      const high = 0.82 * r;
      // a grid: bars across and along
      for (let k = 0; k <= 4; k++) pivot.add(mesh(new THREE.BoxGeometry(high, 0.1 * r, 0.03 * r).translate(high / 2 + 0.1 * r, 0, ((k / 4) - 0.5) * wide), metal));
      for (let k = 0; k <= 5; k++) pivot.add(mesh(new THREE.BoxGeometry(0.03 * r, 0.1 * r, wide).translate(0.1 * r + (k / 5) * high, 0, 0), metal));
      holder.add(pivot);
      this.group.add(holder);
      this.fins.push(pivot);
    }
    if (way.to === "sea") {
      const s = new THREE.Group();
      const hull = mat(0x2a2d31, 0.8, 0.3);
      const deck = mat(0x3a3d40, 0.92);
      const paint = mat(0xd8d2bd, 0.9);
      const box = (x: number, y: number, z: number, w: number, h: number, d: number, m: THREE.Material): void => void s.add(mesh(new THREE.BoxGeometry(w, h, d).translate(x, y - h / 2, z), m));
      box(0, -0.3, 0, 91, 9, 31, hull);
      box(0, 0, 0, 78, 0.8, 52, deck);
      s.add(mesh(new THREE.RingGeometry(19.4, 20.6, 72).rotateX(-Math.PI / 2).translate(0, 0.03, 0), paint));
      s.add(mesh(new THREE.RingGeometry(7.6, 8.4, 48).rotateX(-Math.PI / 2).translate(0, 0.03, 0), paint));
      for (const x of [-42, 42]) {
        box(x, 3.4, -9, 5, 3.4, 12, hull);
        box(x, 2.9, 8, 5, 2.9, 8, metal);
      }
      if (way.by === "net") for (const x of [-17, 17]) for (const z of [-17, 17]) box(x, 0.72 * long, z, 2.2, 0.72 * long, 2.2, metal);
      s.matrixAutoUpdate = false;
      s.visible = false;
      this.ship = s;
    }
  }

  /** `legs` and `fins`: 0 folded, 1 out. */
  set(legs: number, fins: number): void {
    const r = this.radius;
    for (const l of this.legs) {
      const angle = lerp(0.03, 2.02, legs);
      l.pivot.rotation.z = -angle;
      const L = 4.35 * r;
      const from = new THREE.Vector3(1.0 * r, 4.7 * r, 0);
      const to = new THREE.Vector3(1.02 * r + Math.sin(angle) * L * 0.72, 1.25 * r + Math.cos(angle) * L * 0.72, 0);
      l.strut.position.copy(from);
      l.strut.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize());
      l.strut.scale.set(1, Math.max(0.01, to.distanceTo(from)), 1);
      l.strut.visible = legs > 0.02;
    }
    for (const f of this.fins) f.rotation.z = lerp(-Math.PI / 2 + 0.05, 0, fins);
  }

  free(): void {
    for (const m of this.made) m.dispose();
    this.group.removeFromParent();
    this.ship?.removeFromParent();
  }
}

export interface HomeTrack { t0: number; t: number[]; path: V3[]; v: V3[]; nose: V3[]; height: number[]; speed: number[]; home: HomeWay }

/** The state of a returning stage at a moment: a curve through the calculated points and their velocities. */
export function onWay(d: HomeTrack, age: number): { at: V3; nose: V3; height: number; speed: number; g: number; burn: HomeWay["burns"][number] | null } {
  const ts = d.t;
  const u = clamp(age, ts[0]!, ts.at(-1)!);
  let a = 0;
  let b = ts.length - 1;
  while (b - a > 1) {
    const m = (a + b) >> 1;
    if (ts[m]! <= u) a = m;
    else b = m;
  }
  const h = ts[b]! - ts[a]! || 1e-6;
  const s = clamp((u - ts[a]!) / h, 0, 1);
  const [p, q, v, w] = [d.path[a]!, d.path[b]!, d.v[a]!, d.v[b]!];
  const [k0, k1, k2, k3] = [(1 + 2 * s) * (1 - s) ** 2, s * (1 - s) ** 2, s * s * (3 - 2 * s), s * s * (s - 1)];
  const at = [0, 1, 2].map((i) => k0 * p[i]! + k1 * h * v[i]! + k2 * q[i]! + k3 * h * w[i]!) as V3;
  const nose = unit([0, 1, 2].map((i) => lerp(d.nose[a]![i]!, d.nose[b]![i]!, s)) as V3);
  const burn = age < ts.at(-1)! ? (d.home.burns.find((x) => u >= x.from && u < x.to) ?? null) : null;
  // what is felt: the change of the speed without gravity; near enough for the display
  const pull = 9.80665;
  const up = unit(at);
  const change = sub(w, v).map((x) => x / h) as V3;
  const g = age >= ts.at(-1)! ? 1 : len([change[0] + up[0] * pull, change[1] + up[1] * pull, change[2] + up[2] * pull]) / pull;
  return { at, nose, height: lerp(d.height[a]!, d.height[b]!, s), speed: age >= ts.at(-1)! ? 0 : lerp(d.speed[a]!, d.speed[b]!, s), g, burn };
}

/** How fast the time may run while the stage is watched: slowly where it burns and lands. */
export function paceHome(d: HomeTrack, age: number, frame: number): number {
  const end = d.t.at(-1)!;
  const left = end - age;
  if (age > end + 9) return 4;
  if (left < 24) return 1;
  const near = d.home.burns.some((b) => (age > b.from - 3 && age < b.from + 7) || (age > b.to - 4 && age < b.to + 2));
  const r = age < 14 ? 1.5 : near ? 2 : 10;
  const next = Math.min(left - 24, ...d.home.burns.map((b) => b.from - 3 - age).filter((x) => x > 0));
  return clamp(next / Math.max(0.3, 3 * frame), 1, r);
}
