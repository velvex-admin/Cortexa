/** The passes after the scene: air and clouds, glow around bright things, and the final tones. */

import * as THREE from "three";
import { AIR_FRAG, CREASE_FRAG, CREASE_MIX_FRAG, DOWN_FRAG, GATHER_FRAG, FINISH_FRAG, SCREEN_VERT, UP_FRAG } from "./shaders";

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
  clouds: number; // steps through nearby clouds, 0 for a flat sheet
  crease: boolean; // soft shadow in corners while moving
  passes: number; // how often a still picture is drawn again to refine it
  pixels: number; // most device pixels per page pixel
}

export const QUALITIES: Record<Quality["id"], Quality> = {
  low: { id: "low", samples: 0, steps: 7, glow: 3, detail: 520, quads: 24, tiles: 260, shadow: 1024, clouds: 0, crease: false, passes: 20, pixels: 1 },
  medium: { id: "medium", samples: 2, steps: 10, glow: 5, detail: 410, quads: 32, tiles: 380, shadow: 2048, clouds: 9, crease: true, passes: 48, pixels: 1.25 },
  high: { id: "high", samples: 4, steps: 18, glow: 6, detail: 300, quads: 64, tiles: 620, shadow: 4096, clouds: 18, crease: true, passes: 80, pixels: 2 },
};

/** The most careful pictures, for the cinematic camera only. */
export const CINEMA: Omit<Quality, "id"> = { samples: 0, steps: 30, glow: 6, detail: 230, quads: 64, tiles: 800, shadow: 4096, clouds: 28, crease: false, passes: 200, pixels: 3 };

export class Finish {
  /** Without the extras, for when the computer cannot keep up. */
  light = false;
  private third!: THREE.WebGLRenderTarget;
  private gathered: THREE.WebGLRenderTarget[] = [];
  private crease: THREE.ShaderMaterial;
  private creased: THREE.ShaderMaterial;
  private gather: THREE.ShaderMaterial;
  private half!: THREE.WebGLRenderTarget;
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
      tColor: { value: null }, tDepth: { value: null }, uNearFar: { value: new THREE.Vector3(NEAR, FAR, reversed ? 1 : 0) }, uTan: { value: new THREE.Vector2() },
      uView: { value: new THREE.Matrix3() }, uEyeKm: v3(), uStretch: { value: 1 }, uRadius: { value: 1 }, uTop: { value: 1 }, uSun: v3(), uOpen: v3(), uRay: v3(), uDust: v3(),
      uDustLoss: v3(), uOzone: v3(), uScale: v3(), uPower: { value: 1 }, uClouds: { value: null }, uCloudKm: { value: 7 }, uHasClouds: { value: 0 }, uNoise: { value: noise }, uPixel: { value: 0.001 }, uSeed: { value: 0 }, uDeep: { value: 0 },
    }, { STEPS: quality.steps });
    this.down = make(DOWN_FRAG, { tColor: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
    this.up = make(UP_FRAG, { tColor: { value: null }, tMore: { value: null }, uTexel: { value: new THREE.Vector2() }, uSpread: { value: 0.75 } });
    this.last = make(FINISH_FRAG, { tColor: { value: null }, tGlow: { value: null }, uGlow: { value: 0 }, uExposure: { value: 1 }, uFade: { value: 1 } });
    this.crease = make(CREASE_FRAG, { tDepth: { value: null }, uNearFar: this.air.uniforms.uNearFar!, uTan: this.air.uniforms.uTan!, uTexel: { value: new THREE.Vector2() }, uFocal: { value: 1 }, uSeed: this.air.uniforms.uSeed! });
    this.creased = make(CREASE_MIX_FRAG, { tColor: { value: null }, tCrease: { value: null }, uTexel: { value: new THREE.Vector2() } });
    this.gather = make(GATHER_FRAG, { tColor: { value: null }, tMore: { value: null }, uShare: { value: 1 } });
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
    if (this.quality.crease) {
      this.half = new THREE.WebGLRenderTarget(Math.max(2, w >> 1), Math.max(2, h >> 1), { ...options, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
      this.third = new THREE.WebGLRenderTarget(w, h, { ...options, depthBuffer: false });
    }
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

  /** Two buffers with room for many passes; made the first time a picture is refined. */
  private store(): void {
    if (this.gathered.length) return;
    const gl = this.renderer.extensions;
    const type = gl.has("EXT_color_buffer_float") && gl.has("OES_texture_float_linear") ? THREE.FloatType : THREE.HalfFloatType;
    for (let i = 0; i < 2; i++)
      this.gathered.push(new THREE.WebGLRenderTarget(this.main.width, this.main.height, { type, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false }));
  }

  /** `gather`: this is pass number `n` of a picture that is being refined; `show` puts the average so far on the screen. */
  draw(scene: THREE.Scene, camera: THREE.Camera, air: boolean, exposure: number, fade: number, focal = 600, gather: { n: number; show: boolean } | null = null): void {
    const r = this.renderer;
    r.setRenderTarget(this.main);
    r.clear();
    r.render(scene, camera);
    let image = this.main;
    if (this.quality.crease && !this.light && !gather) {
      const c = this.crease.uniforms;
      c.tDepth!.value = this.main.depthTexture;
      c.uTexel!.value.set(1 / this.main.width, 1 / this.main.height);
      c.uFocal!.value = focal;
      this.pass(this.crease, this.half);
      const m = this.creased.uniforms;
      m.tColor!.value = this.main.texture;
      m.tCrease!.value = this.half.texture;
      m.uTexel!.value.set(1 / this.half.width, 1 / this.half.height);
      this.pass(this.creased, this.third);
      image = this.third;
    }
    if (air) {
      this.air.uniforms.tColor!.value = image.texture;
      this.air.uniforms.tDepth!.value = this.main.depthTexture;
      this.pass(this.air, this.second);
      image = this.second;
    }
    if (gather) {
      this.store();
      const [old, next] = this.gathered as [THREE.WebGLRenderTarget, THREE.WebGLRenderTarget];
      const u = this.gather.uniforms;
      u.tColor!.value = image.texture;
      u.tMore!.value = old.texture;
      u.uShare!.value = 1 / (gather.n + 1);
      this.pass(this.gather, next);
      this.gathered = [next, old];
      image = next;
      if (!gather.show) return;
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
    this.third?.dispose();
    this.half?.dispose();
    for (const t of this.gathered) t.dispose();
    this.gathered = [];
    for (const t of [...this.chain, ...this.ups]) t.dispose();
  }

  dispose(): void {
    this.free();
    for (const m of [this.air, this.crease, this.creased, this.gather, this.down, this.up, this.last]) m.dispose();
  }
}
