/** The real programmes, whose next steps the owner carries out in their real order, and programmes of the owner's own (D-87). */

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, CircleDashed, Lock, Plus, Puzzle, Rocket, Route, TriangleAlert, X } from "lucide-react";
import { type ReactNode, useEffect, useState } from "react";
import { attempt, refresh, showEntry } from "./actions";
import { type Mission, type MissionRow, type PlanSpec, get, post, put, query } from "./api";
import { Num } from "./Fly";
import { dates, moment } from "./format";
import { StarshipDialog } from "./Starship";
import { game, useGame } from "./store";
import { Term } from "./terms";
import { Ask, Button, Dialog, Empty, IconButton, Rename } from "./ui";
import { useIndustry } from "./worlds";

type State = "done" | "flown" | "taken" | "reviewed" | "follows" | "open" | "waits";
interface OpenStep { key: string; id: string; name: string; kind: string; date?: string }
interface Overview { id: string; name: string; country: string; summary: string; steps: number; done: number; yours: number; open: OpenStep[] }
interface StepRow { key: string; id: string; name: string; state: State; kind: string; date?: string; what: string; trusts: number }
interface Programme { id: string; name: string; summary: string; now: string; steps: StepRow[] }
interface Other { programme: string; id: string; name: string; of: string; state: State }
interface Flown { id: string; title: string; verdict: string; summary: string; at: string }
interface Point { state: "met" | "open" | "action" | "note"; text: string; seen?: string; source?: string }
interface Judged { answer: string; why?: string; points?: Point[]; legs?: { id: string; name: string; flight: { id: string; title: string } | null; points: Point[] }[] }
interface Rule { id: string; title: string; text: string }
interface LegRow { id: string; name: string; asks: string[]; assumed: string[]; ready: boolean; crew: number; completed: { entry: string; name: string; number: number }[]; flights: Flown[] }
interface Decided { id: string; how: string; flights: string[]; result: Judged; note?: string; created_at: string }
interface Step {
  key: string; state: State; kind: "flight" | "ground" | "made_of"; id: string; programme: string; name: string; what: string; proves: string; date?: string; source: { title: string; publisher: string; url: string } | null; uses: { id: string; name: string }[];
  needs: Other[]; needs_any: Other[][]; made_of: Other[]; also: Other[]; why: string; blocked: string; trusts: Other[]; legs: LegRow[]; decision: Decided | null; past: { id: string; how: string; created_at: string; withdrawn_at: string }[]; rules: Rule[];
}
interface Choices { goal: string; place: string; crew: number; hardware: string[]; inventions: string[]; requirements: { measure: string; value: number | null }[]; backups: Record<string, string>; survival: string; life: boolean }
interface OwnBrief { id: string; name: string; aim: string; state: "active" | "archived"; steps: number; done: number; next: string | null }
interface OwnStep { id: string; kind: "review" | "flight"; name: string; about: string; rule: Rule | null; state: State; decision: Decided | null; flights: Flown[]; mission_id: string | null }
interface Own { id: string; project_id: string; name: string; aim: string; state: string; choices: Choices; steps: OwnStep[]; next: string | null; category: { name: string; rules: Rule[] } | null; parts: { id: string; name: string; kind: string; trl: number | null }[]; used: { id: string; name: string; level: number }[]; past: number }
interface Offer { goals: { id: string; name: string; world: string }[]; measures: { id: string; name: string; unit: string; way: string }[]; kinds: string[] }
interface Invented { id: string; name: string; state: string; versions: { level: number; number: number }[] }

const DONE: State[] = ["done", "flown", "taken", "reviewed", "follows"];
const WORD: Record<State, string> = { done: "Done before the end of 2026", flown: "Flown by you", taken: "Taken as done", reviewed: "Review passed", follows: "Done, because its parts are", open: "Its turn has come", waits: "Its turn has not come" };

// -- the list beside the rail ---------------------------------------------------------------------------------------------------------------

export function ProgrammeList() {
  const project = useGame((s) => s.project);
  const { data: list } = useQuery({ queryKey: ["programmes", project], queryFn: () => get<Overview[]>(`/programmes?${query({ project_id: project })}`), enabled: !!project });
  const { data: mine = [] } = useQuery({ queryKey: ["own", project], queryFn: () => get<OwnBrief[]>(`/own?${query({ project_id: project })}`), enabled: !!project });
  const { data: drawn = [] } = useQuery({ queryKey: ["missions", project], queryFn: () => get<MissionRow[]>(`/missions?${query({ project_id: project })}`), enabled: !!project });
  const [naming, setNaming] = useState(false);
  const [plan, setPlan] = useState("");
  const [old, setOld] = useState(false);
  const [ship, setShip] = useState(false);
  const rows = mine.filter((m) => old || m.state === "active");
  return (
    <>
      <h2>Programmes</h2>
      <p className="muted">The real programmes stand where they stood on 31 December 2026. You carry out what comes next, in the real order. No step can be skipped.</p>
      <h3>Real programmes</h3>
      {!list ? <span className="spin" /> : (
        <div className="list">{list.map((p) => (
          <button type="button" className="mission" key={p.id} onClick={() => game().set({ programme: { id: p.id } })}>
            <b>{p.name}</b><small>{p.country} · {p.done} of {p.steps} steps done{p.yours ? `, ${p.yours} by you` : ""}</small>
            <Bar done={p.done - p.yours} yours={p.yours} of={p.steps} />
            {p.open[0] ? <em>Next: {p.open[0].name}{p.open.length > 1 ? `, and ${p.open.length - 1} more` : ""}</em> : null}
          </button>
        ))}</div>
      )}
      <button type="button" className="mission" onClick={() => setShip(true)}><b><Rocket size={15} /> Starship, flight by flight</b><small>The sixteen real flights with their objectives, what comes next, and a depot</small></button>
      {ship ? <StarshipDialog onClose={() => setShip(false)} /> : null}
      <h3>Your own</h3>
      {rows.length ? <div className="list">{rows.map((p) => (
        <button type="button" className="mission" key={p.id} onClick={() => game().set({ programme: { id: p.id, own: true } })}>
          <b>{p.name}</b><small>{p.aim || "No aim written down yet"}</small><Bar done={0} yours={p.done} of={p.steps} /><em>{p.next ? `Next: ${p.next.toLowerCase()}` : "Complete"}</em>
        </button>
      ))}</div> : <Empty title="None yet"><p>A programme of your own begins with its aim and goes through the reviews that NASA prescribes, up to the assessment after the flight. Your inventions are used here.</p></Empty>}
      <div className="actions"><Button onClick={() => setNaming(true)}><Plus size={15} />New programme</Button></div>
      {mine.some((m) => m.state === "archived") ? <label className="switch"><input type="checkbox" checked={old} onChange={(e) => setOld(e.target.checked)} /><span>Show those put away</span></label> : null}
      {drawn.length ? <details><summary>Plans drawn in version 2.1 and before</summary><div className="list">{drawn.map((m) => <button type="button" className="link" key={m.id} onClick={() => setPlan(m.id)}>{m.name}</button>)}</div></details> : null}
      {plan ? <Drawn id={plan} onClose={() => setPlan("")} /> : null}
      {naming ? <Ask title="New programme" note="Give it a name. Its aim, its requirements and its hardware come next." action="Begin" onClose={() => setNaming(false)} onDone={async (name) => {
        const made = await attempt(() => post<Own>("/own", { project_id: project, name }));
        if (made) { await refresh("own", "chronicle"); game().set({ programme: { id: made.id, own: true } }); }
      }} /> : null}
    </>
  );
}

function Bar({ done, yours, of }: { done: number; yours: number; of: number }) {
  return <span className="progress" role="img" aria-label={`${done + yours} of ${of} steps done`}><i style={{ width: `${(done / of) * 100}%` }} /><i className="yours" style={{ width: `${(yours / of) * 100}%` }} /></span>;
}

function Drawn({ id, onClose }: { id: string; onClose: () => void }) {
  const { data: m } = useQuery({ queryKey: ["mission", id], queryFn: () => get<Mission>(`/missions/${id}`) });
  const name = (n: string): string => m?.nodes.find((x) => x.id === n)?.name ?? "";
  return (
    <Dialog title={m?.name ?? "Plan"} onClose={onClose}>
      <p className="muted">Plans of this kind have been replaced by programmes. This one is kept as it was.</p>
      {m?.goal ? <p>{m.goal}</p> : null}
      <ul className="plainlist">{m?.links.map((l) => <li key={l.id}>{name(l.source_id)} {l.kind.replace(/_/g, " ")} {name(l.target_id)}</li>)}</ul>
    </Dialog>
  );
}

// -- the window -------------------------------------------------------------------------------------------------------------------------------

const close = (): void => { game().set({ programme: null }); void refresh("programmes", "own", "chronicle"); };
const go = (step: string): void => { const p = game().programme; if (p) game().set({ programme: { ...p, step } }); };

export function Programmes() {
  const at = useGame((s) => s.programme);
  if (!at) return null;
  return at.own ? <OwnProgramme key={at.id} id={at.id} step={at.step} /> : <Real key={at.id} id={at.id} step={at.step} />;
}

function Frame({ head, children }: { head: ReactNode; children: ReactNode }) {
  return <div className="workshop proving programmes"><header><Route size={20} />{head}<span className="gap" /><IconButton label="Close" onClick={close}><X size={19} /></IconButton></header>{children}</div>;
}

function Mark({ state, n }: { state: State; n: number }) {
  return <span className="mark">{DONE.includes(state) ? <Check size={14} /> : state === "waits" ? <Lock size={12} /> : n}</span>;
}

function Real({ id, step }: { id: string; step?: string }) {
  const project = useGame((s) => s.project);
  const { data: p, error } = useQuery({ queryKey: ["programme", id, project], queryFn: () => get<Programme>(`/programmes/${id}?${query({ project_id: project })}`), enabled: !!project });
  const chosen = step ?? p?.steps.find((s) => s.state === "open")?.id ?? p?.steps[0]?.id;
  useEffect(() => { document.querySelector(".programmes .path [aria-current=true]")?.scrollIntoView({ block: "nearest" }); }, [chosen, !p]);
  if (error) return <Frame head={<p className="note bad">{error.message}</p>}>{null}</Frame>;
  if (!p) return <Frame head={null}><span className="spin" /></Frame>;
  const done = p.steps.filter((s) => DONE.includes(s.state)).length;
  return (
    <Frame head={<><h2>{p.name}</h2><span className="muted">{done} of {p.steps.length} steps done</span></>}>
      <nav className="parts path" aria-label="Steps in their order">
        {p.steps.map((s, n) => (
          <button type="button" key={s.id} className={`${s.state === "done" ? "done" : DONE.includes(s.state) ? "done yours" : s.state === "open" ? "next" : "later"}`} aria-current={s.id === chosen} onClick={() => go(s.id)}>
            <Mark state={s.state} n={n + 1} /><b>{s.name}</b><small>{s.state === "done" ? dates(s.date ?? "") : DONE.includes(s.state) ? WORD[s.state] : `${s.kind === "flight" ? "Flight" : s.kind === "ground" ? "Work on the ground" : "Made of others"}${s.date ? `, ${dates(s.date)}` : ""}`}</small>
          </button>
        ))}
      </nav>
      {chosen ? <RealStep key={chosen} programme={id} id={chosen} /> : null}
      <aside className="part" aria-label="The programme">
        <h3>The programme</h3><p>{p.summary}</p>
        <h3>On 31 December 2026</h3><p>{p.now}</p>
        <button type="button" className="textlink" onClick={() => { close(); showEntry(id); }}>Its entry in the register, with the sources</button>
        <p className="muted">Everything after this day is your work and exists only in Cortexa. Work on the ground, such as assembly, is not calculated: you take it as done, and later steps show that they rest on it.</p>
      </aside>
    </Frame>
  );
}

function Links({ title, list }: { title: string; list: Other[] }) {
  if (!list.length) return null;
  return <section><h3>{title}</h3><ul className="needs">{list.map((o) => <li key={`${o.programme}/${o.id}`} className={DONE.includes(o.state) ? "ok" : "no"}>{DONE.includes(o.state) ? <Check size={14} /> : <CircleDashed size={14} />}<button type="button" onClick={() => game().set({ programme: { id: o.programme, step: o.id } })}>{o.name}<small>{o.of === "" ? "" : `${o.of} · `}{WORD[o.state].toLowerCase()}</small></button></li>)}</ul></section>;
}

function Points({ list }: { list: Point[] }) {
  return <ul className="checklist">{list.map((p, i) => <li key={i} className={p.state === "met" ? "ok" : p.state === "open" ? "no" : p.state === "action" ? "open" : ""}>{p.state === "met" ? <Check size={15} /> : p.state === "open" ? <TriangleAlert size={15} /> : <CircleDashed size={15} />}<div><small>{p.state === "action" ? "To settle: " : p.state === "note" ? "Not judged: " : ""}{p.text}</small>{p.seen ? <small className="muted">{p.seen}</small> : null}{p.source ? <small className="muted">Source: {p.source}</small> : null}</div></li>)}</ul>;
}

function Result({ r }: { r: Judged }) {
  return <div className="proof"><h3>Answer: {r.answer}</h3>{r.why ? <p className="muted">{r.why}</p> : null}{r.points ? <Points list={r.points} /> : null}{r.legs?.map((l) => <div key={l.id}>{r.legs!.length > 1 ? <h4>{l.name}</h4> : null}<Points list={l.points} /></div>)}</div>;
}

function Flights({ list }: { list: Flown[] }) {
  if (!list.length) return null;
  return <div className="list">{list.map((f) => <button type="button" className="link" key={f.id} onClick={() => { game().set({ programme: null, mode: "test", open: true, launch: null, testId: f.id }); }}>{f.title}<small>{f.verdict === "holds" ? "holds" : f.verdict === "fails" ? "failed" : "no answer"} · {moment(f.at)}</small></button>)}</div>;
}

const launch = (plan: PlanSpec, mission: string): void => game().set({ programme: null, mode: "test", open: true, testId: null, selection: null, launch: { plan, mission } });

function Rules({ list }: { list: Rule[] }) {
  return list.length ? <details><summary>The rules that apply</summary><ul className="plainlist">{list.map((r) => <li key={r.id}><b>{r.title}.</b> {r.text}</li>)}</ul></details> : null;
}

function RealStep({ programme, id }: { programme: string; id: string }) {
  const project = useGame((s) => s.project)!;
  const path = `/programmes/${programme}/${id}`;
  const { data: s, error, refetch } = useQuery({ queryKey: ["step", programme, id, project], queryFn: () => get<Step>(`${path}?${query({ project_id: project })}`) });
  const [busy, setBusy] = useState("");
  const [judged, setJudged] = useState<Judged | null>(null);
  const [noting, setNoting] = useState<"" | "take" | "withdraw">("");
  if (error) return <section className="form"><p className="note bad">{error.message}</p></section>;
  if (!s) return <section className="form"><span className="spin" /></section>;
  const after = async (): Promise<void> => { await refresh("programmes", "programme", "step", "chronicle"); await refetch(); };
  const act = async (what: string, body: object, done?: (r: Judged) => void): Promise<void> => {
    setBusy(what + JSON.stringify(body).length);
    const r = await attempt(() => post<Judged>(`${path}/${what}`, { project_id: project, ...body }));
    setBusy("");
    if (r) { done?.(r); await after(); }
  };
  const prepare = async (l: LegRow, completed = false): Promise<void> => {
    setBusy(l.id + (completed ? "+" : ""));
    const r = await attempt(() => post<{ plan: PlanSpec; mission_id: string }>(`${path}/prepare`, { project_id: project, leg: l.id, completed }));
    setBusy("");
    if (r) launch(r.plan, r.mission_id);
  };
  const flown = s.legs.length > 0 && s.legs.every((l) => l.flights.some((f) => f.verdict === "holds"));
  return (
    <section className="form" aria-label={s.name}>
      <p className="over">{s.kind === "flight" ? "Flight" : s.kind === "ground" ? "Work on the ground" : "Made of other steps"} · {WORD[s.state].toLowerCase()}</p>
      <h2>{s.name}</h2>
      <p>{s.what}</p>
      <p><b>What it proves.</b> {s.proves}</p>
      <p className="muted">{s.date ? `${s.state === "done" ? "Date" : "Date planned in reality"}: ${dates(s.date)}. ` : ""}{s.source ? <>Source: <a href={s.source.url} target="_blank" rel="noreferrer">{s.source.title}</a>, {s.source.publisher}.</> : null}</p>
      {s.uses.length ? <div className="chips">{s.uses.map((u) => <button type="button" className="chip" key={u.id} onClick={() => { close(); showEntry(u.id); }}>{u.name}</button>)}</div> : null}
      {s.blocked ? <p className="note warn">Its turn has not come. First: {s.blocked}.</p> : null}
      {s.state !== "done" ? <><Links title="What must come first" list={s.needs} />{s.needs_any.map((g, i) => <Links key={i} title="And one of these" list={g} />)}</> : null}
      <Links title="It is made of" list={s.made_of} />
      {s.trusts.length ? <details><summary>It rests on {s.trusts.length} step{s.trusts.length > 1 ? "s" : ""} that you took as done</summary><ul className="plainlist">{s.trusts.map((t) => <li key={t.id}>{t.name}</li>)}</ul></details> : null}

      {s.state === "open" && s.kind === "ground" ? (
        <>
          <p className="note">{s.why || "This is work on the ground that Cortexa does not calculate."} You can take it as done; the record will say so.</p>
          <div className="actions"><Button kind="main" busy={busy.startsWith("take")} onClick={() => void act("take", {})}>Take it as done</Button><Button onClick={() => setNoting("take")}>With a remark…</Button></div>
        </>
      ) : null}

      {s.legs.map((l, i) => (
        <section key={l.id} className="leg">
          <h3>{s.legs.length > 1 ? `Flight ${i + 1}: ` : ""}{l.name}</h3>
          <ul className="plainlist">{l.asks.map((a) => <li key={a}>{a}</li>)}</ul>
          {l.assumed.length ? <details><summary>What is assumed, because nobody has published it</summary><ul className="plainlist">{l.assumed.map((a) => <li key={a}>{a}</li>)}</ul></details> : null}
          {!l.ready ? <p className="note warn">No plan can be prepared for this flight, because too little about it is published. Prepare a flight of your own that does the same.</p> : null}
          {s.state === "open" ? <div className="actions"><Button kind={l.flights.some((f) => f.verdict === "holds") ? "plain" : "main"} busy={busy === l.id} onClick={() => (l.ready ? void prepare(l) : launch({ crew: l.crew }, `${s.key}#${l.id}`))}><Rocket size={15} />{l.ready ? "Prepare the flight" : "Prepare a flight of my own"}</Button>{l.ready && l.completed.length ? <Button busy={busy === `${l.id}+`} onClick={() => void prepare(l, true)}><Puzzle size={15} />Prepare it with your {l.completed.map((c) => c.name).join(" and ")}</Button> : null}</div> : null}
          <Flights list={l.flights} />
        </section>
      ))}
      {s.state === "open" && s.kind === "flight" ? (
        <>
          <h3>Assessment after the flight</h3>
          <p className="muted">{flown ? "Each requirement above is compared with what the flight showed. The direction and the weather at the pad are judged by published rules." : "It becomes possible when every flight of this step has been calculated and holds."}</p>
          <div className="actions"><Button kind={flown && !judged ? "main" : "plain"} disabled={!flown} busy={busy.startsWith("assess") && !judged} onClick={() => void act("assess", { accept: false }, setJudged)}>Assess</Button></div>
          {judged ? <><Result r={judged} />{judged.answer !== "not accepted" ? <div className="actions"><Button kind="main" busy={busy.startsWith("assess")} onClick={() => void act("assess", { accept: true }, () => { setJudged(null); game().say(`${s.name}: accepted.`, "good"); })}>Accept and go on</Button></div> : null}</> : null}
        </>
      ) : null}

      {s.decision ? (
        <>
          <Result r={s.decision.result} />
          <p className="muted">{s.decision.how === "flown" ? "Accepted" : "Taken as done"} on {moment(s.decision.created_at)}.{s.decision.note ? ` ${s.decision.note}` : ""}</p>
          <div className="actions"><Button small kind="quiet" onClick={() => setNoting("withdraw")}>Withdraw this decision</Button></div>
        </>
      ) : null}
      {s.past.length ? <p className="muted">Withdrawn earlier: {s.past.map((x) => moment(x.withdrawn_at)).join("; ")}.</p> : null}
      <Rules list={s.rules} />
      {noting ? <Ask title={noting === "take" ? "Take it as done" : "Withdraw this decision"} note={noting === "take" ? "Write a remark for the record." : "Say why. The earlier decision stays in the record as withdrawn."} action={noting === "take" ? "Take it as done" : "Withdraw"} area onClose={() => setNoting("")} onDone={(note) => act(noting, { note })} /> : null}
    </section>
  );
}

// -- a programme of the owner's own ------------------------------------------------------------------------------------------------------------

function OwnProgramme({ id, step }: { id: string; step?: string }) {
  const { data: p, error, refetch } = useQuery({ queryKey: ["own", "one", id], queryFn: () => get<Own>(`/own/${id}`), staleTime: 0 });
  if (error) return <Frame head={<p className="note bad">{error.message}</p>}>{null}</Frame>;
  if (!p) return <Frame head={null}><span className="spin" /></Frame>;
  const begun = p.steps.some((s) => s.decision);
  const chosen = step ?? (begun ? (p.next ?? p.steps.at(-1)!.id) : "plan");
  const change = async (what: object): Promise<boolean> => {
    const r = await attempt(() => put<Own>(`/own/${id}`, what));
    await refetch();
    await refresh("own");
    return !!r;
  };
  const s = p.steps.find((x) => x.id === chosen);
  return (
    <Frame head={<><Rename value={p.name} onSave={(name) => void change({ name })} /><span className="muted">{p.steps.filter((x) => x.decision).length} of {p.steps.length} steps done</span></>}>
      <nav className="parts path" aria-label="Steps in their order">
        <button type="button" className={begun ? "done yours" : "next"} aria-current={chosen === "plan"} onClick={() => go("plan")}><span className="mark">{begun ? <Lock size={12} /> : "·"}</span><b>The plan</b><small>Aim, requirements, hardware</small></button>
        {p.steps.map((x, n) => <button type="button" key={x.id} className={`${x.decision ? "done yours" : x.state === "open" ? "next" : "later"}`} aria-current={x.id === chosen} onClick={() => go(x.id)}><Mark state={x.state} n={n + 1} /><b>{x.name}</b><small>{x.decision ? x.decision.result.answer : x.kind === "flight" ? "Flight" : "Review"}</small></button>)}
      </nav>
      {s ? <OwnStepView key={s.id} p={p} s={s} onDone={async () => { await refetch(); await refresh("own", "inventions", "chronicle", "fleet", "tests"); }} /> : <PlanForm key={`${id}${begun}`} p={p} locked={begun} onSave={change} />}
      <aside className="part" aria-label="The programme">
        <h3>The programme</h3>
        <p>{p.aim || "No aim is written down."}</p>
        {p.parts.length ? <><h3>Its hardware</h3><ul className="risks">{p.parts.map((h) => <li key={h.id}><div><b>{h.name}</b><small>Register</small></div><span className={`status ${h.trl === null || h.trl < 6 ? "stale" : "assumed"}`}>{h.trl ?? "none"}</span></li>)}{p.used.map((h) => <li key={h.id}><div><b>{h.name}</b><small>Your invention, level in Cortexa</small></div><span className={`status ${h.level < 6 ? "stale" : "assumed"}`}>{h.level}</span></li>)}</ul><p className="muted">The numbers are <Term id="trl">readiness levels</Term>.</p></> : null}
        {p.category ? <><h3>Planetary protection</h3><p>Category {p.category.name}.</p>{p.category.rules.map((r) => <p key={r.id} className="muted">{r.text}</p>)}</> : null}
        <p className="muted">The reviews follow the order of NASA's procedures. They are answered by Cortexa from what is written down and calculated here. No agency has seen them, and passing them approves nothing.</p>
        <div className="actions"><Button small kind="quiet" onClick={() => void change({ state: p.state === "active" ? "archived" : "active" }).then(() => p.state === "active" && close())}>{p.state === "active" ? "Put the programme away" : "Take it up again"}</Button></div>
      </aside>
    </Frame>
  );
}

function OwnStepView({ p, s, onDone }: { p: Own; s: OwnStep; onDone: () => Promise<void> }) {
  const [busy, setBusy] = useState("");
  const [judged, setJudged] = useState<Judged | null>(null);
  const path = `/own/${p.id}/${s.id}`;
  const judge = async (accept: boolean): Promise<void> => {
    setBusy(accept ? "accept" : "judge");
    const r = await attempt(() => post<Judged>(`${path}/assess`, { accept }));
    setBusy("");
    if (!r) return;
    setJudged(accept ? null : r);
    if (accept) { game().say(`${s.name}: ${r.answer}.`, "good"); await onDone(); go(p.steps[p.steps.findIndex((x) => x.id === s.id) + 1]?.id ?? s.id); }
  };
  const prepare = async (): Promise<void> => {
    setBusy("prepare");
    const r = await attempt(() => post<{ plan: PlanSpec | null; mission_id: string; crew: number }>(`${path}/prepare`));
    setBusy("");
    if (r) launch(r.plan ?? { name: `${p.name}: ${s.name.toLowerCase()}`.slice(0, 80), crew: r.crew, ...start(p) }, r.mission_id);
  };
  const flown = s.flights.some((f) => f.verdict === "holds");
  const first = p.steps.find((x) => x.id === p.next);
  return (
    <section className="form" aria-label={s.name}>
      <p className="over">{s.kind === "flight" ? "Flight" : "Review"} · {WORD[s.state].toLowerCase()}</p>
      <h2>{s.name}</h2>
      <p>{s.about}</p>
      {s.state === "waits" ? <p className="note warn">Its turn has not come. First: {first?.name.toLowerCase()}.</p> : null}
      {s.kind === "flight" && s.state !== "waits" ? (
        <>
          {s.id === "rehearsal" ? <p className="muted">Put the flight together from the hardware of your plan. It is a rehearsal: what it leaves behind does not stay.</p> : <p className="muted">It begins from the plan that was accepted for the calculated flight.</p>}
          {s.state === "open" ? <div className="actions"><Button kind={flown ? "plain" : "main"} busy={busy === "prepare"} onClick={() => void prepare()}><Rocket size={15} />Prepare the flight</Button></div> : null}
          <Flights list={s.flights} />
        </>
      ) : null}
      {s.state === "open" ? (
        <>
          <div className="actions"><Button kind={judged || (s.kind === "flight" && !flown) ? "plain" : "main"} disabled={s.kind === "flight" && !flown} busy={busy === "judge"} onClick={() => void judge(false)}>{s.kind === "flight" ? "Assess the flight" : judged ? "Hold the review again" : "Hold the review"}</Button></div>
          {judged ? <Result r={judged} /> : null}
          {judged && judged.answer !== "not ready" ? <div className="actions"><Button kind="main" busy={busy === "accept"} onClick={() => void judge(true)}>Accept and go on<ArrowRight size={15} /></Button></div> : null}
        </>
      ) : null}
      {s.decision ? <><Result r={s.decision.result} /><p className="muted">{moment(s.decision.created_at)}</p><div className="actions"><Button small kind="quiet" busy={busy === "back"} onClick={() => { setBusy("back"); void attempt(() => post(`${path}/withdraw`)).then(onDone).then(() => setBusy("")); }}>Withdraw this step and all after it</Button></div></> : null}
      {s.rule ? <Rules list={[s.rule]} /> : null}
    </section>
  );
}

/** The first flight begins with the rocket and the place of the plan; the rest is put together in the form. */
function start(p: Own): PlanSpec {
  const rocket = p.parts.find((h) => h.kind === "rocket");
  return rocket ? { rocket: { register: rocket.id } } : {};
}

function PlanForm({ p, locked, onSave }: { p: Own; locked: boolean; onSave: (what: object) => Promise<boolean> }) {
  const project = useGame((s) => s.project);
  const { data: offer } = useQuery({ queryKey: ["own", "choices"], queryFn: () => get<Offer>("/own/choices"), staleTime: Infinity });
  const { data: register } = useIndustry();
  const { data: inventions = [] } = useQuery({ queryKey: ["inventions", project], queryFn: () => get<Invented[]>(`/proving/inventions?${query({ project_id: project })}`), enabled: !!project });
  const [aim, setAim] = useState(p.aim);
  const [c, setC] = useState<Choices>(p.choices);
  const [kind, setKind] = useState("rocket");
  const [busy, setBusy] = useState(false);
  if (!offer || !register) return <section className="form"><span className="spin" /></section>;
  const set = (x: Partial<Choices>): void => setC({ ...c, ...x });
  const goal = offer.goals.find((g) => g.id === c.goal);
  const lands = c.goal === "moon" || c.goal === "mars";
  const changed = aim !== p.aim || JSON.stringify(c) !== JSON.stringify(p.choices);
  const find = (id: string) => register.entries.find((e) => e.id === id);
  const weak = [...c.hardware.filter((h) => { const t = find(h)?.trl; return t != null && t < 6; }).map((h) => ({ id: h, name: find(h)!.name, level: find(h)!.trl! })), ...inventions.filter((i) => c.inventions.includes(i.id) && (i.versions[0]?.level ?? 0) < 6).map((i) => ({ id: i.id, name: i.name, level: i.versions[0]?.level ?? 0 }))];
  const save = async (): Promise<void> => { setBusy(true); if (await onSave({ aim, choices: c })) game().say("The plan is saved.", "good"); setBusy(false); };
  return (
    <section className="form" aria-label="The plan">
      <h2>The plan</h2>
      {locked ? <p className="note">Reviews have been passed with this plan, so it is fixed. To change it, open the concept review and withdraw it with all that follows.</p> : null}
      <fieldset className="plain" disabled={locked}>
        <label className="field">Aim: what is the programme for, and what will be known afterwards?<textarea rows={4} value={aim} maxLength={2000} onChange={(e) => setAim(e.target.value)} /></label>
        <div className="pair">
          <label className="field">It goes to<select value={c.goal} onChange={(e) => set({ goal: e.target.value, place: "" })}><option value="">Choose</option>{offer.goals.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>
          {lands ? <label className="field">Place<select value={c.place} onChange={(e) => set({ place: e.target.value })}><option value="">Not chosen</option>{register.entries.filter((e) => e.kind === "place" && e.body === goal?.world && e.lat !== undefined && ["candidate", "landing"].includes(e.type ?? "")).map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}</select></label> : null}
        </div>
        <Num label="People on board" unit="" value={c.crew} onChange={(v) => set({ crew: Math.max(0, Math.round(v ?? 0)) })} />
        {c.goal === "mars" && !c.crew ? <label className="tick"><input type="checkbox" checked={c.life} onChange={(e) => set({ life: e.target.checked })} />It looks for present life</label> : null}

        <h3>Requirements</h3>
        <p className="muted">Each is a number that the flight must reach. The flight is judged by nothing else.</p>
        {c.requirements.map((q, i) => { const m = offer.measures.find((x) => x.id === q.measure)!; return (
          <div className="requirement" key={i}>{m.way === "yes" ? <span>{m.name}</span> : <Num label={`${m.name}, ${m.way}`} unit={m.unit} value={q.value} onChange={(v) => set({ requirements: c.requirements.map((r, k) => (k === i ? { ...r, value: v } : r)) })} />}<IconButton label="Take it out" onClick={() => set({ requirements: c.requirements.filter((_, k) => k !== i) })}><X size={14} /></IconButton></div>
        ); })}
        <select value="" aria-label="Add a requirement" onChange={(e) => e.target.value && set({ requirements: [...c.requirements, { measure: e.target.value, value: null }] })}><option value="">Add a requirement…</option>{offer.measures.filter((m) => !c.requirements.some((q) => q.measure === m.id)).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select>

        <h3>Hardware</h3>
        <div className="chips">{c.hardware.map((h) => <button type="button" className="chip" key={h} title="Take it out" onClick={() => set({ hardware: c.hardware.filter((x) => x !== h) })}>{find(h)?.name}<X size={12} /></button>)}</div>
        <div className="pair">
          <select aria-label="Kind of hardware" value={kind} onChange={(e) => setKind(e.target.value)}>{offer.kinds.map((k) => <option key={k} value={k}>{register.kinds[k]}</option>)}</select>
          <select aria-label="Add hardware" value="" onChange={(e) => e.target.value && set({ hardware: [...c.hardware, e.target.value] })}><option value="">Add…</option>{register.entries.filter((e) => e.kind === kind && !c.hardware.includes(e.id)).sort((a, b) => a.name.localeCompare(b.name)).map((e) => <option key={e.id} value={e.id}>{e.name}{e.trl ? `, readiness ${e.trl}` : ""}</option>)}</select>
        </div>
        {inventions.filter((i) => i.state === "active").length ? <><h3>Your inventions on board</h3>{inventions.filter((i) => i.state === "active").map((i) => <label key={i.id} className="tick"><input type="checkbox" checked={c.inventions.includes(i.id)} onChange={(e) => set({ inventions: e.target.checked ? [...c.inventions, i.id] : c.inventions.filter((x) => x !== i.id) })} />{i.name}, readiness {i.versions[0]?.level ?? 0} in Cortexa</label>)}</> : null}
        {weak.length ? <><h3>What takes its place if it is not ready</h3><p className="muted">NASA asks for level 6 by the preliminary design review, or a named back-up.</p>{weak.map((w) => <label className="field" key={w.id}>{w.name}, readiness {w.level}<input value={c.backups[w.id] ?? ""} maxLength={200} onChange={(e) => set({ backups: { ...c.backups, [w.id]: e.target.value } })} /></label>)}</> : null}
        {c.crew ? <label className="field">How does the crew survive a failure on the pad, during the climb, on the way, on the ground there and during the return?<textarea rows={5} value={c.survival} maxLength={2000} onChange={(e) => set({ survival: e.target.value })} /></label> : null}
      </fieldset>
      {locked ? null : <div className="actions sticky"><Button kind={changed ? "main" : "plain"} disabled={!changed} busy={busy} onClick={() => void save()}>Save the plan</Button>{!changed ? <Button kind="main" onClick={() => go("mcr")}>To the concept review<ArrowRight size={15} /></Button> : null}</div>}
    </section>
  );
}
