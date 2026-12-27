/** Turns the flight that is being shown into a film file, on this computer and without any service. */

import { type Engine, type FlightShow, type Note, Webm, soundtrack } from "@cortexa/engine";
import { distance, speed } from "./format";

export const SIZES = [["HD", 1280, 720], ["Full HD", 1920, 1080], ["4K", 3840, 2160]] as const;
export const CARES = [["Quick", 1, "One moment for each picture"], ["Careful", 6, "Smooth edges, and what is fast is blurred as in a camera"], ["Cinematic", 20, "As above with softer shadows and finer edges; takes the longest"]] as const;
const FPS = 30;

type Kind = { codec: string; id: "V_VP9" | "V_VP8" };
async function encoder(width: number, height: number, bits: number): Promise<{ kind: Kind; config: VideoEncoderConfig }> {
  if (typeof VideoEncoder === "undefined") throw new Error("This browser cannot make films. Chrome can.");
  const level = height > 1080 ? "51" : height > 720 ? "40" : "31";
  for (const kind of [{ codec: `vp09.00.${level}.08`, id: "V_VP9" }, { codec: "vp8", id: "V_VP8" }] as Kind[]) {
    const config: VideoEncoderConfig = { codec: kind.codec, width, height, bitrate: bits, framerate: FPS, latencyMode: "quality" };
    if ((await VideoEncoder.isConfigSupported(config).catch(() => null))?.supported) return { kind, config };
  }
  throw new Error("This browser offers no way to write a film of this size. Try a smaller one.");
}

/** Works out what was heard beside the pictures and puts it into the file. False: there was nothing to hear, or this browser cannot write sound. */
async function sounds(out: Webm, notes: Note[]): Promise<boolean> {
  if (typeof AudioEncoder === "undefined" || !notes.some((n) => n.heard?.hz || n.bangs.length)) return false;
  const rate = 48000;
  const config: AudioEncoderConfig = { codec: "opus", sampleRate: rate, numberOfChannels: 1, bitrate: 112000 };
  if (!(await AudioEncoder.isConfigSupported(config).catch(() => null))?.supported) return false;
  const wave = (await soundtrack(notes, FPS, 0.7, rate)).getChannelData(0);
  const packets: { ms: number; bytes: Uint8Array }[] = [];
  let head: Uint8Array | undefined;
  let wrong = false;
  const enc = new AudioEncoder({
    output: (chunk, about) => {
      const d = about?.decoderConfig?.description;
      if (d) head = new Uint8Array(d instanceof ArrayBuffer ? d.slice(0) : (d as ArrayBufferView).buffer.slice((d as ArrayBufferView).byteOffset, (d as ArrayBufferView).byteOffset + (d as ArrayBufferView).byteLength) as ArrayBuffer);
      const bytes = new Uint8Array(chunk.byteLength);
      chunk.copyTo(bytes);
      packets.push({ ms: Math.round(chunk.timestamp / 1000), bytes });
    },
    error: () => (wrong = true),
  });
  enc.configure(config);
  for (let i = 0; i < wave.length && !wrong; i += rate) {
    const data = wave.slice(i, i + rate);
    const d = new AudioData({ format: "f32-planar", sampleRate: rate, numberOfFrames: data.length, numberOfChannels: 1, timestamp: Math.round((i * 1e6) / rate), data });
    enc.encode(d);
    d.close();
    while (enc.encodeQueueSize > 8) await new Promise((r) => setTimeout(r, 4));
  }
  if (!wrong) await enc.flush().catch(() => (wrong = true));
  if (enc.state !== "closed") enc.close();
  if (wrong || !packets.length) return false;
  out.tone = { rate, channels: 1, ...(head ? { head } : {}) };
  for (const p of packets) out.hear(p.ms, p.bytes);
  return true;
}

export interface Progress { pictures: number; seconds: number; t: number; each: number }

/** `since`: how the time of the flight is written. */
export async function film(engine: Engine, show: FlightShow, since: (t: number) => string, o: { size: number; care: number; from?: number; until?: number; captions: boolean; sound: boolean; progress: (p: Progress) => void; stop: () => boolean }): Promise<{ file: Blob; seconds: number; sound: boolean }> {
  const [, width, height] = SIZES[o.size]!;
  const passes = CARES[o.care]![1];
  const { kind, config } = await encoder(width, height, width * height * 7);
  const out = new Webm({ codec: kind.id, width, height, fps: FPS });
  let wrong: Error | null = null;
  const enc = new VideoEncoder({
    output: (chunk) => {
      const bytes = new Uint8Array(chunk.byteLength);
      chunk.copyTo(bytes);
      out.add({ bytes, ms: Math.round(chunk.timestamp / 1000), key: chunk.type === "key" });
    },
    error: (e) => (wrong = e),
  });
  enc.configure(config);
  const sheet = new OffscreenCanvas(width, height);
  const g = sheet.getContext("2d", { alpha: false })!;
  const awake = await navigator.wakeLock?.request("screen").catch(() => null); // the computer must not fall asleep over it
  let begun = performance.now();
  let news = { text: "", at: -1e9 };
  let last = -Infinity;
  const caption = (n: number): void => {
    const s = engine.flightNow;
    if (!s) return;
    const e = show.file.events.filter((x) => x.t <= s.t && x.t > last).at(-1);
    if (e) news = { text: e.what, at: n };
    last = Math.max(last, s.t);
    const u = height / 720;
    const shade = g.createLinearGradient(0, height - 130 * u, 0, height);
    shade.addColorStop(0, "#0000");
    shade.addColorStop(1, "#000a");
    g.fillStyle = shade;
    g.fillRect(0, height - 130 * u, width, 130 * u);
    g.textBaseline = "alphabetic";
    g.shadowColor = "#000c";
    g.shadowBlur = 7 * u;
    g.fillStyle = "#fff";
    g.font = `600 ${26 * u}px "Barlow Condensed", Barlow, sans-serif`;
    g.fillText(show.name, 32 * u, height - 52 * u);
    g.font = `400 ${17 * u}px Barlow, sans-serif`;
    g.fillStyle = "#d8e2f0";
    g.fillText(s.name || "On the pad", 32 * u, height - 27 * u);
    g.textAlign = "right";
    g.fillStyle = "#fff";
    g.font = `600 ${26 * u}px "Barlow Condensed", Barlow, sans-serif`;
    g.fillText(since(s.t), width - 32 * u, height - 52 * u);
    g.font = `400 ${17 * u}px Barlow, sans-serif`;
    g.fillStyle = "#d8e2f0";
    const fast = s.air !== null && s.air !== undefined && s.shown < 1.2e5 ? `${speed(s.air)} through the air` : speed(s.speed);
    g.fillText(`${distance(s.shown)} up   ${fast}`, width - 32 * u, height - 27 * u);
    const old = (n - news.at) / FPS;
    if (old < 5) {
      g.globalAlpha = Math.min(1, old * 4, (5 - old) * 2);
      g.textAlign = "center";
      g.fillStyle = "#ffd28a";
      g.font = `500 ${19 * u}px Barlow, sans-serif`;
      const words = news.text.split(" ");
      const lines = [""];
      for (const w of words) if (g.measureText(`${lines.at(-1)} ${w}`).width > width * 0.46) lines.push(w); else lines[lines.length - 1] += ` ${w}`;
      lines.slice(0, 3).forEach((l, i) => g.fillText(l.trim(), width / 2, height - (78 - 24 * i) * u));
      g.globalAlpha = 1;
    }
    g.textAlign = "left";
    g.shadowBlur = 0;
  };
  try {
    const pictures = await engine.film({
      width, height, fps: FPS, passes, from: o.from === undefined ? undefined : show.liftoff + o.from, until: o.until === undefined ? undefined : show.liftoff + o.until, stop: () => o.stop() || wrong !== null,
      take: (canvas, n) => {
        g.drawImage(canvas, 0, 0, width, height);
        if (o.captions) caption(n);
        const f = new VideoFrame(sheet, { timestamp: Math.round((n * 1e6) / FPS), duration: Math.round(1e6 / FPS) });
        enc.encode(f, { keyFrame: n % (FPS * 2) === 0 });
        f.close();
        if (n === 0) begun = performance.now(); // the first one waits for the ground
        o.progress({ pictures: n + 1, seconds: (n + 1) / FPS, t: engine.flightNow?.t ?? 0, each: n ? (performance.now() - begun) / 1000 / n : 0 });
      },
      next: async () => { while (enc.encodeQueueSize > 3 && !wrong) await new Promise((r) => setTimeout(r, 4)); },
    });
    if (!wrong) await enc.flush();
    if (wrong) throw wrong;
    if (!pictures) throw new Error("Nothing was filmed.");
    const notes = engine.speaker.tape ?? [];
    const sound = o.sound && await sounds(out, notes.slice(0, pictures)).catch((e: unknown) => { console.error("The film stays silent:", e); return false; }); // a film without sound is better than none
    return { file: out.file(), seconds: pictures / FPS, sound };
  } finally {
    engine.speaker.tape = null;
    if (enc.state !== "closed") enc.close();
    void awake?.release();
  }
}
