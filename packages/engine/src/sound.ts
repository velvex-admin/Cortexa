/** What a launch sounds like where the camera stands: level and pitch from the calculated figures of the flight, late by the way the sound has to go.
 * The level is calculated; what the loudspeakers play is only an illustration of it, for no small speaker gives 140 dB or a tone of 10 Hz. */

import { V3, len, sub } from "./math";

export interface Blast { from: number; to: number; watts: number; hz: number | null; jet?: number | null }
/** What the air of the day does to the noise, worked out with the flight: dB lost by direction, distance and height of the rocket, how far the horizon of sound lies, and dB beside the loudest direction. */
export interface Carry { dirs: number[]; km: number[]; high: number[]; loss: number[][][]; horizon: number[][]; angles: number[]; away: number[]; power: number; thin: number; deeper?: number[] }
export interface Loud { climb: Blast[]; homes: { part: number; which: number; t0: number; burns: Blast[]; boom: boolean }[]; missing: string[]; source: string; far?: Carry | null }
/** A way through the air: seconds after lift-off, places along the axes of the world, heights, and speed against the ground. */
export interface Way { t: number[]; path: V3[]; height: number[]; speed?: number[] }
export interface Heard { db: number; hz: number; metres: number; late: number; dull: number }
export interface Bang { t: number; pascal: number; count: number; apart: number }

const SPEED = 340;
const LOUDEST = 5 + 20 * Math.log10(2) - 20 * Math.log10(Math.sin((65 * Math.PI) / 180)); // as in backend/cortexa/flight/sound.py
const THIN = 7200; // metres in which the air falls to a third
const DEG = 57.29578;
const db = (watts: number): number => 10 * Math.log10(Math.max(watts, 1e-12) / 1e-12);

function at(w: Way, t: number): { p: V3; h: number; v: number } | null {
  const n = w.t.length;
  if (!n || t < w.t[0]! || t > w.t[n - 1]!) return null;
  let a = 0, b = n - 1;
  while (b - a > 1) { const m = (a + b) >> 1; if (w.t[m]! <= t) a = m; else b = m; }
  const f = (t - w.t[a]!) / (w.t[b]! - w.t[a]! || 1);
  const mix = (x: number, y: number): number => x + (y - x) * f;
  return { p: [0, 1, 2].map((i) => mix(w.path[a]![i]!, w.path[b]![i]!)) as V3, h: mix(w.height[a]!, w.height[b]!), v: w.speed ? mix(w.speed[a]!, w.speed[b]!) : 0 };
}

/** Between which two of a rising row `x` lies, and how far along. */
function between(row: number[], x: number): [number, number] {
  let i = 0;
  while (i < row.length - 2 && row[i + 1]! <= x) i++;
  return [i, Math.min(1, Math.max(0, (x - row[i]!) / (row[i + 1]! - row[i]!)))];
}
const along = (xs: number[], ys: number[], x: number): number => { const [i, f] = between(xs, x); return ys[i]! + f * (ys[i + 1]! - ys[i]!); };

/** dB that the air takes on the way: a rocket behind the horizon of sound is heard less. An ear that stands high sees further. */
export function bent(c: Carry, bearing: number, metres: number, height: number, ear: number): number {
  const step = 360 / c.dirs.length, b = (((bearing % 360) + 360) % 360) / step;
  const [h, g] = between(c.high, Math.max(height, 0));
  const one = (d: number): number => {
    const seen = ear > 5 ? along(c.high, c.horizon[d]!, ear) : 0;
    const [k, f] = between(c.km, Math.max(0, metres - seen) / 1000);
    const at = (i: number): number => { const l = c.loss[d]![i]!; return l[h]! + g * (l[h + 1]! - l[h]!); };
    return at(k) + f * (at(k + 1) - at(k));
  };
  const i = Math.floor(b) % c.dirs.length;
  return one(i) + (b - Math.floor(b)) * (one((i + 1) % c.dirs.length) - one(i));
}

/** What arrives now at `ear` from something that moved along `way`: it left there earlier. `home`: a stage that comes back pushes its jet ahead of it. */
export function hear(way: Way, blasts: Blast[], ear: V3, high: number, now: number, air?: Carry | null, home = false): Heard | null {
  if (high > 90e3) return null; // no air to carry it
  let left = now;
  let s = at(way, Math.max(left, way.t[0]!));
  for (let i = 0; i < 12 && s; i++) { // when did it leave?
    left = now - len(sub(s.p, ear)) / SPEED;
    s = at(way, Math.min(Math.max(left, way.t[0]!), way.t.at(-1)!));
  }
  if (!s || left < way.t[0]!) return null;
  const b = blasts.find((x) => left >= x.from && left < x.to);
  if (!b || !b.watts) return null;
  const metres = Math.max(len(sub(s.p, ear)), 20);
  const thin = -4.34 * (Math.max(s.h, 0) / (air?.thin ?? THIN) + Math.max(high, 0) / THIN); // thin air takes up less sound, and carries less
  const up = s.p.map((x) => x / len(s!.p)) as V3;
  const to = sub(ear, s.p);
  const a = at(way, Math.max(left - 0.5, way.t[0]!)), z = at(way, Math.min(left + 0.5, way.t.at(-1)!));
  const v = a && z ? sub(z.p, a.p) : ([0, 0, 0] as V3), fast = len(v) / Math.max(Math.min(left + 0.5, way.t.at(-1)!) - Math.max(left - 0.5, way.t[0]!), 0.01);
  const jet = (home || fast < 30 ? up.map((x) => -x) : v.map((x) => -x / len(v))) as V3; // the way the jet goes
  const angle = Math.acos(Math.max(-1, Math.min(1, (to[0] * jet[0] + to[1] * jet[1] + to[2] * jet[2]) / Math.max(len(to), 1)))) * DEG;
  let side = -12 * Math.min(1, Math.max(0, Math.abs(angle - 68) - 24) / 70); // flights calculated before release 2.24 carry nothing better
  if (air) {
    const flat = Math.hypot(up[0], up[1]) || 1, east: V3 = [-up[1] / flat, up[0] / flat, 0];
    const north: V3 = [-up[2] * east[1], up[2] * east[0], up[0] * east[1] - up[1] * east[0]];
    const e = to[0] * east[0] + to[1] * east[1], n = to[0] * north[0] + to[1] * north[1] + to[2] * north[2];
    side = along(air.angles, air.away, angle) + bent(air, Math.atan2(e, n) * DEG, Math.hypot(e, n), s.h, high);
    if (b.jet) side += 10 * air.power * Math.log10(Math.max(1 + ((home ? 1 : -1) * fast) / b.jet, 0.05));
  }
  const level = db(b.watts) - 10 * Math.log10(4 * Math.PI * metres * metres) + LOUDEST + thin + side;
  return level < 20 ? null : { db: level, hz: (b.hz ?? 0) * (air?.deeper ? along(air.high, air.deeper, s.h) : 1), metres, late: now - left, dull: 18000 / (1 + metres / 350) };
}

/** The three shocks of a stage that comes back faster than sound: when they arrive, and how hard. They were shed on the way, not at the landing place. */
export function boom(way: Way, t0: number, ear: V3, high: number): Bang | null {
  if (high > 20e3 || !way.speed) return null;
  let first = Infinity, near = 0;
  for (let i = 1; i < way.t.length; i++) {
    if (way.height[i]! > 40e3 || way.speed[i]! < SPEED || way.height[i]! > way.height[i - 1]!) continue;
    const r = len(sub(way.path[i]!, ear));
    const t = t0 + way.t[i]! + r / SPEED;
    if (t < first) { first = t; near = r; }
  }
  return first < Infinity ? { t: first, pascal: Math.min(480, 330 * (6000 / Math.max(near, 1500)) ** 0.75), count: 3, apart: 0.14 } : null;
}

interface Voice { out: GainNode; tone: BiquadFilterNode; dull: BiquadFilterNode; body: GainNode; crack: GainNode }

/** One voice of noise through two filters, with crackle beside it. The same for the loudspeakers and for a film. */
function voice(c: BaseAudioContext): Voice {
  const noise = c.createBuffer(1, c.sampleRate * 4, c.sampleRate);
  const rough = c.createBuffer(1, c.sampleRate * 3, c.sampleRate);
  const a = noise.getChannelData(0), b = rough.getChannelData(0);
  let seed = 20261231;
  const next = (): number => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 2 ** 31 - 1; };
  for (let i = 0; i < a.length; i++) a[i] = next();
  let e = 0;
  for (let i = 0; i < b.length; i++) { if (next() > 0.9985) e = 1; b[i] = e * next(); e *= 0.9965; } // crackle: shocks that die away within milliseconds
  const play = (x: AudioBuffer, to: AudioNode): void => { const s = c.createBufferSource(); s.buffer = x; s.loop = true; s.connect(to); s.start(); };
  const v: Voice = { out: c.createGain(), tone: c.createBiquadFilter(), dull: c.createBiquadFilter(), body: c.createGain(), crack: c.createGain() };
  v.out.connect(c.createDynamicsCompressor()).connect(c.destination);
  v.tone.type = "bandpass";
  v.tone.Q.value = 0.5; // falls off by twenty decibels for each tenfold pitch on both sides, as the measured spectra do
  v.dull.type = "lowpass";
  v.dull.Q.value = 0.3;
  v.body.gain.value = v.crack.gain.value = 0;
  play(noise, v.tone);
  v.tone.connect(v.body).connect(v.dull);
  play(rough, v.crack);
  v.crack.connect(v.dull);
  v.dull.connect(v.out);
  return v;
}

/** The voice takes on what is heard, at the moment `t` of its own clock. */
function speak(v: Voice, h: Heard | null, t: number, highest: number): void {
  const force = h && h.hz > 0 ? Math.min(1, 10 ** ((h.db - 138) / 34)) : 0; // from a whisper at 70 dB to the full voice at 138 and above
  v.body.gain.setTargetAtTime(force * 9, t, 0.12);
  v.crack.gain.setTargetAtTime(h && force ? force * 0.5 * Math.min(1, Math.max(0, (h.db - 118) / 22)) : 0, t, 0.12);
  if (h && h.hz > 0) {
    v.tone.frequency.setTargetAtTime(Math.max(12, h.hz), t, 0.2);
    v.dull.frequency.setTargetAtTime(Math.min(h.dull, highest), t, 0.2);
  }
}

/** Shocks, as a moment of sound: the shape of an N, up at once, down slowly, up at once. */
function shock(c: BaseAudioContext, b: Bang, to: AudioNode, t: number): void {
  const buffer = c.createBuffer(1, Math.ceil(c.sampleRate * (b.count * b.apart + 0.4)), c.sampleRate);
  const d = buffer.getChannelData(0);
  const n = Math.floor(0.09 * c.sampleRate);
  for (let k = 0; k < b.count; k++) {
    const from = Math.floor(k * b.apart * c.sampleRate);
    for (let i = 0; i < n && from + i < d.length; i++) d[from + i]! += 1 - (2 * i) / n;
  }
  const s = c.createBufferSource(), g = c.createGain();
  s.buffer = buffer;
  g.gain.value = Math.min(0.95, 0.12 + b.pascal / 350);
  s.connect(g).connect(to);
  s.start(t);
}

/** What was heard at each picture of a film. */
export interface Note { heard: Heard | null; bangs: Bang[] }

/** The sound of a whole film, worked out faster than it plays. */
export async function soundtrack(notes: Note[], fps: number, volume = 0.7, rate = 48000): Promise<AudioBuffer> {
  const c = new OfflineAudioContext(1, Math.max(1, Math.ceil((notes.length / fps) * rate)), rate);
  const v = voice(c);
  v.out.gain.value = volume;
  notes.forEach((n, i) => {
    if (i % 3 === 0) speak(v, n.heard, i / fps, rate * 0.45); // ten times a second is enough for a voice that changes slowly
    for (const b of n.bangs) shock(c, b, v.out, i / fps);
  });
  return c.startRendering();
}

/** Plays it. One voice of noise through filters, and short shocks. */
export class Speaker {
  private ctx: AudioContext | null = null;
  private v: Voice | null = null;
  /** While a film is made nothing is played: what would be heard is written here. */
  tape: Note[] | null = null;
  private pending: Bang[] = [];
  on = true;
  volume = 0.7;
  /** The last level that was calculated for the place of the camera; null: nothing can be heard. */
  heard: Heard | null = null;
  bangs = 0;

  /** Sound may only begin after a click: called from one. */
  wake(): void {
    if (this.ctx) return void this.ctx.resume().catch(() => {});
    try {
      this.ctx = new AudioContext({ latencyHint: "playback" });
      this.v = voice(this.ctx);
    } catch {
      this.ctx = this.v = null; // no sound on this computer
    }
  }

  /** `all`: everything that is heard at this moment. */
  set(all: Heard[], playing: boolean): void {
    const loud = all.sort((x, y) => y.db - x.db)[0] ?? null;
    this.heard = loud ? { ...loud, db: 10 * Math.log10(all.reduce((s, x) => s + 10 ** (x.db / 10), 0)) } : null;
    if (this.tape) return;
    if (!this.ctx || !this.v) return;
    this.rest(!(this.on && playing && this.heard));
    const t = this.ctx.currentTime;
    this.v.out.gain.setTargetAtTime(this.on && playing ? this.volume : 0, t, 0.05);
    speak(this.v, this.on && playing ? this.heard : null, t, this.ctx.sampleRate * 0.45);
  }

  private quiet: ReturnType<typeof setTimeout> | null = null; // runs while there is nothing to hear
  /** While there is nothing to hear the computer is not made to work out silence. */
  private rest(silent: boolean): void {
    if (!this.ctx) return;
    if (!silent) {
      if (this.quiet) clearTimeout(this.quiet);
      this.quiet = null;
      if (this.ctx.state === "suspended") void this.ctx.resume().catch(() => {});
    } else this.quiet ??= setTimeout(() => { this.quiet = null; void this.ctx?.suspend().catch(() => {}); }, 2500); // the last thunder dies away first
  }

  /** At once and completely still: the window is hidden, or something else covers the world. */
  hush(): void {
    if (this.tape) return;
    this.heard = null;
    if (!this.ctx || !this.v || this.ctx.state !== "running") return;
    this.v.out.gain.cancelScheduledValues(this.ctx.currentTime);
    this.v.out.gain.value = 0;
    void this.ctx.suspend().catch(() => {});
  }

  /** Shocks that arrive now. */
  strike(b: Bang): void {
    this.bangs += 1;
    if (this.tape) this.pending.push(b);
    else if (this.ctx && this.v && this.on) {
      this.rest(false);
      this.v.out.gain.setTargetAtTime(this.volume, this.ctx.currentTime, 0.01);
      shock(this.ctx, b, this.v.out, 0);
    }
  }

  /** One more picture of a film. `sounds`: it runs as fast as the flight, so there is something to hear. */
  note(sounds: boolean): void {
    this.tape?.push({ heard: sounds && this.heard ? { ...this.heard } : null, bangs: sounds ? this.pending : [] });
    this.pending = [];
  }

  free(): void {
    void this.ctx?.close().catch(() => {});
    this.ctx = this.v = null;
  }
}
