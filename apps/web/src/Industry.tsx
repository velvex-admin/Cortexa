/** The real space industry as it stood on 31 December 2026: the list, one entry, and entries side by side. */

import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Globe2, Puzzle, Rocket, Scale, X } from "lucide-react";
import { type ReactNode, useEffect, useMemo, useState } from "react";
import { leaveFlight, showEntry, visitPlace, world } from "./actions";
import { type EntryBrief, type EntryFull, type EntryLink, type Figure, get, query } from "./api";
import { useOpenThings } from "./Completing";
import { useShelf } from "./Fly";
import { dates } from "./format";
import { game, useGame } from "./store";
import { Term } from "./terms";
import { Button, Dialog, Empty, Label } from "./ui";
import { useIndustry, useStations } from "./worlds";
import { Yours } from "./Yours";

const HARDWARE = ["rocket", "engine", "ship", "lander", "rover", "suit", "station", "power", "spacecraft", "technology"];

export function Status({ id }: { id: string | null | undefined }) {
  const { data } = useIndustry();
  const s = id ? data?.status[id] : null;
  return s ? <span className={`stand stand-${id}`} title={s.means}>{s.name}</span> : null;
}

// -- the list ---------------------------------------------------------------------------------------------------------------

export function Industry() {
  const { data } = useIndustry();
  const { text, kind, region, status, near } = useGame((s) => s.industry);
  const chosen = useGame((s) => s.compareEntries);
  const here = useGame((s) => s.status?.body);
  const current = useGame((s) => (s.selection?.type === "industry" ? s.selection.id : null));
  const change = (x: Partial<ReturnType<typeof game>["industry"]>): void => game().set({ industry: { ...game().industry, ...x } });
  const words = text.trim();
  const { data: hits } = useQuery({ queryKey: ["industry", "search", words], queryFn: () => get<string[]>(`/industry/search?${query({ q: words })}`), enabled: words.length > 1, placeholderData: (o) => o, staleTime: Infinity });
  const shown = useMemo(() => {
    if (!data) return [];
    const rank = words.length > 1 && hits ? new Map(hits.map((id, i) => [id, i])) : null;
    return data.entries
      .filter((e) => (!rank || rank.has(e.id)) && (!kind || e.kind === kind) && (!region || e.regions.includes(region)) && (!status || e.status === status) && (!near || (e.body === here)))
      .sort((a, b) => (rank ? rank.get(a.id)! - rank.get(b.id)! : a.tier.localeCompare(b.tier) || a.name.localeCompare(b.name)));
  }, [data, hits, words, kind, region, status, near, here]);
  if (!data) return <span className="spin" />;
  const elsewhere = words.length > 1 && hits && !shown.length ? hits.length : 0;
  const narrowed = words.length > 1 || kind || region || status || near;
  const groups = Object.entries(data.kinds).map(([k, name]) => ({ k, name, n: data.entries.filter((e) => e.kind === k && (!region || e.regions.includes(region))).length }));
  return (
    <>
      <h2>The industry</h2>
      <p className="muted">{data.entries.length} entries, as it stood on 31 December 2026. Every figure names its source. What nobody has published is left empty.</p>
      <input value={text} placeholder="Search the register" aria-label="Search the register" onChange={(e) => change({ text: e.target.value })} />
      <div className="pair">
        <select aria-label="Whose" value={region} onChange={(e) => change({ region: e.target.value })}><option value="">Every country</option>{Object.entries(data.regions).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
        <select aria-label="State" value={status} onChange={(e) => change({ status: e.target.value })}><option value="">Any state</option>{Object.entries(data.status).map(([k, s]) => <option key={k} value={k}>{s.name}</option>)}</select>
      </div>
      {chosen.length ? (
        <div className="picked">
          {chosen.map((id) => <button type="button" className="chip" key={id} title="Take it out of the comparison" onClick={() => game().set({ compareEntries: chosen.filter((x) => x !== id) })}>{data.entries.find((e) => e.id === id)?.name}<X size={12} /></button>)}
          <Button small kind="main" disabled={chosen.length < 2} onClick={() => game().set({ comparing: true })}><Scale size={14} />Compare {chosen.length}</Button>
        </div>
      ) : null}
      {!narrowed ? (
        <div className="list">{groups.map((g) => <button type="button" className="link" key={g.k} onClick={() => change({ kind: g.k })}>{g.name}<small>{g.n}</small><ChevronRight size={14} /></button>)}<button type="button" className="link" onClick={() => game().set({ completing: "" })}><Puzzle size={15} />Things with open parts<ChevronRight size={14} /></button></div>
      ) : (
        <>
          <button type="button" className="back" onClick={() => change({ text: "", kind: "", region: "", status: "", near: false })}>← All kinds</button>
          <h3>{kind ? data.kinds[kind] : "Found"} <small>{shown.length}</small></h3>
          {kind === "place" ? <label className="switch"><input type="checkbox" checked={near} onChange={(e) => change({ near: e.target.checked })} /><span>Only on {world(here ?? "earth")?.name ?? "this world"}</span></label> : null}
          {shown.length ? <ul className="entries">{shown.slice(0, 250).map((e) => <Line key={e.id} e={e} on={current === e.id} chosen={chosen} />)}</ul> : <Empty title="Nothing fits these choices">{elsewhere ? <Button small onClick={() => change({ kind: "", region: "", status: "", near: false })}>Show {elsewhere} found in the whole register</Button> : <p>Change the search or the choices above.</p>}</Empty>}
        </>
      )}
    </>
  );
}

function Line({ e, on, chosen }: { e: EntryBrief; on: boolean; chosen: string[] }) {
  const { data } = useIndustry();
  const inside = chosen.includes(e.id);
  return (
    <li className={on ? "on" : ""}>
      <button type="button" onClick={() => showEntry(e.id)}><b>{e.name}</b><small>{[e.kind === "place" ? data?.types[e.type ?? ""] : null, e.who, e.body && e.body !== "earth" ? world(e.body)?.name : null].filter(Boolean).join(" · ")}</small></button>
      <Status id={e.status} />
      {HARDWARE.includes(e.kind) ? <input type="checkbox" aria-label={`Compare ${e.name}`} title="Compare" checked={inside} disabled={!inside && chosen.length >= 6} onChange={() => game().set({ compareEntries: inside ? chosen.filter((x) => x !== e.id) : [...chosen, e.id] })} /> : null}
    </li>
  );
}

// -- one entry ----------------------------------------------------------------------------------------------------------------

export function Entry({ id, tab, tabs }: { id: string; tab: "details" | "sources"; tabs: ReactNode }) {
  const { data: e, error } = useQuery({ queryKey: ["industry", "one", id], queryFn: () => get<EntryFull>(`/industry/${id}`), staleTime: Infinity });
  const chosen = useGame((s) => s.compareEntries);
  const { data: shelf } = useShelf();
  const { data: stations } = useStations();
  const { data: openOnes } = useOpenThings();
  const rocket = shelf?.rockets.find((r) => r.id === id);
  const craft = shelf?.craft.find((c) => c.id === id);
  const gaps = openOnes?.groups.flatMap((g) => g.rows).find((r) => r.id === id);
  const aloft = stations?.find((s) => s.entry === id);
  if (error) return <p className="note bad">{error.message}</p>;
  if (!e) return <span className="spin" />;
  const inside = chosen.includes(id);
  return (
    <>
      <p className="over">{e.type_name ?? e.kind_name}{e.who ? <> · <button type="button" className="inline" onClick={() => showEntry(e.who!.id)}>{e.who.name}</button></> : null}</p>
      <h2>{e.name}</h2>
      <p className="stands"><Status id={e.status} />{e.trl ? <Term id="trl"><span className="level">Readiness level {e.trl}</span></Term> : null}</p>
      {tabs}
      {tab === "sources" ? (
        <div className="sources">
          <p className="muted">Pages that were opened and read for this entry. Last confirmed: {e.confirmed}.</p>
          {e.sources.map((s) => <article key={s.id}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a><p>{s.publisher}, read on {s.read}</p></article>)}
        </div>
      ) : (
        <>
          {e.body && e.lat !== undefined ? <Yours body={e.body} lat={e.lat} lon={e.lon!} reach={e.type === "launch_site" ? 12e3 : 3e3} /> : null}
          <p>{e.summary}</p>
          <p className="now"><b>On 31 December 2026</b>{e.now}</p>
          {e.trl_note ? <p className="muted">Readiness level {e.trl}: {e.trl_note}</p> : null}
          <div className="actions">
            {e.body && e.lat !== undefined ? <Button kind="main" onClick={() => visitPlace(e)}><Globe2 size={15} />Go there</Button> : null}
            {aloft ? <Button kind="main" onClick={() => { leaveFlight(); game().engine?.visitCraft(aloft.id); }}><Globe2 size={15} />Fly beside it</Button> : null}
            {(rocket && !rocket.problem) || craft?.parts.length ? <Button kind="main" onClick={() => game().set({ mode: "test", open: true, testId: null, launch: rocket ? { rocket: id } : { craft: id } })}><Rocket size={15} />Fly it</Button> : null}
            {gaps ? <Button kind={rocket?.problem ? "main" : "plain"} onClick={() => game().set({ completing: id })}><Puzzle size={15} />{gaps.open ? "Complete it" : "Its estimates"}</Button> : null}
            {HARDWARE.includes(e.kind) ? <Button onClick={() => game().set({ compareEntries: inside ? chosen.filter((x) => x !== id) : [...chosen, id].slice(-6) })}><Scale size={15} />{inside ? "Out of the comparison" : "Compare"}</Button> : null}
          </div>
          {gaps?.open ? <p className="muted">{gaps.open} {gaps.open === 1 ? "figure" : "figures"} that a {e.kind === "suit" ? "test" : "flight"} needs {gaps.open === 1 ? "is" : "are"} not published. You can fill these places yourself, with recommendations, and test the whole against what is known.{gaps.latest ? ` You have saved version ${gaps.latest.number}.` : ""}</p> : rocket?.problem ? <p className="muted">It cannot be flown in Cortexa. {rocket.problem}</p> : null}
          {e.date ? <p className="muted">{[e.mission, dates(e.date), e.outcome].filter(Boolean).join(" · ")}</p> : null}
          {e.steps?.length ? <Ladder e={e} /> : null}
          <Figures title="Figures" list={e.figures} />
          <Figures title="What it can do" list={e.limits} />
          {e.orbit?.text ? <p className="muted">Orbit: {e.orbit.text}</p> : null}
          {e.facts && !Array.isArray(e.facts) ? <dl className="words">{Object.entries(e.facts).map(([k, v]) => <div key={k}><dt>{k.replace(/_/g, " ")}</dt><dd>{String(v)}</dd></div>)}</dl> : null}
          {Array.isArray(e.facts) ? e.facts.map((f) => <p className="muted" key={f}>{f}</p>) : null}
          {e.stages.map((s, i) => <details key={i} className="stage"><summary>{s.name}{s.count > 1 ? `, ${s.count} of them` : ""}<small>{s.engines ? `${s.engines} × ` : ""}{s.engine_name ?? ""}</small></summary>{s.engine ? <button type="button" className="inline" onClick={() => showEntry(s.engine!)}>{s.engine_name}</button> : null}<Figures list={s.figures} /></details>)}
          {e.parts.length ? <h3>Parts, from the lowest to the highest</h3> : null}
          {e.parts.map((s) => <details key={s.name} className="stage"><summary>{s.name}<small>{s.passive ? "no engine that is calculated" : ""}</small></summary><Figures list={s.figures} /></details>)}
          {e.pads.length ? <><h3>Pads</h3><div className="list">{e.pads.map((p) => <button type="button" className="link" key={p.id} onClick={() => visitPlace({ id: e.id, body: e.body!, lat: p.lat, lon: p.lon, type: "pad" })}>{p.name}<small>{p.rockets.map((r) => r.name).join(", ") || p.status}</small></button>)}</div>
            {e.pads.some((p) => p.towers.length) ? <><h3>What stands on the pads</h3>{e.pads.filter((p) => p.towers.length).map((p) => <details key={p.id} className="stage"><summary>{p.name}<small>{p.towers.length}</small></summary><Figures list={p.towers} /></details>)}<p className="muted">Heights above the ground of the pad. Lattice, floors and arms are drawn to look right. <Label kind="Illustrative" /></p></> : null}</> : null}
          {e.corridors?.length ? <section><h3>Directions of launch</h3><ul className="corridors">{e.corridors.map((c) => <li key={c.text}>{c.text} <small>Source: <a href={c.source.url} target="_blank" rel="noreferrer">{c.source.title}</a></small></li>)}</ul></section> : null}
          {e.december?.length ? <><Figures title="December weather" list={e.december} /><p className="muted">Averages of many Decembers, no forecast. They are used at the review before a launch.</p></> : null}
          {e.evidence?.length ? <><h3>Evidence</h3><ul className="proofs">{e.evidence.map((v, i) => <li key={i}><b>{dates(v.date)}</b>{v.what} {v.result}</li>)}</ul></> : null}
          {e.unproven ? <p><b>Not proven.</b> {[e.unproven].flat().join(" ")}</p> : null}
          {e.next ? <p><b>Next.</b> {[e.next].flat().join(" ")}</p> : null}
          <Links title="Belongs with" list={e.links} />
          <Links title="Named by" list={e.named_by} />
        </>
      )}
    </>
  );
}

const MARK: Record<string, string> = { published: "P", measured: "M", estimate: "E", not_published: "–" };

export function Basis({ f }: { f: Figure }) {
  const { data } = useIndustry();
  const b = data?.basis[f.basis];
  const why = [b ? `${b.name}: ${b.means}.` : "", f.as_of ? `As of ${f.as_of}.` : "", f.source ? `Source: ${f.source.title}` : ""].filter(Boolean).join(" ");
  const mark = <span className={`basis basis-${f.basis}`} title={why} aria-label={b?.name}>{MARK[f.basis]}</span>;
  return f.source ? <a href={f.source.url} target="_blank" rel="noreferrer" title={why}>{mark}</a> : mark;
}

function Figures({ title, list }: { title?: string; list: Figure[] }) {
  if (!list.length) return null;
  return (
    <section>
      {title ? <h3>{title}</h3> : null}
      <dl className="figures">{list.map((f, i) => <div key={i}><dt>{f.label}</dt><dd><span className={f.basis === "not_published" ? "muted" : ""}>{f.range ?? f.text}</span><Basis f={f} /></dd>{f.note ? <small>{f.note}</small> : null}</div>)}</dl>
    </section>
  );
}

function Ladder({ e }: { e: EntryFull }) {
  const [all, setAll] = useState(false);
  const steps = e.steps!;
  const first = steps.findIndex((s) => s.state !== "done");
  const from = all || first < 0 ? 0 : Math.max(0, first - 2);
  return (
    <section>
      <h3>Steps, in the order the programme set</h3>
      <div className="actions"><Button kind="main" onClick={() => game().set({ mode: "programmes", programme: { id: e.id } })}>Carry on this programme</Button></div>
      {from ? <button type="button" className="back" onClick={() => setAll(true)}>Show {from} earlier steps</button> : null}
      <ol className="ladder">{steps.slice(from).map((s) => <li key={s.id} className={s.state}><b>{s.name}</b><small>{s.state === "done" ? "Done" : s.state === "next" ? "Next" : "Planned"}, {dates(s.date)}</small><p>{s.what}</p><p className="muted">Proves: {s.proves}</p></li>)}</ol>
    </section>
  );
}

function Links({ title, list }: { title: string; list: EntryLink[] }) {
  const [all, setAll] = useState(false);
  if (!list.length) return null;
  return (
    <section>
      <h3>{title}</h3>
      <div className="chips">{list.slice(0, all ? 99 : 10).map((l) => <button type="button" className="chip" key={l.id} onClick={() => showEntry(l.id)}>{l.name}</button>)}{!all && list.length > 10 ? <button type="button" className="chip" onClick={() => setAll(true)}>and {list.length - 10} more</button> : null}</div>
    </section>
  );
}

// -- side by side ---------------------------------------------------------------------------------------------------------------

export function CompareEntries() {
  const ids = useGame((s) => s.compareEntries);
  const open = useGame((s) => s.comparing);
  const { data } = useQuery({ queryKey: ["industry", "compare", ids.join()], queryFn: () => get<{ entries: EntryBrief[]; rows: { key: string; label: string; cells: (Figure | null)[] }[] }>(`/industry/compare?${query({ ids: ids.join() })}`), enabled: open && ids.length > 1, placeholderData: (o) => o });
  useEffect(() => { if (open && ids.length < 2) game().set({ comparing: false }); }, [open, ids.length]);
  if (!open || !data) return null;
  const tall = data.rows.find((r) => r.key === "height_m")?.cells.map((c) => (typeof c?.value === "number" ? c.value : null)) ?? [];
  const wide = data.rows.find((r) => r.key === "diameter_m")?.cells.map((c) => (typeof c?.value === "number" ? c.value : null)) ?? [];
  const highest = Math.max(0, ...tall.map((h) => h ?? 0));
  const rockets = highest > 0 && data.entries.every((e) => e.kind === "rocket");
  return (
    <Dialog wide title="Side by side" onClose={() => game().set({ comparing: false })}>
      <div className="compare">
        <table>
          <thead>
            {rockets ? <tr className="outlines"><th>At one scale<small>The small mark is a person, 1.75 m</small></th>{data.entries.map((e, i) => <td key={e.id}>{tall[i] ? <Outline height={tall[i]!} width={wide[i] ?? tall[i]! * 0.06} top={highest} /> : <small>No height published</small>}</td>)}</tr> : null}
            <tr><th /> {data.entries.map((e) => <th key={e.id}><button type="button" className="inline" onClick={() => { game().set({ comparing: false }); showEntry(e.id); }}>{e.name}</button><small>{e.who}</small></th>)}</tr>
          </thead>
          <tbody>
            <tr><th>State</th>{data.entries.map((e) => <td key={e.id}><Status id={e.status} /></td>)}</tr>
            {data.entries.some((e) => e.trl) ? <tr><th><Term id="trl">Readiness level</Term></th>{data.entries.map((e) => <td key={e.id}>{e.trl ?? "–"}</td>)}</tr> : null}
            {data.rows.map((r) => <tr key={r.key}><th>{r.label}</th>{r.cells.map((c, i) => <td key={i} title={c?.note ?? undefined}>{c ? <><span className={c.basis === "not_published" ? "muted" : ""}>{c.text}</span> <Basis f={c} /></> : <span className="muted">Not in the register</span>}</td>)}</tr>)}
          </tbody>
        </table>
        <p className="muted">P published, M measured, E estimate. Each mark opens its source.</p>
      </div>
    </Dialog>
  );
}

/** The outer measures of a rocket: a plain shape of the published height and diameter, no more. */
function Outline({ height, width, top }: { height: number; width: number; top: number }) {
  const k = 170 / top;
  const h = height * k;
  const w = Math.max(3, width * k);
  return (
    <svg width={Math.max(44, w + 26)} height={178} role="img" aria-label={`${height} m tall, ${width.toFixed(1)} m wide`}>
      <path d={`M10 176V${176 - h + w * 1.4}Q10 ${176 - h} ${10 + w / 2} ${176 - h}Q${10 + w} ${176 - h} ${10 + w} ${176 - h + w * 1.4}V176Z`} fill="var(--cool)" />
      <rect x={16 + w} y={176 - 1.75 * k} width={Math.max(1.5, 0.5 * k)} height={1.75 * k} fill="var(--mine)" />
    </svg>
  );
}
