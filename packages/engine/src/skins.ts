/** Scanned materials on what is built (D-67): colour, small relief and wear, chosen by the name of the look. */

import * as THREE from "three";

interface About { mean: [number, number, number]; rough: number; metres: number; holes: boolean; grey: boolean }
interface Use { skin: string; /** Strength of the scan's unevenness of colour, of its relief, of dirt. */ color: number; relief: number; dirt: number; metres?: number; rough?: number }

export const LOOKS: Record<string, Use> = {
  white: { skin: "paint", color: 0.55, relief: 0.55, dirt: 0.28 },
  grey: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.35 },
  dark: { skin: "paint", color: 0.6, relief: 0.6, dirt: 0.3 },
  black: { skin: "paint", color: 0.6, relief: 0.6, dirt: 0.3 },
  orange: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.4 },
  red: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.4 },
  blue: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.3 },
  green: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.4 },
  yellow: { skin: "paint", color: 0.7, relief: 0.6, dirt: 0.45 },
  steel: { skin: "steel", color: 1, relief: 1, dirt: 0.25 },
  brushed: { skin: "brushed", color: 0.8, relief: 1, dirt: 0.12 },
  copper: { skin: "steel", color: 1, relief: 1, dirt: 0.3 },
  gold: { skin: "foil", color: 0.3, relief: 1, dirt: 0 },
  foil: { skin: "foil", color: 0.3, relief: 1, dirt: 0 },
  silver: { skin: "foil", color: 0.3, relief: 1, dirt: 0 },
  solar: { skin: "solar", color: 1, relief: 0.5, dirt: 0.06 },
  concrete: { skin: "concrete", color: 1, relief: 1, dirt: 0.4 },
  asphalt: { skin: "asphalt", color: 1, relief: 1, dirt: 0.25 },
  regolith: { skin: "moon-rough", color: 1, relief: 1, dirt: 0 },
  cladding: { skin: "cladding", color: 0.8, relief: 1, dirt: 0.35 },
  plates: { skin: "plates", color: 1, relief: 1, dirt: 0.3 },
  deck: { skin: "deck", color: 1, relief: 1, dirt: 0.3 },
  grating: { skin: "grating", color: 1, relief: 1, dirt: 0 },
  tiles: { skin: "tiles", color: 1, relief: 1, dirt: 0.12 },
  quilt: { skin: "quilt", color: 1, relief: 1, dirt: 0.15 },
  rubber: { skin: "rubber", color: 1, relief: 1, dirt: 0.5 },
  rust: { skin: "rust", color: 1, relief: 1, dirt: 0.2 },
  grass: { skin: "leaf-grass", color: 1, relief: 1, dirt: 0 },
  leaves: { skin: "leaf-grass", color: 1, relief: 1, dirt: 0, metres: 0.8 },
  stones: { skin: "boulder", color: 1, relief: 1, dirt: 0, metres: 1.6 },
  earthworks: { skin: "soil", color: 1, relief: 1, dirt: 0 },
  hazard: { skin: "hazard", color: 1, relief: 0.4, dirt: 0.35 },
};

export class Skins {
  private about: Promise<Record<string, About>> | null = null;
  private maps = new Map<string, Promise<THREE.Texture>>();
  onArrive: () => void = () => {};
  size = 1024;
  /** Dust of the world a thing stands on, and how much of it has settled. */
  readonly dust = { value: new THREE.Vector4(0.4, 0.36, 0.3, 1) };

  /** How much of the light from all around reaches a surface; none while a picture is refined patch by patch. */
  readonly ambient = { value: 1 };

  constructor(private api: string, private noise: THREE.Texture) {}

  /** Ask again after the materials have been downloaded. */
  forget(): void {
    this.about = null;
  }

  list(): Promise<Record<string, About>> {
    this.about ??= fetch(`${this.api}/skins`).then((r) => (r.ok ? (r.json() as Promise<Record<string, About>>) : {})).catch(() => {
      this.about = null;
      return {};
    });
    return this.about;
  }

  bitmap(name: string, which: "c" | "n", size: number): Promise<ImageBitmap> {
    return fetch(`${this.api}/skins/${name}/${which}/${size}`).then((r) => {
      if (!r.ok) throw new Error("no such material");
      return r.blob();
    }).then((b) => createImageBitmap(b, { colorSpaceConversion: "none" }));
  }

  map(name: string, which: "c" | "n", size = this.size): Promise<THREE.Texture> {
    const key = `${name}/${which}/${size}`;
    let t = this.maps.get(key);
    if (!t) {
      t = this.bitmap(name, which, size).then((bitmap) => {
        const m = new THREE.Texture(bitmap as unknown as HTMLImageElement);
        m.colorSpace = which === "c" ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        m.wrapS = m.wrapT = THREE.RepeatWrapping;
        m.flipY = false;
        m.anisotropy = 8;
        m.needsUpdate = true;
        m.onUpdate = () => bitmap.close();
        // Large pictures reach the graphics chip one at a time, between two drawings: all at once they would make the view stop.
        return new Promise<THREE.Texture>((done) => this.waiting.push(() => (done(m), m)));
      });
      t.catch(() => this.maps.delete(key));
      this.maps.set(key, t);
    }
    return t;
  }

  private waiting: (() => THREE.Texture)[] = [];

  /** Hand over one picture. Called once between two drawings; `all` for pictures that nobody watches being made. */
  upload(renderer: THREE.WebGLRenderer, all = false): void {
    do {
      const next = this.waiting.shift();
      if (!next) return;
      renderer.initTexture(next());
    } while (all);
  }

  private pending = new Set<Promise<void>>();

  get busy(): number {
    return this.pending.size;
  }

  /** Resolves when every material asked for so far has its scan, or never will. */
  async settled(): Promise<void> {
    while (this.pending.size) await Promise.all(this.pending);
  }

  /** Give a material its scan, once it is here. Until then, and without it, the plain colour stands. */
  dress(m: THREE.MeshStandardMaterial): Promise<void> {
    const p = this.put(m).finally(() => this.pending.delete(p));
    this.pending.add(p);
    return p;
  }

  /** A copy with settings of its own. A plain clone would lose its scan. */
  copy(m: THREE.Material): THREE.Material {
    const c = m.clone();
    if (c instanceof THREE.MeshStandardMaterial && LOOKS[c.name]) {
      c.map = c.normalMap = c.roughnessMap = null;
      c.userData = { ...c.userData, dressed: false };
      void this.dress(c);
    }
    return c;
  }

  private async put(m: THREE.MeshStandardMaterial): Promise<void> {
    const use = LOOKS[m.name];
    if (!use || m.userData.dressed) return;
    m.userData.dressed = true;
    const about = (await this.list())[use.skin];
    if (!about) {
      m.userData.dressed = false;
      return;
    }
    try {
      const [c, n] = await Promise.all([this.map(use.skin, "c"), this.map(use.skin, "n")]);
      clothe(m, use, about, c, n, this.noise, this.dust, this.ambient);
      this.onArrive();
    } catch {
      m.userData.dressed = false;
    }
  }

  free(): void {
    for (const t of this.maps.values()) void t.then((x) => x.dispose()).catch(() => {});
    this.maps.clear();
  }
}

function clothe(m: THREE.MeshStandardMaterial, use: Use, about: About, c: THREE.Texture, n: THREE.Texture, noise: THREE.Texture, dust: { value: THREE.Vector4 }, ambient: { value: number }): void {
  m.map = c;
  m.normalMap = n;
  m.roughnessMap = n;
  if (about.holes) {
    m.alphaTest = 0.45;
    m.side = THREE.DoubleSide;
  }
  const scale = 1 / (use.metres ?? about.metres);
  const mean = about.grey ? new THREE.Vector3(1, 1, 1).multiplyScalar(1 / about.mean[0]) : new THREE.Vector3(...about.mean.map((x) => 1 / Math.max(x, 0.004)));
  const flat = m.roughness;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, {
      uGrain: { value: noise }, uDust: dust, uAmbient: ambient, uMean: { value: mean }, uUse: { value: new THREE.Vector4(use.color, use.relief, use.dirt, scale) }, uRough: { value: new THREE.Vector2(flat, about.rough) },
    });
    s.vertexShader = s.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vOwn; varying vec3 vOwnUp; uniform vec4 uUse;")
      .replace("#include <uv_vertex>", `#include <uv_vertex>
        vMapUv = uv * uUse.w; vNormalMapUv = vMapUv; vRoughnessMapUv = vMapUv; vOwn = position; vOwnUp = normal;`);
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", `#include <common>
        varying vec3 vOwn; varying vec3 vOwnUp; uniform vec4 uUse; uniform vec3 uMean; uniform vec2 uRough; uniform sampler2D uGrain; uniform vec4 uDust; uniform float uAmbient;`)
      .replace("#include <lights_fragment_maps>", "#include <lights_fragment_maps>\niblIrradiance *= uAmbient;")
      .replace("#include <map_fragment>", `
        vec4 scan = texture2D(map, vMapUv);
        ${about.holes ? "diffuseColor.a = scan.g; scan.rgb = scan.rrr;" : ""}
        // the same patch must not be seen again and again: a second, larger and turned copy breaks it up
        vec3 other = texture2D(map, vMapUv.yx * 0.23 + 0.37).rgb;
        ${about.holes ? "other = other.rrr;" : ""}
        vec3 ratio = scan.rgb * uMean * mix(vec3(1.0), other * uMean, 0.35);
        diffuseColor.rgb *= mix(vec3(1.0), clamp(ratio, 0.0, 3.0), uUse.x);
        // weather: streaks that run down walls, blotches, and dust where it can settle
        float wall = 1.0 - abs(normalize(vOwnUp).y);
        float along = dot(vOwn, normalize(vec3(vOwnUp.z, 0.0, -vOwnUp.x) + 1e-5));
        float streak = texture2D(uGrain, vec2(along * 0.21, vOwn.y * 0.012)).r;
        float blot = texture2D(uGrain, vOwn.xz * 0.045 + vOwn.y * 0.031).r * 0.6 + texture2D(uGrain, vOwn.xy * 0.19 + vOwn.z * 0.13).r * 0.4;
        float grime = uUse.z * (0.55 * smoothstep(0.35, 0.85, streak) * wall + 0.9 * smoothstep(0.42, 0.85, blot));
        diffuseColor.rgb *= 1.0 - grime * vec3(0.55, 0.6, 0.68);
        float low = exp(-max(0.0, vOwn.y) * 0.9) * (0.35 + 0.65 * wall) + 0.35 * (1.0 - wall) * step(0.2, normalize(vOwnUp).y);
        float settled = uDust.w * uUse.z * clamp(low * (0.4 + 1.1 * blot), 0.0, 1.0);
        diffuseColor.rgb = mix(diffuseColor.rgb, uDust.rgb, settled);`)
      .replace("#include <roughnessmap_fragment>", `
        float roughnessFactor = clamp(uRough.x * mix(1.0, texture2D(roughnessMap, vRoughnessMapUv).b / uRough.y, 0.85) + grime * 0.3 + settled * 0.5, 0.06, 1.0);`)
      .replace("#include <metalnessmap_fragment>", "float metalnessFactor = metalness * (1.0 - settled) * (1.0 - 0.4 * grime);")
      .replace("#include <normal_fragment_maps>", `
        vec2 lean = (texture2D(normalMap, vNormalMapUv).xy * 2.0 - 1.0) * uUse.y;
        normal = normalize(tbn * vec3(lean.x, -lean.y, sqrt(max(0.02, 1.0 - dot(lean, lean)))));`);
  };
  m.customProgramCacheKey = () => `skin${about.holes ? "-holes" : ""}`;
  m.needsUpdate = true;
}

/** Older and imported models carry no surface coordinates: project them from whichever side they face. */
export function unroll(g: THREE.BufferGeometry): void {
  if (g.hasAttribute("uv") || !g.hasAttribute("normal")) return;
  const p = g.getAttribute("position");
  const n = g.getAttribute("normal");
  const out = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const x = Math.abs(n.getX(i));
    const y = Math.abs(n.getY(i));
    const z = Math.abs(n.getZ(i));
    const top = y >= x && y >= z;
    out[i * 2] = top || z >= x ? p.getX(i) : p.getZ(i);
    out[i * 2 + 1] = top ? p.getZ(i) : p.getY(i);
  }
  g.setAttribute("uv", new THREE.BufferAttribute(out, 2));
}
