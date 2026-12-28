/** Which booster, pad, landing ship and capsule a flight uses, and when each is free (D-111). */

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { type CraftPart, type PlaceRef, type PlanSpec, post } from "./api";
import { dayName, goDay } from "./Fleet";
import { num } from "./format";
import { Num } from "./Fly";
import { Button } from "./ui";

export interface Chosen { boosters: Record<string, string[]>; capsule?: string; days?: Record<string, number> }
interface Brief { id: string; name: string; flights: number | null; state: string; state_name: string; ready: boolean; free_day: number | null; here: boolean | null; origin: string; work?: string; inspection?: string | null; beyond?: boolean }
interface Need { stage: number; name: string; count: number; type: string; type_name: string; to: string | null; by: string; new_day: number; things: Brief[] }
export interface Offer { day: number; coast: string | null; boosters: Need[]; pad: Brief | null; ship: Brief | null; capsules: Brief[] }

export function useOffer(plan: { rocket: PlanSpec["rocket"]; pad: PlaceRef | null; craft: CraftPart[]; crew: number } | null) {
  return useQuery({ queryKey: ["yard", "offer", plan], queryFn: () => post<Offer>("/flights/things", { ...plan, pad: plan?.pad ?? {} }), enabled: !!plan, staleTime: 0, placeholderData: keepPreviousData });
}

const when = (t: Brief): string => (t.here === false ? "on the other coast" : t.ready ? "ready" : t.free_day !== null ? `free on ${dayName(t.free_day)}` : t.work ?? "day not known");
const usual = (n: Need): Brief[] => n.things.filter((t) => t.ready && t.here !== false);

/** What was chosen and can still be chosen: a booster of another rocket, or one that is gone, falls away. */
export function fitting(o: Offer | undefined, c: Chosen): Chosen {
  if (!o) return c;
  const boosters: Chosen["boosters"] = {};
  for (const n of o.boosters) {
    const ids = (c.boosters[n.stage] ?? []).slice(0, n.count).map((id) => (id === "new" || n.things.some((t) => t.id === id) ? id : ""));
    if (ids.some(Boolean)) boosters[n.stage] = ids;
  }
  return { boosters, ...(c.capsule && o.capsules.some((x) => x.id === c.capsule) ? { capsule: c.capsule } : {}), ...(c.days ? { days: c.days } : {}) };
}

/** What stands in the way today, with the first day on which it does not. */
export function hindered(o: Offer | undefined, c: Chosen): { text: string; day: number | null } | null {
  if (!o) return null;
  if (o.pad && !o.pad.ready && o.pad.state !== "building") return { text: `${o.pad.name} is not free yet.`, day: o.pad.free_day };
  for (const n of o.boosters) for (let i = 0; i < n.count; i++) {
    const id = c.boosters[n.stage]?.[i] || (usual(n)[i]?.id ?? "new");
    const t = n.things.find((x) => x.id === id);
    if (t && !t.ready) return { text: `${t.name} is not ready yet.`, day: t.free_day };
    if (!t && n.new_day > o.day) return { text: "A new booster is not there yet.", day: n.new_day };
  }
  if (o.ship && !o.ship.ready) return { text: `The landing ship ${o.ship.name} is still at sea.`, day: o.ship.free_day };
  const cap = o.capsules.find((x) => x.id === c.capsule) ?? o.capsules[0];
  if (cap && !cap.ready) return { text: `${cap.name} is not ready yet.`, day: cap.free_day };
  return null;
}

/** Why it cannot leave today, beside the button that would let it. */
export function InTheWay({ stop }: { stop: { text: string; day: number | null } }) {
  return <div className="stands-in-the-way"><p><b>{stop.text}</b> {stop.day !== null ? `It will be on ${dayName(stop.day)}. You can calculate this flight beforehand, but not fly it today.` : "Nobody has shown how long that takes. Choose another one."}</p>{stop.day !== null ? <Button small onClick={() => void goDay(stop.day)}>Go on to {dayName(stop.day)}</Button> : null}</div>;
}

export function ThingsFields({ offer: o, chosen, onChange, own }: { offer: Offer; chosen: Chosen; onChange: (c: Chosen) => void; own: boolean }) {
  const put = (stage: number, i: number, id: string, count: number): void => {
    const now = [...Array(count)].map((_, k) => chosen.boosters[stage]?.[k] ?? "");
    now[i] = id;
    onChange({ ...chosen, boosters: { ...chosen.boosters, [stage]: now } });
  };
  return (
    <>
      {o.boosters.map((n) => [...Array(n.count)].map((_, i) => {
        const id = chosen.boosters[n.stage]?.[i] ?? "";
        const taken = usual(n)[i];
        const t = n.things.find((x) => x.id === (id || taken?.id));
        return (
          <div key={`${n.stage}.${i}`}>
            <label className="field">{n.count > 1 ? `${n.name} ${i + 1}` : o.boosters.length > 1 ? n.name : "Booster"}<select value={id} onChange={(e) => put(n.stage, i, e.target.value, n.count)}>
              <option value="">{taken ? `${taken.name}, the one that is ready` : "A new one"}</option>
              {n.things.map((x) => <option key={x.id} value={x.id}>{x.name}: {num(x.flights ?? 0)} {x.flights === 1 ? "flight" : "flights"}, {when(x)}</option>)}
              <option value="new">A new one{n.new_day > o.day ? `, on ${dayName(n.new_day)}` : ""}</option>
            </select></label>
            {t ? <p className="muted">{t.flights ? `It has flown ${num(t.flights)} times${t.inspection ? `; its last inspection was of class ${t.inspection}` : ""}.` : "It has not flown yet."}{t.beyond ? " With this flight it goes beyond what any booster has shown." : ""}{n.to ? "" : " It is used up on this flight and does not come back."}</p> : <p className="muted">{n.type.startsWith("falcon") ? "The factory made six new boosters in 2026, one every 59 days." : "How long a new one takes to build is not published, so no days are counted for it."}{n.to ? "" : " It is used up on this flight."}</p>}
          </div>
        );
      }))}
      {own && o.boosters.some((n) => n.to) ? <div className="part-body"><Num label="Days of work between two flights" unit="days" value={chosen.days?.work} hint="as Falcon 9" onChange={(v) => onChange({ ...chosen, days: v ? { work: v } : undefined })} /></div> : null}
      {o.capsules.length ? (
        <label className="field">Capsule<select value={chosen.capsule ?? ""} onChange={(e) => onChange({ ...chosen, capsule: e.target.value || undefined })}>
          <option value="">{o.capsules[0]!.name}, the one that is ready first</option>
          {o.capsules.map((x) => <option key={x.id} value={x.id}>{x.name}: {num(x.flights ?? 0)} flights, {x.state === "in_use" ? "in space" : when(x)}</option>)}
        </select></label>
      ) : null}
      {o.ship ? <p className="muted">Landing ship: {o.ship.name}, {when(o.ship)}.</p> : null}
    </>
  );
}
