/** Everything along the edges: search, projects, time, and the controls that appear while placing or flying. */

import { useQuery } from "@tanstack/react-query";
import { Camera, Check, ChevronDown, CloudOff, Compass, FastForward, Film, Footprints, Home, Moon, Pause, Play, Plus, Rewind, RotateCcw, RotateCw, Search, Settings, SkipBack, SkipForward, Sun, Volume2, VolumeX, X, ZoomIn, ZoomOut } from "lucide-react";
import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { attempt, cancelPlacing, confirmPlacing, goPlace, goSite, home, leaveFlight, openProject, refresh, seek, setAuto, setClock, setHour, setNight, showEntry, travel, world } from "./actions";
import { type Found, type Project, get, post, query } from "./api";
import { DayChip } from "./Fleet";
import { since } from "./Fly";
import { CARES, type Progress, SIZES, film } from "./film";
import { FASTEST, RATES, distance, hour, num, place, span, speed } from "./format";
import { type Views, game, useGame } from "./store";
import { Term } from "./terms";
import { Ask, Button, IconButton, useAway } from "./ui";
import { useAppState, useStanding } from "./worlds";

export function TopBar() {
  const { data } = useAppState();
  const project = useGame((s) => s.project);
  const [menu, setMenu] = useState(false);
  const [naming, setNaming] = useState(false);
  const active = data?.projects.find((p) => p.id === project);
  return (
    <header className="top">
      <button type="button" className="brand" onClick={home} title="Back to Earth">
        <Mark />Cortexa
      </button>
      <div className="project">
        <button type="button" onClick={() => setMenu(!menu)} aria-expanded={menu}>{active?.name ?? "Choose a project"}<ChevronDown size={15} /></button>
        {menu ? (
          <Menu onClose={() => setMenu(false)}>
            {data?.projects.filter((p) => p.status !== "archived").map((p) => <button type="button" key={p.id} className={p.id === project ? "on" : ""} onClick={() => (setMenu(false), void openProject(p.id))}>{p.name}<small>{p.description}</small></button>)}
            <button type="button" className="new" onClick={() => (setMenu(false), setNaming(true))}><Plus size={15} />New project</button>
          </Menu>
        ) : null}
      </div>
      <SearchBox />
      <div className="tools">
        {data && !data.online ? <span className="chip still" title="Only what is stored on this computer is shown"><CloudOff size={14} />Offline</span> : null}
        <IconButton label="Home: Earth" onClick={home}><Home size={18} /></IconButton>
        <IconButton label="Take a picture" onClick={() => game().set({ photo: true })}><Camera size={18} /></IconButton>
        <IconButton label="Settings" onClick={() => game().set({ settings: "display" })}><Settings size={18} /></IconButton>
      </div>
      {naming ? <Ask title="New project" note="A project holds sites, designs and tests that belong together." action="Create" onClose={() => setNaming(false)} onDone={async (name) => {
        const p = await attempt(() => post<Project>("/projects", { name }));
        if (p) { await refresh("state"); await openProject(p.id, false); }
      }} /> : null}
    </header>
  );
}

const Menu = ({ onClose, children }: { onClose: () => void; children: ReactNode }) => <div className="menu" ref={useAway(onClose)}>{children}</div>;

export function Mark() {
  return (
    <svg viewBox="0 0 64 64" width="24" height="24" aria-hidden="true">
      <circle cx="32" cy="32" r="13" fill="#eec07c" /><path d="M32 19a13 13 0 0 1 0 26 17 17 0 0 0 0-26z" fill="#a4663a" />
      <ellipse cx="32" cy="32" rx="27" ry="9" fill="none" stroke="currentColor" strokeWidth="2.6" transform="rotate(-24 32 32)" strokeDasharray="56 15 200" />
    </svg>
  );
}

function SearchBox() {
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [index, setIndex] = useState(0);
  const field = useRef<HTMLInputElement>(null);
  const { data = [] } = useQuery({ queryKey: ["search", text], queryFn: () => get<Found[]>(`/search?${query({ q: text })}`), enabled: text.trim().length > 1, placeholderData: (o) => o });
  useEffect(() => {
    const k = (e: KeyboardEvent): void => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName);
      if ((e.key === "/" && !typing) || (e.key === "k" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); field.current?.focus(); }
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  const pick = (f: Found): void => {
    setOpen(false); setText(""); field.current?.blur();
    if (f.type === "world") travel(String(f.id));
    else if (f.type === "site") goSite(String(f.id));
    else if (f.type === "place") void goPlace(Number(f.id));
    else if (f.type === "industry") showEntry(String(f.id));
    else if (f.type === "design") game().set({ workshop: String(f.id) });
    else void openProject(String(f.id));
  };
  const shown = open && text.trim().length > 1;
  return (
    <div className="search">
      <Search size={16} />
      <input ref={field} value={text} placeholder="Find a place, rocket, company or design" aria-label="Search" onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)} onChange={(e) => (setText(e.target.value), setIndex(0), setOpen(true))}
        onKeyDown={(e) => { if (e.key === "ArrowDown") { e.preventDefault(); setIndex(Math.min(index + 1, data.length - 1)); } else if (e.key === "ArrowUp") { e.preventDefault(); setIndex(Math.max(0, index - 1)); } else if (e.key === "Enter" && shown && data[index]) pick(data[index]); else if (e.key === "Escape") { setText(""); field.current?.blur(); } }} />
      <kbd>/</kbd>
      {shown ? <div className="found">{data.length ? data.map((f, i) => <button type="button" key={`${f.type}${f.id}`} className={i === index ? "on" : ""} onMouseDown={(e) => e.preventDefault()} onClick={() => pick(f)}><span>{f.name}</span><small>{[f.kind, f.body && f.type !== "world" ? world(f.body)?.name : "", f.region].filter(Boolean).join(" · ")}</small></button>) : <p>Nothing by that name.</p>}</div> : null}
    </div>
  );
}

/** The clock of the world in view. The date never changes (D-79). */
export function TimeBar() {
  const status = useGame((s) => s.status);
  const { playing, rate } = useGame((s) => s.clock);
  const night = useGame((s) => s.night);
  const { data: held } = useStanding();
  if (!status || !held) return null;
  const clock = held.kept_by[status.body] ?? "earth";
  const top = FASTEST[clock] ?? 3600;
  const rates = RATES.filter((r) => r.rate <= top);
  const at = rates.findIndex((r) => r.rate >= rate * 0.99);
  const i = at < 0 ? rates.length - 1 : at;
  const step = (by: number): void => setClock(rates[Math.max(0, Math.min(rates.length - 1, i + by))]!.rate, true);
  const pace = status.waiting ? "Working out positions" : !playing ? "Paused" : (rates.find((r) => r.rate === rate)?.label ?? `${span(rate)} a second`);
  const day = new Date(`${held.date}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const speeds = (
    <>
      <IconButton label="Slower" disabled={i === 0 && playing} onClick={() => step(-1)}><Rewind size={17} /></IconButton>
      <IconButton label={playing ? "Pause" : "Play"} onClick={() => setClock(rate, !playing)}>{playing ? <Pause size={18} /> : <Play size={18} />}</IconButton>
      <IconButton label="Faster" disabled={i === rates.length - 1 && playing} onClick={() => step(1)}><FastForward size={17} /></IconButton>
    </>
  );
  return (
    <div className="time">
      {speeds}
      <div className="date" title={held.note}>
        <b>{day}</b>
        <span>{clock === "earth" ? (night ? "Night" : "Daylight") : hour(status.hour)}</span>
        <small>{clock === "earth" ? pace : `${pace}, local solar time`}</small>
      </div>
      <DayChip />
      {clock === "earth" ? (
        <div className="seg" role="group" aria-label="Light on Earth">
          <button type="button" aria-pressed={!night} onClick={() => setNight(false)}><Sun size={15} />Day</button>
          <button type="button" aria-pressed={night} onClick={() => setNight(true)}><Moon size={15} />Night</button>
        </div>
      ) : <Hours body={status.body} at={status.hour} length={held.lengths[clock]!} />}
    </div>
  );
}

const TIMES = [["Morning", 7.5], ["Noon", 12], ["Evening", 16.8], ["Midnight", 0]] as const;

/** Turn the clock of the Moon or of Mars, by the local solar time in the middle of the view. */
function Hours({ body, at, length }: { body: string; at: number; length: number }) {
  const [held, setHeld] = useState<number | null>(null);
  const shown = held ?? at;
  const w = world(body)?.name ?? "";
  return (
    <div className="hours" title={`A day on ${body === "moon" ? "the Moon" : "Mars"} lasts ${span(length)}. It is divided here into 24 hours of local solar time, for the middle of the view.`}>
      <input type="range" aria-label={`Local solar time on ${w}`} min={0} max={23.99} step={0.05} value={shown} onChange={(e) => { setHeld(+e.target.value); void setHour(+e.target.value); }} onPointerUp={() => setTimeout(() => setHeld(null), 300)} onKeyUp={() => setHeld(null)} onBlur={() => setHeld(null)} />
      <div className="seg" role="group" aria-label="Time of day">{TIMES.map(([n, h]) => <button type="button" key={n} aria-pressed={Math.abs(((at - h + 36) % 24) - 12) < 0.4} onClick={() => void setHour(h)}>{n}</button>)}</div>
    </div>
  );
}

export function PlacingBar() {
  const { making, placing, engine } = useGame();
  if (!making || !placing || !engine) return null;
  const turn = (by: number): void => engine.adjustPlacing({ heading: (((placing.heading + by) % 360) + 360) % 360 });
  return (
    <div className="placing" role="toolbar" aria-label="Placing">
      <div>
        <b>{making.name}</b>
        <small className={placing.ok ? "good" : "warn"}>{placing.ok ? `Ground slopes ${num(placing.slope, 1)}°` : `Steep here: ${num(placing.slope, 1)}°. It will stand on a plinth.`} · {num(Math.hypot(placing.east, placing.north))} m from {placing.site.name}</small>
      </div>
      <IconButton label="Turn left" onClick={() => turn(-15)}><RotateCcw size={18} /></IconButton>
      <output>{Math.round(placing.heading)}°</output>
      <IconButton label="Turn right" onClick={() => turn(15)}><RotateCw size={18} /></IconButton>
      <label className="lift">Raise<input type="number" min={0} max={500} step={1} value={placing.lift} onChange={(e) => engine.adjustPlacing({ lift: Math.max(0, +e.target.value || 0) })} /> m</label>
      <Button kind="quiet" onClick={cancelPlacing}>Cancel</Button>
      {!making.moving ? <Button onClick={() => void confirmPlacing(true)}>Build and place another</Button> : null}
      <Button kind="main" onClick={() => void confirmPlacing()}><Check size={16} />{making.moving ? "Move it here" : "Build here"}</Button>
      <p>{placing.set ? "Click elsewhere to change the spot." : "Move the pointer to choose a spot, then click. Drag to look around."}</p>
    </div>
  );
}

/** How much room a piece of the way gets on the bar: a burn of seconds and a way of months must both be found. */
const ROOM: Record<string, number> = { climb: 3, burn: 0.7, coast: 1.2, wait: 0.8, approach: 1.6, entry: 2, descent: 2, ascent: 1.6, ground: 0.6 };
const RATE: [number, string][] = [[1, "1×"], [10, "10×"], [100, "100×"], [1000, "1,000×"], [10000, "10,000×"], [100000, "100,000×"]];

/** The value of a course at one moment. */
function between(t: number[], y: number[], at: number): number {
  const i = t.findIndex((v) => v >= at);
  if (i <= 0) return i ? y.at(-1) ?? 0 : y[0] ?? 0;
  return y[i - 1]! + ((y[i]! - y[i - 1]!) * (at - t[i - 1]!)) / (t[i]! - t[i - 1]! || 1);
}

const soundOn = (): boolean => { try { return localStorage.getItem("cortexa-sound") !== "off"; } catch { return true; } };
const keepSound = (on: boolean): void => { try { localStorage.setItem("cortexa-sound", on ? "on" : "off"); } catch { /* only for this visit then */ } };

export function FlightBar() {
  const flight = useGame((s) => s.flight);
  const now = useGame((s) => s.status?.flight);
  const { playing, rate, auto } = useGame((s) => s.clock);
  const engine = useGame((s) => s.engine);
  const watch = useGame((s) => s.watch);
  const [list, setList] = useState(false);
  const heard = useGame((s) => s.status?.heard);
  const [loud, setLoud] = useState(soundOn);
  const f = flight?.show.file;
  const pieces = useMemo(() => {
    let at = 0;
    return (f?.stretches ?? []).map((s) => { const from = at; at += ROOM[s.kind] ?? 1; return { s, from, to: at }; });
  }, [f]);
  const ready = !!flight?.ready;
  const stretch = now?.stretch ?? 0;
  const begun = f?.stretches[stretch]?.t[0] ?? 0;
  const long = !!now && now.lasts > 10800 && ["coast", "wait"].includes(now.phase) && now.t > begun + 45 && !now.busy;
  // by itself the camera stays beside the craft, and stands back on the long ways between
  useEffect(() => {
    if (!engine || !ready || watch !== "auto") return;
    if (long) engine.viewPath();
    else if (!engine.view.follow) engine.followFlight();
  }, [engine, ready, watch, stretch, long]);
  if (!flight || !engine || !f) return null;
  const whole = pieces.at(-1)?.to ?? 1;
  const [first, end] = [Math.min(f.stretches[0]!.t[0]!, f.stretches[0]!.kind === "climb" ? -9 : Infinity), Math.max(...f.stretches.map((s) => s.t.at(-1)!))];
  const t = now?.t ?? 0;
  const toBar = (v: number): number => {
    const p = pieces.find((x) => v < x.s.t.at(-1)!) ?? pieces.at(-1)!;
    const [a, b] = [Math.min(p.s.t[0]!, p === pieces[0] ? first : Infinity), p.s.t.at(-1)!];
    return p.from + Math.max(0, Math.min(1, (v - a) / (b - a || 1))) * (p.to - p.from);
  };
  const toTime = (x: number): number => {
    const p = pieces.find((q) => x < q.to) ?? pieces.at(-1)!;
    const [a, b] = [Math.min(p.s.t[0]!, p === pieces[0] ? first : Infinity), p.s.t.at(-1)!];
    return a + ((x - p.from) / (p.to - p.from)) * (b - a);
  };
  const silent = f.signal?.silent.find((q) => t >= q.from && t <= q.to && q.to - q.from >= 5);
  const late = f.signal ? between(f.signal.t, f.signal.delay_s, t) : 0;
  const jump = (v: number): void => { seek(flight.show.liftoff + v); };
  const past = f.events.filter((e) => e.t <= t);
  const news = past.at(-1);
  const next = f.events.find((e) => e.t > t + 1);
  const before = f.events.filter((e) => e.t < t - 8).at(-1);
  const site = flight.test.lock.site;
  const homes = ready ? engine.returns : [];
  const look = (v: Views): void => {
    game().set({ watch: v });
    const i = v.startsWith("stage") ? +v.slice(5) : null;
    engine.watchStage(i);
    if (i !== null) {
      if (t > homes[i]!.to + 20 || t < homes[i]!.from - 25) jump(homes[i]!.from - 6);
      return;
    }
    if (v === "beside" || (v === "auto" && !long)) engine.followFlight();
    else if (v === "path" || v === "auto") engine.viewPath();
    else { engine.view.follow = null; void engine.view.go({ body: site.body, lat: site.latitude, lon: site.longitude, range: 900, tilt: 84, heading: engine.view.pose.heading }); }
  };
  const names = { sun: "the Sun", earth: "the Earth", moon: "the Moon", mars: "Mars" } as Record<string, string>;
  const near = now && Math.abs(now.shown) < 1e9;
  return (
    <div className="flight">
      <div className="flight-head">
        <div><b title={flight.show.name}>{now?.craft ?? flight.show.name}</b><small>{!ready ? <>Preparing the view<span className="spin" /></> : (now?.name || "On the pad")}</small></div>
        <dl>
          <div><dt>{now?.phase === "climb" || now?.phase === "waiting" ? <Term id="abovepad">Height above pad</Term> : now?.phase === "ground" ? "Above ground" : now?.phase === "descent" || now?.phase === "return" ? "Above the landing place" : now?.phase === "ascent" ? "Above the starting place" : now?.world === "sun" ? "From the Sun" : now && now.world !== "earth" ? `Above ${names[now.world] ?? now.world}` : <Term id="altitude" />}</dt><dd>{distance(now?.shown ?? 0)}</dd></div>
          {now?.port != null ? <div><dt>To the port</dt><dd>{num(now.port, now.port < 10 ? 1 : 0)} m</dd></div> : null}
          {now?.port != null ? <div><dt>Closing speed</dt><dd>{num(now.speed * 100, now.speed < 0.1 ? 1 : 0)} cm/s</dd></div> : <div><dt><Term id="inertial">{now?.world === "sun" ? "Speed round the Sun" : "Speed"}</Term></dt><dd>{speed(now?.speed ?? 0)}</dd></div>}
          {now?.air != null ? <div><dt><Term id="airspeed">In the air</Term></dt><dd>{speed(now.air)}</dd></div> : null}
          <div><dt><Term id="load">Acceleration</Term></dt><dd>{now?.g == null ? "–" : `${num(now.g, now.g > 0 && now.g < 0.1 ? 3 : 1)} g`}</dd></div>
          {silent ? <div><dt>Signal</dt><dd>{{ earth: "None in sight", moon: "Behind the Moon", mars: "Behind Mars", glow: "Lost in the glow" }[silent.why]}</dd></div> : late > 0.5 ? <div><dt>A word takes</dt><dd>{late < 90 ? `${num(late, 1)} s` : `${num(late / 60, 1)} min`}</dd></div> : null}
          {f.sound && now?.world === "earth" ? <div title={heard ? `Calculated. It left ${num(heard.late, 1)} s ago, ${distance(heard.metres)} away${heard.hz ? `; the loudest pitch is ${num(heard.hz)} Hz, too deep for small loudspeakers. What you hear is an illustration of it.` : ". How wide its nozzles are is neither published nor calculable, so it has no voice here."}` : "No air carries a sound from it to you."}><dt>Heard here</dt><dd>{heard ? `${num(heard.db)} dB` : "Nothing"}</dd></div> : null}
          {(now?.phase === "climb" || now?.phase === "return") && near ? <div><dt><Term id="downrange">Downrange</Term></dt><dd>{distance(now.downrange)}</dd></div> : null}
        </dl>
        {f.sound ? <IconButton label={loud ? "Turn the sound off" : "Turn the sound on"} onClick={() => { setLoud(!loud); keepSound(!loud); engine.speaker.on = !loud; engine.speaker.wake(); }}>{loud ? <Volume2 size={18} /> : <VolumeX size={18} />}</IconButton> : null}
        <Button small disabled={!ready} title="Have this flight drawn picture by picture, in full quality, and saved as a film" onClick={() => { game().set({ selfPaced: !!auto }); setClock(1, false); game().set({ filming: true }); }}><Film size={15} />Film</Button>
        <IconButton label="Leave the flight" onClick={() => { leaveFlight(); game().set({ mode: "test", open: true, testId: flight.test.id }); }}><X size={18} /></IconButton>
      </div>
      {news ? <p className="news" role="status"><time>{since(news.t)}</time>{news.what}</p> : null}
      <div className="way">
        <div className="pieces" aria-hidden="true">{pieces.map((p, i) => <i key={i} className={`${p.s.kind} ${i === stretch ? "on" : ""}`} title={`${p.s.name}, ${span(p.s.t.at(-1)! - p.s.t[0]!)}`} style={{ flexGrow: p.to - p.from }} />)}</div>
        <input className="scrub" type="range" aria-label="Time of the flight" min={0} max={whole} step={whole / 4000} value={toBar(Math.min(end, t))} style={{ "--at": `${(toBar(Math.min(end, t)) / whole) * 100}%` } as React.CSSProperties} onChange={(e) => jump(toTime(+e.target.value))} />
      </div>
      <div className="flight-foot">
        <IconButton label="To the event before" disabled={!ready || !before} onClick={() => before && jump(before.t - 4)}><SkipBack size={16} /></IconButton>
        <IconButton label={playing ? "Pause" : "Play"} disabled={!ready} onClick={() => (auto ? setAuto(!playing) : setClock(rate, !playing))}>{playing ? <Pause size={18} /> : <Play size={18} />}</IconButton>
        <IconButton label="To the next event" disabled={!ready || !next} onClick={() => next && jump(next.t - 4)}><SkipForward size={16} /></IconButton>
        <button type="button" className="clock" aria-expanded={list} title="Everything that happens" onClick={() => setList(!list)}>{since(t)}</button>
        <label className="pick">Time<select value={auto ? "auto" : rate} onChange={(e) => (e.target.value === "auto" ? setAuto() : setClock(+e.target.value, true))}><option value="auto">By itself</option>{RATE.map(([r, n]) => <option key={r} value={r}>{n}</option>)}{auto || RATE.some(([r]) => r === rate) ? null : <option value={rate}>{num(rate)}×</option>}</select></label>
        <div className="seg" role="group" aria-label="Where to watch from">
          <button type="button" aria-pressed={watch === "auto"} onClick={() => look("auto")}>By itself</button>
          <button type="button" aria-pressed={watch === "beside"} onClick={() => look("beside")}>Beside it</button>
          {homes.map((h, i) => <button type="button" key={h.name} aria-pressed={watch === `stage${i}`} title="Stay with it on its way back to the ground" onClick={() => look(`stage${i}`)}>{h.name}</button>)}
          <button type="button" aria-pressed={watch === "path"} onClick={() => look("path")}>The whole way</button>
          {site ? <button type="button" aria-pressed={watch === "start"} onClick={() => look("start")}>The pad</button> : null}
        </div>
        {auto && playing && engine.clock.rate > 1.5 ? <small className="faint">{num(engine.clock.rate)}× real time</small> : null}
      </div>
      {list ? <ol className="events">{f.events.map((e, i) => <li key={i} className={e === news ? "on" : ""}><button type="button" onClick={() => { jump(e.t - 4); setList(false); }}><time>{since(e.t)}</time><span>{e.what}</span></button></li>)}</ol> : null}
    </div>
  );
}

/** Bottom right: where the camera is and how sharp the ground picture can get here. */
export function Where() {
  const s = useGame((g) => g.status);
  const clouds = useGame((g) => g.clouds);
  const engine = useGame((g) => g.engine);
  if (!s || !engine) return null;
  const w = world(s.body);
  const layers = w?.surface.color?.layers ?? [];
  const layer = layers[s.picturePhoto] ?? layers.find((l) => !l.areas && s.pictureLevel >= l.levels[0] && s.pictureLevel <= l.levels[1]) ?? layers[0];
  const perPixel = w && s.pictureLevel >= 0 ? (Math.PI * w.radii[0]) / 2 ** s.pictureLevel / 256 : 0;
  return (
    <div className="where">
      <div className="notes">
      {s.missing ? <span className="chip still bad">{s.missing}</span> : null}
      {s.enlarged ? <span className="chip still" title="At true size every world would be a speck. Settings can switch this off.">Worlds drawn larger</span> : null}
      {s.drawnDetail ? <span className="chip still" title="No picture of the ground is this sharp. The fine grain is drawn.">Fine ground is drawn</span> : null}
      {s.body === "earth" && clouds && s.range < 5e7 ? <span className="chip still" title="One real satellite picture of NASA: that of 31 December 2026 once it exists, else the newest">Clouds of {new Date(clouds.day).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span> : null}
      </div>
      <button type="button" className="fix" onClick={() => game().set({ selection: { type: "world", id: s.body } })}>
        <b>{w?.name}</b>
        <span>{s.range < (w?.radii[0] ?? 0) * 3 && s.body !== "sun" ? place(s.lat, s.lon) : `${distance(s.range)} away`}</span>
        {s.range < 3e6 && w?.solid ? <span>{distance(s.above)} up</span> : null}
        {layer && perPixel && s.range < 3e6 ? <small>{s.loading ? "Sharpening" : `${layer.publisher ?? layer.title}, ${distance(Math.max(perPixel, layer.resolution_m || 0))} per pixel`}</small> : null}
      </button>
      <div className="stack">
        <IconButton label="Closer" onClick={() => engine.view.zoom(0.55)}><ZoomIn size={17} /></IconButton>
        <IconButton label="Further away" onClick={() => engine.view.zoom(1.8)}><ZoomOut size={17} /></IconButton>
        <IconButton label="North up" onClick={() => engine.view.northUp()}><Compass size={17} style={{ transform: `rotate(${-s.heading - 45}deg)` }} /></IconButton>
      </div>
    </div>
  );
}

export function WalkBar() {
  const walking = useGame((s) => s.status?.walking);
  const engine = useGame((s) => s.engine);
  if (!walking || !engine) return null;
  return (
    <div className="walkbar">
      <span><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> walk</span><span><kbd>Shift</kbd> run</span><span><kbd>Space</kbd> jump</span><span>Drag to look</span>
      <Button small kind="main" onClick={() => engine.view.jump()}>Jump</Button>
      <Button small onClick={() => engine.view.endWalk()}><Footprints size={15} />Stop walking</Button>
    </div>
  );
}

const CARE = [["Quick", 1, 0], ["Careful", 80, 0], ["Cinematic", 260, 0.006]] as const;

export function PhotoBar() {
  const photo = useGame((s) => s.photo);
  const engine = useGame((s) => s.engine);
  const [wide, setWide] = useState(2560);
  const [care, setCare] = useState(1);
  const [share, setShare] = useState<number | null>(null);
  const halt = useRef(false);
  if (!photo || !engine) return null;
  const take = (): void => void attempt(async () => {
    halt.current = false;
    setShare(0);
    try {
      const [, passes, blur] = CARE[care]!;
      const b = await engine.photograph({ width: wide, passes, blur, progress: setShare, stop: () => halt.current });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(b);
      a.download = `Cortexa ${world(game().status?.body ?? "")?.name ?? ""} ${new Date().toISOString().slice(0, 19).replace(/[T:]/g, "-")}.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 20000);
      game().say("The picture is in your Downloads folder.", "good");
    } finally {
      setShare(null);
    }
  });
  if (share !== null)
    return (
      <div className="photobar">
        <progress value={share} max={1} aria-label="Taking the picture" />
        <span>{share < 0.15 ? "Fetching the finest detail" : "Gathering light"}</span>
        <Button kind="quiet" onClick={() => (halt.current = true)}>Stop</Button>
      </div>
    );
  return (
    <div className="photobar">
      <div className="seg" role="group" aria-label="Care">{CARE.map(([n], i) => <button type="button" key={n} aria-pressed={care === i} title={["As you see it now", "Soft shadows and smooth edges, about a minute", "As above with a real lens: what is far from the middle turns soft. A few minutes"][i]} onClick={() => setCare(i)}>{n}</button>)}</div>
      <div className="seg" role="group" aria-label="Size">{([[1366, "Screen"], [2560, "Large"], [3840, "Poster"]] as const).map(([v, n]) => <button type="button" key={v} aria-pressed={wide === v} onClick={() => setWide(v)}>{n}</button>)}</div>
      <Button kind="main" onClick={take}><Camera size={16} />Take the picture</Button>
      <Button kind="quiet" onClick={() => game().set({ photo: false })}>Done</Button>
    </div>
  );
}

const PARTS = [["From the pad to the landing", "home"], ["From the pad to orbit", "climb"], ["From here to the end", "end"], ["The next 20 seconds of film", "short"]] as const;

/** Has the flight drawn picture by picture and shows the film. */
export function FilmBar() {
  const on = useGame((s) => s.filming);
  const flight = useGame((s) => s.flight);
  const engine = useGame((s) => s.engine);
  const [size, setSize] = useState(0);
  const [care, setCare] = useState(1);
  const [part, setPart] = useState<(typeof PARTS)[number][1]>("climb");
  const [captions, setCaptions] = useState(true);
  const [sound, setSound] = useState(true);
  const [state, setState] = useState<Progress | null>(null);
  const [made, setMade] = useState<{ url: string; name: string; mb: number; seconds: number; sound: boolean } | null>(null);
  const halt = useRef(false);
  if (!on || !engine || !flight) return null;
  const f = flight.show.file;
  const now = engine.flightNow?.t ?? 0;
  const orbit = f.stretches[0]?.kind === "climb" ? f.stretches[0].t.at(-1)! : null;
  const home = engine.watched;
  const parts = PARTS.filter(([, id]) => (id === "home" ? home !== null : id !== "climb" || (orbit !== null && home === null)));
  const which = parts.some(([, id]) => id === part) ? part : home ? "home" : "end";
  const close = (): void => { if (made) URL.revokeObjectURL(made.url); setMade(null); game().set({ filming: false }); if (game().selfPaced) setAuto(false); };
  const go = (): void => void attempt(async () => {
    halt.current = false;
    setState({ pictures: 0, seconds: 0, t: now, each: 0 });
    let count = 0;
    try {
      const { file, seconds, sound: heard } = await film(engine, flight.show, since, {
        size, care, captions, sound: sound && !!f.sound, from: which === "climb" || which === "home" ? -5 : undefined, until: which === "home" && home ? home.to + 9 : which === "climb" && orbit !== null ? orbit + 12 : undefined, stop: () => halt.current || (which === "short" && count >= 600),
        progress: (p) => { count = p.pictures; if (p.pictures % 5 === 1) setState(p); },
      });
      setMade({ url: URL.createObjectURL(file), name: `Cortexa ${flight.show.name} ${new Date().toISOString().slice(0, 19).replace(/[T:]/g, "-")}.webm`.replace(/[\\/:*?"<>|]/g, " "), mb: file.size / 1e6, seconds, sound: heard });
    } finally {
      setState(null);
    }
  });
  if (made) return (
    <div className="cinema">
      <video src={made.url} controls autoPlay loop />
      <div className="actions"><a className="btn btn-main" href={made.url} download={made.name}>Save to Downloads</a><span className="muted">{span(made.seconds)} long, {num(made.mb, 1)} MB, {made.sound ? "with sound" : "without sound"}</span><Button kind="quiet" onClick={close}>Close</Button></div>
    </div>
  );
  if (state) return (
    <div className="photobar" role="status">
      <span className="spin" /><span>{num(state.seconds, 1)} seconds of film are done, up to {since(state.t)}. {state.each ? `One second of film takes ${span(state.each * 30)}.` : "Fetching the ground."}</span>
      <Button kind="quiet" onClick={() => (halt.current = true)}>Stop and keep it</Button>
    </div>
  );
  return (
    <div className="photobar film">
      <label className="pick">What<select value={which} onChange={(e) => setPart(e.target.value as typeof part)}>{parts.map(([n, id]) => <option key={id} value={id}>{n}</option>)}</select></label>
      <div className="seg" role="group" aria-label="Care">{CARES.map(([n, , about], i) => <button type="button" key={n} title={about} aria-pressed={care === i} onClick={() => setCare(i)}>{n}</button>)}</div>
      <div className="seg" role="group" aria-label="Size">{SIZES.map(([n], i) => <button type="button" key={n} aria-pressed={size === i} onClick={() => setSize(i)}>{n}</button>)}</div>
      <label className="tick"><input type="checkbox" checked={captions} onChange={(e) => setCaptions(e.target.checked)} />Captions</label>
      {f.sound ? <label className="tick" title="Only where the film runs as fast as the flight, and where there is air"><input type="checkbox" checked={sound} onChange={(e) => setSound(e.target.checked)} />Sound</label> : null}
      <Button kind="main" onClick={go}><Film size={16} />Make the film</Button>
      <Button kind="quiet" onClick={close}>Done</Button>
    </div>
  );
}

export function Toasts() {
  const { toasts, dismiss } = useGame();
  return (
    <div className="toasts" role="status">
      {toasts.map((t) => (
        <div key={t.id} className={`toast ${t.tone}`}>
          <span>{t.text}</span>
          {t.action ? <Button small onClick={() => (t.action!.run(), dismiss(t.id))}>{t.action.label}</Button> : null}
          <IconButton label="Dismiss" onClick={() => dismiss(t.id)}><X size={14} /></IconButton>
        </div>
      ))}
    </div>
  );
}
