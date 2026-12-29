/** What nobody knows yet about the Moon and Mars, how it is measured, and how inventions fare when they meet it (D-124). */

import { useQuery } from "@tanstack/react-query";
import { Check, ExternalLink, HelpCircle, Ruler, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { attempt, refresh } from "./actions";
import { get, post, query } from "./api";
import { dayName } from "./Fleet";
import { num } from "./format";
import { PlaceField } from "./Proving";
import { game, useGame } from "./store";
import { Button, Dialog, Empty } from "./ui";

interface Link { title: string; url: string }
interface Question { id: string; gap: string; name: string; unit: string; says: string; source: Link; low: number; mid: number; high: number; usual: [number, number, number]; measured: boolean; count: number; dry: boolean; tools: string[] }
interface Tool { id: string; name: string; about: string; days: number; real: string; worlds: string[]; tells: string[] }
interface Survey { id: string; world: string; place: string; first: number; last: number; tools: string[]; found: { question: string; name: string; unit: string; value: number; tool: string }[] }
interface Built {
  id: string; name: string; serial: string; kind_name: string; day: number; world: string; place: string; lat: number; lon: number; why: string; busy: number | null;
  groups: { id: string; name: string; facts: { id: string; name: string; unit: string; drawn: number; low: number; high: number; measured: number | null }[] }[];
}
interface Used { id: string; title: string; verdict: string; summary: string; article: string; place: string; day: number; guess: "holds" | "fails"; right: boolean; surprises: number }
interface Real { id: string; name: string; asked: string; unit: string; before: { what: string; value: number }; after: { what: string; value: number }; real: number; why: string; shown: string; source: string; url: string }
interface Page { day: number; surveys: Survey[]; built: Built[]; uses: Used[]; tools: Tool[]; stand_days: number; real: Real[]; list: string }
interface Shows { id: string; name: string; where: "place" | "stand" }
interface Foreseen {
  holds: boolean; sure: number; world: string; place: string;
  cases: { name: string; holds: boolean; checks: { id: string; name: string; passes: boolean | null; text: string; held: number }[] }[];
  hangs: { fact: string; name: string; unit: string; low: number; high: number; expected: number; known: boolean; ground: boolean; size: number; tool: Shows }[];
}
interface Side { passes: boolean | null; margin: number | null; text: string }
interface UseRecord {
  id: string; title: string; verdict: string; purpose: string; assessment: { summary: string; assumptions: string[]; limits: string[] }; setup: { guess: "holds" | "fails"; sure: number; expected: boolean };
  metrics: { right: boolean; causes: { fact: string; name: string; unit: string; expected: number; true: number; ground: boolean; shows: Shows }[]; cases: { name: string; holds: boolean; checks: { id: string; name: string; surprise: "" | "better" | "worse"; causes: string[]; expected: Side; real: Side }[] }[] };
}

const TABS = [["measure", "Measure"], ["built", "Built"], ["used", "Used"], ["real", "Real surprises"]] as const;
const neat = (x: number): string => num(x, Math.abs(x) >= 100 ? 0 : Math.abs(x) >= 10 ? 1 : Math.abs(x) >= 0.1 ? 2 : 3);
const show = (x: number, unit: string): string => `${neat(x)}${unit && !unit.startsWith("°") && unit !== "%" ? ` ${unit}` : unit ? ` ${unit}` : ""}`;

export const useUnknown = () => {
  const project = useGame((s) => s.project);
  return useQuery({ queryKey: ["yard", "unknown", project], queryFn: () => get<Page>(`/unknown?${query({ project_id: project! })}`), enabled: !!project });
};

export function Unknown() {
  const { data } = useUnknown();
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("measure");
  const [one, setOne] = useState<string | null>(null);
  const [use, setUse] = useState<string | null>(null);
  const fresh = useGame((s) => s.built);
  useEffect(() => { if (fresh) { setTab("built"); setOne(fresh); game().set({ built: null }); } }, [fresh]);
  if (!data) return <span className="spin" />;
  const built = data.built.find((b) => b.id === one);
  return (
    <>
      <h2>The unknown</h2>
      <div className="seg faulttabs">{TABS.map(([id, name]) => <button type="button" key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>{name}</button>)}</div>
      {tab === "measure" ? <Measure page={data} /> : null}
      {tab === "built" ? <BuiltList page={data} onOpen={setOne} /> : null}
      {tab === "used" ? (data.uses.length ? <div className="list things">{data.uses.map((u) => (
        <button type="button" className="link" key={u.id} onClick={() => setUse(u.id)}><span>{u.title}<i>{dayName(u.day)}, {u.right ? "as you expected" : "not as you expected"}</i></span><small className={u.verdict === "holds" ? "good" : "bad"}>{u.surprises ? `${u.surprises} surprise${u.surprises > 1 ? "s" : ""}` : "No surprise"}</small></button>
      ))}</div> : <Empty title="Nothing has been used yet"><p>Build a version of an invention, say what you expect, and use it at its place.</p></Empty>) : null}
      {tab === "real" ? <RealOnes list={data.real} /> : null}
      {built ? <BuiltOne b={built} page={data} onClose={() => setOne(null)} onUsed={(id) => { setOne(null); setTab("used"); setUse(id); }} /> : null}
      {use ? <UseOne id={use} onClose={() => setUse(null)} /> : null}
    </>
  );
}

/** Where the truth can lie, on the scale of what has ever been measured. */
function Range({ q }: { q: Question }) {
  const log = q.usual[0] > 0 && q.usual[2] / q.usual[0] > 6;
  const f = (x: number): number => (log ? Math.log(Math.max(x, 1e-6)) : x);
  const from = Math.min(f(q.usual[0]), f(q.low));
  const to = Math.max(f(q.usual[2]), f(q.high));
  const at = (x: number): number => ((f(x) - from) / (to - from || 1)) * 100;
  return <span className={`knownbar ${q.measured ? "on" : ""}`} aria-hidden="true"><i style={{ left: `${at(q.low)}%`, right: `${100 - at(q.high)}%` }} /><b style={{ left: `${at(q.mid)}%` }} /></span>;
}

function Measure({ page }: { page: Page }) {
  const project = useGame((s) => s.project);
  const [place, setPlace] = useState<{ body: string; place: string; lat: number; lon: number }>({ body: "mars", place: "Jezero", lat: 18.4446, lon: 77.4508 });
  const [tools, setTools] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const { data } = useQuery({ queryKey: ["yard", "unknown", "place", project, place.body, place.lat, place.lon, page.day], queryFn: () => get<Question[]>(`/unknown/place?${query({ project_id: project!, world: place.body, lat: place.lat, lon: place.lon })}`), enabled: !!project });
  const usable = page.tools.filter((t) => t.worlds.includes(place.body));
  const chosen = usable.filter((t) => tools.includes(t.id));
  const go = async (): Promise<void> => {
    setBusy(true);
    const r = await attempt(() => post<{ last: number }>("/unknown/surveys", { project_id: project, world: place.body, lat: place.lat, lon: place.lon, place: place.place, tools: chosen.map((t) => t.id) }));
    await refresh("yard", "chronicle");
    setBusy(false);
    if (r) { setTools([]); game().say(`The readings come in on ${dayName(r.last)}. Go on to that day under Fleet.`, "good"); }
  };
  return (
    <>
      <p className="muted">These questions are open in reality; they come from <a href={page.list} target="_blank" rel="noreferrer">NASA's list of gaps in knowledge</a>. Each has a true answer at each place of this world of yours. It never changes, and only measuring shows it.</p>
      <PlaceField values={place} onPick={(v) => setPlace((o) => ({ ...o, ...v }) as typeof o)} />
      {data ? <ul className="questions">{data.map((q) => (
        <li key={q.id}>
          <div><b>{q.name}</b><output>{q.dry ? "none in the light" : q.measured ? `${show(q.mid, q.unit)}` : `${neat(q.low)} to ${show(q.high, q.unit)}`}</output></div>
          {q.dry ? null : <Range q={q} />}
          <small>{q.dry ? "Ice lasts only where the Sun never shines. Choose such a place." : q.measured ? `Nine times in ten between ${neat(q.low)} and ${show(q.high, q.unit)}, after ${q.count} measurement${q.count > 1 ? "s" : ""}. ` : "Nobody has measured here. "}{q.dry ? "" : q.says} <a href={q.source.url || page.list} target="_blank" rel="noreferrer" title={q.source.title}>{q.gap}</a></small>
        </li>
      ))}</ul> : <span className="spin" />}
      <h3>Send instruments</h3>
      {usable.map((t) => <label className="tick" key={t.id}><input type="checkbox" checked={tools.includes(t.id)} onChange={(e) => setTools((o) => (e.target.checked ? [...o, t.id] : o.filter((x) => x !== t.id)))} /><span><b>{t.name}</b>, {num(t.days)} day{t.days > 1 ? "s" : ""}<small>{t.about} {t.real}.</small></span></label>)}
      <Button kind="main" busy={busy} disabled={!chosen.length} onClick={() => void go()}><Ruler size={15} />Survey {place.place}</Button>
      <p className="muted">How the instruments get there is not calculated: fly them yourself if you want it complete. Days and errors of the instruments are assumptions of Cortexa.</p>
      {page.surveys.length ? <><h3>Surveys</h3>{page.surveys.map((s) => (
        <details key={s.id} className="branches"><summary>{s.place}<small>{s.found.length ? dayName(s.last) : `readings on ${dayName(s.last)}`}</small></summary>
          {s.found.length ? <table className="plain"><tbody>{s.found.map((f, i) => <tr key={i}><td>{f.name}<small>{f.tool}</small></td><td>{show(f.value, f.unit)}</td></tr>)}</tbody></table> : <p className="muted">{s.tools.join(", ")} are at work.</p>}
        </details>
      ))}</> : null}
    </>
  );
}

interface Listed { id: string; name: string; versions: { id: string; number: number }[] }

export async function build(version: string): Promise<void> {
  const r = await attempt(() => post<{ id: string }>("/unknown/built", { version_id: version }));
  await refresh("yard", "chronicle");
  if (r) game().set({ proving: null, mode: "unknown", open: true, built: r.id });
}

function BuiltList({ page, onOpen }: { page: Page; onOpen: (id: string) => void }) {
  const project = useGame((s) => s.project);
  const { data } = useQuery({ queryKey: ["inventions", project], queryFn: () => get<Listed[]>(`/proving/inventions?${query({ project_id: project! })}`), enabled: !!project });
  const [which, setWhich] = useState("");
  const options = (data ?? []).flatMap((i) => i.versions.map((v) => ({ id: v.id, name: `${i.name}, version ${v.number}` })));
  return (
    <>
      <p className="muted">A drawing is exact. A built thing never is: each of its properties differs a little, for better or worse, and nobody can see it. The test stand shows it, or its use does.</p>
      {options.length ? <div className="joined"><select aria-label="Version to build" value={which} onChange={(e) => setWhich(e.target.value)}><option value="">Choose a saved version</option>{options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select><Button kind="main" disabled={!which} onClick={() => void build(which)}>Build it</Button></div>
        : <Empty title="No saved version yet"><p>Design an invention under Proving and save a version. Then it can be built.</p></Empty>}
      <div className="list things">{page.built.map((b) => <button type="button" className="link" key={b.id} onClick={() => onOpen(b.id)}><span>{b.name}<i>{b.serial}, {b.kind_name.toLowerCase()}, for {b.place}</i></span><small className="muted">{b.busy ? `busy until ${dayName(b.busy)}` : `${b.groups.filter((g) => g.facts.every((f) => f.measured !== null)).length} of ${b.groups.length} parts measured`}</small></button>)}</div>
    </>
  );
}

function BuiltOne({ b, page, onClose, onUsed }: { b: Built; page: Page; onClose: () => void; onUsed: (id: string) => void }) {
  const [busy, setBusy] = useState("");
  const [guess, setGuess] = useState<"holds" | "fails" | "">("");
  const [remark, setRemark] = useState("");
  const { data: seen, error } = useQuery({ queryKey: ["yard", "unknown", "foresee", b.id, page.day, page.uses.length], queryFn: () => post<Foreseen>(`/unknown/built/${b.id}/foresee`, {}), enabled: !b.busy, retry: 0 });
  const stand = async (group: string): Promise<void> => {
    setBusy(group);
    const r = await attempt(() => post<{ last: number }>(`/unknown/built/${b.id}/stand`, { group }));
    await refresh("yard", "chronicle");
    setBusy("");
    if (r) game().say(`Measured by ${dayName(r.last)}. Go on to that day under Fleet.`, "good");
  };
  const use = async (): Promise<void> => {
    setBusy("use");
    const r = await attempt(() => post<{ id: string }>(`/unknown/built/${b.id}/use`, { guess, remark }));
    await refresh("yard", "chronicle");
    setBusy("");
    if (r) onUsed(r.id);
  };
  const doubtful = seen?.cases.flatMap((c) => c.checks.filter((k) => k.held < 1).map((k) => ({ ...k, where: c.name }))).sort((x, y) => x.held - y.held).filter((k, i, all) => all.findIndex((o) => o.id === k.id) === i) ?? [];
  return (
    <Dialog wide title={`${b.name} (${b.serial})`} onClose={onClose}>
      <div className="inquiry">
        <section>
          <h3>Drawn and built</h3>
          <p className="muted">Its differences are {b.why === "all its technologies have been used" ? "usual ones" : "wider than usual"}: {b.why}.</p>
          {b.groups.map((g) => {
            const done = g.facts.every((f) => f.measured !== null);
            return (
              <details key={g.id} className="branches"><summary>{g.name}<small>{done ? "measured" : ""}</small></summary>
                <table className="plain"><thead><tr><th /><th>Drawn</th><th>Built</th></tr></thead><tbody>{g.facts.map((f) => <tr key={f.id}><td>{f.name}</td><td>{show(f.drawn, f.unit)}</td><td className={f.measured !== null ? "good" : "muted"}>{f.measured !== null ? show(f.measured, f.unit) : `${neat(f.low)} to ${neat(f.high)}`}</td></tr>)}</tbody></table>
                {done ? null : <Button small busy={busy === g.id} disabled={!!busy || !!b.busy} onClick={() => void stand(g.id)}><Ruler size={13} />Measure on the test stand, {num(page.stand_days)} days</Button>}
              </details>
            );
          })}
        </section>
        <section>
          <h3>What can be expected at {b.place}</h3>
          {b.busy ? <p className="note">It is busy until {dayName(b.busy)}.</p> : error ? <p className="note bad">{error.message}</p> : !seen ? <p className="muted"><span className="spin" /> Calculating {b.place} with everything that is not known</p> : <>
            <p className={`outcome ${seen.sure >= 0.95 ? "good" : "bad"}`}>{seen.sure >= 0.95 ? <Check size={18} /> : <HelpCircle size={18} />}<span>{seen.holds ? "By the drawing it holds." : "Already by the drawing it does not hold."} {seen.sure >= 0.995 ? "Nothing that is open could change that." : `With all that is open, its weakest point holds in ${num(seen.sure * 100)} of 100 cases.`}</span></p>
            {doubtful.length ? <ul className="plainlist">{doubtful.slice(0, 5).map((k) => <li key={k.id}><b>{k.name}</b>: holds in {num(k.held * 100)} of 100 cases. <small className="muted">{k.where}</small></li>)}</ul> : null}
            {seen.hangs.length ? <><h3>What it hangs on</h3><ul className="questions">{seen.hangs.slice(0, 6).map((h) => <li key={h.fact}><div><b>{h.name}</b><output>{h.known ? show(h.expected, h.unit) : `${neat(h.low)} to ${show(h.high, h.unit)}`}</output></div><small>{h.known ? "Measured." : h.tool.name ? `${h.tool.where === "stand" ? "The test stand shows it" : "At the place it is shown by"}: ${h.tool.name.toLowerCase()}.` : ""}</small></li>)}</ul></> : null}
            <h3>Use it</h3>
            <p className="muted">Say first what you expect. The answer stays in the record.</p>
            <div className="seg"><button type="button" aria-pressed={guess === "holds"} onClick={() => setGuess("holds")}>It will hold</button><button type="button" aria-pressed={guess === "fails"} onClick={() => setGuess("fails")}>It will fail</button></div>
            <label className="field">Why do you think so?<input value={remark} maxLength={1000} onChange={(e) => setRemark(e.target.value)} /></label>
            <Button kind="main" busy={busy === "use"} disabled={!guess || !!busy} onClick={() => void use()}>Use it at {b.place}</Button>
          </>}
        </section>
      </div>
    </Dialog>
  );
}

function UseOne({ id, onClose }: { id: string; onClose: () => void }) {
  const { data: u } = useQuery({ queryKey: ["test", id], queryFn: () => get<UseRecord>(`/tests/${id}`), staleTime: Infinity });
  const { data: page } = useUnknown();
  if (!u) return null;
  const by = new Map(u.metrics.causes.map((c) => [c.fact, c]));
  const article = page?.uses.find((x) => x.id === id)?.article;
  const rows = u.metrics.cases.flatMap((c) => c.checks.filter((k) => k.surprise).map((k) => ({ ...k, where: c.name })));
  const lead = [...new Map(rows.map((r) => [r.id, r])).values()];
  return (
    <Dialog wide title={u.title} onClose={onClose} foot={article ? <Button onClick={() => { onClose(); game().set({ built: article }); }}>Back to the built one</Button> : undefined}>
      <p className={`outcome ${u.verdict === "holds" ? "good" : "bad"}`}>{u.verdict === "holds" ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{u.assessment.summary}</span></p>
      <p>You expected that it would {u.setup.guess === "holds" ? "hold" : "fail"}. {u.metrics.right ? "You were right." : "You were wrong."}{u.purpose ? ` You wrote: “${u.purpose}”` : ""}</p>
      {lead.length ? lead.map((r) => (
        <section key={r.id} className={`surprise ${r.surprise}`}>
          <h3>{r.name}: {r.surprise === "better" ? "better" : "worse"} than could be expected</h3>
          <p className="muted">{r.where}</p>
          <dl className="facts-list"><div><dt>Expected</dt><dd>{r.expected.text}</dd></div><div><dt>Found</dt><dd>{r.real.text}</dd></div></dl>
          {r.causes.map((f) => by.get(f)).filter((c) => !!c).map((c) => <p key={c.fact}><b>{c.name}</b>: {show(c.expected, c.unit)} were expected, {show(c.true, c.unit)} {c.ground ? "were met" : "were built"}. {c.shows.name ? <span className="muted">{c.shows.where === "stand" ? "The test stand would have shown it" : "At the place it would have been shown by"}: {c.shows.name.toLowerCase()}.</span> : null}</p>)}
          {r.causes.length ? null : <p className="muted">No single cause: several small differences came together.</p>}
        </section>
      )) : <p className="muted">Everything stayed within what could be expected. That is a result too: what was not known did not matter here.</p>}
      <details className="branches"><summary>Limits of this result</summary><ul className="plainlist">{[...u.assessment.limits.slice(-1), u.assessment.assumptions.at(-1)!].map((t) => <li key={t}>{t}</li>)}</ul></details>
    </Dialog>
  );
}

function RealOnes({ list }: { list: Real[] }) {
  return (
    <>
      <p className="muted">Three real missions met something that nobody had expected. Calculated twice: with what was known before, and with what was found afterwards.</p>
      {list.map((r) => (
        <section key={r.id} className="surprise">
          <h3>{r.name}</h3>
          <p>{r.asked}</p>
          <table className="plain"><tbody>
            <tr><td>Known before<small>{r.before.what}</small></td><td className="bad">{show(r.before.value, r.unit)}</td></tr>
            <tr><td>Found afterwards<small>{r.after.what}</small></td><td className="good">{show(r.after.value, r.unit)}</td></tr>
            <tr><td><b>In reality</b></td><td><b>{show(r.real, r.unit)}</b></td></tr>
          </tbody></table>
          <p>{r.why}</p>
          <p className="muted">What would have shown it: {r.shown.charAt(0).toLowerCase() + r.shown.slice(1)}. {r.url ? <a href={r.url} target="_blank" rel="noreferrer">{r.source}<ExternalLink size={12} /></a> : r.source}</p>
        </section>
      ))}
      <p className="muted">A fourth case cannot be calculated: the first core of Perseverance fell to powder in 2021, and how strong that rock was has not been published where it can be read.</p>
    </>
  );
}
