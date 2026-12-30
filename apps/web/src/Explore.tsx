import { useQuery } from "@tanstack/react-query";
import { ChevronRight, MapPin, Satellite } from "lucide-react";
import { useState } from "react";
import { beside, goPlace, goSite, travel } from "./actions";
import { type NamedPlace, get } from "./api";
import { Empty } from "./ui";
import { distance, place } from "./format";
import { game, useGame } from "./store";
import { SWATCH, useFleet, useHoldings, useWorlds } from "./worlds";

export function Explore() {
  const { data: worlds = [] } = useWorlds();
  const { data: held } = useHoldings();
  const here = useGame((s) => s.status?.body);
  const project = useGame((s) => s.project);
  const { data: up = [] } = useFleet();
  const fleet = up.filter((c) => c.project_id === project);
  const [open, setOpen] = useState<string | null>(null);
  const { data: sights = [] } = useQuery({ queryKey: ["sights", here], queryFn: () => get<NamedPlace[]>(`/sights${here && here !== "sun" ? `?body=${here}` : ""}`), enabled: !!here });
  const main = ["earth", "moon", "mars"].map((id) => worlds.find((w) => w.id === id)).filter((w) => !!w);
  const mine = held?.places.filter((s) => s.project_id === project) ?? [];
  const others = held?.places.filter((s) => s.project_id !== project) ?? [];
  const count = (id: string): number => held?.worlds[id]?.sites ?? 0;
  return (
    <>
      <h2>Earth, Moon and Mars</h2>
      <p className="muted">{held ? `${held.sites} ${held.sites === 1 ? "site" : "sites"}, ${held.structures} structures, ${held.flights} ${held.flights === 1 ? "flight" : "flights"}` : ""}</p>
      <ul className="worlds">
        {main.map((w) => {
          const moons = worlds.filter((m) => m.parent === w.id && m.id !== "moon");
          const inside = open === w.id || moons.some((m) => m.id === here);
          return (
            <li key={w.id}>
              <div className={`world ${here === w.id ? "on" : ""}`}>
                <button type="button" onClick={() => (travel(w.id), setOpen(moons.length ? w.id : open))}><i className="ball" style={{ background: SWATCH[w.id] }} />{w.name}{count(w.id) ? <em title="Your sites here">{count(w.id)}</em> : null}</button>
                {moons.length ? <button type="button" className="more" aria-label={`Moons of ${w.name}`} aria-expanded={inside} onClick={() => setOpen(open === w.id ? null : w.id)}>{moons.length}<ChevronRight size={14} /></button> : null}
              </div>
              {inside && moons.length ? <ul>{moons.map((m) => <li key={m.id} className={`world ${here === m.id ? "on" : ""}`}><button type="button" onClick={() => travel(m.id)}><i className="ball small" style={{ background: SWATCH[m.id] }} />{m.name}{count(m.id) ? <em>{count(m.id)}</em> : null}</button></li>)}</ul> : null}
            </li>
          );
        })}
      </ul>
      {[{ title: "In orbit", list: fleet.filter((c) => c.orbit) }, { title: "Landed", list: fleet.filter((c) => !c.orbit) }].map(({ title, list }) => list.length ? (
        <section key={title}>
          <h3>{title}</h3>
          <div className="list">{list.map((c) => <button type="button" key={c.id} className="link" onClick={() => { beside(c); game().set({ selection: { type: "craft", id: c.id } }); }}><Satellite size={15} />{c.name}<small>{worlds.find((w) => w.id === c.body)?.name}, {c.orbit ? `${distance(c.orbit.low_m)} up` : place(c.ground!.lat, c.ground!.lon)}</small></button>)}</div>
        </section>
      ) : null)}
      <h3>Sites in this project</h3>
      {mine.length ? <div className="list">{mine.map((s) => <button type="button" key={s.id} className="link" onClick={() => goSite(s.id)}><MapPin size={15} />{s.name}<small>{worlds.find((w) => w.id === s.body)?.name}</small></button>)}</div>
        : <Empty title="No sites yet"><p>Go to a world, come close and click the ground to claim it.</p></Empty>}
      {others.length ? <><h3>Sites in your other projects</h3><div className="list">{others.map((s) => <button type="button" key={s.id} className="link" onClick={() => goSite(s.id)}><MapPin size={15} />{s.name}<small>{worlds.find((w) => w.id === s.body)?.name}</small></button>)}</div></> : null}
      {held?.away.length ? <p className="muted">{held.away.length} more {held.away.length === 1 ? "site is" : "sites are"} put away with an older project. <button type="button" className="inline" onClick={() => game().set({ settings: "work" })}>See everything that is kept</button></p> : null}
      {sights.length ? (
        <>
          <h3>{here && here !== "sun" ? `Worth seeing on ${here === "moon" ? "the Moon" : worlds.find((w) => w.id === here)?.name}` : "Worth seeing"}</h3>
          <div className="list">{sights.map((p) => <button type="button" key={p.id} className="link" onClick={() => void goPlace(p.id)}>{p.name}<small>{p.origin || p.kind}</small></button>)}</div>
        </>
      ) : null}
    </>
  );
}
