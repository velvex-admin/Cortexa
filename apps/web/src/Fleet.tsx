/** Days beside the fixed date, and single things with a serial number: where each one is, what it waits for, what has happened to it (D-107). */

import { useQuery } from "@tanstack/react-query";
import { CalendarDays, ChevronRight, SkipForward } from "lucide-react";
import { useState } from "react";
import { attempt, refresh, showEntry } from "./actions";
import { get, post } from "./api";
import { dates, num } from "./format";
import { game, useGame } from "./store";
import { InOrbit } from "./Orbit";
import { Button, Dialog, Empty, Row } from "./ui";

export interface Thing {
  id: string; origin: "real" | "own"; kind: string; type: string; type_name: string; serial: string; name: string; place: string | null; place_name: string | null; state: string; state_name: string;
  flights: number | null; note: string; source: { title: string; url: string } | null; last?: string | null; last_day?: number; landed?: string | null; free_day: number | null; ready: boolean; task?: string; rockets?: string[];
  work?: { id: string; title: string; first: number; last: number; step: string };
}
export interface Work { id: string; kind: string; title: string; first: number; last: number; things: string[]; flight_id: string | null; steps: { name: string; days: number; basis?: string }[] }
export interface Yard { day: number; things: Thing[]; work: Work[]; ahead: { day: number; text: string; thing?: string; work?: string }[]; kinds: Record<string, string>; states: Record<string, string> }
interface Past { day: number; kind: string; text: string; last?: number; flight: string | null; steps?: { name: string; days: number; basis?: string }[] }

export const useYard = () => useQuery({ queryKey: ["yard"], queryFn: () => get<Yard>("/yard") });
/** A day of the count, in words. Parts of a day are shown only where they matter. */
export const dayName = (d: number): string => `day ${num(d, d % 1 ? 1 : 0)}`;

export async function goDay(to: number | null): Promise<void> {
  const r = await attempt(() => post<{ before: number; day: number }>("/yard/day", { to }));
  if (!r) return;
  await refresh("yard", "state", "fleet", "chronicle");
  game().say(`It is now ${dayName(r.day)}. The date of the world stays 31 December 2026.`, "good");
}

/** The count of days, and the two ways to move it. */
export function DayDialog({ onClose }: { onClose: () => void }) {
  const { data } = useYard();
  const [to, setTo] = useState("");
  if (!data) return null;
  const next = data.ahead[0];
  const go = async (d: number | null): Promise<void> => { await goDay(d); setTo(""); };
  return (
    <Dialog title={`Day ${num(data.day, data.day % 1 ? 1 : 0)}`} onClose={onClose}>
      <p>The world stands still at 31 December 2026, which is day 0. What takes time in reality takes days here: a booster on its way back, an inspection, a repair. A day passes only when you let it pass, and none comes back.</p>
      <div className="actions">
        <Button kind="main" disabled={!next} onClick={() => void go(null)}><SkipForward size={15} />{next ? `Go on to ${dayName(next.day)}` : "Nothing is waiting"}</Button>
      </div>
      {next ? <p className="muted">{next.text}.</p> : null}
      <form className="inline-form" onSubmit={(e) => { e.preventDefault(); if (+to >= data.day) void go(+to); }}>
        <label><span>Go on to day</span><input type="number" min={Math.ceil(data.day)} max={36525} step={1} value={to} onChange={(e) => setTo(e.target.value)} /></label>
        <Button type="submit" disabled={!to || +to < data.day}>Go on</Button>
      </form>
      {data.ahead.length > 1 ? <section><h3>What comes</h3><ul className="coming">{data.ahead.map((a, i) => <li key={i}><b>{dayName(a.day)}</b>{a.text}</li>)}</ul></section> : null}
    </Dialog>
  );
}

const TONE: Record<string, string> = { ready: "good", between: "good", new: "good", busy: "warn", in_use: "warn", damaged: "bad", lost: "bad" };

function stand(t: Thing, day: number): string {
  if (t.work) return `${t.work.step}, until ${dayName(t.work.last)}`;
  if (t.ready) return t.state === "new" ? "New, ready" : "Ready";
  if (t.free_day !== null && t.free_day > day) return `Can fly again from ${dayName(t.free_day)}`;
  if (["ready", "between", "new"].includes(t.state)) return "Ready when: not known";
  return t.state_name;
}

export function Fleet() {
  const { data } = useYard();
  const [kind, setKind] = useState("booster");
  const [open, setOpen] = useState<string | null>(null);
  const [days, setDays] = useState(false);
  const [sky, setSky] = useState(false);
  if (!data) return <span className="spin" />;
  const count = (k: string): number => data.things.filter((t) => t.kind === k).length;
  const rows = data.things.filter((t) => t.kind === kind).sort((a, b) => Number(b.origin === "own") - Number(a.origin === "own") || (b.flights ?? 0) - (a.flights ?? 0) || a.name.localeCompare(b.name));
  return (
    <>
      <h2>Fleet</h2>
      <button type="button" className="mission today" onClick={() => setDays(true)}><b><CalendarDays size={16} /> Day {num(data.day, data.day % 1 ? 1 : 0)}</b><small>{data.ahead[0] ? `Next: ${data.ahead[0].text.toLowerCase().replace(/\bb(\d{4})/g, "B$1")}, ${dayName(data.ahead[0].day)}` : "Nothing is waiting"}</small><em>Go on <ChevronRight size={14} /></em></button>
      <div className="seg"><button type="button" aria-pressed={!sky} onClick={() => setSky(false)}>On the ground</button><button type="button" aria-pressed={sky} onClick={() => setSky(true)}>In orbit</button></div>
      {sky ? <InOrbit /> : <>
      <p className="muted">Every booster, capsule, ship and pad is a single thing with a number, a place and a history. The real ones stand here as they were on 31 December 2026.</p>
      <div className="chips">{Object.entries(data.kinds).filter(([k]) => count(k)).map(([k, n]) => <button type="button" className={`chip ${k === kind ? "on" : ""}`} aria-pressed={k === kind} key={k} onClick={() => setKind(k)}>{n}<small>{count(k)}</small></button>)}</div>
      {rows.length ? <div className="list things">{rows.map((t) => (
        <button type="button" className="link" key={t.id} onClick={() => setOpen(t.id)}><span>{t.name}{t.flights ? <i>{t.flights} {t.flights === 1 ? "flight" : "flights"}{t.kind === "pad" ? " since day 0" : ""}</i> : null}</span><small className={!t.ready && (TONE[t.state] ?? "") === "good" ? "warn" : TONE[t.state] ?? ""}>{stand(t, data.day)}</small></button>
      ))}</div> : <Empty title="None" />}
      </>}
      {open ? <One id={open} day={data.day} onClose={() => setOpen(null)} /> : null}
      {days ? <DayDialog onClose={() => setDays(false)} /> : null}
    </>
  );
}

const PLACES: Record<string, string> = { OCISLY: "the ship Of Course I Still Love You", ASOG: "the ship A Shortfall of Gravitas", JRTI: "the ship Just Read the Instructions", tower: "the tower that caught it", Jacklyn: "the ship Jacklyn", ship: "a landing ship", land: "a landing place on land" };

function One({ id, day, onClose }: { id: string; day: number; onClose: () => void }) {
  const { data: t } = useQuery({ queryKey: ["yard", id], queryFn: () => get<Thing & { history: Past[] }>(`/yard/${encodeURIComponent(id)}`) });
  if (!t) return null;
  return (
    <Dialog title={t.name} onClose={onClose}>
      <dl className="rows">
        <Row name="What it is">{t.kind === "pad" || t.kind === "station" ? t.name : <button type="button" className="inline" onClick={() => { onClose(); showEntry(t.type); }}>{t.type_name}</button>}</Row>
        {t.serial !== t.name ? <Row name="Number">{t.serial}</Row> : null}
        {t.place_name ? <Row name="Where">{t.place_name}</Row> : null}
        <Row name="State">{stand(t, day)}</Row>
        {t.flights !== null ? <Row name={t.kind === "pad" ? "Launches since day 0" : "Flights"}>{t.flights}</Row> : null}
        {t.last ? <Row name="Last flight ended">{dates(t.last)}</Row> : null}
        {t.landed ? <Row name="Came down on">{PLACES[t.landed] ?? t.landed.replace("LZ-", "Landing Zone ")}</Row> : null}
      </dl>
      {t.note ? <p>{t.note}</p> : null}
      {t.type === "starship-v3" && ["booster", "ship"].includes(t.kind) && t.ready ? <Button small onClick={() => void attempt(() => post(`/yard/${encodeURIComponent(t.id)}/ship`)).then(() => refresh("yard", "chronicle"))}>Send it by barge to {t.place === "starbase" ? "Florida" : "Texas"}, 6 days</Button> : null}
      {t.free_day !== null && t.free_day > day && !t.work ? <p className="muted">The day is the shortest turn that has ever been shown for this kind, counted from its last landing. It is no plan of its owner.</p> : null}
      {t.free_day === null && ["between", "ready", "new"].includes(t.state) ? <p className="muted">Nobody has shown or published how long the next turn takes.</p> : null}
      {t.source ? <p className="muted">Source: <a href={t.source.url} target="_blank" rel="noreferrer">{t.source.title}</a></p> : null}
      <section><h3>What has happened since day 0</h3>
        {t.history.length ? <ul className="coming">{t.history.map((h, i) => <li key={i}><b>{dayName(h.day)}{h.last !== undefined ? ` to ${num(h.last, 1)}` : ""}</b><span>{h.text}{h.steps?.length ? <small>{h.steps.map((s) => `${s.name} ${num(s.days, 1)} d`).join(", ")}</small> : null}</span>{h.flight ? <button type="button" className="inline" onClick={() => { onClose(); game().set({ mode: "test", open: true, testId: h.flight }); }}>Flight</button> : null}</li>)}</ul> : <p className="muted">Nothing yet.</p>}
      </section>
    </Dialog>
  );
}

/** The day beside the date, at the bottom of the picture. */
export function DayChip() {
  const { data } = useYard();
  const [open, setOpen] = useState(false);
  const flight = useGame((s) => s.flight);
  if (!data || flight) return null;
  return <><button type="button" className="daychip" title="The count of days beside the fixed date" onClick={() => setOpen(true)}><CalendarDays size={15} />Day {num(data.day, data.day % 1 ? 1 : 0)}</button>{open ? <DayDialog onClose={() => setOpen(false)} /> : null}</>;
}
