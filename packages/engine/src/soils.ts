/** What the ground of each world is made of when seen from close by. The scans are real; that they lie here is drawn (D-67). */

import { lerp, smooth } from "./math";
import * as THREE from "three";
import type { Skins } from "./skins";

export interface Soil {
  /** Six scans: the usual ground, its second face, loose or bright ground, bare rock, snow or dust; then two seen from the air. */
  layers: [string, string, string, string, string, string, string];
  /** How strongly the small relief shows. */
  relief: number;
  /** How far the scan's own colour may pull the satellite picture. */
  own: number;
}

const BARE: Soil = { layers: ["moon-fine", "moon-rough", "moon-dust", "boulder", "moon-macro", "moon-macro", "moon-rough"], relief: 0.4, own: 0 };
const ICY: Soil = { layers: ["snow", "moon-rough", "snow", "boulder", "snow", "aerial-snow", "aerial-stones"], relief: 0.5, own: 0 };

export const SOILS: Record<string, Soil> = {
  earth: { layers: ["leaf-grass", "dry-grass", "sand", "cliff", "snow", "aerial-grass", "aerial-rocks"], relief: 1, own: 0.45 },
  mars: { layers: ["red-sand", "red-stones", "gravel-sand", "cliff", "moon-dust", "aerial-sand", "aerial-stones"], relief: 0.6, own: 0.12 },
  venus: { layers: ["red-stones", "gravel-sand", "red-sand", "cliff", "moon-dust", "aerial-stones", "aerial-rocks"], relief: 1, own: 0.1 },
  titan: { layers: ["gravel-sand", "red-stones", "sand", "boulder", "snow", "aerial-sand", "aerial-stones"], relief: 0.9, own: 0.1 },
};
export const soilOf = (id: string, icy: boolean): Soil => SOILS[id] ?? (icy ? ICY : BARE);

/**
 * How worlds without measured heights are drawn between their sharpest map and the ground at one's feet:
 * how many ridged cracks, how many craters, unevenness, and how much relief is read from the light and dark of the picture.
 */
export const FACES: Record<string, [number, number, number, number]> = {
  mercury: [0, 0.75, 0.25, 0.35], io: [0, 0.03, 0.6, 0.3], europa: [0.8, 0.02, 0.6, 0.45], ganymede: [0.5, 0.4, 0.8, 0.45], callisto: [0, 0.85, 0.25, 0.4],
  mimas: [0, 0.85, 0.3, 0.45], enceladus: [0.42, 0.12, 0.6, 0.5], tethys: [0, 0.8, 0.3, 0.45], dione: [0.1, 0.75, 0.3, 0.45], rhea: [0, 0.85, 0.3, 0.45], iapetus: [0, 0.8, 0.3, 0.3],
  triton: [0.22, 0.05, 0.7, 0.35], pluto: [0.05, 0.22, 0.55, 0.12], charon: [0.12, 0.5, 0.35, 0.25], phobos: [0, 0.75, 0.5, 0.3], deimos: [0, 0.35, 0.4, 0.3],
};

/** Worlds mapped in black and white: colour of dark ground, of bright ground, the brightnesses these stand for, and how much is laid on. After colour photographs of the whole globe. */
export const TINGES: Record<string, { dark: [number, number, number]; pale: [number, number, number]; from: number; to: number; share: number }> = {
  europa: { dark: [0.70, 0.55, 0.42], pale: [0.90, 0.92, 0.94], from: 0.08, to: 0.27, share: 1 },
  ganymede: { dark: [0.45, 0.38, 0.30], pale: [0.86, 0.84, 0.80], from: 0.04, to: 0.36, share: 0.9 },
  callisto: { dark: [0.36, 0.30, 0.23], pale: [0.80, 0.77, 0.72], from: 0.03, to: 0.40, share: 0.9 },
  pluto: { dark: [0.52, 0.35, 0.25], pale: [0.92, 0.86, 0.77], from: 0.08, to: 0.50, share: 0.9 },
  charon: { dark: [0.50, 0.41, 0.35], pale: [0.75, 0.74, 0.73], from: 0.06, to: 0.35, share: 0.8 },
  iapetus: { dark: [0.42, 0.28, 0.18], pale: [0.90, 0.88, 0.83], from: 0.02, to: 0.25, share: 0.9 },
  rhea: { dark: [0.76, 0.73, 0.68], pale: [0.92, 0.91, 0.90], from: 0.1, to: 0.5, share: 0.7 },
  dione: { dark: [0.76, 0.73, 0.68], pale: [0.92, 0.92, 0.92], from: 0.1, to: 0.5, share: 0.7 },
  tethys: { dark: [0.80, 0.78, 0.72], pale: [0.93, 0.93, 0.93], from: 0.1, to: 0.5, share: 0.7 },
  mimas: { dark: [0.78, 0.77, 0.75], pale: [0.92, 0.92, 0.92], from: 0.1, to: 0.5, share: 0.6 },
  enceladus: { dark: [0.70, 0.79, 0.86], pale: [0.95, 0.96, 0.97], from: 0.15, to: 0.6, share: 0.8 },
};

/** The colour a black-and-white map stands for close by. The ground's shader does the same (GROUND_FRAG). */
export function tinged(id: string, c: [number, number, number]): [number, number, number] {
  const t = TINGES[id];
  if (!t) return c;
  const m = lerp(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], t.to, 0.45);
  const s = smooth(t.from, t.to, m);
  const k = t.dark.map((d, i) => lerp(d ** 2.2, t.pale[i]! ** 2.2, s)) as [number, number, number];
  const b = m / (0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]);
  return [k[0] * b, k[1] * b, k[2] * b];
}

export interface SoilMaps { map: THREE.DataArrayTexture; mean: THREE.Vector4[] }

const LIGHT = Float32Array.from({ length: 256 }, (_, i) => (i / 255 <= 0.04045 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4));

/**
 * All scans of one world in one stack of pictures: lean in red and green, brightness in blue and warmth in alpha, the last
 * two relative to the scan's mean. One reading then gives everything, which matters on modest graphics.
 */
export async function stack(skins: Skins, names: string[], size: number, sharp: number): Promise<SoilMaps> {
  const about = await skins.list();
  if (names.some((n) => !about[n])) throw new Error("materials are missing");
  const g = new OffscreenCanvas(size, size).getContext("2d", { willReadFrequently: true, alpha: false })!;
  const pixels = (b: ImageBitmap): Uint8ClampedArray => {
    g.drawImage(b, 0, 0, size, size);
    b.close();
    return g.getImageData(0, 0, size, size).data;
  };
  const all = new Uint8Array(size * size * 4 * names.length);
  const done = new Map<string, number>();
  await Promise.all(names.map(async (name, i) => {
    const from = done.get(name);
    done.set(name, from ?? i);
    if (from !== undefined) return;
    const [cb, nb] = await Promise.all([skins.bitmap(name, "c", size), skins.bitmap(name, "n", size)]);
    const c = pixels(cb);
    const n = pixels(nb);
    const [mr, mg, mb] = about[name]!.mean.map((x) => Math.max(0.004, x)) as [number, number, number];
    const mean = mr * 0.2126 + mg * 0.7152 + mb * 0.0722;
    let o = i * size * size * 4;
    for (let k = 0; k < c.length; k += 4, o += 4) {
      const r = LIGHT[c[k]!]!;
      const b = LIGHT[c[k + 2]!]!;
      const l = (r * 0.2126 + LIGHT[c[k + 1]!]! * 0.7152 + b * 0.0722) / mean;
      all[o] = n[k]!;
      all[o + 1] = n[k + 1]!;
      all[o + 2] = Math.min(255, Math.sqrt(l / 4) * 255);
      all[o + 3] = Math.min(255, Math.max(0, 127.5 + (127.5 * (r / mr - b / mb)) / (2 * Math.max(l, 0.05))));
    }
  }));
  const layer = size * size * 4;
  names.forEach((name, i) => {
    const from = done.get(name)!;
    if (from !== i) all.copyWithin(i * layer, from * layer, (from + 1) * layer);
  });
  const map = new THREE.DataArrayTexture(all, size, size, names.length);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.magFilter = THREE.LinearFilter;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.anisotropy = sharp;
  map.needsUpdate = true;
  return { map, mean: names.map((n) => new THREE.Vector4(...about[n]!.mean, 1 / about[n]!.metres)) };
}
