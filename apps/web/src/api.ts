import type { Work } from "@cortexa/engine";

/** Everything the interface asks of the local server. */

export class Refused extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly detail: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

async function check(r: Response): Promise<Response> {
  if (r.ok) return r;
  const body = (await r.json().catch(() => ({}))) as { message?: string };
  throw new Refused(body.message ?? "Something went wrong. Try again.", r.status, body);
}

async function call(path: string, init?: RequestInit): Promise<Response> {
  try {
    return await check(await fetch(`/api${path}`, init));
  } catch (e) {
    if (e instanceof Refused) throw e;
    throw new Refused("Cortexa's local server is not answering. Open Cortexa again from its icon.", 0);
  }
}

const json = (method: string, body?: unknown): RequestInit => (body instanceof Blob ? { method, headers: { "content-type": "application/octet-stream" }, body } : { method, headers: { "content-type": "application/json" }, body: JSON.stringify(body ?? {}) });

export const get = async <T>(path: string): Promise<T> => (await call(path)).json() as Promise<T>;
export const post = async <T>(path: string, body?: unknown): Promise<T> => (await call(path, json("POST", body))).json() as Promise<T>;
export const put = async <T>(path: string, body?: unknown): Promise<T> => (await call(path, json("PUT", body))).json() as Promise<T>;
export const patch = async <T>(path: string, body?: unknown): Promise<T> => (await call(path, json("PATCH", body))).json() as Promise<T>;
export const remove = async <T>(path: string): Promise<T> => (await call(path, { method: "DELETE" })).json() as Promise<T>;

/** A shape as the workshop makes it: the model and its figures. */
export async function shape(path: string, body: unknown): Promise<{ model: ArrayBuffer; properties: Properties }> {
  const r = await call(path, json("POST", body));
  return { properties: JSON.parse(r.headers.get("x-properties") ?? "{}") as Properties, model: await r.arrayBuffer() };
}

export const send = async <T>(path: string, file: File): Promise<T> => (await call(path, { method: "POST", body: file })).json() as Promise<T>;

export const query = (o: Record<string, string | number | boolean | null | undefined>): string =>
  new URLSearchParams(Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k, v]) => [k, String(v)])).toString();

// -- what comes back ------------------------------------------------------------------------------

export interface SetupState {
  steps: { id: string; name: string; ready: boolean }[];
  ready: boolean;
  playable: boolean;
  running: boolean;
  error: string;
  share: number;
  text: string;
}
export interface Project { id: string; name: string; description: string; status: string; sites?: number; designs?: number; tests?: number; updated_at?: string }
export interface AppState {
  version: string;
  setup: SetupState;
  online: boolean;
  projects: Project[];
  active_project: string | null;
  preferences: Record<string, unknown>;
  last_backup: { at: string; target: string } | null;
  verification: { flight?: boolean; flight_results?: Check[]; flight_cases?: Compared[]; flight_problem?: string; at?: string; stress?: boolean; stress_results?: unknown };
  stress_pack: boolean;
  notice: string | null;
  update_check: UpdateCheck | null;
}
/** What came of looking for everything made before the last update (D-132). */
export interface UpdateCheck { ok: boolean; lost: Record<string, number>; checked: number; sites: number; before: string; now: string; at: string; copy: string; told: boolean; problem?: string }
export interface Check { name: string; source: string; unit: string; digits: number; got: number; expected: number; error: number; tolerance: number; ok: boolean }
export interface SiteRow { id: string; project_id: string; name: string; body: string; latitude: number; longitude: number; elevation: number | null; claimed_at: string }
export interface Holdings { sites: number; structures: number; flights: number; worlds: Record<string, { sites: number; structures: number }>; places: SiteRow[]; away: (Omit<SiteRow, "elevation"> & { project: string })[] }
export interface Facts {
  mass_kg?: number; mass_from?: string; payload_kg?: number; people?: number; living_volume_m3?: number; footprint_m?: [number, number]; height_m?: number;
  own_works?: number; core_m?: number; nose_from_m?: number; panel_area_m2?: number; makes_kw?: number; max_slope_deg?: number; space_only?: number; capacity_kg?: number; diameter_m?: number;
  stages?: { dry_kg: number; propellant_kg: number; thrust_vac_n: number; thrust_sea_n?: number; isp_vac_s: number; separates_at_m?: number; name?: string; drops?: string; each?: number; ring_m?: number; wide_m?: number; engines?: number; engine?: unknown }[];
  [k: string]: unknown;
}
export interface Properties { size_m: [number, number, number]; volume_m3?: number; triangles?: number; facts: Facts; sizes?: Record<string, number>; warnings?: string[]; note?: string }
export interface StructureRow {
  id: string; site_id: string; version_id: string; name: string; east: number; north: number; heading: number; lift: number; slope: number | null; asset_name: string; asset_id: string;
  kind: string; hangar_key: string | null; origin: string; number: number; latest_number: number; display: string; properties: Properties; installed_at: string;
}
export interface Quantity { key: string; name: string; value: unknown; unit: string; source: string; text: string; uncertainty: string; valid_for: string; conditions: string; status: string; class: string; label: "Real" | "Calculated" | "Illustrative"; series: Series | null }
export interface Series { hours?: number[]; now?: number; unit?: string; courses?: { name: string; y: number[] }[]; rise?: number[]; sun?: [number, number][]; earth?: [number, number][] }
export interface Report { body: string; location: { latitude: number; longitude: number; elevation: number; horizon?: "coarse" | "fine" }; time: string; quantities: Quantity[]; near: { id: number; name: string; kind: string; distance_deg: number } | null }
export interface Fitness { level: "good" | "warn" | "bad" | "info"; text: string; label: string }
export interface Parameter { label: string; value: number; unit: string; min: number; max: number; step: number }
export interface HangarItem { key: string; name: string; kind: string; group: string; parameters: Record<string, Parameter>; facts: Facts }
export interface Version { id: string; asset_id: string; number: number; parent_id: string | null; message: string; created_at: string; properties: Properties; recipe: Recipe | null; asset_class: string; labels?: string[] }
export interface Design { id: string; project_id: string | null; name: string; kind: string; origin: string; created_at: string; latest: { id: string; number: number; properties: Properties; asset_class: string; display: string } | null; draft: boolean }
export interface Feature { id: string; type: string; op: "add" | "cut"; size: Record<string, number | string>; at: (number | string)[]; turn: (number | string)[]; look: string; repeat: Repeat | null }
export interface Repeat { kind: "row" | "ring" | "grid"; count: number | string; step?: (number | string)[]; angle?: number | string; count2?: number | string; step2?: (number | string)[] }
export interface Recipe { schema_version: number; parameters: Record<string, Parameter>; features: Feature[]; facts?: Record<string, unknown>; density_kg_m3?: number; [k: string]: unknown }
/** A real flight, calculated anew and compared with what was published about it. */
export interface Compared { id: string; subject: string; name: string; unit: string; source: string; note: string; agrees: boolean; real: number; calculated: number; allowed: number }
export interface TestRow { id: string; project_id: string; kind: "flight" | "launch" | "journey" | "stress" | "trial" | "drive"; title: string; site_id: string | null; mission_id?: string | null; outcome: string; verdict: "holds" | "fails" | "no_answer"; fidelity: string; evidence: string; parent_id: string | null; created_at: string; summary: string; headline: Record<string, number>; lock: Record<string, any> }
export interface Test extends Omit<TestRow, "summary" | "headline"> { setup: Record<string, any>; execution: Record<string, any>; metrics: Record<string, any>; assessment: { summary: string; assumptions: string[]; limits: string[]; warnings: string[]; uncertainty: string; review: string }; files: Record<string, string> }
export interface PartShape { name: string; url: string; look: string }
export interface OrbitFigures { low_m: number; high_m: number; inclination_deg: number; period_s: number }
export interface FleetRow { id: string; flight: string; title: string; name: string; project_id: string; body: string; parts: CraftPart[]; mass_kg: number; ground?: { lat: number; lon: number; height: number }; orbit?: OrbitFigures; stays?: { days: number; least: boolean; known: boolean }; path?: [number, number, number][]; shapes: PartShape[] }
export interface StationRow { id: string; entry: string; name: string; body: string; orbit: OrbitFigures; path: [number, number, number][]; shapes: PartShape[] }

// -- putting a flight together
export interface CraftPart {
  completion?: string; // the version of the owner's from which its figures are
  name: string; shell?: string; look?: string; stays?: boolean; least?: number; register?: string; version?: string; model?: string; notes?: string[]; missing?: string[]; basis?: string; tower_kg?: number;
  dry_kg?: number | null; propellant_kg?: number | null; thrust_n?: number | null; isp_s?: number | null; diameter_m?: number | null;
}
export interface PlaceRef { site?: string; place?: string; pad?: string; world?: string; latitude?: number; longitude?: number; name?: string }
export interface WaysTo { world: string; from_km: number; into_km: number; days: number[]; leave: number[]; brake: number[]; arrive: number[]; least: number; arrive_at: string }
/** The last way of a ship to the port of another craft. */
export interface Docking {
  name: string; t: number; mechanism: string; url: string; note: string; known: boolean; arm: boolean; way: string; jets: string; jets_basis: string;
  limits: { closing: [number, number]; aside: number; sideways: number; tilt: number; turning: number }; found: { closing: number; aside: number; sideways: number };
  spent_ms: number; kg: number; pulses: number; minutes: number; closed_min: number; open_min: number; speed_t: number[]; far: number[]; speed: number[]; escape: [number, number, number, number][];
}
export interface PlanStep { do: string; parts?: string[]; [k: string]: unknown }
export interface PlanSpec {
  name?: string; rocket?: { register?: string; completion?: string; version?: string; fault?: { stage: number; share: number }; cause?: { cause: string; stage: number; at: number; size: number }; without?: string[]; bare?: boolean; keep?: Record<string, number>; back?: Record<string, string>; ship?: { name?: string } & Record<string, unknown> }; pad?: PlaceRef; fairing?: boolean; payload_kg?: number; craft?: CraftPart[]; size?: Record<string, number>; orbit?: Record<string, number>;
  wind?: Winds; waiting?: { station?: string; craft?: string; name?: string }[]; resume?: string; steps?: PlanStep[]; crew?: number; assumed?: string[];
  objectives?: { kind: string; value?: number }[]; ill?: { cause: string; at: number; size: number; step?: number };
  things?: { boosters?: Record<string, string[]>; capsule?: string; days?: Record<string, number>; guards?: string[]; accepted?: string[]; instruments?: "small" | "full" }; trial?: boolean;
}
export type Winds = "none" | "usual" | "middling" | "strong" | "strongest";
/** The wind over a launch site as weather balloons measured it in December. */
export interface WindSite { station: string; km: number; soundings: number; from: number; to: number; source: string; url: string; days: Record<string, { date: string; off: number; fastest: number; at: number }> }
export interface Shelf {
  winds: Record<string, WindSite>;
  rockets: (EntryBrief & { problem: string; basis: string | null; height_m: number | null; diameter_m: number | null; payload_leo_kg: number | null; held_kg: number; stages: { name: string; role: string; engines: number; solid: boolean }[]; back: { stage: number; to: ("pad" | "sea" | "far")[]; by: string; note: string; basis: string }[]; pads: string[] })[];
  pads: { place: string; pad: string; name: string; at: string; lat: number; lon: number; rockets: string[]; status?: string; note?: string }[];
  craft: (EntryBrief & { crew: number | null; parts: CraftPart[]; profile: string | null; rocket: string | null })[];
  places: { id: string; name: string; type: string; body: string; lat: number; lon: number; status: string | null }[];
  stations: { id: string; name: string; orbit: OrbitFigures }[];
  profiles: { id: string; name: string; about: string; world: string; needs: string[]; ships: string[]; rocket?: string }[];
  steps: { do: string; name: string; about: string; fields: string[] }[];
}
export interface Job { id: string; kind: string; title: string; state: string; progress: number; message: string | null; experiment_id: string | null }
/** Is it still on its way? */
export const works = (j: Pick<Job, "state">): boolean => ["queued", "starting", "running"].includes(j.state);
export interface MissionRow { id: string; project_id: string; name: string; goal: string; updated_at: string }
export interface MissionNode { id: string; kind: string; name: string; site_id: string | null; version_id: string | null; x: number; y: number }
export interface MissionLink { id: string; source_id: string; target_id: string; kind: string; requirement: Record<string, number> | null; assumed: boolean | number }
export interface Mission { id: string; project_id: string; name: string; goal: string; nodes: MissionNode[]; links: MissionLink[] }
export interface Event { id: string; at: string; kind: string; project_id: string | null; subject_type: string | null; subject_id: string | null; payload: Record<string, any>; first: string | null }
export interface Found { type: "world" | "site" | "design" | "project" | "industry" | "place"; id: string | number; name: string; kind: string; body?: string; lat?: number; lon?: number; size_km?: number | null; region?: string; project_id?: string }
export interface EntryBrief { id: string; kind: string; name: string; who: string | null; regions: string[]; status: string | null; trl: number | null; tier: string; type: string | null; body?: string; lat?: number; lon?: number; pads?: { id: string; stand?: number; works?: Work[]; name: string; lat: number; lon: number }[] }
export interface EntryLink { id: string; name: string; kind: string; status: string | null; trl: number | null }
export interface Figure { key?: string; label: string; text: string; range: string | null; value: number | string | null; basis: string; note: string | null; as_of: string | null; source: { title: string; url: string } | null }
export interface EntryFull extends Omit<EntryBrief, "who" | "pads"> {
  kind_name: string; type_name: string | null; december?: Figure[]; corridors?: { text: string; source: { title: string; url: string } }[]; who: EntryLink | null; summary: string; now: string; confirmed: string; country: string; trl_note?: string;
  figures: Figure[]; limits: Figure[]; facts?: Record<string, unknown> | string[]; orbit?: { text?: string }; date?: string; mission?: string; outcome?: string;
  stages: { name: string; role: string; count: number; engine?: string; engine_name: string | null; engines?: number; figures: Figure[] }[];
  parts: { name: string; passive: boolean; stays: boolean; figures: Figure[] }[];
  pads: { id: string; name: string; lat: number; lon: number; status?: string; rockets: EntryLink[]; towers: Figure[] }[];
  steps?: { id: string; name: string; state: string; date: string; what: string; proves: string; uses?: string[] }[];
  evidence?: { date: string; what: string; where: string; result: string }[]; unproven?: string | string[]; next?: string | string[];
  links: EntryLink[]; named_by: EntryLink[]; sources: { id: string; title: string; publisher: string; url: string; read: string }[];
}
export interface IndustryList { entries: EntryBrief[]; kinds: Record<string, string>; regions: Record<string, string>; types: Record<string, string>; status: Record<string, { name: string; means: string }>; basis: Record<string, { name: string; means: string }> }
export interface NamedPlace { id: number; body: string; name: string; kind: string; lat: number; lon: number; size_km: number | null; origin: string; region: string; link: string; source?: { title: string; attribution: string; licence: string; landing: string } }
export interface Source { id: string; title: string; publisher: string; attribution: string; licence: string; landing: string; product_type?: string; kind: string; notes?: string; retrieved?: string; body?: string; installed?: { bytes?: number; sha256?: string; retrieved_at?: string } | null }
