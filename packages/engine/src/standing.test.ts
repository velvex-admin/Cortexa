import { describe, expect, it } from "vitest";
import { eastNorthUp, normal } from "./geo";
import { DEG, V3, dot, len, mul, sub } from "./math";
import { Clock, Held, daylight, towards } from "./standing";

const HELD: Held = { date: "2026-12-31", epoch: 1e9, note: "", lengths: { earth: 86164, moon: 2551443, mars: 88775 }, kept_by: { earth: "earth", moon: "moon", mars: "mars", phobos: "mars", sun: "earth" }, lights: [] };
const R = 6378137;

describe("the clocks of the worlds", () => {
  const make = (): { c: Clock; pass: (s: number) => void } => {
    let t = 0;
    const c = new Clock(HELD, () => t);
    return { c, pass: (s) => { t += s; } };
  };
  it("start again after one day, while what is in orbit goes on", () => {
    const { c, pass } = make();
    c.change(1000, true);
    pass(100);
    expect(c.now).toBeCloseTo(1e9 + 100000 - 86164, 3);
    expect(c.steady).toBeCloseTo(1e9 + 100000, 3);
  });
  it("run only for the world that is looked at", () => {
    const { c, pass } = make();
    c.change(1, true);
    pass(50);
    c.face("phobos");
    pass(70);
    expect(c.world).toBe("mars");
    expect(c.now - 1e9).toBeCloseTo(70, 6);
    expect(c.at("earth") - 1e9).toBeCloseTo(50, 6);
    c.face("earth");
    expect(c.now - 1e9).toBeCloseTo(50, 6);
  });
  it("stand as they stood when a flight is over", () => {
    const { c, pass } = make();
    c.change(1, true);
    pass(10);
    c.leave(1e9 + 5e6);
    c.change(100, true);
    pass(10);
    expect(c.now).toBeCloseTo(1e9 + 5e6 + 1000, 3);
    c.back();
    expect(c.now - 1e9).toBeCloseTo(10, 6);
  });
});

describe("daylight on Earth", () => {
  const height = (lat: number, lon: number, up: number, night: number): number => {
    const n = normal(lat, lon);
    return Math.asin(dot(n, daylight(mul(n, R + up), R, night))) * DEG;
  };
  it("is broad wherever one stands, and ends only with the button", () => {
    for (const lat of [-90, -89.9, -87, -45, -3, 0, 3, 28.6, 60, 88, 90])
      for (const lon of [-180, -80.6, 0, 45, 135]) {
        expect(height(lat, lon, 2, 0)).toBeCloseTo(42, 6);
        expect(height(lat, lon, 2, 1)).toBeCloseTo(-25, 6);
      }
  });
  it("lights nearly the whole disc seen from space", () => {
    expect(height(10, 20, 3 * R, 0)).toBeCloseTo(76, 6);
    expect(height(10, 20, 3 * R, 1)).toBeCloseTo(-76, 6);
  });
  it("comes from the south-east in the north and from the north-east in the south", () => {
    for (const [lat, sign] of [[40, -1], [-40, 1]] as const) {
      const { e, n } = eastNorthUp(lat, 30);
      const d = daylight(mul(normal(lat, 30), R), R, 0);
      expect(dot(d, e)).toBeGreaterThan(0.3);
      expect(dot(d, n) * sign).toBeGreaterThan(0.3);
    }
  });
  it("never jumps while the camera moves over ordinary ground", () => {
    let last: V3 | null = null;
    for (let lon = -180; lon <= 180; lon += 0.5) {
      const d = daylight(mul(normal(5 * Math.sin(lon / 10), lon), R + 1000), R, 0);
      if (last) expect(len(sub(d, last))).toBeLessThan(0.12);
      last = d;
    }
  });
  it("turns from one direction to another by the shortest way, even to the opposite one", () => {
    const a: V3 = [1, 0, 0];
    for (const b of [[0, 1, 0], [-1, 0, 0], [0.6, 0, 0.8]] as V3[]) {
      expect(len(towards(a, b, 0.5))).toBeCloseTo(1, 9);
      expect(len(sub(towards(a, b, 1), b))).toBeLessThan(1e-6);
    }
  });
});
