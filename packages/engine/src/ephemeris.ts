/** Positions and rotations of the worlds, blended from samples the back end computed (D-16). */

import { Q4, V3, add, hermite, slerp } from "./math";

interface Track {
  id: string;
  parent: string | null;
  status: "ok" | "no_data" | "too_fast";
  spin?: "too_fast";
  position?: { count: number; offset: number };
  rotation?: { count: number; offset: number };
}

interface Header {
  start: number;
  end: number;
  manifest: string;
  bodies: Track[];
}

export function unpack<T>(buffer: ArrayBuffer): { header: T; data: Float64Array } {
  const n = new DataView(buffer).getUint32(0, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, n))) as T;
  return { header, data: new Float64Array(buffer.slice(4 + n)) };
}

export class Window {
  readonly start: number;
  readonly end: number;
  readonly manifest: string;
  private tracks = new Map<string, Track>();

  constructor(
    header: Header,
    private data: Float64Array,
  ) {
    this.start = header.start;
    this.end = header.end;
    this.manifest = header.manifest;
    for (const b of header.bodies) this.tracks.set(b.id, b);
  }

  static read(buffer: ArrayBuffer): Window {
    const { header, data } = unpack<Header>(buffer);
    return new Window(header, data);
  }

  status(id: string): Track["status"] {
    return this.tracks.get(id)?.status ?? "no_data";
  }

  /** Relative to the parent, J2000 axes, metres. */
  relative(id: string, t: number): V3 | null {
    const b = this.tracks.get(id);
    if (!b) return null;
    if (!b.parent) return [0, 0, 0];
    if (!b.position) return null;
    const { count, offset } = b.position;
    const h = (this.end - this.start) / (count - 1);
    const f = (t - this.start) / h;
    const i = Math.min(count - 2, Math.max(0, Math.floor(f)));
    const d = this.data;
    const o = offset + i * 6;
    return hermite(
      [d[o]!, d[o + 1]!, d[o + 2]!],
      [d[o + 3]!, d[o + 4]!, d[o + 5]!],
      [d[o + 6]!, d[o + 7]!, d[o + 8]!],
      [d[o + 9]!, d[o + 10]!, d[o + 11]!],
      h,
      f - i,
    );
  }

  /** From the Sun's centre. */
  absolute(id: string, t: number): V3 | null {
    let at: V3 = [0, 0, 0];
    let b = this.tracks.get(id);
    while (b?.parent) {
      const r = this.relative(b.id, t);
      if (!r) return null;
      at = add(at, r);
      b = this.tracks.get(b.parent);
    }
    return b ? at : null;
  }

  /** World axes to J2000. */
  rotation(id: string, t: number): Q4 | null {
    const b = this.tracks.get(id);
    if (!b?.rotation) return null;
    const { count, offset } = b.rotation;
    const f = ((t - this.start) / (this.end - this.start)) * (count - 1);
    const i = Math.min(count - 2, Math.max(0, Math.floor(f)));
    const o = offset + i * 4;
    const d = this.data;
    return slerp([d[o]!, d[o + 1]!, d[o + 2]!, d[o + 3]!], [d[o + 4]!, d[o + 5]!, d[o + 6]!, d[o + 7]!], f - i);
  }
}

/** Keeps a window around the current moment, fetching the next one before this one runs out. */
export class Ephemeris {
  current: Window | null = null;
  /** The last windows, so that a clock that starts again, or a flight that ends, finds its place at once. */
  private kept: Window[] = [];
  private pending: { start: number; end: number } | null = null;
  private failedAt = Number.NEGATIVE_INFINITY; // real time of the last failure
  private down = false;
  /** The dates between which the worlds' positions are known. */
  limits: [number, number] = [Number.NEGATIVE_INFINITY, Number.POSITIVE_INFINITY];
  onError: (message: string) => void = () => {};

  constructor(private fetchWindow: (start: number, end: number) => Promise<ArrayBuffer>) {}

  /** The window to use at time t, or null while waiting. `rate` is simulated seconds per real second. */
  at(t: number, rate: number): Window | null {
    const ahead = Math.max(1800, Math.abs(rate) * 25);
    const fits = (k: Window): boolean => t >= k.start && t <= k.end && k.end - k.start <= ahead * 14;
    if (!this.current || !fits(this.current)) this.current = this.kept.find(fits) ?? this.current;
    const w = this.current;
    const inside = w !== null && t >= w.start && t <= w.end;
    const left = !w ? 0 : rate >= 0 ? w.end - t : t - w.start;
    // a window much longer than needed drops fast moons, so it is also replaced when time slows down
    const tooLong = w !== null && w.end - w.start > ahead * 14;
    const atEdge = w !== null && (rate >= 0 ? w.end >= this.limits[1] - 1 : w.start <= this.limits[0] + 1);
    if (!inside || (left < Math.abs(rate) * 8 && !atEdge) || tooLong) this.request(t, rate, ahead);
    return inside ? w : null;
  }

  private keep(w: Window): void {
    this.kept = [w, ...this.kept.filter((k) => k !== w)].slice(0, 6);
  }

  /** Have the positions round a moment ready before it is shown. */
  async ready(t: number): Promise<void> {
    if (this.kept.some((k) => t >= k.start && t <= k.end)) return;
    try {
      this.keep(Window.read(await this.fetchWindow(t - 450, t + 1800)));
    } catch {
      // asked again, and complained about, once the moment is shown
    }
  }

  private request(t: number, rate: number, ahead: number): void {
    const start = rate >= 0 ? t - ahead * 0.25 : t - ahead;
    const end = rate >= 0 ? t + ahead : t + ahead * 0.25;
    if (this.pending && t >= this.pending.start && t <= this.pending.end) return;
    if (this.pending === null && performance.now() - this.failedAt < 3000) return; // the server does not answer: ask again calmly
    const mine = { start, end };
    this.pending = mine;
    this.fetchWindow(start, end)
      .then((b) => {
        if (this.pending === mine) {
          this.keep(this.current = Window.read(b));
          this.pending = null;
          this.down = false;
        }
      })
      .catch((e: unknown) => {
        if (this.pending === mine) {
          this.pending = null;
          this.failedAt = performance.now();
          if (!this.down) this.onError(e instanceof TypeError ? "Cortexa does not answer. If you closed it, open it again from the launcher." : e instanceof Error ? e.message : String(e));
          this.down = true; // said once, not every three seconds
        }
      });
  }
}
