/** Decides how much is drawn while something moves, from how long the last pictures took. What rests is always drawn in full. */

export interface Step {
  /** Sharpness while moving, as a share of the full number of pixels per side. */
  ratio: number;
  /** Corner shadows, cloud depth and fine blending while moving. */
  extras: boolean;
}

export const STEPS: Step[] = [
  { ratio: 1, extras: true },
  { ratio: 1, extras: false },
  { ratio: 0.85, extras: false },
  { ratio: 0.72, extras: false },
  { ratio: 0.6, extras: false },
  { ratio: 0.5, extras: false },
  { ratio: 0.42, extras: false },
];

const SLOW = 26; // ms: below some 40 pictures a second, looking around stops feeling smooth
const QUICK = 18.5;
const AWFUL = 55;

export class Pace {
  private times: number[] = [];
  private quick = 0;
  /** How long it must go well before more is tried again; doubles whenever trying was a mistake. */
  private patience = 90;
  private tried = -1;
  private since = 0;

  constructor(public level = 1) {
    this.level = Math.max(0, Math.min(STEPS.length - 1, Math.round(level)));
  }

  get step(): Step {
    return STEPS[this.level]!;
  }

  /** `ms`: time between two pictures drawn in a row. Returns true when the level changed. */
  feed(ms: number): boolean {
    if (ms > 500 || ms <= 0) return false; // a pause, not a picture
    this.since++;
    this.times.push(ms);
    if (this.times.length > 9) this.times.shift();
    if (this.times.length < 9) return false;
    const middle = [...this.times].sort((a, b) => a - b)[4]!;
    if (middle > SLOW && this.level < STEPS.length - 1) {
      if (this.level === this.tried && this.since < 240) this.patience = Math.min(3600, this.patience * 2);
      this.move(this.level + (middle > AWFUL ? 2 : 1));
      return true;
    }
    this.quick = middle < QUICK ? this.quick + 1 : 0;
    if (this.quick > this.patience && this.level > 0) {
      this.tried = this.level - 1;
      this.move(this.level - 1);
      return true;
    }
    return false;
  }

  private move(to: number): void {
    this.level = Math.min(STEPS.length - 1, to);
    this.times = [];
    this.quick = 0;
    this.since = 0;
  }
}
