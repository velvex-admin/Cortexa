import type { World } from "@cortexa/engine";
import { useQuery } from "@tanstack/react-query";
import { type AppState, type Design, type Feat, type FleetRow, type HangarItem, type Holdings, type MissionRow, type StructureRow, type TestRow, get, query } from "./api";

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
export const useStructures = () => useQuery({ queryKey: ["structures"], queryFn: () => get<StructureRow[]>("/structures") });
export const useHangar = () => useQuery({ queryKey: ["hangar"], queryFn: () => get<HangarItem[]>("/hangar"), staleTime: Number.POSITIVE_INFINITY });
export const useDesigns = (project: string | null) => useQuery({ queryKey: ["designs", project], queryFn: () => get<Design[]>(`/designs?${query({ project_id: project })}`), enabled: !!project });
export const useTests = (project: string | null) => useQuery({ queryKey: ["tests", project], queryFn: () => get<TestRow[]>(`/tests?${query({ project_id: project })}`), enabled: !!project });
export const useFleet = () => useQuery({ queryKey: ["fleet"], queryFn: () => get<FleetRow[]>("/fleet") });
export const useFrontier = () => useQuery({ queryKey: ["frontier"], queryFn: () => get<Feat[]>("/frontier") });
export const useMissions = (project: string | null) => useQuery({ queryKey: ["missions", project], queryFn: () => get<MissionRow[]>(`/missions?${query({ project_id: project })}`), enabled: !!project });

export const SWATCH: Record<string, string> = {
  sun: "#ffe2a8", mercury: "#a39a90", venus: "#e6cd9a", earth: "#5f8fd0", moon: "#b4b1ab", mars: "#c8714a", phobos: "#8a7d70", deimos: "#9c8d7c", jupiter: "#d3b28a", io: "#e2cf72", europa: "#d3c7b2",
  ganymede: "#a69d90", callisto: "#7d7265", saturn: "#e2ca98", mimas: "#b5b3ae", enceladus: "#eef2f5", tethys: "#cfcdc7", dione: "#bfbdb8", rhea: "#b7b2a8", titan: "#dba34d", iapetus: "#8c7f6c",
  uranus: "#a5dbe0", miranda: "#a8a6a2", ariel: "#b8b2aa", umbriel: "#77736e", titania: "#aaa198", oberon: "#9c9088", neptune: "#5c86d8", triton: "#d2bdae", pluto: "#cdb394", charon: "#9a948e",
};
