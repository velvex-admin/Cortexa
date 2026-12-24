/** The verbs of the game. Components call these; they talk to the server and to the engine. */

import type { FlightFile, FlightShow } from "@cortexa/engine";
import { AIRS } from "@cortexa/engine";
import { QueryClient } from "@tanstack/react-query";
import { type AppState, type Eclipse, type HangarItem, type Holdings, type Job, type NamedPlace, type Properties, type SiteRow, type StructureRow, type Test, get, patch, post, query, remove, shape } from "./api";
import { type Making, game } from "./store";
import type { WorldInfo } from "./worlds";

export const cache = new QueryClient({ defaultOptions: { queries: { staleTime: 60_000, retry: 1, refetchOnWindowFocus: false } } });

const worlds = (): WorldInfo[] => cache.getQueryData<WorldInfo[]>(["worlds"]) ?? [];
export const world = (id: string): WorldInfo | undefined => worlds().find((w) => w.id === id);
export const sites = (): SiteRow[] => cache.getQueryData<Holdings>(["holdings"])?.places ?? [];
export const structures = (): StructureRow[] => cache.getQueryData<StructureRow[]>(["structures"]) ?? [];

/** Run something that may be refused, and say so plainly. */
export async function attempt<T>(work: () => Promise<T>): Promise<T | undefined> {
  try {
    return await work();
  } catch (e) {
    game().say(e instanceof Error ? e.message : String(e), "bad");
    return undefined;
  }
}

export const refresh = (...keys: string[]): Promise<unknown> => Promise.all(keys.map((k) => cache.invalidateQueries({ queryKey: [k] })));

// -- travelling ------------------------------------------------------------------------------------------

export function travel(id: string): void {
  const { engine, set } = game();
  const w = world(id);
  if (!engine || !w) return;
  leaveFlight();
  set({ selection: { type: "world", id } });
  if (id === "sun") void engine.view.go({ body: "sun", ...engine.against("sun", 289, -50), range: 8.6e11 });
  else {
    // arrive over the sunlit side
    const s = engine.sunlit(id);
    void engine.view.go({ body: id, lat: clampLat(s.lat + 12), lon: s.lon - 28, range: w.radii[0] * (id === "saturn" ? 5.2 : 2.9) });
  }
}
const clampLat = (v: number): number => Math.max(-70, Math.min(70, v));

export function home(): void {
  const { engine, set } = game();
  leaveFlight();
  set({ selection: null });
  if (engine) void engine.view.go({ body: "sun", ...engine.against("sun", 289, -50), range: 8.6e11 });
}

export function visit(body: string, lat: number, lon: number, range: number, tilt = 55): void {
  leaveFlight();
  void game().engine?.view.go({ body, lat, lon, range, tilt });
}

export function goSite(id: string, range = 700): void {
  const s = sites().find((x) => x.id === id);
  if (!s) return;
  game().set({ selection: { type: "site", id }, siteId: id });
  leaveFlight();
  void game().engine?.view.go({ body: s.body, lat: s.latitude, lon: s.longitude, range, tilt: 62 }).then((ok) => ok && setTimeout(() => {
    const { status, say } = game();
    if (status && status.body === s.body && status.range < 5e4 && status.sunHeight < -3) say(`It is night at ${s.name}.`, "plain", { label: "Bring the morning", run: () => void morning() });
  }, 400));
}

/** The first visit to a base: arrive in the warm light two hours before its next sunset. */
export async function visitInDaylight(id: string, range: number): Promise<void> {
  const s = sites().find((x) => x.id === id);
  const { engine } = game();
  if (!s || !engine) return;
  if (engine.sunFrom(s.body, s.latitude, s.longitude).height < 12) {
    const r = await get<{ et: number }>(`/sunrise?${query({ body: s.body, lat: s.latitude, lon: s.longitude, et: engine.clock.now, setting: true })}`).catch(() => null);
    if (r) {
      setTime(r.et - 2 * 3600);
      setClock(1, true);
    }
  }
  goSite(id, range);
}

/** Go to the next time the Sun stands well up here. */
export async function morning(): Promise<void> {
  const { engine } = game();
  if (!engine) return;
  const t = engine.view.target();
  const r = await attempt(() => get<{ et: number }>(`/sunrise?${query({ body: t.body, lat: t.lat, lon: t.lon, et: engine.clock.now })}`));
  if (!r) return;
  const day = Math.abs(world(t.body)?.day ?? 86400);
  setTime(r.et + Math.min(day * 0.11, 20 * 86400));
  setClock(1, true);
}

export async function goPlace(id: number): Promise<void> {
  const p = await attempt(() => get<NamedPlace>(`/names/${id}`));
  if (!p) return;
  game().set({ selection: { type: "place", place: p } });
  const size = (p.size_km ?? (p.kind === "Country" ? 1400 : /sea|ocean/i.test(p.kind) ? 2500 : 14)) * 1000;
  const r = world(p.body)?.radii[0] ?? 6e6;
  visit(p.body, p.lat, p.lon, Math.min(r * 2.2, Math.max(2500, size * 1.6)), size > 6e5 ? 0 : 52);
}

export function walk(body: string, lat: number, lon: number): void {
  const { engine, set, say } = game();
  if (!engine) return;
  leaveFlight();
  const w = world(body);
  engine.view.gravity = w?.surface_gravity ?? 9.81;
  const start = (): void => {
    engine.view.startWalk(lat, lon);
    set({ open: false, selection: null });
    const jump = (3.1 * 3.1) / (2 * engine.view.gravity);
    say(`W A S D to walk, drag to look, Space to jump. Here a jump takes you ${jump > 20 ? `${Math.round(jump)} m` : `${jump.toFixed(1)} m`} up.`);
  };
  if (engine.view.pose.body !== body || engine.view.pose.range > 4000) void engine.view.go({ body, lat, lon, range: 160, tilt: 76 }).then((ok) => { if (ok) start(); });
  else start();
}

// -- owning -----------------------------------------------------------------------------------------------------

export async function claim(body: string, lat: number, lon: number, name: string): Promise<void> {
  const project_id = game().project;
  if (!project_id) {
    game().say("Make a project first.", "bad");
    return;
  }
  const s = await attempt(() => post<SiteRow>("/sites", { project_id, name, body, latitude: lat, longitude: lon }));
  if (!s) return;
  await refresh("holdings", "state");
  game().engine?.setPin(null);
  game().set({ selection: { type: "site", id: s.id }, siteId: s.id });
  game().say(`${s.name} is yours.`, "good", { label: "Build here", run: () => startBuilding(s.id) });
}

export async function release(id: string): Promise<void> {
  if (!(await attempt(() => remove(`/sites/${id}`)))) return;
  await refresh("holdings", "structures", "state");
  game().set({ selection: null, siteId: game().siteId === id ? null : game().siteId });
}

export const rename = (id: string, name: string): Promise<unknown> => attempt(async () => {
  await patch(`/sites/${id}`, { name });
  await refresh("holdings");
});

// -- building ------------------------------------------------------------------------------------------------------

export function startBuilding(siteId: string): void {
  goSite(siteId, 500);
  game().set({ mode: "build", open: true, siteId, selection: null });
}

export async function beginPlacing(m: Making): Promise<void> {
  const { engine, siteId, set, say } = game();
  const s = sites().find((x) => x.id === (m.moving?.site_id ?? siteId));
  if (!engine) return;
  if (!s) {
    say("Choose or claim a site first: click the ground of any world.", "bad");
    return;
  }
  const site = { id: s.id, name: s.name, body: s.body, lat: s.latitude, lon: s.longitude };
  await attempt(async () => {
    let model: ArrayBuffer | string;
    let p: Properties | undefined;
    if (m.moving) {
      model = `/api/files/${m.moving.display}`;
      p = m.moving.properties;
    } else if (m.item) {
      const r = await shape(`/hangar/${m.item.key}/preview`, { sizes: m.sizes ?? {} });
      model = r.model;
      p = r.properties;
    } else {
      const v = await get<{ latest: { display: string; properties: Properties } | null; id: string }[]>(`/designs`);
      const d = v.find((x) => x.latest && (x.latest as unknown as { id: string }).id === m.versionId);
      if (!d?.latest) throw new Error("Save this design before placing it.");
      model = `/api/files/${d.latest.display}`;
      p = d.latest.properties;
    }
    if (p?.facts.space_only) throw new Error("This is made for space and cannot stand on the ground. Use it for journeys, under Test.");
    set({ making: m, selection: null });
    await engine.beginPlacing({
      site, model, maxSlope: p?.facts.max_slope_deg ?? 10,
      ...(m.moving ? { east: m.moving.east, north: m.moving.north, heading: m.moving.heading, lift: m.moving.lift, hide: m.moving.id } : {}),
    });
  });
}

let building = false;

export async function confirmPlacing(again = false): Promise<void> {
  const { making, placing, engine, set, say } = game();
  if (!making || !placing || !engine || building) return; // a second click while the first is being built
  building = true;
  const at = { east: placing.east, north: placing.north, heading: placing.heading, lift: placing.lift };
  const done = await attempt(async () => {
    if (making.moving) return patch<StructureRow>(`/structures/${making.moving.id}`, at);
    return post<StructureRow>("/structures", { site_id: placing.site.id, hangar_key: making.item?.key, sizes: making.sizes ?? {}, version_id: making.versionId, name: making.name, ...at });
  });
  building = false;
  if (!done) return;
  await refresh("structures", "holdings", "state");
  if (again && !making.moving) {
    engine.adjustPlacing({ east: placing.east + 12, set: false });
    return;
  }
  engine.endPlacing();
  set({ making: null, placing: null });
  say(making.moving ? `${making.name} moved.` : `${making.name} built at ${placing.site.name}.`, "good");
}

export function cancelPlacing(): void {
  game().engine?.endPlacing();
  game().set({ making: null, placing: null });
}

export async function demolish(s: StructureRow): Promise<void> {
  if (!(await attempt(() => remove(`/structures/${s.id}`)))) return;
  await refresh("structures", "holdings");
  game().set({ selection: null });
  game().say(`${s.name} removed.`, "plain", {
    label: "Put it back",
    run: () => void attempt(async () => {
      await post("/structures", { site_id: s.site_id, version_id: s.version_id, name: s.name, east: s.east, north: s.north, heading: s.heading, lift: s.lift });
      await refresh("structures", "holdings");
    }),
  });
}

// -- flying ------------------------------------------------------------------------------------------------------------

const waiting = new Map<string, (j: Job) => void>();
export function jobNews(j: Job): void {
  cache.setQueryData<Job[]>(["jobs"], (old) => [j, ...(old ?? []).filter((x) => x.id !== j.id)].slice(0, 20));
  if (["succeeded", "failed", "cancelled", "timed_out", "refused", "lost"].includes(j.state)) {
    void refresh("tests", "missions", "mission", "holdings", "chronicle");
    if (j.experiment_id || j.state !== "succeeded") {
      waiting.get(j.id)?.(j);
      waiting.delete(j.id);
    }
  }
}

async function finished(id: string): Promise<Job> {
  const news = new Promise<Job>((done) => waiting.set(id, done));
  // the event stream normally tells; asking now and then covers a missed message
  const ask = (async (): Promise<Job> => {
    for (;;) {
      await new Promise((r) => setTimeout(r, 1500));
      const j = await get<Job>(`/jobs/${id}`);
      if (!["queued", "running"].includes(j.state)) return j;
    }
  })();
  const j = await Promise.race([news, ask]);
  waiting.delete(id);
  return j.experiment_id ? j : get<Job>(`/jobs/${id}`);
}

export async function runTest(path: string, body: unknown): Promise<string | null> {
  return (await attempt(async () => {
    const { job_id } = await post<{ job_id: string }>(path, body);
    const j = await finished(job_id);
    await refresh("tests", "missions", "mission", "chronicle", "holdings", "fleet", "frontier");
    if (!j.experiment_id) throw new Error(j.message ?? "It did not finish.");
    game().set({ testId: j.experiment_id });
    return j.experiment_id;
  })) ?? null;
}

export async function playFlight(id: string): Promise<void> {
  const { engine, set, say } = game();
  if (!engine) return;
  await attempt(async () => {
    const t = await get<Test>(`/tests/${id}`);
    const file = t.files["flight.json"];
    if (!file) throw new Error("There is no flight to show; the attempt ended before liftoff.");
    const f = await get<FlightFile & { impossible?: string }>(`/files/${file}`);
    if (!f.path_fixed) throw new Error(f.impossible ?? "It never left the ground.");
    const version = t.lock.vehicle.version_id as string;
    const v = await get<{ display: string; properties: Properties; name: string }>(`/versions/${version}`);
    const show: FlightShow = {
      id, name: t.lock.vehicle.name, body: t.lock.site.body, liftoff: t.setup.et, url: `/api/files/${v.display}`, file: f,
      stages: (v.properties.facts.stages ?? []).map((s) => ({ top: s.separates_at_m ?? 0, boosters: s.drops ? (s.each ?? 0) : 0, ring: s.ring_m ?? 0, wide: s.wide_m ?? 0 })),
      core: v.properties.facts.core_m, noseFrom: v.properties.facts.nose_from_m,
    };
    set({ flight: { show, test: t }, selection: null, open: false });
    engine.clock.set(show.liftoff - 9);
    setClock(1, true);
    await engine.showFlight(show);
    if (AIRS[show.body] === undefined) say("There is no air here: no smoke, no sound, just dust.");
  });
}

export function leaveFlight(): void {
  const { engine, flight, set } = game();
  if (!flight) return;
  void engine?.showFlight(null);
  setClock(1, true);
  set({ flight: null });
}

export async function showJourney(t: Test): Promise<void> {
  const { engine, say } = game();
  const file = t.files["journey.json"];
  if (!engine || !file) return;
  const j = await attempt(() => get<{ centre: string; depart_et: number; arrive_et: number; path: [number, number, number][]; origin: string }>(`/files/${file}`));
  if (!j) return;
  leaveFlight();
  engine.setJourneys([{ id: t.id, name: t.lock.vehicle?.name ?? "Ship", centre: j.centre, depart: j.depart_et, arrive: j.arrive_et, path: j.path }]);
  engine.clock.set(j.depart_et);
  const far = Math.max(...j.path.map((p) => Math.hypot(...p)));
  setClock(Math.max(3600, (j.arrive_et - j.depart_et) / 45), true);
  void engine.view.go({ body: j.centre, lat: 48, range: far * 2.7 });
  say(`Leaving ${new Date(t.metrics.depart_utc).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}. Time is running fast so you can watch the trip.`, "plain", { label: "Stop showing it", run: () => engine.setJourneys([]) });
}

// -- time -----------------------------------------------------------------------------------------------------------------

export function setClock(rate: number, playing: boolean): void {
  const { engine, set } = game();
  engine?.clock.change(rate, playing);
  engine?.wake();
  set({ clock: { rate, playing } });
}

export function setTime(et: number): void {
  const { engine } = game();
  engine?.clock.set(et);
  engine?.wake(20);
}

export async function sun(setting: boolean): Promise<void> {
  const { engine, say } = game();
  if (!engine) return;
  const t = engine.view.target();
  const r = await attempt(() => get<{ et: number; utc: string }>(`/sunrise?${query({ body: t.body, lat: t.lat, lon: t.lon, et: engine.clock.now, setting })}`));
  if (!r) return;
  setClock(60, true);
  setTime(r.et - (setting ? 1500 : 900));
  say(setting ? "Sunset is on its way." : "Sunrise is on its way.");
}

/** Stand in the Moon's shadow a minute before the Sun goes out, looking up. */
export function watchEclipse(e: Eclipse): void {
  const { engine, say } = game();
  if (!engine) return;
  leaveFlight();
  if (e.latitude === undefined || e.longitude === undefined) {
    setTime(e.et - 1800);
    setClock(60, true);
    const s = engine.sunlit("earth");
    void engine.view.go({ body: "earth", lat: s.lat, lon: s.lon, range: 1.5e7 });
    say("This one is only partial. Watch the Moon's shadow brush past the Earth.");
    return;
  }
  const { latitude: lat, longitude: lon } = e;
  setTime(e.et - 150);
  setClock(1, true);
  void engine.view.go({ body: "earth", lat, lon, range: 300, tilt: 70 }).then((ok) => {
    if (!ok) return;
    setTime(e.et - 140);
    engine.view.gravity = world("earth")?.surface_gravity ?? 9.81;
    engine.view.startWalk(lat, lon);
    game().set({ open: false, selection: null });
    const s = engine.sunFrom("earth", lat, lon);
    if (engine.view.walk) Object.assign(engine.view.walk, { heading: s.heading, pitch: Math.min(80, s.height - 6) });
    say(e.kind === "total" ? "Look up. In a little over two minutes the Moon covers the Sun." : "Look up. The Moon will leave a ring of the Sun showing.");
  });
}

export async function saveState(): Promise<void> {
  const { engine, project, selection, mode, siteId } = game();
  if (!engine || !project || engine.view.travelling || engine.view.walk || engine.view.follow) return;
  const kept = selection && selection.type !== "ground" ? selection : null;
  await fetch(`/api/projects/${project}/state`, { method: "PUT", headers: { "content-type": "application/json" }, keepalive: true, body: JSON.stringify({ state: { pose: { ...engine.view.pose, ...engine.view.target() }, selection: kept, mode, siteId } }) }).catch(() => {});
}

export async function openProject(id: string, move = true): Promise<void> {
  await saveState();
  const r = await attempt(() => post<{ state: { pose?: never; siteId?: string | null } | null }>(`/projects/${id}/open`));
  if (!r) return;
  game().set({ project: id, selection: null, siteId: r.state?.siteId ?? null, missionId: null, testId: null });
  await refresh("state", "designs", "tests", "missions", "chronicle");
  const first = sites().find((s) => s.project_id === id);
  if (!move) return;
  if (r.state?.pose) void game().engine?.view.go(r.state.pose);
  else if (first) goSite(first.id);
}

export type { AppState, HangarItem };

/** The server is opening another world and starts itself again: load the page anew once the new one answers. */
export async function reloadWhenReady(): Promise<void> {
  const since = async (): Promise<string | null> => fetch("/api/health", { cache: "no-store" }).then(async (r) => ((await r.json()) as { since: string }).since, () => null);
  const before = await since();
  for (let i = 0; i < 900; i++) {
    await new Promise((r) => setTimeout(r, 700));
    const now = await since();
    if (now && now !== before) return location.reload();
  }
}
