/** Development page only: draws the small pictures of the Hangar. Run tools/hangar_pictures.cjs. */
import { Bench } from "@cortexa/engine";

Object.assign(window, {
  draw: async (key: string): Promise<string> => {
    const r = await fetch(`/api/hangar/${key}/preview`, { method: "POST", headers: { "content-type": "application/json" }, body: "{}" });
    const c = document.createElement("canvas");
    c.style.cssText = "width:320px;height:240px";
    document.body.replaceChildren(c);
    const bench = new Bench(c, null);
    await bench.show(await r.arrayBuffer());
    const out = bench.picture();
    bench.close();
    return out;
  },
});
