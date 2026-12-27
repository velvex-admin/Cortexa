/** The evidence book: comparisons with reality, how far results can be trusted, ranges instead of single numbers, and files for others. */

import { useQuery } from "@tanstack/react-query";
import { BookOpenCheck, Check, CircleDashed, FileDown, FileSearch, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, runWork } from "./actions";
import { type Job, get, post, works } from "./api";
import { num } from "./format";
import { game, useGame } from "./store";
import { Button, Empty, IconButton } from "./ui";

interface Compared { key: string; area: string; id: string; subject: string; name: string; unit: string; source: string; note: string; agrees: boolean; real: number; calculated: number; allowed: number; off: number | null }
export interface Factor { id: string; name: string; group: "method" | "result"; asks: string; level: number; word: string; why: string; raise: string }
interface Book { cases: Compared[]; agreeing: number; areas: { id: string; name: string; agreeing: number; count: number }[]; gaps: { area: string; text: string }[]; methods: { id: string; name: string; factors: Factor[] }[]; standard: string; words: string[]; flights_checked: boolean }
interface Span { id: string; name: string; unit: string; value: number; low: number; high: number; basis: string; why: string }
interface Swing { input: string; at_low: number | null; at_high: number | null; holds_low: boolean; holds_high: boolean; size: number }
interface Ranged { id: string; name: string; single: number | null; passes: boolean | null; holds: number; range: number[] | null; least: number | null; swings: Swing[] }
interface RangeRecord { id: string; verdict: string; assessment: { summary: string; assumptions: string[]; limits: string[] }; setup: { wide: Record<string, number> }; metrics: { combinations: number; enough: number; inputs: Span[]; cases: { name: string; holds: number; single: boolean; checks: Ranged[] }[] } }
interface Rechecked { ok: boolean; message: string; title: string; made_with: string; here: string; compared: number; differing: number; same: boolean; limits: string[]; records: { id: string; title: string; again: { compared: number; same: boolean; differing: { point: string; then: unknown; now: unknown }[] } | null }[] }

const useBook = () => useQuery({ queryKey: ["evidence-book"], queryFn: () => get<Book>("/evidence"), staleTime: 60_000, refetchInterval: (q) => (q.state.data && !q.state.data.flights_checked ? 4000 : false) });
const share = (x: number): string => `${num(x * 100)} %`;
const signed = (x: number): string => `${x < 0 ? "−" : "+"}${num(Math.abs(x) * 100)} %`;

// -- beside the rail --------------------------------------------------------------------------------------------------------------------

export function EvidencePanel() {
  const { data } = useBook();
  return (
    <>
      <h2>Evidence</h2>
      <p className="muted">What the calculations of Cortexa have been compared with, how far they can be trusted, and what nobody can check yet.</p>
      {data ? (
        <>
          <p className="tally"><b>{data.agreeing}</b> of {data.cases.length} published cases agree within their stated limit.</p>
          {data.flights_checked ? null : <Comparing />}
          <div className="list">
            {PAGES.map(([id, name, about]) => <button type="button" className="mission" key={id} onClick={() => game().set({ book: id })}><b>{name}</b><small>{about}</small></button>)}
          </div>
          <p className="muted">To hand a result to another person, open it under Proving, Operate or Test and choose “File for others”. The file holds a report, all values and the conditions, so that every figure can be calculated again.</p>
        </>
      ) : <span className="spin" />}
    </>
  );
}

/** Flights and places are compared once after an update, in the background. If that was cut off, it can be begun by hand. */
function Comparing() {
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs") });
  const runs = jobs.some((j) => j.kind === "reference" && works(j));
  return runs ? <p className="note"><span className="spin" /> Flights and places are being compared on this computer. This takes a minute.</p>
    : <><p className="note">Flights and places have not been compared on this computer with this version yet.</p><Button small onClick={() => void attempt(() => post("/verify"))}>Compare them now</Button></>;
}

const PAGES: [string, string, string][] = [
  ["cases", "Comparisons with reality", "Each published case, what is calculated, and the source"],
  ["trust", "How far to trust each calculation", "By the factors of NASA's standard for simulations"],
  ["gaps", "What has no comparison", "Where nobody has a measurement"],
  ["file", "Check a file", "Calculate a file from another person again"],
];

export function EvidenceBook() {
  const page = useGame((s) => s.book);
  const { data, error } = useBook();
  if (!page) return null;
  return (
    <div className="workshop proving evidence">
      <header>
        <BookOpenCheck size={20} />
        <h1>Evidence</h1>
        <nav className="tabs" role="tablist">{PAGES.map(([id, name]) => <button type="button" role="tab" key={id} aria-selected={page === id} onClick={() => game().set({ book: id })}>{name}</button>)}</nav>
        <span className="gap" />
        <IconButton label="Close the evidence" onClick={() => game().set({ book: null })}><X size={19} /></IconButton>
      </header>
      {error ? <div className="alone"><p className="note bad">{error.message}</p></div> : !data ? <div className="alone"><span className="spin" /></div>
        : page === "cases" ? <Comparisons book={data} /> : page === "trust" ? <Methods book={data} /> : page === "gaps" ? <Gaps book={data} /> : <CheckFile />}
    </div>
  );
}

/** How much of the allowed difference is used: the band is the allowed range, the point the difference. */
function Band({ c }: { c: Compared }) {
  const x = Math.max(-1.25, Math.min(1.25, c.allowed ? (c.calculated - c.real) / c.allowed : c.agrees ? 0 : 1.25));
  const at = 60 + x * 44;
  return (
    <svg className="band" viewBox="0 0 120 18" width={120} height={18} role="img" aria-label={`${num(Math.abs(x) * 100)} per cent of the allowed difference`}>
      <rect x={16} y={5} width={88} height={8} rx={4} className="may" />
      <line x1={60} x2={60} y1={2} y2={16} className="zero" />
      <circle cx={at} cy={9} r={4.5} className={c.agrees ? "is" : "is out"} />
    </svg>
  );
}

function Comparisons({ book }: { book: Book }) {
  const [area, setArea] = useState("");
  const rows = book.cases.filter((c) => !area || c.area === area);
  const digits = (c: Compared): number => (Math.abs(c.real) >= 1000 ? 0 : Math.abs(c.real) >= 20 ? 1 : 2);
  return (
    <>
      <nav className="parts groups" aria-label="Areas">
        <button type="button" className="link" aria-current={!area} onClick={() => setArea("")}>All<small>{book.agreeing} of {book.cases.length}</small></button>
        {book.areas.map((a) => <button type="button" className="link" key={a.id} aria-current={a.id === area} disabled={!a.count} onClick={() => setArea(a.id)}>{a.name}<small className={a.agreeing < a.count ? "warn" : ""}>{a.agreeing} of {a.count}</small></button>)}
      </nav>
      <section className="alone wide">
        <h2>{area ? book.areas.find((a) => a.id === area)?.name : "All comparisons"}</h2>
        <p className="muted">Each case was published by someone else. It is calculated on this computer, and the two must lie within the allowed difference. The band shows the allowed range, the point where the calculation lies in it. The allowed differences were set by Cortexa: where one is wide, agreement says little.</p>
        <div className="scroll">
          <table className="cases">
            <thead><tr><th>Case</th><th>Published</th><th>Calculated</th><th>Within the allowed range</th><th>Difference</th><th>Source</th></tr></thead>
            <tbody>{rows.map((c) => (
              <tr key={c.key}><th>{c.name}{c.note ? <small>{c.note}</small> : null}</th><td>{c.area === "fit" ? (c.real ? "Goes there" : "Too large") : `${num(c.real, digits(c))} ${c.unit}`}</td><td>{c.area === "fit" ? (c.calculated ? "Not refused" : "Refused") : `${num(c.calculated, digits(c))} ${c.unit}`}</td><td>{c.area === "fit" ? <span className={c.agrees ? "good" : "bad"}>{c.agrees ? "As in reality" : "Not as in reality"}</span> : <Band c={c} />}</td>
                <td className={c.agrees ? "" : "bad"}>{c.area === "fit" ? null : <>{c.off === null ? `${c.calculated < c.real ? "−" : "+"}${num(Math.abs(c.calculated - c.real), digits(c))} ${c.unit}` : `${c.off > 0 ? "+" : c.off < 0 ? "−" : ""}${num(Math.abs(c.off), 1)} %`}<small>allowed {num(c.allowed, digits(c))} {c.unit}</small></>}</td><td className="muted">{c.source}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </section>
    </>
  );
}

export function Level({ f }: { f: Factor }) {
  return <span className="level" role="img" aria-label={`Level ${f.level} of 4: ${f.word}`} title={`${f.level} of 4: ${f.word}`}>{[1, 2, 3, 4].map((i) => <i key={i} className={i <= f.level ? "on" : ""} />)}<b>{f.level}</b></span>;
}

export function Factors({ list }: { list: Factor[] }) {
  return <ul className="factors">{list.map((f) => <li key={f.id}><div><b>{f.name}</b><Level f={f} /></div><small>{f.why}</small><small className="raise">What would raise it: {f.raise[0]!.toLowerCase() + f.raise.slice(1)}</small></li>)}</ul>;
}

function Methods({ book }: { book: Book }) {
  const [at, setAt] = useState(book.methods[0]!.id);
  const m = book.methods.find((x) => x.id === at)!;
  return (
    <>
      <nav className="parts groups" aria-label="Calculations">{book.methods.map((x) => <button type="button" className="link" key={x.id} aria-current={x.id === at} onClick={() => setAt(x.id)}>{x.name}</button>)}</nav>
      <section className="alone wide">
        <h2>{m.name}</h2>
        <p>{book.standard} asks eleven questions about a simulation, five about the method and six about each result. Each has a level from 0 (insufficient evidence) to 4. The standard asks that they are never combined into one figure.</p>
        <p className="note">These levels were given by Cortexa itself, on the strict side. No agency has seen them. The six about a result stand with each result, under “How sure”.</p>
        <Factors list={m.factors} />
      </section>
    </>
  );
}

function Gaps({ book }: { book: Book }) {
  return (
    <div className="alone wide">
      <h2>What has no comparison with reality</h2>
      <p>For these points there is no published measurement, or none that could be used. Results that rest on them are a statement about the calculation, not about the world.</p>
      {book.areas.filter((a) => book.gaps.some((g) => g.area === a.id)).map((a) => <section key={a.id}><h3>{a.name}</h3><ul className="plainlist">{book.gaps.filter((g) => g.area === a.id).map((g) => <li key={g.text}>{g.text}</li>)}</ul></section>)}
    </div>
  );
}

// -- a file from someone else -----------------------------------------------------------------------------------------------------------

function CheckFile() {
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState<Rechecked | null>(null);
  const field = useRef<HTMLInputElement>(null);
  const take = async (f: File | undefined): Promise<void> => {
    if (!f) return;
    setBusy(true);
    setR(null);
    const job = await runWork("/evidence/checks", f);
    if (job) setR((await attempt(() => get<Rechecked>(`/evidence/checks/${job}`))) ?? null);
    setBusy(false);
    if (field.current) field.current.value = "";
  };
  return (
    <div className="alone wide">
      <h2>Check a file</h2>
      <p>Choose a ZIP file that Cortexa has made under “File for others”. Every figure in it is calculated again on this computer, from the values and conditions in the file. Nothing is added to your own work.</p>
      <div className="actions"><Button kind="main" busy={busy} onClick={() => field.current?.click()}><FileSearch size={15} />Choose the file</Button></div>
      <input ref={field} type="file" accept=".zip,application/zip" hidden aria-label="File to check" onChange={(e) => void take(e.target.files?.[0])} />
      {r && !r.ok ? <p className="note bad">{r.message}</p> : null}
      {r?.ok ? (
        <>
          <p className={`outcome ${r.same ? "good" : "bad"}`}>{r.same ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{r.title}: {r.compared ? (r.same ? `all ${num(r.compared)} figures came out the same.` : `${num(r.differing)} of ${num(r.compared)} figures came out differently.`) : "there was nothing to calculate in this file."} Made with Cortexa {r.made_with}, calculated again with {r.here}.</span></p>
          <ul className="checklist">{r.records.map((x) => <li key={x.id} className={!x.again ? "open" : x.again.same ? "ok" : "no"}>{!x.again ? <CircleDashed size={15} /> : x.again.same ? <Check size={15} /> : <TriangleAlert size={15} />}<div><b>{x.title}</b><small>{x.again ? `${num(x.again.compared)} figures` : "Nothing to calculate"}{x.again?.differing.map((d) => `. ${d.point}: ${String(d.then)} in the file, ${String(d.now)} here`).slice(0, 8).join("")}</small></div></li>)}</ul>
          <h3>What this result leaves out</h3>
          <ul className="plainlist">{r.limits.map((t) => <li key={t}>{t}</li>)}</ul>
        </>
      ) : null}
    </div>
  );
}

/** Makes the file for others and hands it to the browser. */
export function ExportButton({ what, id, small }: { what: "invention" | "operation" | "flight"; id: string; small?: boolean }) {
  const [busy, setBusy] = useState(false);
  const go = async (): Promise<void> => {
    setBusy(true);
    const job = await runWork("/evidence/exports", { what, id });
    setBusy(false);
    if (!job) return;
    const a = document.createElement("a");
    a.href = `/api/evidence/exports/${job}`;
    a.download = "";
    a.click();
    game().say("The file was saved in your downloads. It holds a report that any browser opens, and everything needed to calculate it again.", "good");
  };
  return <Button kind="quiet" small={small} busy={busy} title="A report, all values and the conditions in one file, so that another person can calculate it again" onClick={() => void go()}><FileDown size={15} />File for others</Button>;
}

// -- how sure a version is ---------------------------------------------------------------------------------------------------------------

/** Margins of a check in nine of ten combinations, between −100 and +100 per cent. */
function Interval({ k }: { k: Ranged }) {
  if (!k.range) return <span className="muted">only yes or no</span>;
  const px = (m: number): number => 80 + Math.max(-1, Math.min(1, m)) * 74;
  const [low, middle, high] = k.range as [number, number, number];
  return (
    <span className="interval">
      <svg viewBox="0 0 160 18" width={160} height={18} role="img" aria-label={`${signed(low)} to ${signed(high)}`}>
        <line x1={6} x2={154} y1={9} y2={9} className="axis" /><line x1={80} x2={80} y1={1} y2={17} className="zero" />
        <rect x={px(low)} y={5} width={Math.max(3, px(high) - px(low))} height={8} rx={4} className="reach" />
        <line x1={px(middle)} x2={px(middle)} y1={4} y2={14} className="middle" />
      </svg>
      <small>{signed(low)} to {signed(high)}</small>
    </span>
  );
}

function Swings({ k, spans }: { k: Ranged; spans: Span[] }) {
  if (!k.swings.length) return <p className="muted">No single value changes this point.</p>;
  const ends = k.swings.flatMap((s) => [s.at_low, s.at_high, k.single]).filter((x): x is number => x !== null).map((x) => Math.max(-1, Math.min(3, x)));
  const [a, b] = [Math.min(0, ...ends), Math.max(0, ...ends)];
  const px = (m: number | null): number => 4 + ((Math.max(a, Math.min(b, m ?? 0)) - a) / (b - a || 1)) * 232;
  return (
    <ol className="swings">{k.swings.map((s) => {
      const f = spans.find((x) => x.id === s.input)!;
      return (
        <li key={s.input}>
          <b>{f.name}</b><small>{num(f.low, 2)} to {num(f.high, 2)} {f.unit}</small>
          <svg viewBox="0 0 240 14" role="img" aria-label={`Margin ${s.at_low === null ? "" : signed(s.at_low)} at the lowest, ${s.at_high === null ? "" : signed(s.at_high)} at the highest value`}>
            <line x1={px(0)} x2={px(0)} y1={0} y2={14} className="zero" />
            {s.at_low !== null || s.at_high !== null ? <rect x={Math.min(px(s.at_low), px(s.at_high))} y={3} width={Math.max(3, Math.abs(px(s.at_high) - px(s.at_low)))} height={8} rx={4} className="reach" /> : null}
            {k.single !== null ? <line x1={px(k.single)} x2={px(k.single)} y1={1} y2={13} className="middle" /> : null}
          </svg>
          <small>{s.at_low === null || s.at_high === null ? (s.holds_low === s.holds_high ? "" : `holds only at the ${s.holds_low ? "lowest" : "highest"} value`) : `${signed(s.at_low)} at the lowest, ${signed(s.at_high)} at the highest`}</small>
        </li>
      );
    })}</ol>
  );
}

export function HowSure({ version, last, onDone }: { version: string; last: string | null; onDone: () => void }) {
  const { data: base, refetch } = useQuery({ queryKey: ["evidence-version", version], queryFn: () => get<{ spans: Span[]; trust: Factor[] }>(`/evidence/versions/${version}`), staleTime: 0 });
  const { data: found } = useQuery({ queryKey: ["evidence", last], queryFn: () => get<RangeRecord>(`/tests/${last}`), enabled: !!last, staleTime: Infinity });
  const [wide, setWide] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [side, setSide] = useState<"values" | "trust">("values");
  const [at, setAt] = useState(0);
  const [check, setCheck] = useState<string | null>(null);
  useEffect(() => { if (found) { setWide(Object.fromEntries(Object.entries(found.setup.wide).map(([k, v]) => [k, String(v)]))); setAt(found.metrics.cases.reduce((w, c, i, l) => (c.holds < l[w]!.holds ? i : w), 0)); setCheck(null); } }, [found]);
  const usual = (s: Span): number => (["°C", "K", "°", "dB", "dBi", "dBm"].includes(s.unit) ? (s.high - s.low) / 2 : s.value ? (((s.high - s.low) / 2) / Math.abs(s.value)) * 100 : 0);
  const go = async (): Promise<void> => {
    setBusy(true);
    const given = Object.fromEntries(Object.entries(wide).map(([k, v]) => [k, Number(v.replace(",", "."))] as const).filter(([, v]) => Number.isFinite(v) && v >= 0));
    const job = await runWork(`/evidence/versions/${version}/ranges`, { wide: given }, "tests", "chronicle");
    setBusy(false);
    if (job) { onDone(); await refetch(); }
  };
  if (!base) return <div className="alone"><span className="spin" /></div>;
  const m = found?.metrics.cases.length ? found.metrics : null;
  const c = m?.cases[Math.min(at, m.cases.length - 1)];
  const weak = c?.checks.reduce((w, k) => (k.holds < w.holds || (k.holds === w.holds && (k.range?.[0] ?? 9) < (w.range?.[0] ?? 9)) ? k : w));
  const chosen = c?.checks.find((k) => k.id === check) ?? weak;
  return (
    <>
      <nav className="parts uncertain" aria-label="Uncertain values">
        <h3>What is uncertain</h3>
        <p className="muted">Half the width of each range. Change it where you know better.</p>
        {base.spans.map((s) => {
          const own = !s.id.startsWith("outside.");
          return <label key={s.id} title={`${num(s.low, 2)} to ${num(s.high, 2)} ${s.unit}: ${s.why}`}><span>{s.name}</span>{own ? <input inputMode="decimal" value={wide[s.id] ?? ""} placeholder={num(usual(s), 1)} onChange={(e) => setWide((w) => { const n = { ...w }; if (e.target.value.trim() === "") delete n[s.id]; else n[s.id] = e.target.value; return n; })} /> : <em>{num(usual(s), 0)}</em>}<small>{["°C", "K", "°", "dB", "dBi", "dBm"].includes(s.unit) ? s.unit.replace("dBi", "dB").replace("dBm", "dB") : "%"}</small></label>;
        })}
      </nav>
      <section className="form" aria-label="Ranges">
        <h2>Ranges instead of single numbers</h2>
        <p>No value is known exactly. The planned day and every worst case are calculated for 256 combinations of values from the ranges on the left, always the same ones. A design is robust when it holds in 95 of 100 or more.</p>
        <div className="actions"><Button kind={m ? "plain" : "main"} busy={busy} onClick={() => void go()}>{m ? "Calculate again" : "Calculate the ranges"}</Button><ExportButton what="invention" id={version} /></div>
        {!last ? <Empty title="Not calculated yet"><p>It takes from a few seconds to a minute. The answer is recorded with this version, and the critical design review asks for it.</p></Empty> : !found ? <span className="spin" /> : null}
        {found ? <p className={`outcome ${found.verdict === "holds" ? "good" : "bad"}`}>{found.verdict === "holds" ? <Check size={18} /> : <TriangleAlert size={18} />}<span>{found.assessment.summary}</span></p> : null}
        {m && c ? (
          <>
            <div className="chips">{m.cases.map((x, i) => <button type="button" className="chip" key={x.name} aria-pressed={i === at} onClick={() => { setAt(i); setCheck(null); }}>{x.holds >= m.enough ? <Check size={13} className="good" /> : <TriangleAlert size={13} className="bad" />}{x.name}: {share(x.holds)}</button>)}</div>
            <div className="scroll">
              <table className="ranged">
                <thead><tr><th>Point</th><th>Holds in</th><th>To spare in nine of ten combinations</th><th>With single numbers</th></tr></thead>
                <tbody>{c.checks.map((k) => <tr key={k.id} aria-selected={k.id === chosen?.id} onClick={() => setCheck(k.id)}><th><button type="button" className="inline" onClick={() => setCheck(k.id)}>{k.name}</button></th><td className={k.holds >= m.enough ? "good" : "bad"}>{share(k.holds)}</td><td><Interval k={k} /></td><td>{k.single === null ? (k.passes === false ? "does not hold" : "holds") : signed(k.single)}</td></tr>)}</tbody>
              </table>
            </div>
            <p className="muted">The drawing runs from −100 to +100 per cent; the line in the middle is the limit. The mark in the bar is the middle of all combinations.</p>
            <details><summary>Assumptions and limits</summary><ul className="plainlist">{[...found!.assessment.assumptions, ...found!.assessment.limits].map((t) => <li key={t}>{t}</li>)}</ul></details>
          </>
        ) : null}
      </section>
      <aside className="part answer" aria-label="What it depends on">
        <div className="seg"><button type="button" aria-pressed={side === "values"} onClick={() => setSide("values")}>What matters most</button><button type="button" aria-pressed={side === "trust"} onClick={() => setSide("trust")}>How far to trust it</button></div>
        {side === "trust" ? <><p className="muted">The eleven factors of NASA-STD-7009B, each from 0 to 4, given by Cortexa itself. They are not combined into one figure.</p><Factors list={base.trust} /></>
          : chosen && m ? <><h3>{chosen.name}</h3><p className="muted">Each value alone goes from its lowest to its highest while the others stay. The longest bar is the value to know better first.</p><Swings k={chosen} spans={m.inputs} /></> : <p className="muted">After the calculation this side shows which values the result hangs on.</p>}
      </aside>
    </>
  );
}
