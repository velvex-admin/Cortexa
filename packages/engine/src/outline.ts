/** Outlines on a world, such as the closed sea and air of a launch: bands that keep their width on the screen and end at the horizon. */

import * as THREE from "three";
import { Shape, normal, place } from "./geo";
import { V3, add, cross, len, mul, sub, unit } from "./math";

export interface Ring { lat: number[]; lon: number[]; colour: number }

export class Outline {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  private readonly line: V3[];
  private readonly side: V3[];
  private wide = 0;
  private readonly plane = new THREE.Plane();

  constructor(ring: Ring, private readonly shape: Shape) {
    // above the clouds, which are laid over everything that lies lower; its depth tells them so
    this.line = ring.lat.map((lat, i) => place(shape, lat, ring.lon[i]!, 22000));
    const n = this.line.length;
    this.side = this.line.map((p, i) => {
      const along = sub(this.line[(i + 1) % n]!, this.line[(i - 1 + n) % n]!);
      return len(along) > 0 ? unit(cross(along, normal(ring.lat[i]!, ring.lon[i]!))) : unit(cross(p, [0, 0, 1]));
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 6), 3));
    g.setIndex(Array.from({ length: n - 1 }, (_, i) => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2]).flat());
    this.mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: ring.colour, side: THREE.DoubleSide, transparent: true, opacity: 0.95, depthFunc: THREE.AlwaysDepth, depthWrite: true, toneMapped: false, clippingPlanes: [this.plane] }));
    this.mesh.frustumCulled = false;
    this.mesh.matrixAutoUpdate = false;
    this.mesh.renderOrder = 11;
  }

  /** `turn` and `at`: how the world stands before the eye, which is at the origin. */
  set(turn: THREE.Matrix4, at: V3): void {
    const far = len(at);
    const wide = Math.max(60, (far - this.shape.b) * 0.004);
    if (Math.abs(wide / (this.wide || 1e-9) - 1) > 0.05) {
      this.wide = wide;
      const p = this.mesh.geometry.getAttribute("position") as THREE.BufferAttribute;
      this.line.forEach((c, i) => {
        const a = add(c, mul(this.side[i]!, wide / 2)), b = sub(c, mul(this.side[i]!, wide / 2));
        p.setXYZ(i * 2, ...a);
        p.setXYZ(i * 2 + 1, ...b);
      });
      p.needsUpdate = true;
    }
    this.mesh.matrix.copy(turn).setPosition(at[0], at[1], at[2]);
    this.mesh.matrixWorld.copy(this.mesh.matrix);
    // what lies behind the horizon is hidden: seen from the middle of the world, it is all that lies less far towards the eye than r²/d
    const way = new THREE.Vector3(-at[0] / far, -at[1] / far, -at[2] / far);
    this.plane.setFromNormalAndCoplanarPoint(way, new THREE.Vector3(...at).addScaledVector(way, (this.shape.b * this.shape.b) / far));
  }

  free(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
