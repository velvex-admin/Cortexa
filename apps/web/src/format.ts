/** Numbers and dates in plain words. */

const UNIX = 946727930.816;
export const toDate = (et: number): Date => new Date((et + UNIX) * 1000);

export const num = (v: number, digits = 0): string => v.toLocaleString("en-GB", { maximumFractionDigits: digits, minimumFractionDigits: 0 });

export function distance(m: number): string {
  const a = Math.abs(m);
  if (a >= 3e10) return `${num(m / 1.495978707e11, a > 3e11 ? 1 : 2)} AU`;
  if (a >= 1e9) return `${num(m / 1e9, 1)} million km`;
  if (a >= 1e5) return `${num(m / 1e3)} km`;
  if (a >= 1e3) return `${num(m / 1e3, 1)} km`;
  return `${num(m, a < 10 ? 1 : 0)} m`;
}

export function mass(kg: number): string {
  if (kg >= 1e6) return `${num(kg / 1e3)} t`;
  return kg >= 1000 ? `${num(kg / 1e3, 1)} t` : `${num(kg, 0)} kg`;
}

export const speed = (v: number): string => (Math.abs(v) >= 1000 ? `${num(v / 1000, 2)} km/s` : `${num(v)} m/s`);

export function span(s: number): string {
  if (s < 90) return `${num(s)} s`;
  if (s < 5400) return `${num(s / 60)} min`;
  if (s < 2 * 86400) return `${num(s / 3600, 1)} hours`;
  if (s < 800 * 86400) return `${num(s / 86400, s < 20 * 86400 ? 1 : 0)} days`;
  return `${num(s / 31557600, 1)} years`;
}

export function place(lat: number, lon: number, fine = 2): string {
  return `${num(Math.abs(lat), fine)}° ${lat >= 0 ? "N" : "S"}, ${num(Math.abs(lon), fine)}° ${lon >= 0 ? "E" : "W"}`;
}

export const day = (iso: string): string => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
/** Universal time, as all mission work uses it. */
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
/** The dates of the register, such as "2026-12-28 (planned)" or "2027-01 to 2027-03", in words. */
export const dates = (text: string): string => text.replace(/\b(\d{4})-(0[1-9]|1[0-2])(?:-(\d{2}))?\b/g, (_, y: string, m: string, d?: string) => `${d ? `${+d} ` : ""}${MONTHS[+m - 1]} ${y}`);
export const moment = (iso: string): string => `${new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "UTC" })} UTC`;
export const local = (iso: string): string => `${new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" })} on your own clock`;
export const bytes = (b: number): string => (b >= 1e9 ? `${num(b / 1e9, 1)} GB` : b >= 1e6 ? `${num(b / 1e6)} MB` : `${num(b / 1e3)} KB`);

/** 13.75 as 13:45. */
export function hour(h: number): string {
  const m = Math.round((((h % 24) + 24) % 24) * 60) % 1440;
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
}

export const RATES: { rate: number; label: string }[] = [
  { rate: 1, label: "Real time" }, { rate: 10, label: "10 seconds a second" }, { rate: 60, label: "1 minute a second" }, { rate: 600, label: "10 minutes a second" },
  { rate: 3600, label: "1 hour a second" }, { rate: 21600, label: "6 hours a second" }, { rate: 86400, label: "1 day a second" }, { rate: 604800, label: "1 week a second" },
];
/** The fastest speed that still lets the eye follow a day of each world. */
export const FASTEST: Record<string, number> = { earth: 3600, mars: 3600, moon: 86400 };
