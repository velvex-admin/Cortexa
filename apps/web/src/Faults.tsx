/** Why a flight failed: the readings, the fault tree, the cause, and the faults that are known (D-113). */

import { useQuery } from "@tanstack/react-query";
import { Check, ExternalLink, FlaskConical, HelpCircle, Search, X } from "lucide-react";
import { useState } from "react";
import { attempt, refresh } from "./actions";
import { get, post } from "./api";
import { Chart, ticks } from "./charts";
import { dayName } from "./Fleet";
import { since } from "./Fly";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, Label } from "./ui";

interface Brief { id: string; flight: string; type: string; type_name: string; day: number; state: "open" | "named" | "revealed" | "closed"; grounds: boolean; ok: boolean; why: string; how: "found" | "probable" | "revealed" | null; cause: string | null; cause_id: string | null; change: string | null; spent: number; foreseen: boolean; shown_day: number | null; first?: boolean }
export interface Channel { id: string; kind: string; stage: number | null; name: string; unit: string; planned: number; step: number; y: (number | null)[] }
export interface Written { t: number[]; t0?: number; craft?: boolean; end: number; full: boolean; channels: Channel[] }
export interface Leaves { id: string; name: string; t: number; value: number; planned: number; unit: string }
interface Branch { id: string; cause: string; stage: number; part: string; name: string; in: string; how: string }
interface Weighed { word: "no" | "credible" | "probable" | "most"; off: number; against: { name: string; off: number }[] }
interface Whole extends Brief {
  stages: string[]; full: boolean; readings: Written; leaves: Leaves[]; tree: Branch[]; asked: Record<string, Weighed>; tests: Record<string, { same: boolean; text: string }>; tries: number; named: string | null; guards: string[]; acts: Record<string, number>; advice?: string[];
  truth?: { branch: string; name: string; stage: string | null; how: string; advice: string[]; signs: string[]; guards: { name: string; share: number }[] };
}
interface Real { id: string; name: string; day: string; cause: string | null; cause_name: string | null; when: string; what: string; first: string; back: string; seen: "read" | "search"; source: { title: string; publisher: string; url: string }; fly?: { rocket?: string; cause?: string; stage?: number; at: number; size: number; profile?: string; site?: { world: string; latitude: number; longitude: number; name: string } } }
interface Known { id: string; name: string; part: string; how: string; advice: string[]; signs: { name: string; small: boolean }[]; guards: { id: string; name: string; share: number }[]; real: Real[]; mine: string[] }
export interface Guard { id: string; name: string; days: number; about: string; basis: string }
interface Page { day: number; inquiries: Brief[]; known: Known[]; outside: { name: string; why: string; real: Real | null }[]; cases: Real[]; guards: Guard[]; still: { type: string; name: string; until: number; text: string; basis: string }[]; drill: { of: number; full: number; small: number } }

const useFaults = () => useQuery({ queryKey: ["yard", "faults"], queryFn: () => get<Page>("/faults") });
const WORD = { no: "Not credible", credible: "Credible", probable: "Probable", most: "Most probable" } as const;
const TONE = { no: "bad", credible: "warn", probable: "warn", most: "good" } as const;
const TABS = [["open", "Investigations"], ["known", "Known faults"], ["mine", "Your cases"], ["not", "Not calculated"]] as const;

const says = (q: Brief): string => (q.state === "open" ? "Cause open" : q.state === "closed" ? "Closed" : q.how === "revealed" ? "Revealed, not found" : "Cause named");
const tone = (q: Brief): string => (q.state === "closed" ? "good" : q.state === "open" ? "bad" : "warn");

export function Faults() {
  const { data } = useFaults();
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("open");
  const [known, setKnown] = useState<string | null>(null);
  const [real, setReal] = useState<string | null>(null);
  const open = useGame((s) => s.inquiry);
  if (!data) return <span className="spin" />;
  const show = (id: string): void => game().set({ inquiry: id });
  const parts = [...new Set(data.known.map((k) => k.part))];
  const waiting = data.inquiries.filter((q) => q.state !== "closed");
  const mine = data.inquiries.filter((q) => q.state !== "open");
  const one = data.known.find((k) => k.id === known);
  const case_ = data.cases.find((c) => c.id === real);
  return (
    <>
      <h2>Faults</h2>
      <div className="seg faulttabs">{TABS.map(([id, name]) => <button type="button" key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>{name}</button>)}</div>
      {tab === "open" ? <>
        <p className="muted">When a flight fails, its type stands still until the cause is named, something is changed, and the change is shown in a test.</p>
        {waiting.length ? <div className="list things">{waiting.map((q) => <button type="button" className="link" key={q.id} onClick={() => show(q.id)}><span>{q.type_name}<i>{dayName(q.day)}, {q.ok ? "reached its goal, but not as planned" : "failed"}</i></span><small className={tone(q)}>{says(q)}</small></button>)}</div> : <Empty title="No open investigation"><p>A flight that fails, or that reaches its goal with readings off the plan, opens one here.</p></Empty>}
        <p className="muted">In drills with {num(data.drill.of)} hidden faults the large set of instruments singled out the cause {num(data.drill.full)} times, the small set {num(data.drill.small)} times. These are Cortexa's own faults and no proof for a real machine.</p>
        {data.still.length ? <><h3>Standing still in reality</h3>{data.still.map((s) => <p key={s.type}><b>{s.name}</b>, until {dayName(s.until)}. {s.text} <span className="muted">Cortexa takes that day from {s.basis}</span></p>)}</> : null}
      </> : null}
      {tab === "known" ? <>
        <p className="muted">Every way of failing that Cortexa calculates. Tap one for its physics, its signs, and the real flights it ended.</p>
        {parts.map((p) => <section key={p}><h3>{p}</h3><div className="list things">{data.known.filter((k) => k.part === p).map((k) => <button type="button" className="link" key={k.id} onClick={() => setKnown(k.id)}><span>{k.name}</span><small className="muted">{k.real.length ? `${k.real.length} real` : ""}{k.real.length && k.mine.length ? ", " : ""}{k.mine.length ? `${k.mine.length} yours` : ""}</small></button>)}</div></section>)}
        <h3>Real failures</h3>
        <div className="list things">{data.cases.map((c) => <button type="button" className="link" key={c.id} onClick={() => setReal(c.id)}><span>{c.name}</span><small className="muted">{c.cause_name ?? "Not calculated"}</small></button>)}</div>
      </> : null}
      {tab === "mine" ? (mine.length ? <div className="list things">{mine.map((q) => <button type="button" className="link" key={q.id} onClick={() => show(q.id)}><span>{q.cause}<i>{q.type_name}, {dayName(q.day)}{q.first ? ", for the first time" : ""}{q.foreseen ? ", foreseen and accepted" : ", not foreseen"}</i></span><small className={tone(q)}>{q.how === "found" ? "Found" : q.how === "probable" ? "Most probable" : "Revealed"}</small></button>)}</div> : <Empty title="Nothing yet"><p>Every failure whose cause you named, or had revealed, is kept here.</p></Empty>) : null}
      {tab === "not" ? <>
        <p className="muted">These lie outside every calculation here. A flight that succeeds in Cortexa says nothing about them.</p>
        {data.outside.map((o) => <section key={o.name}><h3>{o.name}</h3><p>{o.why}</p>{o.real ? <Button small onClick={() => setReal(o.real!.id)}>{o.real.name}</Button> : null}</section>)}
      </> : null}
      {open ? <Inquiry id={open} onClose={() => game().set({ inquiry: null })} /> : null}
      {one ? <KnownFault k={one} onReal={setReal} onClose={() => setKnown(null)} /> : null}
      {case_ ? <RealCase c={case_} onClose={() => setReal(null)} /> : null}
    </>
  );
}

function KnownFault({ k, onReal, onClose }: { k: Known; onReal: (id: string) => void; onClose: () => void }) {
  return (
    <Dialog title={k.name} onClose={onClose}>
      <p>{k.how}</p>
      <h3>What the instruments write</h3>
      <ul className="plainlist">{k.signs.map((s) => <li key={s.name}>{s.name}{s.small ? "" : <span className="muted">, only with the large set of instruments</span>}</li>)}</ul>
      <h3>What can show it before the flight</h3>
      {k.guards.length ? <ul className="plainlist">{k.guards.map((g) => <li key={g.id}>{g.name}: finds it {num(g.share * 100)} times in 100</li>)}</ul> : <p>Nothing that Cortexa offers.</p>}
      <p className="muted">These shares are assumptions of Cortexa. Nobody has published them.</p>
      <h3>What can be changed</h3>
      <ul className="plainlist">{k.advice.map((a) => <li key={a}>{a}</li>)}</ul>
      {k.real.length ? <><h3>Real flights it ended or harmed</h3><div className="list things">{k.real.map((c) => <button type="button" className="link" key={c.id} onClick={() => { onClose(); onReal(c.id); }}><span>{c.name}</span></button>)}</div></> : null}
    </Dialog>
  );
}

function RealCase({ c, onClose }: { c: Real; onClose: () => void }) {
  const f = c.fly;
  const go = (): void => { onClose(); game().set({ mode: "test", open: true, testId: null, launch: f!.profile ? { profile: f!.profile, ...(f!.site ? { landing: f!.site } : {}), ill: { cause: c.cause!, at: f!.at, size: f!.size } } : { rocket: f!.rocket!, cause: { cause: f!.cause ?? c.cause!, stage: f!.stage!, at: f!.at, size: f!.size } } }); };
  return (
    <Dialog title={c.name} onClose={onClose} foot={f ? <Button kind="main" onClick={go}>Fly it in Cortexa</Button> : undefined}>
      <dl className="facts-list">
        <div><dt>When</dt><dd>{c.when}</dd></div>
        <div><dt>What broke</dt><dd>{c.what}</dd></div>
        <div><dt>First signs and end</dt><dd>{c.first}</dd></div>
        <div><dt>Next flight</dt><dd>{c.back}</dd></div>
      </dl>
      <p className="muted"><a href={c.source.url} target="_blank" rel="noreferrer">{c.source.publisher}: {c.source.title}<ExternalLink size={12} /></a>{c.seen === "search" ? " This page could not be opened; what stands here was seen in a search result only." : ""}</p>
      {f ? <p className="muted">{f.profile ? "Cortexa flies the same kind of failure with a craft of today. It is not the same flight." : "Cortexa flies the same kind of failure on the rocket of today. It is not the same flight."}</p> : null}
    </Dialog>
  );
}

/** One channel of the instruments, beside what was planned. */
function Reading({ c, t, t0 }: { c: Channel; t: number[]; t0: number }) {
  const k = c.y.map((v, i) => (v === null ? -1 : i)).filter((i) => i >= 0);
  if (k.length < 3) return null;
  const x = k.map((i) => t[i]!);
  return <Chart room title={c.name} unit={c.unit} x={x} courses={[{ name: "Measured", y: k.map((i) => c.y[i]!) }, { name: "Planned", y: k.map(() => c.planned) }]} along={(v) => since(t0 + v)} times={{ at: ticks(x[0]!, x.at(-1)!, 5), text: (v) => num(v), name: "seconds" }} />;
}

export function Instruments({ w, leaves }: { w: Written; leaves: Leaves[] }) {
  const [all, setAll] = useState(false);
  const off = new Set(leaves.map((l) => l.id));
  const shown = w.channels.filter((c) => all || off.has(c.id));
  return (
    <section>
      <h3>What the instruments wrote</h3>
      {leaves.length ? <ol className="events">{leaves.map((l) => <li key={l.id}><button type="button" disabled><time>{since((w.t0 ?? 0) + l.t)}</time><span>{l.name} leaves its plan: {num(l.value, 1)} {l.unit} instead of {num(l.planned, 1)}</span></button></li>)}</ol> : <p>No reading left its plan by more than its instrument trembles.</p>}
      <div className="readings">{shown.map((c) => <Reading key={c.id} c={c} t={w.t} t0={w.t0 ?? 0} />)}</div>
      <div className="actions"><Button small kind="quiet" onClick={() => setAll(!all)}>{all ? "Only those off the plan" : `Show all ${w.channels.length} channels`}</Button></div>
      <p className="muted">{w.full ? "The large set of instruments was aboard." : w.craft ? "The small set of instruments was aboard." : "The small set of instruments was aboard: thrust, tank pressures, voltage, swing and turning."} {w.craft ? `These are the instruments of the craft, from ${since(w.t0 ?? 0)} to ${since((w.t0 ?? 0) + w.end)}. The curves count from the first of these.` : `The record ends ${num(w.end, 1)} s after lift-off.`} <Label kind="Calculated" /></p>
    </section>
  );
}

function Inquiry({ id, onClose }: { id: string; onClose: () => void }) {
  const { data: q } = useQuery({ queryKey: ["yard", "faults", id], queryFn: () => get<Whole>(`/faults/${id}`) });
  const [busy, setBusy] = useState("");
  const [told, setTold] = useState<{ tone: string; text: string } | null>(null);
  const [sure, setSure] = useState(false);
  const [change, setChange] = useState("");
  if (!q) return null;
  const act = async (what: string, body?: object): Promise<void> => {
    setBusy(what + JSON.stringify(body ?? ""));
    const r = await attempt(() => post<{ answer?: string; text?: string }>(`/faults/${id}/${what}`, body));
    await refresh("yard", "chronicle");
    setBusy("");
    if (r?.text) setTold({ tone: r.answer === "confirmed" ? "good" : r.answer === "no" ? "bad" : "warn", text: r.text });
  };
  const parts = [...new Set(q.tree.map((b) => b.part))];
  const label = (b: Branch): string => b.name + (b.in ? `, ${b.in.toLowerCase()}` : "");
  const named = q.tree.find((b) => b.id === q.named);
  return (
    <Dialog wide title={`${q.type_name}, ${dayName(q.day)}`} onClose={onClose}>
      <div className="inquiry">
        <section>
          <p className={`outcome ${q.ok ? "good" : "bad"}`}><span>{q.ok ? "It reached its goal, but something was not as planned." : q.why}</span></p>
          <Instruments w={q.readings} leaves={q.leaves} />
        </section>
        <section>
          {q.state === "open" ? <>
            <h3>What could it have been?</h3>
            <p className="muted">Ask whether a cause agrees with the readings: {num(q.acts.branch!)} days each, and {num(q.acts.first!)} days for the first report. A test on the ground takes {num(q.acts.stand!)} days and tells apart what the readings cannot. {q.spent ? `${num(q.spent)} days have been used.` : ""}</p>
            {told ? <p className={`told ${told.tone}`} role="status">{told.text}</p> : null}
            {parts.map((p) => (
              <details key={p} className="branches" open={q.tree.some((b) => b.part === p && q.asked[b.id])}><summary>{p}<small>{q.tree.filter((b) => b.part === p && q.asked[b.id]).length || ""}</small></summary>
                <ul>{q.tree.filter((b) => b.part === p).map((b) => {
                  const a = q.asked[b.id];
                  const t = q.tests[b.id];
                  return (
                    <li key={b.id} className={a ? TONE[a.word] : ""}>
                      <div><b>{label(b)}</b>{a ? <span className={TONE[a.word]}>{a.word === "no" ? <X size={14} /> : a.word === "most" ? <Check size={14} /> : <HelpCircle size={14} />}{WORD[a.word]}</span> : null}</div>
                      <p>{b.how}</p>
                      {a?.against.length ? <p className="muted">Against it: {a.against.map((x) => x.name.toLowerCase()).join("; ")}</p> : null}
                      {t ? <p className={t.same ? "good" : "bad"}>{t.text}</p> : null}
                      <div className="actions">
                        {a ? null : <Button small busy={busy === `ask${JSON.stringify({ branch: b.id })}`} disabled={!!busy} onClick={() => void act("ask", { branch: b.id })}><Search size={13} />Does it agree?</Button>}
                        {a && a.word !== "no" && !t ? <Button small busy={busy === `stand${JSON.stringify({ branch: b.id })}`} disabled={!!busy} onClick={() => void act("stand", { branch: b.id })}><FlaskConical size={13} />Test it on the ground</Button> : null}
                        {a && a.word !== "no" ? <Button small kind="main" disabled={!!busy} onClick={() => void act("name", { branch: b.id })}>This was the cause</Button> : null}
                        {a && ["most", "probable"].includes(a.word) && q.tries ? <Button small kind="quiet" disabled={!!busy} onClick={() => void act("settle", { branch: b.id })}>Close with this as the most probable</Button> : null}
                      </div>
                    </li>
                  );
                })}</ul>
              </details>
            ))}
            <div className="actions">{sure ? <><Button kind="danger" onClick={() => void act("reveal")}>Yes, show me the cause</Button><Button kind="quiet" onClick={() => setSure(false)}>No, search on</Button></> : <Button kind="quiet" onClick={() => setSure(true)}>Give up and show the cause</Button>}</div>
            {sure ? <p className="muted">The record will say for ever that the cause was revealed and not found.</p> : null}
          </> : <>
            <h3>{q.how === "found" ? "The cause, found" : q.how === "probable" ? "The most probable cause" : "The cause, revealed"}</h3>
            <p><b>{q.truth?.name ?? named?.name}</b>{(q.truth ? q.truth.stage : named?.in) ? `, ${(q.truth ? q.truth.stage : named?.in)!.toLowerCase()}` : ""}</p>
            <p>{q.truth?.how ?? named?.how}</p>
            {q.how === "probable" && !q.truth ? <p className="muted">It was not proven. If it was another cause, that one is still in the rocket.</p> : null}
            {q.truth?.signs.length ? <p className="muted">It shows in: {q.truth.signs.join(", ").toLowerCase()}.</p> : null}
            {q.truth?.guards.length ? <><h3>What would have shown it before</h3><ul className="plainlist">{q.truth.guards.map((g) => <li key={g.name}>{g.name}, {num(g.share * 100)} times in 100</li>)}</ul></> : null}
            <p className="muted">{q.foreseen ? "You had seen this possibility before the flight and accepted it." : "It had not been marked as accepted before the flight."} {num(q.spent)} days were used.</p>
            {q.state === "closed" ? <><h3>What was changed</h3><p>{q.change}</p><p className="good">Shown in a test on {dayName(q.shown_day ?? 0)}. {q.type_name} may fly again.</p></> : <>
              <h3>What is changed?</h3>
              <p className="muted">Until then {q.grounds ? `${q.type_name} stands still` : "the same thing can happen again"}. The change and its test take {num(q.acts.change! + q.acts.show!)} days.</p>
              <div className="chips">{(q.truth?.advice ?? q.advice ?? []).map((a) => <button type="button" className={`chip ${change === a ? "on" : ""}`} key={a} onClick={() => setChange(a)}>{a}</button>)}</div>
              <label className="field">In your words<input value={change} maxLength={400} onChange={(e) => setChange(e.target.value)} /></label>
              <Button kind="main" busy={!!busy} disabled={change.trim().length < 8} onClick={() => void act("change", { what: change })}>Change it and show it in a test</Button>
            </>}
          </>}
        </section>
      </div>
    </Dialog>
  );
}

/** On the page of a flight. */
export function FlightReadings({ flight }: { flight: string }) {
  const { data } = useQuery({ queryKey: ["yard", "faults", "readings", flight], queryFn: () => get<{ readings: Written; leaves: Leaves[]; inquiry: Brief | null }>(`/faults/readings/${flight}`) });
  if (!data) return null;
  const q = data.inquiry;
  return (
    <>
      {q ? <div className="stands-in-the-way"><p><b>{q.ok ? "Something was not as planned." : `${q.type_name} ${q.grounds ? "stands still" : "may fly again"}.`}</b> {q.state === "open" ? "Its cause is not known." : `${says(q)}: ${q.cause}.`}</p><Button small kind="main" onClick={() => game().set({ mode: "faults", open: true, inquiry: q.id })}>{q.state === "open" ? "Search for the cause" : "Open the investigation"}</Button></div> : null}
      <details><summary>Instruments<small>{data.leaves.length ? `${data.leaves.length} off the plan` : "all as planned"}</small></summary><Instruments w={data.readings} leaves={data.leaves} /></details>
    </>
  );
}

interface Watched { rows: { id: string; name: string; value: number; unit: string; limit: number | null; basis: string; state: "open" | "kept" | "near" | "broken"; shown: number | null; beyond: boolean }[]; not: string[]; before: number; built: { found: { name: string; stage: string; by: string }[]; guards: string[] } | null }
const KEPT = { open: "Not judged", kept: "Kept", near: "Near its limit", broken: "Beyond it" } as const;

/** What was watched during a flight, and what was not. */
export function WatchedList({ flight }: { flight: string }) {
  const { data } = useQuery({ queryKey: ["yard", "faults", "watched", flight], queryFn: () => get<Watched>(`/faults/watched/${flight}`), staleTime: Infinity });
  if (!data?.rows.length) return null;
  return (
    <>
      {data.built?.found.length ? <p className="hint">The tests before the launch showed: {data.built.found.map((x) => `${x.name.toLowerCase()}, ${x.stage.toLowerCase()} (${x.by.toLowerCase()})`).join("; ")}. It was put right before the flight.</p> : null}
      <details><summary>What was watched<small>{data.rows.some((r) => r.state === "broken") ? "beyond a limit" : data.rows.some((r) => r.beyond) ? "beyond what was shown" : ""}</small></summary>
        <ul className="sheet watched">{data.rows.map((r) => <li key={r.id} title={r.basis}><div><b>{r.name}</b><small>{r.basis}{r.shown !== null ? ` Your earlier flights of this type have shown ${num(r.shown, 1)} ${r.unit}${r.beyond ? "; this one went beyond it" : ""}.` : ""}</small></div><output>{num(r.value, 1)} {r.unit}{r.limit !== null ? ` of ${num(r.limit, 1)}` : ""}</output><span className={r.state === "broken" ? "bad" : r.state === "near" ? "warn" : r.state === "kept" ? "good" : "muted"}>{KEPT[r.state]}</span></li>)}</ul>
        <h3>Not watched</h3><ul className="plainlist">{data.not.map((x) => <li key={x}>{x}</li>)}</ul>
      </details>
    </>
  );
}

interface Line { id: string; part: string; name: string; where: string[]; at: number[]; how: string; guards: { id: string; name: string; share: number }[]; covered: number; changed: boolean; craft: boolean }
export interface Sheet { craft?: { name: string; flown: number; real_flights: number | null; flying: boolean }; type: string; name: string; flown: number; real_flights: number | null; still: { text: string; day: number | null } | null; lines: Line[]; guards: Guard[] }
export interface Care { guards?: string[]; accepted?: string[]; instruments?: "small" | "full" }

export const useSheet = (plan: object | null, guards: string[]) => useQuery({ queryKey: ["yard", "sheet", plan, guards], queryFn: () => post<Sheet>("/faults/sheet", { ...plan, guards }), enabled: !!plan, placeholderData: (x: Sheet | undefined) => x });

/** How often it has flown, which decides how rarely something hidden is wrong in it. */
function record(x: { name: string; flown: number; real_flights: number | null }, rocket: boolean): string {
  const n = (x.real_flights ?? 0) + x.flown;
  const said = `${x.name} has flown ${n ? `${num(n)} ${n === 1 ? "time" : "times"}` : "never"}.`;
  if (n > 5) return `${said} The more it has flown, the more rarely something hidden is wrong in it.`;
  return rocket ? `${said} Of new rockets in reality, 45 in 100 fail on their first flight.` : `${said} Cortexa takes new craft to fail as often as new rockets: 45 in 100 on their first flight.`;
}

/** Before the flight: what could go wrong, and what is done about it. */
export function CareFields({ sheet, care, onChange }: { sheet: Sheet; care: Care; onChange: (c: Care) => void }) {
  const guards = care.guards ?? [];
  const accepted = care.accepted ?? [];
  const days = sheet.guards.filter((g) => guards.includes(g.id)).reduce((s, g) => s + g.days, 0);
  const flip = (list: string[], id: string): string[] => (list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  const met = (l: Line): boolean => l.covered >= 0.5 || l.changed || accepted.includes(l.id);
  return (
    <details className="care"><summary>What could go wrong<small>{guards.length ? `${guards.length} tests, ${num(days)} days` : "no tests"}</small></summary>
      <p className="muted">{[...(sheet.name ? [record(sheet, true)] : []), ...(sheet.craft ? [record(sheet.craft, false)] : [])].join(" ")} A test before the launch takes days and can show what is wrong.</p>
      {sheet.guards.map((g) => <label className="tick" key={g.id} title={g.about}><input type="checkbox" checked={guards.includes(g.id)} onChange={() => onChange({ ...care, guards: flip(guards, g.id) })} /><span>{g.name}<small className="muted">, {num(g.days)} days. {g.about}</small></span></label>)}
      <label className="tick"><input type="checkbox" checked={care.instruments === "full"} onChange={(e) => onChange({ ...care, instruments: e.target.checked ? "full" : undefined })} /><span>Large set of instruments<small className="muted">. More channels: after a failure more causes can be told apart.</small></span></label>
      <h3>The sheet</h3>
      <p className="muted">One line for each way of failing. A line is answered when a test would probably show it, when a change has been proven, or when you accept it. {sheet.lines.filter((l) => !met(l)).length} of {sheet.lines.length} are open. An open line does not forbid the flight.</p>
      <ul className="sheet">{sheet.lines.map((l) => <li key={l.id} className={met(l) ? "met" : ""}><div><b>{l.name}</b><small>{l.where.join(", ")}</small></div><output>{l.changed ? "Changed and shown" : `${num(l.covered * 100)} %`}</output><label className="tick"><input type="checkbox" checked={accepted.includes(l.id)} onChange={() => onChange({ ...care, accepted: flip(accepted, l.id) })} />Accepted</label></li>)}</ul>
    </details>
  );
}
