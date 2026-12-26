import * as THREE from "three";
import { add, len, mul, sub, type V3 } from "./math";
import { type Shape, normal, place } from "./geo";

/** A way over the ground, drawn as a band whose colour says how steep it is. */
export interface RouteShow { world: string; lat: number[]; lon: number[]; height: number[]; slope: number[] }

const COLOURS: [number, THREE.Color][] = [[4, new THREE.Color(0x3fa7ff)], [9, new THREE.Color(0xffc247)], [90, new THREE.Color(0xff5a3c)]];

export class Route {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  readonly middle: V3;
  readonly long: number;
  private wide = 0;
  private readonly line: V3[];
  private readonly side: V3[];

  constructor(readonly show: RouteShow, shape: Shape) {
    const n = show.lat.length;
    const at = show.lat.map((lat, i) => place(shape, lat, show.lon[i]!, show.height[i]!));
    this.middle = at[n >> 1]!;
    this.line = at.map((p) => sub(p, this.middle));
    this.long = Math.max(...this.line.map(len));
    const up = normal(show.lat[n >> 1]!, show.lon[n >> 1]!);
    this.side = this.line.map((_, i) => {
      const a = this.line[Math.max(0, i - 1)]!, b = this.line[Math.min(n - 1, i + 1)]!;
      const d = sub(b, a), s: V3 = [d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0]];
      return mul(s, 1 / (len(s) || 1));
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 6), 3));
    const colour = new Float32Array(n * 6);
    show.slope.forEach((s, i) => { const c = COLOURS.find(([most]) => Math.abs(s) <= most)![1]; for (let k = 0; k < 2; k++) c.toArray(colour, (i * 2 + k) * 3); });
    g.setAttribute("color", new THREE.BufferAttribute(colour, 3));
    g.setIndex(Array.from({ length: n - 1 }, (_, i) => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2]).flat());
    this.mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, transparent: true, opacity: 0.92, depthTest: false, depthWrite: false, toneMapped: false }));
    this.mesh.frustumCulled = false;
    this.mesh.matrixAutoUpdate = false;
    this.mesh.renderOrder = 11;
  }

  /** `turn` and `at`: how the world stands before the eye; `far`: metres from the eye. The band keeps its width on the screen. */
  set(turn: THREE.Matrix4, at: V3, far: number): void {
    const wide = Math.max(1.2, far * 0.0035);
    if (Math.abs(wide / (this.wide || 1e-9) - 1) > 0.05) {
      this.wide = wide;
      const p = this.mesh.geometry.getAttribute("position") as THREE.BufferAttribute;
      this.line.forEach((c, i) => {
        const a = add(c, mul(this.side[i]!, wide / 2)), b = sub(c, mul(this.side[i]!, wide / 2));
        p.setXYZ(i * 2, a[0], a[1], a[2]);
        p.setXYZ(i * 2 + 1, b[0], b[1], b[2]);
      });
      p.needsUpdate = true;
    }
    const m = this.mesh.matrixWorld.copy(turn);
    const here = new THREE.Vector3(...this.middle).applyMatrix4(turn);
    m.setPosition(at[0] + here.x, at[1] + here.y, at[2] + here.z);
    this.mesh.matrix.copy(m);
  }

  free(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
