/** What stands on the real launch pads: towers, lightning masts, erectors, platforms (D-98).

    Places and heights come from the register. The lattice, the floors and the arms are drawn so that they look right and are illustrative. Everything is made of beams of one shape,
    so that a whole pad costs a handful of drawing calls. */

import * as THREE from "three";
import { clamp, lerp, smooth } from "./math";

export type WorkKind = "tower" | "mast" | "strongback" | "platform" | "gantry" | "catcher" | "tulip" | "table" | "water";
/** One thing on a pad. `e`, `n`: metres east and north of the middle of the rocket; `h`: its height above the ground of the pad; `w`, `d`: width and depth; `turn`: degrees by which it is turned to the left. */
export interface Work {
  kind: WorkKind; name: string; e: number; n: number; h: number; w?: number; d?: number; turn?: number; look?: string;
  /** a rod on top, metres of `h`; deck of a platform, metres above the ground; how wide the rocket is that stands there */
  rod?: number; deck?: number; bore?: number;
  arms?: { at: number; for: "crew" | "line"; early?: boolean }[]; wired?: boolean;
}
export interface PadPlace { id: string; name: string; lat: number; lon: number; stand: number; works: Work[] }

/** What happens on the pad at a moment: seconds since lift-off, null when nothing flies from here; and a booster that comes back to the tower. */
export interface PadNow { t: number | null; home: { left: number; foot: number; long: number; radius: number } | null; radius: number }
export const CALM: PadNow = { t: null, home: null, radius: 0 };

type P = [number, number, number];
const TINTS: Record<string, [number, number, number]> = { grey: [0x9aa0a4, 0.62, 0.35], dark: [0x3a3d41, 0.6, 0.3], white: [0xdfe1e0, 0.55, 0.05], red: [0xa8402c, 0.62, 0.15], blue: [0x4a6f96, 0.6, 0.15], concrete: [0x8f8c84, 0.95, 0], black: [0x1d1f22, 0.55, 0.2] };

/** From which side to look at a rocket, as a heading in degrees: no tower before it, none right behind it, and in the light. `sun`: the direction of the Sun, degrees from north. */
export function clearSide(works: Work[], sun: number | null): number {
  const near = works.filter((w) => ["tower", "strongback", "catcher"].includes(w.kind) && Math.hypot(w.e, w.n) < 45);
  let best = 0;
  let most = -Infinity;
  for (let from = 0; from < 360; from += 10) { // where the camera stands, seen from the rocket
    let score = sun === null ? 0 : 0.55 * Math.cos(((from - sun) * Math.PI) / 180);
    for (const w of near) {
      const away = Math.abs(((from - (Math.atan2(w.e, w.n) * 180) / Math.PI + 540) % 360) - 180);
      score -= (w.h / 80) * (away < 60 ? 2.2 * (1 - away / 60) + 0.6 : away > 150 ? 0.5 : 0);
    }
    if (score > most) [best, most] = [from, score];
  }
  return (best + 180) % 360;
}

/** Collects beams and turns them into one mesh for each colour. */
class Beams {
  private rows = new Map<string, THREE.Matrix4[]>();

  bar(a: P, b: P, thick: number, look = "grey", flat = thick): void {
    const from = new THREE.Vector3(...a);
    const to = new THREE.Vector3(...b);
    const long = from.distanceTo(to);
    if (long < 1e-4) return;
    const y = to.clone().sub(from).divideScalar(long);
    const x = Math.abs(y.y) > 0.98 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0).cross(y).normalize();
    const z = new THREE.Vector3().crossVectors(x, y).normalize();
    x.crossVectors(y, z);
    this.add(new THREE.Matrix4().makeBasis(x.multiplyScalar(thick), y.multiplyScalar(long), z.multiplyScalar(flat)).setPosition(from.add(to).multiplyScalar(0.5)), look);
  }

  /** A block that stands on `y`, turned by `turn` round its own middle. */
  block(x: number, y: number, z: number, w: number, h: number, d: number, look = "grey", turn = 0): void {
    this.add(new THREE.Matrix4().makeRotationY(turn).scale(new THREE.Vector3(w, h, d)).setPosition(x, y + h / 2, z), look);
  }

  private add(m: THREE.Matrix4, look: string): void {
    const l = this.rows.get(look);
    if (l) l.push(m);
    else this.rows.set(look, [m]);
  }

  /** The beams of a square lattice tower round (x, z) that stands on `y`: legs, rings and crosses, getting narrower from `w` to `top`. */
  lattice(x: number, z: number, y: number, h: number, w: number, d: number, top: number, turn: number, leg: number, look: string, o: { tall?: number; floors?: string } = {}): void {
    const c = Math.cos(turn);
    const s = Math.sin(turn);
    const at = (i: number, j: number, k: number): P => {
      const f = lerp(1, top / w, k);
      const [a, b] = [(i * w * f) / 2, (j * d * f) / 2];
      return [x + a * c + b * s, y + h * k, z - a * s + b * c];
    };
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const;
    const step = o.tall ?? Math.max(w, d) * 0.9;
    const ks = [0];
    for (let up = 0; up < h - 0.3 * step;) ks.push(Math.min(1, (up += step * lerp(1, Math.max(0.45, top / w), up / h)) / h));
    if (ks.at(-1)! < 1) ks[ks.length - 1] = 1;
    for (const [i, j] of corners) this.bar(at(i, j, 0), at(i, j, 1), leg, look);
    for (let n = 1; n < ks.length; n++) {
      const [a, b] = [ks[n - 1]!, ks[n]!];
      corners.forEach(([i, j], q) => {
        const [k, l] = corners[(q + 1) % 4]!;
        this.bar(at(i, j, b), at(k, l, b), leg * 0.6, look);
        this.bar(at(i, j, a), at(k, l, b), leg * 0.42, look);
        this.bar(at(k, l, a), at(i, j, b), leg * 0.42, look);
      });
      if (o.floors) this.block(x, y + h * b - 0.1, z, w * 0.98, 0.18, d * 0.98, o.floors, turn);
    }
  }

  mesh(paint: (look: string) => THREE.Material, unit: THREE.BufferGeometry): THREE.Group {
    const g = new THREE.Group();
    for (const [look, list] of this.rows) {
      const m = new THREE.InstancedMesh(unit, paint(look), list.length);
      list.forEach((x, i) => m.setMatrixAt(i, x));
      m.castShadow = m.receiveShadow = true;
      m.frustumCulled = false;
      g.add(m);
    }
    return g;
  }

  get many(): number {
    let n = 0;
    for (const l of this.rows.values()) n += l.length;
    return n;
  }
}

/** The things of one pad. The rocket's middle is the origin; x points east, y up, z south. */
export class PadSite {
  readonly group = new THREE.Group();
  /** How high the rocket stands above the ground of the pad. */
  readonly stand: number;
  readonly high: number;
  many = 0;
  private unit = new THREE.BoxGeometry(1, 1, 1);
  private paints = new Map<string, THREE.MeshStandardMaterial>();
  private movers: ((now: PadNow) => void)[] = [];
  private feet: { g: THREE.Object3D; e: number; n: number }[] = [];

  constructor(readonly place: PadPlace, private copy: (m: THREE.Material) => THREE.Material = (m) => m) {
    this.stand = place.stand;
    this.high = Math.max(10, ...place.works.map((w) => w.h));
    this.group.matrixAutoUpdate = false;
    for (const w of place.works) this.build(w);
    this.wires(place.works.filter((w) => w.wired));
    this.set(CALM);
  }

  /** Each thing stands on the ground of its own place. `height`: that of the ground, metres above that of the pad. */
  settle(height: (e: number, n: number) => number): void {
    for (const f of this.feet) f.g.position.y = height(f.e, f.n);
  }

  set(now: PadNow): void {
    for (const f of this.movers) f(now);
  }

  /** Whether it casts shadows; seen from afar they are not worth a second drawing. Says whether that has changed. */
  shade(on: boolean): boolean {
    if (on === this.shaded) return false;
    this.shaded = on;
    this.group.traverse((o) => { if (o instanceof THREE.Mesh) o.castShadow = on; });
    return true;
  }
  private shaded = true;

  free(): void {
    this.group.removeFromParent();
    this.group.traverse((o) => { if (o instanceof THREE.InstancedMesh) o.dispose(); else if (o instanceof THREE.Mesh) (o.geometry as THREE.BufferGeometry).dispose(); });
    this.unit.dispose();
    for (const m of this.paints.values()) m.dispose();
  }

  private paint = (look: string): THREE.Material => {
    let m = this.paints.get(look);
    if (!m) {
      const [color, roughness, metalness] = TINTS[look] ?? TINTS.grey!;
      this.paints.set(look, (m = this.copy(new THREE.MeshStandardMaterial({ color, roughness, metalness })) as THREE.MeshStandardMaterial));
    }
    return m;
  };

  private put(b: Beams, to: THREE.Object3D): THREE.Group {
    this.many += b.many;
    const g = b.mesh(this.paint, this.unit);
    to.add(g);
    return g;
  }

  private build(w: Work): void {
    const holder = new THREE.Group();
    holder.position.set(w.e, 0, -w.n);
    this.group.add(holder);
    if (!["platform", "table"].includes(w.kind) && Math.hypot(w.e, w.n) > 25) this.feet.push({ g: holder, e: w.e, n: w.n });
    const turn = ((w.turn ?? 0) * Math.PI) / 180;
    this[w.kind](w, holder, turn);
  }

  /** The way from a thing to the rocket, as an angle round the upright axis at which x points to it. */
  private static toward(w: Work): { far: number; angle: number } {
    return { far: Math.hypot(w.e, w.n), angle: Math.atan2(-w.n, -w.e) };
  }

  private tower(w: Work, to: THREE.Group, turn: number): void {
    const b = new Beams();
    const [wide, deep] = [w.w ?? 10, w.d ?? w.w ?? 10];
    const look = w.look ?? "grey";
    const base = w.deck ?? 0;
    const top = w.h - (w.rod ?? 0);
    b.lattice(0, 0, base, top - base, wide, deep, wide, turn, 0.055 * wide + 0.12, look, { tall: 6.1, floors: look === "dark" ? "dark" : "grey" });
    b.lattice(0, 0, base, top - base, wide * 0.36, deep * 0.36, wide * 0.36, turn, 0.22, "dark", { tall: 12.2 }); // the lift
    if (w.rod) {
      b.bar([0, top, 0], [0, w.h, 0], 0.7, "white");
      b.lattice(0, 0, top, Math.min(5, 0.3 * w.rod), 3.4, 3.4, 1.2, turn, 0.22, look);
    }
    this.put(b, to);
    for (const a of w.arms ?? []) this.arm(w, to, a, Math.max(wide, deep));
  }

  /** An arm that reaches from a tower to the rocket and swings aside. */
  private arm(w: Work, to: THREE.Group, a: NonNullable<Work["arms"]>[number], wide: number): void {
    const { far, angle } = PadSite.toward(w);
    const pivot = new THREE.Group();
    pivot.rotation.order = "YXZ";
    const reach = Math.max(1, far - wide / 2 - (w.bore ?? 4) / 2 - 0.3);
    pivot.position.set(Math.cos(angle) * wide * 0.5, a.at, -Math.sin(angle) * wide * 0.5);
    const b = new Beams();
    const [tall, broad] = a.for === "crew" ? [2.8, 2.2] : [1.7, 1.3];
    const n = Math.max(2, Math.round(reach / 3));
    for (const y of [0, tall]) for (const z of [-broad / 2, broad / 2]) b.bar([0, y, z], [reach, y, z], 0.2, "grey");
    for (let i = 0; i < n; i++) {
      const [x0, x1] = [(i / n) * reach, ((i + 1) / n) * reach];
      for (const z of [-broad / 2, broad / 2]) {
        b.bar([x1, 0, z], [x1, tall, z], 0.13, "grey");
        b.bar([x0, i % 2 ? tall : 0, z], [x1, i % 2 ? 0 : tall, z], 0.11, "grey");
      }
      b.bar([x1, 0, -broad / 2], [x1, 0, broad / 2], 0.12, "grey");
    }
    if (a.for === "crew") {
      b.block(reach / 2, 0.02, 0, reach, 0.12, broad * 0.96, "white");
      b.block(reach / 2, tall - 0.1, 0, reach, 0.12, broad * 0.96, "white");
      b.block(reach - 1.6, -0.1, 0, 3.4, tall + 0.4, 3.2, "white"); // the white room
    } else for (const z of [-0.3, 0.05, 0.4]) b.bar([0, tall * 0.5, z], [reach + 0.2, tall * 0.4, z], 0.22, "white");
    this.put(b, pivot);
    to.add(pivot);
    const away = (a.for === "crew" ? 1.9 : 1.35) * ((Math.round(a.at) & 1) ? 1 : -1);
    this.movers.push((now) => {
      const open = a.early || a.for === "crew" ? 1 : now.t === null ? 0 : smooth(-0.4, 3.2, now.t); // people have left long before; the lines let go as it rises
      pivot.rotation.y = angle + away * open;
    });
  }

  private mast(w: Work, to: THREE.Group, turn: number): void {
    const b = new Beams();
    const wide = w.w ?? Math.max(1.6, 0.075 * w.h);
    const rod = w.rod ?? Math.min(12, 0.12 * w.h);
    const top = w.h - rod;
    if (wide < 1.4) b.bar([0, 0, 0], [0, top, 0], wide * 0.5, w.look ?? "grey");
    else b.lattice(0, 0, 0, top, wide, wide, Math.max(1, wide * 0.16), turn, 0.03 * wide + 0.12, w.look ?? "grey", { tall: wide * 0.95 });
    b.bar([0, top, 0], [0, w.h, 0], Math.max(0.16, 0.004 * w.h), "white");
    this.put(b, to);
  }

  /** The frame that carries a rocket out lying down and sets it up. It leans back a little before the launch and falls back as the rocket rises. */
  private strongback(w: Work, to: THREE.Group): void {
    const { angle } = PadSite.toward(w);
    const back = Math.max(4, (w.bore ?? 3.7) * 1.1);
    const hinge = new THREE.Group();
    hinge.rotation.order = "YZX";
    hinge.rotation.y = angle;
    const wide = w.w ?? 3.6;
    const b = new Beams();
    const far = Math.hypot(w.e, w.n) - (w.bore ?? 3.7) / 2;
    const face = far - wide * 0.5 - 0.6; // its front stands close to the skin of the rocket
    b.lattice(face, 0, 1, w.h - 1, wide, wide * 0.86, wide * 0.72, 0, 0.09 * wide, w.look ?? "white", { tall: wide * 1.1 });
    b.bar([0, 0.6, -wide * 0.6], [face, 0.18 * w.h, -wide * 0.3], 0.5, "dark");
    b.bar([0, 0.6, wide * 0.6], [face, 0.18 * w.h, wide * 0.3], 0.5, "dark");
    b.block(face / 2, 0.4, 0, back + face, 1.2, wide * 1.6, "dark");
    for (const k of [0.36, 0.72, 0.97]) for (const z of [-1, 1]) b.bar([face, w.h * k, z * wide * 0.4], [far + 0.1, w.h * k, z * (w.bore ?? 3.7) * 0.42], 0.28, "dark");
    this.put(b, hinge);
    to.add(hinge);
    this.movers.push((now) => {
      const down = now.t === null ? 0 : smooth(-0.2, 5.5, now.t);
      hinge.rotation.z = lerp(0.03, 0.78, down);
    });
  }

  /** A launcher that is driven to the pad with the rocket on it: base, feet, and what stands on it is listed by itself. */
  private platform(w: Work, to: THREE.Group, turn: number): void {
    const b = new Beams();
    const [wide, deep, deck] = [w.w ?? 22, w.d ?? w.w ?? 22, w.h];
    const thick = Math.min(deck * 0.6, 7.6);
    const hole = (w.bore ?? 5) * 1.35;
    const c = Math.cos(turn);
    const s = Math.sin(turn);
    // the hole lies under the rocket, wherever the middle of the base is
    const local = (x: number, z: number): [number, number] => [x * c - z * s, x * s + z * c];
    const [hx, hz] = local(-w.e, w.n);
    const part = (x0: number, x1: number, z0: number, z1: number): void => {
      if (x1 - x0 < 0.2 || z1 - z0 < 0.2) return;
      const [x, z] = [(x0 + x1) / 2, (z0 + z1) / 2];
      b.block(x * c + z * s, deck - thick, -x * s + z * c, x1 - x0, thick, z1 - z0, w.look ?? "grey", turn);
    };
    part(-wide / 2, hx - hole / 2, -deep / 2, deep / 2);
    part(hx + hole / 2, wide / 2, -deep / 2, deep / 2);
    part(hx - hole / 2, hx + hole / 2, -deep / 2, hz - hole / 2);
    part(hx - hole / 2, hx + hole / 2, hz + hole / 2, deep / 2);
    for (const i of [-1, 1]) for (const j of wide > 30 || deep > 30 ? [-1, 0, 1] : [-1, 1]) {
      const [x, z] = [i * (wide / 2 - 2.5), j * (deep / 2 - 2.5)];
      b.bar([x * c + z * s, 0, -x * s + z * c], [x * c + z * s, deck - thick, -x * s + z * c], 1.6, "dark");
    }
    for (const i of [-1, 1]) { // rails round the deck
      const p = (x: number, z: number, y: number): P => [x * c + z * s, y, -x * s + z * c];
      b.bar(p(-wide / 2, (i * deep) / 2, deck + 1), p(wide / 2, (i * deep) / 2, deck + 1), 0.09);
      b.bar(p((i * wide) / 2, -deep / 2, deck + 1), p((i * wide) / 2, deep / 2, deck + 1), 0.09);
    }
    this.put(b, to);
  }

  /** A launch table: a ring on short legs. */
  private table(w: Work, to: THREE.Group): void {
    const b = new Beams();
    const r = (w.bore ?? 4) * 0.62 + 0.8;
    const n = 12;
    const at = (i: number, k: number, y: number): P => [Math.cos((i / n) * 2 * Math.PI) * r * k, y, Math.sin((i / n) * 2 * Math.PI) * r * k];
    const thick = Math.min(1.6, 0.4 * w.h);
    for (let i = 0; i < n; i++) {
      b.bar(at(i, 1, w.h - thick / 2), at(i + 1, 1, w.h - thick / 2), 1.5, "dark", thick);
      if (i % 2 === 0) b.bar(at(i, 1.18, 0), at(i, 1, w.h - thick), 0.85, "dark");
    }
    this.put(b, to);
  }

  /** A closed hall on rails that covers the rocket until some hours before the launch. It stands open to the pad. */
  private gantry(w: Work, to: THREE.Group, turn: number): void {
    const b = new Beams();
    const [wide, deep, h] = [w.w ?? 24, w.d ?? 24, w.h];
    const look = w.look ?? "white";
    const g = new THREE.Group();
    g.rotation.y = turn;
    // two side halls, a back wall and a roof; x is the way it rolls
    const { angle } = PadSite.toward(w);
    const ahead = Math.cos(angle - turn) >= 0 ? 1 : -1; // where the pad lies
    const side = deep * 0.3;
    for (const z of [-1, 1]) b.block(0, 1.5, z * (deep / 2 - side / 2), wide, h - 1.5, side, look);
    b.block(-ahead * wide * 0.36, 1.5, 0, wide * 0.28, h - 1.5, deep * 0.42, look);
    b.block(0, h * 0.9, 0, wide, h * 0.1, deep, look);
    for (let y = h * 0.12; y < h * 0.88; y += Math.max(5, h * 0.09)) b.block(-ahead * wide * 0.1, y, 0, wide * 0.3, 0.35, deep * 0.4, "grey");
    for (let k = 1; k < 9; k++) for (const z of [-1, 1]) b.block(0, (h * k) / 9, z * (deep / 2), wide * 1.004, 0.28, 0.16, "grey");
    for (const x of [-1, 1]) for (const z of [-1, 1]) b.block(x * wide * 0.4, 0, z * deep * 0.42, wide * 0.12, 1.6, deep * 0.1, "dark");
    this.put(b, g);
    to.add(g);
  }

  /** The tower of Starship: it stacks the rocket and catches the booster between two arms. */
  private catcher(w: Work, to: THREE.Group, turn: number): void {
    const b = new Beams();
    const wide = w.w ?? 11.5;
    b.lattice(0, 0, 0, w.h * 0.97, wide, wide, wide, turn, 1.5, "dark", { tall: wide * 1.02 });
    b.lattice(0, 0, 0, w.h * 0.95, wide * 0.4, wide * 0.4, wide * 0.4, turn, 0.3, "grey", { tall: 9 });
    const { far, angle } = PadSite.toward(w);
    const g = new THREE.Group(); // the head with its pulleys, above the arms
    g.rotation.y = angle;
    const head = new Beams();
    head.block(wide * 0.28, w.h * 0.958, 0, wide * 1.5, w.h * 0.022, wide * 0.7, "dark");
    head.block(0, w.h * 0.98, 0, wide * 0.5, w.h * 0.02, wide * 0.5, "dark");
    this.put(head, g);
    this.put(b, to);
    to.add(g);
    const carriage = new THREE.Group();
    carriage.rotation.y = angle;
    const c = new Beams();
    const front = wide * 0.72;
    for (const y of [-4.5, 4.5]) c.bar([front, y, -wide * 0.62], [front, y, wide * 0.62], 1.1, "dark");
    for (const z of [-1, 1]) c.bar([front, -4.5, z * wide * 0.55], [front, 4.5, z * wide * 0.55], 1.0, "dark");
    for (const z of [-0.6, 0.6]) c.bar([front, 4.5, z], [front, 14, z], 0.25, "grey");
    this.put(c, carriage);
    to.add(carriage);
    const reach = Math.max(10, far - front + 6.5);
    const arms = [-1, 1].map((side) => {
      const p = new THREE.Group();
      p.position.set(front, 0, side * wide * 0.5);
      const a = new Beams();
      for (const [y, z] of [[-2.2, 0], [2.2, 0], [0, side * 2.2]] as const) a.bar([0, y, z], [reach, y * 0.55, z * 0.6], 0.62, "dark");
      const n = 7;
      for (let i = 0; i < n; i++) {
        const [x0, x1] = [(i / n) * reach, ((i + 1) / n) * reach];
        const f = (x: number): number => 1 - (0.45 * x) / reach;
        a.bar([x0, -2.2 * f(x0), 0], [x1, 2.2 * f(x1), 0], 0.34, "dark");
        a.bar([x0, 2.2 * f(x0), 0], [x1, 0, side * 2 * f(x1)], 0.3, "dark");
        a.bar([x0, -2.2 * f(x0), 0], [x1, 0, side * 2 * f(x1)], 0.3, "dark");
      }
      a.block(reach - 6.5, 1.35, -side * 0.45, 12, 0.55, 0.7, "grey"); // the rail on which the booster comes to hang
      this.put(a, p);
      carriage.add(p);
      return { p, side };
    });
    const line = new THREE.Group(); // the arm that fuels the ship
    const l = new Beams();
    const long = far - wide * 0.6 - (w.bore ?? 9) / 2;
    for (const [y, z] of [[0, -1], [0, 1], [2.4, 0]] as const) l.bar([0, y, z], [long, y, z], 0.42, "dark");
    for (let i = 0; i < 6; i++) l.bar([(i / 6) * long, i % 2 ? 2.4 : 0, i % 2 ? 0 : -1], [((i + 1) / 6) * long, i % 2 ? 0 : 2.4, i % 2 ? 1 : 0], 0.24, "grey");
    this.put(l, line);
    line.position.set(Math.cos(angle) * wide * 0.6, Math.min(w.h * 0.62, (w.deck ?? 15) + 74), -Math.sin(angle) * wide * 0.6);
    to.add(line);
    const rest = w.h * 0.5;
    this.movers.push((now) => {
      const h = now.home;
      const near = h && h.left < 60 ? h : null;
      const shut = near ? smooth(3.2, 0.2, near.left) : 0;
      const hold = near ? near.foot + near.long * 0.895 : rest;
      const ready = near ? smooth(60, 40, near.left) : 0;
      carriage.position.y = clamp(lerp(rest, hold, ready), 12, w.h * 0.9);
      const r = near ? near.radius : (w.bore ?? 9) / 2;
      // closed, the arms lie along the skin; open, they stand well clear of it
      const close = Math.atan2(wide * 0.5 - r - 0.35, reach - 6.5);
      const wideOpen = near ? 0.42 : 1.15;
      for (const { p, side } of arms) p.rotation.y = side * lerp(-wideOpen, close, shut);
      line.rotation.y = angle + 1.5 * (now.t === null ? (near ? 1 : 1) : smooth(-0.6, 2.6, now.t));
    });
  }

  /** The stand of a Soyuz: it hangs between four arms that fall open like a flower when it rises. */
  private tulip(w: Work, to: THREE.Group): void {
    const r = (w.bore ?? 7) / 2;
    for (let i = 0; i < 4; i++) {
      const g = new THREE.Group();
      g.rotation.order = "YZX";
      g.rotation.y = Math.PI / 4 + (i * Math.PI) / 2;
      const p = new THREE.Group();
      const foot = r + 7;
      p.position.set(foot, 1, 0);
      const b = new Beams();
      const lean = foot - r * 0.55;
      for (const z of [-1.5, 1.5]) {
        b.bar([0, 0, z], [-lean, w.h, z * 0.35], 0.6, "grey");
        b.bar([2.6, 0, z], [-lean, w.h, z * 0.35], 0.45, "grey");
      }
      for (let k = 1; k < 7; k++) {
        const f = k / 7;
        b.bar([-lean * f, w.h * f, -1.5 * (1 - 0.65 * f)], [-lean * f, w.h * f, 1.5 * (1 - 0.65 * f)], 0.26, "grey");
        b.bar([-lean * f, w.h * f, 0], [2.6 - (lean + 2.6) * f, w.h * f, 0], 0.3, "grey");
      }
      b.block(4, -1.5, 0, 4, 3.4, 4.4, "dark"); // the weight that pulls it open
      this.put(b, p);
      g.add(p);
      to.add(g);
      this.movers.push((now) => { p.rotation.z = now.t === null ? 0 : -0.95 * smooth(0.2, 3.6, now.t); });
    }
    const m = new THREE.Group(); // the mast with the cables of the upper stages
    m.rotation.order = "YZX";
    m.rotation.y = 0.35;
    const q = new THREE.Group();
    q.position.set(r + 5, 0, 0);
    const b = new Beams();
    b.lattice(0, 0, 0, w.h * 1.75, 1.7, 1.7, 0.9, 0, 0.18, "grey", { tall: 2.4 });
    b.bar([0, w.h * 1.7, 0], [-(r + 5) + 1.95, w.h * 1.62, 0], 0.3, "grey");
    this.put(b, q);
    m.add(q);
    to.add(m);
    this.movers.push((now) => { q.rotation.z = now.t === null ? 0 : -0.6 * smooth(-0.3, 4, now.t); });
  }

  private water(w: Work, to: THREE.Group): void {
    const b = new Beams();
    const r = (w.w ?? 14) / 2;
    const n = 8;
    for (let i = 0; i < n; i++) {
      const [x, z] = [Math.cos((i / n) * 2 * Math.PI) * r * 0.85, Math.sin((i / n) * 2 * Math.PI) * r * 0.85];
      b.bar([x * 1.25, 0, z * 1.25], [x, w.h * 0.8, z], 0.7, "white");
      if (i % 2) b.bar([x * 1.12, w.h * 0.4, z * 1.12], [-z * 1.12, w.h * 0.4, x * 1.12], 0.3, "white");
    }
    b.bar([0, 0, 0], [0, w.h * 0.8, 0], 2, "white");
    this.put(b, to);
    const tank = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 18).scale(1, (0.12 * w.h) / r, 1), this.paint("white"));
    tank.position.y = w.h * 0.88;
    tank.castShadow = tank.receiveShadow = true;
    to.add(tank);
  }

  /** Wires from mast to mast: each hangs through a little and leads the lightning away from the rocket. */
  private wires(of: Work[]): void {
    if (of.length < 2) return;
    const round = [...of].sort((a, b) => Math.atan2(a.n, a.e) - Math.atan2(b.n, b.e));
    const p: number[] = [];
    round.forEach((a, i) => {
      const b = round[(i + 1) % round.length]!;
      if (round.length === 2 && i) return;
      const far = Math.hypot(a.e - b.e, a.n - b.n);
      const at = (k: number): P => [lerp(a.e, b.e, k), lerp(a.h, b.h, k) - 0.3 * far * k * (1 - k), -lerp(a.n, b.n, k)];
      for (let k = 0; k < 24; k++) p.push(...at(k / 24), ...at((k + 1) / 24));
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    const l = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0x55585c, transparent: true, opacity: 0.55 }));
    l.frustumCulled = false;
    this.group.add(l);
  }
}
