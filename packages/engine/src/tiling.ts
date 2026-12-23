/** The one tile scheme (D-54). Twin of backend/cortexa/data/tiling.py. */

import { RAD } from "./math";

const NARROW = 0.71;
const memo = new Map<number, number>();

/** How many times a tile's longitude halving was skipped on the way down to it. */
export function reduction(z: number, y: number): number {
  const key = 2 ** z + y;
  const known = memo.get(key);
  if (known !== undefined) return known;
  let k = 0;
  for (let i = 0; i < z; i++) {
    const row = Math.floor(y / 2 ** (z - i));
    const lat = 90 - ((row + 0.5) * 180) / 2 ** i;
    if (Math.cos(lat * RAD) * 2 ** k < NARROW) k++;
  }
  memo.set(key, k);
  return k;
}

export const columns = (z: number, y: number): number => 2 ** (z + 1 - reduction(z, y));

export interface Box {
  north: number;
  west: number;
  tall: number;
  wide: number;
}

export function box(z: number, x: number, y: number): Box {
  const tall = 180 / 2 ** z;
  const wide = tall * 2 ** reduction(z, y);
  return { north: 90 - y * tall, west: -180 + x * wide, tall, wide };
}

export function kids(z: number, x: number, y: number): [number, number, number][] {
  const same = reduction(z, y) === reduction(z + 1, 2 * y);
  const out: [number, number, number][] = [];
  for (const row of [2 * y, 2 * y + 1]) {
    if (same) out.push([z + 1, 2 * x, row], [z + 1, 2 * x + 1, row]);
    else out.push([z + 1, x, row]);
  }
  return out;
}
