/** What is known, or chosen, about each world's air and look. */

import { V3 } from "./math";

export interface Air {
  /** Scattering of the gas, dust scattering and loss, ozone — per kilometre at the ground. */
  gas: V3;
  dust: V3;
  dustLoss: V3;
  ozone: V3;
  gasKm: number;
  dustKm: number;
  forward: number;
  topKm: number;
  power: number;
  /** How the ground sees it. */
  tau: V3;
  sky: V3;
  /** Measured, or shaped by eye to look right. */
  real: boolean;
}

export const AIRS: Record<string, Air> = {
  earth: {
    gas: [5.802e-3, 13.558e-3, 33.1e-3], dust: [3.4e-3, 3.4e-3, 3.4e-3], dustLoss: [3.8e-3, 3.8e-3, 3.8e-3], ozone: [1.0e-3, 2.9e-3, 0.13e-3],
    gasKm: 8, dustKm: 1.2, forward: 0.78, topKm: 80, power: 6.2, tau: [0.055, 0.125, 0.27], sky: [0.1, 0.155, 0.25], real: true,
  },
  mars: {
    gas: [0.02e-3, 0.05e-3, 0.11e-3], dust: [21e-3, 15.5e-3, 9.6e-3], dustLoss: [23e-3, 20e-3, 17.5e-3], ozone: [0, 0, 0],
    gasKm: 11, dustKm: 10.5, forward: 0.68, topKm: 90, power: 4.2, tau: [0.16, 0.2, 0.26], sky: [0.12, 0.09, 0.066], real: false,
  },
};

/** Colour of a world when it is only a point of light, and before its map arrives. */
export const TINTS: Record<string, number> = { sun: 0xfff2dc, earth: 0x6f93c9, moon: 0xa8a59f, mars: 0xc9764a, phobos: 0x8a7d70, deimos: 0x9c8d7c };
/** The other planets are points in the sky (D-78). */
export const LIGHTS: Record<string, number> = { Mercury: 0xe6dccb, Venus: 0xfff4dc, Jupiter: 0xf6e6cb, Saturn: 0xf2e0b4, Uranus: 0xbfe6ea, Neptune: 0x9db8f2 };

/** How strongly each map is lifted so that dark worlds are not lost: an exposure, not a property. */
export const GAINS: Record<string, number> = { earth: 1.3, moon: 1.15, phobos: 1.4, deimos: 1.3 };

/** Sunlight left after crossing the air, for a Sun at this height (sine), seen from the ground. */
export function sunlight(tau: V3, sine: number): V3 {
  const s = Math.max(0, sine);
  const angle = (Math.acos(Math.min(1, s)) * 180) / Math.PI;
  const m = Math.min(38, 1 / (s + 0.15 * Math.pow(Math.max(0.02, 93.885 - angle), -1.253)));
  return [Math.exp(-tau[0] * m), Math.exp(-tau[1] * m), Math.exp(-tau[2] * m)];
}
