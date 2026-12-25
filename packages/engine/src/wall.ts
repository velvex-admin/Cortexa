/** The clock on the wall, in milliseconds. While a film is made it is replaced by the time of the film, so that every picture may take as long as it needs. */
export const wall = { now: (): number => performance.now() };
