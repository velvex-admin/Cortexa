import { Background, type Connection, Handle, type Node, type Edge, Position, ReactFlow, ReactFlowProvider } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useQuery } from "@tanstack/react-query";
import { Box, MapPin, Rocket, Trash2, X } from "lucide-react";
import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { attempt, cache, goSite, refresh } from "./actions";
import { type Mission, type MissionNode, get, post, put } from "./api";
import { game, useGame } from "./store";
import { Ask, Button, Empty, IconButton, Rename } from "./ui";
import { useDesigns, useFrontier, useHangar, useHoldings, useMissions } from "./worlds";

export const STATUS: Record<string, string> = { satisfied: "Works", violated: "Does not work", stale: "Out of date", incomplete: "Something missing", assumed: "Taken on trust" };
const LINKS: Record<string, string> = { launches_from: "launches from", transports: "carries", delivers_to: "goes to", powers: "powers", supports: "supports", needs: "needs" };

export function Missions() {
  const project = useGame((s) => s.project);
  const { data = [] } = useMissions(project);
  const [naming, setNaming] = useState(false);
  const { data: feats = [] } = useFrontier();
  return (
    <>
      <h2>Missions</h2>
      <p className="muted">Draw what a plan depends on. Each line is checked against what you have really tested.</p>
      {data.length ? <div className="list">{data.map((m) => (
        <button type="button" className="mission" key={m.id} onClick={() => game().set({ missionId: m.id })}>
          <b>{m.name}</b><small>{m.goal}</small>
          <span className="counts">{Object.entries(m.counts).filter(([, n]) => n).map(([k, n]) => <i key={k} className={`status ${k}`}>{n} {STATUS[k]?.toLowerCase()}</i>)}</span>
        </button>
      ))}</div> : <Empty title="No missions yet"><p>Join a rocket, a place to launch from and a place to go.</p></Empty>}
      <div className="actions"><Button kind={data.length ? "plain" : "main"} onClick={() => setNaming(true)}>New mission</Button></div>
      {feats.length ? (
        <>
          <h3>Not done yet</h3>
          <p className="muted">{feats.filter((f) => f.done).length} of {feats.length} done. Nothing here is locked; most of it needs a better rocket.</p>
          <ul className="feats">{[...feats.filter((f) => !f.done), ...feats.filter((f) => f.done)].map((f) => (
            <li key={f.key} className={f.done ? "done" : ""}><button type="button" onClick={() => (f.done ? game().set({ mode: "test", open: true, testId: f.test_id }) : f.go === "works" ? game().set({ works: {} }) : game().set({ mode: "test", open: true, testId: null }))}><b>{f.name}</b><small>{f.done ? "Done" : f.so_far || f.how}</small></button></li>
          ))}</ul>
        </>
      ) : null}
      {naming ? <Ask title="New mission" action="Create" onClose={() => setNaming(false)} onDone={async (name) => {
        const m = await attempt(() => post<Mission>("/missions", { project_id: project, name }));
        if (m) { await refresh("missions"); game().set({ missionId: m.id }); }
      }} /> : null}
    </>
  );
}

type Card = Node<{ card: MissionNode }, "card">;
const Remove = createContext<(id: string) => void>(() => {});

function CardView({ data, selected }: { data: { card: MissionNode }; selected?: boolean }) {
  const c = data.card;
  const drop = useContext(Remove);
  const Icon = c.kind === "site" ? MapPin : c.kind === "vehicle" ? Rocket : Box;
  return (
    <div className={`node ${c.kind} ${selected ? "on" : ""}`}>
      <Handle type="target" position={Position.Left} /><Handle type="source" position={Position.Right} />
      <Icon size={16} /><div><b>{c.name}</b><small>{c.kind === "site" ? "Place" : c.kind === "vehicle" ? "Vehicle" : "Cargo"}</small></div>
      <button type="button" aria-label={`Remove ${c.name}`} onClick={() => drop(c.id)}><X size={13} /></button>
    </div>
  );
}
const types = { card: CardView };
const uid = (): string => crypto.randomUUID();

export function MissionBoard() {
  const id = useGame((s) => s.missionId);
  const { data: m } = useQuery({ queryKey: ["mission", id], queryFn: () => get<Mission>(`/missions/${id}`), enabled: !!id });
  if (!id || !m) return null;
  return <ReactFlowProvider><Board key={m.id} m={m} /></ReactFlowProvider>;
}

function Board({ m }: { m: Mission }) {
  const project = useGame((s) => s.project);
  const { data: held } = useHoldings();
  const { data: hangar = [] } = useHangar();
  const { data: designs = [] } = useDesigns(project);
  const [nodes, setNodes] = useState<Card[]>(() => m.nodes.map((n) => ({ id: n.id, type: "card", position: { x: n.x, y: n.y }, data: { card: n } })));
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => setNodes((old) => m.nodes.map((n) => ({ ...(old.find((o) => o.id === n.id) ?? { type: "card" as const, position: { x: n.x, y: n.y } }), id: n.id, data: { card: n } }) as Card)), [m]);
  const edges: Edge[] = useMemo(() => m.links.map((l) => ({ id: l.id, source: l.source_id, target: l.target_id, label: `${LINKS[l.kind] ?? l.kind}`, className: `edge ${l.status}`, selected: open === l.id, animated: l.status === "satisfied" })), [m, open]);

  const save = async (change: Partial<Pick<Mission, "nodes" | "links" | "name" | "goal">>): Promise<void> => {
    const place = new Map(nodes.map((n) => [n.id, n.position]));
    const next = { name: m.name, goal: m.goal, nodes: m.nodes, links: m.links, ...change };
    const r = await attempt(() => put<Mission>(`/missions/${m.id}`, { ...next, nodes: next.nodes.map((n) => ({ ...n, x: place.get(n.id)?.x ?? n.x, y: place.get(n.id)?.y ?? n.y })), links: next.links.map((l) => ({ id: l.id, source_id: l.source_id, target_id: l.target_id, kind: l.kind, requirement: l.requirement, assumed: !!l.assumed })) }));
    if (r) { cache.setQueryData(["mission", m.id], r); void refresh("missions"); }
  };
  const add = async (value: string): Promise<void> => {
    if (!value) return;
    const at = { x: 60 + (m.nodes.length % 4) * 230, y: 320 + Math.floor(m.nodes.length / 4) * 90 };
    const [type, key = ""] = [value.slice(0, value.indexOf(":")), value.slice(value.indexOf(":") + 1)];
    if (type === "site") {
      const s = held?.places.find((x) => x.id === key);
      if (s) await save({ nodes: [...m.nodes, { id: uid(), kind: "site", name: s.name, site_id: s.id, version_id: null, ...at }] });
      return;
    }
    let version = key;
    let name = "";
    let flies = false;
    if (type === "hangar") {
      const item = hangar.find((h) => h.key === key)!;
      const v = await attempt(() => post<{ id: string }>(`/hangar/${key}/version`, { sizes: {} }));
      if (!v) return;
      version = v.id; name = item.name; flies = !!item.facts.stages;
    } else {
      const d = designs.find((x) => x.latest?.id === key);
      name = d?.name ?? "Design"; flies = !!d?.latest?.properties.facts.stages;
    }
    await save({ nodes: [...m.nodes, { id: uid(), kind: flies ? "vehicle" : "cargo", name, site_id: null, version_id: version, ...at }] });
  };
  const connect = (c: Connection): void => {
    const a = m.nodes.find((n) => n.id === c.source);
    const b = m.nodes.find((n) => n.id === c.target);
    if (!a || !b || a.id === b.id) return;
    const kinds = a.kind === "vehicle" && b.kind === "site" ? (m.links.some((l) => l.source_id === a.id && l.kind === "launches_from") ? "delivers_to" : "launches_from") : a.kind === "vehicle" ? "transports" : "needs";
    if (a.kind === "site") { game().say("Draw the line from the vehicle to the place."); return; }
    void save({ links: [...m.links, { id: uid(), source_id: a.id, target_id: b.id, kind: kinds, requirement: null, assumed: kinds !== "transports", status: "", why: "", evidence_id: null, grade: null }] });
  };
  const link = m.links.find((l) => l.id === open);
  const a = link && m.nodes.find((n) => n.id === link.source_id);
  const b = link && m.nodes.find((n) => n.id === link.target_id);
  return (
    <section className="board" aria-label={m.name}>
      <header>
        <div><Rename value={m.name} onSave={(name) => void save({ name })} /><input className="goal" defaultValue={m.goal} placeholder="What is it for?" aria-label="Goal" onBlur={(e) => e.target.value !== m.goal && void save({ goal: e.target.value })} /></div>
        <select value="" aria-label="Add to the plan" onChange={(e) => void add(e.target.value)}>
          <option value="">Add…</option>
          <optgroup label="Places">{held?.places.map((s) => <option key={s.id} value={`site:${s.id}`}>{s.name}</option>)}</optgroup>
          <optgroup label="Your designs">{designs.filter((d) => d.latest).map((d) => <option key={d.id} value={`version:${d.latest!.id}`}>{d.name}</option>)}</optgroup>
          <optgroup label="The Hangar">{hangar.map((h) => <option key={h.key} value={`hangar:${h.key}`}>{h.name}</option>)}</optgroup>
        </select>
        <IconButton label="Close" onClick={() => game().set({ missionId: null })}><X size={18} /></IconButton>
      </header>
      <div className="flow">
        <Remove.Provider value={(x) => void save({ nodes: m.nodes.filter((n) => n.id !== x), links: m.links.filter((l) => l.source_id !== x && l.target_id !== x) })}>
          <ReactFlow nodes={nodes} edges={edges} nodeTypes={types} onNodesChange={(c) => setNodes((n) => c.applyTo(n))} onNodeDragStop={() => void save({})} onConnect={connect} onEdgeClick={(_, e) => setOpen(e.id)} onPaneClick={() => setOpen(null)}
            onNodeDoubleClick={(_, n) => { const c = (n as Card).data.card; if (c.site_id) goSite(c.site_id); }} fitView fitViewOptions={{ padding: 0.25, maxZoom: 1.1 }} onInit={(f) => setTimeout(() => void f.fitView({ padding: 0.22, maxZoom: 1.1 }), 60)} deleteKeyCode={null} proOptions={{ hideAttribution: true }}>
            <Background gap={26} size={1} color="#26303f" />
          </ReactFlow>
        </Remove.Provider>
      </div>
      <footer>
        {link && a && b ? (
          <div className="why">
            <i className={`status ${link.status}`}>{STATUS[link.status]}</i>
            <p><b>{a.name}</b> {LINKS[link.kind]} <b>{b.name}</b>. {link.why}{link.grade ? <small> Method grade {link.grade}</small> : null}</p>
            <select value={link.kind} aria-label="Kind of link" onChange={(e) => void save({ links: m.links.map((l) => (l.id === link.id ? { ...l, kind: e.target.value } : l)) })}>{Object.entries(LINKS).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
            {link.kind === "launches_from" && b.site_id ? <Button small onClick={() => game().set({ missionId: null, mode: "test", open: true, testId: null, launch: { siteId: b.site_id!, version: a.version_id ?? undefined } })}>Fly it</Button> : null}
            {link.evidence_id ? <Button small onClick={() => game().set({ missionId: null, mode: "test", open: true, testId: link.evidence_id })}>See the test</Button> : null}
            <Button small kind="quiet" onClick={() => (setOpen(null), void save({ links: m.links.filter((l) => l.id !== link.id) }))}><Trash2 size={14} />Remove line</Button>
          </div>
        ) : <p className="muted">Click a line to see why it works or not. Pull from the right edge of a card to the left edge of another to join them.</p>}
      </footer>
    </section>
  );
}
