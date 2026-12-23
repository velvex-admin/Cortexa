/** Map coordinates to places on a world. Twin of backend/cortexa/core/geo.py. */

import { DEG, RAD, V3, cross, dot, len, mul, unit } from "./math";

export interface Shape {
  id: string;
  a: number; // equatorial radius, metres
  b: number; // polar radius
}

export function normal(lat: number, lon: number): V3 {
  const la = lat * RAD;
  const lo = lon * RAD;
  const c = Math.cos(la);
  return [c * Math.cos(lo), c * Math.sin(lo), Math.sin(la)];
}

export function place(s: Shape, lat: number, lon: number, height = 0): V3 {
  const n = normal(lat, lon);
  if (s.id === "earth") {
    const w = Math.sqrt(s.a * s.a * (n[0] * n[0] + n[1] * n[1]) + s.b * s.b * n[2] * n[2]);
    const kx = (s.a * s.a) / w + height;
    return [n[0] * kx, n[1] * kx, n[2] * ((s.b * s.b) / w + height)];
  }
  const r = 1 / Math.sqrt((n[0] * n[0] + n[1] * n[1]) / (s.a * s.a) + (n[2] * n[2]) / (s.b * s.b));
  return mul(n, r + height);
}

/** Latitude, longitude and height of a point given in the world's own axes. */
export function locate(s: Shape, p: V3): { lat: number; lon: number; height: number } {
  const lon = Math.atan2(p[1], p[0]) * DEG;
  const rho = Math.hypot(p[0], p[1]);
  if (s.id !== "earth") {
    const r = len(p);
    const lat = Math.asin(p[2] / (r || 1)) * DEG;
    const n = normal(lat, lon);
    return { lat, lon, height: r - 1 / Math.sqrt((n[0] * n[0] + n[1] * n[1]) / (s.a * s.a) + (n[2] * n[2]) / (s.b * s.b)) };
  }
  const e2 = 1 - (s.b * s.b) / (s.a * s.a);
  let lat = Math.atan2(p[2], rho * (1 - e2));
  let height = 0;
  for (let i = 0; i < 6; i++) {
    const sin = Math.sin(lat);
    const n = s.a / Math.sqrt(1 - e2 * sin * sin);
    height = Math.abs(lat) < 1.4 ? rho / Math.cos(lat) - n : Math.abs(p[2]) / Math.abs(sin) - n * (1 - e2);
    lat = Math.atan2(p[2], rho * (1 - (e2 * n) / (n + height)));
  }
  return { lat: lat * DEG, lon, height };
}

export function eastNorthUp(lat: number, lon: number): { e: V3; n: V3; u: V3 } {
  const la = lat * RAD;
  const lo = lon * RAD;
  return {
    e: [-Math.sin(lo), Math.cos(lo), 0],
    n: [-Math.sin(la) * Math.cos(lo), -Math.sin(la) * Math.sin(lo), Math.cos(la)],
    u: normal(lat, lon),
  };
}

/** The map position a short walk away (metres). */
export function offset(a: number, lat: number, lon: number, east: number, north: number): { lat: number; lon: number } {
  const la = lat * RAD;
  if (Math.abs(lat) > 89) {
    const s = lat > 0 ? 1 : -1;
    const colat = (Math.PI / 2 - Math.abs(la)) * a;
    const lo = lon * RAD;
    const x = colat * Math.cos(lo) - east * Math.sin(lo) - s * north * Math.cos(lo);
    const y = colat * Math.sin(lo) + east * Math.cos(lo) - s * north * Math.sin(lo);
    return { lat: s * (90 - (Math.hypot(x, y) / a) * DEG), lon: Math.atan2(y, x) * DEG };
  }
  return { lat: lat + (north / a) * DEG, lon: ((((lon + (east / (a * Math.cos(la))) * DEG + 180) % 360) + 360) % 360) - 180 };
}

/** East and north distance (metres) from one place to another nearby. */
export function between(s: Shape, from: { lat: number; lon: number }, to: { lat: number; lon: number }): { east: number; north: number } {
  const f = eastNorthUp(from.lat, from.lon);
  const p = place(s, from.lat, from.lon);
  const q = place(s, to.lat, to.lon);
  const d: V3 = [q[0] - p[0], q[1] - p[1], q[2] - p[2]];
  return { east: dot(d, f.e), north: dot(d, f.n) };
}

/** Where a ray first meets the world's reference surface raised by `lift`; null if it misses. */
export function meet(s: Shape, from: V3, dir: V3, lift = 0): V3 | null {
  const a = s.a + lift;
  const b = s.b + lift;
  const k = a / b;
  const o: V3 = [from[0], from[1], from[2] * k];
  const d: V3 = [dir[0], dir[1], dir[2] * k];
  const A = dot(d, d);
  const B = dot(o, d);
  const C = dot(o, o) - a * a;
  const disc = B * B - A * C;
  if (disc < 0) return null;
  const t = (-B - Math.sqrt(disc)) / A;
  if (t <= 0) return null;
  return [from[0] + dir[0] * t, from[1] + dir[1] * t, from[2] + dir[2] * t];
}

/** Is a point inside the world's shape raised by `lift`? The bulge matters: Earth's equator is 21 km further out than its poles. */
export function within(s: Shape, p: V3, lift = 0): boolean {
  const k = (s.a + lift) / (s.b + lift);
  return Math.hypot(p[0], p[1], p[2] * k) < s.a + lift;
}

/** Angle between two places, in radians, and the place a share of the way along. */
export function along(a: { lat: number; lon: number }, b: { lat: number; lon: number }, t: number): { lat: number; lon: number; angle: number } {
  const p = normal(a.lat, a.lon);
  const q = normal(b.lat, b.lon);
  const angle = Math.atan2(len(cross(p, q)), dot(p, q));
  if (angle < 1e-9) return { ...b, angle };
  const s = Math.sin(angle);
  const u = s < 1e-6 ? 1 - t : Math.sin((1 - t) * angle) / s;
  const v = s < 1e-6 ? t : Math.sin(t * angle) / s;
  const m = unit([p[0] * u + q[0] * v, p[1] * u + q[1] * v, p[2] * u + q[2] * v]);
  return { lat: Math.asin(m[2]) * DEG, lon: Math.atan2(m[1], m[0]) * DEG, angle };
}
