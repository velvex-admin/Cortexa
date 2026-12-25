/** Rockets with open parts: what is known stands fast, every gap can be filled, and the published facts answer (D-92). */

import { useQuery } from "@tanstack/react-query";
import { Check, CircleHelp, Puzzle, Rocket, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh, runWork, showEntry } from "./actions";
import { type EntryBrief, type Job, get, post, put } from "./api";
import { moment, num } from "./format";
import { Status } from "./Industry";
import { game, useGame } from "./store";
import { Term } from "./terms";
import { Button, IconButton } from "./ui";

interface Slot { id: string; stage: number; key: string; name: string; unit: string; state: "open" | "estimate"; value: number | null; text: string; from: string; estimate: string; note: string; ever: [number, number]; ever_text: [string, string]; why: string; left: [number, number] | null; left_text: [string, string] | null; sure: [number, number] | null; told: number | null }
interface Known { key: string; name: string; text: string; basis: string; note: string; source: string }
interface StageRow { name: string; role: string; count: number; engines: number; engine: string; engine_id: string; propellants: string; known: Known[]; share: number }
interface Fact { id: string; name: string; published: string; calculated: string; state: "agrees" | "doubtful" | "contradicts" | "unknown"; means: string; slot: string }
interface TrustRow { key: string; name: string; count: number; accepted: number; inside: number; noticed: { name: string; count: number }[] }
interface Trust { rows: TrustRow[]; count: number; rockets: number; accepted: number; inside: number; left_out: string[] }
interface Kept { id: string; number: number; message: string; created_at: string; values: Record<string, number>; from: Record<string, string>; same: boolean }
interface Tested { id: string; version_id: string; version: number; created_at: string; summary: string; outcome: string; verdict: string | null; facts: Fact[] | null; loads: Record<string, number> | null }
interface Form {
  entry: EntryBrief; stages: StageRow[]; slots: Slot[]; left: number; facts: Fact[]; verdict: string; summary: string; blocked: string; ignored: string[]; variants: { left: number; tried: number }; suggestion: Record<string, number>; cures: { slot: string; name: string; stage: string; now: string; low: string; high: string; middle: number; way: "less" | "more" }[];
  versions: Kept[]; tests: Tested[]; pad: { name: string; at: string }; trust: Trust; limits: string[]; assumptions: string[];
}
interface Option { id: string; group: string; name: string; why: string; values: Record<string, number>; text: string; fits: "yes" | "no" | "unknown" }
interface Offer { slot: Slot; options: Option[]; trust: TrustRow | null }
export interface OpenRocket extends EntryBrief { open: number; filled: number; estimates: number; versions: number; last: string | null; latest: { id: string; number: number } | null }

const GROUPS: [string, string][] = [["calculated", "Worked out from published figures"], ["built", "Like a real one"], ["engine", "Real engines"], ["own", "Engines of the rocket works"], ["material", "By material"]];
const STATE: Record<string, string> = { agrees: "Agrees", doubtful: "Doubtful", contradicts: "Contradicts", unknown: "Cannot be compared" };
const WORD: Record<string, string> = { incomplete: "Not complete", agrees: "Nothing contradicts it", doubtful: "Doubtful", contradicts: "Not the real one", nothing: "Nobody can say", unsettled: "No answer" };
const ABOUT = { propellant_kg: "propellant", dry_mass_kg: "drymass", thrust_vac_n: "thrust", isp_vac_s: "isp" } as const;
/** Masses in kilograms, thrust in kilonewtons: what a person would type. */
const scale = (unit: string): { by: number; unit: string } => (unit === "N" ? { by: 1000, unit: "kN" } : { by: 1, unit });

export const useOpenRockets = (): { data?: { rockets: OpenRocket[] } } => {
  const project = useGame((s) => s.project);
  return useQuery({ queryKey: ["completing", project], queryFn: () => get<{ rockets: OpenRocket[] }>(`/completing?project_id=${project}`), enabled: !!project, staleTime: 5000 });
};

export function Completing() {
  const id = useGame((s) => s.completing);
  const project = useGame((s) => s.project);
  const { data, error } = useQuery({ queryKey: ["completing", project, id], queryFn: () => get<Form>(`/completing/${id}?project_id=${project}`), enabled: !!id && !!project, staleTime: 0 });
  if (id === null) return null;
  const close = <IconButton label="Close" onClick={() => game().set({ completing: null })}><X size={19} /></IconButton>;
  if (id === "") return <div className="workshop proving"><header><Puzzle size={20} /><h2>Rockets with open parts</h2><span className="gap" />{close}</header><Choose /></div>;
  if (error) return <div className="workshop proving"><header><p className="note bad">{error.message}</p><span className="gap" />{close}</header></div>;
  return data?.entry.id === id ? <Bench key={id} first={data} project={project!} /> : <div className="workshop proving"><header><span className="gap" />{close}</header><span className="spin" /></div>;
}

function Choose() {
  const { data } = useOpenRockets();
  if (!data) return <div className="alone"><span className="spin" /></div>;
  const open = data.rockets.filter((r) => r.open);
  const guessed = data.rockets.filter((r) => !r.open);
  const list = (rows: OpenRocket[]): React.ReactNode => (
    <div className="openlist">{rows.map((r) => (
      <button type="button" key={r.id} onClick={() => game().set({ completing: r.id })}>
        <b>{r.name}</b><Status id={r.status} />
        <small>{r.who}</small>
        <Pieces open={r.open || r.estimates} filled={r.filled} soft={!r.open} />
        <small>{r.open ? `${r.open} open ${r.open === 1 ? "part" : "parts"}${r.filled ? `, ${r.filled} filled` : ""}` : `${r.estimates} estimates`}{r.versions ? ` · version ${r.versions}` : ""}{r.last ? ` · ${WORD[r.last]?.toLowerCase()}` : ""}</small>
      </button>
    ))}</div>
  );
  return (
    <div className="alone wide">
      <p>Everything that is published stands fast. What nobody has published is a gap. For each gap Cortexa recommends parts of real rockets, materials and engines, or takes your own figure, and compares the whole rocket with the published facts. A completed rocket can fly; it is always marked as completed by you.</p>
      <h3>With open parts <small>{open.length}</small></h3>
      {list(open)}
      <h3>Complete, but partly estimated from outside <small>{guessed.length}</small></h3>
      <p className="muted">These fly already. You can replace each estimate and see what the published facts say to it.</p>
      {list(guessed)}
    </div>
  );
}

function Pieces({ open, filled, soft }: { open: number; filled: number; soft?: boolean }) {
  return <span className="jigsaw" aria-hidden="true">{Array.from({ length: Math.min(open, 20) }, (_, i) => <i key={i} className={i < filled ? "in" : soft ? "soft" : ""} />)}</span>;
}

function Bench({ first, project }: { first: Form; project: string }) {
  const [f, setF] = useState(first);
  const [at, setAt] = useState<string>((first.slots.find((s) => s.state === "open" && s.value === null) ?? first.slots[0]!).id);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState("");
  const turn = useRef(0);
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs"), refetchInterval: busy === "test" ? 1500 : false });
  const job = jobs.find((j) => j.kind === "completion" && ["queued", "running"].includes(j.state));
  const values = Object.fromEntries(f.slots.filter((s) => s.value !== null).map((s) => [s.id, s.value!]));
  const origins = Object.fromEntries(f.slots.filter((s) => s.from).map((s) => [s.id, s.from]));
  const open = f.slots.filter((s) => s.state === "open");
  const current = f.versions.find((v) => v.same);
  const none = !Object.keys(values).length;
  const why = f.left ? "Fill every open part first" : none ? "Put in at least one figure of your own first" : "";
  const next = (f.versions.at(-1)?.number ?? 0) + 1;
  const tested = current ? f.tests.find((t) => t.version_id === current.id && t.verdict) : undefined;

  const keep = async (change: Record<string, number | null>, from: string): Promise<void> => {
    const mine = ++turn.current;
    const v: Record<string, number> = { ...values };
    const o: Record<string, string> = { ...origins };
    for (const [k, x] of Object.entries(change)) { if (x === null) { delete v[k]; delete o[k]; } else { v[k] = x; o[k] = from; } }
    const r = await attempt(() => put<Form>(`/completing/${f.entry.id}`, { project_id: project, values: v, origins: o }));
    if (r && mine === turn.current) setF(r);
  };
  const commit = async (): Promise<Kept | null> => {
    const r = await attempt(() => post<Form>(`/completing/${f.entry.id}/versions`, { project_id: project, message }));
    if (!r) return null;
    setF(r);
    setMessage("");
    void refresh("completing");
    return r.versions.find((v) => v.same) ?? null;
  };
  const test = async (): Promise<void> => {
    setBusy("test");
    const v = current ?? (await commit());
    if (v && (await runWork(`/completing/versions/${v.id}/test`, {}, "tests", "chronicle", "jobs"))) setF(await get<Form>(`/completing/${f.entry.id}?project_id=${project}`));
    setBusy("");
  };
  const fly = async (): Promise<void> => {
    setBusy("fly");
    const v = current ?? (await commit());
    setBusy("");
    if (v) game().set({ completing: null, mode: "test", open: true, testId: null, launch: { rocket: f.entry.id, completion: v.id } });
  };
  const back = (v: Kept): void => void keep({ ...Object.fromEntries(f.slots.map((s) => [s.id, null])), ...v.values }, `Version ${v.number}`);
  const slot = f.slots.find((s) => s.id === at) ?? f.slots[0]!;
  return (
    <div className="workshop proving completing">
      <header>
        <Puzzle size={20} />
        <h2><button type="button" className="inline" onClick={() => { game().set({ completing: null }); showEntry(f.entry.id); }}>{f.entry.name}</button></h2>
        {open.length ? <><Pieces open={open.length} filled={open.length - f.left} /><span className="muted">{open.length - f.left} of {open.length} open parts filled</span></> : <span className="muted">{f.slots.length} estimates</span>}
        <span className="gap" />
        {f.versions.length ? <select aria-label="Versions" value={current?.id ?? ""} onChange={(e) => { const v = f.versions.find((x) => x.id === e.target.value); if (v) back(v); }}>{current ? null : <option value="">Changed since version {f.versions.at(-1)!.number}</option>}{[...f.versions].reverse().map((v) => <option key={v.id} value={v.id}>Version {v.number}{v.message ? `: ${v.message}` : ""}</option>)}</select> : null}
        {!current && !f.left && !none ? <><input value={message} maxLength={200} placeholder="What is new in this version?" aria-label="Remark for the version" onChange={(e) => setMessage(e.target.value)} /><Button onClick={() => void commit().then((v) => v && game().say(`Version ${v.number} saved. It can never be changed again.`, "good"))}>Save version {next}</Button></> : null}
        <Button onClick={() => void fly()} busy={busy === "fly"} disabled={!!why || !!busy} title={why}><Rocket size={15} />Fly it</Button>
        <Button kind="main" busy={busy === "test"} disabled={!!why || !!busy || !!tested} title={why || (tested ? "This version has been tested" : "")} onClick={() => void test()}>{busy === "test" ? "Testing" : tested ? "Tested in full" : "Test it in full"}</Button>
        <IconButton label="All rockets with open parts" onClick={() => game().set({ completing: "" })}><Puzzle size={18} /></IconButton>
        <IconButton label="Close" onClick={() => { game().set({ completing: null }); void refresh("completing"); }}><X size={19} /></IconButton>
      </header>
      <nav className="parts stack-of" aria-label="Parts of the rocket">
        {f.slots.filter((s) => s.stage < 0).map((s) => <Gap key={s.id} s={s} on={s.id === at} onPick={() => setAt(s.id)} />)}
        {f.stages.map((s, i) => ({ s, i })).reverse().map(({ s, i }) => (
          <section key={i} className={`piece ${s.role}`}>
            <h3>{s.count > 1 ? `${s.count} × ` : ""}{s.name}</h3>
            <small className="muted">{s.engine_id ? <button type="button" className="inline" onClick={() => { game().set({ completing: null }); showEntry(s.engine_id); }}>{s.engines > 1 ? `${s.engines} × ` : ""}{s.engine}</button> : s.propellants === "solid" ? "Solid motor" : `${s.engines} ${s.engines === 1 ? "engine" : "engines"} without an entry in the register`}</small>
            {f.slots.filter((x) => x.stage === i).map((x) => <Gap key={x.id} s={x} on={x.id === at} onPick={() => setAt(x.id)} />)}
            <dl>{s.known.filter((k) => !["diameter_m", "length_m", "thrust_peak_sl_n"].includes(k.key)).map((k) => <div key={k.key} title={[k.note, k.source].filter(Boolean).join(" ")}><dt>{k.name}</dt><dd>{k.text}<span className={`basis basis-${k.basis}`}>{k.basis === "estimate" ? "E" : k.basis === "measured" ? "M" : "P"}</span></dd></div>)}</dl>
          </section>
        ))}
      </nav>
      <Part key={`${slot.id}`} f={f} slot={slot} values={values} project={project} onPut={(v, from) => void keep(v, from)} onNext={() => { const n = f.slots.find((s) => s.state === "open" && s.value === null && s.id !== slot.id); if (n) setAt(n.id); }} />
      <Answer f={f} tested={tested} going={busy === "test" ? `${job?.message || "It begins"}. ${Math.round((job?.progress ?? 0) * 100)} %. This can take some minutes.` : ""} onFill={() => void keep(f.suggestion, "From a version in which everything agrees")} onClear={() => void keep(Object.fromEntries(f.slots.map((s) => [s.id, null])), "")} onSlot={setAt} />
    </div>
  );
}

function Gap({ s, on, onPick }: { s: Slot; on: boolean; onPick: () => void }) {
  return (
    <button type="button" className={`gapslot ${s.value !== null ? "in" : s.state} ${on ? "on" : ""}`} aria-current={on} onClick={onPick} title={s.from}>
      <span>{s.name}</span><b>{s.value !== null ? s.text : s.state === "estimate" ? s.estimate : "open"}</b>
      <i className={`basis basis-${s.value !== null ? "entered" : s.state === "estimate" ? "estimate" : "not_published"}`}>{s.value !== null ? "Y" : s.state === "estimate" ? "E" : "?"}</i>
    </button>
  );
}

/** One open place: what was ever built, what the published facts leave of it, and what could go in. */
function Part({ f, slot, values, project, onPut, onNext }: { f: Form; slot: Slot; values: Record<string, number>; project: string; onPut: (v: Record<string, number | null>, from: string) => void; onNext: () => void }) {
  const u = scale(slot.unit);
  const [text, setText] = useState(slot.value === null ? "" : String(slot.value / u.by));
  useEffect(() => setText(slot.value === null ? "" : String(Number((slot.value / u.by).toPrecision(6)))), [slot.value]);
  const { data } = useQuery({ queryKey: ["completing-part", f.entry.id, slot.id, values], queryFn: () => post<Offer>(`/completing/${f.entry.id}/options/${slot.id}`, { project_id: project, values }), placeholderData: (o) => o, staleTime: Infinity });
  const s = data?.slot ?? slot;
  const typed = Number(text.trim().replace(/,/g, ""));
  const ok = text.trim() !== "" && Number.isFinite(typed) && typed > 0;
  const where = slot.stage < 0 ? "the whole rocket" : f.stages[slot.stage]!.name;
  const enter = (): void => { if (ok && typed * u.by !== slot.value) onPut({ [slot.id]: typed * u.by }, "Your own figure"); };
  return (
    <section className="form" aria-label={slot.name}>
      <p className="over">{where}</p>
      <h2>{slot.key in ABOUT ? <Term id={ABOUT[slot.key as keyof typeof ABOUT]}>{slot.name}</Term> : slot.name}</h2>
      <p>{slot.state === "estimate" ? `The register holds an estimate from outside: ${slot.estimate}. ${slot.note} You may put another figure in its place.` : "Nobody has published this figure. What the real one is, no calculation can say. What could stand here, and what cannot, follows from everything else that is known."}</p>
      <Span s={s} value={slot.value} />
      <div className="actions">
        <label className="ownvalue">Your own figure<span><input inputMode="decimal" value={text} aria-label={`${slot.name}, ${u.unit}`} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && enter()} onBlur={enter} />{u.unit}</span></label>
        {slot.value !== null ? <Button small kind="quiet" onClick={() => onPut({ [slot.id]: null }, "")}>{slot.state === "estimate" ? "Back to the estimate" : "Take it out"}</Button> : null}
        {slot.value !== null && f.left ? <Button small kind="main" onClick={onNext}>Next open part</Button> : null}
      </div>
      {slot.from ? <p className="muted">In place now: {slot.from}.</p> : null}
      <h3>What could go in</h3>
      {!data ? <span className="spin" /> : GROUPS.map(([g, title]) => {
        const rows = data.options.filter((o) => o.group === g);
        return rows.length ? (
          <div key={g} className="offers"><h4>{title}</h4>
            {rows.map((o) => {
              const now = Object.entries(o.values).every(([k, v]) => values[k] === v);
              return <button type="button" key={o.id} className={`${now ? "on" : ""} ${o.fits}`} aria-pressed={now} onClick={() => onPut(o.values, o.name)}><b>{o.name}</b><em>{o.text}</em><small>{o.why}</small><small className={o.fits === "no" ? "bad" : o.fits === "yes" ? "good" : ""}>{o.fits === "yes" ? "Published facts leave room for it" : o.fits === "no" ? "A published fact excludes it" : "Cannot be judged"}</small></button>;
            })}
          </div>
        ) : null;
      })}
      {data && !data.options.length ? <p className="muted">Fill the propellant of this stage first. Then parts of the right size can be recommended.</p> : null}
      {data?.trust ? <Worth t={data.trust} /> : null}
    </section>
  );
}

/** A bar from the lightest to the heaviest that was ever built; the bright part is what the published facts leave. */
function Span({ s, value }: { s: Slot; value: number | null }) {
  const lo = Math.log(Math.min(s.ever[0], s.left?.[0] ?? Infinity, value ?? Infinity));
  const hi = Math.log(Math.max(s.ever[1], s.left?.[1] ?? 0, value ?? 0));
  const x = (v: number): number => Math.min(100, Math.max(0, ((Math.log(v) - lo) / (hi - lo || 1)) * 100));
  const part = (r: [number, number]): React.CSSProperties => ({ left: `${x(r[0])}%`, width: `${Math.max(0.8, x(r[1]) - x(r[0]))}%` });
  const told = s.told ?? 0;
  return (
    <figure className="span-of">
      <div role="img" aria-label={s.left_text ? `Published facts leave ${s.left_text[0]} to ${s.left_text[1]}` : "No range"}>
        {s.left ? <i className="left" style={part(s.left)} /> : null}{s.sure ? <i className="sure" style={part(s.sure)} /> : null}{value !== null ? <b className="at" style={{ left: `${x(value)}%` }} /> : null}
      </div>
      <figcaption>
        <span>{s.ever_text[0]}</span><span>{s.why}</span><span>{s.ever_text[1]}</span>
      </figcaption>
      {s.left_text ? <p><b>{s.left_text[0]} to {s.left_text[1]}</b> are not excluded by any published fact, with the other parts as they are. {told < 0.12 ? "The published facts hardly narrow it." : told < 0.45 ? "The published facts narrow it a little." : "The published facts narrow it clearly."}{s.sure ? " In the bright part nothing is even doubtful." : ""}</p>
        : <p className="note">With the other parts as they are, no figure for this one fits everything that is published. Change another part first.</p>}
    </figure>
  );
}

/** What passing the test is worth for this kind of figure, measured on rockets whose parts are known. */
function Worth({ t }: { t: TrustRow }) {
  const caught = t.noticed.reduce((n, x) => n + x.count, 0) / (t.noticed.length * t.count || 1);
  const name = t.name.toLowerCase();
  return (
    <aside className="worth">
      <h3><CircleHelp size={16} /> {caught < 0.35 ? "Passing the test means little here" : caught < 0.7 ? "Passing the test means something here" : "Passing the test means much here"}</h3>
      <p>Measured on rockets whose parts are known: {t.count} published figures of this kind ({name}) were taken away and put back, then replaced by false ones.</p>
      <ul>
        <li><span>The true figure passed</span><b>{t.accepted} of {t.count}</b></li>
        {t.noticed.map((n) => <li key={n.name}><span>A false one, {n.name}, was noticed</span><b className={n.count / t.count < 0.35 ? "bad" : ""}>{n.count} of {t.count}</b></li>)}
      </ul>
    </aside>
  );
}

const ICON = { agrees: <Check size={15} />, doubtful: <CircleHelp size={15} />, contradicts: <TriangleAlert size={15} />, unknown: <CircleHelp size={15} /> };

function Answer({ f, tested, going, onFill, onClear, onSlot }: { f: Form; tested?: Tested; going: string; onFill: () => void; onClear: () => void; onSlot: (id: string) => void }) {
  const facts = tested?.facts ?? f.facts;
  const verdict = tested?.verdict ?? f.verdict;
  const about = facts.filter((x) => !x.id.includes("."));
  const parts = facts.filter((x) => x.id.includes(".") && x.state !== "agrees");
  const fine = facts.filter((x) => x.id.includes(".") && x.state === "agrees").length;
  const row = (x: Fact): React.ReactNode => (
    <li key={x.id} className={x.state}>
      <span className="mark" title={STATE[x.state]}>{ICON[x.state]}</span>
      <div><b>{x.name}</b><dl><div><dt>Published</dt><dd>{x.published}</dd></div><div><dt>This version</dt><dd>{x.calculated}</dd></div></dl><small>{x.means}</small>{x.slot && f.slots.some((s) => s.id === x.slot) ? <button type="button" className="textlink" onClick={() => onSlot(x.slot)}>Go to this part</button> : null}</div>
    </li>
  );
  const passed = f.trust.rows.reduce((n, r) => n + r.noticed.reduce((m, x) => m + r.count - x.count, 0), 0);
  const false_ = f.trust.rows.reduce((n, r) => n + r.noticed.length * r.count, 0);
  return (
    <aside className="part answer" aria-label="What the published facts say">
      <div className={`says ${verdict}`} role="status"><b>{WORD[verdict]}</b><p>{tested?.summary ?? f.summary}</p>{f.left ? null : <small>{tested ? `Full test, ${moment(tested.created_at)}: every climb calculated second by second from ${f.pad.name}, ${f.pad.at}.` : "First estimate. The full test calculates every climb second by second."}</small>}</div>
      {going ? <p className="note" role="status"><span className="spin" /> {going}</p> : null}
      {f.ignored.length ? <p className="note">The published figures of this rocket contradict each other: {f.ignored.join(" and ")} does not fit the rest. It is left out of the ranges, and still shown below.</p> : null}
      {f.blocked && f.left ? <p className="note bad">With these parts nothing fits any more. What stands in the way: {f.blocked}. Take one of your figures out.</p> : null}
      <div className="actions">
        {f.left && Object.keys(f.suggestion).length ? <Button kind="main" onClick={onFill}>Fill {f.left === 1 ? "the last part" : `the other ${f.left}`} with a version that agrees</Button> : null}
        {f.slots.some((s) => s.value !== null) ? <Button small kind="quiet" onClick={onClear}>Empty all</Button> : null}
      </div>
      {f.cures.length ? <div className="offers"><h3>What could be changed</h3><p className="muted">Each of these alone would remove the contradiction, with all other parts as they are.</p>{f.cures.map((c) => <button type="button" key={c.slot} onClick={() => onSlot(c.slot)}><b>{c.name}{c.stage ? `, ${c.stage[0]!.toLowerCase()}${c.stage.slice(1)}` : ""}</b><em>{c.low} to {c.high}</em><small>Now {c.now}: it would have to be {c.way}.</small></button>)}</div>
        : verdict === "contradicts" && !f.left ? <p className="note">No single part can remove the contradiction. At least two have to change.</p> : null}
      {f.left ? <p className="muted">{num(f.variants.left)} of {num(f.variants.tried)} variants, spread evenly over everything that was ever built, are not excluded by a published fact. The suggested one lies in their middle. It is one possibility, not the answer.</p> : null}
      {about.length ? <><h3>The whole rocket</h3><ul className="facts">{about.map(row)}</ul></> : null}
      {facts.length ? <><h3>Its parts</h3>{parts.length ? <ul className="facts">{parts.map(row)}</ul> : null}<p className="muted">{fine ? `${fine} ${fine === 1 ? "check" : "checks"} of single parts ${fine === 1 ? "agrees" : "agree"} with real ones.` : ""}</p></> : null}
      {f.tests.length > 1 ? <details><summary>Earlier full tests ({f.tests.length - (tested ? 1 : 0)})</summary><ul className="plainlist">{f.tests.filter((t) => t.id !== tested?.id).map((t) => <li key={t.id}>Version {t.version}: {t.summary}</li>)}</ul></details> : null}
      <h3>Can the test be fooled?</h3>
      <p>Yes. Measured on {f.trust.rockets} rockets whose parts are known: {f.trust.accepted} of {f.trust.count} true figures pass, but so do {passed} of {false_} false ones. A contradiction is therefore a strong answer, and “nothing contradicts it” a weak one.</p>
      <p className="muted">Left out of this measurement: {f.trust.left_out.join("; ")}.</p>
      <details><summary>What is assumed, and what is not calculated</summary><ul className="plainlist">{[...f.assumptions, ...f.limits].map((a) => <li key={a}>{a}</li>)}</ul></details>
    </aside>
  );
}

