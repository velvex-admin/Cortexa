/** One world's surface: a quadtree of tiles that refines where the camera looks (D-54). */

import { FACES } from "./soils";
import * as THREE from "three";
import { Shape, locate, normal, place } from "./geo";
import { RAD, V3, clamp, len, sub } from "./math";
import { GROUND_FRAG, GROUND_VERT } from "./shaders";
import { Box, box, kids } from "./tiling";
import { Got, Role, TileLoader } from "./tiles";

const POSTS = 65;
const APRON = POSTS + 2;

export interface Surface {
  color: number; // finest level of the pictures, -1 when there are none
  /** Areas (south, west, north, east) with finer pictures, and how fine. */
  near: { box: [number, number, number, number]; level: number }[];
  height: number;
  night: number;
  /** Where heights are known more finely than elsewhere, and down to which level. */
  heights: { box: [number, number, number, number]; level: number }[];
}

/** The finest level that is ever cut: a quarter of a metre for each point of a picture on Mars, a seventh on Earth. */
const FINEST = 19;

interface Heights {
  z: number;
  box: Box;
  low: number;
  high: number;
  values: Float32Array; // APRON x APRON metres
  slopes: THREE.DataTexture;
  water: THREE.DataTexture | null;
  wet: Uint8Array | null;
}

type Slot<T> = T | "none" | null; // null: not known yet

/** The piece of ground last found, so that the next look nearby is quick. */
export interface Memo { node?: Node }

export class Node {
  readonly box: Box;
  children: Node[] | null = null;
  color: Slot<THREE.Texture> = null;
  height: Slot<Heights> = null;
  night: Slot<THREE.Texture> = null;
  mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> | null = null;
  centre: V3 = [0, 0, 0];
  radius = 0;
  used = 0;
  retry = 0;
  /** Which layer the picture came from when it was taken from an aircraft, else -1. */
  photo = -1;
  /** A tiny copy of the picture, kept where colours can be read back. */
  tone: Uint8ClampedArray | null = null;
  drawn = false;
  private built: Heights | null | undefined;

  constructor(
    readonly globe: Globe,
    readonly z: number,
    readonly x: number,
    readonly y: number,
    readonly parent: Node | null,
  ) {
    this.box = box(z, x, y);
    const h = this.heights();
    this.measure(h ? Math.min(0, h.low) : 0, h ? h.high : 0);
  }

  /** Bounding ball for the ground between two heights. */
  measure(low: number, high: number): void {
    const { north, west, tall, wide } = this.box;
    const s = this.globe.shape;
    this.centre = place(s, north - tall / 2, west + wide / 2, (low + high) / 2);
    let r = 0;
    for (let j = 0; j <= 2; j++)
      for (let i = 0; i <= 2; i++)
        for (const h of [low, high]) r = Math.max(r, len(sub(place(s, north - (tall * j) / 2, west + (wide * i) / 2, h), this.centre)));
    this.radius = r;
  }

  /** Heights have arrived: pieces made before anything was known here stand at their true height from now on. */
  private rise(): void {
    const h = this.heights();
    if (h) this.measure(Math.min(0, h.low), h.high);
    for (const c of this.children ?? []) if (!c.height || c.height === "none") c.rise();
  }

  heights(): Heights | null {
    let n: Node | null = this;
    while (n) {
      if (n.height && n.height !== "none") return n.height;
      n = n.parent;
    }
    return null;
  }

  /** `most`: how many pictures may still go to the graphics chip now; beyond that the nearest one already there will do. */
  private nearest(kind: "color" | "night", most: { maps: number }): { map: THREE.Texture; from: Node } | null {
    let n: Node | null = this;
    while (n) {
      const t: Slot<THREE.Texture> = n[kind];
      if (t && t !== "none") {
        if (t.userData.there) return { map: t, from: n };
        if (most.maps > 0) {
          most.maps--;
          t.userData.there = true;
          return { map: t, from: n };
        }
      }
      n = n.parent;
    }
    return null;
  }

  get ready(): boolean {
    return this.color !== null && this.height !== null && this.night !== null;
  }

  private unpacking = new Set<string>();
  private freed = false;

  request(priority: number): void {
    const { surface, loader, id } = this.globe;
    if (this.retry > performance.now()) return;
    const want = (role: Role, max: number, slot: "color" | "height" | "night", take: (b: ArrayBuffer) => void | Promise<void>): void => {
      if (this[slot] !== null || this.unpacking.has(slot)) return;
      if (this.z > max) {
        this[slot] = "none";
        return;
      }
      loader.ask(id, role, this.z, this.x, this.y, priority, (g: Got) => {
        if (g.status === "data") {
          if (slot === "color") this.photo = g.layer;
          this.unpacking.add(slot); // it is here but not yet a picture: do not ask for it again meanwhile
          void Promise.resolve(take(g.bytes)).catch(() => (this[slot] = "none")).finally(() => {
            this.unpacking.delete(slot);
            if (this.freed) this.discard(); // came too late: this piece has been put away
            else loader.onArrive();
          });
        }
        else if (g.status === "none") this[slot] = "none";
        else this.retry = performance.now() + 8000; // asked again a little later
      });
    };
    want("c", this.finest(), "color", async (b) => {
      const { map, tone } = await picture(b, this.z > 10 ? 128 : this.z > 3 ? 32 : 0);
      this.tone = tone;
      this.color = map;
    });
    want("n", surface.night, "night", async (b) => void (this.night = (await picture(b)).map));
    want("h", this.highest(), "height", (b) => {
      this.height = this.globe.unpack(this, b);
      this.rise();
      this.globe.grown++;
    });
  }

  private best(usual: number, near: { box: [number, number, number, number]; level: number }[]): number {
    const { north, west, tall, wide } = this.box;
    let best = usual;
    for (const { box: [s, w, n, e], level } of near) if (level > best && north > s && north - tall < n && west < e && west + wide > w) best = level;
    return best;
  }

  /** The finest level of pictures to be expected here. */
  finest(): number {
    const { surface } = this.globe;
    return this.z < Math.min(13, surface.color) ? surface.color : this.best(surface.color, surface.near);
  }

  /** The finest level of heights to be expected here. */
  highest(): number {
    const { surface } = this.globe;
    return this.z < surface.height ? surface.height : this.best(surface.height, surface.heights);
  }

  /** Is it worth cutting this piece again, although the usual ground ends here? Only where the finer picture or the finer heights have been found to exist. */
  get goes(): boolean {
    if (this.z >= FINEST) return false;
    return (this.photo >= 0 && this.color !== null && this.color !== "none" && this.finest() > this.z) || (this.height !== null && this.height !== "none" && this.highest() > this.z);
  }

  private fresh = true;

  /** Build (or rebuild, once finer heights are known) the mesh and point its material at the best pictures. */
  prepare(work: Work = { maps: 1e9, until: Number.POSITIVE_INFINITY }): THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> {
    const h = this.heights();
    if (!this.mesh) {
      const m = this.globe.material();
      this.mesh = new THREE.Mesh(new THREE.BufferGeometry(), m);
      this.mesh.matrixAutoUpdate = false;
      this.mesh.frustumCulled = false;
      this.mesh.receiveShadow = true;
      m.uniforms.uBox!.value.set((this.box.west + 180) / 360, (90 - this.box.north) / 180, this.box.wide / 360, this.box.tall / 180);
    }
    const u = this.mesh.material.uniforms;
    if (h !== this.built && (this.fresh || performance.now() < work.until)) {
      this.fresh = false;
      this.built = h;
      const old = this.mesh.geometry;
      this.mesh.geometry = this.globe.shapeOf(this, h);
      old.dispose();
      u.uCentre!.value.set(...this.centre);
      u.uHasSlope!.value = h ? 1 : 0;
      u.uHasWater!.value = h?.water ? 1 : 0;
      if (h) {
        u.uSlope!.value = h.slopes;
        if (h.water) u.uWater!.value = h.water;
        // sample at post centres
        const f = this.within(h.box);
        const k = (POSTS - 1) / POSTS;
        u.uSlopeAt!.value.set(f.x * k + 0.5 / POSTS, f.y * k + 0.5 / POSTS, f.w * k, f.h * k);
      }
    }
    const c = this.nearest("color", work);
    if (c && u.uColor!.value !== c.map) {
      u.uColor!.value = c.map;
      const f = this.within(c.from.box);
      u.uColorAt!.value.set(f.x, f.y, f.w, f.h);
      // what is drawn and not measured begins below the finest that is photographed here
      u.uPix!.value = (Math.PI * this.globe.shape.a) / 2 ** Math.max(c.from.z, c.from.photo >= 0 ? c.from.finest() : this.globe.surface.color) / 256;
      u.uFine!.value = c.from.photo >= 0 ? 1 : 0;
    }
    const n = this.nearest("night", work);
    if (n && u.uNight!.value !== n.map) {
      u.uNight!.value = n.map;
      u.uHasNight!.value = 1;
      const f = this.within(n.from.box);
      u.uNightAt!.value.set(f.x, f.y, f.w, f.h);
    }
    return this.mesh;
  }

  within(b: Box): { x: number; y: number; w: number; h: number } {
    return { x: (this.box.west - b.west) / b.wide, y: (b.north - this.box.north) / b.tall, w: this.box.wide / b.wide, h: this.box.tall / b.tall };
  }

  private discard(): void {
    for (const t of [this.color, this.night])
      if (t && t !== "none") {
        t.dispose();
        (t.image as ImageBitmap | undefined)?.close();
      }
    if (this.height && this.height !== "none") {
      this.height.slopes.dispose();
      this.height.water?.dispose();
    }
    this.color = this.night = this.height = "none";
  }

  free(): void {
    this.freed = true;
    this.children?.forEach((c) => c.free());
    this.children = null;
    this.discard();
    if (this.mesh) {
      this.mesh.removeFromParent();
      this.mesh.geometry.dispose();
      this.mesh.material.dispose();
      this.mesh = null;
    }
    this.globe.count--;
  }
}

const LIGHT = Array.from({ length: 256 }, (_, i) => (i / 255 <= 0.04045 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4));
let reader: OffscreenCanvasRenderingContext2D | null = null;

async function picture(bytes: ArrayBuffer, read = 0): Promise<{ map: THREE.Texture; tone: Uint8ClampedArray | null }> {
  const bitmap = await createImageBitmap(new Blob([bytes], { type: "image/jpeg" }), { colorSpaceConversion: "none" });
  let tone: Uint8ClampedArray | null = null;
  if (read) {
    reader ??= new OffscreenCanvas(128, 128).getContext("2d", { willReadFrequently: true, alpha: false });
    reader!.drawImage(bitmap, 0, 0, read, read);
    tone = reader!.getImageData(0, 0, read, read).data;
  }
  const t = new THREE.Texture(bitmap as unknown as HTMLImageElement);
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false;
  t.anisotropy = 4;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.needsUpdate = true;
  t.onUpdate = () => bitmap.close();
  return { map: t, tone };
}

function flat(color: number): THREE.DataTexture {
  const t = new THREE.DataTexture(new Uint8Array([(color >> 16) & 255, (color >> 8) & 255, color & 255, 255]), 1, 1);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** What one picture may do besides drawing, so that a moving view does not stumble when much arrives at once. */
interface Work {
  maps: number;
  until: number; // ms
}

export interface Lens {
  eye: V3; // camera in the world's own axes, metres
  planes: { n: V3; d: number }[]; // frustum in the same axes; inside when n·p + d > 0
  focal: number; // pixels
  detail: number; // a tile is cut when it would show larger than this many pixels
  rush?: number; // metres per second over the ground while flying along: what would be gone at once is not fetched
  brisk?: boolean; // something moves: spread the work over several pictures
}

export class Globe {
  readonly group = new THREE.Group();
  readonly shared: Record<string, THREE.IUniform>;
  private roots: Node[] | null = null;
  count = 0;
  private frame = 0;
  private grids = new Map<number, { index: THREE.BufferAttribute; grid: THREE.BufferAttribute }>();
  readonly deepest: number;
  /** Has it a drawn face, because nobody has measured its heights? */
  readonly faced: boolean;
  shown: Node[] = [];
  /** Finest picture level drawn near the middle of the view, and whether it still sharpens. */
  settled = true;
  /** Counts the pieces of ground that have arrived. */
  grown = 0;

  constructor(
    readonly id: string,
    readonly shape: Shape,
    readonly surface: Surface,
    readonly loader: TileLoader,
    tint: number,
    private quads: number,
    noise: THREE.Texture,
  ) {
    this.group.matrixAutoUpdate = false;
    const deepest = Math.ceil(Math.log2((Math.PI * shape.a) / 1400));
    this.faced = surface.height < 0 && id in FACES;
    this.deepest = clamp(Math.max(surface.height + 1, deepest), 0, FINEST);
    this.shared = {
      uAxes: { value: new THREE.Vector3(1 / shape.a ** 2, 1 / shape.a ** 2, 1 / shape.b ** 2) },
      uSun: { value: new THREE.Vector3(1, 0, 0) },
      uSunAngle: { value: 0.00465 },
      uBlock: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) },
      uBlocks: { value: 0 },
      uBlockTint: { value: new THREE.Vector3() },
      uEye: { value: new THREE.Vector3() },
      uClouds: { value: null },
      uHasClouds: { value: 0 },
      uNoise: { value: noise },
      uAnchor: { value: new THREE.Vector3() },
      uEast: { value: new THREE.Vector3(1, 0, 0) },
      uNorth: { value: new THREE.Vector3(0, 1, 0) },
      uDetail: { value: 0 },
      uAloft: { value: new THREE.Vector3(0, 0, 1) },
      uSoil: { value: null },
      uSoilMean: { value: [0, 1, 2, 3, 4, 5, 6].map(() => new THREE.Vector4(0.2, 0.2, 0.2, 0.5)) },
      uHasSoil: { value: 0 },
      uThrift: { value: 0 },
      uFace: { value: new THREE.Vector4() },
      uGrain: { value: new THREE.Vector2(1e-3, 1e6) },
      uSoilSize: { value: 1024 },
      uYards: { value: Array.from({ length: 10 }, () => new THREE.Vector3(0, 0, -1)) },
      uRoads: { value: Array.from({ length: 10 }, () => new THREE.Vector4()) },
      uWorks: { value: new THREE.Vector3(0, 0, 0) },
      uSoilWay: { value: new THREE.Vector3(1, 0) },
      uKind: { value: 0 },
      uTau: { value: new THREE.Vector3() },
      uSkyLight: { value: new THREE.Vector3() },
      uGain: { value: 1 },
      uFire: { value: new THREE.Vector4() },
      uPart: { value: new THREE.Vector4(1, 1, 0, 0) },
      uPatch: { value: new THREE.Vector3(0, 0, 1) },
      uTime: { value: 0 },
      uFill: { value: 0 },
      uGlim: { value: 0 },
    };
    this.tint = flat(tint);
  }

  private tint: THREE.DataTexture;

  material(): THREE.ShaderMaterial {
    const m = new THREE.ShaderMaterial({
      vertexShader: GROUND_VERT,
      fragmentShader: GROUND_FRAG,
      defines: this.faced ? { FACED: "" } : {},
      lights: true,
      uniforms: {
        ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights),
        receiveShadow: { value: true },
        uCentre: { value: new THREE.Vector3() },
        uColor: { value: this.tint },
        uColorAt: { value: new THREE.Vector4(0, 0, 1, 1) },
        uFine: { value: 0 },
        uPix: { value: 1e3 },
        uSlope: { value: null },
        uSlopeAt: { value: new THREE.Vector4(0, 0, 1, 1) },
        uHasSlope: { value: 0 },
        uWater: { value: null },
        uHasWater: { value: 0 },
        uNight: { value: null },
        uNightAt: { value: new THREE.Vector4(0, 0, 1, 1) },
        uHasNight: { value: 0 },
        uBox: { value: new THREE.Vector4() },
      },
    });
    Object.assign(m.uniforms, this.shared);
    return m;
  }

  // -- heights ---------------------------------------------------------------------------

  unpack(n: Node, bytes: ArrayBuffer): Heights {
    const v = new DataView(bytes);
    const low = v.getFloat32(0, true);
    const step = v.getFloat32(4, true);
    const flags = v.getUint32(8, true);
    const raw = new Uint16Array(bytes, 12, APRON * APRON);
    const values = new Float32Array(APRON * APRON);
    let high = low;
    for (let i = 0; i < raw.length; i++) {
      const h = low + raw[i]! * step;
      values[i] = h;
      if (h > high) high = h;
    }
    const b = n.box;
    const slopes = new Uint16Array(POSTS * POSTS * 2);
    const r = this.shape.a;
    const dn = ((b.tall / (POSTS - 1)) * Math.PI * r) / 180;
    for (let j = 0; j < POSTS; j++) {
      const lat = b.north - (j * b.tall) / (POSTS - 1);
      const de = Math.max(1e-3, (((b.wide / (POSTS - 1)) * Math.PI) / 180) * r * Math.max(0.0008, Math.cos((lat * Math.PI) / 180)));
      for (let i = 0; i < POSTS; i++) {
        const o = (j + 1) * APRON + i + 1;
        slopes[(j * POSTS + i) * 2] = THREE.DataUtils.toHalfFloat(clamp((values[o + 1]! - values[o - 1]!) / (2 * de), -20, 20));
        slopes[(j * POSTS + i) * 2 + 1] = THREE.DataUtils.toHalfFloat(clamp((values[o - APRON]! - values[o + APRON]!) / (2 * dn), -20, 20));
      }
    }
    const st = new THREE.DataTexture(slopes, POSTS, POSTS, THREE.RGFormat, THREE.HalfFloatType);
    st.minFilter = st.magFilter = THREE.LinearFilter;
    st.needsUpdate = true;
    let water: THREE.DataTexture | null = null;
    let wet: Uint8Array | null = null;
    if (flags & 1) {
      const all = new Uint8Array(bytes, 12 + raw.byteLength, APRON * APRON);
      wet = new Uint8Array(POSTS * POSTS);
      let any = false;
      for (let j = 0; j < POSTS; j++)
        for (let i = 0; i < POSTS; i++) {
          const w = all[(j + 1) * APRON + i + 1]!;
          wet[j * POSTS + i] = w;
          any ||= w > 0;
        }
      if (any) {
        water = new THREE.DataTexture(wet, POSTS, POSTS, THREE.RedFormat, THREE.UnsignedByteType);
        water.minFilter = water.magFilter = THREE.LinearFilter;
        water.unpackAlignment = 1;
        water.needsUpdate = true;
      }
    }
    return { z: n.z, box: b, low, high, values, slopes: st, water, wet };
  }

  private static sample(h: Heights, u: number, v: number): number {
    const x = clamp(u * (POSTS - 1), -1, POSTS) + 1;
    const y = clamp(v * (POSTS - 1), -1, POSTS) + 1;
    const i = Math.min(APRON - 2, Math.floor(x));
    const j = Math.min(APRON - 2, Math.floor(y));
    const s = x - i;
    const t = y - j;
    const o = j * APRON + i;
    const d = h.values;
    return (d[o]! * (1 - s) + d[o + 1]! * s) * (1 - t) + (d[o + APRON]! * (1 - s) + d[o + APRON + 1]! * s) * t;
  }

  private grid(): { index: THREE.BufferAttribute; grid: THREE.BufferAttribute } {
    const n = this.quads;
    const known = this.grids.get(n);
    if (known) return known;
    const w = n + 1;
    const at: number[] = [];
    for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) at.push(i / n, j / n);
    const edge: number[] = [];
    for (let i = 0; i < n; i++) edge.push(i);
    for (let j = 0; j < n; j++) edge.push(j * w + n);
    for (let i = n; i > 0; i--) edge.push(n * w + i);
    for (let j = n; j > 0; j--) edge.push(j * w);
    const ix: number[] = [];
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        const o = j * w + i;
        ix.push(o, o + w, o + 1, o + 1, o + w, o + w + 1);
      }
    const base = w * w;
    edge.forEach((e, k) => {
      at.push(at[e * 2]!, at[e * 2 + 1]!);
      const next = (k + 1) % edge.length;
      ix.push(e, edge[next]!, base + k, edge[next]!, base + next, base + k);
    });
    const out = { index: new THREE.BufferAttribute(new Uint16Array(ix), 1), grid: new THREE.BufferAttribute(new Float32Array(at), 2) };
    this.grids.set(n, out);
    return out;
  }

  /** Vertices relative to the tile's centre, with a skirt that hides the joins between levels. */
  shapeOf(n: Node, h: Heights | null): THREE.BufferGeometry {
    const q = this.quads;
    const w = q + 1;
    const { index, grid } = this.grid();
    const p = new Float32Array(grid.count * 3);
    let low = Number.POSITIVE_INFINITY;
    let high = Number.NEGATIVE_INFINITY;
    const f = h ? n.within(h.box) : null;
    const hs = new Float64Array(w * w);
    if (h && f)
      for (let j = 0; j < w; j++)
        for (let i = 0; i < w; i++) {
          const v = Globe.sample(h, f.x + (f.w * i) / q, f.y + (f.h * j) / q);
          hs[j * w + i] = v;
          low = Math.min(low, v);
          high = Math.max(high, v);
        }
    else low = high = 0;
    n.measure(low, high);
    const c = n.centre;
    const drop = Math.max(2, ((n.box.tall * Math.PI) / 180) * this.shape.a * 0.03);
    const { north, west, tall, wide } = n.box;
    const cosines = Array.from({ length: w }, (_, i) => normal(0, west + (wide * i) / q));
    const put = (k: number, i: number, j: number, height: number): void => {
      const lat = north - (tall * j) / q;
      const m = normal(lat, 0);
      const lo = cosines[i]!;
      // the same as place(), with the trigonometry shared along rows and columns
      const e = this.shape;
      let x: number;
      let y: number;
      let z: number;
      if (e.id === "earth") {
        const ww = Math.sqrt(e.a * e.a * m[0] * m[0] + e.b * e.b * m[2] * m[2]);
        const kx = (e.a * e.a) / ww + height;
        x = m[0] * lo[0] * kx;
        y = m[0] * lo[1] * kx;
        z = m[2] * ((e.b * e.b) / ww + height);
      } else {
        const r = 1 / Math.sqrt((m[0] * m[0]) / (e.a * e.a) + (m[2] * m[2]) / (e.b * e.b)) + height;
        x = m[0] * lo[0] * r;
        y = m[0] * lo[1] * r;
        z = m[2] * r;
      }
      p[k * 3] = x - c[0];
      p[k * 3 + 1] = y - c[1];
      p[k * 3 + 2] = z - c[2];
    };
    for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) put(j * w + i, i, j, hs[j * w + i]!);
    let k = w * w;
    const skirt = (i: number, j: number): void => put(k++, i, j, hs[j * w + i]! - drop);
    for (let i = 0; i < q; i++) skirt(i, 0);
    for (let j = 0; j < q; j++) skirt(q, j);
    for (let i = q; i > 0; i--) skirt(i, q);
    for (let j = q; j > 0; j--) skirt(0, j);
    const g = new THREE.BufferGeometry();
    g.setIndex(index);
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    g.setAttribute("grid", grid);
    return g;
  }

  /** The best known node over a place, and where in it the place lies. */
  private find(lat: number, lon: number, wants: (n: Node) => boolean, memo?: Memo): { node: Node; u: number; v: number } | null {
    const m = memo?.node;
    if (m && !m.children) { // neighbours usually lie on the same piece
      const u = (lon - m.box.west) / m.box.wide;
      const v = (m.box.north - lat) / m.box.tall;
      if (u >= 0 && u <= 1 && v >= 0 && v <= 1 && wants(m)) return { node: m, u, v };
    }
    let best: { node: Node; u: number; v: number } | null = null;
    let level: Node[] | null = this.roots;
    while (level) {
      let next: Node[] | null = null;
      for (const n of level) {
        const u = (lon - n.box.west) / n.box.wide;
        const v = (n.box.north - lat) / n.box.tall;
        if (u >= 0 && u <= 1 && v >= 0 && v <= 1) {
          if (wants(n)) best = { node: n, u, v };
          next = n.children;
          break;
        }
      }
      level = next;
    }
    if (memo) memo.node = best?.node;
    return best;
  }

  heightAt(lat: number, lon: number, memo?: Memo): number {
    const f = this.find(lat, lon, (n) => n.height !== null && n.height !== "none", memo);
    return f ? Globe.sample(f.node.height as Heights, f.u, f.v) : 0;
  }

  /** The point of the ground as it is drawn at this moment: its mesh is coarser than the height map. */
  surfaceAt(lat: number, lon: number, memo?: Memo): V3 | null {
    const f = this.find(lat, lon, (n) => !!n.mesh?.parent, memo);
    const at = f?.node.mesh!.geometry.getAttribute("position") as THREE.BufferAttribute | undefined;
    if (!f || !at) return null;
    const q = this.quads;
    const x = Math.min(q - 1e-6, f.u * q);
    const y = Math.min(q - 1e-6, f.v * q);
    const i = Math.floor(x);
    const j = Math.floor(y);
    const s = x - i;
    const t = y - j;
    const o = j * (q + 1) + i;
    const w = q + 1;
    const [a, b, c, wa, wb, wc] = s + t < 1 ? [o, o + 1, o + w, 1 - s - t, s, t] : [o + w + 1, o + w, o + 1, s + t - 1, 1 - s, 1 - t];
    const p = at.array;
    const mixed = (k: number): number => p[a! * 3 + k]! * wa! + p[b! * 3 + k]! * wb! + p[c! * 3 + k]! * wc! + f.node.centre[k]!;
    return [mixed(0), mixed(1), mixed(2)];
  }

  /** The height at which something stands here: on the ground as it is drawn, or as the map knows it; null as long as only a coarse map has arrived. */
  standAt(lat: number, lon: number): number | null {
    const drawn = this.find(lat, lon, (n) => !!n.mesh?.parent);
    const at = drawn && drawn.node.z >= this.deepest - 1 && drawn.node.height ? this.surfaceAt(lat, lon) : null;
    if (at) return locate(this.shape, at).height;
    const f = this.find(lat, lon, (n) => n.height !== null && n.height !== "none");
    return f && f.node.z >= 6 ? Globe.sample(f.node.height as Heights, f.u, f.v) : null;
  }

  /** Is this place under open water, as far as the loaded map knows? */
  wetAt(lat: number, lon: number, memo?: Memo): boolean {
    const f = this.find(lat, lon, (n) => n.height !== null && n.height !== "none", memo);
    const wet = f && (f.node.height as Heights).wet;
    return !!wet && wet[Math.round(f.v * (POSTS - 1)) * POSTS + Math.round(f.u * (POSTS - 1))]! > 127;
  }

  /** The colour of the ground in the finest picture here, as light (linear), or null. */
  toneAt(lat: number, lon: number, memo?: Memo): [number, number, number] | null {
    const f = this.find(lat, lon, (n) => n.tone !== null, memo);
    if (!f) return null;
    const t = f.node.tone!;
    const w = Math.sqrt(t.length / 4);
    const o = (Math.min(w - 1, Math.floor(f.v * w)) * w + Math.min(w - 1, Math.floor(f.u * w))) * 4;
    return [LIGHT[t[o]!]!, LIGHT[t[o + 1]!]!, LIGHT[t[o + 2]!]!];
  }

  /** Is there open water within a few hundred metres? */
  wetNear(lat: number, lon: number, metres: number): boolean {
    const d = ((metres / this.shape.a) * 180) / Math.PI;
    const w = d / Math.max(0.05, Math.cos((lat * Math.PI) / 180));
    return [[0, 0], [d, 0], [-d, 0], [0, w], [0, -w]].some(([a, b]) => this.wetAt(Math.max(-90, Math.min(90, lat + a!)), lon + b!));
  }

  /** The finest picture level loaded over a place. */
  pictureAt(lat: number, lon: number): number {
    return this.find(lat, lon, (n) => n.color !== null && n.color !== "none")?.node.z ?? -1;
  }

  /** The layer of a photograph taken from close by, else -1. */
  photoAt(lat: number, lon: number): number {
    return this.find(lat, lon, (n) => n.color !== null && n.color !== "none")?.node.photo ?? -1;
  }

  // -- choosing what to draw ----------------------------------------------------------------

  private visible(n: Node, l: Lens, horizon: number): boolean {
    for (const p of l.planes) if (p.n[0] * n.centre[0] + p.n[1] * n.centre[1] + p.n[2] * n.centre[2] + p.d < -n.radius) return false;
    if (horizon > 0) {
      const d = len(sub(n.centre, l.eye)) - n.radius;
      const top = len(n.centre) + n.radius;
      const rest = Math.sqrt(Math.max(0, top * top - this.shape.b * this.shape.b));
      if (d > horizon + rest) return false;
    }
    return true;
  }

  update(l: Lens): void {
    if (!this.roots) {
      this.roots = [new Node(this, 0, 0, 0, null), new Node(this, 0, 1, 0, null)];
      this.count = 2;
    }
    this.frame++;
    this.settled = true;
    const up = len(l.eye);
    const horizon = up > this.shape.b ? Math.sqrt(up * up - this.shape.b * this.shape.b) : 0;
    const here = locate(this.shape, l.eye);
    const above = Math.max(1, here.height - this.heightAt(here.lat, here.lon));
    const next: Node[] = [];
    // Tiles are drawn at once at the size they should have, wearing the nearest coarser picture until their own
    // arrives. So a journey from orbit to a street does not wait for every level in between.
    const visit = (n: Node): void => {
      n.used = this.frame;
      // the side of a square as large as the tile, for tiles near the poles are narrower or wider than tall
      const size = ((n.box.tall * Math.PI) / 180) * this.shape.a * Math.sqrt((n.box.wide / n.box.tall) * Math.cos((n.box.north - n.box.tall / 2) * RAD));
      const far = Math.max(above, len(sub(n.centre, l.eye)) - n.radius);
      const pixels = (size / far) * l.focal;
      const gone = !!l.rush && size < l.rush * 2.4 && !n.children?.every((c) => c.ready);
      if (pixels > l.detail && !gone && (n.z < this.deepest || n.goes)) {
        if (!n.children) {
          n.children = kids(n.z, n.x, n.y).map(([z, x, y]) => new Node(this, z, x, y, n));
          this.count += n.children.length;
        }
        // every third level is a safety net under the fine tiles; the rest are fetched when nothing else waits
        if (!n.ready && (n.z % 3 === 0 || this.loader.busy < 12)) n.request(n.z % 3 === 0 ? 1e7 - n.z : 1 / (1 + n.z));
        for (const c of n.children) if (this.visible(c, l, horizon)) visit(c);
        return;
      }
      if (!n.ready) {
        n.request(pixels);
        this.settled = false;
      }
      next.push(n);
    };
    for (const r of this.roots) if (this.visible(r, l, horizon)) visit(r);
    const keep = new Set(next);
    for (const n of this.shown) if (!keep.has(n)) n.mesh?.removeFromParent();
    const work: Work = l.brisk ? { maps: 8, until: performance.now() + 5 } : { maps: 1e9, until: Number.POSITIVE_INFINITY };
    for (const n of next) {
      const m = n.prepare(work);
      if (m.parent !== this.group) this.group.add(m);
    }
    this.shown = next;
  }

  /** Set where each tile stands relative to the camera (called after `update`). */
  stand(rotation: THREE.Matrix4, centre: V3, scale: number): void {
    const p = new THREE.Vector3();
    for (const n of this.shown) {
      p.set(...n.centre).applyMatrix4(rotation).multiplyScalar(scale);
      const m = n.mesh!.matrixWorld;
      m.copy(rotation);
      m.scale(new THREE.Vector3(scale, scale, scale));
      m.setPosition(p.x + centre[0], p.y + centre[1], p.z + centre[2]);
      n.mesh!.matrix.copy(m);
    }
  }

  /** Drop the tiles unused for longest once there are more than the budget allows. */
  trim(limit: number): void {
    if (this.count <= limit || !this.roots) return;
    const parents: Node[] = [];
    const walk = (n: Node): void => {
      if (!n.children) return;
      n.children.forEach(walk);
      if (n.children.every((c) => !c.children && c.used < this.frame - 60)) parents.push(n);
    };
    this.roots.forEach(walk);
    parents.sort((a, b) => a.children![0]!.used - b.children![0]!.used);
    for (const p of parents) {
      if (this.count <= limit * 0.85) break;
      p.children!.forEach((c) => c.free());
      p.children = null;
    }
  }

  hide(): void {
    for (const n of this.shown) n.mesh?.removeFromParent();
    this.shown = [];
  }

  free(): void {
    this.hide();
    this.roots?.forEach((r) => r.free());
    this.roots = null;
    this.count = 0;
  }
}
