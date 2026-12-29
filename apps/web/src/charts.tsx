/** Drawings of measured and calculated courses: always with axes, units and the moment of the highest value. */

import { useState } from "react";
import { num } from "./format";

export interface Course { name: string; y: number[] }

const W = 340;
const H = 168;
const LEFT = 44;
const RIGHT = 8;
const TOP = 10;
const LOW = 24;

/** Round steps that cut a range into about `n` parts. */
export function ticks(low: number, high: number, n: number): number[] {
  const rough = (high - low || 1) / n;
  const p = 10 ** Math.floor(Math.log10(rough));
  const step = p * ([1, 2, 5, 10].find((m) => m * p >= rough) ?? 10);
  const out: number[] = [];
  for (let v = Math.ceil(low / step - 1e-9) * step; v <= high + step * 1e-6; v += step) out.push(Math.abs(v) < step * 1e-6 ? 0 : v);
  return out;
}

const digitsFor = (step: number): number => Math.max(0, Math.min(4, -Math.floor(Math.log10(step) + 1e-9)));

/** One quantity against time, or several of the same unit. */
/** A chart without values draws nothing, and does not break the page around it. */
export function Chart(p: Parameters<typeof Drawn>[0]) {
  return p.courses[0]?.y.length && p.x.length ? <Drawn {...p} /> : null;
}

function Drawn({ title, unit, x, courses, now, zero = true, room, along, times }: {
  title: string; unit: string; x: number[]; courses: Course[]; now?: number | null; zero?: boolean; room?: boolean;
  along: (v: number) => string; times?: { at: number[]; text: (v: number) => string; name: string };
}) {
  const [hover, setHover] = useState<number | null>(null);
  const x0 = x[0] ?? 0;
  const x1 = x.at(-1) ?? 1;
  const all = courses.flatMap((c) => c.y);
  const ys = ticks(zero ? Math.min(0, ...all) : Math.min(...all), zero ? Math.max(0, ...all) : Math.max(...all), 4);
  const step = (ys[1] ?? 1) - (ys[0] ?? 0) || 1;
  const low = Math.min(ys[0] ?? 0, ...all, ...(zero ? [0] : []));
  const most = Math.max(ys.at(-1) ?? 1, ...all);
  const high = room ? most + (most - low) * 0.14 : most; // room above a course that runs along the top
  const px = (v: number): number => LEFT + ((v - x0) / (x1 - x0 || 1)) * (W - LEFT - RIGHT);
  const py = (v: number): number => H - LOW - ((v - low) / (high - low || 1)) * (H - LOW - TOP);
  const every = Math.max(1, Math.floor(x.length / 300));
  const path = (y: number[]): string => x.map((v, i) => (i % every === 0 || i === x.length - 1 ? `${i ? "L" : "M"}${px(v).toFixed(1)},${py(y[i]!).toFixed(1)}` : "")).join("");
  const digits = digitsFor(step);
  const fine = digits + 1;
  const show = hover ?? now ?? null;
  const at = show === null ? -1 : x.reduce((best, v, i) => (Math.abs(v - show) < Math.abs(x[best]! - show) ? i : best), 0);
  const first = courses[0]!;
  const top = first.y.indexOf(Math.max(...first.y));
  const xt = times ?? { at: ticks(x0, x1, 5), text: (v: number) => num(v), name: "" };
  return (
    <figure className="chart">
      <figcaption>
        <span>{title}</span>
        {courses.length > 1 ? <span className="keys">{courses.map((c, i) => <i key={c.name} className={`k${i}`}>{c.name}</i>)}</span> : null}
        <small>{at >= 0 ? `${along(x[at]!)}: ${courses.map((c) => `${courses.length > 1 ? `${c.name.toLowerCase()} ` : ""}${num(c.y[at]!, fine)} ${unit}`).join(", ")}` : `highest ${num(first.y[top]!, fine)} ${unit}, ${along(x[top]!)}`}</small>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}, highest ${num(first.y[top]!, fine)} ${unit} ${along(x[top]!)}`}
        onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(); setHover(x0 + Math.max(0, Math.min(1, (((e.clientX - r.left) / r.width) * W - LEFT) / (W - LEFT - RIGHT))) * (x1 - x0)); }} onPointerLeave={() => setHover(null)}>
        {ys.map((v) => <g key={v}><line x1={LEFT} x2={W - RIGHT} y1={py(v)} y2={py(v)} className={v === 0 ? "base" : "grid"} /><text x={LEFT - 5} y={py(v) + 4} textAnchor="end">{num(v, digits)}</text></g>)}
        {xt.at.filter((v) => v >= x0 && v <= x1).map((v) => <g key={v}><line x1={px(v)} x2={px(v)} y1={H - LOW} y2={H - LOW + 4} className="base" /><text x={px(v)} y={H - 7} textAnchor="middle">{xt.text(v)}</text></g>)}
        <text x={LEFT + 2} y={TOP + 1} className="unit">{unit}</text>
        {xt.name ? <text x={W - RIGHT} y={H - LOW - 4} textAnchor="end" className="unit">{xt.name}</text> : null}
        {courses.map((c, i) => <path key={c.name} d={path(c.y)} className={`course k${i}`} />)}
        {at >= 0 ? <><line x1={px(x[at]!)} x2={px(x[at]!)} y1={TOP} y2={H - LOW} className="cross" />{courses.map((c, i) => <circle key={c.name} cx={px(x[at]!)} cy={py(c.y[at]!)} r={4} className={`dot k${i}`} />)}</> : null}
      </svg>
    </figure>
  );
}

/** The skyline all around a place, with the paths of the Sun and the Earth over one day. */
export function Skyline({ rise, sun, earth }: { rise: number[]; sun: [number, number][]; earth?: [number, number][] }) {
  const n = rise.length;
  const highest = Math.max(...rise, ...sun.map((p) => p[1]), ...(earth ?? []).map((p) => p[1]));
  const high = Math.min(90, Math.max(4, highest * 1.1));
  const low = Math.min(0, ...rise) - high * 0.06;
  const px = (az: number): number => LEFT + (((az % 360) + 360) % 360 / 360) * (W - LEFT - RIGHT);
  const py = (h: number): number => H - LOW - ((Math.max(low, h) - low) / (high - low)) * (H - LOW - TOP);
  const line = (p: [number, number][]): string => {
    let d = "";
    let before: [number, number] | null = null;
    for (const q of p) {
      if (q[1] < low) { before = null; continue; }
      d += `${before && Math.abs(before[0] - q[0]) < 180 ? "L" : "M"}${px(q[0]).toFixed(1)},${py(q[1]).toFixed(1)}`;
      before = q;
    }
    return d;
  };
  const land = `M${LEFT},${H - LOW}${rise.map((h, i) => `L${px((i * 360) / n).toFixed(1)},${py(h).toFixed(1)}`).join("")}L${W - RIGHT},${py(rise[0]!).toFixed(1)}L${W - RIGHT},${H - LOW}Z`;
  return (
    <figure className="chart">
      <figcaption><span>Horizon from this place</span><span className="keys"><i className="sun">Sun</i>{earth ? <i className="earth">Earth</i> : null}<i className="land">Ground</i></span><small>height above level, all around, over one day of this world</small></figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Horizon up to ${num(Math.max(...rise), 1)} degrees, Sun up to ${num(Math.max(...sun.map((p) => p[1])), 1)} degrees`}>
        {ticks(0, high, 4).map((v) => <g key={v}><line x1={LEFT} x2={W - RIGHT} y1={py(v)} y2={py(v)} className={v === 0 ? "base" : "grid"} /><text x={LEFT - 5} y={py(v) + 4} textAnchor="end">{num(v, high < 8 ? 1 : 0)}°</text></g>)}
        <path d={line(sun)} className="track sun" />
        {earth ? <path d={line(earth)} className="track earth" /> : null}
        <path d={land} className="skyline" />
        {["N", "E", "S", "W"].map((c, i) => <text key={c} x={px(i * 90)} y={H - 7} textAnchor="middle">{c}</text>)}
      </svg>
    </figure>
  );
}
