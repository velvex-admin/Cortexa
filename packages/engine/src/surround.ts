/** What shiny things reflect: the sky as it is now, the ground around, and black space where there is no air. */

import * as THREE from "three";
import { V3 } from "./math";

const FRAG = /* glsl */ `
varying vec3 v; uniform vec3 uZenith; uniform vec3 uRim; uniform vec3 uFloor; uniform vec3 uGlow; uniform vec3 uToSun; uniform vec3 uUp;
void main(){
  vec3 d = normalize(v); float h = dot(d, uUp);
  float s = max(0.0, dot(d, uToSun));
  vec3 sky = mix(uRim, uZenith, pow(clamp(h, 0.0, 1.0), 0.45)) + uGlow * (0.55 * pow(s, 6.0) + 2.2 * pow(s, 60.0));
  vec3 floor_ = uFloor * mix(1.0, 0.62, pow(clamp(-h, 0.0, 1.0), 0.5));
  gl_FragColor = vec4(mix(floor_, sky, smoothstep(-0.015, 0.015, h)), 1.0);
}`;

export class Surround {
  private maker: THREE.PMREMGenerator;
  private scene = new THREE.Scene();
  private skin: THREE.ShaderMaterial;
  private kept: THREE.WebGLRenderTarget | null = null;
  private key = "";

  constructor(renderer: THREE.WebGLRenderer) {
    this.maker = new THREE.PMREMGenerator(renderer);
    const v3 = (): THREE.IUniform => ({ value: new THREE.Vector3() });
    this.skin = new THREE.ShaderMaterial({
      side: THREE.BackSide, vertexShader: "varying vec3 v; void main(){ v = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }", fragmentShader: FRAG,
      uniforms: { uZenith: v3(), uRim: v3(), uFloor: v3(), uGlow: v3(), uToSun: v3(), uUp: v3() },
    });
    this.scene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), this.skin));
  }

  private madeAt = 0;

  /** Made again only when something has visibly changed, and never more often than every `patience` milliseconds. */
  look(zenith: V3, rim: V3, floor: V3, glow: V3, sun: V3, up: V3, patience: number): THREE.Texture {
    const round = (v: V3, n: number): string => v.map((x) => Math.round(x * n)).join();
    const key = [round(zenith, 60), round(rim, 40), round(floor, 40), round(glow, 12), round(sun, 14), round(up, 14)].join("/");
    const now = performance.now();
    if (!this.kept || (key !== this.key && now - this.madeAt >= patience)) {
      this.madeAt = now;
      this.key = key;
      const u = this.skin.uniforms;
      u.uZenith!.value.set(...zenith);
      u.uRim!.value.set(...rim);
      u.uFloor!.value.set(...floor);
      u.uGlow!.value.set(...glow);
      u.uToSun!.value.set(...sun);
      u.uUp!.value.set(...up);
      const old = this.kept;
      this.kept = this.maker.fromScene(this.scene, 0.015);
      old?.dispose();
    }
    return this.kept.texture;
  }

  free(): void {
    this.kept?.dispose();
    this.maker.dispose();
  }
}
