/** Double-precision helpers. Everything astronomical stays in 64-bit numbers until the last step (D-13). */

export type V3 = [number, number, number];
export type Q4 = [number, number, number, number]; // x, y, z, w

export const RAD = Math.PI / 180;
export const DEG = 180 / Math.PI;
export const AU = 1.495978707e11;

export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a: V3, b: V3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a: V3): number => Math.hypot(a[0], a[1], a[2]);
export const unit = (a: V3): V3 => mul(a, 1 / (len(a) || 1));
export const mix = (a: V3, b: V3, t: number): V3 => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
export const smooth = (a: number, b: number, x: number): number => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
export const wrap180 = (d: number): number => ((((d + 180) % 360) + 360) % 360) - 180;

export function rotate(q: Q4, v: V3): V3 {
  const [x, y, z, w] = q;
  const tx = 2 * (y * v[2] - z * v[1]);
  const ty = 2 * (z * v[0] - x * v[2]);
  const tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
}

export const conj = (q: Q4): Q4 => [-q[0], -q[1], -q[2], q[3]];

export function qmul(a: Q4, b: Q4): Q4 {
  return [
    a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
    a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
    a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
  ];
}

export function slerp(a: Q4, b: Q4, t: number): Q4 {
  let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  const s = c < 0 ? -1 : 1;
  c *= s;
  let u = 1 - t;
  let v = t;
  if (c < 0.9999999) {
    const angle = Math.acos(Math.min(1, c));
    const n = Math.sin(angle);
    u = Math.sin(u * angle) / n;
    v = Math.sin(v * angle) / n;
  }
  v *= s;
  const q: Q4 = [a[0] * u + b[0] * v, a[1] * u + b[1] * v, a[2] * u + b[2] * v, a[3] * u + b[3] * v];
  const l = Math.hypot(...q);
  return [q[0] / l, q[1] / l, q[2] / l, q[3] / l];
}

/** Quaternion whose columns are three perpendicular unit vectors. */
export function basis(x: V3, y: V3, z: V3): Q4 {
  const [m00, m10, m20] = x;
  const [m01, m11, m21] = y;
  const [m02, m12, m22] = z;
  const t = m00 + m11 + m22;
  if (t > 0) {
    const s = 0.5 / Math.sqrt(t + 1);
    return [(m21 - m12) * s, (m02 - m20) * s, (m10 - m01) * s, 0.25 / s];
  }
  if (m00 > m11 && m00 > m22) {
    const s = 2 * Math.sqrt(1 + m00 - m11 - m22);
    return [0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s];
  }
  if (m11 > m22) {
    const s = 2 * Math.sqrt(1 + m11 - m00 - m22);
    return [(m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s];
  }
  const s = 2 * Math.sqrt(1 + m22 - m00 - m11);
  return [(m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s];
}

/** Cubic Hermite between two sampled states. */
export function hermite(p0: V3, v0: V3, p1: V3, v1: V3, h: number, t: number): V3 {
  const t2 = t * t;
  const t3 = t2 * t;
  const a = 2 * t3 - 3 * t2 + 1;
  const b = (t3 - 2 * t2 + t) * h;
  const c = -2 * t3 + 3 * t2;
  const d = (t3 - t2) * h;
  return [
    a * p0[0] + b * v0[0] + c * p1[0] + d * v1[0],
    a * p0[1] + b * v0[1] + c * p1[1] + d * v1[1],
    a * p0[2] + b * v0[2] + c * p1[2] + d * v1[2],
  ];
}

/** Outward direction of a point, near enough to "up" for drawing. */
export const normal3 = (p: V3): V3 => unit(p);

/** The smooth curve through known points: from `a` to `b`, with the points before and after them. */
export const bend = (before: V3, a: V3, b: V3, after: V3, t: number): V3 => hermite(a, mul(sub(b, before), 0.5), b, mul(sub(after, a), 0.5), 1, t);

/** The point `j` of a path; one step beyond an open end is carried on as the path was going. */
function beyond(p: V3[], j: number, loop: boolean): V3 {
  const n = p.length;
  if (loop) return p[((j % n) + n) % n]!;
  if (j >= 0 && j < n) return p[j]!;
  const [a, b, c] = j < 0 ? [p[0]!, p[1]!, p[Math.min(2, n - 1)]!] : [p[n - 1]!, p[n - 2]!, p[Math.max(0, n - 3)]!];
  return n < 3 ? sub(mul(a, 2), b) : add(sub(mul(a, 3), mul(b, 3)), c);
}

/** Where a path is between its points `i` and `i + 1`: a straight line there would cut the corner by kilometres. */
export const between = (p: V3[], i: number, t: number, loop = false): V3 => bend(beyond(p, i - 1, loop), beyond(p, i, loop), beyond(p, i + 1, loop), beyond(p, i + 2, loop), t);

/** The same path with `times` as many points, so that it is drawn round. */
export function finer(p: V3[], times: number, loop = false): V3[] {
  if (p.length < 3) return p;
  const out: V3[] = [];
  for (let i = 0; i < (loop ? p.length : p.length - 1); i++) for (let k = 0; k < times; k++) out.push(k ? between(p, i, k / times, loop) : p[i]!);
  if (!loop) out.push(p.at(-1)!);
  return out;
}
