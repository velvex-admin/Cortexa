/** The date that stands still (D-79): a clock for every world, and daylight on Earth that only a button ends. */

import { eastNorthUp } from "./geo";
import { DEG, RAD, V3, add, clamp, cross, dot, len, lerp, mul, smooth, sub, unit } from "./math";

/** What the back end says about the standing day. */
export interface Held {
  date: string;
  /** The moment (TDB seconds past J2000) at which the planets are held. */
  epoch: number;
  note: string;
  /** How long each clock runs before it starts again, in seconds. */
  lengths: Record<string, number>;
  /** Whose clock a world goes by. */
  kept_by: Record<string, string>;
  /** The other planets: only points of light. */
  lights: { name: string; position: V3; magnitude: Record<string, number> }[];
}

/**
 * Time as it is shown. The clock of a world runs through one of its days and starts again, so the date never changes.
 * A flight or a journey leaves these clocks and runs on plain, continuing time; afterwards the world stands as it stood.
 */
export class Clock {
  private real: number;
  private ran: Record<string, number> = {};
  private away: number | null = null;
  world = "earth";
  rate = 1;
  playing = true;

  constructor(private held: Held, private seconds: () => number = () => performance.now() / 1000) {
    this.real = seconds();
  }

  private get since(): number {
    return this.playing ? (this.seconds() - this.real) * this.rate : 0;
  }

  /** The astronomical moment shown. */
  get now(): number {
    if (this.away !== null) return this.away + this.since;
    const length = this.held.lengths[this.world]!;
    const t = (this.ran[this.world] ?? 0) + this.since;
    return this.held.epoch + (((t % length) + length) % length);
  }

  /** Continuing time, which never starts again: what is in orbit goes by it. */
  get steady(): number {
    return this.away !== null ? this.away + this.since : this.held.epoch + (this.ran[this.world] ?? 0) + this.since;
  }

  /** Is a flight or a journey being shown? */
  get free(): boolean {
    return this.away !== null;
  }

  private settle(): void {
    if (this.away !== null) this.away += this.since;
    else this.ran[this.world] = (this.ran[this.world] ?? 0) + this.since;
    this.real = this.seconds();
  }

  change(rate: number, playing: boolean): void {
    this.settle();
    this.rate = rate;
    this.playing = playing;
  }

  /** The clock by which a world goes. */
  of(body: string): string {
    return this.held.kept_by[body] ?? "earth";
  }

  /** Look at another world: its clock runs on from where it was left, the others stand. */
  face(body: string): void {
    this.settle();
    this.world = this.of(body);
  }

  /** The moment another world would show. */
  at(body: string): number {
    const w = this.of(body);
    if (w === this.world && this.away === null) return this.now;
    const length = this.held.lengths[w]!;
    return this.held.epoch + ((((this.ran[w] ?? 0) % length) + length) % length);
  }

  /** Put this world's clock at a point of its day. */
  turn(elapsed: number): void {
    this.settle();
    this.ran[this.world] = elapsed;
  }

  /** Leave the standing day for a flight or a journey, or move within it. */
  leave(t: number): void {
    this.settle();
    this.away = t;
  }

  back(): void {
    this.settle();
    this.away = null;
  }
}

/** Turn one direction towards another by a share of the way. */
export function towards(a: V3, b: V3, share: number): V3 {
  const angle = Math.acos(clamp(dot(a, b), -1, 1));
  if (angle < 1e-6 || share <= 0) return a;
  let side = sub(b, mul(a, dot(a, b)));
  if (len(side) < 1e-6) side = cross(a, Math.abs(a[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]);
  side = unit(side);
  return add(mul(a, Math.cos(angle * share)), mul(side, Math.sin(angle * share)));
}

/**
 * Where the Sun is drawn over Earth, in Earth's own axes, for a camera at `eye`: about 42 degrees high near the ground and
 * nearly overhead from space, so that it is broad daylight wherever one looks. At night it stands behind the Earth instead.
 */
export function daylight(eye: V3, radius: number, night: number): V3 {
  const up = unit(eye);
  const away = smooth(0.002, 1.5, len(eye) / radius - 1);
  const zenith = lerp(lerp(48, 14, away), lerp(115, 166, away), night) * RAD;
  const lat = Math.asin(clamp(up[2], -1, 1)) * DEG;
  const { e, n } = eastNorthUp(lat, Math.atan2(up[1], up[0]) * DEG);
  // from the east and from the side of the equator; near a pole, where east runs in circles, from one fixed side
  let side = unit(add(mul(e, 0.8), mul(n, clamp(-lat / 8, -1, 1))));
  const pole = smooth(86, 89.5, Math.abs(lat));
  if (pole > 0) side = towards(side, unit(sub([1, 0, 0], mul(up, up[0]))), pole);
  return add(mul(up, Math.cos(zenith)), mul(side, Math.sin(zenith)));
}
