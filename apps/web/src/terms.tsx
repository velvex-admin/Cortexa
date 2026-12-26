/** The proper words of the trade, each of which opens to what it means, how it is worked out and where that is written. */

import { type ReactNode, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

interface Entry { name: string; means: string; formula?: string; unit?: string; source: [string, string] }

const GLENN = (page: string): string => `https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/${page}/`;

export const TERMS = {
  thrust: { name: "Thrust", unit: "newton (N)", means: "The force with which an engine pushes the vehicle. It comes from throwing propellant out backwards at high speed, and is larger in space than at sea level, where the air presses back.", formula: "F = ṁ · vₑ + (pₑ − p₀) · Aₑ", source: ["NASA Glenn, Rocket thrust equation", GLENN("rocket-thrust")] },
  isp: { name: "Specific impulse", unit: "second (s)", means: "How well an engine uses its propellant: for how many seconds one kilogram of propellant gives a thrust equal to the weight of one kilogram on Earth. More is better.", formula: "Isp = F / (ṁ · g₀)", source: ["NASA Glenn, Specific impulse", GLENN("specific-impulse")] },
  twr: { name: "Thrust-to-weight ratio", means: "Thrust divided by the weight of the whole vehicle at the place where it stands. It must be above 1 to lift off.", formula: "T/W = F / (m · g)", source: ["NASA Glenn, Thrust to weight ratio", GLENN("thrust-to-weight-ratio")] },
  dv: { name: "Delta-v", unit: "metre per second (m/s)", means: "The change of speed a vehicle can give itself in empty space, without gravity and air. It measures what a stage can do.", formula: "Δv = Isp · g₀ · ln(m₀ / m₁)", source: ["NASA Glenn, Ideal rocket equation", GLENN("ideal-rocket-equation")] },
  maxq: { name: "Maximum dynamic pressure (max Q)", unit: "kilopascal (kPa)", means: "The highest pressure of the oncoming air during the climb. Structures are designed for this moment.", formula: "q = ½ · ρ · v²", source: ["NASA Glenn, Dynamic pressure", GLENN("dynamic-pressure")] },
  attack: { name: "Angle of attack", unit: "degree (°)", means: "The angle between the axis of the rocket and the air that streams against it. In still air a rocket flies straight into the stream and it is nearly zero. A wind from the side blows against the flank.", source: ["NASA Glenn, Inclination effects on drag", GLENN("inclination-effects-on-drag")] },
  qalpha: { name: "Load of the wind", unit: "kilopascal times degree (kPa·°)", means: "Dynamic pressure times angle of attack. The force that bends the rocket grows with both, so launch teams compare this product with what the structure withstands, and wait when the wind aloft is too strong.", formula: "q · α", source: ["Aerospace Corporation for the FAA, Stage survivability after launch abort, 2022", "https://www.faa.gov/media/86231"] },
  dose: { name: "Radiation dose", unit: "millisievert (mSv)", means: "How much radiation of space harms a body, whatever kind it is. On the ground a person takes in two to three mSv in a year; in space about as much in a few days.", source: ["NASA, Radiation protection technical brief", "https://www.nasa.gov/wp-content/uploads/2023/03/radiation-protection-technical-brief-ochmo.pdf"] },
  load: { name: "Acceleration felt on board", unit: "g, 9.80665 m/s²", means: "What a scale on board would show, compared with standing on Earth: thrust and air drag divided by the mass. Free fall is 0 g.", formula: "n = (F − D) / (m · g₀)", source: ["Cortexa, own definition", ""] },
  mass: { name: "Mass", unit: "kilogram (kg)", means: "The amount of matter. It is the same everywhere; weight is the force of gravity on it and is a sixth on the Moon and 0.38 on Mars.", formula: "W = m · g", source: ["NASA Glenn, Weight equation", GLENN("weight-equation")] },
  liftoffmass: { name: "Lift-off mass", unit: "tonne (t)", means: "The mass of the whole vehicle with all propellant and payload at the moment it leaves the pad.", source: ["NASA Glenn, Mass ratios", GLENN("mass-ratios")] },
  drymass: { name: "Empty mass", unit: "kilogram (kg)", means: "What a stage weighs without propellant: tanks, engines, pipes, electronics. The lighter it is, the more is left for the payload. Makers seldom publish it, because it shows how good they are at building.", source: ["NASA Glenn, Mass ratios", GLENN("mass-ratios")] },
  propellant: { name: "Propellant", unit: "tonne (t)", means: "Fuel and oxidiser together. A rocket carries both, because there is no air to burn with in space. In most stages they are nine tenths of the mass or more.", source: ["NASA Glenn, Mass ratios", GLENN("mass-ratios")] },
  payload: { name: "Payload", unit: "kilogram (kg)", means: "What the vehicle carries for its purpose: a satellite, a lander, cargo or a crew vehicle. The rocket itself does not count.", source: ["NASA Glenn, Mass ratios", GLENN("mass-ratios")] },
  inertial: { name: "Speed relative to the stars", unit: "metre per second (m/s)", means: "Inertial speed, measured against directions that do not turn with the world. It decides whether something stays in orbit. On the pad it is not zero, because the world turns: 409 m/s at Cape Canaveral.", source: ["NASA, Basics of Space Flight, chapter 2", "https://science.nasa.gov/learn/basics-of-space-flight/chapter2-1/"] },
  airspeed: { name: "Speed relative to the air", unit: "metre per second (m/s)", means: "Speed measured against the air and the ground, which turn with the world. It decides drag and heating.", source: ["NASA Glenn, Relative velocity", GLENN("relative-velocity")] },
  abovepad: { name: "Height above the launch site", unit: "kilometre (km)", means: "Measured from the pad straight up. Used while the engines burn.", source: ["Cortexa, own definition", ""] },
  altitude: { name: "Altitude", unit: "kilometre (km)", means: "Height above the world's reference surface: the WGS 84 ellipsoid on Earth, a sphere of 1,737.4 km on the Moon, the IAU ellipsoid on Mars. Ground lies above or below that surface, so this is not the distance to the ground beneath.", source: ["IAU Working Group on Cartographic Coordinates, 2015", "https://doi.org/10.1007/s10569-017-9805-5"] },
  inclination: { name: "Inclination", unit: "degree (°)", means: "The angle between the plane of an orbit and the plane of the world's equator. 0° runs along the equator, 90° over both poles; above 90° the craft goes round against the turning of the world. A launch due east gives the inclination of the pad's own latitude, the lowest that can be reached from there directly.", source: ["NASA, Basics of Space Flight, chapter 5", "https://science.nasa.gov/learn/basics-of-space-flight/chapter5-1/"] },
  stays_up: { name: "Stays up for", means: "How long the thin upper air takes to bring the craft down to 180 km, where it falls within hours. The Sun is taken as active as in the last months of 2026. The width of the craft counts, not its solar wings, which shorten the time. Three real balls set free in low orbits stayed up 5 to 50 percent longer than calculated.", source: ["Australian space weather agency, Satellite Orbital Decay Calculations", "https://www.sws.bom.gov.au/Category/Educational/Space%20Weather/Space%20Weather%20Effects/SatelliteOrbitalDecayCalculations.pdf"] },
  downrange: { name: "Downrange distance", unit: "kilometre (km)", means: "The distance along the ground from the pad to the point beneath the vehicle.", source: ["Cortexa, own definition", ""] },
  margin: { name: "Delta-v margin", unit: "metre per second (m/s)", means: "The change of speed still left in the last stage when the target orbit is reached.", source: ["NASA Glenn, Ideal rocket equation", GLENN("ideal-rocket-equation")] },
  trl: { name: "Technology readiness level (TRL)", means: "NASA's scale for how far something has been proven, from 1 to 9. 3: the principle works in the laboratory. 6: a model works under the conditions of its real use. 7: a first unit works at the real place. 9: it has done its job on real missions.", source: ["NASA NPR 7123.1D, appendix E", "https://nodis3.gsfc.nasa.gov/displayDir.cfm?Internal_ID=N_PR_7123_001D_&page_name=AppendixE"] },
  losses: { name: "Losses of delta-v", unit: "metre per second (m/s)", means: "What a climb costs beyond the speed gained: holding the vehicle up against gravity, pushing through the air, thrusting in a direction other than that of flight, and the thrust missing while air presses on the nozzle.", formula: "gravity loss = ∫ g · sin γ dt;  drag loss = ∫ D/m dt", source: ["NASA Glenn, Ideal rocket equation", GLENN("ideal-rocket-equation")] },
  stress: { name: "Stress", unit: "megapascal (MPa)", means: "Force inside a material divided by the area that carries it. A cylinder under pressure carries twice as much round its circumference as along its length.", formula: "σ = p · r / t (round a thin cylinder)", source: ["Roark's Formulas for Stress and Strain, thin-walled pressure vessels", ""] },
  safety: { name: "Factor of safety", means: "The load at which a part would fail, divided by the highest load expected in use. NASA asks for at least 1.4 against breaking for metal structures that are proven by test.", formula: "FS = failure load / limit load", source: ["NASA-STD-5001B", "https://standards.nasa.gov/standard/NASA/NASA-STD-5001"] },
} satisfies Record<string, Entry>;
export type TermId = keyof typeof TERMS;

export function Term({ id, children }: { id: TermId; children?: ReactNode }) {
  const t: Entry = TERMS[id];
  const [at, setAt] = useState<DOMRect | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const word = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!at) return;
    const away = (e: Event): void => { if (e instanceof KeyboardEvent ? e.key === "Escape" : !box.current?.contains(e.target as Element) && !word.current?.contains(e.target as Element)) { if (e instanceof KeyboardEvent) e.stopImmediatePropagation(); setAt(null); } };
    window.addEventListener("pointerdown", away, true);
    window.addEventListener("keydown", away, true);
    return () => { window.removeEventListener("pointerdown", away, true); window.removeEventListener("keydown", away, true); };
  }, [at]);
  const wide = 320;
  const host = word.current?.closest("dialog") ?? document.body; // an open dialog lies above everything else
  return (
    <>
      <button ref={word} type="button" className="term" aria-expanded={!!at} title="What does this mean?" onClick={(e) => { e.preventDefault(); setAt(at ? null : e.currentTarget.getBoundingClientRect()); }}>{children ?? t.name}</button>
      {at ? createPortal(
        <div ref={box} className="term-card" role="note" style={{ left: Math.max(8, Math.min(at.left, innerWidth - wide - 8)), width: wide, ...(at.bottom > innerHeight * 0.6 ? { bottom: innerHeight - at.top + 6 } : { top: at.bottom + 6 }) }}>
          <b>{t.name}</b>
          <p>{t.means}</p>
          {t.formula ? <code>{t.formula}</code> : null}
          {t.unit ? <small>Unit: {t.unit}</small> : null}
          {t.source[1] ? <a href={t.source[1]} target="_blank" rel="noreferrer">{t.source[0]}</a> : null}
        </div>, host) : null}
    </>
  );
}
