import * as THREE from "three";
import { describe, expect, it, vi } from "vitest";
import { Globe, Node } from "./globe";
import { far } from "./litter";
import { len, sub } from "./math";
import { LOOKS } from "./skins";
import { SOILS, soilOf } from "./soils";
import { TileLoader } from "./tiles";
import catalogue from "../../../catalogue/skins.json";

const known = new Set(catalogue.entries.map((e) => e.id.replace("skin-", "")));

describe("scanned materials", () => {
  it("named by the engine are all in the catalogue", () => {
    for (const use of Object.values(LOOKS)) expect(known).toContain(use.skin);
    for (const s of [...Object.values(SOILS), soilOf("moon", false), soilOf("europa", true)]) for (const name of s.layers) expect(known).toContain(name);
  });
});

describe("roads", () => {
  it("measure the distance to their nearest point, ends included", () => {
    const r = { ax: 0, ay: 0, bx: 10, by: 0, w: 4 };
    expect(far(5, 3, r)).toBeCloseTo(3);
    expect(far(13, 4, r)).toBeCloseTo(5);
    expect(far(1, 1, { ax: 0, ay: 1, bx: 0, by: 1, w: 4 })).toBeCloseTo(1);
  });
});

describe("ground", () => {
  it("pieces made before any height was known stand at their true height afterwards", () => {
    vi.stubGlobal("requestAnimationFrame", () => 0);
    const g = new Globe("mars", { id: "mars", a: 3396190, b: 3376200 }, { height: 6, color: 6, near: [] } as never, new TileLoader("/api"), 0, 24, new THREE.Texture());
    const top = new Node(g, 3, 1, 2, null);
    const child = new Node(g, 4, 2, 4, top);
    top.children = [child];
    const before = child.centre;
    top.height = { low: 19000, high: 21000, box: top.box, values: new Float32Array(0) } as never;
    (top as unknown as { rise: () => void }).rise();
    expect(child.radius).toBeGreaterThan(10000);
    expect(len(sub(child.centre, before))).toBeGreaterThan(9000);
  });
});
