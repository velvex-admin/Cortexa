import type { Held, World } from "@cortexa/engine";
import { useQuery } from "@tanstack/react-query";
import { type AppState, type Design, type FleetRow, type HangarItem, type Holdings, type IndustryList, type StationRow, type StructureRow, type TestRow, get, query } from "./api";

export interface Layer { id: string; title: string; attribution: string; licence: string; landing: string; period: string | null; notes: string | null; resolution_m: number; levels: [number, number]; areas: number[][] | null; product_type: string; publisher: string; retrieved: string; class: string; ready: boolean }
export interface WorldInfo extends World {
  atmosphere: string;
  moons: string[];
  surface_gravity: number;
  source: string;
  coverage: [string, string];
  surface: { color?: { max_level: number; layers: Layer[] }; night?: { max_level: number; layers: Layer[] }; clouds?: { max_level: number; layers: Layer[] } };
  height_sources: { id: string; title: string; attribution: string; resolution_m: number; levels: [number, number]; vertical: string; notes: string | null }[];
}

export const useAppState = () => useQuery({ queryKey: ["state"], queryFn: () => get<AppState>("/state") });
export const useWorlds = () => useQuery({ queryKey: ["worlds"], queryFn: () => get<WorldInfo[]>("/worlds"), staleTime: Number.POSITIVE_INFINITY });
export const useHoldings = () => useQuery({ queryKey: ["holdings"], queryFn: () => get<Holdings>("/holdings") });
/** The owner's sites within `reach` metres of a place, the nearest first. */
export function near<T extends { body: string; latitude: number; longitude: number }>(list: T[] | undefined, body: string, lat: number, lon: number, reach: number, radius: number): T[] {
  const r = Math.PI / 180;
  const far = (s: T): number => 2 * radius * Math.asin(Math.min(1, Math.sqrt(Math.sin(((s.latitude - lat) * r) / 2) ** 2 + Math.cos(lat * r) * Math.cos(s.latitude * r) * Math.sin(((s.longitude - lon) * r) / 2) ** 2)));
  return (list ?? []).filter((s) => s.body === body && far(s) <= reach).sort((a, b) => far(a) - far(b));
}
export const useIndustry = () => useQuery({ queryKey: ["industry"], queryFn: () => get<IndustryList>("/industry"), staleTime: Number.POSITIVE_INFINITY });
export const useStructures = () => useQuery({ queryKey: ["structures"], queryFn: () => get<StructureRow[]>("/structures") });
export const useHangar = () => useQuery({ queryKey: ["hangar"], queryFn: () => get<HangarItem[]>("/hangar"), staleTime: Number.POSITIVE_INFINITY });
export const useDesigns = (project: string | null) => useQuery({ queryKey: ["designs", project], queryFn: () => get<Design[]>(`/designs?${query({ project_id: project })}`), enabled: !!project });
export const useTests = (project: string | null) => useQuery({ queryKey: ["tests", project], queryFn: () => get<TestRow[]>(`/tests?${query({ project_id: project })}`), enabled: !!project });
export const useFleet = () => useQuery({ queryKey: ["fleet"], queryFn: () => get<FleetRow[]>("/fleet") });
/** The real stations that circle the Earth. */
export const useStations = () => useQuery({ queryKey: ["stations"], queryFn: () => get<StationRow[]>("/fleet/stations"), staleTime: Number.POSITIVE_INFINITY });
/** The day that stands still: the date, the clocks and the planets as points of light. */
export const useStanding = () => useQuery({ queryKey: ["standing"], queryFn: () => get<Held>("/standing"), staleTime: Number.POSITIVE_INFINITY });

export const SWATCH: Record<string, string> = { sun: "#ffe2a8", earth: "#5f8fd0", moon: "#b4b1ab", mars: "#c8714a", phobos: "#8a7d70", deimos: "#9c8d7c" };
