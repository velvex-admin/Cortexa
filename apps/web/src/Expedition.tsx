/** People go to Mars, live there and come home: the plan, what it asks for, and the journey as it goes (D-128). */

import { useQuery } from "@tanstack/react-query";
import { Check, ChevronRight, Plus, Rocket, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh, runJob } from "./actions";
import { type Job, get, post, put, query, works } from "./api";
import { Chart } from "./charts";
import { moment, num } from "./format";
import { Cases, type Check_, Checks, type Field, FieldRow, type Kind, PlaceField, type Trusted, type Value, type Values } from "./Proving";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, IconButton, Rename } from "./ui";

interface About { plan: Kind; begin: { id: string; name: string; about: string }[]; trust: Trusted[]; assumptions: string[]; limits: string[]; unknown: { name: string; half: number }[] }
interface Burn { name: string; speed: number; propellant: number; before: number; isp: number; days?: number; of?: number }
interface Result {
  outcome: string; summary: string; checks: Check_[]; ship: { burns?: Burn[]; mass?: number }; landing: { ok: boolean; way: [number, number, number][] }; goods: [string, number][]; days: number; steps: { day: number; text: string }[];
  far: { days: number[]; minutes: number[] }; costs: { days: number[]; speed: number[]; best: { wait: number; speed: number; go: number; back: number } };
  possible?: { text: string; looked?: number; rows: Way[]; picks: (Way & { id: string; name: string; none?: boolean })[]; days?: { day: number; mass: number; dose: number }[] };
}
interface Way { wait: number; go: number; stay: number; back: number; past: string; mass: number; launches: number; dose: number; days: number }
interface Sent { id: string; created_at: string; verdict: string; outcome: string; summary: string; purpose: string; guess: string; right: boolean; same: boolean; true: { id: string; name: string; share: number }[]; sent: { log: { day: number; text: string; level: string }[]; found: { id: string; name: string; has: number; needs: number; thought: number; unit: string; holds: boolean }[]; danger?: { sun: number; ill: number; death: number } } }
interface Full { id: string; name: string; state: "active" | "archived"; values: Values; digest: string; lacking: string[]; result: Result | null; same: boolean; sent: Sent[] }
interface Brief { id: string; name: string; state: string; crew: number; stay: number; place: string | null; verdict: string | null; sent: number }

const useAbout = () => useQuery({ queryKey: ["expedition-about"], queryFn: () => get<About>("/expeditions/about"), staleTime: Infinity });

export function Expeditions() {
  const project = useGame((s) => s.project);
  const [making, setMaking] = useState(false);
  const { data: list } = useQuery({ queryKey: ["expeditions", project], queryFn: () => get<Brief[]>(`/expeditions?${query({ project_id: project })}`), enabled: !!project });
  return (
    <>
      <h2>Expeditions to Mars</h2>
      <p className="muted">People go there, live there and come home. The way, the landing, the propellant made on the ground, the climb, and what the years do to them.</p>
      <div className="actions"><Button onClick={() => setMaking(true)}><Plus size={15} />New expedition</Button></div>
      {list?.length ? <div className="list">{list.filter((e) => e.state === "active").map((e) => <button type="button" className="mission" key={e.id} onClick={() => game().set({ expedition: e.id })}><b>{e.name}</b><small>{num(e.crew)} people, {num(e.stay)} days at Mars, {e.place}</small><em>{e.sent ? `Sent ${e.sent} time${e.sent > 1 ? "s" : ""}` : e.verdict === "holds" ? "Holds, not sent" : e.verdict ? "Does not hold" : "Not calculated yet"}</em></button>)}</div> : null}
      {making && project ? <Beginning project={project} onClose={() => setMaking(false)} /> : null}
    </>
  );
}

function Beginning({ project, onClose }: { project: string; onClose: () => void }) {
  const { data: about } = useAbout();
  const [which, setWhich] = useState("long");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const it = about?.begin.find((b) => b.id === which);
  const go = async (): Promise<void> => {
    setBusy(true);
    const made = await attempt(() => post<Full>("/expeditions", { project_id: project, name, begin: which }));
    setBusy(false);
    if (!made) return;
    await refresh("expeditions", "chronicle");
    game().set({ expedition: made.id });
    onClose();
  };
  return (
    <Dialog title="New expedition" onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" busy={busy} disabled={!about} onClick={() => void go()}>Begin</Button></>}>
      {about && it ? <><label className="field">Begin with<select value={which} onChange={(e) => setWhich(e.target.value)}>{about.begin.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label><p className="muted">{it.about}</p>
        <label className="field">Name<input autoFocus value={name} maxLength={80} placeholder={it.name} onChange={(e) => setName(e.target.value)} /></label></> : <span className="spin" />}
    </Dialog>
  );
}

export function Expedition() {
  const id = useGame((s) => s.expedition);
  const { data: about } = useAbout();
  const { data, error } = useQuery({ queryKey: ["expedition", id], queryFn: () => get<Full>(`/expeditions/${id}`), enabled: !!id, staleTime: 0, gcTime: 0 });
  if (!id) return null;
  if (error) return <div className="workshop proving"><header><p className="note bad">{error.message}</p><span className="gap" /><IconButton label="Close" onClick={() => game().set({ expedition: null })}><X size={19} /></IconButton></header></div>;
  return about && data?.id === id ? <Desk key={id} about={about} first={data} /> : <div className="workshop proving"><span className="spin" /></div>;
}

type Tab = "plan" | "possible" | "sent" | "trust";

function Desk({ about, first }: { about: About; first: Full }) {
  const [e, setE] = useState(first);
  const [values, setValues] = useState<Values>(first.values);
  const [group, setGroup] = useState("aim");
  const [tab, setTab] = useState<Tab>("plan");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const kept = useRef(JSON.stringify(first.values));
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs"), refetchInterval: busy ? 1000 : false });
  const job = busy ? jobs.find((j) => j.kind.startsWith("expedition") && works(j)) : undefined;
  const close = (): void => { game().set({ expedition: null }); void refresh("expeditions", "chronicle"); };
  const save = async (v: Values): Promise<boolean> => {
    if (JSON.stringify(v) === kept.current) return true;
    kept.current = JSON.stringify(v);
    try { setE(await put<Full>(`/expeditions/${e.id}`, { values: v })); setProblem(""); return true; } catch (x) { setProblem(x instanceof Error ? x.message : String(x)); return false; }
  };
  const last = useRef(values);
  last.current = values;
  useEffect(() => { const t = setTimeout(() => void save(values), 450); return () => clearTimeout(t); }, [values]);
  useEffect(() => () => { if (JSON.stringify(last.current) !== kept.current) void put(`/expeditions/${e.id}`, { values: last.current }).catch(() => {}); }, []);
  const again = async (): Promise<void> => { const r = await attempt(() => get<Full>(`/expeditions/${e.id}`)); if (r) setE(r); };
  const calculate = async (): Promise<void> => {
    setBusy(true);
    if (await save(last.current)) await runJob(`/expeditions/${e.id}/plan`);
    await again();
    setBusy(false);
  };
  const set = (id: string, v: Value): void => setValues((o) => ({ ...o, [id]: v }));
  const fields = about.plan.fields.filter((f) => !f.only || f.only[1].includes(String(values[f.only[0]])));
  const now = about.plan.groups.find((g) => g.id === group)!;
  const origin = (f: Field, v: Value) => (v === f.start && f.basis ? { basis: f.basis, source: f.source } : { basis: "entered", source: "You, or the plan you began with" });
  return (
    <div className="workshop proving operating expedition">
      <header>
        <Rocket size={20} />
        <Rename value={e.name} onSave={(name) => void attempt(() => put<Full>(`/expeditions/${e.id}`, { name })).then((r) => r && setE(r))} />
        <nav className="tabs" role="tablist">{([["plan", "Plan"], ["possible", "What is possible"], ["sent", "Send them"], ["trust", "How far to trust it"]] as [Tab, string][]).map(([t, n]) => <button type="button" role="tab" key={t} aria-selected={tab === t} onClick={() => setTab(t)}>{n}</button>)}</nav>
        <span className="gap" />
        <Button kind="main" busy={busy} disabled={e.lacking.length > 0} title={e.lacking.join(", ")} onClick={() => { setTab("plan"); void calculate(); }}>Calculate it</Button>
        <IconButton label="Close the expedition" onClick={close}><X size={19} /></IconButton>
      </header>
      {tab === "plan" ? (
        <>
          <nav className="parts groups" aria-label="Parts of the plan">
            {about.plan.groups.map((g) => <button type="button" className="link" key={g.id} aria-current={g.id === group} onClick={() => setGroup(g.id)}>{g.name}<ChevronRight size={14} /></button>)}
            <Button small kind="quiet" onClick={() => void attempt(() => put<Full>(`/expeditions/${e.id}`, { state: "archived" })).then((r) => r && close())}>Put this expedition away</Button>
          </nav>
          <section className="form" aria-label={now.name}>
            <h2>{now.name}</h2>
            <p className="muted">{now.about}</p>
            {group === "aim" ? <PlaceField values={values} onPick={(x) => (x.body === "mars" ? setValues((o) => ({ ...o, ...x })) : game().say("This expedition goes to Mars.", "bad"))} /> : null}
            {group === "way" && e.result ? <Chart title="What each day of departure costs" unit="km/s" x={e.result.costs.days} courses={[{ name: "All speed changes", y: e.result.costs.speed.map((x) => Math.min(x, 15000) / 1000) }]} along={(d) => `day ${num(d)}`} now={Number(values.wait)} times={{ at: [0, 1, 2, 3, 4].map((i) => (e.result!.costs.days[0] ?? 0) + 400 * i), text: (d) => num(d), name: "days" }} /> : null}
            {group === "way" && e.result ? <p className="muted">Best: day {num(e.result.costs.best.wait)}, {num(e.result.costs.best.go)} days there, {num(e.result.costs.best.back)} days back, {num(e.result.costs.best.speed / 1000, 1)} km/s for a stay of {num(Number(values.stay))} days. <button type="button" className="inline" onClick={() => setValues((o) => ({ ...o, wait: e.result!.costs.best.wait, go: e.result!.costs.best.go, back: e.result!.costs.best.back }))}>Take these days</button></p> : null}
            {fields.filter((f) => f.group === group && !["place", "lat", "lon", "body"].includes(f.id)).map((f) => <FieldRow key={f.id} f={f} value={values[f.id]} origin={origin(f, values[f.id])} empty={values[f.id] === null || values[f.id] === undefined} onChange={(v) => set(f.id, v)} />)}
          </section>
          <aside className="part answer" aria-label="What it asks for">
            {problem ? <p className="note bad">{problem}</p> : null}
            {job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %</small></div></div> : null}
            {e.result ? <Asked r={e.result} same={e.same} /> : <Empty title="Not calculated yet"><p>Change what you like, then press “Calculate it”. It takes about twenty seconds.</p></Empty>}
          </aside>
        </>
      ) : tab === "possible" ? <Possible r={e.result} same={e.same} onTake={(w) => { setValues((o) => ({ ...o, wait: w.wait, go: w.go, stay: w.stay, back: w.back, past: w.past })); setGroup("way"); setTab("plan"); game().say("The days are taken into the plan. Calculate it now."); }} />
        : tab === "sent" ? <Journeys e={e} about={about} job={job} onAgain={again} busy={busy} setBusy={setBusy} settle={() => save(last.current)} />
        : <div className="alone"><h2>Beside what has flown and what NASA has studied</h2><p className="muted">Nobody has landed people on Mars. So the landing is compared with six machines that landed there and with NASA's own studies for 20 tonnes.</p>{about.trust.length ? <Cases list={about.trust} /> : <p className="note">After an update these comparisons are calculated once, in the background. They stand here in a few minutes.</p>}
          <h3>What nobody knows beforehand</h3><ul className="plainlist">{about.unknown.map((u) => <li key={u.name}>{u.name}: ± {num(u.half * 100, 1)} %</li>)}</ul>
          <h3>What is assumed</h3><ul className="plainlist">{about.assumptions.map((t) => <li key={t}>{t}</li>)}</ul><h3>What is left out</h3><ul className="plainlist">{about.limits.map((t) => <li key={t}>{t}</li>)}</ul></div>}
    </div>
  );
}

const PAST: Record<string, string> = { no: "", home: "home past Venus", out: "out past Venus" };

/** Every departure, every length of the ways and of the stay: what nothing beats in both mass and radiation. */
function Possible({ r, same, onTake }: { r: Result | null; same: boolean; onTake: (w: Way) => void }) {
  const p = r?.possible;
  if (!p) return <div className="alone"><Empty title="Not calculated yet"><p>Press “Calculate it”. Cortexa then looks at every day of departure until 2042.</p></Empty></div>;
  const line = (w: Way, name?: string) => (
    <tr key={(name ?? "") + w.wait + w.go + w.stay + w.back}>
      <td>{name ? <b>{name}</b> : null}<small>Day {num(w.wait)}: {num(w.go)} days there, {num(w.stay)} at Mars, {num(w.back)} back{PAST[w.past] ? `, ${PAST[w.past]}` : ""}</small></td>
      <td>{num(w.launches)}</td><td>{num(w.mass / 1000)} t</td><td className={w.dose <= 600 ? "good" : ""}>{num(w.dose)} mSv</td><td>{num(w.days)}</td><td><Button small kind="quiet" onClick={() => onTake(w)}>Take these days</Button></td>
    </tr>
  );
  const head = <thead><tr><th>Journey</th><th>Launches</th><th>Ship</th><th>Radiation</th><th>Days away</th><th /></tr></thead>;
  return (
    <div className="alone possible">
      <h2>What is possible</h2>
      {same ? null : <p className="note">The plan has changed since. This was calculated for the plan as it stood.</p>}
      <p className="lead">{p.text}</p>
      {p.rows.length ? <>
        <p className="muted">Cortexa has looked at {num((p.looked ?? 0) / 1e6, 1)} million journeys with your ship and your house: every twentieth day of departure until 2042, with and without Venus. Launches count the ship alone, not the landers. The radiation follows the usual round of the Sun, which is a forecast.</p>
        <table className="plain ways">{head}<tbody>{p.picks.map((w) => (w.none ? <tr key={w.id}><td><b>{w.name}</b><small>There is none.</small></td><td colSpan={5} /></tr> : line(w, w.name)))}</tbody></table>
        <Chart title="Radiation against the mass of the ship: no journey lies below this line" unit="mSv" x={p.rows.map((w) => w.mass / 1000)} courses={[{ name: "Radiation", y: p.rows.map((w) => w.dose) }]} along={(m) => `${num(m)} t`} />
        {p.days?.length ? <Chart title="The lightest ship for each day of departure" unit="t" x={p.days.map((d) => d.day)} courses={[{ name: "Mass", y: p.days.map((d) => Math.min(d.mass / 1000, 1500)) }]} along={(d) => `day ${num(d)}`} /> : null}
        <details><summary>All {num(p.rows.length)} journeys that nothing beats</summary><table className="plain ways">{head}<tbody>{p.rows.map((w) => line(w))}</tbody></table></details>
      </> : null}
    </div>
  );
}

function Asked({ r, same }: { r: Result; same: boolean }) {
  const good = r.outcome === "within_limits";
  return (
    <>
      {same ? null : <p className="note">The plan has changed since. Calculate it again.</p>}
      <p className={`outcome ${good ? "" : "bad"}`}>{good ? <Check size={17} /> : <TriangleAlert size={17} />}{r.summary}</p>
      <Checks list={r.checks} />
      <h3>Its course</h3>
      <div className="daylog"><ol>{r.steps.map((s) => <li key={s.text}><time>Day {num(s.day)}</time>{s.text}</li>)}</ol></div>
      {r.landing.ok ? <Chart title="The landing: height" unit="km" x={r.landing.way.map((w) => w[0])} courses={[{ name: "Height", y: r.landing.way.map((w) => w[1] / 1000) }]} along={(s) => `after ${num(s)} seconds`} /> : null}
      {r.landing.ok ? <Chart title="The landing: speed" unit="m/s" x={r.landing.way.map((w) => w[0])} courses={[{ name: "Speed", y: r.landing.way.map((w) => w[2]) }]} along={(s) => `after ${num(s)} seconds`} /> : null}
      <Chart title="A word to the Earth takes" unit="minutes" x={r.far.days} courses={[{ name: "One way", y: r.far.minutes }]} along={(d) => `day ${num(d)}`} />
      {r.ship.burns?.length ? <details><summary>What the ship burns</summary><table className="plain"><tbody>{r.ship.burns.map((b) => <tr key={b.name}><td>{b.name}<small>{num(b.speed)} m/s</small></td><td>{num(b.propellant / 1000, 1)} t</td></tr>)}</tbody></table></details> : null}
      {r.goods.length ? <details><summary>What must stand on the ground</summary><table className="plain"><tbody>{r.goods.map(([n, kg]) => <tr key={n}><td>{n}</td><td>{num(kg / 1000, 1)} t</td></tr>)}</tbody></table></details> : null}
    </>
  );
}

function Journeys({ e, about, job, onAgain, busy, setBusy, settle }: { e: Full; about: About; job: Job | undefined; onAgain: () => Promise<void>; busy: boolean; setBusy: (b: boolean) => void; settle: () => Promise<boolean> }) {
  const [guess, setGuess] = useState<"holds" | "fails" | null>(null);
  const [remark, setRemark] = useState("");
  const [one, setOne] = useState<string | null>(e.sent[0]?.id ?? null);
  const ready = !!e.result && e.same && e.result.outcome === "within_limits";
  const why = !e.result || !e.same ? "Calculate the plan as it stands first." : "This plan does not hold. Nobody is sent out on a plan that fails on paper.";
  const s = e.sent.find((x) => x.id === one);
  const go = async (): Promise<void> => {
    setBusy(true);
    let id: string | null = null;
    if (await settle()) id = await attempt(async () => { const { job: j } = await post<{ job: string }>(`/expeditions/${e.id}/send`, { guess, remark }); return j; }) ?? null;
    if (id) { const done = await waitFor(id); await onAgain(); if (done) setOne(done); setGuess(null); setRemark(""); await refresh("expeditions", "chronicle"); }
    setBusy(false);
  };
  return (
    <div className="alone builtmachine">
      <section>
        <h2>Send them</h2>
        <p className="muted">What was loaded stays loaded. The air on the day of the landing, the engines, the plant and the people are a little different from the plan, by a fixed rule and without chance. Rare harm is added up over all your expeditions; when a sum is full, it happens.</p>
        {ready ? null : <p className="note">{why}</p>}
        <div className="seg">{([["holds", "I expect them home"], ["fails", "I expect it to fail"]] as const).map(([id, n]) => <button type="button" key={id} aria-pressed={guess === id} onClick={() => setGuess(id)}>{n}</button>)}</div>
        <label className="field">Why do you think so?<textarea rows={3} maxLength={2000} value={remark} onChange={(x) => setRemark(x.target.value)} /></label>
        <div className="actions"><Button kind="main" busy={busy} disabled={!ready || !guess} title={ready ? "" : why} onClick={() => void go()}>Send them</Button></div>
        {job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %</small></div></div> : null}
        {e.sent.length ? <><h3>Journeys so far</h3><div className="list things">{e.sent.map((x, i) => <button type="button" className="link" key={x.id} aria-current={one === x.id} onClick={() => setOne(x.id)}><span>Journey {e.sent.length - i}<i>{moment(x.created_at)}</i></span><small className={x.verdict === "holds" ? "good" : "bad"}>{x.verdict === "holds" ? "Home" : x.outcome === "crew_lost" ? "Crew lost" : "Not as planned"}</small></button>)}</div></> : null}
        <details><summary>What nobody knows beforehand</summary><ul className="plainlist">{about.unknown.map((u) => <li key={u.name}>{u.name}: ± {num(u.half * 100, 1)} %</li>)}</ul></details>
      </section>
      {s ? (
        <section className="testone">
          <p className={`outcome ${s.verdict === "holds" ? "" : "bad"}`}>{s.verdict === "holds" ? <Check size={17} /> : <TriangleAlert size={17} />}{s.summary}</p>
          <p>{s.right ? "It went as you expected." : `You expected ${s.guess === "holds" ? "them home" : "it to fail"}.`}</p>
          <div className="daylog"><ol>{s.sent.log.map((l) => <li key={l.day + l.text} className={l.level === "bad" ? "bad" : ""}><time>Day {num(l.day)}</time>{l.text}</li>)}</ol></div>
          <h3>What was there and what it took</h3>
          <table className="plain"><thead><tr><th /><th>There</th><th>Needed</th><th>Planned</th></tr></thead><tbody>{s.sent.found.map((f) => <tr key={f.id}><td>{f.name}</td><td className={f.holds ? "good" : "bad"}>{num(f.has, Math.abs(f.has) < 10 ? 2 : 0)} {f.unit}</td><td>{f.needs > 1e6 ? "more than any" : `${num(f.needs, Math.abs(f.needs) < 10 ? 2 : 0)} ${f.unit}`}</td><td>{num(f.thought, Math.abs(f.thought) < 10 ? 2 : 0)} {f.unit}</td></tr>)}</tbody></table>
          <h3>What was true</h3>
          <ul className="plainlist">{s.true.map((t) => <li key={t.id}>{t.name}: {Math.abs(t.share - 1) < 0.005 ? "as thought" : `${num(Math.abs(t.share - 1) * 100, 1)} % ${t.share > 1 ? "more" : "less"} than thought`}</li>)}</ul>
          {s.sent.danger ? <p className="muted">Added-up danger over all your expeditions, a whole one happens: outburst of the Sun {num(s.sent.danger.sun, 2)}, grave illness {num(s.sent.danger.ill, 2)}, death through illness {num(s.sent.danger.death, 2)}.</p> : null}
          {s.purpose ? <><h3>What you wrote before</h3><p>{s.purpose}</p></> : null}
        </section>
      ) : null}
    </div>
  );
}

/** Waits for a calculation; gives the number of its record. */
async function waitFor(id: string): Promise<string | null> {
  for (let i = 0; i < 600; i++) {
    const j = await attempt(() => get<Job>(`/jobs/${id}`));
    if (!j) return null;
    if (!works(j)) return j.experiment_id ?? null;
    await new Promise((r) => setTimeout(r, 700));
  }
  return null;
}
