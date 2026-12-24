import { Engine, type Tap } from "@cortexa/engine";
import { BookOpen, Compass, FlaskConical, Hammer, Route } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { FlightBar, PhotoBar, PlacingBar, TimeBar, Toasts, TopBar, WalkBar, Where } from "./Bars";
import { Build } from "./Build";
import { Chronicle } from "./Chronicle";
import { Explore } from "./Explore";
import { MissionBoard, Missions } from "./Missions";
import { SelectionCard } from "./Selection";
import { DISPLAY, type DisplayKey, SettingsDialog, Setup } from "./SettingsPages";
import { Tests } from "./Tests";
import { Works } from "./Works";
import { Workshop } from "./Workshop";
import { CompareSites } from "./CompareSites";
import { useQuery } from "@tanstack/react-query";
import { attempt, cache, cancelPlacing, confirmPlacing, goPlace, goSite, visitInDaylight, jobNews, leaveFlight, refresh, reloadWhenReady, saveState, setClock, structures, travel } from "./actions";
import type { AppState, Job } from "./api";
import { get, post, put } from "./api";
import { type Mode, game, useGame } from "./store";
import { Button } from "./ui";
import { useAppState, useFleet, useHoldings, useStructures, useWorlds } from "./worlds";

const MODES: { id: Mode; name: string; icon: typeof Compass }[] = [
  { id: "explore", name: "Explore", icon: Compass }, { id: "build", name: "Build", icon: Hammer }, { id: "missions", name: "Missions", icon: Route }, { id: "test", name: "Test", icon: FlaskConical }, { id: "chronicle", name: "Chronicle", icon: BookOpen },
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
  const { data: held } = useHoldings();
  const { data: built } = useStructures();
  const { data: fleet } = useFleet();
  const engine = useGame((s) => s.engine);
  const { mode, open, photo, flight, making, missionId, workshop, works } = useGame();
  const [bare, setBare] = useState(false);
  const [welcome, setWelcome] = useState(false);
  const playable = state?.setup.playable;

  // the engine lives as long as the page
  useEffect(() => {
    if (!playable || !worlds || game().engine || !canvas.current || !labels.current) return;
    const saved = state.preferences;
    let e: Engine;
    try {
      e = new Engine({ canvas: canvas.current, labels: labels.current, api: "/api", sky: "/sky", quality: (saved.quality as "medium") ?? "medium", pace: typeof saved.pace === "number" ? saved.pace : undefined });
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
    e.setWorlds(worlds);
    e.start();
    (window as unknown as { cortexa: unknown }).cortexa = { engine: e, game };
    game().set({ engine: e, project: state.active_project });
    const id = state.active_project;
    if (id) {
      void post<{ state: { pose?: never; siteId?: string } | null }>(`/projects/${id}/open`).then((r) => {
        if (r.state?.pose) {
          e.view.put(r.state.pose);
          game().set({ siteId: r.state.siteId ?? null });
        } else begin(e);
      }).catch(() => begin(e));
    } else begin(e);
    if (!saved.welcomed) setWelcome(true);
    e.onEdge = () => {
      game().set({ clock: { rate: 1, playing: false } });
      game().say("The positions of the worlds are known from 2000 to 2050. Time has stopped at the end of that.", "bad");
    };
  }, [playable, worlds]);

  // the view is kept every 20 seconds and on leaving
  useEffect(() => {
    if (!engine) return;
    const keep = setInterval(() => void saveState(), 20000);
    const leave = (): void => void saveState();
    window.addEventListener("pagehide", leave);
    return () => {
      clearInterval(keep);
      window.removeEventListener("pagehide", leave);
    };
  }, [engine]);
  useEffect(() => {
    if (engine && worlds) engine.setWorlds(worlds); // the list grows while the first download goes on
  }, [engine, worlds]);
  useEffect(() => {
    if (engine) engine.covered = !!workshop || !!works; // the workshop hides the world: do not draw it meanwhile
  }, [engine, workshop, works]);

  useEffect(() => {
    if (!engine || !held) return;
    engine.setSites(held.places.map((s) => ({ id: s.id, name: s.name, body: s.body, lat: s.latitude, lon: s.longitude })));
  }, [engine, held]);
  useEffect(() => {
    engine?.setFleet((fleet ?? []).map((c) => ({ id: c.id, name: c.name, body: c.body, since: c.since_et, period: c.period_s, path: c.path, url: `/api/fleet/${c.cargo_version_id ? c.id : "plain"}/model` })));
  }, [engine, fleet]);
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
        else if (e.what === "designs") void refresh("designs");
        else void cache.invalidateQueries();
      } else if (e.kind === "job") jobNews((e.job ?? e) as Job);
      else if (e.kind === "restart") void reloadWhenReady();
    };
    return () => es.close();
  }, [!!state]);

  useEffect(() => {
    if (state?.notice) game().say(state.notice, "bad");
  }, [state?.notice]);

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
      if (g.workshop || g.works || g.settings) return;
      if (e.key === "Escape") {
        if (g.photo) g.set({ photo: false });
        else if (g.making) cancelPlacing();
        else if (g.missionId) g.set({ missionId: null });
        else if (g.engine?.view.walk) g.engine.view.endWalk();
        else if (g.flight) leaveFlight();
        else { g.set({ selection: null }); g.engine?.setPin(null); }
        setBare(false);
      } else if (e.key === "p") setClock(g.clock.rate, !g.clock.playing);
      else if (e.key === "h") setBare((b) => !b);
      else if (e.key === "[" && g.making) g.engine?.adjustPlacing({ heading: ((g.placing?.heading ?? 0) + 345) % 360 });
      else if (e.key === "]" && g.making) g.engine?.adjustPlacing({ heading: ((g.placing?.heading ?? 0) + 15) % 360 });
      else if (e.key === "Enter" && g.making && g.placing && !e.repeat && (e.target as HTMLElement).tagName !== "BUTTON") void confirmPlacing();
      else if (/^[1-5]$/.test(e.key)) g.set({ mode: MODES[+e.key - 1]!.id, open: true });
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);

  if (error) return <main className="full"><div className="setup"><h1>Cortexa has closed</h1><p>It rests when no window has been open for a while, so that your computer is free for other things. Open it again from the launcher.</p><p className="muted">{error.message}</p><Button kind="main" onClick={() => void refetch()}>Try again</Button></div></main>;
  if (!state) return <main className="full" />;
  if (!playable) return <main className="full"><Setup s={state.setup} /><Toasts /></main>;
  const chrome = !photo && !bare;
  return (
    <main className={`app ${mode} ${chrome ? "" : "bare"} ${making ? "is-placing" : ""} ${flight ? "is-flying" : ""}`}>
      <canvas ref={canvas} className="space" tabIndex={-1} />
      <div ref={labels} className="labels" />
      {chrome ? (
        <>
          <TopBar />
          <nav className="rail" aria-label="What to do">
            {MODES.map((m) => <button type="button" key={m.id} aria-current={mode === m.id && open} onClick={() => game().set(mode === m.id ? { open: !open } : { mode: m.id, open: true })}><m.icon size={20} /><span>{m.name}</span></button>)}
          </nav>
          {open && !flight && !missionId && !welcome ? <aside className="panel" aria-label={mode}>{mode === "explore" ? <Explore /> : mode === "build" ? <Build /> : mode === "missions" ? <Missions /> : mode === "test" ? <Tests /> : <Chronicle />}</aside> : null}
          <SelectionCard />
          {flight ? <FlightBar /> : <TimeBar />}
          <Where />
          <PlacingBar />
          <WalkBar />
          <CompareSites />
          {missionId ? <MissionBoard /> : null}
          <Renewal />
          {!state.setup.ready && state.setup.running ? <div className="fetching"><span className="spin" />Still fetching: {state.setup.text}</div> : null}
        </>
      ) : null}
      {bare && !photo ? <button type="button" className="unbare" onClick={() => setBare(false)}>Show the controls</button> : null}
      <PhotoBar />
      <Toasts />
      {workshop ? <Workshop key={workshop} /> : null}
      {works ? <Works /> : null}
      <SettingsDialog />
      {welcome ? <Welcome onDone={() => { setWelcome(false); void attempt(() => cachePut()); }} /> : null}
    </main>
  );
}

/** After an update: offer the newer, more detailed models for what already stands. */
function Renewal() {
  const { data, refetch } = useQuery({ queryKey: ["renewal"], queryFn: () => get<{ structures: number }>("/renewal"), staleTime: Infinity });
  const [state, setState] = useState<"ask" | "busy" | "later">("ask");
  const covered = useGame((s) => !!s.selection || !!s.flight); // it would lie on top of the card or the view
  if (!data?.structures || state === "later" || (covered && state === "ask")) return null;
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

/** The opening move: from far outside, in over the planets. */
function begin(e: Engine): void {
  const go = (): void => {
    if (!e.ephemeris.current) {
      setTimeout(go, 60);
      return;
    }
    const far = e.against("sun", 250, -62);
    e.view.put({ body: "sun", ...far, range: 6.5e12, heading: 0, tilt: 0, lift: 0 });
    void e.view.go({ body: "sun", ...e.against("sun", 289, -50), range: 8.6e11 }, 6);
  };
  go();
}

function Welcome({ onDone }: { onDone: () => void }) {
  const { data: held } = useHoldings();
  const cape = held?.places.find((s) => s.name === "Cape Canaveral");
  const moon = held?.places.find((s) => s.body === "moon");
  const go = (work: () => void): void => { onDone(); work(); };
  return (
    <div className="welcome">
      <h1>All of this is yours</h1>
      <p>Every world here is where it really is at this moment. Go anywhere, claim the ground, build on it and fly from it.</p>
      <div>
        {cape ? <button type="button" onClick={() => go(() => void visitInDaylight(cape.id, 420))}><b>See the first launch base</b><small>Florida, with a rocket on the pad</small></button> : null}
        {moon ? <button type="button" onClick={() => go(() => goSite(moon.id, 380))}><b>Visit the Moon foothold</b><small>A ridge near the south pole</small></button> : null}
        <button type="button" onClick={() => go(() => travel("saturn"))}><b>Go to Saturn</b><small>Because you can</small></button>
      </div>
      <Button kind="quiet" onClick={onDone}>Look around on my own</Button>
    </div>
  );
}
