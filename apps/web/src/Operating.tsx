/** Operating day by day: the plan of a base or a machine, its run through months and years, and the search for the cause of a fault. */

import { useQuery } from "@tanstack/react-query";
import { CalendarClock, Check, ChevronRight, Plus, Search, Trash2, TriangleAlert, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { attempt, refresh, runJob } from "./actions";
import { type Job, get, post, put, query, works } from "./api";
import { Chart, type Course, ticks } from "./charts";
import { ExportButton } from "./Evidence";
import { moment, num } from "./format";
import { Cases, type Check_, Checks, type Drawn, type Field, FieldRow, type Kind, PlaceField, type Trusted, type Value, type Values } from "./Proving";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, IconButton, Rename } from "./ui";

interface Part { id: string; kind: string; source: string; name: string; count: number; values: Values; how: Values; said: string[] }
type Supply = Record<string, number>;
interface Fault { day: number; part: string; fault: string; size: number | null; lasts: number }
interface Plan { values: Values; parts: Part[]; supplies: Supply[]; faults: Fault[]; days: number; drill: number }
interface Fitting { id: string; name: string; unit: string; low: number; high: number; usual: number; about: string }
interface RunBrief { id: string; created_at: string; verdict: string; summary: string; digest: string; days: number; drill: boolean; cause: string | null }
interface Full { id: string; project_id: string; name: string; aim: string; state: "active" | "archived"; plan: Plan; digest: string; lacking: string[]; runs: RunBrief[]; fitting: Record<string, Fitting[]> }
interface Brief { id: string; name: string; state: "active" | "archived"; place: string | null; body: string; days: number; people: number | null; last: RunBrief | null; runs: number }
interface About { plan: Kind; ways: Record<string, Kind>; kinds: Record<string, Kind>; most: number; begin: { id: string; name: string; about: string }[]; stores: { id: string; name: string }[]; limits: string[]; assumptions: string[]; trust: Trusted[] }
interface SourceList { kind: string; name: string; about: string; usual: string; real: { id: string; name: string }[]; own: { id: string; name: string }[] }
interface Channel { id: string; name: string; unit: string; part: string; free: boolean; exact: number; y: number[] }
interface Single { part: string; name: string; fault: string; what: string; size: number; unit: string; day: number; holds: boolean; text: string }
interface Body {
  measures?: { phase: number; asks: string; has: string; met: boolean | null }[];
  outcome: string; summary: string; days: number; day: number; checks: Check_[]; channels: Channel[]; readings: Record<string, number[]>; log: { day: number; text: string; level: string }[]; singles: Single[];
  hardest: { day: number; of: string; hours: number[]; from: number; charts: Drawn[] } | null; names: Record<string, string>; season: number[]; dust: number[]; light: number[]; cold: number[]; warm: number[];
  energy: Record<string, Record<string, number>>; mass: Record<string, Record<string, number>>;
  contact?: { hours: number[]; delay: number[]; longest: number; wait: number; quiet: [number, number][]; stations: { id: string; hours: number }[]; relays: { name: string; passes: number | null; mbit: number | null; silent: number | null }[]; windows: { from: number; to: number }[] };
}
interface Cause { part: string; name: string; fault: string; what: string; about: string; size: number; unit: string; day: number; left: number; against: [string, number][] }
interface Found { day: number | null; odd: { id: string; name: string }[]; causes: Cause[]; text: string; names?: Record<string, string>; hidden: { part: string; fault: string; size: number; day: number } | null }
interface Run { id: string; created_at: string; verdict: string; assessment: { summary: string; assumptions: string[]; limits: string[] }; plan: Plan; result: Body | null; cause: Found | null }

const useAbout = () => useQuery({ queryKey: ["operating"], queryFn: () => get<About>("/operating"), staleTime: Infinity });
const SHOWN = { holds: "Holds", fails: "Does not hold", no_answer: "No answer" } as Record<string, string>;
const dayWord = (body: unknown): string => (body === "mars" ? "Martian days" : "days");

// -- the list beside the rail -------------------------------------------------------------------------------------------------

export function Operations() {
  const project = useGame((s) => s.project);
  const { data: about } = useAbout();
  const { data: list } = useQuery({ queryKey: ["operations", project], queryFn: () => get<Brief[]>(`/operating/operations?${query({ project_id: project })}`), enabled: !!project });
  const [making, setMaking] = useState(false);
  const [old, setOld] = useState(false);
  const rows = (list ?? []).filter((i) => old || i.state === "active");
  return (
    <>
      <h2>Operate</h2>
      <p className="muted">A base or a machine is run through months and years: light, cold, stores, walks, drives and contact, day by day. It has a clock of its own. The world stays at 31 December 2026.</p>
      <div className="actions"><Button kind="main" onClick={() => setMaking(true)}><Plus size={15} />New operation</Button></div>
      {!list ? <span className="spin" /> : rows.length ? (
        <div className="list">{rows.map((i) => (
          <button type="button" className="mission" key={i.id} onClick={() => game().set({ operation: i.id })}><b>{i.name}</b><small>{i.place}, {num(i.days)} {dayWord(i.body)}{i.people ? `, ${num(i.people)} people` : ", no people"}</small><em>{i.last ? `${SHOWN[i.last.verdict]}. ${i.runs} run${i.runs === 1 ? "" : "s"}` : "Not run yet"}</em></button>
        ))}</div>
      ) : <Empty title="No operation yet"><p>Begin with a base for four people on Mars or on the Moon, or with a rover alone. Each begins with a plan that holds, and you change it.</p></Empty>}
      {list?.some((i) => i.state === "archived") ? <label className="switch"><input type="checkbox" checked={old} onChange={(e) => setOld(e.target.checked)} /><span>Show those put away</span></label> : null}
      {making && about && project ? <Beginning about={about} project={project} onClose={() => setMaking(false)} /> : null}
    </>
  );
}

function Beginning({ about, project, onClose }: { about: About; project: string; onClose: () => void }) {
  const [which, setWhich] = useState(about.begin[0]!.id);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const it = about.begin.find((b) => b.id === which)!;
  const go = async (): Promise<void> => {
    setBusy(true);
    const made = await attempt(() => post<Full>("/operating/operations", { project_id: project, name, begin: which }));
    setBusy(false);
    if (!made) return;
    await refresh("operations", "chronicle");
    game().set({ operation: made.id });
    onClose();
  };
  return (
    <Dialog title="New operation" onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" busy={busy} onClick={() => void go()}>Begin</Button></>}>
      <label className="field">Begin with<select value={which} onChange={(e) => setWhich(e.target.value)}>{about.begin.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label>
      <p className="muted">{it.about}</p>
      <label className="field">Name<input autoFocus value={name} maxLength={80} placeholder={it.name} onChange={(e) => setName(e.target.value)} /></label>
    </Dialog>
  );
}

// -- one operation ------------------------------------------------------------------------------------------------------------------

export function Operating() {
  const id = useGame((s) => s.operation);
  const { data: about } = useAbout();
  const { data, error } = useQuery({ queryKey: ["operation", id], queryFn: () => get<Full>(`/operating/operations/${id}`), enabled: !!id, staleTime: 0 });
  if (!id) return null;
  if (error) return <div className="workshop proving"><header><p className="note bad">{error.message}</p><span className="gap" /><IconButton label="Close" onClick={() => game().set({ operation: null })}><X size={19} /></IconButton></header></div>;
  return about && data?.id === id ? <Desk key={id} about={about} first={data} /> : <div className="workshop proving"><span className="spin" /></div>;
}

type Tab = "plan" | "result" | "values" | "trust";

function Desk({ about, first }: { about: About; first: Full }) {
  const [op, setOp] = useState(first);
  const [tab, setTab] = useState<Tab>(first.runs.length ? "result" : "plan");
  const [run, setRun] = useState<string | null>(first.runs[0]?.id ?? null);
  const [busy, setBusy] = useState(false);
  const close = (): void => { game().set({ operation: null }); void refresh("operations", "chronicle"); };
  const again = async (): Promise<void> => { const r = await attempt(() => get<Full>(`/operating/operations/${op.id}`)); if (r) setOp(r); };
  const change = async (what: object): Promise<void> => { const r = await attempt(() => put<Full>(`/operating/operations/${op.id}`, what)); if (r) setOp(r); };
  const unsent = useRef<() => Promise<void>>(async () => {}); // the last value typed, which waits a moment before it is sent
  const start = async (): Promise<void> => {
    setBusy(true);
    if ((await attempt(async () => { await unsent.current(); return true; })) === undefined) return setBusy(false);
    const id = await runJob(`/operating/operations/${op.id}/runs`);
    setBusy(false);
    await again();
    if (id) { setRun(id); setTab("result"); }
  };
  return (
    <div className="workshop proving operating">
      <header>
        <CalendarClock size={20} />
        <Rename value={op.name} onSave={(name) => void change({ name })} />
        <nav className="tabs" role="tablist">
          {([["plan", "Plan"], ["result", "What happened"], ["values", "Measured values"], ["trust", "How far to trust it"]] as [Tab, string][]).map(([t, n]) => <button type="button" role="tab" key={t} aria-selected={tab === t} onClick={() => setTab(t)}>{n}</button>)}
        </nav>
        <span className="gap" />
        {(tab === "result" || tab === "values") && op.runs.length ? <select aria-label="Run" value={run ?? ""} onChange={(e) => setRun(e.target.value)}>{op.runs.map((r, i) => <option key={r.id} value={r.id}>Run {op.runs.length - i}, {moment(r.created_at)}: {SHOWN[r.verdict]?.toLowerCase()}</option>)}</select> : null}
        {(tab === "result" || tab === "values") && run ? <ExportButton what="operation" id={run} /> : null}
        <Button kind="main" busy={busy} disabled={op.lacking.length > 0} title={op.lacking.join(" ")} onClick={() => void start()}>Run it</Button>
        <IconButton label="Close the operation" onClick={close}><X size={19} /></IconButton>
      </header>
      {tab === "plan" ? <Planning about={about} op={op} busy={busy} onOp={setOp} unsent={unsent} onState={(state) => void change({ state }).then(() => state === "archived" && close())} />
        : tab === "trust" ? <Trust about={about} />
        : !run ? <div className="alone"><Empty title="Not run yet"><p>The plan is ready to be run when nothing is missing under Plan.</p><Button kind="main" onClick={() => setTab("plan")}>Back to the plan</Button></Empty></div>
        : <Shown key={`${run}${tab}`} run={run} tab={tab} onSearched={() => void again()} />}
    </div>
  );
}

// -- the plan ------------------------------------------------------------------------------------------------------------------------------

const EXTRA = [["parts", "Hardware"], ["supplies", "Supplies that arrive"], ["faults", "Faults"]] as const;

function Planning({ about, op, busy, onOp, onState, unsent }: { about: About; op: Full; busy: boolean; onOp: (o: Full) => void; unsent: { current: () => Promise<void> }; onState: (s: string) => void }) {
  const [plan, setPlan] = useState<Plan>(op.plan);
  const [group, setGroup] = useState<string>("aim");
  const [problem, setProblem] = useState("");
  const sent = useRef(JSON.stringify(op.plan));
  const turn = useRef(0);
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs") });
  const job = busy ? jobs.find((j) => j.kind === "operation" && works(j)) : undefined;
  useEffect(() => {
    const plain = JSON.stringify(plan);
    if (plain === sent.current) return;
    const mine = ++turn.current;
    const t = setTimeout(() => void (async () => {
      try {
        const r = await put<Full>(`/operating/operations/${op.id}`, { plan });
        sent.current = plain;
        if (mine === turn.current) { onOp(r); setProblem(""); if (r.plan.parts.some((p, i) => p.id !== plan.parts[i]?.id || p.name !== plan.parts[i]?.name)) { sent.current = JSON.stringify(r.plan); setPlan(r.plan); } }
      } catch (e) { if (mine === turn.current) setProblem(e instanceof Error ? e.message : String(e)); }
    })(), 400);
    return () => clearTimeout(t);
  }, [plan]);
  unsent.current = async () => {
    const plain = JSON.stringify(plan);
    if (plain === sent.current) return;
    turn.current++; // what still waits need not be sent any more
    sent.current = plain;
    onOp(await put<Full>(`/operating/operations/${op.id}`, { plan }));
  };
  useEffect(() => () => { const last = unsent.current; unsent.current = async () => {}; void last().catch(() => {}); }, []);
  const set = (id: string, v: Value): void => setPlan((o) => ({ ...o, values: { ...o.values, [id]: v } }));
  const fields = about.plan.fields.filter((f) => !f.only || f.only[1].includes(String(plan.values[f.only[0]])));
  const now = about.plan.groups.find((g) => g.id === group);
  const origin = (f: Field, v: Value) => (v === f.start && f.basis ? { basis: f.basis, source: f.source } : { basis: "entered", source: "You" });
  return (
    <>
      <nav className="parts groups" aria-label="Parts of the plan">
        {[...about.plan.groups.map((g) => [g.id, g.name] as const), ...EXTRA].map(([id, name]) => (
          <button type="button" className="link" key={id} aria-current={id === group} onClick={() => setGroup(id)}>{name}{id === "parts" ? <small>{plan.parts.length}</small> : id === "supplies" && plan.supplies.length ? <small>{plan.supplies.length}</small> : id === "faults" && (plan.faults.length || plan.drill) ? <small>{plan.faults.length + (plan.drill ? 1 : 0)}</small> : null}<ChevronRight size={14} /></button>
        ))}
        <Button small kind="quiet" onClick={() => onState(op.state === "active" ? "archived" : "active")}>{op.state === "active" ? "Put this operation away" : "Take it up again"}</Button>
      </nav>
      <section className="form" aria-label={now?.name ?? group}>
        {now ? (
          <>
            <h2>{now.name}</h2>
            <p className="muted">{now.about}</p>
            {group === "aim" ? <PlaceField values={plan.values} onPick={(x) => setPlan((o) => ({ ...o, values: { ...o.values, ...x } }))} /> : null}
            {fields.filter((f) => f.group === group && !["place", "lat", "lon", "body"].includes(f.id)).map((f) => <FieldRow key={f.id} f={f} value={plan.values[f.id]} origin={origin(f, plan.values[f.id])} empty={plan.values[f.id] === null || plan.values[f.id] === undefined} onChange={(v) => set(f.id, v)} />)}
          </>
        ) : group === "parts" ? <Hardware about={about} project={op.project_id} plan={plan} onPlan={setPlan} />
          : group === "supplies" ? <Supplies about={about} plan={plan} onPlan={setPlan} />
          : <Faults plan={plan} fitting={op.fitting} onPlan={setPlan} />}
      </section>
      <aside className="part answer" aria-label="Where the plan stands">
        <h3>{op.lacking.length ? "Still missing" : "Ready to run"}</h3>
        {problem ? <p className="note bad">{problem}</p> : null}
        {op.lacking.length ? <ul className="plainlist">{op.lacking.map((t) => <li key={t}>{t}</li>)}</ul> : <p className="muted">{num(plan.days)} {dayWord(plan.values.body)} are calculated in steps of {plan.values.body === "mars" ? "ten" : "thirty"} minutes. That takes about half a minute.</p>}
        {job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %</small></div></div> : null}
        {op.runs.length ? <><h3>Runs so far</h3><ul className="checklist">{op.runs.slice(0, 8).map((r) => <li key={r.id} className={r.verdict === "holds" ? "ok" : r.verdict === "fails" ? "no" : "open"}>{r.verdict === "holds" ? <Check size={15} /> : <TriangleAlert size={15} />}<div><b>{moment(r.created_at)}</b>{r.digest === op.digest ? <em>this plan</em> : null}<small>{r.drill ? "With a hidden fault. " : ""}{r.summary}</small></div></li>)}</ul></> : null}
      </aside>
    </>
  );
}

function Hardware({ about, project, plan, onPlan }: { about: About; project: string; plan: Plan; onPlan: (f: (p: Plan) => Plan) => void }) {
  const { data: sources = [] } = useQuery({ queryKey: ["operating-sources", project], queryFn: () => get<SourceList[]>(`/operating/sources?${query({ project_id: project })}`), staleTime: 0 });
  const [adding, setAdding] = useState("");
  const change = (id: string, what: Partial<Part>): void => onPlan((o) => ({ ...o, parts: o.parts.map((p) => (p.id === id ? { ...p, ...what } : p)) }));
  const add = (kind: string): void => {
    const k = about.kinds[kind]!;
    const ids = new Set(plan.parts.map((p) => p.id));
    let n = 1;
    while (ids.has(`p${n}`)) n++;
    onPlan((o) => ({ ...o, parts: [...o.parts, { id: `p${n}`, kind, source: "usual", name: k.name, count: 1, values: Object.fromEntries(k.fields.filter((f) => f.start !== null).map((f) => [f.id, f.start])), how: Object.fromEntries(about.ways[kind]!.fields.map((f) => [f.id, f.start])), said: [] }] }));
    setAdding("");
  };
  return (
    <>
      <h2>Hardware</h2>
      <p className="muted">Usual values, real hardware of the register, or a saved version of your own invention. All parts of a base hang on one net.</p>
      {plan.parts.map((p) => {
        const s = sources.find((x) => x.kind === p.kind);
        const k = about.kinds[p.kind]!;
        const ways = about.ways[p.kind]!.fields.filter((f) => !f.only || f.only[1].includes(String(p.values[f.only[0]] ?? p.how[f.only[0]])));
        const shown = k.fields.filter((f) => !["place", "lat", "lon", "body"].includes(f.id) && (!f.only || f.only[1].includes(String(p.values[f.only[0]]))));
        return (
          <section className="leg" key={p.id}>
            <div className="legtop"><h3>{p.name}</h3><IconButton label={`Take ${p.name} away`} onClick={() => onPlan((o) => ({ ...o, parts: o.parts.filter((x) => x.id !== p.id), faults: o.faults.filter((f) => f.part !== p.id) }))}><Trash2 size={16} /></IconButton></div>
            <div className="prow"><label htmlFor={`s-${p.id}`}>What it is</label>
              <select id={`s-${p.id}`} value={p.source} onChange={(e) => change(p.id, { source: e.target.value })}>
                <option value="usual">Usual values</option>
                {s?.own.length ? <optgroup label="Your inventions">{s.own.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</optgroup> : null}
                {s?.real.length ? <optgroup label="Real hardware">{s.real.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</optgroup> : null}
              </select><span />
              {p.said.length ? <small>Not published, or assumed: {p.said.join("; ")}.</small> : null}</div>
            {["rover", "relay"].includes(p.kind) ? null : <div className="prow"><label htmlFor={`n-${p.id}`}>How many</label><span className="amount"><input id={`n-${p.id}`} type="number" min={1} max={1000} value={p.count} onChange={(e) => change(p.id, { count: Math.max(1, Math.round(+e.target.value)) })} /></span><span /></div>}
            {ways.map((f) => <FieldRow key={f.id} f={{ ...f, id: `${p.id}-${f.id}` }} value={p.how[f.id]} origin={p.how[f.id] === f.start ? { basis: f.basis, source: f.source } : { basis: "entered", source: "You" }} empty={false} onChange={(v) => change(p.id, { how: { ...p.how, [f.id]: v } })} />)}
            {p.source === "usual" ? <details><summary>Its values ({shown.length})</summary><div className="legvalues">{k.groups.map((g) => { const own = shown.filter((f) => f.group === g.id); return own.length ? <div key={g.id}><h4>{g.name}</h4>{own.map((f) => <FieldRow key={f.id} f={{ ...f, id: `${p.id}-${f.id}` }} value={p.values[f.id]} origin={p.values[f.id] === f.start && f.basis ? { basis: f.basis, source: f.source } : { basis: "entered", source: "You" }} empty={!f.optional && (p.values[f.id] === null || p.values[f.id] === undefined)} onChange={(v) => change(p.id, { values: { ...p.values, [f.id]: v } })} />)}</div> : null; })}</div></details> : null}
          </section>
        );
      })}
      {plan.parts.length < about.most ? <label className="field">Add a part<select value={adding} onChange={(e) => add(e.target.value)}><option value="">Choose…</option>{Object.values(about.kinds).map((k) => <option key={k.id} value={k.id}>{k.name}</option>)}</select></label> : null}
    </>
  );
}

function NumberCell({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  const [text, setText] = useState(String(value));
  useEffect(() => { if (Number(text) !== value) setText(String(value)); }, [value]);
  return <input aria-label={label} inputMode="decimal" value={text} onChange={(e) => { const t = e.target.value.replace(",", "."); setText(t); if (t.trim() !== "" && !Number.isNaN(Number(t))) onChange(Number(t)); }} />;
}

function Supplies({ about, plan, onPlan }: { about: About; plan: Plan; onPlan: (f: (p: Plan) => Plan) => void }) {
  const change = (i: number, k: string, v: number): void => onPlan((o) => ({ ...o, supplies: o.supplies.map((s, j) => (j === i ? { ...s, [k]: v } : s)) }));
  return (
    <>
      <h2>Supplies that arrive</h2>
      <p className="muted">Kilograms, on a day of the operation. Whether a rocket could bring them on that day is a question for the flights.</p>
      {plan.supplies.length ? <div className="scroll"><table className="cells"><thead><tr><th>Day</th>{about.stores.map((s) => <th key={s.id}>{s.name}</th>)}<th /></tr></thead><tbody>
        {plan.supplies.map((s, i) => <tr key={i}><td><NumberCell label="Day" value={s.day ?? 0} onChange={(v) => change(i, "day", v)} /></td>{about.stores.map((x) => <td key={x.id}><NumberCell label={x.name} value={s[x.id] ?? 0} onChange={(v) => change(i, x.id, v)} /></td>)}<td><IconButton label="Take this delivery away" onClick={() => onPlan((o) => ({ ...o, supplies: o.supplies.filter((_, j) => j !== i) }))}><Trash2 size={16} /></IconButton></td></tr>)}
      </tbody></table></div> : <p>No delivery is planned: everything is there on the first day.</p>}
      <div className="actions"><Button onClick={() => onPlan((o) => ({ ...o, supplies: [...o.supplies, { day: Math.min(180, Math.max(0, o.days - 1)), oxygen: 0, water: 0, food: 0, air: 0 }] }))}><Plus size={15} />Add a delivery</Button></div>
    </>
  );
}

function Faults({ plan, fitting, onPlan }: { plan: Plan; fitting: Record<string, Fitting[]>; onPlan: (f: (p: Plan) => Plan) => void }) {
  const change = (i: number, what: Partial<Fault>): void => onPlan((o) => ({ ...o, faults: o.faults.map((f, j) => (j === i ? { ...f, ...what } : f)) }));
  const able = plan.parts.filter((p) => fitting[p.id]?.length);
  return (
    <>
      <h2>Faults</h2>
      <p className="muted">Nothing fails by chance. A fault comes on the day that you set, in the size that you set, and stays until it is repaired.</p>
      {plan.faults.length ? <div className="scroll"><table className="cells faults"><thead><tr><th>Day</th><th>Part</th><th>Fault</th><th>Size</th><th>Repaired after days</th><th /></tr></thead><tbody>
        {plan.faults.map((f, i) => { const kinds = fitting[f.part] ?? []; const k = kinds.find((x) => x.id === f.fault); return (
          <tr key={i}>
            <td><NumberCell label="Day" value={f.day} onChange={(day) => change(i, { day })} /></td>
            <td><select aria-label="Part" value={f.part} onChange={(e) => { const first = fitting[e.target.value]![0]!; change(i, { part: e.target.value, fault: first.id, size: first.usual }); }}>{able.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></td>
            <td><select aria-label="Fault" value={f.fault} title={k?.about} onChange={(e) => change(i, { fault: e.target.value, size: kinds.find((x) => x.id === e.target.value)!.usual })}>{kinds.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></td>
            <td><span className="amount"><NumberCell label="Size" value={f.size ?? k?.usual ?? 0} onChange={(size) => change(i, { size })} />{k?.unit}</span></td>
            <td><NumberCell label="Repaired after days" value={f.lasts} onChange={(lasts) => change(i, { lasts })} /></td>
            <td><IconButton label="Take this fault away" onClick={() => onPlan((o) => ({ ...o, faults: o.faults.filter((_, j) => j !== i) }))}><Trash2 size={16} /></IconButton></td>
          </tr>); })}
      </tbody></table></div> : null}
      <p className="muted">0 in the last column: it is not repaired.</p>
      <div className="actions"><Button disabled={!able.length} onClick={() => { const p = able[0]!; const f = fitting[p.id]![0]!; onPlan((o) => ({ ...o, faults: [...o.faults, { day: 10, part: p.id, fault: f.id, size: f.usual, lasts: 0 }] })); }}><Plus size={15} />Set a fault</Button></div>
      <h3>A fault that you do not know</h3>
      <p>Controllers at NASA train with faults that they are not told about. Give the exercise a number: Cortexa lays one fault into the run, and only the measured values show it. The same number is always the same fault. Its name appears after the search for the cause.</p>
      <div className="prow"><label htmlFor="drill">Number of the exercise</label><span className="amount"><input id="drill" type="number" min={0} max={999} value={plan.drill} onChange={(e) => onPlan((o) => ({ ...o, drill: Math.min(999, Math.max(0, Math.round(+e.target.value))) }))} /></span><span /><small>0: none.</small></div>
    </>
  );
}

// -- what came of it ---------------------------------------------------------------------------------------------------------------------

function Shown({ run, tab, onSearched }: { run: string; tab: Tab; onSearched: () => void }) {
  const { data, error, refetch } = useQuery({ queryKey: ["operation-run", run], queryFn: () => get<Run>(`/operating/runs/${run}`), staleTime: Infinity });
  if (error) return <div className="alone"><p className="note bad">{error.message}</p></div>;
  if (!data) return <div className="alone"><span className="spin" /></div>;
  if (!data.result) return <div className="alone"><Empty title="This run gave no result"><p>{data.assessment.summary}</p></Empty></div>;
  return tab === "values" ? <Measured r={data} b={data.result} onSearched={() => { void refetch(); onSearched(); }} /> : <Happened r={data} b={data.result} />;
}

function Days({ title, unit, courses, free, n }: { title: string; unit: string; courses: Course[]; free?: boolean; n: number }) {
  const x = useMemo(() => Array.from({ length: n }, (_, i) => i), [n]);
  return <Chart title={title} unit={unit} x={x} courses={courses} zero={!free} along={(v) => `day ${num(v)}`} times={{ at: ticks(0, n, 6), text: (v) => num(v), name: "days" }} />;
}

function Happened({ r, b }: { r: Run; b: Body }) {
  const mars = r.plan.values.body === "mars";
  const c = b.contact;
  const hard = b.hardest;
  return (
    <>
      <nav className="parts daylog" aria-label="What happened on which day">
        <h3>Day by day</h3>
        {b.log.length ? <ol>{b.log.map((e, i) => <li key={i} className={e.level}><time>Day {num(e.day)}</time>{e.text}</li>)}</ol> : <p className="muted">Nothing out of the ordinary.</p>}
      </nav>
      <section className="form" aria-label="The answer">
        {r.plan.drill ? <p className="note warn">A fault lies hidden in this run. The checks below show what it did. Its cause can be sought under Measured values.</p> : null}
        <div className="answer"><p className={`outcome ${b.outcome === "within_limits" ? "good" : "bad"}`}>{b.outcome === "within_limits" ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{b.summary}</span></p></div>
        <Checks list={b.checks} />
        {b.singles.length ? <>
          <h3>What a single fault would do</h3>
          <p className="muted">Each fault alone, in its usual size, from day {num(b.singles[0]!.day)} on, near the time when the battery is lowest, and not repaired for thirty days.</p>
          <div className="scroll"><table><thead><tr><th>Part</th><th>Fault</th><th>Size</th><th>What no longer holds</th></tr></thead><tbody>{b.singles.map((s) => <tr key={s.part + s.fault}><td>{s.name}</td><td>{s.what}</td><td>{num(s.size, 1)} {s.unit}</td><td className={s.holds ? "good" : "bad"}>{s.text}</td></tr>)}</tbody></table></div>
        </> : null}
        {b.measures?.length ? <>
          <h3>Beside the measures of NASA</h3>
          <p className="muted">What the agency asks of the three phases of its base, after the plan of <a href="https://www.nasa.gov/wp-content/uploads/2026/10/hsmd-400-12172026-volume-02-moon-base.pdf" target="_blank" rel="noreferrer">17 December 2026</a>. For phase 3 it has named few figures yet.</p>
          <div className="scroll"><table className="plain measures"><thead><tr><th>Phase</th><th>Asked</th><th>Here</th></tr></thead><tbody>{b.measures.map((x) => <tr key={`${x.phase}${x.asks}`}><td>{x.phase}</td><td>{x.asks}</td><td className={x.met === true ? "good" : x.met === false ? "bad" : "muted"}>{x.has}</td></tr>)}</tbody></table></div>
        </> : null}
        <h3>What came in and where it went</h3>
        <div className="scroll"><table><thead><tr><th /><th>Came in</th><th>Used</th><th>Lost in the battery</th><th>Not needed</th><th>Change of the store</th></tr></thead><tbody>
          {Object.entries(b.energy).map(([id, e]) => <tr key={id}><th>{b.names[id] ?? "Base"}, kWh</th><td>{num(e.came!)}</td><td>{num(e.used!)}</td><td>{num(e.lost!)}</td><td>{num(e.spilled!)}</td><td>{num(e.kept!)}</td></tr>)}
          {Object.entries(b.mass).map(([id, m]) => <tr key={id}><th>{id === "air" ? "Air against leaks" : id[0]!.toUpperCase() + id.slice(1)}, kg</th><td>{num(m.came!)}</td><td>{num(m.used!)}</td><td /><td /><td>{num(m.left! - m.first!)}</td></tr>)}
        </tbody></table></div>
        <details><summary>Assumptions and limits</summary><ul className="plainlist">{[...r.assessment.assumptions, ...r.assessment.limits].map((t) => <li key={t}>{t}</li>)}</ul></details>
      </section>
      <aside className="part" aria-label="Courses">
        {hard ? <><h3>The hardest days: {num(hard.from)} to {num(hard.from + 2)}{hard.of !== "base" ? `, ${b.names[hard.of]}` : ""}</h3>{hard.charts.map((d) => <Chart key={d.title} title={d.title} unit={d.unit} x={hard.hours} courses={d.courses} zero={!d.free} along={(v) => `hour ${num(v, 1)}`} times={{ at: ticks(0, hard.hours.at(-1) ?? 1, 6), text: (v) => num(v), name: "hours" }} />)}</> : null}
        <h3>The place through this time</h3>
        <Days title="Sunlight on level ground" unit="kWh/m² a day" courses={[{ name: "Sunlight", y: b.light }]} n={b.days} />
        <Days title="Ground" unit="°C" free courses={[{ name: "Warmest", y: b.warm }, { name: "Coldest", y: b.cold }]} n={b.days} />
        {b.dust.length ? <Days title="Dust in the air" unit="optical depth" courses={[{ name: "Dust", y: b.dust }]} n={b.days} /> : null}
        {c ? <>
          <h3>Contact with the Earth</h3>
          <Days title="Hours of direct contact" unit="h a day" courses={[{ name: "Contact", y: c.hours }]} n={b.days} />
          <Days title="A signal takes, one way" unit={mars ? "min" : "s"} courses={[{ name: "Signal", y: mars ? c.delay.map((d) => d / 60) : c.delay }]} n={b.days} />
          <p className="muted">Longest time without direct contact: {num(c.longest, 1)} h{c.relays.length ? `; with ${c.relays.map((x) => `${x.name}: ${x.passes ? `${num(x.passes, 1)} passes and ${num(x.mbit ?? 0)} Mbit a day` : "no pass"}`).join(", ")}` : ""}.</p>
        </> : null}
      </aside>
    </>
  );
}

// -- measured values and the cause ----------------------------------------------------------------------------------------------------------

function Measured({ r, b, onSearched }: { r: Run; b: Body; onSearched: () => void }) {
  const groups = useMemo(() => {
    const g = new Map<string, Channel[]>();
    for (const c of b.channels) { const k = c.part || (c.id.startsWith("store.") || c.id.startsWith("air.") ? "stores" : "base"); g.set(k, [...(g.get(k) ?? []), c]); }
    return g;
  }, [b]);
  const f = r.cause;
  const odd = new Set(f?.odd.map((o) => o.id));
  const [at, setAt] = useState<string>(odd.size ? "odd" : groups.keys().next().value ?? "");
  useEffect(() => { if (odd.size) setAt("odd"); }, [f]);
  const [busy, setBusy] = useState(false);
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs") });
  const job = busy ? jobs.find((j) => j.kind === "cause" && works(j)) : undefined;
  const name = (k: string): string => (k === "odd" ? "Those that differ" : k === "base" ? "Net of the base" : k === "stores" ? "Stores and air" : b.names[k] ?? k);
  const list = at === "odd" ? b.channels.filter((c) => odd.has(c.id)) : groups.get(at) ?? [];
  const search = async (): Promise<void> => { setBusy(true); const id = await runJob(`/operating/runs/${r.id}/cause`); setBusy(false); if (id) onSearched(); };
  return (
    <>
      <nav className="parts groups" aria-label="Measured values by part">
        {[...(odd.size ? ["odd"] : []), ...groups.keys()].map((k) => <button type="button" className="link" key={k} aria-current={k === at} onClick={() => setAt(k)}>{name(k)}<small className={k === "odd" ? "warn" : ""}>{k === "odd" ? odd.size : groups.get(k)!.length}</small><ChevronRight size={14} /></button>)}
        <p className="legend">Each value is shown as an instrument would show it, rounded to the step that it can tell.</p>
      </nav>
      <section className="form" aria-label={name(at)}>
        <h2>{name(at)}</h2>
        <div className="grid2">{list.map((c) => <div key={c.id}><Days title={at === "odd" && c.part ? `${b.names[c.part]}: ${c.name.toLowerCase()}` : c.name} unit={c.unit} free={c.free} courses={[{ name: "Measured", y: b.readings[c.id] ?? c.y }]} n={b.days} /><small className="muted">Steps of the instrument: {Number(c.exact.toPrecision(2))} {c.unit}</small></div>)}</div>
      </section>
      <aside className="part answer" aria-label="Search for the cause">
        <h3>Search for the cause</h3>
        <p className="muted">The readings are compared with what they should be if nothing were wrong. Then every possible fault is tried, and its size fitted. The search does not know which faults you set.</p>
        <Button kind={f ? "plain" : "main"} busy={busy} onClick={() => void search()}><Search size={15} />{f ? "Search again" : "Find the cause"}</Button>
        {job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %</small></div></div> : null}
        {f ? <>
          <p className="outcome good"><Search size={18} /><span>{f.text}</span></p>
          {f.causes.length ? <table><thead><tr><th>Possible cause</th><th>Size</th><th>Unexplained</th></tr></thead><tbody>{f.causes.map((c, i) => <tr key={i}><th>{c.name}<small>{c.what}, since about day {num(c.day)}</small>{c.against.length ? <small>Speaks against it: {c.against.map(([id]) => f.names?.[id] ?? id).join(", ").toLowerCase()}</small> : null}</th><td>{num(c.size, 1)} {c.unit}</td><td>{num(c.left, 1)}</td></tr>)}</tbody></table> : null}
          {f.causes.length ? <p className="muted">Unexplained: how far the readings lie from this cause, in errors of the instruments. A true cause leaves less than 1.</p> : null}
          {f.hidden ? <p className="note">The hidden fault was: {b.names[f.hidden.part]}, {FAULT_NAMES[f.hidden.fault] ?? f.hidden.fault}, {num(f.hidden.size, 1)}, from day {num(f.hidden.day)} on.</p> : null}
        </> : null}
      </aside>
    </>
  );
}

const FAULT_NAMES: Record<string, string> = {
  panels: "part of the source failed", cells: "part of the battery failed", dust: "dust settled faster", heater: "the heating failed", insulation: "the insulation was damaged", radiator: "the radiator was blocked",
  draw: "a machine drew too much", air: "air escaped", water: "less water was won back", breath: "less oxygen was won back", scrubber: "carbon dioxide was taken out badly", pump: "the plant made less",
};

function Trust({ about }: { about: About }) {
  return (
    <div className="alone wide">
      <h2>How far to trust the calculation</h2>
      <p>It must first reproduce what was really measured. The hardware itself is judged by the calculations of the proving ground, which have published cases of their own.</p>
      <div className="scroll"><Cases list={about.trust} /></div>
      <h3>Assumptions</h3>
      <ul className="plainlist">{about.assumptions.map((t) => <li key={t}>{t}</li>)}</ul>
      <h3>Limits</h3>
      <ul className="plainlist">{about.limits.map((t) => <li key={t}>{t}</li>)}</ul>
    </div>
  );
}
