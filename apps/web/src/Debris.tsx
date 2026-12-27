/** Fragments, risk and rules in orbit: what comes near the owner's craft, what they owe, and what happens when one breaks up (D-109, D-116). */

import { useQuery } from "@tanstack/react-query";
import { Check, Clock, Eye, Flame, X } from "lucide-react";
import { useEffect, useState } from "react";
import { attempt, travel, refresh } from "./actions";
import { get, post } from "./api";
import { Chart, ticks } from "./charts";
import { dayName } from "./Fleet";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, Label } from "./ui";

interface Rule { id: string; state: "kept" | "late" | "broken"; text: string; rule: string }
interface Craft { id: string; name: string; low_m: number; high_m: number; inclination_deg: number; dry_kg: number; propellant_kg: number; area_m2: number; moves: number; moves_before: number; hit_year: number; harm_year: number; burst_year: number; harmed?: string | null; rules: Rule[] }
interface Other { name: string; km: number; count: number; thicker: number; moves_before: number | null; moves: number | null; crewed: boolean }
interface Cloud { id: string; name: string; day: number; kind: "explosion" | "collision"; why: string; count: number; left: number; band_days: number | null }
interface Sky { day: number; craft: Craft[]; others: Other[]; sums: { hit: number; harm: number; burst: number }; clouds: Cloud[]; dense: { km: number[]; usual: number[]; own: number[] }; sources: { population: string; model: string; air: string } }
interface What {
  name: string; kind: "explosion" | "collision"; whole: boolean; count: number; at_once: number; after: { years: number; left: number }[]; band_days: number | null; period_min: number; tilt_deg: number; mass_kg: number; propellant_kg: number; sizes: { longer_m: number; count: number }[];
  near: { m: number; hits: number }[]; gas: { m: number; pa: number }[]; others: { name: string; moves_before?: number; moves?: number; thicker?: number }[]; gabbard: { period: number[]; high: number[]; low: number[] }; model: string; air: string;
}

const RULES: Record<string, string> = { leave: "Leaves orbit in time", empty: "Nothing aboard can burst", ground: "Harms nobody when it comes down" };
/** A small yearly risk as people say it. */
const once = (v: number): string => (v <= 0 ? "never" : v >= 0.5 ? `${num(v, 1)} a year` : `once in ${num(Number((1 / v).toPrecision(2)))} years`);
const span = (d: number | null): string => (d === null ? "not at all" : d < 60 ? `${num(d)} days` : d < 730 ? `${num(d / 30.44)} months` : `${num(d / 365.25)} years`);

export function Fragments() {
  const project = useGame((s) => s.project);
  const { data } = useQuery({ queryKey: ["yard", "sky", project], queryFn: () => get<Sky>(`/sky${project ? `?project_id=${project}` : ""}`) });
  const [open, setOpen] = useState<string | null>(null);
  const [seen, setSeen] = useState<Cloud | null>(null);
  if (!data) return <span className="spin" />;
  const one = data.craft.find((c) => c.id === open);
  const good = (c: Craft): boolean => c.rules.every((r) => r.state === "kept");
  return (
    <>
      <p className="muted">Everything left up there comes near other things. Real danger is small and adds up. Cortexa throws no dice: when the sum of the danger reaches one whole hit, the most exposed of your craft is hit.</p>
      <dl className="facts-list">
        <div><dt>Sum so far, struck and shattered</dt><dd>{num(data.sums.hit, 4)} of 1</dd></div>
        <div><dt>Struck and silenced</dt><dd>{num(data.sums.harm, 4)} of 1</dd></div>
        <div><dt>Burst by itself</dt><dd>{num(data.sums.burst, 4)} of 1</dd></div>
      </dl>
      <h3>Yours</h3>
      {data.craft.length ? <div className="list things">{data.craft.map((c) => <button type="button" className="link" key={c.id} onClick={() => setOpen(c.id)}><span>{c.name}<i>{num(c.low_m / 1000)} km, {num(c.moves, 1)} manoeuvres a year{c.harmed ? ", silent" : ""}</i></span><small className={c.harmed ? "bad" : good(c) ? "good" : "warn"}>{c.harmed ? "Struck" : good(c) ? "Clean" : `${c.rules.filter((r) => r.state !== "kept").length} open`}</small></button>)}</div> : <Empty title="Nothing of yours circles the Earth"><p>What a flight leaves in orbit appears here.</p></Empty>}
      {data.clouds.length ? <><h3>Break-ups</h3><div className="list things">{data.clouds.map((c) => <button type="button" className="link" key={c.id} onClick={() => setSeen(c)}><span>{c.name}<i>{dayName(c.day)}. {c.why}</i></span><small className="bad">{num(c.left)} of {num(c.count)} left</small></button>)}</div></> : null}
      <h3>The others</h3>
      <ul className="plainlist">{data.others.map((o) => <li key={o.name}><b>{o.name}</b>{o.count > 1 ? `, ${num(o.count)} satellites` : ""}, {num(o.km)} km{o.moves !== null ? `: ${num(o.moves, o.moves < 100 ? 1 : 0)} manoeuvres a year${o.crewed ? ", around what cannot steer" : ""}` : ""}{o.thicker > 0.00005 ? <span className="warn">, of it {num(o.thicker * 100, 2)} % because of you</span> : null}</li>)}</ul>
      <p className="muted">Fragments longer than 10 cm by height: {data.sources.population}. Hits by fragments of millimetres, the greatest danger to real satellites, are not calculated: the reference models differ a hundredfold. <Label kind="Calculated" /></p>
      {one ? <One c={one} onClose={() => setOpen(null)} onCloud={(id) => { setOpen(null); void get<Sky>("/sky").then((s) => setSeen(s.clouds.find((x) => x.id === id) ?? null)); }} /> : null}
      {seen ? <Seen c={seen} day={data.day} onClose={() => setSeen(null)} /> : null}
    </>
  );
}

function One({ c, onClose, onCloud }: { c: Craft; onClose: () => void; onCloud: (id: string) => void }) {
  const [kind, setKind] = useState<"explosion" | "collision">(c.propellant_kg > 50 ? "explosion" : "collision");
  const [kg, setKg] = useState(1);
  const [what, setWhat] = useState<What | null>(null);
  const [busy, setBusy] = useState(false);
  const [sure, setSure] = useState(false);
  const ask = async (): Promise<void> => { setBusy(true); setWhat((await attempt(() => post<What>(`/sky/${c.id}/what`, { kind, other_kg: kg }))) ?? null); setBusy(false); };
  const happen = async (): Promise<void> => {
    const r = await attempt(() => post<{ id: string }>(`/sky/${c.id}/happen`, { kind, other_kg: kg, sure: true }));
    if (!r) return;
    await refresh("yard", "fleet", "chronicle");
    onCloud(r.id);
  };
  return (
    <Dialog wide title={c.name} onClose={onClose}>
      <div className="satellite">
        <section>
          <h3>What comes near it</h3>
          <dl className="facts-list">
            <div><dt>Orbit</dt><dd>{num(c.low_m / 1000)} × {num(c.high_m / 1000)} km, {num(c.inclination_deg, 1)}°</dd></div>
            <div><dt>Surface toward others</dt><dd>{num(c.area_m2, 1)} m²</dd></div>
            <div><dt>Would have to move aside</dt><dd>{num(c.moves, 1)} times a year{c.moves > c.moves_before + 0.05 ? `, ${num(c.moves_before, 1)} without your fragments` : ""}</dd></div>
            <div><dt>Shattered</dt><dd>{once(c.hit_year)}</dd></div>
            <div><dt>Struck and silenced</dt><dd>{once(c.harm_year)}</dd></div>
            <div><dt>Bursts by itself</dt><dd>{once(c.burst_year)}</dd></div>
          </dl>
          {c.harmed ? <p className="bad">{c.harmed}</p> : null}
          <h3>What it owes</h3>
          <ol className="needs">{c.rules.map((r) => <li key={r.id} className={r.state === "kept" ? "good" : r.state === "late" ? "warn" : "bad"}>{r.state === "kept" ? <Check size={16} /> : r.state === "late" ? <Clock size={16} /> : <X size={16} />}<div><b>{RULES[r.id]}</b><p>{r.text}</p><small className="muted">{r.rule}</small></div></li>)}</ol>
        </section>
        <section>
          <h3>If it broke up</h3>
          <div className="seg"><button type="button" aria-pressed={kind === "explosion"} disabled={c.propellant_kg <= 50} title={c.propellant_kg <= 50 ? "Its tanks are empty: nothing aboard could burst it" : ""} onClick={() => { setKind("explosion"); setWhat(null); }}>It bursts</button><button type="button" aria-pressed={kind === "collision"} onClick={() => { setKind("collision"); setWhat(null); }}>It is struck</button></div>
          {kind === "collision" ? <label className="field">By something of … kg, at 10 km/s<input type="number" min={0.001} step={0.1} value={kg} onChange={(e) => { setKg(+e.target.value || 0.001); setWhat(null); }} /></label> : null}
          <Button busy={busy} onClick={() => void ask()}>Calculate it</Button>
          {what ? <WhatView w={what} /> : <p className="muted">Nothing happens by calculating.</p>}
          {what ? <div className="actions">{sure ? <><Button kind="danger" onClick={() => void happen()}>Yes, let it happen</Button><Button kind="quiet" onClick={() => setSure(false)}>No</Button></> : <Button kind="quiet" onClick={() => setSure(true)}><Flame size={14} />Let it happen</Button>}</div> : null}
          {sure ? <p className="muted">It cannot be taken back. The fragments stay for as long as the air leaves them there.</p> : null}
        </section>
      </div>
    </Dialog>
  );
}

function WhatView({ w }: { w: What }) {
  const order = w.gabbard.period.map((_, i) => i).sort((a, b) => w.gabbard.period[a]! - w.gabbard.period[b]!).filter((i) => w.gabbard.high[i]! < 4000);
  return (
    <>
      <p>{w.whole ? "" : "The blow is too weak to shatter it. "}<b>{num(w.count)} fragments</b> longer than 10 cm, about {num(w.sizes[2]!.count)} longer than 1 cm. {num(w.at_once)} of the large ones fall at once.</p>
      <ul className="plainlist">{w.after.map((a) => <li key={a.years}>After {a.years < 1 ? `${num(a.years * 12)} months` : a.years === 1 ? "one year" : `${num(a.years)} years`}: {num(a.left)} still up</li>)}</ul>
      <p>First they fly in a ring along the orbit. After {span(w.band_days)} their planes have spread all round the Earth.</p>
      {order.length > 4 ? <Chart title="Highest and lowest point of the fragments, by the time of one round" unit="km" x={order.map((i) => w.gabbard.period[i]!)} courses={[{ name: "Highest", y: order.map((i) => w.gabbard.high[i]!) }, { name: "Lowest", y: order.map((i) => w.gabbard.low[i]!) }]} along={(v) => `${num(v, 1)} minutes`} times={{ at: ticks(w.gabbard.period[order[0]!]!, w.gabbard.period[order.at(-1)!]!, 5), text: (v) => num(v), name: "minutes" }} /> : null}
      <h3>What it does to others</h3>
      <ul className="plainlist">{w.near.map((n) => <li key={n.m}>Something of 10 m² that is {n.m < 1000 ? `${num(n.m)} m` : `${num(n.m / 1000)} km`} away at that moment: {n.hits >= 0.01 ? `${num(n.hits, 2)} hits` : `a hit in one of ${num(1 / n.hits)} cases`}</li>)}
        {w.others.map((o) => <li key={o.name}><b>{o.name}</b>: {o.moves !== undefined ? (o.moves > o.moves_before! + 0.005 ? `${num(o.moves, o.moves < 100 ? 2 : 0)} manoeuvres a year instead of ${num(o.moves_before!, o.moves < 100 ? 2 : 0)}` : "nothing changes") : o.thicker! > 1.0005 ? `${num((o.thicker! - 1) * 100, 1)} % more fragments at its height` : "nothing changes"}</li>)}</ul>
      {w.gas.length ? <p className="muted">There is no blast in empty space: even if its {num(w.propellant_kg)} kg of propellant burn at once, the gas would press with {num(w.gas[1]!.pa, 2)} Pa at 1 km and {num(w.gas[2]!.pa, 5)} Pa at 10 km. Harm travels with the fragments.</p> : null}
      <p className="muted">{w.model}. For modern craft it gives one to four times too few. {w.air}. <Label kind="Calculated" /></p>
    </>
  );
}

const TIMES = [[0.04, "1 hour"], [1, "1 day"], [30, "1 month"], [365, "1 year"], [1825, "5 years"], [9131, "25 years"]] as const;

/** A break-up in the picture: its fragments as points round the Earth. */
function Seen({ c, day, onClose }: { c: Cloud; day: number; onClose: () => void }) {
  const [after, setAfter] = useState(0.04);
  const { data } = useQuery({ queryKey: ["yard", "sky", "cloud", c.id, after], queryFn: () => get<{ places: number[]; shown: number; count: number }>(`/sky/clouds/${c.id}?after=${after}`), staleTime: Infinity });
  const engine = useGame((s) => s.engine);
  useEffect(() => { if (engine && data) { engine.shards(data.places); } }, [engine, data]);
  const look = (): void => { game().set({ shards: c.name }); onClose(); travel("earth"); };
  const leave = (): void => { engine?.shards(null); game().set({ shards: null }); onClose(); };
  return (
    <Dialog title={`${c.name}, ${dayName(c.day)}`} onClose={leave} foot={<Button kind="main" disabled={!data} onClick={look}><Eye size={15} />Look at it round the Earth</Button>}>
      <p>{c.why}. {num(c.count)} fragments longer than 10 cm; {num(c.left)} are still up on {dayName(day)}. Their planes spread round the Earth within {span(c.band_days)}.</p>
      <h3>How it looks after</h3>
      <div className="chips">{TIMES.map(([d, name]) => <button type="button" className={`chip ${after === d ? "on" : ""}`} aria-pressed={after === d} key={d} onClick={() => setAfter(d)}>{name}</button>)}</div>
      <p>{data ? `${num(data.count)} fragments are still up then. ${num(data.shown)} are drawn.` : "Calculating where they are…"}</p>
      <p className="muted">After weeks only their orbits are known and no longer where each of them is on its way; the points show how they lie. <Label kind="Illustrative" /></p>
    </Dialog>
  );
}

/** Says whose fragments are drawn, and takes them away again. */
export function ShardBar() {
  const name = useGame((s) => s.shards);
  const engine = useGame((s) => s.engine);
  if (!name) return null;
  return <div className="shardbar"><span>Fragments of {name}</span><Button small onClick={() => { engine?.shards(null); game().set({ shards: null }); }}>Take them away</Button></div>;
}
