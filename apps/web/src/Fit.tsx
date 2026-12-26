/** Does the payload fit under the fairing: its measures, the drawing, and what the calculation says (D-110). */

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { type PlanSpec, post } from "./api";
import { num } from "./format";
import { Num } from "./Fly";
import { Label } from "./ui";

export interface Size { high_m?: number | null; wide_m?: number | null; deep_m?: number | null; top_m?: number | null; count?: number | null; cg_m?: number | null; lateral_hz?: number | null; axial_hz?: number | null }
interface Reason { check: string; state: "fits" | "open" | "no" | "none"; text: string }
export interface Judged {
  state: "fits" | "open" | "no" | "none"; name: string; rocket: string; reasons: Reason[]; loads: string; note: string; basis: string; source: { title: string; url: string } | null; profile: [number, number][] | null; outer_m: [number, number | null] | null;
  how: { per_layer?: number; layers?: number; high_m?: number; wide_m?: number; top_m?: number; most?: number }; load: Size & { name: string; kg: number; exact: boolean }; instead?: string;
}

const SAYS = { fits: "It fits", open: "It cannot be decided", no: "It does not fit", none: "Not judged" } as const;
const TONE = { fits: "good", open: "warn", no: "bad", none: "muted" } as const;

export function useFit(plan: Pick<PlanSpec, "rocket" | "craft" | "payload_kg"> | null, size: Size) {
  const ask = plan ? { rocket: { register: plan.rocket?.register, completion: plan.rocket?.completion, version: plan.rocket?.version, without: plan.rocket?.without }, craft: plan.craft ?? [], payload_kg: plan.payload_kg, size } : null;
  return useQuery({ queryKey: ["fit", ask], queryFn: () => post<Judged | null>("/flights/fit", ask), enabled: !!ask, staleTime: Infinity, placeholderData: keepPreviousData });
}

/** The measures of what stands under the fairing. */
export function SizeFields({ size, onChange, judged }: { size: Size; onChange: (s: Size) => void; judged: Judged | null | undefined }) {
  const put = (k: keyof Size) => (v: number | null): void => onChange({ ...size, [k]: v });
  const known = judged && !judged.load.exact ? judged.load : null;
  const hint = (k: "high_m" | "wide_m"): string => (known?.[k] ? `${num(known[k]!, 2)} known` : "not judged");
  return (
    <>
      <div className="part-body">
        <Num label="Height, folded" unit="m" value={size.high_m} hint={hint("high_m")} onChange={put("high_m")} />
        <Num label="Greatest width" unit="m" value={size.wide_m} hint={hint("wide_m")} onChange={put("wide_m")} />
      </div>
      <details>
        <summary>More about its shape</summary>
        <div className="part-body">
          <Num label="Other width, if it is a box" unit="m" value={size.deep_m} hint="round" onChange={put("deep_m")} />
          <Num label="Width at the top, if it narrows" unit="m" value={size.top_m} hint="the same" onChange={put("top_m")} />
          <Num label="How many alike" unit="" value={size.count} hint="1" onChange={put("count")} />
          <Num label="Height of the centre of mass" unit="m" value={size.cg_m} hint="half the height" onChange={put("cg_m")} />
          <Num label="Lowest swing, sideways" unit="Hz" value={size.lateral_hz} hint="not judged" onChange={put("lateral_hz")} />
          <Num label="Lowest swing, lengthwise" unit="Hz" value={size.axial_hz} hint="not judged" onChange={put("axial_hz")} />
        </div>
        <p className="muted">Heights are measured above the adapter, its separation ring included. With several alike, height and width are those of one of them; Cortexa finds how to stack them.</p>
      </details>
    </>
  );
}

export function FitView({ j, brief }: { j: Judged; brief?: boolean }) {
  return (
    <section className="fitting">
      <div className="fit-head"><b className={TONE[j.state]}>{SAYS[j.state]}</b><small>{j.name}</small></div>
      <div className="fit-body">
        {j.profile && j.profile[j.profile.length - 1]![0] < 1e5 ? <Drawing j={j} /> : null}
        <ul>{j.reasons.filter((r) => !brief || r.state !== "none" || r.check === "size").map((r, i) => <li key={i} className={TONE[r.state]}><span>{r.text}</span></li>)}</ul>
      </div>
      {j.instead ? <p>{j.instead}</p> : null}
      {j.how.most && (j.load.count ?? 1) > 1 ? <p className="muted">At most {num(j.how.most)} of this size fit.</p> : null}
      {!brief && j.loads ? <p className="muted">{j.loads} This is shown, not judged.</p> : null}
      {j.source ? <p className="muted">Usable space: <Label kind={j.basis === "published" ? "Real" : "Calculated"} /> <a href={j.source.url} target="_blank" rel="noreferrer">{j.source.title}</a>. {j.note}</p> : null}
    </section>
  );
}

/** The usable space, seen from the side, with the payload in it. All at one scale. */
function Drawing({ j }: { j: Judged }) {
  const p = j.profile!.map(([z, d]) => [z / 1000, d / 1000] as const);
  const tall = Math.max(p[p.length - 1]![0], j.how.high_m ?? 0);
  const wide = Math.max(...p.map((x) => x[1]), j.how.wide_m ?? 0, j.outer_m?.[0] ?? 0);
  const k = Math.min(230 / tall, 118 / wide);
  const w = wide * k + 8;
  const h = tall * k + 8;
  const x = (v: number): number => w / 2 + v * k;
  const y = (v: number): number => h - 4 - v * k;
  const side = (s: 1 | -1): string => p.map(([z, d]) => `${x((s * d) / 2).toFixed(1)} ${y(z).toFixed(1)}`).join("L");
  const layers = j.how.layers ?? 1;
  const per = j.how.per_layer ?? 1;
  const one = (j.how.high_m ?? 0) / layers;
  const a = (j.how.wide_m ?? 0) / 2;
  const b = (j.how.top_m ?? j.how.wide_m ?? 0) / 2;
  const across = Math.min(per, Math.ceil(Math.sqrt(per)));
  return (
    <svg className="fit-drawing" width={w} height={h} role="img" aria-label={`The payload in the usable space, ${num(tall, 1)} m high`}>
      <path className="space" d={`M${side(-1)}L${side(1).split("L").reverse().join("L")}Z`} />
      {j.how.high_m ? (layers * across > 1
        ? Array.from({ length: Math.min(layers, 60) * across }, (_, i) => <rect key={i} className={`load ${j.state}`} x={x(-a + ((i % across) * 2 * a) / across)} y={y((Math.floor(i / across) + 1) * one)} width={Math.max(1, (2 * a * k) / across - 0.6)} height={Math.max(1, one * k - 0.6)} />)
        : <path className={`load ${j.state}`} d={`M${x(-a)} ${y(0)}L${x(-b)} ${y(one)}L${x(b)} ${y(one)}L${x(a)} ${y(0)}Z`} />) : null}
      <rect className="person" x={w - 5} y={y(1.75)} width={Math.max(1.5, 0.5 * k)} height={1.75 * k} />
    </svg>
  );
}
