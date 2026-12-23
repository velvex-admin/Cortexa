/** The passes after the scene: air and clouds, glow around bright things, and the final tones. */

import * as THREE from "three";
import { AIR_FRAG, DOWN_FRAG, FINISH_FRAG, SCREEN_VERT, UP_FRAG } from "./shaders";

export const NEAR = 0.1;
export const FAR = 1e14;

export interface Quality {
  id: "low" | "medium" | "high";
  samples: number;
  steps: number;
  glow: number; // levels of the glow chain, 0 for none
  detail: number; // pixels a tile may cover before it is cut
  quads: number;
  tiles: number;
  shadow: number;
  pixels: number; // most device pixels per page pixel
}

export const QUALITIES: Record<Quality["id"], Quality> = {
  low: { id: "low", samples: 0, steps: 7, glow: 3, detail: 520, quads: 24, tiles: 260, shadow: 1024, pixels: 1 },
  medium: { id: "medium", samples: 2, steps: 10, glow: 5, detail: 410, quads: 32, tiles: 380, shadow: 2048, pixels: 1.25 },
  high: { id: "high", samples: 4, steps: 18, glow: 6, detail: 300, quads: 64, tiles: 620, shadow: 4096, pixels: 2 },
};

export class Finish {
  readonly air: THREE.ShaderMaterial;
  private main!: THREE.WebGLRenderTarget;
  private second!: THREE.WebGLRenderTarget;
  private chain: THREE.WebGLRenderTarget[] = [];
  private ups: THREE.WebGLRenderTarget[] = [];
  private down: THREE.ShaderMaterial;
  private up: THREE.ShaderMaterial;
  private last: THREE.ShaderMaterial;
  private quad: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private scene = new THREE.Scene();

  constructor(
    private renderer: THREE.WebGLRenderer,
    private quality: Quality,
    noise: THREE.Texture,
  ) {
    const reversed = renderer.capabilities.reversedDepthBuffer;
    const make = (fragmentShader: string, uniforms: Record<string, THREE.IUniform>, defines = {}): THREE.ShaderMaterial =>
      new THREE.ShaderMaterial({ vertexShader: SCREEN_VERT, fragmentShader, uniforms, defines, depthTest: false, depthWrite: false, toneMapped: false });
    const v3 = (): THREE.IUniform => ({ value: new THREE.Vector3() });
    this.air = make(AIR_FRAG, {
      tColor: { value: null }, tDepth: { value: null }, uNearFar: { value: new THREE.Vector3(NEAR, FAR, reversed ? 1 : 0) }, uTan: { value: new THREE.Vector2() }, uUnit: { value: 1 },
      uView: { value: new THREE.Matrix3() }, uEyeKm: v3(), uStretch: { value: 1 }, uRadius: { value: 1 }, uTop: { value: 1 }, uSun: v3(), uOpen: v3(), uRay: v3(), uDust: v3(),
      uDustLoss: v3(), uOzone: v3(), uScale: v3(), uPower: { value: 1 }, uClouds: { value: null }, uCloudKm: { value: 7 }, uHasClouds: { value: 0 }, uNoise: { value: noise }, uPixel: { value: 0.001 },
    }, { STEPS: quality.steps });
    this.down = make(DOWN_FRAG, { tColor: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
    this.up = make(UP_FRAG, { tColor: { value: null }, tMore: { value: null }, uTexel: { value: new THREE.Vector2() }, uSpread: { value: 0.75 } });
    this.last = make(FINISH_FRAG, { tColor: { value: null }, tGlow: { value: null }, uGlow: { value: 0 }, uExposure: { value: 1 }, uFade: { value: 1 } });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.quad = new THREE.Mesh(g, this.last);
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
    this.size(4, 4);
  }

  size(w: number, h: number): void {
    this.free();
    const options = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false };
    const depthTexture = new THREE.DepthTexture(w, h, THREE.FloatType);
    depthTexture.format = THREE.DepthFormat;
    this.main = new THREE.WebGLRenderTarget(w, h, { ...options, depthTexture, samples: this.quality.samples });
    this.second = new THREE.WebGLRenderTarget(w, h, { ...options, depthBuffer: false });
    this.chain = [];
    this.ups = [];
    for (let i = 1; i <= this.quality.glow; i++) {
      const s = (v: number): number => Math.max(2, Math.round(v / 2 ** i));
      this.chain.push(new THREE.WebGLRenderTarget(s(w), s(h), { ...options, depthBuffer: false }));
      this.ups.push(new THREE.WebGLRenderTarget(s(w), s(h), { ...options, depthBuffer: false }));
    }
  }

  private pass(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null): void {
    this.quad.material = m;
    this.renderer.setRenderTarget(to);
    this.renderer.render(this.scene, this.camera);
  }

  draw(scene: THREE.Scene, camera: THREE.Camera, air: boolean, exposure: number, fade: number): void {
    const r = this.renderer;
    r.setRenderTarget(this.main);
    r.clear();
    r.render(scene, camera);
    let image = this.main;
    if (air) {
      this.air.uniforms.tColor!.value = this.main.texture;
      this.air.uniforms.tDepth!.value = this.main.depthTexture;
      this.pass(this.air, this.second);
      image = this.second;
    }
    let glow: THREE.Texture | null = null;
    if (this.chain.length) {
      let from = image;
      this.chain.forEach((t, i) => {
        const u = this.down.uniforms;
        u.tColor!.value = from.texture;
        u.uTexel!.value.set(1 / from.width, 1 / from.height);
        u.uFirst!.value = i === 0 ? 1.05 / exposure : 0;
        this.pass(this.down, t);
        from = t;
      });
      let more = this.chain.at(-1)!;
      for (let i = this.chain.length - 2; i >= 0; i--) {
        const u = this.up.uniforms;
        u.tColor!.value = this.chain[i]!.texture;
        u.tMore!.value = more.texture;
        u.uTexel!.value.set(1 / more.width, 1 / more.height);
        this.pass(this.up, this.ups[i]!);
        more = this.ups[i]!;
      }
      glow = more.texture;
    }
    const u = this.last.uniforms;
    u.tColor!.value = image.texture;
    u.tGlow!.value = glow;
    u.uGlow!.value = glow ? 0.16 : 0;
    u.uExposure!.value = exposure;
    u.uFade!.value = fade;
    this.pass(this.last, null);
  }

  private free(): void {
    this.main?.depthTexture?.dispose();
    this.main?.dispose();
    this.second?.dispose();
    for (const t of [...this.chain, ...this.ups]) t.dispose();
  }

  dispose(): void {
    this.free();
    for (const m of [this.air, this.down, this.up, this.last]) m.dispose();
  }
}
