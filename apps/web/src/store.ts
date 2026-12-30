/** What is on screen and in the owner's hand at this moment. Lasting things live in the server. */

import type { Engine, FlightShow, Placing, Status } from "@cortexa/engine";
import { create } from "zustand";
import type { HangarItem, NamedPlace, PlaceRef, PlanSpec, StructureRow, Test } from "./api";

export type Mode = "explore" | "industry" | "build" | "programmes" | "fleet" | "faults" | "unknown" | "test" | "proving" | "laboratory" | "operating" | "evidence" | "chronicle";
export type Selection =
  | { type: "world"; id: string }
  | { type: "ground"; body: string; lat: number; lon: number; height: number }
  | { type: "place"; place: NamedPlace }
  | { type: "site"; id: string }
  | { type: "structure"; id: string }
  | { type: "craft"; id: string }
  | { type: "industry"; id: string };

/** What a new flight begins with: a whole plan, or a single thing chosen elsewhere. */
export interface Launch { plan?: PlanSpec; cause?: { cause: string; stage: number; at: number; size: number }; mission?: string; siteId?: string; version?: string; rocket?: string; completion?: string; pad?: PlaceRef; craft?: string; cargo?: string; cargoName?: string; resume?: string; profile?: string; landing?: PlaceRef; ill?: { cause: string; at: number; size: number } }

export interface Making {
  /** What is being placed: a Hangar item, a version of a design, or something already standing. */
  name: string;
  item?: HangarItem;
  sizes?: Record<string, number>;
  versionId?: string;
  moving?: StructureRow;
}

export interface Toast { id: number; text: string; tone: "plain" | "good" | "bad"; action?: { label: string; run: () => void } }

export type Views = "auto" | "beside" | "path" | "start" | `stage${number}`;

interface Game {
  engine: Engine | null;
  status: Status | null;
  mode: Mode;
  inquiry: string | null;
  /** Whose fragments are drawn round the Earth. */
  shards: string | null;
  /** What is outlined on the Earth: the closed areas of a launch. */
  areas: { title: string; of: string | null } | null;
  /** From where a flight is watched; kept while a picture or a film is made. */
  watch: Views;
  open: boolean; // the panel beside the rail
  selection: Selection | null;
  project: string | null;
  /** What was open last time has been taken up again; before that nothing is saved over it. */
  resumed: boolean;
  siteId: string | null;
  making: Making | null;
  placing: Placing | null;
  flight: { show: FlightShow; test: Test; ready: boolean } | null; // ready: everything to be seen has been prepared
  testId: string | null;
  programme: { id: string; own?: boolean; step?: string } | null;
  workshop: string | null;
  works: { id?: string } | null; // the rocket works, with the design that is open in it
  proving: string | null; // the invention that is open
  built: string | null; // a built invention that is to be shown
  completing: string | null; // the rocket with open parts that is being completed; "": the list of them
  operation: string | null; // the operation that is open
  expedition: string | null; // the expedition that is open
  talk: string | null; // the talk with the second mind that is open
  bench: "mind" | null; // the page with which a machine opens
  machine: string | null; // the machine of the laboratory that is open
  book: string | null; // the page of the evidence book that is open
  settings: string | null; // which page of the settings is open
  photo: boolean;
  filming: boolean;
  selfPaced: boolean; // the time of the flight ran by itself before a film was made
  compareSites: string[];
  industry: { text: string; kind: string; region: string; status: string; near: boolean }; // what is looked for in the register
  compareEntries: string[]; // entries of the register chosen for the comparison
  comparing: boolean;
  launch: Launch | null;
  clock: { playing: boolean; rate: number; auto?: boolean };
  night: boolean; // on Earth
  clouds: { day: string; exact: boolean } | null;
  toasts: Toast[];
  set: (s: Partial<Game>) => void;
  say: (text: string, tone?: Toast["tone"], action?: Toast["action"]) => void;
  dismiss: (id: number) => void;
}

let next = 1;

export const useGame = create<Game>((set, get) => ({
  engine: null, status: null, mode: "explore", inquiry: null, shards: null, areas: null, watch: "auto", open: true, selection: null, project: null, resumed: false, siteId: null, making: null, placing: null, flight: null, testId: null, programme: null,
  workshop: null, works: null, proving: null, built: null, completing: null, operation: null, machine: null, expedition: null, talk: null, bench: null, book: null, settings: null, photo: false, filming: false, selfPaced: false, compareSites: [], industry: { text: "", kind: "", region: "", status: "", near: false }, compareEntries: [], comparing: false, launch: null, clock: { playing: true, rate: 1 }, night: false, clouds: null, toasts: [],
  set: (s) => set(s),
  say: (text, tone = "plain", action) => {
    const id = next++;
    set({ toasts: [...get().toasts.filter((t) => t.text !== text).slice(-3), { id, text, tone, action }] });
    setTimeout(() => get().dismiss(id), tone === "bad" ? 6000 + text.length * 60 : action ? 8000 : 4500);
  },
  dismiss: (id) => set({ toasts: get().toasts.filter((t) => t.id !== id) }),
}));

export const game = (): Game => useGame.getState();
