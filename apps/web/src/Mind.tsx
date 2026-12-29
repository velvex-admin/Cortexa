/** The second mind: what decides a result, what it rests on, which test tells most, and which principles would help. Each figure is a calculation (D-127). */

import { useQuery } from "@tanstack/react-query";
import { BrainCircuit, Check, Lightbulb, MessagesSquare, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { attempt, runJob, showEntry } from "./actions";
import { type Job, get, post, works } from "./api";
import { moment, num } from "./format";
import { sig } from "./Search";
import { game } from "./store";
import { beginTalk } from "./Talk";
import { Button } from "./ui";

interface Real { id: string; name: string }
interface Limit { at: string; of: string; name: string; unit: string; gain: number }
interface Rest { at: string; of: string; name: string; unit: string; thought: number; half?: number; low?: number; high?: number; turns: boolean; share: number }
interface GoalRead { text: string; met: boolean; margin: number | null; case?: string; limits: Limit[]; rests: Rest[] }
interface Test { of: string; name: string; unit: string; thought: number; half?: number; low?: number; high?: number; turns?: string[] }
export interface Read { ready: boolean; text: string; goals: GoalRead[]; test: Test | null; held?: number; tries?: number; count: number; changes?: Change[]; fine?: boolean }
interface Change { id: string; name: string; unit: string; from: number | string; to: number | string; all: boolean; real: Real | null; level?: number | null }
interface Found { kg?: number | null; why?: string[]; assumed?: string[]; holds: boolean; held: number; tries: number; class: string; summary: string; principles: { id: string; name: string; says: string; real: Real[] }[]; added: { id: string; name: string; kind: string; equation?: string }[]; sizes: { of: string; name: string; unit: string; value: number }[]; goals: { text: string; found: number; unit: string; met: boolean }[] }
interface Thought { id: string; created_at: string; how?: "think" | "invent"; same?: boolean; summary: string; limits: string[]; read: Read; thought?: { found: Found[]; count: number; looked: number; text: string } }

const entry = (id: string): void => { game().set({ proving: null, machine: null, mode: "industry", open: true }); showEntry(id); };
const Entries = ({ list }: { list: Real[] }) => (list.length ? <p className="muted">In the register: {list.map((r, i) => <span key={r.id}>{i ? ", " : ""}<button type="button" className="inline" onClick={() => entry(r.id)}>{r.name}</button></span>)}</p> : null);
const range = (r: Rest | Test): string => (r.half !== undefined ? `± ${num(r.half * 100)} %` : `${sig(r.low!)} to ${sig(r.high!)} ${r.unit}`);
const whole = (r: { of: string; name: string }): string => (r.of ? `${r.of}: ${r.name.toLowerCase()}` : r.name);

function Reading({ read }: { read: Read }) {
  return (
    <>
      {read.test ? <div className="surprise"><b>Test this first: {whole(read.test)}</b><p>You think {sig(read.test.thought)} {read.test.unit}; it may be {range(read.test)}. Of everything that is not known, this moves the result most.{read.test.turns?.length ? " It alone can turn a goal." : ""}</p></div> : null}
      {read.held !== undefined ? <p>Tried in thought: of {read.tries} machines built after this drawing, <b>{read.held}</b> do what they are for.</p> : null}
      <h3>What decides it</h3>
      {read.goals.map((g) => (
        <details key={g.text} className="branches" open={!g.met || read.goals.length < 3}><summary>{g.met ? <Check size={15} className="good" /> : <TriangleAlert size={15} className="bad" />}<span>{g.text}{g.case ? <small>{g.case}</small> : null}</span></summary>
          {g.limits.length ? <table className="plain"><thead><tr><th>A tenth more of</th><th>moves the margin by</th></tr></thead><tbody>{g.limits.map((l) => <tr key={l.at + l.name}><td>{whole(l)}</td><td className={l.gain > 0 ? "good" : "bad"}>{l.gain > 0 ? "+" : "−"}{num(Math.abs(l.gain), 1)} points</td></tr>)}</tbody></table>
            : <p className="muted">{g.met ? "No value matters here: there is ample room." : "A tenth more or less of any value changes nothing. Something is missing here, not too small."}</p>}
          {g.rests.length ? <><p className="muted">It rests on what nobody knows exactly:</p><ul className="plainlist">{g.rests.map((r) => <li key={r.at + r.name}>{whole(r)}, {sig(r.thought)} {r.unit}, {range(r)}: {num(r.share * 100)} % of the doubt{r.turns ? "; it alone can turn the answer" : ""}</li>)}</ul></> : null}
        </details>
      ))}
    </>
  );
}

function useThought(path: string, key: string, busy: boolean) {
  const { data, refetch } = useQuery({ queryKey: ["mind", key], queryFn: () => get<{ thought: Thought | null }>(path), staleTime: 0 });
  const { data: jobs = [] } = useQuery<Job[]>({ queryKey: ["jobs"], queryFn: () => get<Job[]>("/jobs"), refetchInterval: busy ? 1200 : false });
  return { thought: data?.thought ?? null, refetch, job: busy ? jobs.find((j) => j.kind === "mind" && works(j)) : undefined };
}

const Work = ({ job }: { job: Job | undefined }) => (job ? <div className="job"><span className="spin" /><div>{job.message}<small>{num(job.progress * 100)} %</small></div></div> : null);
const Said = ({ t }: { t: Thought }) => <details><summary>What the second mind cannot do</summary><ul className="plainlist">{t.limits.map((x) => <li key={x}>{x}</li>)}</ul></details>;

/** Beside a machine of the laboratory. */
export function MachineMind({ id, ready, why, settle, onTaken }: { id: string; ready: boolean; why: string; settle: () => Promise<void>; onTaken: (m: unknown, here: boolean) => void }) {
  const [busy, setBusy] = useState(false);
  const { thought: t, refetch, job } = useThought(`/laboratory/machines/${id}/mind`, id, busy);
  const go = async (how: "mind" | "invent"): Promise<void> => { setBusy(true); await settle(); await runJob(`/laboratory/machines/${id}/${how}`); await refetch(); setBusy(false); };
  const take = async (n: number, into: "same" | "new"): Promise<void> => { const r = await attempt(() => post<unknown>(`/laboratory/thoughts/${t!.id}/take`, { number: n, into })); if (r) onTaken(r, into === "same"); };
  return (
    <div className="alone builtmachine mind">
      <section>
        <h2>Second mind</h2>
        <p className="muted">It reads the machine, moves every value to see what decides the result, and joins 28 principles to it, alone and in pairs. It states nothing that it has not calculated, and it has no ideas outside its blocks.</p>
        <div className="actions"><Button kind="main" busy={busy} disabled={!ready} title={ready ? "" : why} onClick={() => void go("mind")}><BrainCircuit size={15} />Think about this machine</Button><Button busy={busy} disabled={!ready} title={ready ? "" : why} onClick={() => void go("invent")}><Lightbulb size={15} />Invent from the goal</Button><Button kind="quiet" onClick={() => void settle().then(() => beginTalk(id))}><MessagesSquare size={15} />Talk about it</Button></div>
        <p className="muted">“Invent” begins with what is wanted and builds backwards, block by block, without a written recipe, until nothing is lacking. It seeks the lightest machine. That takes up to seven minutes; best on a sheet with only a goal, such as the open tasks of NASA.</p>
        {ready ? null : <p className="muted">{why}</p>}
        <Work job={job} />
        {t ? <><p className="muted">{moment(t.created_at)}{t.same ? "" : ". The machine has changed since."}</p><Reading read={t.read} /></> : null}
      </section>
      {t?.thought ? (
        <section>
          <h2>{t.how === "invent" ? "What it has invented" : "What would help"}</h2>
          <p>{t.thought.text}</p>
          {t.thought.found.map((f, i) => (
            <article className="proposal" key={i}>
              <h3>{f.holds ? <Check size={16} className="good" /> : <TriangleAlert size={16} className="bad" />}{f.principles.length ? f.principles.map((p) => p.name).join(" and ") : [...new Set(f.added.filter((a) => a.equation || !["body", "bus", "tank", "mover"].includes(a.kind)).map((a) => a.equation ?? a.name))].join(", ") || "Larger stores, nothing new"}<span className={`stand ${f.class === "Forecast" ? "stand-development" : "stand-operating"}`}>{f.class}</span></h3>
              {f.principles.filter((p) => p.says).map((p) => <p key={p.id}>{p.says}</p>)}
              <p>{f.holds ? `Reaches every goal in the drawing, and in ${f.held} of ${f.tries} machines built in thought.` : f.summary}</p>
              {f.kg ? <p>It would weigh about <b>{sig(f.kg)} kg</b> with everything that is brought along.{f.assumed?.length ? ` Partly assumed: ${f.assumed.join(", ")}.` : ""}</p> : null}
              {f.why?.length ? <details><summary>How it came to this</summary><ol className="plainlist">{f.why.map((w) => <li key={w}>{w}</li>)}</ol></details> : null}
              <ul className="plainlist">{f.sizes.map((s) => <li key={s.of + s.name}>{s.of}: {s.name.toLowerCase()} {sig(s.value)} {s.unit}</li>)}</ul>
              <Entries list={f.principles.flatMap((p) => p.real)} />
              <div className="actions"><Button small onClick={() => void take(i, "new")}>As a new machine</Button><Button small kind="quiet" onClick={() => void take(i, "same")}>Put it into this one</Button></div>
            </article>
          ))}
          <Said t={t} />
        </section>
      ) : null}
    </div>
  );
}

/** Beside an invention of the proving ground. */
export function InventionMind({ version, unsaved, onTaken }: { version: string; unsaved: boolean; onTaken: (i: unknown) => void }) {
  const [busy, setBusy] = useState(false);
  const { thought: t, refetch, job } = useThought(`/laboratory/versions/${version}/mind`, version, busy);
  const go = async (): Promise<void> => { setBusy(true); await runJob(`/laboratory/versions/${version}/mind`); await refetch(); setBusy(false); };
  const take = async (n: number): Promise<void> => { const r = await attempt(() => post<unknown>(`/laboratory/thoughts/${t!.id}/change`, { number: n })); if (r) { onTaken(r); game().say("The change stands in the design. Save it as a version to test it.", "good"); } };
  return (
    <div className="alone builtmachine mind">
      <section>
        <h2>Second mind</h2>
        <p className="muted">It reads this version on its planned day and in its worst cases, moves every value to see what decides the result, and tries the other principles for its parts. It states nothing that it has not calculated.</p>
        <div className="actions"><Button kind="main" busy={busy} onClick={() => void go()}><BrainCircuit size={15} />{t ? "Think again" : "Think about this version"}</Button></div>
        <Work job={job} />
        {t ? <><p className="muted">{moment(t.created_at)}</p><Reading read={t.read} /></> : null}
      </section>
      {t ? (
        <section>
          <h2>{t.read.fine ? "What would do as well" : "What would mend it"}</h2>
          <p>{t.read.text}</p>
          {t.read.changes?.map((c, i) => (
            <article className="proposal" key={i}>
              <h3>{c.all ? <Check size={16} className="good" /> : <TriangleAlert size={16} className="warned" />}{c.name}</h3>
              <p>{typeof c.to === "number" ? `${sig(Number(c.from))} → ${sig(c.to)} ${c.unit}` : `${c.from} → ${c.to}`}. {t.read.fine ? "Everything holds with this as well." : c.all ? "This alone makes everything hold with its reserve." : "Better, but not enough by itself."}{c.level ? ` Readiness ${c.level} of 9.` : ""}</p>
              {c.real ? <Entries list={[c.real]} /> : null}
              <div className="actions"><Button small disabled={unsaved} title={unsaved ? "Save the present changes as a version first." : ""} onClick={() => void take(i)}>Take it into the design</Button></div>
            </article>
          ))}
          <Said t={t} />
        </section>
      ) : null}
    </div>
  );
}
