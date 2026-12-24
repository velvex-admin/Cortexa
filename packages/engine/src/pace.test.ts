import { describe, expect, it } from "vitest";
import { Fleet } from "./fleet";
import { len } from "./math";
import { Pace, STEPS } from "./pace";
import { tinged } from "./soils";

const run = (p: Pace, ms: number, n: number): void => { for (let i = 0; i < n; i++) p.feed(ms); };

describe("pace", () => {
  it("draws less within a few pictures when they come too slowly", () => {
    const p = new Pace(1);
    run(p, 70, 9);
    expect(p.level).toBe(3);
    run(p, 40, 9);
    expect(p.level).toBe(4);
    run(p, 200, 60);
    expect(p.level).toBe(STEPS.length - 1);
  });
  it("tries more again only after it went well for a while, and more carefully after a mistake", () => {
    const p = new Pace(3);
    run(p, 16, 60);
    expect(p.level).toBe(3);
    run(p, 16, 60);
    expect(p.level).toBe(2);
    run(p, 40, 9); // that was too much
    expect(p.level).toBe(3);
    run(p, 16, 130);
    expect(p.level).toBe(3);
    run(p, 16, 80);
    expect(p.level).toBe(2);
  });
  it("does not take a pause for a slow picture", () => {
    const p = new Pace(1);
    run(p, 4000, 50);
    expect(p.level).toBe(1);
  });
});

describe("things in orbit", () => {
  const n = 120;
  const path = Array.from({ length: n }, (_, i) => [7e6 * Math.cos((i / n) * 2 * Math.PI), 7e6 * Math.sin((i / n) * 2 * Math.PI), 0] as [number, number, number]);
  const c = { id: "a", name: "A", body: "earth", since: 1000, period: 5800, path, url: "" };
  it("keep their height between the points of their path and come round again", () => {
    for (const t of [0, 13.7, 900, 2901.3, 5799]) expect(len(Fleet.at(c, 1000 + t).p)).toBeCloseTo(7e6, 0);
    const a = Fleet.at(c, 1000 + 77).p;
    const b = Fleet.at(c, 1000 + 77 + 5800 * 12).p;
    expect(len([a[0] - b[0], a[1] - b[1], a[2] - b[2]])).toBeLessThan(1);
  });
});

describe("worlds mapped in black and white", () => {
  it("dark ground turns brown, bright ground stays pale", () => {
    const dark = tinged("europa", [0.02, 0.02, 0.02]);
    const pale = tinged("europa", [0.6, 0.6, 0.6]);
    expect(dark[0] / dark[2]).toBeGreaterThan(1.3);
    expect(pale[0] / pale[2]).toBeLessThan(1.1);
    expect(tinged("mars", [0.3, 0.2, 0.1])).toEqual([0.3, 0.2, 0.1]);
  });
});
