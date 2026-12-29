import { useQuery } from "@tanstack/react-query";
import { Rocket } from "lucide-react";
import { Bench, type TankSkin } from "@cortexa/engine";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh, runTest } from "./actions";
import { type Job, type Test, type TestRow, get, post, works } from "./api";
import { DriveForm, DriveResult } from "./Drive";
import { FlightForm, FlightResult, flightOver } from "./Fly";
import { distance, mass, moment, num, span, speed } from "./format";
import { game, useGame } from "./store";
import { Button, Empty, Label, Row, Slider } from "./ui";
import { Term, type TermId } from "./terms";
import { useAppState, useTests, useWorlds } from "./worlds";

export function Tests() {
  const testId = useGame((s) => s.testId);
  const launch = useGame((s) => s.launch);
  const [making, setMaking] = useState<"flight" | "drive" | "stress" | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [comparing, setComparing] = useState(false);
  const project = useGame((s) => s.project);
  const { data: every = [] } = useTests(project);
  const rows = every.filter((t) => !["proving", "review", "operation", "cause", "ranges", "search", "completion", "use", "principle", "mind", "expedition", "expedition-sent"].includes(t.kind as string)); // these have pages of their own
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs") });
  const busy = jobs.filter((j) => works(j));
  if (testId) return <Result id={testId} />;
  const back = (): void => { setMaking(null); game().set({ launch: null }); };
  if (launch || making === "flight") return <FlightForm onBack={back} />;
  if (making === "drive") return <DriveForm onBack={back} />;
  if (making === "stress") return <StressForm onBack={back} />;
  if (comparing) return <Compare ids={chosen} onBack={() => setComparing(false)} />;
  return (
    <>
      <h2>Test</h2>
      <div className="starts">
        <button type="button" onClick={() => setMaking("flight")}><b>Flight</b><small>To orbit, a station, the Moon or Mars</small></button>
        <button type="button" onClick={() => setMaking("drive")}><b>Drive</b><small>A rover over real ground</small></button>
        <button type="button" onClick={() => game().set({ works: {} })}><b>Rocket works</b><small>Design, try out, fly</small></button>
        <button type="button" onClick={() => setMaking("stress")}><b>Pressure tank</b><small>Will it burst?</small></button>
      </div>
      {busy.map((j) => <div className="job" key={j.id}><span className="spin" /><div>{j.title}<small>{j.message}</small></div><Button small kind="quiet" onClick={() => void attempt(() => fetch(`/api/jobs/${j.id}`, { method: "DELETE" }))}>Stop</Button></div>)}
      <h3>Done so far</h3>
      {rows.length ? (
        <>
          <div className="runs">{rows.map((t) => (
            <div key={t.id} className="run">
              <input type="checkbox" aria-label={`Compare ${t.title}`} checked={chosen.includes(t.id)} onChange={(e) => setChosen(e.target.checked ? [...chosen, t.id].slice(-6) : chosen.filter((x) => x !== t.id))} />
              <button type="button" onClick={() => game().set({ testId: t.id })}><Verdict t={t} /><span>{t.title}</span><small>{t.summary}</small><small className="when">{moment(t.created_at)}</small></button>
            </div>
          ))}</div>
          {chosen.length ? <div className="actions sticky"><Button kind="main" disabled={chosen.length < 2} onClick={() => setComparing(true)}>{chosen.length < 2 ? "Tick another to compare" : `Compare ${chosen.length}`}</Button><Button kind="quiet" onClick={() => setChosen([])}>Clear</Button></div> : null}
        </>
      ) : <Empty title="Nothing tested yet"><p>Plan a flight with a real rocket, or test a design of your own.</p></Empty>}
    </>
  );
}

function Verdict({ t }: { t: Pick<TestRow, "verdict"> }) {
  const text = { holds: "Works", fails: "Fails", no_answer: "No answer" }[t.verdict];
  return <i className={`verdict ${t.verdict}`}>{text}</i>;
}

interface StressInfo { installed: boolean; materials: Record<string, { name: string; yield: number; source: string }> }

function StressForm({ onBack }: { onBack: () => void }) {
  const project = useGame((s) => s.project);
  const { data: state } = useAppState();
  const { data } = useQuery({ queryKey: ["stress"], queryFn: () => get<StressInfo>("/stress") });
  const [v, setV] = useState({ radius: 1.8, length: 8, wall: 5, pressure: 6, material: "al-2219", safety: 1.5 });
  const [busy, setBusy] = useState(false);
  const go = async (): Promise<void> => {
    setBusy(true);
    if (!state?.verification.stress) {
      await attempt(async () => { const { job_id } = await post<{ job_id: string }>("/stress/verify", { state: { project_id: project } }); for (let i = 0; i < 240; i++) { const j = await get<Job>(`/jobs/${job_id}`); if (!works(j)) break; await new Promise((r) => setTimeout(r, 700)); } await refresh("state"); });
    }
    const id = await runTest("/stress/tank", { project_id: project, radius_m: v.radius, length_m: Math.max(v.length, v.radius * 2), wall_m: v.wall / 1000, pressure_pa: v.pressure * 1e5, material: v.material, safety_factor: v.safety });
    setBusy(false);
    if (id) onBack();
  };
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Pressure tank</h2>
      <p className="muted">Fill a tank until it strains. The metal is divided into thousands of small pieces and each one is checked.</p>
      <Slider label="Radius" unit="m" value={v.radius} min={0.3} max={5} step={0.1} onChange={(radius) => setV({ ...v, radius })} />
      <Slider label="Length" unit="m" value={v.length} min={1} max={40} step={0.5} onChange={(length) => setV({ ...v, length })} />
      <Slider label="Wall" unit="mm" value={v.wall} min={1} max={60} step={0.5} onChange={(wall) => setV({ ...v, wall })} />
      <Slider label="Pressure" unit="bar" value={v.pressure} min={0.5} max={300} step={0.5} onChange={(pressure) => setV({ ...v, pressure })} />
      <Slider label="Safety factor" unit="×" value={v.safety} min={1} max={4} step={0.1} onChange={(safety) => setV({ ...v, safety })} />
      <label className="field">Metal<select value={v.material} onChange={(e) => setV({ ...v, material: e.target.value })}>{Object.entries(data?.materials ?? {}).map(([k, m]) => <option key={k} value={k}>{m.name}</option>)}</select></label>
      {data && !data.installed ? <p className="hint">The stress solver is missing. Run the installer again to add it.</p> : null}
      <div className="actions"><Button kind="main" busy={busy} disabled={!data?.installed} onClick={() => void go()}>{busy ? "Calculating" : "Test it"}</Button></div>
    </>
  );
}

const FLOWN = ["took_s", "margin", "propellant_left", "payload_kg", "liftoff_mass", "thrust_to_weight", "ideal_speed", "max_q", "max_g", "loss_gravity", "loss_drag", "loss_steering", "loss_pressure", "loss_ground", "burns", "burnt_speed", "burnt_kg", "entry_speed", "entry_slope", "entry_g", "touch_speed", "miss", "landing_spare"];
const NAMES: Record<string, [string, (v: number) => string, TermId?]> = {
  margin: ["Delta-v margin", speed, "margin"], boost: ["Gain from the world's rotation", speed, "inertial"], max_q: ["Maximum dynamic pressure", (v) => `${num(v / 1000, 1)} kPa`, "maxq"], max_g: ["Highest acceleration on board", (v) => `${num(v, 1)} g`, "load"],
  duration: ["Time under thrust", span], liftoff_mass: ["Lift-off mass", mass, "liftoffmass"], payload_kg: ["Payload", mass, "payload"], thrust_to_weight: ["Thrust-to-weight ratio", (v) => num(v, 2), "twr"], ideal_speed: ["Ideal delta-v", speed, "dv"],
  propellant_left: ["Propellant left", mass], loss_gravity: ["Gravity loss", speed, "losses"], loss_drag: ["Drag loss", speed, "losses"], loss_steering: ["Steering loss", speed, "losses"], loss_pressure: ["Back-pressure loss", speed, "losses"],
  took_s: ["Whole time", span], climb_s: ["Time to orbit", span], loss_ground: ["Given by the turning world", (v) => speed(-v), "inertial"], burns: ["Burns in space", (v) => num(v)], burnt_speed: ["Speed change by them", speed, "dv"], burnt_kg: ["Propellant they used", mass],
  entry_speed: ["Speed at the top of the air", speed], entry_slope: ["Angle of entry", (v) => `${num(v, 2)}°`], entry_g: ["Highest load during entry", (v) => `${num(v, 1)} g`, "load"], touch_speed: ["Speed at touchdown", (v) => `${num(v, 1)} m/s`], miss: ["Distance from the aim", distance], landing_spare: ["Propellant left after landing", mass],
  peak_stress: ["Highest stress", (v) => `${num(v / 1e6)} MPa`, "stress"], stress: ["Stress in the wall", (v) => `${num(v / 1e6)} MPa`, "stress"], allowed: ["Allowable stress", (v) => `${num(v / 1e6)} MPa`, "stress"], safety: ["Factor of safety reached", (v) => num(v, 2), "safety"],
  burnt_s: ["Burn time", (v) => `${num(v)} s`], thrust: ["Thrust", (v) => `${num(v / 1e3)} kN`, "thrust"], isp: ["Specific impulse", (v) => `${num(v)} s`, "isp"], propellant_kg: ["Propellant used", mass], load_reached: ["Load carried, against the highest in flight", (v) => `${num(v, 2)} ×`],
  expected: ["By hand calculation", (v) => `${num(v / 1e6)} MPa`, "stress"], growth: ["Radial growth", (v) => `${num(v * 1000, 2)} mm`],
};
const named = (k: string): React.ReactNode => { const n = NAMES[k]; return !n ? k : n[2] ? <Term id={n[2]}>{n[0]}</Term> : n[0]; };
const say = (k: string, v: number): string => NAMES[k]?.[1](v) ?? num(v, 3);

function Result({ id }: { id: string }) {
  const { data: t, error } = useQuery({ queryKey: ["tests", "one", id], queryFn: () => get<Test>(`/tests/${id}`), staleTime: Infinity });
  const { data: worlds = [] } = useWorlds();
  if (error) return <p className="note bad">{error.message}</p>;
  if (!t) return <span className="spin" />;
  const h = t.metrics.headline as Record<string, number>;
  const orbit = t.metrics.orbit as { low_m: number; high_m: number; inclination_deg: number; period_s: number } | null;
  const trial = t.kind === "trial";
  const flight = t.kind === "flight";
  const old = t.kind === "launch" || t.kind === "journey"; // of the method that version 2.0 still had
  const main = flight ? FLOWN : Object.keys(h).filter((k) => typeof h[k] === "number");
  return (
    <>
      <button type="button" className="back" onClick={() => game().set({ testId: null })}>← Test</button>
      <p className="over">{flight ? flightOver(t) : `${old ? "Flight, old method" : trial ? "Trial" : t.kind === "drive" ? "Drive" : "Stress test"} · ${moment(t.created_at)}`}</p>
      <h2>{t.title}</h2>
      <p className={`outcome ${t.verdict}`}><Verdict t={t} />{t.assessment.summary}</p>
      {old ? <p className="hint">Calculated with the method of version 2.0, which had known errors and was replaced. Plan the flight anew.</p> : null}
      {flight ? <FlightResult t={t} /> : null}
      {t.kind === "drive" ? <DriveResult t={t} /> : null}
      {t.files["stress.json"] ? <Tank file={t.files["stress.json"]} /> : null}
      <dl>
        {main.filter((k) => h[k] !== undefined && h[k] !== null).map((k) => <Row key={k} name={named(k)}>{say(k, h[k]!)}</Row>)}
        {orbit ? <Row name="Orbit">{distance(orbit.low_m)} by {distance(orbit.high_m)}, inclined {num(orbit.inclination_deg, 1)}°</Row> : null}
      </dl>
      {trial ? <div className="actions"><Button onClick={() => game().set({ testId: null, works: {} })}><Rocket size={15} />To the rocket works</Button></div> : null}
      <details>
        <summary>What this rests on</summary>
        <h4>Taken for granted</h4>
        <ul>{t.assessment.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        <h4>Left out</h4>
        <ul>{t.assessment.limits.map((a) => <li key={a}>{a}</li>)}</ul>
        {t.lock.vehicle ? <p>Flown with {t.lock.vehicle.name}{t.lock.vehicle.number ? `, version ${t.lock.vehicle.number}` : t.lock.vehicle.register ? ", with the figures of the register" : ""}{t.lock.site ? `, from ${t.lock.site.name} on ${worlds.find((w) => w.id === t.lock.site.body)?.name}` : ""}.</p> : null}
        <p><Label kind="Calculated" /> Method grade {t.fidelity}, checked against known answers: {t.evidence === "E1" ? "yes" : "no"}. How far off it may be is not known.</p>
      </details>
    </>
  );
}

/** The tank itself, cut open and coloured by how hard each part works. */
function Tank({ file }: { file: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const { data } = useQuery({ queryKey: ["file", file], queryFn: () => get<TankSkin>(`/files/${file}`), staleTime: Infinity });
  useEffect(() => {
    if (!data || !canvas.current) return;
    const b = new Bench(canvas.current, 0x0a0f17);
    b.showTank(data);
    return () => b.close();
  }, [data]);
  const top = data ? Math.max(data.allowed, ...data.mises.flat()) : 0;
  return (
    <figure className="tank">
      <canvas ref={canvas} aria-label="The tank cut open, coloured by stress" />
      {data ? <figcaption><span>0</span><i style={{ background: `linear-gradient(90deg, #1c2b42, #b9793a ${(55 * data.allowed) / top}%, #ffe9c4 ${(100 * data.allowed) / top}%${top > data.allowed ? `, #ff6a4d ${(100 * data.allowed) / top}%, #ff6a4d` : ""})` }} /><span>{num(top)} MPa</span><small>Allowed: {num(data.allowed)} MPa.{top > data.allowed ? " Red is beyond it." : ""} Drag to turn it.</small></figcaption> : null}
    </figure>
  );
}

function Compare({ ids, onBack }: { ids: string[]; onBack: () => void }) {
  const { data } = useQuery({ queryKey: ["compare", ids], queryFn: () => get<{ runs: TestRow[]; inputs: Diff[]; results: Diff[] }>(`/tests/compare?${ids.map((i) => `ids=${i}`).join("&")}`) });
  if (!data) return <span className="spin" />;
  const value = (k: string, v: unknown): string => (v === null || v === undefined ? "–" : typeof v === "number" ? say(k.split(".").at(-1)!, v) : String(v));
  const useful = data.inputs.filter((d) => !/hash|_id$|\.id$|kernels|time|environment|frame/.test(d.key));
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Side by side</h2>
      <div className="scroll">
        <table>
          <thead><tr><th />{data.runs.map((r) => <th key={r.id}>{r.title}</th>)}</tr></thead>
          <tbody>
            <tr><th>Outcome</th>{data.runs.map((r) => <td key={r.id}><Verdict t={r} /></td>)}</tr>
            {data.results.filter((d) => NAMES[d.key]).map((d) => <tr key={d.key} className={d.same ? "same" : ""}><th>{named(d.key)}</th>{d.values.map((v, i) => <td key={i}>{value(d.key, v)}</td>)}</tr>)}
            {useful.length ? <tr className="cap"><th colSpan={data.runs.length + 1}>What was different</th></tr> : null}
            {useful.map((d) => <tr key={d.key}><th>{d.key.replace(/^(with|set)\./, "").replace(/[._]/g, " ")}</th>{d.values.map((v, i) => <td key={i}>{typeof v === "number" ? num(v, 2) : String(v ?? "–")}</td>)}</tr>)}
          </tbody>
        </table>
      </div>
    </>
  );
}
interface Diff { key: string; values: unknown[]; same: boolean }
