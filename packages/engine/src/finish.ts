/** The passes after the scene: air and clouds, glow around bright things, and the final tones. */

import * as THREE from "three";
import { AIR_FRAG, CREASE_FRAG, CREASE_MIX_FRAG, DOWN_FRAG, GATHER_FRAG, FINISH_FRAG, SCREEN_VERT, UP_FRAG } from "./shaders";

export const NEAR = 0.1;
export const FAR = 1e14;

export interface Quality {
  id: "low" | "medium" | "high" | "full";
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
  low: { id: "low", samples: 0, steps: 7, glow: 3, detail: 640, quads: 24, tiles: 260, shadow: 1024, clouds: 0, crease: false, passes: 20, pixels: 1 },
  medium: { id: "medium", samples: 2, steps: 10, glow: 5, detail: 510, quads: 32, tiles: 380, shadow: 2048, clouds: 9, crease: true, passes: 48, pixels: 1.25 },
  high: { id: "high", samples: 4, steps: 18, glow: 6, detail: 370, quads: 64, tiles: 620, shadow: 4096, clouds: 18, crease: true, passes: 80, pixels: 2 },
  // for a computer with a strong graphics card: nothing is saved (D-94)
  full: { id: "full", samples: 8, steps: 30, glow: 7, detail: 200, quads: 64, tiles: 2600, shadow: 8192, clouds: 32, crease: true, passes: 160, pixels: 3 },
};

/** How long each takes for the same number of points, against the balanced one. Measured on the pad at Kennedy Space Center, without a graphics chip. */
const COSTS: Record<Quality["id"], number> = { low: 0.4, medium: 1, high: 1.05, full: 1.45 };
/** The longest that a whole picture may take (ms) for a level to be chosen: the better ones only where much is left for busier views. */
const MAY: [Quality["id"], number][] = [["full", 9], ["high", 9], ["medium", 60]];

/** The best level for a computer that took `ms` for a picture at the level `now`, on a screen with `dpr` points for each point of a page. */
export function affords(ms: number, now: Quality["id"], dpr: number): Quality["id"] {
  const cost = (q: Quality["id"]): number => COSTS[q] * Math.min(QUALITIES[q].pixels, dpr) ** 2;
  return MAY.find(([q, most]) => (ms * cost(q)) / cost(now) <= most)?.[0] ?? "low";
}

/** The most careful pictures, for the cinematic camera only. */
export const CINEMA: Omit<Quality, "id"> = { samples: 0, steps: 30, glow: 6, detail: 250, quads: 64, tiles: 800, shadow: 4096, clouds: 28, crease: false, passes: 200, pixels: 3 };

interface Buffers {
  main: THREE.WebGLRenderTarget;
  second: THREE.WebGLRenderTarget;
  third: THREE.WebGLRenderTarget | null;
  half: THREE.WebGLRenderTarget | null;
  chain: THREE.WebGLRenderTarget[];
  ups: THREE.WebGLRenderTarget[];
}

export class Finish {
  /** Corner shadows while moving; dropped when the computer cannot keep up. */
  extras = true;
  /** One set of buffers for what moves, at whatever sharpness the computer manages, and one for what rests, always in full.
      Both stay, so that stopping and starting again never waits for new ones. */
  private moving: Buffers | null = null;
  private still: Buffers | null = null;
  private now!: Buffers;
  private wide = 4;
  private high = 4;
  ratio = 1;
  private gathered: THREE.WebGLRenderTarget[] = [];
  private crease: THREE.ShaderMaterial;
  private creased: THREE.ShaderMaterial;
  private gather: THREE.ShaderMaterial;
  readonly air: THREE.ShaderMaterial;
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
    this.last = make(FINISH_FRAG, { tColor: { value: null }, tGlow: { value: null }, uGlow: { value: 0 }, uExposure: { value: 1 }, uFade: { value: 1 }, uTexel: { value: new THREE.Vector2() }, uCrisp: { value: 0 } });
    this.crease = make(CREASE_FRAG, { tDepth: { value: null }, uNearFar: this.air.uniforms.uNearFar!, uTan: this.air.uniforms.uTan!, uTexel: { value: new THREE.Vector2() }, uFocal: { value: 1 }, uSeed: this.air.uniforms.uSeed! });
    this.creased = make(CREASE_MIX_FRAG, { tColor: { value: null }, tCrease: { value: null }, uTexel: { value: new THREE.Vector2() } });
    this.gather = make(GATHER_FRAG, { tColor: { value: null }, tMore: { value: null }, uShare: { value: 1 } });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.quad = new THREE.Mesh(g, this.last);
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
  }

  /** The size of the picture on the screen. */
  size(w: number, h: number): void {
    if (w === this.wide && h === this.high) return;
    this.wide = w;
    this.high = h;
    this.free();
  }

  /** Sharpness of what moves. */
  sharp(ratio: number): void {
    if (ratio === this.ratio) return;
    this.ratio = ratio;
    if (this.moving) drop(this.moving);
    this.moving = null;
  }

  private buffers(w: number, h: number, extras: boolean, samples = this.quality.samples): Buffers {
    const options = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false };
    const depthTexture = new THREE.DepthTexture(w, h, THREE.FloatType);
    depthTexture.format = THREE.DepthFormat;
    const plain = { ...options, depthBuffer: false };
    const chain: THREE.WebGLRenderTarget[] = [];
    const ups: THREE.WebGLRenderTarget[] = [];
    for (let i = 1; i <= this.quality.glow; i++) {
      const s = (v: number): number => Math.max(2, Math.round(v / 2 ** i));
      chain.push(new THREE.WebGLRenderTarget(s(w), s(h), plain));
      ups.push(new THREE.WebGLRenderTarget(s(w), s(h), plain));
    }
    return {
      main: new THREE.WebGLRenderTarget(w, h, { ...options, depthTexture, samples }), second: new THREE.WebGLRenderTarget(w, h, plain),
      half: extras ? new THREE.WebGLRenderTarget(Math.max(2, w >> 1), Math.max(2, h >> 1), { ...plain, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }) : null,
      third: extras ? new THREE.WebGLRenderTarget(w, h, plain) : null, chain, ups,
    };
  }

  /** Choose the buffers of this picture. */
  private choose(rests: boolean): Buffers {
    if (rests) return (this.still ??= this.buffers(this.wide, this.high, false));
    const s = (v: number): number => Math.max(2, Math.floor(v * this.ratio));
    return (this.moving ??= this.buffers(s(this.wide), s(this.high), this.quality.crease, this.ratio < 0.8 ? 0 : this.quality.samples));
  }

  /** What the world is drawn onto while it moves. */
  get canvas(): THREE.WebGLRenderTarget {
    return this.choose(false).main;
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
      this.gathered.push(new THREE.WebGLRenderTarget(this.now.main.width, this.now.main.height, { type, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false }));
  }

  /** `rests`: nothing moves, so the picture is drawn in full. `gather`: this is pass number `n` of a picture that is being refined; `show` puts the average so far on the screen. */
  draw(scene: THREE.Scene, camera: THREE.Camera, air: boolean, exposure: number, fade: number, focal = 600, rests = false, gather: { n: number; show: boolean } | null = null): void {
    const r = this.renderer;
    const b = (this.now = this.choose(rests || gather !== null));
    const { main } = b;
    r.setRenderTarget(main);
    r.clear();
    r.render(scene, camera);
    let image = main;
    if (b.half && b.third && this.extras) {
      const c = this.crease.uniforms;
      c.tDepth!.value = main.depthTexture;
      c.uTexel!.value.set(1 / main.width, 1 / main.height);
      c.uFocal!.value = (focal * main.width) / this.wide;
      this.pass(this.crease, b.half);
      const m = this.creased.uniforms;
      m.tColor!.value = main.texture;
      m.tCrease!.value = b.half.texture;
      m.uTexel!.value.set(1 / b.half.width, 1 / b.half.height);
      this.pass(this.creased, b.third);
      image = b.third;
    }
    if (air) {
      this.air.uniforms.tColor!.value = image.texture;
      this.air.uniforms.tDepth!.value = main.depthTexture;
      this.pass(this.air, b.second);
      image = b.second;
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
    if (b.chain.length) {
      let from = image;
      b.chain.forEach((t, i) => {
        const u = this.down.uniforms;
        u.tColor!.value = from.texture;
        u.uTexel!.value.set(1 / from.width, 1 / from.height);
        u.uFirst!.value = i === 0 ? 1.05 / exposure : 0;
        this.pass(this.down, t);
        from = t;
      });
      let more = b.chain.at(-1)!;
      for (let i = b.chain.length - 2; i >= 0; i--) {
        const u = this.up.uniforms;
        u.tColor!.value = b.chain[i]!.texture;
        u.tMore!.value = more.texture;
        u.uTexel!.value.set(1 / more.width, 1 / more.height);
        this.pass(this.up, b.ups[i]!);
        more = b.ups[i]!;
      }
      glow = more.texture;
    }
    const u = this.last.uniforms;
    u.tColor!.value = image.texture;
    u.tGlow!.value = glow;
    u.uGlow!.value = glow ? 0.16 : 0;
    u.uExposure!.value = exposure;
    u.uFade!.value = fade;
    u.uTexel!.value.set(1 / image.width, 1 / image.height);
    u.uCrisp!.value = image.width < this.wide ? Math.min(0.9, 1.6 * (1 - image.width / this.wide) + 0.25) : 0;
    this.pass(this.last, null);
  }

  private free(): void {
    if (this.moving) drop(this.moving);
    if (this.still) drop(this.still);
    this.moving = this.still = null;
    for (const t of this.gathered) t.dispose();
    this.gathered = [];
  }

  dispose(): void {
    this.free();
    for (const m of [this.air, this.crease, this.creased, this.gather, this.down, this.up, this.last]) m.dispose();
  }
}

function drop(b: Buffers): void {
  b.main.depthTexture?.dispose();
  for (const t of [b.main, b.second, b.half, b.third, ...b.chain, ...b.ups]) t?.dispose();
}
