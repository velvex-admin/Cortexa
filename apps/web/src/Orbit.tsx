/** Satellites of the Earth and their ground part: five needs, whose product is what a satellite serves (D-112). */

import { useQuery } from "@tanstack/react-query";
import { Check, ChevronRight, Radio, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh } from "./actions";
import { get, post, put } from "./api";
import { Fragments } from "./Debris";
import { dayName, goDay } from "./Fleet";
import { Num } from "./Fly";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, Label } from "./ui";

interface Need { id: string; name: string; share: number; text: string }
interface Contact { share: number; passes_day: number; longest_quiet_h: number; day: [number, number][]; still: boolean; stations: { id: string; name: string; minutes_day: number; passes_day: number; longest_min: number }[] }
interface Plan { purpose: string; control: string[]; data: string[]; relays: string[]; users: number; gb_day: number; rate_mbit_s: number; licence: string; waits: boolean; battery_h: number }
interface Sat { id: string; name: string; flight: string; orbit: { low_m: number; high_m: number; inclination_deg: number }; purpose: string; plan: Plan; needs: Need[]; service: number; state: "serving" | "commissioning" | "idle" | "lost"; contact: Contact | null; data_contact: Contact | null; user_minutes_day: number | null; stays: string | null; work: { first: number; last: number; steps: { name: string; days: number; basis: string }[]; told: string } | null }
interface Station { id: string; name: string; lat: number; lon: number; basis?: string }
interface Licence { id: string; name: string; purpose: string; satellites: number; state: string; text: string; granted_day: number; use_by: number; half_by: number | null; all_by: number | null; flying: number }
interface Sky {
  day: number; satellites: Sat[]; licences: Licence[]; purposes: Record<string, { name: string; users: string; live: boolean; told: string; source?: string }>; networks: { id: string; name: string; note: string; source: { title: string; url: string } | null; stations: Station[] }[];
  relays: { id: string; name: string; lon: number }[]; closed: { name: string; note: string }[]; licence: { told: string; days: number; source: string };
}

const useSky = () => useQuery({ queryKey: ["yard", "orbit"], queryFn: () => get<Sky>("/orbit") });
const SAYS = { serving: "In service", commissioning: "Being put into service", idle: "Launched, not in service", lost: "Lost" } as const;
const TONE = { serving: "good", commissioning: "warn", idle: "warn", lost: "bad" } as const;
const share = (v: number): string => (v >= 0.995 ? "100 %" : `${num(v * 100, v < 0.1 ? 1 : 0)} %`);

export function InOrbit() {
  const { data } = useSky();
  const project = useGame((s) => s.project);
  const [open, setOpen] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const [risk, setRisk] = useState(false);
  if (!data) return <span className="spin" />;
  const one = data.satellites.find((s) => s.id === open);
  return (
    <>
      <div className="seg"><button type="button" aria-pressed={!risk} onClick={() => setRisk(false)}>Service</button><button type="button" aria-pressed={risk} onClick={() => setRisk(true)}>Fragments and rules</button></div>
      {risk ? <Fragments /> : <>
      <p className="muted">A satellite in orbit serves nobody by itself. It has to be put into service, commanded, heard, licensed, and somebody must be able to use it.</p>
      {data.satellites.length ? <div className="list things">{data.satellites.map((s) => (
        <button type="button" className="link" key={s.id} onClick={() => setOpen(s.id)}><span>{s.name}<i>{num(s.orbit.low_m / 1000)} km{s.purpose ? `, ${data.purposes[s.purpose]!.name.toLowerCase()}` : ""}</i></span><small className={TONE[s.state]}>{s.state === "serving" ? `Serves ${share(s.service)}` : SAYS[s.state]}</small></button>
      ))}</div> : <Empty title="Nothing of yours circles the Earth"><p>What a flight leaves in orbit around the Earth appears here.</p></Empty>}
      <h3>Licences</h3>
      <p className="muted">Without a licence a satellite may not send. Ask early: the answer takes about {num(data.licence.days)} days.</p>
      {data.licences.length ? <div className="list things">{data.licences.map((l) => <div className="link" key={l.id}><span>{l.name}<i>{num(l.satellites)} {l.satellites === 1 ? "satellite" : "satellites"}</i></span><small className={l.state === "granted" ? "good" : l.state === "asked" ? "warn" : "bad"} title={l.text}>{l.state === "asked" ? `Answer on ${dayName(Math.ceil(l.granted_day))}` : l.state === "granted" ? "Granted" : l.state === "cut" ? "Cut" : "Lapsed"}</small></div>)}</div> : null}
      <div className="actions"><Button onClick={() => setAsking(true)}>Ask for a licence</Button></div>
      {one ? <One s={one} sky={data} onClose={() => setOpen(null)} /> : null}
      {asking && project ? <Ask sky={data} project={project} onClose={() => setAsking(false)} /> : null}
      </>}
    </>
  );
}

function One({ s, sky, onClose }: { s: Sat; sky: Sky; onClose: () => void }) {
  const [busy, setBusy] = useState(false);
  const p = sky.purposes[s.purpose];
  // what the owner arranges is kept here at once and sent in order, so that a second click never builds on an old list
  const [plan, setPlan] = useState(s.plan);
  const held = useRef(s.plan), sending = useRef(0), line = useRef<Promise<unknown>>(Promise.resolve());
  held.current = s.plan;
  useEffect(() => { if (!sending.current) setPlan(s.plan); }, [s.plan]);
  const set = async (change: Partial<Plan>): Promise<void> => {
    setPlan((o) => ({ ...o, ...change }));
    sending.current++;
    await (line.current = line.current.then(() => attempt(() => put(`/orbit/${s.id}`, change))));
    await refresh("yard");
    if (!--sending.current) setPlan(held.current);
  };
  const begin = async (): Promise<void> => { setBusy(true); await attempt(() => post(`/orbit/${s.id}/begin`)); await refresh("yard", "chronicle"); setBusy(false); };
  const others = sky.relays.filter((r) => r.id !== s.id);
  const fitting = sky.licences.filter((l) => l.purpose === s.purpose);
  return (
    <Dialog wide title={s.name} onClose={onClose}>
      <div className="satellite">
        <section>
          <div className="service"><b className={TONE[s.state]}>{SAYS[s.state]}</b><span>Serves <strong>{share(s.service)}</strong> of what it could</span><Label kind="Calculated" /></div>
          <ol className="needs">{s.needs.map((n) => <li key={n.id} className={n.share >= 0.995 ? "good" : n.share > 0 ? "warn" : "bad"}>{n.share >= 0.995 ? <Check size={16} /> : n.share > 0 ? <Radio size={16} /> : <X size={16} />}<div><b>{n.name}</b><p>{n.text}</p></div><output>{share(n.share)}</output></li>)}</ol>
          <p className="muted">The five shares are multiplied. Where one is nothing, the whole is nothing.{s.user_minutes_day !== null ? ` Somebody at 40° north sees this one satellite for ${num(s.user_minutes_day)} minutes a day.` : ""}</p>
          {s.contact ? <Passes c={s.contact} title="One day of contact" /> : null}
          {s.stays ? <p className="muted">The thin air leaves it up for {s.stays}.</p> : null}
        </section>
        <section>
          <h3>What you arrange</h3>
          <label className="field">What it is for<select value={s.purpose} disabled={!!s.work || s.state === "lost"} onChange={(e) => void set({ purpose: e.target.value })}><option value="" disabled>Choose</option>{Object.entries(sky.purposes).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}</select></label>
          {s.purpose ? (
            <>
              <Stations title="Stations that command it" sky={sky} chosen={plan.control} onChange={(control) => void set({ control })} />
              <Stations title="Stations that receive its data" sky={sky} chosen={plan.data} onChange={(data) => void set({ data })} />
              {others.length ? <label className="field">Your relay satellites{others.map((r) => <span className="tick" key={r.id}><input type="checkbox" checked={plan.relays.includes(r.id)} onChange={(e) => void set({ relays: e.target.checked ? [...plan.relays, r.id] : plan.relays.filter((x) => x !== r.id) })} />{r.name}, over {num(Math.abs(r.lon), 0)}° {r.lon < 0 ? "west" : "east"}</span>)}</label> : <p className="muted">{sky.closed[0]!.name}: {sky.closed[0]!.note} A relay satellite of your own, standing still over one longitude and in service, can be used here.</p>}
              <Late label={`How many ${p!.users}`} unit="" value={plan.users} onDone={(v) => void set({ users: v })} />
              {p!.live ? null : <><Late label="Data it makes" unit="GB a day" value={plan.gb_day} onDone={(v) => void set({ gb_day: v })} /><Late label="Speed of its radio" unit="Mbit/s" value={plan.rate_mbit_s} onDone={(v) => void set({ rate_mbit_s: v || 1 })} /></>}
              <label className="field">Licence<select value={plan.licence} onChange={(e) => void set({ licence: e.target.value })}><option value="">None</option>{fitting.map((l) => <option key={l.id} value={l.id}>{l.name}: {l.text}</option>)}</select></label>
              {!s.work && s.state !== "lost" ? <>
                <label className="tick"><input type="checkbox" checked={plan.waits} onChange={(e) => void set({ waits: e.target.checked })} />It waits for a command to open its panels</label>
                {plan.waits ? <Late label="Its battery lasts" unit="hours" value={plan.battery_h} onDone={(v) => void set({ battery_h: v || 1 })} /> : null}
                <Button kind="main" busy={busy} onClick={() => void begin()}>Begin the commissioning</Button></> : null}
            </>
          ) : null}
          {s.work ? <><h3>Commissioning</h3><ul className="coming">{s.work.steps.map((x, i) => <li key={i}><b>{x.days < 1 ? `${num(x.days * 24, 1)} hours` : `${num(x.days)} days`}</b><span>{x.name}</span></li>)}</ul><p className="muted">{s.work.told}</p>{s.work.last > sky.day ? <Button small onClick={() => void goDay(s.work!.last)}>Go on to {dayName(Math.ceil(s.work.last))}</Button> : null}</> : p ? <p className="muted">{p.told}</p> : null}
        </section>
      </div>
    </Dialog>
  );
}

/** A number that is sent when the owner has finished typing it. */
function Late({ label, unit, value, onDone }: { label: string; unit: string; value: number; onDone: (v: number) => void }) {
  const [v, setV] = useState<number | null>(value);
  return <div className="part-body" onBlur={() => { if (v !== value) onDone(v ?? 0); }} onKeyDown={(e) => { if (e.key === "Enter" && v !== value) onDone(v ?? 0); }}><Num label={label} unit={unit} value={v} hint="0" onChange={setV} /></div>;
}

function Stations({ title, sky, chosen, onChange }: { title: string; sky: Sky; chosen: string[]; onChange: (ids: string[]) => void }) {
  return (
    <details className="stations"><summary>{title}<small>{chosen.length || "none"}</small></summary>
      {sky.networks.map((n) => {
        const ids = n.stations.map((x) => x.id);
        const all = ids.every((x) => chosen.includes(x));
        return (
          <div key={n.id}>
            <label className="tick"><input type="checkbox" checked={all} onChange={() => onChange(all ? chosen.filter((x) => !ids.includes(x)) : [...new Set([...chosen, ...ids])])} /><b>{n.name}</b></label>
            <div className="chips">{n.stations.map((x) => <button type="button" key={x.id} className={`chip ${chosen.includes(x.id) ? "on" : ""}`} aria-pressed={chosen.includes(x.id)} onClick={() => onChange(chosen.includes(x.id) ? chosen.filter((y) => y !== x.id) : [...chosen, x.id])}>{x.name}</button>)}</div>
            <p className="muted">{n.note}{n.source ? <> <a href={n.source.url} target="_blank" rel="noreferrer">Source</a></> : null}</p>
          </div>
        );
      })}
      {sky.networks.some((n) => n.id === "own") ? null : <p className="muted">An antenna dish that you build on a site of the Earth appears here as a station of your own.</p>}
    </details>
  );
}

/** When in a day somebody hears it. */
function Passes({ c, title }: { c: Contact; title: string }) {
  return (
    <figure className="passes"><figcaption>{title}<small>{c.still ? "all the time" : `${num(c.passes_day, 1)} passes, ${share(c.share)} of the time, longest silence ${num(c.longest_quiet_h, 1)} hours`}</small></figcaption>
      <svg viewBox="0 0 240 22" preserveAspectRatio="none" role="img" aria-label={`Heard for ${share(c.share)} of the time`}><rect x="0" y="4" width="240" height="14" className="quiet" />{c.day.map(([a, b], i) => <rect key={i} x={a * 10} y="4" width={Math.max(0.8, (Math.min(24, b) - a) * 10)} height="14" className="heard" />)}</svg>
      <div className="hoursline"><span>0 h</span><span>6</span><span>12</span><span>18</span><span>24 h</span></div>
    </figure>
  );
}

function Ask({ sky, project, onClose }: { sky: Sky; project: string; onClose: () => void }) {
  const [v, setV] = useState({ name: "", purpose: "observation", satellites: 1, size_m: 1, height_km: 500, steers: true });
  const go = async (): Promise<void> => {
    const r = await attempt(() => post<{ id: string }>("/orbit/licences", { ...v, project_id: project }));
    if (!r) return;
    await refresh("yard", "chronicle");
    game().say(`Asked. The answer is to be expected in ${num(sky.licence.days)} days.`, "good");
    onClose();
  };
  return (
    <Dialog title="Ask for a licence" onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" onClick={() => void go()}>Ask <ChevronRight size={14} /></Button></>}>
      <label className="field">Name of the system<input value={v.name} maxLength={80} placeholder="Given by its purpose" onChange={(e) => setV({ ...v, name: e.target.value })} /></label>
      <label className="field">What it is for<select value={v.purpose} onChange={(e) => setV({ ...v, purpose: e.target.value })}>{Object.entries(sky.purposes).map(([k, x]) => <option key={k} value={k}>{x.name}</option>)}</select></label>
      <div className="part-body">
        <Num label="How many satellites" unit="" value={v.satellites} onChange={(x) => setV({ ...v, satellites: Math.max(1, Math.round(x ?? 1)) })} />
        <Num label="Greatest size of one" unit="m" value={v.size_m} onChange={(x) => setV({ ...v, size_m: x ?? 1 })} />
        <Num label="Height" unit="km" value={v.height_km} onChange={(x) => setV({ ...v, height_km: x ?? 500 })} />
      </div>
      <label className="tick"><input type="checkbox" checked={v.steers} onChange={(e) => setV({ ...v, steers: e.target.checked })} />It has engines and can be brought down</label>
      <p className="muted">{sky.licence.told} <a href={sky.licence.source} target="_blank" rel="noreferrer">Source</a></p>
      <p className="muted">Within seven years of the filing a satellite must use the frequencies. In the United States half of a large system must fly six years after the licence, all of it after nine; otherwise the number is cut.</p>
    </Dialog>
  );
}
