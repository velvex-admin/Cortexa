/** The proving ground: the owner's inventions, from the first idea through tests and reviews in the order of real programmes. */

import { useQuery } from "@tanstack/react-query";
import { Check, ChevronRight, CircleDashed, Lightbulb, Lock, Plus, TriangleAlert, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { attempt, refresh, showEntry, visit } from "./actions";
import { get, post, put, query } from "./api";
import { Chart, ticks } from "./charts";
import { HowSure } from "./Evidence";
import { InventionMind } from "./Mind";
import { SearchPage } from "./Search";
import { hour, moment, num } from "./format";
import { game, useGame } from "./store";
import { build } from "./Unknown";
import { Button, Dialog, Empty, IconButton, Rename } from "./ui";
import { useIndustry } from "./worlds";

export type Value = number | string | null | undefined;
export type Values = Record<string, Value>;
export interface Origin { basis: string; source: string; entry?: string }
interface Option { id: string; name: string; about: string; part: string }
export interface Field { id: string; group: string; name: string; unit: string; low: number | null; high: number | null; options: Option[]; start: Value; basis: string; source: string; about: string; only: [string, string[]] | null; optional: boolean }
export interface Kind { id: string; name: string; article: string; about: string; models: { id: string; name: string }[]; limits: string[]; trust: Trusted[]; groups: { id: string; name: string; about: string }[]; fields: Field[] }
export interface Trusted { id: string; subject: string; name: string; real: number; calculated: number; allowed: number; unit: string; source: string; note: string; agrees: boolean }
interface About { kinds: Kind[]; steps: { level: number; id: string; name: string; about: string; real: string }[] }
interface VersionBrief { id: string; number: number; message: string; created_at: string; level: number; next: string | null }
interface Brief { id: string; kind: string; kind_name: string; name: string; purpose: string; state: "active" | "archived"; versions: VersionBrief[] }
interface Part { field: string; name: string; entry: string | null; entry_name: string | null; trl: number | null }
interface Full extends Brief { draft: { values: Values; origins: Record<string, Origin>; model: string }; missing: string[]; parts: Part[]; unsaved: boolean }
export interface Check_ { id: string; name: string; passes: boolean | null; text: string; margin: number | null; hours: number | null }
export interface Drawn { title: string; unit: string; free?: boolean; courses: { name: string; y: number[] }[] }
// records of version 2.0 to 2.2 hold the two charts of a suit by name
interface Series { hours: number[]; charts?: Drawn[]; heat?: Omit<Drawn, "title">; outside?: Omit<Drawn, "title"> }
interface Case { name: string; note: string; outcome: string; summary: string; hours: number; checks: Check_[]; conditions: Record<string, number[] | number>; series?: Series; figures: Record<string, number> }
interface Tried { outcome: string; summary: string; cases: Case[]; left_out?: string[] }
interface Item { id: string; kind: "test" | "review"; level: number | null; name: string; about: string; done: boolean; why: string; runs: boolean; last: { id: string; verdict: string; summary: string; at: string; answer?: string } | null }
interface VersionFull { id: string; number: number; name: string; purpose: string; choices: { values: Values; origins: Record<string, Origin> }; standing: { level: number; next: string | null; weakest: number | null; parts: Part[]; items: Item[] }; evidence: { id: string; kind: string }[] }
interface Evidence { id: string; title: string; verdict: string; created_at: string; assessment: { summary: string; assumptions: string[]; limits: string[] }; metrics: { cases?: Case[]; points?: { state: "met" | "action" | "open"; text: string }[]; answer?: string }; setup: { facility?: string | null } }
interface Facility { id: string; name: string; able: boolean; bars: string[]; lacks: string[] }
interface Beside { place: string; conditions: Case["conditions"]; rows: (Case & { id: string; own: boolean; said: string[]; left: string[] })[] }

const useAbout = () => useQuery({ queryKey: ["proving"], queryFn: () => get<About>("/proving"), staleTime: Infinity });
const SHOWN = { holds: "Holds", fails: "Does not hold", no_answer: "No answer" } as Record<string, string>;

// -- the list beside the rail -------------------------------------------------------------------------------------------------

export function Inventions() {
  const project = useGame((s) => s.project);
  const { data: about } = useAbout();
  const { data: list } = useQuery({ queryKey: ["inventions", project], queryFn: () => get<Brief[]>(`/proving/inventions?${query({ project_id: project })}`), enabled: !!project });
  const [making, setMaking] = useState(false);
  const [old, setOld] = useState(false);
  const rows = (list ?? []).filter((i) => old || i.state === "active");
  return (
    <>
      <h2>Proving ground</h2>
      <p className="muted">Your inventions go through the tests and reviews of real programmes, in their real order. No step can be skipped.</p>
      <div className="actions"><Button kind="main" onClick={() => setMaking(true)}><Plus size={15} />New invention</Button></div>
      {!list ? <span className="spin" /> : rows.length ? (
        <div className="list">{rows.map((i) => {
          const v = i.versions[0];
          return <button type="button" className="mission" key={i.id} onClick={() => game().set({ proving: i.id })}><b>{i.name}</b><small>{i.kind_name}{v ? ` · version ${v.number}` : " · no version saved"}</small><Steps level={v?.level ?? 0} /></button>;
        })}</div>
      ) : <Empty title="No invention yet"><p>Begin with a suit, a rover, a habitat, a power station, an oxygen plant or a relay satellite. You may start from a real one and change it.</p></Empty>}
      {list?.some((i) => i.state === "archived") ? <label className="switch"><input type="checkbox" checked={old} onChange={(e) => setOld(e.target.checked)} /><span>Show those put away</span></label> : null}
      {making && about && project ? <Beginning about={about} project={project} onClose={() => setMaking(false)} /> : null}
    </>
  );
}

function Steps({ level }: { level: number }) {
  return <span className="steps" title={`Readiness ${level} of 9, in Cortexa`}>{Array.from({ length: 9 }, (_, i) => <i key={i} className={i < level ? "on" : ""} />)}<em>Readiness {level} in Cortexa</em></span>;
}

function Beginning({ about, project, onClose }: { about: About; project: string; onClose: () => void }) {
  const [which, setWhich] = useState(about.kinds[0]!.id);
  const kind = about.kinds.find((k) => k.id === which)!;
  const [name, setName] = useState("");
  const [purpose, setPurpose] = useState("");
  const [model, setModel] = useState("");
  const [busy, setBusy] = useState(false);
  const go = async (): Promise<void> => {
    setBusy(true);
    const made = await attempt(() => post<Full>("/proving/inventions", { project_id: project, kind: kind.id, name, purpose, model }));
    setBusy(false);
    if (!made) return;
    await refresh("inventions", "chronicle");
    game().set({ proving: made.id });
    onClose();
  };
  return (
    <Dialog title="New invention" onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" busy={busy} disabled={!name.trim()} onClick={() => void go()}>Begin</Button></>}>
      <label className="field">Kind<select aria-label="Kind" value={which} onChange={(e) => { setWhich(e.target.value); setModel(""); }}>{about.kinds.map((k) => <option key={k.id} value={k.id}>{k.name}</option>)}</select></label>
      <p className="muted">{kind.about}</p>
      <label className="field">Name<input autoFocus value={name} maxLength={80} onChange={(e) => setName(e.target.value)} /></label>
      <label className="field">What is it for, and what is new about it?<textarea rows={4} value={purpose} onChange={(e) => setPurpose(e.target.value)} /></label>
      {kind.models.length ? <label className="field">Begin from<select value={model} onChange={(e) => setModel(e.target.value)}><option value="">Usual values, each with its source</option>{kind.models.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select></label> : <p className="muted">It begins with usual values, each with its source. No real one is published well enough to begin from.</p>}
    </Dialog>
  );
}

// -- one invention ------------------------------------------------------------------------------------------------------------------

export function Proving() {
  const id = useGame((s) => s.proving);
  const { data: about } = useAbout();
  const { data, error } = useQuery({ queryKey: ["invention", id], queryFn: () => get<Full>(`/proving/inventions/${id}`), enabled: !!id, staleTime: 0 });
  if (!id) return null;
  if (error) return <div className="workshop proving"><header><p className="note bad">{error.message}</p><span className="gap" /><IconButton label="Close" onClick={() => game().set({ proving: null })}><X size={19} /></IconButton></header></div>;
  return about && data?.id === id ? <Yard key={id} about={about} first={data} /> : <div className="workshop proving"><span className="spin" /></div>;
}

type Tab = "design" | "path" | "sure" | "mind" | "search" | "beside" | "trust";

function Yard({ about, first }: { about: About; first: Full }) {
  const [inv, setInv] = useState(first);
  const [tab, setTab] = useState<Tab>("design");
  const [version, setVersion] = useState<string | null>(first.versions[0]?.id ?? null);
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const kind = about.kinds.find((k) => k.id === inv.kind)!;
  const close = (): void => { game().set({ proving: null }); void refresh("inventions", "chronicle"); };
  const change = async (what: { name?: string; purpose?: string; state?: string }): Promise<void> => {
    const r = await attempt(() => put<Full>(`/proving/inventions/${inv.id}`, what));
    if (r) setInv(r);
  };
  const unsent = useRef<() => Promise<void>>(async () => {}); // the last value typed, which waits a moment before it is sent
  const save = async (): Promise<void> => {
    setSaving(true);
    const r = await attempt(async () => {
      await unsent.current();
      return post<Full>(`/proving/inventions/${inv.id}/versions`, { message });
    });
    setSaving(false);
    if (!r) return;
    setInv(r);
    setVersion(r.versions[0]!.id);
    setMessage("");
    setTab("path");
    game().say(`Version ${r.versions[0]!.number} saved. It can never be changed again.`, "good");
  };
  const shown = inv.versions.find((v) => v.id === version);
  return (
    <div className="workshop proving">
      <header>
        <Lightbulb size={20} />
        <Rename value={inv.name} onSave={(name) => void change({ name })} />
        <Steps level={shown?.level ?? 0} />
        <nav className="tabs" role="tablist">
          {([["design", "Design"], ["path", "Tests and reviews"], ["sure", "How sure"], ["mind", "Second mind"], ["search", "Search"], ["beside", "Beside the real ones"], ["trust", "Published cases"]] as [Tab, string][]).filter(([t]) => t !== "beside" || kind.models.length).map(([t, n]) => <button type="button" role="tab" key={t} aria-selected={tab === t} onClick={() => setTab(t)}>{n}</button>)}
        </nav>
        <span className="gap" />
        {tab === "path" || tab === "beside" || tab === "sure" || tab === "search" || tab === "mind" ? (inv.versions.length ? <select aria-label="Version" value={version ?? ""} onChange={(e) => setVersion(e.target.value)}>{inv.versions.map((v) => <option key={v.id} value={v.id}>Version {v.number}{v.message ? `: ${v.message}` : ""}</option>)}</select> : null) : null}
        {tab === "design" ? <><input value={message} maxLength={200} placeholder="What is new in this version?" aria-label="Remark for the version" onChange={(e) => setMessage(e.target.value)} /><Button kind="main" busy={saving} disabled={!inv.unsaved} title={inv.unsaved ? "" : "Nothing has changed since the last version"} onClick={() => void save()}>Save version {(inv.versions[0]?.number ?? 0) + 1}</Button></> : null}
        {tab === "path" && version ? <Button title="Build this version and see how it fares in the world as it is" onClick={() => void build(version)}>Build it</Button> : null}
        <IconButton label="Close the proving ground" onClick={close}><X size={19} /></IconButton>
      </header>
      {tab === "design" ? <Design kind={kind} inv={inv} onInv={setInv} unsent={unsent} onPurpose={(purpose) => void change({ purpose })} onState={(state) => void change({ state }).then(() => state === "archived" && close())} />
        : tab === "trust" ? <Trust kind={kind} />
        : !version ? <div className="alone"><Empty title="No version yet"><p>Tests and reviews belong to a saved version, so that nobody can change the design under its evidence. Save the first version under Design.</p><Button kind="main" onClick={() => setTab("design")}>Back to the design</Button></Empty></div>
        : tab === "sure" ? <Sure key={version} version={version} />
        : tab === "mind" ? <InventionMind key={version} version={version} unsaved={inv.unsaved} onTaken={(i) => { setInv(i as Full); setMessage("Proposed by the second mind"); setTab("design"); }} />
        : tab === "search" ? <SearchPage key={version} kind={kind} version={version} unsaved={inv.unsaved} onTaken={(i) => { setInv(i as Full); setMessage("Found by the search"); setTab("design"); }} />
        : tab === "path" ? <Path key={version} version={version} onChange={() => void get<Full>(`/proving/inventions/${inv.id}`).then(setInv)} onDesign={() => setTab("design")} />
        : <BesideReal key={version} version={version} suit={kind.id === "suit"} />}
    </div>
  );
}

// -- the design, and what it means at once ----------------------------------------------------------------------------------------------

const LETTER: Record<string, string> = { published: "P", measured: "M", estimate: "E", entered: "Y" };
const MEANS: Record<string, string> = { published: "Published", measured: "Measured", estimate: "Estimate", entered: "Entered by you" };

export function Source({ o }: { o?: Origin }) {
  if (!o) return <span />;
  const why = o.basis === "entered" ? (o.source && o.source !== "You" ? `${o.source}.` : `${MEANS.entered}.`) : `${MEANS[o.basis] ?? o.basis}: ${o.source}`;
  return <span className={`basis basis-${o.basis}`} title={why} aria-label={why}>{LETTER[o.basis] ?? "?"}</span>;
}

function Design({ kind, inv, onInv, onPurpose, onState, unsent }: { kind: Kind; inv: Full; onInv: (i: Full) => void; unsent: { current: () => Promise<void> }; onPurpose: (t: string) => void; onState: (s: string) => void }) {
  const [values, setValues] = useState<Values>(inv.draft.values);
  const [group, setGroup] = useState(kind.groups[0]!.id);
  const [which, setWhich] = useState<"today" | "worst">("today");
  const [tried, setTried] = useState<Tried | null>(null);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(true);
  const [purpose, setPurpose] = useState(inv.purpose);
  const turn = useRef(0);
  const sent = useRef("");
  const work = useCallback(async (v: Values, w: "today" | "worst"): Promise<void> => {
    const mine = ++turn.current;
    setBusy(true);
    try {
      const plain = JSON.stringify(v);
      if (sent.current && sent.current !== plain) onInv(await put<Full>(`/proving/inventions/${inv.id}`, { values: v }));
      sent.current = plain;
      const r = await post<Tried>("/proving/try", { kind: kind.id, values: v, case: w });
      if (mine === turn.current) { setTried(r); setProblem(""); }
    } catch (e) {
      if (mine === turn.current) setProblem(e instanceof Error ? e.message : String(e));
    }
    if (mine === turn.current) setBusy(false);
  }, [inv.id]);
  useEffect(() => {
    const t = setTimeout(() => void work(values, which), tried ? 450 : 0);
    return () => clearTimeout(t);
  }, [values, which]);
  const sending = useRef<Promise<unknown>>(Promise.resolve());
  unsent.current = async () => {
    const plain = JSON.stringify(values);
    await sending.current;
    if ((sent.current || JSON.stringify(inv.draft.values)) === plain) return;
    sent.current = plain;
    onInv(await (sending.current = put<Full>(`/proving/inventions/${inv.id}`, { values })) as Full);
  };
  useEffect(() => () => { const last = unsent.current; unsent.current = async () => {}; void last().catch(() => {}); }, []);
  const set = (id: string, v: Value): void => setValues((o) => ({ ...o, [id]: v }));
  const visible = kind.fields.filter((f) => !f.only || f.only[1].includes(String(values[f.only[0]])));
  const empty = new Set(visible.filter((f) => !f.optional && (values[f.id] === undefined || values[f.id] === null || values[f.id] === "")).map((f) => f.id));
  const now = kind.groups.find((g) => g.id === group)!;
  return (
    <>
      <nav className="parts groups" aria-label="Parts of the invention">
        <label className="field">What it is for<textarea rows={4} value={purpose} onChange={(e) => setPurpose(e.target.value)} onBlur={() => purpose !== inv.purpose && onPurpose(purpose)} /></label>
        {kind.groups.map((g) => {
          const lacks = visible.filter((f) => f.group === g.id && empty.has(f.id)).length;
          return <button type="button" className="link" key={g.id} aria-current={g.id === group} onClick={() => setGroup(g.id)}>{g.name}{lacks ? <small className="warn">{lacks} empty</small> : null}<ChevronRight size={14} /></button>;
        })}
        <p className="legend"><Source o={{ basis: "published", source: "" }} />Published <Source o={{ basis: "measured", source: "" }} />Measured <Source o={{ basis: "estimate", source: "" }} />Estimate <Source o={{ basis: "entered", source: "" }} />Entered by you</p>
        <Button small kind="quiet" onClick={() => onState(inv.state === "active" ? "archived" : "active")}>{inv.state === "active" ? "Put this invention away" : "Take it up again"}</Button>
      </nav>
      <section className="form" aria-label={now.name}>
        <h2>{now.name}</h2>
        <p className="muted">{now.about}</p>
        {group === "aim" ? <PlaceField values={values} onPick={(x) => setValues((o) => ({ ...o, ...x }))} origin={inv.draft.origins.lat} /> : null}
        {visible.filter((f) => f.group === group && !["place", "lat", "lon", "body"].includes(f.id)).map((f) => <FieldRow key={f.id} f={f} value={values[f.id]} origin={inv.draft.origins[f.id]} empty={empty.has(f.id)} onChange={(v) => set(f.id, v)} />)}
      </section>
      <aside className="part answer" aria-label="What this means" aria-busy={busy}>
        <div className="seg"><button type="button" aria-pressed={which === "today"} onClick={() => setWhich("today")}>Planned day</button><button type="button" aria-pressed={which === "worst"} onClick={() => setWhich("worst")}>Worst cases</button></div>
        <p className="muted">Calculated at once for {String(values.place ?? "the place")}. This is a trial and is not recorded; only the tests of a saved version count.</p>
        {problem ? <p className="note bad">{problem}</p> : null}
        {tried && !problem ? <Answer r={tried} /> : !problem ? <span className="spin" /> : null}
      </aside>
    </>
  );
}

export function FieldRow({ f, value, origin, empty, onChange }: { f: Field; value: Value; origin?: Origin; empty: boolean; onChange: (v: Value) => void }) {
  const [text, setText] = useState(value === undefined || value === null ? "" : String(value));
  useEffect(() => { if (Number(text) !== value) setText(value === undefined || value === null ? "" : String(value)); }, [value]);
  const chosen = f.options.find((o) => o.id === value);
  const n = Number(text);
  const wrong = text !== "" && !f.options.length && (Number.isNaN(n) || (f.low !== null && n < f.low) || (f.high !== null && n > f.high));
  return (
    <div className={`prow ${empty ? "empty-one" : ""}`}>
      <label htmlFor={`f-${f.id}`}>{f.name}</label>
      {f.options.length ? <select id={`f-${f.id}`} value={String(value ?? "")} onChange={(e) => onChange(e.target.value)}>{f.options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select>
        : <span className="amount"><input id={`f-${f.id}`} inputMode="decimal" value={text} placeholder={f.optional ? "" : "not given"} aria-invalid={wrong} onChange={(e) => { const t = e.target.value.replace(",", "."); setText(t); const v = Number(t); if (t.trim() === "") onChange(null); else if (!Number.isNaN(v) && (f.low === null || v >= f.low) && (f.high === null || v <= f.high)) onChange(v); }} /><small>{f.unit}</small></span>}
      <Source o={value === undefined || value === null || value === "" ? undefined : origin} />
      {wrong ? <small className="bad">Between {num(f.low ?? 0, 2)} and {num(f.high ?? 0, 2)} {f.unit}</small> : null}
      {chosen?.about || f.about ? <small>{chosen?.about || f.about}{chosen?.part ? <> <button type="button" className="inline" onClick={() => { game().set({ proving: null, mode: "industry", open: true }); showEntry(chosen.part); }}>In the register</button></> : null}</small> : null}
      {origin && origin.basis !== "entered" && value !== undefined ? <small className="from">{MEANS[origin.basis]}: {origin.source}</small> : null}
    </div>
  );
}

/** The place where the invention must work: one of the register, or the one in view. */
export function PlaceField({ values, onPick, origin }: { values: Values; onPick: (v: Values) => void; origin?: Origin }) {
  const { data } = useIndustry();
  const status = useGame((s) => s.status);
  const places = useMemo(() => (data?.entries ?? []).filter((e) => (e.body === "mars" || e.body === "moon") && e.lat !== undefined && e.type !== "impact").sort((a, b) => a.name.localeCompare(b.name)), [data]);
  const same = places.find((p) => p.body === values.body && Math.abs(p.lat! - Number(values.lat)) < 0.01 && Math.abs(p.lon! - Number(values.lon)) < 0.01);
  const pose = game().engine?.view.pose;
  const usable = pose && (pose.body === "mars" || pose.body === "moon");
  const round = (x: number): number => Math.round(x * 1e4) / 1e4;
  return (
    <div className="prow">
      <label htmlFor="f-place">Place</label>
      <select id="f-place" value={same?.id ?? ""} onChange={(e) => { const p = places.find((x) => x.id === e.target.value); if (p) onPick({ body: p.body, place: p.name, lat: round(p.lat!), lon: round(p.lon!) }); }}>
        {same ? null : <option value="">{String(values.place ?? "Chosen by hand")}</option>}
        {["mars", "moon"].map((b) => <optgroup key={b} label={b === "mars" ? "Mars" : "The Moon"}>{places.filter((p) => p.body === b).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>)}
      </select>
      <Source o={origin} />
      <small>{values.body === "mars" ? "Mars" : "The Moon"}, {num(Math.abs(Number(values.lat)), 2)}° {Number(values.lat) < 0 ? "south" : "north"}, {num(Math.abs(Number(values.lon)), 2)}° {Number(values.lon) < 0 ? "west" : "east"}. <button type="button" className="inline" onClick={() => { visit(String(values.body), Number(values.lat), Number(values.lon), 4000, 55); game().set({ proving: null }); }}>Go there</button>
        {usable && status ? <> · <button type="button" className="inline" onClick={() => onPick({ body: pose.body, place: "Place in view", lat: round(pose.lat), lon: round(((pose.lon + 540) % 360) - 180) })}>Use the place in view</button></> : null}</small>
    </div>
  );
}

// -- answers ------------------------------------------------------------------------------------------------------------------------------

function Answer({ r }: { r: Tried }) {
  const [at, setAt] = useState(0);
  const c = r.cases[Math.min(at, r.cases.length - 1)];
  useEffect(() => { const bad = r.cases.findIndex((x) => x.outcome !== "within_limits"); setAt(Math.max(0, bad)); }, [r]);
  if (!c) return <p className="note bad">{r.summary}</p>;
  return (
    <>
      <p className={`outcome ${r.outcome === "within_limits" ? "good" : "bad"}`}>{r.outcome === "within_limits" ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{r.summary}</span></p>
      {r.cases.length > 1 ? <div className="chips">{r.cases.map((x, i) => <button type="button" className="chip" key={x.name} aria-pressed={i === at} onClick={() => setAt(i)}>{x.outcome === "within_limits" ? <Check size={13} className="good" /> : <TriangleAlert size={13} className="bad" />}{x.name}</button>)}</div> : null}
      <CaseView c={c} />
      {r.left_out?.map((t) => <p className="note warn" key={t}>{t}</p>)}
    </>
  );
}

const between = (v: number[] | number | undefined, unit: string): string => (Array.isArray(v) ? `${num(v[0]!)}${Math.round(v[0]!) === Math.round(v[1]!) ? "" : ` to ${num(v[1]!)}`} ${unit}` : "");

function Conditions({ c }: { c: Case["conditions"] }) {
  if (c.earth) return <p className="muted">The Earth is {Number(c.earth) > 1e6 ? `${num(Number(c.earth) / 1e6)} million` : num(Number(c.earth))} km away. Sunlight {num(Number(c.sunlight))} W/m².</p>;
  return <p className="muted">Ground {between(c.ground, "°C")}{c.air ? `, air ${between(c.air, "°C")}, wind ${between(c.wind, "m/s")}, pressure ${between(c.pressure, "Pa")}` : ", no air"}, Sun {between(c.sun, "° high")}.</p>;
}

export function Checks({ list }: { list: Check_[] }) {
  return (
    <ul className="checklist">{[...list].sort((a, b) => Number(a.passes !== false) - Number(b.passes !== false)).map((k) => (
      <li key={k.id} className={k.passes === true ? "ok" : k.passes === false ? "no" : "open"}>
        {k.passes === true ? <Check size={15} /> : k.passes === false ? <TriangleAlert size={15} /> : <CircleDashed size={15} />}
        <div><b>{k.name}</b>{k.margin !== null ? <em>{k.margin >= 5 ? "ample" : `${k.margin >= 0 ? "+" : "−"}${num(Math.abs(k.margin) * 100)} %`}</em> : null}<small>{k.text}</small></div>
      </li>
    ))}</ul>
  );
}

function CaseView({ c }: { c: Case }) {
  const s = c.series;
  const long = (s?.hours.at(-1) ?? 0) > 96;
  const x = s?.hours.map((h) => (long ? h / 24 : h));
  const charts: Drawn[] = s?.charts ?? [...(s?.heat ? [{ title: "Heat", ...s.heat }] : []), ...(s?.outside ? [{ title: "Temperatures outside", free: true, ...s.outside }] : [])];
  const after = (v: number): string => (long ? `after ${num(v, 1)} days` : `after ${hour(v)}`);
  return (
    <>
      <Conditions c={c.conditions} />
      {c.note ? <p className="muted">{c.note}</p> : null}
      <Checks list={c.checks} />
      {x?.length ? charts.map((d) => <Chart key={d.title} title={d.title} unit={d.unit} x={x} courses={d.courses} zero={!d.free} along={after} times={{ at: ticks(0, x.at(-1) ?? 1, 6), text: (v) => num(v, 1), name: long ? "days" : "hours" }} />) : null}
    </>
  );
}

// -- the path of a version -------------------------------------------------------------------------------------------------------------------

function Path({ version, onChange, onDesign }: { version: string; onChange: () => void; onDesign: () => void }) {
  const { data: v, refetch } = useQuery({ queryKey: ["invention-version", version], queryFn: () => get<VersionFull>(`/proving/versions/${version}`), staleTime: 0 });
  const [open, setOpen] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [facility, setFacility] = useState("");
  const { data: places } = useQuery({ queryKey: ["facilities", version], queryFn: () => get<Facility[]>(`/proving/versions/${version}/facilities`), enabled: !!v && (open ?? v.standing.next) === "facility", staleTime: Infinity });
  const next = v?.standing.next ?? null;
  const id = open ?? next;
  const item = v?.standing.items.find((i) => i.id === id);
  const { data: proof } = useQuery({ queryKey: ["evidence", item?.last?.id], queryFn: () => get<Evidence>(`/tests/${item!.last!.id}`), enabled: !!item?.last, staleTime: Infinity });
  if (!v) return <span className="spin" />;
  const items = v.standing.items;
  const reached = items.findIndex((i) => i.id === next);
  const go = async (): Promise<void> => {
    if (!item) return;
    setBusy(true);
    const r = await attempt(() => (item.kind === "test" ? post<Evidence>(`/proving/versions/${version}/tests`, { step: item.id, facility: item.id === "facility" ? facility || places?.find((p) => p.able)?.id : null }) : post<Evidence>(`/proving/versions/${version}/reviews`, { review: item.id })));
    setBusy(false);
    if (r) { setOpen(item.id); await refetch(); onChange(); void refresh("tests", "chronicle"); }
  };
  const at = items.findIndex((i) => i.id === id);
  const locked = next !== null && at > reached;
  return (
    <>
      <nav className="parts path" aria-label="Steps in their order">
        {items.map((i, n) => (
          <button type="button" key={i.id} className={`${i.kind} ${i.done ? "done" : i.id === next ? "next" : "later"}`} aria-current={i.id === id} onClick={() => setOpen(i.id)}>
            <span className="mark">{i.done ? <Check size={14} /> : n > reached && next ? <Lock size={12} /> : i.level ?? "·"}</span>
            <b>{i.name}</b><small>{i.kind === "review" ? "Review" : `Readiness ${i.level}`}{i.last?.answer ? `: ${i.last.answer}` : i.last && !i.done ? `: ${SHOWN[i.last.verdict]?.toLowerCase()}` : ""}</small>
          </button>
        ))}
      </nav>
      <section className="form" aria-label={item?.name}>
        {item ? (
          <>
            <p className="over">{item.kind === "review" ? "Review" : `Readiness ${item.level} in Cortexa`}{item.done ? " · done" : item.id === next ? " · this comes next" : ""}</p>
            <h2>{item.name}</h2>
            <p>{item.about}</p>
            {item.why ? <p className="note warn">{item.why} {["described", "complete"].includes(item.id) ? <button type="button" className="inline" onClick={onDesign}>Back to the design</button> : null}</p> : null}
            {locked ? <p className="note">First: {items[reached]!.name.toLowerCase()}. Steps cannot be skipped.</p> : item.runs ? (
              <>
                {item.id === "facility" ? (places ? <ul className="facilities">{places.map((p, n) => <li key={p.id} className={p.able ? "" : "off"}><label><input type="radio" name="facility" disabled={!p.able} checked={facility ? facility === p.id : n === 0 && p.able} onChange={() => setFacility(p.id)} /><span><b>{p.name}</b><small>{p.able ? (p.lacks.length ? `Not reproduced: ${p.lacks.join("; ")}.` : "Reproduces everything of importance.") : `Not possible: ${p.bars.join("; ")}.`}</small></span></label></li>)}</ul> : <span className="spin" />) : null}
                <div className="actions"><Button kind={item.done ? "plain" : "main"} busy={busy} onClick={() => void go()}>{item.kind === "review" ? (item.last ? "Hold the review again" : "Hold the review") : item.last ? "Run the test again" : "Run the test"}</Button></div>
              </>
            ) : null}
            {item.last && proof?.id === item.last.id ? <Proof e={proof} /> : null}
          </>
        ) : null}
      </section>
      <aside className="part" aria-label="The version">
        <h3>Version {v.number}</h3>
        <p>{v.purpose || "No purpose is written down."}</p>
        <Steps level={v.standing.level} />
        <p className="muted">Readiness in Cortexa says which calculations a design has survived. It never says that a real object works, and no agency has seen it.</p>
        <h3>Its technologies in reality</h3>
        <ul className="risks">{v.standing.parts.map((p) => <li key={p.field}><div><b>{p.name}</b><small>{p.entry_name ?? "No real evidence"}</small></div><span className={`status ${p.trl === null || p.trl < 6 ? "stale" : "assumed"}`}>{p.trl ?? "none"}</span></li>)}</ul>
        <p className="muted">These are the readiness levels of the register. Proven hardware counts as level 5 at first when it is put into a new system or a new place (NASA rule on heritage).</p>
      </aside>
    </>
  );
}

function Proof({ e }: { e: Evidence }) {
  return (
    <div className="proof">
      <h3>{e.metrics.answer ? `Answer: ${e.metrics.answer}` : "Result"} <small>{moment(e.created_at)}</small></h3>
      {e.metrics.points ? <ul className="checklist">{e.metrics.points.map((p) => <li key={p.text} className={p.state === "met" ? "ok" : p.state === "open" ? "no" : "open"}>{p.state === "met" ? <Check size={15} /> : p.state === "open" ? <TriangleAlert size={15} /> : <CircleDashed size={15} />}<div><small>{p.state === "action" ? "To settle: " : ""}{p.text}</small></div></li>)}</ul> : null}
      {e.metrics.cases ? <Answer r={{ outcome: e.verdict === "holds" ? "within_limits" : "exceeds_limit", summary: e.assessment.summary, cases: e.metrics.cases }} /> : null}
      <details><summary>Assumptions and limits</summary><ul className="plainlist">{[...e.assessment.assumptions, ...e.assessment.limits].map((t) => <li key={t}>{t}</li>)}</ul></details>
    </div>
  );
}

function Sure({ version }: { version: string }) {
  const { data: v, refetch } = useQuery({ queryKey: ["invention-version", version], queryFn: () => get<VersionFull>(`/proving/versions/${version}`), staleTime: 0 });
  if (!v) return <div className="alone"><span className="spin" /></div>;
  return <HowSure version={version} last={v.evidence.find((e) => e.kind === "ranges")?.id ?? null} onDone={() => void refetch()} />;
}

// -- beside real suits, and trust -------------------------------------------------------------------------------------------------------------

function BesideReal({ version, suit }: { version: string; suit: boolean }) {
  const { data, error } = useQuery({ queryKey: ["beside", version], queryFn: () => get<Beside>(`/proving/versions/${version}/compare`), staleTime: Infinity, retry: false });
  if (error) return <div className="alone"><p className="note bad">{error.message}</p></div>;
  if (!data) return <div className="alone"><span className="spin" /></div>;
  const ids = [...new Set(data.rows.flatMap((r) => r.checks.map((c) => c.id)))];
  const name = (id: string): string => data.rows.flatMap((r) => r.checks).find((c) => c.id === id)?.name ?? id;
  return (
    <div className="alone wide">
      <h2>The same task in {data.place}</h2>
      <Conditions c={data.conditions} />
      <div className="scroll">
        <table className="beside">
          <thead><tr><th />{data.rows.map((r) => <th key={r.id} className={r.own ? "own" : ""}>{r.name}</th>)}</tr></thead>
          <tbody>
            <tr><th>Answer</th>{data.rows.map((r) => <td key={r.id} className={r.outcome === "within_limits" ? "good" : "bad"}>{r.summary}</td>)}</tr>
            {ids.map((id) => <tr key={id}><th>{name(id)}</th>{data.rows.map((r) => { const c = r.checks.find((x) => x.id === id); return <td key={r.id} className={c ? (c.passes ? "" : "bad") : "muted"}>{c ? c.text : r.left.includes(id) ? (r.own ? "Not given" : "Not published") : "Does not apply"}</td>; })}</tr>)}
            {data.rows.some((r) => r.figures.mass) ? <tr><th>Mass</th>{data.rows.map((r) => <td key={r.id}>{r.figures.mass ? `${num(r.figures.mass)} kg` : ""}</td>)}</tr> : null}
            <tr><th>Left out or assumed</th>{data.rows.map((r) => <td key={r.id} className="muted">{r.own ? "" : r.said.join("; ")}</td>)}</tr>
          </tbody>
        </table>
      </div>
      <p className="muted">{suit ? "The real suits were made for a vacuum. That they fail on Mars agrees with NASA's own findings of 2026. They are calculated here from published figures, with the wearer, the work and the place of your invention."
        : "The real ones are calculated here from published figures, with the task and the place of your invention. They were built for other tasks. That one of them fails here says nothing against it."}</p>
    </div>
  );
}

export function Cases({ list }: { list: Trusted[] }) {
  return (
    <table>
      <thead><tr><th>Case</th><th>Published</th><th>Calculated</th><th>Allowed difference</th><th>Source</th></tr></thead>
      <tbody>{list.map((t) => <tr key={t.id}><th>{t.name}<small>{t.note}</small></th><td>{num(t.real, 2)} {t.unit}</td><td className={t.agrees ? "good" : "bad"}>{num(t.calculated, 2)} {t.unit}</td><td>{num(t.allowed, 2)} {t.unit}</td><td className="muted">{t.source}</td></tr>)}</tbody>
    </table>
  );
}

function Trust({ kind }: { kind: Kind }) {
  return (
    <div className="alone wide">
      <h2>How far to trust the calculations</h2>
      <p>Each calculation must first reproduce a published case. Only then may it judge an invention.</p>
      <div className="scroll">
        <Cases list={kind.trust} />
      </div>
      <h3>Limits</h3>
      <ul className="plainlist">{kind.limits.map((t) => <li key={t}>{t}</li>)}</ul>
    </div>
  );
}
