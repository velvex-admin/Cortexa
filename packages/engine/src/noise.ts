import * as THREE from "three";

/** A repeating noise picture: value in red, its slope in green and blue. Made once at start. */
export function makeNoise(size = 256): THREE.DataTexture {
  let seed = 7;
  const random = (): number => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const value = new Float32Array(size * size);
  let total = 0;
  for (const [cells, weight] of [[8, 1], [16, 0.6], [32, 0.4], [64, 0.28], [128, 0.2]] as const) {
    const g = Array.from({ length: cells * cells }, random);
    total += weight;
    for (let y = 0; y < size; y++)
      for (let x = 0; x < size; x++) {
        const fx = (x / size) * cells;
        const fy = (y / size) * cells;
        const i = Math.floor(fx);
        const j = Math.floor(fy);
        const s = (fx - i) ** 2 * (3 - 2 * (fx - i));
        const t = (fy - j) ** 2 * (3 - 2 * (fy - j));
        const at = (a: number, b: number): number => g[((b % cells) * cells) + (a % cells)]!;
        value[y * size + x]! += weight * ((at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t);
      }
  }
  const out = new Uint8Array(size * size * 4);
  let low = 9;
  let high = -9;
  for (const v of value) {
    low = Math.min(low, v / total);
    high = Math.max(high, v / total);
  }
  const at = (x: number, y: number): number => (value[((y + size) % size) * size + ((x + size) % size)]! / total - low) / (high - low);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const o = (y * size + x) * 4;
      out[o] = 255 * at(x, y);
      out[o + 1] = Math.max(0, Math.min(255, 128 + 900 * (at(x + 1, y) - at(x - 1, y))));
      out[o + 2] = Math.max(0, Math.min(255, 128 + 900 * (at(x, y + 1) - at(x, y - 1))));
      out[o + 3] = 255;
    }
  const t = new THREE.DataTexture(out, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}
