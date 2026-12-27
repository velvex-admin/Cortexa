/** What circles a world or stands on it after a flight, and the real stations: points of light with a name from afar, the thing itself from close by.
 * The day stands still, so each stays where it is, above the same ground. */

import * as THREE from "three";
import { Models, PartShow, level, pose, stacked } from "./builds";
import { Shape, place } from "./geo";
import { Mark } from "./labels";
import { Q4, V3, add, basis, cross, len, normal3, rotate, smooth, sub, unit } from "./math";
import { Track } from "./sky";

export interface Craft {
  id: string;
  name: string;
  body: string;
  /** One turn round the world, from where it is now, along the world's own axes. */
  path?: V3[];
  /** Or the place on which it stands. */
  ground?: { lat: number; lon: number; height: number };
  parts: PartShow[];
  /** Part of the real industry, not of the owner's making. */
  real?: boolean;
}

interface Known { craft: Craft; ring: Track | null; root: THREE.Group; size: number; asked: Promise<void> | null; ready: boolean; port: { ahead: V3; across: V3 } | null; high: number }

export class Fleet {
  private all = new Map<string, Known>();
  /** Something of it is close enough to need light. */
  near = false;
  chosen: string | null = null;
  /** Fragments of a break-up, along the axes of the Earth, three numbers each. */
  shards: Float32Array | null = null;
  /** Whether the real stations are shown. */
  real = true;

  constructor(private scene: THREE.Scene, private models: Models, private api: string, private shape: (body: string) => Shape | undefined, private wake: () => void, private stand: (body: string, lat: number, lon: number) => number | null = () => null) {}

  set(list: Craft[]): void {
    const keep = new Set(list.map((c) => c.id));
    for (const [id, k] of this.all) if (!keep.has(id)) {
      k.ring?.free();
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
      this.all.set(c.id, { craft: c, ring: c.path ? new Track(c.path.flat(), c.real ? 0x9fb8dc : 0x7ce0c0, 0, true) : null, root, size: 12, asked: null, ready: false, port: null, high: 5 });
    }
    this.wake();
  }

  get(id: string): Craft | null {
    return this.all.get(id)?.craft ?? null;
  }

  /** Fetch its shape, unless it is here or on the way. */
  async load(id: string): Promise<void> {
    const k = this.all.get(id);
    if (!k || k.ready) return;
    k.asked ??= Promise.all(k.craft.parts.map(async (p) => ({ model: await this.models.get(this.api + p.url), look: p.look }))).then((parts) => {
      const s = stacked(parts, !!k.craft.ground);
      k.root.add(s.group);
      k.port = s.port;
      k.high = s.high;
      k.size = Math.max(s.high, 2 * s.radius);
      k.ready = true;
      this.wake();
    }).catch(() => void (k.asked = null));
    await k.asked;
  }

  /** How large it is, once its shape is here. */
  size(id: string): number {
    return this.all.get(id)?.size ?? 12;
  }

  /** Where it is, from the middle of its world, along the world's own axes. */
  at(c: Craft): V3 | null {
    if (c.path) return c.path[0]!;
    const s = this.shape(c.body);
    return c.ground && s ? place(s, c.ground.lat, c.ground.lon, this.stand(c.body, c.ground.lat, c.ground.lon) ?? c.ground.height) : null;
  }

  paint(turnQ: Q4, body: string, focusAt: V3, eye: V3, range: number, radius: number, focal: number, labels: boolean, marks: Mark[],
    project: (p: V3) => { x: number; y: number } | null, dot: (p: V3, size: number, real: boolean, shard?: boolean) => void, hidden: (p: V3) => boolean, off: boolean): void {
    this.near = false;
    const turn = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...turnQ));
    const centre = sub(focusAt, eye);
    if (this.shards && body === "earth" && !off && range < radius * 60) {
      for (let i = 0; i + 2 < this.shards.length; i += 3) {
        const p = add(centre, rotate(turnQ, [this.shards[i]!, this.shards[i + 1]!, this.shards[i + 2]!]));
        if (!hidden(p)) dot(p, 4, false, true);
      }
    }
    for (const k of this.all.values()) {
      const c = k.craft;
      const here = c.body === body && !off && (!c.real || this.real);
      const show = here && k.ring ? (this.chosen === c.id ? 0.65 : 0.11) * smooth(radius * 14, radius * 5, range) : 0;
      if (k.ring) {
        if (show > 0.004) {
          if (k.ring.line.parent !== this.scene) this.scene.add(k.ring.line);
          k.ring.set(centre, show, 1, turn);
        } else k.ring.line.visible = false;
      }
      k.root.visible = false;
      const p = here && range < radius * 40 ? this.at(c) : null;
      if (!p) continue;
      const at = add(centre, rotate(turnQ, p));
      const d = len(at);
      const wide = (k.size / d) * focal;
      if (wide > 2.5) {
        if (!k.ready) void this.load(c.id);
        else {
          if (k.root.parent !== this.scene) this.scene.add(k.root);
          k.root.visible = this.near = true;
          const up = normal3(p);
          if (c.path) {
            const ahead = unit(sub(c.path[1]!, c.path[0]!));
            if (k.port) {
              k.root.matrix.copy(turn).multiply(level(k.port, ahead, up));
              k.root.matrix.setPosition(...at);
            } else pose(k.root, turn, centre, p, basis(unit(cross(ahead, up)), up, cross(unit(cross(ahead, up)), up)));
          } else {
            const right = unit(cross([0, 0, 1], up));
            pose(k.root, turn, centre, p, basis(right, up, cross(right, up)));
          }
          k.root.updateMatrixWorld(true);
        }
      }
      if (hidden(at)) continue;
      if (wide < 6) dot(at, 5, !!c.real);
      const s = project(at);
      if (s && labels && wide < 90) marks.push({ id: c.real ? c.id : `fleet:${c.id}`, kind: c.real ? "real" : "craft", text: c.name, x: s.x, y: s.y - Math.max(5, wide / 2), weight: this.chosen === c.id ? 320 : 130 });
    }
  }
}
