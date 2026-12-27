import { describe, expect, it } from "vitest";
import { V3 } from "./math";
import { Way, boom, hear } from "./sound";

const R = 6378137;
const up = (h: number): V3 => [R + h, 0, 0];
const still: Way = { t: [0, 100], path: [up(0), up(0)], height: [0, 0] };
const falcon = [{ from: 0, to: 100, watts: 3.47e7, hz: 21 }];

describe("sound", () => {
  it("is as loud as measured on Falcon 9, and comes late", () => {
    const at = (m: number, t: number) => hear(still, falcon, [R, m, 0], 0, t);
    expect(at(8450, 60)!.db).toBeGreaterThan(110);
    expect(at(8450, 60)!.db).toBeLessThan(118);
    expect(at(3400, 5)).toBeNull(); // ten seconds on its way
    expect(at(3400, 10.5)!.late).toBeCloseTo(10, 1);
    expect(at(1000, 50)!.db - at(2000, 50)!.db).toBeCloseTo(6.02, 1);
    expect(at(8000, 60)!.dull).toBeLessThan(at(500, 60)!.dull);
  });
  it("is not carried where there is no air", () => {
    expect(hear(still, falcon, up(200e3), 200e3, 50)).toBeNull();
    const high: Way = { t: [0, 100], path: [up(120e3), up(120e3)], height: [120e3, 120e3] };
    expect(hear(high, falcon, [R, 120e3, 0], 0, 99999)).toBeNull();
    expect((hear({ ...high, t: [0, 2000] }, [{ ...falcon[0]!, to: 2000 }], [R, 500, 0], 0, 1500)?.db ?? 0)).toBeLessThan(40);
  });
  it("lets a stage that falls faster than sound announce itself before its landing", () => {
    const t = [...Array(61)].map((_, i) => i);
    const height = t.map((i) => Math.max(0, 30000 - 700 * i));
    const speed = t.map((i) => (i < 30 ? 700 : 200));
    const b = boom({ t, path: height.map(up), height, speed }, 300, [R, 3000, 0], 0)!;
    expect(b.t).toBeGreaterThan(330);
    expect(b.t).toBeLessThan(366);
    expect(b.count).toBe(3);
    expect(boom({ t, path: height.map(up), height, speed: t.map(() => 100) }, 0, [R, 0, 0], 0)).toBeNull();
  });
});
