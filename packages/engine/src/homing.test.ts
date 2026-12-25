import { expect, it } from "vitest";
import { type HomeTrack, onWay, paceHome } from "./homing";

const way = { t0: 100, t: [0, 10, 200, 220], path: [[7e6, 0, 0], [7.01e6, 1e4, 0], [6.38e6, 2e5, 0], [6.378e6, 2e5, 0]], v: [[1000, 1000, 0], [900, 1000, 0], [-200, 0, 0], [0, 0, 0]],
  nose: [[0, 1, 0], [0, -1, 0.1], [1, 0, 0], [1, 0, 0]], height: [7e4, 8e4, 2e3, 0], speed: [1400, 1350, 200, 0],
  home: { to: "pad", by: "legs", place: "", latitude: 0, longitude: 0, stage: "First stage", used_kg: 0, touch_ms: 0, seconds: 220, top_m: 1e5, burns: [{ what: "land", from: 200, to: 220, engines: 1, first: 1 }] } } as unknown as HomeTrack;

it("goes through the calculated points, burns when it should, and stands at the end", () => {
  expect(onWay(way, 10).at[0]).toBeCloseTo(7.01e6, 3);
  expect(onWay(way, 100).burn).toBeNull();
  expect(onWay(way, 210).burn?.what).toBe("land");
  expect(onWay(way, 500)).toMatchObject({ height: 0, speed: 0, g: 1, burn: null });
});

it("runs at the true pace while it lands, and does not leap over the beginning of a burn", () => {
  expect(paceHome(way, 210, 0.03)).toBe(1);
  expect(paceHome(way, 100, 0.03)).toBe(10);
  expect(paceHome(way, 190, 1)).toBeLessThanOrEqual(3);
});
