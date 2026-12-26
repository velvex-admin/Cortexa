import * as THREE from "three";
import { expect, it } from "vitest";
import data from "../../../register/places-earth.json";
import { CALM, PadSite, Work, clearSide } from "./pads";

interface Row { id: string; pads?: { id: string; name: string; lat: number; lon: number; stand_m?: number; works?: Work[] }[] }
const all = (data as unknown as { entries: Row[] }).entries
  .flatMap((e) => (e.pads ?? []).filter((p) => p.works?.length).map((p) => ({ id: `${e.id}/${p.id}`, name: p.name, lat: p.lat, lon: p.lon, stand: p.stand_m ?? 0, works: p.works! })));

/** Points along the middle of every beam, in the axes of the pad, with half its thickness. */
const points = (s: PadSite): { at: THREE.Vector3; half: number }[] => {
  s.group.updateMatrixWorld(true);
  const out: { at: THREE.Vector3; half: number }[] = [];
  const m = new THREE.Matrix4();
  s.group.traverse((o) => {
    if (!(o instanceof THREE.InstancedMesh)) return;
    for (let i = 0; i < o.count; i++) {
      o.getMatrixAt(i, m);
      m.premultiply(o.matrixWorld);
      const size = new THREE.Vector3().setFromMatrixScale(m);
      const axis = (["x", "y", "z"] as const).reduce((a, b) => (size[a] >= size[b] ? a : b));
      const thick = Math.min(...(["x", "y", "z"] as const).filter((a) => a !== axis).map((a) => size[a])) / 2;
      const n = Math.ceil(size[axis] / 0.5);
      for (let k = 0; k <= n; k++) out.push({ at: new THREE.Vector3().setComponent("xyz".indexOf(axis), k / n - 0.5).applyMatrix4(m), half: thick });
    }
  });
  return out;
};

it("builds every pad of the register as high as the register says, with few drawing calls", () => {
  expect(all.length).toBeGreaterThan(38);
  for (const p of all) {
    const s = new PadSite(p);
    if (p.works.some((w) => w.kind === "tulip")) continue; // the height given is that of its arms; the mast with the cables is higher
    const top = Math.max(points(s).reduce((h, b) => Math.max(h, b.at.y), 0), ...p.works.filter((w) => w.kind === "water").map((w) => w.h));
    expect(Math.abs(top - s.high), p.id).toBeLessThan(6 + 0.06 * s.high);
    let calls = 0;
    s.group.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.LineSegments) calls++; });
    expect(calls, p.id).toBeLessThan(70);
    expect(s.many, p.id).toBeLessThan(6000);
    s.free();
  }
}, 30_000);

it("leaves the way of the rocket free", () => {
  for (const p of all) {
    const bore = Math.min(...p.works.map((w) => w.bore ?? Infinity)); // the body of the rocket; what stands beside it below the arms is wider
    if (!Number.isFinite(bore) || !p.stand) continue;
    const s = new PadSite(p);
    for (const [t, from] of [[-5, p.stand + 1], [3.5, p.stand + 12], [8, p.stand + 1]] as const) { // it stands, it rises, it has gone
      s.set({ t, home: null, radius: bore / 2 });
      const r = p.works.some((w) => w.kind === "tulip") ? 1.4 : bore / 2 - 0.1; // the arms of a Soyuz pad reach between its boosters
      const near = points(s).filter((b) => b.at.y > from && b.at.y < 60 && Math.hypot(b.at.x, b.at.z) - b.half < r);
      expect(near.length, `${p.id} at ${t} s, ${near[0]?.at.toArray().map(Math.round)}`).toBe(0);
    }
    s.free();
  }
}, 30_000);

it("closes the arms of the tower on a booster that comes back, and only then", () => {
  const p = all.find((x) => x.id === "starbase/pad-2")!;
  const s = new PadSite(p);
  const gap = (low: number): number => Math.min(...points(s).filter((b) => b.at.y > low && b.at.y < low + 9).map((b) => Math.hypot(b.at.x, b.at.z) - b.half));
  s.set({ t: 300, radius: 4.5, home: { left: 12, foot: 300, long: 71, radius: 4.5 } });
  const open = gap(118);
  s.set({ t: 400, radius: 4.5, home: { left: 0, foot: 20, long: 71, radius: 4.5 } });
  const shut = gap(79);
  expect(shut).toBeGreaterThan(3.5);
  expect(shut).toBeLessThan(6);
  expect(open).toBeGreaterThan(shut);
  s.set(CALM);
  s.free();
});

it("looks at a rocket from a side where no tower stands before it", () => {
  for (const p of all) {
    const from = (clearSide(p.works, 200) + 180) % 360;
    for (const w of p.works.filter((x) => ["tower", "strongback", "catcher"].includes(x.kind) && Math.hypot(x.e, x.n) < 45)) {
      const away = Math.abs(((from - (Math.atan2(w.e, w.n) * 180) / Math.PI + 540) % 360) - 180);
      expect(away, `${p.id}: ${w.name}`).toBeGreaterThan(30);
    }
  }
});
