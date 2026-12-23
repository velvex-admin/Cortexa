import { describe, expect, it } from "vitest";
import { Window } from "./ephemeris";
import { along, between, locate, meet, offset, place, within } from "./geo";
import { Q4, V3, basis, conj, len, qmul, rotate, slerp, sub } from "./math";
import { box, columns, kids, reduction } from "./tiling";
import twins from "../../../tests/twins.json";

const EARTH = { id: "earth", a: 6378136.6, b: 6356751.9 };
const MARS = { id: "mars", a: 3396190, b: 3376200 };

describe("tiles", () => {
  it("cover the whole ball once at every level", () => {
    for (const z of [0, 1, 2, 3, 5, 7]) {
      let area = 0;
      for (let y = 0; y < 2 ** z; y++) {
        const b = box(z, 0, y);
        expect(columns(z, y) * b.wide).toBeCloseTo(360, 9);
        area += b.tall;
      }
      expect(area).toBeCloseTo(180, 9);
    }
  });
  it("are filled exactly by their children", () => {
    for (const [z, x, y] of [[0, 1, 0], [3, 2, 0], [4, 1, 1], [6, 5, 3], [9, 100, 200]] as const) {
      const p = box(z, x, y);
      const c = kids(z, x, y).map((k) => box(...k));
      expect(c.reduce((a, k) => a + k.tall * k.wide, 0)).toBeCloseTo(p.tall * p.wide, 9);
      for (const k of c) {
        expect(k.west).toBeGreaterThanOrEqual(p.west - 1e-9);
        expect(k.west + k.wide).toBeLessThanOrEqual(p.west + p.wide + 1e-9);
      }
    }
  });
  it("are cut exactly as the server cuts them", () => {
    for (const [z, y, k] of twins.reduction as [number, number, number][]) expect(reduction(z, y), `${z}/${y}`).toBe(k);
  });
});

describe("places", () => {
  it("are where the server puts them", () => {
    for (const [id, a, b, [lat, lon, h], p] of twins.place as [string, number, number, V3, V3][]) expect(len(sub(place({ id, a, b }, lat, lon, h), p))).toBeLessThan(1e-6);
    for (const [a, lat, lon, e, n, [la, lo]] of twins.offset as [number, number, number, number, number, [number, number]][]) {
      const q = offset(a, lat, lon, e, n);
      expect(q.lat).toBeCloseTo(la, 9);
      expect(q.lon).toBeCloseTo(lo, 7);
    }
  });
});

describe("places", () => {
  it("survive the way there and back", () => {
    for (const s of [EARTH, MARS])
      for (const [lat, lon, h] of [[0, 0, 0], [31.95, 35.93, 800], [-89.999, 12, 2800], [89.9, -170, -50], [-45, 179.9, 4e5]] as const) {
        const q = locate(s, place(s, lat, lon, h));
        expect(q.lat).toBeCloseTo(lat, 7);
        expect(q.lon).toBeCloseTo(lon, 6);
        expect(q.height).toBeCloseTo(h, 2);
      }
  });
  it("walks a kilometre and measures a kilometre, even at the pole", () => {
    for (const [lat, lon] of [[28.6, -80.6], [-89.45, -137.3], [89.999, 10]] as const) {
      const p = offset(EARTH.a, lat, lon, 600, 800);
      const d = between(EARTH, { lat, lon }, p);
      expect(Math.hypot(d.east, d.north)).toBeGreaterThan(985);
      expect(Math.hypot(d.east, d.north)).toBeLessThan(1015);
    }
  });
  it("finds where a line of sight meets the ground", () => {
    const eye: V3 = [2e7, 0, 0];
    expect(meet(EARTH, eye, [-1, 0, 0])![0]).toBeCloseTo(EARTH.a, 3);
    expect(meet(EARTH, eye, [0, 1, 0])).toBeNull();
    expect(meet(EARTH, eye, [1, 0, 0])).toBeNull();
  });
  it("knows a low camera is inside the air at every latitude", () => {
    for (const lat of [0, 28.6, 45, -75, 90]) {
      expect(within(EARTH, place(EARTH, lat, 12, 60), 9500), `${lat}`).toBe(true);
      expect(within(EARTH, place(EARTH, lat, 12, 9600), 9500), `${lat}`).toBe(false);
    }
  });
  it("goes the short way round", () => {
    const m = along({ lat: 0, lon: 170 }, { lat: 0, lon: -170 }, 0.5);
    expect(Math.abs(m.lon)).toBeCloseTo(180, 6);
  });
});

describe("turning", () => {
  it("keeps lengths and undoes itself", () => {
    const q = basis([0, 1, 0], [0, 0, 1], [1, 0, 0]);
    const v: V3 = [3, -4, 12];
    expect(len(rotate(q, v))).toBeCloseTo(13, 12);
    expect(len(sub(rotate(conj(q), rotate(q, v)), v))).toBeLessThan(1e-12);
    const half = slerp([0, 0, 0, 1], q, 0.5);
    const twice = qmul(half, half);
    expect(len(sub(rotate(twice, v), rotate(q, v)))).toBeLessThan(1e-9);
  });
});

describe("positions", () => {
  it("blend smoothly between samples of a circle", () => {
    const r = 1.5e11;
    const w = (2 * Math.PI) / 3.156e7;
    const step = 86400 * 5;
    const rows: number[] = [];
    for (const t of [0, step, 2 * step]) rows.push(r * Math.cos(w * t), r * Math.sin(w * t), 0, -r * w * Math.sin(w * t), r * w * Math.cos(w * t), 0);
    const turn: Q4 = [0, 0, 0, 1];
    const data = new Float64Array([...rows, ...turn, ...turn]);
    const win = new Window({ start: 0, end: 2 * step, manifest: "", bodies: [{ id: "sun", parent: null, status: "ok" }, { id: "x", parent: "sun", status: "ok", position: { count: 3, offset: 0 }, rotation: { count: 2, offset: 18 } }] }, data);
    const t = 1.37 * step;
    const p = win.absolute("x", t)!;
    expect(len(sub(p, [r * Math.cos(w * t), r * Math.sin(w * t), 0]))).toBeLessThan(25000);
    expect(win.absolute("nothing", t)).toBeNull();
  });
});
