/** The search for a better design: what it may change, what each part weighs, what it found, and what holds the design back (D-91). */

import { useQuery } from "@tanstack/react-query";
import { Check, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { attempt, refresh, runWork } from "./actions";
import { type Job, get, post, remove } from "./api";
import { num } from "./format";
import { type Kind, Source } from "./Proving";
import { game } from "./store";
import { Button, Empty } from "./ui";

interface Size { id: string; name: string; unit: string; now: number | null; low: number | null; high: number | null; use: boolean; free: string; care: string; only: [string, string[]] | null }
interface Figure { id: string; name: string; unit: string; value: number; basis: string; source: string; more: boolean }
interface PartOf { id: string; name: string; sizes: string[]; figure: Figure | null; now: boolean; kg: number | null }
interface Choice { id: string; name: string; now: string; options: { id: string; name: string; level: number | null; use: boolean; apart: string }[] }
interface Form { kind: string; sizes: Size[]; choices: Choice[]; parts: PartOf[]; whole: string[]; kg: number | null; reserve: number; most: number; assumptions: string[]; limits: string[]; missing: string[]; past: { id: string; created_at: string; summary: string; verdict: string }[] }
interface Held { id: string; name: string; case: string; margin: number | null; needs: number; passes: boolean | null; text: string; decides: boolean }
interface Proposal { values: Record<string, number | string>; kg: number; goal: number; holds: boolean; spare: number; parts: { id: string; name: string; kg: number }[]; checks: Held[]; edges: { id: string; end: "low" | "high"; value: number }[]; sizes: string[]; robust?: boolean; shares?: { name: string; holds: number }[]; ranges?: string; why?: string[] }
interface Gain { id: string; name: string; unit: string; now: number; better: number; goal: number; gain: number }
interface Tried { choice: Record<string, string>; name: string; goal: number | null; kg: number | null; holds: boolean; why: string[]; ends?: string[]; best?: boolean; thorough?: boolean }
interface Found { goal: string; goal_name: string; unit: string; count: number; now: { kg?: number; goal?: number; holds?: boolean; why?: string[] }; table: Tried[]; single: Proposal | null; robust: Proposal | null; nearest: Proposal | null; improve: Gain[]; enough: number }
interface Asked { goal: string; change: Record<string, [number, number]>; choices: Record<string, string[]>; figures: Record<string, number>; reserve: number; most: number | null; level: number }
interface SearchRecord { id: string; verdict: string; assessment: { summary: string; assumptions: string[]; limits: string[] }; setup: Asked; metrics: Found }

/** Three figures that count: more would claim a precision that no design has. */
export const sig = (x: number): string => (x === 0 ? "0" : num(x, Math.max(0, 2 - Math.floor(Math.log10(Math.abs(x))))));
const share = (x: number): string => `${num(x * 100)} %`;
const read = (t: string): number => Number(t.trim().replace(",", "."));

export function SearchPage({ kind, version, unsaved, onTaken }: { kind: Kind; version: string; unsaved: boolean; onTaken: (invention: unknown) => void }) {
  const { data: form, refetch } = useQuery({ queryKey: ["search", version], queryFn: () => get<Form>(`/search/versions/${version}`), staleTime: 0 });
  if (!form) return <div className="alone"><span className="spin" /></div>;
  return <Desk kind={kind} form={form} version={version} unsaved={unsaved} onTaken={onTaken} onDone={refetch} />;
}

function Desk({ kind, form, version, unsaved, onTaken, onDone }: { kind: Kind; form: Form; version: string; unsaved: boolean; onTaken: (i: unknown) => void; onDone: () => unknown }) {
  const [sizes, setSizes] = useState<Record<string, { use: boolean; low: string; high: string }>>(() => Object.fromEntries(form.sizes.map((s) => [s.id, { use: s.use, low: s.low === null ? "" : String(s.low), high: s.high === null ? "" : String(s.high) }])));
  const [choices, setChoices] = useState<Record<string, string[]>>(() => Object.fromEntries(form.choices.map((c) => [c.id, c.options.filter((o) => o.use || o.id === c.now).map((o) => o.id)])));
  const [figures, setFigures] = useState<Record<string, string>>({});
  const [goal, setGoal] = useState("mass");
  const [reserve, setReserve] = useState(String(form.reserve * 100));
  const [most, setMost] = useState("");
  const [level, setLevel] = useState(0);
  const [busy, setBusy] = useState(false);
  const [at, setAt] = useState<string | null>(form.past[0]?.id ?? null);
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs"), refetchInterval: busy ? 1500 : false });
  const { data: found } = useQuery({ queryKey: ["evidence", at], queryFn: () => get<SearchRecord>(`/tests/${at}`), enabled: !!at, staleTime: Infinity });
  const job = jobs.find((j) => j.kind === "search" && ["queued", "running"].includes(j.state));
  useEffect(() => { // the question of an earlier search comes back with its answer
    if (!found?.setup) return;
    const s = found.setup;
    setGoal(s.goal); setReserve(String(Math.round(s.reserve * 1000) / 10)); setMost(s.most ? String(s.most) : ""); setLevel(s.level);
    setFigures(Object.fromEntries(Object.entries(s.figures).map(([k, v]) => [k, String(v)])));
    setChoices((c) => ({ ...c, ...s.choices }));
    setSizes((was) => Object.fromEntries(Object.entries(was).map(([k, v]) => [k, s.change[k] ? { use: true, low: String(s.change[k][0]), high: String(s.change[k][1]) } : { ...v, use: false }])));
  }, [found]);

  const possible = form.sizes.filter((s) => !s.only || !choices[s.only[0]] || s.only[1].some((o) => choices[s.only![0]]!.includes(o)));
  const used = possible.filter((s) => sizes[s.id]?.use);
  const wrong = used.find((s) => { const x = sizes[s.id]!; return !x.low.trim() || !x.high.trim() || !(read(x.low) <= read(x.high)); });
  const many = form.choices.reduce((n, c) => n * Math.max(1, new Set([...(choices[c.id] ?? []), c.now]).size), 1);
  const go = async (): Promise<void> => {
    setBusy(true);
    const own = Object.fromEntries(Object.entries(figures).map(([k, v]) => [k, read(v)] as const).filter(([, v]) => Number.isFinite(v) && v > 0));
    const body = { goal, change: Object.fromEntries(used.map((s) => [s.id, [read(sizes[s.id]!.low), read(sizes[s.id]!.high)]])), choices, figures: own, reserve: (read(reserve) || 0) / 100, most: read(most) > 0 ? read(most) : null, level };
    const id = await runWork(`/search/versions/${version}`, body, "tests", "chronicle", "jobs");
    setBusy(false);
    if (!id) return;
    const done = await get<Job>(`/jobs/${id}`);
    if (done.experiment_id) setAt(done.experiment_id);
    onDone();
  };
  const set = (id: string, what: Partial<{ use: boolean; low: string; high: string }>): void => setSizes((s) => ({ ...s, [id]: { ...s[id]!, ...what } }));
  return (
    <>
      <nav className="parts may" aria-label="What the search may change">
        <h3>What it may change</h3>
        <p className="muted">Each size between its smallest and its largest value. Everything else stays as it is.</p>
        {possible.map((s) => {
          const x = sizes[s.id]!;
          return (
            <div key={s.id} className={x.use ? "on" : ""}>
              <label className="tick"><input type="checkbox" checked={x.use} onChange={(e) => set(s.id, { use: e.target.checked })} /><span>{s.name}{s.now === null ? null : <small> now {sig(s.now)} {s.unit}</small>}{s.now === null && s.unit ? <small> {s.unit}</small> : null}</span></label>
              {x.use ? <div className="between"><input inputMode="decimal" aria-label={`${s.name}: smallest`} value={x.low} onChange={(e) => set(s.id, { low: e.target.value })} /><span>to</span><input inputMode="decimal" aria-label={`${s.name}: largest`} value={x.high} onChange={(e) => set(s.id, { high: e.target.value })} /></div> : null}
              {x.use && (s.free || s.care) ? <small className="warn">{s.free ? `No mass of its own. ${s.free}` : s.care}.</small> : null}
            </div>
          );
        })}
      </nav>
      <section className="form" aria-label="Search">
        <h2>Search for a better design</h2>
        <p>Cortexa changes the sizes and parts, calculates every proposal through all tests that need no choice of a facility, and keeps the best one that holds. It then adds the unfavourable combinations of what is uncertain, until the design also holds in 95 of 100.</p>
        {form.missing.length ? <p className="note">Still empty in this version: {form.missing.join(", ").toLowerCase()}. What depends on it is left out of the search.</p> : null}
        <div className="grid2">
          <label>What shall be best<select value={goal} onChange={(e) => setGoal(e.target.value)}><option value="mass">Least mass</option><option value="spare">Largest thinnest margin</option>{used.map((s) => <option key={s.id} value={s.id}>Least {s.name.toLowerCase()}</option>)}</select></label>
          <label>Reserve in every test, %<input inputMode="decimal" value={reserve} onChange={(e) => setReserve(e.target.value)} /></label>
          <label>Greatest mass allowed, kg<input inputMode="decimal" value={most} placeholder="No limit" onChange={(e) => setMost(e.target.value)} /></label>
          {form.choices.length ? <label>Readiness of the parts<select value={level} onChange={(e) => setLevel(Number(e.target.value))}><option value={0}>Any</option>{[3, 4, 5, 6, 7, 8, 9].map((l) => <option key={l} value={l}>Level {l} or higher</option>)}</select></label> : null}
        </div>
        {form.choices.map((c) => (
          <fieldset key={c.id} className="tries"><legend>{c.name}</legend>
            {c.options.map((o) => <label key={o.id} className="tick"><input type="checkbox" checked={o.id === c.now || (choices[c.id] ?? []).includes(o.id)} disabled={o.id === c.now} onChange={(e) => setChoices((x) => ({ ...x, [c.id]: e.target.checked ? [...(x[c.id] ?? []), o.id] : (x[c.id] ?? []).filter((i) => i !== o.id) }))} /><span>{o.name}<small> {[o.id === c.now ? "in this version" : "", o.level ? `level ${o.level}` : level ? "readiness not known" : "", o.apart].filter(Boolean).join(", ")}</small></span></label>)}
          </fieldset>
        ))}
        {goal === "spare" && !(read(most) > 0) ? <p className="note">Without a greatest mass the search makes every part as large as its range allows.</p> : null}
        <div className="actions">
          <Button kind={found ? "plain" : "main"} busy={busy} disabled={!used.length || !!wrong || many > form.most} title={wrong ? `${wrong.name}: enter a smallest and a largest value` : ""} onClick={() => void go()}>{found ? "Search again" : "Search"}</Button>
          <span className="muted">{many > form.most ? `${many} combinations of parts; at most ${form.most} are searched at once.` : `${many} ${many === 1 ? "combination" : "combinations"} of parts, ${used.length} sizes.`}</span>
          {form.past.length > 1 ? <select aria-label="Earlier searches" value={at ?? ""} onChange={(e) => setAt(e.target.value)}>{form.past.map((p, i) => <option key={p.id} value={p.id}>{i ? `Earlier: ${p.summary.split(".")[0]}` : "The latest search"}</option>)}</select> : null}
        </div>
        {job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %. This takes from a minute to half an hour, depending on the kind of invention and on this computer. You can go on working.</small></div><Button small kind="quiet" onClick={() => void attempt(() => remove(`/jobs/${job.id}`))}>Stop</Button></div> : null}
        {found ? <Answer kind={kind} form={form} found={found} unsaved={unsaved} onTaken={onTaken} /> : at ? <span className="spin" /> : <Empty title="Nothing searched yet"><p>The limits on the left run from a quarter to four times the present value unless you change them.</p></Empty>}
      </section>
      <aside className="part answer" aria-label="What the parts weigh">
        <h3>What the parts weigh</h3>
        <p className="muted">Nothing may grow for nothing: each size is tied to a mass by one figure. Replace a figure where you know better.</p>
        {form.parts.filter((p) => p.figure).map((p) => (
          <label key={`${p.id}${p.figure!.source}`} className="weighs" title={p.figure!.source}>
            <span><b>{p.name}</b><small>{p.figure!.name}</small></span>
            <input inputMode="decimal" value={figures[p.figure!.id] ?? ""} placeholder={sig(p.figure!.value)} onChange={(e) => setFigures((f) => { const n = { ...f }; if (e.target.value.trim()) n[p.figure!.id] = e.target.value; else delete n[p.figure!.id]; return n; })} />
            <em>{p.figure!.unit}</em><Source o={figures[p.figure!.id] ? { basis: "entered", source: "You" } : p.figure!} />
          </label>
        ))}
        <p className="legend"><Source o={{ basis: "published", source: "a source that was read" }} /> Published <Source o={{ basis: "estimate", source: "order of size" }} /> Estimate <Source o={{ basis: "entered", source: "You" }} /> Entered by you</p>
      </aside>
    </>
  );
}

function Answer({ kind, form, found, unsaved, onTaken }: { kind: Kind; form: Form; found: SearchRecord; unsaved: boolean; onTaken: (i: unknown) => void }) {
  const m = found.metrics;
  const good = found.verdict === "holds";
  const name = (id: string): string => kind.fields.find((f) => f.id === id)?.name ?? id;
  const unit = (id: string): string => kind.fields.find((f) => f.id === id)?.unit ?? "";
  const word = (id: string, v: unknown): string => kind.fields.find((f) => f.id === id)?.options.find((o) => o.id === v)?.name ?? String(v);
  const take = async (which: "single" | "robust"): Promise<void> => {
    const r = await attempt(() => post<unknown>(`/search/results/${found.id}/take`, { which }));
    if (!r) return;
    await refresh("inventions", "chronicle");
    game().say("The proposal is in the draft. Save it as a version to test it.", "good");
    onTaken(r);
  };
  if (!m?.table) return <p className="outcome bad"><TriangleAlert size={18} /><span>{found.assessment.summary}</span></p>;
  const firm = m.robust && m.robust.robust ? m.robust : null;
  const shown = ([["single", "With single figures", m.single], ["robust", "With what is uncertain", firm]] as ["single" | "robust", string, Proposal | null][]).filter((x): x is ["single" | "robust", string, Proposal] => !!x[2]);
  const last = shown[shown.length - 1]?.[2] ?? m.nearest;
  const same = !!m.single && !!firm && m.single.sizes.every((s) => m.single!.values[s] === firm.values[s]);
  const cols = same ? shown.slice(1) : shown;
  const now = (id: string): number | null => form.sizes.find((s) => s.id === id)?.now ?? null;
  const swapped = last ? form.choices.filter((c) => last.values[c.id] !== c.now) : [];
  return (
    <>
      <p className={`outcome ${good ? "good" : "bad"}`}>{good ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{found.assessment.summary}</span></p>
      {last ? (
        <>
          <h3>{m.single ? "The proposal" : "The nearest design. It does not hold."}</h3>
          <div className="scroll">
            <table className="proposal">
              <thead><tr><th /><th>This version</th>{m.single ? cols.map(([w, t]) => <th key={w}>{same ? "Proposal" : t}</th>) : <th>Nearest</th>}</tr></thead>
              <tbody>
                {swapped.map((c) => <tr key={c.id}><th>{c.name}</th><td>{word(c.id, c.now)}</td>{(m.single ? cols.map((x) => x[2]) : [last]).map((p, i) => <td key={i} className="own">{word(c.id, p.values[c.id])}</td>)}</tr>)}
                {last.sizes.map((id) => <tr key={id}><th>{name(id)}</th><td>{now(id) === null ? "none" : `${sig(now(id)!)} ${unit(id)}`}</td>{(m.single ? cols.map((x) => x[2]) : [last]).map((p, i) => {
                  const e = p.edges.find((x) => x.id === id);
                  return <td key={i}>{sig(Number(p.values[id]))} {unit(id)}{e ? <small>{e.end === "low" ? "the smallest allowed" : "the largest allowed"}</small> : null}</td>;
                })}</tr>)}
                <tr className="total"><th>{form.whole.length ? "Whole mass" : "Mass of these parts"}</th><td>{m.now.kg === undefined ? "" : `${sig(m.now.kg)} kg`}{m.now.holds === false ? <small>does not hold: {(m.now.why ?? []).join(", ").toLowerCase()}</small> : m.now.holds ? <small>holds</small> : null}</td>{(m.single ? cols.map((x) => x[2]) : [last]).map((p, i) => <td key={i}>{sig(p.kg)} kg</td>)}</tr>
              </tbody>
            </table>
          </div>
          {m.single ? <div className="actions">{cols.map(([w, t], i) => <Button key={w} kind={i === cols.length - 1 ? "main" : "plain"} disabled={unsaved} title={unsaved ? "The draft holds changes that are not saved. Save them as a version first." : ""} onClick={() => void take(w)}>Take over{cols.length > 1 ? `: ${t.toLowerCase()}` : " as draft"}</Button>)}</div> : null}
          {m.robust && !m.robust.robust ? <p className="note">No design was found that also holds in 95 of 100 combinations of what is uncertain. The best one reached {share(Math.min(...m.robust.shares!.map((s) => s.holds)))} at {sig(m.robust.kg)} kg.</p> : null}
          {last.edges.some((e) => e.end === "high") ? <p className="note">{last.edges.filter((e) => e.end === "high").map((e) => name(e.id)).join(", ")}: at the largest value allowed. Nothing in the calculation holds it back, or your limit does. Judge for yourself whether that size can be built.</p> : null}
          <h3>What holds the design back</h3>
          <p className="muted">The checks that decide: a smaller design would fail them first.</p>
          <ul className="holdsback">{last.checks.filter((c) => c.decides || (!m.single && (last.why ?? []).includes(c.name))).map((c) => <li key={c.id}><b>{c.name}</b><span>{c.margin === null ? (c.passes ? "just inside its limits" : "does not hold") : `${share(c.margin)} to spare, ${share(c.needs)} asked`}</span><small>{c.case}. {c.text}</small></li>)}</ul>
          <details><summary>What each part weighs</summary><table><tbody>{last.parts.map((p) => <tr key={p.id}><th>{p.name}</th><td>{sig(p.kg)} kg</td></tr>)}</tbody></table></details>
        </>
      ) : null}
      {m.improve.length ? <Gains gains={m.improve} m={m} /> : null}
      {m.table.length > 1 ? (
        <>
          <h3>The combinations of parts</h3>
          <div className="scroll"><table className="tried"><thead><tr><th>Parts</th><th>{m.goal_name}</th><th>Holds</th></tr></thead><tbody>
            {[...m.table].sort((a, b) => Number(b.holds) - Number(a.holds) || (m.goal === "spare" ? -1 : 1) * ((a.goal ?? 1e99) - (b.goal ?? 1e99))).map((t) => <tr key={t.name} className={t.best ? "own" : ""}><th>{t.name}{t.best ? <small>the best</small> : null}</th><td>{t.goal === null || !t.holds ? "" : m.goal === "spare" ? share(t.goal) : `${sig(t.goal)} ${m.unit}`}</td><td>{t.holds ? "Yes" : <span className="bad">No: {t.why.join(", ").toLowerCase()}{t.ends?.length ? <small>at the largest value allowed: {t.ends.join(", ").toLowerCase()}</small> : null}</span>}</td></tr>)}
          </tbody></table></div>
          <p className="muted">Every combination was searched briefly, the best three thoroughly.</p>
        </>
      ) : null}
      <p className="muted">{num(m.count)} days were calculated for this answer. The same question always gives the same answer.</p>
      <details><summary>Assumptions and limits</summary><ul className="plainlist">{[...found.assessment.assumptions, ...found.assessment.limits].map((t) => <li key={t}>{t}</li>)}</ul></details>
    </>
  );
}

/** What a better technology would bring: one bar for each figure, the longest first. */
function Gains({ gains, m }: { gains: Gain[]; m: Found }) {
  const most = Math.max(...gains.map((g) => g.gain), 1e-9);
  const worth = gains.filter((g) => g.gain > most * 0.005);
  const amount = (g: Gain): string => (m.goal === "spare" ? `+${num(g.gain * 100, 1)} %` : `−${sig(g.gain)} ${m.unit}`);
  return (
    <>
      <h3>Where an improvement would pay</h3>
      <p className="muted">Each figure alone becomes a fifth better, and every size is fitted to it again. This shows where an invention would bring the most for this design.</p>
      <ol className="gains">{worth.map((g) => (
        <li key={g.id} title={`${g.name}: ${sig(g.now)} becomes ${sig(g.better)} ${g.unit}`}>
          <span>{g.name}<small>{sig(g.now)} to {sig(g.better)} {g.unit}</small></span>
          <i><i style={{ width: `${(g.gain / most) * 100}%` }} /></i><b>{amount(g)}</b>
        </li>
      ))}</ol>
      {worth.length < gains.length ? <p className="muted">Of no weight here: {gains.filter((g) => !worth.includes(g)).map((g) => g.name.toLowerCase()).join(", ")}.</p> : null}
    </>
  );
}
