import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { attempt, refresh } from "./actions";
import { get, post, remove } from "./api";
import { bytes, num } from "./format";
import { game, useGame } from "./store";
import { Button } from "./ui";
import { useAppState } from "./worlds";

interface Survey {
  id: string; name: string; body: "moon" | "mars"; group: "world" | "region" | "place"; bytes: number; have: number; state: "here" | "fetching" | "part" | "none";
  heights_m: number | null; pictures_m: number | null; only_whole: boolean; problem: string | null; sources: string[];
}
interface Machine { processors: number; memory_gb: number; hands: number; tasks: number; disk_free: number; room: number; surveys: Survey[]; now: { id: string; name: string; done: number; bytes: number; left_s: number | null } | null }

export const QUALITY = { low: "Light", medium: "Balanced", high: "Rich", full: "Full" } as const;
const GB = 1024 ** 3;
const metres = (m: number): string => (m < 1 ? `${num(m * 100)} cm` : `${num(m)} m`);
const lasting = (s: number): string => (s < 90 ? "about a minute" : s < 5400 ? `about ${num(Math.round(s / 60))} minutes` : `about ${num(Math.round(s / 360) / 10)} hours`);

/** Open at first if something in it is here already; from then on as the owner leaves it. */
function Group({ title, count, open, children }: { title: string; count: number; open: boolean; children: React.ReactNode }) {
  const [first] = useState(open);
  return <details open={first}><summary>{title} ({count})</summary>{children}</details>;
}

/** What this computer carries, what is therefore held back, and what a stronger one would add. */
export function Computer() {
  const { data } = useQuery({ queryKey: ["machine"], queryFn: () => get<Machine>("/machine"), staleTime: 0, refetchInterval: (q) => (q.state.data?.now ? 1500 : false) });
  const { data: state } = useAppState();
  const engine = useGame((s) => s.engine);
  const [sure, setSure] = useState<Survey | null>(null);
  if (!data) return <span className="spin" />;
  const quality = engine?.qualityId;
  const chip = engine?.chip ?? "";
  const held = [
    quality && quality !== "full" ? `The picture is drawn “${QUALITY[quality]}”, not “Full”: fewer and coarser shadows, fewer stones and plants, and less detail while the view moves.` : "",
    data.tasks === 1 ? "One flight, test or search runs at a time; others wait. With 8 processors and 14 GB of memory two run side by side, with more up to eight." : "",
    data.hands < 7 ? `A search works on ${data.hands === 1 ? "one part" : `${data.hands} parts`} at the same time, one fewer than there are processors.` : "",
    data.room <= 2 * GB ? "Close-up pictures may take 2 GB. When that is full, the oldest are dropped and fetched again when you return." : "",
    data.surveys.some((s) => s.only_whole && s.state !== "here") ? `${data.surveys.filter((s) => s.only_whole && s.state !== "here").length} places on Mars show heights of 200 m, although 1 m has been measured there: those files can only be had whole.` : "",
  ].filter(Boolean);
  const act = (work: () => Promise<unknown>): void => void attempt(async () => { await work(); await refresh("machine", "worlds", "storage"); });
  const row = (s: Survey) => (
    <article className="survey" key={s.id}>
      <div>
        <b>{s.name}</b>
        <small>{[s.heights_m && `heights of ${metres(s.heights_m)}`, s.pictures_m && `pictures of ${metres(s.pictures_m)}`, bytes(s.bytes), s.only_whole && s.state !== "here" ? "only to be had whole" : ""].filter(Boolean).join(" · ")}</small>
        {s.state === "fetching" && data.now ? <><i style={{ width: `${(100 * Math.max(data.now.done, s.have)) / s.bytes}%` }} /><small>{bytes(Math.max(data.now.done, s.have))} of {bytes(s.bytes)}{data.now.left_s ? `, ${lasting(data.now.left_s)} left` : ""}</small></> : null}
        {s.state === "part" ? <small>{bytes(s.have)} of it are here already.</small> : null}
        {s.problem ? <small className="bad">{s.problem}</small> : null}
      </div>
      {s.state === "here" ? <Button small kind="quiet" onClick={() => setSure(s)}>Remove</Button>
        : s.state === "fetching" ? <Button small onClick={() => act(() => post("/whole/stop"))}>Stop</Button>
          : <Button small disabled={!!data.now || s.bytes - s.have > data.disk_free} onClick={() => act(() => post("/whole", { id: s.id }))}>{s.state === "part" ? "Go on" : "Fetch"}</Button>}
    </article>
  );
  const list = (title: string, some: Survey[]) => <Group title={title} open={some.some((s) => s.state !== "none")} count={some.length}>{some.map(row)}</Group>;
  return (
    <>
      <p>The calculations are the same on every computer, with the same methods and the same steps. A stronger one is quicker, draws more and keeps more.</p>
      <h3>What is here</h3>
      <dl className="bars machine">
        <div><dt>Processors</dt><dd>{num(data.processors)}</dd></div>
        <div><dt>Memory</dt><dd>{num(data.memory_gb)} GB</dd></div>
        <div><dt>Free on the disk</dt><dd>{bytes(data.disk_free)}</dd></div>
        <div><dt>Graphics{chip ? <small>{chip}</small> : null}</dt><dd>{quality ? QUALITY[quality] : ""}{typeof state?.preferences.drawn_ms === "number" ? <small>{num(state.preferences.drawn_ms)} ms for a picture</small> : null}</dd></div>
      </dl>
      <h3>What is held back here</h3>
      {held.length ? <ul className="plainlist">{held.map((h) => <li key={h}>{h}</li>)}</ul> : <p>Nothing. This computer carries everything that Cortexa has.</p>}
      <h3>Surveys on this computer</h3>
      <p className="muted">The finest measured ground is read over the connection, piece by piece. Fetched whole it is there at once, also without a connection. It takes room on the disk; {bytes(data.disk_free)} are free.</p>
      {sure ? <div className="askunit"><p>Remove “{sure.name}” from this computer? {bytes(sure.bytes)} become free.</p><p className="muted">It can be fetched again at any time.</p><div className="actions"><Button kind="danger" onClick={() => { const id = sure.id; setSure(null); act(async () => { const r = await remove<{ freed: number }>(`/whole?id=${encodeURIComponent(id)}`); game().say(`${bytes(r.freed)} freed.`, "good"); }); }}>Remove it</Button><Button kind="quiet" onClick={() => setSure(null)}>Cancel</Button></div></div> : null}
      {list("Whole worlds and poles", data.surveys.filter((s) => s.group !== "place"))}
      {list("Places on Mars", data.surveys.filter((s) => s.group === "place" && s.body === "mars"))}
      {list("Places on the Moon", data.surveys.filter((s) => s.group === "place" && s.body === "moon"))}
      <h3>Moving to another computer</h3>
      <ol className="plainlist">
        <li>Here, open “Portable drive” and save your world on a USB drive.</li>
        <li>Install the same version of Cortexa on the other computer. It must run Linux. On Windows, “Ubuntu” from the Microsoft Store provides that; this way has not been tested.</li>
        <li>There, open “Portable drive” and choose “Open this one”.</li>
        <li>Cortexa measures that computer by itself and draws as well as it can. This page then says what is still held back.</li>
      </ol>
    </>
  );
}
