/** May this flight be made, what stands around the pad if it bursts, and where its pieces come down (D-115). */

import { Ban, Check, Clock, HelpCircle } from "lucide-react";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Label } from "./ui";

interface Row { id: string; state: "kept" | "refused" | "open" | "moved"; text: string; rule: string }
interface Ring { id: string; psi: number; kpa: number; m: number; text: string }
interface Blast { tnt_kg: number; fireball_m: number; fireball_s: number; source: string; rings: Ring[]; near: { name: string; m: number; kpa: number; does: string }[]; left_kg?: number }
interface Expected { casualties: number; climb: number; inhabited_s: number; planned: { name: string; lat: number; lon: number; people_km2: number; casualties: number; aimed?: boolean }[]; worst: { t: number; lat: number; lon: number; people_km2: number }[] }
interface Area { id: "sea" | "air" | "drop"; name: string; km: number; wide_km: number; until_s: number; lat: number[]; lon: number[] }
export interface Judgement { areas?: { rule: string; areas: Area[]; minutes: number; lost_minutes: number } | null; rows: Row[]; refused: string[]; people: Expected; blast: Blast; sources: { people: string; rates: string } }
export interface Debris { pieces: number; area_m2: number; t: number; height_m: number; casualties: number; first_s: number; last_s: number; source: string; rows: { beta: number; name: string; pieces: number; seconds: number; lat: number; lon: number; speed: number; people_km2: number; from_pad_km: number }[]; pad?: Blast }

const NAMES: Record<string, string> = { people: "People below", direction: "Direction", crew: "A way out for the crew", near: "Craft beside the path", sea: "The sea, if the crew must leave", litter: "Fragments in orbit" };
const place = (lat: number, lon: number): string => `${num(Math.abs(lat), 1)}° ${lat < 0 ? "south" : "north"}, ${num(Math.abs(lon), 1)}° ${lon < 0 ? "west" : "east"}`;
const far = (m: number): string => (m < 1000 ? `${num(m)} m` : `${num(m / 1000, 1)} km`);

const COLOUR = { sea: 0x57c7ff, air: 0xffb454, drop: 0xffffff } as const;
const WHAT = { sea: "Closed for ships", air: "Closed for aircraft", drop: "Kept clear for" } as const;

/** Over the picture while the closed areas are outlined. */
export function AreaBar() {
  const name = useGame((s) => s.areas);
  const engine = useGame((s) => s.engine);
  if (!name) return null;
  return <div className="shardbar"><span>{name.title}: <i className="sea" />ships, <i className="air" />aircraft, <i className="drop" />spent stages</span><Button small onClick={() => { engine?.outlines(null); game().set({ areas: null }); }}>Take them away</Button></div>;
}

function Closed({ a, title }: { a: NonNullable<Judgement["areas"]>; title: string }) {
  const show = (): void => {
    const { engine, set } = game();
    engine?.outlines(a.areas.map((x) => ({ lat: x.lat, lon: x.lon, colour: COLOUR[x.id] })));
    set({ areas: { title, of: game().testId }, ...(innerWidth < 900 ? { open: false } : {}) });
  };
  return (
    <details className="closed"><summary>Closed sea and air<small>{a.areas.length ? `${num(Math.max(...a.areas.map((x) => x.km)))} km` : "none"}</small></summary>
      {a.areas.length ? <>
        <ul className="plainlist">{a.areas.map((x, i) => <li key={i}><b>{WHAT[x.id]}{x.id === "drop" ? ` ${x.name}` : ""}</b>: {num(x.km)} km long and up to {num(x.wide_km)} km wide</li>)}</ul>
        <p>They are free again {num(a.minutes)} minutes after lift-off if all goes well. If the rocket is lost, the air stays closed until the lightest pieces are down: about {num(a.lost_minutes)} minutes.</p>
        <Button small onClick={show}>Show them on the globe</Button>
      </> : <p>Nowhere is a ship or an aircraft in more danger than the rule allows.</p>}
      <p className="muted">{a.rule}. The spread of the pieces and the size of what they hit are assumptions of Cortexa. <Label kind="Calculated" /></p>
    </details>
  );
}

export function SafetyView({ j, open }: { j: Judgement; open: boolean }) {
  const p = j.people;
  return (
    <>
      <details className="allowed" open={open}><summary>May it fly?<small>{j.refused.length ? "no" : j.rows.some((r) => r.state === "moved") ? "yes, a little later" : "yes"}</small></summary>
        <ol className="needs">{j.rows.map((r) => <li key={r.id} className={r.state === "kept" ? "good" : r.state === "refused" ? "bad" : r.state === "moved" ? "warn" : ""}>{r.state === "kept" ? <Check size={16} /> : r.state === "refused" ? <Ban size={16} /> : r.state === "moved" ? <Clock size={16} /> : <HelpCircle size={16} />}<div><b>{NAMES[r.id]}</b><p>{r.text}</p>{r.rule ? <small className="muted">{r.rule}</small> : null}</div></li>)}</ol>
        {p.worst.length ? <p className="muted">Its falling point runs over inhabited land for {num(p.inhabited_s)} s. The most dangerous second is {num(p.worst[0]!.t)} s after lift-off: the pieces would come down at {place(p.worst[0]!.lat, p.worst[0]!.lon)}, where {num(p.worst[0]!.people_km2, 1)} people live on a square kilometre.</p> : <p className="muted">Its falling point touches no inhabited land.</p>}
        {p.planned.length ? <ul className="plainlist">{p.planned.map((d, i) => <li key={i}>{d.aimed ? `${d.name} is let go almost in orbit. Its makers aim it at the open sea; that is taken for granted and not counted.` : `${d.name} comes down at ${place(d.lat, d.lon)}, ${num(d.people_km2, 1)} people on a square kilometre there.`}</li>)}</ul> : null}
        <p className="muted">Without air and with the general rates of failure: {j.sources.rates}. People: <a href="https://www.worldpop.org" target="_blank" rel="noreferrer">{j.sources.people}</a>. <Label kind="Calculated" /></p>
      </details>
      {j.areas ? <Closed a={j.areas} title="Closed for this launch" /> : null}
      {j.blast.rings.length ? <details><summary>If it burst on its pad<small>{num(j.blast.tnt_kg / 1000)} t of TNT</small></summary><BlastView b={j.blast} /></details> : null}
    </>
  );
}

function BlastView({ b }: { b: Blast }) {
  return (
    <>
      <p>As much as {num(b.tnt_kg / 1000)} t of TNT by the standard with which NASA keeps people away. The fireball is about {num(b.fireball_m * 2)} m wide and stands {num(b.fireball_s)} s.</p>
      <ul className="plainlist">{b.rings.map((r) => <li key={r.id}><b>{far(r.m)}</b>, {num(r.kpa, 1)} kPa. {r.text}</li>)}</ul>
      {b.near.length ? <><h3>What stands around</h3><ul className="plainlist">{b.near.map((n) => <li key={n.name}><b>{n.name}</b>, {far(n.m)}: {num(n.kpa, 1)} kPa. {n.does}</li>)}</ul></> : null}
      <p className="muted">{b.source}. It lies on the high side. For no real explosion on a pad is the strength published.</p>
    </>
  );
}

export function DebrisView({ d }: { d: Debris }) {
  return (
    <section>
      <h3>Where its pieces come down</h3>
      <p>About {num(d.pieces)} pieces heavier than 300 g, let go {far(d.height_m)} high. The heavy ones are down after {num(d.first_s / 60, 1)} minutes, the lightest shreds after {num(d.last_s / 60)}. So long ships and aircraft stay away.</p>
      <div className="scroll"><table><thead><tr><th>Pieces</th><th>Down after</th><th>From the pad</th><th>Place</th><th>People per km²</th></tr></thead><tbody>{d.rows.map((r) => <tr key={r.beta}><td>{r.name}</td><td>{num(r.seconds / 60, 1)} min</td><td>{num(r.from_pad_km)} km</td><td>{place(r.lat, r.lon)}</td><td>{num(r.people_km2, 1)}</td></tr>)}</tbody></table></div>
      <p className="muted">{d.rows.some((r) => r.people_km2 > 0) ? `On the average of these places ${num(d.casualties, 4)} casualties are to be expected on the ground.` : "Nobody lives there."} {d.source}. For no real rocket is a list of its fragments public. <Label kind="Calculated" /></p>
      {d.pad ? <><h3>It fell back on its pad</h3><BlastView b={d.pad} /></> : null}
    </section>
  );
}
