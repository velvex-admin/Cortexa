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

const json = (method: string, body?: unknown): RequestInit => ({ method, headers: { "content-type": "application/json" }, body: JSON.stringify(body ?? {}) });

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
  verification: { flight?: boolean; flight_results?: Check[]; stress?: boolean; stress_results?: unknown };
  stress_pack: boolean;
  notice: string | null;
}
export interface Check { name: string; source: string; got: number; expected: number; error: number; tolerance: number; ok: boolean }
export interface SiteRow { id: string; project_id: string; name: string; body: string; latitude: number; longitude: number; elevation: number | null; claimed_at: string }
export interface Holdings { sites: number; structures: number; flights: number; worlds: Record<string, { sites: number; structures: number }>; places: SiteRow[] }
export interface Facts {
  mass_kg?: number; mass_from?: string; payload_kg?: number; people?: number; living_volume_m3?: number; footprint_m?: [number, number]; height_m?: number;
  own_works?: number; core_m?: number; nose_from_m?: number; panel_area_m2?: number; makes_kw?: number; max_slope_deg?: number; space_only?: number; capacity_kg?: number; diameter_m?: number;
  stages?: { dry_kg: number; propellant_kg: number; thrust_vac_n: number; thrust_sea_n?: number; isp_vac_s: number; separates_at_m?: number; name?: string; drops?: string; each?: number; ring_m?: number; wide_m?: number; engines?: number }[];
  [k: string]: unknown;
}
export interface Properties { size_m: [number, number, number]; volume_m3?: number; triangles?: number; facts: Facts; sizes?: Record<string, number>; warnings?: string[]; note?: string }
export interface StructureRow {
  id: string; site_id: string; version_id: string; name: string; east: number; north: number; heading: number; lift: number; slope: number | null; asset_name: string; asset_id: string;
  kind: string; hangar_key: string | null; origin: string; number: number; latest_number: number; display: string; properties: Properties; installed_at: string;
}
export interface Quantity { key: string; name: string; value: unknown; unit: string; source: string; text: string; uncertainty: string; valid_for: string; conditions: string; status: string; class: string; label: "Real" | "Calculated" | "Illustrative" }
export interface Report { body: string; location: { latitude: number; longitude: number; elevation: number }; time: string; quantities: Quantity[]; near: { id: number; name: string; kind: string; distance_deg: number } | null }
export interface Fitness { level: "good" | "warn" | "bad" | "info"; text: string; label: string }
export interface Parameter { label: string; value: number; unit: string; min: number; max: number; step: number }
export interface HangarItem { key: string; name: string; kind: string; group: string; parameters: Record<string, Parameter>; facts: Facts }
export interface Version { id: string; asset_id: string; number: number; parent_id: string | null; message: string; created_at: string; properties: Properties; recipe: Recipe | null; asset_class: string; labels?: string[] }
export interface Design { id: string; project_id: string | null; name: string; kind: string; origin: string; created_at: string; latest: { id: string; number: number; properties: Properties; asset_class: string; display: string } | null; draft: boolean }
export interface Feature { id: string; type: string; op: "add" | "cut"; size: Record<string, number | string>; at: (number | string)[]; turn: (number | string)[]; look: string; repeat: Repeat | null }
export interface Repeat { kind: "row" | "ring" | "grid"; count: number | string; step?: (number | string)[]; angle?: number | string; count2?: number | string; step2?: (number | string)[] }
export interface Recipe { schema_version: number; parameters: Record<string, Parameter>; features: Feature[]; facts?: Record<string, unknown>; density_kg_m3?: number; [k: string]: unknown }
export interface TestRow { id: string; project_id: string; kind: "launch" | "journey" | "stress" | "trial"; title: string; site_id: string | null; outcome: string; verdict: "holds" | "fails" | "no_answer"; fidelity: string; evidence: string; parent_id: string | null; created_at: string; summary: string; headline: Record<string, number>; lock: Record<string, any> }
export interface Test extends Omit<TestRow, "summary" | "headline"> { setup: Record<string, any>; execution: Record<string, any>; metrics: Record<string, any>; assessment: { summary: string; assumptions: string[]; limits: string[]; warnings: string[]; uncertainty: string; review: string }; files: Record<string, string> }
export interface FleetRow { id: string; name: string; project_id: string; body: string; vehicle: string; from: string; payload_kg: number; since_et: number; launched_et: number; period_s: number; path: [number, number, number][]; altitude_m: number; inclination_deg: number | null; cargo_version_id: string | null }
export interface Feat { key: string; name: string; how: string; done: boolean; at: string | null; test_id: string | null; so_far: string; go: "works" | "test" }
export interface Job { id: string; kind: string; title: string; state: string; progress: number; message: string | null; experiment_id: string | null }
export interface MissionRow { id: string; project_id: string; name: string; goal: string; counts: Record<string, number>; updated_at: string }
export interface MissionNode { id: string; kind: string; name: string; site_id: string | null; version_id: string | null; x: number; y: number }
export interface MissionLink { id: string; source_id: string; target_id: string; kind: string; requirement: Record<string, number> | null; assumed: boolean | number; status: string; why: string; evidence_id: string | null; grade: string | null }
export interface Mission { id: string; project_id: string; name: string; goal: string; nodes: MissionNode[]; links: MissionLink[]; history: { id: string; statuses: Record<string, string>; created_at: string }[] }
export interface Event { id: string; at: string; kind: string; project_id: string | null; subject_type: string | null; subject_id: string | null; payload: Record<string, any>; first: string | null }
export interface Found { type: "world" | "site" | "design" | "project" | "place"; id: string | number; name: string; kind: string; body?: string; lat?: number; lon?: number; size_km?: number | null; region?: string; project_id?: string }
export interface NamedPlace { id: number; body: string; name: string; kind: string; lat: number; lon: number; size_km: number | null; origin: string; region: string; link: string; source?: { title: string; attribution: string; licence: string; landing: string } }
export interface Source { id: string; title: string; publisher: string; attribution: string; licence: string; landing: string; product_type?: string; kind: string; notes?: string; retrieved?: string; body?: string; installed?: { bytes?: number; sha256?: string; retrieved_at?: string } | null }
export interface Eclipse { et: number; utc: string; kind: "total" | "annular" | "partial"; latitude?: number; longitude?: number; width_m?: number }
