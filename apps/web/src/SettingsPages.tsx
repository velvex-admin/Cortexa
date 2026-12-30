import { useQuery } from "@tanstack/react-query";
import { MapPin } from "lucide-react";
import { useState } from "react";
import { attempt, goSite, kept, refresh } from "./actions";
import { type Check, type Job, type Project, Refused, type SetupState, type Source, type UpdateCheck, get, patch, post, put, remove, works } from "./api";
import { Computer, QUALITY } from "./Computer";
import { bytes, day, moment, num } from "./format";
import { game, useGame } from "./store";
import { Button, Dialog, Empty, Slider } from "./ui";
import { useAppState } from "./worlds";

const PAGES = { display: "Display", work: "Your work", computer: "This computer", storage: "Storage and copies", drive: "Portable drive", project: "Projects", sources: "Sources and licences", checks: "Checks", help: "Controls" } as const;

export function SettingsDialog() {
  const page = useGame((s) => s.settings) as keyof typeof PAGES | null;
  if (!page) return null;
  const go = (p: string | null): void => game().set({ settings: p });
  return (
    <Dialog title="Settings" wide onClose={() => go(null)}>
      <div className="settings">
        <nav>{Object.entries(PAGES).map(([k, n]) => <button type="button" key={k} aria-current={page === k} onClick={() => go(k)}>{n}</button>)}</nav>
        <div>{page === "display" ? <Display /> : page === "work" ? <Work /> : page === "computer" ? <Computer /> : page === "storage" ? <Storage /> : page === "drive" ? <Drive /> : page === "project" ? <Projects /> : page === "sources" ? <Sources /> : page === "checks" ? <Checks /> : <Help />}</div>
      </div>
    </Dialog>
  );
}

export const DISPLAY = { orbits: true, labels: true, clouds: true, detail: true, enlarge: true, autoQuality: true, refine: true, nightside: true, industry: true };
export type DisplayKey = keyof typeof DISPLAY;

function Display() {
  const engine = useGame((s) => s.engine);
  const status = useGame((s) => s.status);
  const { data } = useAppState();
  const [, redraw] = useState(0);
  const save = (preferences: object): void => { void attempt(() => put("/preferences", { preferences })); redraw((n) => n + 1); };
  const quality = engine?.qualityId;
  const auto = !data?.preferences.quality || data.preferences.quality === "auto";
  const automatic = (): void => {
    const w = engine?.weigh();
    if (!engine || !w) return;
    engine.setQuality(w.id);
    void attempt(async () => { await put("/preferences", { preferences: { quality: "auto", drawn: w.id, chip: w.chip, drawn_ms: w.ms } }); await refresh("state"); });
  };
  const names: Record<DisplayKey, [string, string]> = {
    orbits: ["Paths of the worlds", "The lines they travel along"], labels: ["Names", "Of worlds, places and structures"], clouds: ["Clouds on Earth", "From that day's satellite pictures"], detail: ["Fine ground when close", "Drawn, because no picture is that sharp"],
    enlarge: ["Larger worlds from afar", "At true size they would be specks"], autoQuality: ["Keep it smooth", "Draws a little softer when the computer is busy"], refine: ["Refine still pictures", "When you stop moving, light and edges settle over a few seconds"],
    industry: ["Places of the industry", "Launch sites, landing sites, test facilities"], nightside: ["Lighten the night side", "While something in flight is followed; in reality it is black there"],
  };
  return (
    <>
      <h3>Quality</h3>
      <div className="seg"><button type="button" aria-pressed={auto} onClick={automatic}>Automatic</button>{(["low", "medium", "high", "full"] as const).map((q) => <button type="button" key={q} aria-pressed={!auto && quality === q} onClick={() => { engine?.setQuality(q); void attempt(async () => { await put("/preferences", { preferences: { quality: q } }); await refresh("state"); }); }}>{QUALITY[q]}</button>)}</div>
      <p className="muted">{auto && quality ? `Cortexa measured this computer and draws ${QUALITY[quality].toLowerCase()}. ` : ""}Now drawing {num(status?.fps ?? 0)} pictures a second. “Full” saves nothing: it is meant for a computer with a strong graphics card.</p>
      <Speed />
      <h3>Show</h3>
      {(Object.keys(names) as DisplayKey[]).map((k) => (
        <label className="switch" key={k}><input type="checkbox" checked={engine?.settings[k] ?? true} onChange={(e) => { if (engine) { engine.settings[k] = e.target.checked; engine.wake(); } save({ [k]: e.target.checked }); }} /><span>{names[k][0]}<small>{names[k][1]}</small></span></label>
      ))}
      <h3>Internet</h3>
      <label className="switch"><input type="checkbox" checked={data?.online ?? true} onChange={(e) => void attempt(async () => { await put("/online", { online: e.target.checked }); await refresh("state"); })} /><span>Fetch sharper pictures while you explore<small>Without it Cortexa uses only what is on this computer</small></span></label>
    </>
  );
}

/** Four seconds of moving picture, and what the server knows of the computer, as text that can be sent. */
function Speed() {
  const engine = useGame((s) => s.engine);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const measure = async (): Promise<void> => {
    setBusy(true);
    await attempt(async () => { await post("/diagnostics", { report: await engine!.examine() }); setText((await get<{ text: string }>("/diagnostics/text")).text); });
    setBusy(false);
  };
  return (
    <>
      <h3>Speed report</h3>
      <p className="muted">Measures for four seconds how smoothly the present view is drawn. In the Linux Terminal the command <code>cortexa report</code> shows the same.</p>
      <div className="actions"><Button busy={busy} disabled={!engine} onClick={() => void measure()}>Make the speed report</Button>{text ? <Button onClick={() => void navigator.clipboard.writeText(text).then(() => game().say("Copied. Paste it where you want to send it.", "good"))}>Copy it</Button> : null}</div>
      {text ? <pre className="report">{text}</pre> : null}
    </>
  );
}

interface StorageInfo { parts: { id: string; name: string; bytes: number; cap?: number }[]; disk_free: number; disk_total: number }

function Storage() {
  const { data, refetch } = useQuery({ queryKey: ["storage"], queryFn: () => get<StorageInfo>("/storage"), staleTime: 0 });
  const { data: state } = useAppState();
  const { data: old } = useQuery({ queryKey: ["old"], queryFn: () => get<{ name: string; count: number; bytes: number }[]>("/storage/old"), staleTime: 0 });
  const [sure, setSure] = useState(false);
  const [busy, setBusy] = useState("");
  const [drill, setDrill] = useState<{ ok: boolean; reason?: string; events?: number; files?: number } | null>(null);
  const cap = data?.parts.find((p) => p.id === "cache");
  const total = data?.parts.reduce((a, p) => a + p.bytes, 0) ?? 0;
  const most = Math.max(8, Math.floor(((data?.disk_free ?? 0) + (cap?.bytes ?? 0)) / 1024 ** 3 / 2));
  if (!data) return <span className="spin" />;
  return (
    <>
      <h3>On this computer</h3>
      <dl className="bars">{data.parts.map((p) => <div key={p.id}><dt>{p.name}</dt><dd>{bytes(p.bytes)}</dd><i style={{ width: `${Math.max(0.5, (p.bytes / total) * 100)}%` }} /></div>)}</dl>
      <p className="muted">{bytes(total)} altogether, {bytes(data.disk_free)} still free.</p>
      <Slider label="Room for close-up pictures" unit="GB" min={most > 60 ? 1 : 0.25} max={most} step={most > 60 ? 1 : 0.25} value={(cap?.cap ?? 0) / 1024 ** 3} onChange={() => {}} onDone={(v) => void attempt(async () => { await put("/storage/cache", { gigabytes: v }); await refetch(); })} />
      <div className="actions"><Button onClick={() => void attempt(async () => { await remove("/storage/cache"); await refetch(); })}>Empty the close-up pictures</Button></div>
      {old?.length ? <>
        <h3>No longer used</h3>
        <dl className="bars">{old.map((o) => <div key={o.name}><dt>{o.name}</dt><dd>{bytes(o.bytes)}</dd></div>)}</dl>
        <p className="muted">Nothing here is read by this version. It stays until you clear it.</p>
        {sure ? null : <div className="actions"><Button onClick={() => setSure(true)}>Clear these files</Button></div>}
        {sure ? <div className="askunit"><p>Clear {old.reduce((a, o) => a + o.count, 0)} files, {bytes(old.reduce((a, o) => a + o.bytes, 0))}? They cannot be brought back.</p><p className="muted">Your designs, sites, results and the latest safety copies are not among them.</p><div className="actions"><Button kind="danger" onClick={() => { setSure(false); void attempt(async () => { const r = await remove<{ bytes: number }>("/storage/old"); game().say(`${bytes(r.bytes)} freed.`, "good"); await refresh("storage", "old"); }); }}>Clear them</Button><Button kind="quiet" onClick={() => setSure(false)}>Cancel</Button></div></div> : null}
      </> : null}
      <h3>Safety copies</h3>
      <p className="muted">Everything you make is copied each time Cortexa closes. {state?.last_backup ? `Last copy asked for: ${moment(state.last_backup.at)}.` : ""} These copies are on the same disk; keep one on a portable drive as well.</p>
      <div className="actions">
        <Button busy={busy === "copy"} onClick={() => { setBusy("copy"); void attempt(async () => { await post("/backup"); await refresh("state", "storage"); game().say("Copied.", "good"); }).then(() => setBusy("")); }}>Make a copy now</Button>
        <Button busy={busy === "drill"} onClick={() => { setBusy("drill"); void attempt(async () => setDrill(await post("/backup/drill"))).then(() => setBusy("")); }}>Prove that a copy works</Button>
      </div>
      {drill ? <p className={drill.ok ? "good" : "bad"}>{drill.ok ? "A copy was made, opened separately and compared with the original. They match." : drill.reason}</p> : null}
    </>
  );
}

interface Kept { kinds: { name: string; count: number }[]; places: { id: string; name: string; body: string; claimed_at: string; project: string; project_id: string; away: boolean; gone: boolean }[]; update_check: UpdateCheck | null; copies: string[]; folder: string }

/** Everything the owner has made, and what the last update did with it (D-132). */
function Work() {
  const { data, error } = useQuery({ queryKey: ["kept"], queryFn: () => get<Kept>("/kept"), staleTime: 0 });
  if (error) return <p className="note bad">{error.message}</p>;
  if (!data) return <span className="spin" />;
  const u = data.update_check;
  const back = (id: string): void => void attempt(async () => { await patch(`/projects/${id}`, { status: "active" }); await refresh("kept", "state", "holdings", "structures", "fleet"); });
  return (
    <>
      <p>Everything you make is stored in <b>{data.folder}</b> on this computer the moment you make it. An update replaces the program only, never this folder.</p>
      {u ? <p className={u.ok ? "good" : "bad"}>{kept(u)}</p> : <p className="muted">After the next update, every single thing you made is looked for and the result stands here.</p>}
      <h3>What is kept</h3>
      <dl>{data.kinds.filter((k) => k.count).map((k) => <div className="row" key={k.name}><dt>{k.name}</dt><dd>{num(k.count)}</dd></div>)}</dl>
      <h3>Your sites</h3>
      {data.places.length ? <div className="list">{data.places.map((s) => s.away || s.gone
        ? <p className="muted" key={s.id}>{s.name}, claimed on {day(s.claimed_at)}: {s.gone ? "on a world that is no longer part of Cortexa." : <>put away with the project “{s.project}”. <button type="button" className="inline" onClick={() => back(s.project_id)}>Bring that project back</button></>}</p>
        : <button type="button" key={s.id} className="link" onClick={() => { game().set({ settings: null }); goSite(s.id); }}><MapPin size={15} />{s.name}<small>claimed on {day(s.claimed_at)}, {s.project}</small></button>)}</div> : <p className="muted">You hold no site yet.</p>}
    </>
  );
}

interface DriveInfo { drives: { path: string; name: string; free: number; writable: boolean; world: { saved_at: string; name?: string } | null; relation: string; in_use: boolean }[]; in_use: string | null }

function Drive() {
  const { data, refetch, isFetching } = useQuery({ queryKey: ["drives"], queryFn: () => get<DriveInfo>("/drives"), staleTime: 0 });
  const [asking, setAsking] = useState<{ path: string; what: "save" | "open"; text: string } | null>(null);
  const [busy, setBusy] = useState("");
  const act = async (what: "save" | "open", path: string, replace = false): Promise<void> => {
    setBusy(path + what);
    setAsking(null);
    try {
      const r = await post<{ restarting?: boolean }>(`/drives/${what}`, { path, replace });
      if (r.restarting) { game().say("Opening the world from the drive. This window will reload when it is ready."); }
      else { game().say("Your world is on the drive. You can unplug it now.", "good"); await refetch(); }
    } catch (e) {
      if (e instanceof Refused && e.status === 409) setAsking({ path, what, text: e.message });
      else game().say(e instanceof Error ? e.message : String(e), "bad");
    }
    setBusy("");
  };
  const STATE: Record<string, string> = { none: "Empty", same: "The same as here", device_newer: "Older than here", drive_newer: "Newer than here", diverged: "Changed separately", other: "Another world" };
  return (
    <>
      <p>Plug in a USB drive, open the Files app, right-click the drive and choose <b>Share with Linux</b>. Then your whole world can travel with you to any computer that has Cortexa.</p>
      {data?.in_use ? <p>The drive is brought up to date about a minute after you close the window. To unplug it sooner, save here first.</p> : null}
      {data?.drives.length ? data.drives.map((d) => (
        <article className="drive" key={d.path}>
          <div><b>{d.name}</b><small>{bytes(d.free)} free · {d.world ? `${STATE[d.relation]}, saved ${moment(d.world.saved_at)}` : "No world on it yet"}{d.in_use ? " · in use" : ""}</small></div>
          <Button busy={busy === `${d.path}save`} disabled={!d.writable} onClick={() => void act("save", d.path)}>Save my world here</Button>
          {d.world ? <Button busy={busy === `${d.path}open`} onClick={() => void act("open", d.path)}>Open this one</Button> : null}
        </article>
      )) : <Empty title="No drive found"><p>It must be plugged in and shared with Linux.</p></Empty>}
      {asking ? <div className="askunit"><p>{asking.text}</p><p className="muted">Nothing is lost: the one being replaced is set aside, not deleted.</p><div className="actions"><Button kind="danger" onClick={() => void act(asking.what, asking.path, true)}>{asking.what === "save" ? "Save here anyway" : "Open it anyway"}</Button><Button kind="quiet" onClick={() => setAsking(null)}>Cancel</Button></div></div> : null}
      <div className="actions"><Button busy={isFetching} onClick={() => void refetch()}>Look again</Button>{data?.in_use ? <Button kind="quiet" onClick={() => void attempt(async () => { await post("/drives/forget"); await refetch(); })}>Stop updating the drive</Button> : null}</div>
    </>
  );
}

function Projects() {
  const { data } = useAppState();
  const change = (id: string, body: object): void => void attempt(async () => { await patch<Project>(`/projects/${id}`, body); await refresh("state"); });
  return (
    <>
      {data?.projects.map((p) => (
        <article className="projectrow" key={p.id}>
          <input defaultValue={p.name} aria-label="Name" onBlur={(e) => e.target.value.trim() && e.target.value !== p.name && change(p.id, { name: e.target.value })} />
          <input defaultValue={p.description} placeholder="What is it about?" aria-label="Description" onBlur={(e) => e.target.value !== p.description && change(p.id, { description: e.target.value })} />
          <Button small kind="quiet" onClick={() => change(p.id, { status: p.status === "archived" ? "active" : "archived" })}>{p.status === "archived" ? "Bring back" : "Put away"}</Button>
        </article>
      ))}
      <p className="muted">A project that is put away keeps everything in it. What was made with version 1 was put away when the world of December 2026 began; places on worlds that no longer exist here stay hidden.</p>
    </>
  );
}

function Sources() {
  const { data = [] } = useQuery({ queryKey: ["sources"], queryFn: () => get<Source[]>("/sources"), staleTime: Infinity });
  const groups: Record<string, string> = { kernel: "Positions and rotation", imagery: "Pictures of the ground", terrain: "Heights", names: "Names", cover: "Coasts and ice", climate: "Weather over the years", sky: "Stars" };
  return (
    <>
      <p>Everything here that is real comes from these. Thank you to the people who made and shared it. Cortexa is not connected with, or endorsed by, any of them.</p>
      {Object.entries(groups).map(([k, n]) => {
        const list = data.filter((s) => s.kind === k);
        return list.length ? <details key={k}><summary>{n} ({list.length})</summary><div className="sources">{list.map((s) => <article key={s.id}><h4>{s.title}</h4><p>{s.attribution}</p>{s.notes ? <p className="note">{s.notes}</p> : null}<a href={s.landing} target="_blank" rel="noreferrer">{s.licence}</a></article>)}</div></details> : null;
      })}
    </>
  );
}

/** Small shares are told with two meaningful digits; nothing is rounded down to a perfect zero. */
const percent = (v: number): string => (v === 0 ? "none" : v < 1e-7 ? "under 0.00001 %" : `${(v * 100).toLocaleString("en-GB", { maximumSignificantDigits: 2 })} %`);

function Checks() {
  const { data } = useAppState();
  const v = data?.verification;
  const cases = v?.flight_cases ?? [];
  const [comparing, setComparing] = useState(false);
  const [files, setFiles] = useState<{ checked: number; damaged: string[]; at: string } | null>(null);
  const [reading, setReading] = useState(false);
  return (
    <>
      <h3>Real flights, calculated again</h3>
      <p className="muted">The flight calculation must reproduce what really happened before its results count as checked. This is done once after every installation, on this computer.</p>
      {cases.length ? (
        <>
          <p className={v?.flight ? "good" : "bad"}>{v?.flight ? `All ${cases.length} real cases and ${v.flight_results?.length ?? 0} worked examples agree.` : `${cases.filter((c) => !c.agrees).length} of ${cases.length} real cases do not agree. Results of flights are not checked until this is resolved.`}{v?.at ? ` ${moment(v.at)}.` : ""}</p>
          <div className="scroll"><table className="checks"><thead><tr><th>Case and source</th><td>In reality</td><td>Calculated</td><td>Allowed difference</td><td>Result</td></tr></thead><tbody>{cases.map((c) => <tr key={c.id}><th>{c.subject}: {c.name}<small>{c.source}{c.note ? `. ${c.note}` : ""}</small></th><td>{num(c.real, 2)} {c.unit}</td><td>{num(c.calculated, 2)} {c.unit}</td><td>{num(c.allowed, 2)} {c.unit}</td><td className={c.agrees ? "good" : "bad"}>{c.agrees ? "Agrees" : "Differs"}</td></tr>)}</tbody></table></div>
        </>
      ) : <p className={comparing ? "muted" : "bad"}>{comparing ? "" : (v?.flight_problem || "Not done yet.")}</p>}
      <div className="actions"><Button busy={comparing} onClick={() => { setComparing(true); void attempt(async () => { const { job_id } = await post<{ job_id: string }>("/verify"); for (let i = 0; i < 900; i++) { const j = await get<Job>(`/jobs/${job_id}`); if (!works(j)) break; await new Promise((r) => setTimeout(r, 1000)); } await refresh("state"); }).then(() => setComparing(false)); }}>{comparing ? "Comparing, about two minutes" : "Compare again"}</Button></div>
      <h3>Worked examples</h3>
      <p className="muted">Textbook problems with known answers. They show that the formulas are written correctly.</p>
      <div className="scroll"><table className="checks"><thead><tr><th>Case and source</th><td>Calculated</td><td>Published</td><td>Difference</td><td>Allowed</td><td>Result</td></tr></thead><tbody>{v?.flight_results?.map((c: Check) => <tr key={c.name}><th>{c.name}<small>{c.source}</small></th><td>{num(c.got, c.digits)} {c.unit}</td><td>{num(c.expected, c.digits)} {c.unit}</td><td>{percent(c.error)}</td><td>{percent(c.tolerance)}</td><td className={c.ok ? "good" : "bad"}>{c.ok ? "Passed" : "Failed"}</td></tr>)}</tbody></table></div>
      <h3>Data files</h3>
      <p className="muted">Reads every map, height and position file again and compares it with the fingerprint taken when it was installed. A damaged file is set aside and fetched again.</p>
      <div className="actions"><Button busy={reading} onClick={() => { setReading(true); void attempt(async () => setFiles(await post("/storage/examine"))).then(() => setReading(false)); }}>Examine the files</Button></div>
      {files ? <p className={files.damaged.length ? "bad" : "good"}>{files.damaged.length ? `Damaged and being fetched again: ${files.damaged.join(", ")}` : `All ${files.checked} files are as they were installed.`}</p> : null}
    </>
  );
}

function Help() {
  const rows: [string, string][] = [["Move over the ground", "Drag, or W A S D"], ["Closer or further", "Wheel or two fingers, or + and −"], ["Tilt and turn", "Drag with the right button, or hold Shift and drag, or Q E R F"], ["Go to a spot", "Double-click it"], ["Choose something", "Click it"], ["Search", "/"], ["Pause time", "P"], ["Hide everything but the view", "H"], ["Leave or cancel", "Esc"]];
  return <dl>{rows.map(([a, b]) => <div className="row" key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl>;
}

export function Setup({ s }: { s: SetupState }) {
  return (
    <div className="setup">
      <h1>Earth, the Moon and Mars are on their way</h1>
      <p>About half a gigabyte of maps, mountains and positions is being fetched from NASA, the USGS and others. This happens once. You can leave this window open and do something else.</p>
      <div className="progress"><i style={{ width: `${Math.max(1, s.share * 100)}%` }} /></div>
      <p className="muted">{Math.floor(s.share * 100)}% {s.text}</p>
      <ul>{s.steps.map((x) => <li key={x.id} className={x.ready ? "done" : ""}>{x.name}</li>)}</ul>
      {s.error ? <><p className="bad">Some parts did not arrive: {s.error}</p><Button kind="main" onClick={() => void attempt(() => post("/setup"))}>Try those again</Button></> : null}
    </div>
  );
}
