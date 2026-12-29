/** The laboratory of principles: machines without a name, joined from what holds something and what carries it (D-126). */

import { useQuery } from "@tanstack/react-query";
import { Atom, Check, Plus, Trash2, TriangleAlert, X, MessagesSquare } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh } from "./actions";
import { get, post, put, query } from "./api";
import { Chart } from "./charts";
import { moment, num } from "./format";
import { MachineMind } from "./Mind";
import { Cases, type Trusted } from "./Proving";
import { game, useGame } from "./store";
import { beginTalk } from "./Talk";
import { Button, Dialog, Empty, IconButton, Rename } from "./ui";

interface Value { id: string; name: string; unit: string; start: number; low: number; high: number; shown: number | null; most: number | null; why: string; about: string; lower: boolean }
interface StoreKind { id: string; name: string; about: string; values: Value[]; measure: [string, string] }
interface Port { id: string; name: string; kinds: string[]; optional: boolean }
interface ProcessKind { id: string; name: string; group: string; about: string; ports: Port[]; values: Value[]; texts: { id: string; name: string; start: string }[] }
interface About {
  stores: StoreKind[]; processes: ProcessKind[]; around: Value[]; places: { id: string; name: string; values: Record<string, number> }[]; outside: Record<string, string>; substances: { id: string; name: string; gas: boolean }[];
  begin: { id: string; name: string; group: string; about: string; source: string }[]; trust: Trusted[]; assumptions: string[]; limits: string[];
}
type Values = Record<string, number>;
interface Store { id: string; kind: string; name: string; values: Values; substance?: string; carries?: string[]; found?: boolean; dark?: boolean }
interface Process { id: string; kind: string; name: string; ports: Record<string, string>; values: Values; texts: Record<string, string>; new: boolean }
interface Goal { store: string; is: "at_least" | "at_most"; value: number; always: boolean }
interface Plan { place: string; around: Values; hours: number; stores: Store[]; processes: Process[]; goals: Goal[]; most_kg?: number }
interface Said { at: string; text: string; bad?: boolean }
interface Flow { by: string; name: string; from: string; to: string; from_name: string; to_name: string; watt?: number; kwh?: number; kg?: number }
export interface Answer {
  outcome: string; summary: string; class: string; lacks: Said[]; never: Said[]; ahead: Said[]; notes: Said[]; hours?: number[]; error?: number; flows: Flow[];
  goals: { text: string; found: number; unit: string; met: boolean }[]; stores: { id: string; name: string; kind: string; unit: string; what: string; y: number[]; first: number; last: number }[];
  weight?: { parts: { id: string; name: string; kg: number; source: string; assumed: boolean }[]; frame: number; growth: number; whole: number; contents: number; brought: number; from: string };
}
interface Open { at: string; of: string; name: string; unit: string; thought: number; half: number; forecast: boolean }
interface TestBrief { id: string; created_at: string; verdict: string; summary: string; guess: string; surprises: number; digest: string }
interface Full { id: string; project_id: string; name: string; aim: string; state: "active" | "archived"; plan: Plan; digest: string; answer: Answer; open: Open[]; tests: TestBrief[] }
interface Test {
  id: string; title: string; verdict: string; purpose: string; guess: string; assessment: { summary: string; limits: string[]; assumptions: string[] };
  metrics: { right: boolean; class: string; thought: { text: string; found: number; unit: string; met: boolean }[]; real: { text: string; found: number; unit: string; met: boolean }[];
    surprises: { goal: string; unit: string; thought: number; found: number; better: boolean; why: { of: string; name: string; unit: string; thought: number; true: number; forecast: boolean }[] }[] };
}

const useAbout = () => useQuery({ queryKey: ["laboratory"], queryFn: () => get<About>("/laboratory"), staleTime: Infinity });
const neat = (x: number): string => (x !== 0 && (Math.abs(x) < 0.001 || Math.abs(x) >= 1e7) ? x.toPrecision(3) : num(x, Math.abs(x) >= 1000 ? 0 : Math.abs(x) >= 10 ? 1 : 3));
const power = (w: number): string => (w >= 1e6 ? `${num(w / 1e6, 1)} MW` : w >= 1000 ? `${num(w / 1000, 1)} kW` : `${neat(w)} W`);
const KEEPS: Record<string, string> = { body: "Holds warmth", bus: "Holds electricity", tank: "Holds matter", mover: "Holds motion" };

// -- the list beside the rail -------------------------------------------------------------------------------------------------

export function Machines() {
  const project = useGame((s) => s.project);
  const { data: about } = useAbout();
  const { data: list } = useQuery({ queryKey: ["machines", project], queryFn: () => get<{ id: string; name: string; state: string; stores: number; processes: number; built: number }[]>(`/laboratory/machines?${query({ project_id: project })}`), enabled: !!project });
  const [making, setMaking] = useState(false);
  const [old, setOld] = useState(false);
  const rows = (list ?? []).filter((m) => old || m.state === "active");
  return (
    <>
      <h2>Laboratory</h2>
      <p className="muted">Machines that have no name yet. Join what holds something with what carries it: heat, matter, electricity, motion, light. Energy and matter are always booked, so nothing comes from nothing. Everything else may be tried.</p>
      <div className="actions"><Button kind="main" onClick={() => setMaking(true)}><Plus size={15} />New machine</Button><Button onClick={() => void beginTalk()}><MessagesSquare size={15} />Talk to the second mind</Button></div>
      {!list ? <span className="spin" /> : rows.length ? (
        <div className="list">{rows.map((m) => <button type="button" className="mission" key={m.id} onClick={() => game().set({ machine: m.id })}><b>{m.name}</b><small>{m.stores} stores, {m.processes} processes</small><em>{m.built ? `Built ${m.built} time${m.built > 1 ? "s" : ""}` : "Not built yet"}</em></button>)}</div>
      ) : <Empty title="No machine yet"><p>Begin with an empty bench, with a machine that has existed, with a forecast that nobody has built, or with a task that NASA calls unsolved.</p></Empty>}
      {list?.some((m) => m.state === "archived") ? <label className="switch"><input type="checkbox" checked={old} onChange={(e) => setOld(e.target.checked)} /><span>Show those put away</span></label> : null}
      {making && about && project ? <Beginning about={about} project={project} onClose={() => setMaking(false)} /> : null}
    </>
  );
}

function Beginning({ about, project, onClose }: { about: About; project: string; onClose: () => void }) {
  const [which, setWhich] = useState("empty");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const it = about.begin.find((b) => b.id === which)!;
  const go = async (): Promise<void> => {
    setBusy(true);
    const made = await attempt(() => post<Full>("/laboratory/machines", { project_id: project, name, begin: which }));
    setBusy(false);
    if (!made) return;
    await refresh("machines", "chronicle");
    game().set({ machine: made.id });
    onClose();
  };
  return (
    <Dialog title="New machine" onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" busy={busy} onClick={() => void go()}>Begin</Button></>}>
      <label className="field">Begin with<select value={which} onChange={(e) => setWhich(e.target.value)}>{[...new Set(about.begin.map((b) => b.group))].map((g) => <optgroup key={g} label={g}>{about.begin.filter((b) => b.group === g).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</optgroup>)}</select></label>
      <p className="muted">{it.about}{it.source ? ` Source: ${it.source}.` : ""}</p>
      <label className="field">Name<input autoFocus value={name} maxLength={80} placeholder={it.name} onChange={(e) => setName(e.target.value)} /></label>
    </Dialog>
  );
}

// -- one machine --------------------------------------------------------------------------------------------------------------------------

export function Laboratory() {
  const id = useGame((s) => s.machine);
  const { data: about } = useAbout();
  const { data, error } = useQuery({ queryKey: ["machine", id], queryFn: () => get<Full>(`/laboratory/machines/${id}`), enabled: !!id, staleTime: 0, gcTime: 0 });
  if (!id) return null;
  if (error) return <div className="workshop proving"><header><p className="note bad">{error.message}</p><span className="gap" /><IconButton label="Close" onClick={() => game().set({ machine: null })}><X size={19} /></IconButton></header></div>;
  return about && data?.id === id ? <Bench key={id} about={about} first={data} /> : <div className="workshop proving"><span className="spin" /></div>;
}

type Tab = "machine" | "mind" | "built" | "trust";

function Bench({ about, first }: { about: About; first: Full }) {
  const [m, setM] = useState(first);
  const [plan, setPlan] = useState<Plan>(first.plan);
  const [tab, setTab] = useState<Tab>(game().bench ?? "machine");
  useEffect(() => game().set({ bench: null }), []);
  const [at, setAt] = useState<string>(first.plan.stores.length ? "for" : "place");
  const [problem, setProblem] = useState("");
  const [waiting, setWaiting] = useState(false);
  const sent = useRef(JSON.stringify(first.plan));
  const turn = useRef(0);
  const close = (): void => { game().set({ machine: null }); void refresh("machines", "chronicle"); };
  const change = async (what: object): Promise<void> => { const r = await attempt(() => put<Full>(`/laboratory/machines/${m.id}`, what)); if (r) setM(r); };
  const send = async (p: Plan): Promise<void> => {
    const mine = ++turn.current;
    sent.current = JSON.stringify(p);
    setWaiting(true);
    try {
      const r = await put<Full>(`/laboratory/machines/${m.id}`, { plan: p });
      if (mine === turn.current) { setM(r); setProblem(""); }
    } catch (e) { if (mine === turn.current) setProblem(e instanceof Error ? e.message : String(e)); }
    if (mine === turn.current) setWaiting(false);
  };
  useEffect(() => {
    if (JSON.stringify(plan) === sent.current) return;
    const t = setTimeout(() => void send(plan), 450);
    return () => clearTimeout(t);
  }, [plan]);
  const last = useRef(plan);
  last.current = plan;
  useEffect(() => () => { if (JSON.stringify(last.current) !== sent.current) void put(`/laboratory/machines/${m.id}`, { plan: last.current }).catch(() => {}); }, []);
  const settle = async (): Promise<void> => { if (JSON.stringify(last.current) !== sent.current) await send(last.current); };
  return (
    <div className="workshop proving laboratory">
      <header>
        <Atom size={20} />
        <Rename value={m.name} onSave={(name) => void change({ name })} />
        <nav className="tabs" role="tablist">{([["machine", "Machine"], ["mind", "Second mind"], ["built", "Built"], ["trust", "How far to trust it"]] as [Tab, string][]).map(([t, n]) => <button type="button" role="tab" key={t} aria-selected={tab === t} onClick={() => setTab(t)}>{n}</button>)}</nav>
        <span className="gap" />
        {waiting ? <span className="spin" /> : null}
        <IconButton label="Close the machine" onClick={close}><X size={19} /></IconButton>
      </header>
      {tab === "machine" ? (
        <>
          <Contents about={about} plan={plan} answer={m.answer} at={at} onAt={setAt} onPlan={setPlan} state={m.state} onState={(s) => void change({ state: s }).then(() => s === "archived" && close())} />
          <section className="form" aria-label="What is chosen">
            <Flows about={about} plan={plan} answer={m.answer} at={at} onAt={setAt} />
            <Editor about={about} plan={plan} at={at} onAt={setAt} onPlan={setPlan} />
          </section>
          <Result answer={m.answer} problem={problem} open={m.open} onAt={setAt} />
        </>
      ) : tab === "mind" ? <MachineMind id={m.id} ready={!m.answer.lacks.length && !m.answer.never.length && plan.goals.length > 0} why={plan.goals.length ? m.answer.summary : "Say first what the machine is for."} settle={settle}
          onTaken={(r, here) => { const n = r as Full; if (here) { sent.current = JSON.stringify(n.plan); setM(n); setPlan(n.plan); setTab("machine"); } else { void refresh("machines"); game().set({ machine: n.id }); } }} />
        : tab === "built" ? <BuiltOnes m={m} settle={settle} onBuilt={async () => { const r = await attempt(() => get<Full>(`/laboratory/machines/${m.id}`)); if (r) setM(r); }} />
        : <div className="alone"><h2>Machines that exist, rebuilt from the same blocks</h2><p className="muted">Only what goes in is taken from the source. What comes out is calculated and stands beside what was measured.</p><Cases list={about.trust} />
          <h3>What is assumed</h3><ul className="plainlist">{about.assumptions.map((t) => <li key={t}>{t}</li>)}</ul><h3>What is left out</h3><ul className="plainlist">{about.limits.map((t) => <li key={t}>{t}</li>)}</ul></div>}
    </div>
  );
}

function Contents({ about, plan, answer, at, onAt, onPlan, state, onState }: { about: About; plan: Plan; answer: Answer; at: string; onAt: (s: string) => void; onPlan: (f: (p: Plan) => Plan) => void; state: string; onState: (s: string) => void }) {
  const free = (letter: string, taken: string[]): string => { let k = 1; while (taken.includes(`${letter}${k}`)) k++; return `${letter}${k}`; };
  const add = (kind: string): void => {
    const s = about.stores.find((x) => x.id === kind);
    const p = about.processes.find((x) => x.id === kind);
    const taken = [...plan.stores, ...plan.processes].map((x) => x.id);
    const values = Object.fromEntries((s ?? p)!.values.map((v) => [v.id, v.start]));
    if (s) {
      const id = free("s", taken);
      onPlan((o) => ({ ...o, stores: [...o.stores, { id, kind, name: `${s.name} ${o.stores.filter((x) => x.kind === kind).length + 1}`, values, ...(kind === "tank" ? { substance: "H2O" } : {}), ...(kind === "mover" ? { carries: [] } : {}) }] }));
      onAt(id);
    } else if (p) {
      const id = free("p", taken);
      const used = new Set<string>();
      const ports: Record<string, string> = {};
      for (const x of p.ports) { // the first store that fits and is not used yet
        const fits = plan.stores.find((q) => x.kinds.includes(q.kind) && !used.has(q.id))?.id;
        if (fits && !x.optional) { ports[x.id] = fits; used.add(fits); }
      }
      onPlan((o) => ({ ...o, processes: [...o.processes, { id, kind, name: p.name, ports, values, texts: Object.fromEntries(p.texts.map((t) => [t.id, t.start])), new: false }] }));
      onAt(id);
    }
  };
  const wrong = new Set([...answer.lacks, ...answer.never].map((x) => x.at));
  const row = (id: string, name: string) => <button type="button" className="link" key={id} aria-current={at === id} onClick={() => onAt(id)}>{name}{wrong.has(id) ? <TriangleAlert size={14} className="warned" /> : null}</button>;
  return (
    <nav className="parts groups" aria-label="Parts of the machine">
      {row("for", "What it is for")}
      {row("place", "Place and time")}
      <h3>What holds something</h3>
      {plan.stores.map((s) => row(s.id, s.name))}
      <select aria-label="Add a store" value="" onChange={(e) => add(e.target.value)}><option value="">Add a store</option>{about.stores.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
      <h3>What carries it</h3>
      {plan.processes.map((p) => row(p.id, p.name))}
      <select aria-label="Add a process" value="" onChange={(e) => add(e.target.value)}><option value="">Add a process</option>{[...new Set(about.processes.map((p) => p.group))].map((g) => <optgroup key={g} label={g}>{about.processes.filter((p) => p.group === g).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>)}</select>
      <Button small kind="quiet" onClick={() => onState(state === "active" ? "archived" : "active")}>{state === "active" ? "Put this machine away" : "Take it up again"}</Button>
    </nav>
  );
}

/** A number that may be typed freely; it counts when it is one. */
function Amount({ v, value, onChange }: { v: Value; value: number; onChange: (x: number) => void }) {
  const [text, setText] = useState(String(value));
  useEffect(() => { if (Number(text.replace(",", ".")) !== value) setText(String(value)); }, [value]);
  const beyond = v.most !== null && (v.lower ? value < v.most : value > v.most);
  const ahead = !beyond && v.shown !== null && (v.lower ? value < v.shown : value > v.shown);
  return (
    <label className="field">{v.name}
      <span className="joined"><input id={`v-${v.id}`} inputMode="decimal" value={text} onChange={(e) => { setText(e.target.value); const x = Number(e.target.value.replace(",", ".")); if (e.target.value.trim() && Number.isFinite(x)) onChange(x); }} /><em>{v.unit}</em></span>
      {beyond ? <small className="bad">Impossible: {v.why}.</small> : ahead ? <small className="warn">Forecast. Shown so far: {neat(v.shown!)}. {v.why}.</small> : v.about ? <small>{v.about}</small> : v.shown !== null ? <small>Shown so far: {neat(v.shown)}. {v.why}.</small> : null}
    </label>
  );
}

function Editor({ about, plan, at, onAt, onPlan }: { about: About; plan: Plan; at: string; onAt: (s: string) => void; onPlan: (f: (p: Plan) => Plan) => void }) {
  const store = plan.stores.find((s) => s.id === at);
  const process = plan.processes.find((p) => p.id === at);
  if (store) {
    const k = about.stores.find((x) => x.id === store.kind)!;
    const set = (what: Partial<Store>): void => onPlan((o) => ({ ...o, stores: o.stores.map((s) => (s.id === at ? { ...s, ...what } : s)) }));
    const gone = (): void => { onPlan((o) => ({ ...o, stores: o.stores.filter((s) => s.id !== at).map((s) => (s.carries ? { ...s, carries: s.carries.filter((c) => c !== at) } : s)), goals: o.goals.filter((g) => g.store !== at), processes: o.processes.map((p) => ({ ...p, ports: Object.fromEntries(Object.entries(p.ports).filter(([, v]) => v !== at)) })) })); onAt("for"); };
    return (
      <div key={at} className="chosen">
        <div className="legtop"><h3>{KEEPS[k.id]}</h3><Button small kind="quiet" onClick={gone}><Trash2 size={14} />Take away</Button></div>
        <p className="muted">{k.about}</p>
        <label className="field">Name<input value={store.name} maxLength={40} onChange={(e) => set({ name: e.target.value })} /></label>
        {store.kind === "tank" ? <label className="field">Substance<select value={store.substance} onChange={(e) => set({ substance: e.target.value })}>{about.substances.map((s) => <option key={s.id} value={s.id}>{s.name}, {s.id}</option>)}</select></label> : null}
        <div className="grid2">{k.values.map((v) => <Amount key={v.id} v={v} value={store.values[v.id] ?? v.start} onChange={(x) => set({ values: { ...store.values, [v.id]: x } })} />)}</div>
        {store.kind === "body" || store.kind === "tank" ? <label className="tick"><input type="checkbox" checked={store.found ?? false} onChange={(e) => set({ found: e.target.checked })} /><span><b>It lies there already</b><small>Soil, ice, ore: it is not brought along and not weighed.</small></span></label> : null}
        {store.kind === "body" || store.kind === "bus" ? <label className="tick"><input type="checkbox" checked={store.dark ?? false} onChange={(e) => set({ dark: e.target.checked })} /><span><b>The Sun never shines on it</b><small>It stands in a dark crater, in a cave or under soil. Cells and mirrors on it give nothing.</small></span></label> : null}
        {store.kind === "mover" && plan.stores.some((s) => s.kind === "tank") ? <fieldset className="field"><legend>Carries these tanks</legend>{plan.stores.filter((s) => s.kind === "tank").map((t) => <label className="tick" key={t.id}><input type="checkbox" checked={store.carries?.includes(t.id) ?? false} onChange={(e) => set({ carries: e.target.checked ? [...(store.carries ?? []), t.id] : (store.carries ?? []).filter((x) => x !== t.id) })} /><span>{t.name}</span></label>)}</fieldset> : null}
      </div>
    );
  }
  if (process) {
    const k = about.processes.find((x) => x.id === process.kind)!;
    const set = (what: Partial<Process>): void => onPlan((o) => ({ ...o, processes: o.processes.map((p) => (p.id === at ? { ...p, ...what } : p)) }));
    return (
      <div key={at} className="chosen">
        <div className="legtop"><h3>{k.name}</h3><Button small kind="quiet" onClick={() => { onPlan((o) => ({ ...o, processes: o.processes.filter((p) => p.id !== at) })); onAt("for"); }}><Trash2 size={14} />Take away</Button></div>
        <p className="muted">{k.about}</p>
        <label className="field">Name<input value={process.name} maxLength={60} onChange={(e) => set({ name: e.target.value })} /></label>
        {k.texts.map((t) => <label className="field" key={t.id}>{t.name}<input value={process.texts[t.id] ?? ""} maxLength={200} onChange={(e) => set({ texts: { ...process.texts, [t.id]: e.target.value } })} /><small>Known substances: {about.substances.map((s) => s.id).join(", ")}.</small></label>)}
        <div className="grid2">
          {k.ports.map((x) => <label className="field" key={x.id}>{x.name}<select value={process.ports[x.id] ?? ""} onChange={(e) => { const ports = { ...process.ports }; if (e.target.value) ports[x.id] = e.target.value; else delete ports[x.id]; set({ ports }); }}><option value="">{x.optional ? "Nothing" : "Choose"}</option>{plan.stores.filter((s) => x.kinds.includes(s.kind)).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}{x.kinds.filter((o) => about.outside[o]).map((o) => <option key={o} value={o}>{about.outside[o]}</option>)}</select></label>)}
          {k.values.map((v) => <Amount key={v.id} v={v} value={process.values[v.id] ?? v.start} onChange={(y) => set({ values: { ...process.values, [v.id]: y } })} />)}
        </div>
        <label className="tick"><input type="checkbox" checked={process.new} onChange={(e) => set({ new: e.target.checked })} /><span><b>Nobody has shown this yet</b><small>Then everything about it is a forecast, and the built machine may differ far more from your drawing, for better or worse.</small></span></label>
      </div>
    );
  }
  if (at === "place") {
    return (
      <div key="place" className="chosen">
        <h3>Place and time</h3>
        <div className="grid2">
          <label className="field">Place<select value={plan.place} onChange={(e) => { const p = about.places.find((x) => x.id === e.target.value)!; onPlan((o) => ({ ...o, place: p.id, around: { ...p.values } })); }}>{about.places.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
          <Amount v={{ id: "hours", name: "Length of the trial", unit: "hours", start: 24, low: 0.001, high: 876600, shown: null, most: null, why: "", about: "A lunar day has 709 hours, a year 8,766.", lower: false }} value={plan.hours} onChange={(hours) => onPlan((o) => ({ ...o, hours }))} />
        </div>
        <h3>Surroundings</h3>
        <div className="grid2">{about.around.map((v) => <Amount key={v.id} v={v} value={plan.around[v.id] ?? v.start} onChange={(x) => onPlan((o) => ({ ...o, around: { ...o.around, [v.id]: x } }))} />)}</div>
      </div>
    );
  }
  const goal = (i: number, what: Partial<Goal>): void => onPlan((o) => ({ ...o, goals: o.goals.map((g, k) => (k === i ? { ...g, ...what } : g)) }));
  const unit = (g: Goal) => about.stores.find((k) => k.id === plan.stores.find((s) => s.id === g.store)?.kind)?.measure ?? ["", ""];
  return (
    <div key="for" className="chosen">
      <h3>What it is for</h3>
      <p className="muted">Say in numbers what the machine must reach. Without a goal nobody can tell whether it is any good.</p>
      {plan.goals.map((g, i) => (
        <div className="goalrow" key={i}>
          <select aria-label="Of" value={g.store} onChange={(e) => goal(i, { store: e.target.value })}>{plan.stores.map((s) => <option key={s.id} value={s.id}>{s.name}: {about.stores.find((k) => k.id === s.kind)?.measure[0]}</option>)}</select>
          <select aria-label="Direction" value={g.is} onChange={(e) => goal(i, { is: e.target.value as Goal["is"] })}><option value="at_least">at least</option><option value="at_most">at most</option></select>
          <span className="joined"><input aria-label="Goal" inputMode="decimal" key={`${i}-${plan.goals.length}`} defaultValue={g.value} onChange={(e) => { const x = Number(e.target.value.replace(",", ".")); if (e.target.value.trim() && Number.isFinite(x)) goal(i, { value: x }); }} /><em>{unit(g)[1]}</em></span>
          <select aria-label="When" value={g.always ? "always" : "end"} onChange={(e) => goal(i, { always: e.target.value === "always" })}><option value="end">at the end</option><option value="always">all the time</option></select>
          <IconButton label="Take this goal away" onClick={() => onPlan((o) => ({ ...o, goals: o.goals.filter((_, k) => k !== i) }))}><Trash2 size={15} /></IconButton>
        </div>
      ))}
      <label className="field narrow">It may weigh at most, in kg<input inputMode="decimal" defaultValue={plan.most_kg ?? ""} placeholder="any weight" onChange={(e) => { const x = Number(e.target.value.replace(",", ".")); onPlan((o) => ({ ...o, most_kg: e.target.value.trim() && Number.isFinite(x) && x > 0 ? x : undefined })); }} /><small>Everything that is brought along, contents of tanks included.</small></label>
      <div className="actions"><Button disabled={!plan.stores.length} onClick={() => onPlan((o) => ({ ...o, goals: [...o.goals, { store: o.stores[0]!.id, is: "at_least", value: 0, always: false }] }))}><Plus size={15} />Add a goal</Button></div>
    </div>
  );
}

const W = 760;
const BOX = { w: 150, h: 46 };

/** Where the energy and the matter go: wide lines carry much. */
function Flows({ about, plan, answer, at, onAt }: { about: About; plan: Plan; answer: Answer; at: string; onAt: (s: string) => void }) {
  if (!plan.stores.length) return <Empty title="The bench is empty"><p>Add a first store on the left: a body that is warm, a battery, a tank, or a mass that moves. Then add what carries something between them.</p></Empty>;
  const flows = answer.flows.filter((f) => f.kwh);
  const gives = [...new Set(flows.map((f) => f.from).filter((x) => about.outside[x]))];
  const takes = [...new Set(flows.map((f) => f.to).filter((x) => about.outside[x]))];
  const cols = plan.stores.length > 5 ? 2 : 1;
  const rows = Math.max(Math.ceil(plan.stores.length / cols), gives.length, takes.length);
  const H = rows * 74 + 14;
  const mid = (i: number, n: number): number => ((i + 0.5) * H) / n;
  const pos = new Map<string, [number, number]>();
  gives.forEach((id, i) => pos.set(`<${id}`, [70, mid(i, gives.length)]));
  takes.forEach((id, i) => pos.set(`>${id}`, [W - 70, mid(i, takes.length)]));
  plan.stores.forEach((s, i) => { const inCol = cols === 1 ? plan.stores.length : i % 2 ? Math.floor(plan.stores.length / 2) : Math.ceil(plan.stores.length / 2); pos.set(s.id, [cols === 1 ? W / 2 : i % 2 ? W / 2 + 105 : W / 2 - 105, mid(cols === 1 ? i : Math.floor(i / 2), inCol)]); });
  const most = Math.max(...flows.map((f) => f.watt!), 1e-9);
  const ends = (f: Flow): [[number, number], [number, number]] | null => { const a = pos.get(f.from) ?? pos.get(`<${f.from}`); const b = pos.get(f.to) ?? pos.get(`>${f.to}`); return a && b ? [a, b] : null; };
  return (
    <figure className="flows">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Where the energy goes">
        {flows.map((f, i) => {
          const e = ends(f);
          if (!e) return null;
          const [a, b] = e;
          const same = Math.abs(a[0] - b[0]) < 5;
          const out = b[0] >= a[0] ? 1 : -1;
          const wide = (id: string): number => (about.outside[id] ? 62 : BOX.w / 2);
          const x0 = a[0] + (same ? BOX.w / 2 : out * wide(f.from));
          const x1 = b[0] - (same ? -BOX.w / 2 : out * wide(f.to));
          const bend = same ? 60 : Math.max(26, Math.abs(x1 - x0) / 2);
          const shift = ((i % 5) - 2) * 5;
          return <path key={i} className={`flow ${f.by === at ? "on" : ""}`} strokeWidth={1.2 + 9 * Math.sqrt(f.watt! / most)} d={`M${x0},${a[1] + shift} C${x0 + (same ? bend : out * bend)},${a[1] + shift} ${x1 + (same ? bend : -out * bend)},${b[1] + shift} ${x1},${b[1] + shift}`} onClick={() => onAt(f.by)}><title>{`${f.name}: ${power(f.watt!)} from ${f.from_name} to ${f.to_name}, ${neat(f.kwh!)} kWh in all`}</title></path>;
        })}
        {[...pos].map(([id, [x, y]]) => {
          const s = plan.stores.find((q) => q.id === id);
          const r = answer.stores.find((q) => q.id === id);
          return (
            <g key={id} className={`node ${s ? s.kind : "out"} ${id === at ? "on" : ""}`} transform={`translate(${x - (s ? BOX.w / 2 : 62)},${y - BOX.h / 2})`} onClick={() => s && onAt(id)}>
              <rect width={s ? BOX.w : 124} height={BOX.h} rx={9} /><text x={10} y={r ? 19 : 28}>{((n) => (n.length > 20 ? `${n.slice(0, 19)}…` : n))(s ? s.name : about.outside[id.slice(1)]!)}</text>{r ? <text x={10} y={36} className="small">{neat(r.first)} → {neat(r.last)} {r.unit}</text> : null}
            </g>
          );
        })}
      </svg>
      {flows.length ? <figcaption>Mean power, energy from left to right. A wide line carries much. Click a line to see what makes it.</figcaption> : null}
    </figure>
  );
}

function Result({ answer, problem, open, onAt }: { answer: Answer; problem: string; open: Open[]; onAt: (s: string) => void }) {
  const good = answer.outcome === "within_limits";
  const matter = answer.flows.filter((f) => f.kg);
  const end = answer.hours?.at(-1) ?? 0;
  const clock: [string, number] = end < 0.05 ? ["seconds", 3600] : end < 3 ? ["minutes", 60] : end <= 100 ? ["hours", 1] : ["days", 1 / 24];
  return (
    <aside className="part answer" aria-label="What it does">
      <span className={`stand ${answer.class === "Forecast" ? "stand-development" : "stand-operating"}`}>{answer.class}</span>
      {problem ? <p className="note bad">{problem}</p> : null}
      <p className={`outcome ${good ? "" : "bad"}`}>{good ? <Check size={17} /> : <TriangleAlert size={17} />}{answer.summary}</p>
      {answer.never.map((x) => <button type="button" className="said bad" key={x.text} onClick={() => onAt(x.at)}>{x.text}</button>)}
      {answer.lacks.map((x) => <button type="button" className="said" key={x.text} onClick={() => x.at && onAt(x.at)}>{x.text}</button>)}
      {answer.goals.length ? <><h3>Goals</h3><ul className="checklist">{answer.goals.map((g) => <li key={g.text} className={g.met ? "ok" : "no"}>{g.met ? <Check size={15} /> : <TriangleAlert size={15} />}<div><b>{g.text}</b><small>Found: {neat(g.found)} {g.unit}{g.unit === "K" ? `, ${num(g.found - 273.15, 1)} °C` : ""}</small></div></li>)}</ul></> : null}
      {answer.notes.map((x) => <p key={x.text} className={`note ${x.bad ? "bad" : ""}`}>{x.text}</p>)}
      {answer.ahead.length ? <><h3>Beyond what was shown</h3><ul className="plainlist">{answer.ahead.map((x) => <li key={x.text}>{x.text}</li>)}</ul></> : null}
      {answer.hours?.length ? answer.stores.map((s) => <Chart key={s.id} title={s.name} unit={s.unit} x={answer.hours!.map((h) => h * clock[1])} courses={[{ name: s.what, y: s.y }]} zero={s.kind !== "body"} along={(t) => `after ${neat(t)} ${clock[0]}`} />) : null}
      {answer.weight?.parts.length ? <details className="weight"><summary>What it weighs: about {neat(answer.weight.brought)} kg</summary><table className="plain"><tbody>{answer.weight.parts.map((p) => <tr key={p.id + p.name}><td>{p.name}<small>{p.source}</small></td><td className={p.assumed ? "warned" : ""}>{neat(p.kg)} kg</td></tr>)}<tr><td>Frame and cables<small>17.7 % of an empty craft</small></td><td>{neat(answer.weight.frame)} kg</td></tr><tr><td>What a sketch grows by<small>30 %</small></td><td>{neat(answer.weight.growth)} kg</td></tr>{answer.weight.contents ? <tr><td>What the tanks hold at the beginning</td><td>{neat(answer.weight.contents)} kg</td></tr> : null}</tbody></table><p className="muted">An estimate from hardware that was built or drawn, one figure for each kind of block. Good to about 40 % for power stations; small apparatus with pumps and valves is far heavier.</p></details> : null}
      {matter.length ? <details><summary>Matter that moved</summary><table className="plain"><tbody>{matter.map((f, i) => <tr key={i}><td>{f.name}<small>{f.from_name} to {f.to_name}</small></td><td>{neat(f.kg!)} kg</td></tr>)}</tbody></table></details> : null}
      {answer.flows.some((f) => f.kwh) ? <details><summary>Energy that moved</summary><table className="plain"><tbody>{answer.flows.filter((f) => f.kwh).map((f, i) => <tr key={i}><td>{f.name}<small>{f.from_name} to {f.to_name}</small></td><td>{power(f.watt!)}<small>{neat(f.kwh!)} kWh</small></td></tr>)}</tbody></table>{answer.error !== undefined ? <p className="muted">The books close to {(answer.error * 100).toExponential(0)} %.</p> : null}</details> : null}
      {open.length ? <details><summary>What nobody can know before it is built</summary><table className="plain"><tbody>{open.map((o) => <tr key={`${o.at}${o.name}`}><td>{o.of}<small>{o.name}</small></td><td>{neat(o.thought)} {o.unit}<small>± {num(o.half * 100)} %{o.forecast ? ", forecast" : ""}</small></td></tr>)}</tbody></table></details> : null}
    </aside>
  );
}

// -- built and tried -----------------------------------------------------------------------------------------------------------------------

function BuiltOnes({ m, settle, onBuilt }: { m: Full; settle: () => Promise<void>; onBuilt: () => Promise<void> }) {
  const [guess, setGuess] = useState<"holds" | "fails" | null>(null);
  const [remark, setRemark] = useState("");
  const [busy, setBusy] = useState(false);
  const [one, setOne] = useState<string | null>(m.tests[0]?.id ?? null);
  const { data } = useQuery({ queryKey: ["machine-test", one], queryFn: () => get<Test>(`/laboratory/tests/${one}`), enabled: !!one, staleTime: Infinity });
  const go = async (): Promise<void> => {
    setBusy(true);
    await settle();
    const r = await attempt(() => post<Test>(`/laboratory/machines/${m.id}/built`, { guess, remark }));
    if (r) { await onBuilt(); await refresh("machines", "chronicle", "experiments"); setOne(r.id); setGuess(null); setRemark(""); }
    setBusy(false);
  };
  const ready = m.answer.lacks.length === 0 && m.answer.never.length === 0 && m.plan.goals.length > 0;
  return (
    <div className="alone builtmachine">
      <section>
        <h2>Build it and try it</h2>
        <p className="muted">A drawing is exact, a machine is not. Each value that cannot be known beforehand comes out a little different, by a fixed rule and without chance. What nobody has shown yet can differ most. Every test narrows it.</p>
        <p>The drawing says: {m.answer.summary}</p>
        <div className="seg">{([["holds", "I expect it to work"], ["fails", "I expect it to fail"]] as const).map(([id, n]) => <button type="button" key={id} aria-pressed={guess === id} onClick={() => setGuess(id)}>{n}</button>)}</div>
        <label className="field">Why do you think so?<textarea rows={3} maxLength={2000} value={remark} onChange={(e) => setRemark(e.target.value)} /></label>
        <div className="actions"><Button kind="main" busy={busy} disabled={!guess || !ready} title={ready ? "" : m.plan.goals.length ? m.answer.summary : "Say first what the machine is for."} onClick={() => void go()}>Build it and try it</Button></div>
        {m.tests.length ? <><h3>Tests so far</h3><div className="list things">{m.tests.map((t, i) => <button type="button" className="link" key={t.id} aria-current={one === t.id} onClick={() => setOne(t.id)}><span>Number {m.tests.length - i}<i>{moment(t.created_at)}{t.digest === m.digest ? "" : ", an earlier drawing"}</i></span><small className={t.verdict === "holds" ? "good" : "bad"}>{t.surprises ? `${t.surprises} surprise${t.surprises > 1 ? "s" : ""}` : "No surprise"}</small></button>)}</div></> : null}
      </section>
      {data ? (
        <section className="testone">
          <h2>{data.title}</h2>
          <p className={`outcome ${data.verdict === "holds" ? "" : "bad"}`}>{data.verdict === "holds" ? <Check size={17} /> : <TriangleAlert size={17} />}{data.assessment.summary}</p>
          <p>{data.metrics.right ? "It went as you expected." : `You expected it to ${data.guess === "holds" ? "work" : "fail"}; it did not go that way.`}</p>
          <table className="plain"><thead><tr><th>Goal</th><th>Drawing</th><th>Built</th></tr></thead><tbody>{data.metrics.real.map((g, i) => <tr key={g.text}><td>{g.text}</td><td>{neat(data.metrics.thought[i]!.found)} {g.unit}</td><td className={g.met ? "good" : "bad"}>{neat(g.found)} {g.unit}</td></tr>)}</tbody></table>
          {data.metrics.surprises.map((s) => <div className="surprise" key={s.goal}><b>{s.better ? "Better" : "Worse"} than thought: {s.goal}</b><p>{neat(s.found)} instead of {neat(s.thought)} {s.unit}.</p>{s.why.length ? <ul className="plainlist">{s.why.map((w) => <li key={w.of + w.name}>{w.of}: {w.name.toLowerCase()} is {neat(w.true)} {w.unit}, not {neat(w.thought)}{w.forecast ? ". Nobody had shown it before" : ""}.</li>)}</ul> : <p className="muted">No single value explains it; several small differences added up.</p>}</div>)}
          {data.purpose ? <><h3>What you wrote before</h3><p>{data.purpose}</p></> : null}
          <details><summary>What is left out</summary><ul className="plainlist">{data.assessment.limits.map((t) => <li key={t}>{t}</li>)}</ul></details>
        </section>
      ) : null}
    </div>
  );
}
