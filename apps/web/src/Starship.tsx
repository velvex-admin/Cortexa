/** Starship, flight by flight: what the real flights were to show, what comes next, and a depot that fills one tanker at a time (D-114). */

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Check, CircleDashed, ExternalLink, Minus, X } from "lucide-react";
import { useState } from "react";
import { attempt, refresh } from "./actions";
import { get, type PlanSpec, post } from "./api";
import { Chart, ticks } from "./charts";
import { dayName } from "./Fleet";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Dialog, Label, Slider } from "./ui";

type Result = "met" | "partly" | "missed";
interface Goal { kind: string; text: string; outcome: Result; ours: Result; published: string }
interface Real { n: number; date: string; booster: string; ship: string; done: string; broke: string; changed: string; objectives: Goal[]; times?: Record<string, number>; fly?: { said: string[] } }
interface Tank { id: string; name: string; day: number; part: string; held_kg: number; tank_kg: number; loss_kg_day: number }
interface Story { ours: Record<string, number>; names: Record<string, string>; day: number; flights: Real[]; next: { id: string; name: string; about: string; step?: string; shown: boolean }[]; loss: number; leak_kw: number; tanks: Tank[]; tanker_kg: number; tank_kg: number; words: Record<Result, string> }
interface Filled { tankers: number | null; days: number | null; gone_kg: number; never: boolean; ceiling_kg?: number; rows: { n: number; day: number; held_kg: number }[] }

const TONE = { met: "good", partly: "warn", missed: "bad" } as const;
export function ResultMark({ r, words }: { r: Result; words?: Record<string, string> }) {
  const w = words ?? { met: "Met", partly: "Partly met", missed: "Missed" };
  return <span className={`mark ${TONE[r]}`}>{r === "met" ? <Check size={14} /> : r === "partly" ? <Minus size={14} /> : <X size={14} />}{w[r]}</span>;
}

const clock = (s: number): string => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;

export function StarshipDialog({ onClose }: { onClose: () => void }) {
  const project = useGame((s) => s.project);
  const { data } = useQuery({ queryKey: ["yard", "starship", project], queryFn: () => get<Story>(`/starship${project ? `?project_id=${project}` : ""}`) });
  const [tab, setTab] = useState<"next" | "depot" | "real">("next");
  const [open, setOpen] = useState(16);
  if (!data) return null;
  const f = data.flights.find((x) => x.n === open)!;
  const fly = (launch: object): void => { onClose(); game().set({ mode: "test", open: true, testId: null, launch }); };
  return (
    <Dialog wide title="Starship, flight by flight" onClose={onClose}>
      <div className="seg">{([["next", "What comes next"], ["depot", "Depot"], ["real", "The sixteen flights"]] as const).map(([id, name]) => <button type="button" key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>{name}</button>)}</div>
      {tab === "next" ? <>
        <p className="muted">On 31 December 2026 Starship has flown sixteen times. These steps nobody has shown yet, in the order that NASA and SpaceX give.</p>
        <ol className="needs">{data.next.map((n) => <li key={n.id} className={n.shown ? "good" : ""}>{n.shown ? <Check size={16} /> : <CircleDashed size={16} />}<div><b>{n.name}</b><p>{n.about}</p></div><output>{n.shown ? "Shown by you" : "Open"}</output></li>)}</ol>
        <div className="actions">
          <Button kind="main" onClick={() => fly({ rocket: "starship-v3", pad: { place: "ksc", pad: "lc-39a-starship" } })}>Prepare a flight from Florida</Button>
          <Button onClick={() => { onClose(); game().set({ mode: "programmes", open: true, programme: { id: "artemis" } }); }}>To the steps of Artemis</Button>
        </div>
        <p className="muted">Give a flight its objectives in the form of the flight. Afterwards each is scored: met, partly met or missed.</p>
      </> : null}
      {tab === "depot" ? <Depot d={data} onFly={fly} /> : null}
      {tab === "real" ? (
        <div className="satellite">
          <section><div className="list things">{[...data.flights].reverse().map((x) => <button type="button" className="link" aria-current={x.n === open} key={x.n} onClick={() => setOpen(x.n)}><span>Flight {x.n}<i>{x.date}, booster {x.booster.slice(1)}, ship {x.ship.slice(1)}</i></span>{x.objectives.length ? <small className="muted">{x.objectives.filter((o) => o.outcome === "met").length} of {x.objectives.length} met</small> : null}</button>)}</div></section>
          <section>
            <h3>Flight {f.n}, {f.date}</h3>
            <dl className="facts-list"><div><dt>Shown</dt><dd>{f.done}</dd></div>{f.broke ? <div><dt>What broke</dt><dd>{f.broke}</dd></div> : null}{f.changed ? <div><dt>Changed after it</dt><dd>{f.changed}</dd></div> : null}</dl>
            {f.objectives.length ? <><h3>Objectives</h3><ul className="goals">{f.objectives.map((o) => <li key={o.text}><div><b>{o.text}</b><p>{o.published}</p></div><ResultMark r={o.outcome} words={data.words} /></li>)}</ul></> : <p className="muted">Its objectives were not read one by one.</p>}
            {f.times ? <>
              <h3>Its time line, and the one calculated here</h3>
              <table className="plain"><thead><tr><th /><th>Published plan</th><th>Cortexa</th></tr></thead><tbody>{Object.entries(f.times).map(([k, t]) => <tr key={k}><th>{data.names[k]}</th><td>{clock(t)}</td><td>{data.ours[k] === undefined ? "" : clock(data.ours[k]!)}</td></tr>)}</tbody></table>
              <div className="actions"><Button kind="main" onClick={() => void attempt(() => get<PlanSpec>(`/starship/flight/${f.n}`)).then((p) => p && fly({ plan: p }))}>Fly it in Cortexa</Button></div>
              <ul className="plainlist muted">{f.fly?.said.map((x) => <li key={x}>{x}</li>)}</ul>
            </> : <p className="muted">It cannot be calculated: no masses of that version of Starship are in the register.</p>}
            <p className="muted"><a href={`https://www.spacex.com/launches/starship-flight-${f.n}`} target="_blank" rel="noreferrer">SpaceX, flight {f.n}<ExternalLink size={12} /></a>, <a href="https://en.wikipedia.org/wiki/List_of_Starship_launches" target="_blank" rel="noreferrer">Wikipedia, list of launches<ExternalLink size={12} /></a>. Which outcome belongs to which objective is Cortexa's reading of these pages.</p>
          </section>
        </div>
      ) : null}
    </Dialog>
  );
}

function Depot({ d, onFly }: { d: Story; onFly: (launch: object) => void }) {
  const [need, setNeed] = useState(1200);
  const [each, setEach] = useState(100);
  const [every, setEvery] = useState(12);
  const [loss, setLoss] = useState(d.loss);
  const { data: r } = useQuery({ queryKey: ["depot", need, each, every, loss], queryFn: () => get<Filled>(`/starship/depot?need_t=${need}&each_t=${each}&every=${every}&loss=${loss}`), placeholderData: keepPreviousData });
  const state = async (): Promise<void> => { if (await attempt(() => post("/starship/loss", { percent: loss }))) { await refresh("yard", "chronicle"); game().say(`From now on ${num(loss, 2)} percent of full tanks boil away each day.`, "good"); } };
  const next = async (id: string): Promise<void> => { const p = await attempt(() => get<PlanSpec>(`/starship/tanker/${id}`)); if (p) onFly({ plan: p }); };
  return (
    <div className="satellite">
      <section>
        <h3>How many tankers?</h3>
        <Slider label="Propellant that is needed" unit="t" value={need} min={200} max={1600} step={50} onChange={setNeed} />
        <Slider label="A tanker brings" unit="t" value={each} min={20} max={250} step={5} onChange={setEach} />
        <Slider label="Days between two tankers" unit="days" value={every} min={1} max={60} step={1} onChange={setEvery} />
        <Slider label="Boils away each day, of full tanks" unit="%" value={loss} min={0} max={1} step={0.01} onChange={setLoss} />
        <p className="muted">None of these four is published. The makers state about 100 t for a tanker; the climb calculated here leaves {num(d.tanker_kg / 1000)} t. Between two flights from one pad 38 days are the best that was shown, 12 to 24 are needed, 6 are the aim. NASA expects well under 0.05 percent a day of a shielded depot; at the present {num(d.loss, 2)} percent the warmth that comes in would be {num(d.leak_kw, 1)} kW.</p>
        {loss !== d.loss ? <Button onClick={() => void state()}>Take {num(loss, 2)} percent for my ships</Button> : null}
      </section>
      <section>
        {r ? r.never ? <p className="outcome bad"><span>It never fills up. More boils away between two tankers than one brings: it stays at {num((r.ceiling_kg ?? 0) / 1000)} t.</span></p>
          : <p className="outcome good"><span>{r.tankers} tankers in {num(r.days!)} days. {num(r.gone_kg / 1000)} t boil away meanwhile. <Label kind="Calculated" /></span></p> : null}
        {r && r.rows.length > 2 ? <Chart room title="In the depot after each tanker" unit="t" x={r.rows.map((x) => x.day)} courses={[{ name: "Propellant", y: r.rows.map((x) => x.held_kg / 1000) }]} along={(v) => `day ${num(v)}`} times={{ at: ticks(0, r.rows.at(-1)!.day, 5), text: (v) => num(v), name: "days" }} /> : null}
        <p className="muted">Published are 4 to 8 tankers (Musk), about 10 (SpaceX), 14 (its bid), 16 (GAO) and up to 22 (NASA's safety panel).</p>
        <h3>Yours in orbit</h3>
        {d.tanks.length ? <ul className="goals">{d.tanks.map((t) => <li key={t.id}><div><b>{t.name}</b><p>{num(t.held_kg / 1000, 1)} of {num(t.tank_kg / 1000)} t on {dayName(d.day)}; {num(t.loss_kg_day / 1000, 1)} t boil away each day.</p></div><Button small onClick={() => void next(t.id)}>Prepare the next tanker</Button></li>)}</ul>
          : <p className="muted">No ship of yours with cold propellant waits in orbit. The first step of “Tankers fill the depot”, under Artemis, launches one.</p>}
      </section>
    </div>
  );
}

interface Kind { id: string; name: string; unit: string; about: string }
export interface Objective { kind: string; value?: number }

/** What this flight is to show. */
export function ObjectiveFields({ value, onChange }: { value: Objective[]; onChange: (o: Objective[]) => void }) {
  const { data = [] } = useQuery({ queryKey: ["objectives"], queryFn: () => get<Kind[]>("/objectives"), staleTime: Infinity });
  const put = (i: number, o: Partial<Objective>): void => onChange(value.map((x, k) => (k === i ? { ...x, ...o } : x)));
  const usual: Record<string, number> = { orbit: 300, hours: 24, filled: 50, spare: 5, prediction: 5 };
  return (
    <details><summary>Objectives<small>{value.length || "none"}</small></summary>
      <p className="muted">What is this flight to show? Say it before, and it is scored afterwards.</p>
      {value.map((o, i) => { const k = data.find((x) => x.id === o.kind); return (
        <div className="run" key={o.kind}><span title={k?.about}>{k?.name}</span>{k?.unit ? <input type="number" className="short" aria-label={k.name} value={o.value ?? ""} min={0} onChange={(e) => put(i, { value: +e.target.value })} /> : null}{k?.unit ? <small>{k.unit}</small> : null}<button type="button" className="textlink" onClick={() => onChange(value.filter((_, j) => j !== i))}>Leave out</button></div>); })}
      <label className="field"><select aria-label="Add an objective" value="" onChange={(e) => e.target.value && onChange([...value, { kind: e.target.value, ...(usual[e.target.value] !== undefined ? { value: usual[e.target.value] } : {}) }])}><option value="">Add an objective</option>{data.filter((k) => !value.some((o) => o.kind === k.id)).map((k) => <option key={k.id} value={k.id}>{k.name}{k.unit ? ` … ${k.unit}` : ""}</option>)}</select></label>
    </details>
  );
}

export function Scores({ rows }: { rows: { kind: string; name: string; result: Result; text: string }[] }) {
  return <section><h3>Objectives: {rows.filter((r) => r.result === "met").length} of {rows.length} met</h3><ul className="goals">{rows.map((r) => <li key={r.kind}><div><b>{r.name}</b><p>{r.text}</p></div><ResultMark r={r.result} /></li>)}</ul></section>;
}
