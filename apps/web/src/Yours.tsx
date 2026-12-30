import { MapPin } from "lucide-react";
import { attempt, goSite, refresh } from "./actions";
import { patch } from "./api";
import { day } from "./format";
import { near, useHoldings, useWorlds } from "./worlds";

/** What the owner already holds here, so that nobody claims the same ground twice (D-132). */
export function Yours({ body, lat, lon, reach = 1000 }: { body: string; lat: number; lon: number; reach?: number }) {
  const { data: held } = useHoldings();
  const { data: worlds } = useWorlds();
  const radius = worlds?.find((w) => w.id === body)?.radii[0] ?? 6.4e6;
  const mine = near(held?.places, body, lat, lon, reach, radius);
  const away = near(held?.away, body, lat, lon, reach, radius);
  if (!mine.length && !away.length) return null;
  return (
    <section className="yours">
      <h3>{mine.length ? "This is yours" : "You claimed this before"}</h3>
      {mine.length ? <div className="list">{mine.map((s) => <button type="button" key={s.id} className="link" onClick={() => goSite(s.id)}><MapPin size={15} />{s.name}<small>claimed on {day(s.claimed_at)}</small></button>)}</div> : null}
      {away.map((s) => (
        <p key={s.id}>{s.name}, claimed on {day(s.claimed_at)}, is put away with the project “{s.project}”. <button type="button" className="inline" onClick={() => void attempt(async () => { await patch(`/projects/${s.project_id}`, { status: "active" }); await refresh("state", "holdings", "structures", "fleet"); goSite(s.id); })}>Bring that project back</button></p>
      ))}
    </section>
  );
}
