/** Everything the owner has built, standing on real ground. */

import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Globe } from "./globe";
import { Shape, eastNorthUp, offset, place } from "./geo";
import { Skins, unroll } from "./skins";
import { Q4, RAD, V3, add, basis, cross, len, mul, sub, unit } from "./math";

export interface Site {
  id: string;
  name: string;
  body: string;
  lat: number;
  lon: number;
}

export interface Structure {
  id: string;
  siteId: string;
  name: string;
  url: string;
  east: number;
  north: number;
  heading: number;
  lift: number;
}

export interface Model {
  scene: THREE.Group;
  box: THREE.Box3;
  /** What the server says about the shape: where a rocket comes apart, where the next part stands. */
  facts?: ShapeFacts;
}

export interface StackRow { id: string; stage: number; booster: boolean; count?: number; low: number; high: number; radius: number; ring?: number; engines: number; nozzle: number; rings: [number, number][]; jet: number; fuel?: string }
export interface ShapeFacts {
  stack?: { parts: StackRow[]; nose: { low: number; high: number; radius: number; floor: number } | null; top: number; ring?: number };
  part?: { high: number; tower: number; radius: number; port?: { at: V3; ahead: V3; across: V3 } | null };
}

export class Models {
  private known = new Map<string, Promise<Model>>();
  private loader = new GLTFLoader();

  constructor(private skins: Skins | null = null) {}

  get(url: string): Promise<Model> {
    let m = this.known.get(url);
    if (!m) {
      m = fetch(url).then(async (r) => {
        if (!r.ok) throw new Error(((await r.json().catch(() => ({}))) as { message?: string }).message ?? "A shape could not be read.");
        const said = r.headers.get("x-properties");
        const model = await this.parse(await r.arrayBuffer());
        return said ? { ...model, facts: JSON.parse(said) as ShapeFacts } : model;
      });
      m.catch(() => this.known.delete(url));
      this.known.set(url, m);
    }
    return m;
  }

  parse(data: ArrayBuffer): Promise<Model> {
    return this.loader.parseAsync(data, "").then((g) => this.dress(g.scene));
  }

  private dress(scene: THREE.Group): Model {
    scene.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = o.receiveShadow = true;
        o.geometry.computeBoundingSphere();
        const m = o.material as THREE.MeshStandardMaterial;
        m.envMapIntensity = 1;
        unroll(o.geometry as THREE.BufferGeometry);
        void this.skins?.dress(m);
        if (m.emissive && m.emissive.getHex() !== 0) m.emissiveIntensity = 3;
      }
    });
    scene.updateMatrixWorld(true);
    return { scene, box: new THREE.Box3().setFromObject(scene) };
  }
}

/** One part of a craft: its shape and what kind of thing it is. */
export interface PartShow { name?: string; url: string; look: string }

/** The workshop's axes to those of the picture. */
export const flat = (v: V3): V3 => [v[0], v[2], -v[1]];

/** Parts of a craft one above the other, unfolded as they fly free. A craft that has come down through air has shed its shell. */
export function stacked(parts: { model: Model; look: string }[], landed = false): { group: THREE.Group; high: number; radius: number; port: { at: V3; ahead: V3; across: V3 } | null } {
  const group = new THREE.Group();
  let y = 0;
  let radius = 1;
  let port = null as { at: V3; ahead: V3; across: V3 } | null;
  for (const { model, look } of parts) {
    const g = model.scene.clone(true);
    let bare = false;
    let foot = Infinity;
    g.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const b = (o.geometry as THREE.BufferGeometry).userData.belongs as string | undefined;
      if (b === "tower" || (look === "cone" && (b === "inner" ? !landed : (b === "shield" || b === "back") && landed))) o.visible = false;
      else {
        bare ||= look === "cone" && landed && b === "inner";
        const mesh = o.geometry as THREE.BufferGeometry;
        if (!mesh.boundingBox) mesh.computeBoundingBox();
        foot = Math.min(foot, mesh.boundingBox!.min.y + o.position.y);
      }
    });
    g.position.y = y - (bare && Number.isFinite(foot) ? foot : 0); // what came out of its shell stands on its own feet
    group.add(g);
    const p = model.facts?.part;
    if (p?.port) port = { at: flat(p.port.at), ahead: flat(p.port.ahead), across: flat(p.port.across) };
    y += p?.high ?? model.box.max.y;
    radius = Math.max(radius, p?.port ? 45 : (p?.radius ?? 1));
  }
  return { group, high: y, radius, port };
}

/** How a station is turned: its port looks ahead, the side it is told lies across the way. */
export function level(port: { ahead: V3; across: V3 }, dir: V3, up: V3): THREE.Matrix4 {
  const across = unit(cross(dir, up));
  const to = new THREE.Matrix4().makeBasis(new THREE.Vector3(...dir), new THREE.Vector3(...across), new THREE.Vector3(...cross(dir, across)));
  const from = new THREE.Matrix4().makeBasis(new THREE.Vector3(...port.ahead), new THREE.Vector3(...port.across), new THREE.Vector3(...cross(port.ahead, port.across)));
  return to.multiply(from.transpose());
}

const SLAB = new THREE.MeshStandardMaterial({ color: 0x77746d, roughness: 0.95 });

export const BANK = new THREE.MeshStandardMaterial({ color: 0x8a8274, roughness: 1 });
BANK.name = "earthworks";

/** A flat top with sloping sides and cut corners, as earth is heaped up under a building. */
function bank(wide: number, long: number, deep: number): THREE.BufferGeometry {
  const ring = (grow: number, y: number): number[][] => {
    const x = wide / 2 + grow;
    const z = long / 2 + grow;
    const c = Math.min(x, z) * 0.42;
    return [[x, y, z - c], [x - c, y, z], [c - x, y, z], [-x, y, z - c], [-x, y, c - z], [c - x, y, -z], [x - c, y, -z], [x, y, c - z]];
  };
  const a = ring(0, 0);
  const b = ring(deep * 1.7, -deep);
  const p: number[] = [];
  for (let i = 0; i < 8; i++) {
    const j = (i + 1) % 8;
    p.push(...a[i]!, ...b[j]!, ...b[i]!, ...a[i]!, ...a[j]!, ...b[j]!, 0, 0, 0, ...a[j]!, ...a[i]!);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  g.computeVertexNormals();
  unroll(g);
  return g;
}

/**
 * Leave out parts that would be smaller than a pixel. Within a model they come largest first, so this only shortens the list.
 * `seen`: for every shape the most pixels one of its metres covers in this picture.
 */
export function thin(seen: Map<THREE.BufferGeometry, number>, least: number): void {
  for (const [g, pixels] of seen) {
    let count = Infinity;
    for (const [weight, n] of g.userData.steps as [number, number][]) if (weight * pixels <= least) count = n;
    g.setDrawRange(0, count);
  }
}

/** One thing standing on (or held above) the ground. */
export class Standing {
  readonly root = new THREE.Group();
  body: THREE.Group | null = null;
  box = new THREE.Box3();
  /** Shapes whose small parts can be left out from afar; models of the same kind share them. */
  parts: THREE.BufferGeometry[] = [];
  private meshes: THREE.Mesh[] = [];
  private slab: THREE.Mesh | null = null;
  private heightKey = "";
  base = 0;
  slope = 0;

  constructor(
    public item: Structure,
    public site: Site,
  ) {
    this.root.matrixAutoUpdate = false;
  }

  wear(m: Model, ghost?: THREE.Material): void {
    this.body?.removeFromParent();
    this.body = m.scene.clone(true);
    this.parts = [];
    this.meshes = [];
    this.box = m.box;
    this.body.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.userData.id = this.item.id;
        this.meshes.push(o);
        if (o.geometry.userData.steps) this.parts.push(o.geometry as THREE.BufferGeometry);
        if (ghost) {
          o.material = ghost;
          o.castShadow = false;
        }
      }
    });
    this.root.add(this.body);
    this.heightKey = "";
  }

  /** Skip the drawing calls of shapes of which nothing is left, and the shadows of what is only a few pixels large. */
  spare(pixels: number): void {
    for (const m of this.meshes) {
      m.visible = m.geometry.drawRange.count > 0;
      m.castShadow = pixels > 14 && !(m.material as THREE.Material).transparent;
    }
  }

  /** Where it stands: the highest ground under its footprint, so that nothing is buried. */
  private seat(globe: Globe, s: Shape, lat: number, lon: number): void {
    const size = this.box.getSize(new THREE.Vector3());
    const half = this.box.isEmpty() ? [10, 10] : [Math.max(1, size.x / 2), Math.max(1, size.z / 2)];
    const hs: number[] = [];
    const h = this.item.heading * RAD;
    for (const [i, j] of [[0, 0], [-1, -1], [1, -1], [-1, 1], [1, 1], [0, 1], [0, -1], [1, 0], [-1, 0]] as const) {
      const x = i * half[0]!;
      const y = j * half[1]!;
      const q = offset(s.a, lat, lon, x * Math.cos(h) + y * Math.sin(h), y * Math.cos(h) - x * Math.sin(h));
      hs.push(globe.heightAt(q.lat, q.lon));
    }
    const top = Math.max(...hs);
    const low = Math.min(...hs);
    this.base = top;
    this.slope = Math.atan(Math.max(Math.hypot((hs[7]! - hs[8]!) / (2 * half[0]!), (hs[5]! - hs[6]!) / (2 * half[1]!)), 0)) / RAD;
    const key = `${(top - low).toFixed(1)}/${this.item.lift}/${half.join()}`;
    if (key === this.heightKey || this.box.isEmpty()) return;
    this.heightKey = key;
    this.slab?.geometry.dispose();
    this.slab?.removeFromParent();
    this.slab = null;
    const deep = top - low + this.item.lift;
    if (deep > 0.25) {
      // uneven ground is levelled with a plinth; it is drawn, not designed
      this.slab = new THREE.Mesh(bank(size.x + 1.5, size.z + 1.5, deep + 0.8), this.item.lift > 0.5 ? SLAB : BANK);
      this.slab.position.set((this.box.min.x + this.box.max.x) / 2, -0.04, (this.box.min.z + this.box.max.z) / 2);
      this.slab.castShadow = this.slab.receiveShadow = true;
      this.slab.frustumCulled = false;
      this.root.add(this.slab);
    }
  }

  /** Position in the world's own axes. */
  local: V3 = [0, 0, 0];

  stand(globe: Globe, turn: THREE.Matrix4, centre: V3): void {
    const s = globe.shape;
    const at = offset(s.a, this.site.lat, this.site.lon, this.item.east, this.item.north);
    this.seat(globe, s, at.lat, at.lon);
    const { e, n, u } = eastNorthUp(at.lat, at.lon);
    this.local = place(s, at.lat, at.lon, this.base + this.item.lift);
    const h = this.item.heading * RAD;
    const right = sub(mul(e, Math.cos(h)), mul(n, Math.sin(h)));
    const ahead = add(mul(n, Math.cos(h)), mul(e, Math.sin(h)));
    pose(this.root, turn, centre, this.local, basis(right, u, mul(ahead, -1)));
  }

  free(): void {
    this.root.removeFromParent();
    this.slab?.geometry.dispose();
  }
}

/** Give a group its place: `local` and `q` in a world's axes, `turn` and `centre` into the scene. */
export function pose(o: THREE.Object3D, turn: THREE.Matrix4, centre: V3, local: V3, q: Q4, scale = 1): void {
  const p = new THREE.Vector3(...local).applyMatrix4(turn);
  const m = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...q)).premultiply(turn);
  if (scale !== 1) m.scale(new THREE.Vector3(scale, scale, scale));
  m.setPosition(p.x + centre[0], p.y + centre[1], p.z + centre[2]);
  o.matrix.copy(m);
  o.matrixWorldNeedsUpdate = true;
}

export function ghost(): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({ color: 0x7fe0a0, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.NormalBlending });
}

export const far = (a: V3, b: V3): number => len(sub(a, b));
