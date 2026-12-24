/** What the owner can do. Components call these; they talk to the server and to the engine. */

import type { FlightFile, FlightShow } from "@cortexa/engine";
import { AIRS } from "@cortexa/engine";
import { QueryClient } from "@tanstack/react-query";
import { type AppState, type HangarItem, type Holdings, type Job, type NamedPlace, type Properties, type SiteRow, type StructureRow, type Test, get, patch, post, query, remove, shape } from "./api";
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

/** Seen from the Sun's surroundings: how the three worlds are held. Only for journeys and for those who ask for the Sun. */
const FROM_AFAR = { range: 8.6e11 };

export function travel(id: string): void {
  const { engine, set } = game();
  const w = world(id);
  if (!engine || !w) return;
  leaveFlight();
  set({ selection: { type: "world", id } });
  if (id === "sun") void engine.view.go({ body: "sun", ...engine.against("sun", 289, -50), ...FROM_AFAR });
  else if (id === "earth") void engine.view.go({ body: "earth", ...HOME, range: w.radii[0] * 2.9 }); // always daylight here
  else {
    // arrive over the sunlit side
    const s = engine.sunlit(id);
    void engine.view.go({ body: id, lat: clampLat(s.lat + 12), lon: s.lon - 28, range: w.radii[0] * 2.9 });
  }
}
const clampLat = (v: number): number => Math.max(-70, Math.min(70, v));
export const HOME = { lat: 27, lon: -62 };

export function home(): void {
  const { engine, set } = game();
  leaveFlight();
  set({ selection: null });
  if (engine) void engine.view.go({ body: "earth", ...HOME, range: 1.9e7, heading: 0, tilt: 0 });
}

export function visit(body: string, lat: number, lon: number, range: number, tilt = 55): void {
  leaveFlight();
  void game().engine?.view.go({ body, lat, lon, range, tilt });
}

/** An entry of the register, shown in the card. */
export function showEntry(id: string): void {
  game().set({ selection: { type: "industry", id }, siteId: null });
}

/** Go to a place of the real industry. How near depends on what is to be seen there. */
export function visitPlace(e: { id: string; body?: string; lat?: number; lon?: number; type: string | null }): void {
  if (!e.body || e.lat === undefined || e.lon === undefined) return;
  const range = { pad: 2600, candidate: 60e3, launch_site: 16e3, ground_station: 3200, test_facility: 2600, works: 2600, control: 2600, field_site: 30e3 }[e.type ?? ""] ?? 9000;
  visit(e.body, e.lat, e.lon, range, 50);
}

export function goSite(id: string, range = 700): void {
  const s = sites().find((x) => x.id === id);
  if (!s) return;
  game().set({ selection: { type: "site", id }, siteId: id });
  leaveFlight();
  void game().engine?.view.go({ body: s.body, lat: s.latitude, lon: s.longitude, range, tilt: 62 }).then((ok) => ok && setTimeout(() => {
    const { status, say } = game();
    if (status && status.body === s.body && s.body !== "earth" && status.range < 5e4 && status.sunHeight < -1) say(`It is night at ${s.name}.`, "plain", { label: "Set its clock to noon", run: () => void setHour(12) });
  }, 400));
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
    await refresh("tests", "missions", "mission", "chronicle", "holdings", "fleet");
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
    if (!file) throw new Error("There is no flight to show: the attempt ended before lift-off.");
    const f = await get<FlightFile & { impossible?: string }>(`/files/${file}`);
    if (!f.path_fixed) throw new Error(f.impossible ?? "It never left the ground.");
    const version = t.lock.vehicle.version_id as string;
    const v = await get<{ display: string; properties: Properties; name: string }>(`/versions/${version}`);
    const show: FlightShow = {
      id, name: t.lock.vehicle.name, body: t.lock.site.body, liftoff: t.setup.et, url: `/api/files/${v.display}`, file: f,
      stages: (v.properties.facts.stages ?? []).map((s) => ({ top: s.separates_at_m ?? 0, boosters: s.drops ? (s.each ?? 0) : 0, ring: s.ring_m ?? 0, wide: s.wide_m ?? 0 })),
      core: v.properties.facts.core_m, noseFrom: v.properties.facts.nose_from_m,
    };
    set({ flight: { show, test: t, ready: false }, trip: null, selection: null, open: false });
    engine.setJourneys([]);
    engine.clock.leave(show.liftoff - 9);
    setClock(1, false); // the clock starts once everything to be seen on the way has been prepared
    await engine.showFlight(show);
    if (game().flight?.test.id !== id) return;
    set({ flight: { show, test: t, ready: true } });
    setClock(1, true);
    if (AIRS[show.body] === undefined) say("There is no air here: no smoke, no sound, just dust.");
  });
}

/** End what is being shown on its own time, a flight or a journey; the world stands again as it stood. */
export function leaveFlight(): void {
  const { engine, flight, trip, set } = game();
  if (!flight && !trip) return;
  if (flight) void engine?.showFlight(null);
  engine?.setJourneys([]);
  engine?.clock.back();
  setClock(1, true);
  set({ flight: null, trip: null });
}

export async function showJourney(t: Test): Promise<void> {
  const { engine } = game();
  const file = t.files["journey.json"];
  if (!engine || !file) return;
  const j = await attempt(() => get<{ centre: string; depart_et: number; arrive_et: number; path: [number, number, number][]; origin: string }>(`/files/${file}`));
  if (!j) return;
  leaveFlight();
  engine.setJourneys([{ id: t.id, name: t.lock.vehicle?.name ?? "Ship", centre: j.centre, depart: j.depart_et, arrive: j.arrive_et, path: j.path }]);
  engine.clock.leave(j.depart_et);
  game().set({ trip: { name: t.title, depart: j.depart_et, arrive: j.arrive_et }, open: false, selection: null });
  const far = Math.max(...j.path.map((p) => Math.hypot(...p)));
  setClock(Math.max(600, (j.arrive_et - j.depart_et) / 45), true);
  void engine.view.go({ body: j.centre, lat: 48, range: far * 2.7 });
}

// -- time -----------------------------------------------------------------------------------------------------------------

export function setClock(rate: number, playing: boolean): void {
  const { engine, set } = game();
  engine?.clock.change(rate, playing);
  engine?.wake();
  set({ clock: { rate, playing } });
}

/** Move within the flight or journey that is being shown. */
export function seek(et: number): void {
  const { engine } = game();
  if (!engine?.clock.free) return;
  engine.clock.leave(et);
  engine.wake(20);
}

/** The button for Earth, where it is otherwise always broad daylight. */
export function setNight(on: boolean): void {
  const { engine, set } = game();
  if (engine) engine.night = on;
  set({ night: on });
}

let wished: number | null = null;
let turning = false;

/** On the Moon and on Mars: make it this hour, in local solar time, at the place in the middle of the view. The date stays. */
export async function setHour(hour: number): Promise<void> {
  wished = hour;
  if (turning) return; // the hour wished last is the one that counts
  turning = true;
  while (wished !== null) {
    const { engine } = game();
    const h: number = wished;
    wished = null;
    if (!engine || engine.clock.free) break;
    const t = engine.view.target();
    if (engine.clock.of(t.body) !== engine.clock.world) break;
    const r = await attempt(() => get<{ elapsed: number; et: number }>(`/clock?${query({ body: t.body, lon: t.lon, hour: h })}`));
    if (!r) break;
    engine.clock.turn(r.elapsed);
    engine.wake(20);
  }
  turning = false;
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
