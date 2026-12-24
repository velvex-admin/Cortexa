import { FileUp, Pencil, Plus, Rocket } from "lucide-react";
import { useRef, useState } from "react";
import { attempt, beginPlacing, goSite, refresh, sites as allSites } from "./actions";
import { type Design, type HangarItem, Refused, post, query, send } from "./api";
import { mass, num } from "./format";
import { game, useGame } from "./store";
import { Ask, Button, Empty, Slider } from "./ui";
import { useDesigns, useHangar, useHoldings } from "./worlds";

const GROUPS = ["Launch", "Live", "Power", "Work", "Fly", "Orbit"];

export function Build() {
  const project = useGame((s) => s.project);
  const siteId = useGame((s) => s.siteId);
  const { data: held } = useHoldings();
  const { data: hangar = [] } = useHangar();
  const { data: designs = [] } = useDesigns(project);
  const [picked, setPicked] = useState<HangarItem | null>(null);
  const [naming, setNaming] = useState<{ start?: string; sizes?: Record<string, number>; name: string } | null>(null);
  const sites = held?.places.filter((s) => s.project_id === project) ?? [];
  const site = held?.places.find((s) => s.id === siteId);
  return (
    <>
      <h2>Build</h2>
      <label className="field">Where
        <select value={site?.id ?? ""} onChange={(e) => goSite(e.target.value, 500)}>
          <option value="" disabled>Choose one of your sites</option>
          {sites.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
      </label>
      {!sites.length ? <p className="hint">Claim a place first: go to any world with ground, come close and click it.</p> : null}
      {picked ? <Item item={picked} onBack={() => setPicked(null)} onDesign={(sizes) => setNaming({ start: picked.key, sizes, name: `My ${picked.name.toLowerCase()}` })} /> : (
        <>
          <button type="button" className="gate" onClick={() => game().set({ works: {} })}><Rocket size={22} /><span><b>Rocket works</b><small>Design engines and rockets, try them out, fly them</small></span></button>
          <h3>The Hangar</h3>
          <p className="muted">Ready to put down anywhere.</p>
          {GROUPS.map((g) => (
            <section key={g} className="tiles" aria-label={g}>
              {hangar.filter((i) => i.group === g).map((i) => (
                <button type="button" key={i.key} onClick={() => setPicked(i)}><img src={`/hangar/${i.key}.webp`} alt="" loading="lazy" width={128} height={96} /><span>{i.name}</span></button>
              ))}
            </section>
          ))}
          <h3>Your designs</h3>
          {designs.length ? <div className="list">{designs.map((d) => <DesignRow key={d.id} d={d} />)}</div> : <Empty title="Nothing of your own yet"><p>Start from a block, or open any Hangar structure and change it.</p></Empty>}
          <div className="actions">
            <Button onClick={() => setNaming({ name: "" })}><Plus size={16} />New design</Button>
            <Import project={project} />
          </div>
        </>
      )}
      {naming ? <Ask title="New design" note={naming.start ? "It starts as a copy you can change freely." : "It starts as one block."} start={naming.name} action="Open the workshop" onClose={() => setNaming(null)} onDone={async (name) => {
        const a = await attempt(() => post<Design>("/designs", { project_id: project, name, start: naming.start ?? null, sizes: naming.sizes ?? {} }));
        if (a) { await refresh("designs"); game().set({ workshop: a.id }); }
      }} /> : null}
    </>
  );
}

function DesignRow({ d }: { d: Design }) {
  return (
    <div className="design">
      <button type="button" className="link" onClick={() => game().set(d.latest?.properties.facts.own_works ? { works: { id: d.id } } : { workshop: d.id })}><Pencil size={14} />{d.name}<small>{d.latest ? `version ${d.latest.number}${d.draft ? ", with unsaved changes" : ""}` : "not saved yet"}</small></button>
      {d.latest?.properties.facts.own_works ? <Button small onClick={() => game().set({ mode: "test", testId: null, launch: { version: d.latest!.id, siteId: useGame.getState().siteId ?? undefined } })}>Launch</Button> : null}
      {d.latest ? <Button small onClick={() => void beginPlacing({ name: d.name, versionId: d.latest!.id })}>Place</Button> : null}
    </div>
  );
}

function Item({ item, onBack, onDesign }: { item: HangarItem; onBack: () => void; onDesign: (sizes: Record<string, number>) => void }) {
  const [sizes, setSizes] = useState<Record<string, number>>(() => Object.fromEntries(Object.entries(item.parameters).map(([k, p]) => [k, p.value])));
  const [busy, setBusy] = useState(false);
  const making = useGame((s) => s.making);
  const f = item.facts;
  const place = async (): Promise<void> => {
    setBusy(true);
    await beginPlacing({ name: item.name, item, sizes });
    setBusy(false);
  };
  const carry = async (): Promise<void> => {
    const v = await attempt(() => post<{ id: string }>(`/hangar/${item.key}/version`, { sizes }));
    if (v) game().set({ mode: "test", testId: null, launch: { cargo: v.id, cargoName: item.name } });
  };
  return (
    <section className="item">
      <button type="button" className="back" onClick={onBack}>← The Hangar</button>
      <img src={`/hangar/${item.key}.webp`} alt={item.name} width={320} height={240} />
      <h3>{item.name}</h3>
      {Object.entries(item.parameters).map(([k, p]) => <Slider key={k} label={p.label} unit={p.unit} value={sizes[k] ?? p.value} min={p.min} max={p.max} step={p.step} onChange={(v) => setSizes({ ...sizes, [k]: v })} onDone={() => making?.item?.key === item.key && void place()} />)}
      <p className="muted">
        {[f.mass_kg && `${mass(f.mass_kg)} at the standard size`, f.people && `room for ${num(f.people)}`, f.makes_kw && `${num(f.makes_kw)} kW`, f.max_slope_deg && !f.space_only && `stands on slopes up to ${f.max_slope_deg}°`].filter(Boolean).join(" · ")}
      </p>
      {f.space_only ? <p className="hint">Made for space: a rocket has to carry it up.</p> : null}
      <div className="actions">
        {!f.space_only ? <Button kind="main" busy={busy} disabled={!allSites().length} onClick={() => void place()}>Place it</Button> : !f.stages ? <Button kind="main" onClick={() => void carry()}>Launch it into orbit</Button> : null}
        <Button onClick={() => onDesign(sizes)}><Pencil size={15} />Change its shape</Button>
      </div>
    </section>
  );
}

function Import({ project }: { project: string | null }) {
  const field = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [unit, setUnit] = useState<File | null>(null);
  const bring = async (file: File, u?: string): Promise<void> => {
    setBusy(true);
    try {
      const r = await send<{ id: string; name: string; warnings: string[]; version: { id: string } }>(`/imports?${query({ filename: file.name, project_id: project, unit: u })}`, file);
      await refresh("designs");
      game().say(r.warnings[0] ?? `${r.name} is in your designs.`, r.warnings.length ? "plain" : "good", { label: "Place it", run: () => void beginPlacing({ name: r.name, versionId: r.version.id }) });
    } catch (e) {
      if (e instanceof Refused && e.detail.needs === "unit") setUnit(file);
      else game().say(e instanceof Error ? e.message : String(e), "bad");
    }
    setBusy(false);
  };
  return (
    <>
      <Button busy={busy} onClick={() => field.current?.click()}><FileUp size={16} />Bring in a 3D file</Button>
      <input ref={field} type="file" hidden accept=".step,.stp,.glb,.stl" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) void bring(f); }} />
      {unit ? <div className="askunit"><p>An STL file does not say its unit. What is {unit.name} measured in?</p><div className="chips">{(["mm", "cm", "m", "in", "ft"] as const).map((u) => <button type="button" className="chip" key={u} onClick={() => { const f = unit; setUnit(null); void bring(f, u); }}>{{ mm: "Millimetres", cm: "Centimetres", m: "Metres", in: "Inches", ft: "Feet" }[u]}</button>)}</div></div> : null}
    </>
  );
}
