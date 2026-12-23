/** What the ground of each world is made of when seen from close by. The scans are real; that they lie here is drawn (D-67). */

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
