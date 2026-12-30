/** The card on the right: what is selected, what can be done with it, and where every figure comes from. */

import { useQuery } from "@tanstack/react-query";
import { Eye, Footprints, GitCompareArrows, Hammer, MapPin, Move, Rocket, Trash2, X } from "lucide-react";
import { useEffect, useState } from "react";
import { attempt, beginPlacing, beside, claim, demolish, goSite, refresh, release, rename, startBuilding, travel, visit, walk } from "./actions";
import { type Fitness, type NamedPlace, type Report, type Series, type StructureRow, get, patch, post, query } from "./api";
import { Chart, Skyline } from "./charts";
import { distance, mass, num, place, span } from "./format";
import { Entry } from "./Industry";
import { type Selection as Sel, game, useGame } from "./store";
import { Term } from "./terms";
import { Ask, Button, IconButton, Label, Rename, Row } from "./ui";
import { Yours } from "./Yours";
import { SWATCH, type WorldInfo, near, useFleet, useHoldings, useStructures, useWorlds } from "./worlds";

export function SelectionCard() {
  const selection = useGame((s) => s.selection);
  const hidden = useGame((s) => !!s.making || !!s.flight || s.photo || s.filming);
  const [tab, setTab] = useState<"details" | "sources">("details");
  useEffect(() => setTab("details"), [selection]);
  if (!selection || hidden) return null;
  return (
    <aside className="card" aria-label="Selected">
      <IconButton label="Close" onClick={() => { game().set({ selection: null }); game().engine?.setPin(null); }}>
        <X size={17} />
      </IconButton>
      <Body selection={selection} tab={tab} setTab={setTab} />
    </aside>
  );
}

type TabProps = { tab: "details" | "sources"; setTab: (t: "details" | "sources") => void };

function Tabs({ tab, setTab }: TabProps) {
  return (
    <div className="tabs" role="tablist">
      {(["details", "sources"] as const).map((t) => (
        <button key={t} type="button" role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>
          {t === "details" ? "Details" : "Sources"}
        </button>
      ))}
    </div>
  );
}

function Body({ selection, ...tabs }: { selection: Sel } & TabProps) {
  switch (selection.type) {
    case "world": return <World id={selection.id} {...tabs} />;
    case "ground": return <Ground body={selection.body} lat={selection.lat} lon={selection.lon} title="This spot" {...tabs} />;
    case "place": return <Place place={selection.place} {...tabs} />;
    case "site": return <Site id={selection.id} {...tabs} />;
    case "structure": return <Structure id={selection.id} {...tabs} />;
    case "craft": return <Craft id={selection.id} />;
    case "industry": return <Entry id={selection.id} tab={tabs.tab} tabs={<Tabs {...tabs} />} />;
  }
}

/** Something of the owner's that a flight left behind, in orbit or on the ground. */
function Craft({ id }: { id: string }) {
  const { data = [] } = useFleet();
  const { data: worlds = [] } = useWorlds();
  const c = data.find((x) => x.id === id);
  const engine = useGame((s) => s.engine);
  useEffect(() => () => engine?.chooseCraft(null), [engine, id]);
  if (!c) return null;
  const world = worlds.find((w) => w.id === c.body);
  const o = c.orbit;
  const change = (body: object): Promise<unknown> => attempt(async () => { await patch(`/fleet/${id}`, body); await refresh("fleet"); });
  return (
    <>
      <p className="over">{o ? "In orbit around" : "Standing on"} {world?.name}</p>
      <Rename value={c.name} onSave={(name) => void change({ name })} />
      <dl>
        {o ? <Row name="Orbit" label="Calculated">{distance(o.low_m)} by {distance(o.high_m)}</Row> : null}
        {o ? <Row name={<Term id="inclination" />}>{num(o.inclination_deg, 1)}°</Row> : null}
        {o ? <Row name="Once around">{span(o.period_s)}</Row> : null}
        {c.stays ? <Row name={<Term id="stays_up" />} label="Calculated">{c.stays.least ? "more than " : ""}{span(c.stays.days * 86400)}</Row> : null}
        {c.ground ? <Row name="Place" label="Calculated">{place(c.ground.lat, c.ground.lon)}</Row> : null}
        <Row name={<Term id="mass" />}>{mass(c.mass_kg)}</Row>
        {c.parts.map((p) => <Row key={p.name} name={p.name}>{p.propellant_kg ? `${mass(p.propellant_kg)} of propellant left` : mass(p.dry_kg ?? 0)}</Row>)}
        <Row name="Left by">{c.title}</Row>
      </dl>
      <div className="actions">
        <Button kind="main" onClick={() => beside(c)}>{o ? "Fly beside it" : "Go there"}</Button>
        {c.parts.some((p) => p.thrust_n && p.propellant_kg) ? <Button onClick={() => game().set({ mode: "test", open: true, testId: null, launch: { resume: id, profile: "own" } })}>Fly on with it</Button> : null}
        <Button kind="quiet" onClick={() => game().set({ mode: "test", open: true, testId: c.flight })}>See its flight</Button>
        <Button kind="quiet" onClick={() => void change({ retired: true }).then(() => { game().set({ selection: null }); game().say(`${c.name} is out of sight. The record of its flight stays.`, "plain", { label: "Undo", run: () => void change({ retired: false }) }); })}>Take it away</Button>
      </div>
      {o ? <p className="muted">The day stands still, and so does the craft: always above the same ground.</p> : null}
    </>
  );
}

function World({ id, tab, setTab }: { id: string } & TabProps) {
  const { data: worlds } = useWorlds();
  const { data: held } = useHoldings();
  const w = worlds?.find((x) => x.id === id);
  if (!w) return null;
  const parent = worlds?.find((x) => x.id === w.parent);
  const mine = held?.places.filter((s) => s.body === id) ?? [];
  const kind = w.class === "star" ? "Our star" : w.class === "moon" ? `Moon of ${parent?.name}` : "Rocky planet";
  return (
    <>
      <p className="over">{kind}</p>
      <h2><i className="ball" style={{ background: SWATCH[id] }} />{w.name}</h2>
      <Tabs tab={tab} setTab={setTab} />
      {tab === "details" ? (
        <>
          <dl>
            <Row name="Across">{num((w.radii[0] * 2) / 1000)} km</Row>
            {id !== "sun" ? <Row name="Your weight">{num(w.surface_gravity / 9.80665, 2)} × Earth</Row> : null}
            <Row name={id === "sun" ? "Turns once in" : "A turn takes"}>{span(Math.abs(w.day))}</Row>
            {w.parent ? <Row name={w.class === "moon" ? "A lap takes" : "A year takes"}>{span(w.orbit_period)}</Row> : null}
            {w.parent ? <Row name={w.class === "moon" ? `From ${parent?.name}` : "From the Sun"}>{distance(w.orbit_radius)}</Row> : null}
            <Row name="Air">{w.atmosphere || "None"}</Row>
            <Row name="Ground">{w.solid ? "You can land and build" : "No ground to stand on"}</Row>
          </dl>
          {mine.length ? (
            <section>
              <h3>Yours here</h3>
              {mine.map((s) => <button type="button" key={s.id} className="link" onClick={() => goSite(s.id)}><MapPin size={15} />{s.name}</button>)}
            </section>
          ) : w.solid ? <p className="hint">Come closer and click the ground to claim a place.</p> : null}
          {w.moons.length ? (
            <section>
              <h3>Moons</h3>
              <div className="chips">{w.moons.map((m) => <button type="button" key={m} className="chip" onClick={() => travel(m)}><i className="ball" style={{ background: SWATCH[m] }} />{worlds?.find((x) => x.id === m)?.name}</button>)}</div>
            </section>
          ) : null}
          <div className="actions"><Button kind="main" onClick={() => travel(id)}>Go to {w.name}</Button></div>
        </>
      ) : <WorldSources w={w} />}
    </>
  );
}

function WorldSources({ w }: { w: WorldInfo }) {
  const all = [...(w.surface.color?.layers ?? []), ...(w.surface.night?.layers ?? []), ...(w.surface.clouds?.layers ?? [])];
  return (
    <div className="sources">
      {all.map((l) => (
        <article key={l.id}>
          <h4>{l.title}<Label kind="Real" /></h4>
          <p>{l.attribution}{l.period ? ` · ${l.period}` : ""}{l.resolution_m ? ` · up to ${distance(l.resolution_m)} per pixel` : ""}</p>
          {l.notes ? <p className="note">{l.notes}</p> : null}
          <a href={l.landing} target="_blank" rel="noreferrer">{l.licence}</a>
        </article>
      ))}
      {w.height_sources.map((h) => (
        <article key={h.id}>
          <h4>{h.title}<Label kind="Real" /></h4>
          <p>{h.attribution}</p>
          <p className="note">Heights {h.vertical}.</p>
        </article>
      ))}
      {!all.length ? <p className="muted">Its colour is drawn by eye. No map is used.</p> : null}
      <article>
        <h4>Position and rotation<Label kind="Calculated" /></h4>
        <p>NASA JPL ephemerides read with NAIF SPICE. The planets are held as they stand on 23 November 2028, when the journey to Mars needs the least fuel.</p>
      </article>
      {["earth", "mars"].includes(w.id) ? <article><h4>Colour of the sky<Label kind="Illustrative" /></h4><p>{w.id === "earth" ? "Drawn from the measured scattering of clean air, without local haze or weather. The Sun is drawn high in the east wherever you look, so that it is always day; the night button puts it behind the Earth." : "Shaped by eye after rover photographs. Dust changes it from day to day."}</p></article> : null}
    </div>
  );
}

/** The moment for which conditions are asked: Earth has only day and night, the others follow their own clocks. */
const useMoment = (body: string): { now: number; et: number | undefined; night: boolean } => {
  const step = body === "moon" ? 21600 : 1800;
  const now = useGame((s) => (!s.status ? 0 : body === "earth" ? 1 : Math.round(s.status.time / step)));
  const night = useGame((s) => s.night) && body === "earth";
  return { now, et: body === "earth" ? undefined : now * step, night };
};

const useReport = (body: string, lat: number, lon: number) => {
  const { now, et, night } = useMoment(body);
  const ask = (fine: boolean) => ({
    queryKey: ["report", body, lat.toFixed(5), lon.toFixed(5), now, night, fine], queryFn: () => get<Report>(`/report?${query({ body, lat, lon, et, night, fine })}`),
    placeholderData: (old: Report | undefined) => (old && Math.abs(old.location.latitude - lat) < 1e-4 && Math.abs(old.location.longitude - lon) < 1e-4 ? old : undefined),
  });
  // at once with the terrain on this computer, then with the finest there is
  const quick = useQuery({ ...ask(false), enabled: now !== 0 });
  const fine = useQuery({ ...ask(true), enabled: now !== 0 && quick.data?.location.horizon === "coarse", retry: false });
  return { ...quick, data: fine.data ?? quick.data, refining: fine.isFetching };
};

function Drawn({ series: s, title }: { series: Series; title: string }) {
  if (s.rise) return <Skyline rise={s.rise} sun={s.sun ?? []} earth={s.earth} />;
  if (!s.hours || !s.courses) return null;
  const long = s.hours.at(-1)! > 48;
  return <Chart title={title} unit={s.unit ?? ""} x={s.hours} courses={s.courses} now={s.now} zero={false}
    along={(v) => (long ? `after ${num(v / 24, 1)} days` : `at ${String(Math.floor(v)).padStart(2, "0")}:${String(Math.floor((v % 1) * 60)).padStart(2, "0")} local time`)}
    times={long ? { at: [0, 120, 240, 360, 480, 600, 720], text: (v) => num(v / 24), name: "days" } : { at: [0, 6, 12, 18, 24], text: (v) => `${v}`, name: "hours, local solar time" }} />;
}

export function Quantities({ body, lat, lon, tab }: { body: string; lat: number; lon: number; tab: "details" | "sources" }) {
  const { data, error, isPending, refining } = useReport(body, lat, lon);
  const [open, setOpen] = useState<string | null>(null);
  if (error) return <p className="note bad">{error.message}</p>;
  if (isPending || !data) return <div className="loading"><span className="spin" /> Looking at the ground, the air and the sky here</div>;
  if (tab === "sources")
    return (
      <div className="sources">
        {data.quantities.map((q) => (
          <article key={q.key}>
            <h4>{q.name}<Label kind={q.label} /></h4>
            <p>{q.source}</p>
            <p className="note">{[q.uncertainty, q.conditions, q.valid_for && `for ${q.valid_for}`, q.status !== "current" && q.status].filter(Boolean).join(" · ")}</p>
          </article>
        ))}
      </div>
    );
  return (
    <dl className="facts">
      {data.quantities.map((q) => (
        <div className={`row ${q.status !== "current" ? "dim" : ""}`} key={q.key} title={q.conditions}>
          <dt>{q.series ? <button type="button" aria-expanded={open === q.key} title="Show its course" onClick={() => setOpen(open === q.key ? null : q.key)}>{q.name}</button> : q.name}</dt>
          <dd>{q.text}<Label kind={q.label} /></dd>
          {q.series && open === q.key ? <div className="wide"><Drawn series={q.series} title={q.name} /></div> : null}
        </div>
      ))}
      {refining ? <p className="note"><span className="spin" /> Looking at the horizon with finer terrain</p> : null}
    </dl>
  );
}

function Ground({ body, lat, lon, title, tab, setTab }: { body: string; lat: number; lon: number; title: string } & TabProps) {
  const { data } = useReport(body, lat, lon);
  const near = data?.near;
  return (
    <>
      <p className="over">{place(lat, lon)}</p>
      <h2>{near ? near.name : title}</h2>
      {near ? <p className="sub">{near.kind} nearby</p> : null}
      <Yours body={body} lat={lat} lon={lon} />
      <Tabs tab={tab} setTab={setTab} />
      <Quantities body={body} lat={lat} lon={lon} tab={tab} />
      <PlaceActions body={body} lat={lat} lon={lon} name={near?.name ?? ""} />
    </>
  );
}

function PlaceActions({ body, lat, lon, name }: { body: string; lat: number; lon: number; name: string }) {
  const [asking, setAsking] = useState(false);
  const { data: held } = useHoldings();
  const { data: worlds } = useWorlds();
  const mine = near(held?.places, body, lat, lon, 1000, worlds?.find((w) => w.id === body)?.radii[0] ?? 6.4e6)[0];
  return (
    <div className="actions">
      {mine ? <Button kind="main" onClick={() => goSite(mine.id)}><MapPin size={16} />Open your site</Button> : null}
      <Button kind={mine ? "quiet" : "main"} onClick={() => setAsking(true)}><MapPin size={16} />{mine ? "Claim another place here" : "Claim this place"}</Button>
      <Button onClick={() => walk(body, lat, lon)}><Footprints size={16} />Walk here</Button>
      <Button kind="quiet" onClick={() => visit(body, lat, lon, 1800, 65)}><Eye size={16} />Look closer</Button>
      {asking ? <Ask title="Claim this place" note="Give it a name. You can change it later." start={name} action="Claim it" onDone={(n) => claim(body, lat, lon, n)} onClose={() => setAsking(false)} /> : null}
    </div>
  );
}

function Place({ place: p, tab, setTab }: { place: NamedPlace } & TabProps) {
  const origin = p.origin?.replace(/^"|"$/g, "");
  return (
    <>
      <p className="over">{p.kind}{p.region ? ` · ${p.region}` : ""}</p>
      <h2>{p.name}</h2>
      {origin ? <p className="sub">{origin}</p> : null}
      <Yours body={p.body} lat={p.lat} lon={p.lon} />
      <Tabs tab={tab} setTab={setTab} />
      {tab === "sources" && p.source ? <div className="sources"><article><h4>The name<Label kind="Real" /></h4><p>{p.source.attribution}</p><a href={p.link || p.source.landing} target="_blank" rel="noreferrer">{p.source.licence}</a></article></div> : null}
      {p.size_km && tab === "details" ? <dl><Row name="Across">{num(p.size_km)} km</Row></dl> : null}
      <Quantities body={p.body} lat={p.lat} lon={p.lon} tab={tab} />
      <PlaceActions body={p.body} lat={p.lat} lon={p.lon} name={p.name} />
    </>
  );
}

function Site({ id, tab, setTab }: { id: string } & TabProps) {
  const { data: held } = useHoldings();
  const { data: all } = useStructures();
  const { data: worlds } = useWorlds();
  const compare = useGame((s) => s.compareSites);
  const [sure, setSure] = useState(false);
  const s = held?.places.find((x) => x.id === id);
  if (!s) return <p className="muted">This site is no longer yours.</p>;
  const here = all?.filter((x) => x.site_id === id) ?? [];
  const rocket = here.find((x) => x.properties.facts.stages);
  return (
    <>
      <p className="over">Your site · {worlds?.find((w) => w.id === s.body)?.name} · {place(s.latitude, s.longitude)}</p>
      <Rename value={s.name} onSave={(n) => void rename(id, n)} />
      <Tabs tab={tab} setTab={setTab} />
      {tab === "details" && here.length ? (
        <section>
          <h3>Standing here</h3>
          <div className="list">{here.map((x) => <button type="button" key={x.id} className="link" onClick={() => focusStructure(x)}>{x.name}{x.latest_number > x.number ? <small>new version waiting</small> : null}</button>)}</div>
        </section>
      ) : null}
      <Quantities body={s.body} lat={s.latitude} lon={s.longitude} tab={tab} />
      <div className="actions">
        <Button kind="main" onClick={() => startBuilding(id)}><Hammer size={16} />Build here</Button>
        <Button onClick={() => game().set({ mode: "test", open: true, launch: { siteId: id, version: rocket?.version_id }, testId: null })}><Rocket size={16} />Launch from here</Button>
        <Button kind="quiet" onClick={() => goSite(id)}><Eye size={16} />Go there</Button>
        <Button kind="quiet" onClick={() => walk(s.body, s.latitude, s.longitude)}><Footprints size={16} />Walk here</Button>
        <Button kind="quiet" onClick={() => {
          const next = [...compare.filter((c) => c !== id), id].slice(-2);
          game().set({ compareSites: next });
          if (next.length === 1) game().say("Now choose Compare on another of your sites.");
        }}><GitCompareArrows size={16} />Compare</Button>
        {sure ? <Button kind="danger" onClick={() => void release(id)}>Yes, let it go</Button> : <Button kind="quiet" onClick={() => setSure(true)}><Trash2 size={16} />Let it go</Button>}
      </div>
    </>
  );
}

export function focusStructure(x: StructureRow): void {
  const { engine, set } = game();
  set({ selection: { type: "structure", id: x.id } });
  const p = engine?.placeOf(x.id);
  if (p) void engine?.view.go({ body: p.body, lat: p.lat, lon: p.lon, range: Math.max(40, Math.hypot(...x.properties.size_m) * 2.3), tilt: 64, heading: engine.view.pose.heading });
  else goSite(x.site_id);
}

function Structure({ id, tab, setTab }: { id: string } & TabProps) {
  const { data: all } = useStructures();
  const { data: held } = useHoldings();
  const s = all?.find((x) => x.id === id);
  const { now, et, night } = useMoment(held?.places.find((p) => p.id === s?.site_id)?.body ?? "earth");
  const fit = useQuery({ queryKey: ["fitness", id, now, night, s?.east, s?.north], queryFn: () => get<Fitness[]>(`/structures/${id}/fitness?${query({ et, night })}`), enabled: !!s && now !== 0 });
  const [sure, setSure] = useState(false);
  if (!s) return <p className="muted">It is no longer standing.</p>;
  const f = s.properties.facts;
  const size = s.properties.size_m;
  return (
    <>
      <p className="over">{s.origin === "hangar" ? "From the Hangar" : s.origin === "import" ? "Brought in from a file" : "Your design"} · version {s.number}</p>
      <h2>{s.name}</h2>
      <Tabs tab={tab} setTab={setTab} />
      {tab === "details" ? (
        <>
          {fit.data?.length ? <ul className="fit">{fit.data.map((x) => <li key={x.text} className={x.level}>{x.text}</li>)}</ul> : null}
          <dl>
            <Row name="Size">{size.map((v) => num(v, v < 10 ? 1 : 0)).join(" × ")} m</Row>
            {f.mass_kg ? <Row name="Mass">{mass(f.mass_kg)}</Row> : null}
            {f.people ? <Row name="Room for">{num(f.people)} people</Row> : null}
            {f.makes_kw ? <Row name="Makes">{num(f.makes_kw)} kW</Row> : null}
            {f.panel_area_m2 ? <Row name="Panels">{num(f.panel_area_m2)} m²</Row> : null}
            {f.payload_kg ? <Row name="Can carry">{mass(f.payload_kg)}</Row> : null}
            {f.capacity_kg ? <Row name="Holds">{mass(f.capacity_kg)} of propellant</Row> : null}
          </dl>
        </>
      ) : (
        <div className="sources">
          <article><h4>Shape<Label kind="Illustrative" /></h4><p>{s.origin === "hangar" ? "A generic structure designed for Cortexa. It copies no real product." : s.origin === "import" ? "Your imported file, kept as it arrived." : "Your own design."}</p></article>
          <article><h4>Mass<Label kind={f.mass_from?.startsWith("entered") ? "Entered" : "Calculated"} /></h4><p>{f.mass_from ?? "Estimated from its size and typical materials."}</p></article>
        </div>
      )}
      <div className="actions">
        {f.stages && !f.space_only ? <Button kind="main" onClick={() => game().set({ mode: "test", open: true, testId: null, launch: { siteId: s.site_id, version: s.version_id } })}><Rocket size={16} />Fly it</Button> : null}
        <Button onClick={() => void beginPlacing({ name: s.name, moving: s })}><Move size={16} />Move</Button>
        {s.latest_number > s.number ? <Button onClick={() => void attempt(async () => { const n = await post<{ id: string }>(`/structures/${s.id}/update`); await refresh("structures"); game().set({ selection: { type: "structure", id: n.id } }); })}>Swap for version {s.latest_number}</Button> : null}
        {s.origin === "owner" ? <Button kind="quiet" onClick={() => game().set({ workshop: s.asset_id })}>Open in the workshop</Button> : null}
        <Button kind="quiet" onClick={() => goSite(s.site_id)}><Eye size={16} />Its site</Button>
        {sure ? <Button kind="danger" onClick={() => void demolish(s)}>Yes, remove it</Button> : <Button kind="quiet" onClick={() => setSure(true)}><Trash2 size={16} />Remove</Button>}
      </div>
    </>
  );
}
