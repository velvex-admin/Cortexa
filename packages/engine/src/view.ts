/** The camera: where it looks, how it is steered, and how it travels between worlds. */

import { wall } from "./wall";
import { Shape, along, eastNorthUp, locate, meet, normal, place, within } from "./geo";
import { Q4, RAD, DEG, V3, add, basis, clamp, conj, dot, len, lerp, mul, qmul, rotate, slerp, smooth, sub, unit, wrap180 } from "./math";

export interface Pose {
  body: string;
  lat: number;
  lon: number;
  /** Metres from the point looked at. */
  range: number;
  heading: number;
  tilt: number;
  /** Extra height of the point looked at above the ground. */
  lift: number;
}

export interface Walk {
  lat: number;
  lon: number;
  height: number; // of the feet above the ground
  speed: number; // upward
  heading: number;
  pitch: number;
}

/** What the camera needs to know about the worlds. */
export interface Stage {
  shape(body: string): Shape;
  /** Centre relative to the Sun. */
  centre(body: string): V3 | null;
  turn(body: string): Q4;
  ground(body: string, lat: number, lon: number): number;
  /** Let the clock of another world take over before the camera crosses to it. */
  face(body: string): Promise<void>;
}

const NEAREST = 4;
const FARTHEST = 1.2e13;
const EYE = 1.7;
const FOV = 42 * RAD;

interface Move {
  from: Pose;
  to: Pose;
  start: number;
  time: number;
  hump: number;
  orient: Q4 | null; // the view before this move, when the target world changed
  done: (arrived: boolean) => void;
}

export class View {
  pose: Pose = { body: "earth", lat: 20, lon: 30, range: 2.2e7, heading: 0, tilt: 0, lift: 0 };
  walk: Walk | null = null;
  /** Follow something that moves, such as a rocket; gives its place in the world's own axes. */
  /** How far below the thing followed the view points, in shares of the distance: it then stands above the controls at the foot of the picture. */
  sink = 0;
  follow: (() => { lat: number; lon: number; height: number } | null) | null = null;
  gravity = 9.81;
  fov = FOV;
  width = 1;
  height = 1;

  /** Results of the last `solve`, relative to the focused world's centre, J2000 axes. */
  at: V3 = [0, 0, 1];
  turn: Q4 = [0, 0, 0, 1];
  /** The same position in the world's own axes, for the terrain. */
  local: V3 = [0, 0, 1];
  above = 1;

  private frozen: Q4 | null = null; // when far away the view no longer turns with the world
  private move: Move | null = null;
  private wish = 0; // range being zoomed to
  private trips = 0; // counts the orders to travel, so that an old one is not carried out late
  private spin = { x: 0, y: 0 };
  private keys = new Set<string>();
  private hold: { x: number; y: number; mode: "pan" | "tilt" | "look" } | null = null;
  private touches = new Map<number, { x: number; y: number }>();
  private pinch: { gap: number; angle: number; y: number } | null = null;
  private zoomAt: { x: number; y: number } | null = null;
  private last = wall.now();
  /** Set by the engine: true while something else (placing a structure) uses the pointer. */
  busy = false;
  onChange: () => void = () => {};
  onWalkEnd: () => void = () => {};

  constructor(
    private stage: Stage,
    private canvas: HTMLElement,
    private above_: HTMLElement | null = null,
  ) {
    this.wish = this.pose.range;
    this.listen();
  }

  get moving(): boolean {
    return this.move !== null || (this.walk === null && Math.abs(this.wish / this.pose.range - 1) > 1e-3) || Math.hypot(this.spin.x, this.spin.y) > 0.02 || this.keys.size > 0 || (this.walk !== null && (this.walk.height > 0 || this.walk.speed !== 0));
  }

  /** Is a finger or a button down on the picture? */
  get holding(): boolean {
    return this.hold !== null;
  }

  get travelling(): boolean {
    return this.move !== null;
  }

  private maxTilt(range: number): number {
    const r = this.stage.shape(this.pose.body).a;
    return lerp(88, 0, smooth(Math.log(0.12), Math.log(2.6), Math.log(range / r)));
  }

  /** World axes to J2000, held still when far away. */
  private axes(): Q4 {
    return this.frozen ?? this.stage.turn(this.pose.body);
  }

  private settleFrame(): void {
    const { body, range } = this.pose;
    const far = range > this.stage.shape(body).a * 6 && !this.follow;
    if (far && !this.frozen) {
      if (this.stage.centre(body)) this.frozen = this.stage.turn(body); // not before it is known which way the world is turned
    }
    else if (!far && this.frozen) {
      const p = rotate(conj(this.stage.turn(body)), rotate(this.frozen, normal(this.pose.lat, this.pose.lon)));
      this.pose.lat = Math.asin(clamp(p[2], -1, 1)) * DEG;
      this.pose.lon = Math.atan2(p[1], p[0]) * DEG;
      this.frozen = null;
    }
  }

  /** The place looked at, as map coordinates that turn with the world. */
  target(): { body: string; lat: number; lon: number } {
    if (this.walk) return { body: this.pose.body, lat: this.walk.lat, lon: this.walk.lon };
    if (!this.frozen) return { body: this.pose.body, lat: this.pose.lat, lon: this.pose.lon };
    const p = rotate(conj(this.stage.turn(this.pose.body)), rotate(this.frozen, normal(this.pose.lat, this.pose.lon)));
    return { body: this.pose.body, lat: Math.asin(clamp(p[2], -1, 1)) * DEG, lon: Math.atan2(p[1], p[0]) * DEG };
  }

  // -- travelling ------------------------------------------------------------------------------

  /** Fly somewhere. Resolves to false when the owner stopped it or went elsewhere: what was to follow must then not happen. */
  go(to: Partial<Pose> & { body?: string }, seconds?: number): Promise<boolean> {
    this.trips++;
    this.walk = null;
    this.follow = null;
    this.spin = { x: 0, y: 0 };
    this.move?.done(false);
    this.move = null;
    this.solve(0);
    const body = to.body ?? this.pose.body;
    const shape = this.stage.shape(body);
    const end: Pose = { body, lat: to.lat ?? (body === this.pose.body ? this.pose.lat : 12), lon: to.lon ?? this.pose.lon, range: to.range ?? shape.a * 2.6, heading: to.heading ?? 0, tilt: to.tilt ?? 0, lift: to.lift ?? 0 };
    if (body !== this.pose.body) {
      const from = this.stage.centre(this.pose.body);
      const next = this.stage.centre(body);
      if (from && next) {
        const near = this.stage.shape(this.pose.body).a;
        const lifted = this.pose.range < near * 2.5 && this.above < near * 2;
        const mine = ++this.trips;
        const cross = (): Promise<boolean> => this.stage.face(body).then(() => (mine === this.trips ? this.cross(end, seconds) : false));
        if (lifted) return this.along({ ...this.pose, range: near * 4, tilt: 0, lift: 0 }, 1.5).then((ok) => (ok ? cross() : false));
        return cross();
      }
      this.pose = { ...end };
      this.wish = end.range;
      this.frozen = null;
      return Promise.resolve(true);
    }
    // arriving at a named place: the lon given is a map position, so turn with the world again
    if (this.frozen && to.lat !== undefined) {
      const t = this.target();
      this.frozen = null;
      this.pose.lat = t.lat;
      this.pose.lon = t.lon;
    }
    const angle = along(this.pose, end, 1).angle * shape.a;
    const time = seconds ?? clamp(0.9 + Math.log10(1 + angle / 2e4) * 0.7 + Math.abs(Math.log(this.pose.range / end.range)) * 0.16, 0.9, 5);
    return this.along(end, time);
  }

  private along(end: Pose, time: number): Promise<boolean> {
    const r = this.stage.shape(end.body).a;
    const from = { ...this.pose };
    const d = along(from, end, 1).angle * r;
    const peak = Math.min(d * 0.55, r * 2.2);
    const base = Math.sqrt(from.range * end.range);
    return new Promise((done) => {
      this.move = { from, to: end, start: wall.now(), time, hump: Math.max(0, Math.log(peak / base)), orient: null, done };
      this.onChange();
    });
  }

  /** Change to another world without the picture jumping: same place in space, then fly there. */
  private cross(end: Pose, seconds?: number): Promise<boolean> {
    this.solve(0);
    const from = this.stage.centre(this.pose.body)!;
    const next = this.stage.centre(end.body)!;
    const at = sub(add(from, this.at), next);
    const orient = this.turn;
    const turn = this.stage.turn(end.body);
    const p = rotate(conj(turn), at);
    const shape = this.stage.shape(end.body);
    const here = locate(shape, p);
    this.pose = { body: end.body, lat: clamp(here.lat, -89.9, 89.9), lon: here.lon, range: Math.max(NEAREST, len(at) - shape.a), heading: 0, tilt: 0, lift: 0 };
    this.wish = this.pose.range;
    this.frozen = turn;
    // stop above the same side we come from unless a place was asked for
    const distance = Math.abs(Math.log(this.pose.range / end.range));
    const time = seconds ?? clamp(2.6 + distance * 0.22, 2.8, 5.5);
    return new Promise((done) => {
      this.move = { from: { ...this.pose }, to: end, start: wall.now(), time, hump: 0, orient, done };
      this.onChange();
    });
  }

  /** Put the camera somewhere at once (opening a saved world). */
  put(p: Pose): void {
    this.trips++;
    this.move?.done(false);
    this.move = null;
    this.follow = null;
    this.walk = null;
    this.pose = { ...p };
    this.wish = p.range;
    this.frozen = null;
    this.settleFrame();
    this.onChange();
  }

  zoom(factor: number, at: { x: number; y: number } | null = null): void {
    if (this.walk) return;
    this.stop();
    this.wish = clamp(this.wish * factor, NEAREST, FARTHEST);
    this.zoomAt = factor < 1 ? at : null;
    this.onChange();
  }

  /** Come this near and no nearer, whatever distance was on its way before. `at once`: without the way there. */
  approach(range: number, atOnce = false): void {
    if (this.walk) return;
    this.stop();
    this.wish = clamp(range, NEAREST, FARTHEST);
    if (atOnce) this.pose.range = this.wish;
    this.zoomAt = null;
    this.onChange();
  }

  /** The distance that is being taken up. */
  get wanted(): number {
    return this.wish;
  }

  stop(): void {
    this.trips++;
    if (!this.move) return;
    const m = this.move;
    this.move = null;
    m.done(false);
    this.wish = this.pose.range;
  }

  northUp(): void {
    if (this.walk) return;
    void this.go({ ...this.pose, ...this.target(), heading: 0, tilt: 0 }, 0.8);
  }

  startWalk(lat: number, lon: number): void {
    this.stop();
    this.follow = null;
    this.frozen = null;
    this.walk = { lat, lon, height: 0, speed: 0, heading: this.pose.heading, pitch: 0 };
    this.keys.clear();
    this.onChange();
  }

  endWalk(): void {
    if (!this.walk) return;
    const w = this.walk;
    this.walk = null;
    this.pose = { body: this.pose.body, lat: w.lat, lon: w.lon, range: 60, heading: w.heading, tilt: 70, lift: 0 };
    this.wish = 400;
    this.onWalkEnd();
    this.onChange();
  }

  // -- each frame -----------------------------------------------------------------------------------

  /** Advance by `dt` seconds and work out the camera's position and direction. */
  step(): void {
    const now = wall.now();
    const dt = clamp((now - this.last) / 1000, 0, 0.1);
    this.last = now;
    if (this.move) this.advance(now);
    else if (!this.walk) this.drift(dt);
    if (!this.move) this.settleFrame();
    this.solve(dt);
  }

  private advance(now: number): void {
    const m = this.move!;
    const t = clamp((now - m.start) / 1000 / m.time, 0, 1);
    const e = t * t * t * (t * (6 * t - 15) + 10);
    const k = m.orient ? smooth(0.0, 1, t) : e;
    const a = m.from;
    const b = m.to;
    const p = this.pose;
    const path = m.orient ? smooth(0.25, 1, t) : e;
    let goal: { lat: number; lon: number } = b;
    if (this.frozen) {
      // the destination turns with its world while the view does not
      const g = rotate(conj(this.frozen), rotate(this.stage.turn(b.body), normal(b.lat, b.lon)));
      goal = { lat: Math.asin(clamp(g[2], -1, 1)) * DEG, lon: Math.atan2(g[1], g[0]) * DEG };
    }
    const q = along(a, goal, path);
    p.lat = q.lat;
    p.lon = q.lon;
    p.range = Math.exp(lerp(Math.log(a.range), Math.log(b.range), k) + m.hump * Math.sin(Math.PI * k));
    p.heading = a.heading + wrap180(b.heading - a.heading) * e;
    p.tilt = lerp(a.tilt, b.tilt, e);
    p.lift = lerp(a.lift, b.lift, e);
    this.wish = p.range;
    if (t >= 1) {
      this.move = null;
      this.frozen = null;
      this.pose = { ...b };
      this.wish = b.range;
      m.done(true);
    }
  }

  private drift(dt: number): void {
    const p = this.pose;
    const ease = 1 - Math.exp(-dt * 11);
    if (Math.abs(this.wish / p.range - 1) > 1e-4) {
      const before = p.range;
      p.range = Math.exp(lerp(Math.log(p.range), Math.log(this.wish), ease));
      if (this.zoomAt && p.range < before && !this.follow) {
        const aim = this.pick(this.zoomAt.x, this.zoomAt.y);
        if (aim) {
          const share = clamp(1 - p.range / before, 0, 1);
          const here = this.frozen ? null : along(p, aim, share);
          if (here && here.angle < 0.9) {
            p.lat = here.lat;
            p.lon = here.lon;
          }
        }
      }
    } else p.range = this.wish;
    const drag = Math.exp(-dt * 5);
    if (!this.hold && Math.hypot(this.spin.x, this.spin.y) > 0.02) {
      this.pan(this.spin.x * dt * 60, this.spin.y * dt * 60);
      this.spin.x *= drag;
      this.spin.y *= drag;
    }
    if (this.keys.size) {
      const s = this.height * 0.75 * dt;
      const k = (c: string): number => (this.keys.has(c) ? 1 : 0);
      const x = k("KeyA") + k("ArrowLeft") - k("KeyD") - k("ArrowRight");
      const y = k("KeyW") + k("ArrowUp") - k("KeyS") - k("ArrowDown");
      if (x || y) this.pan(x * s, y * s);
      const z = k("Equal") + k("NumpadAdd") - k("Minus") - k("NumpadSubtract");
      if (z) this.wish = clamp(this.wish * Math.exp(-z * dt * 1.8), NEAREST, FARTHEST);
      p.heading += (k("KeyE") - k("KeyQ")) * dt * 60;
      p.tilt = clamp(p.tilt + (k("KeyR") - k("KeyF")) * dt * 45, 0, this.maxTilt(p.range));
    }
  }

  private pan(dx: number, dy: number): void {
    if (this.follow) {
      this.turnBy(dx, dy);
      return;
    }
    const p = this.pose;
    const r = this.stage.shape(p.body).a;
    const scale = (2 * Math.tan(this.fov / 2) * Math.max(p.range, 2)) / this.height;
    const tilt = Math.min(p.tilt, this.maxTilt(p.range)) * RAD;
    const h = p.heading * RAD;
    const east = -dx * scale;
    const north = (dy * scale) / Math.max(0.28, Math.cos(tilt));
    const cap = (0.42 * RAD * r * Math.hypot(dx, dy)) / Math.max(1e-9, Math.hypot(east, north));
    const k = Math.min(1, cap);
    const e = (east * Math.cos(h) + north * Math.sin(h)) * k;
    const n = (north * Math.cos(h) - east * Math.sin(h)) * k;
    p.lat = clamp(p.lat + (n / r) * DEG, -89.95, 89.95);
    p.lon = wrap180(p.lon + ((e / r) * DEG) / Math.max(0.02, Math.cos(p.lat * RAD)));
  }

  private turnBy(dx: number, dy: number): void {
    const p = this.pose;
    p.heading = (((p.heading + dx * 0.28) % 360) + 360) % 360;
    p.tilt = clamp(Math.min(p.tilt, this.maxTilt(p.range)) - dy * 0.24, 0, this.follow ? 100 : this.maxTilt(p.range));
  }

  private solve(dt: number): void {
    if (this.walk) {
      this.stride(dt);
      return;
    }
    const p = this.pose;
    const s = this.stage.shape(p.body);
    let lift = p.lift;
    if (this.follow) {
      const f = this.follow();
      if (f) {
        p.lat = f.lat;
        p.lon = f.lon;
        lift = f.height;
      }
    } else {
      const g = this.target(); // while the view is held still the map turns beneath it
      lift += this.stage.ground(p.body, g.lat, g.lon);
    }
    const { e, n, u } = eastNorthUp(p.lat, p.lon);
    const t = (this.follow ? p.tilt : Math.min(p.tilt, this.maxTilt(p.range))) * RAD;
    const h = p.heading * RAD;
    const ahead = add(mul(n, Math.cos(h)), mul(e, Math.sin(h)));
    const off = sub(mul(u, Math.cos(t)), mul(ahead, Math.sin(t)));
    let at = add(place(s, p.lat, p.lon, lift), mul(off, p.range));
    const up = add(mul(u, Math.sin(t)), mul(ahead, Math.cos(t)));
    if (this.follow && this.sink) at = add(at, mul(up, -this.sink * p.range));
    const own = (d: V3): V3 => (this.frozen ? rotate(conj(this.stage.turn(p.body)), rotate(this.frozen, d)) : d);
    const spot = locate(s, own(at));
    this.above = spot.height - this.stage.ground(p.body, spot.lat, spot.lon);
    if (this.above < 2) {
      const n = normal(spot.lat, spot.lon);
      at = add(at, mul(this.frozen ? rotate(conj(this.frozen), rotate(this.stage.turn(p.body), n)) : n, 2 - this.above));
      this.above = 2;
    }
    const back = off;
    const right = unit([up[1] * back[2] - up[2] * back[1], up[2] * back[0] - up[0] * back[2], up[0] * back[1] - up[1] * back[0]]);
    this.finish(at, basis(right, up, back));
  }

  private finish(at: V3, q: Q4): void {
    const f = this.axes();
    this.at = rotate(f, at);
    this.turn = qmul(f, q);
    if (this.move?.orient) {
      const t = clamp((wall.now() - this.move.start) / 1000 / this.move.time, 0, 1);
      this.turn = slerp(this.move.orient, this.turn, smooth(0, 0.42, t));
    }
    this.local = this.frozen ? rotate(conj(this.stage.turn(this.pose.body)), this.at) : at;
  }

  private stride(dt: number): void {
    const w = this.walk!;
    const s = this.stage.shape(this.pose.body);
    const k = (...c: string[]): number => (c.some((x) => this.keys.has(x)) ? 1 : 0);
    const f = k("KeyW", "ArrowUp") - k("KeyS", "ArrowDown");
    const r = k("KeyD") - k("KeyA");
    w.heading += (k("ArrowRight", "KeyE") - k("ArrowLeft", "KeyQ")) * dt * 75;
    const pace = (k("ShiftLeft", "ShiftRight") ? 14 : 3.2) * dt;
    const h = w.heading * RAD;
    const before = this.stage.ground(this.pose.body, w.lat, w.lon);
    if (f || r) {
      const e = (Math.sin(h) * f + Math.cos(h) * r) * pace;
      const n = (Math.cos(h) * f - Math.sin(h) * r) * pace;
      const { e: E, n: N } = eastNorthUp(w.lat, w.lon);
      const q = locate(s, add(place(s, w.lat, w.lon, 0), add(mul(E, e), mul(N, n))));
      w.lat = q.lat;
      w.lon = q.lon;
    }
    const ground = this.stage.ground(this.pose.body, w.lat, w.lon);
    if (w.height > 0 || w.speed > 0) {
      w.height += before - ground + w.speed * dt - 0.5 * this.gravity * dt * dt;
      w.speed -= this.gravity * dt;
      if (w.height <= 0) {
        w.height = 0;
        w.speed = 0;
      }
    }
    const { e, n, u } = eastNorthUp(w.lat, w.lon);
    const ahead = add(mul(n, Math.cos(h)), mul(e, Math.sin(h)));
    const p = w.pitch * RAD;
    const look = add(mul(ahead, Math.cos(p)), mul(u, Math.sin(p)));
    const up = sub(mul(u, Math.cos(p)), mul(ahead, Math.sin(p)));
    const right = sub(mul(e, Math.cos(h)), mul(n, Math.sin(h)));
    this.above = EYE + w.height;
    this.pose.lat = w.lat;
    this.pose.lon = w.lon;
    this.pose.range = 60;
    this.pose.heading = w.heading;
    this.finish(place(s, w.lat, w.lon, ground + EYE + w.height), basis(right, up, mul(look, -1)));
  }

  jump(): void {
    if (this.walk && this.walk.height === 0) this.walk.speed = 3.1;
  }

  // -- pointing -----------------------------------------------------------------------------------------

  /** Direction (world's own axes) under a point of the canvas. */
  ray(x: number, y: number): V3 {
    const t = Math.tan(this.fov / 2);
    const v = unit([((2 * x) / this.width - 1) * t * (this.width / this.height), (1 - (2 * y) / this.height) * t, -1]);
    return rotate(conj(this.stage.turn(this.pose.body)), rotate(this.turn, v));
  }

  /** The ground under a point of the canvas, on the focused world. */
  pick(x: number, y: number): { lat: number; lon: number; height: number; distance: number } | null {
    const s = this.stage.shape(this.pose.body);
    const d = this.ray(x, y);
    const o = this.local;
    const top = 9500;
    const start = within(s, o, top) ? o : meet(s, o, d, top);
    if (!start) return null;
    let t = len(sub(start, o));
    let last = t;
    const clear = (k: number): number => {
      const q = locate(s, add(o, mul(d, k)));
      return q.height - this.stage.ground(this.pose.body, q.lat, q.lon);
    };
    for (let i = 0; i < 220; i++) {
      const c = clear(t);
      if (c <= 0) {
        let a = last;
        let b = t;
        for (let j = 0; j < 24; j++) {
          const m = (a + b) / 2;
          if (clear(m) > 0) a = m;
          else b = m;
        }
        const q = locate(s, add(o, mul(d, b)));
        return { lat: q.lat, lon: q.lon, height: this.stage.ground(this.pose.body, q.lat, q.lon), distance: b };
      }
      last = t;
      t += Math.max(c * 0.7, t * 0.0015, 0.3);
      if (dot(add(o, mul(d, t)), d) > 0 && c > top) return null;
    }
    return null;
  }

  // -- hands ---------------------------------------------------------------------------------------------

  private listen(): void {
    const c = this.canvas;
    let went = 0; // when the present journey was asked for by a click
    c.addEventListener("contextmenu", (e) => e.preventDefault());
    c.addEventListener("pointerdown", (e) => {
      this.touches.set(e.pointerId, { x: e.offsetX, y: e.offsetY });
      if (this.busy && e.button === 0) return;
      // the second press of a double click must not stop the journey the first one began
      if (this.move && e.button === 0 && wall.now() - this.move.start < 600 && e.timeStamp - went < 500) return;
      went = e.timeStamp;
      c.setPointerCapture(e.pointerId);
      this.stop();
      this.spin = { x: 0, y: 0 };
      const other = e.button === 2 || e.button === 1 || e.ctrlKey || e.shiftKey;
      this.hold = { x: e.offsetX, y: e.offsetY, mode: this.walk ? "look" : other ? "tilt" : "pan" };
      if (this.touches.size === 2) this.pinch = this.fingers();
    });
    c.addEventListener("pointermove", (e) => {
      if (this.touches.has(e.pointerId)) this.touches.set(e.pointerId, { x: e.offsetX, y: e.offsetY });
      if (this.pinch && this.touches.size === 2) {
        const f = this.fingers();
        this.wish = this.pose.range = clamp((this.pose.range * this.pinch.gap) / Math.max(10, f.gap), NEAREST, FARTHEST);
        this.pose.heading -= wrap180(f.angle - this.pinch.angle);
        this.pose.tilt = clamp(this.pose.tilt - (f.y - this.pinch.y) * 0.25, 0, this.maxTilt(this.pose.range));
        this.pinch = f;
        this.onChange();
        return;
      }
      if (!this.hold) return;
      const dx = e.offsetX - this.hold.x;
      const dy = e.offsetY - this.hold.y;
      this.hold.x = e.offsetX;
      this.hold.y = e.offsetY;
      if (this.hold.mode === "look" && this.walk) {
        this.walk.heading -= dx * 0.13;
        this.walk.pitch = clamp(this.walk.pitch + dy * 0.13, -80, 85);
      } else if (this.hold.mode === "tilt") this.turnBy(dx, dy);
      else {
        this.pan(dx, dy);
        this.spin = { x: this.spin.x * 0.4 + dx * 0.6, y: this.spin.y * 0.4 + dy * 0.6 };
      }
      this.onChange();
    });
    const end = (e: PointerEvent): void => {
      this.touches.delete(e.pointerId);
      this.pinch = null;
      this.hold = null;
      this.onChange();
    };
    c.addEventListener("pointerup", end);
    c.addEventListener("pointercancel", end);
    const roll = (e: WheelEvent): void => {
      e.preventDefault();
      const unit_ = e.deltaMode === 1 ? 18 : 1;
      const box = c.getBoundingClientRect(); // the pointer may be over a name, which lies above the picture
      this.zoom(Math.exp(clamp(e.deltaY * unit_, -160, 160) * (e.ctrlKey ? 0.009 : 0.0021)), { x: e.clientX - box.left, y: e.clientY - box.top });
    };
    c.addEventListener("wheel", roll, { passive: false });
    this.above_?.addEventListener("wheel", roll, { passive: false });
    const typing = (e: KeyboardEvent): boolean => {
      const t = e.target as HTMLElement | null;
      return !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
    };
    window.addEventListener("keydown", (e) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === "Space" && this.walk) {
        e.preventDefault();
        this.jump();
      }
      if (/^(Key[WASDQERF]|Arrow|Equal|Minus|Numpad(Add|Subtract)|Shift)/.test(e.code)) {
        if (this.move && !e.code.startsWith("Shift")) this.stop();
        this.keys.add(e.code);
        this.onChange();
      }
    });
    window.addEventListener("keyup", (e) => this.keys.delete(e.code));
    window.addEventListener("blur", () => this.keys.clear());
  }

  private fingers(): { gap: number; angle: number; y: number } {
    const [a, b] = [...this.touches.values()] as [{ x: number; y: number }, { x: number; y: number }];
    return { gap: Math.hypot(a.x - b.x, a.y - b.y), angle: Math.atan2(b.y - a.y, b.x - a.x) * DEG, y: (a.y + b.y) / 2 };
  }
}
