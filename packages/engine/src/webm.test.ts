import { describe, expect, it } from "vitest";
import { Webm } from "./webm";

/** Reads the elements at one level: number and place of what is inside. */
function read(b: Uint8Array, from = 0, to = b.length): { id: number; at: number; end: number }[] {
  const out: { id: number; at: number; end: number }[] = [];
  let p = from;
  while (p < to) {
    const n = Math.clz32(b[p]!) - 23;
    let id = 0;
    for (let i = 0; i < n; i++) id = id * 256 + b[p + i]!;
    p += n;
    expect(b[p]).toBe(1); // lengths are written in eight bytes
    const size = Number(new DataView(b.buffer, b.byteOffset + p, 8).getBigUint64(0) & 0xffffffffffffffn);
    p += 8;
    out.push({ id, at: p, end: p + size });
    p += size;
  }
  expect(p).toBe(to);
  return out;
}

describe("the film file", () => {
  it("holds every picture, and its list of places points at the beginnings of the clusters", async () => {
    const w = new Webm({ codec: "V_VP9", width: 1280, height: 720, fps: 30 });
    for (let i = 0; i < 150; i++) w.add({ bytes: new Uint8Array(50 + i).fill(i), ms: Math.round((i * 1000) / 30), key: i % 60 === 0 });
    const file = w.file();
    const b = new Uint8Array(await file.arrayBuffer());
    const [head, segment] = read(b);
    expect([head!.id, segment!.id]).toEqual([0x1a45dfa3, 0x18538067]);
    const inside = read(b, segment!.at, segment!.end);
    expect(inside.map((x) => x.id)).toEqual([0x1549a966, 0x1654ae6b, 0x1c53bb6b, 0x1f43b675, 0x1f43b675, 0x1f43b675]);
    const places = read(b, inside[2]!.at, inside[2]!.end).map((c) => {
      const [, where] = read(b, c.at, c.end);
      const at = read(b, where!.at, where!.end)[1]!;
      return Number(new DataView(b.buffer, at.at, 8).getBigUint64(0));
    });
    for (const p of places) expect([...b.slice(segment!.at + p, segment!.at + p + 4)]).toEqual([0x1f, 0x43, 0xb6, 0x75]);
    const blocks = inside.slice(3).flatMap((c) => read(b, c.at, c.end).filter((x) => x.id === 0xa3));
    expect(blocks.length).toBe(150);
    expect(blocks[149]!.end - blocks[149]!.at).toBe(4 + 199);
  });

  it("carries sound in a second track, each packet beside the pictures with which it is heard", async () => {
    const w = new Webm({ codec: "V_VP9", width: 640, height: 360, fps: 30 });
    for (let i = 0; i < 150; i++) w.add({ bytes: new Uint8Array(40).fill(i), ms: Math.round((i * 1000) / 30), key: i % 60 === 0 });
    w.tone = { rate: 48000, channels: 1 };
    for (let i = 0; i < 250; i++) w.hear(i * 20, new Uint8Array(30).fill(7));
    const b = new Uint8Array(await w.file().arrayBuffer());
    const [, segment] = read(b);
    const inside = read(b, segment!.at, segment!.end);
    const tracks = read(b, inside[1]!.at, inside[1]!.end);
    expect(tracks.length).toBe(2);
    const about = read(b, tracks[1]!.at, tracks[1]!.end);
    expect(new TextDecoder().decode(b.slice(about.find((x) => x.id === 0x86)!.at, about.find((x) => x.id === 0x86)!.end))).toBe("A_OPUS");
    const head = about.find((x) => x.id === 0x63a2)!;
    expect(new TextDecoder().decode(b.slice(head.at, head.at + 8))).toBe("OpusHead");
    let heard = 0;
    for (const c of inside.slice(3)) {
      const parts = read(b, c.at, c.end);
      let begins = 0;
      for (let i = parts[0]!.at; i < parts[0]!.end; i++) begins = begins * 256 + b[i]!;
      let last = -1;
      for (const x of parts.filter((x) => x.id === 0xa3)) {
        const ms = begins + new DataView(b.buffer, x.at + 1, 2).getInt16(0);
        expect(ms).toBeGreaterThanOrEqual(last);
        last = ms;
        heard += b[x.at] === 0x82 ? 1 : 0;
      }
    }
    expect(heard).toBe(250);
  });
});
