import { useQuery } from "@tanstack/react-query";
import { Globe2, Play, Rocket, RotateCw } from "lucide-react";
import { Bench, type TankSkin } from "@cortexa/engine";
import { useEffect, useMemo, useRef, useState } from "react";
import { attempt, playFlight, refresh, runTest, showJourney } from "./actions";
import { type Facts, type Job, type Test, type TestRow, get, post } from "./api";
import { Chart, ticks } from "./charts";
import { distance, hour, mass, moment, num, span, speed } from "./format";
import { game, useGame } from "./store";
import { Button, Empty, Label, Row, Slider } from "./ui";
import { Term, type TermId } from "./terms";
import { useAppState, useDesigns, useHangar, useHoldings, useStanding, useStructures, useTests, useWorlds } from "./worlds";

export function Tests() {
  const testId = useGame((s) => s.testId);
  const launch = useGame((s) => s.launch);
  const [making, setMaking] = useState<"launch" | "journey" | "stress" | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [comparing, setComparing] = useState(false);
  const project = useGame((s) => s.project);
  const { data: every = [] } = useTests(project);
  const rows = every.filter((t) => (t.kind as string) !== "proving" && (t.kind as string) !== "review"); // these belong to the proving ground
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs") });
  const busy = jobs.filter((j) => j.state === "queued" || j.state === "running");
  if (testId) return <Result id={testId} />;
  const back = (): void => { setMaking(null); game().set({ launch: null }); };
  if (launch || making === "launch") return <LaunchForm onBack={back} />;
  if (making === "journey") return <JourneyForm onBack={back} />;
  if (making === "stress") return <StressForm onBack={back} />;
  if (comparing) return <Compare ids={chosen} onBack={() => setComparing(false)} />;
  return (
    <>
      <h2>Test</h2>
      <div className="starts">
        <button type="button" onClick={() => setMaking("launch")}><b>Launch</b><small>From the ground to orbit</small></button>
        <button type="button" onClick={() => setMaking("journey")}><b>Journey</b><small>From world to world</small></button>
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
      ) : <Empty title="Nothing tested yet"><p>Launch the same rocket from two places and compare the results.</p></Empty>}
    </>
  );
}

/** Marks of a time axis: seconds, minutes or hours, whichever reads best. */
const minutes = (t: number[]): { at: number[]; text: (v: number) => string; name: string } => {
  const long = t.at(-1) ?? 1;
  const one = long < 180 ? 1 : long < 10800 ? 60 : 3600;
  return { at: ticks(0, long / one, 6).map((v) => v * one), text: (v) => num(v / one, 1), name: one === 1 ? "seconds" : one === 60 ? "minutes" : "hours" };
};

function Verdict({ t }: { t: Pick<TestRow, "verdict"> }) {
  const text = { holds: "Works", fails: "Fails", no_answer: "No answer" }[t.verdict];
  return <i className={`verdict ${t.verdict}`}>{text}</i>;
}

/** Everything with engines: from the Hangar, from the owner's designs, and what already stands somewhere. */
interface Ship { value: string; name: string; payload: number; stages: string[] }
const stagesOf = (f: Facts): string[] => (f.stages ?? []).map((s, i) => s.name ?? `Stage ${i + 1}`);

function useShips(space: boolean): Ship[] {
  const project = useGame((s) => s.project);
  const { data: hangar = [] } = useHangar();
  const { data: designs = [] } = useDesigns(project);
  return useMemo(() => [
    ...hangar.filter((h) => h.facts.stages && (space || !h.facts.space_only)).map((h) => ({ value: `hangar:${h.key}`, name: h.name, payload: h.facts.payload_kg ?? 0, stages: stagesOf(h.facts) })),
    ...designs.filter((d) => d.latest?.properties.facts.stages).map((d) => ({ value: `version:${d.latest!.id}`, name: `${d.name} (yours, version ${d.latest!.number})`, payload: d.latest!.properties.facts.payload_kg ?? 0, stages: stagesOf(d.latest!.properties.facts) })),
  ], [hangar, designs, space]);
}
/** Things worth leaving in orbit: what is made for it, and the owner's own designs without engines. */
function useLoads(): { value: string; name: string; kg: number }[] {
  const project = useGame((s) => s.project);
  const { data: hangar = [] } = useHangar();
  const { data: designs = [] } = useDesigns(project);
  return useMemo(() => [
    ...hangar.filter((h) => h.group === "Orbit" || h.key === "space-tug").map((h) => ({ value: `hangar:${h.key}`, name: h.name, kg: h.facts.mass_kg ?? 0 })),
    ...designs.filter((d) => d.latest && !d.latest.properties.facts.own_works && d.latest.properties.facts.mass_kg).map((d) => ({ value: `version:${d.latest!.id}`, name: `${d.name} (yours)`, kg: d.latest!.properties.facts.mass_kg! })),
  ], [hangar, designs]);
}
const vehicle = (v: string): object => (v.startsWith("hangar:") ? { hangar_key: v.slice(7) } : { version_id: v.slice(8) });

function LaunchForm({ onBack }: { onBack: () => void }) {
  const preset = useGame((s) => s.launch);
  const project = useGame((s) => s.project);
  const { data: held } = useHoldings();
  const { data: worlds = [] } = useWorlds();
  const ships = useShips(false);
  const all = held?.places ?? [];
  const [siteId, setSite] = useState(preset?.siteId ?? useGame.getState().siteId ?? "");
  const [ship, setShip] = useState(preset?.version ? `version:${preset.version}` : "hangar:two-stage-rocket");
  const [cargo, setCargo] = useState<number | null>(null);
  const [load, setLoad] = useState(preset?.cargo ?? "");
  const [fault, setFault] = useState<number | null>(null); // the stage that loses an engine
  const [share, setShare] = useState(50);
  const loads = useLoads();
  const [orbit, setOrbit] = useState<number | null>(null);
  const [tilt, setTilt] = useState<number | null>(null);
  const { data: standing } = useStanding();
  const night = useGame((s) => s.night);
  const [busy, setBusy] = useState(false);
  const site = all.find((s) => s.id === siteId) ?? all.find((s) => s.project_id === project);
  const w = worlds.find((x) => x.id === site?.body);
  const chosen = ships.find((s) => s.value === ship);
  const standard = chosen?.payload ?? 10000;
  const aboard = loads.find((l) => l.value === load);
  const usual = w ? (w.id === "earth" ? 200 : w.id === "mars" ? 250 : Math.round(Math.min(60, (w.radii[0] * 0.08) / 1000))) : 200;
  const engine = useGame((s) => s.engine);
  const et = site && engine ? engine.clock.at(site.body) : (standing?.epoch ?? 0);
  const { data: standingHere = [] } = useStructures();
  const phases = chosen?.stages ?? stagesOf(standingHere.find((s) => `version:${s.version_id}` === ship)?.properties.facts ?? {});
  const go = async (): Promise<void> => {
    setBusy(true);
    const id = await runTest("/flights/launch", { site_id: site!.id, ...vehicle(ship), ...(aboard ? (load.startsWith("hangar:") ? { cargo_hangar_key: load.slice(7) } : { cargo_version_id: load.slice(8) }) : {}), ...(fault !== null ? { fault: { stage: fault, share: share / 100 } } : {}), et, payload_kg: cargo === null ? null : cargo * 1000, altitude_m: orbit === null ? null : orbit * 1000, inclination_deg: tilt });
    setBusy(false);
    if (id) { game().set({ launch: null }); await playFlight(id); }
  };
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Launch</h2>
      <label className="field">From<select value={site?.id ?? ""} onChange={(e) => setSite(e.target.value)}>{all.map((s) => <option key={s.id} value={s.id}>{s.name}, {worlds.find((x) => x.id === s.body)?.name}</option>)}</select></label>
      <label className="field">Rocket<select value={ship} onChange={(e) => (setShip(e.target.value), setCargo(null), setFault(null))}>{preset?.version && !ships.some((s) => s.value === ship) ? <option value={ship}>The one standing there</option> : null}{ships.map((s) => <option key={s.value} value={s.value}>{s.name}</option>)}</select></label>
      <label className="field">Cargo<select value={aboard ? load : ""} onChange={(e) => setLoad(e.target.value)}><option value="">Just a weight</option>{loads.map((l) => <option key={l.value} value={l.value}>{l.name}, {mass(l.kg)}</option>)}</select></label>
      {aboard ? <p className="muted">It stays in orbit and you can visit it. {aboard.kg > standard * 1.02 ? `This rocket was made for ${mass(standard)}: it will be hard.` : ""}</p> : <Slider label="Weight" unit="t" value={cargo ?? standard / 1000} min={0} max={Math.max(20, Math.ceil(standard / 250))} step={0.5} onChange={setCargo} />}
      <Slider label="Orbit height" unit="km" value={orbit ?? usual} min={Math.max(1, Math.round(usual * 0.6))} max={usual * 8} step={usual > 50 ? 10 : 1} onChange={setOrbit} />
      <Slider label="Tilt of the orbit" unit="°" value={tilt ?? Math.ceil(Math.abs(site?.latitude ?? 0))} min={Math.ceil(Math.abs(site?.latitude ?? 0))} max={180 - Math.ceil(Math.abs(site?.latitude ?? 0))} step={1} onChange={setTilt} />
      <p className="muted">{Math.abs(site?.latitude ?? 0) > 2 ? "The lowest tilt takes most advantage of the world's spin." : ""}</p>
      <label className="field">Failure to test<select value={fault ?? ""} onChange={(e) => setFault(e.target.value === "" ? null : +e.target.value)}><option value="">None</option>{phases.map((n, i) => <option key={n} value={i}>One engine stops: {n}</option>)}</select></label>
      {fault !== null ? <Slider label="It stops after this much of the burn" unit="%" value={share} min={1} max={99} step={1} onChange={setShare} /> : null}
      <p className="muted">{site ? (site.body === "earth" ? `31 December 2026, by ${night ? "night" : "day"}. The night button is at the bottom.` : <LocalTime body={site.body} lon={site.longitude} et={et} />) : ""}</p>
      <div className="actions"><Button kind="main" busy={busy} disabled={!site} onClick={() => void go()}>{busy ? "Working out the flight" : "Launch"}</Button></div>
      {busy ? <p className="muted">This takes a few seconds: many climbs are tried to find one that works.</p> : null}
    </>
  );
}

/** The hour at a place on the Moon or Mars, as its clock stands. */
function LocalTime({ body, lon, et }: { body: string; lon: number; et: number }) {
  const { data } = useQuery({ queryKey: ["hour", body, lon.toFixed(3), Math.round(et / 60)], queryFn: () => get<{ hour: number }>(`/clock?body=${body}&lon=${lon}&et=${et}`), placeholderData: (o) => o });
  return <>31 December 2026{data ? `, ${hour(data.hour)} local solar time. To launch at another hour, go there and turn the clock at the bottom.` : ""}</>;
}

function JourneyForm({ onBack }: { onBack: () => void }) {
  const project = useGame((s) => s.project);
  const { data: worlds = [] } = useWorlds();
  const ships = useShips(true);
  const [from, setFrom] = useState("earth");
  const [to, setTo] = useState("mars");
  const [ship, setShip] = useState("hangar:space-tug");
  const [busy, setBusy] = useState(false);
  const reach = worlds.filter((w) => w.id !== from && w.id !== "sun" && (() => { const a = worlds.find((x) => x.id === from); return !!a && (w.parent === a.parent || w.parent === a.id || a.parent === w.id); })());
  const target = reach.some((w) => w.id === to) ? to : (reach[0]?.id ?? "");
  const go = async (): Promise<void> => {
    setBusy(true);
    const id = await runTest("/flights/journey", { project_id: project, origin: from, target, ...vehicle(ship) });
    setBusy(false);
    if (id) onBack();
  };
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Journey</h2>
      <p className="muted">From a low orbit around one world to a low orbit around another. The Moon and Mars can be left for at once. {from === "mars" && target === "earth" ? "The way home from Mars waits for its own window, as in reality; the waiting time is shown." : ""}</p>
      <label className="field">From<select value={from} onChange={(e) => setFrom(e.target.value)}>{worlds.filter((w) => w.id !== "sun").map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select></label>
      <label className="field">To<select value={target} onChange={(e) => setTo(e.target.value)}>{reach.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}</select></label>
      <label className="field">Ship<select value={ship} onChange={(e) => setShip(e.target.value)}>{ships.map((s) => <option key={s.value} value={s.value}>{s.name}</option>)}</select></label>
      <div className="actions"><Button kind="main" busy={busy} disabled={!target} onClick={() => void go()}>{busy ? "Calculating" : "Plan the journey"}</Button></div>
    </>
  );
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
      await attempt(async () => { const { job_id } = await post<{ job_id: string }>("/stress/verify", { state: { project_id: project } }); for (let i = 0; i < 240; i++) { const j = await get<Job>(`/jobs/${job_id}`); if (!["queued", "running"].includes(j.state)) break; await new Promise((r) => setTimeout(r, 700)); } await refresh("state"); });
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

const NAMES: Record<string, [string, (v: number) => string, TermId?]> = {
  margin: ["Delta-v margin", speed, "margin"], boost: ["Gain from the world's rotation", speed, "inertial"], max_q: ["Maximum dynamic pressure", (v) => `${num(v / 1000, 1)} kPa`, "maxq"], max_g: ["Highest acceleration on board", (v) => `${num(v, 1)} g`, "load"],
  duration: ["Time under thrust", span], liftoff_mass: ["Lift-off mass", mass, "liftoffmass"], payload_kg: ["Payload", mass, "payload"], thrust_to_weight: ["Thrust-to-weight ratio", (v) => num(v, 2), "twr"], ideal_speed: ["Ideal delta-v", speed, "dv"],
  propellant_left: ["Propellant left", mass], loss_gravity: ["Gravity loss", speed, "losses"], loss_drag: ["Drag loss", speed, "losses"], loss_steering: ["Steering loss", speed, "losses"], loss_pressure: ["Back-pressure loss", speed, "losses"],
  first_burn: ["Departure burn, delta-v", speed, "dv"], second_burn: ["Arrival burn, delta-v", speed, "dv"], total: ["Total delta-v", speed, "dv"], flight_s: ["Time of flight", span], ship_speed: ["Delta-v of the vehicle", speed, "dv"],
  peak_stress: ["Highest stress", (v) => `${num(v / 1e6)} MPa`, "stress"], stress: ["Stress in the wall", (v) => `${num(v / 1e6)} MPa`, "stress"], allowed: ["Allowable stress", (v) => `${num(v / 1e6)} MPa`, "stress"], safety: ["Factor of safety reached", (v) => num(v, 2), "safety"],
  burnt_s: ["Burn time", (v) => `${num(v)} s`], thrust: ["Thrust", (v) => `${num(v / 1e3)} kN`, "thrust"], isp: ["Specific impulse", (v) => `${num(v)} s`, "isp"], propellant_kg: ["Propellant used", mass], load_reached: ["Load carried, against the highest in flight", (v) => `${num(v, 2)} ×`],
  expected: ["By hand calculation", (v) => `${num(v / 1e6)} MPa`, "stress"], growth: ["Radial growth", (v) => `${num(v * 1000, 2)} mm`],
};
const named = (k: string): React.ReactNode => { const n = NAMES[k]; return !n ? k : n[2] ? <Term id={n[2]}>{n[0]}</Term> : n[0]; };
const say = (k: string, v: number): string => NAMES[k]?.[1](v) ?? num(v, 3);

function Result({ id }: { id: string }) {
  const { data: t, error } = useQuery({ queryKey: ["tests", "one", id], queryFn: () => get<Test>(`/tests/${id}`), staleTime: Infinity });
  const { data: worlds = [] } = useWorlds();
  const { data: standing } = useStanding();
  const file = t?.files["flight.json"];
  const { data: f } = useQuery({ queryKey: ["file", file], queryFn: () => get<{ series?: Record<string, number[]>; impossible?: string }>(`/files/${file}`), enabled: !!file, staleTime: Infinity });
  const [busy, setBusy] = useState("");
  if (error) return <p className="note bad">{error.message}</p>;
  if (!t) return <span className="spin" />;
  const h = t.metrics.headline as Record<string, number>;
  const again = async (body: object, tag: string): Promise<void> => {
    setBusy(tag);
    const next = await runTest(`/tests/${id}/again`, body);
    setBusy("");
    if (next) game().set({ testId: next });
  };
  const orbit = t.metrics.orbit as { periapsis_m: number; apoapsis_m: number | null; inclination_deg: number; period_s: number | null } | null;
  const trial = t.kind === "trial";
  const main = t.kind === "launch" ? ["margin", "boost", "max_q", "max_g", "duration", "payload_kg", "liftoff_mass"] : Object.keys(h).filter((k) => typeof h[k] === "number");
  return (
    <>
      <button type="button" className="back" onClick={() => game().set({ testId: null })}>← Test</button>
      <p className="over">{t.kind === "launch" ? "Launch" : t.kind === "journey" ? "Journey" : trial ? "Trial" : "Stress test"} · {moment(t.created_at)}</p>
      <h2>{t.title}</h2>
      <p className={`outcome ${t.verdict}`}><Verdict t={t} />{t.assessment.summary}</p>
      {t.kind === "launch" && f?.series ? (
        <>
          <Button kind="main" className="wide" onClick={() => void playFlight(id)}><Play size={16} />Watch it fly</Button>
          <Chart title="Height above the launch site" unit="km" x={f.series.t!} courses={[{ name: "Height", y: f.series.height!.map((v) => (v - f.series!.height![0]!) / 1000) }]} along={(v) => `at ${span(v)}`} times={minutes(f.series.t!)} />
          <Chart title="Speed relative to the stars" unit="km/s" x={f.series.t!} courses={[{ name: "Speed", y: f.series.speed!.map((v) => v / 1000) }]} along={(v) => `at ${span(v)}`} times={minutes(f.series.t!)} />
          <Chart title="Acceleration felt on board" unit="g" x={f.series.t!} courses={[{ name: "Acceleration", y: f.series.g! }]} along={(v) => `at ${span(v)}`} times={minutes(f.series.t!)} />
        </>
      ) : null}
      {t.files["stress.json"] ? <Tank file={t.files["stress.json"]} /> : null}
      {t.kind === "journey" && t.files["journey.json"] ? <Button kind="main" className="wide" onClick={() => void showJourney(t)}><Globe2 size={16} />Watch the trip</Button> : null}
      <dl>
        {main.filter((k) => h[k] !== undefined && h[k] !== null).map((k) => <Row key={k} name={named(k)}>{say(k, h[k]!)}</Row>)}
        {orbit ? <Row name="Orbit">{distance(orbit.periapsis_m)} by {orbit.apoapsis_m ? distance(orbit.apoapsis_m) : "endless"}, tilted {num(orbit.inclination_deg, 1)}°</Row> : null}
        {t.kind === "journey" && standing ? <Row name="Leaves">{t.metrics.depart_et - standing.epoch < 5 * 86400 ? "At once" : `After ${span(t.metrics.depart_et - standing.epoch)} at ${worlds.find((w) => w.id === t.setup.origin)?.name ?? "the start"}`}</Row> : null}
      </dl>
      {trial ? <div className="actions"><Button onClick={() => game().set({ testId: null, works: {} })}><Rocket size={15} />To the rocket works</Button></div> : null}
      {t.kind !== "stress" && !trial ? (
        <div className="actions">
          <Button busy={busy === "same"} onClick={() => void again({}, "same")}><RotateCw size={15} />Do it again</Button>
          {t.lock.vehicle ? <Button kind="quiet" busy={busy === "new"} onClick={() => void again({ newest: true }, "new")}>Again with the newest version</Button> : null}
          {t.kind === "launch" ? <Button kind="quiet" onClick={() => game().set({ testId: null, launch: { siteId: t.site_id ?? undefined, version: t.lock.vehicle.version_id } })}>Change something</Button> : null}
        </div>
      ) : null}
      <details>
        <summary>What this rests on</summary>
        <h4>Taken for granted</h4>
        <ul>{t.assessment.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        <h4>Left out</h4>
        <ul>{t.assessment.limits.map((a) => <li key={a}>{a}</li>)}</ul>
        {t.lock.vehicle ? <p>Flown with {t.lock.vehicle.name}, version {t.lock.vehicle.number}{t.lock.site ? `, from ${t.lock.site.name} on ${worlds.find((w) => w.id === t.lock.site.body)?.name}` : ""}.</p> : null}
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
