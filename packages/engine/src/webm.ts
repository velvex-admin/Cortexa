/** Puts encoded pictures, and sound if there is any, into a WebM file (a Matroska container, RFC 9559), with what a player needs to jump within it. */

const text = new TextEncoder();
const join = (parts: Uint8Array[]): Uint8Array => {
  const all = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) {
    all.set(p, at);
    at += p.length;
  }
  return all;
};
const whole = (v: number): Uint8Array => {
  const out: number[] = [];
  do {
    out.unshift(v % 256);
    v = Math.floor(v / 256);
  } while (v > 0);
  return Uint8Array.from(out);
};
/** The length of an element, always in eight bytes. */
const size = (n: number): Uint8Array => {
  const b = new Uint8Array(8);
  new DataView(b.buffer).setBigUint64(0, BigInt(n) | (1n << 56n));
  return b;
};
type Content = Uint8Array | number | string | Content[];
const el = (id: number, c: Content): Uint8Array => {
  const body = typeof c === "number" ? whole(c) : typeof c === "string" ? text.encode(c) : c instanceof Uint8Array ? c : join(c as Uint8Array[]);
  return join([whole(id), size(body.length), body]);
};
const real = (v: number): Uint8Array => {
  const b = new Uint8Array(8);
  new DataView(b.buffer).setFloat64(0, v);
  return b;
};

export interface Shot { bytes: Uint8Array; ms: number; key: boolean }
/** Sound in Opus: `head` is what its encoder says of itself (RFC 7845, section 5.1). */
export interface Tone { rate: number; channels: number; head?: Uint8Array }

/** A block of a track, with its time against that of its cluster. */
const block = (track: number, ms: number, key: boolean, bytes: Uint8Array): Uint8Array[] => {
  const head = new Uint8Array(4);
  head[0] = 0x80 | track;
  new DataView(head.buffer).setInt16(1, ms);
  head[3] = key ? 0x80 : 0;
  return [join([Uint8Array.of(0xa3), size(4 + bytes.length), head]), bytes];
};
const opus = (channels: number): Uint8Array => Uint8Array.of(...text.encode("OpusHead"), 1, channels, 0x38, 0x01, 0x80, 0xbb, 0, 0, 0, 0, 0);

export class Webm {
  private clusters: { ms: number; shots: { ms: number; parts: Uint8Array[] }[] }[] = [];
  private tones: { ms: number; bytes: Uint8Array }[] = [];
  private last = 0;
  /** What the sound is like; without it the film is silent. */
  tone: Tone | null = null;

  constructor(private o: { codec: "V_VP9" | "V_VP8" | "V_AV1"; width: number; height: number; fps: number }) {}

  add(s: Shot): void {
    let c = this.clusters.at(-1);
    if (!c || (s.key && s.ms > c.ms) || s.ms - c.ms > 30000) this.clusters.push((c = { ms: s.ms, shots: [] }));
    c.shots.push({ ms: s.ms, parts: block(1, s.ms - c.ms, s.key, s.bytes) });
    this.last = s.ms;
  }

  /** A packet of sound; they may come after all pictures. */
  hear(ms: number, bytes: Uint8Array): void {
    this.tones.push({ ms, bytes });
  }

  file(): Blob {
    const { codec, width, height, fps } = this.o;
    const head = el(0x1a45dfa3, [el(0x4286, 1), el(0x42f7, 1), el(0x42f2, 4), el(0x42f3, 8), el(0x4282, "webm"), el(0x4287, 4), el(0x4285, 2)]);
    const info = el(0x1549a966, [el(0x2ad7b1, 1e6), el(0x4489, real(this.last + 1000 / fps)), el(0x4d80, "Cortexa"), el(0x5741, "Cortexa")]);
    const picture = el(0xae, [el(0xd7, 1), el(0x73c5, 1), el(0x83, 1), el(0x9c, 0), el(0x86, codec), el(0x23e383, Math.round(1e9 / fps)), el(0xe0, [el(0xb0, width), el(0xba, height)])]);
    const a = this.tone;
    const sound = a ? [el(0xae, [el(0xd7, 2), el(0x73c5, 2), el(0x83, 2), el(0x9c, 0), el(0x86, "A_OPUS"), el(0x63a2, a.head ?? opus(a.channels)), el(0x56aa, 6500000), el(0x56bb, 80000000), el(0xe1, [el(0xb5, real(a.rate)), el(0x9f, a.channels)])])] : [];
    const tracks = el(0x1654ae6b, [picture, ...sound]);
    // each packet of sound lies in the cluster of the pictures beside which it is heard, in the order of time
    let k = 0;
    const clusters = this.clusters.map((c, i) => {
      const until = this.clusters[i + 1]?.ms ?? this.last + 1000 / fps;
      const inside = [...c.shots];
      for (; a && k < this.tones.length && this.tones[k]!.ms < until; k++) inside.push({ ms: this.tones[k]!.ms, parts: block(2, Math.max(this.tones[k]!.ms - c.ms, 0), true, this.tones[k]!.bytes) });
      const parts = inside.sort((x, y) => x.ms - y.ms).flatMap((x) => x.parts);
      return { ms: c.ms, parts, length: parts.reduce((s, p) => s + p.length, 0) };
    });
    const heads = clusters.map((c) => {
      const t = el(0xe7, c.ms);
      return join([whole(0x1f43b675), size(t.length + c.length), t]);
    });
    // where each cluster begins, counted from the beginning of the segment; the list has the same length whatever it says
    const list = (at: number[]): Uint8Array => el(0x1c53bb6b, clusters.map((c, i) => el(0xbb, [el(0xb3, c.ms), el(0xb7, [el(0xf7, 1), el(0xf1, real8(at[i]!))])])));
    const before = info.length + tracks.length + list(clusters.map(() => 0)).length;
    let at = before;
    const places = clusters.map((c, i) => {
      const here = at;
      at += heads[i]!.length + c.length;
      return here;
    });
    const parts: Uint8Array[] = [head, join([whole(0x18538067), size(at)]), info, tracks, list(places)];
    clusters.forEach((c, i) => parts.push(heads[i]!, ...c.parts));
    return new Blob(parts as BlobPart[], { type: "video/webm" });
  }
}

/** A whole number in eight bytes. */
const real8 = (v: number): Uint8Array => {
  const b = new Uint8Array(8);
  new DataView(b.buffer).setBigUint64(0, BigInt(v));
  return b;
};
