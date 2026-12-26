/** A drive over the real ground of the Moon or Mars: the form, and what came out. */

import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { attempt, refresh, visit } from "./actions";
import { type PlaceRef, type Test, get, post } from "./api";
import { Chart, ticks } from "./charts";
import { Num, PlaceField } from "./Fly";
import { num, span } from "./format";
import { game, useGame } from "./store";
import { Button, Label } from "./ui";

interface Rover { id: string; name: string; speed: number; climb: number; cargo: number; own: boolean }
interface About { rovers: Rover[]; ground: { id: string; name: string }[]; farthest_km: number }
interface Way { world: string; ok: boolean; why: string; straight_m: number; way_m: number; counter_m: number; hours: number; energy_wh: number; wheels_wh: number; up_m: number; down_m: number; steepest_deg: number; most_deg: number; why_most: string; farthest_m: number; seen: number; battery_wh: number; spacing_m: number; step_m: number; path: { lat: number[]; lon: number[]; height: number[]; far: number[]; slope: number[]; energy: number[]; seen: number[] } | null }

const EXAMPLE: Record<string, [PlaceRef, PlaceRef]> = {
  moon: [{ world: "moon", latitude: 20.19091, longitude: 30.77168, name: "Lander of Apollo 17" }, { world: "moon", latitude: 20.09916, longitude: 30.53033, name: "Station 2 of Apollo 17" }],
};

export function DriveForm({ onBack }: { onBack: () => void }) {
  const project = useGame((s) => s.project);
  const { data } = useQuery({ queryKey: ["drives", project], queryFn: () => get<About>(`/operating/drives?project_id=${project}`), enabled: !!project, staleTime: 0 });
  const [rover, setRover] = useState("apollo-lrv");
  const [begin, setBegin] = useState<PlaceRef | null>(EXAMPLE.moon![0]);
  const [end, setEnd] = useState<PlaceRef | null>(EXAMPLE.moon![1]);
  const [v, setV] = useState<{ speed: number | null; climb: number | null; cargo: number | null; ground: string }>({ speed: null, climb: null, cargo: null, ground: "firm" });
  const [busy, setBusy] = useState(false);
  const one = data?.rovers.find((r) => r.id === rover);
  useEffect(() => { if (one) setV((o) => ({ ...o, speed: Math.round(one.speed * 1000) / 1000, climb: one.climb, cargo: one.cargo })); }, [one?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = async (): Promise<void> => {
    setBusy(true);
    const id = await attempt(async () => (await post<{ id: string }>("/operating/drives", { project_id: project, rover, begin, end, ...v })).id);
    setBusy(false);
    if (!id) return;
    await refresh("tests");
    game().set({ testId: id });
    onBack();
  };
  const ready = !!one && !!begin && !!end && !!v.speed && !!v.climb;
  return (
    <>
      <button type="button" className="back" onClick={onBack}>← Test</button>
      <h2>Drive</h2>
      <p className="muted">Finds the way with the least energy over the measured ground, nowhere steeper than the rover may go, and says how far, how long and how much energy it is.</p>
      <label className="field">Rover
        <select value={rover} onChange={(e) => setRover(e.target.value)}>
          <optgroup label="Real ones">{data?.rovers.filter((r) => !r.own).map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</optgroup>
          {data?.rovers.some((r) => r.own) ? <optgroup label="Your inventions">{data.rovers.filter((r) => r.own).map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</optgroup> : null}
        </select>
      </label>
      <PlaceField label="From" worlds={["moon", "mars"]} value={begin} onChange={setBegin} />
      <PlaceField label="To" worlds={["moon", "mars"]} value={end} onChange={setEnd} />
      <p className="hint">Up to {num(data?.farthest_km ?? 60)} km apart, on the same world. To begin with, both are places of Apollo 17: its lander and the foot of the South Massif. The first drive at a new place takes a minute or more, because its heights are fetched from the archives; later ones take a second.</p>
      <div className="triple">
        <Num label="Speed" unit="km/h" value={v.speed} onChange={(speed) => setV({ ...v, speed })} />
        <Num label="Steepest slope" unit="°" value={v.climb} onChange={(climb) => setV({ ...v, climb })} />
        <Num label="Load" unit="kg" value={v.cargo} onChange={(cargo) => setV({ ...v, cargo })} />
      </div>
      <label className="field">Ground<select value={v.ground} onChange={(e) => setV({ ...v, ground: e.target.value })}>{data?.ground.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>
      <div className="actions"><Button kind="main" busy={busy} disabled={!ready} onClick={() => void go()}>{busy ? "Looking for a way" : "Find the way"}</Button></div>
    </>
  );
}

export function DriveResult({ t }: { t: Test }) {
  const engine = useGame((s) => s.engine);
  const file = t.files["drive.json"];
  const { data: d } = useQuery({ queryKey: ["file", file], queryFn: () => get<Way>(`/files/${file}`), enabled: !!file, staleTime: Infinity });
  useEffect(() => () => engine?.showRoute(null), [engine]);
  if (!d) return <span className="spin" />;
  const p = d.path;
  const show = (): void => {
    if (!p || !engine) return;
    engine.showRoute({ world: d.world, lat: p.lat, lon: p.lon, height: p.height, slope: p.slope });
    const lat = (p.lat[0]! + p.lat.at(-1)!) / 2, far = Math.max(d.straight_m * 1.7, 900);
    const between = p.lon[0]! + ((((p.lon.at(-1)! - p.lon[0]!) % 360) + 540) % 360 - 180) / 2;
    const beside = (far * 0.25) / ((d.world === "moon" ? 30323 : 59275) * Math.max(Math.cos((lat * Math.PI) / 180), 0.05)); // the panel covers the left of the picture
    visit(d.world, lat, between - beside, far, 30);
  };
  const x = p?.far.map((f) => f / 1000) ?? [];
  const axis = { at: ticks(0, x.at(-1) ?? 1, 5), text: (q: number) => num(q, (x.at(-1) ?? 0) < 5 ? 1 : 0), name: "km" };
  const along = (q: number): string => `after ${num(q, 2)} km`;
  return (
    <>
      {p ? <div className="actions"><Button kind="main" disabled={!engine} onClick={show}>Show it on the ground</Button></div> : null}
      <div className="facts"><dl>
        <div><dt>Straight across</dt><dd>{num(d.straight_m / 1000, 2)} km</dd></div>
        {p ? (
          <>
            <div><dt>The way on the map</dt><dd>{num(d.way_m / 1000, 2)} km</dd></div>
            <div><dt>By the counter of a real rover, about</dt><dd>{num(d.counter_m / 1000, 1)} km</dd></div>
            <div><dt>Time at the wheel</dt><dd>{span((d.hours * 3600 * d.counter_m) / d.way_m)}</dd></div>
            <div><dt>Energy, with its electronics</dt><dd>{num((d.energy_wh * d.counter_m) / d.way_m)} Wh</dd></div>
            {t.metrics.drive?.source_kind === "none" ? <div><dt>Its battery holds</dt><dd>{num(d.battery_wh)} Wh</dd></div> : null}
            <div><dt>Up and down on the way</dt><dd>{num(d.up_m)} m and {num(d.down_m)} m</dd></div>
            <div><dt>Steepest place along the way</dt><dd>{num(d.steepest_deg, 1)}°</dd></div>
            <div><dt>In direct sight of the beginning</dt><dd>{num(d.seen * 100)} % of the way</dd></div>
          </>
        ) : null}
        <div><dt>It may touch ground up to</dt><dd>{num(d.most_deg)}°, because {d.why_most}</dd></div>
      </dl></div>
      {p ? (
        <>
          <Chart title="Height of the ground" unit="m" x={x} courses={[{ name: "Height", y: p.height }]} zero={false} along={along} times={axis} />
          <Chart title="Slope along the way" unit="°" x={x} courses={[{ name: "Slope", y: p.slope }]} zero={false} along={along} times={axis} />
          <Chart title="Energy used" unit="Wh" x={x} courses={[{ name: "Energy", y: p.energy }]} along={along} times={axis} />
        </>
      ) : null}
      <p className="muted"><Label kind="Calculated" /> on heights measured every {num(d.spacing_m)} m, looked at every {num(d.step_m)} m. On the ground the way is blue up to 4°, yellow up to 9°, red above.</p>
    </>
  );
}
