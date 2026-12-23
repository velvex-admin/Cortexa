/** Stars, Milky Way, Sun, rings, distant worlds and the paths they follow. */

import * as THREE from "three";
import { TINTS } from "./air";
import { V3 } from "./math";
import * as S from "./shaders";

export class Sky {
  readonly scene = new THREE.Group();
  private stars: THREE.ShaderMaterial;
  private milky: THREE.ShaderMaterial;
  readonly sun: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  readonly glow: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;

  constructor(base: string, noise: THREE.Texture, onLoad: () => void) {
    const nothing = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    nothing.needsUpdate = true;
    this.milky = new THREE.ShaderMaterial({
      vertexShader: S.SPHERE_VERT, fragmentShader: S.MILKY_FRAG, side: THREE.BackSide, depthTest: false, depthWrite: false,
      uniforms: { uMap: { value: nothing }, uShow: { value: 1 } },
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), this.milky);
    dome.frustumCulled = false;
    dome.renderOrder = -100;
    this.stars = new THREE.ShaderMaterial({
      vertexShader: S.STAR_VERT, fragmentShader: S.STAR_FRAG, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false,
      uniforms: { uSize: { value: 1 }, uShow: { value: 1 } },
    });
    const points = new THREE.Points(new THREE.BufferGeometry(), this.stars);
    points.frustumCulled = false;
    points.renderOrder = -99;
    this.scene.add(dome, points);
    void fetch(`${base}/stars.bin`)
      .then((r) => r.arrayBuffer())
      .then((b) => {
        const d = new Float32Array(b);
        const n = d.length / 5;
        const p = new Float32Array(n * 3);
        const l = new Float32Array(n * 2);
        for (let i = 0; i < n; i++) {
          p.set(d.subarray(i * 5, i * 5 + 3), i * 3);
          l.set(d.subarray(i * 5 + 3, i * 5 + 5), i * 2);
        }
        points.geometry.setAttribute("position", new THREE.BufferAttribute(p, 3));
        points.geometry.setAttribute("light", new THREE.BufferAttribute(l, 2));
        onLoad();
      });
    new THREE.TextureLoader().load(`${base}/milkyway.jpg`, (t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      t.flipY = false;
      t.wrapS = THREE.RepeatWrapping;
      t.generateMipmaps = false;
      t.minFilter = THREE.LinearFilter;
      this.milky.uniforms.uMap!.value = t;
      onLoad();
    });
    const square = new THREE.PlaneGeometry(2.06, 2.06);
    this.sun = new THREE.Mesh(square, new THREE.ShaderMaterial({
      vertexShader: S.SUN_VERT, fragmentShader: S.SUN_FRAG, transparent: true,
      uniforms: { uTint: { value: new THREE.Vector3(1, 1, 1) }, uTime: { value: 0 }, uNearby: { value: 0 }, uNoise: { value: noise }, uTurn: { value: new THREE.Matrix3() } },
    }));
    this.glow = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      vertexShader: S.PLAIN_VERT, fragmentShader: S.GLOW_FRAG, blending: THREE.AdditiveBlending, transparent: true, depthTest: false, depthWrite: false,
      uniforms: { uTint: { value: new THREE.Vector3(1, 1, 1) }, uShow: { value: 1 }, uCore: { value: 1 }, uRays: { value: 1 } },
    }));
    for (const m of [this.sun, this.glow]) {
      m.frustumCulled = false;
      m.matrixAutoUpdate = false;
    }
    this.sun.renderOrder = -50;
    this.glow.renderOrder = 60;
    this.scene.add(this.sun, this.glow);
  }

  show(amount: number, pixel: number): void {
    this.stars.uniforms.uShow!.value = amount;
    this.stars.uniforms.uSize!.value = pixel;
    this.milky.uniforms.uShow!.value = amount;
  }
}

const RING_IN = 74.0e6;
const RING_OUT = 141.0e6;

export class Ring {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  readonly span = new THREE.Vector4(RING_IN, RING_OUT, 1, 1);
  texture: THREE.DataTexture;

  constructor(base: string, shape: { a: number; b: number }, onLoad: () => void) {
    this.texture = new THREE.DataTexture(new Uint8Array([0]), 1, 1, THREE.RedFormat);
    this.texture.needsUpdate = true;
    const g = new THREE.RingGeometry(RING_IN, RING_OUT, 256, 1);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
      vertexShader: S.RING_VERT, fragmentShader: S.RING_FRAG, transparent: true, side: THREE.DoubleSide, depthWrite: false,
      uniforms: { uRing: { value: this.texture }, uRingSpan: { value: this.span }, uSun: { value: new THREE.Vector3() }, uEye: { value: new THREE.Vector3() }, uA: { value: shape.a }, uFlat: { value: shape.a / shape.b } },
    }));
    this.mesh.matrixAutoUpdate = false;
    this.mesh.frustumCulled = false;
    void fetch(`${base}/saturn-rings.bin`)
      .then((r) => r.arrayBuffer())
      .then((b) => {
        const t = new THREE.DataTexture(new Uint8Array(b), b.byteLength, 1, THREE.RedFormat);
        t.minFilter = THREE.LinearMipmapLinearFilter;
        t.magFilter = THREE.LinearFilter;
        t.generateMipmaps = true;
        t.needsUpdate = true;
        this.texture = t;
        this.mesh.material.uniforms.uRing!.value = t;
        onLoad();
      });
  }
}

/** Worlds too small to show a face. */
export class Dots {
  readonly points: THREE.Points<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private place: Float32Array;
  private tint: Float32Array;
  private size: Float32Array;
  private n = 0;

  constructor(private most: number) {
    this.place = new Float32Array(most * 3);
    this.tint = new Float32Array(most * 3);
    this.size = new Float32Array(most);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(this.place, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("tint", new THREE.BufferAttribute(this.tint, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("size", new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    this.points = new THREE.Points(g, new THREE.ShaderMaterial({
      vertexShader: S.DOT_VERT, fragmentShader: S.DOT_FRAG, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false,
    }));
    this.points.frustumCulled = false;
    this.points.renderOrder = 20;
  }

  begin(): void {
    this.n = 0;
  }

  add(at: V3, color: number, size: number, strength: number): void {
    if (this.n >= this.most) return;
    if (!at.every(Number.isFinite)) console.log("NAN", color.toString(16), JSON.stringify(at));
    const c = new THREE.Color(color);
    this.place.set(at, this.n * 3);
    this.tint.set([c.r * strength, c.g * strength, c.b * strength], this.n * 3);
    this.size[this.n++] = size;
  }

  end(): void {
    const g = this.points.geometry;
    g.setDrawRange(0, this.n);
    for (const k of ["position", "tint", "size"]) g.getAttribute(k).needsUpdate = true;
  }
}

/** A line through space whose points are given relative to some world's centre. */
export class Track {
  readonly line: THREE.Line<THREE.BufferGeometry, THREE.ShaderMaterial>;

  constructor(points: ArrayLike<number>, tint: number, trail: number, closed = false) {
    const n = points.length / 3 + (closed ? 1 : 0);
    const p = new Float32Array(n * 3);
    const a = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const j = (i * 3) % points.length;
      p[i * 3] = points[j]!;
      p[i * 3 + 1] = points[j + 1]!;
      p[i * 3 + 2] = points[j + 2]!;
      a[i] = i / (n - 1);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    g.setAttribute("along", new THREE.BufferAttribute(a, 1));
    const c = new THREE.Color(tint);
    this.line = new THREE.Line(g, new THREE.ShaderMaterial({
      vertexShader: S.LINE_VERT, fragmentShader: S.LINE_FRAG, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTint: { value: new THREE.Vector3(c.r, c.g, c.b) }, uShow: { value: 1 }, uHead: { value: 1 }, uTrail: { value: trail } },
    }));
    this.line.frustumCulled = false;
    this.line.matrixAutoUpdate = false;
    this.line.renderOrder = 10;
  }

  set(at: V3, show: number, head: number, turn?: THREE.Matrix4): void {
    const m = this.line.matrixWorld;
    if (turn) m.copy(turn);
    else m.identity();
    m.setPosition(at[0], at[1], at[2]);
    this.line.matrix.copy(m);
    this.line.visible = show > 0.004;
    const u = this.line.material.uniforms;
    u.uShow!.value = show;
    u.uHead!.value = head;
  }

  free(): void {
    this.line.removeFromParent();
    this.line.geometry.dispose();
    this.line.material.dispose();
  }
}

export interface OrbitPath {
  start: number;
  end: number;
  whole: boolean;
  track: Track;
}

export function orbitTrack(id: string, points: Float64Array): Track {
  const c = new THREE.Color(TINTS[id] ?? 0x8899aa).lerp(new THREE.Color(0x9fb4d8), 0.35);
  return new Track(points, c.getHex(), 1);
}
