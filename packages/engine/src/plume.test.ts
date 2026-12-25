import { Texture } from "three";
import { expect, it } from "vitest";
import { plumeOf } from "./flights";

it("every flame is given all that its shader asks for", () => {
  const m = plumeOf(new Texture()).material;
  const asked = [...`${m.vertexShader}${m.fragmentShader}`.matchAll(/uniform \w+ (\w+);/g)].map((x) => x[1]!);
  expect(asked.length).toBeGreaterThan(8);
  expect(asked.filter((n) => m.uniforms[n]?.value === undefined)).toEqual([]);
});
