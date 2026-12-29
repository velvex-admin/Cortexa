import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { attempt, goSite, refresh, world } from "./actions";
import { type Event, get, post, query } from "./api";
import { local } from "./format";
import { game, useGame } from "./store";
import { Ask, Button, Empty } from "./ui";

function words(e: Event): string {
  const p = e.payload;
  switch (e.kind) {
    case "project.created": return `${p.name} began`;
    case "site.claimed": return `${p.name} claimed on ${p.body_name}`;
    case "site.renamed": return `${p.before} is now called ${p.name}`;
    case "site.released": return `${p.name} given up`;
    case "structure.installed": return `${p.name} built at ${p.site}`;
    case "structure.updated": return `${p.name} at ${p.site} swapped for version ${p.version_number}`;
    case "structure.removed": return `${p.name} removed from ${p.site}`;
    case "asset.created": return `New design begun: ${p.name}`;
    case "asset.imported": return `${p.name} brought in from a file`;
    case "version.saved": case "version.committed": return `${p.name ?? "Design"} saved as version ${p.number ?? p.version_number ?? ""}${p.message ? `: ${p.message}` : ""}`;
    case "flight.flown": return `${p.vehicle}, from ${p.site}. ${p.summary}`;
    case "transfer.planned": return `Journey planned from ${p.origin_name} to ${p.target_name}. ${p.summary}`;
    case "stress.tested": return `${p.title} tested. ${p.summary}`;
    case "mission.created": return `Mission planned: ${p.name}`;
    case "invention.created": return `New invention begun: ${p.name}`;
    case "invention.version": return `${p.name} saved as version ${p.number}`;
    case "invention.tested": case "invention.reviewed": case "completion.tested": return `${p.title}. ${p.summary}`;
    case "programme.created": return `New programme begun: ${p.name}`;
    case "programme.reviewed": return `${p.programme}: ${String(p.name).toLowerCase()}, answer “${p.answer}”`;
    case "step.accepted": return `${p.programme ? `${p.programme}: ` : ""}${p.name}: flown and accepted`;
    case "step.taken": return `${p.name}: taken as done`;
    case "step.withdrawn": return `${p.programme ? `${p.programme}: ` : ""}${p.name}: decision withdrawn`;
    case "operation.created": return `New operation planned: ${p.name}`;
    case "operation.run": return `${p.title}, ${p.days} days at ${p.place}. ${p.summary}`;
    case "day.passed": return `Days passed: from day ${p.before} to day ${p.day}`;
    case "work.begun": return String(p.title);
    case "service.begun": return `${p.name}: commissioning begun, until day ${Math.ceil(Number(p.day))}`;
    case "inquiry.named": return `${p.name}: cause found`;
    case "inquiry.settled": return `${p.name}: closed with the most probable cause`;
    case "inquiry.revealed": return `${p.name}: cause revealed, not found`;
    case "inquiry.closed": return `${p.name} may fly again: ${p.change}`;
    case "orbit.broken": return `${p.name} broke up in orbit into ${p.count} fragments longer than 10 cm`;
    case "ground.surveyed": return `${p.place} is being surveyed`;
    case "invention.built": return `${p.name}, version ${p.number}, was built`;
    case "machine.begun": return `The machine ${p.name} was begun`;
    case "machine.built": return `${p.title} was built and tried. ${p.summary}`;
    case "talk.begun": return `A talk with the second mind began`;
    case "expedition.begun": return `The expedition ${p.name} was planned`;
    case "expedition.sent": return `${p.title}. ${p.summary}`;
    case "invention.used": return `${p.title}. ${p.summary}`;
    case "orbit.harmed": return `${p.name} was struck in orbit and no longer answers`;
    case "licence.asked": return `Licence asked for: ${p.name}`;
    case "note.written": return p.text as string;
    default: return p.name ? `${p.name}: ${e.kind.replace(".", " ")}` : e.kind.replace(".", " ");
  }
}

export function Chronicle() {
  const project = useGame((s) => s.project);
  const [all, setAll] = useState(false);
  const [writing, setWriting] = useState(false);
  const { data = [] } = useQuery({ queryKey: ["chronicle", all ? null : project], queryFn: () => get<Event[]>(`/chronicle?${query({ project_id: all ? null : project })}`) });
  const days = new Map<string, Event[]>();
  for (const e of data) {
    const d = new Date(e.at).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    days.set(d, [...(days.get(d) ?? []), e]);
  }
  const open = (e: Event): void => {
    if (e.subject_type === "site") goSite(e.subject_id!);
    else if (e.payload.site_id && e.subject_type === "installation") goSite(e.payload.site_id);
    else if (e.subject_type === "invention") game().set({ proving: e.subject_id });
    else if (e.kind.startsWith("invention.")) game().set({ mode: "proving", open: true });
    else if (e.subject_type === "expedition" || e.payload.expedition_id) game().set({ expedition: String(e.payload.expedition_id ?? e.subject_id) });
    else if (e.subject_type === "machine" || e.payload.machine_id) game().set({ machine: String(e.payload.machine_id ?? e.subject_id) });
    else if (e.subject_type === "operation" || e.payload.operation_id) game().set({ operation: String(e.payload.operation_id ?? e.subject_id) });
    else if (e.subject_type === "experiment") game().set({ mode: "test", testId: e.subject_id });
    else if (e.subject_type === "mission") game().set({ mode: "programmes", open: true });
    else if (e.subject_type === "programme") game().set({ mode: "programmes", programme: { id: e.subject_id!, own: true } });
    else if (e.kind.startsWith("step.")) { const [id, step] = String(e.payload.step ?? "").split("/"); if (id && step) game().set({ mode: "programmes", programme: { id, step } }); }
    else if (e.kind.startsWith("inquiry.")) game().set({ mode: "faults", open: true });
    else if (["ground.surveyed", "invention.built", "invention.used"].includes(e.kind)) game().set({ mode: "unknown", open: true });
    else if (["day.passed", "work.begun", "service.begun", "licence.asked", "orbit.broken", "orbit.harmed"].includes(e.kind)) game().set({ mode: "fleet", open: true });
    else if (e.subject_type === "asset") game().set({ workshop: e.subject_id });
  };
  return (
    <>
      <h2>Chronicle</h2>
      <p className="muted">Everything done here, in order. It is written by itself and cannot be changed afterwards.</p>
      <div className="seg"><button type="button" aria-pressed={!all} onClick={() => setAll(false)}>This project</button><button type="button" aria-pressed={all} onClick={() => setAll(true)}>Everything</button></div>
      <div className="actions"><Button onClick={() => setWriting(true)}>Write a note</Button></div>
      {[...days].map(([d, list]) => (
        <section key={d} className="days">
          <h3>{d}</h3>
          {list.map((e) => (
            <button type="button" key={e.id} className={`event ${e.kind.replace(".", "-")} ${e.first ? "first" : ""}`} onClick={() => open(e)}>
              <time title={local(e.at)}>{new Date(e.at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" })} UTC</time>
              <span>{e.first ? <b>{e.first.replace(/\b(earth|moon|mars|phobos|deimos)\b/, (x) => world(x)?.name ?? x)}</b> : null}{words(e)}</span>
            </button>
          ))}
        </section>
      ))}
      {!data.length ? <Empty title="Nothing has happened yet" /> : null}
      {writing ? <Ask title="Write a note" area action="Add to the chronicle" onClose={() => setWriting(false)} onDone={async (text) => { await attempt(() => post("/notes", { text, project_id: project })); await refresh("chronicle"); }} /> : null}
    </>
  );
}
