/** Where the owner shapes things: blocks, cylinders, domes; add or cut; repeat; and every version kept. */

import { Bench } from "@cortexa/engine";
import { useQuery } from "@tanstack/react-query";
import { Copy, Download, GitBranch, Maximize, Plus, Redo2, Tag, Trash2, Undo2, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { attempt, beginPlacing, refresh } from "./actions";
import { type Design, type Feature, type Properties, type Recipe, type Repeat, type Version, get, patch, post, put, query, shape } from "./api";
import { mass, moment, num } from "./format";
import { game, useGame } from "./store";
import { Ask, Button, IconButton, Rename, Slider } from "./ui";

interface Detail { id: string; project_id: string | null; name: string; kind: string; origin: string; versions: Version[]; draft: { recipe: Recipe; base_version_id: string | null } | null; used: { installations?: { site: string }[]; [k: string]: unknown } }
interface Shapes { shapes: Record<string, Record<string, { label: string; default: number }>>; looks: string[] }
const TINT: Record<string, string> = { white: "#dfe2e4", grey: "#7c8087", dark: "#24272c", steel: "#a5adb6", gold: "#e9b252", copper: "#b56a43", orange: "#e8651f", red: "#b0231c", blue: "#24479c", green: "#33683b", glass: "#9ecbdc", solar: "#16204a", concrete: "#8b8881", regolith: "#6b645c", light: "#ffdf9f", yellow: "#e0b01c", black: "#101113", foil: "#d9a13f", silver: "#d5d7da", brushed: "#9b9da1", cladding: "#b9bec2", plates: "#8d9299", deck: "#4a4d50", grating: "#6e7174", tiles: "#1b1b1f", quilt: "#e2dfd8", rubber: "#17171a", rust: "#7c4427", hazard: "#e3c022", asphalt: "#3a3a3c", grass: "#5b7a2e", leaves: "#3b5f22" };
const NAMES: Record<string, string> = { box: "Block", cylinder: "Cylinder", cone: "Cone", sphere: "Ball", dome: "Dome", torus: "Ring", prism: "Prism", wedge: "Wedge", nose: "Rocket nose", bell: "Engine bell", dish: "Dish", truss: "Lattice tower", pipe: "Bent pipe", rail: "Railing", ring_rail: "Round railing", stairs: "Stairs", wheel: "Wheel" };

export function Workshop() {
  const id = useGame((s) => s.workshop);
  const { data, refetch } = useQuery({ queryKey: ["design", id], queryFn: () => get<Detail>(`/designs/${id}`), enabled: !!id, staleTime: 0 });
  if (!id || !data || data.id !== id) return null;
  return <Room key={id} d={data} reload={() => void refetch()} />;
}

function Room({ d, reload }: { d: Detail; reload: () => void }) {
  const last = d.versions[0] && d.versions.reduce((a, b) => (a.number > b.number ? a : b));
  const { data: kit } = useQuery({ queryKey: ["shapes"], queryFn: () => get<Shapes>("/shapes"), staleTime: Infinity });
  const [recipe, setRecipe] = useState<Recipe | null>(d.draft?.recipe ?? last?.recipe ?? null);
  const [dirty, setDirty] = useState(!!d.draft);
  const [past, setPast] = useState<Recipe[]>([]);
  const [future, setFuture] = useState<Recipe[]>([]);
  const [picked, setPicked] = useState<string | null>(recipe?.features[0]?.id ?? null);
  const [figures, setFigures] = useState<Properties | null>(last?.properties ?? null);
  const [problem, setProblem] = useState("");
  const [tab, setTab] = useState<"shape" | "figures" | "versions">("shape");
  const [saving, setSaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const canvas = useRef<HTMLCanvasElement>(null);
  const bench = useRef<Bench | null>(null);
  const turn = useRef(0);

  useEffect(() => {
    bench.current = new Bench(canvas.current!);
    return () => bench.current?.close();
  }, []);

  // show the shape a moment after each change
  useEffect(() => {
    const mine = ++turn.current;
    if (!recipe) {
      if (last) void fetch(`/api/versions/${last.id}/export/glb`).then((r) => r.arrayBuffer()).then((b) => bench.current?.show(b));
      return;
    }
    const wait = setTimeout(() => {
      setBusy(true);
      shape("/shape", { recipe }).then(async (r) => {
        if (mine !== turn.current) return;
        await bench.current?.show(r.model);
        setFigures(r.properties);
        setProblem("");
      }).catch((e: Error) => mine === turn.current && setProblem(e.message)).finally(() => mine === turn.current && setBusy(false));
    }, 180);
    return () => clearTimeout(wait);
  }, [recipe, last?.id]);

  useEffect(() => {
    if (!recipe || !dirty) return;
    const wait = setTimeout(() => void put(`/designs/${d.id}/draft`, { recipe, base_version_id: d.draft?.base_version_id ?? last?.id ?? null }).catch(() => {}), 700);
    return () => clearTimeout(wait);
  }, [recipe, dirty, d.id]);

  const change = useCallback((next: Recipe): void => {
    setRecipe((old) => {
      if (old) setPast((p) => [...p.slice(-60), old]);
      return next;
    });
    setFuture([]);
    setDirty(true);
  }, []);
  const undo = (): void => { const p = past.at(-1); if (p && recipe) { setPast(past.slice(0, -1)); setFuture([recipe, ...future]); setRecipe(p); setDirty(true); } };
  const redo = (): void => { const n = future[0]; if (n && recipe) { setFuture(future.slice(1)); setPast([...past, recipe]); setRecipe(n); setDirty(true); } };
  useEffect(() => {
    const k = (e: KeyboardEvent): void => {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "z") return;
      e.preventDefault();
      if (e.shiftKey) redo(); else undo();
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  });

  const close = async (): Promise<void> => {
    if (dirty && recipe) await put(`/designs/${d.id}/draft`, { recipe, base_version_id: d.draft?.base_version_id ?? last?.id ?? null }).catch(() => {});
    await refresh("designs");
    game().set({ workshop: null });
  };
  const save = (message: string): Promise<void> => attempt(async () => {
    await put(`/designs/${d.id}/draft`, { recipe, base_version_id: d.draft?.base_version_id ?? last?.id ?? null });
    const v = await post<Version>(`/designs/${d.id}/versions`, { message });
    setDirty(false);
    await refresh("designs", "structures", "chronicle");
    reload();
    game().say(`Saved as version ${v.number}.`, "good", { label: "Place it", run: () => { game().set({ workshop: null }); void beginPlacing({ name: d.name, versionId: v.id }); } });
  }) as Promise<void>;

  const part = recipe?.features.find((f) => f.id === picked) ?? null;
  const edit = (f: Partial<Feature>): void => { if (recipe && part) change({ ...recipe, features: recipe.features.map((x) => (x.id === part.id ? { ...x, ...f } : x)) }); };
  const add = (type: string): void => {
    if (!recipe || !kit) return;
    const id = `p${Date.now().toString(36)}`;
    const top = figures?.size_m[2] ?? 0;
    const f: Feature = { id, type, op: "add", size: Object.fromEntries(Object.entries(kit.shapes[type]!).map(([k, v]) => [k, v.default])), at: [0, 0, Number(top.toFixed(2))], turn: [0, 0, 0], look: "white", repeat: null };
    change({ ...recipe, features: [...recipe.features, f] });
    setPicked(id);
  };
  const drop = (id: string): void => { if (recipe && recipe.features.length > 1) { change({ ...recipe, features: recipe.features.filter((f) => f.id !== id) }); setPicked(recipe.features.find((f) => f.id !== id)?.id ?? null); } };

  return (
    <div className="workshop" role="dialog" aria-label={`Workshop: ${d.name}`}>
      <header>
        <Rename value={d.name} onSave={(name) => void attempt(async () => { await patch(`/designs/${d.id}`, { name }); reload(); await refresh("designs"); })} />
        <span className="muted">{last ? `Version ${last.number}${dirty ? ", changed since" : ""}` : "Not saved yet"}</span>
        <IconButton label="Undo" disabled={!past.length} onClick={undo}><Undo2 size={17} /></IconButton>
        <IconButton label="Redo" disabled={!future.length} onClick={redo}><Redo2 size={17} /></IconButton>
        <span className="gap" />
        {last ? <Button onClick={() => { void close(); void beginPlacing({ name: d.name, versionId: last.id }); }}>Place version {last.number}</Button> : null}
        {recipe ? <Button kind="main" disabled={!dirty || !!problem} onClick={() => setSaving(true)}>Save a version</Button> : null}
        <IconButton label="Close the workshop" onClick={() => void close()}><X size={18} /></IconButton>
      </header>
      <aside className="parts">
        <div className="tabs" role="tablist">{(["shape", "figures", "versions"] as const).map((t) => <button type="button" role="tab" key={t} aria-selected={tab === t} onClick={() => setTab(t)}>{{ shape: "Shape", figures: "Figures", versions: "Versions" }[t]}</button>)}</div>
        {tab === "shape" && recipe && kit ? (
          <>
            {Object.entries(recipe.parameters).map(([k, p]) => <Slider key={k} label={p.label} unit={p.unit} value={p.value} min={p.min} max={p.max} step={p.step} onChange={(v) => change({ ...recipe, parameters: { ...recipe.parameters, [k]: { ...p, value: v } } })} />)}
            <h3>Parts</h3>
            <ol className="partlist">{recipe.features.map((f) => (
              <li key={f.id} className={f.id === picked ? "on" : ""}><button type="button" onClick={() => setPicked(f.id)}><i style={{ background: TINT[f.look] }} />{f.op === "cut" ? "Cut: " : ""}{NAMES[f.type] ?? f.type}{f.repeat ? <small>repeated</small> : null}</button></li>
            ))}</ol>
            <div className="chips add">{Object.keys(kit.shapes).map((s) => <button type="button" className="chip" key={s} onClick={() => add(s)}><Plus size={13} />{NAMES[s]}</button>)}</div>
          </>
        ) : null}
        {tab === "shape" && !recipe ? <p className="hint">This came from a file. It can be placed and its figures changed, but its shape cannot be edited here.</p> : null}
        {tab === "figures" ? <Figures recipe={recipe} change={change} p={figures} last={last} reload={reload} /> : null}
        {tab === "versions" ? <Versions d={d} reload={reload} onRestore={(r) => { setRecipe(r); setDirty(true); setTab("shape"); }} /> : null}
      </aside>
      <div className="bench">
        <canvas ref={canvas} />
        {busy ? <span className="spin" /> : null}
        {problem ? <p className="problem">{problem}</p> : null}
        <p className="size">{figures ? `${figures.size_m.map((v) => num(v, 1)).join(" × ")} m · ${mass(figures.facts?.mass_kg ?? 0)}` : ""}</p>
        <IconButton label="See all of it" onClick={() => bench.current?.frame()}><Maximize size={16} /></IconButton>
      </div>
      {tab === "shape" && recipe && part && kit ? (
        <aside className="part">
          <header><h3>{NAMES[part.type]}</h3>
            <IconButton label="Copy this part" onClick={() => { const c = { ...structuredClone(part), id: `p${Date.now().toString(36)}` }; change({ ...recipe, features: [...recipe.features, c] }); setPicked(c.id); }}><Copy size={15} /></IconButton>
            <IconButton label="Remove this part" disabled={recipe.features.length < 2} onClick={() => drop(part.id)}><Trash2 size={15} /></IconButton></header>
          <div className="seg"><button type="button" aria-pressed={part.op === "add"} onClick={() => edit({ op: "add" })}>Add</button><button type="button" aria-pressed={part.op === "cut"} disabled={recipe.features[0]!.id === part.id} onClick={() => edit({ op: "cut" })}>Cut away</button></div>
          {Object.entries(kit.shapes[part.type] ?? {}).map(([k, s]) => <Field key={k} label={s.label} unit={k === "sides" ? "" : "m"} value={part.size[k] ?? s.default} onChange={(v) => edit({ size: { ...part.size, [k]: v } })} />)}
          <h4>Where</h4>
          <Triple names={["East", "North", "Up"]} unit="m" value={part.at} onChange={(at) => edit({ at })} />
          <h4>Turned</h4>
          <Triple names={["Roll", "Pitch", "Yaw"]} unit="°" value={part.turn} onChange={(turn_) => edit({ turn: turn_ })} />
          <h4>Look</h4>
          <div className="looks">{kit.looks.map((l) => <button type="button" key={l} title={l} aria-label={l} aria-pressed={part.look === l} style={{ background: TINT[l] }} onClick={() => edit({ look: l })} />)}</div>
          <h4>Repeat</h4>
          <Repeats value={part.repeat} onChange={(repeat) => edit({ repeat })} />
          <p className="muted">A size can also be a sum, such as height/2 + 1.</p>
        </aside>
      ) : null}
      {saving ? <Ask title="Save a version" note="What changed? A few words help you find it again." start={last ? "" : "First version"} action="Save" onClose={() => setSaving(false)} onDone={save} /> : null}
    </div>
  );
}

function Field({ label, unit, value, onChange }: { label: string; unit: string; value: number | string; onChange: (v: number | string) => void }) {
  const [text, setText] = useState(String(value));
  useEffect(() => setText(String(value)), [value]);
  const done = (t: string): void => {
    const n = Number(t);
    if (t.trim() === "") setText(String(value));
    else if (t !== String(value)) onChange(Number.isFinite(n) ? n : t.trim());
  };
  return (
    <label className="num"><span>{label}</span>
      <input value={text} inputMode="decimal" onChange={(e) => setText(e.target.value)} onBlur={(e) => done(e.target.value)} onKeyDown={(e) => {
        if (e.key === "Enter") done(e.currentTarget.value);
        if (typeof value === "number" && (e.key === "ArrowUp" || e.key === "ArrowDown")) { e.preventDefault(); onChange(Number((value + (e.key === "ArrowUp" ? 1 : -1) * (e.shiftKey ? 5 : 0.5)).toFixed(3))); }
      }} /><small>{unit}</small></label>
  );
}

const Triple = ({ names, unit, value, onChange }: { names: [string, string, string]; unit: string; value: (number | string)[]; onChange: (v: (number | string)[]) => void }) => (
  <div className="triple">{names.map((n, i) => <Field key={n} label={n} unit={unit} value={value[i] ?? 0} onChange={(v) => onChange(value.map((x, j) => (i === j ? v : x)))} />)}</div>
);

function Repeats({ value, onChange }: { value: Repeat | null; onChange: (r: Repeat | null) => void }) {
  const kinds = { none: "Once", row: "In a row", ring: "In a ring", grid: "In a grid" };
  return (
    <>
      <div className="seg">{Object.entries(kinds).map(([k, n]) => <button type="button" key={k} aria-pressed={(value?.kind ?? "none") === k} onClick={() => onChange(k === "none" ? null : k === "ring" ? { kind: "ring", count: 6, angle: 360 } : k === "row" ? { kind: "row", count: 3, step: [5, 0, 0] } : { kind: "grid", count: 3, step: [5, 0, 0], count2: 3, step2: [0, 5, 0] })}>{n}</button>)}</div>
      {value ? <Field label="How many" unit="" value={value.count} onChange={(count) => onChange({ ...value, count })} /> : null}
      {value?.kind === "ring" ? <Field label="Over" unit="°" value={value.angle ?? 360} onChange={(angle) => onChange({ ...value, angle })} /> : null}
      {value?.step ? <Triple names={["East", "North", "Up"]} unit="m" value={value.step} onChange={(step) => onChange({ ...value, step })} /> : null}
      {value?.kind === "grid" ? <><Field label="Rows" unit="" value={value.count2 ?? 3} onChange={(count2) => onChange({ ...value, count2 })} /><Triple names={["East", "North", "Up"]} unit="m" value={value.step2 ?? [0, 5, 0]} onChange={(step2) => onChange({ ...value, step2 })} /></> : null}
    </>
  );
}

const STAGE = { dry_kg: ["Empty mass", "kg", 3000], propellant_kg: ["Propellant", "kg", 40000], thrust_vac_n: ["Thrust in space", "N", 900000], isp_vac_s: ["Efficiency", "s", 320] } as const;

function Figures({ recipe, change, p, last, reload }: { recipe: Recipe | null; change: (r: Recipe) => void; p: Properties | null; last?: Version; reload: () => void }) {
  const facts = (recipe?.facts ?? last?.properties.facts ?? {}) as Record<string, any>;
  const set = (f: Record<string, unknown>): void => {
    if (recipe) change({ ...recipe, facts: { ...facts, ...f } });
    else if (last) void attempt(async () => { await post(`/versions/${last.id}/facts`, { facts: f }); reload(); await refresh("designs"); });
  };
  const stages = (facts.stages ?? []) as Record<string, number | string>[];
  return (
    <>
      <p className="muted">What it weighs and can do. Leave the mass empty and it is estimated from its size.</p>
      <Field label="Mass" unit="kg" value={facts.mass_kg ?? ""} onChange={(v) => set({ mass_kg: v || null, mass_from: recipe ? "'entered by you" : "entered by you" })} />
      <Field label="Room for" unit="people" value={facts.people ?? ""} onChange={(v) => set({ people: v || null })} />
      <Field label="Steepest ground" unit="°" value={facts.max_slope_deg ?? ""} onChange={(v) => set({ max_slope_deg: v || null })} />
      <h3>Engines</h3>
      {stages.length ? <>
        <Field label="Cargo it can take" unit="kg" value={facts.payload_kg ?? 0} onChange={(v) => set({ payload_kg: v })} />
        <Field label="Width against the air" unit="m" value={facts.diameter_m ?? 3} onChange={(v) => set({ diameter_m: v })} />
        {stages.map((s, i) => (
          <fieldset key={i}><legend>Stage {i + 1}<IconButton label={`Remove stage ${i + 1}`} onClick={() => set({ stages: stages.filter((_, j) => j !== i) })}><Trash2 size={13} /></IconButton></legend>
            {Object.entries(STAGE).map(([k, [n, u]]) => <Field key={k} label={n} unit={u} value={s[k] ?? 0} onChange={(v) => set({ stages: stages.map((x, j) => (j === i ? { ...x, [k]: v } : x)) })} />)}
          </fieldset>
        ))}
      </> : <p className="muted">None. With at least one stage it can be launched.</p>}
      <Button small onClick={() => set({ stages: [...stages, Object.fromEntries(Object.entries(STAGE).map(([k, v]) => [k, v[2]]))], payload_kg: facts.payload_kg ?? 1000, diameter_m: facts.diameter_m ?? Number((p?.size_m[0] ?? 3).toFixed(1)) })}><Plus size={14} />Add a stage</Button>
    </>
  );
}

interface Diff { key: string; a: unknown; b: unknown }

function Versions({ d, reload, onRestore }: { d: Detail; reload: () => void; onRestore: (r: Recipe) => void }) {
  const list = [...d.versions].sort((a, b) => b.number - a.number);
  const [pair, setPair] = useState<string[]>([]);
  const [tagging, setTagging] = useState<string | null>(null);
  const [copying, setCopying] = useState<Detail["versions"][number] | null>(null);
  const { data: diff } = useQuery({ queryKey: ["diff", pair], queryFn: () => get<{ sizes?: Diff[]; recipe?: Diff[]; properties?: Diff[]; [k: string]: unknown }>(`/versions/compare?${query({ a: pair[0], b: pair[1] })}`), enabled: pair.length === 2 });
  const rows = diff ? Object.values(diff).filter(Array.isArray).flat() as Diff[] : [];
  const show = (v: unknown): string => (v === null || v === undefined ? "–" : typeof v === "number" ? num(v, 3) : String(v));
  return (
    <>
      {!list.length ? <p className="hint">Nothing saved yet. Every version you save is kept for good.</p> : null}
      {list.map((v) => (
        <article className="version" key={v.id}>
          <label><input type="checkbox" checked={pair.includes(v.id)} onChange={(e) => setPair(e.target.checked ? [...pair, v.id].slice(-2) : pair.filter((x) => x !== v.id))} aria-label={`Compare version ${v.number}`} /><b>Version {v.number}</b></label>
          <p>{v.message}</p><small>{moment(v.created_at)}</small>
          {v.labels?.length ? <span className="chips">{v.labels.map((l) => <i className="chip still" key={l}>{l}</i>)}</span> : null}
          <div className="mini">
            {v.recipe ? <Button small kind="quiet" onClick={() => void attempt(async () => { const r = await post<{ recipe: Recipe }>(`/versions/${v.id}/restore`); onRestore(r.recipe ?? v.recipe!); reload(); game().say(`Version ${v.number} is open again. Save it to keep it as a new version.`); })}>Go back to this</Button> : null}
            {v.recipe ? <Button small kind="quiet" onClick={() => setCopying(v)}><GitBranch size={13} />New design from this</Button> : null}
            <Button small kind="quiet" onClick={() => setTagging(v.id)}><Tag size={13} />Label</Button>
            {(["step", "glb", "stl"] as const).map((k) => <a key={k} className="btn btn-quiet btn-small" href={`/api/versions/${v.id}/export/${k}`} download><Download size={13} />{k.toUpperCase()}</a>)}
          </div>
        </article>
      ))}
      {pair.length === 1 ? <p className="muted">Tick another version to see what changed.</p> : null}
      {pair.length === 2 && diff ? <table className="diff"><tbody>{rows.slice(0, 40).map((r, i) => <tr key={i}><th>{r.key.replace(/[._]/g, " ")}</th><td>{show(r.a)}</td><td>{show(r.b)}</td></tr>)}{!rows.length ? <tr><td>They are the same.</td></tr> : null}</tbody></table> : null}
      {copying ? <Ask title="A separate design" note={`It starts as version ${copying.number} of ${d.name} and goes its own way. The original stays as it is.`} start={`${d.name} B`} action="Open it" onClose={() => setCopying(null)} onDone={async (name) => {
        const a = await attempt(() => post<Design>("/designs", { project_id: d.project_id, name, start: `version:${copying.id}`, sizes: {} }));
        if (a) { await refresh("designs"); game().set({ workshop: a.id }); }
      }} /> : null}
      {tagging ? <Ask title="Label this version" action="Add" onClose={() => setTagging(null)} onDone={async (label) => { await attempt(() => post(`/versions/${tagging}/labels`, { label })); reload(); }} /> : null}
    </>
  );
}
