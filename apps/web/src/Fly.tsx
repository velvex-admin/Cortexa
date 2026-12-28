/** A flight from the first choice to its record: what flies, from where, what it carries, the steps, and what came of it (D-83). */

import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Play, Plus, RotateCw, Trash2 } from "lucide-react";
import type { Aboard, FlightFile, Signal } from "@cortexa/engine";
import { useEffect, useMemo, useRef, useState } from "react";
import { attempt, playFlight, refresh, runTest, visit } from "./actions";
import { type CraftPart, type PlaceRef, type PlanSpec, type PlanStep, type Shelf, type Test, type WaysTo, type Winds, type Job, get, post, remove, works, type Docking } from "./api";
import { useOpenThings } from "./Completing";
import { Chart, ticks } from "./charts";
import { dayName, useYard } from "./Fleet";
import { type Care, CareFields, FlightReadings, useSheet, WatchedList } from "./Faults";
import { type Debris, DebrisView, type Judgement, SafetyView } from "./Safety";
import { type Objective, ObjectiveFields, Scores } from "./Starship";
import { type Chosen, fitting, hindered, InTheWay, ThingsFields, useOffer } from "./Things";
import { FitView, type Judged, type Size, SizeFields, useFit } from "./Fit";
import { ExportButton } from "./Evidence";
import { distance, hour, mass, moment, num, place, span } from "./format";
import { type Launch, game, useGame } from "./store";
import { Term } from "./terms";
import { Button, IconButton, Label, Slider } from "./ui";
import { useDesigns, useFleet, useHoldings, useWorlds } from "./worlds";

export const useShelf = () => useQuery({ queryKey: ["shelf"], queryFn: () => get<Shelf>("/flights/shelf"), staleTime: Number.POSITIVE_INFINITY });

const BASIS: Record<string, string> = { published: "Published", measured: "Measured", estimate: "Estimate", not_published: "Not published", entered: "Entered", assumed: "Entered" };
const STATE: Record<string, string> = { operating: "operating", flown: "flown", tested: "tested", development: "in development", planned: "planned", paused: "paused", ended: "ended" };
const NUMBERS: { key: "dry_kg" | "propellant_kg" | "thrust_n" | "isp_s" | "diameter_m"; name: string; unit: string }[] = [
  { key: "dry_kg", name: "Empty mass", unit: "kg" }, { key: "propellant_kg", name: "Propellant", unit: "kg" }, { key: "thrust_n", name: "Thrust in vacuum", unit: "N" }, { key: "isp_s", name: "Specific impulse", unit: "s" }, { key: "diameter_m", name: "Diameter", unit: "m" },
];
const FIELD: Record<string, { name: string; unit: string }> = {
  days: { name: "Time on the way", unit: "days" }, height_km: { name: "Height", unit: "km" }, high_km: { name: "Far side of the orbit", unit: "km" }, inclination: { name: "Inclination there", unit: "°" },
  hours: { name: "How long", unit: "hours" }, patience_h: { name: "Longest wait for the meeting", unit: "hours" },
  touch_ms: { name: "Speed of the first touch", unit: "m/s" }, blind_m: { name: "Error of the sensors at the port", unit: "m" },
  kg: { name: "How much (empty: all that fits)", unit: "kg" }, keep_kg: { name: "What the giver keeps", unit: "kg" }, times: { name: "How many tankers do the same", unit: "" },
};
const FOLD = "moon-return";
export interface FinishedCraft { id: string; name: string; kind: string; number: number; version_id: string; parts: CraftPart[] }
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);

/** A number that may be left empty. */
export function Num({ label, unit, value, onChange, hint, bad }: { label: React.ReactNode; unit: string; value: number | null | undefined; onChange: (v: number | null) => void; hint?: string; bad?: boolean }) {
  const [text, setText] = useState<string | null>(null);
  return (
    <label className={`num ${bad ? "lacks" : ""}`}>
      <span>{label}</span>
      <input type="number" step="any" placeholder={hint ?? "not known"} value={text ?? (value ?? "")} onChange={(e) => { setText(e.target.value); onChange(e.target.value === "" ? null : +e.target.value); }} onBlur={() => setText(null)} />
      <span>{unit}</span>
    </label>
  );
}

/** A place: of the register, one of the owner's sites, or bare coordinates. */
export function PlaceField({ label, worlds, value, onChange, pads, first, empty }: { label: string; worlds: string[]; value: PlaceRef | null; onChange: (v: PlaceRef | null) => void; pads?: boolean; first?: string[]; empty?: string }) {
  const { data: shelf } = useShelf();
  const { data: held } = useHoldings();
  const { data: names = [] } = useWorlds();
  const key = (r: PlaceRef | null): string => (!r ? "" : r.latitude !== undefined ? "free" : JSON.stringify(r));
  const own = (held?.places ?? []).filter((s) => worlds.includes(s.body));
  const all = (shelf?.pads ?? []).map((p) => ({ v: { place: p.place, pad: p.pad } as PlaceRef, name: `${p.name}, ${p.at}`, mine: first?.includes(`${p.place}/${p.pad}`) }));
  const name = (w: string): string => names.find((x) => x.id === w)?.name ?? w;
  return (
    <>
      <label className="field">{label}
        <select value={key(value)} onChange={(e) => onChange(e.target.value === "" ? null : e.target.value === "free" ? { world: worlds[0]!, latitude: 0, longitude: 0 } : (JSON.parse(e.target.value) as PlaceRef))}>
          {empty !== undefined || !value ? <option value="">{empty ?? "Choose"}</option> : null}
          {pads ? (
            <>
              {first?.length ? <optgroup label="Pads of this rocket">{all.filter((p) => p.mine).map((p) => <option key={key(p.v)} value={key(p.v)}>{p.name}</option>)}</optgroup> : null}
              {own.length ? <optgroup label="Your sites">{own.map((s) => <option key={s.id} value={key({ site: s.id })}>{s.name}, {name(s.body)}</option>)}</optgroup> : null}
              <optgroup label="Other launch pads">{all.filter((p) => !p.mine).map((p) => <option key={key(p.v)} value={key(p.v)}>{p.name}</option>)}</optgroup>
            </>
          ) : (
            <>
              {own.length ? <optgroup label="Your sites">{own.map((s) => <option key={s.id} value={key({ site: s.id })}>{s.name}</option>)}</optgroup> : null}
              {(["candidate", "landing"] as const).map((k) => {
                const rows = (shelf?.places ?? []).filter((p) => worlds.includes(p.body) && p.type === k);
                return rows.length ? <optgroup key={k} label={k === "candidate" ? "Candidate regions" : "Landing sites so far"}>{rows.map((p) => <option key={p.id} value={key({ place: p.id })}>{p.name}</option>)}</optgroup> : null;
              })}
            </>
          )}
          <option value="free">Coordinates…</option>
        </select>
      </label>
      {value && value.latitude !== undefined ? (
        <div className="triple">
          {worlds.length > 1 ? <label className="field">World<select value={value.world} onChange={(e) => onChange({ ...value, world: e.target.value })}>{worlds.map((w) => <option key={w} value={w}>{name(w)}</option>)}</select></label> : null}
          <Num label="Latitude, north positive" unit="°" value={value.latitude} onChange={(v) => onChange({ ...value, latitude: v ?? 0 })} />
          <Num label="Longitude, east positive" unit="°" value={value.longitude} onChange={(v) => onChange({ ...value, longitude: v ?? 0 })} />
        </div>
      ) : null}
    </>
  );
}

const lacks = (p: CraftPart): string[] => NUMBERS.filter((n) => p.missing?.includes(n.key) && (p[n.key] === null || p[n.key] === undefined)).map((n) => n.name.toLowerCase());

/** The parts of the craft from the top of the stack to its foot, each with figures that can be changed. */
function Parts({ parts, onChange, crafts, finished, designs }: { parts: CraftPart[]; onChange: (p: CraftPart[]) => void; crafts: Shelf["craft"]; finished: FinishedCraft[]; designs: { id: string; name: string; kg: number }[] }) {
  const [open, setOpen] = useState<number | null>(null);
  const put = (i: number, change: Partial<CraftPart>): void => onChange(parts.map((p, k) => (k === i ? { ...p, ...change } : p)));
  const unique = (name: string): string => { let n = name; for (let k = 2; parts.some((p) => p.name === n); k++) n = `${name} ${k}`; return n; };
  const add = (v: string): void => {
    const [kind, id] = [v.slice(0, v.indexOf(":")), v.slice(v.indexOf(":") + 1)];
    if (kind === "own") onChange([...parts, { name: unique("Own part"), shell: "", look: "probe", stays: false, least: 0.1, dry_kg: null, propellant_kg: null, thrust_n: null, isp_s: null, diameter_m: null, basis: "entered", missing: ["dry_kg"] }]);
    else if (kind === "design") {
      const d = designs.find((x) => x.id === id)!;
      onChange([...parts, { name: unique(d.name), version: d.id, look: "probe", basis: "entered" } as CraftPart]);
    } else {
      const c = (kind === "completed" ? finished : crafts).find((x) => x.id === id)!;
      const rows = c.parts.map((p) => ({ ...p, name: unique(p.name) }));
      onChange(c.kind === "lander" ? [...rows, ...parts] : [...parts, ...rows]); // a lander stands below the ship
    }
  };
  const swap = (i: number, by: number): void => { const n = [...parts]; [n[i], n[i + by]] = [n[i + by]!, n[i]!]; onChange(n); setOpen(null); };
  return (
    <>
      <div className="stack">
        {parts.map((p, i) => ({ p, i })).reverse().map(({ p, i }) => {
          const gaps = lacks(p);
          return (
            <div key={i} className={`piece ${open === i ? "on" : ""}`}>
              <button type="button" className="part-head" aria-expanded={open === i} onClick={() => setOpen(open === i ? null : i)}>
                <b>{p.name}</b><small>{gaps.length ? `Missing: ${gaps.join(", ")}` : p.version && p.dry_kg == null ? "Your design" : `${mass((p.dry_kg ?? 0) + (p.propellant_kg ?? 0))}${p.propellant_kg ? `, ${mass(p.propellant_kg)} of it propellant` : ""}`}</small>
                <Label kind={BASIS[p.basis ?? "entered"] ?? "Entered"} />
              </button>
              {open === i ? (
                <div className="part-body">
                  <label className="field">Name<input value={p.name} maxLength={60} onChange={(e) => put(i, { name: e.target.value })} /></label>
                  {NUMBERS.map((n) => <Num key={n.key} label={n.name} unit={n.unit} value={p[n.key]} bad={gaps.includes(n.name.toLowerCase())} hint={p.version ? "of the design" : p.missing?.includes(n.key) ? "not published" : "none"} onChange={(v) => put(i, { [n.key]: v, basis: "entered", completion: undefined })} />)}
                  <label className="field">What brings it through air
                    <select value={p.shell ?? ""} onChange={(e) => put(i, { shell: e.target.value })}><option value="">Nothing: it stays in space</option><option value="capsule">A capsule with heat shield and parachutes</option><option value="cone">A cone-shaped shell, as every Mars lander had</option></select>
                  </label>
                  {p.notes?.map((n) => <p key={n} className="muted">{n}</p>)}
                  <div className="actions">
                    <IconButton label="Further up" disabled={i === parts.length - 1} onClick={() => swap(i, 1)}><ArrowUp size={15} /></IconButton>
                    <IconButton label="Further down" disabled={i === 0} onClick={() => swap(i, -1)}><ArrowDown size={15} /></IconButton>
                    <Button small kind="quiet" onClick={() => { setOpen(null); onChange(parts.filter((_, k) => k !== i)); }}><Trash2 size={14} />Take it off</Button>
                  </div>
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
      <select value="" aria-label="Add a part" onChange={(e) => add(e.target.value)}>
        <option value="">Add…</option>
        <option value="own:">A part with my own figures</option>
        {designs.length ? <optgroup label="Your designs">{designs.map((d) => <option key={d.id} value={`design:${d.id}`}>{d.name}, {mass(d.kg)}</option>)}</optgroup> : null}
        {finished.length ? <optgroup label="Completed by you">{finished.map((c) => <option key={c.id} value={`completed:${c.id}`}>{c.name}, your version {c.number}</option>)}</optgroup> : null}
        {(["ship", "lander"] as const).map((k) => <optgroup key={k} label={k === "ship" ? "Ships" : "Landers"}>{crafts.filter((c) => c.kind === k).map((c) => <option key={c.id} value={`craft:${c.id}`}>{c.name} ({STATE[c.status ?? ""] ?? c.status}{c.parts.some((p) => p.missing?.length) ? ", figures missing" : ""})</option>)}</optgroup>)}
      </select>
    </>
  );
}

/** What a shorter or a longer way to the Moon or Mars asks for. */
function Ways({ world, days }: { world: string; days: number }) {
  const { data: w } = useQuery({ queryKey: ["ways", world], queryFn: () => get<WaysTo>(`/flights/ways/${world}`), staleTime: Number.POSITIVE_INFINITY });
  if (!w) return null;
  const i = w.days.reduce((b, d, k) => (Math.abs(d - days) < Math.abs(w.days[b]! - days) ? k : b), 0);
  return (
    <>
      <Chart title="Change of speed by length of the way" unit="km/s" x={w.days} now={days} courses={[{ name: "To leave", y: w.leave.map((v) => v / 1000) }, { name: "To brake", y: w.brake.map((v) => v / 1000) }]} along={(v) => `${num(v, 1)} days`} times={{ at: ticks(w.days[0]!, w.days.at(-1)!, 6), text: (v) => num(v), name: "days" }} />
      <p className="muted">Leaving an orbit {num(w.from_km)} km up; braking into one {num(w.into_km)} km up, unless the air does it. It arrives with {num(w.arrive[i]! / 1000, 2)} km/s {w.arrive_at}. The least fuel for leaving: {num(w.least)} days.{world === "mars" ? " Near 240 days the way goes exactly half round the Sun and would have to leave the plane of the planets steeply; such ways are not flown." : ""} <Label kind="Calculated" /></p>
    </>
  );
}

/** The steps after lift-off, each with its choices. */
function Steps({ steps, onChange, shelf, names, others }: { steps: PlanStep[]; onChange: (s: PlanStep[]) => void; shelf: Shelf; names: string[]; others: string[] }) {
  const [open, setOpen] = useState<number | null>(null);
  const kind = (s: PlanStep): Shelf["steps"][number] | undefined => shelf.steps.find((k) => k.do === s.do);
  const put = (i: number, change: Partial<PlanStep>): void => onChange(steps.map((s, k) => (k === i ? { ...s, ...change } : s)));
  const world = (i: number): string => { // where the craft is when this step begins
    let w = "earth";
    for (const s of steps.slice(0, i)) { if (s.do === "leave") w = String(s.world); if (s.do === "halo") w = "moon"; if (s.do === "home") w = "earth"; }
    return w;
  };
  const waits = [...others, ...steps.filter((s) => s.do === "split").map((s) => String(s.keep ?? "Ship in orbit"))];
  const text = (s: PlanStep): string => {
    const site = s.site as PlaceRef | null | undefined;
    const where = site ? (site.place ? shelf.places.find((p) => p.id === site.place)?.name : site.latitude !== undefined ? place(site.latitude, site.longitude ?? 0) : "your site") : "";
    return [s.parts?.length ? s.parts.join(", ") : "", s.world && s.do === "leave" ? { moon: "to the Moon", mars: "to Mars" }[String(s.world)] : "", s.days ? `${s.days} days` : "", s.height_km ? `${num(+s.height_km)} km` : "", s.high_km ? `to ${num(+s.high_km)} km` : "", s.hours ? `${s.hours} hours` : "", s.into ? `into ${s.into}` : "", s.times && +s.times > 1 ? `${s.times} times` : "", s.name, s.to ? `to ${s.to}` : "", where].filter(Boolean).join(" · ");
  };
  return (
    <>
      <ol className="planned">
        {steps.map((s, i) => {
          const k = kind(s);
          const fields = k?.fields ?? [];
          return (
            <li key={i} className={open === i ? "on" : ""}>
              <button type="button" aria-expanded={open === i} onClick={() => setOpen(open === i ? null : i)}><b>{k?.name ?? s.do}</b><small>{text(s)}</small></button>
              {open === i ? (
                <div className="part-body">
                  <p className="muted">{k?.about}</p>
                  {fields.includes("world") ? <label className="field">To<select value={String(s.world ?? "moon")} onChange={(e) => put(i, { world: e.target.value, days: e.target.value === "mars" ? 300 : 4, site: null })}><option value="moon">The Moon</option><option value="mars">Mars</option></select></label> : null}
                  {fields.includes("parts") ? <fieldset><legend>Which parts</legend>{names.map((n) => <label key={n} className="tick"><input type="checkbox" checked={s.parts?.includes(n) ?? false} onChange={(e) => put(i, { parts: e.target.checked ? names.filter((x) => x === n || s.parts?.includes(x)) : (s.parts ?? []).filter((x) => x !== n) })} />{n}</label>)}</fieldset> : null}
                  {fields.includes("name") ? <label className="field">With<select value={String(s.name ?? "")} onChange={(e) => put(i, { name: e.target.value })}><option value="">Choose</option>{waits.map((n) => <option key={n} value={n}>{n}</option>)}</select></label> : null}
                  {fields.includes("into") ? <label className="field">Into<select value={String(s.into ?? "")} onChange={(e) => put(i, { into: e.target.value })}><option value="">Choose</option>{names.map((n) => <option key={n} value={n}>{n}</option>)}</select></label> : null}
                  {fields.includes("to") ? <label className="field">To<select value={String(s.to ?? "")} onChange={(e) => put(i, { to: e.target.value })}><option value="">An orbit of its own</option>{waits.map((n) => <option key={n} value={n}>{n}</option>)}</select></label> : null}
                  {fields.includes("keep") ? <label className="field">What stays is called<input value={String(s.keep ?? "")} maxLength={60} onChange={(e) => put(i, { keep: e.target.value })} /></label> : null}
                  {fields.filter((f) => FIELD[f]).map((f) => <Num key={f} label={FIELD[f]!.name} unit={FIELD[f]!.unit} value={s[f] as number | null} hint="usual" onChange={(v) => put(i, { [f]: v })} />)}
                  {s.do === "leave" ? <Ways world={String(s.world ?? "moon")} days={s.days ? +s.days : s.world === "mars" ? 300 : 3} /> : null}
                  {fields.includes("site") ? <PlaceField label="Place" worlds={[s.do === "leave" ? String(s.world ?? "moon") : s.do === "home" ? "earth" : world(i)]} value={(s.site as PlaceRef | null) ?? null} empty={s.do === "leave" ? "None: only the orbit counts" : s.do === "home" || steps.slice(0, i).some((x) => x.do === "home" || x.do === "around") ? "Where the return comes down, at sea" : "Choose"} onChange={(site) => put(i, { site })} /> : null}
                  {fields.includes("straight") ? <label className="tick"><input type="checkbox" checked={!!s.straight} onChange={(e) => put(i, { straight: e.target.checked })} />Aim straight into the air, without an orbit</label> : null}
                  {fields.includes("land") ? <label className="tick"><input type="checkbox" checked={s.land !== false} onChange={(e) => put(i, { land: e.target.checked })} />Enter the air and land</label> : null}
                  {fields.includes("storm") && world(i) === "mars" ? <label className="tick"><input type="checkbox" checked={!!s.storm} onChange={(e) => put(i, { storm: e.target.checked })} />During a dust storm like that of 2018</label> : null}
                  <div className="actions">
                    <IconButton label="Earlier" disabled={i === 0} onClick={() => { const n = [...steps]; [n[i - 1], n[i]] = [n[i]!, n[i - 1]!]; onChange(n); setOpen(i - 1); }}><ArrowUp size={15} /></IconButton>
                    <IconButton label="Later" disabled={i === steps.length - 1} onClick={() => { const n = [...steps]; [n[i + 1], n[i]] = [n[i]!, n[i + 1]!]; onChange(n); setOpen(i + 1); }}><ArrowDown size={15} /></IconButton>
                    <Button small kind="quiet" onClick={() => { setOpen(null); onChange(steps.filter((_, x) => x !== i)); }}><Trash2 size={14} />Remove</Button>
                  </div>
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>
      <select value="" aria-label="Add a step" onChange={(e) => { onChange([...steps, { do: e.target.value, ...(e.target.value === "leave" ? { world: "moon", days: 4, height_km: 100 } : {}) }]); setOpen(steps.length); }}>
        <option value="">Add a step…</option>
        {shelf.steps.map((k) => <option key={k.do} value={k.do}>{k.name}</option>)}
      </select>
    </>
  );
}

const NONE: Launch = {};

const LANDS: Record<string, [string, string]> = {
  pad: ["Lands back at the launch site", "It turns round, burns back and lands on land near its pad. This costs the most payload."],
  sea: ["Lands on a ship at sea", "It flies on and lands on a ship that waits where it comes down. This costs less payload."],
  far: ["Lands on land down-range", "It flies on and lands where it comes down."],
};
/** How a stage usually comes back: to the pad while the load is light, else to a ship. `far`: beyond low orbits, where a return to the pad takes too much. */
const usualWay = (r: Shelf["rockets"][number] | undefined, load: number, far: boolean): Record<string, string> => {
  const out: Record<string, string> = {};
  if (far && load > 0.25 * (r?.payload_leo_kg ?? Infinity)) return out;
  for (const b of r?.back ?? []) {
    if (r!.id === "falcon-heavy" && b.stage === 1) continue; // its middle stage has been given up since 2019
    out[b.stage] = b.to.includes("pad") && (b.to.length === 1 || (!far && load <= 0.62 * (r!.payload_leo_kg ?? 0))) ? "pad" : (b.to.find((x) => x !== "pad") ?? b.to[0]!);
  }
  return out;
};

const WINDS: Record<Winds, string> = { middling: "A middling December day", strong: "One December day in 20", strongest: "One December day in 100", usual: "The average December wind", none: "Still air" };
const SHORT = { middling: "Middling day", strong: "One day in 20", strongest: "One day in 100" } as const;
const day = (iso: string): string => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

/** From a flight back to the step of the programme for which it was made. */
export function toProgramme(mission: string): void {
  const [a, b, c] = mission.split("#")[0]!.split("/");
  game().set({ mode: "programmes", open: true, launch: null, testId: null, programme: a === "own" ? { id: b!, own: true, step: c } : { id: a!, step: b } });
}

export function FlightForm({ onBack }: { onBack: () => void }) {
  const preset = useGame((s) => s.launch) ?? NONE;
  const { data: shelf } = useShelf();
  const { data: held } = useHoldings();
  if (!shelf || !held) return <span className="spin" />;
  return <Form key={JSON.stringify(preset)} shelf={shelf} preset={preset} onBack={onBack} />;
}

function Form({ shelf, preset, onBack }: { shelf: Shelf; preset: Launch; onBack: () => void }) {
  const old = preset.plan;
  const project = useGame((s) => s.project);
  const engine = useGame((s) => s.engine);
  const night = useGame((s) => s.night);
  const { data: held } = useHoldings();
  const { data: fleet = [] } = useFleet();
  const { data: designs = [] } = useDesigns(project);
  const { data: open_ } = useOpenThings();
  const openOnes = open_ ? { rockets: open_.groups.find((g) => g.id === "rocket")?.rows ?? [] } : undefined;
  const { data: finished = [] } = useQuery({ queryKey: ["completing-craft", project], queryFn: () => get<FinishedCraft[]>(`/completing/craft?project_id=${project}`), enabled: !!project, staleTime: 0 });
  const usable = (id: string | null | undefined): string | undefined => shelf.rockets.find((r) => r.id === id && !r.problem)?.id;
  const partsOf = (ids: string[]): CraftPart[] => ids.flatMap((id) => shelf.craft.find((c) => c.id === id)?.parts ?? []);
  const usual = (id: string): CraftPart[] => {
    const p = shelf.profiles.find((x) => x.id === id);
    return !p?.ships.length ? [] : id === FOLD ? partsOf([...p.ships].reverse()) : partsOf(p.ships.slice(0, 1));
  };
  const chosen = shelf.craft.find((c) => c.id === preset.craft);
  const begin = preset.craft ? (shelf.profiles.find((p) => p.ships.includes(preset.craft!))?.id ?? chosen?.profile ?? "orbit") : (preset.profile ?? "orbit");

  const [name, setName] = useState(old?.name ?? "");
  const [profile, setProfile] = useState(old?.steps ? "own" : begin);
  const [resume, setResume] = useState(old?.resume ?? preset.resume ?? "");
  const [ship, setShip] = useState(old?.rocket?.completion ? `completed:${old.rocket.register}:${old.rocket.completion}` : preset.completion && preset.rocket ? `completed:${preset.rocket}:${preset.completion}` : old?.rocket?.version ? `version:${old.rocket.version}` : old?.rocket?.register ? `register:${old.rocket.register}` : preset.version ? `version:${preset.version}` : `register:${usable(preset.rocket) ?? usable(chosen?.rocket) ?? usable(shelf.profiles.find((p) => p.id === begin)?.rocket) ?? "falcon-9"}`);
  const mine = ship.startsWith("completed:") ? { rocket: ship.split(":")[1]!, id: ship.split(":")[2]! } : null; // a rocket of the register whose open parts the owner has filled
  const rocket = ship.startsWith("register:") ? shelf.rockets.find((r) => r.id === ship.slice(9)) : mine ? shelf.rockets.find((r) => r.id === mine.rocket) : undefined;
  // what a prepared plan says about the rocket itself holds as long as the same rocket is chosen
  const shaped = old?.rocket?.register && ship === `register:${old.rocket.register}` ? { without: old.rocket.without, keep: old.rocket.keep, ship: old.rocket.ship } : {};
  const called = new Map((old?.waiting ?? []).filter((w) => w.name).map((w) => [w.station ? `station:${w.station}` : `craft:${w.craft}`, w.name!]));
  const own = ship.startsWith("version:") ? designs.find((d) => d.latest?.id === ship.slice(8)) : undefined;
  const home = (id: string | undefined): PlaceRef | null => { const p = shelf.rockets.find((r) => r.id === id)?.pads[0]; return p ? { place: p.split("/")[0]!, pad: p.split("/")[1]! } : { place: "ksc", pad: "lc-39a" }; };
  const [pad, setPad] = useState<PlaceRef | null>(old?.pad ?? (preset.siteId ? { site: preset.siteId } : preset.pad ?? (rocket ? home(rocket.id) : held?.places[0] ? { site: held.places.find((s) => s.project_id === project)?.id ?? held.places[0].id } : home(undefined))));
  const [weight, setWeight] = useState<number>((old?.payload_kg ?? 1000) / 1000);
  const [parts, setParts] = useState<CraftPart[]>(old?.steps ? (old.craft ?? []) : preset.cargo ? [{ name: preset.cargoName ?? "Cargo", version: preset.cargo, look: "probe", basis: "entered" } as CraftPart] : preset.craft ? partsOf([preset.craft]) : usual(begin));
  const [target, setTarget] = useState("iss");
  const [site, setSite] = useState<PlaceRef | null>(preset.landing ?? null);
  const [others, setOthers] = useState<string[]>((old?.waiting ?? []).map((w) => (w.station ? `station:${w.station}` : `craft:${w.craft}`)));
  const [orbit, setOrbit] = useState<Record<string, number | null>>((old?.orbit as Record<string, number | null>) ?? {});
  const [steps, setSteps] = useState<PlanStep[]>(old?.steps ?? []);
  const [touched, setTouched] = useState(!!old?.steps);
  const [crew, setCrew] = useState<number>(old?.crew ?? 0);
  const [fault, setFault] = useState<number | null>(old?.rocket?.fault?.stage ?? null);
  const [bare, setBare] = useState(!!old?.rocket?.bare);
  const [share, setShare] = useState((old?.rocket?.fault?.share ?? 0.5) * 100);
  const [size, setSize] = useState<Size>((old?.size as Size) ?? {});
  const [things, setThings] = useState<Chosen>({ boosters: old?.things?.boosters ?? {}, capsule: old?.things?.capsule, days: old?.things?.days });
  const [cause, setCause] = useState(old?.rocket?.cause ?? preset.cause ?? null);
  const [ill, setIll] = useState(old?.ill ?? preset.ill ?? null); // what goes wrong in the craft itself
  const [care, setCare] = useState<Care>({ guards: old?.things?.guards, accepted: old?.things?.accepted, instruments: old?.things?.instruments });
  const [goals, setGoals] = useState<Objective[]>(old?.objectives ?? []);
  const [busy, setBusy] = useState(false);
  const [wind, setWind] = useState<Winds>(old?.wind ?? "middling");
  const [homing, setHoming] = useState<Record<string, string> | null>(old?.rocket ? (old.rocket.back ?? {}) : null); // null: as usual for this rocket and this load

  const kind = shelf.profiles.find((p) => p.id === profile)!;
  const from = fleet.find((c) => c.id === resume);
  const stages = rocket ? rocket.stages.filter((s) => s.role !== "booster" && !shaped.without?.includes(s.name)).map((s) => s.name) : ((own?.latest?.properties.facts.stages ?? []).map((s, i) => s.name ?? `Stage ${i + 1}`));
  const all = rocket ? rocket.stages.map((s) => s.name) : stages;
  const last = resume ? "" : (shaped.ship?.name ?? stages.at(-1) ?? "");
  const goal = kind.needs.includes("target") ? (target.includes(".") ? `craft:${target}` : `station:${target}`) : "";
  const waiting = [...new Set([...(goal ? [goal] : []), ...others])];
  const nameOf = (w: string): string => called.get(w) ?? (w.startsWith("station:") ? shelf.stations.find((s) => s.id === w.slice(8))?.name : fleet.find((c) => c.id === w.slice(6))?.name) ?? "";
  const partsAt = (w: string): string[] => (w.startsWith("craft:") ? (fleet.find((c) => c.id === w.slice(6))?.parts.map((p) => p.name) ?? []) : [nameOf(w)]);
  const names = [...(last ? [last] : []), ...(from ? from.parts.map((p) => p.name) : parts.length ? parts.map((p) => p.name) : ["Cargo"]), ...waiting.flatMap(partsAt)];
  const spot = pad?.place ? null : pad?.latitude !== undefined ? pad : held?.places.find((s) => s.id === pad?.site);
  const site_ = pad?.place ?? (spot?.latitude === undefined ? undefined : shelf.pads.map((p) => ({ id: p.place, km: 111.2 * Math.hypot(p.lat - spot.latitude!, (p.lon - spot.longitude!) * Math.cos((p.lat * Math.PI) / 180)) })).sort((a, b) => a.km - b.km).find((p) => p.km < 150)?.id);
  const world = from?.body ?? (pad?.site ? held?.places.find((s) => s.id === pad.site)?.body : pad?.latitude !== undefined ? pad.world : "earth") ?? "earth";
  const lander = others.find((o) => o.startsWith("craft:") && fleet.find((c) => c.id === o.slice(6))?.body === "moon");

  // the usual steps are proposed anew after every change, until the owner takes them in hand
  const ask = { profile, craft: from ? from.parts : parts, last_stage: last, site, ...(goal ? (goal.startsWith("station:") ? { station: goal.slice(8) } : { target: goal.slice(6) }) : {}), ...(profile === FOLD && lander ? { waiting: lander.slice(6) } : {}) };
  const { data: draft, error } = useQuery({ queryKey: ["draft", ask], queryFn: () => post<{ orbit: Record<string, number>; steps: PlanStep[]; say: string[] }>("/flights/draft", ask), enabled: profile !== "own", staleTime: Number.POSITIVE_INFINITY, placeholderData: (o) => o });
  // a lander or ship that the owner has completed takes its own figures as soon as they are here
  useEffect(() => {
    const own = preset.completion && preset.craft ? finished.find((c) => c.version_id === preset.completion) : undefined;
    if (own) setParts((now) => (now.some((x) => x.completion) ? now : own.parts));
  }, [finished, preset.completion, preset.craft]);
  useEffect(() => {
    if (!draft || touched || profile === "own") return;
    setSteps((s) => (same(s, draft.steps) ? s : draft.steps));
    setOrbit((o) => (same(o, draft.orbit) ? o : draft.orbit));
  }, [draft, touched, profile]);

  const choose = (id: string): void => {
    setProfile(id);
    setTouched(id === "own");
    if (id === "own") return;
    setIll(null);
    const p = shelf.profiles.find((x) => x.id === id)!;
    if (p.ships.length || p.needs.includes("craft")) setParts(usual(id));
    else setParts([]);
    const r = usable(p.rocket);
    if (r && ship.startsWith("register:")) { setShip(`register:${r}`); setPad(home(r)); setFault(null); if (`register:${r}` !== ship) { setCause(null); setThings({ boosters: {} }); } }
    setSite(null);
  };
  const pick = (v: string): void => {
    setShip(v);
    setFault(null);
    setCause(null); // what was chosen for the other rocket
    setThings((t) => ({ ...t, boosters: {} }));
    setHoming(null);
    if (!v.startsWith("version:") && !pad?.site && pad?.latitude === undefined) setPad(home(v.split(":")[1]));
  };
  const gaps = resume ? [] : parts.filter((p) => lacks(p).length);
  const say = [...(profile === "own" ? [] : (draft?.say ?? [])), ...(kind.needs.includes("site") && !site && !touched ? ["Choose the landing place."] : [])];
  const load = parts.length ? parts.reduce((s, p) => s + (p.dry_kg ?? designs.find((d) => d.latest?.id === p.version)?.latest?.properties.facts.mass_kg ?? 0) + (p.propellant_kg ?? 0), 0) : weight * 1000;
  const back = fault !== null || world !== "earth" || resume ? {} : (homing ?? usualWay(rocket, load, !(["orbit", "station"].includes(profile) && (orbit.height_km ?? 400) <= 2000)));
  const over = world === "earth" && !resume && site_ ? shelf.winds[site_] : undefined;
  const blows: Winds = !over || fault !== null ? "none" : wind;
  const mayLand: { stage: number; to: ("pad" | "sea" | "far")[]; by: string; note: string; name: string }[] = rocket
    ? rocket.back.map((b) => ({ ...b, name: rocket.stages[b.stage]!.name }))
    : (own?.latest?.properties.facts.stages ?? []).slice(0, -1).flatMap((s, i) => (!s.engine || (s.each ?? 1) > 2 ? [] : [{
      stage: i, to: (s.each ?? 1) > 1 ? ["pad"] : ["pad", "sea"], by: "legs", name: s.name ?? `Stage ${i + 1}`,
      note: "A third of its engines push back and brake, and as few as can stop it land it. That they can be lit again in flight, and the mass of legs and fins, are taken for granted.",
    }]));
  const under = !resume && world === "earth" && !parts.some((p) => p.shell === "capsule") && old?.fairing !== false && !shaped.ship; // a capsule or a Starship has no fairing
  const chosenRocket = ship.startsWith("version:") ? { version: ship.slice(8) } : mine ? { register: mine.rocket, completion: mine.id } : { register: ship.slice(9), ...(shaped.without ? { without: shaped.without } : {}) };
  const { data: judged } = useFit(under && !gaps.length ? { rocket: chosenRocket, ...(parts.length ? { craft: parts.map(({ missing: _, ...p }) => p) } : { payload_kg: weight * 1000 }) } : null, size);
  const ready = !(under && judged?.state === "no") && !gaps.length && (resume || pad) && !(kind.needs.includes("site") && !site && !touched);

  const { data: offer } = useOffer(resume || world !== "earth" ? null : { rocket: { ...chosenRocket, back }, pad, craft: parts, crew });
  const { data: sheet } = useSheet(gaps.length ? null : { rocket: resume || world !== "earth" ? null : { ...chosenRocket, back }, craft: resume ? [] : parts.map(({ missing: _, ...p }) => p), steps, resume: resume || null, world }, care.guards ?? []);
  const kept = fitting(offer, things);
  const stop = sheet?.still ? sheet.still : resume || world !== "earth" ? null : hindered(offer, kept);
  const used = { ...(Object.keys(kept.boosters).length || kept.capsule || kept.days ? kept : {}), ...(care.guards?.length ? { guards: care.guards } : {}), ...(care.accepted?.length ? { accepted: care.accepted } : {}), ...(care.instruments ? { instruments: care.instruments } : {}) };
  const here = useRef(true);
  useEffect(() => { here.current = true; return () => { here.current = false; }; }, []);
  const go = async (trial: boolean): Promise<void> => {
    setBusy(true);
    const plan: PlanSpec = {
      ...(trial ? { trial: true } : {}), ...(Object.keys(used).length ? { things: used } : {}), ...(goals.length ? { objectives: goals } : {}),
      name: name.trim() || undefined, steps, waiting: waiting.map((w) => (w.startsWith("station:") ? { station: w.slice(8) } : { craft: w.slice(6), ...(called.has(w) ? { name: called.get(w) } : {}) })),
      ...(crew ? { crew } : {}), ...(ill ? { ill } : {}), ...(old?.assumed?.length ? { assumed: old.assumed } : {}),
      ...(resume ? { resume } : {
        rocket: { ...(ship.startsWith("version:") ? { version: ship.slice(8) } : mine ? { register: mine.rocket, completion: mine.id } : { register: ship.slice(9), ...Object.fromEntries(Object.entries(shaped).filter(([, v]) => v)), ...(bare && rocket?.held_kg ? { bare: true } : {}) }), ...(Object.keys(back).length ? { back } : {}), ...(fault !== null ? { fault: { stage: fault, share: share / 100 } } : cause ? { cause } : {}) },
        pad: pad!, ...(world === "earth" ? { wind: blows } : {}), orbit: Object.fromEntries(Object.entries(orbit).filter(([, v]) => v !== null)) as Record<string, number>, ...(under && Object.values(size).some((v) => v) ? { size: Object.fromEntries(Object.entries(size).filter(([, v]) => v)) as Record<string, number> } : {}), ...(old?.fairing === false ? { fairing: false } : {}), ...(parts.length ? { craft: parts.map(({ missing: _, ...p }) => p) } : { payload_kg: weight * 1000 }),
      }),
    };
    await runTest("/flights/fly", { project_id: project, plan, mission_id: preset.mission ?? null, et: world !== "earth" && engine ? engine.clock.at(world) : null }, () => here.current);
    setBusy(false);
  };
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Flight</h2>
      {preset.mission ? <p className="hint">{preset.mission.startsWith("own/") ? "For your own programme." : "Prepared for a step of a real programme."} You may change everything; the step is judged by what the flight shows. <button type="button" className="textlink" onClick={() => toProgramme(preset.mission!)}>Back to the step</button></p> : null}
      {old?.assumed?.length ? <details><summary>What is assumed in this plan</summary><ul className="plainlist">{old.assumed.map((a) => <li key={a}>{a}</li>)}</ul></details> : null}
      <label className="field">Kind of flight<select value={profile} onChange={(e) => choose(e.target.value)}>{shelf.profiles.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
      <p className="muted">{kind.about}</p>

      {fleet.length ? <label className="field">It begins<select value={resume} onChange={(e) => { setResume(e.target.value); if (e.target.value) { setProfile("own"); setTouched(true); } }}><option value="">On a launch pad</option>{fleet.map((c) => <option key={c.id} value={c.id}>With {c.name}, {c.ground ? "standing on" : "in orbit around"} {c.body === "earth" ? "the Earth" : c.body === "moon" ? "the Moon" : "Mars"}</option>)}</select></label> : null}

      {!resume ? (
        <>
          <h3>Rocket</h3>
          <label className="field">Which<select value={ship} onChange={(e) => pick(e.target.value)}>
            {designs.some((d) => d.latest?.properties.facts.stages) || !rocket ? <optgroup label="Your designs">{designs.filter((d) => d.latest?.properties.facts.stages && !d.latest.properties.facts.space_only).map((d) => <option key={d.id} value={`version:${d.latest!.id}`}>{d.name}, version {d.latest!.number}</option>)}{!rocket && !own ? <option value={ship}>The one standing there</option> : null}</optgroup> : null}
            <optgroup label="Real rockets">{shelf.rockets.filter((r) => !r.problem).map((r) => <option key={r.id} value={`register:${r.id}`}>{r.name} ({STATE[r.status ?? ""] ?? r.status})</option>)}</optgroup>
            {openOnes?.rockets.some((r) => r.latest) || mine ? <optgroup label="Completed by you">{(openOnes?.rockets ?? []).filter((r) => r.latest).map((r) => <option key={r.id} value={mine?.rocket === r.id ? ship : `completed:${r.id}:${r.latest!.id}`}>{r.name}, your version{mine?.rocket === r.id && mine.id !== r.latest!.id ? "" : ` ${r.latest!.number}`}</option>)}</optgroup> : null}
          </select></label>
          {openOnes?.rockets.some((r) => r.open) ? <p className="muted">{openOnes.rockets.filter((r) => r.open).length} more rockets of the register have open parts. <button type="button" className="textlink" onClick={() => game().set({ completing: "" })}>Complete one of them</button></p> : null}
          {rocket?.held_kg && !mine ? <label className="tick"><input type="checkbox" checked={!bare} onChange={(e) => setBare(!e.target.checked)} />With the {mass(rocket.held_kg)} that its makers hold back</label> : null}
          {rocket ? (
            <p className="muted">{[rocket.who, rocket.height_m && `${num(rocket.height_m, 1)} m tall`, rocket.payload_leo_kg ? `${mass(rocket.payload_leo_kg)} to low orbit as published` : "payload not published"].filter(Boolean).join(" · ")}. Stage figures: <Label kind={mine ? "Entered" : (BASIS[rocket.basis ?? "not_published"] ?? "Estimate")} />{mine ? <> partly by you. <button type="button" className="textlink" onClick={() => game().set({ completing: rocket.id })}>See its parts</button></> : null} <button type="button" className="textlink" onClick={() => game().set({ selection: { type: "industry", id: rocket.id } })}>See its entry</button></p>
          ) : null}
          {mayLand.length && world === "earth" ? mayLand.map((b) => (
            <div key={b.stage}>
              <label className="field">{b.name} afterwards<select value={back[b.stage] ?? ""} disabled={fault !== null} onChange={(e) => { const n = { ...back }; if (e.target.value) n[b.stage] = e.target.value; else delete n[b.stage]; setHoming(n); }}>
                {b.to.map((x) => <option key={x} value={x}>{b.by === "tower" ? "Is caught by the launch tower" : b.by === "net" ? "Is caught by a net on a ship" : LANDS[x]![0]}</option>)}<option value="">Is used up and falls back</option>
              </select></label>
              <p className="muted">{back[b.stage] ? `${b.by === "legs" ? LANDS[back[b.stage]!]![1] : ""} ${b.note}` : "All its propellant goes into the climb."} {back[b.stage] ? <Label kind="Calculated" /> : null}</p>
            </div>
          )) : null}
          {offer?.boosters.length ? <ThingsFields offer={{ ...offer, capsules: [] }} chosen={things} onChange={setThings} own={ship.startsWith("version:")} /> : null}
          <PlaceField label="From" pads worlds={["earth", "moon", "mars"]} first={rocket?.pads} value={pad} onChange={setPad} />
          <When world={world} pad={pad} night={night} />
          {world !== "earth" ? null : over ? (
            <>
              <label className="field">Wind above the pad<select value={blows} disabled={fault !== null} onChange={(e) => setWind(e.target.value as Winds)}>
                {(["middling", "strong", "strongest"] as const).map((k) => <option key={k} value={k}>{SHORT[k]}: {num(over.days[k]!.off)} m/s off average</option>)}
                <option value="usual">{WINDS.usual}</option><option value="none">{WINDS.none}</option>
              </select></label>
              <p className="muted">{fault !== null ? "A failure is tested in still air." : blows === "none" ? "As if the air stood still at every height, which never happens." : blows === "usual" ? <>The average of {num(over.soundings)} soundings of {over.from} to {over.to}. <Label kind="Real" /></> : <>As a weather balloon from {over.station}, {num(over.km)} km away, measured it on {day(over.days[blows]!.date)}, up to {num(over.days[blows]!.fastest)} m/s at {num(over.days[blows]!.at / 1000)} km. The climb is planned for the average December wind and then flown in this one. What loads the rocket is how far the two lie apart, so the days are ranked by that and not by their strength. <Label kind="Real" /></>}</p>
            </>
          ) : <p className="muted">No soundings of weather balloons are at hand for this place. The rocket climbs in still air.</p>}

          <h3>It carries</h3>
          {parts.length ? null : <Slider label="A weight without form" unit="t" value={weight} min={0} max={Math.max(20, Math.ceil(((rocket?.payload_leo_kg ?? 20000) * 1.5) / 1000))} step={0.5} onChange={setWeight} />}
          <Parts parts={parts} onChange={setParts} crafts={shelf.craft} finished={finished} designs={designs.filter((d) => d.latest && !d.latest.properties.facts.own_works && d.latest.properties.facts.mass_kg).map((d) => ({ id: d.latest!.id, name: d.name, kg: d.latest!.properties.facts.mass_kg! }))} />
          {shaped.without?.length ? <p className="muted">The rocket flies without: {shaped.without.join(", ")}.</p> : null}
          {shaped.ship ? <p className="muted">The last stage goes on as a craft of its own, called {shaped.ship.name ?? "Ship"}.</p> : null}
          <p className="muted">{mass(load)} on top of the rocket.{gaps.length ? " Figures that nobody has published stay empty. Enter a value of your own to fly it; it is marked Entered." : ""}</p>
          {offer?.capsules.length ? <ThingsFields offer={{ ...offer, boosters: [], ship: null, pad: null }} chosen={things} onChange={setThings} own={false} /> : null}
          {under ? <><SizeFields size={size} onChange={setSize} judged={judged} />{judged ? <FitView j={judged} brief /> : null}</> : null}
        </>
      ) : null}

      {kind.needs.includes("target") ? <label className="field">Dock with<select value={target} onChange={(e) => setTarget(e.target.value)}>{shelf.stations.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}{fleet.filter((c) => c.body === "earth" && c.path).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label> : null}
      {kind.needs.includes("site") ? <PlaceField label="Landing place" worlds={[kind.world]} value={site} onChange={setSite} /> : null}

      <h3>Steps after lift-off</h3>
      {!resume ? <div className="part-body"><Num label="First orbit, height" unit="km" value={orbit.height_km} hint="usual" onChange={(v) => { setTouched(true); setOrbit({ ...orbit, height_km: v }); }} />{orbit.high_km ? <Num label="Its far side" unit="km" value={orbit.high_km} onChange={(v) => { setTouched(true); setOrbit({ ...orbit, high_km: v }); }} /> : null}<Num label={<Term id="inclination">Inclination</Term>} unit="°" value={orbit.inclination} hint="lowest" onChange={(v) => { setTouched(true); setOrbit({ ...orbit, inclination: v }); }} /></div> : null}
      <Steps steps={steps} shelf={shelf} names={names} others={waiting.map(nameOf)} onChange={(s) => { setTouched(true); setSteps(s); }} />
      {touched && profile !== "own" ? <Button small kind="quiet" onClick={() => setTouched(false)}>Propose the usual steps again</Button> : null}
      {error ? <p className="note bad">{error.message}</p> : null}
      {say.map((x) => <p key={x} className="hint">{x}</p>)}

      <ObjectiveFields value={goals} onChange={setGoals} />
      {sheet?.lines.length ? <CareFields sheet={sheet} care={care} onChange={setCare} /> : null}

      <Num label="People on board" unit="" value={crew} onChange={(v) => setCrew(Math.max(0, Math.round(v ?? 0)))} />

      <details>
        <summary>More</summary>
        <div className="part-body">
          <label className="field">Name of this flight<input value={name} maxLength={80} placeholder="Given by itself" onChange={(e) => setName(e.target.value)} /></label>
          {fleet.length || shelf.stations.length ? <label className="field">Others that take part<select value="" onChange={(e) => e.target.value && setOthers([...new Set([...others, e.target.value])])}><option value="">Add…</option>{shelf.stations.map((s) => <option key={s.id} value={`station:${s.id}`}>{s.name}</option>)}{fleet.filter((c) => c.id !== resume).map((c) => <option key={c.id} value={`craft:${c.id}`}>{c.name}</option>)}</select></label> : null}
          {others.map((o) => <div key={o} className="run"><span>{nameOf(o)}</span><IconButton label={`Leave out ${nameOf(o)}`} onClick={() => setOthers(others.filter((x) => x !== o))}><Trash2 size={14} /></IconButton></div>)}
          {!resume ? <label className="field">Failure to test<select value={fault !== null ? String(fault) : cause ? `${cause.cause}/${cause.stage}` : ""} onChange={(e) => { const [what, at] = e.target.value.split("/"); if (at === undefined) { setCause(null); setFault(what === "" ? null : +what!); } else { setFault(null); setCause({ cause: what!, stage: +at, at: cause?.at ?? 0.5, size: cause?.size ?? 1 }); } }}><option value="">None</option>{all.map((n, i) => ((rocket?.stages[i]?.role ?? (own?.latest?.properties.facts.stages?.[i]?.drops === "boosters" ? "booster" : "")) === "booster" ? null : <option key={n} value={i}>One engine stops: {n}</option>))}{sheet?.lines.filter((l) => !l.craft).map((l) => l.at.map((i, k) => <option key={`${l.id}/${i}`} value={`${l.id}/${i}`}>{l.name}{l.at.length > 1 ? `: ${l.where[k]}` : ""}</option>))}</select></label> : null}
          {fault !== null ? <Slider label="It stops after this much of the burn" unit="%" value={share} min={1} max={99} step={1} onChange={setShare} /> : null}
          {cause ? <><Slider label="It begins after this much of the burn" unit="%" value={cause.at * 100} min={0} max={95} step={1} onChange={(v) => setCause({ ...cause, at: v / 100 })} /><Slider label="How strong it is, against the usual" unit="%" value={cause.size * 100} min={70} max={130} step={5} onChange={(v) => setCause({ ...cause, size: v / 100 })} /><p className="muted">You know this cause. No investigation is opened, and the type is not grounded.</p></> : null}
          {sheet?.craft || ill ? <label className="field">Failure of the craft<select value={ill?.cause ?? ""} onChange={(e) => setIll(e.target.value ? { cause: e.target.value, at: ill?.at ?? 0.5, size: ill?.size ?? 1 } : null)}><option value="">None</option>{sheet?.lines.filter((l) => l.craft).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></label> : null}
          {ill ? <>{["blocked", "restart"].includes(ill.cause) ? <Slider label="It begins after this much of the burn" unit="%" value={ill.at * 100} min={5} max={95} step={1} onChange={(v) => setIll({ ...ill, at: v / 100 })} /> : null}<Slider label="How strong it is, against the usual" unit="%" value={ill.size * 100} min={70} max={130} step={5} onChange={(v) => setIll({ ...ill, size: v / 100 })} /><p className="muted">{sheet?.lines.find((l) => l.id === ill.cause)?.how ?? "This plan has no step in which that can go wrong."} You know this cause, so no investigation is opened.</p></> : null}
        </div>
      </details>
      <div className="foot">{stop && !busy ? <InTheWay stop={stop} /> : null}<div className="actions"><Button kind="main" busy={busy} disabled={!ready || !!stop} title={stop?.text ?? "The flight counts: it uses its booster and its pad, and what it leaves stays"} onClick={() => void go(false)}>{busy ? "Calculating the flight" : "Fly it"}</Button>{busy ? null : <Button disabled={!ready} title="Nothing is used up and nothing stays" onClick={() => void go(true)}>Calculate beforehand</Button>}</div></div>
      {busy ? <Under /> : null}
    </>
  );
}

/** How far the calculation is. */
function Under() {
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs"), refetchInterval: 1500 });
  const [now, setNow] = useState(0);
  useEffect(() => { const from = performance.now(); const t = setInterval(() => setNow((performance.now() - from) / 1000), 500); return () => clearInterval(t); }, []);
  const job = jobs.find((j) => j.kind === "flight" && works(j));
  return (
    <div className="job"><span className="spin" /><div>{job?.message ?? "Waiting"}<small>{num((job?.progress ?? 0) * 100)} %, {num(now)} seconds so far. To orbit it takes some seconds, to the Moon up to a minute or more. You can look around or close this page: it goes on, and the flight then stands under Test.</small><span className="progress"><i style={{ width: `${(job?.progress ?? 0) * 100}%` }} /></span></div>{job ? <Button small kind="quiet" onClick={() => void attempt(() => remove(`/jobs/${job.id}`))}>Stop</Button> : null}</div>
  );
}

/** The hour at which it leaves: the Earth stands in daylight, the Moon and Mars go by their own clocks. */
function When({ world, pad, night }: { world: string; pad: PlaceRef | null; night: boolean }) {
  const engine = useGame((s) => s.engine);
  const { data: held } = useHoldings();
  const lon = pad?.longitude ?? held?.places.find((s) => s.id === pad?.site)?.longitude ?? 0;
  const et = engine?.clock.at(world) ?? 0;
  const { data } = useQuery({ queryKey: ["hour", world, lon.toFixed(3), Math.round(et / 60)], queryFn: () => get<{ hour: number }>(`/clock?body=${world}&lon=${lon}&et=${et}`), placeholderData: (o) => o, enabled: world !== "earth" });
  return <p className="muted">{world === "earth" ? `31 December 2026, by ${night ? "night" : "day"}. The night button is at the bottom.` : `31 December 2026${data ? `, ${hour(data.hour)} local solar time. To leave at another hour, go there and turn the clock at the bottom.` : ""}`}</p>;
}

// -- what came of it ---------------------------------------------------------------------------------------------------------------------

interface Gale { day: Winds; station: string; km: number; soundings: number; years: [number, number]; date: string | null; source: string; url: string; at_s: number; at_m: number; speed: number; angle: number; greatest_angle: number; load: number; load_lag: number; beyond: number; of: number; least_break: number; drift_m: number; gain_kg: number; profile: { height: number[]; east: number[]; north: number[]; usual_east: number[]; usual_north: number[] } }
interface Swing { greatest: number; at_s: number; gust: number; gust_at_s: number; gust_ms: number; gust_load: number; gust_beyond: number; of: number; limit: number | null; limit_basis: string | null; engine: string | null; t: number[]; deg: number[]; deg_gust: number[] }
interface Liftoff { wind: number; from_deg: number; aside_m: number; aside_gusty_m: number; at_100_s: number; lean: boolean; stands: number; towers: { name: string; still: number; least: number; at_s: number; past_s: number | null; top_m: number; gusty: number; basis: string }[] }
type Full = FlightFile & { safety?: Judgement | null; debris?: Debris | null; marks?: { wind?: Gale; docking?: Docking[]; swing?: Swing; liftoff?: Liftoff; standing?: Standing };  ledger: { what: string; part: string; speed_ms: number; burnt_kg: number; seconds: number; t: number; left_kg: number; spare_ms: number }[]; notes: string[]; turn?: unknown };
const WORLDS: Record<string, string> = { earth: "the Earth", moon: "the Moon", mars: "Mars", sun: "the Sun" };
/** Time since lift-off, as mission control says it. */
export const since = (t: number): string => {
  const a = Math.abs(Math.round(t));
  const d = Math.floor(a / 86400);
  const two = (v: number): string => String(v).padStart(2, "0");
  return `T${t < 0 ? "−" : "+"}${d ? `${d} d ` : ""}${two(Math.floor((a % 86400) / 3600))}:${two(Math.floor((a % 3600) / 60))}:${two(a % 60)}`;
};
const clock = (t: number[]): { at: number[]; text: (v: number) => string; name: string } => {
  const long = (t.at(-1) ?? 1) - (t[0] ?? 0);
  const one = long < 180 ? 1 : long < 10800 ? 60 : 3600;
  return { at: ticks((t[0] ?? 0) / one, (t.at(-1) ?? 1) / one, 6).map((v) => v * one), text: (v) => num(v / one, 1), name: one === 1 ? "seconds" : one === 60 ? "minutes" : "hours" };
};

export function FlightResult({ t }: { t: Test }) {
  const file = t.files["flight.json"];
  const { data: f } = useQuery({ queryKey: ["file", file], queryFn: () => get<Full>(`/files/${file}`), enabled: !!file, staleTime: Infinity });
  const { data: asides = [] } = useQuery({ queryKey: ["tests", "aside"], queryFn: () => get<string[]>("/flights/aside") });
  const { data: fleet = [] } = useFleet();
  const [busy, setBusy] = useState("");
  const off = asides.includes(t.id);
  const again = async (body: object, tag: string): Promise<void> => {
    setBusy(tag);
    await runTest(`/tests/${t.id}/again`, body);
    setBusy("");
  };
  const plays = useMemo(() => (f?.stretches ?? []).filter((s) => s.height && s.t.length > 3 && ["climb", "ascent", "descent", "entry"].includes(s.kind)), [f]);
  const left = fleet.filter((c) => c.flight === t.id);
  const watch = async (at?: number): Promise<void> => { await playFlight(t.id, at); };
  return (
    <>
      {t.outcome === "not_allowed" ? <p className="hint">It stayed on the ground. What was calculated is kept; it used nothing and left nothing.</p> : t.setup.trial ? <p className="hint">Calculated beforehand on {dayName(t.setup.day ?? 0)}. It used nothing and left nothing. <button type="button" className="textlink" onClick={() => game().set({ testId: null, launch: { plan: { wind: "none", ...(t.setup.plan as PlanSpec), trial: undefined }, ...(t.mission_id?.includes("#") ? { mission: t.mission_id } : {}) } })}>Prepare the flight itself</button></p> : t.lock.things ? <Used things={t.lock.things as Record<string, unknown>} day={t.setup.day ?? 0} /> : null}
      {t.mission_id?.includes("#") ? <Button className="wide" onClick={() => toProgramme(t.mission_id!)}>Back to the programme, to assess it</Button> : null}
      {f?.stretches.length ? <Button kind="main" className="wide" onClick={() => void watch()}><Play size={16} />Watch it</Button> : null}
      {f?.safety ? <SafetyView j={f.safety} open={!!f.safety.refused.length} /> : null}
      {f?.debris ? <DebrisView d={f.debris} /> : null}
      {t.metrics.objectives?.length ? <Scores rows={t.metrics.objectives} /> : null}
      {t.files["readings.json"] ? <FlightReadings flight={t.id} /> : null}
      {t.lock.vehicle && f?.climb ? <WatchedList flight={t.id} /> : null}
      {t.assessment.warnings.length ? <details open={t.verdict !== "holds"}><summary>Notes of the calculation</summary><ul>{t.assessment.warnings.map((w) => <li key={w}>{w}</li>)}</ul></details> : null}
      {t.lock.fit && t.lock.fit.state !== "none" ? <details className="fits"><summary>Does it fit?</summary><FitView j={t.lock.fit as Judged} /></details> : null}
      {f?.ledger.length ? (
        <section>
          <h3>Burns in space</h3>
          <ul className="ledger">{f.ledger.map((b, i) => <li key={i}><button type="button" title="Watch from here" onClick={() => void watch(b.t - 6)}><b>{b.what}</b><small>{b.part}, {since(b.t)}</small><dl><div><dt><abbr title="Change of speed">Δv</abbr></dt><dd>{num(b.speed_ms, b.speed_ms < 100 ? 1 : 0)} m/s</dd></div><div><dt>Lasts</dt><dd>{span(b.seconds)}</dd></div><div><dt>Used</dt><dd>{mass(b.burnt_kg)}</dd></div><div><dt>Spare</dt><dd>{num(b.spare_ms)} m/s</dd></div></dl></button></li>)}</ul>
          <p className="muted"><Term id="dv">Δv</Term> is the change of speed; Spare is what the remaining propellant would still give. <Label kind="Calculated" /></p>
        </section>
      ) : null}
      {f?.events.length ? (
        <section>
          <h3>What happened, and when</h3>
          <ol className="events">{f.events.map((e, i) => <li key={i}><button type="button" title="Watch from here" onClick={() => void watch(Math.max(-9, e.t - 6))}><time>{since(e.t)}</time><span>{e.what}</span></button></li>)}</ol>
        </section>
      ) : null}
      {(f?.climb?.dropped ?? []).filter((d) => d.home).map((d) => {
        const h = d.home!;
        const x = d.t.map((v) => v + d.t0);
        return (
          <section key={`${d.part}-${d.which}`}>
            <h3>{h.stage}, on its way back</h3>
            <div className="facts"><dl>
              <div><dt>Landing place</dt><dd>{h.to === "sea" ? "A ship at sea" : h.to === "far" ? "On land, down-range" : h.place}</dd></div>
              <div><dt>Coordinates</dt><dd>{num(Math.abs(h.latitude), 3)}° {h.latitude < 0 ? "south" : "north"}, {num(Math.abs(h.longitude), 3)}° {h.longitude < 0 ? "west" : "east"}</dd></div>
              <div><dt>Propellant kept for it</dt><dd>{num(h.used_kg / 1000, 1)} t</dd></div>
              <div><dt>Highest point</dt><dd>{num(h.top_m / 1000, 0)} km</dd></div>
              <div><dt>Speed at touchdown</dt><dd>{num(h.touch_ms, 1)} m/s</dd></div>
            </dl></div>
            <Chart title="Height above the landing place" unit="km" x={x} courses={[{ name: "Height", y: d.height!.map((v) => v / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(x)} />
            <Chart title="Speed over the ground" unit="km/s" x={x} courses={[{ name: "Speed", y: d.speed!.map((v) => v / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(x)} />
            <p className="muted"><Label kind="Calculated" /> {f?.marks?.wind ? "in the wind of the day" : "in still air"}, and without the lift that the real stage draws from its body and its fins.</p>
          </section>
        );
      })}
      {(f?.marks?.docking ?? []).map((d) => <Docked key={d.t} d={d} />)}
      {f?.marks?.standing ? <Stands s={f.marks.standing} /> : null}
      {f?.aboard ? <People a={f.aboard} /> : null}
      {f?.signal ? <Heard s={f.signal} /> : null}
      {f?.marks?.liftoff ? <Rising l={f.marks.liftoff} /> : null}
      {f?.marks?.wind ? <Blown w={f.marks.wind} climb={f.stretches[0]!} /> : null}
      {f?.marks?.swing ? <Held s={f.marks.swing} /> : null}
      {plays.map((s, i) => (
        <section key={i}>
          <h3>{s.name}</h3>
          <Chart title={s.kind === "climb" ? "Height above the pad" : `Height above ${WORLDS[s.world]}`} unit="km" x={s.t} courses={[{ name: "Height", y: s.height!.map((v) => (v - (s.kind === "climb" ? s.height![0]! : 0)) / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} />
          <Chart title={s.frame === "stars" || s.kind === "climb" ? "Speed relative to the stars" : "Speed over the ground"} unit="km/s" x={s.t} courses={[{ name: "Speed", y: s.speed.map((v) => v / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} />
          {s.g ? <Chart title="Acceleration felt on board" unit="g" x={s.t} courses={[{ name: "Acceleration", y: s.g }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} /> : null}
          {s.q && Math.max(...s.q) > 100 ? <Chart title="Dynamic pressure" unit="kPa" x={s.t} courses={[{ name: "Pressure", y: s.q.map((v) => v / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} /> : null}
          {s.heat ? <Chart title="Heat flow at the nose" unit="kW/m²" x={s.t} courses={[{ name: "Heat", y: s.heat.map((v) => v / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} /> : null}
        </section>
      ))}
      {left.length ? (
        <section>
          <h3>What remains</h3>
          {left.map((c) => <button type="button" key={c.id} className="link" onClick={() => { if (c.ground) visit(c.body, c.ground.lat, c.ground.lon, 120, 60); else game().engine?.visitCraft(c.id); game().set({ selection: { type: "craft", id: c.id } }); }}>{c.name}<small>{c.ground ? `on ${WORLDS[c.body]}` : `${distance(c.orbit!.low_m)} by ${distance(c.orbit!.high_m)} above ${WORLDS[c.body]}`}</small></button>)}
          <p className="muted">It is really there from now on, and later flights can use it.</p>
        </section>
      ) : null}
      <div className="actions">
        <Button kind="quiet" onClick={() => game().set({ testId: null, launch: { plan: { wind: "none", ...(t.setup.plan as PlanSpec) }, ...(t.mission_id?.includes("#") ? { mission: t.mission_id } : {}) } })}><Plus size={15} />Change something</Button>
        <Button kind="quiet" busy={busy === "same"} onClick={() => void again({}, "same")}><RotateCw size={15} />Calculate it again</Button>
        {t.lock.vehicle?.version_id ? <Button kind="quiet" busy={busy === "new"} onClick={() => void again({ newest: true }, "new")}>With the newest version</Button> : null}
        {t.verdict === "holds" && !t.setup.trial ? <Button kind="quiet" title="A flight set aside was only a trial: what it left does not count, and what it used is there again" onClick={() => void attempt(async () => { await post(`/tests/${t.id}/aside`, { aside: !off }); await refresh("tests", "fleet"); })}>{off ? "Let it count again" : "Set it aside as a trial"}</Button> : null}
      </div>
      {f?.stretches.length ? (
        <p className="muted">For other programs: <a href={`/api/tests/${t.id}/export/table`} download>the whole way as a table (CSV)</a> or <a href={`/api/tests/${t.id}/export/orbit`} download title="CCSDS Orbit Ephemeris Message, version 2.0">as an orbit file (OEM)</a>, the format professional flight programs read.</p>
      ) : null}
      {f ? <div className="actions"><ExportButton what="flight" id={t.id} /></div> : null}
      {off ? <p className="hint">{t.setup.trial ? "This was calculated beforehand. Nothing was used up, and nothing of it stays." : "This flight is set aside. What it left behind does not count."}</p> : null}
    </>
  );
}

/** The single things that a flight used. */
function Used({ things, day }: { things: Record<string, unknown>; day: number }) {
  const { data } = useYard();
  if (!data) return null;
  const ids = [...((things.boosters ?? []) as { ids: string[] }[]).flatMap((b) => b.ids), things.capsule, things.ship, things.pad].filter((x): x is string => !!x && x !== "new");
  const names = ids.map((id) => data.things.find((x) => x.id === id)?.name).filter(Boolean);
  return <p className="muted">Flown on {dayName(day)}{names.length ? ` with ${names.join(", ")}` : ""}. <button type="button" className="textlink" onClick={() => game().set({ mode: "fleet", open: true })}>What becomes of them</button></p>;
}

/** The last way to a port, and the first touch against what the mechanism bears. */
function Docked({ d }: { d: Docking }) {
  const span = (v: number): string => (v < 90 ? `${num(v)} min` : `${num(v / 60, 1)} h`);
  const [low, high] = d.limits.closing;
  const x = d.escape.map((e) => e[3]);
  const risky = d.escape.filter((e) => e[0] > 60);
  const back = risky.filter((e) => e[1] < 60);
  const minutes = (v: number): string => `after ${num(v, 1)} min`;
  const axis = (v: number[]) => ({ at: ticks(0, v.at(-1)!, 5), text: (t: number) => num(t), name: "min" });
  return (
    <section>
      <h3>Docking with {d.name}</h3>
      <p className="muted">{d.way}</p>
      <Chart title="Distance from the port" unit="m" x={d.speed_t} courses={[{ name: "Distance", y: d.far }]} along={minutes} times={axis(d.speed_t)} />
      <Chart title="Speed against the other craft" unit="m/s" x={d.speed_t} courses={[{ name: "Speed", y: d.speed }]} along={minutes} times={axis(d.speed_t)} />
      <table className="touch">
        <thead><tr><th>{d.arm ? "When the arm takes it" : "First touch"}</th><th>Calculated</th><th>Limit</th></tr></thead>
        <tbody>
          <tr><td>Closing speed</td><td>{num(d.found.closing * 100, 1)} cm/s</td><td>{d.arm ? `${num(high * 100, 1)} cm/s` : `${num(low * 100)} to ${num(high * 100)} cm/s`}</td></tr>
          <tr><td>Beside the middle</td><td>{num(d.found.aside * 100, 1)} cm</td><td>{num(d.limits.aside * 100)} cm</td></tr>
          <tr><td>Sideways</td><td>{num(d.found.sideways * 100, 1)} cm/s</td><td>{num(d.limits.sideways * 100, 1)} cm/s</td></tr>
        </tbody>
      </table>
      <p className="muted"><a href={d.url} target="_blank" rel="noreferrer">{d.mechanism}</a>. {d.note}{d.known ? "" : " Which mechanism this ship really has is not published; this one stands in for it."}</p>
      <div className="facts"><dl>
        <div><dt>Time for the last way</dt><dd>{span(d.minutes)}</dd></div>
        <div><dt><Term id="dv">Change of speed</Term> by the small thrusters</dt><dd>{num(d.spent_ms, 1)} m/s</dd></div>
        <div><dt>Propellant for it</dt><dd>{num(d.kg)} kg in {num(d.pulses)} pulses</dd></div>
        <div><dt>{d.arm ? "Bolted on" : "Hooks closed"}</dt><dd>{span(d.closed_min)} later</dd></div>
        {d.open_min ? <div><dt>Hatch opened, usually</dt><dd>{span(d.open_min)} after the touch</dd></div> : null}
      </dl></div>
      <Chart title="Nearest distance within a day, if every thruster failed" unit="m" x={x} courses={[{ name: "Nearest", y: d.escape.map((e) => e[1]) }]} along={minutes} times={axis(x)} />
      <p className="muted">{risky.length ? back.length ? `From ${back.length} of ${risky.length} places farther than 60 m from the port it would drift back to within 60 m of it: there it needs a thruster that still works, to turn away.` : "From no place farther than 60 m from the port would it drift back to within 60 m of it." : ""} {d.jets} <Label kind="Calculated" /></p>
    </section>
  );
}

interface Standing { name: string; wide: number; high: number; falls_at: number; down: number; slope: number | null; over_m?: number; aside?: number; stands?: boolean; stone: number; stones: Record<string, { count: number; odds: number; said: string }> }

/** Whether it stays upright where it has landed. */
function Stands({ s }: { s: Standing }) {
  const odds = (v: number): string => (v < 0.001 ? "less than 1 in 1,000" : v < 0.1 ? `1 in ${num(1 / v)}` : `${num(v * 100)} %`);
  return (
    <section>
      <h3>Standing at the landing place</h3>
      <div className="facts"><dl>
        <div><dt>Slope of the ground{s.over_m ? ` over ${num(s.over_m)} m` : ""}</dt><dd>{s.slope === null ? "Not known" : `${num(s.slope, 1)}°`}</dd></div>
        <div><dt>It falls over by itself from</dt><dd>about {num(s.falls_at)}°</dd></div>
        {s.aside !== undefined ? <div><dt>Speed to the side it bears there</dt><dd>{num(s.aside, 1)} m/s</dd></div> : null}
        {Object.entries(s.stones).map(([k, v]) => <div key={k}><dt>Odds of a stone higher than {num(s.stone * 100)} cm below it, {v.said}</dt><dd>{odds(v.odds)}</dd></div>)}
      </dl></div>
      <p className="muted"><Label kind="Calculated" /> {s.name} is taken as a stiff body, {num(s.high, 1)} m high and {num(s.wide, 1)} m wide, with its centre of mass at 45 % of its height. That share is an assumption, because the real one is not published; a craft whose legs reach farther out than its body stands more firmly. Smaller hollows and slopes than the map shows are not in it.</p>
    </section>
  );
}

/** Supplies and radiation. */
function People({ a }: { a: Aboard }) {
  const both = ([x, y]: [number, number]): string => (num(x, 1) === num(y, 1) ? num(x, 1) : `${num(x, 1)} to ${num(y, 1)}`);
  return (
    <section>
      <h3>The people on board</h3>
      <p className="muted">{num(a.crew)} {a.crew === 1 ? "person" : "people"} for {num(a.days, 1)} days{a.days - a.own_days > 0.05 ? `, ${num(a.days - a.own_days, 1)} of them at a station that feeds them` : ""}.</p>
      {a.ship ? <p className={a.ship.enough ? "muted" : "hint bad"}>{a.ship.name} was built for {num(a.ship.person_days)} days of one person. This flight uses {num(a.ship.used, 1)}{a.ship.enough ? "." : ": more than it can supply."}</p> : null}
      <div className="facts"><dl>
        <div><dt>Oxygen breathed</dt><dd>{num(a.needs.oxygen_kg, 1)} kg</dd></div>
        <div><dt>Water drunk</dt><dd>{num(a.needs.water_kg, 1)} kg</dd></div>
        <div><dt>Food, with the water in it</dt><dd>{num(a.needs.food_kg, 1)} kg</dd></div>
        <div><dt>Carbon dioxide to be removed</dt><dd>{num(a.needs.carbon_kg, 1)} kg</dd></div>
      </dl></div>
      <table className="touch">
        <thead><tr><th><Term id="dose">Radiation</Term></th><th>Days</th><th>mSv for each person</th></tr></thead>
        <tbody>
          {a.parts.map((p) => <tr key={p.where}><td>{p.where[0]!.toUpperCase() + p.where.slice(1)}</td><td>{num(p.days, 1)}</td><td>{both(p.msv)}</td></tr>)}
          {a.belts ? <tr><td>Through the radiation belts, {a.belts === 1 ? "once" : a.belts === 2 ? "twice" : `${a.belts} times`}</td><td>–</td><td>{both([a.belts, a.belts * 2.05])}</td></tr> : null}
          <tr><td><b>Together</b></td><td>{num(a.days, 1)}</td><td><b>{both(a.dose_msv)}</b></td></tr>
        </tbody>
      </table>
      <p className="muted"><Label kind="Calculated" /> NASA allows {num(a.career_msv)} mSv in a whole career. The lower figure is for an active Sun, the higher for a quiet one. A great outburst of the Sun on the way would add {num(a.storm_msv[0])} to {num(a.storm_msv[1])} mSv behind the walls of a capsule; none is invented here.</p>
    </section>
  );
}

const HIDES = { earth: "No station or relay satellite in sight", moon: "Behind the Moon", mars: "Behind Mars", glow: "Glowing air round the craft" };
const NETS: Record<string, string> = { nasa: "Deep Space Network of NASA", esa: "Deep-space antennas of ESA", cnsa: "Deep-space antennas of China" };

/** Who hears the craft on its way, and when nobody does. */
function Heard({ s }: { s: Signal }) {
  const most = Math.max(...s.delay_s);
  const days = s.total_s > 3 * 86400;
  const x = s.t.map((v) => v / (days ? 86400 : 3600));
  const long = s.silent.filter((q) => q.to - q.from >= 5);
  const shown = [...long].sort((a, b) => b.to - b.from - (a.to - a.from)).slice(0, 12).sort((a, b) => a.from - b.from);
  return (
    <section>
      <h3>The signal</h3>
      <p className="muted">{long.length ? `Nobody hears the craft for ${span(long.reduce((a, q) => a + q.to - q.from, 0))} of the ${span(s.total_s)} that were followed.` : "Somebody on Earth hears the craft all the way."} {most > 0.2 ? `At its farthest, a word takes ${most < 90 ? `${num(most, 1)} s` : `${num(most / 60, 1)} min`} one way.` : null}</p>
      {shown.length ? (
        <table className="touch">
          <thead><tr><th>Silent from</th><th>For</th><th>Why</th></tr></thead>
          <tbody>{shown.map((q) => <tr key={q.from}><td>{since(q.from)}</td><td>{span(q.to - q.from)}</td><td>{HIDES[q.why]}</td></tr>)}</tbody>
        </table>
      ) : null}
      {long.length > shown.length ? <p className="muted">The {shown.length} longest of {long.length} are shown.</p> : null}
      {most > 0.2 ? <Chart title="Time that a word takes to the craft" unit={most < 90 ? "s" : "min"} x={x} courses={[{ name: "One way", y: s.delay_s.map((v) => (most < 90 ? v : v / 60)) }]} along={(v) => `after ${num(v, 1)} ${days ? "days" : "h"}`} times={{ at: ticks(0, x.at(-1)!, 5), text: (v) => num(v, x.at(-1)! < 5 ? 1 : 0), name: days ? "days" : "h" }} /> : null}
      {s.networks.length ? (
        <table className="touch">
          <thead><tr><th>Far from the Earth</th><th>In its sight</th></tr></thead>
          <tbody>{s.networks.map((n) => <tr key={n.network} title={n.stations.map((q) => `${q.name}: ${num(q.hours, 1)} h`).join("\n")}><td>{NETS[n.network] ?? n.network}</td><td>{num(n.share * 100, 1)} % of the time</td></tr>)}</tbody>
        </table>
      ) : null}
      <p className="muted"><Label kind="Calculated" /> Within 30,000 km of the Earth&rsquo;s middle three groups of relay satellites listen, farther out the large antennas from 10° above their horizon. Whether a station has time for this craft, and how much data it can pass on, is not calculated.</p>
    </section>
  );
}

const WAY = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];

/** The first seconds beside the tower. */
function Rising({ l }: { l: Liftoff }) {
  return (
    <section>
      <h3>Lift-off beside the tower</h3>
      <p className="muted">{l.wind < 0.5 ? "On this day the air at the pad stood nearly still." : `On this day the wind at the pad blew with ${num(l.wind, 1)} m/s from the ${WAY[Math.round(l.from_deg / 45) % 8]}.`} After {num(l.at_100_s, 1)} s, at 100 m, the rocket stands {num(l.aside_m, 1)} m beside the pad, in gusts half as strong again {num(l.aside_gusty_m, 1)} m.{l.lean ? " It leans 1.25° away from its tower between 1.7 and 9.7 s, as every Saturn V did." : ""}</p>
      {l.towers.length ? (
        <table className="touch">
          <thead><tr><th>Room between rocket and</th><th>On the pad</th><th>Least</th><th>In gusts</th></tr></thead>
          <tbody>{l.towers.map((w, i) => <tr key={i}><td>{w.name}{w.basis === "estimate" ? <small>height estimated</small> : null}</td><td>{num(w.still, 1)} m</td><td>{num(w.least, 1)} m</td><td>{num(w.gusty, 1)} m</td></tr>)}</tbody>
        </table>
      ) : null}
      <p className="muted">Errors of thrust and of the mounting of the engines come on top and are not in it. <Label kind="Calculated" /></p>
    </section>
  );
}

/** How far the engines swing to hold the rocket upright. */
function Held({ s }: { s: Swing }) {
  return (
    <section>
      <h3>Held upright by its engines</h3>
      <p className="muted">The air presses on the nose more than on the tail. Without steering the rocket would turn over within seconds; its engines swing against it.</p>
      <Chart title="Swing of the engines" unit="°" x={s.t} courses={[{ name: "In a gust", y: s.deg_gust }, { name: "Steady", y: s.deg }]} along={(v) => `at ${since(v)}`} times={clock(s.t)} />
      <div className="facts"><dl>
        <div><dt>Greatest swing, steady</dt><dd>{num(s.greatest, 2)}° at {since(s.at_s)}</dd></div>
        <div><dt>In a gust of {num(s.gust_ms, 1)} m/s</dt><dd>{num(s.gust, 2)}° at {since(s.gust_at_s)}</dd></div>
        <div><dt>The engine can swing</dt><dd>{s.limit ? `${num(s.limit, 1)}°${s.limit_basis === "estimate" ? " (estimate)" : ""}` : "not published"}</dd></div>
        <div><dt><Term id="qalpha">Load of the wind</Term> in the gust</dt><dd>{num(s.gust_load / 1000)} kPa·°, beyond {s.gust_beyond} of {s.of} rockets</dd></div>
      </dl></div>
      {s.limit && s.gust > 0.7 * s.limit ? <p className="hint">That is more than two thirds of what the engine can do. A launch team would wait for another day.</p> : null}
      <p className="muted">The gust is NASA's standard for the design of rockets, of a kind that no weather balloon shows. The push of the air is reckoned from the shape, without fins; for the Saturn V it is that of the wind tunnel. <Label kind="Calculated" /></p>
    </section>
  );
}

/** What the wind did to the climb. */
function Blown({ w, climb }: { w: Gale; climb: FlightFile["stretches"][number] }) {
  const p = w.profile;
  const km = p.height.map((h) => h / 1000);
  const fast = (e: number[], n: number[]): number[] => e.map((v, i) => Math.hypot(v, n[i]!));
  const real = w.day !== "usual";
  const q = climb.q!;
  const slant = climb.slant ?? q.map(() => 0);
  const last = q.reduce((n, v, i) => (v > 1000 ? i : n), 0) + 1; // while the air presses
  const first = q.findIndex((v) => v > 3000);
  const t = climb.t.slice(0, last);
  const late = climb.t.slice(first, last);
  return (
    <section>
      <h3>The climb in the wind</h3>
      <p className="muted">{WINDS[w.day]}{w.date ? `: ${day(w.date)}` : ""}. Weather balloons from {w.station}, {num(w.km)} km from the pad, {num(w.soundings)} soundings of December {w.years[0]} to {w.years[1]}. <Label kind="Real" /> <a href={w.url} target="_blank" rel="noreferrer">{w.source}</a></p>
      <Chart title="Wind by height" unit="m/s" x={km} courses={[...(real ? [{ name: "This day", y: fast(p.east, p.north) }] : []), { name: "Average", y: fast(p.usual_east, p.usual_north) }]} along={(v) => `at ${num(v, 1)} km`} times={{ at: ticks(0, 25, 5), text: (v) => num(v), name: "km" }} />
      {real ? <Chart title="Angle of attack, while the air presses" unit="°" x={late} courses={[{ name: "Angle", y: slant.slice(first, last) }]} along={(v) => `at ${since(v)}`} times={clock(late)} /> : null}
      {real ? <Chart title="Load of the wind" unit="kPa·°" x={t} courses={[{ name: "Load", y: t.map((_, i) => (q[i]! * slant[i]!) / 1000) }]} along={(v) => `at ${since(v)}`} times={clock(t)} /> : null}
      {real ? (
        <div className="facts"><dl>
          <div><dt>Presses hardest</dt><dd>{since(w.at_s)}, at {num(w.at_m / 1000, 1)} km</dd></div>
          <div><dt>Wind there</dt><dd>{num(w.speed)} m/s</dd></div>
          <div><dt><Term id="attack">Angle of attack</Term> there</dt><dd>{num(w.angle, 1)}°</dd></div>
          <div><dt><Term id="qalpha">Load of the wind</Term></dt><dd>{num(w.load / 1000)} kPa·°</dd></div>
          <div><dt>With the lag of a real steering</dt><dd>{num(w.load_lag / 1000)} kPa·°</dd></div>
          <div><dt>Carried off its planned way</dt><dd>{num(w.drift_m)} m</dd></div>
          <div><dt>Propellant left, against the plan</dt><dd>{w.gain_kg > 0 ? "+" : ""}{num(w.gain_kg)} kg</dd></div>
        </dl></div>
      ) : null}
      {real ? <p className={w.beyond > 2 ? "hint" : "muted"}>{w.beyond ? `Under this load ${w.beyond} of ${w.of} rockets whose makers state a breaking load might break.` : `Each of ${w.of} rockets whose makers state a breaking load withstands this.`} The weakest of them breaks at {num(w.least_break / 1000)} kPa·°. The limit of this rocket itself is not published. <Label kind="Calculated" /></p> : null}
    </section>
  );
}

export const flightOver = (t: Test): string => `Flight · ${t.lock.site ? t.lock.site.name : t.lock.vehicle?.name} · ${moment(t.created_at)}`;
