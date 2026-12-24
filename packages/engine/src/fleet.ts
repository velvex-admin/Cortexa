/** What the owner has put into orbit: points of light with a name from afar, the thing itself from close by. */

import * as THREE from "three";
import { Model, Models, pose } from "./builds";
import { Mark } from "./labels";
import { Q4, V3, add, basis, conj, cross, len, mix, rotate, smooth, sub, unit } from "./math";
import { Track } from "./sky";

export interface Craft {
  id: string;
  name: string;
  body: string;
  /** From when on it circles (TDB seconds past J2000), how long one turn takes, and the turn itself, fixed to the stars. */
  since: number;
  period: number;
  path: V3[];
  url: string;
}

interface Known { craft: Craft; ring: Track; root: THREE.Group; model: Model | null; asked: Promise<void> | null }

export class Fleet {
  private all = new Map<string, Known>();
  /** Something of it is close enough to need light. */
  near = false;
  chosen: string | null = null;

  constructor(private scene: THREE.Scene, private models: Models, private wake: () => void) {}

  set(list: Craft[]): void {
    const keep = new Set(list.map((c) => c.id));
    for (const [id, k] of this.all) if (!keep.has(id)) {
      k.ring.free();
      k.root.removeFromParent();
      this.all.delete(id);
    }
    for (const c of list) {
      const k = this.all.get(c.id);
      if (k) {
        k.craft = c;
        continue;
      }
      const root = new THREE.Group();
      root.matrixAutoUpdate = false;
      root.visible = false;
      this.all.set(c.id, { craft: c, ring: new Track(c.path.flat(), 0x7ce0c0, 0, true), root, model: null, asked: null });
    }
    this.wake();
  }

  get(id: string): Craft | null {
    return this.all.get(id)?.craft ?? null;
  }

  /** Fetch its shape, unless it is here or on the way. */
  async load(id: string): Promise<void> {
    const k = this.all.get(id);
    if (!k || k.model) return;
    k.asked ??= this.models.get(k.craft.url).then((m) => {
      k.model = m;
      k.root.add(m.scene.clone(true));
      this.wake();
    }).catch(() => void (k.asked = null));
    await k.asked;
  }

  /** How large it is, once its shape is here. */
  size(id: string): number {
    const m = this.all.get(id)?.model;
    return m ? m.box.getSize(new THREE.Vector3()).length() : 14;
  }

  /** Where it is, from the middle of its world, along the axes of the stars; and which way it moves. */
  static at(c: Craft, et: number): { p: V3; ahead: V3 } {
    const n = c.path.length;
    const x = ((((et - c.since) / c.period) % 1) + 1) % 1 * n;
    const i = Math.floor(x) % n;
    const a = c.path[i]!;
    const b = c.path[(i + 1) % n]!;
    const m = mix(a, b, x - Math.floor(x));
    // between two points the straight line runs a little too low
    const r = len(a) + (len(b) - len(a)) * (x - Math.floor(x));
    const u = unit(m);
    return { p: [u[0] * r, u[1] * r, u[2] * r], ahead: unit(sub(b, a)) };
  }

  paint(et: number, body: string, focusAt: V3, eye: V3, range: number, radius: number, focal: number, labels: boolean, marks: Mark[],
    project: (p: V3) => { x: number; y: number } | null, dot: (p: V3, size: number) => void, hidden: (p: V3) => boolean, skip?: string): void {
    this.near = false;
    for (const k of this.all.values()) {
      const c = k.craft;
      const here = c.body === body && et >= c.since && c.id !== skip;
      const show = here ? (this.chosen === c.id ? 0.65 : 0.11) * smooth(radius * 14, radius * 5, range) : 0;
      if (here && show > 0.004) {
        if (k.ring.line.parent !== this.scene) this.scene.add(k.ring.line);
        k.ring.set(sub(focusAt, eye), show, 1);
      } else k.ring.line.visible = false;
      k.root.visible = false;
      if (!here || range > radius * 40) continue;
      const { p, ahead } = Fleet.at(c, et);
      const at = add(sub(focusAt, eye), p);
      const d = len(at);
      const size = this.size(c.id);
      const wide = (size / d) * focal;
      if (wide > 2.5) {
        if (!k.model) void this.load(c.id);
        if (k.model) {
          if (k.root.parent !== this.scene) this.scene.add(k.root);
          k.root.visible = this.near = true;
          const up = unit(p);
          const side = unit(cross(ahead, up));
          pose(k.root, new THREE.Matrix4(), sub(focusAt, eye), p, basis(side, up, cross(side, up)));
          k.root.updateMatrixWorld(true);
        }
      }
      if (hidden(at)) continue;
      if (wide < 6) dot(at, 5);
      const s = project(at);
      if (s && labels && wide < 90) marks.push({ id: `fleet:${c.id}`, kind: "craft", text: c.name, x: s.x, y: s.y - Math.max(5, wide / 2), weight: this.chosen === c.id ? 320 : 130 });
    }
  }

  /** The same place, turning with the ground. */
  static fixed(c: Craft, et: number, turn: Q4): V3 {
    return rotate(conj(turn), Fleet.at(c, et).p);
  }
}
