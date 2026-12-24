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
  venus: {
    gas: [2e-3, 3e-3, 4e-3], dust: [30e-3, 26e-3, 16e-3], dustLoss: [32e-3, 31e-3, 27e-3], ozone: [0, 0, 0],
    gasKm: 16, dustKm: 17, forward: 0.6, topKm: 130, power: 4.6, tau: [0.3, 0.42, 0.66], sky: [0.42, 0.31, 0.16], real: false,
  },
  titan: {
    gas: [0.1e-3, 0.2e-3, 0.4e-3], dust: [13e-3, 9.2e-3, 3.6e-3], dustLoss: [14.5e-3, 14.5e-3, 15e-3], ozone: [0, 0, 0],
    gasKm: 40, dustKm: 48, forward: 0.45, topKm: 420, power: 5, tau: [0.45, 0.6, 0.85], sky: [0.3, 0.19, 0.07], real: false,
  },
  pluto: {
    gas: [0.12e-3, 0.25e-3, 0.5e-3], dust: [0.1e-3, 0.13e-3, 0.18e-3], dustLoss: [0.1e-3, 0.13e-3, 0.18e-3], ozone: [0, 0, 0],
    gasKm: 45, dustKm: 40, forward: 0.6, topKm: 260, power: 6, tau: [0, 0, 0], sky: [0, 0, 0], real: false,
  },
};

/** Colour of a world when it is only a point of light, and before its map arrives. */
export const TINTS: Record<string, number> = {
  sun: 0xfff2dc, mercury: 0x9c948a, venus: 0xe8cfa0, earth: 0x6f93c9, moon: 0xa8a59f, mars: 0xc9764a, phobos: 0x8a7d70, deimos: 0x9c8d7c,
  jupiter: 0xd2b491, io: 0xe0cf7a, europa: 0xcfc3ad, ganymede: 0xa39a8c, callisto: 0x7d7265, saturn: 0xe0c997, mimas: 0xb5b3ae, enceladus: 0xe9edf0,
  tethys: 0xcfcdc7, dione: 0xbfbdb8, rhea: 0xb7b2a8, titan: 0xd9a24a, iapetus: 0x8c7f6c, uranus: 0xa9dbe0, miranda: 0xa8a6a2, ariel: 0xb8b2aa,
  umbriel: 0x77736e, titania: 0xaaa198, oberon: 0x9c9088, neptune: 0x5d86d6, triton: 0xcdb8a8, pluto: 0xcbb091, charon: 0x9a948e,
};

/** How strongly each map is lifted so that dark worlds are not lost: an exposure, not a property. */
export const GAINS: Record<string, number> = { earth: 1.3, mercury: 1.25, moon: 1.15, callisto: 2.3, ganymede: 1.7, europa: 1.65, pluto: 1.15, umbriel: 1.6, iapetus: 1.3, charon: 1.35, phobos: 1.4, deimos: 1.3, venus: 1.1, neptune: 1.15 };
export const ICE = new Set(["europa", "enceladus", "tethys", "dione", "rhea", "mimas", "triton", "pluto", "charon", "ariel", "miranda", "titania", "oberon"]);

/** Sunlight left after crossing the air, for a Sun at this height (sine), seen from the ground. */
export function sunlight(tau: V3, sine: number): V3 {
  const s = Math.max(0, sine);
  const angle = (Math.acos(Math.min(1, s)) * 180) / Math.PI;
  const m = Math.min(38, 1 / (s + 0.15 * Math.pow(Math.max(0.02, 93.885 - angle), -1.253)));
  return [Math.exp(-tau[0] * m), Math.exp(-tau[1] * m), Math.exp(-tau[2] * m)];
}

/** Worlds whose clouds never open. From afar the closed deck is drawn; close up it lifts so the ground can be seen. */
export const VEILS: Record<string, V3> = { venus: [0.80, 0.70, 0.50], titan: [0.78, 0.50, 0.17] };
