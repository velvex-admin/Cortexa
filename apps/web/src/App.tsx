import { Engine, type Pose, type Tap } from "@cortexa/engine";
import { Atom, HelpCircle, BookOpen, BookOpenCheck, CalendarClock, Container, Compass, Factory, FlaskConical, Hammer, Lightbulb, Route, SearchCheck } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { FlightBar, PhotoBar, FilmBar, PlacingBar, TimeBar, Toasts, TopBar, WalkBar, Where } from "./Bars";
import { Build } from "./Build";
import { Chronicle } from "./Chronicle";
import { Completing } from "./Completing";
import { Explore } from "./Explore";
import { ShardBar } from "./Debris";
import { AreaBar } from "./Safety";
import { Faults } from "./Faults";
import { Fleet } from "./Fleet";
import { CompareEntries, Industry } from "./Industry";
import { ProgrammeList, Programmes } from "./Programmes";
import { EvidenceBook, EvidencePanel } from "./Evidence";
import { Talk } from "./Talk";
import { Expedition, Expeditions } from "./Expedition";
import { Laboratory, Machines } from "./Laboratory";
import { Operating, Operations } from "./Operating";
import { Inventions, Proving } from "./Proving";
import { SelectionCard } from "./Selection";
import { DISPLAY, type DisplayKey, SettingsDialog, Setup } from "./SettingsPages";
import { Tests } from "./Tests";
import { Unknown } from "./Unknown";
import { Works } from "./Works";
import { Workshop } from "./Workshop";
import { CompareSites } from "./CompareSites";
import { useQuery } from "@tanstack/react-query";
import { showEntry, attempt, cache, cancelPlacing, confirmPlacing, goPlace, goSite, home, HOME, jobNews, kept, leaveFlight, refresh, reloadWhenReady, saveState, setAuto, setClock, structures, takeUp, travel } from "./actions";
import type { AppState, Holdings, Job } from "./api";
import { get, post, put } from "./api";
import { type Mode, game, useGame } from "./store";
import { Button, Guard } from "./ui";
import { useAppState, useFleet, useHoldings, useIndustry, useStanding, useStations, useStructures, useWorlds } from "./worlds";

const MODES: { id: Mode; name: string; icon: typeof Compass }[] = [
  { id: "explore", name: "Explore", icon: Compass }, { id: "industry", name: "Industry", icon: Factory }, { id: "build", name: "Build", icon: Hammer }, { id: "programmes", name: "Programmes", icon: Route }, { id: "fleet", name: "Fleet", icon: Container }, { id: "faults", name: "Faults", icon: SearchCheck }, { id: "unknown", name: "Unknown", icon: HelpCircle }, { id: "test", name: "Test", icon: FlaskConical }, { id: "proving", name: "Proving", icon: Lightbulb }, { id: "laboratory", name: "Laboratory", icon: Atom }, { id: "operating", name: "Operate", icon: CalendarClock }, { id: "evidence", name: "Evidence", icon: BookOpenCheck }, { id: "chronicle", name: "Chronicle", icon: BookOpen },
];

function tapped(t: Tap): void {
  const { engine, set, flight } = game();
  if (flight) return;
  if (t.craft) {
    engine?.chooseCraft(t.craft);
    set({ selection: { type: "craft", id: t.craft } });
  } else if (t.structure) {
    const s = structures().find((x) => x.id === t.structure);
    if (s) set({ selection: { type: "structure", id: s.id }, siteId: s.site_id });
  } else if (t.site) goSite(t.site);
  else if (t.industry) showEntry(t.industry);
  else if (t.place) void goPlace(t.place);
  else if (t.ground && engine && engine.view.pose.range < (engine.radius(t.ground.body) ?? 0) * 1.6) {
    engine.setPin(t.ground);
    set({ selection: { type: "ground", ...t.ground } });
  } else if (t.world) {
    if (t.world === engine?.view.pose.body) set({ selection: { type: "world", id: t.world } });
    else travel(t.world);
  } else {
    engine?.setPin(null);
    set({ selection: null });
  }
}

export function App() {
  const { data: state, error, refetch } = useAppState();
  const canvas = useRef<HTMLCanvasElement>(null);
  const labels = useRef<HTMLDivElement>(null);
  const { data: worlds } = useWorlds();
  const { data: standing } = useStanding();
  const { data: held } = useHoldings();
  const { data: built } = useStructures();
  const { data: fleet } = useFleet();
  const { data: stations } = useStations();
  const { data: industry } = useIndustry();
  const engine = useGame((s) => s.engine);
  const [life, setLife] = useState(0); // a new canvas for a new engine, after the computer took the drawing context away
  const resume = useRef<Pose | null>(null);
  const { mode, open, photo, filming, flight, making, programme, workshop, works, proving, completing, operation, machine, expedition, talk, book } = useGame();
  const [bare, setBare] = useState(false);
  const [welcome, setWelcome] = useState(false);
  const playable = state?.setup.playable;

  // the engine lives as long as the page
  useEffect(() => {
    if (!playable || !worlds || !standing || game().engine || !canvas.current || !labels.current) return;
    const saved = state.preferences;
    let e: Engine;
    try {
      e = new Engine({ canvas: canvas.current, labels: labels.current, api: "/api", sky: "/sky", held: standing, quality: ((!saved.quality || saved.quality === "auto" ? saved.drawn : saved.quality) as "medium") ?? "medium", pace: typeof saved.pace === "number" ? saved.pace : undefined });
    } catch {
      game().say("This browser could not start 3D graphics. Close other heavy tabs and open Cortexa again.", "bad");
      return;
    }
    for (const k of Object.keys(DISPLAY) as DisplayKey[]) if (typeof saved[k] === "boolean") e.settings[k] = saved[k];
    let later = 0;
    e.onPace = (pace) => {
      clearTimeout(later);
      later = window.setTimeout(() => void put("/preferences", { preferences: { pace } }).catch(() => {}), 4000);
    };
    e.onStatus = (status) => game().set({ status });
    e.onTap = tapped;
    e.onPlacing = (placing) => game().set({ placing });
    e.onClouds = (clouds) => game().set({ clouds });
    e.onProblem = (m) => game().say(m, "bad");
    e.onLost = () => {
      resume.current = { ...e.view.pose };
      leaveFlight();
      e.stop();
      game().set({ engine: null, status: null, placing: null, making: null, shards: null, areas: null });
      const less = ({ full: "high", high: "medium" } as Record<string, string>)[e.qualityId]; // the best levels ask for much graphics memory
      game().say(less ? "This computer could not carry that picture quality. The next lower one is used; nothing was lost." : "This computer interrupted the graphics. The view is being drawn anew; nothing was lost.");
      const kept = less ? put("/preferences", { preferences: { quality: less } }).then(() => refresh("state")).catch(() => {}) : Promise.resolve();
      void kept.then(() => setTimeout(() => setLife((n) => n + 1), 700));
    };
    e.covers = () => [...document.querySelectorAll(".top, .rail, .panel, .card, .time, .flight, .placing, .walkbar, .photobar, .where")].map((x) => { const r = x.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
    e.setWorlds(worlds);
    e.start();
    if (!saved.quality || saved.quality === "auto") void fitting(e, saved);
    (window as unknown as { cortexa: unknown }).cortexa = { engine: e, game };
    game().set({ engine: e, project: state.active_project });
    const id = state.active_project;
    if (resume.current) {
      e.view.put(resume.current);
      resume.current = null;
    } else if (id) {
      void Promise.all([post<{ state: { pose?: never; siteId?: string | null; mode?: string; selection?: unknown; testId?: string | null } | null }>(`/projects/${id}/open`), cache.ensureQueryData({ queryKey: ["holdings"], queryFn: () => get<Holdings>("/holdings") })]).then(([r]) => {
        if (game().engine !== e) return;
        if (r.state?.pose) {
          e.view.put(r.state.pose);
          if (game().mode === "explore" && !game().selection && !game().launch && !game().testId) takeUp(r.state, MODES.map((m) => m.id)); // unless the owner was quicker
        } else begin(e);
      }).catch(() => begin(e)).finally(() => game().set({ resumed: true }));
    } else { begin(e); game().set({ resumed: true }); }
    if (!saved.welcomed) setWelcome(true);
  }, [playable, worlds, standing, life]);

  /** The best quality that this computer draws smoothly, found once for each graphics chip and tried again when another one is there. */
  const fitting = async (e: Engine, saved: Record<string, unknown>): Promise<void> => {
    if (saved.drawn && saved.chip === e.chip) return;
    for (let i = 0; i < 60; i++) { // the ground has to be there first
      await new Promise((r) => setTimeout(r, 1000));
      if (game().engine !== e) return;
      if (e.probe.idle && !e.view.moving && !e.covered && document.visibilityState === "visible") break;
    }
    if (e.covered || document.visibilityState !== "visible") return;
    const chosen = cache.getQueryData<AppState>(["state"])?.preferences.quality;
    if (chosen && chosen !== "auto") return; // the owner was quicker
    const w = e.weigh();
    if (w.id !== e.qualityId) e.setQuality(w.id);
    void put("/preferences", { preferences: { quality: "auto", drawn: w.id, chip: w.chip, drawn_ms: w.ms } }).catch(() => {});
  };

  // the view is kept every 20 seconds and on leaving
  useEffect(() => {
    if (!engine) return;
    const keep = setInterval(() => void saveState(), 20000);
    let told = 0;
    const tell = setInterval(() => { // how smoothly the view moves is kept on this computer, for “cortexa report”
      const felt = engine.felt();
      if (!felt || Number(felt.pictures) < told + 200) return;
      told = Number(felt.pictures);
      void post("/diagnostics/used", { report: felt }).catch(() => {});
    }, 45000);
    const leave = (): void => void saveState();
    window.addEventListener("pagehide", leave);
    return () => {
      clearInterval(keep);
      clearInterval(tell);
      window.removeEventListener("pagehide", leave);
    };
  }, [engine]);
  useEffect(() => {
    if (engine && worlds) engine.setWorlds(worlds); // the list grows while the first download goes on
  }, [engine, worlds]);
  useEffect(() => {
    if (engine) engine.covered = !!workshop || !!works || !!proving || completing !== null || !!operation || !!machine || !!expedition || !!talk || !!book; // the workshop hides the world: do not draw it meanwhile
  }, [engine, workshop, works, proving, completing, operation, machine, expedition, talk, book]);

  useEffect(() => {
    if (!engine || !held) return;
    engine.setSites(held.places.map((s) => ({ id: s.id, name: s.name, body: s.body, lat: s.latitude, lon: s.longitude })));
  }, [engine, held]);
  useEffect(() => {
    if (!engine || !industry) return;
    const order: Record<string, number> = { launch_site: 45, landing: 40, candidate: 25, test_facility: 20, ground_station: 18, control: 16, field_site: 12, works: 10, impact: 5 };
    engine.setReal(industry.entries.filter((e) => e.body && e.lat !== undefined && e.lon !== undefined).map((e) => ({ id: e.id, name: e.name, body: e.body!, lat: e.lat!, lon: e.lon!, weight: (order[e.type ?? ""] ?? 0) + (e.tier === "A" ? 6 : 0), pads: e.pads ?? [] })));
  }, [engine, industry]);
  useEffect(() => {
    engine?.setFleet([...(fleet ?? []).map((c) => ({ id: c.id, name: c.name, body: c.body, path: c.path, ground: c.ground, parts: c.shapes })), ...(stations ?? []).map((c) => ({ id: c.id, name: c.name, body: c.body, path: c.path, parts: c.shapes, real: true }))]);
  }, [engine, fleet, stations]);
  useEffect(() => {
    if (!engine || !built) return;
    engine.setStructures(built.map((s) => ({ id: s.id, siteId: s.site_id, name: s.name, url: `/api/files/${s.display}`, east: s.east, north: s.north, heading: s.heading, lift: s.lift })));
  }, [engine, built]);

  // news from the server
  useEffect(() => {
    if (!state) return;
    const es = new EventSource("/api/events");
    es.onmessage = (m) => {
      const e = JSON.parse(m.data) as { kind: string; what?: string; job?: Job; done?: boolean } & Record<string, unknown>;
      if (e.kind === "setup") {
        cache.setQueryData<AppState>(["state"], (old) => old && { ...old, setup: { ...old.setup, share: e.share as number, text: e.text as string } });
        if (e.done) void refresh("state", "worlds", "names");
      } else if (e.kind === "changed") {
        if (e.what === "sites") void refresh("holdings");
        else if (e.what === "structures") void refresh("structures", "holdings");
        else if (e.what === "talks") void refresh("talk", "talks", "talk-about");
        else if (e.what === "designs") void refresh("designs");
        else void cache.invalidateQueries();
      } else if (e.kind === "whole") {
        if (e.over) void refresh("machine", "worlds", "storage"); // finer ground may be there now
      } else if (e.kind === "job") jobNews((e.job ?? e) as Job);
      else if (e.kind === "restart") void reloadWhenReady();
    };
    return () => es.close();
  }, [!!state]);

  useEffect(() => {
    if (state?.notice) game().say(state.notice, "bad");
  }, [state?.notice]);

  // after an update: what became of everything made before it, told once
  const update = state?.update_check;
  useEffect(() => {
    if (!update || update.told || !playable) return;
    game().say(kept(update), update.ok ? "good" : "bad", { label: "See it", run: () => game().set({ settings: "work" }) });
    void post("/kept/told").catch(() => {});
  }, [update?.at, playable]);

  // the first download starts by itself
  useEffect(() => {
    if (state && !state.setup.ready && !state.setup.running && !state.setup.error) void attempt(() => post("/setup")).then(() => refetch());
  }, [state?.setup.ready]);
  useEffect(() => {
    if (!state || state.setup.playable) return;
    const t = setInterval(() => void get<AppState["setup"]>("/setup").then((setup) => cache.setQueryData<AppState>(["state"], (o) => o && { ...o, setup })), 2500);
    return () => clearInterval(t);
  }, [state?.setup.playable]);

  useEffect(() => {
    const k = (e: KeyboardEvent): void => {
      if (/^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
      const g = game();
      if (g.filming || g.workshop || g.works || g.proving || g.completing !== null || g.operation || g.machine || g.expedition || g.talk || g.book || g.settings) return;
      if (e.key === "Escape") {
        if (g.photo) g.set({ photo: false });
        else if (g.making) cancelPlacing();
        else if (g.programme) g.set({ programme: null });
        else if (g.engine?.view.walk) g.engine.view.endWalk();
        else if (g.flight) leaveFlight();
        else { g.set({ selection: null }); g.engine?.setPin(null); }
        setBare(false);
      } else if (e.key === "p") { if (g.clock.auto) setAuto(!g.clock.playing); else setClock(g.clock.rate, !g.clock.playing); }
      else if (e.key === "h") setBare((b) => !b);
      else if (e.key === "[" && g.making) g.engine?.adjustPlacing({ heading: ((g.placing?.heading ?? 0) + 345) % 360 });
      else if (e.key === "]" && g.making) g.engine?.adjustPlacing({ heading: ((g.placing?.heading ?? 0) + 15) % 360 });
      else if (e.key === "Enter" && g.making && g.placing && !e.repeat && (e.target as HTMLElement).tagName !== "BUTTON") void confirmPlacing();
      else if (/^[1-9]$/.test(e.key)) g.set({ mode: MODES[+e.key - 1]!.id, open: true });
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);

  if (error) return <main className="full"><div className="setup"><h1>Cortexa has closed</h1><p>It rests when no window has been open for a while, so that your computer is free for other things. Open it again from the launcher.</p><p className="muted">{error.message}</p><Button kind="main" onClick={() => void refetch()}>Try again</Button></div></main>;
  if (!state) return <main className="full" />;
  if (!playable) return <main className="full"><Setup s={state.setup} /><Toasts /></main>;
  const chrome = !photo && !filming && !bare;
  return (
    <main className={`app ${mode} ${chrome ? "" : "bare"} ${making ? "is-placing" : ""} ${flight ? "is-flying" : ""}`}>
      <canvas key={life} ref={canvas} className="space" tabIndex={-1} />
      <div ref={labels} className="labels" />
      {chrome ? (
        <>
          <TopBar />
          <nav className="rail" aria-label="What to do">
            {MODES.map((m) => <button type="button" key={m.id} aria-current={mode === m.id && open} onClick={() => game().set(mode === m.id ? { open: !open } : { mode: m.id, open: true })}><m.icon size={20} /><span>{m.name}</span></button>)}
          </nav>
          {open && !flight && !welcome ? <aside className="panel" aria-label={mode}><Guard key={mode} name="This panel">{mode === "explore" ? <Explore /> : mode === "industry" ? <Industry /> : mode === "build" ? <><Renewal /><Build /></> : mode === "programmes" ? <ProgrammeList /> : mode === "fleet" ? <Fleet /> : mode === "faults" ? <Faults /> : mode === "unknown" ? <Unknown /> : mode === "test" ? <Tests /> : mode === "proving" ? <Inventions /> : mode === "laboratory" ? <Machines /> : mode === "operating" ? <><Operations /><Expeditions /></> : mode === "evidence" ? <EvidencePanel /> : <Chronicle />}</Guard></aside> : null}
          <Guard name="This card"><SelectionCard /></Guard>
          {flight ? <FlightBar /> : <TimeBar />}
          <Where />
          <PlacingBar />
          <WalkBar />
          <CompareSites />
          <Guard name="The comparison"><CompareEntries /></Guard>
          {!state.setup.ready && state.setup.running ? <div className="fetching"><span className="spin" />Still fetching: {state.setup.text}</div> : null}
        </>
      ) : null}
      {bare && !photo && !filming ? <button type="button" className="unbare" onClick={() => setBare(false)}>Show the controls</button> : null}
      {chrome ? <div className="shardbars"><ShardBar /><AreaBar /></div> : null}
      <PhotoBar />
      <FilmBar />
      <Toasts />
      {workshop ? <Guard name="The workshop"><Workshop key={workshop} /></Guard> : null}
      {works ? <Guard name="The rocket works"><Works /></Guard> : null}
      {programme ? <Guard name="The programme"><Programmes /></Guard> : null}
      {proving ? <Guard name="The proving ground"><Proving /></Guard> : null}
      {completing !== null ? <Guard name="The rockets with open parts"><Completing /></Guard> : null}
      {operation ? <Guard name="The operation"><Operating /></Guard> : null}
      {talk ? <Guard name="The talk"><Talk /></Guard> : null}
      {expedition ? <Guard name="The expedition"><Expedition /></Guard> : null}
      {machine ? <Guard name="The laboratory"><Laboratory /></Guard> : null}
      {book ? <Guard name="The evidence"><EvidenceBook /></Guard> : null}
      <Guard name="The settings"><SettingsDialog /></Guard>
      {welcome ? <Welcome onDone={() => { setWelcome(false); void attempt(() => cachePut()); }} /> : null}
    </main>
  );
}

/** After an update: offer the newer, more detailed models for what already stands. */
function Renewal() {
  const { data, refetch } = useQuery({ queryKey: ["renewal"], queryFn: () => get<{ structures: number }>("/renewal"), staleTime: Infinity });
  const [state, setState] = useState<"ask" | "busy" | "later">("ask");
  if (!data?.structures || state === "later") return null;
  const go = async (): Promise<void> => {
    setState("busy");
    const r = await attempt(() => post<{ structures: number }>("/renewal"));
    await refresh("structures", "holdings");
    await refetch();
    setState("ask");
    if (r) game().say(`${r.structures} structures renewed. Everything stands where it stood.`, "good");
  };
  return (
    <div className="renewal">
      <p><b>More detailed models are ready</b> for {data.structures} of your structures. Sizes, places and results stay the same.</p>
      <Button kind="main" small busy={state === "busy"} onClick={() => void go()}>{state === "busy" ? "Rebuilding" : "Renew them"}</Button>
      <Button kind="quiet" small disabled={state === "busy"} onClick={() => setState("later")}>Later</Button>
    </div>
  );
}

async function cachePut(): Promise<void> {
  await put("/preferences", { preferences: { welcomed: true } });
}

/** The opening view: Earth in daylight. */
function begin(e: Engine): void {
  const go = (): void => {
    if (!e.ephemeris.current) {
      setTimeout(go, 60);
      return;
    }
    e.view.put({ body: "earth", ...HOME, range: 4.6e7, heading: 0, tilt: 0, lift: 0 });
    home();
  };
  go();
}

function Welcome({ onDone }: { onDone: () => void }) {
  const go = (work: () => void): void => { onDone(); work(); };
  return (
    <div className="welcome">
      <h1>The space industry on 31 December 2026</h1>
      <p>Three real worlds. The date stands still: the industry stays as it is on this day until you move it forward. Mars is always within reach.</p>
      <div>
        <button type="button" onClick={() => go(() => travel("earth"))}><b>Earth</b><small>Always in daylight; a button makes it night</small></button>
        <button type="button" onClick={() => go(() => travel("moon"))}><b>The Moon</b><small>One day lasts 29.5 Earth days</small></button>
        <button type="button" onClick={() => go(() => travel("mars"))}><b>Mars</b><small>One day lasts 24 hours and 40 minutes</small></button>
      </div>
      <Button kind="quiet" onClick={onDone}>Look around on my own</Button>
    </div>
  );
}
