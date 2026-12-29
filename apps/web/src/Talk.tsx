/** Talking with the second mind: the words come from a language model on this computer, each figure from Cortexa (D-131). */

import { useQuery } from "@tanstack/react-query";
import { ArrowUp, BrainCircuit, Download, Lightbulb, MessagesSquare, Plus, Trash2, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { attempt, refresh, runJob, showEntry } from "./actions";
import { get, post, query, remove } from "./api";
import { moment, num } from "./format";
import { game, useGame } from "./store";
import { Button, Empty, IconButton } from "./ui";

interface Pack { id: string; name: string; about: string; bytes: number; have: number; needs_mb: number; licence: string; landing: string; state: "none" | "part" | "fetching" | "here" }
interface About { packs: Pack[]; ready: string | null; now: { id: string; done: number; bytes: number; step: string } | null; problem: string; able: boolean; free: number; memory_mb: number; limits: string[] }
interface Fact { id: string; text: string; value: string; label: string; source: string; go?: { entry?: string; mode?: string } }
interface Offer { kind: "sheet" | "invent"; name: string; machine?: string; place?: string; rows?: { text: string; value: string; yours: boolean }[] }
interface Turn { who: "owner" | "mind"; text: string; at: string; pieces?: { text?: string; loose?: boolean; fact?: Fact; named?: boolean }[]; facts?: Fact[]; found?: Fact[]; offers?: Offer[]; did?: string[]; out?: number; rests?: boolean; failed?: boolean }
interface Full { id: string; project_id: string; title: string; turns: Turn[]; machine: { id: string; name: string } | null; busy: { step: string; since: string } | null }
interface Brief { id: string; title: string; updated_at: string; turns: number }

const gb = (n: number): string => `${num(n / 1e9, 1)} GB`;
const useAbout = (fast: boolean) => useQuery({ queryKey: ["talk-about"], queryFn: () => get<About>("/talks/about"), refetchInterval: fast ? 1500 : false });

/** Begins a talk, about a machine or about anything, and opens it. */
export async function beginTalk(machine: string | null = null): Promise<void> {
  const project = game().project;
  if (!project) return;
  const t = await attempt(() => post<Full>("/talks", { project_id: project, machine_id: machine }));
  if (t) { await refresh("talks", "chronicle"); game().set({ talk: t.id }); }
}

export function Talk() {
  const id = useGame((s) => s.talk);
  const project = useGame((s) => s.project);
  const { data: list } = useQuery({ queryKey: ["talks", project], queryFn: () => get<Brief[]>(`/talks?${query({ project_id: project })}`), enabled: !!project });
  const [fetching, setFetching] = useState(false);
  const { data: about, refetch } = useAbout(fetching);
  useEffect(() => setFetching(!!about?.now), [about?.now]);
  if (!id) return null;
  return (
    <div className="workshop proving talking">
      <header><MessagesSquare size={20} /><h2>Second mind</h2><span className="gap" /><IconButton label="Close the talk" onClick={() => { game().set({ talk: null }); void refresh("machines"); }}><X size={19} /></IconButton></header>
      <nav className="parts" aria-label="Talks">
        <Button small onClick={() => void beginTalk()}><Plus size={14} />New talk</Button>
        {list?.map((t) => <button type="button" className="link" key={t.id} aria-current={t.id === id} onClick={() => game().set({ talk: t.id })}><span>{t.title}<small>{moment(t.updated_at)}</small></span></button>)}
      </nav>
      {!about ? <section className="form"><span className="spin" /></section> : about.ready ? <Room key={id} id={id} about={about} /> : <section className="form"><h2>It has no voice yet</h2><p>To talk, the second mind needs a language model. It is a file that runs on this computer alone: no account, and nothing of what you say leaves it. Everything else in Cortexa works without it.</p><Packs about={about} onChange={() => void refetch()} /></section>}
      <aside className="part answer">
        <h3>What it can do</h3>
        <ul className="plainlist"><li>Look into the register and compare</li><li>Say how far a calculation agrees with reality</li><li>Read the open machine, and calculate a change in it</li><li>Draw up a sheet for something you want to invent</li><li>Go through every journey to Mars until 2042</li></ul>
        <h3>What to keep in mind</h3>
        <ul className="plainlist">{about?.limits.map((x) => <li key={x}>{x}</li>)}</ul>
        {about?.ready ? <details><summary>The language model</summary><Packs about={about} onChange={() => void refetch()} /></details> : null}
      </aside>
    </div>
  );
}

function Packs({ about, onChange }: { about: About; onChange: () => void }) {
  const [sure, setSure] = useState("");
  const act = async (what: () => Promise<unknown>): Promise<void> => { await attempt(what); setSure(""); onChange(); };
  return (
    <div className="packs">
      <p className="muted">Free on the disk: {gb(about.free)}. Free memory now: {num(about.memory_mb / 1000, 1)} GB.</p>
      {about.able ? null : <p className="note bad">The processor of this computer lacks the instructions that a language model needs (AVX2). It cannot run here.</p>}
      {about.problem ? <p className="note bad">{about.problem}</p> : null}
      {about.packs.map((p) => {
        const room = about.free > p.bytes - p.have + 1.5e9, memory = about.memory_mb > p.needs_mb;
        return (
          <article className="proposal" key={p.id}>
            <h3>{p.name}</h3>
            <p>{p.about}</p>
            <p className="muted">{gb(p.bytes)} on the disk, about {num(p.needs_mb / 1000, 1)} GB of memory while it answers. Licence: {p.licence}.</p>
            {p.state === "none" && !room ? <p className="note bad">There is not enough room on the disk for it.</p> : null}
            {!memory ? <p className="note">At this moment less memory is free than it needs.</p> : null}
            {p.state === "fetching" && about.now ? <div className="job"><span className="spin" /><div>{about.now.step}<small>{gb(about.now.done)} of {gb(about.now.bytes)}</small></div></div> : null}
            <div className="actions">
              {p.state === "here" ? (sure === p.id ? <><Button small kind="danger" onClick={() => void act(() => remove(`/talks/packs/${p.id}`))}>Delete it</Button><Button small kind="quiet" onClick={() => setSure("")}>Keep it</Button></> : <Button small kind="quiet" onClick={() => setSure(p.id)}><Trash2 size={14} />Give its room back</Button>)
                : p.state === "fetching" ? <Button small kind="quiet" onClick={() => void act(() => post(`/talks/packs/${p.id}/stop`, {}))}>Stop</Button>
                  : <Button small disabled={!room || !!about.now || !about.able} onClick={() => void act(() => post(`/talks/packs/${p.id}`, {}))}><Download size={14} />{p.state === "part" ? "Go on fetching it" : "Fetch it"}</Button>}
            </div>
          </article>
        );
      })}
    </div>
  );
}

function Said({ t, onSource }: { t: Turn; onSource: (f: Fact) => void }) {
  if (t.who === "owner") return <div className="turn owner"><p>{t.text}</p></div>;
  return (
    <div className="turn mind">
      <p>{(t.pieces ?? [{ text: t.text }]).map((p, i) => (p.fact ? <button type="button" key={i} className={`figure ${p.fact.label === "Calculated" ? "calculated" : p.fact.label === "Assumed" ? "assumed" : ""}`} title={`${p.fact.text}. ${p.fact.label}${p.fact.source ? `: ${p.fact.source}` : ""}`} onClick={() => onSource(p.fact!)}>{p.fact.value}{p.named ? <small> {p.fact.text}</small> : null}</button> : <span key={i} className={p.loose ? "unchecked" : ""}>{p.text}</span>))}</p>
      {t.failed ? null : t.rests ? null : <p className="muted"><TriangleAlert size={13} /> Nothing here rests on a figure of Cortexa. It is the general knowledge of a language model and may be wrong.</p>}
      {t.out ? <p className="muted"><TriangleAlert size={13} /> {t.out === 1 ? "One sentence was" : `${t.out} sentences were`} struck out: a figure in words that nobody has calculated, or words without sense.</p> : null}
      {t.did?.length ? <p className="muted did">For this it {t.did.join(", ")}.</p> : null}
      {(t.found ?? t.facts)?.length ? <details><summary>What Cortexa found, with its sources</summary><p className="muted">These lines come from Cortexa itself, not from the language model. Where the words above and this table disagree, the table holds.</p><table className="plain"><tbody>{(t.found ?? t.facts)!.map((f) => <tr key={f.id}><td>{f.text}<small>{f.label}{f.source ? `: ${f.source}` : ""}</small></td><td>{f.value}</td></tr>)}</tbody></table></details> : null}
    </div>
  );
}

function Room({ id, about }: { id: string; about: About }) {
  const [text, setText] = useState("");
  const [sent, setSent] = useState(false);
  const [working, setWorking] = useState(false);
  const { data: t, refetch } = useQuery({ queryKey: ["talk", id], queryFn: () => get<Full>(`/talks/${id}`), refetchInterval: (q) => (q.state.data?.busy || sent ? 900 : false), staleTime: 0 });
  const end = useRef<HTMLDivElement>(null);
  const count = t?.turns.length ?? 0;
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); if (!t?.busy) setSent(false); }, [count, t?.busy]);
  const say = async (): Promise<void> => {
    const x = text.trim();
    if (!x || t?.busy) return;
    setText("");
    setSent(true);
    if (!(await attempt(() => post(`/talks/${id}`, { text: x })))) { setText(x); setSent(false); }
    await refetch();
    void refresh("talks");
  };
  const source = (f: Fact): void => { if (f.go?.entry) { game().set({ talk: null, machine: null, mode: "industry", open: true }); showEntry(f.go.entry); } else game().say(`${f.text}: ${f.value}. ${f.label}${f.source ? `, ${f.source}` : ""}.`); };
  const take = async (turn: number, number: number): Promise<void> => {
    const r = await attempt(() => post<{ machine: string }>(`/talks/${id}/take`, { turn, number }));
    if (r) { await refresh("machines", "chronicle"); await refetch(); game().say("The sheet stands in the laboratory. The talk goes on about it.", "good"); }
  };
  const invent = async (machine: string): Promise<void> => { setWorking(true); await runJob(`/laboratory/machines/${machine}/invent`); setWorking(false); game().set({ talk: null, machine, bench: "mind" }); };
  return (
    <section className="form room" aria-label="Talk">
      {t?.machine ? <p className="muted">About <button type="button" className="inline" onClick={() => game().set({ talk: null, machine: t.machine!.id })}>{t.machine.name}</button></p> : null}
      <div className="turns">
        {!t ? <span className="spin" /> : !count ? <Empty title="What do you want to find out?"><p>Say it in your own words. For example: “How would I keep a box of 30 kg warm through a lunar night with less than 60 kg?”, “What limits this machine?”, “How well does Cortexa calculate landings on Mars?”</p></Empty> : null}
        {t?.turns.map((x, i) => (
          <div key={i}>
            <Said t={x} onSource={source} />
            {x.offers?.map((o, k) => (o.kind === "sheet" ? (
              <article className="proposal" key={k}><h3><BrainCircuit size={16} />Sheet: {o.name}</h3><p className="muted">{o.place}. What must be served stands on it; how is still to be invented.</p>
                <table className="plain"><tbody>{o.rows?.map((r) => <tr key={r.text}><td>{r.text}</td><td className={r.yours ? "" : "warned"}>{r.value}<small>{r.yours ? "as you said" : "assumed"}</small></td></tr>)}</tbody></table>
                <div className="actions"><Button small onClick={() => void take(i, k)}>Lay it on the bench</Button></div></article>
            ) : o.machine ? (
              <article className="proposal" key={k}><h3><Lightbulb size={16} />Invent for “{o.name}”</h3><p className="muted">Up to seven minutes. You can go on meanwhile.</p><div className="actions"><Button small busy={working} onClick={() => void invent(o.machine!)}>Let it invent</Button></div></article>
            ) : null))}
          </div>
        ))}
        {t?.busy ? <div className="job"><span className="spin" /><div>{t.busy.step}<small>{about.ready === "small" ? "On a small computer an answer takes one to several minutes." : "This takes a while."}</small></div></div> : null}
        <div ref={end} />
      </div>
      <form className="saying" onSubmit={(e) => { e.preventDefault(); void say(); }}>
        <textarea aria-label="Say something" rows={2} maxLength={4000} value={text} autoFocus placeholder="Say what you want to know or invent" onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void say(); } }} />
        <IconButton label="Send" type="submit" disabled={!text.trim() || !!t?.busy || sent}><ArrowUp size={18} /></IconButton>
      </form>
    </section>
  );
}
