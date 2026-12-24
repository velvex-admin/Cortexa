/** The rocket works: engines, stages, boosters; trials before trust; and how far the result reaches. */

import { Bench } from "@cortexa/engine";
import { useQuery } from "@tanstack/react-query";
import { Flame, Minus, Plus, Rocket, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { attempt, beginPlacing, refresh } from "./actions";
import { type Recipe, type Test, type Version, get, post, remove, shape } from "./api";
import { mass, num, span, speed } from "./format";
import { game, useGame } from "./store";
import { Button, IconButton, Label, Rename, Slider } from "./ui";
import { useHoldings } from "./worlds";

interface EngineSpec { fuel: string; feed: string; pressure_bar: number; throat_m: number; nozzle: number; name: string; id?: string | null }
interface EngineFigures extends EngineSpec { key: string; thrust_vac_n: number; thrust_sea_n: number; isp_vac_s: number; isp_sea_s: number; mass_kg: number; exit_m: number; length_m: number; works_at_sea: boolean; untried: number; good: number; bad: number; risk: number; ready?: boolean }
interface Spec {
  diameter: number; nose: number; nose_length: number; payload_kg: number; metal: string; margin: number; coat: string;
  stages: { engine: EngineSpec; count: number; propellant_kg: number }[];
  boosters: { kind: "solid" | "liquid"; count: number; propellant_kg: number; diameter: number; engine: EngineSpec | null; engines: number } | null;
}
interface Chance { what: "engine" | "body"; where: string; name: string; key: string; count: number; risk: number; good: number; bad: number; ready: boolean; engine?: EngineSpec }
interface Figures {
  height_m: number; liftoff_kg: number; speed_ms: number; thrust_to_weight: number; problems: string[]; hints: string[];
  stages: { dry_kg: number; propellant_kg: number; tank_m: number; thrust_vac_n: number; push?: number }[];
  chances: { rows: Chance[]; flight: number }; reach: { lifts: boolean; rows: { id: string; name: string; kg: number; stay_kg: number | null; days: number }[] };
}
interface Kit { start: Spec; engines: EngineFigures[]; fuels: Record<string, { name: string; density: number }>; feeds: Record<string, { name: string; highest: number }>; metals: Record<string, string>; coats: string[] }

const PAINT: Record<string, string> = { white: "#dfe2e4", orange: "#e8651f", black: "#17181b", silver: "#c9ccd0", grey: "#7c8087", red: "#b0231c", blue: "#24479c", green: "#33683b", yellow: "#e0b01c" };
const one = (p: number): string => (p < 0.0005 ? "hardly ever" : p >= 0.2 ? `${num(p * 100)} in 100` : `1 in ${num(1 / p)}`);
const push = (n: number): string => (n >= 1e6 ? `${num(n / 1e6, 2)} MN` : `${num(n / 1e3)} kN`);
const bare = (e: EngineSpec): EngineSpec => ({ fuel: e.fuel, feed: e.feed, pressure_bar: e.pressure_bar, throat_m: e.throat_m, nozzle: e.nozzle, name: e.name, id: e.id ?? null });
/** Sliders for amounts that go from hundreds of kilograms to thousands of tonnes. */
const toStep = (kg: number): number => Math.round(Math.log10(Math.max(100, kg)) * 100);
const fromStep = (s: number): number => { const v = 10 ** (s / 100); const d = 10 ** (Math.floor(Math.log10(v)) - 1); return Math.round(v / d) * d; };

export function Works() {
  const open = useGame((s) => s.works);
  const { data: kit, refetch } = useQuery({ queryKey: ["works"], queryFn: () => get<Kit>("/works"), enabled: !!open, staleTime: 0 });
  const { data: old } = useQuery({ queryKey: ["design", open?.id], queryFn: () => get<{ id: string; name: string; versions: Version[] }>(`/designs/${open!.id}`), enabled: !!open?.id, staleTime: 0 });
  if (!open || !kit || (open.id && old?.id !== open.id)) return null;
  const last = old?.versions.length ? old.versions.reduce((a, b) => (a.number > b.number ? a : b)) : null;
  const spec = (last?.recipe as (Recipe & { works?: Spec }) | null)?.works ?? kit.start;
  return <Yard key={open.id ?? "new"} kit={kit} reload={() => void refetch()} first={spec} name={old?.name ?? "My rocket"} number={last?.number ?? null} />;
}

function Yard({ kit, reload, first, name: named, number }: { kit: Kit; reload: () => void; first: Spec; name: string; number: number | null }) {
  const project = useGame((s) => s.project);
  const { data: held } = useHoldings();
  const [spec, setSpec] = useState<Spec>(first);
  const [name, setName] = useState(named);
  const [id, setId] = useState<string | null>(useGame.getState().works?.id ?? null);
  const [version, setVersion] = useState<{ id: string | null; number: number | null }>({ id: null, number });
  const [dirty, setDirty] = useState(!number);
  const [f, setF] = useState<Figures | null>(null);
  const [problem, setProblem] = useState("");
  const [tab, setTab] = useState<"rocket" | "engines">("rocket");
  const [busy, setBusy] = useState("");
  const [engine, setEngine] = useState<EngineSpec>(() => bare(first.stages[0]!.engine));
  const [stand, setStand] = useState<EngineFigures | null>(null);
  const [burning, setBurning] = useState<{ at: number; of: number; over: boolean } | null>(null);
  const [news, setNews] = useState<{ good: boolean; text: string } | null>(null);
  const [drawing, setDrawing] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const bench = useRef<Bench | null>(null);
  const turn = useRef(0);
  const ask = useRef(0);
  const shelf = useMemo(() => kit.engines.map((e) => ({ ...e })), [kit]);

  useEffect(() => {
    bench.current = new Bench(canvas.current!);
    return () => bench.current?.close();
  }, []);

  const change = useCallback((next: Partial<Spec>): void => { setSpec((s) => ({ ...s, ...next })); setDirty(true); }, []);
  const stage = (i: number, next: Partial<Spec["stages"][0]>): void => change({ stages: spec.stages.map((s, k) => (k === i ? { ...s, ...next } : s)) });

  // figures at once, the shape a moment later
  const measure = useCallback((s: Spec): void => {
    const mine = ++ask.current;
    post<Figures>("/works/figures", { spec: s }).then((r) => { if (mine === ask.current) { setF(r); setProblem(r.problems[0] ?? ""); } }).catch((e: Error) => mine === ask.current && setProblem(e.message));
  }, []);
  useEffect(() => { const t = setTimeout(() => measure(spec), 60); return () => clearTimeout(t); }, [spec, measure]);
  useEffect(() => {
    if (tab !== "rocket") return;
    const mine = ++turn.current;
    const t = setTimeout(() => {
      setDrawing(true);
      shape("/works/shape", { spec }).then(async (r) => { if (mine === turn.current) await bench.current?.show(r.model); }).catch(() => {}).finally(() => mine === turn.current && setDrawing(false));
    }, 380);
    return () => clearTimeout(t);
  }, [spec, tab]);
  useEffect(() => {
    if (tab !== "engines") return;
    const mine = ++turn.current;
    const t = setTimeout(() => {
      setDrawing(true);
      Promise.all([post<EngineFigures>("/works/engine", engine), shape("/works/stand", engine)]).then(async ([e, r]) => {
        if (mine !== turn.current) return;
        setStand(e);
        setProblem("");
        await bench.current?.show(r.model);
      }).catch((e: Error) => mine === turn.current && setProblem(e.message)).finally(() => mine === turn.current && setDrawing(false));
    }, 200);
    return () => clearTimeout(t);
  }, [engine, tab]);
  const go = (t: "rocket" | "engines"): void => { if (t === tab) return; bench.current?.fresh(); setProblem(""); setNews(null); setTab(t); };

  const save = (): Promise<Version | undefined> => attempt(async () => {
    setBusy("save");
    try {
      const v = await post<Version>("/works/save", { project_id: project, spec, name, asset_id: id });
      setId(v.asset_id);
      setVersion({ id: v.id, number: v.number });
      setDirty(false);
      await refresh("designs", "structures", "chronicle", "design");
      return v;
    } finally { setBusy(""); }
  });
  const ready = async (): Promise<string | null> => {
    if (!dirty && version.id) return version.id;
    if (!dirty && id) { const d = await get<{ versions: Version[] }>(`/designs/${id}`); return d.versions.reduce((a, b) => (a.number > b.number ? a : b)).id; }
    return (await save())?.id ?? null;
  };
  const launch = async (): Promise<void> => { const v = await ready(); if (v) game().set({ works: null, mode: "test", open: true, testId: null, launch: { version: v, siteId: useGame.getState().siteId ?? held?.places[0]?.id } }); };
  const place = async (): Promise<void> => { const v = await ready(); if (v) { game().set({ works: null }); void beginPlacing({ name, versionId: v }); } };

  const burn = async (e: EngineSpec): Promise<void> => {
    if (burning) return;
    const mine = useGame.getState().project;
    setNews(null);
    if (tab !== "engines" || JSON.stringify(e) !== JSON.stringify(engine)) { bench.current?.fresh(); setTab("engines"); setEngine(bare(e)); }
    await attempt(async () => {
      const [fig, model] = await Promise.all([post<EngineFigures>("/works/engine", e), shape("/works/stand", e)]);
      setStand(fig);
      const t = await post<Test>("/works/burn", { project_id: mine, engine: e, seconds: 180 });
      turn.current++;
      setDrawing(false);
      await bench.current?.show(model.model);
      const low = Math.max(3.6, 3.1 * fig.exit_m);
      setBurning({ at: 0, of: 180, over: false });
      await bench.current?.fire({ seconds: 180, stop: t.metrics.failed_at as number | null, at: low, wide: fig.exit_m, thin: !fig.works_at_sea, tick: (at, over) => setBurning({ at, of: 180, over }) });
      setBurning(null);
      setNews({ good: t.verdict === "holds", text: t.assessment.summary });
      setStand(await post<EngineFigures>("/works/engine", e));
      reload();
      measure(spec);
      await refresh("tests", "chronicle");
    });
    setBurning(null);
  };
  const squeeze = async (): Promise<void> => {
    setBusy("body");
    const t = await attempt(() => post<Test>("/works/squeeze", { project_id: project, spec, name }));
    if (t) { setNews({ good: t.verdict === "holds", text: t.assessment.summary }); measure(spec); await refresh("tests", "chronicle"); }
    setBusy("");
  };
  const keep = (over: boolean): Promise<void> => attempt(async () => {
    const e = await post<EngineSpec & { id: string }>("/works/engines", { engine, id: over ? engine.id : null });
    setEngine(bare(e));
    reload();
    game().say(`${e.name} is on the shelf.`, "good");
  }) as Promise<void>;
  const own = shelf.find((e) => e.id === engine.id && !e.ready);
  const feed = kit.feeds[engine.feed]!;

  return (
    <div className="workshop works" role="dialog" aria-label="Rocket works">
      <header>
        <Rename value={name} onSave={(n) => { setName(n); setDirty(true); }} />
        <span className="muted">{version.number ? `Version ${version.number}${dirty ? ", changed since" : ""}` : "Not saved yet"}</span>
        <span className="gap" />
        <Button disabled={!f || !!f.problems.length} onClick={() => void place()}>Place it</Button>
        <Button busy={busy === "save"} disabled={!dirty || !f || !!f.problems.length} onClick={() => void save().then((v) => v && game().say(`Saved as version ${v.number}.`, "good"))}>Save a version</Button>
        <Button kind="main" disabled={!f || !!f.problems.length || !!busy || !!burning} onClick={() => void launch()}><Rocket size={16} />Launch it</Button>
        <IconButton label="Close the rocket works" onClick={() => game().set({ works: null })}><X size={18} /></IconButton>
      </header>
      <aside className="parts">
        <div className="tabs" role="tablist">{(["rocket", "engines"] as const).map((t) => <button type="button" role="tab" key={t} aria-selected={tab === t} disabled={!!burning} onClick={() => go(t)}>{{ rocket: "Rocket", engines: "Engines" }[t]}</button>)}</div>
        {tab === "rocket" ? (
          <>
            <Slider label="Cargo" unit="t" value={spec.payload_kg / 1000} min={0} max={spec.payload_kg > 1e5 || spec.diameter > 6 ? 400 : 120} step={0.5} onChange={(v) => change({ payload_kg: v * 1000 })} />
            {spec.stages.map((_, k) => spec.stages.length - 1 - k).map((i) => (
              <section className="stage" key={i} aria-label={`Stage ${i + 1}`}>
                <h3>Stage {i + 1}{spec.stages.length > 1 ? <IconButton label={`Take stage ${i + 1} away`} onClick={() => change({ stages: spec.stages.filter((_, k) => k !== i) })}><Minus size={15} /></IconButton> : null}</h3>
                <Pick shelf={shelf} value={spec.stages[i]!.engine} low={i === 0} onChange={(e) => stage(i, { engine: e })} />
                <Slider label="Engines" value={spec.stages[i]!.count} min={1} max={i === 0 ? 37 : 9} step={1} onChange={(count) => stage(i, { count })} />
                <Amount value={spec.stages[i]!.propellant_kg} onChange={(propellant_kg) => stage(i, { propellant_kg })} />
              </section>
            ))}
            {spec.stages.length < 4 ? <Button small onClick={() => { const t = spec.stages.at(-1)!; const small = shelf.find((e) => e.id === "hydrogen-space") ?? shelf[0]!; change({ stages: [...spec.stages, { engine: bare(small), count: 1, propellant_kg: fromStep(toStep(t.propellant_kg * 0.2)) }] }); }}><Plus size={14} />Another stage on top</Button> : null}
            <section className="stage" aria-label="Boosters">
              <h3>Boosters</h3>
              <div className="chips">{([["", "None"], ["solid", "Solid"], ["liquid", "Liquid"]] as const).map(([k, n]) => <button type="button" className={`chip ${(spec.boosters?.kind ?? "") === k ? "on" : ""}`} key={k} aria-pressed={(spec.boosters?.kind ?? "") === k} onClick={() => change({ boosters: k ? { kind: k, count: spec.boosters?.count ?? 2, diameter: k === "liquid" ? spec.diameter : Math.max(1, Math.round(spec.diameter * 5.5) / 10), propellant_kg: k === "liquid" ? spec.stages[0]!.propellant_kg : fromStep(toStep(spec.stages[0]!.propellant_kg * 0.35)), engine: k === "liquid" ? spec.stages[0]!.engine : null, engines: k === "liquid" ? spec.stages[0]!.count : 1 } : null })}>{n}</button>)}</div>
              {spec.boosters ? (
                <>
                  <div className="chips">{[2, 3, 4, 6, 8].map((n) => <button type="button" className={`chip ${spec.boosters!.count === n ? "on" : ""}`} key={n} aria-pressed={spec.boosters!.count === n} onClick={() => change({ boosters: { ...spec.boosters!, count: n } })}>{n}</button>)}</div>
                  <Slider label="Width" unit="m" value={spec.boosters.diameter} min={0.5} max={10} step={0.1} onChange={(diameter) => change({ boosters: { ...spec.boosters!, diameter } })} />
                  <Amount value={spec.boosters.propellant_kg} onChange={(propellant_kg) => change({ boosters: { ...spec.boosters!, propellant_kg } })} note="each" />
                  {spec.boosters.kind === "liquid" && spec.boosters.engine ? (
                    <>
                      <Pick shelf={shelf} value={spec.boosters.engine} low onChange={(e) => change({ boosters: { ...spec.boosters!, engine: e } })} />
                      <Slider label="Engines each" value={spec.boosters.engines} min={1} max={19} step={1} onChange={(engines) => change({ boosters: { ...spec.boosters!, engines } })} />
                    </>
                  ) : null}
                </>
              ) : null}
            </section>
            <section className="stage" aria-label="Body">
              <h3>Body</h3>
              <Slider label="Width" unit="m" value={spec.diameter} min={0.5} max={14} step={0.1} onChange={(diameter) => change({ diameter, nose: Math.min(diameter * 2.2, Math.max(diameter * 0.6, spec.nose * (diameter / spec.diameter))) })} />
              <Slider label="Nose, width" unit="m" value={Number(spec.nose.toFixed(2))} min={Number((spec.diameter * 0.6).toFixed(1))} max={Number((spec.diameter * 2.2).toFixed(1))} step={0.1} onChange={(nose) => change({ nose })} />
              <Slider label="Nose, length" unit="m" value={spec.nose_length} min={1} max={30} step={0.5} onChange={(nose_length) => change({ nose_length })} />
              <label className="field">Metal<select value={spec.metal} onChange={(e) => change({ metal: e.target.value })}>{Object.entries(kit.metals).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
              <Slider label="Strength to spare" unit="×" value={spec.margin} min={1.05} max={2.5} step={0.05} onChange={(margin) => change({ margin })} />
              <div className="paints" role="group" aria-label="Paint">{kit.coats.map((c) => <button type="button" key={c} aria-label={c} aria-pressed={spec.coat === c} className={spec.coat === c ? "on" : ""} style={{ background: PAINT[c] }} onClick={() => change({ coat: c })} />)}</div>
            </section>
          </>
        ) : (
          <>
            <ul className="shelf">{shelf.map((e) => (
              <li key={e.id} className={engine.id === e.id ? "on" : ""}><button type="button" disabled={!!burning} onClick={() => { setNews(null); setEngine(bare(e)); }}><b>{e.name}</b><small>{push(e.works_at_sea ? e.thrust_sea_n : e.thrust_vac_n)} · {e.ready ? "well tried" : `fails ${one(e.risk)}`}</small></button></li>
            ))}</ul>
            <section className="stage" aria-label="This engine">
              <label className="field">Name<input value={engine.name} maxLength={60} onChange={(e) => setEngine({ ...engine, name: e.target.value })} /></label>
              <label className="field">Fuel<select value={engine.fuel} onChange={(e) => setEngine({ ...engine, fuel: e.target.value })}>{Object.entries(kit.fuels).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}</select></label>
              <label className="field">Fed by<select value={engine.feed} onChange={(e) => setEngine({ ...engine, feed: e.target.value, pressure_bar: Math.min(engine.pressure_bar, kit.feeds[e.target.value]!.highest) })}>{Object.entries(kit.feeds).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}</select></label>
              <Slider label="Pressure in the chamber" unit="bar" value={engine.pressure_bar} min={3} max={feed.highest} step={1} onChange={(pressure_bar) => setEngine({ ...engine, pressure_bar })} />
              <Slider label="Throat" unit="cm" value={engine.throat_m * 100} min={2} max={120} step={0.5} onChange={(v) => setEngine({ ...engine, throat_m: v / 100 })} />
              <Slider label="Nozzle opens" unit="×" value={engine.nozzle} min={3} max={300} step={1} onChange={(nozzle) => setEngine({ ...engine, nozzle })} />
              <div className="actions">
                {own ? <Button small onClick={() => void keep(true)}>Keep the change</Button> : null}
                <Button small onClick={() => void keep(false)}>Keep as a new engine</Button>
                {own ? <Button small kind="quiet" onClick={() => void attempt(async () => { await remove(`/works/engines/${own.id}`); setEngine(bare(shelf[0]!)); reload(); })}>Take off the shelf</Button> : null}
              </div>
            </section>
          </>
        )}
      </aside>
      <div className="bench">
        <canvas ref={canvas} aria-label={tab === "rocket" ? "The rocket" : "The engine in its stand"} />
        {drawing ? <span className="spin" /> : null}
        {problem ? <p className="problem">{problem}</p> : news ? <p className={`problem ${news.good ? "fine" : ""}`} role="status">{news.text}.</p> : null}
        {burning ? <p className="burning" aria-live="off"><b>{burning.over ? "" : `${num(burning.at)} s`}</b></p> : null}
        {tab === "rocket" && f ? <p className="size">{num(f.height_m, 1)} m tall · {mass(f.liftoff_kg)} at lift-off</p> : null}
      </div>
      <aside className="part verdicts">
        {tab === "rocket" && f ? (
          <>
            <h3>What it can carry</h3>
            <Reach f={f} cargo={spec.payload_kg} />
            <dl className="mini">
              <div><dt>Push at lift-off</dt><dd className={f.thrust_to_weight < 1.03 ? "bad" : ""}>{num(f.thrust_to_weight, 2)} × its weight</dd></div>
              <div><dt>Speed in empty space</dt><dd>{speed(f.speed_ms)}</dd></div>
            </dl>
            {f.hints.map((h) => <p className="hint" key={h}>{h}</p>)}
            <h3>Will it hold?</h3>
            <p className="chance"><b>{num(Math.min(99.9, f.chances.flight * 100), f.chances.flight > 0.95 ? 1 : 0)}%</b> of flights come through <Label kind="Illustrative" /></p>
            <ul className="risks">{f.chances.rows.map((c) => (
              <li key={`${c.where}${c.key}`}>
                <div><b>{c.what === "body" ? c.name : `${c.count > 1 ? `${c.count} × ` : ""}${c.name}`}</b><small>{c.what === "body" ? `gives way ${one(c.risk)}` : c.ready ? `${c.where}: well tried` : `${c.where}: one fails ${one(c.risk)}`}{c.good + c.bad ? ` · ${num(c.good)} good, ${num(c.bad)} failed` : ""}</small></div>
                {c.what === "body" ? <Button small busy={busy === "body"} onClick={() => void squeeze()}>Load it</Button> : <Button small disabled={!!burning} onClick={() => void burn(c.engine!)}><Flame size={13} />Burn</Button>}
              </li>
            ))}</ul>
          </>
        ) : null}
        {tab === "engines" && stand ? (
          <>
            <h3>{engine.name}</h3>
            <dl className="mini">
              <div><dt>Push at sea level</dt><dd className={stand.works_at_sea ? "" : "bad"}>{stand.works_at_sea ? push(stand.thrust_sea_n) : "only for space"}</dd></div>
              <div><dt>Push in space</dt><dd>{push(stand.thrust_vac_n)}</dd></div>
              <div><dt title="For how long one kilogram of propellant can hold up the weight of one kilogram. More is better.">Fuel economy</dt><dd>{num(stand.isp_vac_s)} s{stand.works_at_sea ? `, ${num(stand.isp_sea_s)} s at sea level` : ""}</dd></div>
              <div><dt>Weighs</dt><dd>{mass(stand.mass_kg)}</dd></div>
              <div><dt>Bell</dt><dd>{num(stand.exit_m, 2)} m wide, {num(stand.length_m, 1)} m long</dd></div>
              <div><dt>Fails</dt><dd>{one(stand.risk)} <Label kind="Illustrative" /></dd></div>
              <div><dt>On the stand and in flight</dt><dd>{num(stand.good)} good, {num(stand.bad)} failed</dd></div>
            </dl>
            <Button kind="main" className="wide" disabled={!!burning} onClick={() => void burn(engine)}><Flame size={16} />{burning ? "Burning" : "Burn it for 3 minutes"}</Button>
          </>
        ) : null}
      </aside>
    </div>
  );
}

function Pick({ shelf, value, low, onChange }: { shelf: EngineFigures[]; value: EngineSpec; low: boolean; onChange: (e: EngineSpec) => void }) {
  const known = shelf.find((e) => e.id === value.id && e.pressure_bar === value.pressure_bar && e.nozzle === value.nozzle && e.throat_m === value.throat_m && e.fuel === value.fuel && e.feed === value.feed);
  return (
    <label className="field">Engine
      <select value={known?.id ?? "as-is"} onChange={(e) => { const x = shelf.find((s) => s.id === e.target.value); if (x) onChange(bare(x)); }}>
        {known ? null : <option value="as-is">{value.name}, as first fitted</option>}
        {shelf.map((e) => <option key={e.id} value={e.id ?? ""}>{e.name}{low && !e.works_at_sea ? " (only for space)" : ""}</option>)}
      </select>
    </label>
  );
}

function Amount({ value, onChange, note }: { value: number; onChange: (kg: number) => void; note?: string }) {
  return (
    <label className="slider">
      <span>Propellant{note ? `, ${note}` : ""}</span><output>{mass(value)}</output>
      <input type="range" min={toStep(300)} max={toStep(4.5e6)} step={1} value={toStep(value)} style={{ "--at": `${((toStep(value) - toStep(300)) / (toStep(4.5e6) - toStep(300))) * 100}%` } as React.CSSProperties} onChange={(e) => onChange(fromStep(+e.target.value))} />
    </label>
  );
}

/** One bar for each world, on a scale that shows both a tonne and a hundred. */
function Reach({ f, cargo }: { f: Figures; cargo: number }) {
  const [stay, setStay] = useState(false);
  const rows = f.reach.rows;
  const wide = (kg: number): number => (kg < 100 ? 0 : Math.min(100, (Math.log10(kg / 100) / Math.log10(5000)) * 100));
  return (
    <figure className="reach">
      <div className="chips"><button type="button" className={`chip ${stay ? "" : "on"}`} aria-pressed={!stay} onClick={() => setStay(false)}>Fly past</button><button type="button" className={`chip ${stay ? "on" : ""}`} aria-pressed={stay} onClick={() => setStay(true)}>Stay in orbit</button></div>
      <ul>{rows.map((r) => {
        const kg = r.id !== "orbit" && stay ? (r.stay_kg ?? 0) : r.kg;
        return <li key={r.id} className={kg <= 0 ? "none" : kg >= cargo ? "all" : ""} title={r.days > 1 ? `About ${span(r.days * 86400)} on the way` : undefined}><span>{r.name}</span><i><b style={{ width: `${wide(kg)}%` }} /></i><em>{kg >= 50 ? mass(kg) : "out of reach"}</em></li>;
      })}</ul>
      <figcaption>Largest cargo from Earth's ground, all stages used up. <Label kind="Calculated" /> A fair estimate; a launch works it out exactly.</figcaption>
    </figure>
  );
}
